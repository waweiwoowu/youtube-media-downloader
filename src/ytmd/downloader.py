import copy
import logging
import os
import shutil
import sys
from time import sleep, time

import yt_dlp

from ytmd.core.formats import (
    MP3_PROFILE,
    MP4_PROFILE,
    WAV_PROFILE,
    get_available_formats,
    output_path,
)
from ytmd.core.quality import QualitySelection, build_quality_options, quality_overlay
from ytmd.core.sanitize import sanitize_title
from ytmd.core.url import process_playlist_url
from ytmd.errors import (
    DownloadFailedError,
    ExtractionError,
    ForbiddenError,
    FormatUnavailableError,
    NetworkError,
    OutputDirectoryError,
    PostProcessError,
    YtmdError,
    friendly_message,
    is_forbidden,
    is_network_error,
    network_message,
)
from ytmd.postprocess.convert import mp3_to_wav
from ytmd.postprocess.ffmpeg import find_ffmpeg
from ytmd.resilience.config import load_config
from ytmd.resilience.headers import get_headers
from ytmd.resilience.policy import run_with_resilience
from ytmd.resilience.strategies import AttemptParams, build_attempts, build_overlay

_FFMPEG_MISSING_MESSAGE = (
    "ffmpeg was not found, but it is required to convert and merge downloads "
    "(MP3/WAV extraction and MP4 video+audio merging all shell out to ffmpeg).\n"
    "Install it and try again:\n"
    "  - Windows: run `python scripts/fetch_ffmpeg.py` (downloads ffmpeg.exe to the "
    "project root), or install ffmpeg and add it to PATH.\n"
    "  - macOS/Linux: install via your package manager (e.g. `brew install ffmpeg` "
    "or `sudo apt install ffmpeg`) and ensure `ffmpeg` is on PATH."
)


class YouTubeMediaDownloader:
    """Orchestrates extraction → format choice → download → post-processing.

    Public API (kept stable for the GUI/CLI through the refactor):
    ``YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)``,
    ``.safe_title``, ``.available_formats``, ``.download_audio_mp3/wav(out, name)``,
    ``.download_video_mp4(out, name)``, ``.convert_mp3_to_wav(path)``. Additive since:
    ``.quality_options`` and the optional ``bitrate=`` / ``max_height=`` / ``tags=`` / ``h264=``
    download arguments.

    Extraction is lazy (``probe()`` runs on first use). 403 recovery is driven by
    ``resilience/clients.yaml`` via a pure, ordered policy — no instance-state
    mutation during retries.
    """

    DEFAULT_OUTPUT_DIR = "./downloads"
    MIN_DOWNLOAD_INTERVAL = 30  # seconds between downloads

    def __init__(self, url, cookies_from_browser=None, progress_hook=None, proxy=None):
        # Library code must not call logging.basicConfig(); the entry point does.
        self.logger = logging.getLogger(__name__)

        self.url = process_playlist_url(url)
        self.cookies_from_browser = cookies_from_browser
        self.progress_hook = progress_hook
        self.proxy = proxy
        self.last_download_time = 0
        self.min_download_interval = self.MIN_DOWNLOAD_INTERVAL
        self._config = load_config()

        self.logger.debug(f"Initializing YouTubeMediaDownloader for URL: {self.url}")
        self.logger.debug(f"Using cookies from browser: {self.cookies_from_browser}")
        self.logger.debug(f"Using proxy: {self.proxy}")

        # Extraction is deferred to probe() (no network I/O in __init__).
        self._info = None
        self._safe_title = None
        self._available_formats = None
        self._quality_options = None

    # --- lazy extraction -------------------------------------------------

    def probe(self):
        """Extract video info (network I/O). Idempotent — runs once, lazily."""
        if self._info is not None:
            return
        self._info = self._run_probe()
        self._safe_title = sanitize_title(self._info.get("title", "output"))
        self._available_formats = get_available_formats(self._info)
        self._quality_options = build_quality_options(self._info)
        self.logger.debug(f"Video title: {self._safe_title}")
        self.logger.debug(f"Available formats: {self._available_formats}")
        self.logger.debug(f"Quality options: {self._quality_options}")
        self._log_available_audio_formats()

    @property
    def info(self):
        self.probe()
        return self._info

    @property
    def safe_title(self):
        self.probe()
        return self._safe_title

    @property
    def available_formats(self):
        self.probe()
        return self._available_formats

    @property
    def quality_options(self):
        """Selectable video/audio qualities with estimated sizes (a ``QualityOptions``)."""
        self.probe()
        return self._quality_options

    def _run_probe(self):
        base = self._base_params()
        ladder = build_attempts(self._config, base, kind=None)
        try:
            return run_with_resilience(base, ladder, self._extract_info, logger=self.logger)
        except ForbiddenError as e:
            # Every 403 recovery attempt failed — the engine is likely stale. Keep
            # it a (friendly-message) ForbiddenError so front-ends can branch on the
            # type and offer to update the engine (the GUI does this on a 403).
            raise ForbiddenError(self._exhausted_403_message(e)) from e

    def _extract_info(self, params):
        """One extraction attempt with the given AttemptParams. Raises typed errors."""
        opts = {
            "noplaylist": True,
            "extract_flat": False,
            "js_runtimes": self._get_js_runtimes(),
        }
        opts.update(self._ffmpeg_opts())
        opts.update(self._overlay(params))
        self.logger.debug("Extracting info (step=%s) with options: %s", params.name, opts)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                result = ydl.extract_info(self.url, download=False)
                self.logger.debug("Video info extraction successful")
                return result
        except Exception as e:
            self.logger.error(f"Video info extraction failed: {str(e)}")
            # Network first: is_forbidden falls back to the text, where "403" may appear anywhere.
            if is_network_error(e):
                raise NetworkError(network_message(e)) from e
            if is_forbidden(e):
                raise ForbiddenError(str(e)) from e
            raise ExtractionError(friendly_message(e)) from e

    # --- resilience plumbing --------------------------------------------

    def _base_params(self):
        """The first (happy-path) attempt: constructor auth + config default client."""
        return AttemptParams(
            name="base",
            cookies_from_browser=self.cookies_from_browser,
            proxy=self.proxy,
            player_clients=self._config.default_player_clients,
        )

    def _overlay(self, params):
        """Pure yt-dlp options fragment for an attempt (cookies/proxy/clients/UA)."""
        ua = get_headers(self._config.ua_pool or None) if self._config.ua_enabled else None
        return build_overlay(params, ua_headers=ua)

    def _ffmpeg_opts(self):
        """yt-dlp options pinning ffmpeg, when a real binary was found.

        Centralizes discovery in ``postprocess/ffmpeg.py`` and hands yt-dlp the
        explicit path instead of relying solely on the PATH tweak that
        ``configure_ffmpeg()`` makes at process start (which never happens when
        the library is used directly). Empty when ffmpeg is absent — downloads
        fail fast with guidance in ``_download_format``.
        """
        path = find_ffmpeg()
        return {"ffmpeg_location": path} if path else {}

    def _primary_selector(self, profile):
        kind = "audio" if profile.key in ("mp3", "wav") else "video"
        return self._config.primary_selector(kind)

    def _exhausted_403_message(self, error):
        return (
            f"{friendly_message(error)}\n\n"
            "All 403 recovery attempts failed. YouTube may have changed something — "
            "update the download engine (run `ytmd --update-engine`, or use "
            "Help → Update download engine in the GUI), then try again."
        )

    def _get_js_runtimes(self):
        """Detect JavaScript runtimes for yt-dlp (required for YouTube since ~2025).
        Returns a dict passed as the js_runtimes option; use path None to use default/PATH.
        """
        runtimes = {}
        # Deno, yt-dlp's default: pip installs it (yt-dlp's `deno` extra) beside the venv's
        # python, which is on PATH only when the venv is activated. Else None: PATH.
        deno = os.path.join(
            os.path.dirname(sys.executable), "deno.exe" if os.name == "nt" else "deno"
        )
        deno_path = os.path.normpath(deno).replace("\\", "/") if os.path.isfile(deno) else None
        runtimes["deno"] = {"path": deno_path}
        # Node: prefer shutil.which, then common Windows path (normalize to forward slashes)
        node_path = shutil.which("node")
        if not node_path and os.name == "nt":
            candidates = [
                os.path.join(os.environ.get("NODE_HOME", ""), "node.exe"),
                r"C:\Program Files\nodejs\node.exe",
                r"C:\Program Files (x86)\nodejs\node.exe",
            ]
            for p in candidates:
                if p and os.path.isfile(p):
                    node_path = p
                    break
        if node_path:
            runtimes["node"] = {"path": os.path.normpath(node_path).replace("\\", "/")}
        # Bun optional
        bun_path = shutil.which("bun")
        if bun_path:
            runtimes["bun"] = {"path": os.path.normpath(bun_path).replace("\\", "/")}
        return runtimes

    def _create_ydl(self, opts):
        """Create a yt-dlp instance from fully-built options (seam for tests)."""
        self.logger.debug("Creating yt-dlp instance with options: %s", opts)
        return yt_dlp.YoutubeDL(opts)

    # --- helpers ---------------------------------------------------------

    def _wait_for_rate_limit(self):
        """Ensure minimum time between downloads."""
        current_time = time()
        time_since_last = current_time - self.last_download_time
        if time_since_last < self.min_download_interval:
            sleep(self.min_download_interval - time_since_last)
        self.last_download_time = time()

    def _ensure_output_dir(self, output_dir):
        """Ensure output directory exists and is writable."""
        try:
            os.makedirs(output_dir, exist_ok=True)
            test_file = os.path.join(output_dir, ".write_test")
            with open(test_file, "w") as f:
                f.write("test")
            os.remove(test_file)
            return True
        except Exception:
            return False

    def _log_available_audio_formats(self):
        """Log available audio formats for debugging 403 / format selection."""
        try:
            formats = self._info.get("formats", [])
            audio_formats = [
                f
                for f in formats
                if f.get("vcodec") == "none" and f.get("acodec") != "none"
            ]
            if not audio_formats:
                self.logger.debug("No audio-only formats in extracted info")
                return
            self.logger.info(
                "Available audio formats (id, ext, acodec, protocol): %s",
                [
                    (f.get("format_id"), f.get("ext"), f.get("acodec"), f.get("protocol"))
                    for f in audio_formats
                ],
            )
            for f in audio_formats:
                has_url = "url" in f and bool(f.get("url"))
                self.logger.debug(
                    "  format_id=%s ext=%s acodec=%s protocol=%s has_url=%s",
                    f.get("format_id"), f.get("ext"), f.get("acodec"),
                    f.get("protocol"), has_url,
                )
        except Exception as e:
            self.logger.debug("Could not log audio formats: %s", e)

    # --- download core ---------------------------------------------------

    def _download(self, profile, output_dir, filename, params=None, quality=None):
        """One download attempt with the given AttemptParams (collapses the three
        former ``_download_*_internal`` methods). ``quality`` (a QualitySelection) is
        the user's choice and holds across every attempt. Raises ForbiddenError on 403."""
        params = params or self._base_params()
        filename = filename or self.safe_title
        template = os.path.join(output_dir, f"{filename}.%(ext)s")
        format_str = params.format_spec or self._primary_selector(profile)
        self.logger.debug(
            "%s download (step=%s) using format spec: %s", profile.key, params.name, format_str
        )

        opts = {"noplaylist": True, "js_runtimes": self._get_js_runtimes()}
        opts.update(self._ffmpeg_opts())
        opts.update(self._overlay(params))
        if self.progress_hook:
            opts["progress_hooks"] = [self.progress_hook]
        opts["format"] = format_str
        opts["outtmpl"] = template
        # A file of the same name is replaced, as the MP3 and WAV conversions always did. By
        # default yt-dlp keeps an existing video file and only post-processes it again, so a
        # repeat MP4 download changed nothing. Front-ends ask first (controller.existing_outputs).
        opts["overwrites"] = True
        # Fresh copies per call (yt-dlp may mutate postprocessor dicts).
        opts["postprocessors"] = copy.deepcopy(profile.postprocessors)
        if profile.merge_output_format:
            opts["merge_output_format"] = profile.merge_output_format
        if profile.postprocessor_args is not None:
            opts["postprocessor_args"] = copy.deepcopy(profile.postprocessor_args)
        opts.update(quality_overlay(profile, quality))

        try:
            with self._create_ydl(opts) as ydl:
                ydl.download([self.url])
        except Exception as e:
            if is_network_error(e):
                raise NetworkError(network_message(e)) from e
            if is_forbidden(e):
                raise ForbiddenError(str(e)) from e
            raise
        return output_path(output_dir, filename, profile.key)

    def _download_format(self, profile, output_dir, filename, quality=None):
        """Public-facing download: availability check, rate limit, output dir check,
        then the config-driven 403 recovery policy around the single download path."""
        if not self.available_formats.get(profile.key, False):
            raise FormatUnavailableError(
                f"{profile.key.upper()} format is not available for this video"
            )

        # Every output format shells out to ffmpeg (MP3/WAV extraction, MP4
        # video+audio merge). Fail fast with guidance instead of letting yt-dlp
        # abort deep in the download with a cryptic "ffmpeg is not installed".
        if find_ffmpeg() is None:
            raise PostProcessError(_FFMPEG_MISSING_MESSAGE)

        self._wait_for_rate_limit()
        if not self._ensure_output_dir(output_dir):
            raise OutputDirectoryError(f"Cannot write to output directory: {output_dir}")

        filename = filename or self.safe_title
        kind = "audio" if profile.key in ("mp3", "wav") else "video"
        base = self._base_params()
        ladder = build_attempts(self._config, base, kind=kind)

        def attempt(params):
            return self._download(profile, output_dir, filename, params, quality)

        try:
            return run_with_resilience(base, ladder, attempt, logger=self.logger)
        except ForbiddenError as e:
            # Ladder exhausted on a 403: re-raise as a (friendly-message)
            # ForbiddenError so the GUI/CLI can recognise it and offer to update
            # the download engine — the #1 fix for a YouTube 403.
            raise ForbiddenError(self._exhausted_403_message(e)) from e
        except YtmdError:
            raise  # already typed with a user-facing message (e.g. NetworkError)
        except Exception as e:
            raise DownloadFailedError(friendly_message(e)) from e

    def download_audio_mp3(
        self, output_dir=DEFAULT_OUTPUT_DIR, filename=None, bitrate=None, tags=True
    ):
        """Download audio in MP3 format at ``bitrate`` kbps (default 192). ``tags`` adds the
        video's tags and its thumbnail as cover art."""
        return self._download_format(
            MP3_PROFILE, output_dir, filename, QualitySelection(audio_kbps=bitrate, tags=tags)
        )

    def download_audio_wav(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download audio in WAV format."""
        return self._download_format(WAV_PROFILE, output_dir, filename)

    def download_video_mp4(
        self, output_dir=DEFAULT_OUTPUT_DIR, filename=None, max_height=None, tags=True,
        h264=False,
    ):
        """Download video in MP4 format, at most ``max_height``p (e.g. 720; default: best).
        ``tags`` adds the video's tags and its thumbnail as cover art. ``h264`` prefers H.264
        video, which plays nearly anywhere (YouTube offers it up to about 1080p)."""
        selection = QualitySelection(max_height=max_height, tags=tags, h264=h264)
        return self._download_format(MP4_PROFILE, output_dir, filename, selection)

    def convert_mp3_to_wav(self, mp3_path):
        """Convert MP3 to WAV format."""
        return mp3_to_wav(mp3_path)
