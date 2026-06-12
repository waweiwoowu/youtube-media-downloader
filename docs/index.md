# YouTube Media Downloader — Documentation

A desktop app (Tkinter GUI), a command-line tool, and a reusable Python library that download and
convert YouTube videos/audio to **MP4 / MP3 / WAV**, built on `yt-dlp` + `ffmpeg` + `pydub`.

This folder is the human-facing documentation. For the **engineering guide** (conventions and rules
when changing the code) see [`AGENTS.md`](../AGENTS.md); for a quick project overview see the
[`README`](../README.md).

## Start here

| If you want to… | Read |
|------------------|------|
| Install the app / CLI | [Installation](installation.md) |
| Download something (GUI or CLI) | [Usage](usage.md) |
| Fix **HTTP 403 / Forbidden** or other download failures | [Troubleshooting](troubleshooting.md) |
| Tune the 403 recovery, cookies, proxy, logging | [Configuration](configuration.md) |
| Use `ytmd` as a Python library | [Library API](library.md) |
| Understand how the code is organized | [Architecture](architecture.md) |
| Set up a dev environment / build the `.exe` | [Contributing & Building](contributing.md) |

## The one thing to know about YouTube downloaders

YouTube actively changes its site and player, so downloads periodically start failing with
**HTTP 403 / Forbidden**. This project is built around making that cheap to recover from:

1. **Update the engine** — `ytmd --update-engine` (or *Help → Update download engine* in the GUI).
   Most 403s are `yt-dlp` lagging an upstream change and are fixed by an update alone.
2. If it still fails, **edit a config file** — [`src/ytmd/resilience/clients.yaml`](../src/ytmd/resilience/clients.yaml) —
   rather than patching Python. See [Configuration](configuration.md) and [Troubleshooting](troubleshooting.md).

## Quick reference

```bash
# install (from a checkout)
python -m venv .venv && .venv\Scripts\activate     # Windows; source .venv/bin/activate elsewhere
pip install -e ".[dev]"

# run
ytmd-gui                                   # GUI
ytmd <url> --mp3 --mp4 -o ./out --name x   # CLI download
ytmd <url>                                 # CLI extract-only (title + available formats)
ytmd --update-engine                       # update yt-dlp

# environment
set YTMD_LOG_LEVEL=DEBUG                    # verbose logs (PowerShell: $env:YTMD_LOG_LEVEL="DEBUG")
```

## Document map

- [installation.md](installation.md) — Python, ffmpeg, the editable install, the Windows `.bat` quick path.
- [usage.md](usage.md) — the GUI walkthrough and every CLI flag, with examples.
- [configuration.md](configuration.md) — `clients.yaml` reference (formats, ladder, cookies, UA) and `YTMD_LOG_LEVEL`.
- [troubleshooting.md](troubleshooting.md) — the 403 playbook, common errors, and how to read the logs.
- [architecture.md](architecture.md) — package layout, the download/extraction flow, the resilience policy, typed errors.
- [library.md](library.md) — `YouTubeMediaDownloader` and `DownloadController` for use from Python.
- [contributing.md](contributing.md) — dev setup, tests/lint/types, pre-commit, CI, the standalone build, and conventions.
