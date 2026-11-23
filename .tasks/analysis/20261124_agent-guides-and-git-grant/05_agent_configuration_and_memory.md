# 05 — The agent's configuration and saved memory

## 1. Project settings: `.claude/settings.json` (tracked)

The file is committed: `git ls-files` lists it, and `.gitignore` doesn't exclude it. It is 23
lines, 1,223 bytes.

| Key | Content | Assessment |
|---|---|---|
| `permissions.allow` | 14 rules (below) | Mixed: gate commands, one-off commands, machine paths |
| `permissions.ask` | none | |
| `permissions.deny` | **none** | No action of the owner's is denied |
| `hooks` | **none** | No guard |
| `permissions.additionalDirectories` | the memory folder of the repo's old path (L19–21) | Machine-specific; points at stale memory (§5) |

The allow rules, line by line:

| Line | Rule (abridged) | Keep? |
|---|---|---|
| 4 | `Read(` another project's folder on this machine `/**)` | **remove**: unrelated, machine-specific |
| 5 | `Bash(grep -nE '^#{1,3} ' AGENTS.md)` | remove: a one-off |
| 6 | `Bash(grep -nE '^#{1,4} ' CLAUDE.md)` | remove: a one-off |
| 7 | `Bash(py --version)` | remove: a one-off |
| 8 | `Bash(ls -d .venv)` | remove: a one-off |
| 9 | `PowerShell(& .\.venv\Scripts\python.exe -m pytest -q 2>&1)` | keep (gate) |
| 10 | `Bash(cd "` the old memory folder `")` | **remove**: machine-specific |
| 11 | `Bash(ls -la)` | remove: a one-off |
| 12 | `Bash(cat MEMORY.md)` | remove: a one-off |
| 13 | `PowerShell(& .\.venv\Scripts\python.exe -m pip install -e ".[dev]" 2>&1)` | keep (setup) |
| 14 | `PowerShell(… -m pip install -r requirements.lock --quiet 2>&1)` | keep (setup) |
| 15 | `PowerShell(… -c "import yt_dlp, ytmd; print(…)")` | optional: a diagnostic |
| 16 | `PowerShell(… -c "from ytmd.postprocess.ffmpeg import locate_ffmpeg; …")` | optional: a diagnostic |
| 17 | `PowerShell(& .\.venv\Scripts\python.exe -m ruff check . 2>&1)` | keep (gate) |

**Trust.** The settings docs say that `permissions.allow` and `additionalDirectories` in a
committed file "apply only after each teammate trusts the folder", while "`deny` and `ask` rules
apply right away". So the deny rules planned for Phase B work in any clone without a trust step.

## 2. Local and user settings

- `.claude/settings.local.json` (repo): **absent**. `~/.claude/settings.local.json`: **absent**.
- `~/.claude/settings.json` (user, this machine only):
  - `pluginConfigs` → `cc-plugin-agents-md@builtin` → `options.instructionFiles:
    "claude-md-and-agents-md"`. **This is the only reason `AGENTS.md` loads** (`01` §1).
  - `model: opus`, per-model effort levels, `autoUpdatesChannel: latest`.
  - 18 allow rules for other projects (pnpm, docker, …).
  - No deny or ask rules, no hooks.
- `~/.claude/CLAUDE.md` and `~/.claude/rules/`: absent.

## 3. Plugins and mods

Installed or configured: only the built-in agents-md plugin (its config is in
`~/.claude/plugins/store/`). One marketplace is known (`claude-plugins-official`). **No mods are
installed.** That matters for enforcement. The permissions docs say that without managed settings
or a Team or Enterprise login, "the mod can approve a call that a `PreToolUse` hook blocked". With
no mods, a hook's block stands here.

## 4. Secret scan

`secrets_scan.py` (`records/02_scripts.md`) checked these files for tokens, keys, bearer strings,
password and secret assignments, long hex or base64 blobs, private keys, and absolute user paths:
- `.claude/settings.json`;
- `~/.claude/settings.json`;
- `CLAUDE.md` and `AGENTS.md`;
- both memory files.

| File | Secret-shaped lines | Machine-specific paths |
|---|---|---|
| `.claude/settings.json` | **none** | **L4, L10, L20** |
| `~/.claude/settings.json` | none | none |
| `CLAUDE.md`, `AGENTS.md` | none | none |
| memory (old slug), both files | none | none |

`~/.claude/.credentials.json` exists. It is the login store, not a rule file, and it was not opened.

## 5. Saved memory

The memory folder's name is derived from the repository path, so the repo's move to
`source/repos/` started an empty one:

| Folder (under `~/.claude/projects/`) | Contents | Loaded at launch? |
|---|---|---|
| `c--Users-admin-source-repos-youtube-media-downloader/memory/` (current path) | **empty**: no `MEMORY.md` | nothing to load |
| `c--Users-admin-repo-youtube-media-downloader/memory/` (old path) | `MEMORY.md` (1 line); `refactor-plan-progress.md` (90 lines, 6,208 chars, written 2026-06-11) | **No.** Reachable only because the committed `additionalDirectories` lists it; a session can read it if it chooses |

`refactor-plan-progress.md` describes the state of the code on 2026-06-11. Since then:
- the test matrix and the dependencies changed;
- `v0.2.1` and the alpha tag came out;
- the allowlist was fixed;
- the link `[[repo-conventions]]` points at a memory that doesn't exist.

Details are in `02` S9. Nothing in the note is a rule that the guides or the code don't already
record. It is status that has gone stale.

**Contradictions with the written git rule or the practice:** none in memory. The relevant
contradiction is the harness's built-in git default (`04` §4).

## 6. Session mode and self-edits

This audit ran in **auto mode**, where a classifier judges each action. The brief warns that "a
permission classifier may refuse to write the agent's own permissions until the owner asks for it
in words". So Phase B's prompt must say it in words. For example: "write the deny rules and the
git-guard hook into `.claude/settings.json`". The docs also say edits to `hooks` and `permissions`
in a settings file are picked up mid-session by the file watcher. **The guard therefore starts
judging the session's own commands the moment the file is saved on the branch.** Phase B saves
the file only after the session has switched to its branch, in a separate command.

## 7. What the cleanup should leave (Phase B, D11)

The committed file should hold only what every clone needs:
- the gate commands in both shells: pytest, ruff, mypy and `node --test .claude/hooks/`, plus
  `scripts/check_guides.py` once C6 lands;
- the setup command `pip install -e ".[dev]"`;
- the deny rules;
- the hook.

Personal rules go to an untracked `.claude/settings.local.json`. When Claude Code creates that
file, it adds it to the user's global git excludes. A hand-made one needs ignoring, and adding it to
`.gitignore` would trigger a full ruff run (the planner classifies `.gitignore` as `lint-all`).
Prefer letting Claude Code create the file, or use the global excludes.
