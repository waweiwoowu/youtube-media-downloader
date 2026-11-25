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

## Steps 4–7: the owner's, on `main` after the merge

Not run here; each needs `main` or a fresh session:

4. `/context all`: the Memory files tokens, against 8.9k before (D1: ≤ 5,200). The blob figures
   above predict about 14.1k characters for the launch set. `/doctor prompt-audit`: its findings.
   `/status`: any length warning.
5. The four dry reads (`08`, Phase D step 5) in a fresh session. For the second one, watch for a
   `Loaded .claude/rules/tests.md` line when `tests/unit/test_policy.py` is opened. Also open a
   file under `src/ytmd/resilience/` and look for `resilience.md`.
6. The guard's two live tries from a fresh session.
7. Add the results to this record: a `## Steps 4–7` section, committed on a branch of its own.

## Not verified here

- Token counts, and whether the launch set lands under the 5,200-token budget (step 4). From the
  character count, it likely doesn't.
- That all four rules files load in a fresh session (step 5).
- The hook under pre-commit, and Python 3.10 for `scripts/check_guides.py` (C6 record).
