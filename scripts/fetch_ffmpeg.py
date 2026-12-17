"""Fetch an ffmpeg binary for a source install. install.bat runs it.

ffmpeg.exe is intentionally NOT committed to the repo (see .gitignore). This
script provides it for a fresh checkout.

When the app already finds an ffmpeg (on PATH or at the repo root), it does
nothing. Otherwise, on Windows, it downloads gyan.dev's "essentials" build and
extracts ffmpeg.exe to the repo root, where the app
(src/ytmd/postprocess/ffmpeg.py) looks for it. When gyan.dev fails, it takes the
same build from gyan.dev's GitHub mirror. When both fail, it prints the manual
steps and still exits 0: the app starts, and reports the missing ffmpeg itself.

Linux/macOS: install ffmpeg via your package manager and ensure it is on PATH;
the app finds it there.

Usage:  python scripts/fetch_ffmpeg.py
"""

from __future__ import annotations

import io
import json
import os
import sys
import urllib.request
import zipfile
from collections.abc import Callable

GYAN_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
MIRROR_API_URL = "https://api.github.com/repos/GyanD/codexffmpeg/releases/latest"
MIRROR_ASSET_SUFFIX = "essentials_build.zip"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_AGENT = "ytmd-fetch-ffmpeg"
TIMEOUT_SECONDS = 60

Opener = Callable[[str], bytes]


def find_ffmpeg() -> str | None:
    """The app's own lookup (PATH, then the repo root), so both agree on "already there"."""
    try:
        from ytmd.postprocess.ffmpeg import find_ffmpeg as find
    except ImportError:  # run before the package is installed
        sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
        from ytmd.postprocess.ffmpeg import find_ffmpeg as find
    return find()


def download(url: str) -> bytes:
    """GET ``url``; shows a percentage for a large file, since ffmpeg takes a while."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as resp:  # noqa: S310
        total = int(resp.headers.get("Content-Length") or 0)
        chunks, done, shown = [], 0, -1
        while chunk := resp.read(1 << 20):
            chunks.append(chunk)
            done += len(chunk)
            if total > (5 << 20) and done * 10 // total != shown:
                shown = done * 10 // total
                print(f"  {done * 100 // total}%", flush=True)
    return b"".join(chunks)


def mirror_zip_url(opener: Opener) -> str:
    """The essentials ZIP of the mirror's latest release."""
    release = json.loads(opener(MIRROR_API_URL))
    for asset in release.get("assets", []):
        if asset.get("name", "").endswith(MIRROR_ASSET_SUFFIX):
            return asset["browser_download_url"]
    raise ValueError(f"no asset ending in {MIRROR_ASSET_SUFFIX} in the latest release")


def extract_ffmpeg(data: bytes, dest: str) -> None:
    """Write the archive's ``bin/ffmpeg.exe`` to ``dest``, whole or not at all."""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        members = [n for n in zf.namelist() if n.endswith("bin/ffmpeg.exe")]
        if not members:
            raise ValueError("the archive holds no bin/ffmpeg.exe")
        partial = dest + ".part"
        try:
            with zf.open(members[0]) as src, open(partial, "wb") as out:
                out.write(src.read())
            os.replace(partial, dest)
        finally:
            if os.path.exists(partial):
                os.remove(partial)


def manual_steps(folder: str) -> str:
    return (
        "Could not download ffmpeg. The app will still start, but every download needs it:\n"
        "  1. Download ffmpeg-release-essentials.zip from https://www.gyan.dev/ffmpeg/builds/\n"
        "     (or the essentials_build.zip from\n"
        "     https://github.com/GyanD/codexffmpeg/releases/latest).\n"
        f"  2. Open the ZIP and copy bin\\ffmpeg.exe into {folder}\n"
        "Or run install.bat again later."
    )


def fetch_windows(dest: str | None = None, opener: Opener = download) -> int:
    dest = dest or os.path.join(REPO_ROOT, "ffmpeg.exe")
    print("Downloading ffmpeg (about 120 MB)...", flush=True)
    sources: tuple[tuple[str, Callable[[], str]], ...] = (
        ("gyan.dev", lambda: GYAN_URL),
        ("gyan.dev's GitHub mirror", lambda: mirror_zip_url(opener)),
    )
    for name, url_of in sources:
        try:
            url = url_of()
            print(f"  from {name}: {url}", flush=True)
            extract_ffmpeg(opener(url), dest)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
            print(f"  {name} failed: {e}", flush=True)
            continue
        print(f"Wrote {dest}")
        return 0
    print(manual_steps(os.path.dirname(dest)))
    return 0


def main(find: Callable[[], str | None] = find_ffmpeg) -> int:
    found = find()
    if found:
        print(f"ffmpeg found at {found}; nothing to download.")
        return 0
    if os.name == "nt":
        return fetch_windows()
    print(
        "On Linux/macOS install ffmpeg via your package manager, e.g.:\n"
        "  sudo apt install ffmpeg      # Debian/Ubuntu\n"
        "  brew install ffmpeg          # macOS\n"
        "then ensure `ffmpeg` is on PATH."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
