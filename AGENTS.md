# AGENTS.md — youtube-media-downloader Engineering Guide

Authoritative engineering guide for this repository. Read it before making non-trivial
changes — it overrides anything inferred from the code. It describes the project **as it is
today**; a planned restructure is captured separately under `.tasks/analysis/` (see §10).

---

## §1 — Repository Overview

A small, single-developer **desktop app** that downloads and converts YouTube videos/audio to
**MP4 / MP3 / WAV**, built on `yt-dlp` + `ffmpeg` + `pydub`, with a **Tkinter** GUI. The design is
a reusable core library with a thin GUI on top:

| File | Role |
|------|------|
| `youtube_downloader.py` | Core library — the `YouTubeMediaDownloader` class (extraction, format selection, download, 403 recovery, audio conversion). 635 lines. |
| `youtube_gui.py` | Tkinter GUI; imports the core, runs downloads on background threads with a progress bar. |
| `install.bat` / `run_gui.bat` / `build.bat` | Windows helpers: create venv + install, launch the GUI, build a standalone `.exe` (PyInstaller). |
| `requirements.txt` | Pinned dependencies (currently a UTF-16 `pip freeze` dump — see §8). |
| `ffmpeg.exe` | ffmpeg binary committed to the repo (see §8 — slated to leave the repo). |
| `youtube_style_icon.ico` | App/window icon. |
| `CHANGELOG.md` | Keep a Changelog + SemVer; currently `v0.1.0`. |

---

## §2 — Getting Started

### Prerequisites
- Python **3.8+** (3.13+ additionally needs `audioop-lts`).
- `ffmpeg` on PATH (or use the bundled `ffmpeg.exe` / a standalone build).
- Chrome (only relevant to cookie-based flows — note the cookie path is currently inert, §4).

### Setup (Windows quick path)
```bat
install.bat        REM creates .venv and installs requirements.txt
run_gui.bat        REM launches the GUI
```

### Setup (manual / cross-platform)
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # Linux/macOS
pip install -r requirements.txt
python youtube_gui.py             # GUI
python youtube_downloader.py <url>  # extract-only smoke test (prints title + formats)
```

There is no installable package or console entry point yet (see §10 for the planned `pyproject`/`src` layout).

---

## §3 — Project Structure (current)

Flat — two top-level modules, no package:

```
youtube_downloader.py   # core library (god class)
youtube_gui.py          # Tkinter GUI
*.bat                   # Windows tooling
requirements.txt        # deps (UTF-16 freeze)
ffmpeg.exe              # committed binary
.tasks/analysis/        # engineering analysis artifacts (this guide's companion)
```

The **target** structure (`src/ytmd/` package split into `core/`, `resilience/`, `postprocess/`,
`cli/`, `gui/`) is documented in `.tasks/analysis/20260603_refactor-and-restructure/02_target_project_structure.md`.
Until that lands, work within the two-module layout.

---

## §4 — Core Library Conventions (`youtube_downloader.py`)

- **Public API** the GUI depends on (keep stable): `YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, use_incognito=, proxy=)`, `.safe_title`, `.available_formats`, `.download_audio_mp3(out, name)`, `.download_audio_wav(out, name)`, `.download_video_mp4(out, name)`, `.convert_mp3_to_wav(path)`.
- **Construction does network I/O** today — `__init__` eagerly extracts video info and runs the 403-recovery cascade. Be aware you cannot build the object offline.
- **Rate limiting:** `MIN_DOWNLOAD_INTERVAL = 30s` between downloads (`_wait_for_rate_limit`). Keep it.
- **Filename sanitization** preserves Unicode and only strips filesystem-illegal chars (`_sanitize_title`). Keep this behavior.
- **Known sharp edges** (do not "rediscover" these — they're documented in `.tasks/analysis/.../01_current_state_assessment.md`):
  - The `cookiesfrombrowser` option is set under the wrong key (`cookies-from-browser` with a bare string) and is **silently ignored by yt-dlp** — the browser-cookie 403 fallback is currently a **no-op**. Correct form is `cookiesfrombrowser=(browser, None, None, None)`.
  - `use_incognito` is accepted and threaded around but **never actually read** — it changes nothing.
  - `logging.basicConfig(level=DEBUG)` runs inside `__init__`, reconfiguring the **root logger** on every instantiation. A library should not do this; configure logging in the entry point.
  - Error handling is **string-matched** (`"403" in str(e)`), not typed.

---

## §5 — The 403 / "Forbidden" Problem (read before touching downloads)

The recurring failure mode: YouTube changes its site/player and downloads start returning **HTTP
403**. Before editing download/extraction code to chase a 403:

1. **Update `yt-dlp` first.** The overwhelming majority of YouTube 403s are yt-dlp lagging a player
   change, fixed upstream within hours/days. `pip install -U yt-dlp` (or `yt-dlp -U`) resolves most
   of them with **no local code change**. Try this before anything else.
2. Consider **cookies** (real browser session) and **alternate player clients**
   (`android`/`ios`/`tv`/`web_safari`) — these are the next-best levers.
3. The current code's 403 ladder (`_retry_download_with_alternatives`) hard-codes user agents,
   format IDs (`251`/`140`/`18`), and the fallback order in Python. The planned design externalizes
   all of that into a `resilience/clients.yaml` so adapting is a data edit, not a code edit.

Full root-cause analysis and the proposed config-driven resilience layer:
`.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`. **Read it before
re-architecting the retry logic** — don't reinvent the ladder.

---

## §6 — GUI Conventions (`youtube_gui.py`)

- Downloads and info-fetch run on **daemon threads**; UI updates marshal back via `root.after(...)`. Never block the Tk main loop.
- URL entry is **debounced** (~1s) before auto-fetching video info.
- The GUI currently constructs the core directly and reuses one instance per session — be careful: the core mutates instance state during 403 retries, which is not thread-safe (documented in the analysis). Prefer not to add more shared-state mutation.
- ffmpeg path bootstrap handles both PyInstaller-frozen (`sys._MEIPASS`) and source runs.

---

## §7 — ffmpeg

- Runtime needs `ffmpeg` for audio extraction/conversion (pydub) and MP4 muxing.
- Today a `ffmpeg.exe` is committed and also discovered via PATH. The GUI prepends its directory to `PATH` at startup.
- **Planned:** stop committing the binary; fetch it per-OS or require it on PATH, and centralize discovery in one place. See §8 and the analysis.

---

## §8 — Dependencies & Packaging

- `requirements.txt` is currently a **UTF-16-LE `pip freeze`** that pins the full transitive closure *and* build-only tools (PyInstaller). The README's inline claim that it's just `yt-dlp` + `pydub` has drifted from reality.
- **Direct** runtime deps are: `yt-dlp`, `pydub`, `audioop-lts` (Py 3.13+). Everything else in the file is transitive or build-only.
- **Planned:** migrate to `pyproject.toml` (direct deps loose, dev/build deps in extras, a UTF-8 lock for reproducibility) and add `ytmd` / `ytmd-gui` entry points. See `.tasks/analysis/.../04_packaging_testing_tooling.md`.

---

## §9 — Build (standalone `.exe`)

```bat
build.bat   REM PyInstaller --onefile --windowed, bundles ffmpeg.exe + icon
```
Output: `dist/YouTubeMediaDownloader.exe`. Requires the venv (`install.bat`) and a local
`ffmpeg.exe`. The build logic is slated to move into a `scripts/build_exe.py` wrapper.

---

## §10 — Task Tracking & Analysis

- `.tasks/analysis/` — technical analysis artifacts, organized by `YYYYMMDD_<name>/` date prefix; treat date-stamped folders as **read-only history** once written.
- Current analysis: **`.tasks/analysis/20260603_refactor-and-restructure/`** — the full refactor plan (overview, current-state assessment, target structure, the 403 strategy, packaging/testing, and a sequenced action plan). Start at `00_overview.md`.

---

## §11 — Changelog & Versioning

- One `CHANGELOG.md` at the root, following [Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org). Sections: `Added` / `Changed` / `Deprecated` / `Removed` / `Fixed` / `Security`.
- Update the `[Unreleased]` section on every change. Currently shipped: `v0.1.0`. The planned restructure is a `v0.2.0`-scale change (new layout, fixed cookie path, CLI).
- Fix the stale `yourusername/...` release link in `CHANGELOG.md` when next editing it (the repo is `waweiwoowu/youtube-media-downloader`).

---

## §12 — Working Agreements

- **Don't commit or push unless asked.** Recommend a branch + a Conventional Commits message instead; if on `main`, propose a `feat/*` / `fix/*` / `docs/*` / `chore/*` branch named after the change.
- **Don't commit binaries or generated artifacts** (`downloads/`, `dist/`, `build/`, `__pycache__/`, the venv). The `ffmpeg.exe` currently in-repo is a known exception slated for removal.
- **Preserve the public core API** (§4) when refactoring so the GUI keeps working.
- **For 403 fixes, update `yt-dlp` before editing extraction logic** (§5).
- Respect the analysis under `.tasks/` as the agreed direction; don't silently diverge from it — update it if the plan changes.
