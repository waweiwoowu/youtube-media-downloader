# Status

Last checked **2026-12-22**, before `v0.3.0` is tagged. Each fact names where it was read; re-read it before relying on it.
This page holds status only: the rules are in [`AGENTS.md`](../AGENTS.md), and the status of each
design folder is in the [design index](../.tasks/analysis/README.md).

**The project is complete.** `v0.3.0` is its final release: no new features follow it. The app keeps
working by updating its download engine (yt-dlp), which needs no new release. The plan for the end,
release, publishing and archive, is
[`20261210_v0.3.0-final-release`](../.tasks/analysis/20261210_v0.3.0-final-release/00_overview.md)
(Phase F).

## Release

- **Latest stable:** `v0.2.1`, an annotated tag on `c38afba` (the merge of PR #5, 2026-06-13). Its
  GitHub release is still marked Latest. Read from `git for-each-ref refs/tags` and
  `gh api repos/{owner}/{repo}/releases/latest`.
- **Latest pre-release:** `v0.3.0-alpha.2`, an annotated tag on `d910792` (the merge of PR #22,
  2026-11-27). Its GitHub release is marked pre-release and has no assets. Its notes are
  `## [0.3.0-alpha.2]` in [`CHANGELOG.md`](../CHANGELOG.md). Read from
  `gh api repos/{owner}/{repo}/releases`.
- **Older tags:** `v0.1.0`, `v0.2.0` and the lightweight `v0.3.0-alpha.1` (no GitHub release; its
  changes are listed under `[0.3.0-alpha.2]`). No release has ever carried an asset.
- **The final release, `v0.3.0`:** prepared on `release/v0.3.0` (2026-12-22), following
  [Releasing](releasing.md) steps 1–5. `## [0.3.0] - 2026-12-22` in
  [`CHANGELOG.md`](../CHANGELOG.md) holds what PRs #25–#30 merged (2026-12-16 and 2026-12-17): the
  Python 3.11 floor, tags and cover art, the compatible MP4, typed errors, the Windows install and
  start, and two smaller fixes. The version files say `0.3.0`. Not yet tagged: the owner merges,
  tags, and creates its GitHub release on the public repository after publishing. Read from
  `git log --merges --first-parent v0.3.0-alpha.2..origin/main` and `pyproject.toml`.

## Hosts

- **CI:** GitHub Actions, one `check` job on `ubuntu-latest`. Python 3.11 and 3.15 on PRs and on
  pushes to `main`; 3.11–3.15 on `v*` tags and manual runs. Docs-only and `.claude/` changes start
  no run. Read from [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) (`PYTHONS_CHECK`,
  `PYTHONS_FULL`, the `paths` filters).
- **GitHub, today:** a private repository on the Free plan. Branch protection and rulesets answer
  HTTP 403 ("Upgrade to GitHub Pro or make this repository public"), so no check can be required.
  Only merge commits are allowed (squash and rebase merges are off), and head branches are deleted
  on merge. Read from `gh api repos/{owner}/{repo}`, its `branches/main/protection` and
  `rulesets`.
- **GitHub, after `v0.3.0`:** a new **public** repository under the same name, made from a copy of
  the history without the old `ffmpeg.exe` and with every author mapped to one no-reply address.
  This repository is renamed, stays private, and is archived. Issues, wiki, projects and
  discussions are off. **No check will be required**, so the `paths` filters in `ci.yml` stay safe.
  The public repository is archived two weeks after the release, if nothing critical comes up.
  The steps: [`03_going_public.md`](../.tasks/analysis/20261210_v0.3.0-final-release/03_going_public.md).
  This section is rewritten once it's done.
- **No standalone `.exe`:** `[Unreleased]` removes the PyInstaller build. The app runs from source
  only.
- **Development machine:** Windows 11; a Python 3.12.10 venv, rebuilt by `install.bat` on
  2026-12-17 and given the dev tools again; Claude Code 2.1.332 (the CLI); Node 24.22.2; gh 2.103.3;
  git 2.51.2 with `core.autocrlf=true`. The pre-commit hook is installed (pre-commit 4.7.0, in the
  venv): `.git/hooks/pre-commit` runs ruff, mypy and, on Markdown changes, the guide check. Read
  from each tool's `--version`, `git config core.autocrlf` and `ls .git/hooks`.

## Gates

- **ruff, mypy and pytest (offline)** must pass ([`AGENTS.md` §10](../AGENTS.md#10--tooling--ci)).
  CI runs the ones its planner picks from the changed files.
- **The network test**, `pytest -m network`, runs locally only: one real MP3 download.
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
- **The log under `start.bat`:** `%LOCALAPPDATA%\ytmd\logs\ytmd.log`, the previous run's in
  `ytmd.log.1`. Read from `src/ytmd/launcher.py`.
- **`clients.yaml`:** `user_agents.enabled: false`. It has no `engine` block: the yt-dlp floor is
  the dependency in `pyproject.toml`. Read from `src/ytmd/resilience/clients.yaml` and
  `src/ytmd/resilience/config.py`.
- **Claude Code:** `CLAUDE.md` imports `AGENTS.md`, so both load in every session.

## Never built

Each was reasonable, and none belongs in a final release
([`02_changes.md` §6](../.tasks/analysis/20261210_v0.3.0-final-release/02_changes.md#6-out-of-scope)):

- playlists, batch downloads and job lists;
- an HTTP service, Docker, Telegram or an MCP server;
- other sites than YouTube;
- the PO-token provider (Phase 4 of
  [`20260828_auto-update-engine`](../.tasks/analysis/20260828_auto-update-engine/00_overview.md)):
  PO-token 403s never recurred;
- a single-instance guard and a shared logging helper;
- the four dry reads of
  [`20261124_agent-guides-and-git-grant`](../.tasks/analysis/20261124_agent-guides-and-git-grant/00_overview.md);
- a Chinese window or Chinese `docs/` (only [`README_zh.md`](../README_zh.md) is in Chinese);
- a desktop shortcut made by `install.bat`, an installer (`.msi`), code signing.

## Next

[Phase F](../.tasks/analysis/20261210_v0.3.0-final-release/04_implementation_plan.md#phase-f--release-publish-archive-pr-6-and-the-owner):
the `v0.3.0` release branch waits for its merge and tag; then publishing, the GitHub settings, a last
docs-only branch on the public repository, and the archive two weeks later.
