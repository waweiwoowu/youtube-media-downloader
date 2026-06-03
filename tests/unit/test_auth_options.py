"""Regression tests for ``_get_auth_options``.

These assert the *fixed* behavior (0.3): the yt-dlp Python API expects cookies
under the ``cookiesfrombrowser`` key as a tuple ``(browser, profile, keyring,
container)`` — not the CLI-style ``cookies-from-browser`` key with a bare string,
which yt-dlp silently ignores.
"""


def test_cookies_from_browser_is_passed_as_tuple(bare):
    bare.cookies_from_browser = "chrome"
    bare.proxy = None
    opts = bare._get_auth_options()
    assert opts["cookiesfrombrowser"] == ("chrome", None, None, None)
    # The old (ignored) CLI-style key must not be used.
    assert "cookies-from-browser" not in opts


def test_no_cookies_means_no_cookie_option(bare):
    bare.cookies_from_browser = None
    bare.proxy = None
    opts = bare._get_auth_options()
    assert "cookiesfrombrowser" not in opts
    assert "cookies-from-browser" not in opts


def test_proxy_is_passed_through(bare):
    bare.cookies_from_browser = None
    bare.proxy = "socks5://127.0.0.1:1080"
    opts = bare._get_auth_options()
    assert opts["proxy"] == "socks5://127.0.0.1:1080"


def test_browser_like_headers_are_present(bare):
    bare.cookies_from_browser = None
    bare.proxy = None
    opts = bare._get_auth_options()
    assert "User-Agent" in opts["http_headers"]
