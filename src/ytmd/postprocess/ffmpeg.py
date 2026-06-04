"""Locate the ffmpeg binary.

yt-dlp and pydub both shell out to ffmpeg. ``ffmpeg.exe`` is not committed to the
repo (see .gitignore); this resolves it for both the developer checkout and the
PyInstaller bundle.
"""

import os
import shutil
import sys


def locate_ffmpeg() -> str:
    """Return a path to an ffmpeg executable.

    Resolution order: PyInstaller bundle → anything on PATH → a copy at the repo
    root (developer checkout) → the bare executable name as a last-resort PATH
    fallback.
    """
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"

    # 1. PyInstaller one-file / one-dir bundle.
    if getattr(sys, "frozen", False):
        for base in (getattr(sys, "_MEIPASS", None), os.path.dirname(sys.executable)):
            if base:
                candidate = os.path.join(base, exe)
                if os.path.exists(candidate):
                    return candidate

    # 2. Anything already on PATH. (On Windows shutil.which also searches the
    # current directory and may return a relative path — resolve to absolute so
    # it survives a later os.chdir.)
    found = shutil.which("ffmpeg")
    if found:
        return os.path.abspath(found)

    # 3. A copy at the repo root (developer checkout). src/ytmd/postprocess/ffmpeg.py -> root.
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    )
    candidate = os.path.join(repo_root, exe)
    if os.path.exists(candidate):
        return candidate

    # 4. Last resort: trust PATH resolution at call time.
    return exe
