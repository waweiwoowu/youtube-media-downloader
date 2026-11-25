---
paths:
  - "src/ytmd/gui/**/*"
---

# gui: rules

The Tkinter front-end: one view that drives the shared `DownloadController`, just as the CLI does.
Read this before you change a widget, a callback, or how the GUI asks for an engine update.

## Map

| File | What it does |
|---|---|
| `gui/app.py` | `YouTubeDownloaderApp` (widgets + UI state) and `main()`, which returns the process exit code |
| `gui/__main__.py` | `python -m ytmd.gui`: hands `main()`'s exit code to `sys.exit`, so the launcher sees 42 |
| `gui/__init__.py` | Re-exports `main` |

`ytmd-gui` and `run_gui.bat` start `ytmd.launcher`, not this package: the launcher runs
`python -m ytmd.gui` as its child.

## Rules

- **GUI view (`gui/app.py`) is view-only: widgets + UI state; all work goes through the
  controller.** Check: fetches, downloads and engine checks go through
  `self.controller.*_async`, and `app.py` imports neither `yt_dlp` nor the downloader. Why: the CLI
  drives the same controller (`AGENTS.md` §6), so work done in the view is lost to it.
- **Callbacks marshal back onto the Tk thread via `root.after`. Never block the Tk main loop.**
  Check: every `on_success`, `on_error` and `on_result` callback, and the progress hook, goes
  through `self.root.after(0, ...)`. Why: Tk isn't thread-safe, and a blocked main loop freezes
  the window.
- **The supervised GUI never runs pip.** With `YTMD_LAUNCHER=1` it requests updates by exiting 42:
  `_request_engine_update` sets `exit_code` to `EXIT_UPDATE_REQUESTED` and destroys the root, and
  the launcher (`src/ytmd/launcher.py`) updates and relaunches. The in-process update is only the
  fallback for `python -m ytmd.gui` run directly, and it ends by asking for a restart. Check: the
  `YTMD_LAUNCHER` branch in `_request_engine_update`. Why: pip can't hot-reload an imported
  `yt_dlp`, so only a fresh process picks up the new engine.
- **An update request is refused while a download runs.** Check: `_request_engine_update` returns
  early on `self._download_active`. Why: exiting for the update would kill the download mid-file.

## Gotchas

- **The in-process fallback (`_update_engine_thread`) is the one job `app.py` runs on its own
  thread,** not through the controller. It runs only when the GUI isn't supervised.
- **`main()` returns the exit code; it doesn't call `sys.exit`.** `__main__.py` passes it on.
  Symptom, if that chain breaks: *Update download engine* closes the window and the launcher just
  exits, because it saw 0.
- **A frozen build shows `FROZEN_UPDATE_NOTICE` for every update action** (`can_self_update()` is
  `False`), so there is no update flow to test in the `.exe`.

## Tests

No test drives Tk. The logic behind the view is tested in `tests/unit/test_controller.py` and
`tests/unit/test_launcher.py` (`.venv\Scripts\python.exe -m pytest tests/unit/test_controller.py
tests/unit/test_launcher.py`, offline). Check a GUI change by hand: `run_gui.bat`, fetch a URL,
then download one format. That needs the network.

## Read more

- `docs/usage.md#gui`, what the user sees.
- `docs/architecture.md#engine-updates--the-launcher`, the update and relaunch flow.
- `AGENTS.md` §6 (the shared controller).
- The engine-update rules load with `src/ytmd/launcher.py`: `.claude/rules/resilience.md`.
