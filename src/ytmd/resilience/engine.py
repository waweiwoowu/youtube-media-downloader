"""Update and inspect the download engine (yt-dlp).

The single most effective 403 fix is an up-to-date yt-dlp — most YouTube 403s are
yt-dlp lagging a player change, fixed upstream within hours/days. This module makes
"update the engine" a one-call action and adds the *intelligence* the auto-update
feature needs: which version is installed, how old it is, whether a newer one exists,
and whether an update is worth recommending.

Pure stdlib (subprocess / urllib / json / datetime) — no new dependencies, no network
at import time, and every network/subprocess call is fail-silent or returns a typed
result so callers never crash on an offline or broken environment. State (channel,
throttle, last-known-good) lives in :mod:`ytmd.resilience.engine_state`; this module
stays stateless.
"""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from datetime import date

# The package we install/upgrade — keep the [default] extra (brotli/certifi/mutagen/…)
# that pyproject depends on; never upgrade a bare ``yt-dlp``.
_PACKAGE = "yt-dlp[default]"
_PYPI_JSON_URL = "https://pypi.org/pypi/yt-dlp/json"
DEFAULT_AGE_THRESHOLD_DAYS = 14
FROZEN_UPDATE_NOTICE = (
    "This standalone build can't update its download engine. "
    "Run the app from source (run_gui.bat) to get engine updates."
)


def can_self_update() -> bool:
    """Whether this runtime can update its own engine.

    A frozen (PyInstaller) build can't: yt-dlp is baked into the bundle, and
    ``sys.executable`` is the app itself rather than a Python that can run pip — running
    ``<app>.exe -m pip …`` would just open another app window.
    """
    return not getattr(sys, "frozen", False)


def current_version() -> str:
    """Return the installed yt-dlp version string (or 'unknown').

    Note: this reflects the *imported* module, which does not change after an in-place
    ``pip install -U`` until the process restarts — see ``_installed_version_fresh``.
    """
    try:
        import yt_dlp

        return yt_dlp.version.__version__
    except Exception:
        return "unknown"


def _parse_calver(version):
    """Extract ``(year, month, day)`` from a yt-dlp calendar version, or ``None``.

    Stable is ``YYYY.MM.DD``; nightly carries a suffix (``YYYY.MM.DD.NNNNNN``). We read
    the leading date and ignore the rest, so both compare correctly by release date.
    """
    if not version:
        return None
    parts = version.split(".")
    if len(parts) < 3:
        return None
    try:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except (ValueError, TypeError):
        return None


def installed_age_days(version=None, today=None):
    """Days since the installed engine was released, or ``None`` if unparseable.

    Offline and cheap (no network). ``version`` defaults to the installed one; ``today``
    (a ``date``) is injectable for tests.
    """
    ymd = _parse_calver(version if version is not None else current_version())
    if ymd is None:
        return None
    try:
        released = date(*ymd)
    except ValueError:
        return None
    return ((today or date.today()) - released).days


def _build_pip_command(channel="stable", proxy=None):
    """Build the pip argv to upgrade the engine (pure; exposed for tests)."""
    cmd = [sys.executable, "-m", "pip", "install", "-U"]
    if channel == "nightly":
        cmd.append("--pre")  # yt-dlp nightly is published as a pre-release
    if proxy:
        cmd += ["--proxy", proxy]
    cmd.append(_PACKAGE)
    return cmd


def _installed_version_fresh(timeout=30):
    """The on-disk yt-dlp version, read in a FRESH process.

    After an in-place ``pip install -U`` the current process still holds the old
    ``yt_dlp`` module, so ``current_version()`` is stale; a child process imports the
    freshly-installed one. Returns ``None`` if the probe fails.
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-c", "import yt_dlp,sys; sys.stdout.write(yt_dlp.version.__version__)"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except Exception:
        return None
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return None


def update_engine(channel="stable", proxy=None, timeout=600):
    """Update yt-dlp to the latest release on ``channel`` in the current environment.

    Returns ``(success: bool, message: str)``. Uses pip against the running interpreter,
    so it works for a venv install (the supported case); a frozen build can't, and gets
    :data:`FROZEN_UPDATE_NOTICE` instead. ``channel`` is ``'stable'`` or ``'nightly'``
    (nightly adds ``--pre``); ``proxy`` reuses the app's proxy when set. Both versions are
    probed in a fresh process: "after" because an importing process still holds the old
    module (so a no-op update is visible, not hidden), and "before" so this never imports
    yt-dlp itself — the launcher must not hold its files open while pip replaces them.
    """
    if not can_self_update():
        return False, FROZEN_UPDATE_NOTICE
    before = _installed_version_fresh() or "unknown"
    cmd = _build_pip_command(channel, proxy)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:  # pip missing, network failure, timeout
        return False, f"Could not run the updater: {e}"
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "pip failed").strip()
        return False, f"Update failed: {detail}"
    after = _installed_version_fresh() or "unknown"
    if before == after:
        return True, f"Download engine already up to date (yt-dlp {after})."
    return True, f"Download engine updated: yt-dlp {before} -> {after}."


def latest_available(timeout=10, proxy=None):
    """Latest stable yt-dlp version on PyPI, or ``None`` if unreachable.

    Fail-silent (returns ``None`` on any network/parse error) so a proactive check never
    blocks or breaks a launch. The nudge only needs "is a newer release out?"; the
    channel governs the *install* command (``--pre``), not this check. Nightly builds are
    pre-releases this can't see, so ``is_update_recommended`` keeps the age heuristic
    for the nightly channel.
    """
    try:
        if proxy:
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy, "https": proxy})
            )
        else:
            opener = urllib.request.build_opener()
        with opener.open(_PYPI_JSON_URL, timeout=timeout) as resp:
            data = json.load(resp)
        return data.get("info", {}).get("version") or None
    except Exception:
        return None


def is_update_recommended(
    installed_version,
    latest_version,
    age_days,
    age_threshold_days=DEFAULT_AGE_THRESHOLD_DAYS,
    channel="stable",
):
    """Pure decision: should we nudge the user to update? Returns ``(bool, reason)``.

    PyPI's answer wins when we have one: a newer release means "update", and the newest
    release already being installed means "don't" — however old that release is, since
    there is nothing newer to get. The age heuristic is the fallback when we can't
    compare: offline (``latest_version`` is ``None``), or on the nightly channel, whose
    newer builds are pre-releases that PyPI's latest *stable* doesn't reveal.
    """
    installed = _parse_calver(installed_version)
    latest = _parse_calver(latest_version)
    if installed and latest:
        if latest > installed:
            return True, f"A newer download engine is available (yt-dlp {latest_version})."
        if channel != "nightly":
            return False, "The download engine is up to date."
    if age_days is not None and age_days >= age_threshold_days:
        return True, f"The download engine is {age_days} days old; an update is recommended."
    return False, "The download engine looks up to date."
