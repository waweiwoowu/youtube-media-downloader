# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Source of truth

`AGENTS.md` at the repo root is the authoritative engineering guide (package layout, core API, the
403 playbook, packaging, build, tooling). Read it before non-trivial changes — it overrides anything
inferred from the code. The refactor history lives under
`.tasks/analysis/20260603_refactor-and-restructure/` (read-only; start at `00_overview.md`); the
auto-update-engine feature design lives under `.tasks/analysis/20260828_auto-update-engine/` (start
at `00_overview.md`).

Human-facing guides (install, usage, configuration, troubleshooting, architecture, library API,
contributing/building) live under `docs/` (start at `docs/index.md`) — keep them in sync when behavior
changes.

## What this is

A single-developer **Tkinter desktop app + CLI** that downloads/converts YouTube media (MP4/MP3/WAV)
via `yt-dlp` + `ffmpeg`. It is an installable `ytmd` package under `src/`:

- `core/` — pure domain logic (URL normalization, title sanitization, format policy, quality
  choices + size estimates).
- `downloader.py` — `YouTubeMediaDownloader`, the core orchestrator (lazy extraction, one download path).
- `resilience/` — config-driven 403 recovery (`clients.yaml` + config/strategies/policy/engine/headers).
- `postprocess/` — ffmpeg discovery + audio conversion.
- `controller.py` — `DownloadController`, orchestration shared by the GUI and CLI.
- `launcher.py` — supervisor that runs the GUI and applies engine updates between runs (the GUI
  exits 42 → the launcher updates yt-dlp → relaunches it); `resilience/engine.py` + `engine_state.py`
  hold the version checks, the pip update, and the per-user (out-of-repo) state.
- `gui/app.py` — the Tk view (view-only); `cli.py` — the argparse CLI.

## Common commands

```bash
# Install (Windows quick path: install.bat, then run_gui.bat)
python -m venv .venv && .venv\Scripts\activate
pip install -e ".[dev]"

# Run
ytmd-gui                      # GUI via the launcher (= python -m ytmd.launcher)
ytmd <url> --mp3 --mp4 -o ./out --name song   # CLI download
ytmd <url>                    # CLI extract-only (title + formats)
ytmd --check-engine           # engine version + whether an update is recommended
ytmd --update-engine          # update yt-dlp (--channel nightly for pre-releases)

# Dev (run via the venv interpreter, e.g. .venv\Scripts\python.exe -m ...)
pytest                        # tests (network tests opt-in: pytest -m network)
ruff check .                  # lint
mypy src                      # type-check

# Build standalone .exe (Windows)
python scripts/fetch_ffmpeg.py && python scripts/build_exe.py    # -> dist/
```

## The 403 problem (the recurring pain point — read this)

Downloads fail with **HTTP 403 / Forbidden** whenever YouTube changes its site or player. Recovery is
**config-driven** — don't re-hard-code a retry ladder in Python:

1. **Update the engine first** — `ytmd --update-engine` (or `pip install -U yt-dlp`). Most YouTube
   403s are yt-dlp lagging an upstream change and are fixed by an update alone, no code edit.
2. Then edit **`src/ytmd/resilience/clients.yaml`** — add a player client, reorder the recovery
   ladder, or turn cookies on. The selectors and ladder are data.

Mechanism: `resilience/policy.py` (`run_with_resilience`) runs the base attempt and, on
`ForbiddenError`, walks the YAML ladder via pure `strategies.py` overlays. Full design:
`.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`.

## Things easy to get wrong

- **Don't reintroduce a hard-coded 403 ladder** or per-format download methods — use the policy and
  the `FormatProfile` table.
- **Extraction is lazy.** Constructing `YouTubeMediaDownloader` does no network; `probe()` runs on
  first access to `.safe_title` / `.available_formats` / `.info` (properties) or first download.
- **The library must not call `logging.basicConfig`** — only entry points do (they honor `YTMD_LOG_LEVEL`).
- **Errors are typed** (`errors.py`): branch on `ForbiddenError` etc., not on `"403" in str(e)`. A
  fully-exhausted 403 is re-raised as a `ForbiddenError` (not a bare `Exception`) so the GUI can offer
  an engine update on it — keep it typed.
- **Custom UA headers are off by default** (yt-dlp uses its own); re-enable via `user_agents.enabled`
  in `clients.yaml`.
- **Orchestration lives in `DownloadController`**, not the GUI/CLI front-ends; the GUI view marshals
  callbacks via `root.after`.
- **The `.bat` files are thin bridges, not logic.** `run_gui.bat` / `install.bat` / `build.bat` exist
  only to spare the user `.venv\Scripts\activate` + typing the command; keep them one-line wrappers
  over the Python entry points. When the user says "`run_gui.bat`", they mean the **Python it
  launches** (`ytmd.launcher`, which supervises the GUI), not the batch file — put behavior in
  Python, never in the `.bat`.
- **An engine update needs a fresh process.** pip can't hot-reload `yt_dlp`, so the supervised GUI
  exits 42 and `ytmd.launcher` updates + relaunches. Keep `yt_dlp` out of what the launcher and
  `--update-engine` import (`ytmd/__init__.py` and `controller.py` import the downloader lazily;
  `test_launcher.py` guards it) — a process that loaded it holds files pip must replace.
- **Engine update state lives outside the repo** (`resilience/engine_state.py` →
  `%LOCALAPPDATA%\ytmd\engine_state.json`), including the update channel — not in `clients.yaml`.
  `tests/conftest.py` isolates tests from the real file; don't bypass it.
- **ffmpeg discovery is centralized** in `postprocess/ffmpeg.py` (`configure_ffmpeg`); don't duplicate it.
  Only `ffmpeg` is required, never `ffprobe` (not shipped by `fetch_ffmpeg.py` or the `.exe`) — the
  MP3 → WAV conversion calls ffmpeg directly for that reason.
- **Deps live in `pyproject.toml`** (+ `requirements.lock`); don't reintroduce a UTF-16 `requirements.txt`.
- **`ffmpeg.exe` is not committed** — fetch it or use PATH.

## Preserve the public API when refactoring

The GUI/CLI depend (via the controller) on:
`YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)`, `.safe_title`,
`.available_formats`, `.download_audio_mp3/wav(out, name)`, `.download_video_mp4(out, name)`,
`.convert_mp3_to_wav(path)`. Keep these working (or provide thin wrappers).

## Update the changelog on every code change

**Whenever a turn modifies code, also update `CHANGELOG.md` in the same turn — this is mandatory.**
Add an entry describing the update/implementation/fix under the `## [Unreleased]` heading, in the right
group (`Added` / `Changed` / `Fixed` / `Removed`), creating the group if needed. Do it before ending
the response; don't defer it to release time. Pure non-code edits (docs, comments, the changelog
itself) don't need an entry. `CHANGELOG.md` follows Keep a Changelog + SemVer; see AGENTS.md §11.

## Git workflow for file changes

Don't commit or push unless explicitly asked. When a turn modifies files, end the response with:

1. **A branch assessment — always with a concrete, ready-to-use branch name** (e.g.
   `docs/changelog-on-every-change`), never just "create a new branch." If on `main`, propose a
   branch instead of committing directly — `feat/*` / `fix/*` / `refactor/*` / `docs/*` / `chore/*`,
   named after the change. If on a topic branch, keep same-concern work there and recommend a new,
   named branch for unrelated work.
2. **A Conventional Commits message** in a fenced code block, no emojis.

Don't commit generated/ignored artifacts (`downloads/`, `dist/`, `build/`, `__pycache__/`, the venv,
`ffmpeg.exe`).
