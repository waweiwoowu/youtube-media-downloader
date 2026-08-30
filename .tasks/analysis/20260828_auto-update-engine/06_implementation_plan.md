# 06 — Implementation Plan

Phased, risk-rated, and ordered to keep the app runnable at every step. Effort: XS/S/M/L. This plan
is for when implementation begins — **no code is written in this analysis pass.**

---

## Phase 0 — Land the pending turn-3 fixes & rename the branch

The uncommitted turn-3 work (`01 §8`) is the correct baseline; commit it before building on top.

**Status: ✅ complete (2026-08-30)** — 0.1 landed as `9ed78f2`; branch renamed to
`feat/auto-update-engine` and pushed (0.2); the guides now point at this analysis dir and record the
`run_gui.bat`-is-a-thin-bridge convention (0.3).

| # | Task | Effort | Risk |
|---|---|---|---|
| 0.1 | Commit the revert + MP4-availability fix + tests/docs/CHANGELOG (already staged in the tree) | XS | none |
| 0.2 | Rename branch `fix/sabr-403-lead-with-tv-client` → `feat/auto-update-engine` and update upstream (see the chat instructions / `07`) | XS | low |
| 0.3 | Update `CLAUDE.md`/`AGENTS.md` §5 pointer to reference this analysis dir | XS | none |

## Phase 1 — Engine intelligence (no UI, fully unit-testable)

Pure/near-pure additions to `resilience/engine.py` + a new `engine_state.py`. Highest value per unit
of risk; everything here is testable without Tk or the network (inject a fake pip runner / clock).

| # | Task | Effort | Risk | Notes |
|---|---|---|---|---|
| 1.1 | `engine.update_engine(channel="stable")` — build pip args, add `--pre` for nightly, keep `[default]` extra and the `(ok, message)` contract | S | low | Wires up the inert `update_channel` knob |
| 1.2 | `engine.installed_age_days()` + `latest_available(channel)` (PyPI JSON; `None` offline) + `is_update_recommended(state)` | S | low | `latest_available` must fail-silent |
| 1.3 | `resilience/engine_state.py` — read/write out-of-repo JSON, schema-versioned, corrupt-safe defaults, throttle + channel + last-known-good | S | low | `04 §4` |
| 1.4 | Unit tests for all of the above (fake subprocess, fake HTTP, fixed clock) | M | none | Mirrors existing `test_policy`/`test_config` style |

## Phase 2 — Detection surfaced (CLI first, then GUI hooks)

| # | Task | Effort | Risk | Notes |
|---|---|---|---|---|
| 2.1 | `cli.py`: add `--channel` to `--update-engine`; add `--check-engine` (prints version/age/recommendation) | S | low | CLI parity + easy to test |
| 2.2 | `controller.check_engine_async()` — off-thread staleness/latest check returning a small result object | S | low | GUI-agnostic |
| 2.3 | GUI startup: non-blocking banner/label when an update is recommended (reuses `check_engine_async`) | S | low | Proactive nudge; must never block launch |
| 2.4 | Keep the **reactive** 403 detection (typed `ForbiddenError` → prompt, shipped `3f366dd`); its *action* gets rewired to the launcher flow in 3.2 (today it updates in-thread + says "restart manually") | XS | low | Detection stays; action moves |

## Phase 3 — The launcher / restart flow (the feature's spine)

| # | Task | Effort | Risk | Notes |
|---|---|---|---|---|
| 3.1 | `ytmd/launcher.py` — supervisor loop: spawn GUI child, interpret exit codes, update-between-runs, single-instance guard | M | med | `04 §2`; Windows subprocess/console care |
| 3.2 | Route **both** the menu "Update engine" *and* the reactive 403 prompt to exit-`42` (replacing the shipped in-thread update + manual-restart); define the exit-code contract (`0` normal, `42` update-requested[+channel via state file]); **refuse while a download is active** | S | med | `05 §4`; rewires `3f366dd` |
| 3.3 | Small progress window/console for the update step in the launcher | S | low | Not a full second GUI (`04 §8`) |
| 3.4 | Point `run_gui.bat` and the `ytmd-gui` entrypoint at `python -m ytmd.launcher`; keep a `--no-launcher` direct path that uses the `os.execv` fallback | S | med | `.bat` stays in root |
| 3.5 | Version-echo on update ("2026.7.4 → 2026.8.19") + interpreter/version logged at startup | XS | low | Kills the `05 §1` no-op class |

## ~~Frozen `.exe` story~~ — REMOVED (out of scope, `07 Q3`)

The frozen `.exe` is dropped from scope. The one *optional trivial* courtesy that survives: if the app
ever detects `sys.frozen`, show a one-line "this build can't self-update its engine — run from source"
message. Not a phase; a 3-line guard folded into Phase 1/2 if wanted.

## Phase 4 — Durable endgame (optional, later)

| # | Task | Effort | Risk | Notes |
|---|---|---|---|---|
| 4.1 | Reserve a `po_token:` section in `clients.yaml` (parsed, documented, inert) | S | low | Leaves room without committing |
| 4.2 | Optional `bgutil-ytdlp-pot-provider` integration behind that toggle + docs | L | high | Addresses the PO-token 403 class (`03 §6`) |

---

## Code touchpoints (summary)

| File | Change |
|---|---|
| `resilience/engine.py` | Channel-aware update; version age; latest-available; recommendation (Phase 1) |
| `resilience/engine_state.py` | **New** — git-ignored/out-of-repo state (Phase 1) |
| `ytmd/launcher.py` | **New** — supervisor/restart loop (Phase 3) |
| `controller.py` | `check_engine_async`; "update requested" plumbing (Phase 2–3) |
| `gui/app.py` | Startup nudge banner; wire "Update engine" → exit-42; refuse-while-busy (Phase 2–3) |
| `cli.py` | `--channel`, `--check-engine` (Phase 2) |
| `resilience/clients.yaml` | Give `update_channel` real effect; reserve `po_token:` (Phase 1, 5) |
| `run_gui.bat`, `pyproject` entrypoints | Point at the launcher; keep `--no-launcher` (Phase 3) |
| `docs/`, `CHANGELOG.md`, `AGENTS.md`/`CLAUDE.md` | Document the feature each phase (mandatory changelog rule) |

## Implementation notes / gotchas (read before Phase 1)

- **No new runtime dependencies.** Everything uses the stdlib: `subprocess` (pip), `urllib.request`
  (PyPI JSON), `json`, `pathlib`, `sys`, `os`. No `pyproject`/`requirements.lock` changes for the
  feature itself. (Do **not** add `requests`.)
- **Nightly lives on PyPI as pre-releases.** `latest_available("nightly")` must consider pre-releases
  (the same set `pip install --pre` sees); the update command adds `--pre` for nightly (`03 §1`).
- **Parse yt-dlp versions defensively.** Stable is `YYYY.MM.DD`; nightly carries a suffix
  (e.g. `YYYY.MM.DD.NNNNNN`). `installed_age_days()` should read the leading date and ignore the rest.
- **Preserve the `[default]` extra** on every update (`yt-dlp[default]`), never bare `yt-dlp`.
- **Reuse the user's proxy** (GUI proxy field / `--proxy`) for both the PyPI check and the pip call.
- **Rewire, don't duplicate.** The shipped `_offer_engine_update`/`_update_engine` (`3f366dd`) move
  from "in-thread pip + manual restart" to "signal exit-`42` → launcher updates + relaunches" (3.2).
- **`run_gui.bat` stays a one-line bridge** to `python -m ytmd.launcher` — no logic in the `.bat`
  (`07 Q8`, and the convention now in `CLAUDE.md`/`AGENTS.md`).
- **Mandatory CHANGELOG** entry each phase that touches code (repo rule).

## Testing strategy

- **Unit (no network/Tk):** Phase 1 is fully mockable — fake pip runner, fake PyPI response, fixed
  clock, temp state file. Assert channel→pip-args, age math, recommendation logic, corrupt-state
  fallback.
- **CLI integration:** `--check-engine` / `--update-engine --channel` with the subprocess mocked
  (extend `test_cli.py`).
- **Launcher:** unit-test the exit-code→action mapping with a fake "run GUI" that returns scripted
  codes; the actual process spawn covered by a manual/`verify` run.
- **Manual `verify`:** on the real GUI — trigger update, confirm version echo + relaunch on the new
  engine; confirm "refuse while downloading"; confirm offline launch is silent.
- **Gates:** keep `ruff`, `mypy src`, and `pytest` green across 3.10–3.13 (CI matrix).

## Definition of done (per the requirements in `02 §6`)

1. Proactive startup nudge + reactive 403 prompt both route into one update-and-restart flow.
2. Update honors a channel (stable default, nightly opt-in) and echoes before→after version.
3. Relaunch loads the new engine (verified live); refuses while a download is active.
4. No git-tracked file changes as part of a routine update.
5. `defaults.player_clients` stays `null`; no fragile client pin reintroduced.
6. (If ever run frozen) a one-line "can't self-update — run from source" notice; no crash, no broken button.
