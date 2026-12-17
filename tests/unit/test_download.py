"""Tests for the collapsed single _download path: opts building + 403 classification."""

import os

import pytest
import yt_dlp
from yt_dlp.postprocessor import (
    EmbedThumbnailPP,
    FFmpegMergerPP,
    FFmpegMetadataPP,
    FFmpegThumbnailsConvertorPP,
    FFmpegVideoConvertorPP,
)

import ytmd.downloader as downloader_mod
from ytmd.core.formats import MP3_PROFILE, MP4_PROFILE, WAV_PROFILE
from ytmd.core.quality import QualitySelection
from ytmd.errors import (
    DownloadFailedError,
    ForbiddenError,
    NetworkError,
    OutputDirectoryError,
    PostProcessError,
    YtmdError,
)

_DNS_FAILURE = (
    "ERROR: [youtube] abc: Unable to download API page: HTTPSConnection("
    "host='www.youtube.com', port=443): Failed to resolve 'www.youtube.com' "
    "([Errno 11001] getaddrinfo failed)"
)


class _FakeYDL:
    """Stand-in for a yt_dlp.YoutubeDL context manager."""

    def __init__(self, exc=None):
        self.exc = exc
        self.downloaded = None

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def download(self, urls):
        self.downloaded = urls
        if self.exc:
            raise self.exc


def test_download_returns_expected_output_path(bare, monkeypatch):
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: _FakeYDL())
    result = bare._download(MP4_PROFILE, "outdir", "clip")
    assert result == os.path.join("outdir", "clip.mp4")


def test_download_raises_forbidden_on_403(bare, monkeypatch):
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(Exception("HTTP Error 403: Forbidden"))
    )
    with pytest.raises(ForbiddenError):
        bare._download(MP3_PROFILE, "outdir", "name")


def test_download_raises_network_error_when_youtube_is_unreachable(bare, monkeypatch):
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: _FakeYDL(Exception(_DNS_FAILURE)))
    with pytest.raises(NetworkError, match="DNS lookup for www.youtube.com failed"):
        bare._download(MP3_PROFILE, "outdir", "name")


def test_download_passes_through_non_403_errors(bare, monkeypatch):
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(RuntimeError("disk full"))
    )
    with pytest.raises(RuntimeError):
        bare._download(MP3_PROFILE, "outdir", "name")


def test_download_builds_opts_from_profile_and_config(bare, monkeypatch):
    captured = {}

    def fake_create(opts=None):
        captured.update(opts)
        return _FakeYDL()

    monkeypatch.setattr(bare, "_create_ydl", fake_create)
    bare._download(MP4_PROFILE, "outdir", "clip")

    # Format selector now comes from the config primary (the base attempt).
    assert captured["format"] == bare._config.video_primary
    assert captured["merge_output_format"] == "mp4"
    assert captured["postprocessors"][0]["key"] == "FFmpegVideoConvertor"
    # deepcopy: opts must not alias the shared profile's list.
    assert captured["postprocessors"] is not MP4_PROFILE.postprocessors
    # Base attempt: no UA injection (3.4) and no player-client override — the happy
    # path uses yt-dlp's own default client (config `defaults.player_clients: null`).
    assert "http_headers" not in captured
    assert "extractor_args" not in captured


def test_download_applies_the_quality_selection(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())

    bare._download(MP4_PROFILE, "outdir", "clip", quality=QualitySelection(max_height=720))
    assert captured["format_sort"] == ["res:720"]
    assert captured["format"] == bare._config.video_primary  # selector stays config-driven

    captured.clear()
    bare._download(MP3_PROFILE, "outdir", "song", quality=QualitySelection(audio_kbps=320))
    assert captured["postprocessors"][0]["preferredquality"] == "320"
    assert "format_sort" not in captured


def test_download_replaces_a_file_of_the_same_name(bare, monkeypatch):
    # yt-dlp's default keeps an existing video file and only post-processes it again, so a
    # repeat MP4 download (say, with the compatible choice now on) changed nothing.
    for profile in (MP3_PROFILE, WAV_PROFILE, MP4_PROFILE):
        captured = {}
        monkeypatch.setattr(
            bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL()
        )
        bare._download(profile, "outdir", "clip")
        assert captured["overwrites"] is True


def test_download_without_quality_keeps_the_defaults(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP3_PROFILE, "outdir", "song")
    assert "format_sort" not in captured
    assert captured["postprocessors"][0]["preferredquality"] == "192"


def test_public_downloads_pass_the_quality_through(bare, monkeypatch):
    seen = []
    monkeypatch.setattr(
        bare, "_download_format", lambda profile, out, name, quality: seen.append(quality)
    )
    bare.download_video_mp4("out", "clip", max_height=480)
    bare.download_audio_mp3("out", "song", bitrate=128)
    bare.download_video_mp4("out", "clip")  # the original two-argument call still works
    bare.download_audio_mp3("out", "song", tags=False)
    bare.download_video_mp4("out", "clip", tags=False)
    bare.download_video_mp4("out", "clip", max_height=720, h264=True)
    assert seen == [
        QualitySelection(max_height=480),
        QualitySelection(audio_kbps=128),
        QualitySelection(),
        QualitySelection(tags=False),
        QualitySelection(tags=False),
        QualitySelection(max_height=720, h264=True),
    ]


def test_download_prefers_h264_when_asked(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP4_PROFILE, "outdir", "clip", quality=QualitySelection(max_height=720, h264=True))
    assert captured["format_sort"] == ["vcodec:h264", "res:720"]
    assert captured["format"] == bare._config.video_primary  # selector stays config-driven


def _keys(opts):
    return [pp["key"] for pp in opts["postprocessors"]]


def test_download_adds_tags_and_cover_by_default(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    for profile in (MP3_PROFILE, MP4_PROFILE):
        captured.clear()
        bare._download(profile, "outdir", "name", quality=QualitySelection())
        assert _keys(captured)[-2:] == ["FFmpegMetadata", "EmbedThumbnail"]
        assert captured["writethumbnail"] is True


def test_download_leaves_wav_and_tags_off_untagged(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(WAV_PROFILE, "outdir", "name", quality=QualitySelection())
    assert _keys(captured) == ["FFmpegExtractAudio"]
    assert "writethumbnail" not in captured

    captured.clear()
    bare._download(MP4_PROFILE, "outdir", "name", quality=QualitySelection(tags=False))
    assert _keys(captured) == ["FFmpegVideoConvertor"]
    assert "writethumbnail" not in captured


@pytest.mark.parametrize("tags", [True, False])
def test_the_tags_choice_holds_across_every_ladder_attempt(bare, monkeypatch, tags):
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: True)
    attempts = []

    def forbidden_then_ok(opts=None):
        attempts.append(opts)
        return _FakeYDL(Exception("HTTP Error 403: Forbidden") if len(attempts) < 3 else None)

    monkeypatch.setattr(bare, "_create_ydl", forbidden_then_ok)
    bare.download_audio_mp3("outdir", "name", bitrate=320, tags=tags)
    assert len(attempts) == 3
    for opts in attempts:
        assert ("EmbedThumbnail" in _keys(opts)) is tags
        assert opts.get("writethumbnail", False) is tags
        assert opts["postprocessors"][0]["preferredquality"] == "320"


def _ffmpeg_output_args(pp_class, opts):
    """The extra ffmpeg arguments yt-dlp gives ``pp_class``'s output file (its own lookup)."""
    pp = pp_class(yt_dlp.YoutubeDL({**opts, "quiet": True}))
    return pp._configuration_args("ffmpeg", ["_o1", "_o", ""])


def test_mp4_audio_re_encode_reaches_only_the_merge_and_convert_steps(bare, monkeypatch):
    # A plain list of postprocessor_args goes to every ffmpeg step: the cover would be
    # "converted" to JPEG with -c:v copy, and the tag step would encode the AAC track again.
    captured = {}
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP4_PROFILE, "outdir", "clip", quality=QualitySelection())
    reencode = ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
    for pp_class in (FFmpegMergerPP, FFmpegVideoConvertorPP):
        assert _ffmpeg_output_args(pp_class, captured) == reencode
    for pp_class in (FFmpegThumbnailsConvertorPP, FFmpegMetadataPP, EmbedThumbnailPP):
        assert _ffmpeg_output_args(pp_class, captured) == []
    # A fresh copy per call: yt-dlp must not see (or change) the shared profile's dict.
    assert captured["postprocessor_args"] is not MP4_PROFILE.postprocessor_args


def test_download_pins_ffmpeg_location_when_found(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP4_PROFILE, "outdir", "clip")
    assert captured["ffmpeg_location"] == "/opt/ffmpeg"


def test_download_omits_ffmpeg_location_when_absent(bare, monkeypatch):
    captured = {}
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: None)
    monkeypatch.setattr(bare, "_create_ydl", lambda opts=None: captured.update(opts) or _FakeYDL())
    bare._download(MP4_PROFILE, "outdir", "clip")
    assert "ffmpeg_location" not in captured


def test_download_format_fails_fast_without_ffmpeg(bare, monkeypatch):
    # Availability check passes (offline) but ffmpeg is missing -> clear error
    # before any rate-limit wait or network download.
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: None)
    with pytest.raises(PostProcessError, match="ffmpeg was not found"):
        bare._download_format(MP3_PROFILE, "outdir", "name")


def test_download_format_raises_forbidden_when_ladder_exhausted(bare, monkeypatch):
    # Every attempt (base + each ladder step) 403s -> the exhausted failure must
    # stay a ForbiddenError (typed), so the GUI can offer an engine update.
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: True)
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(Exception("HTTP Error 403: Forbidden"))
    )
    with pytest.raises(ForbiddenError, match="update the download engine"):
        bare._download_format(MP3_PROFILE, "outdir", "name")


def test_download_format_keeps_network_error_typed_without_walking_the_ladder(bare, monkeypatch):
    # Offline is not a 403: fail fast (one attempt, no ladder) and stay a NetworkError —
    # not a bare Exception — so the GUI can report it as a network problem.
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: True)
    attempts = []

    def offline(opts=None):
        attempts.append(opts)
        return _FakeYDL(Exception(_DNS_FAILURE))

    monkeypatch.setattr(bare, "_create_ydl", offline)
    with pytest.raises(NetworkError, match="Check your internet connection"):
        bare._download_format(MP3_PROFILE, "outdir", "name")
    assert len(attempts) == 1


def _ready_for_download(bare, monkeypatch):
    bare._info = {}
    bare._available_formats = {"mp3": True, "wav": True, "mp4": True}
    bare.last_download_time = 0
    bare.min_download_interval = 0
    monkeypatch.setattr(downloader_mod, "find_ffmpeg", lambda: "/opt/ffmpeg")


def test_download_format_raises_typed_error_for_an_unwritable_output_dir(bare, monkeypatch):
    _ready_for_download(bare, monkeypatch)
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: False)
    with pytest.raises(OutputDirectoryError, match="Cannot write to output directory: outdir"):
        bare._download_format(MP3_PROFILE, "outdir", "name")


def test_download_format_raises_typed_error_for_any_other_failure(bare, monkeypatch):
    # A non-403, non-network failure fails fast and keeps the friendly message, but as a
    # YtmdError a library caller can catch, not a bare Exception.
    _ready_for_download(bare, monkeypatch)
    monkeypatch.setattr(bare, "_ensure_output_dir", lambda output_dir: True)
    monkeypatch.setattr(
        bare, "_create_ydl", lambda opts=None: _FakeYDL(RuntimeError("This is a Private video"))
    )
    with pytest.raises(DownloadFailedError) as raised:
        bare._download_format(MP3_PROFILE, "outdir", "name")
    assert isinstance(raised.value, YtmdError)
    assert str(raised.value) == "This video is private and cannot be downloaded."
    assert isinstance(raised.value.__cause__, RuntimeError)


@pytest.mark.parametrize("present", [True, False])
def test_js_runtimes_find_deno_beside_the_interpreter(bare, monkeypatch, tmp_path, present):
    # pip installs Deno (yt-dlp's `deno` extra) into the venv's Scripts (or bin) folder, beside
    # python.exe, which isn't on PATH unless the venv is activated.
    deno = tmp_path / ("deno.exe" if os.name == "nt" else "deno")
    if present:
        deno.write_bytes(b"")
    monkeypatch.setattr(downloader_mod.sys, "executable", str(tmp_path / "python.exe"))
    runtimes = bare._get_js_runtimes()
    expected = os.path.normpath(deno).replace("\\", "/") if present else None
    assert runtimes["deno"] == {"path": expected}
