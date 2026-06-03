# 02 — Target project structure (ideal Python layout)

The proposed end-state layout, the rationale for each choice, and a concrete current→target map. This is the file the rebuild should be measured against.

---

## 1. The layout

A **`src/` layout** with one installable package, `ytmd` (YouTube Media Downloader), split by responsibility:

```
youtube-media-downloader/
├── pyproject.toml              # single source of truth: metadata, deps, entry points, tool config
├── README.md
├── CHANGELOG.md
├── AGENTS.md                   # engineering guide (created this pass)
├── CLAUDE.md                   # Claude Code guidance (created this pass)
├── LICENSE                     # MIT (README claims MIT; add the actual file)
├── .gitignore
├── .pre-commit-config.yaml     # ruff + mypy on commit
├── .github/
│   └── workflows/
│       └── ci.yml              # lint + type + test on push/PR
│
├── src/
│   └── ytmd/
│       ├── __init__.py         # public API re-exports + __version__
│       ├── __main__.py         # `python -m ytmd` → cli.main()
│       │
│       ├── config.py           # Settings (paths, defaults, rate limit) via env/file
│       ├── errors.py           # typed exception hierarchy (see §3.4)
│       ├── logging.py          # logging setup helper — called by entry points ONLY
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── url.py          # URL normalization / playlist stripping (pure)
│       │   ├── extractor.py    # info extraction (yt-dlp), lazy, injectable opts
│       │   ├── formats.py      # format selection + availability (pure policy)
│       │   └── downloader.py   # thin orchestrator: extract → choose → download → post
│       │
│       ├── resilience/         # the 403 story — see 03 for the full design
│       │   ├── __init__.py
│       │   ├── policy.py       # ordered fallback engine (data-driven)
│       │   ├── strategies.py   # individual attempt builders (pure, no self-mutation)
│       │   ├── headers.py      # UA / header construction
│       │   └── clients.yaml    # EXTERNALIZED player-clients, formats, UAs, order
│       │
│       ├── postprocess/
│       │   ├── __init__.py
│       │   ├── ffmpeg.py       # locate/validate ffmpeg (one place, not two)
│       │   └── convert.py      # mp3↔wav etc. (pydub)
│       │
│       ├── cli/
│       │   ├── __init__.py
│       │   └── main.py         # argparse/typer CLI: download to mp3/wav/mp4
│       │
│       └── gui/
│           ├── __init__.py
│           ├── app.py          # Tk window + widgets (view only)
│           └── controller.py   # mediates GUI ↔ core; owns threading/progress
│
├── assets/
│   └── youtube_style_icon.ico  # icon stays; ffmpeg.exe does NOT live in git (see 04 §3)
│
├── scripts/
│   ├── fetch_ffmpeg.py         # download ffmpeg for the current OS (replaces committed binary)
│   └── build_exe.py            # PyInstaller wrapper (replaces build.bat logic)
│
└── tests/
    ├── conftest.py
    ├── unit/
    │   ├── test_url.py
    │   ├── test_formats.py
    │   ├── test_headers.py
    │   ├── test_errors.py
    │   └── test_resilience_policy.py
    └── integration/
        └── test_download_smoke.py   # network-gated, opt-in marker
```

---

## 2. Why these choices

### 2.1 `src/` layout
Putting the package under `src/` means tests run against the **installed** package, not whatever happens to be in the working directory. It prevents the classic "it imports in dev but not when packaged" trap (which this app is *especially* prone to, given the PyInstaller `frozen` path juggling in [youtube_gui.py:4-15](../../../youtube_gui.py#L4-L15)). Standard, boring, correct.

### 2.2 `pyproject.toml` as the single source of truth
Replaces the UTF-16 `pip freeze` and the README's contradictory inline list. Declares runtime deps loosely (`yt-dlp`, `pydub`, `audioop-lts; python_version>='3.13'`), dev deps as an optional group (`[project.optional-dependencies] dev = [...]`), the console entry point (`ytmd = "ytmd.cli.main:main"`), and tool config (ruff/mypy/pytest) in one file. See `04 §1`.

### 2.3 Split by responsibility, not by type
The package is divided into `core` / `resilience` / `postprocess` / `cli` / `gui` — each a thing the program *does*, not a Python construct. The god class dissolves into these. The win: when YouTube breaks downloads again, you go straight to `resilience/`; when conversion breaks, `postprocess/`; the GUI and CLI never need to know how either works.

### 2.4 Pure core, injectable I/O
`url.py`, `formats.py`, `headers.py`, and the policy in `resilience/` are **pure** — given inputs, they return options/decisions with no network and no global state. The only modules that touch the network are `extractor.py` and `downloader.py`, and they take their yt-dlp options as arguments. This is what makes the test net in §1 possible.

---

## 3. How the god class dissolves

### 3.1 Construction stops doing I/O
`YouTubeMediaDownloader.__init__` currently extracts on construction ([youtube_downloader.py:53](../../../youtube_downloader.py#L53)). In the target, `Downloader(url, settings)` is cheap; extraction is an explicit `downloader.probe()` (or lazy on first download). GUI construction and "fetch info" become separate, individually testable steps.

### 3.2 Six download methods → one parametrized path
The three public + three internal methods collapse to a single `_download(spec)` driven by a small table:

```python
# core/formats.py — data, not branches
MP3 = FormatProfile(selector=AUDIO_PREFER_M4A, postprocessors=[EXTRACT_MP3], ext="mp3")
WAV = FormatProfile(selector=AUDIO_PREFER_M4A, postprocessors=[EXTRACT_WAV], ext="wav")
MP4 = FormatProfile(selector="bestvideo+bestaudio/best", postprocessors=[VIDEO_MP4], ext="mp4")
```

`download_audio_mp3/wav` and `download_video_mp4` remain as one-line public wrappers (`return self._download(MP3, ...)`) so the existing call sites in `youtube_gui.py` keep working unchanged.

### 3.3 Format/UA/client constants leave the code
`USER_AGENTS` ([youtube_downloader.py:17](../../../youtube_downloader.py#L17)), the format selectors ([:336-341](../../../youtube_downloader.py#L336-L341)), and the fallback ordering ([:347-374](../../../youtube_downloader.py#L347-L374)) move into `resilience/clients.yaml`. These are exactly the values that go stale when YouTube changes — they become **data you edit**, not code you re-deploy. See `03`.

### 3.4 Typed errors replace string matching
`errors.py` defines the hierarchy; the string checks (`"403" in str(e)`) become exception types:

```python
class YtmdError(Exception): ...
class ExtractionError(YtmdError): ...
class ForbiddenError(YtmdError):      # 403 / bot-gate — drives the resilience ladder
    status = 403
class FormatUnavailableError(YtmdError): ...
class PostProcessError(YtmdError): ...
```

A small adapter classifies yt-dlp's `DownloadError`/`HTTPError` into these once, at the boundary, so the rest of the code branches on types.

### 3.5 GUI ↔ core via a controller
`gui/app.py` holds only widgets and layout. `gui/controller.py` owns the background threads, the progress hook ([youtube_gui.py:256](../../../youtube_gui.py#L256)), and the calls into `core`. The same controller is reusable headless, so the CLI and tests drive the engine identically. ffmpeg discovery moves to `postprocess/ffmpeg.py` so it isn't reimplemented in the GUI ([youtube_gui.py:4-15](../../../youtube_gui.py#L4-L15)) and the core separately.

---

## 4. Current → target file map

| Today | Goes to | Notes |
|-------|---------|-------|
| `youtube_downloader.py` `_process_playlist_url` | `core/url.py` | Pure; first unit test target. |
| `_extract_info`, `__init__` extraction cascade | `core/extractor.py` + `resilience/policy.py` | Lazy; cascade becomes the policy ladder. |
| `_get_headers`, `USER_AGENTS` | `resilience/headers.py` + `clients.yaml` | UA list externalized. |
| `_get_js_runtimes` | `core/extractor.py` (or `resilience/`) | Keep; verify option keys vs installed yt-dlp. |
| `_get_auth_options` | `resilience/strategies.py` | **Fix the `cookiesfrombrowser` tuple bug here** (`01 §3.1`). |
| `_get_available_browsers`, `_try_alternative_browsers` | `resilience/strategies.py` | Becomes pure strategy builders. |
| `_get_available_formats`, format constants | `core/formats.py` + `clients.yaml` | Profiles table (§3.2). |
| `download_audio_mp3/wav`, `download_video_mp4` + `_internal` | `core/downloader.py` | Collapse 6→1 (§3.2); keep thin public wrappers. |
| `_retry_download_with_alternatives`, `_download_with_strategy` | `resilience/policy.py` | Ordered ladder; **no `self` mutation** (`01 §3.3`). |
| `_wait_for_rate_limit` | `core/downloader.py` or `config.py` | Keep. |
| `_ensure_output_dir`, `_sanitize_title` | `core/` helpers | Keep; unit-test sanitizer. |
| `convert_mp3_to_wav` | `postprocess/convert.py` | Keep. |
| `_handle_download_error` | `errors.py` | Replace string map with typed classify (§3.4); fix dup key (`01 §3.4`). |
| `logging.basicConfig` in `__init__` | `logging.py`, called by `cli`/`gui` only | Library stops touching root logger (`01 §2.4`). |
| `youtube_gui.py` widgets | `gui/app.py` | View only. |
| `youtube_gui.py` threads/progress/ffmpeg bootstrap | `gui/controller.py` + `postprocess/ffmpeg.py` | Threading + ffmpeg discovery centralized. |
| `if __name__ == "__main__"` smoke ([:623](../../../youtube_downloader.py#L623)) | `cli/main.py` | Becomes a real CLI. |
| `install.bat`/`build.bat`/`run_gui.bat` | `pyproject` + `scripts/` | `pip install -e .[dev]`, `python -m ytmd`, `scripts/build_exe.py`. |
| `requirements.txt` (UTF-16 freeze) | `pyproject.toml` + lock | `04 §2`. |
| `ffmpeg.exe` (committed) | `scripts/fetch_ffmpeg.py` | Stop committing the binary (`04 §3`). |

---

## 5. Public API to preserve

To keep the refactor low-risk, the package should expose the same surface the GUI already uses, re-exported from `ytmd/__init__.py`:

```python
from ytmd import YouTubeMediaDownloader   # or Downloader; keep an alias

d = YouTubeMediaDownloader(url, proxy=None, progress_hook=hook)
d.probe()                       # explicit; replaces eager __init__ extraction
d.safe_title                    # unchanged
d.available_formats             # unchanged
d.download_audio_mp3(out, name) # unchanged signatures
d.download_audio_wav(out, name)
d.download_video_mp4(out, name)
d.convert_mp3_to_wav(path)
```

If `probe()` is made implicit-on-first-use, even the GUI diff shrinks to changing the import path. That is the whole point of treating this as a refactor: the externals stay put while the internals get sane.
