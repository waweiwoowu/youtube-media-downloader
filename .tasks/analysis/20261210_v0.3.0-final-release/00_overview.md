# v0.3.0, the final release: findings, scope and plan

**Date:** 2026-12-10, revised 2026-12-11 and 2026-12-16
**Author:** engineering analysis pass (Claude)
**Branch:** analyzed on `docs/status-after-v0.3.0-alpha.2` at `ebfb263`, whose tree is the same as `origin/main`
`efefca7` (the merge of PR #23). Outside this folder, only its row in `.tasks/analysis/README.md` was added. Both
reach `main` on `docs/v0.3.0-final-release-plan`, before Phase A.
**Scope:** finish the 0.3.0 cycle and make the repository public. This is the **last planned work on this repo**: a
separate, more general system takes over new features. So the plan holds only small fixes, one small feature, an
easier start for people who don't program, and what a public release needs. Anything bigger is out of scope (`02` §6).
**Status:** all decisions made (`05`). G1–G8 on 2026-12-11 and G9–G14 on 2026-12-16, all as recommended except
G12, where the owner chose `README_zh.md`. Phases A–E are merged, and the owner's check of D passed; Phase F's steps 1–5 are done: `v0.3.0` is released and the repository is public (2026-12-22). Step 6, the last docs-only branch, is merged, and the public repository was re-created without a personal e-mail address its commits carried (`04`, As built); step 7, the archive, is the owner's.
**Verified against:** yt-dlp 2026.10.26 (the development venv) and PyPI's 2026.12.6; Python 3.14.2; ffmpeg 8.1.1;
the GitHub repository on 2026-12-10; the install and start path on 2026-12-11.

---

## The verdict

**The app is in good shape and needs little.** The 0.3.0 cycle already delivered quality choice, engine self-update
and the audio fix (`v0.3.0-alpha.2`).

**One real bug appeared since then, outside the repo.** yt-dlp 2026.10.26 and later require **Python 3.11**, while
this project still says 3.10:

- On 3.10, the engine can't update past 2026.10.21.
- The app still offers the update, at startup and after every 403, and the update does nothing.

That, a small guard against the next Python bump, and a refreshed lock file are the must-dos.

**Two small features are worth adding before the end:**
- **Tags and cover art** in MP3 and MP4 (option O2 of the 20261111 analysis).
- **A "compatible MP4" choice** (H.264, up to 1080p). Today's default MP4 is often AV1: one measured download was AV1
  at 3840×2160, which older phones, TVs and editors can't play.

**Going public:** the git history holds an `ffmpeg.exe` from 2025-05-26 to 2026-06-03, a GPLv3 shared build, plus
personal identity data in commit metadata. Decided: a fresh public repository made from a filtered copy (`03` §2).

## Added on 2026-12-11

The owner asked for four changes; each became a decision (`05` G9–G12):
- drop the `.exe` build;
- rename `run_gui.bat`;
- hide the console window;
- a simple Chinese README.

Looking at the install and start path for them turned up more (`01` F15–F22):

- **A bug:** answering Y to `install.bat`'s *"recreate it?"* cancels instead (F15). It was reproduced here. A2's
  advice to "run install.bat again" depends on the fix.
- **Two manual steps scripts can do:**
  - yt-dlp now needs a JavaScript runtime for YouTube, and pip can install Deno through yt-dlp's own `deno` extra
    (F18, G13);
  - ffmpeg can be fetched by `install.bat` with the repo's existing script, from gyan.dev or its GitHub mirror (F17,
    G14).
- **Two things a beginner meets on Windows:**
  - Smart App Control can block `.bat` files unzipped from a downloaded ZIP, unless the ZIP is unblocked first (F20);
  - python.org's install manager now gives new users Python 3.15, which CI doesn't test yet (F21).

With these, a person who doesn't program needs four steps: install Python, unblock and unzip, `install.bat`,
`start.bat`. `07` drafts that page in Traditional Chinese.

## The plan in one table

| Phase | What | Lands as | Effort |
|---|---|---|---|
| **A** | Python 3.11 floor (CI adds 3.15); an engine check that knows when this Python is too old; the inert `min_version` becomes the real dependency floor; a fresh lock file | `fix/engine-python-floor` | S |
| **B** | Tags and cover art for MP3/MP4 (on by default, can be turned off); optional "Compatible MP4 (H.264)" | `feat/tags-and-compatible-mp4` (umbrella, two sub-branches) | S–M |
| **C** | Typed errors for the last two bare `Exception`s; a 403 check by HTTP status; one opt-in network smoke test | `refactor/final-cleanups` | S |
| **D** | **New:** drop the `.exe` build; fix `install.bat`, which also checks Python and fetches ffmpeg; Deno comes with the app; `start.bat` opens the window without a console, with a log file | `feat/windows-install-and-start` | M |
| **E** | Ready for the public: README, **`README_zh.md`**, status, CI comments, design index | `docs/public-release` | S |
| **F** | Release `v0.3.0`, publish, archive two weeks later | `release/v0.3.0`, then GitHub | S |

Phases D–F were renumbered on 2026-12-11 (`04`). Details: `04_implementation_plan.md`. The owner's prompt for the
first phase:
`proceed with Phase A in .tasks/analysis/20261210_v0.3.0-final-release/04_implementation_plan.md`.

## Decisions (details in `05`)

| # | Decision | Status |
|---|---|---|
| **G1** | The history before going public | **Decided:** a fresh public repository from a filtered copy |
| **G2** | Keep `.tasks/` and `.claude/` in the public repo | **Decided:** keep |
| **G3** | The new Python floor | **Decided:** 3.11 |
| **G4** | Tags and cover art | **Decided:** on by default, with a checkbox and `--no-tags` |
| **G5** | "Compatible MP4 (H.264)" | **Decided:** include, off by default |
| **G6** | Attach a Windows `.exe` to v0.3.0 | **Decided:** no |
| **G7** | Archive after the release | **Decided:** yes, after two weeks without a critical report |
| **G8** | Issues on the public repo | **Decided:** off |
| **G9** | The `.exe` build itself | **Decided:** remove everything, frozen-build code included |
| **G10** | `run_gui.bat`'s new name | **Decided:** `start.bat` |
| **G11** | How to hide the console | **Decided:** `pythonw` + a log file + a message after a crash |
| **G12** | The Chinese README | **Decided:** `README_zh.md`, one page in Traditional Chinese |
| **G13** | The JavaScript runtime | **Decided:** install Deno with the app (not on Windows on ARM) |
| **G14** | ffmpeg | **Decided:** `install.bat` downloads it when none is found |

## How to read this

| File | What it covers |
|---|---|
| `00_overview.md` | This page |
| `01_findings.md` | The current state, and every finding ranked, with evidence |
| `02_changes.md` | Each change of Phases A–E designed: files, behavior, tests, changelog; what is out of scope |
| `03_going_public.md` | The history problem and the way out; the content check; the README; GitHub settings; the `.exe`; archiving |
| `04_implementation_plan.md` | Phases A–F: branches, commits, gates, "done when", the owner's steps |
| `05_decisions.md` | G1–G14: the options weighed and what was decided |
| `06_evidence.md` | The commands, outputs and sources behind each claim |
| `07_readme_zh_draft.md` | The draft of `README_zh.md`, in Traditional Chinese |

Evidence labels, as in the earlier folders:
- **[code]**: read in this repo.
- **[run]**: a command run on 2026-12-10 or 2026-12-11.
- **[measured]**: numbers from a file or tool.
- **[docs]**: an official page.
