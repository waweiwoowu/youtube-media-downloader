"""Command-line interface.

    ytmd <url>                       extract-only: title, formats, qualities + estimated sizes
    ytmd <url> --mp3 --wav --mp4     download the selected formats
    ytmd <url> --mp3 -o DIR --name N  to a directory / filename
    ytmd <url> --mp4 --video-quality 720 --mp3 --audio-quality 320   choose the quality
    ytmd <url> --mp3 --no-tags       without tags and cover art
    ytmd <url> --mp4 --h264          a compatible MP4: H.264 video, which plays nearly anywhere
    ytmd --update-engine             update yt-dlp (the #1 fix for YouTube 403s)

Downloads go through the same DownloadController the GUI uses.
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone

from ytmd.controller import DownloadController
from ytmd.core.quality import MP3_BITRATES, QualitySelection, format_duration, human_size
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
    parser.add_argument(
        "--video-quality",
        type=int,
        metavar="HEIGHT",
        default=None,
        help="cap the MP4 resolution, e.g. 1080 or 720 (default: best available)",
    )
    parser.add_argument(
        "--audio-quality",
        type=int,
        metavar="KBPS",
        choices=MP3_BITRATES,
        default=None,
        help=f"MP3 bitrate in kbps: {', '.join(map(str, MP3_BITRATES))} (default: 192)",
    )
    parser.add_argument(
        "--h264",
        action="store_true",
        help="compatible MP4: prefer H.264 video (up to about 1080p), which plays on older "
        "phones, TVs and editors (default: the best stream, often AV1)",
    )
    parser.add_argument(
        "--no-tags",
        action="store_true",
        help="don't add tags and the thumbnail as cover art to MP3 and MP4 (added by default)",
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
            needs = ""
            if status.python_too_old and status.requires_python:
                needs = f" (needs Python {status.requires_python})"
            print(f"Latest available: {status.latest}{needs}")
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
    options = controller.quality_options
    if not formats:
        print(f"Available formats: {controller.downloader.available_formats}")
        if options is not None:
            _print_quality_options(options)
        print("(no format selected — pass --mp3/--wav/--mp4 to download)")
        return 0

    quality = QualitySelection(
        max_height=args.video_quality, audio_kbps=args.audio_quality, tags=not args.no_tags,
        h264=args.h264,
    )
    if options is not None:
        print(f"Estimated size: ~{human_size(options.total(formats, quality))}")
    for path in controller.existing_outputs(args.output_dir, args.name, formats):
        print(f"Replacing the existing file: {path}")
    results, _ = controller.run_downloads(args.output_dir, args.name, formats, quality)
    for line in results:
        print(line)
    return 0


def _print_quality_options(options):
    """The extract-only quality table: what --video-quality / --audio-quality can pick."""
    if options.duration:
        print(f"Duration: {format_duration(options.duration)}")
    if options.video:
        print("Video quality (MP4; --video-quality HEIGHT):")
        _print_videos(options.video)
        if options.videos(h264=True) != options.video:
            print("Compatible (H.264; --h264):")
            _print_videos(options.videos(h264=True))
    if options.audio:
        print(f"Audio quality (MP3; --audio-quality KBPS), from {options.source_audio}:")
        for a in options.audio:
            print(f"  {a.label:<12} ~{human_size(a.size)}")
        print(f"WAV (lossless):  ~{human_size(options.wav_size)}")


def _print_videos(videos):
    for v in videos:
        size = f"~{human_size(v.size)}"
        print(f"  {v.label:<12} {size:<11} {v.codec or ''}".rstrip())


if __name__ == "__main__":
    sys.exit(main())
