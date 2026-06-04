"""Tests for the collapsed single _download path and its 403 classification (2.2/2.3)."""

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


def test_download_builds_opts_from_profile(bare, monkeypatch):
    captured = {}

    def fake_create(opts=None):
        captured.update(opts)
        return _FakeYDL()

    monkeypatch.setattr(bare, "_create_ydl", fake_create)
    bare._download(MP4_PROFILE, "outdir", "clip")
    assert captured["format"] == MP4_PROFILE.selector
    assert captured["merge_output_format"] == "mp4"
    assert captured["postprocessors"][0]["key"] == "FFmpegVideoConvertor"
    # deepcopy: the opts must not be the same list object as the shared profile.
    assert captured["postprocessors"] is not MP4_PROFILE.postprocessors
