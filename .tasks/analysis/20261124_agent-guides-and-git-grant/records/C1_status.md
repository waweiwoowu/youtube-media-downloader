# Record C1 — Phase C1: status first

**Date:** 2026-11-24
**Branch:** `docs/agent-guides-restructure-c1-status`, from the umbrella `docs/agent-guides-restructure`,
which was created from `main` at `bdc327f` (the merge of PR #15, Phase B). Before branching:
`git fetch --prune origin`; the session was on `chore/agent-git-guard`, which
`git branch --merged origin/main` listed, so `git switch main`, `git pull --ff-only origin main`
(`029dc9d..bdc327f`) and `git branch -d chore/agent-git-guard`. Each switch ran as its own command.
**Plan:** `08_implementation_plan.md`, Phase C, C1
**Session permission:** the standing grant in `AGENTS.md` §12, on `main` since PR #14.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| C1.1 | `7b977f3` | `docs: add the status page` | `docs/status.md`, `docs/index.md` |
| C1.2 | `236b90d` | `docs: add the release runbook` | `docs/releasing.md`, `docs/status.md`, `docs/index.md` |
| C1.3 | `efded68` | `docs(agents): move status out of the guides` | `AGENTS.md` |
| C1.4 | (this commit) | `docs(analysis): record C1` | this file, `.tasks/analysis/README.md` |

The sub-branch is merged into the umbrella with `git merge --no-ff` after C1.4.

What each one did:
- **C1.1.** `docs/status.md` follows the `06` §3.1 draft's sections: Release, Hosts, Gates,
  Switches, Next. Every fact was re-read on the day (see "Facts re-read") and names its source.
  `docs/index.md` gets a "Start here" row and a "Document map" entry.
- **C1.2.** `docs/releasing.md` (D15): a `release/vX.Y.Z` branch bumps both version files, cuts the
  changelog section and its compare links, runs the gate, and opens a PR. The owner's steps are
  marked as such: merge commit, annotated tag, GitHub release, optional `.exe`. It follows how PR #5
  cut `v0.2.1`: one `chore(release): v0.2.1` commit that touched `pyproject.toml`,
  `src/ytmd/__init__.py`, `CHANGELOG.md` and `AGENTS.md`'s "Current release" line, then an annotated
  tag on the merge commit. The status page links the runbook from "Next", and `docs/index.md` gets a
  row and a map entry.
- **C1.3.** Moves only. In `AGENTS.md`, two status facts are replaced by pointers:

  | Section | Before | After |
  |---|---|---|
  | §11 | Current release: `0.2.1`. | Current release: `docs/status.md#release`. |
  | §10 | (they're only safe because the Free plan has no branch protection); | (they're only safe while no check can be required: `docs/status.md#hosts`); |

  The §10 rule and its reason stay; only the platform fact moved. These are the two units that
  `classify.py` (`records/02_scripts.md`) labels as status: units 68 and 73 of the audited
  `AGENTS.md`. All `## §N` headings keep their numbers and titles.

## Facts re-read on 2026-11-24

| Fact | Read from | Value | Against the `06` §3.1 draft |
|---|---|---|---|
| Latest release | `git for-each-ref refs/tags`, `gh api …/releases/latest` | `v0.2.1`, annotated, on `c38afba` (PR #5, 2026-06-13); release marked Latest | same |
| Pre-release tag | `git for-each-ref`, `git show v0.3.0-alpha.1:pyproject.toml`, `…:src/ytmd/__init__.py`, `gh api …/releases`, `CHANGELOG.md` headings | `v0.3.0-alpha.1`, lightweight, on `22b6fce` (PR #6, 2026-09-16); no release; no changelog section; version files `0.2.1` | same |
| Open cycle | `git log --merges --first-parent v0.2.1..origin/main` | PRs #6–#15; `main` at `bdc327f`; version files `0.2.1` | draft said #6–#12 and `e18de06`: PRs #13–#15 merged since |
| CI | `.github/workflows/ci.yml` | one `check` job on `ubuntu-latest`; `PYTHONS_CHECK` 3.10, 3.14; `PYTHONS_FULL` 3.10–3.14 on `v*` tags and manual runs | same |
| GitHub plan, protection | `gh api user` (`plan.name`), `gh api …/branches/main/protection`, `gh api …/rulesets` | `free`; both answer HTTP 403 "Upgrade to GitHub Pro or make this repository public" | same |
| Merge settings | `gh api repos/{owner}/{repo}` | `private=true`, `allow_merge_commit=true`, `allow_squash_merge=false`, `allow_rebase_merge=false`, `delete_branch_on_merge=true` | **changed:** the draft said squash and rebase allowed and delete-on-merge off. The owner has applied D13 steps 1–2 |
| Remote branches | `git branch -r` | `origin/main` only | `origin/feat/auto-update-engine` is gone (D13 step 3). No stale local branch is left either (D13 step 4) |
| `.exe` | `gh api …/releases` (`assets`) | no release has an asset | new on the page: "no GitHub release carries one" |
| Development machine | `ver`, `--version` of Python (venv), Claude Code, node, gh, git; `git config core.autocrlf` | Windows 11 (10.0.26200); Python 3.14.2; Claude Code 2.1.317; Node v24.22.2; gh 2.103.3; git 2.51.2; `autocrlf=true` | same, with exact Node, gh and git versions |
| pre-commit | `.git/hooks/pre-commit`, `python -m pre_commit --version` | no hook; module not in the venv (nor in the `dev` extra) | new on the page; evidence for `02` S5, which C5 rewords |
| Engine update channel | `src/ytmd/resilience/engine_state.py` | `%LOCALAPPDATA%\ytmd\engine_state.json` on Windows; XDG state dir elsewhere | same, plus the non-Windows location |
| `clients.yaml` switches | `src/ytmd/resilience/clients.yaml`, `git grep min_version src` | `user_agents.enabled: false`; `engine.min_version: "2026.8.19"`, loaded by `config.py` and used nowhere else | same; "informational" now names its evidence |
| `instructionFiles` | the user settings on this machine | `claude-md-and-agents-md` | reworded: `CLAUDE.md` imports `AGENTS.md` since Phase A, so the setting no longer matters for this repo |

## Deviations from the plan

1. **The guide check isn't on the status page yet.** The draft's Gates line names
   `scripts/check_guides.py`, which doesn't exist until C6. A status page must not describe a check
   that isn't there, so **C6 adds it to the Gates section** in the commit that adds the script. That
   puts `docs/status.md` in C6's file list (the same reasoning as Phase A's deferred guard bullet).
2. **The guard-test command is the glob form.** The page uses `node --test ".claude/hooks/*.test.mjs"`,
   as `records/B_phase.md` (deviation 2) asked. `06` and `08` still show the bare-directory form;
   C5 and C6 land the glob form in `AGENTS.md` §10.
3. **The status page is refreshed after the tag, not in the release PR.** In `v0.2.1`'s practice the
   release PR edited "Current release". The runbook instead makes the refresh its last step (10), on
   a docs-only branch: the tag and the GitHub release exist only after the owner's steps, and every
   fact on the page names where it was read. The release PR still edits one page fewer than before
   (D14).
4. **A pre-release's version files are left open.** `v0.3.0-alpha.1` shows the question (its files say
   `0.2.1`). The runbook marks it open and points to the status page; it doesn't pick a spelling,
   since that changes runtime version files (D14).
5. **Left in place, outside C1's two units:**
   - `AGENTS.md` §10 "(the private repo bills each job rounded up to a minute)" is the reason for the
     one-job design, labelled a description, not status (`classify.py` unit 66). C3 and C5 decide
     what happens to the CI description;
   - `docs/contributing.md`'s CI section says "On this plan (private repository, GitHub Free) branch
     protection isn't available." It is a docs page explaining the filter, and true today. C3's
     `docs(contributing)` pass may point it at the status page.

## Gate

All checks read the git blobs or the index (LF). Scripts: `citations.py` from `records/02_scripts.md`,
extracted word for word, plus a blob-size helper in the session scratchpad (not committed).

### Citations (`citations.py`; before = `main` `bdc327f`, after = C1.3 `efded68`)

| | Before | After |
|---|---|---|
| `AGENTS.md §N` citations (all resolve) | 76 in 20 files | 79 in 22 files |
| Unresolved `§N` citations | 0 | **0** |
| Cross-file anchors checked / unresolved | 62 / 19 | 70 / 19 |
| Same-file anchors checked / unresolved | 78 / 3 | 79 / 3 |

- **No new unresolved anchor.** The 19 + 3 are the same entries before and after (`diff` of the two
  lists is empty): the known false positives named in `records/A_phase.md`.
- The +3 `§N` citations: `docs/status.md` cites §10; `docs/releasing.md` cites §10 and §12.
- The +8 cross-file anchors all resolve: `AGENTS.md` → `docs/status.md#release` and `#hosts`;
  `docs/status.md` → the §10 anchor of `AGENTS.md`; `docs/releasing.md` → the §12 and §10 anchors,
  the status page's Release section (twice) and the contributing page's "Building the standalone
  .exe" section.
- The +1 same-file anchor is `docs/status.md`'s `#release`.
- Every other relative link in the two new pages points at a tracked file.

### The §10 gate and the guard tests (after C1.3)

```
ruff check .                         All checks passed!
mypy src                             Success: no issues found in 25 source files
pytest -q                            172 passed in 0.97s
node --test ".claude/hooks/*.test.mjs"   tests 205, pass 205, fail 0
```

`ci_plan.py --base origin/main --head HEAD` classifies all four paths `none`, and no test reads them
(`TEST_INPUTS` is empty). **CI:** none expected for C1 alone.

### Sizes and bullet counts (blobs)

| File | Rev | Lines | Chars | Bullets |
|---|---|---|---|---|
| `AGENTS.md` | `main` | 290 | 16,384 | 56 |
| `AGENTS.md` | C1.3 | 291 | 16,413 | 56 |
| `CLAUDE.md` | `main` / C1.3 | 126 | 7,401 | 23 |
| `docs/status.md` | C1.3 | 67 | 4,083 | 15 |
| `docs/releasing.md` | C1.3 | 44 | 2,220 | 2 |
| `docs/index.md` | `main` → C1.3 | 59 → 63 | 3,414 → 3,888 | 7 → 9 |
| **Launch set** | `main` | | **23,785** | |
| **Launch set** | C1.3 | | **23,814** | |

- `AGENTS.md` grew by 29 characters: each pointer is longer than the fact it replaced. C1 moves
  status; it was never going to shrink the launch set.
- **Against D1** (≤ 12,500 characters, about 5,200 tokens): C2–C5 must now cut 11,314 characters.
  Phase A's record put the cut at 11,141; Phase B's guard bullet in `CLAUDE.md` added 144, and C1
  adds 29.
- Bullet counts are unchanged in both guides.

### Changed paths

`git diff --name-status bdc327f...HEAD` after C1.3; C1.4 adds this file and the index:

```
M	AGENTS.md
M	docs/index.md
A	docs/releasing.md
A	docs/status.md
```

## Not verified here

- **Token counts.** `/context all` is Phase D's, on `main` after the umbrella merges.
- **The runbook in use.** No release was cut; its first use will show whether the steps are
  complete.
- **GitHub's rendering of the numbered steps** that continue across headings (6–10) and of the code
  block inside step 7. CommonMark keeps a list's start number, so it should render as written.

## Next

C2 on `docs/agent-guides-restructure-c2-claude-skeleton`, from the umbrella. The umbrella stays local
until its hand-over after C6 and Phase D's checks (grant step 7).
