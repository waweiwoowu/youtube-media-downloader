"""Mediator between a UI and the core downloader.

UI-agnostic: the synchronous methods (:meth:`fetch_info`, :meth:`run_downloads`)
are driven directly by the CLI and tests, while the ``*_async`` helpers add a
daemon thread + success/error callbacks for the GUI (which marshals those
callbacks onto the Tk main thread). This keeps the orchestration — including the
"mp3 + wav downloads the mp3 then converts" rule — in one place instead of
duplicated across the GUI and CLI.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import datetime, timezone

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

    def run_downloads(self, output_dir, filename, formats, quality=None):
        """Download the selected formats. Returns ``(messages, mp3_path)``.

        Mirrors the original orchestration: when both MP3 and WAV are requested the
        MP3 is downloaded once and converted to WAV (rather than downloaded twice).
        ``quality`` (a QualitySelection) caps the MP4 resolution and sets the MP3 bitrate.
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
                output_dir, filename, bitrate=quality.audio_kbps
            )
            wav_path = self.downloader.convert_mp3_to_wav(mp3_path)
            results.append(f"MP3 saved at: {mp3_path}")
            results.append(f"WAV saved at: {wav_path}")
        elif want_mp3:
            mp3_path = self.downloader.download_audio_mp3(
                output_dir, filename, bitrate=quality.audio_kbps
            )
            results.append(f"MP3 saved at: {mp3_path}")
        elif want_wav:
            wav_path = self.downloader.download_audio_wav(output_dir, filename)
            results.append(f"WAV saved at: {wav_path}")

        if want_mp4:
            mp4_path = self.downloader.download_video_mp4(
                output_dir, filename, max_height=quality.max_height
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
            latest = engine.latest_available(proxy=proxy)
            state = engine_state.load_state()  # re-read: the GUI may have saved meanwhile
            state.last_check_utc = datetime.now(timezone.utc).isoformat()
            state.last_check_latest = latest
            engine_state.save_state(state)
        else:
            latest = state.last_check_latest
        recommended, reason = engine.is_update_recommended(
            installed, latest, age, channel=state.channel
        )
        if recommended and not force and engine_state.recently_updated(state):
            recommended, reason = False, "The download engine was updated recently."
        return EngineStatus(installed, age, latest, state.channel, recommended, reason)

    def check_engine_async(self, on_result, force=False, proxy=None):
        """Run :meth:`check_engine` off the UI thread; call ``on_result(status)`` on
        success. Fail-silent — a proactive check must never crash or block a launch."""

        def work():
            try:
                on_result(self.check_engine(force=force, proxy=proxy))
            except Exception:
                pass

        threading.Thread(target=work, daemon=True).start()
