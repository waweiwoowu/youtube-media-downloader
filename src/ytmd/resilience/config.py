"""Load and parse ``clients.yaml`` into typed config (the editable 403 knobs)."""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib.resources import files

import yaml

# Auth knobs a ladder step may override (anything else in an entry is ignored).
_AUTH_KEYS = ("cookies_from_browser", "player_clients", "proxy")


@dataclass
class LadderStep:
    """One ordered 403-recovery step. ``overrides`` holds only the keys the YAML
    entry set explicitly (so omitted keys inherit the base attempt)."""

    name: str
    overrides: dict = field(default_factory=dict)
    format_fallbacks: bool = False


@dataclass
class ResilienceConfig:
    audio_primary: str
    audio_fallbacks: list
    video_primary: str
    video_fallbacks: list
    default_player_clients: list | None
    ua_enabled: bool
    ua_pool: list
    ladder: list  # list[LadderStep]
    update_channel: str = "stable"
    min_version: str = ""

    def primary_selector(self, kind):
        return self.audio_primary if kind == "audio" else self.video_primary

    def fallbacks(self, kind):
        return self.audio_fallbacks if kind == "audio" else self.video_fallbacks


def _parse(data) -> ResilienceConfig:
    data = data or {}
    formats = data.get("formats", {})
    audio = formats.get("audio", {})
    video = formats.get("video", {})
    ua = data.get("user_agents", {})
    engine = data.get("engine", {})

    ladder = []
    for entry in data.get("ladder", []):
        ladder.append(
            LadderStep(
                name=entry.get("name", "step"),
                overrides={k: entry[k] for k in _AUTH_KEYS if k in entry},
                format_fallbacks=bool(entry.get("format_fallbacks", False)),
            )
        )

    return ResilienceConfig(
        audio_primary=audio.get("primary", "bestaudio[ext=m4a]/bestaudio/best"),
        audio_fallbacks=list(audio.get("fallbacks", [])),
        video_primary=video.get("primary", "bestvideo+bestaudio/best"),
        video_fallbacks=list(video.get("fallbacks", [])),
        default_player_clients=data.get("defaults", {}).get("player_clients"),
        ua_enabled=bool(ua.get("enabled", False)),
        ua_pool=list(ua.get("pool", [])),
        ladder=ladder,
        update_channel=engine.get("update_channel", "stable"),
        min_version=str(engine.get("min_version", "")),
    )


_cache = None


def load_config(path=None) -> ResilienceConfig:
    """Load the resilience config. With no ``path``, loads (and caches) the
    packaged ``clients.yaml``; pass a path to load a user override."""
    global _cache
    if path is None:
        if _cache is None:
            text = (files("ytmd.resilience") / "clients.yaml").read_text(encoding="utf-8")
            _cache = _parse(yaml.safe_load(text))
        return _cache
    with open(path, encoding="utf-8") as f:
        return _parse(yaml.safe_load(f))
