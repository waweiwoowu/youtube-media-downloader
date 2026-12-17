"""Output-format policy: availability detection + per-format download profiles."""

from __future__ import annotations

import os
from dataclasses import dataclass

# Format selectors. Audio takes yt-dlp's best-ranked audio-only stream (YouTube's
# quality tier, then codec: Opus 251 over AAC 140 today); an ext=m4a filter here would
# fall to 139 (HE-AAC ~49 kbps) when 140 is missing. m4a (140) is the first fallback
# if that stream 403s, then a single combined progressive stream (e.g. 18), which often
# works when DASH audio 403s. NOTE: at download time the live selectors come from
# resilience/clients.yaml (config.primary_selector / fallbacks), which is
# authoritative; these constants are now only defaults on the FormatProfile table.
AUDIO_FORMAT_DEFAULT = "bestaudio/best"
AUDIO_FORMAT_M4A_ONLY = "bestaudio[ext=m4a]"
AUDIO_FALLBACK_COMBINED = "best[height<=720]/best"
VIDEO_FORMAT_DEFAULT = "bestvideo+bestaudio/best"
VIDEO_FALLBACK_SINGLE = "best[height<=720]/best"

MP3_DEFAULT_KBPS = 192  # MP3 encode bitrate when the user doesn't choose one
MP4_AUDIO_KBPS = 192    # an MP4's audio track is re-encoded to AAC at this bitrate

# Tags and cover art: the post-processors yt-dlp's own ``--embed-metadata --embed-thumbnail
# --convert-thumbnails jpg`` add, in the same order. core/quality.py appends them after a
# taggable profile's own steps when the user's choice has tags on (the default), and sets
# ``writethumbnail``. ffmpeg writes an MP3's tags and cover; mutagen (installed with
# yt-dlp[default]) writes an MP4's cover. Neither needs ffprobe.
TAG_POSTPROCESSORS = [
    {"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"},
    {"key": "FFmpegMetadata", "add_chapters": True, "add_metadata": True,
     "add_infojson": "if_exists"},
    {"key": "EmbedThumbnail", "already_have_thumbnail": False},
]


@dataclass
class FormatProfile:
    """A downloadable output format: its yt-dlp selector + post-processing.

    Replaces the three near-duplicate ``_download_*_internal`` methods — the only
    things that actually differed between them were these fields.
    """

    key: str                              # availability key: 'mp3' | 'wav' | 'mp4'
    selector: str                         # default yt-dlp 'format' string
    postprocessors: list                  # yt-dlp postprocessors list
    ext: str                              # final file extension
    merge_output_format: str | None = None
    # yt-dlp's postprocessor_args, keyed by "<post-processor>+ffmpeg" so each step gets only
    # its own arguments (a plain list would reach every ffmpeg step, the tag steps included).
    postprocessor_args: dict | None = None
    # Which user quality choice applies (core/quality.py): "video" (resolution cap),
    # "audio" (encode bitrate), or None (lossless — nothing to choose).
    quality_knob: str | None = None
    # Whether tags and cover art can be added (TAG_POSTPROCESSORS); WAV's tag support is poor.
    taggable: bool = False


MP3_PROFILE = FormatProfile(
    key="mp3",
    selector=AUDIO_FORMAT_DEFAULT,
    postprocessors=[
        {
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": str(MP3_DEFAULT_KBPS),
        }
    ],
    ext="mp3",
    quality_knob="audio",
    taggable=True,
)

WAV_PROFILE = FormatProfile(
    key="wav",
    selector=AUDIO_FORMAT_DEFAULT,
    postprocessors=[
        {"key": "FFmpegExtractAudio", "preferredcodec": "wav", "preferredquality": "192"}
    ],
    ext="wav",
)

MP4_PROFILE = FormatProfile(
    key="mp4",
    selector=VIDEO_FORMAT_DEFAULT,
    postprocessors=[{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
    ext="mp4",
    merge_output_format="mp4",
    # Copy the video, re-encode the audio to AAC: when the merge joins the two streams, or,
    # for a single non-MP4 stream, when it is converted. Not in the tag steps that follow.
    postprocessor_args={
        key: ["-c:v", "copy", "-c:a", "aac", "-b:a", f"{MP4_AUDIO_KBPS}k"]
        for key in ("merger+ffmpeg", "videoconvertor+ffmpeg")
    },
    quality_knob="video",
    taggable=True,
)

PROFILES = {p.key: p for p in (MP3_PROFILE, WAV_PROFILE, MP4_PROFILE)}


def output_path(output_dir, name, fmt):
    """Where a download of ``fmt`` (``mp3`` | ``wav`` | ``mp4``) named ``name`` is saved."""
    return os.path.join(output_dir, f"{name}.{PROFILES[fmt].ext}")


def get_available_formats(info):
    """Determine which output formats are possible from an extracted info dict.

    MP4 is available whenever the video has **any** video stream — modern YouTube
    serves video and audio as *separate* DASH streams (no combined/progressive
    stream), and the MP4 profile merges ``bestvideo+bestaudio``. Requiring a single
    combined stream (the old check) wrongly reported MP4 unavailable for most current
    videos, blocking the download. MP3/WAV need any audio stream.

    Defaults to all-available if ``info`` is malformed (preserves prior behavior).
    """
    try:
        formats = info.get("formats", [])
        has_video = any(f.get("vcodec") not in (None, "none") for f in formats)
        has_audio = any(f.get("acodec") not in (None, "none") for f in formats)
        return {"mp4": has_video, "mp3": has_audio, "wav": has_audio}
    except Exception:
        return {"mp4": True, "mp3": True, "wav": True}  # Default to all available
