"""Tests for core.quality: quality options, size estimates, and the yt-dlp overlay."""

from ytmd.core.formats import MP3_PROFILE, MP4_PROFILE, TAG_POSTPROCESSORS, WAV_PROFILE
from ytmd.core.quality import (
    MP3_BITRATES,
    QualitySelection,
    build_quality_options,
    format_duration,
    human_size,
    quality_overlay,
)

DURATION = 200  # seconds
AAC_192K_BYTES = 192_000 // 8 * DURATION  # the MP4's re-encoded audio track


def _info(formats, duration=DURATION):
    return {"duration": duration, "formats": formats}


def _video(fid, height, size=None, width=None, fps=30, vcodec="avc1", **extra):
    return {
        "format_id": fid, "vcodec": vcodec, "acodec": "none", "height": height,
        "width": width or height * 16 // 9, "fps": fps, "filesize": size, **extra,
    }


def _audio(fid, ext, abr, asr=44100, acodec="mp4a.40.2", size=None):
    return {
        "format_id": fid, "vcodec": "none", "acodec": acodec, "ext": ext,
        "abr": abr, "asr": asr, "audio_channels": 2, "filesize": size,
    }


# Shaped like a real YouTube probe: sorted worst -> best, several streams per resolution.
FORMATS = [
    {"format_id": "sb0", "vcodec": "none", "acodec": "none", "height": 90, "width": 160},
    _audio("140", "m4a", 129.5),
    _audio("251", "webm", 128.9, asr=48000, acodec="opus"),
    _video("134", 360, size=8_000_000),
    _video("396", 360, size=5_000_000, vcodec="av01"),
    _video("136", 720, size=26_000_000),
    _video("398", 720, size=17_000_000, vcodec="av01"),
    _video("399", 1080, size=30_000_000, vcodec="av01", fps=60),
]


# --- building the options -------------------------------------------------

def test_video_options_are_distinct_resolutions_best_first():
    options = build_quality_options(_info(FORMATS))
    assert [v.height for v in options.video] == [1080, 720, 360]
    assert [v.label for v in options.video] == ["1080p60", "720p", "360p"]


def test_video_size_is_yt_dlps_pick_plus_the_aac_track():
    # The last stream at a resolution is the one yt-dlp's bestvideo picks (398, not 136).
    options = build_quality_options(_info(FORMATS))
    assert options.video_for(720).size == 17_000_000 + AAC_192K_BYTES


def test_stream_size_falls_back_to_approx_then_bitrate():
    formats = [
        _video("a", 360, filesize_approx=4_000_000),
        _video("b", 720, tbr=1000),  # kbps; no size field (e.g. an m3u8 stream)
    ]
    options = build_quality_options(_info(formats))
    assert options.video_for(360).size == 4_000_000 + AAC_192K_BYTES
    assert options.video_for(720).size == 1000 * 1000 // 8 * DURATION + AAC_192K_BYTES


def test_vertical_video_is_labelled_by_its_shorter_side():
    options = build_quality_options(_info([_video("v", 1920, size=1, width=1080)]))
    assert options.video[0].height == 1080  # matches yt-dlp's res sort and YouTube's "1080p"


def test_hdr_stream_is_labelled():
    options = build_quality_options(_info([_video("h", 2160, size=1, dynamic_range="HDR10")]))
    assert options.video[0].label == "2160p HDR"


def test_combined_stream_fallback_carries_its_own_audio():
    combined = {"vcodec": "avc1", "acodec": "mp4a.40.2", "height": 360, "width": 640,
                "filesize": 9_000_000}
    options = build_quality_options(_info([combined]))
    assert options.video[0].size == 9_000_000  # no merge, so no extra AAC track


def test_cap_resolves_like_yt_dlps_res_sort():
    options = build_quality_options(_info(FORMATS))
    assert options.video_for(None).height == 1080   # no cap = best
    assert options.video_for(1080).height == 1080
    assert options.video_for(900).height == 720     # largest at or under the cap
    assert options.video_for(144).height == 360     # nothing fits -> the smallest


def test_audio_options_are_mp3_bitrates_sized_by_duration():
    options = build_quality_options(_info(FORMATS))
    assert [a.kbps for a in options.audio] == list(MP3_BITRATES)
    sizes = {a.kbps: a.size for a in options.audio}
    assert sizes[320] == 320_000 // 8 * DURATION
    assert sizes[128] == 128_000 // 8 * DURATION


def test_source_audio_is_the_best_ranked_audio_stream():
    # The audio selector is 'bestaudio/best': the last audio-only stream -> 251 (opus), not 140.
    # tests/unit/test_audio_selection.py checks this against yt-dlp's own selector.
    options = build_quality_options(_info(FORMATS))
    assert options.source_audio == "Opus, 129 kbps, 48 kHz"


def test_source_audio_skips_he_aac_when_140_is_missing():
    formats = [
        _audio("139", "m4a", 48.8, asr=22050, acodec="mp4a.40.5"),  # sorted worst -> best
        _audio("251", "webm", 130.5, asr=48000, acodec="opus"),
    ]
    assert build_quality_options(_info(formats)).source_audio == "Opus, 130 kbps, 48 kHz"


def test_wav_size_is_16_bit_pcm_at_the_source_rate():
    options = build_quality_options(_info(FORMATS))
    assert options.wav_size == DURATION * 48000 * 2 * 2 + 44


def test_audio_only_upload_offers_no_video():
    options = build_quality_options(_info([_audio("140", "m4a", 129.5)]))
    assert options.video == []
    assert options.audio


def test_unknown_duration_leaves_bitrate_sizes_unknown():
    options = build_quality_options(_info(FORMATS, duration=None))
    assert all(a.size is None for a in options.audio)
    assert options.wav_size is None
    assert options.total(["mp3"]) is None


def test_malformed_info_gives_empty_options():
    for info in (None, {}, {"formats": None}):
        options = build_quality_options(info)
        assert options.video == [] and options.audio == [] and options.wav_size is None


def test_total_sums_the_selected_formats():
    options = build_quality_options(_info(FORMATS))
    selection = QualitySelection(max_height=360, audio_kbps=128)
    expected = (
        5_000_000 + AAC_192K_BYTES          # mp4 at 360p
        + 128_000 // 8 * DURATION           # mp3 at 128 kbps
        + options.wav_size
    )
    assert options.total(["mp4", "mp3", "wav"], selection) == expected
    assert options.total([]) is None


def test_default_selection_sizes_the_192k_mp3():
    options = build_quality_options(_info(FORMATS))
    assert options.size_of("mp3") == 192_000 // 8 * DURATION


# --- the codec, and the compatible (H.264) choice ---------------------------

def test_each_option_names_the_codec_yt_dlp_would_pick():
    options = build_quality_options(_info(FORMATS))
    assert [(v.height, v.codec) for v in options.video] == [
        (1080, "AV1"), (720, "AV1"), (360, "AV1")]


def test_compatible_options_come_from_the_h264_streams():
    options = build_quality_options(_info(FORMATS))
    assert [(v.height, v.codec, v.size) for v in options.videos(h264=True)] == [
        (720, "H.264", 26_000_000 + AAC_192K_BYTES),
        (360, "H.264", 8_000_000 + AAC_192K_BYTES),
    ]
    assert options.videos() == options.video  # the default list is unchanged


def test_compatible_cap_and_size_use_the_h264_list():
    options = build_quality_options(_info(FORMATS))
    assert options.video_for(None, h264=True).height == 720
    assert options.video_for(1080, h264=True).height == 720
    assert options.video_for(100, h264=True).height == 360  # nothing fits: the smallest
    assert options.size_of("mp4", QualitySelection(h264=True)) == 26_000_000 + AAC_192K_BYTES
    assert options.size_of("mp4", QualitySelection(max_height=480, h264=True)) == (
        8_000_000 + AAC_192K_BYTES)


def test_without_h264_the_compatible_choice_takes_the_next_codec_yt_dlp_ranks():
    # yt-dlp's vcodec:h264 then prefers H.265, then VP9, then VP9.2, and AV1 last.
    formats = [  # worst -> best, as a probe lists them: AV1 last at each resolution
        _video("243", 360, size=6_000_000, vcodec="vp9"),
        _video("396", 360, size=5_000_000, vcodec="av01.0.04M.08"),
        _video("303", 1080, size=20_000_000, vcodec="vp9"),
        _video("399", 1080, size=30_000_000, vcodec="av01.0.08M.08"),
        _video("337", 2160, size=90_000_000, vcodec="vp9.2", dynamic_range="HDR10"),
    ]
    options = build_quality_options(_info(formats))
    assert [(v.height, v.codec, v.size) for v in options.videos(h264=True)] == [
        (1080, "VP9", 20_000_000 + AAC_192K_BYTES), (360, "VP9", 6_000_000 + AAC_192K_BYTES)]
    assert [(v.height, v.codec) for v in options.video] == [
        (2160, "VP9"), (1080, "AV1"), (360, "AV1")]


def test_codec_names():
    names = {
        "avc1.64002A": "H.264", "av01.0.13M.10": "AV1", "vp9": "VP9", "vp09.00.51.08": "VP9",
        "vp9.2": "VP9", "vp09.02.51.10": "VP9", "hev1.1.6.L93": "H.265", "theora": "THEORA",
    }
    for vcodec, name in names.items():
        options = build_quality_options(_info([_video("1", 720, size=1, vcodec=vcodec)]))
        assert options.video[0].codec == name, vcodec


# --- applying a selection -------------------------------------------------

def _keys(opts):
    return [pp["key"] for pp in opts.get("postprocessors", [])]


_TAG_KEYS = ["FFmpegThumbnailsConvertor", "FFmpegMetadata", "EmbedThumbnail"]


def test_overlay_caps_mp4_with_a_format_sort():
    assert quality_overlay(MP4_PROFILE, QualitySelection(max_height=720, tags=False)) == {
        "format_sort": ["res:720"]
    }


def test_overlay_prefers_h264_before_the_cap():
    # A preference, not a filter: with no H.264 stream the MP4 still downloads.
    assert quality_overlay(MP4_PROFILE, QualitySelection(h264=True, tags=False)) == {
        "format_sort": ["vcodec:h264"]
    }
    assert quality_overlay(
        MP4_PROFILE, QualitySelection(max_height=720, h264=True, tags=False)
    ) == {"format_sort": ["vcodec:h264", "res:720"]}


def test_compatible_is_off_by_default_and_ignored_by_audio():
    assert QualitySelection().h264 is False
    assert quality_overlay(MP3_PROFILE, QualitySelection(h264=True, tags=False)) == {}
    assert quality_overlay(WAV_PROFILE, QualitySelection(h264=True)) == {}


def test_overlay_sets_the_mp3_bitrate_without_mutating_the_profile():
    opts = quality_overlay(MP3_PROFILE, QualitySelection(audio_kbps=320))
    assert opts["postprocessors"][0]["preferredquality"] == "320"
    assert MP3_PROFILE.postprocessors[0]["preferredquality"] == "192"


def test_overlay_is_empty_without_tags_and_for_lossless_wav():
    assert quality_overlay(MP4_PROFILE, QualitySelection(tags=False)) == {}
    assert quality_overlay(MP3_PROFILE, QualitySelection(max_height=720, tags=False)) == {}
    assert quality_overlay(WAV_PROFILE, QualitySelection(max_height=720, audio_kbps=320)) == {}


# --- tags and cover art -----------------------------------------------------

def test_tags_are_on_by_default_for_mp3_and_mp4():
    assert QualitySelection().tags is True
    for profile in (MP3_PROFILE, MP4_PROFILE):
        opts = quality_overlay(profile, QualitySelection())
        # The profile's own step first, then what yt-dlp's --embed-metadata
        # --embed-thumbnail --convert-thumbnails jpg add, in the same order.
        assert _keys(opts) == [profile.postprocessors[0]["key"], *_TAG_KEYS]
        assert opts["writethumbnail"] is True


def test_no_selection_means_the_defaults_tags_included():
    assert quality_overlay(MP3_PROFILE, None) == quality_overlay(MP3_PROFILE, QualitySelection())
    assert quality_overlay(MP4_PROFILE, None) == quality_overlay(MP4_PROFILE, QualitySelection())


def test_tags_off_adds_no_post_processor_and_no_thumbnail():
    for profile in (MP3_PROFILE, MP4_PROFILE):
        opts = quality_overlay(profile, QualitySelection(audio_kbps=320, tags=False))
        assert not set(_keys(opts)) & set(_TAG_KEYS)
        assert "writethumbnail" not in opts


def test_wav_never_gets_tags():
    assert quality_overlay(WAV_PROFILE, QualitySelection(tags=True)) == {}


def test_tags_keep_the_chosen_mp3_bitrate():
    opts = quality_overlay(MP3_PROFILE, QualitySelection(audio_kbps=320))
    assert _keys(opts) == ["FFmpegExtractAudio", *_TAG_KEYS]
    assert opts["postprocessors"][0]["preferredquality"] == "320"


def test_tags_and_cap_combine_on_mp4():
    opts = quality_overlay(MP4_PROFILE, QualitySelection(max_height=720))
    assert opts["format_sort"] == ["res:720"]
    assert _keys(opts) == ["FFmpegVideoConvertor", *_TAG_KEYS]


def test_tag_post_processors_are_fresh_copies():
    opts = quality_overlay(MP4_PROFILE, QualitySelection())
    opts["postprocessors"][-1]["already_have_thumbnail"] = True  # yt-dlp may mutate its PPs
    opts["postprocessors"][0]["preferedformat"] = "mkv"
    assert TAG_POSTPROCESSORS[-1]["already_have_thumbnail"] is False
    assert MP4_PROFILE.postprocessors[0]["preferedformat"] == "mp4"


def test_the_thumbnail_becomes_a_jpg_before_the_download():
    # A WebP cover isn't shown by most players; yt-dlp converts it before downloading.
    convertor = TAG_POSTPROCESSORS[0]
    assert convertor == {"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"}


# --- formatting -------------------------------------------------------------

def test_human_size():
    assert human_size(None) == "unknown"
    assert human_size(512) == "1 KB"
    assert human_size(1536) == "2 KB"
    assert human_size(35_800_000) == "34.1 MB"
    assert human_size(3 * 1024**3) == "3.00 GB"


def test_format_duration():
    assert format_duration(None) == ""
    assert format_duration(213) == "3:33"
    assert format_duration(3723) == "1:02:03"
