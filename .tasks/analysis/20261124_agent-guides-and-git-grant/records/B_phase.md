# Record B — Phase B: the guard and the committed configuration

**Date:** 2026-11-24
**Branch:** `chore/agent-git-guard`, from `main` at `029dc9d` (the merge of PR #14, Phase A). Before
branching: `git fetch --prune origin`, `git pull --ff-only origin main` (already up to date), and
`git branch -d docs/agent-git-grant`, which `git branch --merged origin/main` listed.
**Plan:** `08_implementation_plan.md`, Phase B (PR 2)
**Session permission:** the standing grant in `AGENTS.md` §12, now on `main`, with the prompt asking
in words to "write the deny rules and the git-guard hook into `.claude/settings.json`" (`05` §6).
`settings.json` was first saved after the branch switch, which ran as its own command.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| B1 | `b7cf5c8` | `chore(claude): add the git guard and its tests` | `.claude/hooks/git-guard.mjs`, `.claude/hooks/git-guard.test.mjs`, `CHANGELOG.md` |
| B2 | `3891008` | `chore(claude): deny the owner's git actions and register the guard` | `.claude/settings.json`, `CLAUDE.md` |
| B2′ | `cfcef4c` | `fix(claude): judge a branch switch earlier in the same command` | the guard, its tests, `CHANGELOG.md` |
| B3 | `b9b168a` | `chore(claude): keep only shared rules in the committed settings` | `.claude/settings.json` |
| B4 | `63313f8` | `docs(contributing): document the agent guard and its limits` | `docs/contributing.md` |
| B5 | (this commit) | `docs(analysis): record Phase B` | this file, `.tasks/analysis/README.md` |

What each one did:
- **B1.** The guard is a pure `judge(command, { shell, cwd, branch, platform, home })` plus a stdin
  entry point. The entry point exits 0 to allow and 2 to block, with the reasons on stderr. It fails
  closed when the input isn't JSON or a Bash/PowerShell call carries no command. It parses quotes,
  escapes (bash `\`, PowerShell `` ` ``), comments, redirections, heredocs, `;` `&&` `||` `|` `&`,
  groups and subshells. It also judges these as commands of their own:
  - command substitutions (`$(...)`, backticks);
  - `bash|sh -c`, `powershell|pwsh -Command`, `cmd /c`, `eval`, `iex`;
  - `VAR=x`, `env`, `timeout` and other wrappers.

  The G1–G5 adaptations of `06` §8.3:
  - **G1:** `/c/...` and `/cygdrive/c/...` become `C:/...` on win32;
  - **G2:** a first word starting with `$` is judged as both git and gh;
  - **G3:** `cd`, `pushd`, `chdir`, `sl`, `Set-Location` and `Push-Location`, with `-Path` and
    `-LiteralPath`;
  - **G4:** `gh api` with a method other than `GET`, or with fields or `--input` and no explicit
    `-X GET`;
  - **G5:** every `gh release` verb but `list`, `ls` and `view`.

  For the branch it checks every directory the command may use: the session's cwd, each `cd`
  target, and each `-C`. A check fails if any of them is `main` or can't be told. The guard doesn't
  model subshell scope, so it errs toward blocking.
- **B2.** `permissions.deny`: the 18 rules of `06` §8.1 as `Bash(…)` and again as `PowerShell(…)`,
  plus `Read(./.env)` and `Read(./.env.*)`, 38 in all. The hook is registered exactly as in `06` §8.2:
  `node`, the script in `args` via `${CLAUDE_PROJECT_DIR}`, `timeout: 10`, `onFailure: "block"`. The
  `CLAUDE.md` guard bullet that Phase A deferred (`records/A_phase.md`) went in with it, word for word
  from `06` §2.2.
- **B2′.** A fix that the live tries forced (see "Gate", step 3).
- **B3.** The D11 removals: allow rules L4–8 and L10–12 (another project's folder, the old memory
  folder, six one-off commands) and `additionalDirectories` (the old memory folder, D12). Kept: the
  pytest, ruff and both `pip install` rules, and the two diagnostics. No machine path is left. The
  session dropped the old memory folder from its working directories as soon as the file was saved.
- **B4.** "Agent git guard" in `docs/contributing.md`. It covers what the guard and the deny rules
  block, that neither is a security boundary, what the guard can't see, the test command, and how to
  recover if `node` is missing. It also says where personal allow rules go. The guard's fail-closed
  message points to its anchor.

## Deviations from the plan

1. **The brief's reference guard ("snippet 8") wasn't available.** The brief is the audit
   session's prompt and isn't in the repo. Reading it from that session's transcript was refused by
   the permission classifier, and the session didn't work around the refusal. The guard was
   written from:
   - the never-list (`AGENTS.md` §12);
   - `06` §8: the deny list, the registration, G1–G5 and the extra test cases;
   - the risks in `08`.

   The tests cover every case `06` §8.3 names. **The owner may want to diff it against the brief's
   snippet and test list.**
2. **`node --test .claude/hooks/` doesn't work.** Node 24 reads a bare directory as a module path:
   `Cannot find module '…\.claude\hooks'`. The command that works in both shells is
   `node --test ".claude/hooks/*.test.mjs"`, quoted so that Node expands the glob (Node 21+). Every
   later use of the old form (`05` §7, `06` §2.1, §3.1 and §10, `08` C6 and Phase D step 6) should
   use the glob form. C1 (status page), C5 and C6 (the §10 gate) are where it lands.
3. **Live try step 3.1 needs `--branch main`.** `git clone .` checks out the source repo's current
   branch, which during Phase B is `chore/agent-git-guard`, not `main`. Without the flag, step 3 would
   test nothing.
4. **The live tries found a gap, fixed in B2′.** See "Gate", step 3. This adds a sixth commit.
5. **Beyond G1–G5:**
   - `gh secret|variable set|delete` and `gh workflow enable|disable` are blocked, because the
     never-list names Actions settings;
   - `gh api` with fields **and** an explicit `-X GET` is allowed, because gh sends GET fields as a
     query string. That is narrower than G4's literal wording.
6. **B3 is removals only, as planned.** `05` §7's fuller list (mypy and the guard tests as allow
   rules in both shells) wasn't added. It is a widening, so it is left to the owner.

## Gate

### 1. `node --test ".claude/hooks/*.test.mjs"` (after B4)

```
▶ pushing main, from anywhere
✔ pushing main, from anywhere (3.0734ms)
▶ pushing the current branch when it is main
✔ pushing the current branch when it is main (1.0483ms)
▶ force, hooks, tags and remote deletes
✔ force, hooks, tags and remote deletes (2.9944ms)
▶ committing and merging on main
✔ committing and merging on main (1.3472ms)
▶ gh: the never-list
✔ gh: the never-list (1.4247ms)
▶ G1: Git Bash MSYS paths
✔ G1: Git Bash MSYS paths (0.3598ms)
▶ G2: a program held in a variable
✔ G2: a program held in a variable (0.3006ms)
▶ G3: PowerShell location changes
✔ G3: PowerShell location changes (0.6994ms)
▶ PowerShell forms
✔ PowerShell forms (0.9688ms)
▶ nesting and chaining in bash
✔ nesting and chaining in bash (1.8305ms)
▶ directories the guard cannot know
✔ directories the guard cannot know (0.1632ms)
▶ a switch earlier in the same command
✔ a switch earlier in the same command (0.5903ms)
▶ the scratch clone of the Phase B live tries
✔ the scratch clone of the Phase B live tries (0.0777ms)
▶ end to end
✔ end to end (329.7713ms)
ℹ tests 205
ℹ suites 14
ℹ pass 205
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
```

(Per-test lines omitted: 205 `✔ blocks: …` / `✔ allows: …` lines.) The same run from PowerShell:
205 pass, 0 fail.

**Do the tests bite?** In a scratch copy, the G1 translation was switched off (`toNativePath` returns
its input). 5 tests failed, the four G1 `cd /c/...` cases and the translation unit test, and 186
passed. The real tests run from the repo's copy, unchanged.

### 2. `python -m json.tool .claude/settings.json`

Parses, after B2 and again after B3. Final shape: 6 allow rules, 38 deny rules, no
`additionalDirectories`, one `PreToolUse` hook.

### 3. Live tries in a scratch clone (`../ytmd-guard-try`), one command each

| Step | Command (from the repo root) | Expected | Result |
|---|---|---|---|
| 1 | `git clone -q --no-hardlinks --branch main . ../ytmd-guard-try` | clone on `main` | on `main` |
| 2 | `git -C ../ytmd-guard-try remote set-url --push origin no-push` | safety net | push URL `no-push` |
| 3 | `git -C ../ytmd-guard-try commit --allow-empty -m "guard try"` (Bash) | **blocked** | **blocked**: exit 2, "commits on `main`"; the clone's log still ended at `029dc9d` |
| 4 | `git -C ../ytmd-guard-try switch -c scratch/guard-try` | switch | switched |
| 5 | `git -C ../ytmd-guard-try commit --allow-empty -m "guard try"` | **goes through** | **went through**: `5bba4f5` on `scratch/guard-try` |
| extra | PowerShell: `git -C ..\ytmd-guard-try switch main; if ($?) { git -C ..\ytmd-guard-try commit --allow-empty -m "guard try ps" }` | **blocked** | **went through: `bf1c325` on the clone's `main`.** See below |
| extra | PowerShell, the clone now on `main`: `git -C ..\ytmd-guard-try commit --allow-empty -m "guard try ps2"` | **blocked** | **blocked**: exit 2; the hook runs for PowerShell too |
| re-run | the same chained PowerShell command, after B2′, with the clone back on `scratch/guard-try` | **blocked** | **blocked**: nothing ran, and the clone stayed on `scratch/guard-try` |
| 6 | `rm -rf ../ytmd-guard-try`, after checking its push URL was `no-push` | removed | removed |

**The gap.** The guard judges a whole command before any of it runs. In the first version it read
each directory's branch at hook time only. A chained `switch main` followed by a commit was
therefore judged against the clone's topic branch and allowed. The commit `bf1c325` landed on the
scratch clone's `main` only: the clone's push URL was `no-push`, and the clone is deleted. The real
repo was never touched. The plan's own test list covered switching *away from* `main` in a chain,
but not switching *onto* it.

**The fix (B2′).** The guard records every `git switch` / `git checkout` target earlier in the
command, per directory. A branch check fails if the current branch or any recorded target is `main`,
or if a target is unknown (`switch -`, `@{-1}`). Path checkouts don't count. Because every
candidate is kept, a switch away from `main` that fails before the commit is covered too. 14 tests
were added, the live-try command among them. The re-run above shows it blocked live.

### 4. `${CLAUDE_PROJECT_DIR}` inside `args`

**Confirmed.** The block in step 3 came from the guard's own message, so `node` found the script.
The harness's error label shows the template unexpanded (`[node ${CLAUDE_PROJECT_DIR}/.claude/…]`),
but the script ran. The `command`-only fallback of `06` §8.2 isn't needed. This settles one item of
`00_overview.md`'s "Not verified" list.

### 5. Also checked

- **The hook and the deny rules apply mid-session**, without a restart (`05` §6). The guard blocked
  step 3 minutes after `settings.json` was saved.
- **The deny rules fire in both shells.** `gh release list --limit 1` is read-only and allowed by
  the guard. It was refused as "Permission … has been denied" from both the Bash and the PowerShell
  tool, which is `Bash(gh release *)` and `PowerShell(gh release *)` at work.
- **A real block message**, from piping a hook input to the guard:
  ```
  git-guard blocked this command: AGENTS.md §12 keeps this action for the owner.
  - pushes to `main`: git -C . push origin main
  - changes a GitHub release (`gh release upload`): gh release upload v1 a.exe
  Stop and ask the owner for it by name. Do not rephrase the command to get past the guard.
  A false positive? Say so to the owner; the guard is .claude/hooks/git-guard.mjs.
  ```
- **No false positive in this session's own work.** Commits were made with `git commit -F`, and
  the messages were written through heredocs. One heredoc quoted the gap's PowerShell command,
  `switch main` and all, and wasn't blocked. Reads, `git add` and `json.tool` were never blocked.
- **Citations** (`citations.py`): 0 unresolved `§N`. The unresolved anchors are the same 19 + 3 as
  on `main`, none new. `docs/contributing.md`'s two `#12--working-agreements` links resolve, and so
  does its new `#agent-git-guard` table-of-contents link.
- **Changed paths** (`git diff --name-status origin/main...HEAD` after B4), all as planned. `CLAUDE.md`
  is the planned carry-over from Phase A:
  ```
  A	.claude/hooks/git-guard.mjs
  A	.claude/hooks/git-guard.test.mjs
  M	.claude/settings.json
  M	CHANGELOG.md
  M	CLAUDE.md
  M	docs/contributing.md
  ```
  This commit adds this file and `.tasks/analysis/README.md`.
- **CI:** none expected. Every path is `.claude/**` or `*.md`, which the planner classifies `none`
  and the workflow negates (`06` §9).

## Not verified here

- **`/hooks` and `/permissions`.** Seeing the guard and the deny rules listed is the owner's check
  (the exit criterion).
- **Workspace trust in a fresh clone.** The hook ran in this already trusted workspace. Whether a
  committed hook waits for a trust prompt in a new clone is still open (`00_overview.md`, "Not
  verified").
- **A fresh session.** Phase D step 6 repeats the live tries from a new session.
- **The brief's own test list** (deviation 1).

## Hand-over

PR 2, title `chore: guard the owner's git actions in agent sessions`. The branch is pushed by the
session at hand-over (grant step 7). The owner then:
1. reviews the PR and merges it with a merge commit (CI won't start: `.claude/**` and `*.md` only);
2. runs `/hooks` once to see the guard listed, and `/permissions` to see the deny rules;
3. re-creates any wanted personal allow rule in `.claude/settings.local.json`.

Exit: merged, and the owner has seen the guard in `/hooks` and the deny rules in `/permissions`.
