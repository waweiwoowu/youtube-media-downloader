# 05 — Action plan (sequenced, risk-rated)

A concrete order of operations. The guiding constraint: **there are no tests yet**, so build the net before the structural moves, and keep the app runnable at every step. This is a single-dev desktop app with no production data — there's no flag day, just "don't break your own tool mid-refactor."

Legend — **Effort:** S < ~½ day · M ~1–2 days · L > 2 days. **Risk:** chance of breaking working behavior.

---

## Phase 0 — Safety net + cheap bug fixes (do first)

| # | Task | Effort | Risk | Ref |
|---|------|:------:|:----:|-----|
| 0.1 | Add `pyproject.toml` dev tooling (pytest/ruff/mypy) and a `tests/` skeleton; get `pytest` running green on an empty suite | S | none | `04 §1,4,5` |
| 0.2 | Characterization tests around the **pure** logic *as it exists today* (URL stripping, title sanitize, format availability, error-message map) — lock current behavior before moving it | M | none | `04 §4` |
| 0.3 | Fix `cookies-from-browser` → `cookiesfrombrowser=(browser, None, None, None)`; verify against installed yt-dlp | S | low | `01 §3.1`, `03 §4` |
| 0.4 | Remove the dead `use_incognito` flag (or wire it to something real) | S | low | `01 §3.2` |
| 0.5 | Fix duplicate `"Video unavailable"` dict key | S | none | `01 §3.4` |
| 0.6 | Move `logging.basicConfig` out of `__init__`; library uses `getLogger(__name__)` only, entry points configure logging | S | low | `01 §2.4` |

Rationale: 0.2 is the net that makes every later "behavior preserved" claim checkable; 0.3–0.6 are isolated, verifiable wins that don't depend on the restructure. After Phase 0 the app still has the old shape but the worst bugs are gone and there's a test harness.

---

## Phase 1 — Package it (`src/ytmd/`), no logic changes yet

| # | Task | Effort | Risk | Ref |
|---|------|:------:|:----:|-----|
| 1.1 | Create `src/ytmd/` + `pyproject.toml` (metadata, deps, entry points); move the two modules in **as-is** under the package (`ytmd/legacy_*` or straight in) | M | low | `02 §1`, `04 §1` |
| 1.2 | Replace UTF-16 `requirements.txt` with `pyproject` direct deps + a UTF-8 lock; move pyinstaller to a `build` extra | S | low | `04 §2` |
| 1.3 | `git rm --cached ffmpeg.exe`; add `scripts/fetch_ffmpeg.py` / document system ffmpeg; gitignore the binary | S | low | `04 §3` |
| 1.4 | `python -m ytmd` and `ytmd`/`ytmd-gui` entry points run the existing code unchanged | S | low | `02 §1`, `04 §1` |

Each step keeps the app fully working — this phase only changes *where files live and how they're installed*, not what they do. Validate by running the GUI after each.

---

## Phase 2 — Dissolve the god class (behavior-preserving)

| # | Task | Effort | Risk | Ref |
|---|------|:------:|:----:|-----|
| 2.1 | Extract pure units: `core/url.py`, `core/formats.py`, `resilience/headers.py`, `core/__sanitize`; point the class at them; tests from 0.2 still green | M | low | `02 §3`, `02 §4` |
| 2.2 | Introduce `errors.py` typed hierarchy + a `classify()` adapter; replace `"403" in str(e)` checks with `except ForbiddenError` | M | med | `02 §3.4`, `01 §2.3` |
| 2.3 | Collapse the 6 download methods into one `_download(profile)` + a `FormatProfile` table; keep `download_audio_mp3/wav`/`download_video_mp4` as thin wrappers | M | med | `02 §3.2`, `01 §2.1` |
| 2.4 | Make extraction lazy (`probe()` / on-first-use) so construction does no I/O | M | med | `01 §2.2`, `02 §3.1` |
| 2.5 | Move conversion to `postprocess/convert.py`; centralize ffmpeg discovery in `postprocess/ffmpeg.py` | S | low | `02 §3.5`, `04 §3` |

This is the biggest structural win and the riskiest — it's gated by Phase 0's tests. Keep the public API (`02 §5`) stable so `youtube_gui.py` keeps importing the same names.

---

## Phase 3 — The resilience layer (pays down the 403 tax)

| # | Task | Effort | Risk | Ref |
|---|------|:------:|:----:|-----|
| 3.1 | `resilience/clients.yaml` — externalize player-clients, format selectors, UA pool, and the fallback ladder | M | low | `03 §3.1` |
| 3.2 | `resilience/policy.py` — ordered, **pure-overlay** ladder driven by the YAML; stop-on-non-403; structured per-attempt logging | M | med | `03 §3.2-3.3`, `01 §3.3` |
| 3.3 | `resilience/strategies.py` — pure attempt builders (correct cookie tuple, player-client args, proxy); no `self` mutation | M | med | `03 §4`, `01 §3.3` |
| 3.4 | Default to yt-dlp's own headers; make the UA override opt-in via YAML | S | low | `03 §5` |
| 3.5 | `--update-engine` (CLI + GUI menu) running `yt-dlp -U`; on ladder-exhaustion, surface "update the engine" guidance | M | low | `03 §6` |
| 3.6 | Policy unit tests: ladder order, stop-on-non-403, cookie-tuple correctness (inject a fake `attempt`) | M | none | `04 §4` |

After this phase, "YouTube changed something" is handled by **bump yt-dlp + edit `clients.yaml`**, not by editing a monolith (`03 §7`). This is the phase that addresses the user's stated recurring pain directly.

---

## Phase 4 — Decouple the GUI + real CLI

| # | Task | Effort | Risk | Ref |
|---|------|:------:|:----:|-----|
| 4.1 | `gui/controller.py` owns threading + progress + core calls; `gui/app.py` becomes view-only | M | med | `02 §3.5`, `01 §5` |
| 4.2 | Promote the `__main__` smoke block into a real `cli/main.py` (`ytmd <url> --mp3/--wav/--mp4 -o DIR`) | M | low | `02 §4`, `01 §4` |
| 4.3 | GUI and CLI both drive the same controller/core; ffmpeg bootstrap no longer duplicated in the GUI | S | low | `01 §5` |

---

## Phase 5 — Tooling, CI, docs

| # | Task | Effort | Risk | Ref |
|---|------|:------:|:----:|-----|
| 5.1 | `.github/workflows/ci.yml`: install → ruff → mypy → `pytest -m "not network"`, matrix 3.9–3.13 | S | none | `04 §5` |
| 5.2 | `.pre-commit-config.yaml` (ruff + mypy) | S | none | `04 §5` |
| 5.3 | `scripts/build_exe.py` replacing `build.bat` logic; keep a one-line `.bat` shim | S | low | `04 §6` |
| 5.4 | Update README (install via `pip install .`, fix the requirements section, cross-platform run via `ytmd`/`ytmd-gui`); add `LICENSE`; cut `v0.2.0` in CHANGELOG; fix the `yourusername` link | S | none | `04 §2,7` |
| 5.5 | Keep `AGENTS.md` / `CLAUDE.md` in sync with the new layout once it lands | S | none | this pass |

---

## Dependency graph (what blocks what)

```
Phase 0 (tests + cheap fixes) ──► everything below (the safety net)

1.1 package ─► 1.2 deps ─► 1.4 entry points
1.3 ffmpeg-out (independent)

2.1 pure units ─► 2.2 typed errors ─► 2.3 collapse downloads ─► 2.4 lazy probe ─► 2.5 postprocess
        (each gated by Phase 0 tests)

3.1 clients.yaml ─► 3.2 policy engine ─► 3.3 strategies ─► 3.5 update-engine
                                      └─► 3.6 policy tests
   (3.x depends on 2.2 typed ForbiddenError)

4.1 controller ─► 4.2 CLI ─► 4.3 shared engine   (depends on 2.x)

5.x tooling/CI/docs ── can start any time; 5.1 most useful once Phase 0 lands
```

---

## Minimum viable slice (if only a weekend)

If the full plan is too much at once, the highest value-per-effort cut is: **Phase 0 entirely** (net + the silent cookie bug + the global-logging side effect) **+ Phase 3.1–3.2** (externalize the volatile knobs and the ladder into YAML). That alone converts the next 403 from "edit a 635-line class and rebuild" into "bump yt-dlp and edit a YAML file" — which is the actual problem the user wants solved — without yet paying for the full structural reorg.
