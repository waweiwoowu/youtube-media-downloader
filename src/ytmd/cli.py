"""Command-line entry point.

Two things today:
  ``ytmd <url>``         extract-only smoke (title + available formats; downloads
                         go through the GUI). A full download CLI is Phase 4.2.
  ``ytmd --update-engine``  update yt-dlp (the #1 fix for YouTube 403s).
"""

import logging
import os
import sys

from ytmd.downloader import YouTubeMediaDownloader
from ytmd.resilience.engine import update_engine


def main(argv=None):
    """Run the CLI. Returns a process exit code."""
    argv = list(sys.argv[1:] if argv is None else argv)

    if argv and argv[0] in ("--update-engine", "-U"):
        ok, message = update_engine()
        print(message)
        return 0 if ok else 1

    if not argv:
        print("Usage: ytmd <youtube_url>")
        print("       ytmd --update-engine")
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
