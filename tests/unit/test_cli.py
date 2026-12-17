"""Tests for the CLI argument handling + routing through the controller (4.2)."""

import pytest

import ytmd.cli as cli
from ytmd.core.quality import QualitySelection, build_quality_options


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


def test_check_engine_says_when_python_is_too_old(monkeypatch, capsys):
    from ytmd.controller import EngineStatus

    reason = (
        "A newer engine (2026.12.6) needs Python 3.11+; this is Python 3.10.12. Install a newer "
        "Python, then run install.bat again and answer Y to rebuild the environment."
    )

    class _Ctrl:
        def __init__(self, progress_hook=None):
            pass

        def check_engine(self, force=False, proxy=None):
            return EngineStatus(
                installed="2026.10.21",
                age_days=56,
                latest="2026.12.6",
                channel="stable",
                recommended=False,
                reason=reason,
                requires_python=">=3.11",
                python_too_old=True,
                python_notice=True,
            )

    monkeypatch.setattr(cli, "DownloadController", _Ctrl)
    assert cli.main(["--check-engine"]) == 0
    out = capsys.readouterr().out
    assert "Latest available: 2026.12.6 (needs Python >=3.11)" in out
    assert reason in out


def test_update_engine_uses_channel(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli, "update_engine", lambda **k: seen.update(k) or (True, "ok"))
    monkeypatch.setattr(cli.engine_state, "load_state", lambda *a, **k: cli.engine_state.EngineState())
    monkeypatch.setattr(cli.engine_state, "save_state", lambda *a, **k: True)
    assert cli.main(["--update-engine", "--channel", "nightly"]) == 0
    assert seen["channel"] == "nightly"


_OPTIONS = build_quality_options({
    "duration": 100,
    "formats": [
        {"vcodec": "none", "acodec": "mp4a.40.2", "ext": "m4a", "abr": 128, "asr": 44100},
        {"vcodec": "avc1", "acodec": "none", "height": 720, "width": 1280, "filesize": 10_000_000},
    ],
})


class _FakeController:
    last = None

    def __init__(self, progress_hook=None):
        self.progress_hook = progress_hook
        self.downloader = type("D", (), {"available_formats": {"mp3": True}})()
        self.quality_options = _OPTIONS
        _FakeController.last = self

    def fetch_info(self, url, proxy=None):
        self.fetched = (url, proxy)
        return "My Title"

    def existing_outputs(self, output_dir, filename, formats):
        return []

    def run_downloads(self, output_dir, filename, formats, quality=None):
        self.ran = (output_dir, filename, formats)
        self.quality = quality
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
    out = capsys.readouterr().out
    assert "Available formats" in out
    assert "720p" in out and "320 kbps" in out and "WAV (lossless)" in out
    assert "AAC, 128 kbps, 44.1 kHz" in out


def test_quality_flags_reach_the_downloads(monkeypatch, capsys):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")

    argv = ["https://youtu.be/x", "--mp4", "--video-quality", "720", "--audio-quality", "320"]
    assert cli.main(argv) == 0
    assert _FakeController.last.quality == QualitySelection(max_height=720, audio_kbps=320)
    assert "Estimated size: ~" in capsys.readouterr().out


def test_quality_defaults_when_no_flags(monkeypatch):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    assert cli.main(["https://youtu.be/x", "--mp3"]) == 0
    assert _FakeController.last.quality == QualitySelection()


def test_h264_flag_asks_for_the_compatible_mp4(monkeypatch):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    assert cli.main(["https://youtu.be/x", "--mp4", "--h264", "--video-quality", "720"]) == 0
    assert _FakeController.last.quality == QualitySelection(max_height=720, h264=True)


def test_extract_only_names_each_codec_and_the_compatible_list(monkeypatch, capsys):
    mixed = build_quality_options({
        "duration": 100,
        "formats": [
            {"vcodec": "none", "acodec": "opus", "ext": "webm", "abr": 130, "asr": 48000},
            {"vcodec": "avc1.64002A", "acodec": "none", "height": 1080, "width": 1920,
             "filesize": 20_000_000},
            {"vcodec": "av01.0.09M.08", "acodec": "none", "height": 1080, "width": 1920,
             "filesize": 15_000_000},
            {"vcodec": "av01.0.13M.08", "acodec": "none", "height": 2160, "width": 3840,
             "filesize": 60_000_000},
        ],
    })
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    original_init = _FakeController.__init__

    def init(self, progress_hook=None):
        original_init(self, progress_hook)
        self.quality_options = mixed

    monkeypatch.setattr(_FakeController, "__init__", init)
    assert cli.main(["https://youtu.be/x"]) == 0
    out = capsys.readouterr().out
    default, compatible = out.split("Compatible (H.264; --h264):")
    assert "2160p" in default and "AV1" in default and "H.264" not in default
    assert "1080p" in compatible and "H.264" in compatible and "2160p" not in compatible


def test_extract_only_skips_the_compatible_list_when_it_is_the_same(monkeypatch, capsys):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    assert cli.main(["https://youtu.be/x"]) == 0
    out = capsys.readouterr().out
    assert "H.264" in out  # the only 720p stream is H.264 already
    assert "--h264" not in out


def test_download_names_the_files_it_replaces(monkeypatch, capsys):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(
        _FakeController, "existing_outputs", lambda self, out, name, formats: [f"{out}/{name}.mp4"]
    )
    assert cli.main(["https://youtu.be/x", "--mp4", "-o", "OUT", "--name", "clip"]) == 0
    assert "Replacing the existing file: OUT/clip.mp4" in capsys.readouterr().out


def test_no_tags_turns_tags_and_cover_art_off(monkeypatch):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    assert cli.main(["https://youtu.be/x", "--mp3", "--mp4", "--no-tags"]) == 0
    assert _FakeController.last.quality == QualitySelection(tags=False)


def test_tags_are_on_without_the_flag(monkeypatch):
    monkeypatch.setattr(cli, "DownloadController", _FakeController)
    monkeypatch.setattr(cli, "configure_ffmpeg", lambda: "ffmpeg")
    assert cli.main(["https://youtu.be/x", "--mp3"]) == 0
    assert _FakeController.last.quality.tags is True


def test_audio_quality_rejects_an_unoffered_bitrate():
    with pytest.raises(SystemExit):
        cli.main(["https://youtu.be/x", "--mp3", "--audio-quality", "100"])
