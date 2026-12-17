"""Quality choices for a fetched video, with estimated output sizes (pure).

The probe that fills in the title already returns every stream YouTube offers (resolution,
bitrate, size), so the choices are read from that info dict — no extra network call. Estimates
mirror yt-dlp's selection: ``info["formats"]`` is sorted worst → best, ``bestvideo`` is the last
video-only stream, and a ``res:N`` format sort picks the largest resolution ≤ N (or the smallest
available when nothing fits under it). The compatible choice's ``vcodec:h264`` sort comes first, so
it narrows the streams to the codec yt-dlp then ranks highest (H.264 when the video has it).
``tests/unit/test_video_selection.py`` checks this mirror against yt-dlp's own sorting.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field

from ytmd.core.formats import MP3_DEFAULT_KBPS, MP4_AUDIO_KBPS, TAG_POSTPROCESSORS

# MP3 encode bitrates offered to the user (kbps), best first.
MP3_BITRATES = (320, 256, 192, 128, 96)

_CODEC_NAMES = {"mp4a": "AAC", "opus": "Opus", "vorbis": "Vorbis", "mp3": "MP3", "flac": "FLAC"}

# yt-dlp's video codec ranking, best first (FormatSorter's "vcodec" order). A stream belongs to
# the first pattern its lower-cased vcodec matches with re.match, as yt-dlp resolves it.
_VCODEC_ORDER = (
    r"av0?1", r"vp0?9\.0?2", r"vp0?9", r"[hx]265|he?vc?", r"[hx]264|avc", r"vp0?8", r"mp4v|h263",
    r"theora",
)
_H264 = _VCODEC_ORDER.index(r"[hx]264|avc")
_VCODEC_NAMES = {0: "AV1", 1: "VP9", 2: "VP9", 3: "H.265", _H264: "H.264", 5: "VP8"}
_WAV_HEADER_BYTES = 44


@dataclass(frozen=True)
class VideoQuality:
    """A selectable MP4 resolution and its estimated file size."""

    height: int               # the resolution's "p" (shorter side, as YouTube labels it); the cap
    fps: int | None = None
    hdr: bool = False
    size: int | None = None   # estimated MP4 bytes: video stream + the AAC audio track
    codec: str | None = None  # the video codec the MP4 will hold: "AV1", "VP9", "H.264", ...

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
    """What the user picked. ``None`` keeps the defaults: best video (in any codec), 192 kbps
    MP3, and tags and cover art in MP3 and MP4."""

    max_height: int | None = None
    audio_kbps: int | None = None
    tags: bool = True
    h264: bool = False  # the compatible MP4: prefer H.264 video, which plays nearly anywhere


@dataclass
class QualityOptions:
    """Everything a front-end needs to offer quality choices for one video."""

    duration: float | None = None
    video: list = field(default_factory=list)  # list[VideoQuality], best first
    video_h264: list = field(default_factory=list)  # the same with the compatible choice on
    audio: list = field(default_factory=list)  # list[AudioQuality], best first
    wav_size: int | None = None
    source_audio: str | None = None  # the stream MP3/WAV are made from, e.g. "Opus, 131 kbps"

    def videos(self, h264=False):
        """The MP4 resolutions on offer, best first: the compatible ones when ``h264``."""
        return self.video_h264 if h264 else self.video

    def video_for(self, max_height=None, h264=False):
        """The option a resolution cap resolves to (yt-dlp's ``res:N`` rule); ``None`` = best."""
        videos = self.videos(h264)
        if not videos:
            return None
        if max_height is None:
            return videos[0]
        fitting = [v for v in videos if v.height <= max_height]
        return fitting[0] if fitting else videos[-1]

    def size_of(self, fmt, selection=None):
        """Estimated bytes for one output format (``mp3`` | ``wav`` | ``mp4``), or ``None``."""
        selection = selection or QualitySelection()
        if fmt == "mp4":
            option = self.video_for(selection.max_height, selection.h264)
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
        video_h264=_video_options(formats, duration, h264=True),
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
    if profile.quality_knob == "video":
        # Sort, don't filter: clients.yaml's selectors (and the 403 ladder's fallbacks) stay
        # authoritative, a cap below every stream still downloads the smallest one, and a video
        # with no H.264 stream still downloads, in the codec yt-dlp ranks next.
        format_sort = ["vcodec:h264"] if selection.h264 else []
        if selection.max_height:
            format_sort.append(f"res:{selection.max_height}")
        if format_sort:
            opts["format_sort"] = format_sort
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


def _vcodec_family(f):
    """The stream's place in ``_VCODEC_ORDER`` (its length when no pattern matches)."""
    vcodec = str(f.get("vcodec")).lower()
    return next(
        (i for i, pattern in enumerate(_VCODEC_ORDER) if re.match(pattern, vcodec)),
        len(_VCODEC_ORDER),
    )


def _h264_preference(f):
    """How yt-dlp's ``vcodec:h264`` sort ranks a stream (higher is better): H.264, then the
    codecs ranked below it; then those ranked above it, nearest first (H.265, VP9, VP9.2, AV1)."""
    family = _vcodec_family(f)
    return (1, -family) if family >= _H264 else (0, family)


def _vcodec_name(f):
    family = _vcodec_family(f)
    if family in _VCODEC_NAMES:
        return _VCODEC_NAMES[family]
    return str(f.get("vcodec")).split(".")[0].upper()


def _video_options(formats, duration, h264=False):
    video_only = [f for f in formats if _has(f, "vcodec") and f.get("acodec") == "none" and _res(f)]
    # 'bestvideo+bestaudio/best': with no video-only stream, yt-dlp falls back to a combined one.
    pool = video_only or [f for f in formats if _has(f, "vcodec") and _has(f, "acodec") and _res(f)]
    if h264 and pool:
        # vcodec:h264 sorts before the resolution, so only the top-ranked codec can be picked.
        best = max(_h264_preference(f) for f in pool)
        pool = [f for f in pool if _h264_preference(f) == best]
    best_at = {}
    for f in pool:  # sorted worst -> best, so the last stream at a resolution is yt-dlp's pick
        best_at[_res(f)] = f
    return [
        VideoQuality(
            height=res,
            fps=round(best_at[res]["fps"]) if best_at[res].get("fps") else None,
            hdr=best_at[res].get("dynamic_range") not in (None, "SDR"),
            size=_mp4_size(best_at[res], duration),
            codec=_vcodec_name(best_at[res]),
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
