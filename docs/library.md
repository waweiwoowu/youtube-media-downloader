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
- [Quality options](#quality-options)
- [Progress hooks](#progress-hooks)
- [Errors](#errors)
- [ffmpeg setup](#ffmpeg-setup)
- [Updating the engine](#updating-the-engine)

## Quick start

```python
from ytmd import YouTubeMediaDownloader
from ytmd.postprocess.ffmpeg import configure_ffmpeg

configure_ffmpeg()  # locate ffmpeg + put it on PATH (do this once at startup)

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
| `quality_options` *(property)* | A `QualityOptions`: selectable resolutions/bitrates with estimated sizes (triggers `probe()`; see [Quality options](#quality-options)). |
| `download_audio_mp3(output_dir="./downloads", filename=None, bitrate=None, tags=True)` | Download MP3 at `bitrate` kbps (default 192); `tags` adds the video's tags and its thumbnail as cover art. Returns the output path. |
| `download_audio_wav(output_dir="./downloads", filename=None)` | Download WAV. Returns the output path. |
| `download_video_mp4(output_dir="./downloads", filename=None, max_height=None, tags=True, h264=False)` | Download MP4 (merged), at most `max_height`p (default: best); `tags` adds the tags and cover art; `h264` prefers H.264 video, which plays on older devices. Returns the output path. |
| `convert_mp3_to_wav(mp3_path)` | Convert an existing MP3 to a sibling WAV. Returns the new path. |

`filename` is without extension; it defaults to `safe_title`. A download replaces a file of the
same name in `output_dir`. Each download applies the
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
  `run_downloads`. Also sets `c.quality_options` (the fetched video's `QualityOptions`).
- `run_downloads(output_dir, filename, formats, quality=None) -> (messages, mp3_path)` — `formats` is
  any subset of `["mp3", "wav", "mp4"]`; `quality` is an optional `QualitySelection`. Returns
  human-readable result lines and the MP3 path (or `None`).
- `existing_outputs(output_dir, filename, formats) -> list[str]` — the files that `run_downloads`
  with the same arguments would replace (same name, already in `output_dir`), in MP3, WAV, MP4
  order. No network; the GUI asks before replacing them, and the CLI names them.

### Threaded helpers (for GUIs)

```python
c.fetch_info_async(url, proxy, on_success=..., on_error=...)         # on_success(title)
c.download_async(out, name, formats, on_success=..., on_error=..., quality=None)
                                                                     # on_success(results, mp3_path)
```

These run on a daemon thread and invoke your callbacks from that thread — marshal back onto your UI
thread yourself (the Tk GUI uses `root.after`).

## Quality options

`ytmd.core.quality` is pure: it reads the info dict the probe already fetched, so offering choices
costs no extra network call.

```python
from ytmd.core.quality import QualitySelection, human_size

title = c.fetch_info(url)
options = c.quality_options                 # or d.quality_options on a YouTubeMediaDownloader

for v in options.video:                     # best first
    print(v.label, human_size(v.size), v.codec)   # "1080p 33.9 MB AV1" (size of the finished MP4)
for v in options.videos(h264=True):         # the same with the compatible choice on
    print(v.label, human_size(v.size), v.codec)   # "1080p 30.2 MB H.264"
for a in options.audio:                     # MP3 bitrates, best first
    print(a.label, human_size(a.size))      # "320 kbps 8.1 MB"
print(options.source_audio, human_size(options.wav_size))   # "Opus, 131 kbps, 48 kHz" "39.0 MB"

pick = QualitySelection(max_height=720, audio_kbps=320)
print(human_size(options.total(["mp4", "mp3"], pick)))      # estimated bytes for the whole job
c.run_downloads("./out", "song", ["mp4", "mp3"], pick)
```

- `QualitySelection(max_height=None, audio_kbps=None, tags=True, h264=False)` — `None` keeps the
  defaults (best video, 192 kbps MP3). `max_height` is applied as yt-dlp's `format_sort=["res:N"]`, not a filter: it
  picks the largest resolution at or under the cap (the smallest if none fits), and the selectors in
  `clients.yaml` — including the 403 ladder's fallbacks — stay in charge. `tags` adds the video's
  tags and its thumbnail as cover art to the MP3 and MP4, never to the WAV
  ([Tags and cover art](usage.md#tags-and-cover-art)); `QualitySelection(tags=False)` leaves them out.
  `h264` is the compatible MP4: `vcodec:h264` goes before the cap in `format_sort`, so the MP4 holds
  H.264 video (YouTube offers it up to about 1080p) instead of the best stream, often AV1. It's a
  preference: without H.264, yt-dlp takes the codec it ranks next (VP9 before AV1).
- Each `VideoQuality` has `height`, `fps`, `hdr`, `size`, `codec` (`"AV1"`, `"VP9"`, `"H.264"`, …)
  and `label`. `QualityOptions.videos(h264=False)` is the list for one choice, and
  `QualityOptions.video_for(max_height, h264=False)` returns the option a cap resolves to;
  `size_of(fmt, selection)` / `total(formats, selection)` give estimated bytes (`None` when the
  length or a stream size is unknown, e.g. a live stream).
- Sizes come from each stream's `filesize` / `filesize_approx`, else bitrate × duration.
  `human_size()` formats them 1024-based; `format_duration()` gives `3:33`-style lengths.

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
    YtmdError, DownloadFailedError, ExtractionError, ForbiddenError, FormatUnavailableError,
    NetworkError, OutputDirectoryError, PostProcessError,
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
- `NetworkError` — YouTube couldn't be reached at all (DNS lookup failed, connection refused/reset,
  timeout). Raised from extraction and downloads alike, after one attempt (no ladder walk); retry once
  the network is back.
- `OutputDirectoryError` — the output directory can't be created or written to.
- `PostProcessError` — ffmpeg conversion failed.
- `DownloadFailedError` — any other download failure. Its message is the friendly one; the raw
  yt-dlp error is its `__cause__`.

`ytmd.errors.friendly_message(e)`, `is_forbidden(e)` and `is_network_error(e)` are available if you
want the same classification the app uses. `FormatUnavailableError` is raised typed before any
attempt; typed errors keep their type through a download, and any other non-403 failure surfaces as a
`DownloadFailedError`, so `except YtmdError` catches every failure a download raises.

## ffmpeg setup

Call `configure_ffmpeg()` once before downloading/converting so ffmpeg is found (only `ffmpeg` is
needed, not `ffprobe`):

```python
from ytmd.postprocess.ffmpeg import configure_ffmpeg, locate_ffmpeg
configure_ffmpeg()          # prepends ffmpeg's folder to PATH
print(locate_ffmpeg())      # the resolved ffmpeg path
```

## Updating the engine

```python
from ytmd.resilience import engine

print(engine.current_version())       # installed yt-dlp, e.g. "2026.08.19" (imports yt_dlp)
print(engine.installed_age_days())    # days since that release (no network)
print(engine.latest_available())      # newest stable on PyPI, e.g. "2026.8.19"; None if unreachable
print(engine.latest_release())        # the same, with its Python requirement: ("2026.12.6", ">=3.11")
print(engine.python_satisfies(">=3.11"))  # True / False for this Python; None if the spec is unreadable

ok, message = engine.update_engine(channel="stable", proxy=None)   # channel="nightly" adds --pre
print(message)   # "Download engine updated: yt-dlp 2026.07.04 -> 2026.08.19." / "…already up to date…"
```

- `update_engine(channel="stable", proxy=None, timeout=600) -> (bool, str)` runs
  `pip install -U "yt-dlp[default]"` against the running interpreter and reports the before → after
  version, both probed in a child process (so a no-op update is visible, and the caller never imports
  `yt_dlp` itself). **A process that has already imported `yt_dlp` keeps the old version until it
  restarts** — pip can't hot-reload a loaded module. In a frozen build (`can_self_update()` is `False`)
  it returns `(False, FROZEN_UPDATE_NOTICE)` without running anything.
- `is_update_recommended(installed, latest, age_days, channel="stable", python_ok=None) -> (bool, reason)`
  is the pure decision behind the GUI's update notice: a newer PyPI release → yes; the newest already
  installed → no; the 14-day age heuristic only when `latest` is `None` or on the nightly channel.
  `python_ok=False` (this Python can't install the newest release) → no, however old the engine is.
- `DownloadController.check_engine(force=False, proxy=None) -> EngineStatus` combines these with the
  per-user [engine update state](configuration.md#engine-update-state) — the once-a-day PyPI throttle
  and the 3-day quiet period after an update, both skipped with `force=True` — and returns `installed`,
  `age_days`, `latest`, `channel`, `recommended`, and `reason`, plus `requires_python`,
  `python_too_old` and `python_notice` (show the "needs a newer Python" `reason` now: always when
  forced, else once per release). `check_engine_async(on_result, …)` runs it on a daemon thread.
  `python_update_notice()` returns that notice from the last check's cached answer (no network), or
  `None`; the GUI's update actions show it instead of running pip.

`ytmd --check-engine` is `check_engine(force=True)`; `ytmd --update-engine` and the GUI's
*Help → Update download engine* end in `update_engine` (the GUI via the launcher — see
[Architecture → Engine updates & the launcher](architecture.md#engine-updates--the-launcher)). Updating
is the most effective fix when downloads start returning 403 — see [Troubleshooting](troubleshooting.md).
