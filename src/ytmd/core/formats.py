"""Output-format policy: availability detection + per-format download profiles."""

from __future__ import annotations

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
    postprocessor_args: list | None = None
    # Which user quality choice applies (core/quality.py): "video" (resolution cap),
    # "audio" (encode bitrate), or None (lossless — nothing to choose).
    quality_knob: str | None = None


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
    postprocessor_args=["-c:v", "copy", "-c:a", "aac", "-b:a", f"{MP4_AUDIO_KBPS}k"],
    quality_knob="video",
)

PROFILES = {p.key: p for p in (MP3_PROFILE, WAV_PROFILE, MP4_PROFILE)}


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
