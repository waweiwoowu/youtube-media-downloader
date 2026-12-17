"""The whole download path, once, against the real YouTube: probe, download, convert, tag.

Marked ``network``, so a plain ``pytest`` and CI deselect it; run it with
``pytest -m network``. It is the release check's "the whole path works today".
"""

import pytest
from mutagen.id3 import ID3

from ytmd.downloader import YouTubeMediaDownloader
from ytmd.postprocess.ffmpeg import find_ffmpeg

pytestmark = pytest.mark.network

# "Me at the zoo": 19 seconds, with a thumbnail and chapters. yt-dlp's own test video,
# BaW_jenozKc, answered "This video is unavailable" on 2026-12-17.
VIDEO_URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


@pytest.mark.skipif(find_ffmpeg() is None, reason="needs ffmpeg (scripts/fetch_ffmpeg.py)")
def test_mp3_download_has_audio_a_title_tag_and_a_cover(tmp_path):
    downloader = YouTubeMediaDownloader(VIDEO_URL)
    assert downloader.safe_title
    assert downloader.available_formats["mp3"]

    path = downloader.download_audio_mp3(str(tmp_path), "smoke")

    assert path == str(tmp_path / "smoke.mp3")
    assert (tmp_path / "smoke.mp3").stat().st_size > 0
    tags = ID3(path)
    assert tags.getall("TIT2") and str(tags.getall("TIT2")[0]).strip()
    covers = tags.getall("APIC")
    assert covers and covers[0].data
