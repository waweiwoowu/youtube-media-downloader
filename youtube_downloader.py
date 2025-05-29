import subprocess
import os
import re
import yt_dlp
from pydub import AudioSegment
from time import time, sleep
from urllib.parse import urlparse, parse_qs

class YouTubeMediaDownloader:
    DEFAULT_OUTPUT_DIR = "./downloads"
    MIN_DOWNLOAD_INTERVAL = 30  # seconds between downloads

    def __init__(self, url, cookies_from_browser=None, progress_hook=None, use_incognito=False):
        self.url = self._process_playlist_url(url)  # Process playlist URLs
        self.cookies_from_browser = cookies_from_browser
        self.progress_hook = progress_hook
        self.use_incognito = use_incognito
        self.last_download_time = 0
        self.min_download_interval = self.MIN_DOWNLOAD_INTERVAL

        # Initialize downloader
        self.ydl_opts_auth = self._get_auth_options()
        self.info = self._extract_info()
        self.safe_title = self._sanitize_title(self.info.get("title", "output"))
        self.available_formats = self._get_available_formats()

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
            opts = {
                'quiet': True,
                'noplaylist': True,  # Force single video extraction
                'extract_flat': False,
                'forcejson': True,
                'simulate': True,
                **self.ydl_opts_auth,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                return ydl.extract_info(self.url, download=False)
        except Exception as e:
            raise Exception(self._handle_download_error(e))

    def _get_auth_options(self):
        """Get authentication options for yt-dlp."""
        if self.cookies_from_browser:
            return {'cookies-from-browser': self.cookies_from_browser}
        return {}

    def _create_ydl(self, extra_opts=None):
        """Create yt-dlp instance with options."""
        base_opts = {
            'quiet': True,
            'noplaylist': True,  # Ensure no playlist processing during download
            **self.ydl_opts_auth,
        }

        if self.progress_hook:
            base_opts['progress_hooks'] = [self.progress_hook]

        if extra_opts:
            base_opts.update(extra_opts)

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

    def _get_available_browsers(self):
        """Get list of available browsers on the system."""
        browsers = []
        if os.path.exists(os.path.expanduser("~/.config/google-chrome")):
            browsers.append("chrome")
        if os.path.exists(os.path.expanduser("~/.mozilla")):
            browsers.append("firefox")
        return browsers or ["chrome"]  # Default to chrome if none found

    def download_audio_mp3(self, output_dir=DEFAULT_OUTPUT_DIR, filename=None):
        """Download audio in MP3 format."""
        if not self.available_formats.get('mp3', False):
            raise Exception("MP3 format is not available for this video")

        self._wait_for_rate_limit()
        if not self._ensure_output_dir(output_dir):
            raise Exception(f"Cannot write to output directory: {output_dir}")

        filename = filename or self.safe_title
        output_path = os.path.join(output_dir, f"{filename}.%(ext)s")

        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': output_path,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        }

        try:
            with self._create_ydl(ydl_opts) as ydl:
                ydl.download([self.url])
            return os.path.join(output_dir, f"{filename}.mp3")
        except Exception as e:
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
            'format': 'bestaudio/best',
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
