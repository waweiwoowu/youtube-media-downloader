"""Locate the ffmpeg binary.

yt-dlp and the MP3 -> WAV conversion both shell out to ffmpeg. ``ffmpeg.exe`` is not committed to the
repo (see .gitignore); this finds it on PATH or at the root of the checkout.
"""

import os
import shutil


def find_ffmpeg() -> str | None:
    """Return an absolute path to a real ffmpeg executable, or ``None`` if none
    is found.

    Resolution order: anything on PATH → a copy at the repo root, where
    ``scripts/fetch_ffmpeg.py`` puts it. Unlike :func:`locate_ffmpeg`, this does
    **not** fall back to the bare executable name — callers use the ``None`` result
    to decide whether ffmpeg is actually present (to fail fast with a clear message,
    or to set yt-dlp's ``ffmpeg_location``).
    """
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"

    # 1. Anything already on PATH. (On Windows shutil.which also searches the
    # current directory and may return a relative path — resolve to absolute so
    # it survives a later os.chdir.)
    found = shutil.which("ffmpeg")
    if found:
        return os.path.abspath(found)

    # 2. A copy at the repo root. src/ytmd/postprocess/ffmpeg.py -> root.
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
    """Locate ffmpeg and prepend its directory to PATH.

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
    return path
