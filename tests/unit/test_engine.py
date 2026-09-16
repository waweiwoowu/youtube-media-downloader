"""Tests for resilience.engine: version intelligence + channel-aware updater (Phase 1)."""

import io
import json
import sys
from datetime import date

import pytest

import ytmd.resilience.engine as engine


def test_parse_calver_stable_and_nightly():
    assert engine._parse_calver("2026.8.19") == (2026, 8, 19)
    assert engine._parse_calver("2026.08.19") == (2026, 8, 19)      # zero-padded
    assert engine._parse_calver("2026.08.19.123456") == (2026, 8, 19)  # nightly suffix ignored
    assert engine._parse_calver("weird") is None
    assert engine._parse_calver("") is None
    assert engine._parse_calver(None) is None


def test_installed_age_days(monkeypatch):
    monkeypatch.setattr(engine, "current_version", lambda: "2026.8.1")
    assert engine.installed_age_days(today=date(2026, 8, 15)) == 14
    # an explicit version overrides the installed one
    assert engine.installed_age_days("2026.8.10", today=date(2026, 8, 15)) == 5
    # unparseable installed version -> None
    monkeypatch.setattr(engine, "current_version", lambda: "unknown")
    assert engine.installed_age_days(today=date(2026, 8, 15)) is None


def test_build_pip_command_channels_and_proxy():
    stable = engine._build_pip_command("stable")
    assert stable[0] == sys.executable
    assert stable[1:5] == ["-m", "pip", "install", "-U"]
    assert stable[-1] == "yt-dlp[default]"
    assert "--pre" not in stable

    nightly = engine._build_pip_command("nightly")
    assert "--pre" in nightly and nightly[-1] == "yt-dlp[default]"

    proxied = engine._build_pip_command("stable", proxy="http://p:8080")
    assert proxied[proxied.index("--proxy") + 1] == "http://p:8080"


class _Proc:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def test_update_engine_success_reports_before_after(monkeypatch):
    calls = []
    monkeypatch.setattr(
        engine.subprocess, "run", lambda cmd, **kw: calls.append(("pip", cmd)) or _Proc(0)
    )
    versions = iter(["2026.07.04", "2026.08.19"])  # the fresh-process probe: before, then after
    monkeypatch.setattr(
        engine, "_installed_version_fresh", lambda **kw: calls.append("probe") or next(versions)
    )
    # "before" must not import yt_dlp in-process: the launcher would then hold its files
    # (native deps are locked on Windows) while pip replaces them
    monkeypatch.setattr(engine, "current_version", lambda: pytest.fail("imported yt_dlp in-process"))

    ok, msg = engine.update_engine(channel="nightly")

    assert ok
    assert "2026.07.04 -> 2026.08.19" in msg
    assert [c if c == "probe" else c[0] for c in calls] == ["probe", "pip", "probe"]
    assert "--pre" in calls[1][1]  # nightly channel propagated to pip


def test_update_engine_refuses_in_frozen_build(monkeypatch):
    monkeypatch.setattr(engine.sys, "frozen", True, raising=False)
    monkeypatch.setattr(engine.subprocess, "run", lambda *a, **k: pytest.fail("spawned a process"))
    assert engine.can_self_update() is False
    ok, msg = engine.update_engine()
    assert not ok and msg == engine.FROZEN_UPDATE_NOTICE


def test_update_engine_no_op_is_visible(monkeypatch):
    monkeypatch.setattr(engine.subprocess, "run", lambda cmd, **kw: _Proc(0))
    monkeypatch.setattr(engine, "_installed_version_fresh", lambda **kw: "2026.8.19")

    ok, msg = engine.update_engine()

    assert ok and "already up to date" in msg.lower()


def test_update_engine_pip_failure_surfaces_stderr(monkeypatch):
    monkeypatch.setattr(engine.subprocess, "run", lambda cmd, **kw: _Proc(1, stderr="boom"))
    ok, msg = engine.update_engine()
    assert not ok and "boom" in msg


def test_update_engine_updater_unavailable(monkeypatch):
    def boom(cmd, **kw):
        raise OSError("no pip here")

    monkeypatch.setattr(engine.subprocess, "run", boom)
    ok, msg = engine.update_engine()
    assert not ok and "Could not run the updater" in msg


class _Opener:
    def __init__(self, payload=None, exc=None):
        self._payload = payload
        self._exc = exc

    def open(self, url, timeout=None):
        if self._exc:
            raise self._exc
        return _Resp(self._payload)


class _Resp:
    def __init__(self, payload):
        self._buf = io.BytesIO(payload)

    def __enter__(self):
        return self._buf

    def __exit__(self, *a):
        return False


def test_latest_available_parses_pypi(monkeypatch):
    payload = json.dumps({"info": {"version": "2026.8.19"}}).encode()
    monkeypatch.setattr(engine.urllib.request, "build_opener", lambda *a: _Opener(payload=payload))
    assert engine.latest_available() == "2026.8.19"


def test_latest_available_offline_returns_none(monkeypatch):
    monkeypatch.setattr(
        engine.urllib.request, "build_opener", lambda *a: _Opener(exc=OSError("offline"))
    )
    assert engine.latest_available() is None


def test_is_update_recommended():
    # a newer release beats the age heuristic
    rec, why = engine.is_update_recommended("2026.7.4", "2026.8.19", age_days=1)
    assert rec and "newer" in why.lower()
    # offline (latest None) but old -> age fallback fires
    rec, why = engine.is_update_recommended("2026.7.4", None, age_days=40)
    assert rec and "40 days" in why
    # current and fresh -> no nudge
    rec, why = engine.is_update_recommended("2026.8.19", "2026.8.19", age_days=2)
    assert not rec
    # offline and unknown installed version -> no false nudge
    rec, why = engine.is_update_recommended("unknown", None, age_days=None)
    assert not rec


def test_is_update_recommended_trusts_pypi_over_age():
    # The newest stable is installed but old (no release for 27 days): nothing newer to
    # get, so no "N days old" nudge — the age heuristic is only for when we can't compare.
    rec, why = engine.is_update_recommended("2026.08.19", "2026.8.19", age_days=27)
    assert not rec and "up to date" in why


def test_is_update_recommended_nightly_keeps_age_fallback():
    # PyPI's latest *stable* can't reveal newer nightlies (pre-releases), so on the
    # nightly channel an old engine still nudges even when stable isn't newer.
    rec, why = engine.is_update_recommended(
        "2026.08.30.232658", "2026.8.19", age_days=16, channel="nightly"
    )
    assert rec and "16 days" in why
    rec, _ = engine.is_update_recommended(
        "2026.09.10.123456", "2026.8.19", age_days=5, channel="nightly"
    )
    assert not rec
    # a stable release newer than the installed nightly still wins
    rec, why = engine.is_update_recommended(
        "2026.08.30.232658", "2026.9.20", age_days=1, channel="nightly"
    )
    assert rec and "newer" in why.lower()
