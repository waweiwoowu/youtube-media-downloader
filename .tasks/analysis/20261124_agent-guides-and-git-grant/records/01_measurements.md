# Record 01 — Phase 1 measurements (raw)

Taken on 2026-11-24 at `e18de06` (`main`, clean, level with `origin/main`). The scripts are in
`02_scripts.md`. They were written to a scratch folder and run from the repo root with
`PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe <script>`. Scripts that list files use
`git ls-files -z`, so this record's own folder (untracked when measured) is not counted.

## 0. Owner-run measurements

The owner ran these on 2026-11-24 in fresh sessions at `e18de06`. The full outputs and their mapping
to the plan are in `03_prompt_audit.md`.

| Command | Result before Phase C |
|---|---|
| `/context all`, **Memory files** | `CLAUDE.md` 3.2k + `AGENTS.md` 5.7k = **8.9k tokens**, out of 41.1k loaded at launch (21.7%). The guides run at 2.41 chars per token |
| `/doctor prompt-audit` | 8 findings (F1–F8) with 11 proposed edits in the two root guides, plus 5 flags. F1–F4 agree with S6, S5, S7 and S1; F5, F7 and F8 are new (S13–S15). Not applied |
| `/status`, instruction-length warnings | not reported |

## 1. Environment

```text
Windows 11 Pro 10.0.26200
Claude Code 2.1.317            (claude --version)
git 2.51.2.windows.1           core.autocrlf=true (C:/Program Files/Git/etc/gitconfig)
gh 2.103.3 (2026-10-26)        C:\Program Files\GitHub CLI\gh.exe
node v24.22.2                  C:\Program Files\nodejs\node
Python 3.14.2                  py, python and .venv\Scripts\python.exe
```

## 2. Units of the always-loaded guides (`units.py CLAUDE.md AGENTS.md`)

Columns: unit ID, line range, kind, characters, then the first 90 characters. The IDs are the ones
`03_copies_and_citations.md` §1 and `classify.py` use.

````text
== CLAUDE.md: 7669 chars, 130 lines, 43 units
C01 L1-1 heading      11 | # CLAUDE.md
C02 L3-3 para        102 | This file provides guidance to Claude Code (claude.ai/code) when working with code in this
C03 L5-5 heading      18 | ## Source of truth
C04 L7-12 para        475 | `AGENTS.md` at the repo root is the authoritative engineering guide (package layout, core
C05 L14-16 para        207 | Human-facing guides (install, usage, configuration, troubleshooting, architecture, library
C06 L18-18 heading      15 | ## What this is
C07 L20-21 para        175 | A single-developer **Tkinter desktop app + CLI** that downloads/converts YouTube media (MP
C08 L23-24 bullet      121 | - `core/` — pure domain logic (URL normalization, title sanitization, format policy, quali
C09 L25-25 bullet      105 | - `downloader.py` — `YouTubeMediaDownloader`, the core orchestrator (lazy extraction, one
C10 L26-26 bullet      104 | - `resilience/` — config-driven 403 recovery (`clients.yaml` + config/strategies/policy/en
C11 L27-27 bullet       55 | - `postprocess/` — ffmpeg discovery + audio conversion.
C12 L28-28 bullet       82 | - `controller.py` — `DownloadController`, orchestration shared by the GUI and CLI.
C13 L29-31 bullet      278 | - `launcher.py` — supervisor that runs the GUI and applies engine updates between runs (th
C14 L32-32 bullet       70 | - `gui/app.py` — the Tk view (view-only); `cli.py` — the argparse CLI.
C15 L34-34 heading      18 | ## Common commands
C16 L36-55 code        872 | [bash block] # Install (Windows quick path: install.bat, then run_gui.bat) python -m venv .venv
C17 L57-57 heading      57 | ## The 403 problem (the recurring pain point — read this)
C18 L59-60 para        166 | Downloads fail with **HTTP 403 / Forbidden** whenever YouTube changes its site or player.
C19 L62-63 bullet      192 | 1. **Update the engine first** — `ytmd --update-engine` (or `pip install -U yt-dlp`). Most
C20 L64-65 bullet      161 | 2. Then edit **`src/ytmd/resilience/clients.yaml`** — add a player client, reorder the rec
C21 L67-69 para        258 | Mechanism: `resilience/policy.py` (`run_with_resilience`) runs the base attempt and, on `F
C22 L71-71 heading      27 | ## Things easy to get wrong
C23 L73-74 bullet      128 | - **Don't reintroduce a hard-coded 403 ladder** or per-format download methods — use the p
C24 L75-76 bullet      195 | - **Extraction is lazy.** Constructing `YouTubeMediaDownloader` does no network; `probe()`
C25 L77-77 bullet      107 | - **The library must not call `logging.basicConfig`** — only entry points do (they honor `
C26 L78-80 bullet      243 | - **Errors are typed** (`errors.py`): branch on `ForbiddenError` etc., not on `"403" in st
C27 L81-82 bullet      122 | - **Custom UA headers are off by default** (yt-dlp uses its own); re-enable via `user_agen
C28 L83-84 bullet      130 | - **Orchestration lives in `DownloadController`**, not the GUI/CLI front-ends; the GUI vie
C29 L85-89 bullet      421 | - **The `.bat` files are thin bridges, not logic.** `run_gui.bat` / `install.bat` / `build
C30 L90-93 bullet      380 | - **An engine update needs a fresh process.** pip can't hot-reload `yt_dlp`, so the superv
C31 L94-96 bullet      252 | - **Engine update state lives outside the repo** (`resilience/engine_state.py` →   `%LOCAL
C32 L97-99 bullet      268 | - **ffmpeg discovery is centralized** in `postprocess/ffmpeg.py` (`configure_ffmpeg`); don
C33 L100-100 bullet      107 | - **Deps live in `pyproject.toml`** (+ `requirements.lock`); don't reintroduce a UTF-16 `r
C34 L101-101 bullet       59 | - **`ffmpeg.exe` is not committed** — fetch it or use PATH.
C35 L103-103 heading      43 | ## Preserve the public API when refactoring
C36 L105-108 para        306 | The GUI/CLI depend (via the controller) on: `YouTubeMediaDownloader(url, cookies_from_brow
C37 L110-110 heading      44 | ## Update the changelog on every code change
C38 L112-116 para        499 | **Whenever a turn modifies code, also update `CHANGELOG.md` in the same turn — this is man
C39 L118-118 heading      32 | ## Git workflow for file changes
C40 L120-120 para         96 | Don't commit or push unless explicitly asked. When a turn modifies files, end the response
C41 L122-126 bullet      415 | 1. **A branch assessment — always with a concrete, ready-to-use branch name** (e.g.    `do
C42 L127-127 bullet       72 | 2. **A Conventional Commits message** in a fenced code block, no emojis.
C43 L129-130 para        115 | Don't commit generated/ignored artifacts (`downloads/`, `dist/`, `build/`, `__pycache__/`,
== AGENTS.md: 13801 chars, 240 lines, 81 units
A01 L1-1 heading      56 | # AGENTS.md — youtube-media-downloader Engineering Guide
A02 L3-4 para        142 | Authoritative engineering guide for this repository. Read it before making non-trivial cha
A03 L6-6 hr            3 | ---
A04 L8-8 heading      27 | ## §1 — Repository Overview
A05 L10-13 para        317 | A small, single-developer **desktop app + CLI** that downloads and converts YouTube videos
A06 L15-18 para        290 | The 2026-06 refactor that produced this layout is recorded under `.tasks/analysis/20260603
A07 L20-23 para        338 | End-user and contributor guides live under `docs/` (start at `docs/index.md`): installatio
A08 L25-25 hr            3 | ---
A09 L27-27 heading      23 | ## §2 — Getting Started
A10 L29-29 heading      17 | ### Prerequisites
A11 L30-30 bullet       71 | - Python **3.10+**. The floor is 3.10 because `yt-dlp-ejs` requires it.
A12 L31-31 bullet      105 | - `ffmpeg` on PATH, or `python scripts/fetch_ffmpeg.py` (Windows) to place `ffmpeg.exe` at
A13 L33-33 heading       9 | ### Setup
A14 L34-38 code        177 | [bash block] python -m venv .venv .venv\Scripts\activate                # Windows  (source .ven
A15 L39-42 para        400 | Windows convenience: `install.bat` (venv + install), `run_gui.bat` (launch GUI). These `.b
A16 L44-44 heading       7 | ### Run
A17 L45-51 code        355 | [bash block] ytmd-gui              # GUI via the launcher (= python -m ytmd.launcher) ytmd <url
A18 L53-53 hr            3 | ---
A19 L55-55 heading      25 | ## §3 — Project Structure
A20 L57-74 code       1188 | [text block] src/ytmd/ ├── __init__.py          # re-exports YouTubeMediaDownloader, __version__ ├─
A21 L76-80 para        445 | Module boundaries: `core/` and `resilience/strategies.py`/`policy.py` are **pure** (no net
A22 L82-82 hr            3 | ---
A23 L84-84 heading      50 | ## §4 — Core Library Conventions (`downloader.py`)
A24 L86-90 bullet      423 | - **Public API** (keep stable — the GUI/CLI depend on it):   `YouTubeMediaDownloader(url,
A25 L91-93 bullet      273 | - **Quality is a user choice, not a 403 knob.** A `QualitySelection` (`core/quality.py`) r
A26 L94-95 bullet      187 | - **Construction does no network I/O.** Extraction is lazy: `probe()` runs once on first a
A27 L96-97 bullet      195 | - **One download path.** The three formats are a `FormatProfile` table (`core/formats.py`)
A28 L98-101 bullet      310 | - **Typed errors** (`errors.py`): code raises `ForbiddenError` (403), `NetworkError` (YouT
A29 L102-102 bullet       78 | - **No 403 retry logic by hand** — it goes through the resilience policy (§5).
A30 L103-104 bullet      166 | - **Logging:** the library only does `logging.getLogger(__name__)`. Entry points (`cli.mai
A31 L105-106 bullet      123 | - Rate limiting (`MIN_DOWNLOAD_INTERVAL = 30s`) and Unicode-preserving filename sanitizati
A32 L108-108 hr            3 | ---
A33 L110-110 heading      70 | ## §5 — The 403 / "Forbidden" Problem (read before touching downloads)
A34 L112-113 para        128 | 403s recur whenever YouTube changes its site/player. The recovery is **config-driven** — d
A35 L115-117 bullet      267 | 1. **Update `yt-dlp` first.** *Help → Update download engine* in the GUI, `ytmd --update-e
A36 L118-119 bullet      199 | 2. **Edit `src/ytmd/resilience/clients.yaml`** — the format selectors and the ordered reco
A37 L121-121 para         29 | How it works (`resilience/`):
A38 L122-125 bullet      354 | - `config.py` loads `clients.yaml`; `strategies.py` turns an `AttemptParams` into a yt-dlp
A39 L126-127 bullet      128 | - UA headers are **off by default** (yt-dlp uses its own per-client headers); re-enable vi
A40 L128-130 bullet      306 | - **A ladder-exhausted 403 is re-raised as a typed `ForbiddenError`** (carrying the friend
A41 L131-139 bullet      834 | - **Engine self-update (source/venv installs).** pip can't hot-reload an imported `yt_dlp`
A42 L141-141 para        100 | Design rationale: `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_str
A43 L143-143 hr            3 | ---
A44 L145-145 heading      29 | ## §6 — GUI & CLI Conventions
A45 L147-150 bullet      308 | - **Shared controller.** `controller.DownloadController` owns the orchestration (`fetch_in
A46 L151-152 bullet      193 | - **GUI view (`gui/app.py`) is view-only.** Widgets + UI state; all work goes through the
A47 L153-154 bullet      118 | - **CLI (`cli.py`)** is argparse-based and reuses the controller. `ytmd <url>` with no for
A48 L155-156 bullet      191 | - **The supervised GUI never runs pip.** With `YTMD_LAUNCHER=1` it requests updates by exi
A49 L158-158 hr            3 | ---
A50 L160-160 heading      14 | ## §7 — ffmpeg
A51 L162-165 bullet      325 | - yt-dlp and the MP3 → WAV conversion (`postprocess/convert.py`) both shell out to ffmpeg.
A52 L166-168 bullet      273 | - **Only `ffmpeg` is required — never `ffprobe`.** `scripts/fetch_ffmpeg.py` and the froze
A53 L169-170 bullet      147 | - `ffmpeg.exe` is **not** committed — fetch it (`scripts/fetch_ffmpeg.py`) or rely on PATH
A54 L172-172 hr            3 | ---
A55 L174-174 heading      32 | ## §8 — Dependencies & Packaging
A56 L176-178 bullet      267 | - `pyproject.toml` is the single source of truth: runtime deps (`yt-dlp[default]`, `yt-dlp
A57 L179-179 bullet       68 | - Do **not** reintroduce a hand-edited or UTF-16 `requirements.txt`.
A58 L181-181 hr            3 | ---
A59 L183-183 heading      33 | ## §9 — Build (standalone `.exe`)
A60 L185-188 code        144 | [bash block] python scripts/fetch_ffmpeg.py     # ffmpeg.exe at repo root python scripts/build_
A61 L189-192 para        310 | `build.bat` is a thin shim over `build_exe.py`. The build bundles `clients.yaml` (package
A62 L194-194 hr            3 | ---
A63 L196-196 heading      21 | ## §10 — Tooling & CI
A64 L198-200 bullet      261 | - **Tests:** `pytest` (network tests are marked `network` and excluded by default; run wit
A65 L201-201 bullet      104 | - **Lint/type:** `ruff check .` and `mypy src` must pass. `.pre-commit-config.yaml` runs t
A66 L202-206 bullet      448 | - **CI:** `.github/workflows/ci.yml` is one `check` job (the private repo bills each job r
A67 L207-207 subbullet   107 |   - a test that reads a file outside `src/` and `tests/` must be registered in the planner
A68 L208-209 subbullet   199 |   - never add a path a check reads to the workflow's `paths` negations, and remove those f
A69 L210-211 subbullet   171 |   - merge a PR only after its CI run passes, one at a time: the `main` push run then skips
A70 L213-213 hr            3 | ---
A71 L215-215 heading      34 | ## §11 — Task Tracking & Changelog
A72 L217-218 bullet      128 | - `.tasks/analysis/` — technical analysis artifacts under `YYYYMMDD_<name>/`; treat date-s
A73 L219-225 bullet      660 | - **`CHANGELOG.md` is updated on every code change — this is mandatory, not optional.** It
A74 L227-227 hr            3 | ---
A75 L229-229 heading      27 | ## §12 — Working Agreements
A76 L231-234 bullet      339 | - **Don't commit or push unless asked.** Recommend a branch + Conventional Commits message
A77 L235-235 bullet       87 | - **Update `CHANGELOG.md` (`[Unreleased]`) in the same turn as any code change** (§11).
A78 L236-236 bullet       72 | - **Preserve the public core API** (§4) so the GUI and CLI keep working.
A79 L237-237 bullet       97 | - **For 403 fixes, update `yt-dlp` and edit `clients.yaml` before editing extraction code*
A80 L238-239 bullet      136 | - **Don't commit** generated/ignored artifacts (`downloads/`, `dist/`, `build/`, `__pycach
A81 L240-240 bullet       84 | - Don't silently diverge from `.tasks/` plans; update them if the direction changes.
````

(The opening fence of each code block is shown as `[bash block]` or `[text block]` so that this
record can be fenced safely.)

## 3. Class shares (`classify.py .`)

```text
CLAUDE.md: 7669 chars in file, 7603 in units (rest is blank lines)
  rule          4300   56.6%
  description   1467   19.3%
  procedure     1225   16.1%
  history        346    4.6%
  status           0    0.0%
  structure      265    3.5%
AGENTS.md: 13801 chars in file, 13675 in units (rest is blank lines)
  rule          6969   51.0%
  description   4302   31.5%
  procedure     1247    9.1%
  history        555    4.1%
  status          92    0.7%
  structure      510    3.7%
BOTH: 21278 chars in units
  rule         11269   53.0%
  description   5769   27.1%
  procedure     2472   11.6%
  history        901    4.2%
  status          92    0.4%
  structure      775    3.6%
```

## 4. Rule catalogue (`copies.py`), raw

````text
R01 [6 files] AGENTS.md is authoritative; overrides inference
      CLAUDE.md:7; AGENTS.md:3,4,22,93; README.md:106; docs/architecture.md:4; docs/configuration.md:97; docs/contributing.md:4
R02 [2 files] keep docs/ in sync when behavior changes
      CLAUDE.md:15; docs/contributing.md:130
R03 [3 files] 403 recovery is config-driven; no hard-coded ladder
      CLAUDE.md:60,73; AGENTS.md:102,113; docs/contributing.md:128
R04 [4 files] 403 fix order: update yt-dlp, then clients.yaml, then code
      CLAUDE.md:62; AGENTS.md:115,237; docs/contributing.md:125; docs/usage.md:141
R05 [4 files] one download path / FormatProfile; no per-format methods
      CLAUDE.md:73; AGENTS.md:97; docs/architecture.md:156; docs/contributing.md:128
R06 [3 files] extraction is lazy; construction does no network
      CLAUDE.md:75; AGENTS.md:94; docs/library.md:48
R07 [4 files] library never calls logging.basicConfig
      CLAUDE.md:77; AGENTS.md:104; docs/architecture.md:244; docs/contributing.md:129
R08 [2 files] typed errors; never branch on "403" in str(e)
      CLAUDE.md:78; AGENTS.md:101
R09 [2 files] ladder-exhausted 403 re-raised as ForbiddenError
      CLAUDE.md:79; AGENTS.md:128,129; CHANGELOG.md:79
R10 [2 files] UA headers off by default; user_agents.enabled
      CLAUDE.md:81; AGENTS.md:127
R11 [3 files] orchestration in DownloadController; GUI view-only; root.after
      CLAUDE.md:83,84; AGENTS.md:152; docs/library.md:102
R12 [4 files] .bat files are thin bridges
      CLAUDE.md:85,86; AGENTS.md:40,189; docs/contributing.md:149; docs/installation.md:73; CHANGELOG.md:52
R13 [5 files] engine update needs a fresh process; keep yt_dlp out of launcher imports
      CLAUDE.md:30,90,91; AGENTS.md:131,132; docs/architecture.md:198,199; docs/library.md:211; docs/usage.md:76
R14 [5 files] engine update state outside the repo; tests isolate it
      CLAUDE.md:94,95; AGENTS.md:200; docs/architecture.md:72,227,228; docs/configuration.md:19,181,186,187; docs/usage.md:79; CHANGELOG.md:35
R15 [4 files] ffmpeg discovery centralized (configure_ffmpeg)
      CLAUDE.md:97; AGENTS.md:68,164; docs/architecture.md:74,190; docs/library.md:24,26,185,189,190; CHANGELOG.md:90,199
R16 [2 files] only ffmpeg, never ffprobe
      CLAUDE.md:98; AGENTS.md:166,168
R17 [3 files] deps in pyproject; no UTF-16 requirements.txt
      CLAUDE.md:100; AGENTS.md:179; docs/contributing.md:128; CHANGELOG.md:237
R18 [4 files] ffmpeg.exe is not committed
      CLAUDE.md:101; AGENTS.md:169; docs/contributing.md:129; .gitignore:92
R19 [3 files] preserve the public API
      CLAUDE.md:103; AGENTS.md:86,236; docs/contributing.md:124
R20 [3 files] CHANGELOG entry on every code change, same turn
      CLAUDE.md:110,112,113,115,116,123; AGENTS.md:215,219,220,222,224,232…; docs/contributing.md:131,132; CHANGELOG.md:1,5,8,290
R21 [3 files] don't commit or push unless asked
      CLAUDE.md:120; AGENTS.md:231; docs/contributing.md:121
R22 [3 files] Conventional Commits, no emojis
      CLAUDE.md:127; AGENTS.md:231; docs/contributing.md:123
R23 [3 files] branch prefixes feat/fix/refactor/docs/chore + concrete name
      CLAUDE.md:122,124; AGENTS.md:232,233; docs/contributing.md:122
R24 [3 files] don't commit generated/ignored artifacts
      CLAUDE.md:129; AGENTS.md:238; docs/contributing.md:133
R25 [2 files] core/ and strategies/policy are pure
      AGENTS.md:76; docs/architecture.md:46
R26 [3 files] quality is a user choice; MP4 cap is format_sort res:N
      AGENTS.md:91,93; docs/architecture.md:161; docs/library.md:127; CHANGELOG.md:24
R27 [1 files] rate limiting + Unicode sanitization intentional
      AGENTS.md:105
R28 [6 files] network tests marked and excluded
      CLAUDE.md:49; AGENTS.md:199; README.md:98; docs/contributing.md:31; .github/workflows/ci.yml:151; pyproject.toml:55
R29 [2 files] ruff + mypy must pass
      AGENTS.md:201; docs/contributing.md:52
R30 [3 files] test reading a file outside src/tests -> TEST_INPUTS
      AGENTS.md:207; docs/contributing.md:96; .github/scripts/ci_plan.py:26,43,70,81
R31 [4 files] never negate a path a check reads; drop filters if checks required
      AGENTS.md:208; docs/contributing.md:97,108; .github/workflows/ci.yml:12,14; .github/scripts/ci_plan.py:47; CHANGELOG.md:155
R32 [2 files] merge PRs one at a time after CI passes
      AGENTS.md:210; docs/contributing.md:99
R33 [2 files] .tasks date-stamped folders are read-only
      CLAUDE.md:10; AGENTS.md:16,218
R34 [1 files] don't silently diverge from .tasks plans
      AGENTS.md:240
R35 [1 files] supervised GUI never runs pip
      AGENTS.md:155
R36 [6 files] frozen .exe can't self-update
      AGENTS.md:138,190,191; README.md:116; docs/architecture.md:231; docs/contributing.md:152; docs/installation.md:99; docs/library.md:211; CHANGELOG.md:136

33 of 36 rules are stated in more than one file (CHANGELOG excluded).
````

Hits that are mentions, not restatements, and were removed from the table in `03` §2:
`AGENTS.md:93` and `docs/configuration.md:97` ("`clients.yaml` stays authoritative"), and the
changelog-heading hits in R20.

## 5. Git

```text
$ git rev-list --all --count            -> 62
$ git rev-list main --count             -> 62
$ git rev-list main --first-parent --merges --count     -> 12
$ git rev-list main --first-parent --no-merges --count  -> 10   (all dated 2025-05-26 .. 2026-02-24)

Co-Authored-By trailer values on main (distinct):
     12 Claude Opus 4.8 <…>
      3 Claude Opus 5 <…>
     11 Claude Opus 5.5 <…>
Since 2026-06-03, non-merge: with Claude trailer 26, without 14
  without: 4b783d2 78da118 d7c306a 422f528 0092084 ef5a479 9ed78f2 3f366dd be30dd3
           1566fc3 f699e99 ee529b9 7d706eb 334e350
Conventional Commits since 2026-06-03: 40 conventional, 0 other

PR merges (first parent of main): #12 chore/ci-selective-checks, #11 fix/audio-source-selection,
  #10 fix/network-error-handling, #9 fix/mp3-wav-convert-without-ffprobe,
  #8 feat/quality-selection-with-size-estimates, #7 feat/default-downloads-output-folder,
  #6 feat/auto-update-engine, #5 release/v0.2.1, #4 docs/changelog-on-every-change,
  #3 feat/remember-format-selection, #2 hotfix/v0.2.1, #1 refactor/package-and-403-resilience
Commits per PR (^1..^2): #12 1, #11 6, #10 1, #9 1, #8 1, #7 1, #6 12, #5 1, #4 2, #3 1, #2 1, #1 12
Non-PR merge commits anywhere: none

Branches (git for-each-ref):
  chore/ci-selective-checks   2026-11-17  upstream origin/chore/ci-selective-checks [gone]
  feat/auto-update-engine     2026-09-16  upstream origin/feat/auto-update-engine
  fix/audio-source-selection  2026-11-14  upstream origin/fix/audio-source-selection [gone]
  main                        2026-11-17  upstream origin/main
git branch --merged origin/main  -> chore/ci-selective-checks, feat/auto-update-engine, fix/audio-source-selection, main
git branch --no-merged origin/main (and -r) -> (empty)

$ git ls-remote --heads --tags origin
13d1e99 refs/heads/feat/auto-update-engine
e18de06 refs/heads/main
c59f849 refs/tags/v0.1.0
962bd48 refs/tags/v0.2.0
8576e68 refs/tags/v0.2.1      (annotated; ^{} c38afba)
22b6fce refs/tags/v0.3.0-alpha.1
$ git remote -v -> origin https://github.com/waweiwoowu/youtube-media-downloader.git (fetch, push)
version at tags: v0.2.0 "0.2.0", v0.2.1 "0.2.1", v0.3.0-alpha.1 "0.2.1"
.git/hooks: samples only (no pre-commit)
git ls-files --eol: i/lf w/crlf for AGENTS.md, CLAUDE.md, docs/contributing.md, .claude/settings.json
```

Guide sizes over time (blob bytes):
`git log --format=%h -- AGENTS.md CLAUDE.md`, then `git cat-file -s <c>:<file>`. The table is in
`01_inventory_and_loading.md` §5.

## 6. Platform (read-only API calls)

```text
$ gh repo view --json visibility,isPrivate,defaultBranchRef,mergeCommitAllowed,squashMergeAllowed,
    rebaseMergeAllowed,deleteBranchOnMerge,viewerPermission,viewerDefaultMergeMethod,latestRelease
{"defaultBranchRef":{"name":"main"},"deleteBranchOnMerge":false,"isPrivate":true,
 "latestRelease":{"name":"v0.2.1","tagName":"v0.2.1","publishedAt":"2026-06-13T08:40:38Z"},
 "mergeCommitAllowed":true,"rebaseMergeAllowed":true,"squashMergeAllowed":true,
 "viewerDefaultMergeMethod":"MERGE","viewerPermission":"ADMIN","visibility":"PRIVATE"}
$ gh api repos/{owner}/{repo} --jq '{allow_auto_merge, delete_branch_on_merge, ...}'
{"allow_auto_merge":false,"allow_update_branch":false,"merge_commit_message":"PR_TITLE",
 "merge_commit_title":"MERGE_MESSAGE","squash_merge_commit_title":"COMMIT_OR_PR_TITLE",
 "web_commit_signoff_required":false}
$ gh api repos/{owner}/{repo}/branches/main/protection   -> HTTP 403 "Upgrade to GitHub Pro or make this repository public to enable this feature."
$ gh api repos/{owner}/{repo}/rulesets                   -> HTTP 403 (same message)
$ gh api repos/{owner}/{repo}/rules/branches/main        -> HTTP 403 (same message)
$ gh api repos/{owner}/{repo}/branches/main --jq .protected -> false
$ gh api repos/{owner}/{repo}/actions/permissions -> {"enabled":true,"allowed_actions":"all","sha_pinning_required":false}
$ gh workflow list --all -> CI (active), Dependabot Updates (active)
$ gh release list -> v0.2.1 (Latest, 2026-06-13), v0.2.0 (2026-06-12), v0.1.0 (2025-10-01)
$ gh run list --limit 40 -> PRs #1–#12: one pull_request run and one push(main) run each, all
  success except the first run of #1; Dependabot "dynamic" runs; no tag run listed
```

## 7. Citations and anchors (`citations.py`), raw

````text
== § citations by target
AGENTS.md    21 citations in 5 files
CLAUDE.md     0 citations in 0 files
heading       0 citations in 0 files
analysis    214 citations in 25 files
other         1 citations in 1 files

== every citation of AGENTS.md / CLAUDE.md sections (the interface)
  .tasks/analysis/20260603_refactor-and-restructure/07_recommendations.md:66  AGENTS.md §4  OK
  .tasks/analysis/20260828_auto-update-engine/04_proposed_architecture.md:4  AGENTS.md §3  OK
  .tasks/analysis/20260828_auto-update-engine/06_implementation_plan.md:20  AGENTS.md §5  OK
  AGENTS.md:8,27,55,84,110,145,160,174,183,196,215,229  (the 12 headings)  OK
  AGENTS.md:102 §5, AGENTS.md:156 §5, AGENTS.md:235 §11, AGENTS.md:236 §4, AGENTS.md:237 §5  OK
  CLAUDE.md:116  AGENTS.md §11  OK

== § citations from code, scripts, config (not .md)
  src/ytmd/resilience/engine_state.py:8 [analysis] §4 | Purpose (per 04 §4): ...
  src/ytmd/launcher.py:11 [other] §3 | ``.tasks/analysis/20260828_auto-update-engine/03_update_mechanisms_survey.md`` §3

== anchors: <file>.md#fragment in tracked files
  .github/workflows/ci.yml:6  docs/contributing.md#continuous-integration.  (false positive: the trailing period; the anchor resolves)
  .tasks/analysis/20260603_refactor-and-restructure/01_current_state_assessment.md:107  ../../../README.md#L104-L107
  .tasks/analysis/20260603_refactor-and-restructure/01_current_state_assessment.md:109  ../../../README.md#L14
  .tasks/analysis/20260603_refactor-and-restructure/04_packaging_testing_tooling.md:67  ../../../README.md#L104-L107
  .tasks/analysis/20260603_refactor-and-restructure/04_packaging_testing_tooling.md:76  ../../../README.md#L22
  .tasks/analysis/20260603_refactor-and-restructure/04_packaging_testing_tooling.md:106 ../../../README.md#L18
  .tasks/analysis/20260603_refactor-and-restructure/04_packaging_testing_tooling.md:123 ../../../CHANGELOG.md#L8
  .tasks/analysis/20260603_refactor-and-restructure/04_packaging_testing_tooling.md:123 ../../../CHANGELOG.md#L47
  28 cross-file anchors checked, 8 flagged (7 GitHub line anchors in history + 1 false positive)

== same-file anchors (](#frag)) in .md files
  74 same-file anchors checked, 0 unresolved
````

Code and config that cite design-folder paths (`grep -rn ".tasks/analysis"` over
`*.py *.toml *.yml *.yaml *.bat *.json`): `pyproject.toml:5`, `src/ytmd/launcher.py:11`,
`src/ytmd/resilience/clients.yaml:9`, `src/ytmd/__init__.py:7`. Plus
`src/ytmd/resilience/engine_state.py:8` by the relative form "04 §4".

## 8. Code spans (`codespans.py`), raw

```text
CLAUDE.md: `.bat` -> path not tracked
CLAUDE.md: `%LOCALAPPDATA%\ytmd\engine_state.json` -> path not tracked
CLAUDE.md: `.exe` -> path not tracked
CLAUDE.md: `requirements.txt` -> path not tracked
CLAUDE.md: `ffmpeg.exe` -> path not tracked
CLAUDE.md: `Added` -> not found in any tracked file
CLAUDE.md: `Removed` -> not found in any tracked file
CLAUDE.md: `docs/changelog-on-every-change` -> path not tracked
CLAUDE.md: `downloads/` -> path not tracked
CLAUDE.md: `dist/` -> path not tracked
CLAUDE.md: `build/` -> path not tracked
CLAUDE.md: `__pycache__/` -> path not tracked
AGENTS.md: `ffmpeg.exe` -> path not tracked
AGENTS.md: `.bat` -> path not tracked
AGENTS.md: `MIN_DOWNLOAD_INTERVAL = 30s` -> not found in any tracked file
AGENTS.md: `requirements.txt` -> path not tracked
AGENTS.md: `.exe` -> path not tracked
AGENTS.md: `docs/contributing.md#continuous-integration` -> path not tracked
AGENTS.md: `YYYYMMDD_<name>/` -> not found in any tracked file
AGENTS.md: `Added` -> not found in any tracked file
AGENTS.md: `Removed` -> not found in any tracked file
AGENTS.md: `docs/changelog-on-every-change` -> path not tracked
AGENTS.md: `downloads/` -> path not tracked
AGENTS.md: `dist/` -> path not tracked
AGENTS.md: `build/` -> path not tracked
AGENTS.md: `__pycache__/` -> path not tracked

26 unresolved of 284 inline code spans checked (duplicates collapsed).
```

All 26 are expected: ignored paths, extensions, examples, changelog group names (which live only in
`CHANGELOG.md`, excluded on purpose), the Windows state path, and an anchor path. In
`MIN_DOWNLOAD_INTERVAL = 30s`, the code reads `= 30  # seconds`.

## 9. Inventory (`inventory.py`, then blob sizes)

`inventory.py` reads the working tree (CRLF), so its character counts are one per line higher. The
blob sizes that `01` §2 uses come from `git show HEAD:<file>` decoded as UTF-8:

```text
CLAUDE.md                  lines= 130 chars=  7669 bytes=7728
AGENTS.md                  lines= 240 chars= 13801 bytes=13962
README.md                  lines= 122 chars=  5134 bytes=5146
CHANGELOG.md               lines= 294 chars= 20972 bytes=21054
docs/architecture.md       lines= 247 chars= 13564 bytes=14574
docs/configuration.md      lines= 200 chars= 10004 bytes=10042
docs/contributing.md       lines= 156 chars=  8665 bytes=8685
docs/index.md              lines=  59 chars=  3414 bytes=3442
docs/installation.md       lines= 101 chars=  4208 bytes=4230
docs/library.md            lines= 225 chars= 10967 bytes=11034
docs/troubleshooting.md    lines= 162 chars=  9170 bytes=9240
docs/usage.md              lines= 216 chars= 10349 bytes=10414
.tasks (24 files)          lines=3434 chars=222717
.claude/settings.json      bytes=1223
bullets (^\s*- ): CLAUDE.md 19, AGENTS.md 37, docs/contributing.md 33
numbered items:   CLAUDE.md 4,  AGENTS.md 2
```

## 10. Secret scan (`secrets_scan.py`)

```text
.claude/settings.json:4: absolute user path
.claude/settings.json:10: absolute user path
.claude/settings.json:20: absolute user path
~/.claude/settings.json: no secret-shaped lines
CLAUDE.md: no secret-shaped lines
AGENTS.md: no secret-shaped lines
memory (old slug)/MEMORY.md: no secret-shaped lines
memory (old slug)/refactor-plan-progress.md: no secret-shaped lines
```
