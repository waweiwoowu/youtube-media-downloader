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
import re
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


def latest_release(timeout=10, proxy=None):
    """Latest stable yt-dlp on PyPI as ``(version, requires_python)``, or ``(None, None)``.

    ``requires_python`` is the release's declared Python requirement (``info.requires_python``,
    e.g. ``">=3.11"``), or ``None`` when PyPI gives none. Both come from the same answer.
    Fail-silent (``(None, None)`` on any network/parse error) so a proactive check never
    blocks or breaks a launch. The nudge only needs "is a newer release out, and can this
    Python install it?"; the channel governs the *install* command (``--pre``), not this
    check. Nightly builds are pre-releases this can't see, so ``is_update_recommended``
    keeps the age heuristic for the nightly channel.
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
        info = data.get("info", {})
        return (info.get("version") or None, info.get("requires_python") or None)
    except Exception:
        return None, None


def latest_available(timeout=10, proxy=None):
    """Latest stable yt-dlp version on PyPI, or ``None`` if unreachable (see
    :func:`latest_release`, which also gives its Python requirement)."""
    return latest_release(timeout=timeout, proxy=proxy)[0]


# One clause of a ``requires_python`` spec that we understand: ``>=X[.Y[.Z]]`` or ``<X[.Y[.Z]]``.
_PY_CLAUSE = re.compile(r"^(>=|<)\s*(\d+(?:\.\d+){0,2})$")


def _python_clauses(spec):
    """Parse ``spec`` into ``[(op, (major, ...)), ...]``, or ``None`` if any clause is
    something else (or there is no ``>=`` clause)."""
    if not isinstance(spec, str) or not spec.strip():
        return None
    clauses = []
    for raw in spec.split(","):
        m = _PY_CLAUSE.match(raw.strip())
        if not m:
            return None
        clauses.append((m.group(1), tuple(int(n) for n in m.group(2).split("."))))
    if not any(op == ">=" for op, _ in clauses):
        return None
    return clauses


def python_satisfies(spec, version_info=None):
    """Does this Python (``version_info``, default ``sys.version_info``) meet ``spec``?

    Understands what yt-dlp publishes: ``>=X.Y``, optionally with more comma-separated
    ``>=`` / ``<`` clauses. Returns ``True`` / ``False``, or ``None`` for anything else
    (empty, missing, another operator), which callers treat as "assume yes": the same
    fail-open rule as an offline check.
    """
    clauses = _python_clauses(spec)
    if clauses is None:
        return None
    vi = tuple(version_info if version_info is not None else sys.version_info)
    for op, bound in clauses:
        mine = vi[: len(bound)]
        if op == ">=" and not mine >= bound:
            return False
        if op == "<" and not mine < bound:
            return False
    return True


def python_too_old_message(latest_version, requires_python, version_info=None):
    """The notice shown instead of an update offer when ``latest_version`` needs a newer
    Python than this one."""
    vi = tuple(version_info if version_info is not None else sys.version_info)
    clauses = _python_clauses(requires_python) or []
    floors = [b for op, b in clauses if op == ">="]
    need = f"Python {'.'.join(map(str, max(floors)))}+" if floors else f"Python {requires_python}"
    this = ".".join(map(str, vi[:3]))
    return (
        f"A newer engine ({latest_version}) needs {need}; this is Python {this}. "
        "Install a newer Python, then run install.bat again and answer Y to rebuild the "
        "environment."
    )


def python_blocks_update(installed_version, latest_version, python_ok):
    """Pure: ``True`` when newer engines exist that this Python can't install.

    ``python_ok`` is :func:`python_satisfies` for the newest release. ``False`` blocks the
    update unless the installed engine is already that release (nothing to install
    anyway); ``None`` (unknown) never blocks, so the check fails open.
    """
    if python_ok is not False:
        return False
    installed = _parse_calver(installed_version)
    latest = _parse_calver(latest_version)
    return not (installed and latest and latest <= installed)


def is_update_recommended(
    installed_version,
    latest_version,
    age_days,
    age_threshold_days=DEFAULT_AGE_THRESHOLD_DAYS,
    channel="stable",
    python_ok=None,
):
    """Pure decision: should we nudge the user to update? Returns ``(bool, reason)``.

    ``python_ok`` is whether this Python can install the newest release
    (:func:`python_satisfies`); ``False`` means no update is recommended however old the
    engine is, since pip would find nothing newer to install. ``None`` (unknown) changes
    nothing.

    PyPI's answer wins when we have one: a newer release means "update", and the newest
    release already being installed means "don't" — however old that release is, since
    there is nothing newer to get. The age heuristic is the fallback when we can't
    compare: offline (``latest_version`` is ``None``), or on the nightly channel, whose
    newer builds are pre-releases that PyPI's latest *stable* doesn't reveal.
    """
    if python_blocks_update(installed_version, latest_version, python_ok):
        return False, "Newer download engines need a newer Python."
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
