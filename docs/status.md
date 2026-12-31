# Status

Last checked **2026-12-22**, after `v0.3.0` was released and the repository made public. Each fact names where it was read; re-read it before relying on it.
Its own pull requests and [Next](#next) were read on **2026-12-31**.
This page holds status only: the rules are in [`AGENTS.md`](../AGENTS.md), and the status of each
design folder is in the [design index](../.tasks/analysis/README.md).

**The project is complete.** `v0.3.0` is its final release: no new features follow it. The app keeps
working by updating its download engine (yt-dlp), which needs no new release. The plan for the end,
release, publishing and archive, is
[`20261210_v0.3.0-final-release`](../.tasks/analysis/20261210_v0.3.0-final-release/00_overview.md)
(Phase F).

## Release

- **The final release, `v0.3.0`:** an annotated tag on `35c82cb` (the merge of PR #32, 2026-12-22).
  Its GitHub release, on the public repository, was published on 2026-12-22 and is marked Latest; it
  was re-created the same day, with the same notes, when the repository was (see Hosts). It
  carries no uploaded asset, only GitHub's two source archives. Its notes are
  `## [0.3.0] - 2026-12-22` in [`CHANGELOG.md`](../CHANGELOG.md): what PRs #25–#30 merged (the
  Python 3.11 floor, tags and cover art, the compatible MP4, typed errors, the Windows install and
  start, and two smaller fixes), plus everything in `0.3.0-alpha.2`. Read from
  `git for-each-ref refs/tags` and
  <https://github.com/waweiwoowu/youtube-media-downloader/releases/tag/v0.3.0>.
- **Earlier tags:**
  - `v0.2.1`, annotated, on `c98ce53` (PR #5, 2026-06-13);
  - `v0.3.0-alpha.2`, annotated, on `e39f43b` (PR #22, 2026-11-27);
  - `v0.1.0` and `v0.2.0`;
  - the lightweight `v0.3.0-alpha.1`.

  Their GitHub releases stayed in the private archive (see Hosts): a mirror push copies tags but not
  releases, and [`03_going_public.md` §2](../.tasks/analysis/20261210_v0.3.0-final-release/03_going_public.md#2-three-ways-to-publish)
  makes only `v0.3.0`'s on the public repository. No release has ever carried an uploaded asset.
- **Commit ids and PR numbers from before 2026-12-22** are the private archive's: publishing rewrote
  every commit. [`commit-map.txt`](../.tasks/analysis/commit-map.txt) maps each old id to its id
  here, for all 193 commits. The four commits after `35c82cb` were rewritten once more when the
  public repository was re-created:
  [`commit-map-identity-fix.txt`](../.tasks/analysis/commit-map-identity-fix.txt) maps them. PR
  numbers on this page are the archive's. The public repository counts its own from 1 (2026-12-22). Read from `git rev-list --all`
  against the maps, and `gh pr list --state all`.

## Hosts

- **CI:** GitHub Actions, one `check` job on `ubuntu-latest`. Python 3.11 and 3.15 on PRs and on
  pushes to `main`; 3.11–3.15 on `v*` tags and manual runs. Docs-only and `.claude/` changes start
  no run. Read from [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) (`PYTHONS_CHECK`,
  `PYTHONS_FULL`, the `paths` filters).
  No `CI` run yet on the public repository: the pushes that published it started none. Only
  Dependabot and the dependency graph have run. Read from `gh run list` (2026-12-22).
- **GitHub:** `waweiwoowu/youtube-media-downloader`, a **public** repository created on 2026-12-22
  from a filtered copy of the history, following
  [`03_going_public.md` §2](../.tasks/analysis/20261210_v0.3.0-final-release/03_going_public.md#2-three-ways-to-publish).
  **It was re-created the same day, 2026-12-22,** the same way: the three commits of its first PR
  carried a personal e-mail address, and GitHub keeps a merged PR's commits reachable, so the owner
  deleted the repository and pushed a copy re-filtered with the same mailmap. Only the four commits
  after `35c82cb` changed (the
  [As built note](../.tasks/analysis/20261210_v0.3.0-final-release/04_implementation_plan.md#phase-f--release-publish-archive-pr-6-and-the-owner)
  in Phase F). Now:
  - no commit holds the old `ffmpeg.exe`;
  - every author and committer is one GitHub no-reply address, or GitHub's own on its merge
    commits;
  - the only refs are `main`, all six tags and those of its own pull requests;
  - the owner's GitHub account blocks command-line pushes that expose a private e-mail address.

  Its settings follow [`03` §5](../.tasks/analysis/20261210_v0.3.0-final-release/03_going_public.md#5-github-settings-after-publishing),
  re-applied on 2026-12-22:
  - the description and the six topics are set;
  - issues, wiki, projects and discussions are off;
  - secret scanning, push protection and Dependabot alerts are on, and Dependabot security updates
    are off;
  - the Actions token is read-only by default and can't approve pull requests.

  It has no ruleset or branch protection, so **no check is required**, and the `paths` filters in
  `ci.yml` stay safe. **The merge settings match
  [`AGENTS.md` §12](../AGENTS.md#12--working-agreements)**, as the private repository's did: merge
  commits only (no squash, no rebase), and head branches are deleted on merge. Read from
  `git log --all`, `git ls-remote`, `gh api repos/{owner}/{repo}`, its `rulesets`,
  `vulnerability-alerts` and `actions/permissions/workflow` (2026-12-22).

  It is archived two weeks after the release (about 2027-01-05), if nothing critical comes up.
- **The private archive:** the original repository, renamed
  `waweiwoowu/youtube-media-downloader-private`. It is private and archived, and keeps the original
  commit ids, the pull requests (the last is #32), the CI runs and the earlier GitHub releases.
  Read from `gh repo view` (2026-12-22).
- **No standalone `.exe`:** `v0.3.0` removed the PyInstaller build. The app runs from source only.
- **Development machine:** Windows 11. Claude Code 2.1.332 (the CLI), Node 24.22.2, gh 2.103.3, and
  git 2.51.2 with `core.autocrlf=true`. The working copy is a fresh clone of the public repository,
  re-synced to the re-created one (`main` reset to `origin/main`), and the old clone is kept
  beside it as `youtube-media-downloader-old`. git's global `user.email` (no local one is set) is
  the GitHub no-reply address. The clone's Python 3.12.10 venv holds the app only (yt-dlp
  2026.12.12): it has no dev tools (pytest, ruff, mypy, pre-commit), and no pre-commit hook is
  installed. Read from each tool's `--version`, `pip list`, `git config core.autocrlf`,
  `git config --show-origin user.email` and `ls .git/hooks`.

## Gates

- **ruff, mypy and pytest (offline)** must pass ([`AGENTS.md` §10](../AGENTS.md#10--tooling--ci)).
  CI runs the ones its planner picks from the changed files.
- **The network test**, `pytest -m network`, runs locally only: one real MP3 download.
- **The guard tests**, `node --test ".claude/hooks/*.test.mjs"`, run locally only: `.claude/`
  changes start no CI run.
- **The guide check**, `python scripts/check_guides.py`, runs locally only, after a Markdown change.
  Its unit tests are part of pytest, and a change to the script runs them in CI (`TEST_INPUTS` in
  `.github/scripts/ci_plan.py`).
- **Docs-only changes are gated only on the development machine.** CI doesn't start. The
  pre-commit hook, once installed, runs the guide check there on commits that touch Markdown; until
  then, run it by hand.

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
`v0.3.0` is released and the repository is public, with its settings; step 6's docs-only branch is
merged, and the repository re-created without the personal address, which its first pull request
records. Left: Settings → Archive about 2027-01-05, two weeks after the release (step 7).
