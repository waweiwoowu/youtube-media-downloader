"""Tests for the shared DownloadController orchestration (4.1)."""

import pytest

from ytmd.controller import DownloadController


class _FakeDownloader:
    def __init__(self):
        self.calls = []

    def download_audio_mp3(self, output_dir, filename):
        self.calls.append("mp3")
        return f"{output_dir}/{filename}.mp3"

    def download_audio_wav(self, output_dir, filename):
        self.calls.append("wav")
        return f"{output_dir}/{filename}.wav"

    def download_video_mp4(self, output_dir, filename):
        self.calls.append("mp4")
        return f"{output_dir}/{filename}.mp4"

    def convert_mp3_to_wav(self, mp3_path):
        self.calls.append("convert")
        return mp3_path.replace(".mp3", ".wav")


def _controller():
    c = DownloadController()
    c.downloader = _FakeDownloader()
    return c


def test_mp3_and_wav_downloads_mp3_once_then_converts():
    c = _controller()
    results, mp3 = c.run_downloads("out", "song", ["mp3", "wav"])
    assert c.downloader.calls == ["mp3", "convert"]  # not two downloads
    assert mp3 == "out/song.mp3"
    assert "MP3 saved at: out/song.mp3" in results
    assert "WAV saved at: out/song.wav" in results


def test_wav_only_uses_dedicated_wav_download():
    c = _controller()
    _, mp3 = c.run_downloads("out", "song", ["wav"])
    assert c.downloader.calls == ["wav"]
    assert mp3 is None


def test_mp4_only():
    c = _controller()
    c.run_downloads("out", "clip", ["mp4"])
    assert c.downloader.calls == ["mp4"]


def test_all_three_formats_in_order():
    c = _controller()
    c.run_downloads("out", "x", ["mp3", "wav", "mp4"])
    assert c.downloader.calls == ["mp3", "convert", "mp4"]


def test_run_downloads_before_fetch_raises():
    with pytest.raises(RuntimeError):
        DownloadController().run_downloads("out", "x", ["mp3"])
