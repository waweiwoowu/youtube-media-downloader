"""Mediator between a UI and the core downloader.

UI-agnostic: the synchronous methods (:meth:`fetch_info`, :meth:`run_downloads`)
are driven directly by the CLI and tests, while the ``*_async`` helpers add a
daemon thread + success/error callbacks for the GUI (which marshals those
callbacks onto the Tk main thread). This keeps the orchestration — including the
"mp3 + wav downloads the mp3 then converts" rule — in one place instead of
duplicated across the GUI and CLI.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from datetime import datetime, timezone

from ytmd.core.formats import output_path
from ytmd.core.quality import QualitySelection
from ytmd.resilience import engine, engine_state


@dataclass
class EngineStatus:
    """A snapshot for the UI/CLI: what's installed, what's latest, and the verdict."""

    installed: str
    age_days: int | None
    latest: str | None
    channel: str
    recommended: bool
    reason: str
    requires_python: str | None = None  # the latest release's Python requirement, if known
    python_too_old: bool = False        # newer engines exist that this Python can't install
    python_notice: bool = False         # show ``reason`` (the "needs a newer Python" notice) now


class DownloadController:
    def __init__(self, progress_hook=None):
        self.progress_hook = progress_hook
        self.downloader = None
        # Set with the title by fetch_info (on the fetching thread), so a front-end reads
        # it without touching the downloader — whose next probe may still be running.
        self.quality_options = None

    # --- synchronous core (CLI / tests) ---------------------------------

    def fetch_info(self, url, proxy=None):
        """Construct the downloader and extract info (network I/O). Returns the title."""
        # Imported here so processes that only check/update the engine (``ytmd
        # --update-engine``) never load yt_dlp while pip replaces its files.
        from ytmd.downloader import YouTubeMediaDownloader

        self.downloader = YouTubeMediaDownloader(
            url, cookies_from_browser=None, progress_hook=self.progress_hook, proxy=proxy
        )
        self.downloader.probe()
        self.quality_options = self.downloader.quality_options
        return self.downloader.safe_title

    def existing_outputs(self, output_dir, filename, formats):
        """The files a download of ``formats`` would replace: those already in ``output_dir``
        under the same name (``filename``, else the video's title), in MP3, WAV, MP4 order.
        A download replaces them, so a front-end asks or says so first. No network."""
        name = filename or self.downloader.safe_title
        paths = [output_path(output_dir, name, fmt) for fmt in ("mp3", "wav", "mp4") if fmt in formats]
        return [path for path in paths if os.path.exists(path)]

    def run_downloads(self, output_dir, filename, formats, quality=None):
        """Download the selected formats. Returns ``(messages, mp3_path)``.

        Mirrors the original orchestration: when both MP3 and WAV are requested the
        MP3 is downloaded once and converted to WAV (rather than downloaded twice).
        ``quality`` (a QualitySelection) caps the MP4 resolution, chooses the compatible
        (H.264) MP4, sets the MP3 bitrate, and turns tags and cover art on or off for the MP3
        and MP4 (the WAV never carries them).
        """
        if self.downloader is None:
            raise RuntimeError("fetch_info() must be called before downloading")
        quality = quality or QualitySelection()

        results = []
        mp3_path = None
        want_mp3 = "mp3" in formats
        want_wav = "wav" in formats
        want_mp4 = "mp4" in formats

        if want_mp3 and want_wav:
            mp3_path = self.downloader.download_audio_mp3(
                output_dir, filename, bitrate=quality.audio_kbps, tags=quality.tags
            )
            wav_path = self.downloader.convert_mp3_to_wav(mp3_path)
            results.append(f"MP3 saved at: {mp3_path}")
            results.append(f"WAV saved at: {wav_path}")
        elif want_mp3:
            mp3_path = self.downloader.download_audio_mp3(
                output_dir, filename, bitrate=quality.audio_kbps, tags=quality.tags
            )
            results.append(f"MP3 saved at: {mp3_path}")
        elif want_wav:
            wav_path = self.downloader.download_audio_wav(output_dir, filename)
            results.append(f"WAV saved at: {wav_path}")

        if want_mp4:
            mp4_path = self.downloader.download_video_mp4(
                output_dir, filename, max_height=quality.max_height, tags=quality.tags,
                h264=quality.h264,
            )
            results.append(f"MP4 saved at: {mp4_path}")

        return results, mp3_path

    # --- threaded helpers (GUI) -----------------------------------------

    def fetch_info_async(self, url, proxy, on_success, on_error):
        def work():
            try:
                on_success(self.fetch_info(url, proxy))
            except Exception as e:  # surfaced to the UI via on_error
                on_error(e)

        threading.Thread(target=work, daemon=True).start()

    def download_async(self, output_dir, filename, formats, on_success, on_error, quality=None):
        def work():
            try:
                results, mp3_path = self.run_downloads(output_dir, filename, formats, quality)
                on_success(results, mp3_path)
            except Exception as e:
                on_error(e)

        threading.Thread(target=work, daemon=True).start()

    # --- engine self-update checks (shared by the GUI startup nudge + CLI) ---

    def check_engine(self, force=False, proxy=None) -> EngineStatus:
        """Snapshot the download engine: installed version + age, the latest release on
        PyPI, and a recommendation. PyPI is queried at most once a day unless ``force``
        (a manual check); in between, the last check's answer is reused, so a throttled
        launch reaches the same verdict. A non-forced (startup) check also stays quiet
        for a few days after a successful engine update, so an "already up to date"
        update doesn't re-nudge on relaunch. Persists state only when a network check
        actually runs, and reads/writes only the out-of-repo engine state (never a
        git-tracked file)."""
        state = engine_state.load_state()
        installed = engine.current_version()
        age = engine.installed_age_days()
        if force or engine_state.should_check(state):
            latest, requires_python = engine.latest_release(proxy=proxy)
            state = engine_state.load_state()  # re-read: the GUI may have saved meanwhile
            state.last_check_utc = datetime.now(timezone.utc).isoformat()
            state.last_check_latest = latest
            state.last_check_requires_python = requires_python
            engine_state.save_state(state)
        else:
            latest, requires_python = state.last_check_latest, state.last_check_requires_python
        python_ok = engine.python_satisfies(requires_python) if latest else None
        recommended, reason = engine.is_update_recommended(
            installed, latest, age, channel=state.channel, python_ok=python_ok
        )
        too_old = engine.python_blocks_update(installed, latest, python_ok)
        notice = False
        if too_old:
            reason = engine.python_too_old_message(latest, requires_python)
            # The startup nudge shows it once per release; a manual check always does.
            notice = force or state.python_notice_for != latest
            if notice and not force:
                state.python_notice_for = latest
                engine_state.save_state(state)
        elif recommended and not force and engine_state.recently_updated(state):
            recommended, reason = False, "The download engine was updated recently."
        return EngineStatus(
            installed, age, latest, state.channel, recommended, reason,
            requires_python=requires_python, python_too_old=too_old, python_notice=notice,
        )

    def python_update_notice(self) -> str | None:
        """The "needs a newer Python" notice when the last engine check found newer
        engines this Python can't install, else ``None``. No network: it reads the last
        check's cached answer, so an update action can show it instead of running pip."""
        state = engine_state.load_state()
        latest, requires_python = state.last_check_latest, state.last_check_requires_python
        python_ok = engine.python_satisfies(requires_python) if latest else None
        if engine.python_blocks_update(engine.current_version(), latest, python_ok):
            return engine.python_too_old_message(latest, requires_python)
        return None

    def check_engine_async(self, on_result, force=False, proxy=None):
        """Run :meth:`check_engine` off the UI thread; call ``on_result(status)`` on
        success. Fail-silent — a proactive check must never crash or block a launch."""

        def work():
            try:
                on_result(self.check_engine(force=force, proxy=proxy))
            except Exception:
                pass

        threading.Thread(target=work, daemon=True).start()
