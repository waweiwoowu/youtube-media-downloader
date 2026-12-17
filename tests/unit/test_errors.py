"""Tests for errors.friendly_message / is_forbidden (was _handle_download_error + the 403 string check).

Also pins the duplicate-"Video unavailable"-key fix: the value that wins is the
one kept after the redundant entry was removed in Phase 0.
"""

import io
import urllib.error

import pytest
from yt_dlp.networking import Response
from yt_dlp.networking.exceptions import HTTPError, TransportError
from yt_dlp.utils import DownloadError, ExtractorError

from ytmd.errors import (
    DownloadFailedError,
    ForbiddenError,
    OutputDirectoryError,
    YtmdError,
    friendly_message,
    is_forbidden,
    is_network_error,
    network_message,
)

# What yt-dlp raised in a real offline run (Windows, DNS down).
_DNS_FAILURE = (
    "ERROR: [youtube] rsNhWkC4neE: Unable to download API page: HTTPSConnection("
    "host='www.youtube.com', port=443): Failed to resolve 'www.youtube.com' "
    "([Errno 11001] getaddrinfo failed)"
)


@pytest.mark.parametrize(
    "err,expected",
    [
        (
            "HTTP Error 403: Sign in to confirm you're not a bot",
            "YouTube is requesting verification. Please try again in a few minutes.",
        ),
        (
            "Rate limit exceeded, try later",
            "Too many requests. Please wait before trying again.",
        ),
        (
            "This is a Private video",
            "This video is private and cannot be downloaded.",
        ),
        (
            "Copyright claim on this content",
            "This video is not available due to copyright restrictions.",
        ),
        (
            "Video unavailable",
            "This video is not available for download.",
        ),
    ],
)
def test_known_errors_mapped_to_friendly_message(err, expected):
    assert friendly_message(Exception(err)) == expected


def test_unknown_error_returned_verbatim():
    assert friendly_message(Exception("a totally novel failure")) == "a totally novel failure"


@pytest.mark.parametrize(
    "err,forbidden",
    [
        ("HTTP Error 403: Forbidden", True),
        ("urllib.error.HTTPError 403", True),
        ("Access Forbidden by server", True),
        ("Private video", False),
        ("some other error", False),
    ],
)
def test_is_forbidden_detects_403(err, forbidden):
    # No HTTP status anywhere in the chain: the message text decides, as before.
    assert is_forbidden(Exception(err)) is forbidden


def _yt_dlp_http_failure(status, reason, message):
    """What yt-dlp raises for an HTTP failure: DownloadError -> ExtractorError -> HTTPError."""
    response = Response(io.BytesIO(b""), "https://www.youtube.com/", {}, status=status, reason=reason)
    cause = ExtractorError(message, cause=HTTPError(response))
    return DownloadError(f"ERROR: {cause}", (ExtractorError, cause, None))


def test_is_forbidden_reads_the_http_status_of_a_403():
    error = _yt_dlp_http_failure(403, "Forbidden", "Unable to download webpage")
    assert is_forbidden(error) is True


def test_is_forbidden_ignores_403_in_the_text_of_another_http_status():
    # A 404 whose message happens to say "403" (here, a video titled "Error 403").
    error = _yt_dlp_http_failure(404, "Not Found", "Unable to download 'Error 403 explained'")
    assert "403" in str(error)
    assert is_forbidden(error) is False


def test_is_forbidden_ignores_forbidden_in_the_text_of_another_http_status():
    error = _yt_dlp_http_failure(429, "Too Many Requests", "Forbidden fruit: the movie")
    assert is_forbidden(error) is False


@pytest.mark.parametrize("code,forbidden", [(403, True), (404, False)])
def test_is_forbidden_reads_the_code_of_a_urllib_http_error(code, forbidden):
    error = urllib.error.HTTPError("https://www.youtube.com/", code, "reason", None, None)
    try:
        raise RuntimeError("download failed") from error
    except RuntimeError as wrapped:
        assert is_forbidden(wrapped) is forbidden


def test_is_forbidden_recognises_a_forbidden_error():
    assert is_forbidden(ForbiddenError("blocked")) is True


@pytest.mark.parametrize(
    "err",
    [
        _DNS_FAILURE,
        "[Errno -3] Temporary failure in name resolution",
        "[Errno 111] Connection refused",
        "Read timed out. (read timeout=20.0)",
    ],
)
def test_is_network_error_detects_unreachable_messages(err):
    assert is_network_error(Exception(err)) is True


@pytest.mark.parametrize("err", ["HTTP Error 403: Forbidden", "Private video", "disk full"])
def test_is_network_error_ignores_non_network_failures(err):
    assert is_network_error(Exception(err)) is False


def test_is_network_error_follows_yt_dlp_cause_chain():
    # Windows localizes the OS message (here zh-TW for WinError 10061), so no English
    # marker survives — the ConnectionRefusedError at the root of the chain still counts.
    root = ConnectionRefusedError(10061, "無法連線，因為目標電腦拒絕連線。")
    transport = TransportError(cause=root)
    error = DownloadError("ERROR: [youtube] abc: 無法連線", (TransportError, transport, None))
    assert is_network_error(error) is True


def test_network_message_names_the_host_that_failed_to_resolve():
    message = network_message(Exception(_DNS_FAILURE))
    assert "DNS lookup for www.youtube.com failed" in message
    assert "Check your internet connection" in message
    assert "connection failed" in network_message(Exception("Connection refused"))


@pytest.mark.parametrize("error_type", [OutputDirectoryError, DownloadFailedError])
def test_download_failures_are_ytmd_errors(error_type):
    assert issubclass(error_type, YtmdError)
