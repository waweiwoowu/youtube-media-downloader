"""Shared pytest fixtures.

The downloader's ``__init__`` no longer does network I/O, but it still wires up
several attributes. ``bare`` constructs an instance with ``__new__`` to bypass
``__init__`` and sets just enough state to exercise individual methods offline.
"""

import logging

import pytest

from ytmd import YouTubeMediaDownloader
from ytmd.resilience.config import load_config


@pytest.fixture
def bare():
    """A ``YouTubeMediaDownloader`` with ``__init__`` bypassed, wired for offline unit tests."""
    d = YouTubeMediaDownloader.__new__(YouTubeMediaDownloader)
    d.logger = logging.getLogger("ytmd.test")
    d.url = "https://www.youtube.com/watch?v=test"
    d.cookies_from_browser = None
    d.proxy = None
    d.progress_hook = None
    d._config = load_config()
    return d
