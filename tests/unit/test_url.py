"""Tests for core.url.process_playlist_url (was YouTubeMediaDownloader._process_playlist_url)."""

import pytest

from ytmd.core.url import process_playlist_url


@pytest.mark.parametrize(
    "url,expected",
    [
        (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        ),
        (
            "https://www.youtube.com/watch?v=abc123&list=PLx&index=4",
            "https://www.youtube.com/watch?v=abc123",
        ),
    ],
)
def test_playlist_watch_url_is_stripped_to_video(url, expected):
    assert process_playlist_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # no list param
        "https://youtu.be/dQw4w9WgXcQ",                 # short form, not a /watch path
        "https://example.com/watch?v=abc&list=PL",      # not youtube.com
        "not a url",                                    # unparseable
    ],
)
def test_non_playlist_urls_pass_through_unchanged(url):
    assert process_playlist_url(url) == url
