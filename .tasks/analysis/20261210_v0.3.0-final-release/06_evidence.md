# 06 — Evidence

Every command in §1–§8 ran on 2026-12-10 in this working copy (Windows 11, Git Bash), on
`docs/status-after-v0.3.0-alpha.2` at `ebfb263`. §9 and §10 were added on 2026-12-11, on the same commit. Outputs are
trimmed to the lines that matter. Names and e-mail addresses are left out on purpose: §6 gives counts only.

## 1. The repository (`01` §1)

```text
$ git rev-parse --abbrev-ref HEAD && git rev-parse --short HEAD
docs/status-after-v0.3.0-alpha.2
ebfb263
$ git log -1 --format='%h %s' origin/main
efefca7 Merge pull request #23 from <owner>/docs/status-after-v0.3.0-alpha.2
$ git diff --quiet origin/main HEAD && echo "same tree"
same tree
$ git tag -l
v0.1.0 v0.2.0 v0.2.1 v0.3.0-alpha.1 v0.3.0-alpha.2
$ git rev-list --all --count
148
$ gh release list
v0.3.0-alpha.2  Pre-release  2026-11-27
v0.2.1          Latest       2026-06-13
v0.2.0                       2026-06-12
v0.1.0                       2025-10-01
$ gh repo view --json visibility,hasIssuesEnabled,hasWikiEnabled,description,repositoryTopics,isArchived
{"description":"","hasIssuesEnabled":true,"hasWikiEnabled":false,"isArchived":false,"topics":null,"visibility":"PRIVATE"}
$ git ls-files 'src/ytmd/*.py' | xargs cat | wc -l     # the same for tests/, and gui/app.py alone
2525        (tests/: 2178; src/ytmd/gui/app.py: 535)
```

## 2. The engine and Python (F1, F2, F7, F8)

**PyPI**, the `info.requires_python` of each release's JSON (`https://pypi.org/pypi/yt-dlp/<version>/json`):

```text
2026.10.21  >=3.10
2026.10.26  >=3.11
2026.11.23  >=3.11
2026.12.6   >=3.11     (also info.version of https://pypi.org/pypi/yt-dlp/json, the latest)
```

The `default` extra of 2026.12.6 (`info.requires_dist`) includes `yt-dlp-ejs==0.9.0` and `mutagen`.

**This repository:**

```text
pyproject.toml:16          requires-python = ">=3.10"
pyproject.toml:24          "yt-dlp[default]>=2025.12.8",
pyproject.toml:25          "yt-dlp-ejs>=0.3",  # JS runtime for _get_js_runtimes; requires Python >=3.10 (sets our floor)
pyproject.toml:60          target-version = "py310"
requirements.lock:31       yt-dlp==2026.3.17
requirements.lock:33       yt-dlp-ejs==0.8.0
.venv                      python 3.14.2 | yt-dlp 2026.10.26
```

**The update path:**

```text
src/ytmd/resilience/engine.py:27    _PYPI_JSON_URL = "https://pypi.org/pypi/yt-dlp/json"
src/ytmd/resilience/engine.py:94    cmd = [sys.executable, "-m", "pip", "install", "-U"]
src/ytmd/resilience/engine.py:124   def update_engine(channel="stable", proxy=None, timeout=600):
src/ytmd/resilience/engine.py:152   def latest_available(timeout=10, proxy=None):
src/ytmd/resilience/engine.py:170       return data.get("info", {}).get("version") or None
src/ytmd/resilience/engine.py:175   def is_update_recommended(
src/ytmd/controller.py:133              latest = engine.latest_available(proxy=proxy)
src/ytmd/controller.py:140          recommended, reason = engine.is_update_recommended(
```

`latest_available()` returns `info.version` whatever `info.requires_python` says, and `check_engine()` caches that
answer between launches (`state.last_check_latest`).

**Every mention of 3.10**, which A1 changes:

```text
$ git grep -nE '3\.10|py310' -- ':!CHANGELOG.md' ':!.tasks/**'
.claude/rules/ci.md:34           … stays valid on Python 3.10.
.github/scripts/ci_plan.py:5     … (and must stay valid on Python 3.10+).
.github/workflows/ci.yml:69,73   3.10                    (PYTHONS_CHECK, PYTHONS_FULL)
AGENTS.md:26                     - **Python 3.10 is the floor.** …
README.md:34                     - Python **3.10+**
docs/contributing.md:113,115     the CI ranges
docs/installation.md:15          - **Python 3.10+** …
docs/status.md:16                the alpha.2 tag's run: a record, so it stays
docs/status.md:28                the CI ranges
pyproject.toml:16,25,60          (above)
```

**`min_version`** (F7):

```text
src/ytmd/resilience/clients.yaml:15   min_version: "2026.8.19"
src/ytmd/resilience/config.py:34      min_version: str = ""
src/ytmd/resilience/config.py:70      min_version=str(engine.get("min_version", "")),
docs/configuration.md:27              min_version: "2026.8.19"   # informational: …
docs/configuration.md:77              … **Informational only** — nothing enforces it …
docs/status.md:62                     … `engine.min_version: "2026.8.19"`, which is …
```

No other file in `src/` reads it.

## 3. Formats and the measured MP4 (F3, F4)

```text
src/ytmd/core/formats.py:14   AUDIO_FORMAT_DEFAULT = "bestaudio/best"
src/ytmd/core/formats.py:17   VIDEO_FORMAT_DEFAULT = "bestvideo+bestaudio/best"
src/ytmd/core/formats.py:48           "key": "FFmpegExtractAudio",          (MP3_PROFILE)
src/ytmd/core/formats.py:69       postprocessors=[{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
src/ytmd/core/formats.py:72       postprocessor_args=["-c:v", "copy", "-c:a", "aac", "-b:a", f"{MP4_AUDIO_KBPS}k"],
```

No profile uses `FFmpegMetadata` or `EmbedThumbnail`.

**Measured:** a 2:48 music video, downloaded earlier with the defaults into the ignored `downloads/` folder, probed with
the local, ignored `ffmpeg.exe` (8.1.1, a gyan.dev "essentials" build):

```text
$ ffmpeg -hide_banner -i "downloads/<music video>.mp4"
Duration: 00:02:47.98, start: 0.000000, bitrate: 11699 kb/s
Stream #0:0[0x1](und): Video: av1 (libaom-av1) (Main) (av01 / 0x31307661), yuv420p(tv, bt709), 3840x2160 [SAR 1:1 DAR 16:9], 11509 kb/s, 23.98 fps, …
Stream #0:1[0x2](eng): Audio: aac (LC) (mp4a / 0x6134706D), 48000 Hz, stereo, fltp, 186 kb/s (default)
```

## 4. Errors (F5, F6)

```text
src/ytmd/downloader.py:337   raise Exception(f"Cannot write to output directory: {output_dir}")
src/ytmd/downloader.py:357   raise Exception(friendly_message(e)) from e
src/ytmd/errors.py:60        def is_forbidden(error):
src/ytmd/errors.py:61            """Heuristic: does this error look like an HTTP 403 / Forbidden?"""
src/ytmd/errors.py:62            text = str(error)
src/ytmd/errors.py:63            return "403" in text or "Forbidden" in text
```

## 5. CI and tests, as the plan relies on them (`04`)

```text
.github/workflows/ci.yml   PYTHONS_CHECK: 3.10, 3.14 · PYTHONS_FULL: 3.10, 3.11, 3.12, 3.13, 3.14
pyproject.toml:53-56       addopts = '-ra -m "not network"' · markers = ["network: …"]
$ git grep -nE 'mark\.network|pytestmark' -- tests
(nothing)
$ .venv/Scripts/python.exe .github/scripts/ci_plan.py --files README.md docs/status.md docs/images/gui.png .github/workflows/ci.yml
  full  README.md  (package readme (pyproject `readme`), read by the build)
  none  docs/status.md  (docs)
  none  docs/images/gui.png  (docs)
  full  .github/workflows/ci.yml  (CI workflow)
ruff: all · mypy: true · pytest: true · python: PYTHONS_CHECK from ci.yml
```

`docs/releasing.md`: steps 1–5 prepare the release branch (a session may do them), and steps 6–8 publish it (the
owner). Step 9 is the optional `.exe`, step 10 the status page afterwards.

## 6. History and identity (F10, F11, F14)

```text
$ git log --all --format='%h %ad %s' --date=short -- ffmpeg.exe
a4ce25e 2026-06-03 refactor: phase 1 — package code into installable src/ytmd
b934b18 2025-05-26 Fix ffmpeg path detection for PyInstaller builds
$ git ls-tree -l b934b18 -- ffmpeg.exe
100644 blob a5f89ffd3d7fecefb9142750a2c736c73ccee489  431616	ffmpeg.exe
$ git cat-file -p a5f89ff        # searched as bytes, in Python
--enable-gpl found · --enable-version3 found · avcodec-61.dll found
$ git log --all --name-only --format= | grep -iE '\.(dll|exe)$' | sort -u
ffmpeg.exe
$ git log --all --diff-filter=D --name-only --format= | sort -u
ffmpeg.exe
requirements.txt
tests/unit/test_auth_options.py
```

The binary is a shared build's front end. The libraries it loads were never committed, and the exe alone is still
GPLv3 code.

**Identity**, counted from `git log --all --format='%ae%x09%ce%x09%an'` without printing any value:

```text
commits (all refs)                                         148
author address is GitHub's no-reply address                 23
author and committer address is a personal address         125
  … under two author names                         115 and 10
```

**Secrets:**

```text
$ git log --all -p --format= | grep -cE '<patterns for GitHub, AWS, Slack, Telegram-bot and sk- keys, and private-key headers>'
1
```

The one match, in `015cd7d`, is a regular expression that *describes* GitHub tokens, inside a 20261124 analysis file.
No file named like a cookie jar, `.env`, secret, credential, `.pem`, `.key` or token was ever committed.

```text
$ git ls-files .tasks | wc -l ; git ls-files .claude | wc -l
46
7
$ git count-objects -vH | grep size-pack
size-pack: 228.35 KiB
```

## 7. Web sources, read on 2026-12-10

| Claim | Source | What it says |
|---|---|---|
| yt-dlp's Python floor | [PyPI's JSON API](https://pypi.org/pypi/yt-dlp/json), per release | `requires_python` as in §2 |
| | [yt-dlp `pyproject.toml`](https://github.com/yt-dlp/yt-dlp/blob/master/pyproject.toml) | `requires-python = ">=3.11"` |
| | [yt-dlp README, Dependencies](https://github.com/yt-dlp/yt-dlp#dependencies) | "Python versions 3.11+ (CPython and PyPy) are supported" |
| AV1 is preferred | [yt-dlp README, Sorting Formats](https://github.com/yt-dlp/yt-dlp#sorting-formats) | The default `vcodec` order puts `av01` before `vp9`, and `vp9` before `h264` |
| Pull requests keep old commits | [GitHub: removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) | "If you only rewrite your history and force push it, the commits with sensitive data may still be accessible elsewhere:", including "Through any pull requests that reference them". A push "will fail to push any refs starting with `refs/pull/`, since GitHub marks those as read-only". For what remains, it sends you to GitHub Support |
| Every id changes | the same page | "Rewriting history will change the hashes of the commits that introduced the sensitive data *and* all commits that came after." |
| Copying a repository | [GitHub: duplicating a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/duplicating-a-repository) | `git clone --bare …`, then `git push --mirror …` |
| Public means free CI | [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | "The use of standard GitHub-hosted runners is free:", first "In public repositories" |
| filter-repo's behavior | [git-filter-repo manual](https://github.com/newren/git-filter-repo/blob/main/Documentation/git-filter-repo.txt) | `--mailmap` takes a mailmap file in git-shortlog's format. `--invert-paths` keeps everything except the named paths. `$GIT_DIR/filter-repo/commit-map` maps old ids to new ones, under a header line "old new". It refuses to run outside a fresh clone unless given `--force` |
| FFmpeg's license | [FFmpeg legal page](https://ffmpeg.org/legal.html) | "If those parts get used the GPL applies to all of FFmpeg." |
| What a GPL binary needs | [GPLv3](https://www.gnu.org/licenses/gpl-3.0.html) §6 | Paraphrased, because the page refused automated reads that day: object code may be conveyed only with its Corresponding Source, or an offer of it, in one of the ways listed |

## 8. Not verified here

- **The update loop on a real 3.10 install.** F1 follows from §2: PyPI's floors, and `latest_available()` reading
  `info.version`. It also relies on pip skipping releases whose `Requires-Python` excludes the running interpreter. No
  3.10 environment was built.
- **"H.264 only up to about 1080p".** A common observation, not measured here. B2's test fixture should come from a
  real `yt-dlp -F` listing of a 4K video.
- **"3.11 goes in 2027"** (F2). Python 3.11's end of life is October 2027 (PEP 664), and yt-dlp dropped 3.10 in the
  month 3.10 reached its own. That's a pattern, not a promise.
- **The `.exe` claims** (F13) come from `AGENTS.md` §9 and `scripts/build_exe.py`, not from a build.

## 9. Installing and starting on Windows (F15–F19, F21), run on 2026-12-11

**`install.bat`'s question (F15).** Its first 19 lines were copied into a scratch folder that held an empty `.venv`,
with `rmdir` replaced by an `echo`, and run by cmd with `y` on standard input:

```text
$ grep -n 'set /p\|if /i' install.bat
8:    set /p choice="Do you want to recreate it? (y/n): "
9:    if /i "%choice%"=="y" (
$ cmd /d /c recreate_test.bat < answer.txt          # answer.txt holds "y"
YouTube Media Downloader - Installation Script
==============================================
Virtual environment already exists.
Do you want to recreate it? (y/n): Installation cancelled.
```

The same lines with D2's fix (`cd /d "%~dp0"`, `choice /c YN /m "Recreate it"`, `if errorlevel 2`):

```text
answer Y                                       answer N
Virtual environment already exists.            Virtual environment already exists.
Recreate it [Y,N]?Y                            Recreate it [Y,N]?N
Removing existing virtual environment...       Installation cancelled.
WOULD-RECREATE
REACHED-END
```

**`pythonw` (F16):**

```text
$ .venv/Scripts/pythonw.exe -c "…print to stdout and stderr…"      # with pipes
'stdout ok True' 'stderr ok' rc 0
$ .venv/Scripts/pythonw.exe -c "…write repr((sys.stdout, sys.stderr)) to a file…"   # without pipes
(None, None)
$ ls .venv/Scripts
… python.exe  pythonw.exe  ytmd-gui.exe  ytmd.exe …
$ .venv/Scripts/python.exe -c "import sys; sys.exit(sys.version_info < (3, 11))"; echo $?
0
```

**What a console-less start touches (F16):**

```text
src/ytmd/launcher.py           _run_gui(): subprocess.run([sys.executable, "-m", "ytmd.gui"], env=env); print() for messages
src/ytmd/gui/app.py            the icon: "youtube_style_icon.ico" (sys._MEIPASS when frozen); output_dir=os.path.abspath("downloads")
src/ytmd/gui/app.py            main(): logging.basicConfig(…) with no file
src/ytmd/postprocess/convert.py   ffmpeg runs with creationflags=CREATE_NO_WINDOW
src/ytmd/resilience/engine.py     pip runs on sys.executable with capture_output=True
```

**Every mention of `run_gui.bat`** outside `CHANGELOG.md` and `.tasks/`, which D5 renames (the one in `engine.py` goes
with D1):

```text
$ git grep -n run_gui -- ':!CHANGELOG.md' ':!.tasks/**'
.claude/rules/gui.md:19,55        .claude/rules/resilience.md:46     AGENTS.md:27-28
README.md:56,63,117               docs/architecture.md:208           docs/installation.md:71,101
docs/troubleshooting.md:45,68,71,74                                  docs/usage.md:20,76
install.bat:60                    src/ytmd/gui/app.py:441            src/ytmd/launcher.py:3
src/ytmd/resilience/engine.py:31  (tests/unit/test_launcher.py: only the function _run_gui)
```

**The `.exe` build (F19):**

```text
$ git grep -nE "\.exe\b|standalone|PyInstaller|frozen|build\.bat|build_exe|launch_gui|_MEIPASS|can_self_update|FROZEN" \
    -- ':!CHANGELOG.md' ':!.tasks/**'          # ffmpeg.exe, python.exe, gh.exe and the guard's tests filtered out
.claude/rules/gui.md:48-49        .claude/rules/resilience.md:23,74-75    .github/scripts/ci_plan.py:116
.gitignore:36,92                  AGENTS.md:27,112,115,127-133,177        README.md:30,108-118
build.bat                         docs/architecture.md:81,198,236         docs/configuration.md:174
docs/contributing.md:3,16,219-238 docs/index.md:20,61,63                  docs/installation.md:11,46,73,88-99
docs/library.md:211-212           docs/releasing.md:5,46-47               docs/status.md:37-39,78
docs/troubleshooting.md:73,115    scripts/build_exe.py                    scripts/fetch_ffmpeg.py:7
scripts/launch_gui.py             src/ytmd/gui/app.py:20-21,34-35,419,445-447
src/ytmd/postprocess/convert.py:17   src/ytmd/postprocess/ffmpeg.py:5,17,25-27
src/ytmd/resilience/engine.py:29-42,128-136                              tests/unit/test_engine.py:74-79
```

`AGENTS.md:177` is §12's list of what a session may not do ("publish a `.exe` build"); D1 leaves it.

**The JavaScript runtime and Deno (F18):**

```text
src/ytmd/downloader.py   _get_js_runtimes(): deno → path None (PATH); node → shutil.which or C:\Program Files\nodejs; bun → shutil.which
$ curl -s https://pypi.org/pypi/yt-dlp/json      # info.requires_dist, trimmed
deno>=2.9.8; extra == "deno"
deno==2.9.8; extra == "pin-deno"
$ curl -s https://pypi.org/pypi/deno/json        # 2.9.9, 2026-12-09, the files
deno-2.9.9-py3-none-win_amd64.whl                    43.2 MB
deno-2.9.9-py3-none-macosx_10_12_x86_64.whl, …macosx_11_0_arm64.whl
deno-2.9.9-py3-none-manylinux_2_27_x86_64.whl, …manylinux_2_27_aarch64.whl
deno-2.9.9.tar.gz                                    (no win_arm64, no musllinux)
$ unzip -l deno-2.9.9-py3-none-win_amd64.whl     # downloaded to a scratch folder, not installed
101419296  deno-2.9.9.data/scripts/deno.exe
```

**ffmpeg downloads (F17):**

```text
$ curl -sI https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip      # also a range GET, the builds
HTTP/1.1 503 Service Unavailable                                                  # page, and Python's urllib
$ curl -s https://api.github.com/repos/GyanD/codexffmpeg/releases/latest         # trimmed
"tag_name": "9.1", "published_at": "2026-11-20…"
ffmpeg-9.1-essentials_build.zip   119.5 MB
ffmpeg-9.1-essentials_build.7z     36.7 MB
```

**Python 3.15 wheels (F21)**, from each package's PyPI JSON:

```text
brotli 1.2.1               cp315 win_amd64
PyYAML 6.0.4               cp315
websockets 17.4            cp315, and a pure wheel
charset-normalizer 3.5.3   cp315, and a pure wheel
pycryptodomex 3.24.2       abi3 (no cp315 wheel needed)
yt-dlp 2026.12.6, yt-dlp-ejs 0.9.0, mutagen 1.48.1   pure Python
```

## 10. Web sources read on 2026-12-11, and what wasn't verified

| Claim | Source | What it says |
|---|---|---|
| yt-dlp needs a JavaScript runtime for YouTube | [yt-dlp wiki: EJS](https://github.com/yt-dlp/yt-dlp/wiki/EJS) | Without one, YouTube support "is now considered 'deprecated'" and "format availability will be limited". Deno is the only runtime enabled by default. Minimums: Deno 2.3.0, Node 22.0.0, Bun 1.2.11 (deprecated), QuickJS 2023-12-9 |
| | [yt-dlp issue #15012](https://github.com/yt-dlp/yt-dlp/issues/15012) | The announcement of the JavaScript-runtime requirement |
| The `deno` extra | [yt-dlp `pyproject.toml`](https://github.com/yt-dlp/yt-dlp/blob/master/pyproject.toml) | `deno = ["deno>=2.9.8"]` and `pin-deno`; `default` doesn't include Deno |
| The `deno` package | [PyPI: deno](https://pypi.org/project/deno/), [denoland/deno_pypi](https://github.com/denoland/deno_pypi) | Published by the Deno project; the wheels in §9; installs the `deno` executable, and offers `deno.find_deno_bin()` |
| How new users get Python | [python.org: Python install manager 26.5](https://www.python.org/downloads/release/pymanager-265/), [Python on Windows](https://www.python.org/downloads/windows/) | The install manager (Microsoft Store, MSIX, or `winget install 9NQ7512CXL7T`) is the recommended route. Latest: Python 3.15.3 and the manager 26.5, both 2026-12-08 |
| | [docs.python.org: Using Python on Windows](https://docs.python.org/3/using/windows.html) | The traditional installer is deprecated since 3.14 and not released after 3.16. With no runtime installed, the first `python` installs the latest (`automatic_install`, true by default). The manager offers to add `%LocalAppData%\Python\bin` to PATH |
| Smart App Control and `.bat` files | [Microsoft: Smart App Control has blocked an app with a dangerous file extension](https://support.microsoft.com/en-us/topic/smart-app-control-has-blocked-an-app-with-a-dangerous-file-extension-60343058-66f2-4548-b978-e484e13abe89) | Files with such extensions, `.bat` and `.cmd` among them, are blocked "when they're downloaded from the internet"; the dialog has no override |
| | [textslashplain, 2026-04-28](https://textslashplain.com/2026/04/28/smart-app-control/) | How Smart App Control decides; unlike SmartScreen, it also judges scripts, not only the program started |
| The download mark spreads from a ZIP | [textslashplain: Downloads and the Mark-of-the-Web](https://textslashplain.com/2016/04/04/downloads-and-the-mark-of-the-web/) | Windows Explorer copies the mark from a ZIP to the files it extracts; *Unblock* in a file's Properties removes it |
| The ffmpeg mirror | [GyanD/codexffmpeg releases](https://github.com/GyanD/codexffmpeg/releases/latest) | gyan.dev's builds, published as GitHub releases; the assets in §9 |

**Not verified here:**

- **Smart App Control with the ZIP, on a real machine.** No test ran with it on. Whether unblocking the ZIP before
  unzipping is enough comes from the sources above, not a test. Phase E's beginner test checks it (`04`).
- **pip-installed launchers under Smart App Control.** `deno.exe` and the venv's `.exe` launchers are written by
  pip, so they carry no download mark. None was tested with Smart App Control on.
- **Windows on ARM.** `platform.machine()` returning `ARM64` there is from Python's documentation, not a run; no ARM
  machine was available.
- **The traditional installer's PATH checkbox label.** The README draft (`07`) names it as python.org's pages showed
  it; the implementing session checks it against the installer of the day.
- **gyan.dev's 503** may be temporary. D3 tries gyan.dev first either way.
- **VBScript's removal** (G11) is from Microsoft's earlier announcements (VBScript became a feature on demand, to be
  turned off and later removed). It was not re-read on 2026-12-11; G11 doesn't depend on the date.
