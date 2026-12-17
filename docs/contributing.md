# Contributing & Building

How to set up a dev environment, run the gates, build the standalone executable, and the conventions to
follow. The authoritative engineering rules are in [`AGENTS.md`](../AGENTS.md); this is the practical
how-to.

- [Dev setup](#dev-setup)
- [Tests](#tests)
- [Lint & types](#lint--types)
- [Guide check](#guide-check)
- [Pre-commit](#pre-commit)
- [Continuous integration](#continuous-integration)
- [Project layout](#project-layout)
- [Conventions](#conventions)
- [Agent git guard](#agent-git-guard)
- [Building the standalone .exe](#building-the-standalone-exe)

## Dev setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; source .venv/bin/activate elsewhere
pip install -e ".[dev]"          # app + pytest, pytest-mock, ruff, mypy
```

Run the dev tools via the **venv interpreter** so they see the editable install and the deps, e.g.
`.venv\Scripts\python.exe -m pytest`. See [Installation](installation.md) for ffmpeg.

## Tests

```bash
pytest                  # the default suite (fast, offline)
pytest -m network       # opt-in tests that hit the real network/YouTube
pytest -q -k policy     # a subset
```

- The suite is **offline by default**; tests that would hit YouTube are marked `network` and
  deselected (they're flaky and CI IPs get blocked). The one today,
  [`tests/network/test_smoke.py`](../tests/network/test_smoke.py), downloads a 19-second video as
  MP3 and checks its tags and cover; it needs ffmpeg, and is the release check that the whole path
  still works.
- The pure modules (`core/`, `resilience/strategies`/`policy`, `errors`) are unit-tested directly. The
  downloader is exercised with a `bare` fixture (constructed via `__new__` to skip network) and fake
  `yt_dlp.YoutubeDL` stand-ins — see [`tests/conftest.py`](../tests/conftest.py).
- Keep new logic testable without the network. The resilience policy in particular should stay
  regression-tested ([`tests/unit/test_policy.py`](../tests/unit/test_policy.py)).
- Tests never touch your real [engine update state](configuration.md#engine-update-state): an autouse
  fixture in [`tests/conftest.py`](../tests/conftest.py) points it at a temp directory. Keep it that way.

## Lint & types

```bash
ruff check .            # lint (and `ruff check . --fix` to autofix)
mypy src                # type-check
```

Both must pass. Config is in [`pyproject.toml`](../pyproject.toml): ruff selects `E/F/W` (with `E501`
off for the long header/UA strings); mypy runs against the host interpreter with
`ignore_missing_imports` (yt-dlp ships no stubs).

## Guide check

```bash
python scripts/check_guides.py            # after any Markdown change
python scripts/check_guides.py --verbose  # also list each note
```

It reads the tracked files and fails (exit 1) when:
- an `AGENTS.md` or `CLAUDE.md` `§N` citation names a section that doesn't exist;
- a relative link, or a code span naming a Markdown file and heading, points at no tracked file or
  no heading (GitHub's anchor rules);
- an area guide in `.claude/rules/` reaches 30,000 characters.

Dated design folders and released changelog sections are history: their problems are listed as
notes, not failed. The last line reports the launch set (`CLAUDE.md` + `AGENTS.md`, loaded in every
agent session) against its 12,500-character budget, without failing. It doesn't run in CI, because
docs-only changes start no run; run it yourself, or let pre-commit run it. Its own unit tests,
`tests/unit/test_check_guides.py`, are part of pytest; they build small checkouts of their own and
never read the repo's Markdown.

## Pre-commit

From the repo root, with the venv active (`pre-commit` isn't in the `dev` extras):

```bash
pip install pre-commit          # once, into the venv
pre-commit install              # ruff + mypy on every commit, the guide check on Markdown ones
pre-commit run --all-files      # one-off across the repo
```

`pre-commit install` writes `.git/hooks/pre-commit`, which is local to your clone and never
committed. Config: [`.pre-commit-config.yaml`](../.pre-commit-config.yaml). mypy runs from the
local venv (`language: system`) so it sees the editable install: commit from a shell where the
venv's `mypy` and `python` come first on `PATH`. The guide check runs as `python
scripts/check_guides.py` from your `PATH`; it needs only the standard library.

## Continuous integration

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs on PRs, on pushes to `main`, on `v*`
tags, and on demand. The repository is private, so every Actions minute is billed against the monthly
quota, and **each job is rounded up to a whole minute**. That is why CI is a single `check` job. Its
first step, [`.github/scripts/ci_plan.py`](../.github/scripts/ci_plan.py), decides from the changed
files what the rest of the job runs. Keep it green. Network tests never run in CI.

**What runs when**

| Change | What runs |
| --- | --- |
| `src/**` (code or package data such as `clients.yaml`) | ruff on the changed files, mypy, pytest |
| `tests/**`, and the files a test reads (`TEST_INPUTS`: `scripts/check_guides.py`) | ruff on the changed files, pytest |
| Other Python files (`scripts/*.py`, …) | ruff on the changed files |
| `.gitignore`, `.gitattributes`, `.editorconfig`, a ruff config | ruff over every file |
| `pyproject.toml`, `requirements.lock`, `README.md`, `LICENSE`, the CI workflow or its scripts, any file the planner doesn't recognise | everything |
| Docs only (`docs/`, `.tasks/`, `*.md` except `README.md`), `.bat`, `.ico`, `.claude/`, `.pre-commit-config.yaml`, `.github/dependabot.yml` | no run at all |

- **Python versions.** PRs and `main` test the oldest and newest supported Python (3.11 and 3.15,
  `PYTHONS_CHECK` in `ci.yml`) in the same job; ruff and mypy run on the newest. Manual runs and `v*`
  tags test the whole range, 3.11–3.15 (`PYTHONS_FULL`).
- **Force a full run:** *Actions → CI → Run workflow* (or `gh workflow run ci.yml --ref <branch>`).
  It runs every check on the full Python range, whatever changed.
- **Preview the plan locally** (a dry run, no API calls):
  `python .github/scripts/ci_plan.py --base origin/main --head HEAD`, or classify paths with
  `--files src/ytmd/cli.py docs/usage.md`. Each run also writes its plan to the job summary.
- **The planner fails open.** If it can't diff, meets a file no rule covers, or crashes, the job runs
  everything. A new kind of file costs a minute until it gets a rule; it is never skipped silently.
- **A new test that reads a file outside `src/` and `tests/`** (a fixture at the root, a doc it
  parses, a script) must be registered in `TEST_INPUTS` in `ci_plan.py`. Otherwise a change to that
  file alone won't run pytest. If it's a doc, also re-include it in `ci.yml`'s `paths` lists, which
  skip docs-only changes before the planner ever runs.
- **Wait for the PR's CI run to pass before merging, and merge PRs one at a time.** A passing PR run
  uploads a small `verified-tree-<hash>` artifact for the exact file tree it tested (GitHub's test
  merge of the PR into `main`). If `main` hasn't moved when you merge, the merge commit has the same
  tree, and the push run on `main` finds the artifact and skips its checks. If you merge before the
  PR run finishes, or another PR lands in between, the push run repeats the checks. That is what
  catches two changes that were never tested together.
- **Batch CI changes.** Any change to the workflow or the planner runs everything, so put related CI
  changes in one PR.
- **The docs-only filter assumes no check is required.** On this plan (private repository, GitHub
  Free) branch protection isn't available. If checks ever become required, remove the `paths` lists
  from `ci.yml`, as the comment there explains.
- A superseded PR run is cancelled when you push again; runs on `main` and tags are never cancelled.
  [Dependabot](../.github/dependabot.yml) bumps the GitHub Actions weekly, in one grouped PR.

## Project layout

See [Architecture → Package layout](architecture.md#package-layout) for the full tree. In short:
front-ends (`gui/`, `cli.py`) → `controller.py` → `downloader.py` → `core/` (pure) + `resilience/`
(403 policy) + `postprocess/` (ffmpeg) + `errors.py`.

## Conventions

Each rule is written once, in [`AGENTS.md`](../AGENTS.md). Where to find the ones you'll meet most:

- **Branches, commits and pushes**, and the commit message format
  ([Conventional Commits](https://www.conventionalcommits.org/)): the standing git grant in
  [`AGENTS.md` §12](../AGENTS.md#12--working-agreements). It says what an agent session may do on a
  branch of its own, and what stays with the owner (`main`, tags, releases, merges).
- **The public API** ([Library API](library.md)):
  [§4](../AGENTS.md#4--core-library-conventions-downloaderpy).
- **403 fixes**: [§5](../AGENTS.md#5--the-403--forbidden-problem-read-before-touching-downloads);
  the knobs live in [`clients.yaml`](../src/ytmd/resilience/clients.yaml)
  ([Configuration](configuration.md)), the playbook in [Troubleshooting](troubleshooting.md).
- **What not to reintroduce**: a hard-coded 403 ladder
  ([§5](../AGENTS.md#5--the-403--forbidden-problem-read-before-touching-downloads)); per-format
  download methods or `logging.basicConfig` in the library
  ([§4](../AGENTS.md#4--core-library-conventions-downloaderpy)); a committed `ffmpeg.exe`
  ([§7](../AGENTS.md#7--ffmpeg)); a hand-edited `requirements.txt`
  ([§8](../AGENTS.md#8--dependencies--packaging)).
- **Docs that match the behavior**: [§1](../AGENTS.md#1--repository-overview).
- **The changelog** ([`CHANGELOG.md`](../CHANGELOG.md),
  [Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org)):
  [§11](../AGENTS.md#11--task-tracking--changelog).
- **What never to commit** (generated or ignored artifacts, `ffmpeg.exe`, secrets): the never-list
  in [§12](../AGENTS.md#12--working-agreements).

## Agent git guard

Agent sessions work under a standing git grant
([`AGENTS.md` §12](../AGENTS.md#12--working-agreements)). Two parts of the committed
[`.claude/settings.json`](../.claude/settings.json) stop the actions the grant keeps for the owner:

- **Deny rules** (`permissions.deny`, in both the Bash and PowerShell forms) for pushing `main`,
  force-pushes, tags, remote branch deletes, `--no-verify`, `gh pr merge`, `gh release`,
  `gh repo edit|delete`, and reading `.env` files. They apply in any clone with no trust step, but
  only to the spelling they name: `git -C . push origin main` gets past them.
- **The guard**, [`.claude/hooks/git-guard.mjs`](../.claude/hooks/git-guard.mjs), a `PreToolUse`
  hook on the Bash and PowerShell tools. It reads the command text: chains, nested shells, quoted
  programs, Git Bash `/c/...` paths, and an earlier `cd` or `git switch` in the same command. It
  blocks, with a message back to the session:
  - committing, merging, cherry-picking or rebasing on `main`; pushing to `main`; `git pull` on
    `main` without `--ff-only`;
  - creating, moving, deleting or pushing tags; force-pushes; `--no-verify`; deleting remote
    branches;
  - `gh pr merge`; every `gh release` verb but `list` and `view`; `gh repo edit|delete|rename|archive`;
    `gh secret|variable set|delete`; `gh workflow enable|disable`; `gh api` with a method other than
    `GET`, or with fields and no explicit `-X GET`.

**Neither is a security boundary.** The guard reads text and never runs a shell. It can't see git
aliases, scripts that run git, or the rewriting of a topic branch that's already pushed; the grant
covers those in words, and the reviewer has the last word. It errs toward blocking, so a command
whose branch it can't tell (`cd "$VAR"`, a missing directory) is blocked, and so is
`gh api graphql -f ...`. If it blocks something it shouldn't, say so; don't rephrase the command
around it.

Run its tests after changing it (Node 22+; `node --test` doesn't take a bare directory):

```bash
node --test ".claude/hooks/*.test.mjs"
```

The hook runs `node` with `onFailure: "block"`, so **if `node` is missing, every shell command in
a session is blocked.** That is on purpose: a guard that fails open in silence is worse. To get going
again, install Node 22+, or delete the `hooks` block from `.claude/settings.json` in an editor (the
shell is blocked) and tell the owner. In a session, `/hooks` lists the guard and `/permissions` lists
the deny rules.

Personal allow rules (one-off commands, paths on your machine) go in an untracked
`.claude/settings.local.json`, never in the committed file. Let Claude Code create it (it adds the
file to your global git excludes), or exclude it yourself. Don't add it to `.gitignore`, which would
trigger a full CI lint run.

## Building the standalone .exe

Produces a single Windows executable that bundles ffmpeg and `clients.yaml` and needs no Python on the
target machine.

```bash
python scripts/fetch_ffmpeg.py     # ensure ffmpeg.exe is at the repo root
python scripts/build_exe.py        # -> dist/YouTubeMediaDownloader.exe
```

- [`scripts/build_exe.py`](../scripts/build_exe.py) wraps PyInstaller (`--onefile --windowed`),
  collects all `ytmd` submodules, and bundles `ffmpeg.exe`, the icon, and
  `resilience/clients.yaml` as package data. It installs the `build` extra (PyInstaller) if missing.
- [`build.bat`](../build.bat) is a thin shim over it (activates the venv, runs the script).
- The PyInstaller entry script is [`scripts/launch_gui.py`](../scripts/launch_gui.py) (trivial — it
  just imports `ytmd.gui.main`).
- The `.exe` **can't update its download engine** (`yt-dlp` is baked in, and there's no pip or
  launcher); the GUI shows a "run from source" notice instead. Rebuild to pick up a newer engine.

> After building, smoke-test the `.exe`: launch it, fetch a URL, and do one download to confirm ffmpeg
> and `clients.yaml` resolve inside the bundle.
