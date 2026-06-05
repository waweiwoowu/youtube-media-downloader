"""Tests for lazy extraction via probe() (2.4): no network in __init__."""

from ytmd import YouTubeMediaDownloader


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
