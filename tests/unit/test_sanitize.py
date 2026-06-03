"""Characterization tests for ``_sanitize_title`` (current behavior)."""

import pytest


@pytest.mark.parametrize(
    "raw,expected",
    [
        (r'a/b\c:d*e?f"g<h>i|j', "a_b_c_d_e_f_g_h_i_j"),  # all filesystem-illegal chars
        ("clean title", "clean title"),                  # untouched
    ],
)
def test_illegal_filesystem_chars_replaced_with_underscore(bare, raw, expected):
    assert bare._sanitize_title(raw) == expected


def test_unicode_is_preserved(bare):
    title = "日本語タイトル 🎵 café"
    assert bare._sanitize_title(title) == title


def test_title_length_capped_at_100(bare):
    assert len(bare._sanitize_title("x" * 250)) == 100
