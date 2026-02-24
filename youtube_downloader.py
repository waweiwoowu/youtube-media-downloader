import subprocess
import os
import re
import shutil
import yt_dlp
from pydub import AudioSegment
from time import time, sleep
from urllib.parse import urlparse, parse_qs
import random
import logging

class YouTubeMediaDownloader:
    DEFAULT_OUTPUT_DIR = "./downloads"
    MIN_DOWNLOAD_INTERVAL = 30  # seconds between downloads

    # User agents to rotate through - updated with more recent and diverse agents
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1.1 Safari/605.1.15',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.14; rv:132.0) Gecko/20100101 Firefox/132.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/96.0.0.0',
        'Mozilla/5.0 (iPad; CPU OS 17_1_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1.1 Mobile/15E148 Safari/604.1',
    ]

    def __init__(self, url, cookies_from_browser=None, progress_hook=None, use_incognito=False, proxy=None):
        # Setup debug logging
        logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)

        self.url = self._process_playlist_url(url)  # Process playlist URLs
        self.cookies_from_browser = cookies_from_browser
        self.progress_hook = progress_hook
        self.use_incognito = use_incognito
        self.proxy = proxy
        self.last_download_time = 0
        self.min_download_interval = self.MIN_DOWNLOAD_INTERVAL

        self.logger.debug(f"Initializing YouTubeMediaDownloader for URL: {self.url}")
        self.logger.debug(f"Using cookies from browser: {self.cookies_from_browser}")
        self.logger.debug(f"Using proxy: {self.proxy}")
        self.logger.debug(f"Incognito mode: {self.use_incognito}")

        # Initialize downloader with fallback browser support
        self.ydl_opts_auth = self._get_auth_options()

        try:
            self.logger.debug("Attempting to extract video info with initial configuration")
            self.info = self._extract_info()
            self.logger.debug("Successfully extracted video info")
        except Exception as e:
            self.logger.error(f"Initial video info extraction failed: {str(e)}")
            # If extraction fails, try alternative browsers
            if "403" in str(e) or "Forbidden" in str(e):
                self.logger.info("403 Forbidden error detected, trying alternative browsers")
                try:
                    self._try_alternative_browsers()
                    self.logger.debug("Successfully extracted info with alternative browser")
                except Exception as alt_e:
                    self.logger.error(f"Alternative browser extraction failed: {str(alt_e)}")
                    # If all browsers fail, try without cookies
                    self.logger.info("Trying without cookies as last resort")
                    self.cookies_from_browser = None
                    self.ydl_opts_auth = self._get_auth_options()
                    self.info = self._extract_info()
                    self.logger.debug("Successfully extracted info without cookies")
            else:
                self.logger.error(f"Non-403 error during extraction: {str(e)}")
                raise

        self.safe_title = self._sanitize_title(self.info.get("title", "output"))
        self.available_formats = self._get_available_formats()
        self.logger.debug(f"Video title: {self.safe_title}")
        self.logger.debug(f"Available formats: {self.available_formats}")
        self._log_available_audio_formats()

    def _process_playlist_url(self, url):
        """Extract individual video URL from playlist URLs."""
        try:
            parsed_url = urlparse(url)
            if 'youtube.com' in parsed_url.netloc and 'watch' in parsed_url.path:
                query_params = parse_qs(parsed_url.query)
                if 'v' in query_params and 'list' in query_params:
                    # This is a playlist URL, extract just the video ID
                    video_id = query_params['v'][0]
                    return f"https://www.youtube.com/watch?v={video_id}"
            return url
        except Exception:
            return url  # Return original URL if parsing fails

    def _handle_download_error(self, error):
        """Handle common download errors with user-friendly messages."""
        error_messages = {
            "Video unavailable": "This video is not available in your region or is private.",
            "Sign in to confirm": "YouTube is requesting verification. Please try again in a few minutes.",
            "Rate limit exceeded": "Too many requests. Please wait before trying again.",
            "Private video": "This video is private and cannot be downloaded.",
            "Video unavailable": "This video is not available for download.",
            "Copyright": "This video is not available due to copyright restrictions."
        }
        for key, message in error_messages.items():
            if key.lower() in str(error).lower():
                return message
        return str(error)

    def _sanitize_title(self, title):
        """Improved title sanitization that preserves Unicode characters."""
        # Only replace invalid filesystem characters
        title = re.sub(r'[\\/*?:"<>|]', '_', title)
        # Limit length
        return title[:100]

    def _extract_info(self):
        """Extract video information with error handling."""
        try:
            # Use minimal options; js_runtimes and http_headers for YouTube
            opts = {
                'noplaylist': True,
                'extract_flat': False,
                'js_runtimes': self._get_js_runtimes(),
                **self.ydl_opts_auth,
            }
            self.logger.debug(f"Extracting info with minimal options: {opts}")
            with yt_dlp.YoutubeDL(opts) as ydl:
                result = ydl.extract_info(self.url, download=False)
                self.logger.debug("Video info extraction successful")
                return result
        except Exception as e:
            self.logger.error(f"Video info extraction failed: {str(e)}")
            raise Exception(self._handle_download_error(e))

    def _get_headers(self):
        """Get headers to help bypass YouTube restrictions."""
        return {
            'User-Agent': random.choice(self.USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'sec-ch-ua': '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
        }

    def _get_js_runtimes(self):
        """Detect JavaScript runtimes for yt-dlp (required for YouTube since ~2025).
        Returns a dict passed as the js_runtimes option; use path None to use default/PATH.
        """
        runtimes = {}
        # Deno is enabled by default; add with path None so it's used if on PATH
        runtimes['deno'] = {'path': None}
        # Node: prefer shutil.which, then common Windows path (normalize to forward slashes)
        node_path = shutil.which('node')
        if not node_path and os.name == 'nt':
            candidates = [
                os.path.join(os.environ.get('NODE_HOME', ''), 'node.exe'),
                r'C:\Program Files\nodejs\node.exe',
                r'C:\Program Files (x86)\nodejs\node.exe',
            ]
            for p in candidates:
                if p and os.path.isfile(p):
                    node_path = p
                    break
        if node_path:
            runtimes['node'] = {'path': os.path.normpath(node_path).replace('\\', '/')}
        # Bun optional
        bun_path = shutil.which('bun')
        if bun_path:
            runtimes['bun'] = {'path': os.path.normpath(bun_path).replace('\\', '/')}
        return runtimes

    def _get_auth_options(self):
        """Get authentication options for yt-dlp."""
        base_opts = {
            'http_headers': self._get_headers(),
        }

        if self.cookies_from_browser:
            base_opts['cookies-from-browser'] = self.cookies_from_browser

        if self.proxy:
            base_opts['proxy'] = self.proxy

        return base_opts

    def _create_ydl(self, extra_opts=None):
        """Create yt-dlp instance with options."""
        base_opts = {
            'noplaylist': True,  # Ensure no playlist processing during download
            'js_runtimes': self._get_js_runtimes(),
        }
        # Use auth options (http_headers, proxy, cookies) so media download requests
        # send browser-like headers and avoid 403 from YouTube/Googlevideo
        base_opts.update(self.ydl_opts_auth)

        if self.progress_hook:
            base_opts['progress_hooks'] = [self.progress_hook]

        if extra_opts:
            base_opts.update(extra_opts)

        self.logger.debug(f"Creating yt-dlp instance with base options: {base_opts}")
        return yt_dlp.YoutubeDL(base_opts)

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
            test_file = os.path.join(output_dir, '.write_test')
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            return True
        except Exception:
            return False

    def _get_available_formats(self):
        """Get available formats for the video."""
        try:
            formats = self.info.get('formats', [])
            available = {
                'mp4': any(f.get('vcodec') != 'none' and f.get('acodec') != 'none' for f in formats),
                'mp3': any(f.get('acodec') != 'none' for f in formats),
                'wav': any(f.get('acodec') != 'none' for f in formats)
            }
            return available
        except Exception:
            return {'mp4': True, 'mp3': True, 'wav': True}  # Default to all available

    def _log_available_audio_formats(self):
        """Log available audio formats for debugging 403 / format selection."""
        try:
            formats = self.info.get('formats', [])
            audio_formats = [
                f for f in formats
                if f.get('vcodec') == 'none' and f.get('acodec') != 'none'
            ]
            if not audio_formats:
                self.logger.debug("No audio-only formats in extracted info")
                return
            self.logger.info(
                "Available audio formats (id, ext, acodec, protocol): %s",
                [
                    (f.get('format_id'), f.get('ext'), f.get('acodec'), f.get('protocol'))
                    for f in audio_formats
                ]
            )
            for f in audio_formats:
                has_url = 'url' in f and bool(f.get('url'))
                self.logger.debug(
                    "  format_id=%s ext=%s acodec=%s protocol=%s has_url=%s",
                    f.get('format_id'), f.get('ext'), f.get('acodec'),
                    f.get('protocol'), has_url
                )
        except Exception as e:
            self.logger.debug("Could not log audio formats: %s", e)

    def _get_available_browsers(self):
        """Get list of available browsers on the system."""
        browsers = []

        # Check for Chrome on Windows
        chrome_paths = [
            os.path.expanduser("~/AppData/Local/Google/Chrome/User Data"),
            os.path.expanduser("~/AppData/Local/Google/Chrome SxS/User Data"),
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"
        ]
        if any(os.path.exists(path) for path in chrome_paths):
            browsers.append("chrome")

        # Check for Firefox on Windows
        firefox_paths = [
            os.path.expanduser("~/AppData/Roaming/Mozilla/Firefox/Profiles"),
            "C:/Program Files/Mozilla Firefox/firefox.exe",
            "C:/Program Files (x86)/Mozilla Firefox/firefox.exe"
        ]
        if any(os.path.exists(path) for path in firefox_paths):
            browsers.append("firefox")

        # Check for Edge on Windows
        edge_paths = [
            os.path.expanduser("~/AppData/Local/Microsoft/Edge/User Data"),
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
        ]
        if any(os.path.exists(path) for path in edge_paths):
            browsers.append("edge")

        return browsers or ["chrome"]  # Default to chrome if none found

    def _try_alternative_browsers(self):
        """Try extracting info with different browsers if the primary one fails."""
        browsers = self._get_available_browsers()
        self.logger.debug(f"Trying alternative browsers: {browsers}")
        last_error = None

        for browser in browsers:
            self.logger.debug(f"Trying browser: {browser}")
            try:
                self.cookies_from_browser = browser
                self.ydl_opts_auth = self._get_auth_options()
                self.logger.debug(f"Attempting extraction with browser {browser}")
                self.info = self._extract_info()
                self.logger.info(f"Successfully extracted info using browser: {browser}")
                return True  # Success
            except Exception as e:
                self.logger.warning(f"Browser {browser} failed: {str(e)}")
                last_error = e
                continue

        # If all browsers fail, raise the last error
        if last_error:
            self.logger.error(f"All browsers failed. Last error: {str(last_error)}")
            raise last_error

    # Prefer m4a over opus (251) for audio; format 251 often returns 403 on media request
    AUDIO_FORMAT_PREFER_M4A = "bestaudio[ext=m4a]/bestaudio/best"
    AUDIO_FORMAT_M4A_ONLY = "bestaudio[ext=m4a]"
    # Single combined stream (e.g. format 18) often works when DASH audio (140/251) returns 403
    AUDIO_FALLBACK_COMBINED = "best[height<=720]/best"
    # Single stream or lower res for video when bestvideo+bestaudio (401+251) returns 403
    VIDEO_FALLBACK_SINGLE = "best[height<=720]/best"

    def _retry_download_with_alternatives(self, output_dir, filename, format_type):
        """Retry download with alternative strategies for 403 errors."""
        self.logger.info(f"Retrying {format_type} download with alternative strategies")

        strategies = []
        if format_type in ("mp3", "wav"):
            strategies.append((
                "m4a_only",
                lambda: self._download_with_strategy(
                    output_dir, filename, format_type, audio_format_spec=self.AUDIO_FORMAT_M4A_ONLY
                ),
            ))
        strategies.extend([
            ("no_cookies", lambda: self._download_with_strategy(output_dir, filename, format_type, cookies_from_browser=None)),
            ("different_browser", lambda: self._download_with_strategy(output_dir, filename, format_type, cookies_from_browser="firefox")),
            ("incognito_mode", lambda: self._download_with_strategy(output_dir, filename, format_type, use_incognito=True)),
            ("no_proxy", lambda: self._download_with_strategy(output_dir, filename, format_type, proxy=None)),
        ])
        if format_type in ("mp3", "wav"):
            strategies.append((
                "combined_format",
                lambda: self._download_with_strategy(
                    output_dir, filename, format_type, audio_format_spec=self.AUDIO_FALLBACK_COMBINED
                ),
            ))
        elif format_type == "mp4":
            strategies.append((
                "lower_resolution",
                lambda: self._download_with_strategy(
                    output_dir, filename, format_type, video_format_spec=self.VIDEO_FALLBACK_SINGLE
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

        # If all strategies fail, raise the last error
        if last_error:
            self.logger.error(f"All alternative strategies failed. Last error: {str(last_error)}")
            raise last_error

    def _download_with_strategy(self, output_dir, filename, format_type, cookies_from_browser=None, use_incognito=None, proxy=None, audio_format_spec=None, video_format_spec=None):
        """Download with specific strategy parameters."""
        # Temporarily modify instance variables
        original_cookies = self.cookies_from_browser
        original_incognito = self.use_incognito
        original_proxy = self.proxy

        try:
            if cookies_from_browser is not None:
                self.cookies_from_browser = cookies_from_browser
            if use_incognito is not None:
                self.use_incognito = use_incognito
            if proxy is not None:
                self.proxy = proxy

            self.ydl_opts_auth = self._get_auth_options()

            if format_type == "mp3":
                return self._download_audio_mp3_internal(output_dir, filename, format_spec=audio_format_spec)
            elif format_type == "wav":
                return self._download_audio_wav_internal(output_dir, filename, format_spec=audio_format_spec)
            elif format_type == "mp4":
                return self._download_video_mp4_internal(output_dir, filename, format_spec=video_format_spec)
            else:
                raise Exception(f"Unknown format type: {format_type}")
        finally:
            # Restore original values
            self.cookies_from_browser = original_cookies
            self.use_incognito = original_incognito
            self.proxy = original_proxy
            self.ydl_opts_auth = self._get_auth_options()

    def _download_audio_mp3_internal(self, output_dir, filename, format_spec=None):
        """Internal MP3 download without the wrapper logic. Prefer m4a to avoid 403 on opus (251)."""
        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")
        format_str = format_spec or self.AUDIO_FORMAT_PREFER_M4A
        self.logger.debug("MP3 download using format spec: %s", format_str)

        ydl_opts = {
            'format': format_str,
            'outtmpl': output_path,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        }

        with self._create_ydl(ydl_opts) as ydl:
            ydl.download([self.url])
        return os.path.join(output_dir, f"{filename}.mp3")

    def _download_audio_wav_internal(self, output_dir, filename, format_spec=None):
        """Internal WAV download without the wrapper logic. Prefer m4a to avoid 403 on opus (251)."""
        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")
        format_str = format_spec or self.AUDIO_FORMAT_PREFER_M4A
        self.logger.debug("WAV download using format spec: %s", format_str)

        ydl_opts = {
            'format': format_str,
            'outtmpl': output_path,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }]
        }

        with self._create_ydl(ydl_opts) as ydl:
            ydl.download([self.url])
        return os.path.join(output_dir, f"{filename}.wav")

    def _download_video_mp4_internal(self, output_dir, filename, format_spec=None):
        """Internal MP4 download. Use format_spec for fallback (e.g. single stream) when bestvideo+bestaudio 403s."""
        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")
        format_str = format_spec or "bestvideo+bestaudio/best"
        self.logger.debug("MP4 download using format spec: %s", format_str)

        ydl_opts = {
            'format': format_str,
            'outtmpl': output_path,
            'merge_output_format': 'mp4',
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4'
            }],
            'postprocessor_args': [
                '-c:v', 'copy',
                '-c:a', 'aac',
                '-b:a', '192k'
            ]
        }

        with self._create_ydl(ydl_opts) as ydl:
            ydl.download([self.url])
        return os.path.join(output_dir, f"{filename}.mp4")

    def download_audio_mp3(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download audio in MP3 format."""
        self.logger.debug("Starting MP3 download process")
        if not self.available_formats.get('mp3', False):
            self.logger.error("MP3 format not available for this video")
            raise Exception("MP3 format is not available for this video")

        self._wait_for_rate_limit()
        if not self._ensure_output_dir(output_dir):
            self.logger.error(f"Cannot write to output directory: {output_dir}")
            raise Exception(f"Cannot write to output directory: {output_dir}")

        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")
        self.logger.debug(f"Output path template: {output_path}")

        ydl_opts = {
            'format': self.AUDIO_FORMAT_PREFER_M4A,
            'outtmpl': output_path,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        }
        self.logger.debug("MP3 download options: format=%s, outtmpl=...", self.AUDIO_FORMAT_PREFER_M4A)

        try:
            self.logger.debug("Creating yt-dlp instance for MP3 download")
            with self._create_ydl(ydl_opts) as ydl:
                self.logger.debug("Starting yt-dlp download")
                ydl.download([self.url])
                self.logger.debug("yt-dlp download completed successfully")
            final_path = os.path.join(output_dir, f"{filename}.mp3")
            self.logger.debug(f"MP3 download completed: {final_path}")
            return final_path
        except Exception as e:
            self.logger.error(f"MP3 download failed: {str(e)}")

            # Try alternative strategies for 403 errors
            if "403" in str(e) or "Forbidden" in str(e):
                self.logger.info("403 error detected, trying alternative download strategies")
                return self._retry_download_with_alternatives(output_dir, filename, "mp3")

            raise Exception(self._handle_download_error(e))

    def download_audio_wav(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download audio in WAV format."""
        if not self.available_formats.get('wav', False):
            raise Exception("WAV format is not available for this video")

        self._wait_for_rate_limit()
        if not self._ensure_output_dir(output_dir):
            raise Exception(f"Cannot write to output directory: {output_dir}")

        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")

        ydl_opts = {
            'format': self.AUDIO_FORMAT_PREFER_M4A,
            'outtmpl': output_path,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
                'preferredquality': '192',
            }]
        }

        try:
            with self._create_ydl(ydl_opts) as ydl:
                ydl.download([self.url])
            return os.path.join(output_dir, f"{filename}.wav")
        except Exception as e:
            # Try alternative strategies for 403 errors
            if "403" in str(e) or "Forbidden" in str(e):
                self.logger.info("403 error detected, trying alternative download strategies")
                return self._retry_download_with_alternatives(output_dir, filename, "wav")

            raise Exception(self._handle_download_error(e))

    def download_video_mp4(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download video in MP4 format."""
        if not self.available_formats.get('mp4', False):
            raise Exception("MP4 format is not available for this video")

        self._wait_for_rate_limit()
        if not self._ensure_output_dir(output_dir):
            raise Exception(f"Cannot write to output directory: {output_dir}")

        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")

        ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': output_path,
            'merge_output_format': 'mp4',
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4'
            }],
            'postprocessor_args': [
                '-c:v', 'copy',
                '-c:a', 'aac',
                '-b:a', '192k'
            ]
        }

        try:
            with self._create_ydl(ydl_opts) as ydl:
                ydl.download([self.url])
            return os.path.join(output_dir, f"{filename}.mp4")
        except Exception as e:
            # Try alternative strategies for 403 errors
            if "403" in str(e) or "Forbidden" in str(e):
                self.logger.info("403 error detected, trying alternative download strategies")
                return self._retry_download_with_alternatives(output_dir, filename, "mp4")

            raise Exception(self._handle_download_error(e))

    def convert_mp3_to_wav(self, mp3_path):
        """Convert MP3 to WAV format."""
        try:
            audio = AudioSegment.from_mp3(mp3_path)
            wav_path = mp3_path.replace(".mp3", ".wav")
            audio.export(wav_path, format="wav")
            return wav_path
        except Exception as e:
            raise Exception(f"Failed to convert MP3 to WAV: {str(e)}")


if __name__ == "__main__":
    """Test extraction only: python youtube_downloader.py <youtube_url>"""
    import sys
    if len(sys.argv) < 2:
        print("Usage: python youtube_downloader.py <youtube_url>")
        sys.exit(1)
    url = sys.argv[1].strip()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    print(f"Extracting info for: {url}")
    d = YouTubeMediaDownloader(url)
    print(f"Title: {d.safe_title}")
    print(f"Available formats: {d.available_formats}")
