# Status

Last checked **2026-11-27**, after `v0.3.0-alpha.2` was published. Each fact names where it was read; re-read it before relying on it.
This page holds status only: the rules are in [`AGENTS.md`](../AGENTS.md), and the status of each
design folder is in the [design index](../.tasks/analysis/README.md).

## Release

- **Latest stable:** `v0.2.1`, an annotated tag on `c38afba` (the merge of PR #5, 2026-06-13). Its
  GitHub release is still marked Latest. Read from `git for-each-ref refs/tags` and
  `gh api repos/{owner}/{repo}/releases/latest`.
- **Latest pre-release:** `v0.3.0-alpha.2`, an annotated tag on `d910792` (the merge of PR #22,
  2026-11-27). Its GitHub release, published 2026-11-27, is marked pre-release and has no assets.
  The version files at the tag say `0.3.0a2` (Python's form; [Releasing](releasing.md)), and its
  notes are `## [0.3.0-alpha.2]` in [`CHANGELOG.md`](../CHANGELOG.md), which covers PRs #6–#21.
  The tag's CI run passed pytest on 3.10–3.14 (210 passed, 1 skipped for want of ffmpeg). Read
  from `gh api repos/{owner}/{repo}/releases`, `git show v0.3.0-alpha.2:pyproject.toml` and
  `gh run view` of the tag's run.
- **Older pre-release tag:** `v0.3.0-alpha.1`, a lightweight tag on `22b6fce` (the merge of PR #6,
  2026-09-16), kept as it is. It has no GitHub release, and its version files say `0.2.1`; its
  changes are listed under `[0.3.0-alpha.2]`. Read from `git show v0.3.0-alpha.1:pyproject.toml`.
- **Open cycle:** `## [Unreleased]` is empty. `main` is at `d910792`, the `v0.3.0-alpha.2` tag, and
  its version files say `0.3.0a2`. Read from
  `git log --merges --first-parent v0.3.0-alpha.2..origin/main` (no merges yet).

## Hosts

- **CI:** GitHub Actions, one `check` job on `ubuntu-latest`. Python 3.11 and 3.15 on PRs and on
  pushes to `main`; 3.11–3.15 on `v*` tags and manual runs. Docs-only and `.claude/` changes start
  no run. Read from [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) (`PYTHONS_CHECK`,
  `PYTHONS_FULL`, the `paths` filters).
- **GitHub:** a private repository on the Free plan. Branch protection and rulesets answer HTTP 403
  ("Upgrade to GitHub Pro or make this repository public"), so no check can be required. Only merge
  commits are allowed (squash and rebase merges are off), and head branches are deleted on merge.
  Read from `gh api repos/{owner}/{repo}`, its `branches/main/protection` and `rulesets`, and
  `gh api user` (`plan.name`).
- **Standalone `.exe`:** built locally with `scripts/build_exe.py`. CI doesn't build it, and no
  GitHub release carries one: every release's `assets` list is empty. It can't update its own
  engine (`engine.can_self_update()`). Read from `gh api repos/{owner}/{repo}/releases`.
- **Development machine:** Windows 11; a Python 3.14.2 venv; Claude Code 2.1.332 (the CLI); Node 24.22.2;
  gh 2.103.3; git 2.51.2 with `core.autocrlf=true`. The pre-commit hook is installed (pre-commit 4.7.0, in the
  venv; 2026-11-27): `.git/hooks/pre-commit` runs ruff, mypy and, on Markdown changes, the guide
  check. Read from each tool's `--version`, `git config core.autocrlf` and `ls .git/hooks`.

## Gates

- **ruff, mypy and pytest (offline)** must pass ([`AGENTS.md` §10](../AGENTS.md#10--tooling--ci)).
  CI runs the ones its planner picks from the changed files.
- **The guard tests**, `node --test ".claude/hooks/*.test.mjs"`, run locally only: `.claude/`
  changes start no CI run.
- **The guide check**, `python scripts/check_guides.py`, runs locally only, after a Markdown change.
  Its unit tests are part of pytest, and a change to the script runs them in CI (`TEST_INPUTS` in
  `.github/scripts/ci_plan.py`).
- **Docs-only changes are gated only on the development machine.** CI doesn't start; the
  pre-commit hook runs the guide check there, on commits that touch Markdown.

## Switches

- **Engine update channel:** per user, outside the repo: `%LOCALAPPDATA%\ytmd\engine_state.json`
  on Windows, the XDG state directory elsewhere. It is not a `clients.yaml` setting. Read from
  `src/ytmd/resilience/engine_state.py`.
- **`clients.yaml`:** `user_agents.enabled: false`; `engine.min_version: "2026.8.19"`, which is
  informational: the code loads it and nothing acts on it. Read from
  `src/ytmd/resilience/clients.yaml` and `src/ytmd/resilience/config.py`.
- **Claude Code:** `CLAUDE.md` imports `AGENTS.md`, so both load in every session. The development
  machine's user settings also set `instructionFiles: claude-md-and-agents-md`, which the import
  makes irrelevant for this repo.

## Next

- **The agent-guides plan:**
  [`08_implementation_plan.md`](../.tasks/analysis/20261124_agent-guides-and-git-grant/08_implementation_plan.md)
  is built and measured, and the guard's live tries passed (2026-11-27). What is left is optional:
  the four dry reads, by a session that has read only the guides ([the Phase D record](../.tasks/analysis/20261124_agent-guides-and-git-grant/records/D_verification.md#step-7-what-wasnt-verified-and-what-was-seen-in-the-first-session)).
- **The 0.3.0 cycle:** the planned features go under `[Unreleased]`. Then comes another
  pre-release (`alpha` while features are still coming, `beta` once they aren't) or `v0.3.0`
  itself, which lists only what came after `0.3.0-alpha.2`. The steps: [Releasing](releasing.md).
- **Optional, the owner's:** build the `.exe` and attach it to the `v0.3.0-alpha.2` release
  ([Releasing](releasing.md), step 9). No release has carried one so far.
