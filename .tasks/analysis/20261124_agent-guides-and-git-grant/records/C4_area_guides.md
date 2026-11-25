# Record C4 — Phase C4: the area guides

**Date:** 2026-11-25
**Branch:** `docs/agent-guides-restructure-c4-area-guides`, from the umbrella
`docs/agent-guides-restructure` at `36d9384` (the C3 merge). Before branching:
`git fetch --prune origin`. The session was on the umbrella with phases left, so it stayed. The
umbrella was level with `origin/docs/agent-guides-restructure`, and `origin/main` was still
`bdc327f`, so there was nothing to merge in.
**Plan:** `08_implementation_plan.md`, Phase C, C4; the template and contents: `06` §4.
**Session permission:** the standing grant in `AGENTS.md` §12.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| C4.1 | `4d56769` | `docs(rules): give the area rules the template headings` | the four `.claude/rules/*.md` |
| C4.2 | `a327be0` | `docs(rules): tighten the resilience rules` | `.claude/rules/resilience.md` |
| C4.3 | `902fb2a` | `docs(rules): tighten the GUI rules` | `.claude/rules/gui.md` |
| C4.4 | `ebd000c` | `docs(rules): tighten the test rules` | `.claude/rules/tests.md` |
| C4.5 | `cc490a3` | `docs(rules): tighten the CI rules` | `.claude/rules/ci.md` |
| C4.6 | `306d0c8` | `docs(rules): name AGENTS.md in two section citations` | `.claude/rules/resilience.md`, `.claude/rules/tests.md` |
| C4.7 | (this commit) | `docs(analysis): record C4` | this file, `.tasks/analysis/README.md` |

C4.1 is moves only: `git diff --numstat 36d9384 4d56769` is 41 insertions and 0 deletions, all
headings and blank lines. C4.2–C4.5 are the plan's one tightening commit per file. C4.6 is a
two-line fix found by `citations.py` after C4.5: "and §5" and "and §3" named no file, so the check
filed them under "other". The frontmatter and title of each file are unchanged from C3 (compared on
the blobs). The sub-branch is merged into the umbrella with `git merge --no-ff` after C4.7.

## C4.1: where each line went

| File | Line (C3 text) | Heading |
|---|---|---|
| `resilience.md` | "How it works (`resilience/`):" and the A38 bullet | Map |
| `resilience.md` | A39 (UA headers), A41 (engine self-update) | Rules |
| `gui.md` | A46 (view-only), A48 (never runs pip) | Rules |
| `tests.md` | A64 (Tests) | Rules |
| `ci.md` | A68 (never negate a path a check reads) | Rules |

Gotchas, Tests and Read more were empty until the tightening commits. `c4_shape.py` (scratchpad)
did the move, and asserted that every old line was still in the file, in order.

## C4.2–C4.5: what each moved line became

| Unit | Now |
|---|---|
| A38 | The `resilience.md` Map, one row per file. Each clause of the bullet is in its file's row, word for word. |
| A39 | Rule "UA headers stay off by default", with its check (`user_agents.enabled: false`) and why. |
| A41 | Three rules: an engine update needs a fresh process; the startup check runs at most daily and fails silently; per-user state lives outside the repo. The frozen-build sentence became a gotcha that points to `AGENTS.md` §9, and the design link moved to Read more. |
| A46 | Two rules: view-only, all work through the controller; callbacks through `root.after`, never block Tk. |
| A48 | Rule "The supervised GUI never runs pip". "(see §5)" became the launcher's path (C3 deviation 5). |
| A64 | Three rules: mark network tests, everything else offline; keep the pure modules unit-tested; never touch the real engine state. "excluded by default" was narrowed (finding 1). |
| A68 | Two rules: never negate a path a check reads; remove both `paths` lists if checks become required. Sentence case, no trailing ";" (C3 deviation 4). |

**New text, and where each fact was read.** `06` §4 lists these contents beyond the moved units.
Every one was checked against the code on the day:

| File | New rule or gotcha | Source |
|---|---|---|
| resilience | First attempt leaves the player clients to yt-dlp; client swaps go in the ladder | `clients.yaml` `defaults` comment |
| resilience | Keep the ladder's order; the 360p last-ditch clients go last | `clients.yaml` `ladder` comments |
| resilience | An audio selector edit changes `core/quality.py` with it | `clients.yaml` `formats.audio` comment; `tests/unit/test_audio_selection.py` docstring |
| resilience | A misspelled ladder key is ignored; omitted inherits, `null` clears | `config.py` `_AUTH_KEYS` and `_parse`; `strategies.py` `_resolve` |
| resilience | `clients.yaml` is cached for the process | `config.py` `_cache` |
| resilience | `format_fallbacks` steps are skipped during extraction | `strategies.py` `build_attempts`; `downloader.py` `probe()` passes `kind=None` |
| resilience | The daily check fails silently | `engine_state.should_check` (24 hours); `controller.check_engine_async` swallows errors |
| gui | An update request is refused while a download runs | `app.py` `_request_engine_update` (`_download_active`) |
| gui | `main()` returns the exit code; the in-process fallback thread | `gui/__main__.py`; `app.py` `main`, `_update_engine_thread` |
| tests | `bare`, `_isolated_engine_state` | `tests/conftest.py` |
| tests | Only CI deselects `network` | `ci.yml` (`-m "not network"`); `pyproject.toml` `addopts` |
| tests | A test that needs another ladder builds its own `ResilienceConfig` | `tests/unit/test_strategies.py` |
| tests | `-k ladder` example | ran: 3 passed, 2 deselected |
| ci | Keep the two `paths` lists identical | `ci.yml` ("keep identical to the pull_request list above") |
| ci | The planner fails open; first match wins | `ci_plan.py` docstring; ran `--files foo.xyz` ("no rule classifies it: fail open") |
| ci | Standard library only, Python 3.10 | `ci_plan.py` docstring and imports |
| ci | Batch CI changes | `ci_plan.py` `RULES` (`.github/workflows/*`, `.github/scripts/*` are `full`) |
| ci | `*` matches `/`; tag pushes ignore path filters; PR runs cancel | `ci_plan.py` `RULES` comment; `ci.yml` `push` comment and `concurrency` |

Rules that already have a home in `AGENTS.md` are pointed to, not restated: `TEST_INPUTS` and the
merge order (§10), the `yt_dlp` import guard (§3), the shared controller (§6), the frozen build
(§9), the order of a 403 fix (§5).

## Gate

### Per file (`c4_check.py 36d9384 HEAD`, on blobs)

| File | Bullets before → after | Code spans before → after | Spans lost | Headings | Chars (< 30,000) | Lines |
|---|---|---|---|---|---|---|
| `resilience.md` | 3 → 17 | 19 → 72 | none | Map, Rules, Gotchas, Tests, Read more | 6,199 | 93 |
| `gui.md` | 2 → 11 | 4 → 40 | none | same | 3,272 | 63 |
| `tests.md` | 1 → 14 | 4 → 55 | none | same | 3,509 | 61 |
| `ci.md` | 1 → 13 | 2 → 32 | none | same | 3,450 | 60 |
| **Total** | 7 → 55 | | | | **16,430** | 277 |

"Before" is C3's text. Bullets don't count the `paths:` globs. Table rows aren't bullets, so the
Map content isn't in the bullet counts.

### Citations (`citations.py` on the working tree at C4.6)

| | After C3 | After C4 |
|---|---|---|
| `AGENTS.md §N` citations | 140, 0 unresolved | 155, 0 unresolved (12 new in the rules files; the rest are in the C3 record) |
| Cross-file anchors | 19 unresolved | 107 checked, the same 19 unresolved |
| Same-file anchors | 3 unresolved | 79 checked, the same 3 unresolved |

All 22 new anchors in the rules files resolve. The unresolved ones are the known false positives
from C1–C3: line anchors in history, and placeholder anchors in the analysis notes.

### Other checks

- `ruff check .` and `mypy src`: pass. `pytest -q`: 172 passed. `node --test ".claude/hooks/*.test.mjs"`:
  205 passed. Run before C4.1; C4 changes no file any of them reads.
- `ci_plan.py --base 36d9384 --head HEAD` classes all four files `none` (Markdown). **CI:** none
  expected for C4.
- **The launch set is unchanged**, at 14,408: C4 touches only the rules files, which load with a
  matching file. C5's cut of 1,908 from `AGENTS.md` stands.
- **No doc made wrong by C4.** Finding 1 is a doc that was already wrong.

## Findings (in the code, while writing the guides)

1. **The `network` marker is deselected only in CI.** `ci.yml` runs `pytest -m "not network"`.
   `pyproject.toml` has `addopts = "-ra"` and no `-m`, so a plain local `pytest` runs marked tests
   too. Three texts say otherwise: the marker's own description in `pyproject.toml` ("deselected by
   default"), `docs/contributing.md#tests` ("deselected") and the C3 text of `tests.md` ("excluded
   by default"). No test carries the marker today, so nothing runs that shouldn't yet. `tests.md`
   now says what's true (rule plus gotcha). The fix belongs to the owner, as one of:
   - add `-m "not network"` to `addopts` (a `pyproject.toml` change: CI classes it `full`, one full
     run; `pytest -m network` still selects them, since a later `-m` wins);
   - or reword the marker description and `docs/contributing.md#tests` to "CI deselects them".

   Neither is in this plan, which makes no runtime or config change.
2. **The GUI runs one job outside the controller.** The in-process update fallback
   (`_update_engine_thread`) calls `update_engine` on its own thread. It runs only when the GUI isn't
   supervised. The rule "all work goes through the controller" is kept as it was, and `gui.md` lists
   the exception as a gotcha.
3. **Two of the four rules files were seen loading.** In this session, which started before they
   existed, `.claude/rules/ci.md` arrived as a system reminder after Bash read `.github/` files, and
   `gui.md` after Bash read `src/ytmd/gui/app.py`. No reminder appeared for `resilience.md` or
   `tests.md` when Bash read their files. This is weaker than Phase D's test: it was one session,
   the reads went through Bash, and the session saw the files after it started. Phase D step 5
   still checks all four in a fresh session.

## Deviations and readings of the plan

1. **The files are bigger than `06` §4 expected:** resilience 6,199 (≈ 3,000 expected), gui 3,272
   (≈ 1,200), tests 3,509 (≈ 1,200), ci 3,450 (≈ 900). The template's Map table, the check and why
   of each rule, and the Gotchas, Tests and Read more sections weren't in the estimate. All four
   are far under the 30,000 cap, and none is in the launch set. Nothing was cut to meet the
   estimate (`06` §10: rules are never cut to make a number).
2. **C3 deviation 1 (`TEST_INPUTS`)** is settled as C3 proposed: the rule stays in `AGENTS.md` §10,
   and `tests.md` points to it in a gotcha and in Read more. The owner didn't ask to move it.
3. **Some new rules overlap text outside `AGENTS.md`.** "Batch CI changes" and "the planner fails
   open" are also in `docs/contributing.md#continuous-integration`, and the planner's docstring
   states fail-open too. `06` §1 lets a point-of-use comment explain its own code. The docs page is
   the human copy of what the rules files hold for Claude, and the rules files are Claude-only
   (`06` §4, option B). No phase reworks `docs/contributing.md`'s CI section. If the owner wants one
   home, the docs bullets can become links in a later change.
4. **A41's "refused while a download runs" is in two files:** the `resilience.md` update rule (moved
   text) and a `gui.md` rule (new, from `06` §4). Each file loads with different code, and the
   check lives in `gui/app.py`.
5. **C4.6 is a seventh commit,** a citation fix after the four tightening commits rather than an
   amend to two earlier commits.

## Not verified here

- **That all four rules load in a fresh session** (finding 3; Phase D step 5).
- **Token counts:** `/context all` on `main` after the umbrella merges (Phase D, step 4).

## Next

C5 on `docs/agent-guides-restructure-c5-tighten-root`, from the umbrella: the rewording pass on
`AGENTS.md`. It carries C3 deviations 3 and 9 and must cut 1,908 characters (`AGENTS.md` ≤ 10,959).
Its one-line map of the area rules names the four files above.
