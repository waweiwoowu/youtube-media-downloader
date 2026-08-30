# AGENTS.md — youtube-media-downloader Engineering Guide

Authoritative engineering guide for this repository. Read it before making non-trivial
changes — it overrides anything inferred from the code.

---

## §1 — Repository Overview

A small, single-developer **desktop app + CLI** that downloads and converts YouTube videos/audio to
**MP4 / MP3 / WAV**, built on `yt-dlp` + `ffmpeg` + `pydub`, with a **Tkinter** GUI. The code is an
installable `ytmd` package under `src/`; a reusable core library is driven by a thin GUI and a CLI
through a shared controller.

The 2026-06 refactor that produced this layout is recorded under
`.tasks/analysis/20260603_refactor-and-restructure/` (read-only history; start at `00_overview.md`).
The auto-update-engine feature is designed under `.tasks/analysis/20260828_auto-update-engine/`
(start at `00_overview.md`).

End-user and contributor guides live under `docs/` (start at `docs/index.md`): installation, usage,
configuration (`clients.yaml`), troubleshooting (the 403 playbook), architecture, the library API, and
contributing/building. This file (`AGENTS.md`) remains authoritative for engineering rules; keep `docs/`
in sync when behavior changes.

---

## §2 — Getting Started

### Prerequisites
- Python **3.10+** (3.13+ also pulls `audioop-lts`). The floor is 3.10 because `yt-dlp-ejs` requires it.
- `ffmpeg` on PATH, or `python scripts/fetch_ffmpeg.py` (Windows) to place `ffmpeg.exe` at the repo root.

### Setup
```bash
python -m venv .venv
.venv\Scripts\activate                # Windows  (source .venv/bin/activate elsewhere)
pip install -e ".[dev]"               # app + dev tooling
```
Windows convenience: `install.bat` (venv + install), `run_gui.bat` (launch GUI). These `.bat` files
are **thin bridges** to the Python entry points — one-liners that spare you `.venv\Scripts\activate`
plus the full command; keep them logic-free and put behavior in Python. A reference to "`run_gui.bat`"
means the Python it launches (the GUI, and `ytmd.launcher` once the auto-update feature lands), not
the script itself.

### Run
```bash
ytmd-gui              # or: python -m ytmd.gui
ytmd <url> --mp3 --mp4 -o ./out       # CLI download
ytmd <url>            # CLI extract-only (title + available formats)
ytmd --update-engine  # update yt-dlp
```

---

## §3 — Project Structure

```
src/ytmd/
├── __init__.py          # re-exports YouTubeMediaDownloader, __version__
├── __main__.py          # python -m ytmd -> cli.main
├── cli.py               # argparse CLI (download + --update-engine)
├── controller.py        # DownloadController: orchestration shared by GUI + CLI
├── downloader.py        # YouTubeMediaDownloader — the core orchestrator
├── errors.py            # typed exception hierarchy + friendly_message / is_forbidden
├── core/                # url.py, sanitize.py, formats.py (pure domain logic)
├── resilience/          # the 403 story: clients.yaml + config/strategies/policy/engine/headers
├── postprocess/         # ffmpeg.py (discovery + configure_ffmpeg), convert.py (mp3->wav)
└── gui/                 # app.py (Tk view), __init__/__main__
tests/                   # pytest (unit/), conftest.py
scripts/                 # fetch_ffmpeg.py, build_exe.py, launch_gui.py
docs/                    # human-facing guides (start at docs/index.md)
pyproject.toml           # packaging + tool config; requirements.lock is the pinned set
```

Module boundaries: `core/` and `resilience/strategies.py`/`policy.py` are **pure** (no network, no
global state); only `downloader.py` touches yt-dlp's network calls. Keep it that way.

---

## §4 — Core Library Conventions (`downloader.py`)

- **Public API** (keep stable — the GUI/CLI depend on it):
  `YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)`, `.safe_title`,
  `.available_formats`, `.download_audio_mp3/wav(out, name)`, `.download_video_mp4(out, name)`,
  `.convert_mp3_to_wav(path)`.
- **Construction does no network I/O.** Extraction is lazy: `probe()` runs once on first access to
  `.info` / `.safe_title` / `.available_formats` (all properties) or the first download.
- **One download path.** The three formats are a `FormatProfile` table (`core/formats.py`); a single
  `_download(profile, ..., params)` handles all of them. Don't reintroduce per-format methods.
- **Typed errors** (`errors.py`): code raises `ForbiddenError` (403), `ExtractionError`,
  `FormatUnavailableError`, `PostProcessError` — branch on types, never on `"403" in str(e)`.
- **No 403 retry logic by hand** — it goes through the resilience policy (§5).
- **Logging:** the library only does `logging.getLogger(__name__)`. Entry points (`cli.main`,
  `gui.app.main`) call `logging.basicConfig` and honor `YTMD_LOG_LEVEL`.
- Rate limiting (`MIN_DOWNLOAD_INTERVAL = 30s`) and Unicode-preserving filename sanitization are
  intentional — keep them.

---

## §5 — The 403 / "Forbidden" Problem (read before touching downloads)

403s recur whenever YouTube changes its site/player. The recovery is **config-driven** — do not
re-hard-code a ladder in Python.

1. **Update `yt-dlp` first.** `ytmd --update-engine` (or `pip install -U yt-dlp`). Most 403s are
   yt-dlp lagging an upstream change and need no code edit.
2. **Edit `src/ytmd/resilience/clients.yaml`** — the format selectors and the ordered recovery
   `ladder` (cookie sources, player clients, proxy, format fallbacks) are data. Add/reorder steps there.

How it works (`resilience/`):
- `config.py` loads `clients.yaml`; `strategies.py` turns an `AttemptParams` into a yt-dlp options
  overlay (pure — no instance mutation); `policy.py`'s `run_with_resilience` runs the base attempt
  and, on `ForbiddenError`, walks the ladder (fail-fast on a non-403 first attempt; tolerant of
  per-step failures); `engine.py` updates yt-dlp.
- UA headers are **off by default** (yt-dlp uses its own per-client headers); re-enable via
  `user_agents.enabled` in the YAML.
- **A ladder-exhausted 403 is re-raised as a typed `ForbiddenError`** (carrying the friendly "update
  the engine" message), not a bare `Exception`, so front-ends can branch on it. The GUI catches it on
  both fetch and download and **prompts to update the download engine** (`resilience/engine.update_engine`);
  because pip can't hot-reload the already-imported `yt_dlp`, the prompt tells the user to restart the
  app for the update to take effect.

Design rationale: `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`.

---

## §6 — GUI & CLI Conventions

- **Shared controller.** `controller.DownloadController` owns the orchestration (`fetch_info`,
  `run_downloads` — including the "mp3 + wav downloads the mp3 once then converts" rule) and the
  GUI's threading (`*_async` helpers). The GUI and CLI both drive it; put orchestration there, not in
  a front-end.
- **GUI view (`gui/app.py`) is view-only.** Widgets + UI state; all work goes through the controller;
  callbacks marshal back onto the Tk thread via `root.after`. Never block the Tk main loop.
- **CLI (`cli.py`)** is argparse-based and reuses the controller. `ytmd <url>` with no format flags
  is extract-only.

---

## §7 — ffmpeg

- yt-dlp and pydub both shell out to ffmpeg. Discovery + PATH + `pydub.AudioSegment.converter` are
  centralized in `postprocess/ffmpeg.py` (`locate_ffmpeg`, `configure_ffmpeg`); the CLI/GUI entry
  points call `configure_ffmpeg()` once at startup. Don't re-implement ffmpeg discovery elsewhere.
- `ffmpeg.exe` is **not** committed — fetch it (`scripts/fetch_ffmpeg.py`) or rely on PATH. The
  PyInstaller build bundles it from the local copy.

---

## §8 — Dependencies & Packaging

- `pyproject.toml` is the single source of truth: runtime deps (`yt-dlp[default]`, `yt-dlp-ejs`,
  `pydub`, `audioop-lts` for 3.13+, `pyyaml`), `dev` and `build` extras, and the `ytmd` / `ytmd-gui`
  entry points. `requirements.lock` (UTF-8, generated by `pip-compile`) is the pinned reproducible set.
- Do **not** reintroduce a hand-edited or UTF-16 `requirements.txt`.

---

## §9 — Build (standalone `.exe`)

```bash
python scripts/fetch_ffmpeg.py     # ffmpeg.exe at repo root
python scripts/build_exe.py        # -> dist/YouTubeMediaDownloader.exe
```
`build.bat` is a thin shim over `build_exe.py`. The build bundles `clients.yaml` (package data) and
collects all `ytmd` submodules.

---

## §10 — Tooling & CI

- **Tests:** `pytest` (network tests are marked `network` and excluded by default; run with
  `pytest -m network`). Keep the pure modules unit-tested without the network.
- **Lint/type:** `ruff check .` and `mypy src` must pass. `.pre-commit-config.yaml` runs them on commit.
- **CI:** `.github/workflows/ci.yml` runs ruff + mypy once and pytest across Python 3.10–3.13. Keep it green.

---

## §11 — Task Tracking & Changelog

- `.tasks/analysis/` — technical analysis artifacts under `YYYYMMDD_<name>/`; treat date-stamped
  folders as read-only history.
- **`CHANGELOG.md` is updated on every code change — this is mandatory, not optional.** It follows
  [Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org). Whenever a change
  modifies code (a feature, implementation, fix, refactor, or removal), add a matching entry under the
  `## [Unreleased]` heading in the correct group (`Added` / `Changed` / `Fixed` / `Removed`), creating
  the group if it doesn't exist yet. Do this in the **same turn** as the code change, before ending the
  response — don't defer it to release time. Pure non-code edits (docs, comments, the changelog itself)
  don't need an entry. Current release: `0.2.1`.

---

## §12 — Working Agreements

- **Don't commit or push unless asked.** Recommend a branch + Conventional Commits message, always
  giving a **concrete, ready-to-use branch name** (e.g. `docs/changelog-on-every-change`), never just
  "create a new branch"; if on `main`, propose a `feat/*` / `fix/*` / `refactor/*` / `docs/*` /
  `chore/*` branch named after the change.
- **Update `CHANGELOG.md` (`[Unreleased]`) in the same turn as any code change** (§11).
- **Preserve the public core API** (§4) so the GUI and CLI keep working.
- **For 403 fixes, update `yt-dlp` and edit `clients.yaml` before editing extraction code** (§5).
- **Don't commit** generated/ignored artifacts (`downloads/`, `dist/`, `build/`, `__pycache__/`, the
  venv) or binaries (`ffmpeg.exe`).
- Don't silently diverge from `.tasks/` plans; update them if the direction changes.
