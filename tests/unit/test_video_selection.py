"""The MP4's video stream, checked against yt-dlp's real sorting and selection.

``core/quality.py`` (pure) restates how yt-dlp picks the video stream, to list the resolutions,
name the codec and estimate the size. These tests sort a YouTube-shaped format list with yt-dlp's
own ``FormatSorter`` (with YouTube's sort fields, as the extractor sets them) and the
``format_sort`` that ``quality_overlay`` builds, then run the packaged ``clients.yaml`` video
selector over it, offline. That catches a wrong pick, and a mirror that no longer agrees with it.
"""

import copy

import pytest
import yt_dlp
from yt_dlp.utils import FormatSorter

from ytmd.core.formats import MP4_AUDIO_KBPS, MP4_PROFILE
from ytmd.core.quality import QualitySelection, build_quality_options, quality_overlay
from ytmd.resilience.config import load_config

DURATION = 314
AAC_BYTES = MP4_AUDIO_KBPS * 1000 // 8 * DURATION
# What YouTube's extractor sets as ``_format_sort_fields`` (yt-dlp 2026.12.12).
YOUTUBE_SORT_FIELDS = ["quality", "res", "fps", "hdr:12", "source", "vcodec", "channels",
                       "acodec", "lang", "proto"]


def _v(fid, vcodec, width, height, fps, quality, size=None, tbr=None, hdr=False, ext="mp4",
       protocol="https"):
    return {"format_id": fid, "ext": ext, "vcodec": vcodec, "acodec": "none", "width": width,
            "height": height, "fps": fps, "dynamic_range": "HDR10" if hdr else "SDR",
            "filesize": size, "tbr": tbr, "protocol": protocol, "quality": quality,
            "source_preference": -1}


def _a(fid, ext, acodec, abr, asr, size):
    return {"format_id": fid, "ext": ext, "vcodec": "none", "acodec": acodec, "abr": abr,
            "asr": asr, "audio_channels": 2, "filesize": size, "protocol": "https",
            "quality": 3.0, "source_preference": -1}


# A real probe of a 4K HDR video (2026-12-17, yt-dlp 2026.12.12), cut down to one stream per
# codec at four resolutions. H.264 (avc1) stops at 1080p; above it there is only VP9 and AV1.
FOUR_K = [
    _a("140", "m4a", "mp4a.40.2", 129.492, 44100, 5079985),
    _a("251", "webm", "opus", 132.567, 48000, 5199989),
    _v("134", "avc1.4D401E", 640, 360, 30, 6.0, size=12569154),
    _v("243", "vp9", 640, 360, 30, 6.0, size=12027833, ext="webm"),
    _v("696", "av01.0.04M.10.0.110.09.16.09.0", 640, 360, 60, 6.0, size=22087003, hdr=True),
    _v("298", "avc1.4D4020", 1280, 720, 60, 8.0, size=94223120),
    _v("302", "vp9", 1280, 720, 60, 8.0, size=64448701, ext="webm"),
    _v("698", "av01.0.08M.10.0.110.09.16.09.0", 1280, 720, 60, 8.0, size=124081095, hdr=True),
    _v("312", "avc1.64002A", 1920, 1080, 60, 9, tbr=6321.284, protocol="m3u8_native"),
    _v("299", "avc1.64002A", 1920, 1080, 60, 9.0, size=165950262),
    _v("303", "vp9", 1920, 1080, 60, 9.0, size=120876127, ext="webm"),
    _v("335", "vp9.2", 1920, 1080, 60, 9.0, size=262449720, hdr=True, ext="webm"),
    _v("699", "av01.0.09M.10.0.110.09.16.09.0", 1920, 1080, 60, 9.0, size=200100703, hdr=True),
    _v("315", "vp9", 3840, 2160, 60, 11.0, size=942927341, ext="webm"),
    _v("337", "vp9.2", 3840, 2160, 60, 11.0, size=1133302195, hdr=True, ext="webm"),
    _v("701", "av01.0.13M.10.0.110.09.16.09.0", 3840, 2160, 60, 11.0, size=966132483, hdr=True),
]
NO_H264 = [f for f in FOUR_K if not f["vcodec"].startswith("avc1")]


def _sorted(formats, format_sort=()):
    """``formats`` in yt-dlp's order, worst -> best, as a probe returns them."""
    ydl = yt_dlp.YoutubeDL({"quiet": True, "format_sort": list(format_sort)})
    formats = copy.deepcopy(formats)
    formats.sort(key=FormatSorter(ydl, YOUTUBE_SORT_FIELDS).calculate_preference)
    return formats


def _picked_video(formats, selection):
    """The video stream yt-dlp downloads for the MP4 with this selection applied."""
    format_sort = quality_overlay(MP4_PROFILE, selection).get("format_sort", [])
    ydl = yt_dlp.YoutubeDL({"quiet": True, "check_formats": False})
    selector = ydl.build_format_selector(load_config().video_primary)
    picked = ydl._select_formats(_sorted(formats, format_sort), selector)[0]
    return picked["requested_formats"][0]


# scenario -> (formats, selection, the video stream the MP4 should use)
SCENARIOS = {
    "best": (FOUR_K, QualitySelection(), "701"),
    "best, compatible": (FOUR_K, QualitySelection(h264=True), "299"),
    "720p": (FOUR_K, QualitySelection(max_height=720), "698"),
    "720p, compatible": (FOUR_K, QualitySelection(max_height=720, h264=True), "298"),
    "1440p, compatible": (FOUR_K, QualitySelection(max_height=1440, h264=True), "299"),
    "below every stream, compatible": (FOUR_K, QualitySelection(max_height=144, h264=True), "134"),
    "no H.264, compatible": (NO_H264, QualitySelection(h264=True), "315"),
    "no H.264, 720p, compatible": (NO_H264, QualitySelection(max_height=720, h264=True), "302"),
}


@pytest.mark.parametrize("formats, selection, expected", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_the_mp4_uses_the_expected_video_stream(formats, selection, expected):
    assert _picked_video(formats, selection)["format_id"] == expected


def test_compatible_picks_h264_where_the_default_picks_av1():
    assert _picked_video(FOUR_K, QualitySelection())["vcodec"].startswith("av01")
    assert _picked_video(FOUR_K, QualitySelection(h264=True))["vcodec"].startswith("avc1")


@pytest.mark.parametrize("formats, selection, _", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_the_offered_choice_describes_the_stream_yt_dlp_picks(formats, selection, _):
    # If yt-dlp's ranking, or the overlay, changes, core/quality.py must follow it.
    picked = _picked_video(formats, selection)
    options = build_quality_options({"duration": DURATION, "formats": _sorted(formats)})
    option = options.video_for(selection.max_height, h264=selection.h264)
    assert option.height == picked["height"]
    assert option.codec == build_quality_options(
        {"duration": DURATION, "formats": [picked]}).video[0].codec
    assert option.size == picked["filesize"] + AAC_BYTES
    assert options.size_of("mp4", selection) == option.size


def test_compatible_offers_h264_up_to_1080p_on_this_video():
    options = build_quality_options({"duration": DURATION, "formats": _sorted(FOUR_K)})
    assert [(v.height, v.codec) for v in options.video] == [
        (2160, "AV1"), (1080, "AV1"), (720, "AV1"), (360, "AV1")]
    assert [(v.label, v.codec) for v in options.videos(h264=True)] == [
        ("1080p60", "H.264"), ("720p60", "H.264"), ("360p", "H.264")]
