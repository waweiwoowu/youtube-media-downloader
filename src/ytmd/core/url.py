"""YouTube URL normalization (pure — no network, no state)."""

from urllib.parse import parse_qs, urlparse


def process_playlist_url(url):
    """Reduce a playlist *watch* URL to the bare single-video URL.

    A URL like ``.../watch?v=ID&list=PL...`` is stripped to ``.../watch?v=ID``
    so a playlist link downloads just the one video. Anything else (including
    short ``youtu.be`` links and non-YouTube URLs) is returned unchanged. Parsing
    failures fall back to the original URL.
    """
    try:
        parsed_url = urlparse(url)
        if "youtube.com" in parsed_url.netloc and "watch" in parsed_url.path:
            query_params = parse_qs(parsed_url.query)
            if "v" in query_params and "list" in query_params:
                video_id = query_params["v"][0]
                return f"https://www.youtube.com/watch?v={video_id}"
        return url
    except Exception:
        return url  # Return original URL if parsing fails
