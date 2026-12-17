# AGENTS.md — youtube-media-downloader Engineering Guide

Authoritative engineering guide for this repository. Read it before making non-trivial
changes — it overrides anything inferred from the code. Each area's rules load when you touch its
files: `.claude/rules/resilience.md` (`resilience/`, `launcher.py`, `downloader.py`), `gui.md`,
`tests.md`, `ci.md` (`.github/`).

---

## §1 — Repository Overview

A single-developer **desktop app + CLI** that downloads YouTube videos/audio as **MP4 / MP3 / WAV**
with `yt-dlp` + `ffmpeg` and a **Tkinter** GUI. The installable `ytmd` package (`src/`) is a core
library that the GUI and CLI drive through a shared controller. Guides: `docs/index.md`. Status:
`docs/status.md`. Design history: `.tasks/analysis/README.md`.

- **Keep `docs/` in sync when behavior changes;** this file stays authoritative for the rules.
  Check: the branch that changes behavior updates its `docs/` page. Why: people read `docs/`.

---

## §2 — Getting Started

Setup and commands: `docs/installation.md`, `docs/usage.md`, `docs/contributing.md#dev-setup`.

- **Python 3.11 is the floor.** Check: `requires-python`; CI tests 3.11. Why: yt-dlp 2026.10.26 and
  later require it.
- **The `.bat` files (`install.bat`, `run_gui.bat`, `build.bat`) only create or find the venv and
  run one Python command;** all behavior lives in Python. Why: batch is Windows-only and untested. "`run_gui.bat`" means the Python it launches
  (`ytmd.launcher`, which supervises the GUI).

---

## §3 — Project Structure

The package layout: `docs/architecture.md#package-layout`.

- **`core/` and `resilience/strategies.py`/`policy.py` are pure** (no network, no global state);
  only `downloader.py` touches yt-dlp's network calls. Check: none imports `yt_dlp` or the
  downloader. Why: they stay testable offline.
- **Nothing the launcher or `ytmd --update-engine` imports may load `yt_dlp`;** `ytmd/__init__.py`
  and `controller.py` import the downloader lazily. Check: `tests/unit/test_launcher.py`. Why: a
  process that has loaded it holds files pip must replace.

---

## §4 — Core Library Conventions (`downloader.py`)

- **Keep the public API stable, or provide thin wrappers** (the GUI/CLI depend on it):
  `YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)`, `.safe_title`,
  `.available_formats`, `.download_audio_mp3/wav(out, name)`, `.download_video_mp4(out, name)`,
  `.convert_mp3_to_wav(path)`. Also public: `.quality_options`, and the optional
  `download_audio_mp3(..., bitrate=, tags=)` / `download_video_mp4(..., max_height=, tags=, h264=)`
  arguments. Check: `tests/unit/test_api.py`.
- **Quality is a user choice, not a 403 knob.** A `QualitySelection` (`core/quality.py`) rides
  through `_download` unchanged across every ladder attempt; the MP4 cap and the H.264 preference
  are a yt-dlp `format_sort` (`vcodec:h264`, `res:N`), never a rewritten selector, and tags and
  cover art are post-processors appended to the profile's own. Why: `clients.yaml` stays
  authoritative.
- **Construction does no network I/O;** `probe()` runs once, on first access to `.info` /
  `.safe_title` / `.available_formats` (all properties) or the first download. Check:
  `tests/unit/test_probe.py`.
- **One download path:** a `FormatProfile` table (`core/formats.py`) and one
  `_download(profile, ..., params)`; no per-format methods. Why: a fix reaches all three formats.
- **Raise and branch on typed errors** (`errors.py`), never on `"403" in str(e)`: `ForbiddenError`
  (403), `NetworkError` (YouTube unreachable: DNS / connection / timeout; classified before the 403
  check, never walks the ladder), `ExtractionError`, `FormatUnavailableError`, `PostProcessError`.
  Check: `tests/unit/test_errors.py`.
- **No 403 retry logic by hand;** it goes through the resilience policy (§5). Check: only
  `downloader.py` calls `run_with_resilience`.
- **The library never calls `logging.basicConfig`;** it only does `logging.getLogger(__name__)`.
  Check: only the entry points (`cli.main`, `gui.app.main`) call it, and they honor
  `YTMD_LOG_LEVEL`. Why: a library that configures the root logger overrides its host's logging.
- **Keep the rate limit (`MIN_DOWNLOAD_INTERVAL = 30s`) and Unicode-preserving filename
  sanitization.** Why: YouTube rate-limits; non-Latin titles keep their names.

---

## §5 — The 403 / "Forbidden" Problem (read before touching downloads)

403s recur whenever YouTube changes its site/player. How the recovery works:
`.claude/rules/resilience.md`.

- **Fix a 403 in this order:** update `yt-dlp` (`ytmd --update-engine`; stable, then nightly), then
  edit `src/ytmd/resilience/clients.yaml`, then code. Why: most 403s are yt-dlp lagging an upstream
  change. The steps: `docs/troubleshooting.md#http-403--forbidden`.
- **The recovery is config-driven: never re-hard-code a ladder in Python.** Check: player clients
  and cookie sources appear only in `clients.yaml`. Why: a 403 fix stays a data edit.
- **A ladder-exhausted 403 is re-raised as a typed `ForbiddenError`** (carrying the friendly "update
  the engine" message), not a bare `Exception`; the GUI catches it on fetch and download and
  **offers to update the download engine**. Check: `tests/unit/test_probe.py`,
  `tests/unit/test_download.py`. Why: front-ends branch on it.

Design rationale: `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`.

---

## §6 — GUI & CLI Conventions

- **Orchestration lives in `controller.DownloadController`;** the GUI and CLI only drive it. It owns
  `fetch_info`, `run_downloads` (including "mp3 + wav downloads the mp3 once then converts") and the
  GUI's threading (`*_async` helpers). Check: `tests/unit/test_controller.py`. Why: both front-ends
  get every change.
- **The CLI (`cli.py`) is argparse on the same controller;** `ytmd <url>` with no format flags is
  extract-only. Check: `tests/unit/test_cli.py`.
- **GUI view and the supervised GUI:** `.claude/rules/gui.md`.

---

## §7 — ffmpeg

- **ffmpeg discovery lives only in `postprocess/ffmpeg.py`** (`find_ffmpeg`, `locate_ffmpeg`,
  `configure_ffmpeg`); the CLI/GUI entry points call `configure_ffmpeg()` once at startup. yt-dlp and
  `postprocess/convert.py` both shell out to ffmpeg. Check: no other module searches for it.
- **Only `ffmpeg` is required — never `ffprobe`:** `scripts/fetch_ffmpeg.py` and the frozen build
  ship `ffmpeg.exe` alone. Check: no dependency needs ffprobe (pydub was dropped for this).
- **`ffmpeg.exe` is not committed:** fetch it (`scripts/fetch_ffmpeg.py`) or rely on PATH; the
  PyInstaller build bundles the local copy. Check: `.gitignore` lists it.

---

## §8 — Dependencies & Packaging

- **`pyproject.toml` is the single source of truth** for deps, extras and the `ytmd` / `ytmd-gui`
  entry points; `requirements.lock` (UTF-8, generated by `pip-compile`) is the pinned set. Don't
  add a hand-edited `requirements.txt`. Why: a second list drifts.

---

## §9 — Build (standalone `.exe`)

Build steps: `docs/contributing.md#building-the-standalone-exe`.

- **Engine self-update is a source/venv feature.** The frozen build can't update its download engine
  (`engine.can_self_update()` is `False`; the GUI shows a "run from source" notice). Why: yt-dlp is
  baked into the `.exe`, with no pip beside it.

---

## §10 — Tooling & CI

- **Tests:** `pytest` (offline by default) must pass; the test rules: `.claude/rules/tests.md`. A
  guard change also runs `node --test ".claude/hooks/*.test.mjs"`.
- **Guides:** after a Markdown change, `python scripts/check_guides.py` must pass (section citations,
  links and anchors, area-guide sizes).
- **Lint/type:** `ruff check .` and `mypy src` must pass. `.pre-commit-config.yaml` runs them on commit
  once its hook is installed (`docs/contributing.md#pre-commit`); without the hook, run them yourself.
- **CI** (`.github/workflows/ci.yml`, one `check` job) **stays green.** What runs when:
  `docs/contributing.md#continuous-integration`; editing the CI files: `.claude/rules/ci.md`.
- **A test that reads a file outside `src/` and `tests/` is registered in the planner's
  `TEST_INPUTS`.** Why: otherwise a change to that file alone won't run pytest.
- **Merge a PR only after its CI run passes, one at a time.** Why: the `main` push run then skips
  checks for a tree the PR already verified (`verified-tree-<hash>` artifact).

---

## §11 — Task Tracking & Changelog

- **Dated folders (`.tasks/analysis/YYYYMMDD_<name>/`) are read-only history,** apart from their
  status line, "as built" notes and `records/`; `.tasks/analysis/README.md` keeps their status.
- **Every code change adds a `CHANGELOG.md` entry in the same turn,** not at release time
  ([Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org)): a feature,
  implementation, fix, refactor or removal goes under `## [Unreleased]` in its group (`Added` / `Changed` / `Fixed` /
  `Removed`; create it if missing). Docs, comments and the changelog itself need none. Check: a
  branch that changes `src/` changes `CHANGELOG.md`. Current release: `docs/status.md#release`.

---

## §12 — Working Agreements

### What a session may do with git: the standing grant

This section is the owner's standing ask: it is the permission the harness waits for before a
commit or a push. A session **may always** work on a branch of its own: create it from `main`,
commit on it, merge its own sub-branches into its own umbrella, delete its own branches once
`origin/main` contains them, and push its branch at hand-over. It needs no permission in the
prompt. It may **never**:
- commit to, merge into or push `main`;
- create, move or push a tag;
- publish, edit or delete a GitHub release, or publish a `.exe` build;
- merge a pull request;
- force-push, or amend, rebase or otherwise rewrite a commit it has pushed;
- skip a hook (`--no-verify`);
- delete a remote branch;
- change a repository, Actions or Dependabot setting;
- commit secrets, `ffmpeg.exe`, or generated or ignored artifacts (`downloads/`, `dist/`, `build/`,
  `__pycache__/`, the venv).

Those are the owner's, asked for one at a time, by name.

**The trigger:** `proceed with <phase> in <plan file>` (a plan under `.tasks/analysis/`), or a
described fix. The session then:
1. **Reads** the phase, the plan's `00_overview.md`, and the guide of every area it will touch.
2. **Checks the live git state** at every turn and before each commit, and **starts from the
   remote**: `git fetch --prune origin`. Then, by where it is:
   - on `main`, or on its own earlier branch once `git branch --merged origin/main` lists it:
     `git switch main`, `git pull --ff-only origin main`, `git branch -d <that branch>`;
   - on the plan's umbrella with phases left: it stays, and merges `origin/main` in if it moved;
   - anything else (someone else's branch, unrelated work, a dirty tree it didn't make): it reports
     and stops.
3. **Picks the branch shape.** A plan with phases gets one umbrella `<type>/<name>` and one
   sub-branch per phase, `<type>/<name>-<phase>`, merged into it with `git merge --no-ff`. A
   one-off task gets one branch from `main`. Types: `feat` `fix` `refactor` `docs` `chore` `ci`
   `release`. A branch switch is its own command, never chained before a commit.
4. **Commits as it goes:** one concern per commit; files staged by path; the gate green first
   (§10); Conventional Commits with no emojis; the message written to a file and committed with
   `git commit -F <file>`.
5. **Updates the records** in the same branch:
   - the plan's notes and its row in `.tasks/analysis/README.md`;
   - `CHANGELOG.md` `[Unreleased]` for any code change (§11);
   - every doc the change made wrong.
6. **Ends every turn** with the live state (branch, ahead/behind `origin`, uncommitted files) and
   the owner's next steps as a numbered list, the last one the next prompt.
7. **Hands over** a finished branch:
   - pushes it (`git push -u origin <branch>`);
   - prints the PR title and description in two fenced blocks;
   - saves the description to a file;
   - gives the one `gh pr create` command, with that file's full path.

   The owner reviews, waits for CI and merges.

A description has five parts:
- a summary;
- the commits;
- the verification (what ran, what didn't, and why);
- what a release or the owner's machine needs (an engine update, a setting, or "nothing");
- what is left.

Why `--no-ff`: it keeps one merge commit per phase, so a phase can be read and reverted as a unit.
`main` takes a merge commit, never a squash or a rebase, so those phase commits survive. An agent's
commits keep its `Co-Authored-By` trailer.

- **Don't silently diverge from a `.tasks/` plan;** update it when the direction changes.
