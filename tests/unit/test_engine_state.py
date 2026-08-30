"""Tests for resilience.engine_state: out-of-repo, corrupt-safe update state (Phase 1)."""

from datetime import datetime, timedelta, timezone

import ytmd.resilience.engine_state as st


def test_load_missing_returns_defaults(tmp_path):
    s = st.load_state(tmp_path / "nope.json")
    assert s.channel == "stable"
    assert s.auto_check is True
    assert s.last_check_utc is None
    assert s.last_known_good_version is None


def test_load_corrupt_returns_defaults(tmp_path):
    p = tmp_path / "engine_state.json"
    p.write_text("{not valid json", encoding="utf-8")
    assert st.load_state(p).channel == "stable"


def test_load_non_object_returns_defaults(tmp_path):
    p = tmp_path / "engine_state.json"
    p.write_text("[1, 2, 3]", encoding="utf-8")
    assert st.load_state(p).channel == "stable"


def test_save_load_roundtrip_and_creates_parent(tmp_path):
    p = tmp_path / "made" / "on" / "save" / "engine_state.json"
    s = st.EngineState(channel="nightly", last_known_good_version="2026.8.19", auto_check=False)
    assert st.save_state(s, p) is True
    loaded = st.load_state(p)
    assert loaded.channel == "nightly"
    assert loaded.last_known_good_version == "2026.8.19"
    assert loaded.auto_check is False


def test_load_ignores_unknown_keys_and_clamps_channel(tmp_path):
    p = tmp_path / "engine_state.json"
    p.write_text('{"channel": "banana", "bogus_key": 1}', encoding="utf-8")
    s = st.load_state(p)
    assert s.channel == "stable"  # unknown channel clamped
    assert not hasattr(s, "bogus_key")


def test_should_check_throttle():
    now = datetime(2026, 8, 30, 12, 0, tzinfo=timezone.utc)
    assert st.should_check(st.EngineState(), now=now) is True  # never checked -> due
    stale = st.EngineState(last_check_utc=(now - timedelta(hours=25)).isoformat())
    assert st.should_check(stale, now=now) is True
    recent = st.EngineState(last_check_utc=(now - timedelta(hours=1)).isoformat())
    assert st.should_check(recent, now=now) is False
    assert st.should_check(st.EngineState(auto_check=False), now=now) is False  # opted out


def test_should_check_tolerates_garbled_timestamp():
    now = datetime(2026, 8, 30, 12, 0, tzinfo=timezone.utc)
    assert st.should_check(st.EngineState(last_check_utc="not-a-date"), now=now) is True


def test_state_path_is_under_ytmd():
    assert st.state_path().name == "engine_state.json"
    assert st.state_path().parent.name == "ytmd"
