# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **The GUI offers to update the download engine right when a 403 blocks you.** When a fetch or
  download is stopped by an HTTP 403 that the resilience ladder can't recover from, the GUI now pops a
  prompt to update `yt-dlp` (the #1 fix) instead of just showing an error — no hunting for
  *Help → Update download engine*. Accept it, then restart the app and retry (pip can't hot-reload the
  already-imported `yt-dlp`, so the update only takes effect on restart — the success dialog now says
  so). Batch launchers (`install.bat` / `run_gui.bat` / `build.bat`) are unchanged.

### Changed
- **A ladder-exhausted 403 is now raised as a typed `ForbiddenError`** (carrying the friendly
  "update the engine" message) instead of a bare `Exception`, so front-ends can branch on the type.
  This is what lets the GUI recognise a 403 and offer the engine update.

### Fixed
- **YouTube 403s no longer drag downloads down to a silent 360p file.** YouTube's
  SABR-only streaming experiment 403s the media URLs of the `android` / `android_vr`
  / `web` clients (or skips their formats / demands a PO token), so the previous
  config — which let yt-dlp default to the SABR-broken `android_vr` and then led 403
  recovery with cookie steps (unavailable here) followed by the `android` client —
  "recovered" by grabbing the only stream left, the 360p progressive format 18, and
  reported success. `clients.yaml` now leads the happy-path attempt with the
  SABR-resistant `tv` client (`defaults.player_clients: [tv, web_safari]`) and
  reorders the recovery ladder so player-client swaps (`mweb`/`web`) come **before**
  the cookie steps, keeping the `android`/`ios` progressive-only clients and the
  explicit `format_fallback` step genuinely last. Most downloads now succeed on the
  first attempt at full quality instead of walking a wall of 403 errors into a
  degraded file. (Run `ytmd --update-engine` first — most YouTube 403s are yt-dlp
  lagging an upstream change.)

## [0.2.1] - 2026-06-13

A hotfix release that makes ffmpeg handling robust outside the bundled `.exe`
path and carries a small GUI quality-of-life change. The public core API is
unchanged.

### Added
- **GUI retains the last format selection across downloads.** After a download
  finishes, the MP4/MP3/WAV checkboxes keep the user's previous choice instead
  of resetting to WAV-only, so repeated downloads of the same kind no longer
  require re-ticking the box.

### Fixed
- **ffmpeg is now pinned for yt-dlp via `ffmpeg_location`.** Discovery is
  centralized through `postprocess/ffmpeg.py` and the resolved path is passed to
  yt-dlp on both extraction and download, so MP3/WAV extraction and MP4
  video+audio merging work when `ytmd` is used as a library (not just from the
  GUI/CLI entry points that tweak `PATH` at startup).
- **Downloads fail fast with clear guidance when ffmpeg is missing** instead of
  aborting deep in yt-dlp with a cryptic "ffmpeg is not installed". A
  `PostProcessError` now explains how to install ffmpeg (run
  `scripts/fetch_ffmpeg.py` on Windows, or a package manager on macOS/Linux).
- New `find_ffmpeg()` returns `None` when no real binary exists (unlike
  `locate_ffmpeg()`, which still returns a bare name for PATH resolution), and
  `configure_ffmpeg()` returns `None` rather than wiring up a non-existent path.

## [0.2.0] - 2026-06-12

A full refactor and restructure: the flat two-file script becomes an installable
`ytmd` package with a reusable core, a config-driven 403 recovery layer, a real CLI,
a test/lint/type/CI net, and a `docs/` guide set. The public core API
(`YouTubeMediaDownloader`, `download_audio_mp3/wav`, `download_video_mp4`,
`convert_mp3_to_wav`) is preserved. See
`.tasks/analysis/20260603_refactor-and-restructure/` for the design history.

### Added
- **Installable `ytmd` package** under `src/` with `pyproject.toml`, console
  scripts `ytmd` (CLI) and `ytmd-gui` (GUI), and `python -m ytmd`.
- **Real command-line interface**: `ytmd <url> --mp3/--wav/--mp4 -o DIR --name N --proxy P`
  (the bare `ytmd <url>` still prints title + available formats).
- **Config-driven 403 recovery** (`ytmd/resilience/clients.yaml`): player clients,
  format selectors, and the fallback ladder are now editable data, not hard-coded
  Python.
- **`--update-engine`** (CLI) and **Help → Update download engine** (GUI) to update
  yt-dlp — the most effective fix for YouTube 403s.
- Test suite (pytest), lint (ruff), type-check (mypy), GitHub Actions CI, and a
  pre-commit config.
- **`docs/` documentation set** indexed from `docs/index.md` and linked from the README:
  installation, usage, configuration (`clients.yaml`), troubleshooting (the HTTP 403
  playbook), architecture, library API, and contributing/building guides.
- `LICENSE` (MIT), `AGENTS.md`, `CLAUDE.md`.

### Changed
- **Minimum Python is now 3.10** (was 3.9). The `yt-dlp-ejs` JS-runtime dependency
  requires Python ≥3.10, so 3.9 had no installable candidate and broke `pip install`
  / CI; the CI matrix now runs 3.10–3.13.
- Decomposed the single `YouTubeMediaDownloader` god class into focused modules
  (`core/`, `resilience/`, `postprocess/`), with the GUI split into a view +
  shared `DownloadController`.
- Extraction is now **lazy** (`probe()`), so constructing a downloader does no
  network I/O.
- Dependencies are declared in `pyproject.toml` (UTF-8) with a generated
  `requirements.lock`, replacing the UTF-16 `pip freeze` `requirements.txt`.
- yt-dlp is invoked with its own per-client headers by default; the custom
  user-agent pool is now opt-in via `clients.yaml`.

### Fixed
- Browser-cookie auth was silently ignored (wrong yt-dlp option key); it now uses
  the correct `cookiesfrombrowser` tuple.
- The library no longer reconfigures the global root logger on construction.

### Removed
- The dead `use_incognito` flag.
- `ffmpeg.exe` is no longer committed to the repo (fetched via
  `scripts/fetch_ffmpeg.py` or taken from PATH).

## [v0.1.0] - 2025-05-29

### Added
- **Initial release** of YouTube Media Downloader
- **GUI Application** built with Tkinter for user-friendly YouTube media downloading
- **Multi-format support**: Download YouTube content as MP4 video, MP3 audio, or WAV audio
- **Automatic incognito cookie extraction** using Chrome browser (no manual cookie management required)
- **Progress tracking** with real-time download progress bars and status updates
- **Rate limiting** to prevent YouTube restrictions (30-second minimum interval between downloads)
- **Automatic filename sanitization** to handle special characters and long titles
- **Playlist URL handling** - automatically extracts individual video URLs from playlist links
- **Error handling** with user-friendly error messages for common YouTube restrictions
- **Cross-platform support** (Windows, Linux, macOS)
- **Standalone executable** build support using PyInstaller (Windows)
- **FFmpeg integration** for audio conversion and video processing
- **Threaded downloads** to keep GUI responsive during downloads
- **Output directory selection** with browse functionality

### Technical Features
- **Core library** (`youtube_downloader.py`) with YouTubeMediaDownloader class
- **Privacy-focused workflow** using incognito browser sessions
- **Robust error handling** for unavailable videos, region restrictions, and copyright issues
- **Format availability detection** before download attempts
- **MP3 to WAV conversion** capability using pydub
- **Unicode filename support** with proper sanitization

### Dependencies
- Python 3.8+
- yt-dlp for YouTube downloading
- pydub for audio processing
- audioop-lts for audio operations (Python 3.13+ compatibility)
- FFmpeg for media conversion
- Chrome browser for cookie extraction

### Build System
- PyInstaller configuration for creating standalone Windows executables
- Virtual environment setup for development
- Requirements.txt for dependency management

[Unreleased]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.1.0...v0.2.0
[v0.1.0]: https://github.com/waweiwoowu/youtube-media-downloader/releases/tag/v0.1.0

