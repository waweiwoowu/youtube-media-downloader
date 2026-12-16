# 04 — Implementation plan

Rules for every phase (`AGENTS.md` §10–§12):
- One concern per commit.
- Conventional Commits, no emojis, the message written to a file and committed with `git commit -F <file>`.
- A `CHANGELOG.md` entry for every code change.
- `docs/` kept true.
- The gate green before each commit:
  - `pytest`, `ruff check .` and `mypy src`, run through the venv;
  - `python scripts/check_guides.py` after a Markdown change.
- Each phase adds a short **As built** note under its section here, and updates this folder's row in
  `.tasks/analysis/README.md`.
- The owner merges, tags and publishes.

All decisions are made (`05`): G1–G8 on 2026-12-11, G9–G14 on 2026-12-16. G12 is `README_zh.md`.

| Phase | Branch | Lands as | Needs |
|---|---|---|---|
| A | `fix/engine-python-floor` | PR 1 | G3 |
| B | umbrella `feat/tags-and-compatible-mp4`, sub-branches `…-b1`, `…-b2` | PR 2 | A merged; G4, G5 |
| C | `refactor/final-cleanups` | PR 3 | B merged (both touch `downloader.py`, and C3 checks B1's tags) |
| D | `feat/windows-install-and-start` | PR 4 | C merged (D1, D4 and D5 touch `engine.py`, `downloader.py` and `gui/app.py`); G9–G11, G13, G14 |
| E | `docs/public-release` | PR 5 | A–D merged; the owner's screenshot; G12 |
| F | `release/v0.3.0`, then GitHub | PR 6, the tag, publishing, the archive | A–E merged; a few days of normal use; G1, G2, G6–G8 |

**Renumbered on 2026-12-11.** D is new: installing and starting on Windows. The old D (docs for the public) is now
E. The old E (the release) and F (publishing, archiving) are now one phase, F. A prompt such as "proceed with Phase
D" now means the Windows work.

---

## Phase A — the engine and Python (PR 1)

Start from `origin/main`: `git fetch`, then `git switch -c fix/engine-python-floor origin/main`. This plan folder and
its row in `.tasks/analysis/README.md` reach `main` before Phase A, through their own branch
(`docs/v0.3.0-final-release-plan`), so Phase A has no commit for them.

| # | Commit | Files |
|---|---|---|
| A1 | `build: require Python 3.11, as yt-dlp does` | `pyproject.toml`, `.github/workflows/ci.yml`, `.github/scripts/ci_plan.py` (docstring), `.claude/rules/ci.md`, `AGENTS.md` §2, `README.md`, `docs/installation.md`, `docs/contributing.md`, `docs/status.md` (the "CI" line only), `CHANGELOG.md` (`Changed`) |
| A2 | `fix(engine): say when newer engines need a newer Python` | `src/ytmd/resilience/engine.py`, `src/ytmd/resilience/engine_state.py` (the cached `requires_python`), `src/ytmd/controller.py` (`check_engine()`), the startup nudge and update action in `src/ytmd/gui/app.py`, `src/ytmd/launcher.py` if the update path needs it, `src/ytmd/cli.py` (`--check-engine`), `tests/unit/test_engine.py`, `test_engine_state.py`, `test_controller.py`, `test_cli.py`, `docs/troubleshooting.md`, `docs/usage.md`, `CHANGELOG.md` (`Fixed`) |
| A3 | `refactor(config): replace the inert min_version with a dependency floor` | `src/ytmd/resilience/clients.yaml`, `src/ytmd/resilience/config.py`, `pyproject.toml` (`yt-dlp[default]>=2026.10.26`), `tests/unit/test_config.py`, `docs/configuration.md`, `CHANGELOG.md` (`Removed`, `Changed`) |
| A4 | `chore(deps): refresh the lock file` | `requirements.lock`, `CHANGELOG.md` (`Changed`) |
| A5 | `docs(analysis): record Phase A` | this file's note; the index row |

- **Read first:** `.claude/rules/resilience.md`, because A2 touches `resilience/` and the launcher; `.claude/rules/gui.md`
  and `.claude/rules/ci.md`.
- **Gate:** the full gate locally on 3.14. The PR's CI runs 3.11 and 3.15, because `pyproject.toml` and `ci.yml`
  changed.
- **Done when:**
  - CI is green on 3.11 and 3.15;
  - a unit test shows the "needs a newer Python" text, both for `--check-engine` and for the GUI's notice;
  - `ytmd --check-engine` on the dev venv still reports normally.

**As built** (2026-12-16, `fix/engine-python-floor`: A1 `246e1d8`, A2 `649d5c1`, A3 `3dcfb78`, A4 `8584ab3`):
- **A1** as planned.
- **A2** as designed in `02` §1, with these choices:
  - `EngineStatus` gains `requires_python`, `python_too_old` and `python_notice` (show the notice now: always when
    forced, else once per release, remembered in the new state field `python_notice_for`).
  - `engine.python_blocks_update()` is the one pure rule that both `is_update_recommended()` and the controller use.
    A newest release that is already installed is never blocked.
  - The update actions call a new `controller.python_update_notice()`. It reads the cached check, with no network,
    and the GUI shows its text instead of exiting 42 or running pip. So the launcher needed no change. The CLI's
    `--update-engine` still runs pip; `--check-engine` adds `(needs Python >=3.11)` to its "Latest available" line.
  - The engine state's `schema_version` is now 3, so a v2 file loads with the requirement unknown and its next startup
    check runs at once, rather than up to a day later.
  - The nudge label wraps at 560 px, because the notice is long.
  - Docs beyond the plan's list: `architecture.md`, `library.md`, `configuration.md` (the two new state keys), and the
    resilience guide's map.
- **A3:** the whole `engine:` block left `clients.yaml`; its channel comment is in `docs/configuration.md`. Two
  changes beyond the plan: `docs/status.md` "Switches" was rewritten here rather than in Phase E, since the merged
  code would have made it false, and `.claude/rules/resilience.md` lost its two `min_version` mentions.
- **A4:** `pip-compile --upgrade`, pip-tools 7.7.0 in a scratch venv on Python 3.14.2. yt-dlp resolved to
  **2026.12.12**, which was released after the plan's 2026.12.6.
- **Verification:**
  - The gate on the dev venv (3.14.2, yt-dlp 2026.10.26): 244 passed, ruff and mypy clean, the guide check with 0
    failures.
  - The same gate in a scratch venv built from the new lock (yt-dlp 2026.12.12): 244 passed, `pip check` clean.
  - `ytmd --check-engine` on the dev venv reports normally: *"A newer download engine is available (yt-dlp
    2026.12.12)."*
  - The notice text is asserted for `--check-engine` (`test_cli.py`) and for the GUI's notice and update action
    (`test_controller.py`, through `EngineStatus.reason` and `python_update_notice()`).
  - **Not run:** CI on 3.11 and 3.15 (the PR's run). The GUI label and dialog weren't looked at by hand, because no
    test drives Tk and the dev venv's Python is new enough not to see them.

## Phase B — tags, cover art, compatible MP4 (PR 2)

**B1 (`…-b1`): tags and cover art**

| # | Commit | Files |
|---|---|---|
| B1.1 | `test: expect tags and cover art in MP3 and MP4` | `tests/unit/test_quality.py` and/or `test_download.py`: profiles with tags on and off, WAV untouched, the choice across ladder attempts; `tests/unit/test_convert.py`: a tagged MP3 with a cover → WAV |
| B1.2 | `feat: add tags and cover art to MP3 and MP4` | `src/ytmd/core/quality.py` (`QualitySelection.tags`, `quality_overlay`), `src/ytmd/core/formats.py` (the tag post-processors), `src/ytmd/downloader.py` (the optional `tags=` arguments), `src/ytmd/controller.py`, `src/ytmd/postprocess/convert.py` (`-vn` if needed), `AGENTS.md` §4 (the public argument list), `CHANGELOG.md` (`Added`) |
| B1.3 | `feat(gui): add the "Add tags and cover art" checkbox` | `src/ytmd/gui/app.py` |
| B1.4 | `feat(cli): add --no-tags` | `src/ytmd/cli.py`, `tests/unit/test_cli.py` |
| B1.5 | `docs: describe tags and cover art` | `docs/usage.md`, `docs/library.md`, `docs/architecture.md` |

**B2 (`…-b2`): compatible MP4 (H.264)**

| # | Commit | Files |
|---|---|---|
| B2.1 | `test: expect the compatible H.264 choice` | `tests/unit/test_quality.py` (options from mixed `avc1`/`av01` fixtures, the overlay's `format_sort`); a selector test beside `tests/unit/test_audio_selection.py`, with yt-dlp's real selector picking `avc1` when the choice is on and `av01` when it's off |
| B2.2 | `feat: add the "Compatible MP4 (H.264)" choice` | `src/ytmd/core/quality.py`, `src/ytmd/downloader.py` (`h264=`), `src/ytmd/controller.py`, `AGENTS.md` §4, `CHANGELOG.md` (`Added`) |
| B2.3 | `feat(gui,cli): offer the compatible choice` | `src/ytmd/gui/app.py`, `src/ytmd/cli.py` (`--h264`), `tests/unit/test_cli.py` |
| B2.4 | `docs: explain AV1 and the compatible choice` | `docs/usage.md`, `docs/library.md` |

Then `docs(analysis): record Phase B`.

- **Read first:** `AGENTS.md` §4 and §5, `.claude/rules/gui.md`, `.claude/rules/tests.md`.
- B1.1's conversion test needs a real ffmpeg and skips without one, like the existing one in `test_convert.py`. Run
  it on the development machine, where ffmpeg is installed, and say in the note that it ran.
- **The owner's check**, in the GUI on the umbrella:
  1. Download one MP3 and one MP4 with the defaults. A player shows the title and the cover.
  2. Download one MP4 with *Compatible*. `ffmpeg -i` shows `h264`.
  3. Download MP3 + WAV together. Both appear, and the WAV plays.
- **Done when:** the gate is green and the owner's check passes.

## Phase C — small clean-ups (PR 3)

| # | Commit | Files |
|---|---|---|
| C1 | `refactor(errors): raise typed errors for output and download failures` | `src/ytmd/errors.py`, `src/ytmd/downloader.py`, `tests/unit/test_errors.py`, `tests/unit/test_download.py`, `CHANGELOG.md` (`Changed`) |
| C2 | `fix(errors): decide 403 by HTTP status before message text` | `src/ytmd/errors.py`, `tests/unit/test_errors.py`, `CHANGELOG.md` (`Fixed`) |
| C3 | `test: add an opt-in network smoke test` | `tests/network/test_smoke.py`; `.claude/rules/tests.md` (its map and opening line name only `tests/unit/`) |
| C4 | `docs(analysis): record Phase C` | this file; the index row |

- **Read first:** `AGENTS.md` §5 (C2 changes how a 403 is recognized), `.claude/rules/tests.md`.
- **Done when:** the gate is green, and `pytest -m network` passes once on the development machine (record the
  output in the note).

## Phase D — one way to install and start on Windows (PR 4)

The designs are in `02` §4. Commit in this order: D1 first, so later commits don't edit build code about to go.

| # | Commit | Files |
|---|---|---|
| D1 | `build: drop the standalone .exe build` | delete `build.bat`, `scripts/build_exe.py`, `scripts/launch_gui.py`; `pyproject.toml` (the `build` extra), `.gitignore`, `src/ytmd/postprocess/ffmpeg.py`, `src/ytmd/postprocess/convert.py` (docstring), `src/ytmd/resilience/engine.py`, `src/ytmd/gui/app.py`, `scripts/fetch_ffmpeg.py` (docstring), `tests/unit/test_engine.py`, `AGENTS.md` §2, §7, §9, `.claude/rules/gui.md`, `resilience.md`, `.github/scripts/ci_plan.py` (the `*.ico` comment), `README.md`, the `docs/` pages in `01` F19, `docs/releasing.md` (step 9), `CHANGELOG.md` (`Removed`) |
| D2 | `fix(install): rebuild the environment when the answer is Y` | `install.bat`, `CHANGELOG.md` (`Fixed`) |
| D3 | `feat(install): check Python and fetch ffmpeg` | `install.bat`, `scripts/fetch_ffmpeg.py`, `tests/unit/test_fetch_ffmpeg.py`, `.github/scripts/ci_plan.py` (`TEST_INPUTS`), `AGENTS.md` §2, `docs/installation.md`, `docs/troubleshooting.md` (the ffmpeg section), `CHANGELOG.md` (`Changed`) |
| D4 | `feat(engine): install Deno with the app` | `pyproject.toml`, `src/ytmd/resilience/engine.py`, `src/ytmd/downloader.py` (`_get_js_runtimes()`), `tests/unit/test_engine.py`, `tests/unit/test_download.py` (the Deno path, with a temporary folder), `requirements.lock`, `README.md`, `docs/installation.md`, `docs/troubleshooting.md`, `docs/architecture.md`, `CHANGELOG.md` (`Added`) |
| D5 | `feat(launcher): start without a console window` | `git mv run_gui.bat start.bat`; `src/ytmd/launcher.py`, `src/ytmd/gui/app.py`, `tests/unit/test_launcher.py`, `install.bat` (its last line), `AGENTS.md` §2, `.claude/rules/gui.md`, `resilience.md`, `README.md`, `docs/architecture.md`, `installation.md`, `troubleshooting.md`, `usage.md`, `contributing.md`, `CHANGELOG.md` (`Changed`) |
| D6 | `docs(analysis): record Phase D` | this file's note; the index row |

- **Read first:** `AGENTS.md` §2, §3, §7 and §9; `.claude/rules/gui.md`, `resilience.md` (D1, D4 and D5 touch the
  engine and the launcher), `tests.md`, and `ci.md` (D1 and D3 edit the planner).
- **Gate:** the full gate locally. CI runs everything, because `pyproject.toml`, `requirements.lock` and the planner
  change.
- **The `.bat` files have no automated test.** A session can run D2's reproduction (`06` §9) against the new lines,
  and `install.bat`'s Python check on the dev venv. Everything else in them is the owner's check.
- **The owner's check**, on this PC, in the app's folder, on the branch:
  1. Rename `.venv` to `.venv.old`. Move `ffmpeg.exe` out of the folder. If `where ffmpeg` still finds one, step 2
     says it skips the download, which is also correct.
  2. Double-click `install.bat`. It builds the environment, downloads ffmpeg, and ends with *"Done. Start the app
     with start.bat."*
  3. Double-click `install.bat` again and press Y. It rebuilds the environment and skips ffmpeg.
  4. Double-click `start.bat`. The window opens, and no console window stays open.
  5. Download one MP3 and one MP4.
  6. Help → Update download engine. A message says the window will close and reopen; it does, within a minute or so.
  7. Open `%LOCALAPPDATA%\ytmd\logs\ytmd.log`. It holds this run's lines, and no warning about a missing JavaScript
     runtime.
  8. Delete `.venv.old`, and put `ffmpeg.exe` back if you want the old copy.
- **Done when:** the gate is green, D2's reproduction prints *"Removing existing virtual environment..."*, and the
  owner's check passes.

## Phase E — ready for the public (PR 5, docs only)

| # | Commit | Files |
|---|---|---|
| E1 | `docs(readme): present the final release` | `README.md` (`03` §4), `docs/images/gui.png` (the owner's screenshot) |
| E2 | `docs(readme): add a Traditional Chinese README` | `README_zh.md` (from `07`), `README.md` (the language line) |
| E3 | `docs: mark the project complete` | `docs/status.md`, `docs/contributing.md`, `docs/index.md` (one line) |
| E4 | `ci: describe the workflow for a public repository` | `.github/workflows/ci.yml` (header comment only) |
| E5 | `docs(analysis): close the design history` | `.tasks/analysis/README.md`: this folder's row brought up to date; "won't do" for 20260828 Phase 4, the 20261124 dry reads and the rows of `02` §6; one line on what the folders are |

- **Read first:** `.claude/rules/ci.md`, because E4 edits `ci.yml`; `07`, the Chinese draft.
- **E2:** copy `07`'s draft, then check each step, path and label against the merged code. The draft was written
  before Phase D was built.
- **CI:** the planner classes both `README.md` (the build reads it) and `ci.yml` as `full`, so this PR runs every
  check once. Keep all CI edits in this one PR. `README_zh.md` and the other files are Markdown, which starts no
  run.
- **The `paths` comment in `ci.yml` stays true:** a public repository can have branch protection, but no check is
  required, and the archive is two weeks away (`03` §5).
- **The owner's check:**
  1. Read both READMEs on GitHub's preview of the branch.
  2. **Optional, worth it:** the beginner's test. On another Windows account or PC, download the branch as a ZIP
     (Code → Download ZIP on the branch's page) and follow `README_zh.md` exactly. It is the only test of `01`
     F20, Windows' handling of downloaded `.bat` files.
- **Done when:** CI and the guide check pass, both READMEs read well on GitHub's preview, and every link resolves.

## Phase F — release, publish, archive (PR 6 and the owner)

1. **Soak test:** a few days of normal use after E is merged, about ten downloads across MP3, MP4 and WAV, started
   with `start.bat`, plus `pytest -m network`.
2. **The session** prepares `release/v0.3.0` exactly as in `docs/releasing.md` steps 1–5:
   - version `0.3.0` in both version files;
   - `CHANGELOG.md` cut, with a summary that says it is **the final release** and includes `0.3.0-alpha.2`;
   - the gate run;
   - the PR.
3. **The owner:**
   - merges;
   - tags the annotated `v0.3.0`;
   - attaches no `.exe` (G6).

   With G1 = C, the GitHub release is created on the **public** repository, in step 4.
4. **Publish (G1 = C):** the steps in `03` §2.
5. **The settings** in `03` §5.
6. **A last docs-only branch in the public repository:** `docs/status.md` "Hosts" and "Release" after publishing,
   and `.tasks/analysis/commit-map.txt` (`03` §2, step 6). A session may prepare it; the owner merges it.
7. **Two weeks later:** Settings → Archive (G7).

---

## What the owner does next

1. Commit this folder and its index row on `docs/v0.3.0-final-release-plan`, open the PR, and merge it once CI
   passes, so each phase's session finds the plan on `main`.
2. Run Phase A: `proceed with Phase A in .tasks/analysis/20261210_v0.3.0-final-release/04_implementation_plan.md`
3. Merge each PR after its CI passes, then prompt the next phase the same way (B, C, D, E).
4. At the end of Phase D, run the owner's check on this PC, about 15 minutes.
5. Take the GUI screenshot for Phase E (`docs/images/gui.png`, about 1000 px wide) once D is merged, so it shows
   B's choices.
6. Phase F: the soak test, the release, publishing, and the archive two weeks later.
