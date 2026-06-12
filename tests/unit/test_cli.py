"""Tests for the CLI argument handling + routing through the controller (4.2)."""

import ytmd.cli as cli


def test_update_engine_flag_success(monkeypatch, capsys):
    monkeypatch.setattr(cli, "update_engine", lambda *a, **k: (True, "engine updated"))
    assert cli.main(["--update-engine"]) == 0
    assert "engine updated" in capsys.readouterr().out


def test_update_engine_flag_failure_returns_1(monkeypatch):
    monkeypatch.setattr(cli, "update_engine", lambda *a, **k: (False, "nope"))
    assert cli.main(["--update-engine"]) == 1


def test_no_args_prints_help_and_returns_1(capsys):
    assert cli.main([]) == 1
    assert "usage" in capsys.readouterr().out.lower()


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
