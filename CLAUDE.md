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
- The deny rules in `.claude/settings.json`, and a guard on the owner's PC, block the owner's git
  actions. A block is a reason to stop and ask, never to rephrase the command.

## Environment notes (the development machine)
- Windows 11. The Bash tool is Git Bash (POSIX; paths look like `/c/Users/...`). The PowerShell
  tool is Windows PowerShell 5.1: no `&&`, so chain with `; if ($?) { ... }`.
- Run Python tools through the venv: `.venv\Scripts\python.exe -m pytest` (likewise `ruff`, `mypy`).
- Write a commit message to a file and run `git commit -F <file>`: quoting and here-strings differ
  between the two shells.
- `gh` is at `C:\Program Files\GitHub CLI\gh.exe` (on PATH in both shells).
- `core.autocrlf=true`: the working tree is CRLF and the blobs are LF. Measure sizes and line
  endings on the blob (`git show HEAD:<file>`), not on the working tree.
