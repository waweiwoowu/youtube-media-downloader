"""Tests for the shared DownloadController orchestration (4.1)."""

import threading
from datetime import datetime, timedelta, timezone

import pytest

from ytmd import controller as controller_mod
from ytmd.controller import DownloadController
from ytmd.core.quality import QualitySelection


class _FakeDownloader:
    def __init__(self):
        self.calls = []
        self.quality = {}
        self.tags = {}

    def download_audio_mp3(self, output_dir, filename, bitrate=None, tags=True):
        self.calls.append("mp3")
        self.quality["mp3"] = bitrate
        self.tags["mp3"] = tags
        return f"{output_dir}/{filename}.mp3"

    def download_audio_wav(self, output_dir, filename):
        self.calls.append("wav")
        return f"{output_dir}/{filename}.wav"

    def download_video_mp4(self, output_dir, filename, max_height=None, tags=True, h264=False):
        self.calls.append("mp4")
        self.quality["mp4"] = max_height
        self.tags["mp4"] = tags
        self.h264 = h264
        return f"{output_dir}/{filename}.mp4"

    def convert_mp3_to_wav(self, mp3_path):
        self.calls.append("convert")
        return mp3_path.replace(".mp3", ".wav")


def _controller():
    c = DownloadController()
    c.downloader = _FakeDownloader()
    return c


def test_mp3_and_wav_downloads_mp3_once_then_converts():
    c = _controller()
    results, mp3 = c.run_downloads("out", "song", ["mp3", "wav"])
    assert c.downloader.calls == ["mp3", "convert"]  # not two downloads
    assert mp3 == "out/song.mp3"
    assert "MP3 saved at: out/song.mp3" in results
    assert "WAV saved at: out/song.wav" in results


def test_wav_only_uses_dedicated_wav_download():
    c = _controller()
    _, mp3 = c.run_downloads("out", "song", ["wav"])
    assert c.downloader.calls == ["wav"]
    assert mp3 is None


def test_mp4_only():
    c = _controller()
    c.run_downloads("out", "clip", ["mp4"])
    assert c.downloader.calls == ["mp4"]


def test_all_three_formats_in_order():
    c = _controller()
    c.run_downloads("out", "x", ["mp3", "wav", "mp4"])
    assert c.downloader.calls == ["mp3", "convert", "mp4"]


def test_quality_selection_reaches_the_downloads():
    c = _controller()
    c.run_downloads("out", "x", ["mp3", "wav", "mp4"], QualitySelection(720, 320))
    assert c.downloader.quality == {"mp3": 320, "mp4": 720}


def test_no_quality_selection_keeps_the_defaults():
    c = _controller()
    c.run_downloads("out", "x", ["mp3", "mp4"])
    assert c.downloader.quality == {"mp3": None, "mp4": None}
    assert c.downloader.tags == {"mp3": True, "mp4": True}


def test_the_compatible_choice_reaches_the_mp4():
    c = _controller()
    c.run_downloads("out", "x", ["mp4"], QualitySelection(max_height=720, h264=True))
    assert (c.downloader.quality["mp4"], c.downloader.h264) == (720, True)
    c.run_downloads("out", "x", ["mp4"])
    assert c.downloader.h264 is False


def test_the_tags_choice_reaches_the_downloads():
    c = _controller()
    c.run_downloads("out", "x", ["mp3", "wav", "mp4"], QualitySelection(tags=False))
    assert c.downloader.calls == ["mp3", "convert", "mp4"]  # still one MP3, then converted
    assert c.downloader.tags == {"mp3": False, "mp4": False}


def test_existing_outputs_lists_the_files_a_download_would_replace(tmp_path):
    c = _controller()
    (tmp_path / "song.mp3").write_bytes(b"x")
    (tmp_path / "song.mp4").write_bytes(b"x")
    (tmp_path / "other.wav").write_bytes(b"x")
    assert c.existing_outputs(str(tmp_path), "song", ["wav", "mp3", "mp4"]) == [
        str(tmp_path / "song.mp3"), str(tmp_path / "song.mp4")]
    assert c.existing_outputs(str(tmp_path), "song", ["wav"]) == []
    assert c.existing_outputs(str(tmp_path / "missing"), "song", ["mp3"]) == []


def test_existing_outputs_counts_the_wav_an_mp3_converts_to(tmp_path):
    # MP3 + WAV writes the WAV by converting the MP3: that WAV is replaced too.
    c = _controller()
    (tmp_path / "song.wav").write_bytes(b"x")
    assert c.existing_outputs(str(tmp_path), "song", ["mp3", "wav"]) == [str(tmp_path / "song.wav")]


def test_existing_outputs_without_a_filename_uses_the_title(tmp_path):
    c = _controller()
    c.downloader.safe_title = "Title"
    (tmp_path / "Title.mp4").write_bytes(b"x")
    assert c.existing_outputs(str(tmp_path), None, ["mp4"]) == [str(tmp_path / "Title.mp4")]


def test_fetch_info_keeps_the_quality_options(monkeypatch):
    import ytmd.downloader as downloader_mod

    class _Probed:
        def __init__(self, url, **kwargs):
            pass

        def probe(self):
            pass

        safe_title = "Title"
        quality_options = "the options"

    monkeypatch.setattr(downloader_mod, "YouTubeMediaDownloader", _Probed)
    c = DownloadController()
    assert c.fetch_info("https://youtu.be/x") == "Title"
    assert c.quality_options == "the options"


def test_run_downloads_before_fetch_raises():
    with pytest.raises(RuntimeError):
        DownloadController().run_downloads("out", "x", ["mp3"])


# --- engine self-update checks -------------------------------------------

def _engine_env(
    monkeypatch, installed, age, latest, should_check, requires_python=None, **state_fields
):
    """Wire the engine/engine_state seams the controller uses (``state_fields`` seed the
    loaded ``EngineState``). Returns (net, saved) dicts so a test can assert whether the
    network + persist actually ran, and what was persisted (``saved["state"]``)."""
    monkeypatch.setattr(controller_mod.engine, "current_version", lambda: installed)
    monkeypatch.setattr(controller_mod.engine, "installed_age_days", lambda: age)
    net = {"called": False}

    def fake_latest(proxy=None):
        net["called"] = True
        return latest, requires_python

    monkeypatch.setattr(controller_mod.engine, "latest_release", fake_latest)
    state = controller_mod.engine_state.EngineState(**state_fields)
    monkeypatch.setattr(controller_mod.engine_state, "load_state", lambda: state)
    monkeypatch.setattr(controller_mod.engine_state, "should_check", lambda s: should_check)
    saved = {"called": False}
    monkeypatch.setattr(
        controller_mod.engine_state,
        "save_state",
        lambda s: saved.update(called=True, state=s) or True,
    )
    return net, saved


def _hours_ago(hours):
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()


def test_check_engine_recommends_when_newer(monkeypatch):
    net, saved = _engine_env(monkeypatch, "2026.7.4", 40, "2026.8.19", should_check=True)
    status = DownloadController().check_engine()
    assert status.installed == "2026.7.4" and status.latest == "2026.8.19"
    assert status.recommended is True
    assert net["called"] and saved["called"]  # a real check ran and persisted the time


def test_check_engine_throttled_skips_network(monkeypatch):
    net, saved = _engine_env(monkeypatch, "2026.8.19", 2, "2026.9.9", should_check=False)
    status = DownloadController().check_engine(force=False)
    assert net["called"] is False          # throttled -> no PyPI call
    assert status.latest is None
    assert status.recommended is False     # age 2 < threshold, nothing newer known
    assert saved["called"] is False        # nothing persisted when no check ran


def test_check_engine_force_overrides_throttle(monkeypatch):
    net, _ = _engine_env(monkeypatch, "2026.7.4", 5, "2026.8.19", should_check=False)
    status = DownloadController().check_engine(force=True)
    assert net["called"] is True           # force -> network despite throttle
    assert status.recommended is True


def test_check_engine_newest_but_old_does_not_nudge(monkeypatch):
    # PyPI confirms the installed engine is the newest release: its age alone (27 days
    # without a new release) must not show the "N days old" nudge.
    _, saved = _engine_env(monkeypatch, "2026.08.19", 27, "2026.8.19", should_check=True)
    status = DownloadController().check_engine()
    assert status.recommended is False
    assert saved["state"].last_check_latest == "2026.8.19"  # remembered for throttled launches


def test_check_engine_throttled_reuses_last_check_answer(monkeypatch):
    # A relaunch within the day makes no network call, but the last check's answer still
    # applies instead of falling back to the age heuristic.
    net, _ = _engine_env(
        monkeypatch, "2026.08.19", 27, None, should_check=False, last_check_latest="2026.8.19"
    )
    status = DownloadController().check_engine()
    assert net["called"] is False
    assert status.latest == "2026.8.19" and status.recommended is False


def test_check_engine_passes_channel_to_recommendation(monkeypatch):
    # nightly: stable isn't newer, but the engine is old -> still nudges (age fallback)
    _engine_env(
        monkeypatch, "2026.08.30.232658", 16, "2026.8.19", should_check=True, channel="nightly"
    )
    assert DownloadController().check_engine().recommended is True


def test_check_engine_quiet_for_a_few_days_after_update(monkeypatch):
    # Offline and old would nudge, but an update just succeeded (e.g. "already up to date").
    _engine_env(
        monkeypatch, "2026.08.19", 27, None, should_check=False, last_update_utc=_hours_ago(1)
    )
    assert DownloadController().check_engine().recommended is False
    # a manual (forced) check still reports the truth
    assert DownloadController().check_engine(force=True).recommended is True


def test_check_engine_nudges_again_after_quiet_window(monkeypatch):
    _engine_env(
        monkeypatch, "2026.08.19", 31, None, should_check=False, last_update_utc=_hours_ago(4 * 24)
    )
    assert DownloadController().check_engine().recommended is True


@pytest.fixture
def py310(monkeypatch):
    """Make the engine's Python checks see Python 3.10.12, as on an old install."""
    eng = controller_mod.engine
    satisfies, message = eng.python_satisfies, eng.python_too_old_message
    vi = (3, 10, 12, "final", 0)
    monkeypatch.setattr(eng, "python_satisfies", lambda spec: satisfies(spec, version_info=vi))
    monkeypatch.setattr(
        eng, "python_too_old_message", lambda v, spec: message(v, spec, version_info=vi)
    )


_TOO_OLD = (
    "A newer engine (2026.12.6) needs Python 3.11+; this is Python 3.10.12. Install a newer "
    "Python, then run install.bat again and answer Y to rebuild the environment."
)


def test_check_engine_says_when_python_is_too_old(monkeypatch, py310):
    _, saved = _engine_env(
        monkeypatch, "2026.10.21", 56, "2026.12.6", should_check=True, requires_python=">=3.11"
    )
    status = DownloadController().check_engine()
    assert status.recommended is False                 # no update offer...
    assert status.python_too_old and status.python_notice  # ...the notice instead
    assert status.reason == _TOO_OLD
    assert status.requires_python == ">=3.11"
    assert saved["state"].last_check_requires_python == ">=3.11"  # cached for throttled launches
    assert saved["state"].python_notice_for == "2026.12.6"       # shown once for this release


def test_check_engine_python_notice_once_per_release(monkeypatch, py310):
    # Throttled relaunch: the cached answer reaches the same verdict, but the startup
    # notice for this release was already shown.
    net, _ = _engine_env(
        monkeypatch, "2026.10.21", 56, "2026.12.6", should_check=False, requires_python=">=3.11",
        last_check_latest="2026.12.6", last_check_requires_python=">=3.11",
        python_notice_for="2026.12.6",
    )
    status = DownloadController().check_engine()
    assert net["called"] is False
    assert status.python_too_old and not status.python_notice and not status.recommended
    # a manual check (--check-engine) always says it
    forced = DownloadController().check_engine(force=True)
    assert forced.python_notice and forced.reason == _TOO_OLD


def test_check_engine_python_notice_again_for_a_newer_release(monkeypatch, py310):
    _engine_env(
        monkeypatch, "2026.10.21", 56, None, should_check=False,
        last_check_latest="2027.1.5", last_check_requires_python=">=3.11",
        python_notice_for="2026.12.6",
    )
    assert DownloadController().check_engine().python_notice is True


def test_check_engine_python_ok_offers_update(monkeypatch):
    # this Python (3.11+) satisfies the requirement: the ordinary update offer
    _engine_env(
        monkeypatch, "2026.10.21", 56, "2026.12.6", should_check=True, requires_python=">=3.11"
    )
    status = DownloadController().check_engine()
    assert status.recommended and not status.python_too_old and not status.python_notice


def test_check_engine_unknown_requirement_fails_open(monkeypatch, py310):
    _engine_env(monkeypatch, "2026.10.21", 56, "2026.12.6", should_check=True, requires_python=None)
    status = DownloadController().check_engine()
    assert status.recommended and not status.python_too_old


def test_python_update_notice_reads_the_cached_check(monkeypatch, py310):
    _engine_env(
        monkeypatch, "2026.10.21", 56, None, should_check=False,
        last_check_latest="2026.12.6", last_check_requires_python=">=3.11",
    )
    assert DownloadController().python_update_notice() == _TOO_OLD


def test_python_update_notice_none_when_python_is_fine_or_unknown(monkeypatch, py310):
    _engine_env(monkeypatch, "2026.10.21", 56, None, should_check=False)  # never checked
    assert DownloadController().python_update_notice() is None
    _engine_env(
        monkeypatch, "2026.10.21", 56, None, should_check=False,
        last_check_latest="2026.12.6", last_check_requires_python=">=3.10",
    )
    assert DownloadController().python_update_notice() is None


def test_check_engine_async_delivers_result(monkeypatch):
    _engine_env(monkeypatch, "2026.7.4", 40, "2026.8.19", should_check=True)
    done = threading.Event()
    box = {}
    DownloadController().check_engine_async(
        on_result=lambda s: (box.update(s=s), done.set()), force=True
    )
    assert done.wait(timeout=5)
    assert box["s"].recommended is True
