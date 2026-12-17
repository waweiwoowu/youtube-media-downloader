"""Supervisor that runs the GUI and applies engine updates *between* runs.

`start.bat` (as ``pythonw -m ytmd.launcher``, with no console) and the `ytmd-gui` entry
point start it. The launcher runs the GUI as a child process; when the GUI exits with
``EXIT_UPDATE_REQUESTED`` (42) it updates the download engine — with the GUI closed, so
no yt-dlp files are in use — and relaunches a fresh GUI that imports the newly-installed
yt-dlp. Any other exit ends the loop.

This exists because pip cannot hot-reload the already-imported ``yt_dlp``; an update only
takes effect in a fresh process (see
``.tasks/analysis/20260828_auto-update-engine/03_update_mechanisms_survey.md`` §3). The
launcher stays intentionally thin and never imports ``yt_dlp`` — the ``ytmd`` package loads the
downloader lazily and ``engine.update_engine`` probes versions in child processes — so nothing
in this process holds yt-dlp's files while pip replaces them.

Without a console (``sys.stdout`` is ``None`` under ``pythonw``), its own lines and the GUI
child's output go to :func:`log_path`, and an unexpected exit shows a message that points
there. With a console nothing changes.
"""

from __future__ import annotations

import os
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from ytmd.resilience import engine, engine_state

EXIT_UPDATE_REQUESTED = 42
_MAX_UPDATE_CYCLES = 3  # stop a stuck "update -> relaunch" from looping forever


def log_path() -> Path:
    """Where a console-less run writes: ``logs/ytmd.log`` beside the engine state
    (``%LOCALAPPDATA%\\ytmd`` on Windows). The previous run's is ``ytmd.log.1``."""
    return engine_state.state_dir() / "logs" / "ytmd.log"


def _open_log():
    """Keep the previous log as ``ytmd.log.1`` and open a fresh one, line-buffered so a
    crash loses nothing. ``None`` when the folder can't be written."""
    path = log_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        mode = "w"
        if path.exists():
            try:
                os.replace(path, path.with_name(path.name + ".1"))
            except OSError:  # another instance still writes it: add to it instead
                mode = "a"
        return open(path, mode, encoding="utf-8", buffering=1)
    except OSError:
        return None


def _show_crash_message(path):
    """Tell a user without a console where the details are. tkinter doesn't load yt_dlp."""
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "YouTube Media Downloader",
            f"YouTube Media Downloader stopped unexpectedly.\n\nThe details are in {path}",
        )
        root.destroy()
    except Exception:  # no display, or Tk itself is broken: the log still has it
        pass


def _run_gui(env=None, output=None):
    """Run the GUI as a child process on *this* interpreter; return its exit code.

    The child inherits ``YTMD_LAUNCHER=1`` so the GUI knows it is supervised and can
    request an update by exiting ``EXIT_UPDATE_REQUESTED`` instead of updating in-process.
    ``output`` (the log file, without a console) takes its stdout and stderr; ``None``
    inherits this process's.
    """
    cmd = [sys.executable, "-m", "ytmd.gui"]
    return subprocess.run(cmd, env=env, stdout=output, stderr=output).returncode


def _run_update():
    """Update the engine on the state's channel (GUI closed), recording the outcome in
    the out-of-repo state so the relaunched GUI can report it. Returns success (bool)."""
    state = engine_state.load_state()
    print(f"[ytmd] Updating download engine (channel: {state.channel})...", flush=True)
    ok, message = engine.update_engine(channel=state.channel)
    print(f"[ytmd] {message}", flush=True)
    when = datetime.now(timezone.utc).isoformat()
    state.last_update_result = {"ok": ok, "message": message, "when": when}
    if ok:  # even "already up to date" means the newest engine: quiet the startup nudge
        state.last_update_utc = when
    engine_state.save_state(state)
    return ok


def main(argv=None):
    """Run the GUI under supervision, applying engine updates between runs.

    Returns the child's exit code once the loop ends. A cycle cap prevents an endless
    update/relaunch loop if an update never resolves the request.
    """
    log = _open_log() if sys.stdout is None else None  # pythonw: no console
    if log is None:
        return _supervise(output=None)
    saved = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = log
    try:
        try:
            code = _supervise(output=log)
        except Exception:
            traceback.print_exc()
            code = 1
        if code not in (0, EXIT_UPDATE_REQUESTED):
            print(f"[ytmd] the app stopped unexpectedly (exit code {code})", flush=True)
            _show_crash_message(log.name)
        return code
    finally:
        sys.stdout, sys.stderr = saved
        log.close()


def _supervise(output):
    print(f"[ytmd] launcher: interpreter {sys.executable}", flush=True)
    child_env = dict(os.environ, YTMD_LAUNCHER="1")
    if output is not None:  # the child writes into the same file: one encoding
        child_env.update(PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    cycles = 0
    while True:
        code = _run_gui(env=child_env, output=output)
        if code == EXIT_UPDATE_REQUESTED and cycles < _MAX_UPDATE_CYCLES:
            cycles += 1
            _run_update()
            continue  # relaunch a fresh GUI that imports the new engine
        return code


if __name__ == "__main__":
    sys.exit(main())
