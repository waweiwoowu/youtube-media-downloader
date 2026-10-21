"""Tests for the collapsed single _download path: opts building + 403 classification."""

import os

import pytest

import ytmd.downloader as downloader_mod
from ytmd.core.formats import MP3_PROFILE, MP4_PROFILE
from ytmd.core.quality import QualitySelection
from ytmd.errors import ForbiddenError, NetworkError, PostProcessError

_DNS_FAILURE = (
    "ERROR: [youtube] abc: Unable to download API page: HTTPSConnection("
    "host='www.youtube.com', port=443): Failed to resolve 'www.youtube.com' "
    "([Errno 11001] getaddrinfo failed)"
)


class _FakeYDL:
    """Stand-in for a yt_dlp.YoutubeDL context manager."""

    def __init__(self, exc=None):
        self.exc = exc
        self.downloaded = None

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def download(self, urls):
        self.downloaded = urls
        if self.exc:
            raise self.exc


def test_download_returns_expected_output_path(bare, monkeypatch):
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: _FakeYDL())
    result = bare._download(MP4_PROFILE, "outdir", "clip")
    assert result == os.path.join("outdir", "clip.mp4")


def test_download_raises_forbidden_on_403(bare, monkeypatch):
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(Exception("HTTP Error 403: Forbidden"))
    )
    with pytest.raises(ForbiddenError):
        bare._download(MP3_PROFILE, "outdir", "name")


def test_download_raises_network_error_when_youtube_is_unreachable(bare, monkeypatch):
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: _FakeYDL(Exception(_DNS_FAILURE)))
    with pytest.raises(NetworkError, match="DNS lookup for www.youtube.com failed"):
        bare._download(MP3_PROFILE, "outdir", "name")


def test_download_passes_through_non_403_errors(bare, monkeypatch):
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(RuntimeError("disk full"))
    )
    with pytest.raises(RuntimeError):
        bare._download(MP3_PROFILE, "outdir", "name")


def test_download_builds_opts_from_profile_and_config(bare, monkeypatch):
    captured = {}

    def fake_create(opts=None):
        captured.update(opts)
        return _FakeYDL()

    monkeypatch.setattr(bare, "_create_ydl", fake_create)
    bare._download(MP4_PROFILE, "outdir", "clip")

    # Format selector now comes from the config primary (the base attempt).
    assert captured["format"] == bare._config.video_primary
    assert captured["merge_output_format"] == "mp4"
    assert captured["postprocessors"][0]["key"] == "FFmpegVideoConvertor"
    # deepcopy: opts must not alias the shared profile's list.
    assert captured["postprocessors"] is not MP4_PROFILE.postprocessors
    # Base attempt: no UA injection (3.4) and no player-client override — the happy
    # path uses yt-dlp's own default client (config `defaults.player_clients: null`).
    assert "http_headers" not in captured
    assert "extractor_args" not in captured


def test_download_applies_the_quality_selection(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())

    bare._download(MP4_PROFILE, "outdir", "clip", quality=QualitySelection(max_height=720))
    assert captured["format_sort"] == ["res:720"]
    assert captured["format"] == bare._config.video_primary  # selector stays config-driven

    captured.clear()
    bare._download(MP3_PROFILE, "outdir", "song", quality=QualitySelection(audio_kbps=320))
    assert captured["postprocessors"][0]["preferredquality"] == "320"
    assert "format_sort" not in captured


def test_download_without_quality_keeps_the_defaults(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP3_PROFILE, "outdir", "song")
    assert "format_sort" not in captured
    assert captured["postprocessors"][0]["preferredquality"] == "192"


def test_public_downloads_pass_the_quality_through(bare, monkeypatch):
    seen = []
    monkeypatch.setattr(
        bare, "_download_format", lambda profile, out, name, quality: seen.append(quality)
    )
    bare.download_video_mp4("out", "clip", max_height=480)
    bare.download_audio_mp3("out", "song", bitrate=128)
    bare.download_video_mp4("out", "clip")  # the original two-argument call still works
    assert seen == [
        QualitySelection(max_height=480),
        QualitySelection(audio_kbps=128),
        QualitySelection(),
    ]


def test_download_pins_ffmpeg_location_when_found(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP4_PROFILE, "outdir", "clip")
    assert captured["ffmpeg_location"] == "/opt/ffmpeg"


def test_download_omits_ffmpeg_location_when_absent(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: None)
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP4_PROFILE, "outdir", "clip")
    assert "ffmpeg_location" not in captured


def test_download_format_fails_fast_without_ffmpeg(bare, monkeypatch):
    # Availability check passes (offline) but ffmpeg is missing -> clear error
    # before any rate-limit wait or network download.
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: None)
    with pytest.raises(PostProcessError, match="ffmpeg was not found"):
        bare._download_format(MP3_PROFILE, "outdir", "name")


def test_download_format_raises_forbidden_when_ladder_exhausted(bare, monkeypatch):
    # Every attempt (base + each ladder step) 403s -> the exhausted failure must
    # stay a ForbiddenError (typed), so the GUI can offer an engine update.
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: True)
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(Exception("HTTP Error 403: Forbidden"))
    )
    with pytest.raises(ForbiddenError, match="update the download engine"):
        bare._download_format(MP3_PROFILE, "outdir", "name")


def test_download_format_keeps_network_error_typed_without_walking_the_ladder(bare, monkeypatch):
    # Offline is not a 403: fail fast (one attempt, no ladder) and stay a NetworkError —
    # not a bare Exception — so the GUI can report it as a network problem.
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: True)
    attempts = []

    def offline(opts=None):
        attempts.append(opts)
        return _FakeYDL(Exception(_DNS_FAILURE))

    monkeypatch.setattr(bare, "_create_ydl", offline)
    with pytest.raises(NetworkError, match="Check your internet connection"):
        bare._download_format(MP3_PROFILE, "outdir", "name")
    assert len(attempts) == 1
