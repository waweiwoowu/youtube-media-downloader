"""Tests for postprocess.convert: MP3 -> WAV through a direct ffmpeg call (no ffprobe)."""

import os
import subprocess
import wave

import pytest

import ytmd.postprocess.convert as convert
from ytmd.errors import PostProcessError
from ytmd.postprocess.ffmpeg import find_ffmpeg


class _Done:
    def __init__(self, returncode=0, stderr=b""):
        self.returncode = returncode
        self.stderr = stderr


def test_runs_ffmpeg_to_16_bit_pcm_beside_the_mp3(monkeypatch):
    seen = {}
    monkeypatch.setattr(convert, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(convert.subprocess, "run", lambda cmd, **kw: seen.update(cmd=cmd) or _Done())

    out = convert.mp3_to_wav(os.path.join("out", "song.mp3"))

    assert out == os.path.join("out", "song.wav")
    cmd = seen["cmd"]
    assert cmd[0] == "/opt/ffmpeg"  # the centrally discovered binary — never ffprobe
    assert cmd[cmd.index("-i") + 1] == os.path.join("out", "song.mp3")
    assert cmd[cmd.index("-acodec") + 1] == "pcm_s16le"
    assert cmd[-1] == out


def test_only_the_extension_is_swapped(monkeypatch):
    monkeypatch.setattr(convert, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(convert.subprocess, "run", lambda cmd, **kw: _Done())
    assert convert.mp3_to_wav("my.mp3.remix.mp3") == "my.mp3.remix.wav"


def test_missing_ffmpeg_is_a_post_process_error(monkeypatch):
    monkeypatch.setattr(convert, "find_ffmpeg", lambda: None)
    with pytest.raises(PostProcessError, match="ffmpeg was not found"):
        convert.mp3_to_wav("song.mp3")


def test_ffmpeg_failure_reports_its_last_error_line(monkeypatch):
    monkeypatch.setattr(convert, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(
        convert.subprocess, "run",
        lambda cmd, **kw: _Done(1, b"noise\nsong.mp3: Invalid data found when processing input\n"),
    )
    with pytest.raises(PostProcessError, match="Invalid data found"):
        convert.mp3_to_wav("song.mp3")


def test_unlaunchable_ffmpeg_is_a_post_process_error(monkeypatch):
    def boom(cmd, **kw):
        raise FileNotFoundError(2, "The system cannot find the file specified")

    monkeypatch.setattr(convert, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(convert.subprocess, "run", boom)
    with pytest.raises(PostProcessError, match="cannot find the file"):
        convert.mp3_to_wav("song.mp3")


@pytest.mark.skipif(find_ffmpeg() is None, reason="needs a real ffmpeg binary")
def test_real_conversion_without_ffprobe(tmp_path, monkeypatch):
    # Nothing on PATH, so nothing can be found by name: an ffprobe dependency would fail
    # here, as it did for pydub with just the ffmpeg.exe scripts/fetch_ffmpeg.py provides.
    ffmpeg = find_ffmpeg()
    monkeypatch.setattr(convert, "find_ffmpeg", lambda: ffmpeg)
    monkeypatch.setenv("PATH", "")
    mp3 = tmp_path / "tone 音.mp3"  # non-ASCII, like the Unicode titles the app preserves
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
         "-ac", "2", "-ar", "44100", "-b:a", "128k", str(mp3)],
        check=True,
    )

    wav_path = convert.mp3_to_wav(str(mp3))

    with wave.open(wav_path) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (2, 2, 44100)
        assert 0.9 < w.getnframes() / w.getframerate() < 1.2


@pytest.mark.skipif(find_ffmpeg() is None, reason="needs a real ffmpeg binary")
def test_real_conversion_of_an_mp3_with_tags_and_a_cover(tmp_path, monkeypatch):
    # MP3 + WAV downloads the MP3 once, with its tags and cover (an attached picture
    # stream), then converts it. The WAV must hold the audio alone.
    ffmpeg = find_ffmpeg()
    monkeypatch.setattr(convert, "find_ffmpeg", lambda: ffmpeg)
    plain, cover, mp3 = tmp_path / "plain.mp3", tmp_path / "cover.jpg", tmp_path / "song.mp3"
    for cmd in (
        ["-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-ac", "2", "-ar", "44100",
         "-b:a", "128k", str(plain)],
        ["-f", "lavfi", "-i", "color=c=red:s=64x64:d=1", "-frames:v", "1", str(cover)],
        # The shape yt-dlp's EmbedThumbnail writes for an MP3.
        ["-i", str(plain), "-i", str(cover), "-map", "0:0", "-map", "1:0", "-c", "copy",
         "-id3v2_version", "3", "-metadata", "title=Tone", "-metadata:s:v", "comment=Cover (front)",
         "-disposition:v", "attached_pic", str(mp3)],
    ):
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", *cmd], check=True)

    wav_path = convert.mp3_to_wav(str(mp3))

    with wave.open(wav_path) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (2, 2, 44100)
        assert 0.9 < w.getnframes() / w.getframerate() < 1.2
