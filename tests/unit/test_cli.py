"""Tests for the CLI argument handling + routing through the controller (4.2)."""

import ytmd.cli as cli


def test_update_engine_flag_success(monkeypatch, capsys):
    monkeypatch.setattr(cli, "update_engine", lambda *a, **k: (True, "engine updated"))
    assert cli.main(["--update-engine"]) == 0
    assert "engine updated" in capsys.readouterr().out


def test_update_engine_flag_failure_returns_1(monkeypatch):
    monkeypatch.setattr(cli, "update_engine", lambda *a, **k: (False, "nope"))
    assert cli.main(["--update-engine"]) == 1


def test_update_engine_records_update_time_only_on_success(monkeypatch):
    # conftest points the engine state at a temp dir, so this reads/writes a scratch file
    monkeypatch.setattr(cli, "update_engine", lambda **k: (False, "nope"))
    assert cli.main(["--update-engine"]) == 1
    assert cli.engine_state.load_state().last_update_utc is None
    monkeypatch.setattr(cli, "update_engine", lambda **k: (True, "already up to date"))
    assert cli.main(["--update-engine"]) == 0
    assert cli.engine_state.load_state().last_update_utc  # quiets the GUI's startup nudge


def test_no_args_prints_help_and_returns_1(capsys):
    assert cli.main([]) == 1
    assert "usage" in capsys.readouterr().out.lower()


def test_check_engine_reports_status(monkeypatch, capsys):
    from ytmd.controller import EngineStatus

    class _Ctrl:
        def __init__(self, progress_hook=None):
            pass

        def check_engine(self, force=False, proxy=None):
            assert force is True  # a manual --check-engine ignores the throttle
            return EngineStatus(
                installed="2026.7.4",
                age_days=40,
                latest="2026.8.19",
                channel="stable",
                recommended=True,
                reason="A newer download engine is available (yt-dlp 2026.8.19).",
            )

    monkeypatch.setattr(cli, "DownloadController", _Ctrl)
    assert cli.main(["--check-engine"]) == 0
    out = capsys.readouterr().out
    assert "2026.7.4" in out and "40 days" in out and "2026.8.19" in out


def test_update_engine_uses_channel(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli, "update_engine", lambda **k: seen.update(k) or (True, "ok"))
    monkeypatch.setattr(cli.engine_state, "load_state", lambda *a, **k: cli.engine_state.EngineState())
    monkeypatch.setattr(cli.engine_state, "save_state", lambda *a, **k: True)
    assert cli.main(["--update-engine", "--channel", "nightly"]) == 0
    assert seen["channel"] == "nightly"


class _FakeController:
    last = None

    def __init__(self, progress_hook=None):
        self.progress_hook = progress_hook
        self.downloader = type("D", (), {"available_formats": {"mp3": True}})()
        _FakeController.last = self

    def fetch_info(self, url, proxy=None):
        self.fetched = (url, proxy)
        return "My Title"

    def run_downloads(self, output_dir, filename, formats):
        self.ran = (output_dir, filename, formats)
        return [f"{f} saved" for f in formats], None


def test_download_routes_through_controller(monkeypatch, capsys):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")

    rc = cli.main(["https://youtu.be/x", "--mp3", "--mp4", "-o", "OUT", "--name", "song"])

    assert rc == 0
    ctrl = _FakeController.last
    assert ctrl.fetched == ("https://youtu.be/x", None)
    assert ctrl.ran == ("OUT", "song", ["mp3", "mp4"])
    assert "My Title" in capsys.readouterr().out


def test_extract_only_when_no_format_selected(monkeypatch, capsys):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")

    assert cli.main(["https://youtu.be/x"]) == 0
    assert "Available formats" in capsys.readouterr().out
