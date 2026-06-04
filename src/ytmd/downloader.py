import copy
import logging
import os
import shutil
from time import sleep, time

import yt_dlp

from ytmd.core.formats import (
    AUDIO_FALLBACK_COMBINED,
    AUDIO_FORMAT_M4A_ONLY,
    MP3_PROFILE,
    MP4_PROFILE,
    PROFILES,
    VIDEO_FALLBACK_SINGLE,
    WAV_PROFILE,
    get_available_formats,
)
from ytmd.core.sanitize import sanitize_title
from ytmd.core.url import process_playlist_url
from ytmd.errors import (
    ExtractionError,
    ForbiddenError,
    FormatUnavailableError,
    friendly_message,
    is_forbidden,
)
from ytmd.postprocess.convert import mp3_to_wav
from ytmd.resilience.headers import get_headers


class YouTubeMediaDownloader:
    """Orchestrates extraction → format choice → download → post-processing.

    Public API (kept stable for the GUI/CLI through the refactor):
    ``YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)``,
    ``.safe_title``, ``.available_formats``, ``.download_audio_mp3/wav(out, name)``,
    ``.download_video_mp4(out, name)``, ``.convert_mp3_to_wav(path)``.

    Extraction is lazy: construction does no network I/O; the first access to
    ``.info`` / ``.safe_title`` / ``.available_formats`` (or the first download)
    triggers ``probe()``.
    """

    DEFAULT_OUTPUT_DIR = "./downloads"
    MIN_DOWNLOAD_INTERVAL = 30  # seconds between downloads

    def __init__(self, url, cookies_from_browser=None, progress_hook=None, proxy=None):
        # Library code must not call logging.basicConfig() — that reconfigures the
        # process-wide root logger. Logging is configured by the entry point
        # (GUI / CLI); the library only ever grabs a named logger.
        self.logger = logging.getLogger(__name__)

        self.url = process_playlist_url(url)
        self.cookies_from_browser = cookies_from_browser
        self.progress_hook = progress_hook
        self.proxy = proxy
        self.last_download_time = 0
        self.min_download_interval = self.MIN_DOWNLOAD_INTERVAL

        self.logger.debug(f"Initializing YouTubeMediaDownloader for URL: {self.url}")
        self.logger.debug(f"Using cookies from browser: {self.cookies_from_browser}")
        self.logger.debug(f"Using proxy: {self.proxy}")

        self.ydl_opts_auth = self._get_auth_options()

        # Extraction is deferred to probe() (no network I/O in __init__).
        self._info = None
        self._safe_title = None
        self._available_formats = None

    # --- lazy extraction -------------------------------------------------

    def probe(self):
        """Extract video info (network I/O). Idempotent — runs once, lazily.

        Tries the initial config; on 403 falls back to alternative browser
        cookies, then to no cookies, mirroring the original __init__ cascade.
        """
        if self._info is not None:
            return
        self._info = self._extract_with_fallbacks()
        self._safe_title = sanitize_title(self._info.get("title", "output"))
        self._available_formats = get_available_formats(self._info)
        self.logger.debug(f"Video title: {self._safe_title}")
        self.logger.debug(f"Available formats: {self._available_formats}")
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

    def _extract_with_fallbacks(self):
        try:
            self.logger.debug("Attempting to extract video info with initial configuration")
            info = self._extract_info()
            self.logger.debug("Successfully extracted video info")
            return info
        except ForbiddenError:
            self.logger.info("403 Forbidden error detected, trying alternative browsers")
            try:
                return self._extract_with_browsers()
            except Exception as alt_e:
                self.logger.error(f"Alternative browser extraction failed: {str(alt_e)}")
                # If all browsers fail, try without cookies as a last resort.
                self.logger.info("Trying without cookies as last resort")
                self.cookies_from_browser = None
                self.ydl_opts_auth = self._get_auth_options()
                return self._extract_info()

    def _extract_info(self):
        """Extract video information; raise a typed error on failure."""
        opts = {
            "noplaylist": True,
            "extract_flat": False,
            "js_runtimes": self._get_js_runtimes(),
            **self.ydl_opts_auth,
        }
        self.logger.debug(f"Extracting info with minimal options: {opts}")
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                result = ydl.extract_info(self.url, download=False)
                self.logger.debug("Video info extraction successful")
                return result
        except Exception as e:
            self.logger.error(f"Video info extraction failed: {str(e)}")
            if is_forbidden(e):
                raise ForbiddenError(str(e)) from e
            raise ExtractionError(friendly_message(e)) from e

    # --- yt-dlp options --------------------------------------------------

    def _get_js_runtimes(self):
        """Detect JavaScript runtimes for yt-dlp (required for YouTube since ~2025).
        Returns a dict passed as the js_runtimes option; use path None to use default/PATH.
        """
        runtimes = {}
        # Deno is enabled by default; add with path None so it's used if on PATH
        runtimes["deno"] = {"path": None}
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

    def _get_auth_options(self):
        """Get authentication options for yt-dlp."""
        base_opts = {
            "http_headers": get_headers(),
        }

        if self.cookies_from_browser:
            # yt-dlp's Python API expects a tuple (browser, profile, keyring,
            # container) under `cookiesfrombrowser`. The CLI-style key with a
            # bare string is silently ignored by yt-dlp.
            base_opts["cookiesfrombrowser"] = (self.cookies_from_browser, None, None, None)

        if self.proxy:
            base_opts["proxy"] = self.proxy

        return base_opts

    def _create_ydl(self, extra_opts=None):
        """Create yt-dlp instance with options."""
        base_opts = {
            "noplaylist": True,  # Ensure no playlist processing during download
            "js_runtimes": self._get_js_runtimes(),
        }
        # Use auth options (http_headers, proxy, cookies) so media download requests
        # send browser-like headers and avoid 403 from YouTube/Googlevideo
        base_opts.update(self.ydl_opts_auth)

        if self.progress_hook:
            base_opts["progress_hooks"] = [self.progress_hook]

        if extra_opts:
            base_opts.update(extra_opts)

        self.logger.debug(f"Creating yt-dlp instance with base options: {base_opts}")
        return yt_dlp.YoutubeDL(base_opts)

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

    # --- 403 resilience ladder (Phase 3 turns this into a config-driven policy) ---

    def _get_available_browsers(self):
        """Get list of available browsers on the system."""
        browsers = []

        chrome_paths = [
            os.path.expanduser("~/AppData/Local/Google/Chrome/User Data"),
            os.path.expanduser("~/AppData/Local/Google/Chrome SxS/User Data"),
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        ]
        if any(os.path.exists(path) for path in chrome_paths):
            browsers.append("chrome")

        firefox_paths = [
            os.path.expanduser("~/AppData/Roaming/Mozilla/Firefox/Profiles"),
            "C:/Program Files/Mozilla Firefox/firefox.exe",
            "C:/Program Files (x86)/Mozilla Firefox/firefox.exe",
        ]
        if any(os.path.exists(path) for path in firefox_paths):
            browsers.append("firefox")

        edge_paths = [
            os.path.expanduser("~/AppData/Local/Microsoft/Edge/User Data"),
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        ]
        if any(os.path.exists(path) for path in edge_paths):
            browsers.append("edge")

        return browsers or ["chrome"]  # Default to chrome if none found

    def _extract_with_browsers(self):
        """Try extracting info with each available browser's cookies; return the info."""
        browsers = self._get_available_browsers()
        self.logger.debug(f"Trying alternative browsers: {browsers}")
        last_error = None

        for browser in browsers:
            self.logger.debug(f"Trying browser: {browser}")
            try:
                self.cookies_from_browser = browser
                self.ydl_opts_auth = self._get_auth_options()
                info = self._extract_info()
                self.logger.info(f"Successfully extracted info using browser: {browser}")
                return info
            except Exception as e:
                self.logger.warning(f"Browser {browser} failed: {str(e)}")
                last_error = e
                continue

        self.logger.error(f"All browsers failed. Last error: {str(last_error)}")
        raise last_error or ExtractionError("No browser cookies available")

    def _retry_download_with_alternatives(self, output_dir, filename, format_type):
        """Retry download with alternative strategies for 403 errors."""
        self.logger.info(f"Retrying {format_type} download with alternative strategies")

        strategies = []
        if format_type in ("mp3", "wav"):
            strategies.append((
                "m4a_only",
                lambda: self._download_with_strategy(
                    output_dir, filename, format_type, audio_format_spec=AUDIO_FORMAT_M4A_ONLY
                ),
            ))
        strategies.extend([
            ("no_cookies", lambda: self._download_with_strategy(output_dir, filename, format_type, cookies_from_browser=None)),
            ("different_browser", lambda: self._download_with_strategy(output_dir, filename, format_type, cookies_from_browser="firefox")),
            ("no_proxy", lambda: self._download_with_strategy(output_dir, filename, format_type, proxy=None)),
        ])
        if format_type in ("mp3", "wav"):
            strategies.append((
                "combined_format",
                lambda: self._download_with_strategy(
                    output_dir, filename, format_type, audio_format_spec=AUDIO_FALLBACK_COMBINED
                ),
            ))
        elif format_type == "mp4":
            strategies.append((
                "lower_resolution",
                lambda: self._download_with_strategy(
                    output_dir, filename, format_type, video_format_spec=VIDEO_FALLBACK_SINGLE
                ),
            ))

        last_error = None
        for strategy_name, strategy_func in strategies:
            self.logger.debug(f"Trying strategy: {strategy_name}")
            try:
                result = strategy_func()
                self.logger.info(f"Successfully downloaded using strategy: {strategy_name}")
                return result
            except Exception as e:
                self.logger.warning(f"Strategy {strategy_name} failed: {str(e)}")
                last_error = e
                continue

        if last_error:
            self.logger.error(f"All alternative strategies failed. Last error: {str(last_error)}")
            raise last_error

    def _download_with_strategy(
        self,
        output_dir,
        filename,
        format_type,
        cookies_from_browser=None,
        proxy=None,
        audio_format_spec=None,
        video_format_spec=None,
    ):
        """Download with specific strategy parameters (temporary auth overrides)."""
        original_cookies = self.cookies_from_browser
        original_proxy = self.proxy

        try:
            if cookies_from_browser is not None:
                self.cookies_from_browser = cookies_from_browser
            if proxy is not None:
                self.proxy = proxy

            self.ydl_opts_auth = self._get_auth_options()

            profile = PROFILES.get(format_type)
            if profile is None:
                raise Exception(f"Unknown format type: {format_type}")
            format_spec = video_format_spec if format_type == "mp4" else audio_format_spec
            return self._download(profile, output_dir, filename, format_spec=format_spec)
        finally:
            # Restore original values
            self.cookies_from_browser = original_cookies
            self.proxy = original_proxy
            self.ydl_opts_auth = self._get_auth_options()

    # --- download core ---------------------------------------------------

    def _download(self, profile, output_dir, filename, format_spec=None):
        """Single low-level download path for every format (collapses the three
        former ``_download_*_internal`` methods). Raises ForbiddenError on 403."""
        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")
        format_str = format_spec or profile.selector
        self.logger.debug("%s download using format spec: %s", profile.key, format_str)

        ydl_opts = {
            "format": format_str,
            "outtmpl": output_path,
            # Fresh copies per call (yt-dlp may mutate postprocessor dicts).
            "postprocessors": copy.deepcopy(profile.postprocessors),
        }
        if profile.merge_output_format:
            ydl_opts["merge_output_format"] = profile.merge_output_format
        if profile.postprocessor_args is not None:
            ydl_opts["postprocessor_args"] = list(profile.postprocessor_args)

        try:
            with self._create_ydl(ydl_opts) as ydl:
                ydl.download([self.url])
        except Exception as e:
            if is_forbidden(e):
                raise ForbiddenError(str(e)) from e
            raise
        return os.path.join(output_dir, f"{filename}.{profile.ext}")

    def _download_format(self, profile, output_dir, filename):
        """Public-facing download wrapper: availability check, rate limit, output
        dir check, then download with a 403 → alternative-strategies fallback."""
        if not self.available_formats.get(profile.key, False):
            raise FormatUnavailableError(
                f"{profile.key.upper()} format is not available for this video"
            )

        self._wait_for_rate_limit()
        if not self._ensure_output_dir(output_dir):
            raise Exception(f"Cannot write to output directory: {output_dir}")

        filename = filename or self.safe_title
        try:
            return self._download(profile, output_dir, filename)
        except ForbiddenError:
            self.logger.info("403 error detected, trying alternative download strategies")
            return self._retry_download_with_alternatives(output_dir, filename, profile.key)
        except Exception as e:
            raise Exception(friendly_message(e))

    def download_audio_mp3(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download audio in MP3 format."""
        return self._download_format(MP3_PROFILE, output_dir, filename)

    def download_audio_wav(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download audio in WAV format."""
        return self._download_format(WAV_PROFILE, output_dir, filename)

    def download_video_mp4(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download video in MP4 format."""
        return self._download_format(MP4_PROFILE, output_dir, filename)

    def convert_mp3_to_wav(self, mp3_path):
        """Convert MP3 to WAV format."""
        return mp3_to_wav(mp3_path)
