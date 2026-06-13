"""Locate the ffmpeg binary.

yt-dlp and pydub both shell out to ffmpeg. ``ffmpeg.exe`` is not committed to the
repo (see .gitignore); this resolves it for both the developer checkout and the
PyInstaller bundle.
"""

import os
import shutil
import sys


def find_ffmpeg() -> str | None:
    """Return an absolute path to a real ffmpeg executable, or ``None`` if none
    is found.

    Resolution order: PyInstaller bundle → anything on PATH → a copy at the repo
    root (developer checkout). Unlike :func:`locate_ffmpeg`, this does **not**
    fall back to the bare executable name — callers use the ``None`` result to
    decide whether ffmpeg is actually present (to fail fast with a clear message,
    or to set yt-dlp's ``ffmpeg_location``).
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

    return None


def locate_ffmpeg() -> str:
    """Return a path to an ffmpeg executable, never ``None``.

    Like :func:`find_ffmpeg`, but as a last resort returns the bare executable
    name and trusts PATH resolution at call time. Prefer :func:`find_ffmpeg`
    when you need to know whether ffmpeg actually exists.
    """
    return find_ffmpeg() or ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")


def configure_ffmpeg():
    """Locate ffmpeg, prepend its directory to PATH, and point pydub at it.

    Call once at process startup (the CLI/GUI entry points do). Centralizes the
    bootstrap that used to live at the top of the GUI module so both front-ends
    (and any future one) share it. Returns the resolved ffmpeg path, or ``None``
    if no ffmpeg binary was found.
    """
    path = find_ffmpeg()
    if not path:
        return None  # nothing to wire up; downloads fail fast with guidance later
    directory = os.path.dirname(path)
    if directory and directory not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = directory + os.pathsep + os.environ.get("PATH", "")
    try:
        from pydub import AudioSegment

        AudioSegment.converter = path
    except Exception:
        pass  # pydub not importable — conversion will error later if used
    return path
