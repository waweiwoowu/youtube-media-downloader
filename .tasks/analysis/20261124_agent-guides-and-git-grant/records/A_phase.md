# Record A — Phase A: the grant and the design index

**Date:** 2026-11-24
**Branch:** `docs/agent-git-grant`, from `main` at `8e3da11` (level with `origin/main` after
`git fetch --prune origin`; clean tree)
**Plan:** `08_implementation_plan.md`, Phase A (PR 1)
**Session permission:** the owner's prompt allowed creating a new branch and committing on it. The
`06` §6 grant text was not pasted under the prompt, and pushing was not mentioned. The branch is
therefore **not pushed**; the owner pushes it and opens the PR (see "Hand-over").

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| A1 | `7236e5b` | `docs(agents): put the standing git grant in §12` | `AGENTS.md` |
| A2 | `f19db2f` | `docs(claude): import AGENTS.md and defer git rules to §12` | `CLAUDE.md` |
| A3 | `2daa11d` | `docs(contributing): point session git rules to AGENTS.md §12` | `docs/contributing.md` |
| A4 | `f6e8daf` | `docs(analysis): add the design index with a status column` | `.tasks/analysis/README.md`, `AGENTS.md`, `CLAUDE.md` |
| A5 | `a25bc2b` | `docs(analysis): record Phase A` | this file, `.tasks/analysis/README.md` |
| A5′ | `fcc0e74` | `docs(analysis): fill in the Phase A record's changed paths` | this file: A5 was committed with a placeholder in "Changed paths" |
| A5″ | (follows A5′) | `docs(analysis): keep the Phase A record free of unresolved anchors` | this file: it quoted four known false-positive anchors in matchable form |

What each one did:
- **A1.** §12 is the `06` §6 draft, word for word, as D3–D5 accepted it. The old §12 bullets that
  copied §4 (public API), §5 (403 order) and §11 (changelog) were dropped; those rules are unchanged
  in their homes. The generated-artifacts bullet is now a never-list item. "Don't silently diverge
  from a `.tasks/` plan" stays. The heading `## §12 — Working Agreements` is unchanged.
- **A2.** `@AGENTS.md` under the title (D2). In "Source of truth", "Read it before non-trivial
  changes — it overrides …" became "imported above; it overrides …". "Git workflow for file
  changes" became "Working in a session", with bullets 1–3 of the `06` §2.2 draft, word for word.
  Its generated-artifacts sentence is covered by the §12 never-list. The rest of `CLAUDE.md` waits
  for C2.
- **A3.** The first "Conventions" bullet ("Don't commit or push unless asked …") became a link to
  `AGENTS.md` §12 (`../AGENTS.md#12--working-agreements`).
- **A4.** `.tasks/analysis/README.md` is the `06` §3.2 draft, word for word. Its facts were re-read
  from git first: PR #1 (`962bd48`) is tagged `v0.2.0`; PR #6 (`22b6fce`, 2026-09-16) is tagged
  `v0.3.0-alpha.1`; PR #11 (`f18e56d`, 2026-11-14) has no later tag. The "Phase 4 deferred" and "R1
  built" claims were read from those folders' plan and overview files. The two-folder lists in
  `AGENTS.md` §1 and `CLAUDE.md` "Source of truth" are now one pointer each to the index (fixes drift
  S2). The citations of specific design files in `AGENTS.md` §5 were left alone; they are rationale
  links, not folder lists.

## Deviations from the plan

1. **The guard bullet is deferred to Phase B.** The `06` §2.2 draft has a fourth "Working in a
   session" bullet: "A guard (`.claude/hooks/git-guard.mjs`) blocks the owner's git actions …". That
   file doesn't exist until B1, and a launch-loaded guide must not describe a guard that isn't
   there. **Phase B adds it to `CLAUDE.md`, word for word, in the commit that registers the hook
   (B2).** That puts `CLAUDE.md` in Phase B's file list.
2. **The grant is larger than estimated.** `06` §6 estimated "about 2,700 characters". As landed,
   §12 is 3,626 characters (heading included). The launch set grew by 2,171 characters in Phase A.
   To reach the D1 target of ≤ 12,500 characters, Phase C must now cut 11,141 characters instead of
   8,970. The target stands. If it is missed, the C5 record says so and the owner decides (D1).
3. **No push, no PR.** See "Session permission" above.

## Gate

All checks read the git blobs (LF), not the CRLF working tree. The scripts are
`records/02_scripts.md`'s `citations.py` and `inventory.py`, extracted word for word, plus a
Phase A check written for this gate (summarised below; it ran from the session scratchpad and is not
committed).

### Citations (`citations.py`, before = `main` `8e3da11`, after = A4 `f6e8daf`)

| | Before | After |
|---|---|---|
| `AGENTS.md §N` citations (all resolve) | 61 in 15 files | 63 in 16 files |
| Unresolved `§N` citations | 0 | **0** |
| Cross-file anchors checked / unresolved | 58 / 19 | 59 / 19 |
| Same-file anchors checked / unresolved | 77 / 3 | 77 / 3 |

- The one new anchor, `docs/contributing.md` → `../AGENTS.md#12--working-agreements`, resolves.
- **No new unresolved anchor.** The 19 + 3 are the same entries before and after. They are:
  - GitHub line anchors (`#L14`, `#L8`) on links to the root README and changelog, in older design
    folders;
  - the trailing period that the script's pattern takes into the `continuous-integration` fragment
    of a comment in `ci.yml`;
  - placeholders quoted in this folder (a `fragment` example, `#frag`, `#…`).

  This record names them without the `<file>.md#<fragment>` form, so it adds none of its own.
- The +2 `§N` citations: the old §12 cited §4, §5 and §11, and the new one cites §10 and §11 (−1).
  `CLAUDE.md` cites §12 twice and `docs/contributing.md` once (+3).
- The four relative links in `.tasks/analysis/README.md` point at tracked `00_overview.md` files.

### Word-for-word and never-list check

```
[OK] AGENTS.md §12 == 06 §6 draft (3626 chars)
[OK] CLAUDE.md 'Working in a session' == 06 §2.2 bullets 1-3 (3 of 4 draft bullets; deferred: ['.claude/hooks/git-guard.mjs'])
[OK] CLAUDE.md imports @AGENTS.md under the title
[OK] CLAUDE.md no longer has 'Git workflow for file changes'
[OK] .tasks/analysis/README.md == 06 §3.2 draft (lines differing: 0, all in this folder's row)
[OK] §12 has: commit to / merge into / push main
[OK] §12 has: tags
[OK] §12 has: GitHub release (D3)
[OK] §12 has: .exe build (D3)
[OK] §12 has: merge a PR
[OK] §12 has: force-push / rewrite pushed
[OK] §12 has: skip hooks
[OK] §12 has: delete remote branch
[OK] §12 has: repo/Actions/Dependabot settings (D3)
[OK] §12 has: secrets, ffmpeg.exe, artifacts (D3)
[OK] §12 has: overrides the harness default
[OK] §12 has: D4 umbrella + --no-ff
[OK] §12 has: D5 types
GATE PASS
```

(Before A5 the index matched the draft exactly. A5 then changes only this folder's row.)

**The grant, read once more against D3's never-list.** It has every item of the brief's list (`main`,
tags, PR merges, force-push and rewriting pushed commits, `--no-verify`, remote branch deletion) and
each of D3's additions (`.exe` publishing, GitHub releases, repository/Actions/Dependabot settings,
secrets, `ffmpeg.exe`, generated artifacts). Its first sentence says it is the permission the harness
waits for. D4 (umbrella plus `--no-ff` sub-branches) and D5 (the seven types) are in step 3. Nothing
in it allows an action on `main`, a tag, a release or a setting.

### Sizes and bullet counts (blobs)

| File | Rev | Lines | Chars | Bullets |
|---|---|---|---|---|
| `AGENTS.md` | `main` | 240 | 13,801 | 37 |
| `AGENTS.md` | A4 | 290 | 16,384 | 56 |
| `CLAUDE.md` | `main` | 130 | 7,669 | 19 |
| `CLAUDE.md` | A4 | 124 | 7,257 | 22 |
| **Launch set** | `main` | | **21,470** | |
| **Launch set** | A4 | | **23,641** | |

- The `main` figures match `records/01_measurements.md`.
- `AGENTS.md`: 37 − 6 + 25 = 56. The old §12 had 6 bullets. The grant has 25: 9 never-list items,
  3 under step 2, 3 under step 5, 4 under step 7, 5 description parts and the closing "don't
  silently diverge" rule. Two of the old six live on inside those 25: artifacts (a never-list item)
  and divergence (the closing rule). The other four were copies of §4, §5, §11 and the old branch
  advice. A4 changed no bullets.
- `CLAUDE.md`: 19 + 3 = 22, the "Working in a session" bullets. The old git section's two items were
  numbered, not bulleted, so the counter didn't count them.

### Changed paths

`git diff --name-status origin/main...HEAD` after A5. These are the five paths the plan names, and
no others:

```
A	.tasks/analysis/20261124_agent-guides-and-git-grant/records/A_phase.md
A	.tasks/analysis/README.md
M	AGENTS.md
M	CLAUDE.md
M	docs/contributing.md
```

## Not verified here

- **Token counts.** `/context all` after the merge is the owner's (Phase D, step 4). The import
  should count `AGENTS.md` once even with `instructionFiles: claude-md-and-agents-md` set (the docs:
  an import "never makes Claude read `AGENTS.md` twice"). Watch for it appearing twice.
- **Whether sessions follow the grant over the harness default.** That shows only in the first
  sessions after the merge ("What to watch" in `08`).
- **CI.** None: a docs-only change starts no run (`06` §9).

## Hand-over

PR 1, title `docs: give agent sessions a standing git grant (AGENTS.md §12)`. The owner pushes the
branch, opens the PR with the description the session printed, and merges it **with a merge
commit**. Exit: `git branch --merged origin/main` lists `docs/agent-git-grant`. Phase B's prompt
must then ask, in words, to "write the deny rules and the git-guard hook into
`.claude/settings.json`".
