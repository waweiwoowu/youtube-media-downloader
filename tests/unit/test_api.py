"""Lock the public surface and the Phase 0 (item 0.4) removal of the dead ``use_incognito`` flag."""

import inspect

from ytmd import YouTubeMediaDownloader


def test_use_incognito_removed_from_constructor():
    # use_incognito was accepted but never read; Phase 0 (item 0.4) removed it.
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


def test_optional_download_arguments_keep_their_defaults():
    # AGENTS.md section 4: new arguments are optional, so existing calls behave as before.
    mp3 = inspect.signature(YouTubeMediaDownloader.download_audio_mp3).parameters
    mp4 = inspect.signature(YouTubeMediaDownloader.download_video_mp4).parameters
    assert (mp3["bitrate"].default, mp3["tags"].default) == (None, True)
    assert (mp4["max_height"].default, mp4["tags"].default, mp4["h264"].default) == (
        None, True, False)
