# YouTube Media Downloader

A small, user-friendly desktop app (and CLI) to download and convert YouTube videos and audio.
Built with Python, Tkinter, and `yt-dlp`, it fetches YouTube content as **MP4**, **MP3**, or **WAV**.

## Features

- **Download YouTube videos and audio** as MP4, MP3, or WAV (GUI **or** CLI)
- **Config-driven 403 recovery** — when YouTube changes and downloads start failing, adapt by
  editing a YAML file (or one click to update the engine), not by patching code
- **Keeps its download engine current** — a startup notice when a newer `yt-dlp` is out; one click
  updates it and reopens the app on the new engine
- **Modern, clean GUI** with live progress feedback
- **Automatic, Unicode-preserving filename sanitization**
- **Rate limiting** to avoid YouTube restrictions
- **Cross-platform** (Windows, Linux, macOS)

## Documentation

Full guides live in [`docs/`](docs/index.md):

| Guide | What it covers |
|-------|----------------|
| [Installation](docs/installation.md) | Python, ffmpeg, the editable install, the Windows `.bat` quick path |
| [Usage](docs/usage.md) | the GUI walkthrough and every CLI flag, with examples |
| [Configuration](docs/configuration.md) | `clients.yaml` (403 ladder, cookies, formats, UA) and `YTMD_LOG_LEVEL` |
| [Troubleshooting](docs/troubleshooting.md) | the HTTP 403 playbook and common errors |
| [Library API](docs/library.md) | using `ytmd` from Python |
| [Architecture](docs/architecture.md) | how the code is organized and how a download flows |
| [Contributing & Building](docs/contributing.md) | dev setup, tests/lint/types, CI, the standalone `.exe` |

## Requirements

- Python **3.10+** (3.13+ also installs `audioop-lts` automatically)
- [`ffmpeg`](https://ffmpeg.org/) on your PATH (or fetched via `scripts/fetch_ffmpeg.py` on Windows)

`yt-dlp`, `pydub`, and the rest are installed for you (see Installation).

## Installation

```bash
git clone https://github.com/waweiwoowu/youtube-media-downloader
cd youtube-media-downloader

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS

pip install -e ".[dev]"          # the app + dev tooling (drop [dev] for runtime only)
```

**ffmpeg:** install it via your package manager (`apt install ffmpeg`, `brew install ffmpeg`) and
ensure it's on PATH, or on Windows run `python scripts/fetch_ffmpeg.py` to drop `ffmpeg.exe` at the
repo root.

> Windows quick path: `install.bat` creates the venv and installs everything; `run_gui.bat` launches the GUI.

## Usage

### GUI

```bash
ytmd-gui                 # the GUI, under the launcher (what run_gui.bat starts)
python -m ytmd.gui       # the GUI alone (engine updates then need a manual restart)
```

Paste a YouTube URL, choose your output folder and format(s), then click **Download**.

### CLI

```bash
ytmd <url>                              # extract-only: print title + available formats
ytmd <url> --mp3                        # download MP3
ytmd <url> --mp4 --wav -o ./out --name song
ytmd <url> --mp3 --proxy socks5://127.0.0.1:1080
ytmd --check-engine                     # is the download engine (yt-dlp) current?
ytmd --update-engine                    # update yt-dlp (see below)
```

Set `YTMD_LOG_LEVEL=DEBUG` for verbose diagnostics (useful when chasing a 403).

## When downloads fail with HTTP 403 / Forbidden

YouTube periodically changes its site/player and downloads start returning **403**. In order:

1. **Update the engine** — `ytmd --update-engine` (or **Help → Update download engine** in the GUI,
   which reopens the app on the new engine; the GUI also offers this whenever a 403 blocks a download).
   Most 403s are `yt-dlp` lagging an upstream change and are fixed by an update alone.
2. If it still fails, edit **`src/ytmd/resilience/clients.yaml`** — add a player client, reorder the
   recovery ladder, or turn browser cookies on. No code change, no rebuild.

More: [Troubleshooting](docs/troubleshooting.md) and [Configuration](docs/configuration.md). Background:
`.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`.

## Development

```bash
pytest                  # tests (network tests are opt-in: pytest -m network)
ruff check .            # lint
mypy src                # type-check
pre-commit install      # run ruff + mypy on every commit
```

The codebase is an installable `ytmd` package under `src/`. See
[Contributing & Building](docs/contributing.md) for the full workflow, [Architecture](docs/architecture.md)
for the design, and `AGENTS.md` for the authoritative engineering conventions.

## Building a standalone Windows executable

```bash
python scripts/fetch_ffmpeg.py     # ensure ffmpeg.exe is at the repo root
python scripts/build_exe.py        # -> dist/YouTubeMediaDownloader.exe
```

`build.bat` is a thin wrapper around `scripts/build_exe.py`. The single `.exe` bundles ffmpeg and
needs no Python install on the target machine — but it can't update its download engine, so share the
source checkout (`install.bat` + `run_gui.bat`) if you want engine updates. Details:
[Contributing & Building](docs/contributing.md#building-the-standalone-exe).

## License

[MIT](LICENSE)
