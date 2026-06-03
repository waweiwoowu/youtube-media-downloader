"""Characterization tests for ``_handle_download_error`` (current behavior).

These also pin the fix for the duplicate ``"Video unavailable"`` dict key: the
value that currently wins (``"...not available for download."``) is the one kept
after the redundant entry is removed, so behavior is unchanged.
"""

import pytest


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
def test_known_errors_mapped_to_friendly_message(bare, err, expected):
    assert bare._handle_download_error(Exception(err)) == expected


def test_unknown_error_returned_verbatim(bare):
    assert bare._handle_download_error(Exception("a totally novel failure")) == (
        "a totally novel failure"
    )
