# 06 — The target (Phase 2), adapted to this repo

These are **drafts for the owner to accept or change** (`07`). Nothing here is in force until the
phase that lands it is merged into `main`.

## 1. Principles (as the brief states them, with this repo's reading)

| Principle | Here |
|---|---|
| One home per rule | A rule lives in `AGENTS.md` or in one area guide. `docs/` pages link to it instead of restating it. A comment at the point of use (`ci.yml`, `ci_plan.py`) may explain its own code |
| Rules, not status | Status goes to `docs/status.md`; design-folder status goes to `.tasks/analysis/README.md` |
| Read the guide of what you work on | Area guides load when a file in their area is touched (§4) |
| The same shape everywhere | Each area guide has Map, Rules, Gotchas, Tests, Read more |
| A rule is **one bold sentence, its check, one line of why** | e.g. **The library never calls `logging.basicConfig`.** Check: `grep -rn basicConfig src/ytmd` lists only `cli.py` and `gui/app.py`. Why: a library that configures the root logger overrides its host's logging |
| Write only what the code can't show | Trees, dependency lists and command blocks leave the launch set |
| Enforce what has no exceptions | Deny rules and the guard (§8). The changelog and branch rules stay as instructions |
| Keep cited numbers and anchors stable | `## §1`–`## §12` keep their numbers and titles; the anchors in `03` §3.3 keep their headings |

## 2. The root files

### 2.1 `AGENTS.md` (canonical, cross-tool): content map

| Section | Keeps (rules) | Leaves (to) |
|---|---|---|
| Preamble | What the repo is (2 lines); the authority line; "the guide of each area loads when you touch it" | — |
| §1 Repository Overview | One paragraph; pointers to `docs/index.md`, `docs/status.md`, `.tasks/analysis/README.md` | the design-folder list → the index (A) |
| §2 Getting Started | **Stub.** "Setup and commands: `docs/installation.md`, `docs/usage.md`, `docs/contributing.md#dev-setup`." The `.bat` rule (D16 wording) | the command blocks → already in `docs/` (C3) |
| §3 Project Structure | The module-boundary rules (pure `core/`, `strategies`, `policy`; only `downloader.py` calls yt-dlp over the network; nothing the launcher or `--update-engine` imports may load `yt_dlp`); a pointer to `docs/architecture.md#package-layout` | the tree → already in `docs/architecture.md` (C3). The stub keeps `pyproject.toml:4` true |
| §4 Core Library Conventions | The public API (plus "or thin wrappers"); quality is a user choice; lazy construction; one download path; typed errors; no hand-made 403 retries; no `basicConfig` in the library; rate limit and sanitization intentional | — (C5 tightens the wording) |
| §5 The 403 problem | Config-driven: update the engine first (stable, then nightly), then `clients.yaml`, then code; a ladder-exhausted 403 stays a `ForbiddenError`; a pointer to the resilience guide and `docs/troubleshooting.md#http-403--forbidden` | "How it works" and "Engine self-update" → the resilience area guide (C3); the playbook steps → `docs/troubleshooting.md` (already there) |
| §6 GUI & CLI Conventions | Orchestration lives in `DownloadController`; the GUI and CLI only drive it | GUI-only rules (view-only, `root.after`, never block Tk, exit 42 and never run pip) → the GUI area guide (C3) |
| §7 ffmpeg | Discovery is central (`configure_ffmpeg`); only `ffmpeg`, never `ffprobe`; `ffmpeg.exe` is not committed | — |
| §8 Dependencies & Packaging | `pyproject.toml` is the single source; `requirements.lock` comes from `pip-compile`; no `requirements.txt` | the dependency list → `pyproject.toml` |
| §9 Build | **Stub.** The frozen `.exe` can't self-update; "build steps: `docs/contributing.md#building-the-standalone-exe`" | the command block → already in `docs/` |
| §10 Tooling & CI | **The gate:** ruff, mypy, pytest (offline), `node --test .claude/hooks/` (B), `scripts/check_guides.py` (C6). Cross-cutting CI rules: a test that reads outside `src/` and `tests/` goes in `TEST_INPUTS`; merge PRs one at a time after CI (now the owner's) | the CI description → `docs/contributing.md#continuous-integration`; the platform fact → `docs/status.md`; CI-file rules → the CI area guide |
| §11 Task Tracking & Changelog | The changelog rule; dated folders are read-only apart from their status line, "as built" notes and `records/`; the index is the one place a folder's status is kept; don't silently diverge from a plan | "Current release" → `docs/status.md` (C1) |
| §12 Working Agreements | **The standing grant** (§6 below); no generated artifacts or secrets | the restatements of §4, §5 and §11 (copies) |

Expected size: about 9,500–10,500 characters and 180–200 lines, including the grant (about 2,600
characters). Today it is 13,801 characters and 240 lines.

### 2.2 `CLAUDE.md`: the skeleton (draft)

```markdown
# CLAUDE.md

@AGENTS.md

`AGENTS.md`, imported above, is the canonical guide. Status: `docs/status.md`. Design history and
plans: `.tasks/analysis/README.md`. Releases: `docs/releasing.md`.

## Working in a session
- The owner's prompt is one line: `proceed with <phase> in <plan file>`, or a described fix. That is
  the whole instruction: branching, committing and pushing your own branch need no further
  permission (AGENTS.md §12 is the owner's standing ask).
- Start from the remote (AGENTS.md §12, step 2). Never trust a cached git snapshot, including the
  git status shown at session start.
- Every turn ends with the live state and "what you do next" as numbered steps.
- A guard (`.claude/hooks/git-guard.mjs`) blocks the owner's git actions. A block is a reason to
  stop and ask, never to rephrase the command.

## Environment notes (the development machine)
- Windows 11. The Bash tool is Git Bash (POSIX; paths look like `/c/Users/...`). The PowerShell
  tool is Windows PowerShell 5.1: no `&&`, so chain with `; if ($?) { ... }`.
- Run Python tools through the venv: `.venv\Scripts\python.exe -m pytest` (likewise `ruff`, `mypy`).
- Write a commit message to a file and run `git commit -F <file>`: quoting and here-strings differ
  between the two shells.
- `gh` is at `C:\Program Files\GitHub CLI\gh.exe` (on PATH in both shells). `node` 24 runs the guard.
- `core.autocrlf=true`: the working tree is CRLF and the blobs are LF. Measure sizes and line
  endings on the blob (`git show HEAD:<file>`), not on the working tree.
```

That is about 30 lines and 1,900 characters. `docs/releasing.md` exists only if D15 is accepted;
otherwise that link is dropped.

## 3. Status and the design index

### 3.1 `docs/status.md` (draft; C1 re-reads every fact on the day it lands)

```markdown
# Status

Last checked 2026-11-24. Each fact names where it was read.

## Release
- **Latest:** `v0.2.1`. Annotated tag on `c38afba` (2026-06-13); the GitHub release marked Latest.
  Read from `git tag`, `gh release list`.
- **Prereleases:** `v0.3.0-alpha.1`. Lightweight tag on `22b6fce` (the merge of PR #6, 2026-09-16);
  no GitHub release; no changelog section; `pyproject.toml` and `ytmd.__version__` there say
  `0.2.1`. Read from `git show v0.3.0-alpha.1:pyproject.toml`.
- **Open cycle:** `[Unreleased]` in `CHANGELOG.md`, PRs #6–#12 merged since `v0.2.1`; `main` at
  `e18de06`; the version files say `0.2.1`.

## Hosts
- **CI:** GitHub Actions `ubuntu-latest`, one `check` job; Python 3.10 + 3.14 on PRs and `main`,
  3.10–3.14 on `v*` tags and manual runs. Read from `.github/workflows/ci.yml`.
- **GitHub:** private repository, Free plan. Branch protection and rulesets are unavailable (the API
  answers HTTP 403), so no check can be required. Merge, squash and rebase merges are allowed;
  delete-on-merge is off. Read from `gh api repos/{owner}/{repo}` on 2026-11-24.
- **Development machine:** Windows 11; Python 3.14.2 venv; Claude Code 2.1.317 with
  `claude-md-and-agents-md`; Node 24; gh 2.103; git 2.51 (`core.autocrlf=true`). Read from the tools'
  `--version` on 2026-11-24.
- **Standalone `.exe`:** built locally (`scripts/build_exe.py`); not published by CI; can't
  self-update.

## Gates
- ruff, mypy, pytest (offline): must pass (AGENTS.md §10). CI runs what the planner picks.
- Guide check `scripts/check_guides.py` and guard tests `node --test .claude/hooks/`: local only.
  Docs-only and `.claude/` changes start no CI run.

## Switches
- Engine update channel: per user, outside the repo (`%LOCALAPPDATA%\ytmd\engine_state.json`).
- `clients.yaml`: `user_agents.enabled: false`; `engine.min_version: "2026.8.19"` (informational).
- Claude Code: `instructionFiles` (user settings) decides whether `AGENTS.md` also loads where
  `CLAUDE.md` doesn't import it.

## Next
- The agent-guides plan: `.tasks/analysis/20261124_agent-guides-and-git-grant/08_implementation_plan.md`.
- The owner's call: cut `v0.3.0` from `[Unreleased]` and reconcile the `v0.3.0-alpha.1` tag.
```

### 3.2 `.tasks/analysis/README.md`, the design index (draft; lands in Phase A)

```markdown
# Design history

One folder per design, `YYYYMMDD_<topic>/`, oldest first; read its `00_overview.md` first. A
folder is written once. Afterwards only its status line, progress rows, "as built" notes and
`records/` are added to. A later folder supersedes an earlier one where they differ. **This table
is the one place a folder's status is kept**; a phase's record commit updates its row. Code
comments cite these paths, so a folder never moves.

| Folder | What | Status |
|---|---|---|
| [`20260603_refactor-and-restructure`](20260603_refactor-and-restructure/00_overview.md) | the `src/ytmd` package, config-driven 403 recovery, tooling | built (PR #1); released in `v0.2.0`; reviewed in `06` |
| [`20260828_auto-update-engine`](20260828_auto-update-engine/00_overview.md) | engine staleness check, launcher, update and relaunch | Phases 0–3 built (PR #6, 2026-09-16); Phase 4 deferred; tagged `v0.3.0-alpha.1`; not in a stable release |
| [`20261111_audio-source-and-mp3-pipeline`](20261111_audio-source-and-mp3-pipeline/00_overview.md) | audio stream selection, MP3 conversion check | R1 built (PR #11, 2026-11-14); unreleased |
| [`20261124_agent-guides-and-git-grant`](20261124_agent-guides-and-git-grant/00_overview.md) | agent guides, the standing git grant, the guard | Phase 1 audit done; decisions accepted 2026-11-24; Phase A next |
```

## 4. Area guides: rules that load only where they matter

Areas worth a guide:

| Area | Paths | Contents (from `AGENTS.md` units, moved word for word in C3, tightened in C4) | Expected size |
|---|---|---|---|
| resilience | `src/ytmd/resilience/**`, `src/ytmd/launcher.py`, `src/ytmd/downloader.py` | §5 "How it works" (A37–A38), UA headers (A39), "Engine self-update" (A41); `clients.yaml` editing rules; engine state outside the repo; tests isolate it | ≈ 3,000 chars |
| gui | `src/ytmd/gui/**` | View-only, `root.after`, never block the Tk loop (A46); the supervised GUI never runs pip, exits 42, and refuses while a download runs (A48 + A41) | ≈ 1,200 chars |
| tests | `tests/**` | Offline by default; the `network` marker; `conftest.py` isolates the engine state; `TEST_INPUTS`; the `bare` fixture; `test_launcher.py` guards `yt_dlp` (A64, A67) | ≈ 1,200 chars |
| ci | `.github/**` | Never negate a path a check reads; remove the `paths` filters if a check becomes required; batch CI changes; the planner fails open (A68, A69 detail); pointers to the `ci.yml` and `ci_plan.py` comments | ≈ 900 chars |

Every guide is far under the 30,000-character cap.

**The template** (from the brief, unchanged):

```markdown
# <area>: rules

<One paragraph: what this area is for and who uses it.>

## Map
<A short table: entry points, the files that matter, what is generated.>

## Rules
- **<One bold sentence.>** <Its check.> <One line of why.>

## Gotchas
- <A trap someone fell into, with the symptom that reveals it.>

## Tests
<The one command; what needs the network; how to run one test.>

## Read more
<Links: the design folder, the docs page, the root guide's sections it builds on.>
```

**Where the files live** is decision D7. Both options load on the same trigger (`01` §1):

- **Option B (recommended): path-scoped rules**, `.claude/rules/<area>.md` with `paths:`
  frontmatter. They load on Read/Write/Edit of a matching file, in every instruction mode. They
  don't ship in the wheel. They start no CI run, because the planner classifies `.claude/*` as
  `none`. They are Claude-only, and no other agent tool is set up for this repo. The root guide
  names them in one line so people and other tools can find them.
- **Option A: nested `AGENTS.md`** in `src/ytmd/resilience/`, `src/ytmd/gui/`, `tests/` and
  `.github/`, each with a one-line sibling `CLAUDE.md` containing `@AGENTS.md`. Without the shim, a
  nested `AGENTS.md` isn't read in the default mode when the root has a `CLAUDE.md`. Cross-tool and
  visible beside the code, but it costs:
  - the files under `src/` ship in the wheel unless `pyproject.toml` excludes them;
  - each edit to a guide under `src/` or `tests/` starts mypy and pytest, unless the planner gains
    `none` rules before `src/*` and `tests/*` and `ci.yml` re-negates them after its re-includes.

  That is three config files, and one full CI run to set it up.

## 5. Procedures to docs pages

| Procedure now in a guide | Its page | Status |
|---|---|---|
| Setup and run commands (`AGENTS.md` §2, `CLAUDE.md` "Common commands") | `docs/installation.md`, `docs/usage.md`, `docs/index.md` "Quick reference" | already there: delete with an audit row |
| The 403 playbook steps (`AGENTS.md` §5 1–2, `CLAUDE.md` 1–2) | `docs/troubleshooting.md#http-403--forbidden` | already there; §5 keeps the one-line order rule |
| Build the `.exe` (`AGENTS.md` §9) | `docs/contributing.md#building-the-standalone-exe` | already there |
| CI: what runs when, forcing a run, previewing the plan (`AGENTS.md` §10) | `docs/contributing.md#continuous-integration` | already there |
| A release (in no guide today; the never-list hands it to the owner) | `docs/releasing.md` (new, D15) | to write in C1 |

## 6. The standing grant: draft of `AGENTS.md` §12

```markdown
## §12 — Working Agreements

### What a session may do with git: the standing grant

This section is the owner's standing ask: it is the permission the harness waits for before a
commit or a push. A session **may always** work on a branch of its own: create it from `main`,
commit on it, merge its own sub-branches into its own umbrella, delete its own branches once
`origin/main` contains them, and push its branch at hand-over. It needs no permission in the
prompt. It may **never**:
- commit to, merge into or push `main`;
- create, move or push a tag;
- publish, edit or delete a GitHub release, or publish a `.exe` build;
- merge a pull request;
- force-push, or amend, rebase or otherwise rewrite a commit it has pushed;
- skip a hook (`--no-verify`);
- delete a remote branch;
- change a repository, Actions or Dependabot setting;
- commit secrets, `ffmpeg.exe`, or generated or ignored artifacts (`downloads/`, `dist/`, `build/`,
  `__pycache__/`, the venv).

Those are the owner's, asked for one at a time, by name.

**The trigger:** `proceed with <phase> in <plan file>` (a plan under `.tasks/analysis/`), or a
described fix. The session then:
1. **Reads** the phase, the plan's `00_overview.md`, and the guide of every area it will touch.
2. **Checks the live git state** at every turn and before each commit, and **starts from the
   remote**: `git fetch --prune origin`. Then, by where it is:
   - on `main`, or on its own earlier branch once `git branch --merged origin/main` lists it:
     `git switch main`, `git pull --ff-only origin main`, `git branch -d <that branch>`;
   - on the plan's umbrella with phases left: it stays, and merges `origin/main` in if it moved;
   - anything else (someone else's branch, unrelated work, a dirty tree it didn't make): it reports
     and stops.
3. **Picks the branch shape.** A plan with phases gets one umbrella `<type>/<name>` and one
   sub-branch per phase, `<type>/<name>-<phase>`, merged into it with `git merge --no-ff`. A
   one-off task gets one branch from `main`. Types: `feat` `fix` `refactor` `docs` `chore` `ci`
   `release`. A branch switch is its own command, never chained before a commit.
4. **Commits as it goes:** one concern per commit; files staged by path; the gate green first
   (§10); Conventional Commits with no emojis; the message written to a file and committed with
   `git commit -F <file>`.
5. **Updates the records** in the same branch:
   - the plan's notes and its row in `.tasks/analysis/README.md`;
   - `CHANGELOG.md` `[Unreleased]` for any code change (§11);
   - every doc the change made wrong.
6. **Ends every turn** with the live state (branch, ahead/behind `origin`, uncommitted files) and
   the owner's next steps as a numbered list, the last one the next prompt.
7. **Hands over** a finished branch:
   - pushes it (`git push -u origin <branch>`);
   - prints the PR title and description in two fenced blocks;
   - saves the description to a file;
   - gives the one `gh pr create` command, with that file's full path.

   The owner reviews, waits for CI and merges.

A description has five parts:
- a summary;
- the commits;
- the verification (what ran, what didn't, and why);
- what a release or the owner's machine needs (an engine update, a setting, or "nothing");
- what is left.

Why `--no-ff`: it keeps one merge commit per phase, so a phase can be read and reverted as a unit.
`main` takes a merge commit, never a squash or a rebase, so those phase commits survive. An agent's
commits keep its `Co-Authored-By` trailer.

- **Don't silently diverge from a `.tasks/` plan;** update it when the direction changes.
```

About 2,700 characters. It replaces today's §12, whose other bullets are copies of §4, §5 and §11
or move into the never-list.

## 7. The hand-over (adapted)

```powershell
git push -u origin docs/agent-git-grant
& "C:\Program Files\GitHub CLI\gh.exe" pr create --base main --head docs/agent-git-grant --title "docs: give agent sessions a standing git grant" --body-file "C:\Users\<you>\AppData\Local\Temp\pr-docs-agent-git-grant.md"
```

- In Git Bash: `gh pr create --base main --head <branch> --title '…' --body-file
  /c/Users/<you>/AppData/Local/Temp/pr-<branch>.md`.
- The session prints the expanded full path, never `$env:TEMP`, and prints the title and the body
  in two fenced blocks as well. A temp file can be gone by the time the owner runs the command.
- Relative links don't resolve in a PR description, so the description uses plain paths.

## 8. Enforcement: deny rules and the guard

Neither is a security boundary. The docs: a Bash rule "isn't a security boundary around the
program". A guard reads command text; it doesn't run a shell. **The reviewer is the last word.**

### 8.1 Deny rules (`.claude/settings.json`)

Each rule is listed as `Bash(…)`. Repeat each one as `PowerShell(…)`: PowerShell rules have "the
same shape", and both tools are in use here.

```json
"deny": [
  "Bash(git push * main)", "Bash(git push * *:main)", "Bash(git push * HEAD:main)",
  "Bash(git push --force*)", "Bash(git push * --force*)", "Bash(git push -f *)", "Bash(git push * -f *)",
  "Bash(git push * --tags*)", "Bash(git push --tags*)", "Bash(git push * --delete *)", "Bash(git push * :*)",
  "Bash(git push * --no-verify*)", "Bash(git commit --no-verify*)", "Bash(git commit * --no-verify*)",
  "Bash(gh pr merge *)", "Bash(gh release *)", "Bash(gh repo edit *)", "Bash(gh repo delete *)",
  "Read(./.env)", "Read(./.env.*)"
]
```

The docs confirm two behaviors:
- deny rules "apply when any subcommand matches", including inside subshells and `for` bodies;
- they miss other spellings: "`git -C . push origin main`" and `git -c … push` are not matched.

The guard covers those. `Bash(gh release *)` denies even `gh release list`. That is acceptable: a
session reads releases with `git tag` and `gh api`.

### 8.2 The hook registration

```json
"hooks": {
  "PreToolUse": [{ "matcher": "Bash|PowerShell", "hooks": [{
    "type": "command", "command": "node",
    "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/git-guard.mjs"],
    "timeout": 10, "onFailure": "block" }] }]
}
```

Confirmed in the docs for 2.1.317:
- `args`;
- `onFailure: "block"` (v2.1.295+);
- exit 2 blocks "before permission rules are evaluated";
- `Bash|PowerShell` is an exact-name list;
- the default timeout would be 600 seconds, so `timeout: 10` matters.

**To confirm in Phase B** (not stated in the docs): that `${CLAUDE_PROJECT_DIR}` expands inside
`args`, which the docs show only in `command`. The fallback is
`"command": "node \"${CLAUDE_PROJECT_DIR}/.claude/hooks/git-guard.mjs\""`. With
`onFailure: "block"`, a missing `node` blocks every shell call. That lockout is loud, and the owner
fixes it by removing the hook, which is better than failing open in silence.

### 8.3 The guard: the brief's `git-guard.mjs` with these adaptations

| # | Gap in the reference guard, in this environment | Adaptation | Test to add |
|---|---|---|---|
| G1 | Git Bash passes MSYS paths (`cd /c/Users/...`). On Windows, Node's `resolve()` reads `/c/...` as `C:\c\...`, so `git branch` fails, the guard sees "not a repository", and it **fails open** | Translate `/x/…` and `/cygdrive/x/…` to `X:/…` before `resolve()` on win32 | `cd /c/<repo>; git commit -m x` on `main` → blocked |
| G2 | A program held in a variable (`"$GH" pr merge 12`, `$GIT push origin main`). This audit used the pattern itself | A first word starting with `$` is judged as both `git` and `gh` (errs toward blocking) | both → blocked |
| G3 | PowerShell location changes other than `cd`, `set-location`, `pushd` | Add `sl`, `chdir`, `push-location`; accept `-Path` and `-LiteralPath` | `sl sub; git push origin main` → blocked |
| G4 | `gh api` writes and `gh repo edit` change platform settings | Block `gh api` with `-X`/`--method` other than GET, or with `-f`/`-F`/`--field`/`--raw-field`/`--input`; block `gh repo edit`, `delete`, `rename`, `archive` | `gh api -X PATCH repos/o/r -f x=y` → blocked; `gh api repos/o/r` → allowed |
| G5 | `gh release` is in the never-list as a whole | Block every `gh release` verb except `list` and `view` | `gh release upload v1 a.exe` → blocked |

Add these to the brief's test list:
- **blocked:** `& "C:\Program Files\GitHub CLI\gh.exe" pr merge 12` and `git.exe push origin main`
  (PowerShell forms); `git push --no-verify origin feat/x`;
- **allowed:** `gh pr create --base main --head feat/x --body-file C:\t\pr.md`, `gh pr view 12`,
  `git -C . status`, `git log origin/main..HEAD`.

Known gaps the guard does **not** close, which the grant covers in words only:
- amending or rebasing a pushed topic branch;
- git aliases (`git config alias.p push`);
- programs that run git for you (`python -c "subprocess…"`, a script file).

## 9. CI placement of everything the plan commits

| Artifact | Planner class (first matching rule) | Workflow `paths` | Effect |
|---|---|---|---|
| `AGENTS.md`, `CLAUDE.md`, `docs/*.md`, `docs/status.md`, `docs/releasing.md`, `.tasks/**` | `none` (`*.md`, `docs/*`, `.tasks/*`) | negated | no run |
| `.claude/settings.json`, `.claude/hooks/*.mjs`, `.claude/rules/*.md` (D7 B) | `none` (`.claude/*`) | negated (`!.claude/**`; `.mjs` and `.md` not re-included) | no run |
| `CHANGELOG.md`, `.pre-commit-config.yaml` | `none` | negated | no run |
| `scripts/check_guides.py` | `lint` (`*.py`) | re-included (`**/*.py`) | one run: ruff on the file |
| Nested guides under `src/` or `tests/` (D7 A only) | `src` / `tests` | re-included | mypy and pytest on every edit, unless both files gain rules (§4) |

Every artifact is classified, so nothing falls through to the planner's fail-open "run everything".

## 10. Size budget

| | Now | Target |
|---|---|---|
| `CLAUDE.md` | 130 lines, 7,669 chars | ≈ 30 lines, ≈ 1,900 chars (brief: under ~100 lines) |
| `AGENTS.md` | 240 lines, 13,801 chars | ≤ 200 lines, ≤ 10,500 chars, with the grant (brief: under ~300) |
| **Launch set (repo)** | **21,470 chars, 8.9k tokens** (`/context all`) | **≤ 12,500 chars, ≤ 5,200 tokens** (−42%; D1 as corrected) |
| Area guides | — | each ≤ 30,000 chars (expected 900–3,000) |

If a target is missed, the record says so and the owner decides. Rules are never cut to make a
number.
