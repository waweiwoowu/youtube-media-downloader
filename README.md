# YouTube Media Downloader

English · [繁體中文](README_zh.md)

A desktop app and command-line tool that saves YouTube videos and audio as **MP4**, **MP3** or
**WAV**: paste a link, tick the formats, click **Download**. It is built on
[yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org/), with a Tkinter
window, and runs on Windows, macOS and Linux.

> **Status:** v0.3.0 is the final release. The project is complete and no longer developed. The
> app keeps working by updating its download engine (**Help → Update download engine**).

![The app's window: a video fetched, MP3 and MP4 ticked, with their quality and size](docs/images/gui.png)

## Quick start (Windows)

1. **Install Python 3.11 or newer.** On [python.org's Windows page](https://www.python.org/downloads/windows/),
   take the *Python install manager*, which python.org recommends for most users. With the
   traditional installer, tick **Add python.exe to PATH**.
2. **Download the ZIP** (**Code → Download ZIP** on this page). **Before unzipping it:** right-click
   it → **Properties** → tick **Unblock** → **OK**, or Smart App Control may block the `.bat` files.
   Then right-click it → **Extract All**.
3. **Double-click `install.bat`.** It checks Python, builds the app's environment, and downloads
   ffmpeg (about 120 MB) unless it finds one. Deno, the JavaScript runtime yt-dlp needs for
   YouTube, comes with the app. It ends with *"Done. Start the app with start.bat."*
4. **Double-click `start.bat`.** The window opens, with no console.

Downloads go to the `downloads` folder inside the app's folder, unless you choose another. If the
window doesn't open, the log is `%LOCALAPPDATA%\ytmd\logs\ytmd.log`. More:
[Installation](docs/installation.md) and [Troubleshooting](docs/troubleshooting.md).

### Other systems, and the command line

Install Python 3.11+ and [ffmpeg](https://ffmpeg.org/) on PATH (`apt install ffmpeg`,
`brew install ffmpeg`), then:

```bash
git clone https://github.com/waweiwoowu/youtube-media-downloader
cd youtube-media-downloader
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -e .

ytmd-gui                          # the window
ytmd <url>                        # print the title and every format and quality
ytmd <url> --mp3 --mp4 -o ./out   # download
ytmd --update-engine              # update yt-dlp
```

Every flag: [Usage](docs/usage.md#cli). On Windows on ARM, install Deno or Node.js 22+ yourself
([Installation](docs/installation.md#prerequisites)).

## Features

- **MP4, MP3 and WAV**, one or several at once, from the window or the command line.
- **Quality you choose:** the video's resolution and the MP3's bitrate, each with its estimated
  size before you download.
- **Tags and cover art** in MP3 and MP4: title, artist and the video's thumbnail. On by default;
  untick *Add tags and cover art* (or pass `--no-tags`) to turn them off.
- **Compatible MP4:** tick *Compatible (H.264, up to 1080p)* (or pass `--h264`) for older phones,
  TVs and video editors that can't play AV1 or VP9.
- **Keeps its download engine current:** a notice at startup when a newer yt-dlp is out; one click
  updates it and reopens the app.
- **Recovers from HTTP 403:** when YouTube changes and downloads fail, the app retries other
  player clients, and offers the engine update. The recovery steps live in a YAML file,
  [`clients.yaml`](src/ytmd/resilience/clients.yaml), not in code.
- **Unicode filenames:** titles in any script keep their names.
- **Rate limiting** between downloads, to stay clear of YouTube's limits.

## Use responsibly

YouTube's Terms of Service restrict downloading. Download only what you have the right to save,
for personal use.

## Credits

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) does the downloading, with
  [yt-dlp-ejs](https://github.com/yt-dlp/ejs) (Unlicense, with MIT and ISC parts) for YouTube's
  JavaScript challenges.
- [Deno](https://deno.com/) (MIT) runs those challenges. pip installs it through yt-dlp's `deno`
  extra.
- [FFmpeg](https://ffmpeg.org/) converts and merges. It is not part of this repository:
  `install.bat` downloads it from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) (or its GitHub
  mirror), under its own license; the gyan.dev builds are GPLv3.

## Documentation

Full guides live in [`docs/`](docs/index.md):

| Guide | What it covers |
|-------|----------------|
| [Installation](docs/installation.md) | Python, ffmpeg, the JavaScript runtime, `install.bat` and `start.bat`, a manual install |
| [Usage](docs/usage.md) | the window, every CLI flag with examples, quality, tags |
| [Configuration](docs/configuration.md) | `clients.yaml` (403 recovery, cookies, formats) and `YTMD_LOG_LEVEL` |
| [Troubleshooting](docs/troubleshooting.md) | HTTP 403, the app not opening, ffmpeg, the logs |
| [Library API](docs/library.md) | using `ytmd` from Python |
| [Architecture](docs/architecture.md) | how the code is organized and how a download flows |
| [Contributing](docs/contributing.md) | for forks: dev setup, tests, lint, types, CI |
| [Status](docs/status.md) | the final release and what was never built |

## Development

The project is complete, and issues and pull requests are closed; forks are welcome under the MIT
license. The code is an installable `ytmd` package under `src/`:

```bash
pip install -e ".[dev]"   # the app plus pytest, ruff and mypy
pytest                    # the offline tests (network tests are opt-in: pytest -m network)
ruff check .              # lint
mypy src                  # types
```

[Contributing](docs/contributing.md) has the workflow, [Architecture](docs/architecture.md) the
design, and [`AGENTS.md`](AGENTS.md) the engineering rules. The design history, written during
development and kept as a record, is in [`.tasks/analysis/`](.tasks/analysis/README.md).

## License

[MIT](LICENSE)
