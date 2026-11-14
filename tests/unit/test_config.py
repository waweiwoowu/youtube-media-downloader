"""Tests for resilience.config.load_config parsing the packaged clients.yaml (3.1)."""

from ytmd.resilience.config import load_config


def test_packaged_config_has_expected_shape():
    c = load_config()
    # Audio: yt-dlp's best-ranked stream first (not [ext=m4a]: that falls to the ~49 kbps
    # HE-AAC 139 when 140 is missing); AAC m4a stays the first fallback on a 403.
    assert c.audio_primary == "bestaudio/best"
    assert c.video_primary == "bestvideo+bestaudio/best"
    assert c.audio_fallbacks and c.video_fallbacks
    assert c.audio_fallbacks[0] == "bestaudio[ext=m4a]"
    assert c.ua_enabled is False                 # 3.4: yt-dlp's own headers by default
    # Happy path uses yt-dlp's own default client set (most robust — tracks upstream
    # fixes). Forcing a single client here (e.g. `tv`) can break extraction outright.
    assert c.default_player_clients is None


def test_ladder_is_ordered_and_parsed():
    c = load_config()
    names = [s.name for s in c.ladder]
    # Client swaps lead the ladder, ahead of the cookie steps: a client swap (not
    # cookies) is what fixes a YouTube SABR/format 403, and cookies are often
    # unavailable. The progressive catch-all stays genuinely last.
    assert names[0] == "client_tv"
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
