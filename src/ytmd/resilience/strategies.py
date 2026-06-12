"""Pure attempt-parameter overlays for the 403 ladder.

Everything here is pure data: given AttemptParams, produce a yt-dlp options
fragment. No network, no global state, and — crucially — no mutation of the
downloader instance (the old ``_download_with_strategy`` mutated ``self`` and was
not thread-safe).
"""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass
class AttemptParams:
    """The knobs one attempt can vary. ``None`` means 'leave to yt-dlp / base'."""

    name: str = "base"
    cookies_from_browser: str | None = None
    player_clients: list | None = None
    proxy: str | None = None
    format_spec: str | None = None


def build_overlay(params, ua_headers=None) -> dict:
    """Turn AttemptParams into a yt-dlp options fragment (pure)."""
    opts: dict = {}
    if params.cookies_from_browser:
        # yt-dlp's Python API expects a tuple, not the CLI 'cookies-from-browser' string.
        opts["cookiesfrombrowser"] = (params.cookies_from_browser, None, None, None)
    if params.proxy:
        opts["proxy"] = params.proxy
    if params.player_clients:
        opts["extractor_args"] = {"youtube": {"player_client": list(params.player_clients)}}
    if ua_headers:
        opts["http_headers"] = ua_headers
    return opts


def _resolve(base, step):
    """Overlay one LadderStep onto the base AttemptParams (explicit keys win,
    including an explicit ``null``; omitted keys inherit base)."""
    return AttemptParams(
        name=step.name,
        cookies_from_browser=step.overrides.get(
            "cookies_from_browser", base.cookies_from_browser
        ),
        player_clients=step.overrides.get("player_clients", base.player_clients),
        proxy=step.overrides.get("proxy", base.proxy),
        format_spec=base.format_spec,
    )


def build_attempts(config, base, kind=None):
    """Resolve ``config.ladder`` into a flat ordered list of AttemptParams.

    ``kind`` ('audio' | 'video') expands ``format_fallbacks`` steps into one
    attempt per fallback selector (download); ``None`` skips them (extraction has
    no format selection).
    """
    attempts = []
    for step in config.ladder:
        if step.format_fallbacks:
            if kind is None:
                continue
            for spec in config.fallbacks(kind):
                attempts.append(
                    replace(
                        _resolve(base, step), format_spec=spec, name=f"{step.name}:{spec}"
                    )
                )
        else:
            attempts.append(_resolve(base, step))
    return attempts
