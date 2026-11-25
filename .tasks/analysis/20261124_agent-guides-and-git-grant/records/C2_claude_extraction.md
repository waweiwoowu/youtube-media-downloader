# Record C2 — Phase C2: the `CLAUDE.md` skeleton and its extraction audit

**Date:** 2026-11-24
**Branch:** `docs/agent-guides-restructure-c2-claude-skeleton`, from the umbrella
`docs/agent-guides-restructure` at `41d851f` (the C1 merge). Before branching:
`git fetch --prune origin`. The session was on the umbrella with phases left, so it stayed. The owner
had pushed the umbrella after C1 (it tracks `origin/docs/agent-guides-restructure`, level), and
`origin/main` was still `bdc327f`, so there was nothing to merge in.
**Plan:** `08_implementation_plan.md`, Phase C, C2
**Session permission:** the standing grant in `AGENTS.md` §12.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| C2.1 | `c0d711c` | `docs(agents): allow thin wrappers in the public-API rule` | `AGENTS.md` |
| C2.2 | `97eab9d` | `docs(claude): reduce CLAUDE.md to the session skeleton` | `CLAUDE.md` |
| C2.3 | (this commit) | `docs(analysis): record the CLAUDE.md extraction audit` | this file, `.tasks/analysis/README.md` |

The sub-branch is merged into the umbrella with `git merge --no-ff` after C2.3.

What each one did:
- **C2.1.** `03` §1 lists six details that only `CLAUDE.md` held. Five already had homes in `docs/`
  or were to be dropped. The sixth, "(or provide thin wrappers)" on the public API, had none yet: `03`
  §1 gives it to the §4 rule. It moved there before the reduction, so no commit drops it. §4 now
  reads "(keep stable, or provide thin wrappers — the GUI/CLI depend on it)".
- **C2.2.** `CLAUDE.md` is the `06` §2.2 draft, word for word (the script below compares them):
  - the `@AGENTS.md` import;
  - one pointer line: status, the design index, releases (`docs/releasing.md` exists since C1, so
    the link stays);
  - "Working in a session", its four bullets unchanged;
  - "Environment notes (the development machine)", five bullets. Each fact was re-checked on the
    day: Windows 11, Git Bash (`MINGW64_NT-10.0-26200`), Windows PowerShell 5.1.26100,
    `C:\Program Files\GitHub CLI\gh.exe` from both shells, Node v24.22.2, `core.autocrlf=true`, and
    `git ls-files --eol` showing `i/lf w/crlf` for both guides.

## The extraction audit

**Old place** is a line range of `CLAUDE.md` at `41d851f`. **Check** counts the key phrases found at
the new home, read from the blobs at C2.2 with whitespace collapsed; each row's old phrase was also
checked to be in the old file and gone from the new one. "Until C3" marks a home that C3 deletes
as a duplicate; the `docs/` home named first is the one that stays.

| # | Old place | Kind | Key phrase at the new home | New home | Check | Note |
|---|---|---|---|---|---|---|
| R00 | `CLAUDE.md` L5 | boilerplate | This file provides guidance to Claude Code (claude.ai/code) | dropped | removed | the `/init` line (S11) |
| R01 | `CLAUDE.md` L9-11 | rule | it overrides anything inferred from the code | `AGENTS.md` preamble (already there); the new `CLAUDE.md` pointer line | 2/2 |  |
| R02 | `CLAUDE.md` L11-12 | pointer | Design history and plans: `.tasks/analysis/README.md`, one row per design folder with its status | `AGENTS.md` §1 (already there, since A4); the new `CLAUDE.md` pointer line | 2/2 |  |
| R03 | `CLAUDE.md` L14-15 | pointer | live under `docs/` (start at `docs/index.md`) | `AGENTS.md` §1 (already there) | 1/1 |  |
| R04 | `CLAUDE.md` L15-16 | rule | keep `docs/` in sync when behavior changes | `AGENTS.md` §1 (already there) | 1/1 |  |
| R05 | `CLAUDE.md` L20-21 | description | **desktop app + CLI** | `AGENTS.md` §1 (already there) | 2/2 |  |
| R06 | `CLAUDE.md` L23-24 | description | quality choices + size estimates | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3 | 2/2 |  |
| R07 | `CLAUDE.md` L25 | description | YouTubeMediaDownloader — the core orchestrator | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3 | 1/1 |  |
| R08 | `CLAUDE.md` L26 | description | resilience/ # the 403 story | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3 | 2/2 |  |
| R09 | `CLAUDE.md` L27 | description | locate_ffmpeg + configure_ffmpeg (one discovery site) | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3 | 2/2 |  |
| R10 | `CLAUDE.md` L28 | description | DownloadController: orchestration shared by GUI + CLI | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3 | 1/1 |  |
| R11 | `CLAUDE.md` L29-31 | description | supervisor: runs the GUI, applies engine updates between runs | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3; exit 42 in `AGENTS.md` §5 | 3/3 |  |
| R12 | `CLAUDE.md` L32 | description | Tk view (widgets + UI state only) | `docs/architecture.md`, Package layout (already there); `AGENTS.md` §3 tree until C3 | 2/2 |  |
| R13 | `CLAUDE.md` L37 | procedure | **`install.bat`** | `docs/installation.md`, the `.bat` quick path (already there; `03` §1) | 2/2 | detail only in `CLAUDE.md` (`03` §1) |
| R14 | `CLAUDE.md` L38 | procedure | python -m venv .venv && .venv\Scripts\activate | `docs/index.md`, Quick reference (already there); `AGENTS.md` §2 until C3 | 1/1 |  |
| R15 | `CLAUDE.md` L39 | procedure | pip install -e ".[dev]" | `docs/contributing.md`, Dev setup (already there); `AGENTS.md` §2 until C3 | 1/1 |  |
| R16 | `CLAUDE.md` L42 | procedure | ytmd-gui | `docs/index.md`, `docs/installation.md` (already there); `AGENTS.md` §2 until C3 | 2/2 |  |
| R17 | `CLAUDE.md` L43 | procedure | --name song | `docs/usage.md` example (already there; `03` §1); `docs/index.md` | 2/2 | detail only in `CLAUDE.md` (`03` §1) |
| R18 | `CLAUDE.md` L44 | procedure | CLI extract-only (title + available formats) | `docs/index.md` (already there); `AGENTS.md` §2 until C3 | 1/1 |  |
| R19 | `CLAUDE.md` L45 | procedure | ytmd --check-engine | `docs/index.md` (already there); `AGENTS.md` §2 until C3 | 1/1 |  |
| R20 | `CLAUDE.md` L46 | procedure | ytmd --update-engine | `docs/index.md` (already there); `AGENTS.md` §2 until C3 | 2/2 |  |
| R21 | `CLAUDE.md` L48 | procedure | .venv\Scripts\python.exe -m pytest | the new `CLAUDE.md` environment notes; `docs/contributing.md`, Dev setup (`03` §1) | 2/2 | detail only in `CLAUDE.md` (`03` §1) |
| R22 | `CLAUDE.md` L49 | procedure | pytest -m network | `AGENTS.md` §10 (already there); `docs/contributing.md`, Tests | 2/2 |  |
| R23 | `CLAUDE.md` L50 | procedure | ruff check . | `AGENTS.md` §10 (already there); `docs/contributing.md`, Lint & types | 2/2 |  |
| R24 | `CLAUDE.md` L51 | procedure | mypy src | `AGENTS.md` §10 (already there); `docs/contributing.md`, Lint & types | 2/2 |  |
| R25 | `CLAUDE.md` L54 | procedure | python scripts/fetch_ffmpeg.py | `docs/contributing.md`, Building (already there); `AGENTS.md` §9 until C3 | 2/2 |  |
| R26 | `CLAUDE.md` L59 | description | 403s recur whenever YouTube changes its site/player | `AGENTS.md` §5 (already there) | 1/1 |  |
| R27 | `CLAUDE.md` L59-60 | rule | do not re-hard-code a ladder in Python | `AGENTS.md` §5 (already there) | 1/1 |  |
| R28 | `CLAUDE.md` L62-63 | rule | **Update `yt-dlp` first.** | `AGENTS.md` §5, step 1 (already there, with the `yt-dlp[default]` form) | 3/3 | **F1**: the wrong `pip` form is dropped |
| R29 | `CLAUDE.md` L64-65 | rule | **Edit `src/ytmd/resilience/clients.yaml`** | `AGENTS.md` §5, step 2 (already there) | 2/2 |  |
| R30 | `CLAUDE.md` L67-68 | description | `policy.py`'s `run_with_resilience` runs the base attempt | `AGENTS.md` §5, How it works (already there) | 1/1 | C3 moves it to the resilience rules |
| R31 | `CLAUDE.md` L68-69 | pointer | Design rationale: `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md` | `AGENTS.md` §5, Design rationale (already there) | 1/1 |  |
| R32 | `CLAUDE.md` L73-74 | rule | Don't reintroduce per-format methods | `AGENTS.md` §4 (already there) | 2/2 |  |
| R33 | `CLAUDE.md` L75-76 | rule | **Construction does no network I/O.** Extraction is lazy | `AGENTS.md` §4 (already there) | 1/1 |  |
| R34 | `CLAUDE.md` L77 | rule | call `logging.basicConfig` and honor `YTMD_LOG_LEVEL` | `AGENTS.md` §4 (already there) | 1/1 |  |
| R35 | `CLAUDE.md` L78 | rule | branch on types, never on `"403" in str(e)` | `AGENTS.md` §4 (already there) | 1/1 |  |
| R36 | `CLAUDE.md` L78-80 | rule | **A ladder-exhausted 403 is re-raised as a typed `ForbiddenError`** | `AGENTS.md` §5 (already there) | 2/2 |  |
| R37 | `CLAUDE.md` L81-82 | rule | UA headers are **off by default** | `AGENTS.md` §5 (already there) | 2/2 | C3 moves it to the resilience rules |
| R38 | `CLAUDE.md` L83-84 | rule | put orchestration there, not in a front-end | `AGENTS.md` §6 (already there) | 2/2 |  |
| R39 | `CLAUDE.md` L85-87 | rule | are **thin bridges** to the Python entry points | `AGENTS.md` §2 (already there) | 2/2 | **F3**: `CLAUDE.md`'s "one-line wrappers" goes; `AGENTS.md`'s "one-liners" is C5 (D16) |
| R40 | `CLAUDE.md` L87-89 | rule | means the Python it launches (`ytmd.launcher`, which supervises the GUI), not the script itself | `AGENTS.md` §2 (already there) | 1/1 |  |
| R41 | `CLAUDE.md` L90-91 | rule | pip can't hot-reload an imported `yt_dlp`, so an update needs a fresh process | `AGENTS.md` §5, Engine self-update (already there) | 1/1 |  |
| R42 | `CLAUDE.md` L91-93 | rule | Nothing the launcher or `ytmd --update-engine` imports may load `yt_dlp` | `AGENTS.md` §3, module boundaries (already there) | 2/2 |  |
| R43 | `CLAUDE.md` L94-95 | rule | the channel is not a `clients.yaml` setting | `AGENTS.md` §5 (already there); the path in `docs/configuration.md`, Engine update state (`03` §1) | 2/2 | the path is a detail only in `CLAUDE.md` (`03` §1) |
| R44 | `CLAUDE.md` L96 | rule | Tests must never touch the real per-user engine state (`tests/conftest.py` isolates it) | `AGENTS.md` §10, Tests (already there) | 1/1 |  |
| R45 | `CLAUDE.md` L97 | rule | Don't re-implement ffmpeg discovery elsewhere | `AGENTS.md` §7 (already there) | 1/1 |  |
| R46 | `CLAUDE.md` L98-99 | rule | **Only `ffmpeg` is required — never `ffprobe`.** | `AGENTS.md` §7 (already there) | 2/2 |  |
| R47 | `CLAUDE.md` L100 | rule | `pyproject.toml` is the single source of truth | `AGENTS.md` §8 (already there) | 2/2 | **F8**: `CLAUDE.md`'s wording goes; `AGENTS.md`'s is C5 |
| R48 | `CLAUDE.md` L101 | rule | `ffmpeg.exe` is **not** committed — fetch it (`scripts/fetch_ffmpeg.py`) or rely on PATH | `AGENTS.md` §7 (already there) | 1/1 |  |
| R49 | `CLAUDE.md` L105-108 | rule | `YouTubeMediaDownloader(url, cookies_from_browser=, progress_hook=, proxy=)` | `AGENTS.md` §4 (already there) | 2/2 |  |
| R50 | `CLAUDE.md` L108 | rule | keep stable, or provide thin wrappers | `AGENTS.md` §4 (moved in C2.1) | 1/1 | detail only in `CLAUDE.md` (`03` §1) |
| R51 | `CLAUDE.md` L112 | rule | `CHANGELOG.md` is updated on every code change | `AGENTS.md` §11 (already there) | 2/2 | **F5**: `CLAUDE.md`'s "this is mandatory" goes; `AGENTS.md`'s is C5 |
| R52 | `CLAUDE.md` L113-114 | rule | `## [Unreleased]` heading in the correct group | `AGENTS.md` §11 (already there) | 2/2 |  |
| R53 | `CLAUDE.md` L114-115 | rule | before ending the response — don't defer it to release time | `AGENTS.md` §11 (already there) | 1/1 |  |
| R54 | `CLAUDE.md` L115-116 | rule | Pure non-code edits (docs, comments, the changelog itself) don't need an entry | `AGENTS.md` §11 (already there) | 1/1 |  |
| R55 | `CLAUDE.md` L116 | pointer | [Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org) | `AGENTS.md` §11 (already there) | 1/1 |  |

56 rows: 1 boilerplate, 4 pointers, 10 descriptions, 13 procedures (one per command line), 28
rules. 55 rows with a home: **every key phrase found (24 of 24 single-home rows, 29 two-home, 2
three-home)**. The plan expected "about 40" rows; splitting the command block one row per command
line and each multi-sentence paragraph per sentence gives 56.

**Also removed: seven headings**, each checked present in the old file and absent from the new:
- `Source of truth`, `What this is`, `Common commands`, `Things easy to get wrong`,
  `Preserve the public API when refactoring`, `Update the changelog on every code change`;
- `The 403 problem (the recurring pain point — read this)`: **F6** ("— read this") goes with it.

**Kept unchanged:** the title, `@AGENTS.md`, and "Working in a session" with its four bullets
(compared byte for byte).

**Already gone before C2.** `03` §1's last two "only in `CLAUDE.md`" details belonged to the old git
workflow section, which A2 replaced. Their homes are §12's steps 2 and 7 (`records/A_phase.md`).

### The prompt audit's `CLAUDE.md` findings (`records/03_prompt_audit.md`)

| Finding | `CLAUDE.md` text | Row | Result |
|---|---|---|---|
| F1 | `pip install -U yt-dlp` | R28 | Removed with the line; `AGENTS.md` §5 has `"yt-dlp[default]"` |
| F3 | "keep them one-line wrappers" | R39 | Removed; `AGENTS.md` §2's "one-liners" is reworded in C5 (D16) |
| F5 | "— this is mandatory." | R51 | Removed; `AGENTS.md` §11's "mandatory, not optional" goes in C5 |
| F6 | "— read this" in a heading | heading | Removed with the heading |
| F8 | "don't reintroduce a UTF-16 `requirements.txt`" | R47 | Removed; `AGENTS.md` §8's wording is C5 |

The audit's patch hunks for `CLAUDE.md` no longer apply: the lines they rewrite are gone.

## Code-span tokens of the old `CLAUDE.md`

Every inline code span outside the command block, looked up in the new launch set (`CLAUDE.md` +
`AGENTS.md` at C2.2), then in `docs/*.md`:

| Where found | Tokens |
|---|---|
| Launch set | 71 of 75 |
| `docs/` only | `resilience/engine.py` (`docs/architecture.md`); `resilience/policy.py` (`docs/architecture.md`, `docs/configuration.md`); `%LOCALAPPDATA%\ytmd\engine_state.json` (`docs/architecture.md`, `docs/configuration.md`, `docs/status.md`) |
| Nowhere | `pip install -U yt-dlp` |

The exceptions, by class:
- **Longer path spellings** (2): the launch set names these files `engine.py` (§5) and `policy.py`
  (§5) inside `resilience/`. No information is lost.
- **A location detail** (1): the state file's path, which `03` §1 sends to `docs/configuration.md`.
  `AGENTS.md` §5 keeps the rule that it lives outside the repo.
- **The wrong `pip` form** (1): dropped on purpose (F1, `02` S6).
- **Boilerplate** (0): the dropped `/init` line had no code span.

The command block's tokens are covered row by row (R13–R25).

## Gate

Scripts: `citations.py` from `records/02_scripts.md`, word for word; the audit script and a
blob-size helper in the session scratchpad (not committed). The audit was run on the staged tree
before C2.2 and again on `HEAD` after it; the two outputs are identical.

### Audit summary (exit 0)

```
row/heading/kept failures: 0
75 distinct tokens; 1 not found: ['pip install -U yt-dlp']
new CLAUDE.md against the 06 §2.2 draft: IDENTICAL: draft 1541 chars, file 1541 chars
```

### Citations (`citations.py`; before = umbrella `41d851f`, after = C2.2 `97eab9d`)

| | Before | After |
|---|---|---|
| `AGENTS.md §N` citations (all resolve) | 82 in 23 files | 81 in 23 files |
| Unresolved `§N` citations | 0 | **0** |
| Cross-file anchors checked / unresolved | 73 / 19 | 73 / 19 |
| Same-file anchors checked / unresolved | 79 / 3 | 79 / 3 |

- The −1 is the old `CLAUDE.md`'s "see AGENTS.md §11" (R55), one of the external citations `03`
  §3.1 lists. §11 keeps its number; nothing else cited it from `CLAUDE.md`.
- The new `CLAUDE.md` cites `AGENTS.md` §12 twice; both resolve.
- **No new unresolved anchor**: the 19 + 3 are the same entries as on `main`.

### Sizes and bullet counts (blobs)

| File | Rev | Lines | Chars | Bullets |
|---|---|---|---|---|
| `CLAUDE.md` | audit (`e18de06`) | 130 | 7,669 | 19 |
| `CLAUDE.md` | umbrella (`41d851f`) | 126 | 7,401 | 23 |
| `CLAUDE.md` | C2.2 | 26 | 1,541 | 9 |
| `AGENTS.md` | umbrella (`41d851f`) | 291 | 16,413 | 56 |
| `AGENTS.md` | C2.1 / C2.2 | 291 | 16,439 | 56 |
| **Launch set** | audit (`e18de06`) | | **21,470** | |
| **Launch set** | umbrella (`41d851f`) | | **23,814** | |
| **Launch set** | C2.2 | | **17,980** | |

- **Bullets:** 19 at the audit; 23 at the umbrella (A2 added three "Working in a session" bullets, B2
  the guard bullet); 9 now. The 19 removed bullets are exactly the audit's 19: the package map (7)
  and "Things easy to get wrong" (12). Kept: the four session bullets. New: the five environment
  notes.
- **`CLAUDE.md`:** −5,860 characters (−79%). `06` §2.2 estimated about 30 lines and 1,900
  characters; it landed at 26 lines and 1,541.
- **Against D1** (≤ 12,500 characters, about 5,200 tokens): the launch set is down 5,834, to
  17,980. **C3–C5 must cut another 5,480**, all from `AGENTS.md` (16,439 now; `06` §2.1 expects
  about 9,500–10,500 after C3 and C5).

### Other checks

- `git diff --name-status 41d851f...HEAD` after C2.2: `M AGENTS.md`, `M CLAUDE.md`. C2.3 adds this
  file and the index.
- `ci_plan.py` classifies both guides `none`; no test reads them. **CI:** none expected for C2.

## Deviations from the plan

1. **An extra commit, C2.1, comes first.** `03` §1 placed "(or provide thin wrappers)" in the §4 rule
   "in C5". It moved in C2 instead, so the audit balances within the phase and no commit drops the
   detail. C5's rewording of §4 must keep it.
2. **"19 before" is now 23.** The plan counted the audit-time file. Phases A and B added four
   bullets that stay; both figures are given above.
3. **56 rows, not about 40.** See the note under the table.

## Not verified here

- **Token counts and the import.** `/context all` on `main` after the umbrella merges (Phase D, step
  4) shows the new `CLAUDE.md` figure, and whether `AGENTS.md` is counted once.
- **That a fresh session needs nothing the old `CLAUDE.md` gave it.** The audit proves the text is
  still somewhere; the dry reads of Phase D, step 5, test whether a session finds it.

## Next

C3 on `docs/agent-guides-restructure-c3-root-moves`, from the umbrella: the moves from `AGENTS.md`
§2, §3, §5, §6, §9 and §10 into `docs/` and `.claude/rules/`.
