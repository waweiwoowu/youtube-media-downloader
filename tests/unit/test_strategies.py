"""Tests for resilience.strategies: pure overlays + ladder resolution (3.3).

Also pins the cookies-as-tuple fix (the Phase 0 bug) at its new home.
"""

from ytmd.resilience.config import LadderStep, ResilienceConfig
from ytmd.resilience.strategies import AttemptParams, build_attempts, build_overlay


def test_build_overlay_cookies_is_a_tuple():
    opts = build_overlay(AttemptParams(cookies_from_browser="chrome"))
    assert opts["cookiesfrombrowser"] == ("chrome", None, None, None)
    assert "cookies-from-browser" not in opts


def test_build_overlay_player_clients_become_extractor_args():
    opts = build_overlay(AttemptParams(player_clients=["android", "ios"]))
    assert opts["extractor_args"] == {"youtube": {"player_client": ["android", "ios"]}}


def test_build_overlay_proxy_passthrough():
    opts = build_overlay(AttemptParams(proxy="socks5://127.0.0.1:1080"))
    assert opts["proxy"] == "socks5://127.0.0.1:1080"


def test_build_overlay_omits_ua_headers_by_default():
    # 3.4: default to yt-dlp's own headers unless a UA is explicitly provided.
    assert "http_headers" not in build_overlay(AttemptParams())


def test_build_overlay_includes_ua_headers_when_given():
    opts = build_overlay(AttemptParams(), ua_headers={"User-Agent": "X"})
    assert opts["http_headers"] == {"User-Agent": "X"}


def _cfg(ladder):
    return ResilienceConfig(
        audio_primary="A",
        audio_fallbacks=["a1", "a2"],
        video_primary="V",
        video_fallbacks=["v1"],
        default_player_clients=None,
        ua_enabled=False,
        ua_pool=[],
        ladder=ladder,
    )


def test_ladder_step_inherits_base_for_unspecified_keys():
    base = AttemptParams(cookies_from_browser="chrome", proxy="P")
    cfg = _cfg([LadderStep("clientstep", overrides={"player_clients": ["android"]})])
    (step,) = build_attempts(cfg, base, kind=None)
    assert step.player_clients == ["android"]
    assert step.cookies_from_browser == "chrome"  # inherited
    assert step.proxy == "P"  # inherited


def test_ladder_step_explicit_null_clears_the_value():
    base = AttemptParams(cookies_from_browser="chrome")
    cfg = _cfg([LadderStep("nocookies", overrides={"cookies_from_browser": None})])
    (step,) = build_attempts(cfg, base, kind=None)
    assert step.cookies_from_browser is None


def test_format_fallbacks_expand_for_download_only():
    base = AttemptParams()
    cfg = _cfg([LadderStep("ff", overrides={}, format_fallbacks=True)])
    # Extraction (kind=None) has no format selection -> the step is skipped.
    assert build_attempts(cfg, base, kind=None) == []
    # Download audio -> one attempt per audio fallback, in order.
    audio = build_attempts(cfg, base, kind="audio")
    assert [a.format_spec for a in audio] == ["a1", "a2"]
    assert [a.name for a in audio] == ["ff:a1", "ff:a2"]
