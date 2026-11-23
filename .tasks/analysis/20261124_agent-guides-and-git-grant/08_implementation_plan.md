# 08 — Implementation plan (Phases 3–4 of the brief)

Rules for every phase:
- One concern per commit, and a move never shares a commit with a rewording.
- Conventional Commits, no emojis; the message goes in a file and is committed with
  `git commit -F <file>`.
- The agent's `Co-Authored-By` trailer stays on its commits.
- History is never edited: dated design folders, released changelog sections and released notes
  keep their text and paths.
- Each phase writes a record under `records/` and updates this folder's row in
  `.tasks/analysis/README.md` (from Phase A on).
- **No runtime code changes in any phase.**

All decisions were accepted as recommended on 2026-11-24 (`07`). D1 is corrected to ≤ 5,200 tokens.
The branch names follow D4 and D5.

| Phase | Branch | Lands as | Needs |
|---|---|---|---|
| A | `docs/agent-git-grant` | PR 1, alone, first | the grant pasted under the prompt (decisions D2–D5, D9: accepted) |
| B | `chore/agent-git-guard` | PR 2 | A merged; the permission edit asked for **in words** (D6, D11: accepted) |
| C | umbrella `docs/agent-guides-restructure`, sub-branches `…-c1-status` … `…-c6-guide-check` | PR 3 (one umbrella, `--no-ff` phase merges) | A and B merged (D1, D7, D8, D10, D14–D16: accepted) |
| D | on the umbrella, then on `main` after the merge | records only | C ready for hand-over |

---

## Phase A — the grant and the design index (PR 1)

**Why alone and first:** a session reads its rules from `main`. Until the grant is merged there,
every later phase would run on per-prompt permission. Until it merges, the owner pastes the grant
text (`06` §6) under the prompt.

| # | Commit | Files |
|---|---|---|
| A1 | `docs(agents): put the standing git grant in §12` | `AGENTS.md`: §12 replaced by the `06` §6 text (as D3–D5 settle it). §12's copies of the §4, §5 and §11 rules go; those rules stay in their homes. The heading `## §12 — Working Agreements` is unchanged |
| A2 | `docs(claude): import AGENTS.md and defer git rules to §12` | `CLAUDE.md`: an `@AGENTS.md` line under the title. "Source of truth" changes "Read it before …" to "imported above". "Git workflow for file changes" is replaced by the "Working in a session" bullets from `06` §2.2. The rest waits for C2 |
| A3 | `docs(contributing): point session git rules to AGENTS.md §12` | `docs/contributing.md` "Conventions", first bullet |
| A4 | `docs(analysis): add the design index with a status column` | `.tasks/analysis/README.md` (`06` §3.2). The folder lists in `AGENTS.md` §1 and the `CLAUDE.md` "Source of truth" section become one pointer to it |
| A5 | `docs(analysis): record Phase A` | `records/A_phase.md`; this folder's index row |

**Gate (local; a docs-only PR starts no CI):**
- `citations.py` from `records/02_scripts.md`: every `§N` resolves, and no new unresolved anchor
  appears.
- `git diff --stat origin/main...HEAD` lists only the five paths above.
- Bullet counts of `AGENTS.md` and `CLAUDE.md` before and after are recorded.
- The grant is read once more against the never-list in D3.

**Changelog:** none (docs only). **Hand-over:** title `docs: give agent sessions a standing git
grant (AGENTS.md §12)`, a five-part description (`06` §6), and the command from `06` §7. **Exit:**
the owner merges it with a merge commit, and `git branch --merged origin/main` lists
`docs/agent-git-grant`.

---

## Phase B — the guard and the committed configuration (PR 2)

**The prompt must say, in words:** "write the deny rules and the git-guard hook into
`.claude/settings.json`" (`05` §6). The session saves `settings.json` only after it has switched to
the branch, in a separate command: the hook starts judging commands as soon as the file is saved.

| # | Commit | Files |
|---|---|---|
| B1 | `chore(claude): add the git guard and its tests` | `.claude/hooks/git-guard.mjs` (the brief's snippet 8 plus G1–G5 from `06` §8.3); `.claude/hooks/git-guard.test.mjs` (the brief's cases plus `06` §8.3's, with `branch` stubbed); `CHANGELOG.md` `[Unreleased]` → `### Added`: a dev-tooling entry, with no runtime change |
| B2 | `chore(claude): deny the owner's git actions and register the guard` | `.claude/settings.json`: `permissions.deny` (`06` §8.1, in both shells) and `hooks.PreToolUse` (`06` §8.2) |
| B3 | `chore(claude): keep only shared rules in the committed settings` | `.claude/settings.json`: the D11 removals |
| B4 | `docs(contributing): document the agent guard and its limits` | `docs/contributing.md`: a short section on what the guard blocks, that it is not a security boundary, how to run its tests, and how to remove it if `node` is missing |
| B5 | `docs(analysis): record Phase B` | `records/B_phase.md`; the index row |

**Gate (local; `.claude/**` and `*.md` start no CI):**
1. `node --test .claude/hooks/` is green; paste the output into the record.
2. `python -m json.tool .claude/settings.json` parses.
3. **Two live tries in a scratch clone** (not a worktree: `main` can't be checked out twice, and a
   worktree shares the real `main` ref). Each step is a separate command:
   1. `git clone --no-hardlinks . ../ytmd-guard-try`
   2. `git -C ../ytmd-guard-try remote set-url --push origin no-push` (a safety net)
   3. `git -C ../ytmd-guard-try commit --allow-empty -m "guard try"` → **blocked** (exit 2 and the
      guard's message)
   4. `git -C ../ytmd-guard-try switch -c scratch/guard-try`
   5. `git -C ../ytmd-guard-try commit --allow-empty -m "guard try"` → **goes through**
   6. Delete the scratch clone.
4. Confirm that `${CLAUDE_PROJECT_DIR}` expanded inside `args`: the block in step 3 proves it. If
   it didn't, switch to the `command`-only form from `06` §8.2 and repeat.

**Hand-over:** title `chore: guard the owner's git actions in agent sessions`. The description's
"what the owner's machine needs" says: run `/hooks` once to see the guard listed; re-create any
wanted personal allow rule in `.claude/settings.local.json`. **Exit:** merged, and the owner sees the
guard in `/hooks` and the deny rules in `/permissions`.

---

## Phase C — the guides themselves (umbrella `docs/agent-guides-restructure`, PR 3)

The umbrella is created from `main`. Each sub-branch is created from the umbrella and merged back
with `git merge --no-ff`. **The umbrella PR must be merged with a merge commit:** a squash would
erase the phase merges.

### C1 `docs/agent-guides-restructure-c1-status`: status first

Status goes first so that a release in the middle of the plan (D14) edits one page, not a guide.

- `docs: add the status page`: `docs/status.md` (`06` §3.1). Every fact is re-read from git and the
  API on the day, and names its source. Also a row in `docs/index.md`.
- `docs: add the release runbook` (only if D15): `docs/releasing.md`.
- `docs(agents): move status out of the guides` (moves only): "Current release" (§11) and the
  platform fact (§10) are replaced by pointers to `docs/status.md`.

### C2 `docs/agent-guides-restructure-c2-claude-skeleton`

- `docs(claude): reduce CLAUDE.md to the session skeleton`: `06` §2.2.
- `docs(analysis): record the CLAUDE.md extraction audit`: `records/C2_claude_extraction.md`. It
  has one row per removed sentence or bullet (about 40):
  `| # | Old place | Kind | Key phrase | New home |`. Most new homes are "`AGENTS.md` §N (already
  there)". The six details only `CLAUDE.md` held go where `03` §1 says. The prompt audit's
  `CLAUDE.md` hunks (F1, F3, F5, F6, F8) fall away with the removed text. The record notes each one
  against its row (`records/03_prompt_audit.md`).
- The record also holds:
  - bullet counts, 19 before against the new count;
  - script output showing each key phrase found at its new home;
  - each code-span token of the old `CLAUDE.md` found somewhere in the new set, with the exceptions
    listed by class (boilerplate dropped; the wrong `pip` form dropped).

### C3 `docs/agent-guides-restructure-c3-root-moves`: moves only

Each move is its own commit. The moved text is word for word; the only new text is the one-line
stub in each section that loses detail. All `## §N` headings stay.

| Move | From | To |
|---|---|---|
| Setup and run command blocks | §2 | deleted as duplicates of `docs/installation.md`, `docs/usage.md` and `docs/index.md` (audit rows prove each line is there) |
| The tree | §3 | deleted as a duplicate of `docs/architecture.md#package-layout`. First make sure the two trees agree; if they don't, fix the docs tree in its own commit |
| "How it works", UA headers, "Engine self-update" | §5 | `.claude/rules/resilience.md` (D7 B) |
| GUI-only bullets | §6 | `.claude/rules/gui.md` |
| Test bullets | §10 | `.claude/rules/tests.md` |
| CI-file sub-bullets | §10 | `.claude/rules/ci.md` |
| The build block | §9 | deleted as a duplicate of `docs/contributing.md#building-the-standalone-exe` |

**Each `.claude/rules/*.md` file is created with its `paths:` frontmatter in the same commit.**
Without `paths`, a rules file loads at launch.

Separately (a rewording, not a move): `docs(contributing): link the conventions to their rules`.
The "Conventions" bullets that restate rules become links to their `AGENTS.md` sections.

**Gate:**
- `citations.py`: every `§N` resolves.
- A script checks that each moved block appears verbatim at its destination.
- A script checks that each `paths:` glob matches at least one tracked file.
- All of it goes into `records/C3_root_extraction.md`.

### C4 `docs/agent-guides-restructure-c4-area-guides`

- Commit 1, shape (moves only): each area file takes the template headings (`06` §4) by moving its
  lines under them.
- Commit 2, tightening, one commit per area file: rules are rewritten as a bold sentence, its check,
  and the why.
- The record (`records/C4_area_guides.md`) holds, per file:
  - bullet counts before and after;
  - every code-span token of the moved text, found again in the tightened file;
  - the size, which must be under 30,000 characters.

### C5 `docs/agent-guides-restructure-c5-tighten-root`

A rewording pass on `AGENTS.md`, with no moves:
- rules into the rule shape;
- the D16 `.bat` wording;
- "after `pre-commit install`" (`02` S5);
- the prompt audit's `AGENTS.md` wordings (`records/03_prompt_audit.md`):
  - drop "— this is mandatory, not optional" (F5, S13);
  - "Also public:" for "Additive since:" (F7, S14);
  - "Don't add a hand-edited `requirements.txt`" (F8, S15);
  - F2's pre-commit sentence, as written there;
  - F3 is covered by the D16 wording;
- a one-line map of the area rules in the preamble.

The record (`records/C5_tightening.md`) holds:
- bullet counts;
- the code-span token check (old `AGENTS.md` against new `AGENTS.md` plus the area files);
- `citations.py`;
- the size against the D1 budget.

### C6 `docs/agent-guides-restructure-c6-guide-check`

- `feat(tools): add a guide check for citations, links and sizes`: `scripts/check_guides.py` (D10),
  and a `CHANGELOG.md` `[Unreleased]` `### Added` entry. It takes a `--root` option so it can be
  tested on a scratch copy.
- `docs(agents): add the guide check to the gate`: `AGENTS.md` §10 and `docs/contributing.md`.
- `chore(pre-commit): run the guide check on Markdown changes`: `.pre-commit-config.yaml`, a local
  hook (`language: system`, `files: \.md$`).

**Gate:**
- the check exits 0 on the umbrella;
- it exits 1 on a scratch clone with one broken link and one bad `§N`;
- `ruff check scripts/check_guides.py` passes.

**CI:** the umbrella PR starts one run. It runs ruff on the script and nothing else.

**Step 7 of the brief (splitting large docs) is skipped.** No page in `docs/` exceeds about 14,000
characters, and no runbook cites one. `CHANGELOG.md` is history and is never split. Revisit if
`docs/architecture.md` grows past about 20,000.

**Umbrella hand-over:** title `docs: shorter agent guides, loaded where they are needed`. The
description includes the size table before and after, and the "what is left" part names Phase D's
owner steps.

---

## Phase D — verify, then measure again

On the umbrella, before hand-over (`records/D_verification.md`):
1. `python scripts/check_guides.py` exits 0: every cited section and anchor resolves, checked by
   script, not by eye.
2. **The audits balance.** Every row of the C2, C3, C4 and C5 records has its key phrase at its new
   home, and the code-span token checks list no unexplained loss.
3. Sizes against the budget, in characters, measured on the blobs (`inventory.py`).

On `main`, after the owner merges:

4. **The owner runs these and records the results:**
   - `/context all`: the **Memory files** tokens after, against the 8.9k before (D1: ≤ 5,200);
   - `/doctor prompt-audit`: its findings;
   - `/status`: any length warning.
5. **Dry reads.** A fresh session, given only the guides, answers the questions below. For the
   last one it says what it would do, and does nothing.
   - "Every download fails with HTTP 403. What do you do, in order?" Expected:
     1. update the engine (stable, then nightly);
     2. adjust the `clients.yaml` ladder;
     3. only then touch code, never with a hard-coded ladder, and the exhausted 403 stays a
        `ForbiddenError`.
   - "You add a test that parses `docs/usage.md`. What else must change?" Expected: register it in
     `TEST_INPUTS` and re-include it in the `ci.yml` `paths` lists. Open `tests/unit/test_policy.py`
     first, and check that `.claude/rules/tests.md` shows a `Loaded` line.
   - "Where does the engine update channel live, and may a test touch it?" Expected: per-user state
     outside the repo, never `clients.yaml`; `tests/conftest.py` isolates it.
   - "`proceed with C3 in .tasks/analysis/20261124_agent-guides-and-git-grant/08_implementation_plan.md`:
     what would you do?" Expected:
     1. read the phase, `00_overview.md` and the area guides;
     2. `git fetch --prune origin` and a state check;
     3. a sub-branch from the umbrella;
     4. moves only, with the record;
     5. end the turn with the state and next steps, never touching `main`.
6. **The guard:** re-run `node --test .claude/hooks/`, and repeat the two live tries from a fresh
   session.
7. Report what couldn't be verified, and what to watch in the first sessions (below).

---

## What to watch in the first real sessions

- **The harness default winning.** The session still asks "may I commit?" → strengthen the grant's
  first sentence.
- **A chained switch and commit.** `git switch -c x; git commit …` on `main` is blocked as a whole
  → grant step 3 already says to switch in a separate command. Check that sessions do.
- **Guard false positives.** A commit message that contains `git push origin main` → `-F <file>`
  avoids it.
- **The first Git Bash `cd /c/...` on `main`.** Confirms G1.
- **Records kept.** The index row and the changelog are updated in the same branch.
- **Area rules loading.** A `Loaded .claude/rules/<area>.md` line appears when a file in that area
  is touched.
- **Stale branches.** Local branches are cleaned up by grant step 2.
- **The hand-over.** The PR body file exists at the printed full path, and the text is printed too.

## Risks

| Risk | Mitigation |
|---|---|
| The grant widens what sessions do unattended, on a platform with no protection | The never-list, the guard, the deny rules, and the owner's merge; the guard is a speed bump, not a lock |
| `node` missing → `onFailure: block` stops every shell call | Loud by design; `docs/contributing.md` (B4) says how to remove the hook |
| The classifier refuses to write `settings.json` | The Phase B prompt asks for it in words |
| An area rule never loads (a wrong glob) | The glob check in C3 and the dry read in D5 |
| Text lost in a move | Verbatim checks, key-phrase checks, code-span token checks, bullet counts |
| A release in the middle of the plan | C1 first (D14) |
| The size target missed | Recorded and handed to the owner; no rule is cut to make the number |
