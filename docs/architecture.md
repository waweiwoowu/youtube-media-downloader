# Architecture

A descriptive tour of how the code is organized and how a download flows through it. For the **rules**
to follow when changing the code (the do's and don'ts), read the authoritative
[`AGENTS.md`](../AGENTS.md); this page is the map, not the law. The history and rationale of the 2026-06
refactor that produced this layout live under
[`.tasks/analysis/20260603_refactor-and-restructure/`](../.tasks/analysis/20260603_refactor-and-restructure/).

- [Layering](#layering)
- [Package layout](#package-layout)
- [The download flow](#the-download-flow)
- [Lazy extraction](#lazy-extraction)
- [The 403 resilience policy](#the-403-resilience-policy)
- [One download path](#one-download-path)
- [Typed errors](#typed-errors)
- [ffmpeg & post-processing](#ffmpeg--post-processing)
- [Engine updates & the launcher](#engine-updates--the-launcher)
- [Design principles](#design-principles)

## Layering

```
┌─────────────┐     ┌─────────────┐
│  gui/app.py │     │   cli.py    │      front-ends (view / argparse) — no business logic
└──────┬──────┘     └──────┬──────┘
       │                   │
       └─────────┬─────────┘
                 ▼
        ┌──────────────────┐
        │  controller.py   │            DownloadController — shared orchestration + threading
        └────────┬─────────┘
                 ▼
        ┌──────────────────┐
        │  downloader.py   │            YouTubeMediaDownloader — extract → choose → download → post
        └────────┬─────────┘
        ┌────────┴───────────────────────────────┐
        ▼            ▼              ▼              ▼
   ┌─────────┐  ┌──────────┐  ┌────────────┐  ┌──────────┐
   │  core/  │  │resilience/│  │postprocess/│  │ errors.py│
   └─────────┘  └──────────┘  └────────────┘  └──────────┘
   pure logic   403 policy     ffmpeg/convert  typed errors
```

Only `downloader.py` (and yt-dlp underneath it) talks to YouTube; the engine checks in
`resilience/engine.py` ask PyPI for the latest `yt-dlp` release. `core/` and
`resilience/strategies.py`/`policy.py` are **pure** — same inputs, same outputs, no I/O, no global
state. That purity is what makes the test suite fast and offline.

## Package layout

```
src/ytmd/
├── __init__.py          # re-exports YouTubeMediaDownloader (lazily) + __version__
├── __main__.py          # `python -m ytmd` -> cli.main
├── cli.py               # argparse CLI (download, --check-engine, --update-engine)
├── controller.py        # DownloadController: orchestration shared by GUI + CLI (+ check_engine)
├── downloader.py        # YouTubeMediaDownloader — the core orchestrator
├── errors.py            # typed exceptions + friendly_message / is_forbidden
├── launcher.py          # supervisor: runs the GUI, applies engine updates between runs
├── core/
│   ├── url.py           # playlist-URL normalization (pure)
│   ├── sanitize.py      # filename sanitization (pure)
│   ├── formats.py       # FormatProfile table + availability detection (pure)
│   └── quality.py       # quality choices + size estimates from the probe; selection overlay (pure)
├── resilience/          # the 403 story + the engine updater
│   ├── clients.yaml     # the editable knobs (formats, ladder, cookies, UA)
│   ├── config.py        # load/parse clients.yaml -> typed config (cached)
│   ├── strategies.py    # AttemptParams -> yt-dlp options overlay (pure)
│   ├── policy.py        # run_with_resilience: base attempt + ladder walk
│   ├── headers.py       # opt-in user-agent construction
│   ├── engine.py        # yt-dlp version/age/latest checks + channel-aware pip update
│   └── engine_state.py  # per-user update state (channel, throttle), stored outside the repo
├── postprocess/
│   ├── ffmpeg.py        # locate_ffmpeg + configure_ffmpeg (one discovery site)
│   └── convert.py       # mp3 -> wav (a direct ffmpeg call)
└── gui/
    ├── __init__.py      # re-exports main
    ├── app.py           # Tk view (widgets + UI state only)
    └── __main__.py      # `python -m ytmd.gui`
tests/                   # pytest (unit/), conftest.py
scripts/                 # fetch_ffmpeg.py, check_guides.py
docs/                    # human-facing guides (start at docs/index.md)
pyproject.toml           # packaging + tool config; requirements.lock is the pinned set
```

## The download flow

```
URL ─▶ controller.fetch_info(url, proxy)
          └▶ YouTubeMediaDownloader(url, …)        # cheap; no network
             └▶ probe()                            # network: extract info via the resilience policy
                ├▶ safe_title  (sanitize)
                └▶ available_formats (formats)

formats ─▶ controller.run_downloads(out, name, [...])
             ├▶ download_audio_mp3 / _wav / download_video_mp4
             │     └▶ _download_format(profile)
             │           ├▶ availability check (FormatUnavailableError if missing)
             │           ├▶ rate-limit wait (30s min between downloads)
             │           └▶ run_with_resilience(base, ladder, attempt)   # 403 recovery
             │                 └▶ _download(profile, …)  -> yt-dlp download + post-process
             └▶ (mp3 + wav) download mp3 once, then convert_mp3_to_wav
```

The "MP3 + WAV downloads the MP3 once then converts" rule lives in the **controller**, so both the GUI
and CLI get it for free.

## Lazy extraction

Constructing `YouTubeMediaDownloader(url, …)` does **no** network I/O — it just stores arguments and
loads the (cached) config. The actual extraction happens in `probe()`, which runs **once**, triggered
by the first access to `.info`, `.safe_title`, or `.available_formats` (all properties), or by the
first download. This separates "make the object" from "hit the network", which is what lets the GUI
construct cheaply and what makes the logic unit-testable.

## The 403 resilience policy

The heart of the project. `resilience/policy.py`:

```python
def run_with_resilience(base, ladder, attempt, logger=None):
    try:
        return attempt(base)                # happy path
    except ForbiddenError as first:         # only 403 advances to the ladder
        last = first
        for params in ladder:               # ordered, from clients.yaml
            try:
                return attempt(params)      # first success wins
            except Exception as e:          # tolerate any per-step failure
                last = e
        raise last                          # exhausted
```

- **A non-403 first failure propagates immediately** (fail fast — a private video isn't worth
  retrying).
- **Overlays are pure.** Each ladder step is an `AttemptParams` turned into a yt-dlp options fragment by
  `strategies.build_overlay` — no mutation of the downloader instance, so concurrent downloads are
  safe.
- **The ladder is data.** Order and content come from [`clients.yaml`](../src/ytmd/resilience/clients.yaml);
  see [Configuration](configuration.md).
- **It's observable.** Each step logs at INFO, so you learn which approach currently beats YouTube and
  can promote it.

`config.py` parses the YAML into a `ResilienceConfig` (cached); `strategies.build_attempts` flattens
the ladder into a list of `AttemptParams` (expanding the `format_fallback` step into one attempt per
fallback selector, for downloads only).

## One download path

The three output formats are a small data table in `core/formats.py`:

```python
MP3_PROFILE = FormatProfile(key="mp3", postprocessors=[FFmpegExtractAudio mp3 192k], ext="mp3", …)
WAV_PROFILE = FormatProfile(key="wav", postprocessors=[FFmpegExtractAudio wav],      ext="wav", …)
MP4_PROFILE = FormatProfile(key="mp4", postprocessors=[FFmpegVideoConvertor mp4], merge_output_format="mp4", …)
```

A single `_download(profile, …)` handles all three; `download_audio_mp3/wav` and `download_video_mp4`
are thin wrappers. The actual `format` selector comes from the config's primary/fallbacks (not the
profile), and postprocessor lists are deep-copied per call (yt-dlp may mutate them). This replaced six
near-duplicate methods in the pre-refactor code — don't reintroduce per-format methods.

**Quality.** Each profile's `quality_knob` names the user choice it honors: MP4 → `"video"` (a
resolution cap), MP3 → `"audio"` (the encode bitrate), WAV → `None` (lossless). A `QualitySelection`
travels from the front-end through `run_downloads` into `_download`, where `core/quality.py`'s pure
`quality_overlay` turns it into yt-dlp options: `format_sort=["res:N"]` for a cap, with
`"vcodec:h264"` before it for the compatible MP4 (sorting, not filtering, so `clients.yaml`'s
selectors and the ladder's fallbacks still apply on every attempt) and
the `FFmpegExtractAudio` `preferredquality` for a bitrate. Tags and cover art (`tags`, on by default)
are post-processors appended after a `taggable` profile's own (MP3 and MP4), plus `writethumbnail`;
the MP4's AAC re-encode arguments are keyed to the merge and convert steps, so the tag steps copy
streams. The choices themselves —
`build_quality_options(info)` — are computed during `probe()` from the info dict already fetched,
mirroring yt-dlp's pick (formats arrive sorted worst → best), so the GUI can show them with size
estimates as soon as the title appears. The source-audio pick restates `clients.yaml`'s audio
`primary` selector in Python; `tests/unit/test_audio_selection.py` runs the real selector through
yt-dlp's own format-selection code and fails if the two disagree; `test_video_selection.py` does
the same for the MP4's video stream, codec included.

## Typed errors

`errors.py` defines a small hierarchy so code branches on **types**, not on string matching:

```
YtmdError
├── ExtractionError        # non-403 extraction failure (private, unavailable, …)
├── ForbiddenError         # HTTP 403 / bot-gate — drives the ladder (status = 403)
├── FormatUnavailableError # requested output format not available for this video
├── NetworkError           # YouTube unreachable (DNS lookup, refused/reset connection, timeout)
├── OutputDirectoryError   # the output directory can't be created or written to
├── PostProcessError       # ffmpeg failure
└── DownloadFailedError    # any other download failure (friendly message; raw error as __cause__)
```

`is_network_error(e)` and `is_forbidden(e)` classify yt-dlp errors at the boundary (network first —
it inspects the exception's cause chain, so it works with localized Windows messages too).
`is_forbidden` answers from the first HTTP status in the cause chain (`status` on yt-dlp's
`HTTPError`), and reads the text for "403" / "Forbidden" only when no link carries one, so a 404
that merely mentions "403" never walks the ladder. `friendly_message(e)` maps known failures
("Sign in to confirm…", "Private video", "Copyright", …) to user-facing text.

## ffmpeg & post-processing

`postprocess/ffmpeg.py` is the **single** place that finds ffmpeg (`find_ffmpeg` / `locate_ffmpeg`);
`configure_ffmpeg` prepends its directory to `PATH`, and the CLI and GUI entry points call it once at
startup. yt-dlp gets the path explicitly (`ffmpeg_location`). `postprocess/convert.py` does the
MP3→WAV conversion by running that ffmpeg directly (16-bit PCM, the source's rate and channels). Only
`ffmpeg` is needed — not `ffprobe`, which `scripts/fetch_ffmpeg.py` doesn't fetch (pydub, which
this replaced, required it). Don't re-implement ffmpeg discovery elsewhere.

yt-dlp's JavaScript runtime is Deno, installed with the app by yt-dlp's `deno` extra (not on Windows
on ARM); `downloader._get_js_runtimes()` passes the `deno` beside `sys.executable`, plus Node or Bun
from `PATH`, and the engine update (`engine.engine_package()`) installs the same extras.

## Engine updates & the launcher

Most 403s are cured by a newer `yt-dlp` — but pip can't hot-reload a module a running process has
already imported, so an update only takes effect in a **fresh process**. The GUI therefore runs under a
thin supervisor, `launcher.py`:

```
start.bat / ytmd-gui ─▶ python -m ytmd.launcher   (start.bat: pythonw, no console)
    loop:
        code = run the GUI child (python -m ytmd.gui, env YTMD_LAUNCHER=1)
        if code == 42 (EXIT_UPDATE_REQUESTED), at most 3 times:
            engine.update_engine(channel)   # GUI closed: nothing holds yt-dlp's files
            record the outcome in engine_state
            continue                        # relaunch — the new GUI imports the new yt-dlp
        return code
```

- **One request path in the GUI.** *Help → Update download engine*, the startup notice, and the 403
  prompt all call `_request_engine_update`, which (refusing while a download runs) exits with code 42.
  The relaunched GUI reports the recorded outcome once. Without the launcher (`python -m ytmd.gui`) the
  GUI updates in place and asks for a manual restart; `ytmd --update-engine` is the CLI's direct path.
- **The launcher never imports `yt_dlp`.** `ytmd/__init__.py` and `controller.py` import the downloader
  lazily, and `update_engine` probes versions in a child process — otherwise the launcher would hold
  yt-dlp's native dependencies open while pip replaces them (Windows can't delete a loaded DLL, so pip
  leaves the old copy behind). A test in `tests/unit/test_launcher.py` guards this.
- **Detection is cheap and never blocks.** At startup `controller.check_engine_async` compares the
  installed version with PyPI's latest release — at most once a day, reusing that answer in between —
  and the GUI shows a notice when a newer one exists. The 14-day age heuristic applies only when PyPI
  can't be reached or on the nightly channel (PyPI's latest *stable* can't reveal nightly builds), and
  the notice stays quiet for 3 days after a successful update. The same PyPI answer carries the
  release's `requires_python`: when this Python can't install it, the notice (once per release) and
  every update action say "needs a newer Python" instead of running pip. The decision itself,
  `engine.is_update_recommended`, is pure.
- **State lives outside the repo** (`resilience/engine_state.py`, e.g.
  `%LOCALAPPDATA%\ytmd\engine_state.json`), so a routine update changes no git-tracked file; a missing
  or corrupt file falls back to defaults. See
  [Configuration → Engine update state](configuration.md#engine-update-state).

Design record: [`.tasks/analysis/20260828_auto-update-engine/`](../.tasks/analysis/20260828_auto-update-engine/).

## Design principles

1. **Front-ends are thin.** GUI and CLI hold no business logic; orchestration is in the controller,
   the engine in the downloader.
2. **Pure where possible.** URL/sanitize/formats and the resilience overlays/policy are pure and
   directly unit-tested.
3. **The volatile stuff is data.** Player clients, format selectors, the recovery order, the UA pool —
   all in `clients.yaml`, because they're what YouTube forces you to change.
4. **The library is well-behaved.** It never calls `logging.basicConfig` (only entry points do, honoring
   `YTMD_LOG_LEVEL`); construction does no I/O.
5. **The public API is stable.** See [Library API](library.md) — the GUI/CLI and external callers
   depend on it.
