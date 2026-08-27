"""Tests for lazy extraction via probe() (2.4): no network in __init__."""

import pytest

from ytmd import YouTubeMediaDownloader
from ytmd.errors import ForbiddenError


def test_construction_does_not_extract(monkeypatch):
    calls = []

    def fake_extract(self, params=None):
        calls.append(1)
        return {"title": "My Video", "formats": [{"vcodec": "avc1", "acodec": "mp4a"}]}

    monkeypatch.setattr(YouTubeMediaDownloader, "_extract_info", fake_extract)

    d = YouTubeMediaDownloader("https://www.youtube.com/watch?v=abc")
    # __init__ must not have triggered extraction.
    assert calls == []
    assert d._info is None


def test_first_property_access_triggers_probe_once(monkeypatch):
    calls = []

    def fake_extract(self, params=None):
        calls.append(1)
        return {"title": "My Video", "formats": [{"vcodec": "none", "acodec": "mp4a"}]}

    monkeypatch.setattr(YouTubeMediaDownloader, "_extract_info", fake_extract)

    d = YouTubeMediaDownloader("https://www.youtube.com/watch?v=abc")
    assert d.safe_title == "My Video"          # triggers probe
    assert calls == [1]
    # available_formats is cached from the same probe — no second extraction.
    assert d.available_formats == {"mp4": False, "mp3": True, "wav": True}
    assert calls == [1]


def test_probe_raises_forbidden_when_extraction_ladder_exhausted(monkeypatch):
    # Extraction 403s on every ladder step: probe() must surface a ForbiddenError
    # (typed, with the friendly "update the engine" message) so the GUI can offer
    # an engine update instead of a bare Exception.
    def boom(self, params=None):
        raise ForbiddenError("HTTP Error 403: Forbidden")

    monkeypatch.setattr(YouTubeMediaDownloader, "_extract_info", boom)
    d = YouTubeMediaDownloader("https://www.youtube.com/watch?v=abc")
    with pytest.raises(ForbiddenError, match="update the download engine"):
        d.probe()
