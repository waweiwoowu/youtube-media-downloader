"""ytmd — YouTube Media Downloader.

A small desktop app (Tkinter GUI + reusable core) that downloads and converts
YouTube media to MP4 / MP3 / WAV via yt-dlp + ffmpeg + pydub.

The public API is intentionally stable across the ongoing refactor (see
``.tasks/analysis/20260603_refactor-and-restructure/``):

    from ytmd import YouTubeMediaDownloader
"""

from ytmd.downloader import YouTubeMediaDownloader

__version__ = "0.2.1"
__all__ = ["YouTubeMediaDownloader", "__version__"]
