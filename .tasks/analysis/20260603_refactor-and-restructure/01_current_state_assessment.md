# 01 — Current state assessment

An honest read of the code as it stands today. References are `file:line`. Nothing here was changed.

The repo is two Python modules plus Windows tooling:

```
youtube_downloader.py   635 lines  — YouTubeMediaDownloader (the core library / god class)
youtube_gui.py          279 lines  — Tkinter GUI, imports the core
install.bat build.bat run_gui.bat  — venv + PyInstaller + launch
requirements.txt                   — UTF-16 pip-freeze dump (20 pinned deps)
ffmpeg.exe              422 KB      — committed binary
youtube_style_icon.ico             — app icon
README.md CHANGELOG.md .gitignore
```

---

## 1. The god class

`YouTubeMediaDownloader` ([youtube_downloader.py:12](../../../youtube_downloader.py#L12)) is a single 600-line class that owns, in one place, every responsibility in the program:

| Responsibility | Methods |
|----------------|---------|
| Logging setup | `__init__` calls `logging.basicConfig` ([:32](../../../youtube_downloader.py#L32)) |
| URL normalization | `_process_playlist_url` ([:81](../../../youtube_downloader.py#L81)) |
| Info extraction + 403 recovery | `__init__` ([:51-73](../../../youtube_downloader.py#L51-L73)), `_extract_info` ([:117](../../../youtube_downloader.py#L117)) |
| HTTP headers / UA rotation | `USER_AGENTS` ([:17](../../../youtube_downloader.py#L17)), `_get_headers` ([:136](../../../youtube_downloader.py#L136)) |
| JS-runtime detection | `_get_js_runtimes` ([:156](../../../youtube_downloader.py#L156)) |
| Auth/proxy options | `_get_auth_options` ([:183](../../../youtube_downloader.py#L183)) |
| Browser discovery + fallback | `_get_available_browsers` ([:277](../../../youtube_downloader.py#L277)), `_try_alternative_browsers` ([:310](../../../youtube_downloader.py#L310)) |
| Format detection | `_get_available_formats` ([:236](../../../youtube_downloader.py#L236)), `_log_available_audio_formats` ([:249](../../../youtube_downloader.py#L249)) |
| Rate limiting | `_wait_for_rate_limit` ([:216](../../../youtube_downloader.py#L216)) |
| Output dir handling | `_ensure_output_dir` ([:224](../../../youtube_downloader.py#L224)) |
| Download (3 public + 3 internal) | `download_audio_mp3/wav`, `download_video_mp4` + `_download_*_internal` |
| 403 retry orchestration | `_retry_download_with_alternatives` ([:343](../../../youtube_downloader.py#L343)), `_download_with_strategy` ([:393](../../../youtube_downloader.py#L393)) |
| Audio conversion | `convert_mp3_to_wav` ([:612](../../../youtube_downloader.py#L612)) |

These are at least six distinct concerns (URL, extraction, format policy, networking/auth, download, post-processing) that should be separate units. The class can't be unit-tested in pieces because constructing it does network I/O in `__init__` ([:53](../../../youtube_downloader.py#L53)).

---

## 2. Structural smells

### 2.1 Six near-duplicate download methods

`download_audio_mp3` ([:493](../../../youtube_downloader.py#L493)), `download_audio_wav` ([:539](../../../youtube_downloader.py#L539)), and `download_video_mp4` ([:573](../../../youtube_downloader.py#L573)) are the same shape pasted three times:

```
check available_formats → _wait_for_rate_limit → _ensure_output_dir
→ build ydl_opts → try: _create_ydl().download() → except: if 403 → _retry_with_alternatives
```

Then `_download_audio_mp3_internal` ([:425](../../../youtube_downloader.py#L425)), `_download_audio_wav_internal` ([:446](../../../youtube_downloader.py#L446)), and `_download_video_mp4_internal` ([:467](../../../youtube_downloader.py#L467)) duplicate the *same* bodies again, minus the wrapper logic. The only real differences are the **format string** and the **post-processor** — both of which are pure data. This is the single clearest collapse: one `_download(format_spec, postprocessors, ext)` driven by a small per-format table (see `02 §3.2`).

### 2.2 Construction does work

`__init__` extracts video info eagerly ([:53](../../../youtube_downloader.py#L53)) and runs the entire 403-recovery cascade inline ([:55-73](../../../youtube_downloader.py#L55-L73)). You cannot create the object without hitting the network, which makes it impossible to test format selection, header building, or URL parsing in isolation, and means GUI construction and network failure are tangled.

### 2.3 String-matching on exceptions

403 detection is `"403" in str(e) or "Forbidden" in str(e)` ([:58](../../../youtube_downloader.py#L58), [:533](../../../youtube_downloader.py#L533), [:567](../../../youtube_downloader.py#L567), [:606](../../../youtube_downloader.py#L606)) and the user-facing mapper ([:95-108](../../../youtube_downloader.py#L95-L108)) does `key.lower() in str(error).lower()`. Stringly-typed error handling is fragile — yt-dlp raises typed exceptions (`yt_dlp.utils.DownloadError`, `ExtractorError`, `HTTPError`) that carry status codes. A typed error layer (`02 §3.4`) would be both more reliable and testable.

### 2.4 Library configures global logging

`__init__` calls `logging.basicConfig(level=logging.DEBUG, ...)` ([:32](../../../youtube_downloader.py#L32)) on **every instantiation**. A library must never call `basicConfig` — it mutates the **root logger** for the whole process, forces DEBUG globally, and re-runs each time a downloader is built. Logging configuration belongs to the application entry point (GUI / CLI), and the library should only ever do `logging.getLogger(__name__)`.

---

## 3. Latent bugs (the structure hides these)

### 3.1 `cookies-from-browser` is set under the wrong key → silently ignored

`_get_auth_options` ([:189-190](../../../youtube_downloader.py#L189-L190)) does:

```python
if self.cookies_from_browser:
    base_opts['cookies-from-browser'] = self.cookies_from_browser   # e.g. 'chrome'
```

The yt-dlp **Python API** key is `cookiesfrombrowser` and it expects a **tuple** `(browser, profile, keyring, container)` — e.g. `('chrome', None, None, None)` — *not* the hyphenated CLI flag name with a bare string. yt-dlp ignores unknown params, so this option **does nothing**. Consequences:

- `_try_alternative_browsers` ([:310](../../../youtube_downloader.py#L310)) and the `different_browser`/`no_cookies` retry strategies ([:356-357](../../../youtube_downloader.py#L356-L357)) are **no-ops** — they appear to switch cookie sources but never actually pass cookies to yt-dlp.
- Cookies are one of the **most effective** real 403 mitigations (an authenticated session sidesteps a lot of bot-gating), and this path has been inert the whole time.

> Verify against the installed `yt-dlp` (2025.12.8) before "fixing forward," but this is almost certainly a real silent no-op — the correct form is `'cookiesfrombrowser': (browser, None, None, None)`.

### 3.2 `use_incognito` is dead

`use_incognito` is a constructor param ([:30](../../../youtube_downloader.py#L30)), stored ([:38](../../../youtube_downloader.py#L38)), passed by the GUI as `True` ([youtube_gui.py:135](../../../youtube_gui.py#L135)), and threaded through `_download_with_strategy` ([:403-404](../../../youtube_downloader.py#L403-L404)) and the `incognito_mode` strategy ([:358](../../../youtube_downloader.py#L358)) — but it is **never read** to change any behavior. It's a flag that does nothing, which is worse than no flag because it implies a capability that isn't there.

### 3.3 Per-call instance mutation is not thread-safe

`_download_with_strategy` ([:393-423](../../../youtube_downloader.py#L393-L423)) temporarily overwrites `self.cookies_from_browser`, `self.use_incognito`, `self.proxy`, and `self.ydl_opts_auth`, then restores them in a `finally`. The GUI runs downloads on background threads ([youtube_gui.py:195](../../../youtube_gui.py#L195)), and a single downloader instance is reused across the session ([youtube_gui.py:131](../../../youtube_gui.py#L131)). Mutating shared instance state mid-download is a latent race. Strategies should be **pure** — each builds its own options dict and passes it down, mutating nothing on `self`.

### 3.4 Smaller correctness nits

- `_handle_download_error` ([:97-104](../../../youtube_downloader.py#L97-L104)) defines `"Video unavailable"` **twice** in the same dict literal — the second silently shadows the first.
- `download_audio_wav` ([:539](../../../youtube_downloader.py#L539)) downloads audio directly, while the GUI's mp3+wav path instead converts mp3→wav via `convert_mp3_to_wav` ([:612](../../../youtube_downloader.py#L612)). Two routes to a WAV with different quality characteristics; the redundancy should be a deliberate choice, not an accident.
- `_get_available_formats` ([:236](../../../youtube_downloader.py#L236)) defaults to "all available" on any exception ([:247](../../../youtube_downloader.py#L247)), so the format-availability check can pass for a video that can't actually produce that format.

---

## 4. Packaging & hygiene

- **No package.** Two top-level modules imported by name (`from youtube_downloader import ...`). No `src/`, no `__init__.py`, no `pyproject.toml`. Not installable, not importable as `ytmd`, no console-script entry point.
- **`requirements.txt` is a UTF-16 `pip freeze`.** It opens as `��a l t g r a p h ...` — UTF-16-LE with BOM, the default when `pip freeze > requirements.txt` is run in PowerShell. It pins 20 packages including transitive deps (`certifi`, `idna`, `urllib3`, `pefile`, `pywin32-ctypes`, `altgraph`) and build-only tools (`pyinstaller`, `pyinstaller-hooks-contrib`). Meanwhile the README ([README.md:104-107](../../../README.md#L104-L107)) claims the file is just `yt-dlp>=2023.7.6` + `pydub>=0.25.1`. The real and documented dependency sets have **drifted completely**.
- **`ffmpeg.exe` (422 KB) is committed.** Binaries don't belong in git (bloats history, platform-locked, licensing). It should be fetched by the install script or bundled only at build time. (422 KB is also far smaller than a full ffmpeg — worth confirming it's the real binary and not a stub before relying on it.)
- **Windows-only tooling.** `install.bat` / `build.bat` / `run_gui.bat` are fine as conveniences, but the README claims cross-platform support ([README.md:14](../../../README.md#L14)) with no Linux/macOS equivalents. A `pyproject`-based install + `python -m ytmd` is the cross-platform answer.

---

## 5. The GUI

`youtube_gui.py` is a reasonable Tkinter app, but it is **directly coupled** to the core: it constructs `YouTubeMediaDownloader` ([youtube_gui.py:131](../../../youtube_gui.py#L131)), calls its download methods, and manages threads/progress itself. The ffmpeg-path bootstrap ([youtube_gui.py:4-15](../../../youtube_gui.py#L4-L15)) is duplicated knowledge (the core also has to find ffmpeg via PATH). A thin **controller** between the widgets and the core (`02 §3.5`) would let the GUI, a future CLI, and tests all drive the same engine without each re-implementing threading and ffmpeg discovery.

What the GUI gets right and is worth preserving: debounced URL fetch ([:104-108](../../../youtube_gui.py#L104-L108)), background threads keeping the UI responsive, a real progress hook ([:256](../../../youtube_gui.py#L256)), and UI-state gating. The refactor should keep these behaviors intact.

---

## 6. What's actually good (don't throw it away)

- The **library-core + thin-GUI** split is the right top-level shape.
- The **403 *intent*** is correct: try cookies, try other clients, fall back on formats, prefer `m4a` over `opus` (`251`), fall back to combined streams. The *mechanism* is brittle and partly inert, but the playbook is sound — `03` keeps the playbook and rebuilds the mechanism.
- yt-dlp + ffmpeg + pydub is the right toolchain.
- Rate limiting, filename sanitization (Unicode-preserving, [:110](../../../youtube_downloader.py#L110)), and playlist-URL stripping ([:81](../../../youtube_downloader.py#L81)) are all genuinely useful and should carry over unchanged.

This is a **refactor**, not a rewrite. The next file proposes where each of these pieces should live.
