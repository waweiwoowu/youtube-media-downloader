# Library API

`ytmd` is usable as a Python library, not just via the GUI/CLI. There are two entry points: the
low-level **`YouTubeMediaDownloader`** (one video, full control) and the higher-level
**`DownloadController`** (the orchestration the GUI/CLI use, including the MP3+WAV rule and optional
threading).

This surface is intentionally **stable** — see [Architecture](architecture.md) for how it fits
together and [`AGENTS.md`](../AGENTS.md) for the contract maintainers must preserve.

- [Quick start](#quick-start)
- [YouTubeMediaDownloader](#youtubemediadownloader)
- [DownloadController](#downloadcontroller)
- [Progress hooks](#progress-hooks)
- [Errors](#errors)
- [ffmpeg setup](#ffmpeg-setup)
- [Updating the engine](#updating-the-engine)

## Quick start

```python
from ytmd import YouTubeMediaDownloader
from ytmd.postprocess.ffmpeg import configure_ffmpeg

configure_ffmpeg()  # locate ffmpeg + point pydub at it (do this once at startup)

d = YouTubeMediaDownloader("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
print(d.safe_title)            # triggers extraction (network) on first access
print(d.available_formats)     # {'mp4': True, 'mp3': True, 'wav': True}

mp3 = d.download_audio_mp3("./downloads")   # -> path to the .mp3
```

## YouTubeMediaDownloader

```python
from ytmd import YouTubeMediaDownloader

d = YouTubeMediaDownloader(
    url,                       # YouTube URL (playlist watch?v=…&list=… is reduced to the video)
    cookies_from_browser=None, # e.g. "chrome"/"firefox"/"edge" for the base attempt
    progress_hook=None,        # yt-dlp progress hook (see below)
    proxy=None,                # e.g. "socks5://127.0.0.1:1080"
)
```

Construction does **no network I/O**. Extraction is lazy via `probe()`.

| Member | Description |
|--------|-------------|
| `probe()` | Run extraction (network). Idempotent — runs once, lazily. Usually you don't call it directly. |
| `info` *(property)* | The raw yt-dlp info dict (triggers `probe()`). |
| `safe_title` *(property)* | Sanitized title, safe as a filename (triggers `probe()`). |
| `available_formats` *(property)* | `{"mp4": bool, "mp3": bool, "wav": bool}` (triggers `probe()`). |
| `download_audio_mp3(output_dir="./downloads", filename=None)` | Download MP3 (192 kbps). Returns the output path. |
| `download_audio_wav(output_dir="./downloads", filename=None)` | Download WAV. Returns the output path. |
| `download_video_mp4(output_dir="./downloads", filename=None)` | Download MP4 (merged). Returns the output path. |
| `convert_mp3_to_wav(mp3_path)` | Convert an existing MP3 to a sibling WAV. Returns the new path. |

`filename` is without extension; it defaults to `safe_title`. Each download applies the
[403 resilience policy](architecture.md#the-403-resilience-policy) and the 30-second rate limit.

```python
d = YouTubeMediaDownloader(url, cookies_from_browser="chrome", proxy="socks5://127.0.0.1:1080")
if d.available_formats["mp4"]:
    path = d.download_video_mp4("./out", filename="clip")
```

## DownloadController

Use this if you want the same behavior as the front-ends — notably the **"MP3 + WAV downloads the MP3
once then converts"** rule — and optional background threading.

```python
from ytmd.controller import DownloadController

c = DownloadController(progress_hook=None)

title = c.fetch_info(url, proxy=None)                  # constructs the downloader + probes
results, mp3_path = c.run_downloads("./out", "song", ["mp3", "wav", "mp4"])
for line in results:                                   # ["MP3 saved at: …", "WAV saved at: …", …]
    print(line)
```

- `fetch_info(url, proxy=None) -> str` — build the downloader, extract, return the title. Call before
  `run_downloads`.
- `run_downloads(output_dir, filename, formats) -> (messages, mp3_path)` — `formats` is any subset of
  `["mp3", "wav", "mp4"]`. Returns human-readable result lines and the MP3 path (or `None`).

### Threaded helpers (for GUIs)

```python
c.fetch_info_async(url, proxy, on_success=..., on_error=...)         # on_success(title)
c.download_async(out, name, formats, on_success=..., on_error=...)   # on_success(results, mp3_path)
```

These run on a daemon thread and invoke your callbacks from that thread — marshal back onto your UI
thread yourself (the Tk GUI uses `root.after`).

## Progress hooks

`progress_hook` is a standard yt-dlp progress hook: a callable receiving a dict with `status`
(`"downloading"` / `"finished"`), `downloaded_bytes`, `total_bytes` / `total_bytes_estimate`, `speed`,
etc.

```python
def on_progress(d):
    if d["status"] == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if total:
            print(f"{d['downloaded_bytes'] / total * 100:.1f}%")

c = DownloadController(progress_hook=on_progress)
```

## Errors

Branch on the typed hierarchy in `ytmd.errors` rather than on strings:

```python
from ytmd.errors import (
    YtmdError, ExtractionError, ForbiddenError, FormatUnavailableError, PostProcessError,
)

try:
    d.download_audio_mp3("./out")
except YtmdError as e:
    print("download failed:", e)
```

- `ForbiddenError` — HTTP 403 (drives the resilience ladder internally). When the whole ladder is
  exhausted it is re-raised as a `ForbiddenError` carrying a friendly "update the engine" message, so
  callers can branch on the type (the GUI does, to offer an engine update).
- `ExtractionError` — non-403 extraction failure (private/unavailable/region-locked).
- `FormatUnavailableError` — the requested format isn't available for that video.
- `PostProcessError` — ffmpeg/pydub conversion failed.

`ytmd.errors.friendly_message(e)` and `is_forbidden(e)` are available if you want the same
classification the app uses. `FormatUnavailableError` is raised typed before any attempt; a
non-403 failure that exhausts the ladder surfaces as a generic `Exception` with a friendly message.

## ffmpeg setup

Call `configure_ffmpeg()` once before downloading/converting so yt-dlp and pydub can find ffmpeg:

```python
from ytmd.postprocess.ffmpeg import configure_ffmpeg, locate_ffmpeg
configure_ffmpeg()          # PATH + pydub wiring
print(locate_ffmpeg())      # the resolved ffmpeg path
```

## Updating the engine

```python
from ytmd.resilience import engine

print(engine.current_version())       # installed yt-dlp, e.g. "2026.08.19" (imports yt_dlp)
print(engine.installed_age_days())    # days since that release (no network)
print(engine.latest_available())      # newest stable on PyPI, e.g. "2026.8.19"; None if unreachable

ok, message = engine.update_engine(channel="stable", proxy=None)   # channel="nightly" adds --pre
print(message)   # "Download engine updated: yt-dlp 2026.07.04 -> 2026.08.19." / "…already up to date…"
```

- `update_engine(channel="stable", proxy=None, timeout=600) -> (bool, str)` runs
  `pip install -U "yt-dlp[default]"` against the running interpreter and reports the before → after
  version, both probed in a child process (so a no-op update is visible, and the caller never imports
  `yt_dlp` itself). **A process that has already imported `yt_dlp` keeps the old version until it
  restarts** — pip can't hot-reload a loaded module. In a frozen build (`can_self_update()` is `False`)
  it returns `(False, FROZEN_UPDATE_NOTICE)` without running anything.
- `is_update_recommended(installed, latest, age_days, channel="stable") -> (bool, reason)` is the pure
  decision behind the GUI's update notice: a newer PyPI release → yes; the newest already installed →
  no; the 14-day age heuristic only when `latest` is `None` or on the nightly channel.
- `DownloadController.check_engine(force=False, proxy=None) -> EngineStatus` combines these with the
  per-user [engine update state](configuration.md#engine-update-state) — the once-a-day PyPI throttle
  and the 3-day quiet period after an update, both skipped with `force=True` — and returns `installed`,
  `age_days`, `latest`, `channel`, `recommended`, and `reason`. `check_engine_async(on_result, …)` runs
  it on a daemon thread.

`ytmd --check-engine` is `check_engine(force=True)`; `ytmd --update-engine` and the GUI's
*Help → Update download engine* end in `update_engine` (the GUI via the launcher — see
[Architecture → Engine updates & the launcher](architecture.md#engine-updates--the-launcher)). Updating
is the most effective fix when downloads start returning 403 — see [Troubleshooting](troubleshooting.md).
