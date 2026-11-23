# AGENTS.md — youtube-media-downloader Engineering Guide

Authoritative engineering guide for this repository. Read it before making non-trivial
changes — it overrides anything inferred from the code.

---

## §1 — Repository Overview

A small, single-developer **desktop app + CLI** that downloads and converts YouTube videos/audio to
**MP4 / MP3 / WAV**, built on `yt-dlp` + `ffmpeg`, with a **Tkinter** GUI. The code is an
installable `ytmd` package under `src/`; a reusable core library is driven by a thin GUI and a CLI
through a shared controller.

The 2026-06 refactor that produced this layout is recorded under
`.tasks/analysis/20260603_refactor-and-restructure/` (read-only history; start at `00_overview.md`).
The auto-update-engine feature is designed under `.tasks/analysis/20260828_auto-update-engine/`
(start at `00_overview.md`).

End-user and contributor guides live under `docs/` (start at `docs/index.md`): installation, usage,
configuration (`clients.yaml`), troubleshooting (the 403 playbook), architecture, the library API, and
contributing/building. This file (`AGENTS.md`) remains authoritative for engineering rules; keep `docs/`
in sync when behavior changes.

---

## §2 — Getting Started

### Prerequisites
- Python **3.10+**. The floor is 3.10 because `yt-dlp-ejs` requires it.
- `ffmpeg` on PATH, or `python scripts/fetch_ffmpeg.py` (Windows) to place `ffmpeg.exe` at the repo root.

### Setup
```bash
python -m venv .venv
.venv\Scripts\activate                # Windows  (source .venv/bin/activate elsewhere)
pip install -e ".[dev]"               # app + dev tooling
```
Windows convenience: `install.bat` (venv + install), `run_gui.bat` (launch GUI). These `.bat` files
are **thin bridges** to the Python entry points — one-liners that spare you `.venv\Scripts\activate`
plus the full command; keep them logic-free and put behavior in Python. A reference to "`run_gui.bat`"
means the Python it launches (`ytmd.launcher`, which supervises the GUI), not the script itself.

### Run
```bash
ytmd-gui              # GUI via the launcher (= python -m ytmd.launcher)
ytmd <url> --mp3 --mp4 -o ./out       # CLI download
ytmd <url>            # CLI extract-only (title + available formats)
ytmd --check-engine   # engine version + whether an update is recommended
ytmd --update-engine  # update yt-dlp (--channel nightly for pre-releases)
```

---

## §3 — Project Structure

```
src/ytmd/
├── __init__.py          # re-exports YouTubeMediaDownloader, __version__
├── __main__.py          # python -m ytmd -> cli.main
├── cli.py               # argparse CLI (download, --check-engine, --update-engine)
├── controller.py        # DownloadController: orchestration shared by GUI + CLI
├── downloader.py        # YouTubeMediaDownloader — the core orchestrator
├── errors.py            # typed exception hierarchy + friendly_message / is_forbidden
├── launcher.py          # supervisor: runs the GUI, applies engine updates between runs
├── core/                # url.py, sanitize.py, formats.py, quality.py (pure domain logic)
├── resilience/          # the 403 story + the engine updater (clients.yaml, policy, engine, …)
├── postprocess/         # ffmpeg.py (discovery + configure_ffmpeg), convert.py (mp3->wav)
└── gui/                 # app.py (Tk view), __init__/__main__
tests/                   # pytest (unit/), conftest.py
scripts/                 # fetch_ffmpeg.py, build_exe.py, launch_gui.py
docs/                    # human-facing guides (start at docs/index.md)
pyproject.toml           # packaging + tool config; requirements.lock is the pinned set
```

Module boundaries: `core/` and `resilience/strategies.py`/`policy.py` are **pure** (no network, no
global state); only `downloader.py` touches yt-dlp's network calls. Keep it that way. Nothing the
launcher or `ytmd --update-engine` imports may load `yt_dlp` (`ytmd/__init__.py` and `controller.py`
import the downloader lazily for this reason; `tests/unit/test_launcher.py` guards it) — a process that
has loaded it holds files pip must replace.

---

## §4 — Core Library Conventions (`downloader.py`)

- **Public API** (keep stable — the GUI/CLI depend on it):
  `YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)`, `.safe_title`,
  `.available_formats`, `.download_audio_mp3/wav(out, name)`, `.download_video_mp4(out, name)`,
  `.convert_mp3_to_wav(path)`. Additive since: `.quality_options`, and the optional
  `download_audio_mp3(..., bitrate=)` / `download_video_mp4(..., max_height=)` arguments.
- **Quality is a user choice, not a 403 knob.** A `QualitySelection` (`core/quality.py`) rides
  through `_download` unchanged across every ladder attempt. The MP4 cap is a yt-dlp
  `format_sort` (`res:N`), never a rewritten selector, so `clients.yaml` stays authoritative.
- **Construction does no network I/O.** Extraction is lazy: `probe()` runs once on first access to
  `.info` / `.safe_title` / `.available_formats` (all properties) or the first download.
- **One download path.** The three formats are a `FormatProfile` table (`core/formats.py`); a single
  `_download(profile, ..., params)` handles all of them. Don't reintroduce per-format methods.
- **Typed errors** (`errors.py`): code raises `ForbiddenError` (403), `NetworkError` (YouTube
  unreachable: DNS / connection / timeout — classified before the 403 check, never walks the ladder),
  `ExtractionError`, `FormatUnavailableError`, `PostProcessError` — branch on types, never on
  `"403" in str(e)`.
- **No 403 retry logic by hand** — it goes through the resilience policy (§5).
- **Logging:** the library only does `logging.getLogger(__name__)`. Entry points (`cli.main`,
  `gui.app.main`) call `logging.basicConfig` and honor `YTMD_LOG_LEVEL`.
- Rate limiting (`MIN_DOWNLOAD_INTERVAL = 30s`) and Unicode-preserving filename sanitization are
  intentional — keep them.

---

## §5 — The 403 / "Forbidden" Problem (read before touching downloads)

403s recur whenever YouTube changes its site/player. The recovery is **config-driven** — do not
re-hard-code a ladder in Python.

1. **Update `yt-dlp` first.** *Help → Update download engine* in the GUI, `ytmd --update-engine`, or
   `pip install -U "yt-dlp[default]"`; try the nightly channel if stable doesn't fix it yet. Most 403s
   are yt-dlp lagging an upstream change and need no code edit.
2. **Edit `src/ytmd/resilience/clients.yaml`** — the format selectors and the ordered recovery
   `ladder` (cookie sources, player clients, proxy, format fallbacks) are data. Add/reorder steps there.

How it works (`resilience/`):
- `config.py` loads `clients.yaml`; `strategies.py` turns an `AttemptParams` into a yt-dlp options
  overlay (pure — no instance mutation); `policy.py`'s `run_with_resilience` runs the base attempt
  and, on `ForbiddenError`, walks the ladder (fail-fast on a non-403 first attempt; tolerant of
  per-step failures); `engine.py` checks and updates yt-dlp.
- UA headers are **off by default** (yt-dlp uses its own per-client headers); re-enable via
  `user_agents.enabled` in the YAML.
- **A ladder-exhausted 403 is re-raised as a typed `ForbiddenError`** (carrying the friendly "update
  the engine" message), not a bare `Exception`, so front-ends can branch on it. The GUI catches it on
  both fetch and download and **offers to update the download engine**, through the restart flow below.
- **Engine self-update (source/venv installs).** pip can't hot-reload an imported `yt_dlp`, so an update
  needs a fresh process: `run_gui.bat` / `ytmd-gui` start `ytmd.launcher`, which runs the GUI as a
  child. Every GUI update action (menu, startup notice, 403 prompt) exits with `EXIT_UPDATE_REQUESTED`
  (42) — refused while a download runs — and the launcher updates on the remembered channel, records the
  outcome, and relaunches. A daily, fail-silent startup check (`controller.check_engine`) shows a notice
  when PyPI has a newer release. Per-user state (channel, throttle, last update) lives **outside the
  repo** in `resilience/engine_state.py`'s file — the channel is not a `clients.yaml` setting. Frozen
  builds can't self-update (`engine.can_self_update()`). Design:
  `.tasks/analysis/20260828_auto-update-engine/`.

Design rationale: `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`.

---

## §6 — GUI & CLI Conventions

- **Shared controller.** `controller.DownloadController` owns the orchestration (`fetch_info`,
  `run_downloads` — including the "mp3 + wav downloads the mp3 once then converts" rule) and the
  GUI's threading (`*_async` helpers). The GUI and CLI both drive it; put orchestration there, not in
  a front-end.
- **GUI view (`gui/app.py`) is view-only.** Widgets + UI state; all work goes through the controller;
  callbacks marshal back onto the Tk thread via `root.after`. Never block the Tk main loop.
- **CLI (`cli.py`)** is argparse-based and reuses the controller. `ytmd <url>` with no format flags
  is extract-only.
- **The supervised GUI never runs pip.** With `YTMD_LAUNCHER=1` it requests updates by exiting 42 (see
  §5); the in-process update is only the fallback for `python -m ytmd.gui` run directly.

---

## §7 — ffmpeg

- yt-dlp and the MP3 → WAV conversion (`postprocess/convert.py`) both shell out to ffmpeg. Discovery
  + PATH are centralized in `postprocess/ffmpeg.py` (`find_ffmpeg`, `locate_ffmpeg`,
  `configure_ffmpeg`); the CLI/GUI entry points call `configure_ffmpeg()` once at startup. Don't
  re-implement ffmpeg discovery elsewhere.
- **Only `ffmpeg` is required — never `ffprobe`.** `scripts/fetch_ffmpeg.py` and the frozen build ship
  `ffmpeg.exe` alone, so the conversion calls ffmpeg directly (pydub, which probed with ffprobe first,
  was dropped for this). Don't add a dependency that needs ffprobe.
- `ffmpeg.exe` is **not** committed — fetch it (`scripts/fetch_ffmpeg.py`) or rely on PATH. The
  PyInstaller build bundles it from the local copy.

---

## §8 — Dependencies & Packaging

- `pyproject.toml` is the single source of truth: runtime deps (`yt-dlp[default]`, `yt-dlp-ejs`,
  `pyyaml`), `dev` and `build` extras, and the `ytmd` / `ytmd-gui`
  entry points. `requirements.lock` (UTF-8, generated by `pip-compile`) is the pinned reproducible set.
- Do **not** reintroduce a hand-edited or UTF-16 `requirements.txt`.

---

## §9 — Build (standalone `.exe`)

```bash
python scripts/fetch_ffmpeg.py     # ffmpeg.exe at repo root
python scripts/build_exe.py        # -> dist/YouTubeMediaDownloader.exe
```
`build.bat` is a thin shim over `build_exe.py`. The build bundles `clients.yaml` (package data) and
collects all `ytmd` submodules. The frozen build can't update its download engine
(`engine.can_self_update()` is `False`; the GUI shows a "run from source" notice) — engine
self-update is a source/venv feature.

---

## §10 — Tooling & CI

- **Tests:** `pytest` (network tests are marked `network` and excluded by default; run with
  `pytest -m network`). Keep the pure modules unit-tested without the network. Tests must never touch
  the real per-user engine state (`tests/conftest.py` isolates it).
- **Lint/type:** `ruff check .` and `mypy src` must pass. `.pre-commit-config.yaml` runs them on commit.
- **CI:** `.github/workflows/ci.yml` is one `check` job (the private repo bills each job rounded up to a
  minute). Its first step, `.github/scripts/ci_plan.py`, picks ruff / mypy / pytest from the changed
  files and fails open to "everything". Python 3.10 + 3.14 run on PRs and `main`; 3.10–3.14 run on
  manual runs and `v*` tags. Docs-only changes start no run. Keep it green. Rules (details in
  `docs/contributing.md#continuous-integration`):
  - a test that reads a file outside `src/` and `tests/` must be registered in the planner's `TEST_INPUTS`;
  - never add a path a check reads to the workflow's `paths` negations, and remove those filters if
    checks ever become required (they're only safe because the Free plan has no branch protection);
  - merge a PR only after its CI run passes, one at a time: the `main` push run then skips checks
    for a tree the PR already verified (`verified-tree-<hash>` artifact).

---

## §11 — Task Tracking & Changelog

- `.tasks/analysis/` — technical analysis artifacts under `YYYYMMDD_<name>/`; treat date-stamped
  folders as read-only history.
- **`CHANGELOG.md` is updated on every code change — this is mandatory, not optional.** It follows
  [Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org). Whenever a change
  modifies code (a feature, implementation, fix, refactor, or removal), add a matching entry under the
  `## [Unreleased]` heading in the correct group (`Added` / `Changed` / `Fixed` / `Removed`), creating
  the group if it doesn't exist yet. Do this in the **same turn** as the code change, before ending the
  response — don't defer it to release time. Pure non-code edits (docs, comments, the changelog itself)
  don't need an entry. Current release: `0.2.1`.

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
