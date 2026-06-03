"""Command-line entry point.

For now this is the extract-only smoke test that previously lived in
``youtube_downloader.py``'s ``__main__`` block — it fetches and prints a video's
title and available formats without downloading. A full download CLI (mp3 / wav
/ mp4 with output options) is Phase 4.2 of the refactor plan; downloads today go
through the GUI (``ytmd-gui``).
"""

import logging
import os
import sys

from ytmd.downloader import YouTubeMediaDownloader


def main(argv=None):
    """Run the extract-only CLI. Returns a process exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("Usage: ytmd <youtube_url>")
        print("  (extract-only: prints title + available formats; downloads via ytmd-gui)")
        return 1

    logging.basicConfig(
        level=os.environ.get("YTMD_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    url = argv[0].strip()
    print(f"Extracting info for: {url}")
    downloader = YouTubeMediaDownloader(url)
    print(f"Title: {downloader.safe_title}")
    print(f"Available formats: {downloader.available_formats}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
