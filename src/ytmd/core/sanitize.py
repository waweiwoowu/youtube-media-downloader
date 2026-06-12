"""Filename sanitization (pure)."""

import re


def sanitize_title(title):
    """Make a title safe as a filename.

    Replaces only the filesystem-illegal characters (``\\ / * ? : " < > |``) with
    underscores — Unicode is preserved — and caps the length at 100 characters.
    """
    title = re.sub(r'[\\/*?:"<>|]', "_", title)
    return title[:100]
