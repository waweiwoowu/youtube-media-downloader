"""Lock the public surface and the 0.4 removal of the dead ``use_incognito`` flag."""

import inspect

from youtube_downloader import YouTubeMediaDownloader


def test_use_incognito_removed_from_constructor():
    # use_incognito was accepted but never read; 0.4 removes it.
    params = inspect.signature(YouTubeMediaDownloader.__init__).parameters
    assert "use_incognito" not in params


def test_public_download_api_is_preserved():
    for name in (
        "download_audio_mp3",
        "download_audio_wav",
        "download_video_mp4",
        "convert_mp3_to_wav",
    ):
        assert callable(getattr(YouTubeMediaDownloader, name))
