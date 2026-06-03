"""Locate the ffmpeg binary.

Interim home for ffmpeg discovery. Phase 2.5 of the refactor plan folds this
into ``postprocess/ffmpeg.py``; for now it exists so the GUI keeps finding
ffmpeg after the move into the ``ytmd`` package (``__file__`` no longer points
at the repo root, and ``ffmpeg.exe`` is no longer committed to the repo).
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

    # 3. A copy at the repo root (developer checkout). src/ytmd/_ffmpeg.py -> root.
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidate = os.path.join(repo_root, exe)
    if os.path.exists(candidate):
        return candidate

    # 4. Last resort: trust PATH resolution at call time.
    return exe
