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

**Status: ✅ complete (2026-08-30)** — 18 unit tests (`test_engine.py`, `test_engine_state.py`), full
suite 84 green, ruff + mypy clean, and smoke-verified against real PyPI + filesystem (installed
`2026.08.19`, age 11d, `state_path()` → `%LOCALAPPDATA%\ytmd\engine_state.json`). No UI wired yet.

| # | Task | Effort | Risk | Status |
|---|---|---|---|---|
| 1.1 | `engine.update_engine(channel="stable", proxy=None)` — `--pre` for nightly, keep `[default]` extra, `(ok, message)` contract, real before→after via fresh-process probe | S | low | ✅ done |
| 1.2 | `engine.installed_age_days()` + `latest_available()` (PyPI JSON; `None` offline) + pure `is_update_recommended(installed, latest, age_days)` | S | low | ✅ done |
| 1.3 | `resilience/engine_state.py` — `EngineState` + out-of-repo JSON, corrupt-safe defaults, atomic save, `should_check` throttle | S | low | ✅ done |
| 1.4 | Unit tests (fake subprocess, fake HTTP, fixed clock) | M | none | ✅ done |

**Refinements vs. the original sketch:** (a) `is_update_recommended` is **pure** — it takes
`(installed, latest, age_days)` and returns `(bool, reason)`, so I/O (the PyPI fetch, reading state)
lives in the caller and the decision is trivially testable. (b) `latest_available()` takes **no
channel** — it returns PyPI's latest *stable* as the reference for the "is a newer release out?"
nudge; the channel only governs the *install* command (`--pre`). (c) `update_engine` gained a
`proxy` param and a fresh-process version probe so a no-op update is visible (kills risk `05 §1`).

## Phase 2 — Detection surfaced (CLI first, then GUI hooks)

**Status: ✅ complete (2026-08-30)** — 6 new tests (`test_controller.py`, `test_cli.py`), full suite
90 green, ruff + mypy clean, and CLI smoke-verified live: `ytmd --check-engine` →
`yt-dlp 2026.08.19 (11 days old) … up to date`, writing state to `%LOCALAPPDATA%\ytmd\` (out of repo).

| # | Task | Effort | Risk | Status |
|---|---|---|---|---|
| 2.1 | `cli.py`: `--channel {stable,nightly}` on `--update-engine` (remembered in state) + `--check-engine` (prints version/age/latest/recommendation) | S | low | ✅ done |
| 2.2 | `controller.check_engine()` + `check_engine_async()` — off-thread, throttle-aware; returns an `EngineStatus`; persists `last_check_utc` only when a network check runs | S | low | ✅ done |
| 2.3 | GUI startup nudge: hidden `engine_nudge` label, filled off-thread via `check_engine_async`, shown (click-to-update) only when recommended; never blocks launch | S | low | ✅ done |
| 2.4 | Reactive 403 detection kept as-is (typed `ForbiddenError` → prompt, `3f366dd`); its *action* is rewired to the launcher flow in Phase 3.2 | XS | low | ➡️ deferred to 3.2 |

## Phase 3 — The launcher / restart flow (the feature's spine)

**Status: ✅ complete (2026-08-30)** — new `ytmd/launcher.py`; 5 launcher tests + suite 95 green,
ruff + mypy clean, no import cycle. The risky part (real process spawn + exit-code loop) was
**integration-verified with genuine Windows subprocesses**: a real `42 → update → relaunch → 0` loop
runs once and the child env carries `YTMD_LAUNCHER=1`.

| # | Task | Effort | Risk | Status |
|---|---|---|---|---|
| 3.1 | `ytmd/launcher.py` — supervisor loop: spawn GUI child (env `YTMD_LAUNCHER=1`), interpret exit codes, update between runs, cycle cap | M | med | ✅ done |
| 3.2 | Menu "Update engine", the startup nudge, **and** the reactive 403 prompt all route to `_request_engine_update` → exit-`42` (contract: `0` normal, `42` update-requested; channel via state); **refused while a download is active** | S | med | ✅ done (rewires `3f366dd`) |
| 3.3 | Update progress shown on the launcher console (`[ytmd] Updating…` + before→after); relaunched GUI reports the outcome once via `last_update_result` | S | low | ✅ done |
| 3.4 | `run_gui.bat` + `ytmd-gui` script now call `python -m ytmd.launcher` (`.bat` stays a one-line bridge); direct `python -m ytmd.gui` falls back to in-process update + restart hint | S | med | ✅ done |
| 3.5 | Before→after version echo on update (Phase 1) + interpreter/yt-dlp version logged at GUI startup | XS | low | ✅ done |

**Refinement vs. the sketch:** the no-launcher fallback is the **in-process update + restart hint**
(the existing, safe path), not `os.execv` — the launcher is the supported path, and `os.execv` adds
Windows/`.bat` quirks for a dev-only edge case (`03 §4`, option B). A GUI **Help → Update channel**
submenu (stable/nightly) was added so nightly is reachable without the CLI. Single-instance guard
deferred (low value for a personal desktop app; the cycle cap already bounds the loop).

### Post-Phase 3 fix (2026-09-15) — nudge false alarm found in live use

The first real run of the full loop (`run_gui.bat` → nudge → exit 42 → launcher update → relaunch)
worked mechanically but exposed a false alarm: with `2026.8.19` still the newest stable (27 days
old), the nudge said "27 days old; an update is recommended", the update was a no-op, and the
relaunch showed the same nudge. Causes: (a) `is_update_recommended` applied the age heuristic even
when PyPI confirmed nothing newer (contradicting its "offline fallback" docstring; refines `04 §3`,
which sketched an *always-on* age banner); (b) a throttled launch forgot the last check's answer
(`latest=None` → age fallback); (c) a successful update left no durable record. Fix: PyPI's verdict
wins, with age only as the fallback offline or on nightly (PyPI's latest stable can't see nightly
pre-releases); the answer is cached as `last_check_latest`; a successful update (no-op included)
sets `last_update_utc`, quieting the startup nudge for 3 days before it may show again — this also
realizes `05 §5`'s "don't re-prompt for the same target". State schema → v2 (a v1 file re-checks
on the next launch).

### Pre-merge hardening (2026-09-15)

- **The launcher now really doesn't load yt-dlp.** Its docstring said so, but `import ytmd.launcher`
  ran `ytmd/__init__.py`, which imported the downloader → `yt_dlp` + native deps (`_brotli`,
  `Cryptodome`), and `update_engine` read the "before" version in-process — so the launcher held open
  the files pip replaces (`03 §4`'s "no file-in-use risk" didn't hold). Verified on pip 25.3 with a
  loaded `pycryptodomex` DLL: the upgrade completes but leaves a stray `~ryptodome` folder in
  `site-packages`. Fix: lazy `ytmd.YouTubeMediaDownloader` (PEP 562) + a lazy downloader import in
  the controller + a fresh-process "before" probe; a subprocess test asserts `ytmd.launcher` and
  `ytmd.cli` import without `yt_dlp`.
- **DoD #6 closed.** A frozen build's `update_engine` ran `<app>.exe -m pip …`, which just opened a
  second app window. Now `engine.can_self_update()` gates it: `update_engine` returns
  `FROZEN_UPDATE_NOTICE`, and the GUI shows that notice and skips the startup check.
- **Direction change — `clients.yaml` `engine.update_channel` removed** (it was inert). The touchpoint
  "give `update_channel` real effect" is superseded: the channel became a per-user choice in the
  out-of-repo state (Phase 2.1 / 3.2, `07 Q6`), and a second, tracked source of truth would conflict.
- **Docs synced** for Phases 2–3 and these fixes: `docs/` (usage, troubleshooting, configuration —
  incl. an engine-update-state reference — library, architecture, installation, index, contributing),
  `README.md`, `AGENTS.md`, `CLAUDE.md`.
- **DoD #3 verified live**, unattended, in a throwaway venv: the real launcher loop + real pip + the
  real `YouTubeDownloaderApp` (window withdrawn, dialogs logged). GUI on `2026.07.04` → notice "A newer
  download engine is available (yt-dlp 2026.8.19)" → update request → exit 42 → launcher (never loaded
  `yt_dlp`) upgraded `2026.07.04 -> 2026.08.19` → relaunched GUI (new PID) ran `2026.08.19`, reported
  the result once, showed no notice → exit 0. No git-tracked file changed; the user's real state file
  was untouched.

## ~~Frozen `.exe` story~~ — REMOVED (out of scope, `07 Q3`)

The frozen `.exe` is dropped from scope. The one *optional trivial* courtesy that survives: if the app
ever detects `sys.frozen`, show a one-line "this build can't self-update its engine — run from source"
message. Not a phase; a 3-line guard folded into Phase 1/2 if wanted.

## Phase 4 — Durable endgame (optional, later)

**Status: ⏸ deferred (2026-09-15) — not part of this branch.** 4.2 is warranted only if a fresh engine
(stable, then nightly) still leaves recurring PO-token 403s; none were seen as of 2026-09-15 (MP3 and
4K MP4 downloads succeed on `2026.8.19` with yt-dlp's default clients). 4.1's inert placeholder moves
with it rather than shipping an unused config section.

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
| `resilience/clients.yaml` | ~~Give `update_channel` real effect~~ (superseded: key removed, see Pre-merge hardening); reserve `po_token:` (deferred with Phase 4) |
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

**Status 2026-09-15: all met** (evidence: Post-Phase 3 fix + Pre-merge hardening above).

1. ✅ Proactive startup nudge + reactive 403 prompt both route into one update-and-restart flow.
2. ✅ Update honors a channel (stable default, nightly opt-in) and echoes before→after version.
3. ✅ Relaunch loads the new engine (verified live); refuses while a download is active.
4. ✅ No git-tracked file changes as part of a routine update.
5. ✅ `defaults.player_clients` stays `null`; no fragile client pin reintroduced.
6. ✅ (If ever run frozen) a one-line "can't self-update — run from source" notice; no crash, no broken
   button. *(Unit-tested at `update_engine`; the GUI guard wasn't exercised in a rebuilt `.exe`.)*

## Post-merge follow-ups (not blocking the merge)

| # | Item | Source |
|---|---|---|
| F1 | Suggest nightly after a 403 that an up-to-date stable engine didn't fix (`last_update_utc` / `last_check_latest` now make "stable is current" knowable) | `07 Q1` |
| F2 | Rollback: record `last_known_good_version` (never written today) and offer `pip install "yt-dlp[default]==<ver>"` | `04 §4`, `05 §3/§6` |
| F3 | Phase 4 — PO-token provider, only if PO-token 403s recur | Phase 4, `07 Q5` |
| F4 | Channel-aware "newer?" check for nightly (the PyPI JSON `releases` map already lists the `.dev0` builds) instead of the age heuristic | Implementation notes |
| F5 | Visible progress when updating via `ytmd-gui` (a gui-script: no console; `run_gui.bat` shows progress) | `04 §2` |
| F6 | Proxy for the GUI's startup check and the launcher's pip (only the CLI's `--proxy` reaches them today) | `05 §8` |
| F7 | Tell the user when the launcher's 3-cycle cap ends the loop (it exits quietly) | `05 §5` |
| F8 | Single-instance guard (deferred in Phase 3) | `05 §12` |
