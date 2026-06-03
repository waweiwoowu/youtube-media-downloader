# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Source of truth

`AGENTS.md` at the repo root is the authoritative engineering guide (project layout, core API,
the 403 playbook, packaging, build). Read it before non-trivial changes — it overrides anything
inferred from the code. The agreed refactor direction lives under
`.tasks/analysis/20260603_refactor-and-restructure/` (start at `00_overview.md`); treat the
date-stamped analysis folders as read-only history.

## What this is

A single-developer **Tkinter desktop app** that downloads/converts YouTube media (MP4/MP3/WAV) via
`yt-dlp` + `ffmpeg` + `pydub`. Two modules, no package (yet):

- `youtube_downloader.py` — the `YouTubeMediaDownloader` core library (extraction, format choice, download, 403 recovery, audio conversion). One large class.
- `youtube_gui.py` — the GUI; imports the core, runs downloads on daemon threads with a progress bar.

## Common commands

```bash
# Install (Windows quick path)
install.bat                          # venv + pip install -r requirements.txt
run_gui.bat                          # launch the GUI

# Manual / cross-platform
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python youtube_gui.py                # GUI
python youtube_downloader.py <url>   # extract-only smoke test (title + available formats)

# Build a standalone .exe (Windows)
build.bat                            # PyInstaller → dist/YouTubeMediaDownloader.exe
```

There are **no tests, no linter, and no type checker configured yet** — adding them is Phase 0 of the
refactor plan (`.tasks/analysis/.../05_action_plan.md`).

## The 403 problem (the recurring pain point — read this)

Downloads fail with **HTTP 403 / Forbidden** whenever YouTube changes its site or player. When you
hit this:

1. **Update `yt-dlp` first** — `pip install -U yt-dlp`. Most YouTube 403s are yt-dlp lagging an
   upstream player change and are fixed by an update alone, with **no code edit**. Do this before
   touching extraction/download code.
2. Only then consider cookies (real browser session) and alternate player clients
   (`android`/`ios`/`tv`/`web_safari`).
3. The current retry ladder hard-codes user agents, format IDs, and fallback order in Python; the
   planned design moves all of that into an editable `resilience/clients.yaml`. Full root-cause
   analysis + design: `.tasks/analysis/.../03_403_resilience_strategy.md`. **Don't reinvent the
   ladder — read it first.**

## Things easy to get wrong (known, documented in the analysis)

- **The cookie path is currently inert.** `cookies_from_browser` is passed to yt-dlp under the wrong
  key (`cookies-from-browser` instead of `cookiesfrombrowser=(browser, None, None, None)`), so it is
  silently ignored. "Switch browser" / "no cookies" 403 strategies do nothing today.
- **`use_incognito` does nothing** — accepted and threaded around but never read.
- **The core reconfigures global logging** — `logging.basicConfig(level=DEBUG)` runs in `__init__`,
  mutating the root logger on every instantiation. Don't rely on this; don't copy the pattern.
- **Construction does network I/O** — building `YouTubeMediaDownloader` extracts info eagerly, so it
  can't be created offline or unit-tested without the network.
- **403 retries mutate shared instance state** (`self.cookies_from_browser`, `self.proxy`, …) and the
  GUI runs downloads on threads — avoid adding more shared-state mutation.
- **`requirements.txt` is a UTF-16 `pip freeze`**, not the curated `yt-dlp` + `pydub` the README
  claims. Edit deps in that file carefully (or migrate to `pyproject.toml` per the plan).
- **`ffmpeg.exe` is committed** to the repo — a known anti-pattern slated for removal; don't add more
  binaries.

## Preserve the public API when refactoring

The GUI depends on: `YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, use_incognito=, proxy=)`,
`.safe_title`, `.available_formats`, `.download_audio_mp3/wav(out, name)`, `.download_video_mp4(out, name)`,
`.convert_mp3_to_wav(path)`. Keep these working (or provide thin wrappers) so the GUI keeps running
through the restructure.

## Git workflow for file changes

Don't commit or push unless explicitly asked. When a turn modifies files, end the response with:

1. **A branch assessment.** If on `main`, propose a branch instead of committing directly —
   `feat/*` / `fix/*` / `docs/*` / `chore/*`, named after the change. If on a topic branch, keep
   same-concern work there and recommend a new branch for unrelated work.
2. **A Conventional Commits message** in a fenced code block, no emojis.

Don't commit generated/ignored artifacts (`downloads/`, `dist/`, `build/`, `__pycache__/`, the venv).
