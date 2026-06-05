"""Mediator between a UI and the core downloader.

UI-agnostic: the synchronous methods (:meth:`fetch_info`, :meth:`run_downloads`)
are driven directly by the CLI and tests, while the ``*_async`` helpers add a
daemon thread + success/error callbacks for the GUI (which marshals those
callbacks onto the Tk main thread). This keeps the orchestration — including the
"mp3 + wav downloads the mp3 then converts" rule — in one place instead of
duplicated across the GUI and CLI.
"""

import threading

from ytmd.downloader import YouTubeMediaDownloader


class DownloadController:
    def __init__(self, progress_hook=None):
        self.progress_hook = progress_hook
        self.downloader = None

    # --- synchronous core (CLI / tests) ---------------------------------

    def fetch_info(self, url, proxy=None):
        """Construct the downloader and extract info (network I/O). Returns the title."""
        self.downloader = YouTubeMediaDownloader(
            url, cookies_from_browser=None, progress_hook=self.progress_hook, proxy=proxy
        )
        self.downloader.probe()
        return self.downloader.safe_title

    def run_downloads(self, output_dir, filename, formats):
        """Download the selected formats. Returns ``(messages, mp3_path)``.

        Mirrors the original orchestration: when both MP3 and WAV are requested the
        MP3 is downloaded once and converted to WAV (rather than downloaded twice).
        """
        if self.downloader is None:
            raise RuntimeError("fetch_info() must be called before downloading")

        results = []
        mp3_path = None
        want_mp3 = "mp3" in formats
        want_wav = "wav" in formats
        want_mp4 = "mp4" in formats

        if want_mp3 and want_wav:
            mp3_path = self.downloader.download_audio_mp3(output_dir, filename)
            wav_path = self.downloader.convert_mp3_to_wav(mp3_path)
            results.append(f"MP3 saved at: {mp3_path}")
            results.append(f"WAV saved at: {wav_path}")
        elif want_mp3:
            mp3_path = self.downloader.download_audio_mp3(output_dir, filename)
            results.append(f"MP3 saved at: {mp3_path}")
        elif want_wav:
            wav_path = self.downloader.download_audio_wav(output_dir, filename)
            results.append(f"WAV saved at: {wav_path}")

        if want_mp4:
            mp4_path = self.downloader.download_video_mp4(output_dir, filename)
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

    def download_async(self, output_dir, filename, formats, on_success, on_error):
        def work():
            try:
                results, mp3_path = self.run_downloads(output_dir, filename, formats)
                on_success(results, mp3_path)
            except Exception as e:
                on_error(e)

        threading.Thread(target=work, daemon=True).start()
