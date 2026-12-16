# 02 — The changes, designed

Each change follows `AGENTS.md`:
- tests first where behavior changes;
- a `CHANGELOG.md` entry under `[Unreleased]` for every code change (§11);
- `docs/` updated in the same branch (§1);
- the public API kept stable, with new arguments optional (§4).

## 1. Phase A — the engine and Python

### A1. Python 3.11 is the floor (F1)

| File | Change |
|---|---|
| `pyproject.toml` | `requires-python = ">=3.11"`; ruff `target-version = "py311"`; the `yt-dlp-ejs` comment now says the floor comes from yt-dlp itself (3.11 since 2026.10.26) |
| `.github/workflows/ci.yml` | `PYTHONS_CHECK`: 3.11 and 3.15; `PYTHONS_FULL`: 3.11–3.15. 3.15 is what python.org's install manager gives new users (`01` F21); every runtime dependency has 3.15 wheels |
| `.github/scripts/ci_plan.py` | Docstring: "valid on Python 3.11+" |
| `.claude/rules/ci.md` | The planner "stays valid on Python 3.11" |
| `AGENTS.md` §2 | "**Python 3.11 is the floor.** Check: `requires-python`; CI tests 3.11. Why: yt-dlp 2026.10.26 and later require it." |
| `README.md`, `docs/installation.md`, `docs/contributing.md` | 3.11+; the CI ranges |
| `docs/status.md` | The "CI" line: 3.11 and 3.15 on PRs and `main`, 3.11–3.15 on tags. The line about the alpha.2 tag's run stays: it records what ran then |

**Changelog** (`Changed`): *Python 3.11 or newer is now required. yt-dlp needs it since 2026.10.26, and on 3.10 the
engine could no longer update.*

**Check:** the full gate locally, and CI on 3.11 and 3.15. The `ci.yml` change makes CI run everything.

### A2. The engine check knows when this Python is too old (F2)

- **`resilience/engine.py`:**
  - `latest_available()` also reads `info.requires_python` from the same PyPI answer.
  - It's exposed as a new `latest_release()` → `(version, requires_python)`. `latest_available()` keeps its signature
    for its callers and tests.
  - A pure helper, `python_satisfies(spec, version_info=sys.version_info)`, understands what yt-dlp publishes: `>=X.Y`,
    optionally with more comma-separated `>=`/`<` clauses. Anything else returns `None`, which means "assume yes", the
    same fail-open rule as today's offline check.
- **`is_update_recommended()`** gains an optional `python_ok: bool | None = None`. When it is `False`, no update is
  recommended, however old the engine is.
- **`controller.check_engine()`**, which the GUI's startup nudge and the CLI share, calls `latest_release()`. It
  caches `requires_python` next to `last_check_latest` in the engine state (`resilience/engine_state.py`), so a
  throttled launch reaches the same verdict. A state file written before this change, without the field, still loads
  and means "unknown", so the check fails open. `EngineStatus` carries the required Python for the message.
- **What the user sees:**
  - `ytmd --check-engine` prints: *"A newer engine (X) needs Python Y+; this is Python Z. Install a newer Python,
    then run install.bat again and answer Y to rebuild the environment."* That advice works only with D2's fix of
    `install.bat` (`01` F15); both ship in v0.3.0.
  - The startup nudge shows that notice once per engine version, instead of the update offer.
  - The update action, from the menu or the post-403 prompt, shows the same text instead of running pip.
- **Tests** (`tests/unit/test_engine.py`, `test_controller.py`, `test_engine_state.py`, `test_cli.py`):
  - the helper on `>=3.11` against 3.10, 3.11 and 3.14;
  - on `>=3.11,<4`, on `""` and on nonsense;
  - the recommendation with `python_ok=False`;
  - the `--check-engine` text.
- **Docs:** `docs/troubleshooting.md` gets a short "the engine needs a newer Python" entry; `docs/usage.md` shows the
  output.
- **Changelog** (`Fixed`): *When newer engines need a newer Python, the app says so instead of offering an update that
  changes nothing.*

### A3. `min_version` becomes the real dependency floor (F7)

- **Remove** `engine.min_version` from `clients.yaml` (the `engine:` block then holds only a comment; move that to
  `docs/configuration.md`), and the field and its parsing from `resilience/config.py`.
  - `load_config()` must keep ignoring unknown keys, so an old, hand-edited `clients.yaml` still loads.
- **Raise** pyproject's floor to `yt-dlp[default]>=2026.10.26`, the first release for Python 3.11+. pip enforces it at
  install, which is what `min_version` only described.
- **Tests:** `test_config.py` (the field is gone; an old YAML with the key still loads).
- **Docs:** `docs/configuration.md`; `docs/status.md` "Switches" in Phase E.
- **Changelog:** `Removed`, the inert key; `Changed`, the dependency floor.

### A4. A fresh lock file (F8)

`pip-compile --output-file=requirements.lock --strip-extras pyproject.toml`, as its header says, then the full gate.

**Changelog** (`Changed`): *Pinned dependencies refreshed (yt-dlp 2026.12.6, yt-dlp-ejs 0.9.0, …)*, with the
versions as resolved.

## 2. Phase B — two small features

### B1. Tags and cover art in MP3 and MP4 (F4)

- **What:** MP3 and MP4 get yt-dlp's standard metadata (title, artist or uploader, date, the video's address,
  description) and the thumbnail as cover art. These are the post-processors that yt-dlp's
  `--embed-metadata --embed-thumbnail --convert-thumbnails jpg` add.
  - WAV is unchanged, because its tag support is poor.
  - ffmpeg does the work. `mutagen` is already installed through `yt-dlp[default]`.
- **How:** a user choice, carried like the quality choice. It's a `tags: bool = True` field on `QualitySelection`,
  applied in `quality_overlay()`, so it holds across every 403 ladder attempt and `clients.yaml` stays authoritative
  (`AGENTS.md` §4).
  - The tag post-processors are appended after the profile's own.
  - `writethumbnail` is set only when tags are on.
- **Public API, optional arguments only:**
  - `download_audio_mp3(…, tags=True)` and `download_video_mp4(…, tags=True)`;
  - `run_downloads(…)` passes the choice through;
  - `AGENTS.md` §4's list of public arguments gains them.
- **GUI:** one checkbox, *Add tags and cover art*, on by default and remembered like the quality picks
  (`.claude/rules/gui.md`).
- **CLI:** `--no-tags`.
- **The MP3 + WAV rule** (one MP3 download, then a conversion) must still work when the MP3 carries a cover. Add
  `-vn` to the WAV conversion if ffmpeg tries to map the picture, and test it.
- **Known limit, documented:** on YouTube "Topic" uploads, yt-dlp's artist field also lists the songwriters.
- **Tests:**
  - the profiles with tags on and off;
  - WAV untouched;
  - the choice surviving every ladder attempt;
  - an MP3 with a cover converting to WAV;
  - the network test of C3 checks a title tag and a cover with mutagen.
- **Docs:** `docs/usage.md` (output formats, the checkbox, `--no-tags`), `docs/library.md`, one line in
  `docs/architecture.md`.
- **Changelog** (`Added`): *MP3 and MP4 downloads carry tags and the video's thumbnail as cover art (on by default;
  GUI checkbox, `--no-tags`).*

### B2. "Compatible MP4 (H.264)" (F3)

- **What:** a choice under *Video quality*: **Compatible (H.264, up to 1080p)**, off by default. When it's on, the
  MP4 holds H.264 video, which plays on nearly anything. Without it, behavior is unchanged: the best stream, often AV1
  or VP9.
- **How:** an `h264: bool = False` field on `QualitySelection`.
  - `quality_overlay()` puts `vcodec:h264` first in `format_sort`, before any `res:N` cap. It's a **preference**, not
    a filter, so a video with no H.264 stream still downloads, in its best other codec. That's the same mechanism as
    today's resolution cap, so `clients.yaml` is untouched.
  - `core/quality.py` builds the resolution list and size estimates from the H.264 (`avc1`) streams when the choice
    is on. It stays pure.
  - The summary line names the codec that will be used: "H.264", "AV1" or "VP9".
- **Public API:** `download_video_mp4(…, h264=False)`. **CLI:** `--h264`. **GUI:** the checkbox refreshes the
  resolution list.
- **Tests:**
  - quality options from a fixture that mixes `avc1` and `av01`;
  - the overlay's `format_sort`;
  - like `test_audio_selection.py`, yt-dlp's real format selector on the fixture picks the `avc1` stream when the
    choice is on, and the `av01` one when it's off.
- **Docs:** `docs/usage.md` gets a sentence on what AV1 means for playback, the checkbox and `--h264`.
- **Changelog** (`Added`): *"Compatible MP4 (H.264)" choice for videos that must play on older devices.*

## 3. Phase C — small clean-ups

### C1. Typed errors for the last two bare `Exception`s (F5)

- **`errors.py`:** `OutputDirectoryError(YtmdError)` and `DownloadFailedError(YtmdError)`. The second name avoids
  confusion with yt-dlp's own `DownloadError`.
- **`downloader.py`:** raise them where the two `raise Exception(…)` are, with the same messages, so the GUI and CLI
  text doesn't change.
- **Check** that the GUI's and CLI's `except` clauses still catch them, by type or as `YtmdError`.
- **Tests:** `test_errors.py`, `test_download.py`.
- **Changelog** (`Changed`): *Library: download failures are raised as `YtmdError` subclasses.*

### C2. The 403 check reads the HTTP status first (F6)

- **`errors.is_forbidden()`:** walk the cause chain (the existing `_cause_chain`). If any link has an HTTP status
  (`status` on yt-dlp's `HTTPError`, or `code`), answer `status == 403`. Only when none does, fall back to today's
  text test.
- **Tests:**
  - a 403 `HTTPError` → yes;
  - a 404 whose message happens to contain "403" → no;
  - text-only errors as today.
- **Changelog** (`Fixed`): *A failure that merely mentions "403" no longer walks the 403 recovery ladder.*

### C3. One opt-in network smoke test (F9)

- **`tests/network/test_smoke.py`,** marked `network` (deselected by default; `pytest -m network` runs it). It:
  - probes and downloads yt-dlp's own short test video (`BaW_jenozKc`) as MP3 into `tmp_path`;
  - asserts a non-empty file;
  - asserts, with B1, a title tag and a cover;
  - skips when ffmpeg is missing.
- **Local only;** CI keeps deselecting it. It's the release check's "the whole path works today".
- No changelog entry (tests only).

## 4. Phase D — one way to install and start on Windows (added 2026-12-11)

The goal: someone who doesn't program installs Python, unzips the app, double-clicks `install.bat`, then
`start.bat`, and nothing else. Five changes, in this order.

### D1. Drop the `.exe` build (G9; F13, F19)

- **Delete** `build.bat`, `scripts/build_exe.py` and `scripts/launch_gui.py`.
- **`pyproject.toml`:** remove the `build` extra.
- **`.gitignore`:**
  - remove the PyInstaller block (`*.manifest`, `*.spec`);
  - remove "Bundled into the PyInstaller artifact" from the ffmpeg comment;
  - keep `build/` and `dist/`, because Python packaging uses them too.
- **Code that runs only in a frozen build:**
  - `postprocess/ffmpeg.py`: drop step 1, the bundle. The order becomes PATH, then the repo root.
  - `resilience/engine.py`: drop `can_self_update()` and `FROZEN_UPDATE_NOTICE`; `update_engine()` loses its guard.
  - `gui/app.py`:
    - drop both `can_self_update()` guards;
    - resolve the icon from the repo root, the way `ffmpeg.py` finds the root, instead of `_MEIPASS` or the
      working folder (F16).
  - `tests/unit/test_engine.py`: drop `test_update_engine_refuses_in_frozen_build`.
  - The docstrings of `scripts/fetch_ffmpeg.py` and `postprocess/convert.py`, which mention the build.
  - **Check:** `git grep -niE "_MEIPASS|PyInstaller|build_exe|launch_gui|can_self_update|FROZEN_UPDATE|frozen build"`
    finds only `CHANGELOG.md` and `.tasks/`.
- **The guides** (the list in F19):
  - `AGENTS.md`:
    - §2's list of `.bat` files loses `build.bat`;
    - §7 loses the two frozen-build clauses;
    - **§9 keeps its number**, retitled "§9 — No standalone `.exe`", with one rule: *"The app runs from source
      only (`install.bat`, or `pip install -e .`). Why: only a source install can update its engine; v0.3.0 removed
      the `.exe` build."* Renumbering §10–§12 would break every citation of them in `docs/`, the rules and
      `.tasks/`.
    - §12 stays as it is.
  - `docs/releasing.md`: step 9 (the optional `.exe`) goes, "Afterwards" becomes step 9, and the opening line no
    longer mentions `.exe` publishing. Steps 1–8 keep their numbers, which `03` and `04` cite.
  - `.claude/rules/gui.md` and `resilience.md`: drop the frozen-build notes.
  - `.github/scripts/ci_plan.py`: the `*.ico` comment becomes "app icon, read by the GUI window".
- **Changelog** (`Removed`): *The PyInstaller `.exe` build (`build.bat`, `scripts/build_exe.py`, the `build`
  extra). No release ever shipped one; run the app from source, which updates its own engine.*

### D2. `install.bat` can rebuild the environment (F15)

- **First line after `@echo off`:** `cd /d "%~dp0"`, so the app's folder is used even when it's run as
  administrator.
- **The question** becomes `choice /c YN /m "Recreate it"`:
  - `if errorlevel 2` cancels;
  - otherwise `.venv` is removed and rebuilt.

  `choice` sets `ERRORLEVEL`, which cmd reads when the line runs, not when it parses the block.
- **Check:** the reproduction in `06` §9, run against the fixed lines (with `rmdir` swapped for an `echo` again),
  prints *"Removing existing virtual environment..."*.
- **Changelog** (`Fixed`): *install.bat: answering Y to "recreate it?" now rebuilds the environment; it used to
  cancel.*

### D3. `install.bat` checks Python, fetches ffmpeg, and skips the developer tools (F17; G14)

- **The steps,** each one Python command, so the logic stays in Python:
  1. **Python:** `python -c "import sys; sys.exit(sys.version_info < (3, 11))"`. When it fails, or `python` isn't
     found, print one line: *"This app needs Python 3.11 or newer. Install it (see README), then run install.bat
     again."*
  2. **The environment,** as today.
  3. **`pip install -e .`**, without `[dev]`. Developers already install `.[dev]` themselves (F17).
  4. **ffmpeg:** `python scripts\fetch_ffmpeg.py`.
  5. **The last line:** *"Done. Start the app with start.bat."*
- **`scripts/fetch_ffmpeg.py`:**
  - **Skips** when `ytmd.postprocess.ffmpeg.find_ffmpeg()` already finds one, on PATH or in the folder. Today it
    looks only in the folder.
  - **Says what it does:** *"Downloading ffmpeg (about 120 MB)…"*.
  - **Tries gyan.dev first.** If that fails, it takes the latest release of gyan.dev's GitHub mirror
    (`api.github.com/repos/GyanD/codexffmpeg/releases/latest`, the asset ending in `essentials_build.zip`).
    gyan.dev answered 503 on 2026-12-11 (F17).
  - **When both fail,** it prints the manual steps and exits 0. The app then starts and reports the missing ffmpeg,
    as it does today.
- **`AGENTS.md` §2:** the `.bat` rule becomes *"only find Python, create or find the venv, and run Python commands;
  all logic lives in Python"*, since `install.bat` now runs four.
- **Tests:** `tests/unit/test_fetch_ffmpeg.py`, offline with a fake opener:
  - the skip when ffmpeg is found;
  - the mirror after a gyan.dev error;
  - the manual message when both fail.

  The file reads `scripts/fetch_ffmpeg.py`, so it is registered in the planner's `TEST_INPUTS` (`AGENTS.md` §10),
  as `test_check_guides.py` is.
- **Changelog** (`Changed`): *install.bat checks for Python 3.11+, downloads ffmpeg when none is found (from gyan.dev
  or its GitHub mirror), and installs the app without the developer tools.*

### D4. Deno comes with the app (F18; G13)

- **`pyproject.toml`:** two complementary lines replace A3's `yt-dlp[default]>=2026.10.26`:

  ```toml
  "yt-dlp[default,deno]>=2026.10.26; platform_machine != 'ARM64'",
  "yt-dlp[default]>=2026.10.26; platform_machine == 'ARM64'",   # no Deno wheel for Windows on ARM
  ```

  yt-dlp's own extra then sets Deno's floor (`deno>=2.9.8` today). Python on Windows on ARM reports `ARM64`; Linux
  ARM (`aarch64`) and macOS (`arm64`) do have wheels.
- **`resilience/engine.py`:** the update installs the same extras as the install.
  - `_PACKAGE` becomes a small pure function of `platform.machine()`: `yt-dlp[default,deno]`, or
    `yt-dlp[default]` on `ARM64`.
  - pip's default upgrade strategy, *only if needed*, then upgrades Deno exactly when yt-dlp raises its floor.
  - The function is tested.
- **`downloader.py`, `_get_js_runtimes()`:** Deno's path is the `deno.exe` (or `deno`) next to `sys.executable`
  when that file exists, otherwise `None` (PATH), so it works whether or not the venv is activated. Tested with a
  temporary folder.
- **`requirements.lock`:** re-run A4's `pip-compile` command; `deno` appears.
- **Docs:**
  - `docs/installation.md`: Deno comes with the app; on Windows on ARM, install Deno, or Node.js 22+ (yt-dlp's
    current minimum).
  - `docs/troubleshooting.md`, "JS runtime / nsig errors".
  - `README.md`'s requirements.
  - One line in `docs/architecture.md`.
- **Changelog** (`Added`): *The JavaScript runtime yt-dlp needs for YouTube (Deno) is installed with the app,
  through yt-dlp's `deno` extra; no separate Node.js install. Not on Windows on ARM, where Deno has no pip package.*

### D5. `start.bat`: no console window (F16; G10, G11)

- **`git mv run_gui.bat start.bat`,** then:

  ```bat
  @echo off
  cd /d "%~dp0"
  if not exist ".venv\Scripts\pythonw.exe" (
      echo The app is not installed yet. Double-click install.bat first.
      pause
      exit /b 1
  )
  call .venv\Scripts\activate.bat
  start "" ".venv\Scripts\pythonw.exe" -m ytmd.launcher
  ```

  - The console closes at once; a short flash remains.
  - Activating stays, so the venv's `Scripts` folder (Deno) is on PATH, as today.
  - The messages stay in English: a `.bat` file's Chinese text depends on the console's code page.
- **`launcher.py`, when it has no console** (`sys.stdout is None`):
  - **A log file:** `%LOCALAPPDATA%\ytmd\logs\ytmd.log`, beside the engine state (`engine_state.state_path()`'s
    base folder). It's overwritten at each start, and the previous run is kept as `ytmd.log.1`.
  - **Its own lines** go there instead of `print`.
  - **The GUI child** runs with `stdout` and `stderr` in that file, so `logging.basicConfig` and any traceback land
    there.
  - **After an exit other than 0 or 42**, a small Tk message box: *"YouTube Media Downloader stopped unexpectedly.
    The details are in <path>."* tkinter doesn't load yt-dlp, so `AGENTS.md` §3 holds.
  - **With a console** (a developer runs `.venv\Scripts\python.exe -m ytmd.launcher`), nothing changes.
- **`gui/app.py`, before exiting for an update:** one message box, *"The app will close, update its download engine
  and reopen by itself, usually within a minute."* Without it, the window would just vanish (F16), and a second
  double-click on `start.bat` could start a GUI while pip replaces yt-dlp's files.
- **`run_gui.bat` → `start.bat` everywhere** (the list in `06` §9):
  - `AGENTS.md` §2;
  - `.claude/rules/gui.md` and `resilience.md`;
  - `README.md`;
  - `docs/architecture.md`, `installation.md`, `troubleshooting.md` and `usage.md`;
  - `install.bat`;
  - the docstrings of `gui/app.py` and `launcher.py`.
- **Docs:**
  - `docs/usage.md`: `start.bat`, no console, where the log is.
  - `docs/troubleshooting.md`: *"The app doesn't open"*: read the log, or run the launcher in a terminal.
  - `docs/contributing.md`: developers see the output with `.venv\Scripts\python.exe -m ytmd.launcher`.
- **Tests** (`tests/unit/test_launcher.py`):
  - with `sys.stdout` patched to `None`, the GUI child gets the log file as `stdout` and `stderr`;
  - a crash exit calls the patched message function;
  - exits 0 and 42 don't.

  No test drives Tk, as today.
- **Changelog** (`Changed`): *`run_gui.bat` is now `start.bat`, and the app starts without a console window. Its
  messages go to `%LOCALAPPDATA%\ytmd\logs\ytmd.log`, and a message box points there if the app stops unexpectedly.
  Updating the engine says first that the window will close and reopen.*

## 5. Phase E — the Chinese README (added 2026-12-11; G12)

- **The file:** `README_zh.md` at the root, in Traditional Chinese as used in Taiwan.
- **The link:** `README.md`'s first line becomes `English · [繁體中文](README_zh.md)`, and the Chinese file links
  back.
- **The scope:** only what someone who doesn't program needs:
  - what the app does;
  - the four steps (install Python, download and unblock and unzip, `install.bat`, `start.bat`);
  - how to use the window, with a short glossary of its English labels;
  - where the files go;
  - what to do when something fails;
  - updating, uninstalling, and the project's status.

  The CLI, the configuration, the library and the development guides stay English-only, and the page says so.
- **Style:** short sentences; Windows' own Traditional Chinese names for what the user clicks (內容, 解除封鎖,
  傳送到, 桌面 (建立捷徑)); English only where the screen shows English.
- **The draft is `07`,** written against the designs above. The implementing session copies it and corrects
  anything that changed while building. The owner reads it on GitHub's preview before the PR merges.
- **Kept true:** a change to the four steps changes both READMEs. After the archive, nothing changes.

## 6. Out of scope

Each of these is reasonable, and none belongs in a final release:

| Idea | Why not here |
|---|---|
| Playlists, batch downloads, job lists, a paste field for jobs | New features with new UI; the successor system covers them |
| An HTTP service, Docker, Telegram, an MCP server | The same |
| Other sites (Instagram, Threads…) | yt-dlp could do some, but the app's UI, docs and 403 design are YouTube-specific |
| The PO-token provider (20260828 Phase 4) | Only if PO-token 403s recur; they haven't |
| A single-instance guard (20260828 F8), a shared logging helper (20260603 R7) | Nice, not needed. D5's message before an update covers the one case that matters |
| The four dry reads (20261124 Phase D) | Optional; the guides are measured and in use |
| A Chinese window, or Chinese `docs/` | The README covers what a beginner needs (G12); a translated UI is a new feature |
| A desktop shortcut made by `install.bat`, an installer (`.msi`), code signing | The README shows how to send `start.bat` to the desktop; the rest is new machinery for an archived repo |

Phase E marks these "won't do" in the design index, so the history ends honestly.
