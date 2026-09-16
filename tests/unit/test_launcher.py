"""Tests for the launcher supervisor loop (Phase 3): exit-code -> action mapping."""

import subprocess
import sys

import ytmd.launcher as launcher
from ytmd.resilience import engine_state


def test_update_processes_do_not_load_yt_dlp():
    # The launcher (and `ytmd --update-engine`) run pip while alive; if they had imported
    # yt_dlp, its native deps' files would be held open (locked on Windows) as pip replaces
    # them. Checked in a fresh interpreter, since this test process has yt_dlp loaded.
    code = "import sys, ytmd.launcher, ytmd.cli; sys.exit(1 if 'yt_dlp' in sys.modules else 0)"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


def test_normal_exit_ends_loop(monkeypatch):
    runs = []
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None: runs.append(1) or 0)
    updated = []
    monkeypatch.setattr(launcher, "_run_update", lambda: updated.append(1) or True)

    assert launcher.main() == 0
    assert len(runs) == 1 and updated == []  # one launch, no update


def test_update_request_triggers_update_then_relaunch(monkeypatch):
    # GUI asks for update once (42), then exits cleanly (0).
    codes = iter([launcher.EXIT_UPDATE_REQUESTED, 0])
    runs = []
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None: runs.append(1) or next(codes))
    updated = []
    monkeypatch.setattr(launcher, "_run_update", lambda: updated.append(1) or True)

    assert launcher.main() == 0
    assert len(runs) == 2 and len(updated) == 1  # relaunched once after one update


def test_update_cycle_cap_prevents_infinite_loop(monkeypatch):
    # GUI keeps asking for updates forever; the cap must stop it.
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None: launcher.EXIT_UPDATE_REQUESTED)
    updates = []
    monkeypatch.setattr(launcher, "_run_update", lambda: updates.append(1) or True)

    assert launcher.main() == launcher.EXIT_UPDATE_REQUESTED
    assert len(updates) == launcher._MAX_UPDATE_CYCLES  # capped, not infinite


def test_run_gui_sets_launcher_env(monkeypatch):
    seen = {}

    class _Proc:
        returncode = 0

    def fake_run(cmd, env=None):
        seen["cmd"] = cmd
        seen["env"] = env
        return _Proc()

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    launcher._run_gui(env={"YTMD_LAUNCHER": "1"})
    assert seen["cmd"][1:] == ["-m", "ytmd.gui"]
    assert seen["env"]["YTMD_LAUNCHER"] == "1"


def test_run_update_uses_state_channel_and_records_outcome(monkeypatch):
    state = engine_state.EngineState(channel="nightly")
    monkeypatch.setattr(launcher.engine_state, "load_state", lambda: state)
    saved = {}
    monkeypatch.setattr(launcher.engine_state, "save_state", lambda s: saved.update(state=s) or True)
    seen = {}

    def fake_update(channel="stable"):
        seen["channel"] = channel
        return True, "Download engine updated: yt-dlp 2026.7.4 -> 2026.8.19."

    monkeypatch.setattr(launcher.engine, "update_engine", fake_update)

    assert launcher._run_update() is True
    assert seen["channel"] == "nightly"                     # used the state's channel
    assert saved["state"].last_update_result["ok"] is True  # outcome recorded for the relaunch
    # success (a no-op "already up to date" too) quiets the relaunched GUI's startup nudge
    assert saved["state"].last_update_utc == saved["state"].last_update_result["when"]


def test_run_update_failure_keeps_nudge(monkeypatch):
    state = engine_state.EngineState()
    monkeypatch.setattr(launcher.engine_state, "load_state", lambda: state)
    monkeypatch.setattr(launcher.engine_state, "save_state", lambda s: True)
    monkeypatch.setattr(launcher.engine, "update_engine", lambda channel="stable": (False, "boom"))

    assert launcher._run_update() is False
    assert state.last_update_result["ok"] is False  # the failure is still reported once
    assert state.last_update_utc is None            # but the engine may be stale: no quiet period
