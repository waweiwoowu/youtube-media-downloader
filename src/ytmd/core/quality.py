"""Quality choices for a fetched video, with estimated output sizes (pure).

The probe that fills in the title already returns every stream YouTube offers (resolution,
bitrate, size), so the choices are read from that info dict — no extra network call. Estimates
mirror yt-dlp's selection: ``info["formats"]`` is sorted worst → best, ``bestvideo`` is the last
video-only stream, and a ``res:N`` format sort picks the largest resolution ≤ N (or the smallest
available when nothing fits under it).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from ytmd.core.formats import MP3_DEFAULT_KBPS, MP4_AUDIO_KBPS, TAG_POSTPROCESSORS

# MP3 encode bitrates offered to the user (kbps), best first.
MP3_BITRATES = (320, 256, 192, 128, 96)

_CODEC_NAMES = {"mp4a": "AAC", "opus": "Opus", "vorbis": "Vorbis", "mp3": "MP3", "flac": "FLAC"}
_WAV_HEADER_BYTES = 44


@dataclass(frozen=True)
class VideoQuality:
    """A selectable MP4 resolution and its estimated file size."""

    height: int               # the resolution's "p" (shorter side, as YouTube labels it); the cap
    fps: int | None = None
    hdr: bool = False
    size: int | None = None   # estimated MP4 bytes: video stream + the AAC audio track

    @property
    def label(self) -> str:
        fps = str(self.fps) if self.fps and self.fps > 30 else ""
        return f"{self.height}p{fps}" + (" HDR" if self.hdr else "")


@dataclass(frozen=True)
class AudioQuality:
    """A selectable MP3 bitrate and its estimated file size."""

    kbps: int
    size: int | None = None   # estimated MP3 bytes

    @property
    def label(self) -> str:
        return f"{self.kbps} kbps"


@dataclass(frozen=True)
class QualitySelection:
    """What the user picked. ``None`` keeps the defaults: best video, 192 kbps MP3, and
    tags and cover art in MP3 and MP4."""

    max_height: int | None = None
    audio_kbps: int | None = None
    tags: bool = True


@dataclass
class QualityOptions:
    """Everything a front-end needs to offer quality choices for one video."""

    duration: float | None = None
    video: list = field(default_factory=list)  # list[VideoQuality], best first
    audio: list = field(default_factory=list)  # list[AudioQuality], best first
    wav_size: int | None = None
    source_audio: str | None = None  # the stream MP3/WAV are made from, e.g. "Opus, 131 kbps"

    def video_for(self, max_height=None):
        """The option a resolution cap resolves to (yt-dlp's ``res:N`` rule); ``None`` = best."""
        if not self.video:
            return None
        if max_height is None:
            return self.video[0]
        fitting = [v for v in self.video if v.height <= max_height]
        return fitting[0] if fitting else self.video[-1]

    def size_of(self, fmt, selection=None):
        """Estimated bytes for one output format (``mp3`` | ``wav`` | ``mp4``), or ``None``."""
        selection = selection or QualitySelection()
        if fmt == "mp4":
            option = self.video_for(selection.max_height)
            return option.size if option else None
        if fmt == "mp3":
            return _bitrate_bytes(selection.audio_kbps or MP3_DEFAULT_KBPS, self.duration)
        if fmt == "wav":
            return self.wav_size
        return None

    def total(self, formats, selection=None):
        """Estimated bytes for all ``formats`` together, or ``None`` if any part is unknown."""
        sizes = [self.size_of(f, selection) for f in formats]
        if not sizes or any(s is None for s in sizes):
            return None
        return sum(sizes)


def build_quality_options(info) -> QualityOptions:
    """Read the quality choices + size estimates out of a yt-dlp info dict."""
    if not isinstance(info, dict):
        return QualityOptions()
    formats = [f for f in info.get("formats") or [] if isinstance(f, dict)]
    duration = info.get("duration") or None
    source = _source_audio(formats)
    return QualityOptions(
        duration=duration,
        video=_video_options(formats, duration),
        audio=[AudioQuality(k, _bitrate_bytes(k, duration)) for k in MP3_BITRATES] if source else [],
        wav_size=_wav_size(source, duration) if source else None,
        source_audio=_describe_audio(source) if source else None,
    )


def quality_overlay(profile, selection) -> dict:
    """yt-dlp options applying a :class:`QualitySelection` to one FormatProfile (pure).

    ``None`` means the defaults, as ``QualitySelection()`` does. The result is laid over the
    attempt's options, so the user's choice holds across every 403 ladder attempt."""
    selection = selection or QualitySelection()
    opts: dict = {}
    if profile.quality_knob == "video" and selection.max_height:
        # Sort, don't filter: clients.yaml's selectors (and the 403 ladder's fallbacks) stay
        # authoritative, and a cap below every stream still downloads the smallest one.
        opts["format_sort"] = [f"res:{selection.max_height}"]
    postprocessors = None
    if profile.quality_knob == "audio" and selection.audio_kbps:
        postprocessors = copy.deepcopy(profile.postprocessors)
        for pp in postprocessors:
            if pp.get("key") == "FFmpegExtractAudio":
                pp["preferredquality"] = str(selection.audio_kbps)
    if profile.taggable and selection.tags:
        if postprocessors is None:
            postprocessors = copy.deepcopy(profile.postprocessors)
        postprocessors += copy.deepcopy(TAG_POSTPROCESSORS)
        opts["writethumbnail"] = True  # the cover; EmbedThumbnail deletes the file once embedded
    if postprocessors is not None:
        opts["postprocessors"] = postprocessors
    return opts


def human_size(num_bytes) -> str:
    """``85.3 MB``-style size, 1024-based like Windows Explorer; ``unknown`` for ``None``."""
    if num_bytes is None:
        return "unknown"
    if num_bytes < 1024**2:
        return f"{max(1, round(num_bytes / 1024))} KB"
    if num_bytes < 1024**3:
        return f"{num_bytes / 1024**2:.1f} MB"
    return f"{num_bytes / 1024**3:.2f} GB"


def format_duration(seconds) -> str:
    """``3:33`` / ``1:02:03``; empty for an unknown duration."""
    if not seconds:
        return ""
    minutes, secs = divmod(int(round(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


# --- helpers ---------------------------------------------------------------


def _has(f, codec_key):
    return f.get(codec_key) not in (None, "none")


def _res(f):
    """Resolution as yt-dlp's ``res`` sort field sees it: the shorter side."""
    sides = [s for s in (f.get("height"), f.get("width")) if s]
    return int(min(sides)) if sides else None


def _bitrate_bytes(kbps, seconds):
    if not kbps or not seconds:
        return None
    return int(kbps * 1000 / 8 * seconds)


def _stream_size(f, duration):
    size = f.get("filesize") or f.get("filesize_approx")
    if size:
        return int(size)
    return _bitrate_bytes(f.get("tbr"), duration)


def _video_options(formats, duration):
    video_only = [f for f in formats if _has(f, "vcodec") and f.get("acodec") == "none" and _res(f)]
    # 'bestvideo+bestaudio/best': with no video-only stream, yt-dlp falls back to a combined one.
    pool = video_only or [f for f in formats if _has(f, "vcodec") and _has(f, "acodec") and _res(f)]
    best_at = {}
    for f in pool:  # sorted worst -> best, so the last stream at a resolution is yt-dlp's pick
        best_at[_res(f)] = f
    return [
        VideoQuality(
            height=res,
            fps=round(best_at[res]["fps"]) if best_at[res].get("fps") else None,
            hdr=best_at[res].get("dynamic_range") not in (None, "SDR"),
            size=_mp4_size(best_at[res], duration),
        )
        for res in sorted(best_at, reverse=True)
    ]


def _mp4_size(f, duration):
    video = _stream_size(f, duration)
    if video is None or _has(f, "acodec"):  # a combined stream already carries its audio
        return video
    audio = _bitrate_bytes(MP4_AUDIO_KBPS, duration)
    return video + audio if audio is not None else None


def _source_audio(formats):
    """The stream MP3/WAV are made from — mirrors the default audio selector,
    ``bestaudio/best`` (``formats.audio.primary`` in clients.yaml): the best-ranked
    audio-only stream, i.e. the last one, since ``formats`` is sorted worst -> best.
    ``tests/unit/test_audio_selection.py`` checks this against yt-dlp's own selector."""
    audio_only = [f for f in formats if f.get("vcodec") == "none" and _has(f, "acodec")]
    pool = audio_only or [f for f in formats if _has(f, "acodec")]
    return pool[-1] if pool else None


def _wav_size(source, duration):
    """16-bit PCM at the source's sample rate and channel count."""
    if not duration:
        return None
    rate = source.get("asr") or 44100
    channels = source.get("audio_channels") or 2
    return int(duration * rate) * channels * 2 + _WAV_HEADER_BYTES


def _describe_audio(f):
    codec = str(f.get("acodec")).split(".")[0].lower()
    parts = [_CODEC_NAMES.get(codec, codec.upper())]
    if f.get("abr"):
        parts.append(f"{round(f['abr'])} kbps")
    if f.get("asr"):
        parts.append(f"{f['asr'] / 1000:g} kHz")
    return ", ".join(parts)
