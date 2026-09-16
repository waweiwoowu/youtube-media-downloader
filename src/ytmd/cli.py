"""Command-line interface.

    ytmd <url>                       extract-only: print title + available formats
    ytmd <url> --mp3 --wav --mp4     download the selected formats
    ytmd <url> --mp3 -o DIR --name N  to a directory / filename
    ytmd --update-engine             update yt-dlp (the #1 fix for YouTube 403s)

Downloads go through the same DownloadController the GUI uses.
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone

from ytmd.controller import DownloadController
from ytmd.postprocess.ffmpeg import configure_ffmpeg
from ytmd.resilience import engine_state
from ytmd.resilience.engine import update_engine


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="ytmd",
        description="Download and convert YouTube media (MP4/MP3/WAV).",
    )
    parser.add_argument("url", nargs="?", help="YouTube URL")
    parser.add_argument("--mp3", action="store_true", help="download audio as MP3")
    parser.add_argument("--wav", action="store_true", help="download audio as WAV")
    parser.add_argument("--mp4", action="store_true", help="download video as MP4")
    parser.add_argument(
        "-o", "--output-dir", default="./downloads", help="output directory (default: ./downloads)"
    )
    parser.add_argument(
        "--name", default=None, help="output filename without extension (default: video title)"
    )
    parser.add_argument("--proxy", default=None, help="proxy URL, e.g. socks5://127.0.0.1:1080")
    parser.add_argument(
        "--update-engine",
        action="store_true",
        help="update yt-dlp (fixes most 403s) and exit",
    )
    parser.add_argument(
        "--channel",
        choices=["stable", "nightly"],
        default=None,
        help="engine channel for --update-engine (default: remembered choice, else stable)",
    )
    parser.add_argument(
        "--check-engine",
        action="store_true",
        help="report the download engine version + whether an update is recommended, then exit",
    )
    return parser


def _cli_progress(d):
    status = d.get("status")
    if status == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if total:
            percent = d.get("downloaded_bytes", 0) / total * 100
            print(f"\rDownloading: {percent:5.1f}%", end="", flush=True)
    elif status == "finished":
        print("\rDownload finished; post-processing...")


def main(argv=None):
    """Run the CLI. Returns a process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.check_engine:
        status = DownloadController().check_engine(force=True, proxy=args.proxy)
        line = f"Download engine: yt-dlp {status.installed}"
        if status.age_days is not None:
            line += f" ({status.age_days} days old)"
        print(line)
        if status.latest:
            print(f"Latest available: {status.latest}")
        print(f"Channel: {status.channel}")
        print(status.reason)
        return 0

    if args.update_engine:
        state = engine_state.load_state()
        channel = args.channel or state.channel
        if args.channel and args.channel != state.channel:  # remember an explicit choice
            state.channel = args.channel
            engine_state.save_state(state)
        ok, message = update_engine(channel=channel, proxy=args.proxy)
        if ok:  # quiets the GUI's startup nudge for a few days, as a GUI-driven update does
            state.last_update_utc = datetime.now(timezone.utc).isoformat()
            engine_state.save_state(state)
        print(message)
        return 0 if ok else 1

    if not args.url:
        parser.print_help()
        return 1

    logging.basicConfig(
        level=os.environ.get("YTMD_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    configure_ffmpeg()

    controller = DownloadController(progress_hook=_cli_progress)
    print(f"Extracting info for: {args.url}")
    title = controller.fetch_info(args.url, proxy=args.proxy)
    print(f"Title: {title}")

    formats = [name for name, on in (("mp3", args.mp3), ("wav", args.wav), ("mp4", args.mp4)) if on]
    if not formats:
        print(f"Available formats: {controller.downloader.available_formats}")
        print("(no format selected — pass --mp3/--wav/--mp4 to download)")
        return 0

    results, _ = controller.run_downloads(args.output_dir, args.name, formats)
    for line in results:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
