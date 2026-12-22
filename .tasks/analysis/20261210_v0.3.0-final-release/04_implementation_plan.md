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

**As built** (2026-12-17, umbrella `feat/tags-and-compatible-mp4`; B1 merged at `9596ff1`, B2 at `69160ba`):
- **The test commits are folded into their features:** B1.1 into B1.2 (`ae94111`), B2.1 into B2.2 (`259fae3`). A
  tests-only commit would have been red, against the gate-green rule above (`AGENTS.md` §12). The tests were written
  first and seen failing. The rest as planned: B1.3 `e5abadf`, B1.4 `607b2b2`, B1.5 `1f82ed8`, B2.3 `e5f7a9e`, B2.4
  `17a5787`. One commit on the umbrella, `83f1471`, says the tags include chapters (see below).
- **B1:**
  - The tag steps are exactly what yt-dlp's `--embed-metadata --embed-thumbnail --convert-thumbnails jpg` add
    (`TAG_POSTPROCESSORS` in `core/formats.py`). Profiles gain `taggable` (MP3, MP4). A `None` selection now means
    the defaults, tags included.
  - **Beyond the plan:** the MP4 profile's `postprocessor_args` became a dict keyed to `merger+ffmpeg` and
    `videoconvertor+ffmpeg`. As a list, yt-dlp hands them to every ffmpeg step: the thumbnail conversion would have
    run with `-c:v copy`, and the tag step would have encoded the AAC track a second time. A test resolves the
    arguments with yt-dlp's own lookup for each post-processor.
  - No ffprobe: the MP3's cover goes in through ffmpeg, the MP4's through mutagen (`AGENTS.md` §7 holds).
  - **`-vn` wasn't needed:** ffmpeg 8.1.1 maps only the audio of an MP3 with a cover into the WAV. A new
    real-ffmpeg test pins it. Both real-ffmpeg tests in `test_convert.py` **ran** (no skips), on the local
    `ffmpeg.exe`.
  - The checkbox sits on a second line under the formats, so the window keeps its width (487 px, measured
    headlessly).
  - yt-dlp's metadata step also writes the video's chapters. The docs say so.
  - The "Topic" artist limit is documented from `02` §2, not re-measured.
- **B2:**
  - **`06` §8's open point is measured.** `yt-dlp -F` on a 4K HDR video (`LXb3EKWsInQ`, 2026-12-17, yt-dlp
    2026.12.12): H.264 stops at 1080p60, and the default picks AV1 at every resolution. `test_video_selection.py`
    is built from that probe, cut down to one stream per codec at four resolutions.
  - **Beyond the plan's "the `avc1` streams":** without H.264, `vcodec:h264` doesn't fall back to the default pick.
    yt-dlp then ranks H.265, VP9, VP9.2, and AV1 last. `core/quality.py` mirrors that ranking, so the codec it names
    is the one downloaded. The selection test checks eight scenarios against yt-dlp's real `FormatSorter` (with
    YouTube's sort fields) and the packaged selector, and checks that the offered option has the picked stream's
    height, codec and size.
  - `VideoQuality.codec`, `QualityOptions.videos(h264=)` and `video_for(..., h264=)`. The GUI's checkbox, also on
    its own line, refills the resolution list. The summary line says `MP4 video: AV1` or `H.264`. The CLI's
    extract-only table gains a codec column, and a `Compatible (H.264; --h264)` list when it differs.
  - **Beyond the plan's file list:** `.claude/rules/tests.md` (the new test in the map); `.claude/rules/resilience.md`
    (the selector rule now names both selection tests); `docs/architecture.md` in B2.4.
- **Verification:**
  - The gate on the umbrella (dev venv, Python 3.14.2, yt-dlp 2026.12.12): 293 passed with no skips; ruff and mypy
    clean; the guide check had 0 failures. The launch set (`CLAUDE.md` + `AGENTS.md`) is 14,278 characters, 1,778
    over its budget (reported, not failed); §4's new arguments added about 140.
  - **A real download** through the CLI, on the umbrella, of `jNQXAC9IVRw` (19 s) with `--mp3 --wav --mp4 --h264`:
    - the MP3 has the title, artist, date and address tags, the chapters, and a 480×360 JPEG cover;
    - the WAV holds the audio alone;
    - the MP4 holds H.264 video, one AAC track at 191 kb/s (a single encode), the tags and the cover.
  - The GUI was exercised headlessly: the selection it builds, the list refill on the compatible toggle, the
    summary line, the checkbox states and the window width.
  - **Not run:**
    - CI (the PR's run).
    - The owner's check in the GUI.
    - A compatible download of a video that also has AV1. `jNQXAC9IVRw` offers only H.264, so that case rests on
      the selection test.
- **For Phase C:** yt-dlp's test video `BaW_jenozKc`, which C3 planned to use, answered *"This video is
  unavailable"* on 2026-12-17. `jNQXAC9IVRw` worked, and it has chapters and a thumbnail.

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

**As built** (2026-12-17, `refactor/final-cleanups`: C1 `42645fe`, C2 `3b39140`, C3 `92e6a60`):
- **C1** as designed in `02` §3. `OutputDirectoryError` and `DownloadFailedError` keep the old messages. The GUI
  catches `Exception` and the CLI lets errors through, so neither front-end changed. **Beyond the plan's file
  list:** `docs/architecture.md` (the hierarchy) and `docs/library.md` (the import, the list, and the sentence that
  promised "a generic `Exception`"). `AGENTS.md` §4's list was left as it is: it names the types to branch on, not
  every type, and the launch set is already over its budget.
- **C2:** `errors._http_status()` reads `status`, then `code`, as an int from 100 to 599. `is_forbidden()` answers
  from the first link in the cause chain that has one. A real 403 arrives as `DownloadError` → `ExtractorError` →
  `HTTPError(status=403)` (checked on yt-dlp 2026.12.12), which `_cause_chain` already walked. `ForbiddenError`'s
  class `status = 403` counts too. The tests build that chain with yt-dlp's own classes: a 403 → yes; a 404 that
  says "403" and a 429 that says "Forbidden" → no; urllib's `code` 403 and 404; the text-only cases unchanged.
  The probe's comment and `docs/architecture.md` describe the new order.
- **C3:** `tests/network/test_smoke.py` downloads **`jNQXAC9IVRw`**, not `BaW_jenozKc`, which is unavailable (Phase
  B's note). It checks the path, a non-empty file, a `TIT2` title and an `APIC` cover (mutagen), and skips without
  ffmpeg. **Beyond the plan:** `docs/contributing.md` names it, as the release check.
- **Verification:**
  - The gate on the branch (dev venv, Python 3.14.2, yt-dlp 2026.12.12): 308 passed, 1 deselected; ruff and mypy
    clean; the guide check had 0 failures.
  - `pytest -m network`, on the development machine with the local `ffmpeg.exe`:
    `tests/network/test_smoke.py::test_mp3_download_has_audio_a_title_tag_and_a_cover PASSED`,
    *1 passed, 308 deselected in 7.20s*.
  - Each new test was seen failing before its change (C1: the import; C2: four of the new cases).
  - **Not run:** CI (the PR's run). The planner, given the branch's files, plans ruff on the five changed Python
    files, mypy and pytest, on the PR Pythons (3.11 and 3.15).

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

**As built** (2026-12-17, `feat/windows-install-and-start`: D1 `7601eb8`, D2 `656244e`, D3 `9cfcb9a`, D4 `44ca82b`,
D5 `66d5d69`):
- **D1** as designed in `02` §4. The plan's `git grep` check finds only the new "No standalone `.exe`" wording.
  **Beyond the plan:**
  - `docs/status.md`: "Standalone `.exe`" became "No standalone `.exe`", and the owner's optional `.exe` step went,
    since the merged code makes both false (as A3 did with "Switches").
  - `docs/contributing.md` is now titled "Contributing", and the README and `docs/index.md` call it that.
  - `docs/architecture.md`'s `scripts/` line now names `check_guides.py`.
  - The icon path is a module constant in `gui/app.py`, computed from `__file__` the way `ffmpeg.py` finds the root.
- **D2** as designed. `06` §9's reproduction against the fixed lines, run on 2026-12-17 (`rmdir` swapped for an
  `echo`), from outside the folder, so it also tests `cd /d "%~dp0"`:
  - answer Y: *"Recreate it [Y,N]?Y"*, *"Removing existing virtual environment..."*, `WOULD-RECREATE`, `REACHED-END`;
  - answer N: *"Installation cancelled."*
- **D3** as designed, with these choices:
  - The Python check comes before the "recreate" question, so a too-old Python never removes a working environment.
    It was run three ways: with the dev venv's 3.14 it passes; with no Python on `PATH` it prints the one line and
    exits 1; the test itself, given `(3, 10, 12)`, exits 1.
  - `fetch_ffmpeg.py` uses the app's own `find_ffmpeg()` (adding `src/` to the path when the package isn't
    installed), prints a percentage while it downloads, and writes `ffmpeg.exe` through a `.part` file.
  - **A real download, 2026-12-17:** gyan.dev answered **503** again, and the mirror served FFmpeg 9.1's
    `essentials_build.zip`; the extracted `ffmpeg.exe` was 110,590,976 bytes. The skip path ran on this machine
    (*"ffmpeg found at …\ffmpeg.exe; nothing to download."*).
  - **Beyond the plan's file list:** `.claude/rules/tests.md` (the new test in the map), the `ci_plan.py` docstring,
    `docs/contributing.md`'s CI table (`TEST_INPUTS`), and the README's quick-path line.
- **D4** as designed, with these choices:
  - The pip package function is public, `engine.engine_package(machine=None)`. `pyproject.toml`'s comment on
    `yt-dlp-ejs` now says what it is: the challenge-solver scripts, not a runtime.
  - **The lock:** `pip-compile --output-file=requirements.lock --strip-extras pyproject.toml` (the lock's own
    command, **without** A4's `--upgrade`, so only `deno==2.9.9` was added), pip-tools 7.7.0, Python 3.14.2.
    **A pip-tools quirk:** it writes the first yt-dlp line's marker onto the pin,
    `yt-dlp==2026.12.12 ; platform_machine != "ARM64"`. So on Windows on ARM the lock alone installs no yt-dlp.
    `docs/installation.md` says to use `pip install -e .` there. The lock wasn't hand-edited.
  - **Checked in a fresh venv built from the lock**, not activated: `pip check` clean, `deno.exe` (101,419,296
    bytes) beside `python.exe`, and yt-dlp's verbose probe of `jNQXAC9IVRw` reported `JS runtimes: deno-2.9.9,
    node-24.22.2` and *"Solving JS challenges using deno"*, running the venv's `deno.exe`. pytest (320 passed) and
    `pytest -m network` (1 passed) ran there too.
  - **Beyond the plan's file list:** `docs/configuration.md` and `docs/library.md` (the requirement an update
    installs), and the troubleshooting page's `pip install -U` line.
- **D5** as designed, with these choices:
  - `launcher.log_path()` is `engine_state.state_dir() / "logs" / "ytmd.log"`. When another instance still holds
    the log, it is appended to rather than rotated.
  - The GUI child gets `PYTHONIOENCODING=utf-8` and `PYTHONUNBUFFERED=1` when it writes to the log, so the file has
    one encoding and loses nothing on a crash.
  - An exception in the launcher itself is logged and treated as a crash (exit 1, the message box).
  - **Checked under a real detached `pythonw`** (`Start-Process`), with a stand-in child that prints, logs
    Traditional Chinese text and exits 3: `sys.stdout` was `None`, and the log held the launcher's line, the
    child's stdout and its log line intact. The crash message was called with the log's path; it was patched,
    so no dialog opened. `start.bat`'s "not installed" branch was run in an empty folder.
  - **Beyond the plan's file list:** `docs/troubleshooting.md` gained *"The app doesn't open"* and the log's place in
    *"Reading the logs"*; `docs/usage.md`'s *Logging* section names the log file.
- **Verification:**
  - The gate on the branch (dev venv, Python 3.14.2, yt-dlp 2026.12.12): 327 passed, 1 deselected; ruff and mypy
    clean; the guide check had 0 failures. Its notes rose from 87 to 95, all in `.tasks/`: history that links the
    deleted build files. The launch set is 14,059 characters, 1,559 over its budget (reported, not failed).
  - **Not run:**
    - CI (the PR's run; everything runs, because `pyproject.toml`, `requirements.lock` and the planner changed);
    - the owner's check above, which is the only run of the real window under `start.bat`, of the real crash
      dialog, and of an update from the GUI under `pythonw`;
    - anything on Windows on ARM: the `ARM64` marker and `engine_package("ARM64")` rest on Python's documentation
      and the tests (`06` §10).
- **After the PR** (recorded on 2026-12-18 by Phase E's session): PR #30's CI run passed, and it merged on
  2026-12-17 as `aa78be9`, whose push run passed too. **The owner's check passed** on this PC on 2026-12-17:
  - Steps 1–3: `install.bat` built the environment on Python 3.12.10 with Deno 2.9.9. gyan.dev answered 503, so
    ffmpeg came from the GitHub mirror. The second run, with Y, rebuilt it and skipped ffmpeg.
  - Steps 4–5: `start.bat` opened the window with no console; an MP3 and an MP4 downloaded.
  - Steps 6–7: the update's message came first, then the window closed and reopened ("already up to date",
    yt-dlp 2026.12.12). The logs held both runs (`ytmd.log.1` the downloads, rotated by the second start;
    `ytmd.log` the update and relaunch), with *"Solving JS challenges using deno"* and no runtime warning.
  - Step 8: `.venv.old` deleted.
  - **Seen, not changed:** the log holds every yt-dlp `[download]` progress line; *Download Complete* appears
    while the status line still says *"Processing..."*. The rebuilt `.venv` has the app only, as designed, so the
    dev tools and pre-commit were installed again (`pip install -e ".[dev]" pre-commit`).
  - The crash dialog was not seen on the real window; it was checked only with a stand-in child (D5 above).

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

**As built** (2026-12-18, `docs/public-release`: E1 `08d238a`, E2 `243c36a`, E3 `eeb3a9e`, E4 `ba43a30`, E5 the
commit that adds this note):
- **E1** as designed in `03` §4, with these choices:
  - **`.gitignore`:** its `images/` rule, from `v0.1.0`, matched a folder of that name anywhere, so it hid the
    screenshot. It now reads `/images/` (the root only; no such folder exists). Not in the plan's file list.
  - The language line moved to E2, so that E1 links nothing that doesn't exist yet.
  - The old *Installation*, *Usage* and *403* sections became one short *"Other systems, and the command line"*
    block under the quick start, linking the guides. The 403 steps are in the features and in Troubleshooting.
  - The credits name yt-dlp-ejs's license as installed: Unlicense, with MIT and ISC parts.
  - The screenshot is the owner's, 978 × 944, taken from the window on `main` after Phase D.
- **E2:** `07`'s draft, copied, then checked against the merged code. Changed: the H.264 checkbox is *Compatible
  (H.264, up to 1080p)*, and the channels are *Stable (default)* and *Nightly (latest fixes)*. Checked and kept:
  *Add tags and cover art*, the other labels, `install.bat`'s last line and *Recreate it [Y,N]?*, the default
  `downloads` folder (`start.bat` runs in the app's folder), the log path, the crash and update messages, and the
  ffmpeg size (the mirror's 9.1 essentials ZIP is 119,467,219 bytes).
- **E3:** `docs/status.md` describes today and the plan for after the release; Phase F rewrites *Release* and
  *Hosts* once it's done. Its *Never built* list is `02` §6.
- **E4:** comments only, as planned. The same text in `docs/contributing.md`'s CI section and
  `.claude/rules/ci.md` changed with it, beyond the plan's file list, so the three agree. `ci_plan.py`'s
  "a billed minute" stays: true until publishing, and editing it adds nothing.
- **E5:** as planned, plus Phase D's record of the owner's check (above).
- **Verification:** the gate before E4 (dev venv, Python 3.12.10): 327 passed, 1 deselected; ruff and mypy clean.
  The guide check passed at every commit, with 0 failures and the same 95 notes in `.tasks/` history. `ci.yml`
  still parses, and its diff changes comment lines only.
  - **Not run:** CI (the PR's run; everything runs, because `README.md` and `ci.yml` changed); both READMEs on
    GitHub's preview; the beginner's test on another account or PC.
  - **Not verified here:** what python.org's install manager asks on its first run, and the traditional
    installer's *Add python.exe to PATH* label (`06` §10). With the manager and no Python yet, `install.bat`'s
    first `python` call installs one (`automatic_install`) while its output is hidden, so that window may stay
    silent for a while; the beginner's test shows whether `README_zh.md` needs a line about it.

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

**As built, steps 1–2** (2026-12-22, `release/v0.3.0`: `668c4c5`, and the commit that adds this note):
- **Step 1:** E was merged on 2026-12-18 (PR #31; its CI run and the `main` push run passed). The owner used the
  app from then until 2026-12-22, then ran `pytest -m network`: 1 passed, 327 deselected (6.83 s). The downloads
  themselves were the owner's and aren't recorded here.
- **Step 2:** `chore(release): v0.3.0`:
  - both version files `0.3.0a2` → `0.3.0`;
  - `CHANGELOG.md` cut as `## [0.3.0] - 2026-12-22`, whose summary says it is the final release and includes
    `0.3.0-alpha.2`, with the compare links `v0.3.0-alpha.2...v0.3.0` and `v0.3.0...HEAD`;
  - one stray blank line inside its *Added* group removed. No entry changed.

  The second commit brings `docs/status.md`'s *Release* and *Next* up to date, plus this note and the status
  lines.
- **Verification:** the gate (dev venv, Python 3.12.10): 327 passed, 1 deselected; ruff and mypy clean; the guide
  check passed with 0 failures and the same 95 notes. **Not run:** the PR's CI run, which runs every check
  because `pyproject.toml` changed.
- **Found for step 4:** `git filter-repo` isn't installed on the development machine (2026-12-22).
- **Left, the owner's:** steps 3–7.

**As built, steps 3–6** (2026-12-22, `docs/status-after-publishing` on the public repository: two commits, and the
one that adds this note). Steps 3–5 were the owner's; the session read their result:
- **Step 3:** PR #32 (private) merged as `35c82cb`, tagged with the annotated `v0.3.0`. Ids are the public
  repository's from here on: `.tasks/analysis/commit-map.txt` traces the older ones.
- **Step 4 (`03` §2):**
  - the public repository was created on 2026-12-22;
  - its history has no `ffmpeg.exe`, one no-reply identity and all six tags;
  - the map covers every one of its 193 commits;
  - the `v0.3.0` GitHub release was published there the same day, marked Latest, with no uploaded asset;
  - the private repository is renamed `youtube-media-downloader-private` and archived.
- **Step 5 (`03` §5):** as planned. The description, the six topics, issues, wiki, projects and discussions off,
  secret scanning, push protection and Dependabot alerts on, no ruleset. Two things `03` §5 doesn't list:
  - Dependabot security updates are off;
  - the merge settings are GitHub's defaults: squash and rebase allowed, head branches kept after merge. The
    private repository allowed merge commits only and deleted head branches.

  Both are the owner's to change or keep. No `CI` run has happened on the public repository yet.
- **Step 6:**
  - `docs(analysis): add the map of rewritten commit ids`: filter-repo's map, unchanged, under a two-line header;
  - `docs(status): record the release and the public repository`: *Release* and *Hosts*, plus the *Gates* line
    and *Next* they made wrong;
  - this note, the index row and a line on the map in `.tasks/analysis/README.md`, and the overview's status.
- **Verification:** the guide check, 0 failures and the same 95 notes. **Not run:** pytest, ruff and mypy. The
  branch is docs-only, and the fresh clone's venv holds the app only, with no dev tools and no pre-commit hook.
  The PR starts no CI run (`.tasks/**` and `**/*.md` are excluded).
- **Left, the owner's:** merging this branch (the public repository's first PR), then step 7.

**As built, the identity fix** (2026-12-22, `docs/record-identity-fix`). The owner merged step 6's branch as the
public repository's PR #1. Its three commits had been made with the owner's global git e-mail, then a personal
address, and they reached `main` through the merge. Every other commit, GitHub's merges included, uses the no-reply
address. A rewrite in place couldn't remove them: GitHub keeps a merged PR's refs read-only (`03` §2, column B). So
the public repository was re-created from a corrected copy, the way G1 made it (`03` §2, option C). The repository
had 0 forks, 0 stars and only `main`, and the archive date stays about 2027-01-05.
- **The session's copy:** a bare clone (not `--mirror`) of the public repository, rewritten by
  `git filter-repo --mailmap` with G1's mailmap. The check:
  - every author and committer is the no-reply identity (361) or GitHub's (33);
  - `35c82cb`, the 193 commits before it and all six tags (their tag objects too) kept their ids. Only the four
    commits after `35c82cb` changed: the mailmap also maps the no-reply address to one name, so the merge's author
    name, then the GitHub display name, became that name, like every other merge's;
  - the new `main`'s tree is identical to the old one's;
  - the only refs are `refs/heads/main` and the six tags, and no commit contains `ffmpeg.exe`;
  - the personal address is in no identity, commit or tag message, or file of any commit.
- **The owner:** turned on Settings → Emails → "Block command line pushes that expose my email" (with "Keep my
  email addresses private") before pushing. Then the owner:
  - deleted the public repository and created it again, empty, with the same name and description;
  - pushed `main` and the six tags;
  - re-created the `v0.3.0` release from its saved notes, with no asset, marked Latest;
  - re-applied `03` §5;
  - set the merge settings to match `AGENTS.md` §12: merge commits only, and head branches deleted on merge;
  - re-synced this clone.

  git's global `user.email` is now the no-reply address.
- **The ids** (also in [`commit-map-identity-fix.txt`](../commit-map-identity-fix.txt)):

  | Commit | Old | New |
  |---|---|---|
  | `docs(analysis): add the map of rewritten commit ids` | `18441ca` | `33b0607` |
  | `docs(status): record the release and the public repository` | `126054b` | `0c47321` |
  | `docs(analysis): record Phase F steps 3-6` | `cfbbace` | `aec1626` |
  | `Merge pull request #1 …` | `97a5391` | `458096b` |

- **The session read the result on GitHub:**
  - `main` at `458096b`, with the same identities as the copy;
  - the six tags, with `v0.3.0` on `35c82cb`;
  - no `refs/pull/` and no pull requests, and the four old ids answer "No commit found";
  - the settings in `docs/status.md` (Hosts);
  - no `CI` run, only Dependabot and the dependency graph.

  With the owner's leave for one `gh api` read, the session also read the release: `v0.3.0`, published
  (05:40:46Z), not a draft or a pre-release, no asset, marked Latest. Its body isn't byte-identical to the notes
  file the owner saved before the deletion: that file starts with a blank line and ends with two newlines, which
  GitHub trims. The release page, which the owner sent, matches the file otherwise: the same summary, the same four
  sections with 3, 6, 5 and 2 entries, and the same "Full changelog" link; only GitHub's two source archives under
  Assets.
- **Verification:** the guide check. **Not run:** pytest, ruff and mypy: the branch is docs-only, and the venv has no
  dev tools. The PR starts no CI run.
- **Left, the owner's:** merging this branch, then step 7.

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
