"""Tests for scripts/fetch_ffmpeg.py, which install.bat runs to fetch ffmpeg.

The script lives outside the package, so it is loaded by path (and registered in the planner's
TEST_INPUTS). Every download goes through a fake opener: no test reaches the network.
"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
import urllib.error
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "fetch_ffmpeg.py"
MIRROR_ZIP = "https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip"


def _load_script():
    spec = importlib.util.spec_from_file_location("fetch_ffmpeg", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ff = _load_script()


def _zip(members):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buffer.getvalue()


FFMPEG_ZIP = _zip({"ffmpeg-9.1-essentials_build/bin/ffmpeg.exe": b"MZ ffmpeg"})
MIRROR_JSON = json.dumps({
    "tag_name": "9.1",
    "assets": [
        {"name": "ffmpeg-9.1-essentials_build.7z", "browser_download_url": MIRROR_ZIP[:-4] + ".7z"},
        {"name": "ffmpeg-9.1-essentials_build.zip", "browser_download_url": MIRROR_ZIP},
    ],
}).encode()


def _http_error(url, code=503):
    return urllib.error.HTTPError(url, code, "Service Unavailable", None, None)


class _Opener:
    """Answers each URL from a table: bytes are returned, an exception is raised."""

    def __init__(self, answers):
        self.answers = answers
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        answer = self.answers[url]
        if isinstance(answer, BaseException):
            raise answer
        return answer


def test_main_skips_the_download_when_ffmpeg_is_found(monkeypatch, capsys):
    monkeypatch.setattr(ff, "fetch_windows", lambda *a, **k: pytest.fail("downloaded anyway"))
    assert ff.main(find=lambda: r"C:\tools\ffmpeg.exe") == 0
    assert r"C:\tools\ffmpeg.exe" in capsys.readouterr().out


def test_fetch_takes_ffmpeg_from_gyan_dev(tmp_path, capsys):
    dest = tmp_path / "ffmpeg.exe"
    opener = _Opener({ff.GYAN_URL: FFMPEG_ZIP})
    assert ff.fetch_windows(str(dest), opener=opener) == 0
    assert dest.read_bytes() == b"MZ ffmpeg"
    assert opener.urls == [ff.GYAN_URL]
    assert "Downloading ffmpeg (about 120 MB)" in capsys.readouterr().out


def test_fetch_falls_back_to_the_github_mirror_after_a_gyan_dev_error(tmp_path, capsys):
    dest = tmp_path / "ffmpeg.exe"
    opener = _Opener({
        ff.GYAN_URL: _http_error(ff.GYAN_URL),
        ff.MIRROR_API_URL: MIRROR_JSON,
        MIRROR_ZIP: FFMPEG_ZIP,
    })
    assert ff.fetch_windows(str(dest), opener=opener) == 0
    assert dest.read_bytes() == b"MZ ffmpeg"
    assert opener.urls == [ff.GYAN_URL, ff.MIRROR_API_URL, MIRROR_ZIP]
    assert "503" in capsys.readouterr().out


def test_fetch_tries_the_mirror_when_gyan_dev_sends_no_ffmpeg(tmp_path):
    dest = tmp_path / "ffmpeg.exe"
    opener = _Opener({
        ff.GYAN_URL: _zip({"readme.txt": b"no binary here"}),
        ff.MIRROR_API_URL: MIRROR_JSON,
        MIRROR_ZIP: FFMPEG_ZIP,
    })
    assert ff.fetch_windows(str(dest), opener=opener) == 0
    assert dest.read_bytes() == b"MZ ffmpeg"


def test_fetch_prints_the_manual_steps_when_both_fail(tmp_path, capsys):
    dest = tmp_path / "ffmpeg.exe"
    opener = _Opener({
        ff.GYAN_URL: _http_error(ff.GYAN_URL),
        ff.MIRROR_API_URL: urllib.error.URLError("getaddrinfo failed"),
    })
    # 0, not an error: install.bat goes on, and the app reports the missing ffmpeg itself.
    assert ff.fetch_windows(str(dest), opener=opener) == 0
    assert not dest.exists()
    assert not list(tmp_path.iterdir())  # no partial file left behind
    out = capsys.readouterr().out
    assert "Could not download ffmpeg" in out
    assert "https://www.gyan.dev/ffmpeg/builds/" in out
    assert str(tmp_path) in out  # where to put ffmpeg.exe


def test_fetch_fails_over_when_the_mirror_has_no_zip_asset(tmp_path, capsys):
    dest = tmp_path / "ffmpeg.exe"
    opener = _Opener({
        ff.GYAN_URL: _http_error(ff.GYAN_URL),
        ff.MIRROR_API_URL: json.dumps({"assets": []}).encode(),
    })
    assert ff.fetch_windows(str(dest), opener=opener) == 0
    assert not dest.exists()
    assert "Could not download ffmpeg" in capsys.readouterr().out
