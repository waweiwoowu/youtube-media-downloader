"""Typed exception hierarchy for ytmd, plus helpers to classify yt-dlp errors.

Replaces the previous stringly-typed handling (``"403" in str(e)``) and the
``_handle_download_error`` dict so the rest of the code can branch on types.
"""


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
    """ffmpeg / pydub post-processing failed."""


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


def is_forbidden(error):
    """Heuristic: does this error look like an HTTP 403 / Forbidden?"""
    text = str(error)
    return "403" in text or "Forbidden" in text
