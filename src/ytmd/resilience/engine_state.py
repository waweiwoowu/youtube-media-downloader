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

_SCHEMA_VERSION = 3  # 2: + last_check_latest, last_update_utc; 3: + the Python fields
_CHECK_INTERVAL_HOURS = 24
_UPDATE_QUIET_DAYS = 3  # after a successful update, the startup nudge stays quiet this long
_CHANNELS = ("stable", "nightly")


@dataclass
class EngineState:
    channel: str = "stable"                     # "stable" | "nightly" (user setting)
    auto_check: bool = True                     # proactive startup check on/off
    last_check_utc: str | None = None           # ISO-8601 of the last PyPI check
    last_check_latest: str | None = None        # latest release that check saw (None = unreachable)
    last_check_requires_python: str | None = None  # that release's requires_python (None = unknown)
    python_notice_for: str | None = None        # the release whose "needs a newer Python" notice
                                                # the startup nudge last showed (once per release)
    last_known_good_version: str | None = None  # for rollback
    last_update_result: dict | None = None      # {"ok": bool, "message": str, "when": iso}; shown once
    last_update_utc: str | None = None          # ISO-8601 of the last successful update (no-op too)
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
    if state.schema_version != _SCHEMA_VERSION:
        # Written by another build: v1 cached no PyPI answer (last_check_latest) and v2 no
        # Python requirement (last_check_requires_python) to reuse while throttled, so make
        # the next startup check due instead of guessing.
        state.last_check_utc = None
        state.schema_version = _SCHEMA_VERSION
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


def _hours_since(timestamp, now=None):
    """Hours elapsed since an ISO-8601 ``timestamp`` (naive = UTC), or ``None`` if it is
    missing or garbled."""
    if not timestamp:
        return None
    try:
        then = datetime.fromisoformat(timestamp)
    except (ValueError, TypeError):
        return None
    now = now or datetime.now(timezone.utc)
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return (now - then).total_seconds() / 3600


def should_check(state, now=None, min_interval_hours=_CHECK_INTERVAL_HOURS) -> bool:
    """Throttle: is a proactive PyPI check due? Pure/testable via ``now``.

    ``False`` when auto-check is off; ``True`` when never checked or the interval has
    elapsed; tolerant of a missing/naive/garbled ``last_check_utc``.
    """
    if not state.auto_check:
        return False
    hours = _hours_since(state.last_check_utc, now)
    return hours is None or hours >= min_interval_hours


def recently_updated(state, now=None, quiet_days=_UPDATE_QUIET_DAYS) -> bool:
    """Did a successful engine update run within ``quiet_days``? Pure/testable via ``now``.

    A successful update — even a no-op "already up to date" — just installed the newest
    engine, so the startup nudge stays quiet for a few days instead of re-nagging on the
    relaunch; after that it may show again, in case a newer release landed meanwhile.
    ``False`` for a missing/garbled ``last_update_utc``.
    """
    hours = _hours_since(state.last_update_utc, now)
    return hours is not None and hours < quiet_days * 24
