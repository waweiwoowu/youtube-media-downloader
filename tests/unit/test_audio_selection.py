"""The audio source the MP3/WAV downloads use, checked against yt-dlp's real selector engine.

``core/quality.py`` (pure) restates the audio selector in Python to label the source stream and
size the WAV. These tests run the packaged ``clients.yaml`` selectors through yt-dlp's own
format-selection code (offline, no format checks) over YouTube-shaped format lists. That catches
a wrong pick, and it catches a ``clients.yaml`` edit that the label code no longer mirrors.
"""

import pytest
import yt_dlp

from ytmd.core.quality import build_quality_options
from ytmd.resilience.config import load_config


def _audio(fid, ext, acodec, abr, asr):
    return {"format_id": fid, "ext": ext, "vcodec": "none", "acodec": acodec,
            "abr": abr, "asr": asr, "audio_channels": 2, "protocol": "https"}


# A real probe (NMIXX "Superior", 2026-11-11), cut down to one stream of each kind, in yt-dlp's
# sort order (worst -> best). Every track in that session's log had this audio set.
STORYBOARD = {"format_id": "sb0", "ext": "mhtml", "vcodec": "none", "acodec": "none"}
HLS = [  # audio-only HLS streams; YouTube doesn't report their codec
    {"format_id": fid, "ext": "mp4", "vcodec": "none", "acodec": None, "protocol": "m3u8_native"}
    for fid in ("233", "234")
]
DASH_AUDIO = [
    _audio("139", "m4a", "mp4a.40.5", 48.823, 22050),   # HE-AAC, YouTube's low tier
    _audio("249", "webm", "opus", 50.359, 48000),
    _audio("250", "webm", "opus", 66.292, 48000),
    _audio("140", "m4a", "mp4a.40.2", 129.512, 44100),  # AAC-LC, medium tier
    _audio("251", "webm", "opus", 130.546, 48000),      # Opus, medium tier
]
VIDEO_360 = {"format_id": "134", "ext": "mp4", "vcodec": "avc1.4D401E", "acodec": "none",
             "height": 360, "width": 640, "protocol": "https"}
PROGRESSIVE_18 = {"format_id": "18", "ext": "mp4", "vcodec": "avc1.42001E",
                  "acodec": "mp4a.40.2", "asr": 44100, "audio_channels": 2,
                  "height": 360, "width": 640, "protocol": "https"}
YOUTUBE = [STORYBOARD, *HLS, *DASH_AUDIO, VIDEO_360, PROGRESSIVE_18]


def _without(*ids):
    return [f for f in YOUTUBE if f["format_id"] not in ids]


def _pick(selector, formats):
    """The format yt-dlp downloads for ``selector`` (the same call its own download path makes)."""
    ydl = yt_dlp.YoutubeDL({"quiet": True, "check_formats": False})
    picked = ydl._select_formats(formats, ydl.build_format_selector(selector))
    return picked[0] if picked else None


def _source_label(formats):
    return build_quality_options({"duration": 156, "formats": formats}).source_audio


# scenario -> (formats, the format the MP3/WAV download should use)
SCENARIOS = {
    "all streams": (YOUTUBE, "251"),
    "140 missing": (_without("140"), "251"),
    "251 missing": (_without("251"), "140"),
    "no opus": (_without("249", "250", "251"), "140"),
    "no m4a": (_without("139", "140"), "251"),
    "progressive only": ([STORYBOARD, VIDEO_360, PROGRESSIVE_18], "18"),
}


@pytest.mark.parametrize("formats, expected", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_primary_selector_picks_the_best_ranked_audio(formats, expected):
    assert _pick(load_config().audio_primary, formats)["format_id"] == expected


@pytest.mark.parametrize("formats, _", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_source_label_names_the_stream_the_download_selects(formats, _):
    # If clients.yaml's audio selector changes, core/quality.py::_source_audio must follow it.
    picked = _pick(load_config().audio_primary, formats)
    assert _source_label(formats) == _source_label([picked])


def test_never_drops_to_he_aac_while_a_full_rate_stream_exists():
    # Regression: 'bestaudio[ext=m4a]/...' picked 139 (HE-AAC, ~49 kbps, 22.05 kHz core) here,
    # with the ~130 kbps Opus stream unused.
    formats = _without("140")
    assert _pick(load_config().audio_primary, formats)["format_id"] == "251"
    assert _source_label(formats) == "Opus, 131 kbps, 48 kHz"


def test_m4a_stays_the_first_403_fallback():
    # The ladder's format_fallback step still offers AAC 140 if the best-ranked stream 403s.
    fallbacks = load_config().audio_fallbacks
    assert _pick(fallbacks[0], YOUTUBE)["format_id"] == "140"
    assert _pick(fallbacks[-1], _without(*[f["format_id"] for f in DASH_AUDIO]))["format_id"] == "18"
