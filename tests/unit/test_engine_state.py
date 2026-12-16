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


def test_recently_updated_quiet_window():
    now = datetime(2026, 9, 15, 12, 0, tzinfo=timezone.utc)

    def updated(ago):
        return st.EngineState(last_update_utc=(now - ago).isoformat())

    assert st.recently_updated(st.EngineState(), now=now) is False  # never updated
    assert st.recently_updated(updated(timedelta(minutes=1)), now=now) is True
    assert st.recently_updated(updated(timedelta(days=2, hours=23)), now=now) is True
    assert st.recently_updated(updated(timedelta(days=3, hours=1)), now=now) is False  # may nudge again
    assert st.recently_updated(st.EngineState(last_update_utc="garbled"), now=now) is False


def test_load_v1_state_gets_defaults_and_a_due_check(tmp_path):
    # A v1 file (older build: no last_check_latest / last_update_utc) still loads, and its
    # throttle is reset — there is no cached PyPI answer to reuse, so re-check at startup.
    p = tmp_path / "engine_state.json"
    p.write_text(
        '{"channel": "nightly", "last_check_utc": "2026-09-15T07:58:19+00:00", "schema_version": 1}',
        encoding="utf-8",
    )
    s = st.load_state(p)
    assert s.channel == "nightly"
    assert s.last_check_latest is None and s.last_update_utc is None
    assert s.last_check_utc is None and st.should_check(s) is True
    assert s.schema_version == 3


def test_load_v2_state_loads_and_makes_a_check_due(tmp_path):
    # A v2 file (before the Python fields) still loads, with the requirement unknown, and
    # its throttle is reset: the next startup check fetches the requirement.
    p = tmp_path / "engine_state.json"
    p.write_text(
        '{"channel": "stable", "last_check_utc": "2026-12-15T07:58:19+00:00",'
        ' "last_check_latest": "2026.12.6", "schema_version": 2}',
        encoding="utf-8",
    )
    s = st.load_state(p)
    assert s.last_check_latest == "2026.12.6"
    assert s.last_check_requires_python is None and s.python_notice_for is None
    assert s.last_check_utc is None and st.should_check(s) is True
    assert s.schema_version == 3


def test_save_load_keeps_the_python_fields(tmp_path):
    p = tmp_path / "engine_state.json"
    st.save_state(
        st.EngineState(last_check_requires_python=">=3.11", python_notice_for="2026.12.6"), p
    )
    s = st.load_state(p)
    assert s.last_check_requires_python == ">=3.11" and s.python_notice_for == "2026.12.6"


def test_load_current_schema_keeps_throttle(tmp_path):
    p = tmp_path / "engine_state.json"
    st.save_state(st.EngineState(last_check_utc="2026-09-15T07:58:19+00:00"), p)
    assert st.load_state(p).last_check_utc == "2026-09-15T07:58:19+00:00"


def test_state_path_is_under_ytmd():
    assert st.state_path().name == "engine_state.json"
    assert st.state_path().parent.name == "ytmd"
