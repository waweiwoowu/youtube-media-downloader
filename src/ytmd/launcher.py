"""Supervisor that runs the GUI and applies engine updates *between* runs.

`run_gui.bat` and the `ytmd-gui` entry point call ``python -m ytmd.launcher``. The
launcher runs the GUI as a child process; when the GUI exits with
``EXIT_UPDATE_REQUESTED`` (42) it updates the download engine — with the GUI closed, so
no yt-dlp files are in use — and relaunches a fresh GUI that imports the newly-installed
yt-dlp. Any other exit ends the loop.

This exists because pip cannot hot-reload the already-imported ``yt_dlp``; an update only
takes effect in a fresh process (see
``.tasks/analysis/20260828_auto-update-engine/03_update_mechanisms_survey.md`` §3). The
launcher stays intentionally thin and never imports ``yt_dlp`` — the ``ytmd`` package loads the
downloader lazily and ``engine.update_engine`` probes versions in child processes — so nothing
in this process holds yt-dlp's files while pip replaces them.
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone

from ytmd.resilience import engine, engine_state

EXIT_UPDATE_REQUESTED = 42
_MAX_UPDATE_CYCLES = 3  # stop a stuck "update -> relaunch" from looping forever


def _run_gui(env=None):
    """Run the GUI as a child process on *this* interpreter; return its exit code.

    The child inherits ``YTMD_LAUNCHER=1`` so the GUI knows it is supervised and can
    request an update by exiting ``EXIT_UPDATE_REQUESTED`` instead of updating in-process.
    """
    return subprocess.run([sys.executable, "-m", "ytmd.gui"], env=env).returncode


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
    print(f"[ytmd] launcher: interpreter {sys.executable}", flush=True)
    child_env = dict(os.environ, YTMD_LAUNCHER="1")
    cycles = 0
    while True:
        code = _run_gui(env=child_env)
        if code == EXIT_UPDATE_REQUESTED and cycles < _MAX_UPDATE_CYCLES:
            cycles += 1
            _run_update()
            continue  # relaunch a fresh GUI that imports the new engine
        return code


if __name__ == "__main__":
    sys.exit(main())
