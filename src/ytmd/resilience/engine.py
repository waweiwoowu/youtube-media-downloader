"""Update the download engine (yt-dlp).

The single most effective 403 fix is an up-to-date yt-dlp — most YouTube 403s are
yt-dlp lagging a player change, fixed upstream within hours/days. This makes
"update the engine" a one-command / one-click action.
"""

import subprocess
import sys


def current_version():
    """Return the installed yt-dlp version string (or 'unknown')."""
    try:
        import yt_dlp

        return yt_dlp.version.__version__
    except Exception:
        return "unknown"


def update_engine(timeout=600):
    """Update yt-dlp to the latest release in the current environment.

    Returns ``(success: bool, message: str)``. Uses pip against the running
    interpreter so it works for both a venv install and a frozen environment that
    still has pip.
    """
    cmd = [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:  # pip missing (e.g. frozen exe), network failure, timeout
        return False, f"Could not run the updater: {e}"
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "pip failed").strip()
        return False, f"Update failed: {detail}"
    return True, f"Download engine updated. yt-dlp is now at {current_version()}."
