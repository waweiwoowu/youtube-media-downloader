"""Tests for errors.friendly_message / is_forbidden (was _handle_download_error + the 403 string check).

Also pins the duplicate-"Video unavailable"-key fix: the value that wins is the
one kept after the redundant entry was removed in Phase 0.
"""

import pytest

from ytmd.errors import friendly_message, is_forbidden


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
    assert is_forbidden(Exception(err)) is forbidden
