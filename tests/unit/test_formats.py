"""Tests for core.formats: get_available_formats + the FormatProfile table."""

from ytmd.core.formats import (
    MP3_PROFILE,
    MP4_PROFILE,
    PROFILES,
    WAV_PROFILE,
    get_available_formats,
)


def test_progressive_stream_enables_all_formats():
    info = {"formats": [{"vcodec": "avc1", "acodec": "mp4a"}]}
    assert get_available_formats(info) == {"mp4": True, "mp3": True, "wav": True}


def test_audio_only_disables_mp4_but_enables_audio():
    info = {"formats": [{"vcodec": "none", "acodec": "mp4a"}]}
    available = get_available_formats(info)
    assert available["mp4"] is False
    assert available["mp3"] is True
    assert available["wav"] is True


def test_separate_dash_streams_enable_mp4_via_merge():
    # Modern YouTube: separate video-only + audio-only DASH streams, no combined
    # progressive stream. MP4 must still be available — the app merges the two.
    info = {
        "formats": [
            {"vcodec": "av01.0.09M.08", "acodec": "none"},  # video-only
            {"vcodec": "none", "acodec": "mp4a.40.2"},       # audio-only
        ]
    }
    assert get_available_formats(info) == {"mp4": True, "mp3": True, "wav": True}


def test_empty_info_disables_everything():
    assert get_available_formats({}) == {"mp4": False, "mp3": False, "wav": False}


def test_broken_info_falls_back_to_all_available():
    # info is None -> None.get(...) raises -> except branch defaults to all True.
    assert get_available_formats(None) == {"mp4": True, "mp3": True, "wav": True}


def test_profiles_carry_the_expected_selectors_and_postprocessing():
    assert MP3_PROFILE.key == "mp3" and MP3_PROFILE.ext == "mp3"
    assert MP3_PROFILE.postprocessors[0]["preferredcodec"] == "mp3"
    assert WAV_PROFILE.postprocessors[0]["preferredcodec"] == "wav"
    assert MP4_PROFILE.merge_output_format == "mp4"
    # Keyed to the merge and convert steps only (test_download.py checks the effect).
    assert set(MP4_PROFILE.postprocessor_args) == {"merger+ffmpeg", "videoconvertor+ffmpeg"}
    assert MP4_PROFILE.postprocessor_args["merger+ffmpeg"][:2] == ["-c:v", "copy"]
    assert PROFILES == {"mp3": MP3_PROFILE, "wav": WAV_PROFILE, "mp4": MP4_PROFILE}


def test_profiles_name_the_quality_choice_they_honor():
    assert MP4_PROFILE.quality_knob == "video"   # resolution cap
    assert MP3_PROFILE.quality_knob == "audio"   # encode bitrate
    assert WAV_PROFILE.quality_knob is None      # lossless: nothing to choose


def test_only_mp3_and_mp4_take_tags_and_cover_art():
    assert MP3_PROFILE.taggable and MP4_PROFILE.taggable
    assert not WAV_PROFILE.taggable
