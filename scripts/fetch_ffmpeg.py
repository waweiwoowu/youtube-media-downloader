"""Fetch an ffmpeg binary for local development / packaging.

ffmpeg.exe is intentionally NOT committed to the repo (see .gitignore). This
script provides it for a fresh checkout.

Windows: downloads a static ffmpeg build and extracts ffmpeg.exe to the repo
root, where the app (src/ytmd/postprocess/ffmpeg.py) and the PyInstaller build look for it.

Linux/macOS: install ffmpeg via your package manager and ensure it is on PATH;
the app finds it there.

Usage:  python scripts/fetch_ffmpeg.py
"""

import io
import os
import sys
import urllib.request
import zipfile

GYAN_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fetch_windows() -> int:
    dest = os.path.join(REPO_ROOT, "ffmpeg.exe")
    if os.path.exists(dest):
        print(f"ffmpeg.exe already present at {dest}")
        return 0
    print(f"Downloading {GYAN_URL} ...")
    with urllib.request.urlopen(GYAN_URL) as resp:  # noqa: S310 (trusted, documented URL)
        data = resp.read()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        members = [n for n in zf.namelist() if n.endswith("bin/ffmpeg.exe")]
        if not members:
            print("ERROR: ffmpeg.exe not found in the downloaded archive", file=sys.stderr)
            return 1
        with zf.open(members[0]) as src, open(dest, "wb") as out:
            out.write(src.read())
    print(f"Wrote {dest}")
    return 0


def main() -> int:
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
