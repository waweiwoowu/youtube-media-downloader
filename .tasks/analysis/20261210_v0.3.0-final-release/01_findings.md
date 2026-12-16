# 01 — Current state and findings

## 1. Where things stand

| Fact | Value | Label |
|---|---|---|
| Latest stable | `v0.2.1` (2026-06-13), still marked Latest on GitHub | [run] `gh release list` |
| Latest pre-release | `v0.3.0-alpha.2` (2026-11-27), version files `0.3.0a2` | [run] |
| `main` | `efefca7`: the docs-only PR #23 after the pre-release; `[Unreleased]` is empty | [run] `git log origin/main` |
| Code | `src/ytmd`: 2,525 lines of Python, `tests/`: 2,178; the GUI (`gui/app.py`) has 535 | [run] `wc -l` |
| Tests | 210 passed, 1 skipped on the `v0.3.0-alpha.2` tag's CI run (3.10–3.14) | [code] `docs/status.md` |
| Engine in the dev venv | yt-dlp 2026.10.26, Python 3.14.2; PyPI's latest is 2026.12.6 | [run] |
| `requirements.lock` | pins yt-dlp 2026.3.17 and yt-dlp-ejs 0.8.0 | [code] |
| Repository | private, GitHub Free; Issues on, Wiki off, no description or topics | [run] `gh repo view` |
| Open earlier items | 20260603 `07`: R6 (inert engine knobs), R8 (typed errors), R9 (status-aware 403 check), R11 (`.exe` smoke test), R13 (network test). 20260828: Phase 4 deferred. 20261124: the dry reads not run | [code] |

## 2. Findings, ranked

### F1 — Python 3.10 can no longer get engine updates (high) → A1

- **[run]** On PyPI, yt-dlp 2026.10.21 declares `requires_python >=3.10`, and **2026.10.26, 2026.11.23 and 2026.12.6
  declare `>=3.11`**. yt-dlp's `pyproject.toml` on `master` says `>=3.11`, and its README says *"Python versions 3.11+
  (CPython and PyPy) are supported"* **[docs]**.
- **[code]** This repo declares `requires-python = ">=3.10"`. `AGENTS.md` §2 says *"Python 3.10 is the floor"*, and
  CI tests 3.10.
- **Effect on a 3.10 install:**
  1. `latest_available()` (`resilience/engine.py`) reads PyPI's `info.version`, the newest release whatever its
     Python requirement.
  2. `is_update_recommended()` therefore says yes. The startup nudge and the post-403 prompt both offer the update.
  3. `update_engine()` runs `pip install -U "yt-dlp[default]"`. pip finds nothing newer that 3.10 can install, so
     before equals after.
  4. The next day the nudge returns.

  The user is told "update", the update does nothing, and the engine falls further behind YouTube.
- **CI's 3.10 leg** quietly tests against an old yt-dlp, the newest that 3.10 can resolve.

### F2 — The same trap will reopen at the next Python bump (medium, latent) → A2

yt-dlp drops each Python version after its end of life, so 3.11 goes in 2027. A release that nobody will touch again
should say "your Python is too old for newer engines" rather than loop. The PyPI answer already carries
`info.requires_python`.

### F3 — The default MP4 is often AV1 (medium) → B2

- **[code]** `VIDEO_FORMAT_DEFAULT = "bestvideo+bestaudio/best"`, and the MP4 profile copies the video stream
  (`-c:v copy`). yt-dlp ranks AV1 above VP9 above H.264 at the same resolution, and YouTube offers H.264 only up to
  about 1080p.
- **[measured]** A music video downloaded with the defaults: `Video: av1 … 3840x2160`, `Audio: aac (LC) … 186 kb/s`.
- AV1 needs recent hardware or a codec extension. Older phones, many TVs, editing apps and some upload pages refuse
  it. The docs don't say which codec the MP4 holds.

### F4 — Downloads carry no tags or cover (low–medium) → B1

- **[code]** `MP3_PROFILE` runs only `FFmpegExtractAudio`, and `MP4_PROFILE` only `FFmpegVideoConvertor`.
- Music players then show the file name and no artwork. This is O2 of the 20261111 analysis, deferred then as "a
  feature, not a fix".
- yt-dlp's `FFmpegMetadata` and `EmbedThumbnail` post-processors do it with ffmpeg alone. `mutagen` is already
  installed through `yt-dlp[default]`.

### F5 — Two bare `Exception`s in the public download path (low) → C1

**[code]** `downloader.py`:

- `raise Exception(f"Cannot write to output directory: {output_dir}")`;
- in `_download_format`, the final `raise Exception(friendly_message(e)) from e`.

Library callers can't catch them as `YtmdError`. This is R8 of the 20260603 `07`.

### F6 — The 403 test reads text only (low) → C2

**[code]** `errors.is_forbidden()` returns `"403" in text or "Forbidden" in text`. A video titled "Error 403" in
an unrelated failure would walk the 403 ladder. yt-dlp's `HTTPError` carries a status. This is R9 of the 20260603
`07`.

### F7 — `engine.min_version` is read and never used (low) → A3

**[code]** `clients.yaml` sets `min_version: "2026.8.19"`, and `config.py` loads it. Nothing acts on it;
`docs/status.md` calls it informational. pyproject's floor is `yt-dlp[default]>=2025.12.8`, older than the version the
comment calls verified. This is R6 of the 20260603 `07`.

### F8 — The lock file is behind (low) → A4

**[code]** `requirements.lock` pins yt-dlp 2026.3.17 and yt-dlp-ejs 0.8.0. yt-dlp's `default` extra now pins
yt-dlp-ejs 0.9.0 **[docs]**.

### F9 — No network test exists (info) → C3

**[code]** The `network` marker is defined and deselected by default, but no test uses it. This is R13 of the
20260603 `07`. One tiny real download would let the release check prove the whole path once.

### F10 — The history holds a GPLv3 ffmpeg binary (public release) → G1

**[run]** `ffmpeg.exe` was committed in `b934b18` (2025-05-26) and removed in `a4ce25e` (2026-06-03):

- blob `a5f89ff`, 431,616 bytes;
- its strings include `--enable-gpl`, `--enable-version3` and `avcodec-61.dll`, so it's a **shared, GPLv3 build**.

Publishing the history distributes that binary without its corresponding source.

### F11 — Commit metadata carries personal identity (public release) → G1

**[run]** Of 148 commits, 125 carry a personal e-mail address as author and committer, 10 of them also a full
personal name. 23 use GitHub's no-reply address. All of it becomes visible once the repository is public.

### F12 — The public face isn't ready (public release) → E

**[code]**

- The README has no status line, no responsible-use note and no credits for yt-dlp and FFmpeg.
- The CI file's header and `docs/status.md` "Hosts" describe a private repository with billed minutes.
- `docs/contributing.md` invites development that won't happen.

### F13 — The `.exe` is a poor fit for a final release (public release) → G6

- **[code]** The frozen build can't update its engine (`AGENTS.md` §9). Once YouTube changes, it breaks for good.
- `scripts/build_exe.py` bundles the local `ffmpeg.exe`. The usual Windows builds are GPL, so attaching the `.exe`
  means shipping FFmpeg's license and offering its source.
- No release has ever carried an `.exe`, and none was smoke-tested (R11).

### F14 — What's public besides the code (public release) → G2

**[run]**

- `.tasks/` (46 files) and `.claude/` (7 files: hooks, rules, settings) are tracked.
- A scan for secrets, tokens, cookies and keys found nothing.
- A few lines mention a Windows user-folder name inside Claude Code's project-folder names, and one session temp
  path. Both are harmless.
- The `.claude/settings.json` allow list holds only repo-relative commands.

## 3. Added on 2026-12-11

The owner's four requests (`05` G9–G12) led to a second look at how a Windows user installs and starts the app. The
evidence is in `06` §9.

### F15 — `install.bat` can't rebuild the environment (medium, a bug) → D2

- **[run]** Reproduced with a copy of its first 19 lines (`06` §9). When `.venv` exists, answering `y` to *"Do you
  want to recreate it?"* prints *"Installation cancelled."*
- **[code]** The cause:
  - `set /p choice=…` and `if /i "%choice%"=="y"` sit inside the same parenthesized block.
  - cmd expands `%choice%` when it reads the block, before `set /p` has run.
  - So the comparison always sees the old, empty value.
- **The effect:**
  - A broken environment can't be rebuilt from `install.bat`.
  - A2's advice, *"install a newer Python and run install.bat again"*, would end in *"Installation cancelled."*

### F16 — Starting the app keeps a console window open (low; requested) → D5

- **[code]** `run_gui.bat` activates the venv, then runs `python -m ytmd.launcher` in its console. It ends with
  `pause`, so the console stays open after the window closes.
- **[code]** Nothing is written anywhere else:
  - `gui.app.main()` calls `logging.basicConfig` without a file;
  - the launcher `print`s.
- **[run]** Under `pythonw.exe`, `sys.stdout` and `sys.stderr` are `None`. Without a console, those messages would
  vanish. With pipes, pythonw prints normally.
  - `engine.update_engine()` already captures pip's output, so engine updates work without a console.
- **[code]** No console window would flash from a child process:
  - `postprocess/convert.py` runs ffmpeg with `CREATE_NO_WINDOW`;
  - yt-dlp hides the windows of its own child processes;
  - pip and the version probe run on `sys.executable`, which is `pythonw.exe` in that case.
- **[code]** Two things are relative to the working folder:
  - the window icon (`"youtube_style_icon.ico"`);
  - the default `downloads` folder.

  So the launcher must start in the app's folder (`cd /d "%~dp0"`). A `.bat` run as administrator starts in
  `C:\Windows\System32`.
- **[code]** Under the launcher, *Update download engine* closes the window at once, with no message.
  - With a console, the user read *"Updating download engine…"* there.
  - Without one, the window simply disappears for up to a minute.

### F17 — `install.bat` leaves people steps that scripts can do (low) → D3, G14

**[code]**

- It installs the developer tools for everyone: `pip install -e .[dev]` adds pytest, ruff and mypy.
  - `docs/contributing.md#dev-setup` already tells developers to run `pip install -e ".[dev]"` themselves.
- It doesn't check the Python version. After A1, someone on 3.10 would see pip's *"requires a different Python"* in
  the middle of a long log.
- It tells people to download ffmpeg by hand, although `scripts/fetch_ffmpeg.py` does exactly that. Its last lines
  still mention *"standalone builds"*.
- It doesn't change to its own folder first (F16).
- **[run]** `fetch_ffmpeg.py` knows a single address, gyan.dev, which answered 503 to every request on 2026-12-11.
  - gyan.dev's GitHub mirror (`GyanD/codexffmpeg`) answered.
  - Its latest release is FFmpeg 9.1 (2026-11-20), with a 119.5 MB `essentials_build.zip`.

### F18 — Users must install a JavaScript runtime themselves (medium) → D4, G13

- **[docs]** yt-dlp's view of YouTube without a JavaScript runtime: support *"is now considered 'deprecated'"*, and
  *"format availability will be limited"*. Deno is the only runtime it enables by default.
- **[code]** `_get_js_runtimes()` offers three runtimes:
  - Deno, from PATH;
  - Node, from PATH or `C:\Program Files\nodejs`;
  - Bun, from PATH.

  `docs/installation.md` "recommends" installing Node.js.
- **[run]** yt-dlp now declares a `deno` extra (`deno>=2.9.8`).
  - The `deno` package on PyPI is published by the Deno project. Its Windows wheel is 43.2 MB, and it puts `deno.exe`
    (101 MB) into the environment's `Scripts` folder.
  - There is no wheel for Windows on ARM, nor for musl Linux.

### F19 — The `.exe` build is dead weight (low) → D1, G9

**[code]** What exists only for the build:

- **Files:** `build.bat`, `scripts/build_exe.py`, `scripts/launch_gui.py`.
- **Packaging:** the `build` extra (PyInstaller); the PyInstaller block of `.gitignore` and its ffmpeg comment.
- **Code that runs only inside a frozen build:**
  - `postprocess/ffmpeg.py`, the bundle lookup;
  - `gui/app.py`, the `_MEIPASS` icon path and two update guards;
  - `resilience/engine.py`, `can_self_update()` and `FROZEN_UPDATE_NOTICE`;
  - one test.
- **The guides:**
  - `AGENTS.md` §9 and two lines of §7;
  - sections or lines in `README.md`, `docs/installation.md`, `contributing.md`, `releasing.md` (step 9),
    `status.md`, `index.md`, `troubleshooting.md`, `architecture.md`, `configuration.md` and `library.md`;
  - notes in `.claude/rules/gui.md` and `resilience.md`;
  - the planner's comment on `*.ico`.

None of it has run in a release (F13).

### F20 — Windows blocks or questions the downloaded `.bat` files (public release) → E

- **[docs]** Smart App Control blocks files with "dangerous" extensions, `.bat` and `.cmd` among them, *"when they're
  downloaded from the internet"*.
  - The dialog offers no override.
  - The ways out are removing the download mark (*Unblock*) or turning Smart App Control off.
- **[docs]** Windows Explorer copies the download mark from a ZIP to every file it extracts.
- So someone who downloads the ZIP from GitHub and unzips it with Explorer may be unable to run `install.bat`.
  Unblocking the ZIP before unzipping leaves nothing to copy. That last step is untested here (`06` §10).

### F21 — New Windows users get Python 3.15 (info) → A1, E

- **[docs]** python.org recommends its *Python install manager* for most users.
  - The traditional installer stops being released with 3.16.
  - When no runtime is installed, the first `python` command installs the latest one automatically.
- **[run]** Every runtime dependency has a Windows wheel for 3.15, or is pure Python:
  - brotli, PyYAML, websockets and charset-normalizer have `cp315` wheels;
  - pycryptodomex has an `abi3` wheel;
  - the rest are pure Python.
- **[code]** CI tests 3.10–3.14 today. 3.15, the version new users actually get, isn't tested; A1 adds it.

### F22 — No guide for people who don't program, and none in Chinese (public release) → E, G12

- **[code]** The README opens its installation with `git clone` and a venv. The Windows path is one line at the
  bottom.
- What a user needs is spread over `README.md`, `docs/installation.md`, `usage.md` and `troubleshooting.md`.
- The window's labels are English.
