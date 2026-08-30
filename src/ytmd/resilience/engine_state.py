"""Out-of-repo, per-user state for the auto-update feature.

Lives OUTSIDE the repo (``%LOCALAPPDATA%\\ytmd\\engine_state.json`` on Windows; the XDG
state dir elsewhere) so a routine engine update never dirties git and there is nothing
to ``.gitignore``. Missing or corrupt state falls back to safe defaults — reading state
must never break a launch, and saving is best-effort (a failure is swallowed).

Purpose (per 04 §4): remember the user's channel, throttle the proactive PyPI check, and
record a last-known-good version for rollback. It is NOT needed to avoid dirtying git —
a pip engine update touches no tracked file regardless.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

_SCHEMA_VERSION = 1
_CHECK_INTERVAL_HOURS = 24
_CHANNELS = ("stable", "nightly")


@dataclass
class EngineState:
    channel: str = "stable"                     # "stable" | "nightly" (user setting)
    auto_check: bool = True                     # proactive startup check on/off
    last_check_utc: str | None = None           # ISO-8601 of the last PyPI check
    last_known_good_version: str | None = None  # for rollback
    last_update_result: dict | None = None      # {"ok": bool, "version": str, "when": iso}
    schema_version: int = _SCHEMA_VERSION


def state_dir() -> Path:
    """Per-user state directory (created lazily on save), entirely outside the repo."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_STATE_HOME") or os.path.join(
            os.path.expanduser("~"), ".local", "state"
        )
    return Path(base) / "ytmd"


def state_path() -> Path:
    return state_dir() / "engine_state.json"


def load_state(path=None) -> EngineState:
    """Load state, or safe defaults if missing/corrupt/incompatible. Never raises."""
    p = Path(path) if path else state_path()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return EngineState()
    except Exception:  # corrupt / unreadable / bad encoding -> defaults
        return EngineState()
    if not isinstance(data, dict):
        return EngineState()
    known = set(EngineState.__dataclass_fields__)
    state = EngineState(**{k: v for k, v in data.items() if k in known})
    if state.channel not in _CHANNELS:  # tolerate a hand-edited bad value
        state.channel = "stable"
    return state


def save_state(state, path=None) -> bool:
    """Persist state atomically. Best-effort — a failure must not crash callers."""
    p = Path(path) if path else state_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(asdict(state), indent=2), encoding="utf-8")
        os.replace(tmp, p)
        return True
    except Exception:
        return False


def should_check(state, now=None, min_interval_hours=_CHECK_INTERVAL_HOURS) -> bool:
    """Throttle: is a proactive PyPI check due? Pure/testable via ``now``.

    ``False`` when auto-check is off; ``True`` when never checked or the interval has
    elapsed; tolerant of a missing/naive/garbled ``last_check_utc``.
    """
    if not state.auto_check:
        return False
    if not state.last_check_utc:
        return True
    try:
        last = datetime.fromisoformat(state.last_check_utc)
    except (ValueError, TypeError):
        return True
    now = now or datetime.now(timezone.utc)
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return (now - last).total_seconds() >= min_interval_hours * 3600
