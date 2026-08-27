"""Tests for resilience.config.load_config parsing the packaged clients.yaml (3.1)."""

from ytmd.resilience.config import load_config


def test_packaged_config_has_expected_shape():
    c = load_config()
    assert c.audio_primary == "bestaudio[ext=m4a]/bestaudio/best"
    assert c.video_primary == "bestvideo+bestaudio/best"
    assert c.audio_fallbacks and c.video_fallbacks
    assert c.ua_enabled is False                 # 3.4: yt-dlp's own headers by default
    # Happy path leads with the `tv` client: YouTube's SABR-only experiment 403s the
    # android/web media URLs, while `tv` still serves plain HTTPS DASH.
    assert c.default_player_clients == ["tv", "web_safari"]


def test_ladder_is_ordered_and_parsed():
    c = load_config()
    names = [s.name for s in c.ladder]
    # Client swaps lead the ladder, ahead of the cookie steps: a client swap (not
    # cookies) is what fixes a YouTube SABR/format 403, and cookies are often
    # unavailable. The progressive catch-all stays genuinely last.
    assert names[0] == "client_mweb"
    assert names.index("client_web") < names.index("cookies_chrome")
    assert names.index("cookies_chrome") < names.index("client_android")
    assert names[-1] == "format_fallback"

    chrome = next(s for s in c.ladder if s.name == "cookies_chrome")
    assert chrome.overrides == {"cookies_from_browser": "chrome"}
    assert chrome.format_fallbacks is False

    fallback_steps = [s for s in c.ladder if s.format_fallbacks]
    assert len(fallback_steps) == 1

    no_cookies = next(s for s in c.ladder if s.name == "no_cookies_web")
    assert no_cookies.overrides["cookies_from_browser"] is None  # explicit null


def test_packaged_config_is_cached():
    assert load_config() is load_config()
