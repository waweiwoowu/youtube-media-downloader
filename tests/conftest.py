"""Shared pytest fixtures.

The core class does network I/O in ``__init__`` (it extracts video info on
construction), so its pure helper methods can't be reached by building a normal
instance. ``bare`` constructs one with ``__new__`` to bypass ``__init__`` and
exposes just enough attributes to exercise the offline helpers.
"""

import pytest

from youtube_downloader import YouTubeMediaDownloader


@pytest.fixture
def bare():
    """A ``YouTubeMediaDownloader`` with the network-doing ``__init__`` bypassed."""
    d = YouTubeMediaDownloader.__new__(YouTubeMediaDownloader)
    d.cookies_from_browser = None
    d.proxy = None
    return d
