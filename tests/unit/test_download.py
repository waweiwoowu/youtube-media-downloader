"""Tests for the collapsed single _download path: opts building + 403 classification."""

import os

import pytest

from ytmd.core.formats import MP3_PROFILE, MP4_PROFILE
from ytmd.errors import ForbiddenError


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
    # Base attempt: no UA injection (3.4) and no player-client override.
    assert "http_headers" not in captured
    assert "extractor_args" not in captured
