# Record C6 — Phase C6: the guide check

**Date:** 2026-11-25
**Branch:** `docs/agent-guides-restructure-c6-guide-check`, from the umbrella
`docs/agent-guides-restructure` at `a248b65` (the C5 merge). Before branching:
`git fetch --prune origin`. The session was on the umbrella with phases left, so it stayed. The
umbrella was level with `origin/docs/agent-guides-restructure`, and `origin/main` was still
`bdc327f`, so there was nothing to merge in.
**Plan:** `08_implementation_plan.md`, Phase C, C6; the check's scope: decision D10 (`07`).
**Session permission:** the standing grant in `AGENTS.md` §12.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| C6.1 | `797c09c` | `feat(tools): add a guide check for citations, links and sizes` | `scripts/check_guides.py`, `CHANGELOG.md` |
| C6.2 | `0cb5a0a` | `docs(agents): add the guide check to the gate` | `AGENTS.md`, `docs/contributing.md`, `docs/status.md` |
| C6.3 | `d4e314e` | `chore(pre-commit): run the guide check on Markdown changes` | `.pre-commit-config.yaml`, `docs/contributing.md` |
| C6.4 | (this commit) | `docs(analysis): record C6` | this file, `.tasks/analysis/README.md` |

C6.1 is the only code change of Phase C. Its `CHANGELOG.md` entry is under `[Unreleased]` →
`### Added`. C6.2 also lists the check in `docs/status.md`'s Gates, which named every local gate and
would otherwise have been incomplete. C6.3 updates the Pre-commit section of `docs/contributing.md`,
which said the hooks run "ruff + mypy" only. The sub-branch is merged into the umbrella with
`git merge --no-ff` after C6.4.

## What the check does

`scripts/check_guides.py` uses the standard library only and reads `git ls-files` of `--root`
(default: its own checkout). Text is read with CRLF folded to LF, so sizes match the blobs.

| Check | Fails on | Only a note |
|---|---|---|
| Section citations | `AGENTS.md §N` or `CLAUDE.md §N` in any tracked text file, or a bare `§N` inside `AGENTS.md` or `.claude/rules/`, with no `## §N` heading in that guide | the same, in a dated design folder or a released `CHANGELOG.md` section |
| Links and anchors | a relative link (inline, image, reference-style) in a `.md` file, outside code fences and code spans, that reaches no tracked file or folder, or a `.md` target with no heading for its `#fragment`; a code span that is exactly a Markdown path with a `#fragment`, checked the same way | the same, in history |
| Area guides | a `.claude/rules/*.md` file of 30,000 characters or more | — |
| Launch set | never | `CLAUDE.md` + `AGENTS.md` against 12,500 characters (D1), reported on every run |

- Heading ids follow GitHub's rules: lowercase, with punctuation and symbols dropped and spaces made
  hyphens, and `-1`, `-2` added to a repeated id. Explicit `<a id>` / `<a name>` anchors also count.
- A fragment on a non-Markdown target (`foo.py#L12`) isn't checked, because that's GitHub's line
  anchor, not a heading.
- Exit codes: 0 when nothing fails; 1 on any failure; 2 when `--root` isn't a git checkout.
- Notes print as one count per file. `--verbose` lists each one.

**Readings of D10:**
1. **The size check fails only on an area guide,** as D10 says. The C5 record suggested that the
   check should take whatever launch-set budget the owner settles on. D10 is the accepted decision,
   and it doesn't fail on the launch set, so the check reports that size without failing. The budget
   is still the owner's decision from C5. If the owner wants it enforced, it's one constant
   (`LAUNCH_BUDGET`) and one line.
2. **"Every relative link"** is read as Markdown links in `.md` files, plus code spans that name a
   Markdown file and heading: that is how `AGENTS.md` and the rules files cite pages. Plain-text
   paths and links in other files aren't checked. For example, the comment at `ci.yml:6` ends
   with the contributing page's CI anchor followed by a full stop, and isn't checked.
3. **History is every dated folder,** this design's own folder included, because its text and
   records are written once. The notes on the umbrella are all line links to files the 2026-06
   refactor removed, placeholders for a file and fragment, and two code spans in
   `records/A_phase.md` that quote a link's relative form.

## Gate

| Check | Result |
|---|---|
| The check on the umbrella (C6.3's tree) | **exit 0**: 125 files, 148 section citations, 406 links and anchors; 0 failures, 87 notes in 7 dated files |
| A scratch clone, `--root`, with one link to a missing page, one link to a missing heading, a citation of `AGENTS.md` section 13 in `docs/index.md`, and of section 99 in a dated folder | **exit 1**: three failures, one for each planted error outside history; the dated one is a note |
| The clone, with a tracked `.claude/rules/big.md` of 30,006 characters | **exit 1**: "an area guide must stay under 30,000" |
| `--root C:\Windows` | **exit 2**: "is not a git checkout" |
| `ruff check scripts/check_guides.py` | pass; `mypy --strict` on it also passes |
| `ruff check .`, `mypy src`, `pytest -q`, `node --test ".claude/hooks/*.test.mjs"` | pass; 172 passed; 205 passed |
| `.pre-commit-config.yaml` | parses; the hook's `files: \.md$` matches `AGENTS.md` and not `src/ytmd/cli.py`; its command, `python scripts/check_guides.py`, exits 0 |

**Against the C1–C5 citation script:** it counted 160 `AGENTS.md §N` citations, and this check
counts 148. The 12 are `AGENTS.md`'s own `## §N` headings, which the scratch script counted as
citations; every real citation appears in both lists (compared line by line). The check also
caught an error of this phase's own: the first `CHANGELOG.md` entry wrote a placeholder Markdown
path with a fragment as a code span, and the check failed it. The entry was reworded, and the
unpushed commit amended.

**CI:** `ci_plan.py` classes `scripts/check_guides.py` `lint` and the other C6 files `none`, so
the umbrella PR starts one run: ruff on the script, as the plan expects.

## Sizes

| | After C5 | After C6 |
|---|---|---|
| `AGENTS.md` | 12,436 | 12,578 (+142: the Guides gate line) |
| Launch set | 13,977 | **14,119** (budget 12,500; 1,619 over) |
| Area guides | 3,272–6,199 | unchanged |

The C5 budget question stands. The gate line was asked for by `06` §2.1 and the plan.

## Not verified here

- **The hook under pre-commit itself:** pre-commit isn't installed on this machine (`02` S5), and
  installing it is the owner's (D10). The config was checked by parsing it, and its command was run
  directly.
- **Python 3.10:** only 3.14 is installed. The script uses no syntax or library newer than 3.10
  (annotations are postponed by `from __future__ import annotations`), and ruff targets `py310`.
- **No unit tests for the script.** The plan's gate is the scratch-clone run. A test under `tests/`
  that runs `scripts/` would read a file outside `src/` and `tests/`, so it would need a
  `TEST_INPUTS` entry, which means a CI change and a full run. If the owner wants tests, that's a
  follow-up.

## Next

Phase D on the umbrella: steps 1–3 (the check exits 0, the audits balance, sizes on the blobs) go
into `records/D_verification.md`. Then the umbrella hand-over: title
`docs: shorter agent guides, loaded where they are needed`, with the size table and Phase D's owner
steps (4–7) as "what is left".
