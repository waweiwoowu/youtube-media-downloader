# Record C5 — Phase C5: tightening `AGENTS.md`

**Date:** 2026-11-25
**Branch:** `docs/agent-guides-restructure-c5-tighten-root`, from the umbrella
`docs/agent-guides-restructure` at `696a14f` (the C4 merge). Before branching:
`git fetch --prune origin`. The session was on the umbrella with phases left, so it stayed. The
umbrella was level with `origin/docs/agent-guides-restructure`, and `origin/main` was still
`bdc327f`, so there was nothing to merge in.
**Plan:** `08_implementation_plan.md`, Phase C, C5; the content map: `06` §2.1.
**Session permission:** the standing grant in `AGENTS.md` §12.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| C5.1 | `3a9dced` | `docs(agents): carry the prompt audit's wordings` | `AGENTS.md` |
| C5.2 | `0752cd8` | `docs(agents): drop the text the docs already hold` | `AGENTS.md` |
| C5.3 | `2d77815` | `docs(agents): write the rules in the rule shape` | `AGENTS.md` |
| C5.4 | `a7dc1a1` | `docs(agents): map the area rules in the preamble` | `AGENTS.md` |
| C5.5 | `60839c1` | `docs(contributing): match the requirements.txt rule` | `docs/contributing.md` |
| C5.6 | (this commit) | `docs(analysis): record C5` | this file, `.tasks/analysis/README.md` |

No text moves between files: C5 rewords `AGENTS.md`, and drops only text whose facts are already
at another home (the audit rows below). All 12 `## §N` headings are unchanged, and **§12 is byte
for byte the same** (checked on the blobs). C5.5 fixes the one doc C5 made wrong. The sub-branch is
merged into the umbrella with `git merge --no-ff` after C5.6.

## C5.1: the wordings carried in

| Item | Was | Now |
|---|---|---|
| F2, `02` S5 (§10) | "`.pre-commit-config.yaml` runs them on commit." | "… runs them on commit once its hook is installed (`docs/contributing.md#pre-commit`); without the hook, run them yourself." As written in `records/03_prompt_audit.md`. |
| F3, D16 (§2) | "**thin bridges** to the Python entry points — one-liners that spare you `.venv\Scripts\activate` plus the full command; keep them logic-free and put behavior in Python" | "**The `.bat` files only create or find the venv and run one Python command;** all behavior lives in Python." (deviation 1) |
| F5, S13 (§11) | "— this is mandatory, not optional" | dropped; the rule stays bold |
| F7, S14 (§4) | "Additive since:" | "Also public:" |
| F8, S15 (§8) | "Do **not** reintroduce a hand-edited or UTF-16 `requirements.txt`." | "Don't add a hand-edited `requirements.txt`." |

## C5.2 and C5.3: what was dropped, and where each fact lives

C3 deviation 9 listed the first four. Each fact was read at its home on the day.

| # | Was (`AGENTS.md` at `696a14f`) | Its home |
|---|---|---|
| 1 | §2: "`ffmpeg` on PATH, or `python scripts/fetch_ffmpeg.py` (Windows) …" | `docs/installation.md#prerequisites`; §7 keeps the rules |
| 2 | §5 step 1: *Help → Update download engine*, `pip install -U "yt-dlp[default]"`, "try the nightly channel" | `docs/troubleshooting.md#http-403--forbidden` step 1. §5 keeps "update `yt-dlp` (`ytmd --update-engine`; stable, then nightly)" |
| 3 | §5 step 2: edit `clients.yaml`; the selectors and the `ladder` (cookie sources, player clients, proxy, format fallbacks) are data; "Add/reorder steps there" | §5's order rule and config-driven rule; `docs/troubleshooting.md` steps 2–4; the `.claude/rules/resilience.md` Map |
| 4 | §8: the dependency list (`yt-dlp[default]`, `yt-dlp-ejs`, `pyyaml`, the `dev` and `build` extras) | `pyproject.toml` `dependencies` and `[project.optional-dependencies]` |
| 5 | §10: one job because the private repo bills each job rounded up to a minute | `docs/contributing.md#continuous-integration`, first paragraph |
| 6 | §10: the planner picks ruff / mypy / pytest and fails open | the same paragraph and "The planner fails open"; `.claude/rules/ci.md` |
| 7 | §10: Python 3.10 + 3.14 on PRs and `main`, 3.10–3.14 on manual runs and tags | the same page, "Python versions" |
| 8 | §10: docs-only changes start no run | the same page, the last row of "What runs when" |
| 9 | §1: the list of docs pages (installation, usage, …) | `docs/index.md`, the "I want to…" table |
| 10 | §2: "Windows convenience: `install.bat` (venv + install), `run_gui.bat` (launch GUI)" | `docs/installation.md` (`install.bat`); the three names stay in the `.bat` rule |
| 11 | §9: "`build.bat` is a thin shim over `build_exe.py`. The build bundles `clients.yaml` (package data) and collects all `ytmd` submodules." | `docs/contributing.md#building-the-standalone-exe`. `06` §2.1 keeps only the stub and the frozen-build rule in §9 |
| 12 | §7: "so the conversion calls ffmpeg directly" | `docs/architecture.md#ffmpeg--post-processing` |
| 13 | §5: "through the restart flow below" (C3 deviation 3) | the flow is in `.claude/rules/resilience.md`, named in §5's first line |

## C5.3: the rule shape

Each rule is a bold sentence, then its check and its why where the rule has one to give (`06` §1).
Every check names something that exists, and was run or read on the day:
- `requires-python = ">=3.10"`;
- no module in `core/`, nor `strategies.py` or `policy.py`, imports `yt_dlp` or the downloader
  (grep);
- only `downloader.py` calls `run_with_resilience`, and only `cli.py` and `gui/app.py` call
  `logging.basicConfig` (grep; `downloader.py` mentions it only in a comment);
- `tests/unit/test_api.py`, `test_probe.py` (lazy construction; the exhausted ladder raises
  `ForbiddenError`), `test_download.py`, `test_errors.py`, `test_controller.py`, `test_cli.py` and
  `test_launcher.py` exist and test what their rules say;
- `.gitignore` lists `/ffmpeg.exe`;
- no player client or cookie source is named in `downloader.py` (grep).

Also in C5.3, from `06` §2.1:
- §1 points to `docs/status.md`;
- §10 names the guard's tests for a guard change;
- §11 says what a dated folder may still gain, and where its status is kept.

**Section by section** (blob characters; bullets as `blobsizes.py` counts them):

| Section | Chars before | After | Change | Bullets |
|---|---|---|---|---|
| Preamble | 207 | 379 | +172 (the area map, C5.4) | 0 → 0 |
| §1 | 792 | 583 | −209 | 0 → 1 |
| §2 | 735 | 517 | −218 | 2 → 2 |
| §3 | 539 | 583 | +44 | 0 → 2 |
| §4 | 1,847 | 2,117 | +270 | 8 → 8 |
| §5 | 1,167 | 1,077 | −90 | 1 → 3 |
| §6 | 528 | 569 | +41 | 3 → 3 |
| §7 | 770 | 670 | −100 | 3 → 3 |
| §8 | 377 | 302 | −75 | 2 → 1 |
| §9 | 418 | 356 | −62 | 0 → 1 |
| §10 | 1,012 | 928 | −84 | 6 → 5 |
| §11 | 849 | 729 | −120 | 2 → 2 |
| §12 | 3,626 | 3,626 | 0 | 25 → 25 |
| **Total** | **12,867** | **12,436** | **−431** | **52 → 56** |

"Before" is the C3 text (`36d9384`, the same as `696a14f`: C4 didn't touch `AGENTS.md`).

## Gate

### Code-span tokens (`c5_check.py 36d9384 HEAD`)

The old `AGENTS.md` has 153 distinct code spans, and the new one has 161. Nine of the old spans are
in neither the new `AGENTS.md` nor the four rules files. Each is at another home:

| Span | Class | Where it is |
|---|---|---|
| `.venv\Scripts\activate` | dropped with the F3 wording | the `.bat` files; `docs/installation.md`, `docs/contributing.md`, `docs/index.md` |
| `YYYYMMDD_<name>/` | kept inside a longer span | §11 now writes `.tasks/analysis/YYYYMMDD_<name>/` |
| `build`, `dev` | the extras (row 4) | `pyproject.toml` |
| `pyyaml`, `yt-dlp[default]` | the dependency list (row 4) | `pyproject.toml`; `yt-dlp[default]` also in `docs/troubleshooting.md` |
| `pip install -U "yt-dlp[default]"` | the playbook (row 2) | `docs/troubleshooting.md`, `docs/library.md` |
| `python scripts/fetch_ffmpeg.py` | the ffmpeg prerequisite (row 1) | `docs/installation.md`, `docs/contributing.md`, `docs/troubleshooting.md`; §7 keeps `scripts/fetch_ffmpeg.py` |
| `build_exe.py` | the §9 description (row 11) | `docs/contributing.md`, `build.bat` |

### Citations (`citations.py`, working tree at C5.5)

| | After C4 | After C5 |
|---|---|---|
| `AGENTS.md §N` citations | 158, 0 unresolved | 158, 0 unresolved |
| Cross-file anchors | 110 checked, 19 unresolved | 112 checked, the same 19 unresolved |
| Same-file anchors | 79 checked, 3 unresolved | the same |

The two new anchors, `docs/troubleshooting.md#http-403--forbidden` and
`docs/contributing.md#pre-commit`, resolve. Every link into `AGENTS.md` from elsewhere targets a
`## §N` anchor; nothing linked to the `###` headings §2 dropped.

### Other checks

- `ruff check .` and `mypy src`: pass. `pytest -q`: 172 passed. `node --test ".claude/hooks/*.test.mjs"`:
  205 passed.
- `ci_plan.py --base 696a14f --head HEAD`: `AGENTS.md` and `docs/contributing.md` are classed
  `none`. **CI:** none expected for C5.
- **One doc made wrong, and fixed (C5.5):** `docs/contributing.md` "Conventions" said "a UTF-16
  `requirements.txt`" for §8. The other citations still say what their sections hold: §4 (per-format
  methods, `basicConfig`), §5 (no hard-coded ladder), §7 (`ffmpeg.exe`), §10 (the gate, in
  `docs/status.md` and `docs/releasing.md`), §12, and `pyproject.toml:4` (the layout, through the §3
  stub).

## Size against D1: missed

| | C3 / C4 | C5 | Budget (D1) |
|---|---|---|---|
| `AGENTS.md` | 12,867 | **12,436** | ≤ 10,959 (from the launch-set budget) |
| `CLAUDE.md` | 1,541 | 1,541 | — |
| **Launch set** | 14,408 | **13,977** | **≤ 12,500** |

**The budget is missed by 1,477 characters.** `06` §10: "If a target is missed, the record says so
and the owner decides. Rules are never cut to make a number." Where the gap comes from:
- **§12 is 3,626 characters**, where `06` §2.1 expected about 2,600 for the grant. Phase A wrote it
  to the owner's accepted text, and C5 leaves it alone. That is about 1,000 of the gap.
- **The rule shape costs characters.** By commit (blob characters): C5.1 12,867 → 12,825 (−42);
  C5.2 → 12,161 (−664); C5.3 → 12,264 (+103), where the checks and whys outweigh what the rewording
  saved; C5.4 → 12,436 (+172, the area map). §4 alone grew by 270: it keeps every rule `06` §2.1
  lists, including the full public API.

The owner's options:
1. **Accept about 14,000** for the launch set: down 35% from the 21,470 measured in Phase 1, not
   the 42% D1 set. No further change.
2. **Tighten §12** to about 2,600 characters: the grant's wording is the owner's, so a session
   doesn't reword it unasked. That saves about 1,000 and leaves about 450 over.
3. **Drop the seven checks that only name a test file** (about 250 characters). They're the least
   informative checks; doing so departs from `06` §1. With option 2 as well, about 200 over remains.

Token counts come in Phase D (`/context all`).

## Deviations and readings of the plan

1. **D16's wording, adjusted for `install.bat`.** D16 reads "only find the venv and run one Python
   entry point". `install.bat` creates the venv and runs `pip install -e .[dev]`, which isn't an
   entry point of ours. The rule says "only create or find the venv and run one Python command",
   which is true of all three files.
2. **"Rule shape" for pointers and facts.** Pointer lines ("Build steps: …", "GUI view and the
   supervised GUI: …") stay pointers. A rule whose check would only restate the rule (the rate limit
   and sanitization, quality as a user choice) has a why and no separate check.
3. **The gate names the guard tests** (§10): `06` §2.1 lists them in the gate. They run after a
   change to the guard, as `docs/contributing.md#agent-git-guard` says, not before every commit.
   `scripts/check_guides.py` joins in C6.
4. **§10's "Tests" stub (C3 deviation 8)** keeps "offline by default", which is true of today's
   suite. C4 finding 1 (only CI deselects `network`) is still the owner's to settle.
5. **"Don't silently diverge from a `.tasks/` plan"** stays at the end of §12. `06` §2.1 puts it in
   §11, but moving it would be a move, and §12 is left byte for byte.

## Not verified here

- **Token counts and the real launch cost:** `/context all` on `main` after the umbrella merges
  (Phase D, step 4).
- **That an agent finds the area rules through the preamble map** without them loading: Phase D.

## Next

C6 on `docs/agent-guides-restructure-c6-guide-check`, from the umbrella: `scripts/check_guides.py`
(citations, links, sizes) with a `--root` option, its `CHANGELOG.md` entry, the gate line in
`AGENTS.md` §10 and `docs/contributing.md`, and the pre-commit hook. The size check should take the
budget the owner settles on here.
