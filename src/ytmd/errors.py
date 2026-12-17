"""Typed exception hierarchy for ytmd, plus helpers to classify yt-dlp errors.

Replaces the previous stringly-typed handling (``"403" in str(e)``) and the
``_handle_download_error`` dict so the rest of the code can branch on types.
"""

import re
import socket


class YtmdError(Exception):
    """Base class for all ytmd-raised errors."""


class ExtractionError(YtmdError):
    """Failed to extract video info for a non-403 reason (private, unavailable, ...)."""


class ForbiddenError(YtmdError):
    """HTTP 403 / Forbidden (bot-gate). Drives the 403 resilience ladder."""

    status = 403


class FormatUnavailableError(YtmdError):
    """The requested output format is not available for this video."""


class PostProcessError(YtmdError):
    """ffmpeg post-processing failed."""


class OutputDirectoryError(YtmdError):
    """The output directory can't be created or written to."""


class DownloadFailedError(YtmdError):
    """A download failed for a reason none of the other types names. Its message is the
    friendly one; the raw error is its ``__cause__``. (Not yt-dlp's ``DownloadError``.)"""


class NetworkError(YtmdError):
    """The request never reached YouTube (DNS lookup failed, connection refused/reset,
    timeout). A local connectivity problem: retrying once the network is back fixes it;
    no 403 ladder step or engine update can."""


# Substring -> user-friendly message. Order matters (first match wins), matching
# the previous _handle_download_error behavior.
_FRIENDLY_MESSAGES = {
    "Sign in to confirm": "YouTube is requesting verification. Please try again in a few minutes.",
    "Rate limit exceeded": "Too many requests. Please wait before trying again.",
    "Private video": "This video is private and cannot be downloaded.",
    "Video unavailable": "This video is not available for download.",
    "Copyright": "This video is not available due to copyright restrictions.",
}


def friendly_message(error):
    """Map a raw (yt-dlp) error to a user-friendly message, or its ``str()`` if unknown."""
    text = str(error)
    lowered = text.lower()
    for key, message in _FRIENDLY_MESSAGES.items():
        if key.lower() in lowered:
            return message
    return text


def _http_status(error):
    """The HTTP status an exception carries: ``status`` on yt-dlp's ``HTTPError`` (and on
    :class:`ForbiddenError`), ``code`` on urllib's. ``None`` when it has none."""
    for attr in ("status", "code"):
        value = getattr(error, attr, None)
        if isinstance(value, int) and not isinstance(value, bool) and 100 <= value <= 599:
            return value
    return None


def is_forbidden(error):
    """Is this an HTTP 403 / Forbidden? The first HTTP status in the cause chain decides;
    only when no link carries one does the message text ("403", "Forbidden") decide, so a
    404 for a video titled "Error 403" doesn't walk the 403 ladder."""
    for link in _cause_chain(error):
        status = _http_status(link)
        if status is not None:
            return status == 403
    text = str(error)
    return "403" in text or "Forbidden" in text


# Lower-cased message markers of a network-level failure — the fallback for an error
# whose cause chain was lost. The OS's own wording is localized on Windows (e.g.
# WinError 10061), which is why is_network_error checks the chain's types first.
_NETWORK_MARKERS = (
    "getaddrinfo failed",                    # Windows DNS (Errno 11001 / 11002)
    "failed to resolve",                     # urllib3 NameResolutionError
    "temporary failure in name resolution",  # Linux DNS
    "name or service not known",             # Linux DNS
    "nodename nor servname provided",        # macOS DNS
    "network is unreachable",
    "connection refused",
    "connection reset",
    "timed out",
)


def _cause_chain(error, limit=10):
    """``error`` and what it wraps: yt-dlp's ``exc_info`` / ``cause``, then the
    ``__cause__`` / ``__context__`` Python sets on ``raise ... from``."""
    seen = set()
    while isinstance(error, BaseException) and id(error) not in seen and len(seen) < limit:
        seen.add(id(error))
        yield error
        exc_info = getattr(error, "exc_info", None)
        wrapped = exc_info[1] if isinstance(exc_info, tuple) and len(exc_info) > 1 else None
        error = (
            wrapped or getattr(error, "cause", None) or error.__cause__ or error.__context__
        )


def is_network_error(error):
    """Did the request fail before YouTube could answer (DNS, refused/reset connection,
    timeout)? Checks the cause chain's types, then falls back to the message text."""
    if any(
        isinstance(e, (socket.gaierror, ConnectionError, TimeoutError))
        for e in _cause_chain(error)
    ):
        return True
    text = str(error).lower()
    return any(marker in text for marker in _NETWORK_MARKERS)


def network_message(error):
    """User-facing text for an :func:`is_network_error` failure."""
    match = re.search(r"Failed to resolve '([^']+)'", str(error))
    reason = f"the DNS lookup for {match.group(1)} failed" if match else "the connection failed"
    return (
        f"Couldn't reach YouTube — {reason}.\n\n"
        "Check your internet connection (and any VPN, proxy or firewall), then try again."
    )
