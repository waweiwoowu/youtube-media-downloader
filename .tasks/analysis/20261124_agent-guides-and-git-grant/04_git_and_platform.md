# 04 — The git habit, the platform, and the rule against the practice

Commands and raw outputs: `records/01_measurements.md` §5–6. Measured on 2026-11-24, with local refs
checked against `git ls-remote origin` (no fetch).

## 1. The git habit

| Measure | Value |
|---|---|
| Commits reachable from `main` | 62: 50 non-merge, 12 merge. No ref holds a commit that `main` lacks |
| Merge shape of `main` (first parent, 22 commits) | 12 PR merge commits (#1–#12, 2026-06-12 → 2026-11-17), plus 10 direct commits from before the PR workflow (2025-05-26 → 2026-02-24) |
| Since PR #1 | **0 direct commits, 0 squash merges, 0 rebase merges** |
| Commits per PR | 1 (#2, #3, #5, #7, #8, #9, #10, #12) · 2 (#4) · 6 (#11) · 12 (#1, #6) |
| Umbrellas | **None.** The only merge commits in the history are PR merges. Phased plans (#1, #6) landed as one branch with linear commits, one or more per phase |
| Branch names of the 12 PRs | `feat/` ×4, `fix/` ×3, `refactor/` ×1, `docs/` ×1, `chore/` ×1, `hotfix/` ×1, `release/` ×1. All `<type>/<kebab-name>`; the release and hotfix branches carry the version |
| Agent trailer, non-merge commits since 2026-06-03 | **26 of 40.** The `Co-Authored-By` trailer names Claude Opus 4.8 ×12, Opus 5 ×3, Opus 5.5 ×11. The 14 without one include all six commits of the auto-update-engine work (2026-08-28/30) and the four of the `v0.2.1` release work. Git can't tell who wrote those 14; no rule asks for the trailer |
| Conventional Commits since 2026-06-03 | **40 of 40** |
| Author identities over the history | 3 |
| Stale local branches | `chore/ci-selective-checks` (#12) and `fix/audio-source-selection` (#11): merged, their upstreams deleted ("gone") |
| Stale remote branch | `origin/feat/auto-update-engine` (#6, merged 2026-09-16), with a local copy |
| Unmerged branches | none (`git branch --no-merged origin/main` and its `-r` form are empty) |
| Remotes | one, `origin` (HTTPS). No duplicates |
| Tags | `v0.1.0` (lightweight → `c59f849`); `v0.2.0` (lightweight → `962bd48`, PR #1); `v0.2.1` (annotated → `c38afba`, PR #5); `v0.3.0-alpha.1` (lightweight → `22b6fce`, PR #6) |
| GitHub releases | `v0.2.1` (Latest, 2026-06-13), `v0.2.0`, `v0.1.0`. **None for `v0.3.0-alpha.1`** |
| Local pre-commit hook | not installed (`.git/hooks` holds only the samples) |
| `core.autocrlf` | `true` (system gitconfig); no `.gitattributes` |

## 2. The platform

From `gh repo view` and `gh api repos/{owner}/{repo}`, read on 2026-11-24. Nothing was changed.

| Setting | Value | Note |
|---|---|---|
| Visibility | private | |
| Branch protection, rulesets, branch rules | **unavailable**: HTTP 403 "Upgrade to GitHub Pro or make this repository public to enable this feature." | `main` reports `protected: false` |
| Merge methods allowed | merge commit **yes**, squash **yes**, rebase **yes** | The viewer's default is merge. Practice uses merge commits only |
| Merge commit title / message | `MERGE_MESSAGE` / `PR_TITLE` | Gives "Merge pull request #N from owner/branch" plus the PR title |
| Delete head branches on merge | **off** | Explains `origin/feat/auto-update-engine` |
| Auto-merge | off | |
| Actions | enabled; all actions allowed; SHA pinning not required | |
| Workflows | `CI`; `Dependabot Updates` (weekly, GitHub Actions only) | |
| Viewer permission | admin | Every platform change in this plan is the owner's |

## 3. CI triggers and required checks

| Event | Starts a run? | What runs |
|---|---|---|
| `pull_request` | Only if a changed path passes the workflow's `paths` filter | The planner picks ruff (changed files or all), mypy and pytest. Python 3.10 + 3.14 |
| Push to `main` | Same filter | The planner again. It skips everything if the PR's `verified-tree-<hash>` artifact matches the tree |
| Push of a `v*` tag | Always (path filters don't apply to tags) | Everything, Python 3.10–3.14 |
| `workflow_dispatch` | Always | Everything, Python 3.10–3.14 |
| Push of a topic branch with no PR | **No** | — |
| Docs-only change (`docs/**`, `.tasks/**`, `*.md` except `README.md`, `*.bat`, `*.ico`, `.claude/**`, `.pre-commit-config.yaml`, `.github/dependabot.yml`) | **No**, neither on a PR nor on `main` | — |

**Required checks:** none, and none is possible on this plan. Run history: PRs #1–#12 each had a
`pull_request` run and a push run on `main`, all green except the first run of PR #1. No run is
recorded for the `v0.3.0-alpha.1` tag.

What this means for the plan:
- Phases A and C1–C5 are docs only, so **no CI runs**. Their only gate is local: the scripts in
  `records/02_scripts.md` until C6, then `scripts/check_guides.py`.
- Phase B's `.claude/**` and `CHANGELOG.md` changes start no run either. The planner classifies
  `.claude/*` as `none`, and the workflow negates `.claude/**`. The guard's tests run only in the
  local gate.
- C6's `scripts/check_guides.py` matches `*.py`, so the planner classifies it `lint`. Each change to
  it starts one run, which runs ruff on that file (about one billed minute).

## 4. The written git rule against the practice

| Written rule (where) | Practice (evidence) | Verdict |
|---|---|---|
| "Don't commit or push unless asked" (`CLAUDE.md` L120, `AGENTS.md` §12, `docs/contributing.md` L121) | Sessions commit and push when asked: 26 commits carry the agent trailer; all 12 PR branches were pushed | Holds, but every prompt needs a permission line. That cost is why the grant exists |
| "If on `main`, propose a branch instead of committing directly" | 0 direct commits to `main` since PR #1 | Holds |
| Types `feat fix refactor docs chore` | Also `hotfix/` and `release/` | Partly holds |
| A concrete branch name; Conventional Commits; no emojis | 12 of 12 names `<type>/<name>`; 40 of 40 messages | Holds |
| (unwritten) merge commits only | 12 of 12 merge commits; squash and rebase still enabled | Holds, not enforced |
| (unwritten) the agent's `Co-Authored-By` trailer | 26 of 40 | **Doesn't hold** |
| "Merge a PR only after its CI run passes, one at a time" (§10) | Each PR had a green run before it merged; merges came one after another | Holds |
| (unwritten) delete merged branches | 11 of 12 PR branches are gone from `origin`; three stale local branches remain | Partly holds |
| "`.pre-commit-config.yaml` runs them on commit" (§10) | The hook isn't installed | **Doesn't hold** on this machine |
| (unwritten) start from the remote | The git status the harness shows at session start is a snapshot. Local branches still show upstreams that are gone | No rule today |

### Memory or preferences that contradict the written rule or the practice

- **The harness.** Claude Code's built-in instructions say "Commit or push only when the user asks.
  If on the default branch, branch first." That matches today's written rule and **contradicts the
  grant**. A project instruction overrides a default, but only if it says so plainly. The grant must
  say that it is the owner's standing ask (`06` §6).
- **Saved memory.** No memory states a git rule. The only memory is the stale project note under
  the old repo path (`05` §5). It doesn't contradict the rule; it is out of date.
- **User settings.** `~/.claude/settings.json` has no git rule; its 18 allow rules are for other
  projects (pnpm, docker, …). Nothing contradicts.

## 5. What the grant must therefore say

1. That it **is** the owner's standing ask, so the harness default yields to it.
2. The branch types as practised: add `ci` and `release`, and fold `hotfix` into `fix` (D5).
3. **The trailer is a rule.** 14 of 40 commits lack it.
4. **Merge commits only; phases merge with `--no-ff`.** The practice already works this way. The
   platform can enforce it if the owner turns off squash and rebase merges (D13).
5. **Start from the remote.** The harness snapshot and the local branches lag behind the remote.
6. **A session deletes only its own merged branches, locally,** after `git branch --merged
   origin/main` lists them. Deleting a remote branch is the owner's; delete-on-merge makes it
   automatic (D13).
7. **Tags and releases are the owner's.** The alpha tag already shows how a tag drifts from the
   version files when nobody owns that step.
