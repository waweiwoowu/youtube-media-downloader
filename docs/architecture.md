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

Only `downloader.py` (and yt-dlp underneath it) touches the network. `core/` and
`resilience/strategies.py`/`policy.py` are **pure** — same inputs, same outputs, no I/O, no global
state. That purity is what makes the test suite fast and offline.

## Package layout

```
src/ytmd/
├── __init__.py          # re-exports YouTubeMediaDownloader + __version__
├── __main__.py          # `python -m ytmd` -> cli.main
├── cli.py               # argparse CLI (download + --update-engine)
├── controller.py        # DownloadController: orchestration shared by GUI + CLI
├── downloader.py        # YouTubeMediaDownloader — the core orchestrator
├── errors.py            # typed exceptions + friendly_message / is_forbidden
├── core/
│   ├── url.py           # playlist-URL normalization (pure)
│   ├── sanitize.py      # filename sanitization (pure)
│   └── formats.py       # FormatProfile table + availability detection (pure)
├── resilience/          # the 403 story
│   ├── clients.yaml     # the editable knobs (formats, ladder, cookies, UA)
│   ├── config.py        # load/parse clients.yaml -> typed config (cached)
│   ├── strategies.py    # AttemptParams -> yt-dlp options overlay (pure)
│   ├── policy.py        # run_with_resilience: base attempt + ladder walk
│   ├── headers.py       # opt-in user-agent construction
│   └── engine.py        # update_engine (pip install -U yt-dlp)
├── postprocess/
│   ├── ffmpeg.py        # locate_ffmpeg + configure_ffmpeg (one discovery site)
│   └── convert.py       # mp3 -> wav (pydub)
└── gui/
    ├── app.py           # Tk view (widgets + UI state only)
    └── __main__.py      # `python -m ytmd.gui`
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

## Typed errors

`errors.py` defines a small hierarchy so code branches on **types**, not on string matching:

```
YtmdError
├── ExtractionError        # non-403 extraction failure (private, unavailable, …)
├── ForbiddenError         # HTTP 403 / bot-gate — drives the ladder (status = 403)
├── FormatUnavailableError # requested output format not available for this video
└── PostProcessError       # ffmpeg / pydub failure
```

`is_forbidden(e)` classifies yt-dlp errors at the boundary; `friendly_message(e)` maps known failures
("Sign in to confirm…", "Private video", "Copyright", …) to user-facing text.

## ffmpeg & post-processing

`postprocess/ffmpeg.py` is the **single** place that finds ffmpeg (`locate_ffmpeg`) and wires it up for
both yt-dlp and pydub (`configure_ffmpeg` prepends its directory to `PATH` and sets
`AudioSegment.converter`). The CLI and GUI entry points call `configure_ffmpeg()` once at startup.
`postprocess/convert.py` does the MP3→WAV conversion via pydub. Don't re-implement ffmpeg discovery
elsewhere.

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
