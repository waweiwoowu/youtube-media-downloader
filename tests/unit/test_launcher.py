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
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: runs.append(1) or 0)
    updated = []
    monkeypatch.setattr(launcher, "_run_update", lambda: updated.append(1) or True)

    assert launcher.main() == 0
    assert len(runs) == 1 and updated == []  # one launch, no update


def test_update_request_triggers_update_then_relaunch(monkeypatch):
    # GUI asks for update once (42), then exits cleanly (0).
    codes = iter([launcher.EXIT_UPDATE_REQUESTED, 0])
    runs = []
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: runs.append(1) or next(codes))
    updated = []
    monkeypatch.setattr(launcher, "_run_update", lambda: updated.append(1) or True)

    assert launcher.main() == 0
    assert len(runs) == 2 and len(updated) == 1  # relaunched once after one update


def test_update_cycle_cap_prevents_infinite_loop(monkeypatch):
    # GUI keeps asking for updates forever; the cap must stop it.
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: launcher.EXIT_UPDATE_REQUESTED)
    updates = []
    monkeypatch.setattr(launcher, "_run_update", lambda: updates.append(1) or True)

    assert launcher.main() == launcher.EXIT_UPDATE_REQUESTED
    assert len(updates) == launcher._MAX_UPDATE_CYCLES  # capped, not infinite


def test_run_gui_sets_launcher_env(monkeypatch):
    seen = {}

    class _Proc:
        returncode = 0

    def fake_run(cmd, env=None, stdout=None, stderr=None):
        seen["cmd"] = cmd
        seen["env"] = env
        seen["stdout"], seen["stderr"] = stdout, stderr
        return _Proc()

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    launcher._run_gui(env={"YTMD_LAUNCHER": "1"})
    assert seen["cmd"][1:] == ["-m", "ytmd.gui"]
    assert seen["env"]["YTMD_LAUNCHER"] == "1"
    assert seen["stdout"] is None and seen["stderr"] is None  # with a console: inherited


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


# --- start.bat runs the launcher on pythonw: no console, so sys.stdout is None ---------------


def _no_console(monkeypatch, tmp_path):
    log = tmp_path / "logs" / "ytmd.log"
    monkeypatch.setattr(launcher, "log_path", lambda: log)
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    shown = []
    monkeypatch.setattr(launcher, "_show_crash_message", lambda path: shown.append(path))
    return log, shown


def test_without_a_console_the_gui_child_writes_to_the_log(monkeypatch, tmp_path):
    log, _ = _no_console(monkeypatch, tmp_path)
    seen = {}

    class _Proc:
        returncode = 0

    def fake_run(cmd, env=None, stdout=None, stderr=None):
        seen.update(env=env, stdout=stdout, stderr=stderr)
        return _Proc()

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    assert launcher.main() == 0
    assert seen["stdout"] is seen["stderr"]
    assert seen["stdout"].name == str(log)
    assert seen["env"]["PYTHONIOENCODING"] == "utf-8"  # one encoding in the file
    assert "[ytmd] launcher: interpreter" in log.read_text(encoding="utf-8")
    assert sys.stdout is None  # restored once the launcher is done


def test_without_a_console_the_previous_log_is_kept_as_log_1(monkeypatch, tmp_path):
    log, _ = _no_console(monkeypatch, tmp_path)
    log.parent.mkdir(parents=True)
    log.write_text("the previous run\n", encoding="utf-8")
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: 0)
    launcher.main()
    assert (log.parent / "ytmd.log.1").read_text(encoding="utf-8") == "the previous run\n"
    assert "the previous run" not in log.read_text(encoding="utf-8")


def test_without_a_console_a_crash_points_to_the_log(monkeypatch, tmp_path):
    log, shown = _no_console(monkeypatch, tmp_path)
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: 1)
    assert launcher.main() == 1
    assert shown == [str(log)]


def test_without_a_console_a_launcher_error_is_logged_as_a_crash(monkeypatch, tmp_path):
    log, shown = _no_console(monkeypatch, tmp_path)

    def broken(env=None, output=None):
        raise OSError("cannot start the GUI")

    monkeypatch.setattr(launcher, "_run_gui", broken)
    assert launcher.main() == 1
    assert "cannot start the GUI" in log.read_text(encoding="utf-8")
    assert shown == [str(log)]


def test_without_a_console_normal_and_update_exits_show_nothing(monkeypatch, tmp_path):
    _, shown = _no_console(monkeypatch, tmp_path)
    codes = iter([launcher.EXIT_UPDATE_REQUESTED, 0])
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: next(codes))
    monkeypatch.setattr(launcher, "_run_update", lambda: True)
    assert launcher.main() == 0
    # the update cap ends the loop with 42: an update request, not a crash
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: launcher.EXIT_UPDATE_REQUESTED)
    assert launcher.main() == launcher.EXIT_UPDATE_REQUESTED
    assert shown == []


def test_with_a_console_a_crash_shows_no_message_and_writes_no_log(monkeypatch, tmp_path):
    log = tmp_path / "logs" / "ytmd.log"
    monkeypatch.setattr(launcher, "log_path", lambda: log)
    shown = []
    monkeypatch.setattr(launcher, "_show_crash_message", lambda path: shown.append(path))
    outputs = []
    monkeypatch.setattr(launcher, "_run_gui", lambda env=None, output=None: outputs.append(output) or 1)
    assert launcher.main() == 1
    assert shown == [] and outputs == [None] and not log.exists()


def test_log_path_sits_beside_the_engine_state():
    assert launcher.log_path() == engine_state.state_dir() / "logs" / "ytmd.log"
