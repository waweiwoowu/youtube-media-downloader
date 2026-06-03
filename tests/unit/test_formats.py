"""Characterization tests for ``_get_available_formats`` (current behavior)."""


def test_progressive_stream_enables_all_formats(bare):
    bare.info = {"formats": [{"vcodec": "avc1", "acodec": "mp4a"}]}
    assert bare._get_available_formats() == {"mp4": True, "mp3": True, "wav": True}


def test_audio_only_disables_mp4_but_enables_audio(bare):
    bare.info = {"formats": [{"vcodec": "none", "acodec": "mp4a"}]}
    available = bare._get_available_formats()
    assert available["mp4"] is False
    assert available["mp3"] is True
    assert available["wav"] is True


def test_empty_info_disables_everything(bare):
    bare.info = {}
    assert bare._get_available_formats() == {"mp4": False, "mp3": False, "wav": False}


def test_broken_info_falls_back_to_all_available(bare):
    # self.info is None -> None.get(...) raises -> except branch defaults to all True.
    bare.info = None
    assert bare._get_available_formats() == {"mp4": True, "mp3": True, "wav": True}
