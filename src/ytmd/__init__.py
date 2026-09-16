"""ytmd — YouTube Media Downloader.

A small desktop app (Tkinter GUI + reusable core) that downloads and converts
YouTube media to MP4 / MP3 / WAV via yt-dlp + ffmpeg + pydub.

The public API is intentionally stable across the ongoing refactor (see
``.tasks/analysis/20260603_refactor-and-restructure/``):

    from ytmd import YouTubeMediaDownloader
"""

from typing import TYPE_CHECKING

__version__ = "0.2.1"
__all__ = ["YouTubeMediaDownloader", "__version__"]

if TYPE_CHECKING:
    from ytmd.downloader import YouTubeMediaDownloader


def __getattr__(name):
    # Lazy, so importing any ytmd module doesn't load yt_dlp: the launcher updates the
    # engine while it runs, and must not hold yt-dlp's files open (native dependencies are
    # locked on Windows) while pip replaces them.
    if name == "YouTubeMediaDownloader":
        from ytmd.downloader import YouTubeMediaDownloader

        return YouTubeMediaDownloader
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
