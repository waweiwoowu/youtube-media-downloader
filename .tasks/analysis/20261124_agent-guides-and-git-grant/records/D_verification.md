# Record D — Phase D: verify, then measure again

**Date:** 2026-11-25
**Branch:** `docs/agent-guides-restructure-d-verify`, from the umbrella
`docs/agent-guides-restructure` at `51180f5` (the C6 merge). Before branching:
`git fetch --prune origin`. The umbrella was level with its remote, and `origin/main` was still
`bdc327f`.
**Plan:** `08_implementation_plan.md`, Phase D. Steps 1–3 run on the umbrella before the
hand-over, and are recorded here. Steps 4–7 run on `main` after the owner merges. They're the
owner's, and they'll be added to this record then.
**Session permission:** the standing grant in `AGENTS.md` §12.

## Step 1: the guide check

`python scripts/check_guides.py` on the umbrella (`51180f5`): **exit 0**. 126 files, 149 section
citations, 406 links and anchors; 0 failures; 87 notes, all in dated design folders (line links to
files the 2026-06 refactor removed, and placeholders). Every cited section and anchor outside
history resolves, checked by script.

## Step 2: the audits balance

Each earlier audit was re-run against the final tree (`51180f5`), not the tree it was written for.
Later phases moved and reworded text, so `d_audit.py` (scratchpad) traces each phrase that is no
longer verbatim to its present wording, and checks that wording by script.

| Audit | Re-run at `51180f5` | Result |
|---|---|---|
| C2: every (file, key phrase) of every row (`records/C2_claude_extraction.md`) | 88 pairs: 47 still verbatim; 41 moved by C3 or reworded by C4/C5, each traced to its present phrase and found | **balances**; 0 failures |
| C2: kept units and removed headings of `CLAUDE.md` | `c2_audit.py 41d851f 51180f5` | all OK; `CLAUDE.md` unchanged since C2 |
| C2: code-span tokens of the old `CLAUDE.md` | the same run | one missing everywhere: `pip install -U yt-dlp`, the wrong form dropped on purpose (F1, C2 record) |
| C3: the 8 moved blocks | their 29 code spans, in the rules files or `AGENTS.md` | none lost (C4 rewrote the text) |
| C3: the 26 duplicate lines | 54 key phrases, each in its named docs section | all found |
| C4: the rules files (`c4_check.py 36d9384 51180f5`) | spans before → after; headings; size | none lost; all five headings in all four; each under 30,000 |
| C5: `AGENTS.md` (`c5_check.py 36d9384 51180f5`) | spans of the C3-era `AGENTS.md` | 9 not in `AGENTS.md` or the rules, the same 9 the C5 record explains, each at its home; every `## §N` heading unchanged; §12 byte for byte the same |
| C5: the 13 dropped sentences | 24 facts at their homes | all found |

**Where the 41 traced phrases went:**

| Went through | Rows |
|---|---|
| C3 move, then C4 tightening (now in a rules file) | R11, R22, R30, R37 (×2), R38 (`root.after`), R41, R43, R44 |
| C5.1 (the prompt-audit wordings) | R39 (×2, F3/D16), R47 (F8), R51 (F5) |
| C5.2 (a drop with its home named) | R28 (×2), R29 (×2) |
| C5.3 (the rule shape) | R02–R06, R27, R28, R32 (×2), R33, R34, R35, R38, R40, R45, R46 (×2), R48, R50, R51, R52 (×2), R53, R54 |

`d_audit.py` holds each old phrase, its present file and phrase, and the phase that changed it.
Running it from the repo root, `python -X utf8 d_audit.py <rev>`, exits 1 on any untraced or
missing phrase.

## Step 3: sizes, on the blobs

| File | `main` before (`bdc327f`) | Umbrella (`51180f5`) | Change |
|---|---|---|---|
| `CLAUDE.md` | 126 lines, 7,401 | 26 lines, 1,541 | −79% |
| `AGENTS.md` | 290 lines, 16,384 | 230 lines, 12,578 | −23% |
| **Launch set** (both, every session) | **23,785** | **14,119** | **−41%** |
| `.claude/rules/resilience.md` | — | 93 lines, 6,199 | loads with `resilience/`, `launcher.py`, `downloader.py` |
| `.claude/rules/gui.md` | — | 63 lines, 3,272 | loads with `gui/` |
| `.claude/rules/tests.md` | — | 61 lines, 3,509 | loads with `tests/` |
| `.claude/rules/ci.md` | — | 60 lines, 3,450 | loads with `.github/` |
| `docs/status.md` | — | 68 lines, 4,184 | read by choice |

- **Against D1 (≤ 12,500 characters): missed by 1,619.** Phase 1 measured 21,470 characters
  (8.9k tokens) before Phase A added the grant. Against that, the launch set is down 34%, not
  D1's 42%. The C5 record gives the owner's options. The budget is still open.
- **Against `06` §10:** `CLAUDE.md` makes its target (≈ 1,900). `AGENTS.md` misses its target
  (≤ 200 lines, ≤ 10,500 characters) at 230 lines and 12,578. Every area guide is under 30,000.
- `inventory.py` (Phase 1's script) reads the working tree, where `core.autocrlf` adds a CR to
  every line: it reports 14,375 for the launch set, 256 more than the blobs. Its "Loads" label for
  `AGENTS.md` predates Phase A, which made `CLAUDE.md` import it. The blob figures above are the
  ones to use.

## Also checked on the umbrella

- The gate: `ruff check .` and `mypy src` pass; `pytest -q` 172 passed;
  `node --test ".claude/hooks/*.test.mjs"` 205 passed. That's also step 6's first half, run here
  ahead of `main`.
- **Area rules loading (a partial answer to step 5):** in the C4 session, `.claude/rules/ci.md` and
  `.claude/rules/gui.md` loaded as system reminders when Bash read `.github/` files and
  `src/ytmd/gui/app.py`. No load was seen for `resilience.md` or `tests.md`. That session started
  before the files existed, so this proves neither way for those two.

## Steps 4–7: on `main`, after the merge

**Date:** 2026-11-25. **Tree:** `main` at `be9a61e`, the merge of PR #16 (merged 2026-11-25; its
CI `check` run passed). Recorded on `docs/agent-guides-d-record`, a branch from that commit. Step 4
is the owner's, run in a fresh session and pasted into the prompt; the rest was run by this
session.

### Step 4: the owner's measurements

**`/context all`** (Claude Opus 5.5), **Memory files: 5.8k tokens**:

| File | Characters (blob) | Tokens | Characters per token |
|---|---|---|---|
| `CLAUDE.md` | 1,541 | 641 | 2.40 |
| `AGENTS.md` | 12,578 | 5.2k | about 2.42 |
| **Launch set** | **14,119** | **5.8k** | **about 2.43** |

- **Against 8.9k before: down 35%.**
- **Against D1 (≤ 5,200): missed by about 600 tokens.** The ratio matches Phase 1's 2.41, so the
  character count in step 3 predicted the miss.
- The Memory files list names only `CLAUDE.md` and `AGENTS.md`. None of the four area guides loads
  at launch.

**The owner's decision on the budget (2026-11-25): accept about 14,100 characters (5.8k tokens).**
- D1 is closed as missed, by the owner's choice. No rule is cut to make the number.
- The other two options in the C5 record are not taken: §12 keeps its wording, and the
  test-file-only checks stay.

**`/doctor prompt-audit`: no proposed diff.**
- **What it audited:** `CLAUDE.md`, `AGENTS.md` and the four area guides, on a tree identical to
  `origin/main`.
- **What it found:**
  - every path, symbol, command and setting the guides name exists and behaves as described;
  - there's no outdated prompt text: no capitalised emphasis, hedging, scaffolding or word limits;
  - the overlaps between `CLAUDE.md` and §12, `gui.md` and `resilience.md`, and §9 agree.
- **One finding, low confidence (flag only):**
  - **Where:** `.claude/rules/tests.md` says "No test carries the marker today" (Gotchas) and
    "(none today)" (Tests).
  - **Why it matters:** both are true now, but nothing re-checks them, and both go stale once a test
    is marked `network`.
- **Outside its scope:** the `network` marker's description in `pyproject.toml` says the tests are
  "deselected by default". `addopts` is only `-ra`, so that description is the stale one. This is
  C4 finding 1 again, still the owner's to decide.
- It also saw the fetch rule work: the git status shown at session start had the umbrella clean
  and tracking its remote, but the remote branch had been deleted when PR #16 merged.

**`/status`:** no length warning. The owner ran it in the VS Code extension after PR #17, and
pasted the panel on 2026-11-25. It lists the session and environment, and nothing about
instruction-file length. The panel names Claude Code 2.1.330, the extension's own build; the `claude`
CLI on `PATH` still answers 2.1.317.

### Step 5: the dry reads

**Not run.** No session has yet answered the four questions from the guides alone. The audit
session read the four area guides as files, which is not the same as a `Loaded` line, so whether
`tests.md` and `resilience.md` load on a path match is still unconfirmed.

### Step 6: the guard

- `node --test ".claude/hooks/*.test.mjs"` on `main`: 205 tests, 205 pass, 0 fail.
- **The plan's command, `node --test .claude/hooks/`, fails on Node 24.22.2** with
  `MODULE_NOT_FOUND`, as the B record found. The gate and the docs use the glob form. Two comments
  still give the bare-directory form: `.claude/hooks/git-guard.mjs` line 18 and
  `.claude/hooks/git-guard.test.mjs` line 1.
- **The two live tries: not run.** They need a fresh session.
- **The rest of the gate, on `main`:**
  - `ruff check .` and `mypy src` pass;
  - `pytest -q`: 172 passed;
  - `python scripts/check_guides.py`: exit 0, with 127 files, 150 section citations, 406 links and
    anchors, 0 failures and 87 notes. It reports the launch set at 14,119 characters, 1,619 over,
    without failing.

### Step 7: what wasn't verified, and what was seen in the first session

**Not verified:**
- the four dry reads, and a `Loaded` line for `tests.md` and `resilience.md` (step 5);
- the guard's two live tries (step 6);
- the hook under pre-commit, which still isn't installed (no `.git/hooks/pre-commit`; no
  `pre_commit` in the venv);
- `scripts/check_guides.py` on Python 3.10.

**Seen in this session**, against the plan's "What to watch":
- **Starting from the remote:** `git fetch --prune origin` showed the umbrella's remote `[gone]`.
  Grant step 2 then ran as written: `git switch main`, `git pull --ff-only origin main`
  (`bdc327f..be9a61e`), and `git branch -d` for the umbrella and its seven sub-branches.
  `git branch --merged origin/main` listed all eight first.
- **Branch switches:** every one ran as its own command, with nothing chained to a commit.
- **The commits:** no "may I commit?" prompt came up. Every message went through `git commit -F`.
- **Records:** the index row and this record are on the same branch. There's no `CHANGELOG.md`
  entry, because nothing changed in code.

**The owner's open decisions** (as recorded at the merge of PR #17):
- **The `network` marker:** add `-m "not network"` to `addopts`, or reword the marker's description.
  Either way, the two "today" lines in `tests.md` should go.
- **The two guard comments:** give them the glob form. That's a `.claude/` change, so it starts no
  CI run.
- **Optional:** unit tests for `scripts/check_guides.py`. These need a `TEST_INPUTS` entry.

**Decided and fixed on 2026-11-25** (branch `fix/network-marker-default`):
- **The marker:** `addopts` is now `-ra -m "not network"`, so a plain `pytest` deselects marked
  tests, and `pytest -m network` still runs only them. This was checked on a throwaway marked test
  outside the repo. `tests.md` drops both "today" lines, and its gotcha now covers a command-line
  `-m` replacing the default. `ci.yml` keeps its own `-m "not network"`, which is now redundant:
  removing it would class the PR `full` for no gain.
- **The guard comments:** both now give `node --test ".claude/hooks/*.test.mjs"`.
- **Still open, optional:** unit tests for `scripts/check_guides.py`.

**Added on 2026-11-25** (branch `chore/check-guides-tests`): unit tests for `scripts/check_guides.py`,
in `tests/unit/test_check_guides.py`.
- **Isolation:** the tests load the script by path, and build their own files in memory or as
  throwaway git checkouts in `tmp_path`. They never read the repo's Markdown, so a docs-only change
  still needs no pytest and starts no CI run.
- **CI:** `TEST_INPUTS` in `.github/scripts/ci_plan.py` now lists `scripts/check_guides.py`, so a
  change to the script alone runs pytest. `ci.yml`'s `paths` lists already re-include `**/*.py`.
- **Python 3.10:** not run here, where only 3.14 is installed. The PR's CI run tests 3.10 and 3.14,
  so it is the first run of the script, through these tests, on 3.10.

**Closed on 2026-11-27** (branch `chore/agent-guides-d-close-out`, from `main` at `53af019`, the
merge of PR #20). The session started from the remote: `git fetch --prune origin` showed
`chore/check-guides-tests` `[gone]`, and grant step 2 ran as written.

- **The guard's two live tries (step 6): both pass.** They ran in a throwaway clone in the session's
  scratch directory (`git clone --no-hardlinks`, then `remote set-url --push origin no-push`), one
  command per step:
  - `git -C <clone> commit --allow-empty -m "guard try"` on `main`: **blocked**. The hook answered
    `git-guard blocked this command: AGENTS.md §12 keeps this action for the owner.`, naming
    "commits on `main`".
  - `git -C <clone> switch -c scratch/guard-try`, then the same commit: **went through**
    (`a2bbbde`).
  - The clone was deleted. The block shows that `${CLAUDE_PROJECT_DIR}` expands inside `args`,
    although the hook's error label prints it unexpanded.
  - `node --test ".claude/hooks/*.test.mjs"`: 205 tests, 205 pass.
- **Area rules loading (step 5's open half): both load on a path match.** With the Read tool,
  opening `tests/unit/test_policy.py` loaded `.claude/rules/tests.md`, and opening
  `src/ytmd/resilience/clients.yaml` loaded `.claude/rules/resilience.md`, each as a system
  reminder. All four area guides have now been seen to load.
- **`scripts/check_guides.py` on Python 3.10:** PR #20's CI `check` run passed (merged
  2026-11-25). That run tests 3.10 and 3.14, so the script's unit tests passed on 3.10.
- **The hook under pre-commit: installed and run.** pre-commit 4.7.0 went into the venv
  (`pip install pre-commit`; it isn't in the `dev` extras), then `pre-commit install`. Its first
  `pre-commit run --all-files` passed ruff and mypy and **failed the guide check**:
  - **Cause:** `tests/unit/test_check_guides.py` (from PR #20) held a deliberately broken
    `CLAUDE.md` section citation in a test's source. The check reads every tracked file for
    citations, so `python scripts/check_guides.py` had exited 1 on `main` since PR #20, with two
    failures in that file. Nothing in CI runs the check, so nothing caught it.
  - **Fix:** the test spells the section sign as an escape (`§`), so its source holds no
    citation. The check exits 0 again (128 files, 162 section citations, 406 links and anchors,
    0 failures, 87 notes), and pytest passes (211).
  - The fix's commit was the first through the hook: ruff, mypy and the guide check all passed.
  - **Seen, not fixed:** in the hook's output, the section sign prints as two replacement
    characters. The check writes through Python's default pipe encoding, which on this machine
    isn't UTF-8; run directly with `python -X utf8`, it prints correctly.
- **Still not run:** the four dry reads. They need a session that has read only the guides; this
  one had read the expected answers in `08`.
