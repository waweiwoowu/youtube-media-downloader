# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Removed

- **The git guard for agent sessions** (dev tooling; no runtime change): `.claude/hooks/git-guard.mjs`
  and its tests. On the owner's PC the guard in the `dev-kit` repository does its work, for all
  projects at once. The deny rules in `.claude/settings.json` stay, for everybody
  (`docs/contributing.md#deny-rules-and-the-guard`).

## [0.3.0] - 2026-12-22

**The final release.** The project is complete, and no version follows this one; the app keeps
working by updating its download engine (Help → *Update download engine*), which needs no new
release. It includes `0.3.0-alpha.2` (choose the quality, with estimated sizes; the engine's
self-update; audio from the best-ranked stream; network errors reported as such), listed in its
own section below. New since then: tags and cover art in MP3 and MP4; a compatible MP4 (H.264, up
to 1080p); on Windows, `install.bat` checks Python, downloads ffmpeg and installs Deno, and
`start.bat` opens the window without a console; Python 3.11 or newer is required, as yt-dlp needs
it; and the `.exe` build is gone. The `YouTubeMediaDownloader` API is unchanged and its new
arguments are optional; a download now replaces a file of the same name, and every download
failure is a `YtmdError`.

### Added
- **MP3 and MP4 downloads carry tags and the video's thumbnail as cover art**, on by default: the
  title, artist or uploader, date, the video's address and its description (and its chapters, when
  it has them), which music players and phones show. These are the steps yt-dlp's own `--embed-metadata --embed-thumbnail
  --convert-thumbnails jpg` add; ffmpeg writes them, and an MP4's cover goes in through mutagen,
  already installed with yt-dlp. The WAV stays untagged, and MP3 + WAV still downloads the MP3 once
  and converts it. GUI: an *Add tags and cover art* checkbox under the formats, remembered for the
  next video. CLI: `--no-tags`. Library: `download_audio_mp3(..., tags=True)` and
  `download_video_mp4(..., tags=True)`, and `QualitySelection.tags`.
- **A "Compatible MP4 (H.264)" choice** for videos that must play on older phones, TVs and editors.
  The default MP4 is the best stream, often AV1 (a measured 4K video: AV1 at every resolution),
  which they can't play. With the choice on, the MP4 holds H.264 video, which YouTube offers up to
  about 1080p (on that video, 1080p60). It's a preference, not a filter: a video without H.264
  still downloads, in the codec yt-dlp ranks next (VP9 before AV1). Off by default. Each video
  quality now names its codec, and the resolution list and size estimates follow the choice.
  GUI: a *Compatible (H.264, up to 1080p)* checkbox under *Video quality*, and the summary under
  the pickers names the MP4's video codec. CLI: `--h264`; `ytmd <url>` shows each resolution's codec, and the
  compatible list when it differs. Library: `download_video_mp4(..., h264=False)` and
  `QualitySelection.h264`.
- **Deno, the JavaScript runtime yt-dlp needs for YouTube, is installed with the app,** through
  yt-dlp's own `deno` extra (`yt-dlp[default,deno]`), so there's no separate Node.js install. The app
  finds it beside the environment's Python even when the environment isn't activated, and an engine
  update installs the same extras, so an existing environment gets Deno at its next update. Not on
  Windows on ARM, which has no Deno package: install Deno or Node.js 22+ there. `requirements.lock`
  gains `deno==2.9.9`.

### Changed
- **`run_gui.bat` is now `start.bat`, and the app starts without a console window.** It runs the
  launcher on `pythonw`; the launcher's lines and the app's output go to
  `%LOCALAPPDATA%\ytmd\logs\ytmd.log`, rewritten at each start (the previous run is kept as
  `ytmd.log.1`), and a message box points there if the app stops unexpectedly. *Update download
  engine* now says first that the window will close and reopen by itself. Started from a terminal
  (`python -m ytmd.launcher`), nothing changes. `start.bat` also starts in its own folder, and says
  to run `install.bat` first when there's no environment.
- **`install.bat` checks for Python 3.11+, downloads ffmpeg when none is found, and installs the app
  without the developer tools.** A missing or too-old Python stops it at once, with one line saying
  what to install, before it touches an existing environment. ffmpeg comes from gyan.dev or, when
  that fails, from gyan.dev's GitHub mirror (`scripts/fetch_ffmpeg.py`, which now also skips the
  download when the app already finds an ffmpeg on `PATH`). When both fail, it prints the manual
  steps and the installation still finishes. It installs `pip install -e .`; developers install
  `".[dev]"` themselves.
- **Python 3.11 or newer is now required.** yt-dlp needs it since 2026.10.26, and on 3.10 the
  engine could no longer update. CI now tests 3.11 and 3.15 on pull requests and `main`, and
  3.11–3.15 on tags.
- **yt-dlp 2026.10.26 or newer is now required** (`yt-dlp[default]>=2026.10.26`, the first release
  for Python 3.11+), up from 2025.12.8. pip enforces it at install, which is what `min_version` only
  described.
- **Pinned dependencies refreshed** in `requirements.lock`: yt-dlp 2026.12.12 (from 2026.3.17),
  yt-dlp-ejs 0.9.0, websockets 17.4, urllib3 2.8.1, certifi 2026.11.20, mutagen 1.48.1,
  pycryptodomex 3.24.2, charset-normalizer 3.5.3, idna 3.22, PyYAML 6.0.5 and brotli 1.2.1.
- **Library: every download failure is now a `YtmdError`.** An output directory that can't be
  written raises `OutputDirectoryError`, and a failure no other type names raises
  `DownloadFailedError` (its `__cause__` is the raw error); both were a bare `Exception`. The
  messages are unchanged, so the GUI and CLI show the same text.

### Fixed
- **`install.bat`: answering Y to "recreate it?" now rebuilds the environment;** it used to cancel.
  cmd read the answer before the question was asked. `install.bat` also starts in its own folder,
  so running it as administrator (which starts in `System32`) uses the app's folder.
- **A failure that merely mentions "403" no longer walks the 403 recovery ladder.** The 403 check
  now reads the HTTP status yt-dlp's error carries, and falls back to the message text only when
  there is none, so a 404 for a video titled "Error 403" fails at once with its own message.
- **Downloading an MP4 again now replaces the earlier file, after asking.** yt-dlp kept an existing
  MP4 of the same name and only re-tagged it, so ticking *Compatible* and downloading again still
  left the AV1 file. A download now replaces a file of the same name, as MP3 and WAV already did.
  The GUI first lists the files it would replace and asks, with No as the default; the CLI prints
  `Replacing the existing file: <path>` for each. Library: the download methods replace such a file,
  and `DownloadController.existing_outputs()` lists the files a download would replace.
- **The window keeps its width whatever formats are ticked.** The summary under the quality pickers
  grew with what was ticked (the MP4's codec, a longer total) and widened the window. It is now two
  lines, always reserved, that wrap at the width of the URL box: the video's length and source
  audio, then the MP4's codec and the estimated total.
- **When newer engines need a newer Python, the app says so instead of offering an update that
  changes nothing.** The engine check now reads each release's Python requirement from PyPI. When
  this Python is too old, `ytmd --check-engine` prints *"A newer engine (X) needs Python Y+; this is
  Python Z. Install a newer Python, then run install.bat again and answer Y to rebuild the
  environment."*; the GUI's startup notice shows it once per release, and *Update download engine*
  (from the menu or after a 403) shows it instead of running pip. An unreadable or missing
  requirement changes nothing. The engine state file gains `last_check_requires_python` and
  `python_notice_for`; an older file still loads, and its next startup check runs at once.

### Removed
- **The PyInstaller `.exe` build** (`build.bat`, `scripts/build_exe.py`, `scripts/launch_gui.py`, the
  `build` extra), with the code that ran only inside it: the bundle lookup for ffmpeg,
  `engine.can_self_update()` and `FROZEN_UPDATE_NOTICE`. No release ever shipped one. Run the app
  from source, which updates its own engine. The window icon is now found at the root of the
  checkout, not in the working folder.
- **`engine.min_version` in `clients.yaml`.** It was informational: loaded, never acted on. The
  dependency floor above replaces it, and an older `clients.yaml` that still has the key loads as
  before.

## [0.3.0-alpha.2] - 2026-11-27

The first pre-release of 0.3.0 with matching version files and notes. The earlier
`v0.3.0-alpha.1` tag (2026-09-16) was a tag only: its version files said `0.2.1`, it has no
GitHub release, and everything it held is listed here. The highlights: choose the video and
audio quality, with estimated file sizes; the download engine (yt-dlp) checks its own age and
updates itself, with the GUI restarting onto the new engine; MP3 and WAV come from the
best-ranked audio stream; and a lost connection is reported as a network problem. The
`YouTubeMediaDownloader` API is unchanged, and its new arguments are optional. More features are
planned before 0.3.0.

### Added
- **Choose the video and audio quality, with estimated file sizes.** After the automatic fetch, the
  GUI shows a **Video quality** picker (the resolutions this video actually has, e.g. `1080p60`,
  `720p`, each with its estimated MP4 size) and an **Audio quality** picker (MP3 at 320 / 256 / 192 /
  128 / 96 kbps, each with its estimated size). Each format checkbox shows its estimated size, and a
  summary line shows the length, the source audio stream, and the estimated total for everything
  ticked. Picks carry over to the next video. The CLI gains `--video-quality HEIGHT` and
  `--audio-quality KBPS`; extract-only (`ytmd <url>`) now lists every quality with its size, and a
  download prints its estimated size first. Choices come from the info the fetch already returns (no
  extra network call); estimates landed within ~1.5% of the real files in testing. Defaults are
  unchanged (best video, 192 kbps MP3). Library: new pure `core/quality.py`
  (`build_quality_options`, `QualitySelection`, `quality_overlay`), `YouTubeMediaDownloader.quality_options`,
  optional `bitrate=` / `max_height=` on `download_audio_mp3` / `download_video_mp4`, and an optional
  `quality=` on `DownloadController.run_downloads` / `download_async`. The resolution cap is applied as
  a yt-dlp `format_sort`, so `clients.yaml` and the 403 ladder are unaffected.
- **The GUI offers to update the download engine right when a 403 blocks you.** When a fetch or
  download is stopped by an HTTP 403 that the resilience ladder can't recover from, the GUI now pops a
  prompt to update `yt-dlp` (the #1 fix) instead of just showing an error — no hunting for
  *Help → Update download engine*. Accepting it runs the same update-and-relaunch flow as the menu
  (see the launcher entry below).
- **Download-engine self-update intelligence** (internal groundwork for the auto-update feature —
  design under `.tasks/analysis/20260828_auto-update-engine/`). New helpers in `resilience/engine.py`
  — `installed_age_days()`, `latest_available()` (throttle-friendly PyPI check, fail-silent offline),
  and a pure `is_update_recommended()` that combines "a newer release exists" with an age fallback —
  plus a new `resilience/engine_state.py` that persists the update channel, a throttle timestamp, and
  a last-known-good version in a per-user file **outside the repo** (so a routine update never dirties
  git; missing/corrupt state falls back to safe defaults). Stdlib-only, no new dependencies; no UI
  wiring yet.
- **Engine-staleness detection is now surfaced (Phase 2).** New `ytmd --check-engine` prints the
  installed engine version, its age, the latest release on PyPI, and whether an update is recommended.
  The GUI shows a non-blocking, click-to-update **nudge at startup** when the engine looks stale — a
  throttled (≤ once/day), fail-silent check that never delays or breaks a launch. `ytmd --update-engine`
  gained **`--channel {stable,nightly}`** (the choice is remembered in the out-of-repo state). The
  reactive 403 prompt is unchanged for now; its action is rewired to the auto-restart flow in Phase 3.
- **One-click engine update that actually applies — the app now self-restarts (Phase 3).** A thin
  Python **launcher** (`python -m ytmd.launcher`, which `run_gui.bat` and the `ytmd-gui` script now
  call) supervises the GUI: when you accept an engine update — from *Help → Update download engine*,
  the startup nudge, or the 403 prompt — the GUI closes, the launcher updates yt-dlp with nothing
  holding the old module, relaunches a fresh GUI on the new engine, and reports the outcome. No more
  "update, then go restart manually." A **Help → Update channel** submenu selects stable/nightly;
  updates are refused while a download is in progress; a cycle cap prevents an update/relaunch loop.
  Running `python -m ytmd.gui` directly (no launcher) still works, falling back to the in-process
  update + restart hint. `run_gui.bat` only finds the venv and runs one Python command (all logic is in
  `ytmd.launcher`).
- **A git guard for agent sessions** (dev tooling; no runtime change). `.claude/hooks/git-guard.mjs`
  is a Claude Code `PreToolUse` hook for the Bash and PowerShell tools. It blocks the git and `gh`
  actions that `AGENTS.md` §12 keeps for the owner: committing to, merging into or pushing `main`;
  tags; force-pushes; `--no-verify`; deleting remote branches; merging PRs; GitHub releases; and
  repository or Actions settings. It reads command text (quotes, chains, nested shells, Git Bash
  `/c/...` paths, PowerShell location changes, a `git switch` earlier in the same command) and fails
  closed on input it can't read. It is a speed
  bump, not a security boundary. Tests: `node --test ".claude/hooks/*.test.mjs"` (Node 22+).
- **A guide check** (dev tooling; no runtime change). `python scripts/check_guides.py` reads the
  tracked files and fails (exit 1) when an `AGENTS.md` or `CLAUDE.md` `§N` citation names no such
  section, a relative Markdown link (or a code span naming a Markdown file and heading) points at no
  tracked file or heading, or
  an area guide in `.claude/rules/` reaches 30,000 characters. Problems in dated design folders and
  released changelog sections are listed, not failed; the launch set (`CLAUDE.md` + `AGENTS.md`) is
  reported against its 12,500-character budget. Standard library only; `--root` checks another
  checkout, `--verbose` lists every note.
- **Unit tests for the guide check** (dev tooling; no runtime change). `tests/unit/test_check_guides.py`
  covers GitHub's heading slugs and duplicate anchors, link resolution, section citations (bare
  `§N` included), links and code-span anchors, history notes, the area-guide limit, and `main()`'s
  output and exit codes (0, 1, 2) on throwaway checkouts. The CI planner lists
  `scripts/check_guides.py` in `TEST_INPUTS`, so a change to the script alone runs pytest.

### Changed
- **A plain `pytest` now deselects tests marked `network`.** `addopts` in `pyproject.toml` gains
  `-m "not network"`, so the marker's "deselected by default" is true locally, not only in CI. Run
  the marked tests with `pytest -m network`, as before.
- **CI now runs one job and spends far fewer billed minutes.** The private repository pays for each
  job rounded up to a whole minute. The old lint job plus a 3.10–3.13 test matrix billed 5 minutes
  per PR push and 5 more per merge, docs included. Now a single `check` job starts with a planner
  (`.github/scripts/ci_plan.py`, standard library only, with a local dry-run mode). The planner picks
  ruff (changed files or all), mypy and pytest from the changed files, and fails open to "run
  everything". Python 3.10 and 3.14 are tested in that one job on PRs and `main`; manual runs and
  `v*` tag pushes test 3.10–3.14. Docs-only changes start no run. A passing PR run uploads a
  `verified-tree-<hash>` artifact, so the `main` push run skips checks for a tree the PR already
  verified. Superseded PR runs are cancelled; `main` and tag runs never are. The job has a timeout,
  least-privilege permissions and a pip cache. Expected cost: about 1 billed minute per PR push and
  1 per merge, 0 for docs-only changes. Dependabot now bumps the GitHub Actions weekly, in one
  grouped PR. See `docs/contributing.md#continuous-integration`.
- **MP3 and WAV are now made from the best-ranked audio stream**, not always the `m4a` one. yt-dlp's
  own ranking (YouTube's quality tier, then codec) picks Opus 251 (~130 kbps, full 20 kHz band) over
  AAC 140 (~130 kbps, cut at 16 kHz). `m4a` stays the first format fallback on a 403. An MP3 made from
  an Opus source is 48 kHz (no resampling; same size at the same bitrate), and a WAV-only download is
  48 kHz 16-bit (~9% larger). `clients.yaml` `formats.audio.primary` is now `bestaudio/best`, and the
  GUI/CLI "source audio" line and the WAV size estimate follow it. The old reason for preferring
  `m4a` ("251 often 403s") no longer held: a recent session's only 403 was on 140. Analysis:
  `.tasks/analysis/20261111_audio-source-and-mp3-pipeline/`.
- **MP3 is now the GUI's default format** (it was WAV). MP3 is ticked when the app starts, so the
  audio-quality picker is ready as soon as a video is fetched; the other formats are a click away.
- **The GUI's default Output Folder is now `./downloads`** (matching the CLI's `-o` default) instead
  of the current directory. The folder is created at startup if it doesn't exist.
- **A ladder-exhausted 403 is now raised as a typed `ForbiddenError`** (carrying the friendly
  "update the engine" message) instead of a bare `Exception`, so front-ends can branch on the type.
  This is what lets the GUI recognise a 403 and offer the engine update.
- **`update_engine()` is now channel-aware.** It takes `channel` (`stable` | `nightly`, adding
  `--pre` for nightly) and an optional `proxy`, upgrades `yt-dlp[default]` (keeping the recommended
  extras) instead of a bare `yt-dlp`, and reports the true before→after version — probed in a fresh
  process, since the running one still holds the old module — so a no-op update is visible. Existing
  no-arg callers (CLI/GUI) are unaffected.

### Removed
- **The `pydub` dependency (and `audioop-lts`, which only pydub needed on Python 3.13+).** The MP3 →
  WAV conversion now calls ffmpeg directly (see *Fixed*), so nothing uses them; `configure_ffmpeg()`
  no longer sets `pydub.AudioSegment.converter`.
- **The inert `engine.update_channel` key in `clients.yaml`** (and `ResilienceConfig.update_channel`).
  It never had an effect, and the update channel is a per-user choice kept in the out-of-repo engine
  state — set it with *Help → Update channel* or `ytmd --update-engine --channel nightly`.

### Fixed
- **Audio no longer drops silently to the ~49 kbps HE-AAC stream.** The old audio selector,
  `bestaudio[ext=m4a]/bestaudio/best`, chose the best *m4a* stream, so when the ~130 kbps AAC stream
  (140) was missing from a session it picked 139 (HE-AAC, ~49 kbps, 22.05 kHz core) even while a
  ~130 kbps Opus stream (251) was available. The 192 kbps MP3 then faithfully encoded a 49 kbps
  source. The best-ranked selector (see *Changed*) never prefers 139 over a higher tier, and a new
  test (`tests/unit/test_audio_selection.py`) runs the packaged selectors through yt-dlp's own
  format-selection code to guard both the pick and the GUI/CLI "source audio" label.
- **A lost network connection is now reported as a network problem, and the download can be retried.**
  When YouTube couldn't be reached (DNS lookup failed — `Failed to resolve 'www.youtube.com' ([Errno
  11001] getaddrinfo failed)` — or the connection was refused, reset or timed out), the GUI showed
  yt-dlp's raw error text as a generic "Download Error", and the download path even flattened it into
  a bare `Exception`. Such failures are now a typed `NetworkError` (new in `ytmd.errors`, with
  `is_network_error()` / `network_message()`), raised by both extraction and downloads after a single
  attempt (never walked through the 403 ladder). The GUI shows it as a "Network Error": "Couldn't
  reach YouTube — the DNS lookup for www.youtube.com failed. Check your internet connection…".
  Detection follows the exception's cause chain, so it also works when Windows localizes the OS
  message. Typed errors now keep their type through `_download_format`. And after **any** failed
  download the GUI re-enables the form so **Download** can simply be clicked again. Before, it stayed
  disabled, and re-entering the same URL was ignored as already fetched, so retrying meant fetching
  a different video first or restarting the app.
- **Downloading MP3 + WAV together no longer fails at the WAV step.** That combination downloads the
  MP3 once and converts it, and the conversion went through pydub, which first runs `ffprobe` —
  a binary that `scripts/fetch_ffmpeg.py` and the standalone `.exe` don't ship. With only
  `ffmpeg.exe` (the standard setup) it failed with `[WinError 2] The system cannot find the file
  specified`. The conversion now calls ffmpeg directly (16-bit PCM WAV, same as before) and needs no
  `ffprobe`. It also no longer opens a console window from the GUI. And it changes only the file's
  extension: a name such as `my.mp3.remix` used to be mangled because every `.mp3` in the path was
  replaced.
- **The launcher no longer holds `yt-dlp` loaded while it updates it.** Importing any `ytmd` module
  imported the downloader — and with it `yt-dlp` and its native dependencies — and `update_engine()`
  read the "before" version in-process, so the launcher kept open the very files pip was replacing.
  Windows can't delete a loaded DLL: pip still completed the update but left the old copy behind as a
  stray `~…` folder in `site-packages` whenever a native dependency (e.g. `pycryptodomex`) was upgraded.
  `ytmd` and the controller now import the downloader lazily and `update_engine()` probes both versions
  in a child process, so neither the launcher nor `ytmd --update-engine` loads `yt-dlp`.
  `from ytmd import YouTubeMediaDownloader` works as before.
- **A standalone `.exe` build no longer "updates" its engine by relaunching itself.** In a PyInstaller
  build `sys.executable` is the app, so an update ran `YouTubeMediaDownloader.exe -m pip …` — which just
  opened another app window. `update_engine()` now refuses with a "run the app from source" message
  (`can_self_update()` / `FROZEN_UPDATE_NOTICE`), and the GUI shows that notice instead of attempting an
  update and skips the startup update check.
- **The startup "update the download engine" nudge no longer nags when the engine is already
  current.** It warned "the download engine is N days old" whenever the installed yt-dlp was 14+
  days old — even when PyPI confirmed that was the newest release (stable can go weeks without one)
  — and clicking it ran a no-op update, then relaunched into the same warning. The nudge now trusts
  PyPI's answer (newer release → nudge; newest already installed → no nudge, however old), reuses
  that answer between the once-a-day checks, and stays quiet for 3 days after any successful update
  (including "already up to date"), after which it may show again in case a release landed. The age
  heuristic remains the fallback when PyPI is unreachable and on the nightly channel (the stable
  check can't see nightly builds). Successful updates from the launcher, `ytmd --update-engine`, and
  the in-process GUI fallback are recorded in the out-of-repo engine state (schema v2; an older
  state file just re-checks on the next launch). Also: the post-relaunch dialog no longer titles a
  no-op "Download engine updated", the in-process fallback now honors the chosen update channel, and
  a startup check no longer overwrites state the GUI saved while it was on the network.
- **MP4 is no longer wrongly reported "not available" for modern videos.**
  `get_available_formats` only considered a video MP4-capable if it had a single
  *combined* video+audio stream. Current YouTube serves video and audio as separate
  DASH streams (no combined/progressive stream), which the app already merges
  (`bestvideo+bestaudio`) — so the check produced a false negative and the app
  refused MP4 downloads with "MP4 format is not available". MP4 is now available
  whenever the video has any video stream (verified end-to-end: a 4K-capable video
  that reported `mp4: False` now merges to `.mp4` correctly).
- **403 recovery no longer forces a fragile single client, and the ladder is
  reordered.** An earlier attempt to pin the happy-path client to `tv`/`web_safari`
  backfired — on a current engine the `tv` client fails extraction outright ("The
  page needs to be reloaded") and `web_safari` returns no usable formats, so forcing
  them broke downloads that yt-dlp's own default handles fine. `defaults.player_clients`
  is back to `null` (yt-dlp's default, which returns full-quality formats on a current
  engine); the recovery `ladder` now leads with tolerated player-client swaps
  (`tv` → `web`) before the cookie steps, keeping the `android`/`ios` progressive-only
  clients and the explicit `format_fallback` step genuinely last (so a 403 no longer
  silently "recovers" into a 360p file). The advisory `engine.min_version` floor is
  bumped to `2026.8.19`, the version verified to return full-quality formats.

  > The #1 fix for a YouTube 403 or "page needs to be reloaded" remains **updating
  > yt-dlp** (`ytmd --update-engine`); those errors are almost always a lagging engine,
  > not a config problem.
- **The guide check passes on `main` again** (dev tooling; no runtime change). One of its unit
  tests held a deliberately broken `CLAUDE.md` section citation in its source, and the check, which
  reads every tracked file, failed on it (exit 1). The test now spells the section sign as an
  escape.

## [0.2.1] - 2026-06-13

A hotfix release that makes ffmpeg handling robust outside the bundled `.exe`
path and carries a small GUI quality-of-life change. The public core API is
unchanged.

### Added
- **GUI retains the last format selection across downloads.** After a download
  finishes, the MP4/MP3/WAV checkboxes keep the user's previous choice instead
  of resetting to WAV-only, so repeated downloads of the same kind no longer
  require re-ticking the box.

### Fixed
- **ffmpeg is now pinned for yt-dlp via `ffmpeg_location`.** Discovery is
  centralized through `postprocess/ffmpeg.py` and the resolved path is passed to
  yt-dlp on both extraction and download, so MP3/WAV extraction and MP4
  video+audio merging work when `ytmd` is used as a library (not just from the
  GUI/CLI entry points that tweak `PATH` at startup).
- **Downloads fail fast with clear guidance when ffmpeg is missing** instead of
  aborting deep in yt-dlp with a cryptic "ffmpeg is not installed". A
  `PostProcessError` now explains how to install ffmpeg (run
  `scripts/fetch_ffmpeg.py` on Windows, or a package manager on macOS/Linux).
- New `find_ffmpeg()` returns `None` when no real binary exists (unlike
  `locate_ffmpeg()`, which still returns a bare name for PATH resolution), and
  `configure_ffmpeg()` returns `None` rather than wiring up a non-existent path.

## [0.2.0] - 2026-06-12

A full refactor and restructure: the flat two-file script becomes an installable
`ytmd` package with a reusable core, a config-driven 403 recovery layer, a real CLI,
a test/lint/type/CI net, and a `docs/` guide set. The public core API
(`YouTubeMediaDownloader`, `download_audio_mp3/wav`, `download_video_mp4`,
`convert_mp3_to_wav`) is preserved. See
`.tasks/analysis/20260603_refactor-and-restructure/` for the design history.

### Added
- **Installable `ytmd` package** under `src/` with `pyproject.toml`, console
  scripts `ytmd` (CLI) and `ytmd-gui` (GUI), and `python -m ytmd`.
- **Real command-line interface**: `ytmd <url> --mp3/--wav/--mp4 -o DIR --name N --proxy P`
  (the bare `ytmd <url>` still prints title + available formats).
- **Config-driven 403 recovery** (`ytmd/resilience/clients.yaml`): player clients,
  format selectors, and the fallback ladder are now editable data, not hard-coded
  Python.
- **`--update-engine`** (CLI) and **Help → Update download engine** (GUI) to update
  yt-dlp — the most effective fix for YouTube 403s.
- Test suite (pytest), lint (ruff), type-check (mypy), GitHub Actions CI, and a
  pre-commit config.
- **`docs/` documentation set** indexed from `docs/index.md` and linked from the README:
  installation, usage, configuration (`clients.yaml`), troubleshooting (the HTTP 403
  playbook), architecture, library API, and contributing/building guides.
- `LICENSE` (MIT), `AGENTS.md`, `CLAUDE.md`.

### Changed
- **Minimum Python is now 3.10** (was 3.9). The `yt-dlp-ejs` JS-runtime dependency
  requires Python ≥3.10, so 3.9 had no installable candidate and broke `pip install`
  / CI; the CI matrix now runs 3.10–3.13.
- Decomposed the single `YouTubeMediaDownloader` god class into focused modules
  (`core/`, `resilience/`, `postprocess/`), with the GUI split into a view +
  shared `DownloadController`.
- Extraction is now **lazy** (`probe()`), so constructing a downloader does no
  network I/O.
- Dependencies are declared in `pyproject.toml` (UTF-8) with a generated
  `requirements.lock`, replacing the UTF-16 `pip freeze` `requirements.txt`.
- yt-dlp is invoked with its own per-client headers by default; the custom
  user-agent pool is now opt-in via `clients.yaml`.

### Fixed
- Browser-cookie auth was silently ignored (wrong yt-dlp option key); it now uses
  the correct `cookiesfrombrowser` tuple.
- The library no longer reconfigures the global root logger on construction.

### Removed
- The dead `use_incognito` flag.
- `ffmpeg.exe` is no longer committed to the repo (fetched via
  `scripts/fetch_ffmpeg.py` or taken from PATH).

## [v0.1.0] - 2025-05-29

### Added
- **Initial release** of YouTube Media Downloader
- **GUI Application** built with Tkinter for user-friendly YouTube media downloading
- **Multi-format support**: Download YouTube content as MP4 video, MP3 audio, or WAV audio
- **Automatic incognito cookie extraction** using Chrome browser (no manual cookie management required)
- **Progress tracking** with real-time download progress bars and status updates
- **Rate limiting** to prevent YouTube restrictions (30-second minimum interval between downloads)
- **Automatic filename sanitization** to handle special characters and long titles
- **Playlist URL handling** - automatically extracts individual video URLs from playlist links
- **Error handling** with user-friendly error messages for common YouTube restrictions
- **Cross-platform support** (Windows, Linux, macOS)
- **Standalone executable** build support using PyInstaller (Windows)
- **FFmpeg integration** for audio conversion and video processing
- **Threaded downloads** to keep GUI responsive during downloads
- **Output directory selection** with browse functionality

### Technical Features
- **Core library** (`youtube_downloader.py`) with YouTubeMediaDownloader class
- **Privacy-focused workflow** using incognito browser sessions
- **Robust error handling** for unavailable videos, region restrictions, and copyright issues
- **Format availability detection** before download attempts
- **MP3 to WAV conversion** capability using pydub
- **Unicode filename support** with proper sanitization

### Dependencies
- Python 3.8+
- yt-dlp for YouTube downloading
- pydub for audio processing
- audioop-lts for audio operations (Python 3.13+ compatibility)
- FFmpeg for media conversion
- Chrome browser for cookie extraction

### Build System
- PyInstaller configuration for creating standalone Windows executables
- Virtual environment setup for development
- Requirements.txt for dependency management

[Unreleased]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.3.0-alpha.2...v0.3.0
[0.3.0-alpha.2]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.2.1...v0.3.0-alpha.2
[0.2.1]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/waweiwoowu/youtube-media-downloader/compare/v0.1.0...v0.2.0
[v0.1.0]: https://github.com/waweiwoowu/youtube-media-downloader/releases/tag/v0.1.0

