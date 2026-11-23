# Agent guides and the standing git grant: Phase 1 audit and plan

**Date:** 2026-11-24
**Author:** engineering analysis pass (Claude)
**Branch:** analyzed on `main` (clean, `e18de06`, level with `origin/main`)
**Scope:** What agent sessions load as instructions (`CLAUDE.md`, `AGENTS.md`, settings, memory), the
git practice they work under, and the GitHub platform around it. This plan has two goals. The first
is guides that are **shorter, truer, and loaded only where they are needed**. The second is a
**written, bounded grant** that lets a session branch, commit and push its own work. Neither may
lose a rule or change runtime code.
**Status:** **Phase 1 (audit) complete. Decisions accepted on 2026-11-24** ("accept the
recommendations"), with D1 corrected to the measured token ratio (`07`). The owner's `/context all`
and `/doctor prompt-audit` are recorded in `records/03_prompt_audit.md`. **Next: Phase A**, on the
owner's prompt. Until then no code, guide, setting, branch or platform setting has been changed.
**Verified against:** Claude Code 2.1.317 (docs at code.claude.com read on 2026-11-24), git 2.51.2,
gh 2.103.3, Node 24.22.2, Python 3.14.2, and the GitHub API on 2026-11-24.

---

## How to read this

| File | What it covers |
|---|---|
| `00_overview.md` | This page: findings ranked, the target, the decisions, the plan |
| `01_inventory_and_loading.md` | Every guide-like file, its size and when it loads; the loading rules confirmed against the docs; the always-loaded text by class |
| `02_drift_and_contradictions.md` | Every dated or version-bearing statement checked; stale statements; contradictions between guides |
| `03_copies_and_citations.md` | The same rule in several files; every citation of a guide by section number or anchor (the interface that must not move) |
| `04_git_and_platform.md` | The git habit measured; GitHub settings; CI triggers; written rule against practice |
| `05_agent_configuration_and_memory.md` | Allow, ask and deny rules, hooks, tracked config, the secret scan, saved memory |
| `06_target_design.md` | The target (Phase 2), adapted to this repo: drafts of the grant, `CLAUDE.md`, status page, design index, enforcement |
| `07_decisions.md` | Each decision the owner must take, with options and a recommendation |
| `08_implementation_plan.md` | Phases 3–4: one pull request or umbrella sub-branch per phase, checks, exit criteria |
| `records/01_measurements.md` | Raw outputs of every measurement, with the commands |
| `records/02_scripts.md` | The measurement scripts, word for word, to measure again in Phase 4 |
| `records/03_prompt_audit.md` | The owner's `/context all` and `/doctor prompt-audit` output, mapped to the plan; the audit's unapplied patch |

---

## Findings, ranked

1. **A third of the launch set is a copy, and the canonical guide loads only on this machine.**
   The repo's always-loaded text is 21,470 characters: `CLAUDE.md` 7,669 and `AGENTS.md` 13,801.
   `/context all` counts them as **8.9k tokens** (3.2k + 5.7k), 21.7% of the 41.1k that load at
   launch. Every content unit of `CLAUDE.md` restates `AGENTS.md`, which is 7,338 characters or 34%
   of the set (`03` §1). `AGENTS.md` loads at all only because this machine's `~/.claude/settings.json`
   sets `instructionFiles: claude-md-and-agents-md`. That key is ignored in project files, and
   cloud sessions don't read user settings. By default, a repo with a `CLAUDE.md` gets only
   `CLAUDE.md`. Its "Read it [AGENTS.md] before non-trivial changes" is the words-only pointer the
   docs warn about: "Claude sees `AGENTS.md` only if it decides to open the file" (`01` §1).
2. **The written git rule says "only when asked", but sessions already branch, commit and push.**
   "Don't commit or push unless asked" is written in three places. In practice, 26 of the 40
   commits since 2026-06-03 carry an agent `Co-Authored-By` trailer. All 12 PRs reached `main` as
   merge commits from topic branches, with no direct commit to `main` since the first one. All 40
   commits use Conventional Commits. Sessions therefore do the work, but on per-prompt permission.
   A grant would also close these gaps:
   - 14 agent-era commits without a trailer;
   - two branch prefixes in use (`hotfix/`, `release/`) that the written list lacks;
   - no umbrella practice;
   - stale branches;
   - the harness's own default ("commit or push only when the user asks"), which the grant must
     override in plain words (`04` §4).
3. **Nothing enforces the owner's git actions.** There are no deny rules and no hooks. The repo is
   private on GitHub Free, where branch protection and rulesets answer HTTP 403. Squash and rebase
   merges are enabled, and delete-on-merge is off. Only instructions stand between a session and
   `git push origin main` (`04` §2, `05` §1).
4. **Status lives in the guides and has already drifted.** `AGENTS.md` §11 says "Current release:
   `0.2.1`". That is the last stable release, but it misses the following, all recorded nowhere:
   - `v0.3.0-alpha.1` was tagged on 2026-09-16 (the merge of PR #6);
   - it has no GitHub release and no changelog section;
   - `pyproject.toml` and `ytmd.__version__` still say `0.2.1`, both at that tag and on `main`.

   Other drift of the same kind:
   - the guides list 2 of the 3 design folders;
   - the status line of `20260603_refactor-and-restructure/00_overview.md` still says "Analysis
     only" although the refactor shipped in `v0.2.0`;
   - the saved memory still describes a 3.9–3.13 test matrix and the `pydub` dependency (`02`).
5. **The guides describe the code at length.** By character count, the always-loaded text is:
   - rules: 53%;
   - descriptions of the code: 27%;
   - procedures: 12%;
   - history: 4%;
   - status: under 1%;
   - headings: 4%.

   Most of the descriptions and procedures already exist in `docs/`. Since 2026-06-03 the two files
   grew by 54% (14,107 → 21,690 bytes). Of the last 7 PRs, 5 added text to the guides, and 3 of
   those to both files (`01` §4–5).
6. **The committed agent config is machine-specific.** `.claude/settings.json` (tracked) has 14 allow
   rules, no deny or ask rules, and no hooks. Lines 4, 10 and 20 hold absolute paths of this machine:
   another project's folder, and the memory folder of the repo's old location (`05` §1). No setting
   or memory file holds anything secret-shaped.
7. **Smaller drift.**
   - `CLAUDE.md` says `pip install -U yt-dlp`, but every other page says `"yt-dlp[default]"`.
   - `AGENTS.md` §10 says pre-commit "runs them on commit", but the hook isn't installed here.
   - Both guides call the `.bat` files "one-line" wrappers, but they are 26–64 lines (with no app
     logic).
   - The memory of the old repo path is stale and is reachable only through a committed
     `additionalDirectories` entry (`02`, `05` §5).
   - Found by the owner's `/doctor prompt-audit`:
     - pressure language ("this is mandatory, not optional") on a rule already bold and stated three
       times;
     - "Additive since:" phrased relative to an older API;
     - the `requirements.txt` rule worded differently in the two guides.

     These are `02` S13–S15, handled in C5 (`records/03_prompt_audit.md`).

Constraints found:
- `AGENTS.md` §3, §4, §5 and §11 are cited from other files, and §4, §5 and §11 also from inside the
  guide. The numbers stay.
- Code comments cite the design-folder paths: `pyproject.toml:5`, `src/ytmd/__init__.py:7`,
  `src/ytmd/launcher.py:11`, `src/ytmd/resilience/clients.yaml:9` and
  `src/ytmd/resilience/engine_state.py:8`. The folders keep their paths.
- A docs-only change starts no CI run, so a local check is its only gate (`03` §3, `04` §3).

---

## The target in one paragraph

`AGENTS.md` is the canonical, cross-tool guide. It keeps sections §1–§12 with their numbers, and
holds only cross-cutting rules, each written as one bold sentence, its check, and one line of why.
§12 holds the standing grant. `CLAUDE.md` shrinks to `@AGENTS.md`, the session protocol, and the
Windows and harness notes (about 35 lines). The rules for one area (the 403 resilience and engine
updater, the GUI, the tests, CI) load only when a file in that area is touched. Status goes to one
short page (`docs/status.md`). Design-folder status goes to one index with a status column
(`.tasks/analysis/README.md`). Procedures go to the `docs/` pages that already hold most of them.
A guard hook and deny rules stop the owner's git actions; neither is a security boundary, and the
reviewer has the last word. A local check confirms that every cited `§N` and every anchor resolves,
and that no area guide exceeds the size cap. Expected result: about 21,500 characters (8.9k tokens)
at launch drop to 12,500 or fewer (≤ 5,200 tokens), with the grant added (`06`).

---

## Decisions (all accepted on 2026-11-24; details and options in `07`)

| # | Decision | Accepted option | Needed before |
|---|---|---|---|
| D1 | Token budget for the launch set | **Corrected:** ≤ 5,200 tokens as `/context all` reports it (= 12,500 chars at the measured 2.41 chars/token; before: 8.9k). The first figure, 3,500, came from an estimate | Phase C |
| D2 | Canonical root file and how it loads | `AGENTS.md` canonical; `CLAUDE.md` starts with `@AGENTS.md` | Phase A |
| D3 | Adopt the standing grant and its never-list | Adopt the draft in `06` §6 | Phase A |
| D4 | Branch shape for phased plans | Umbrella + one sub-branch per phase, merged `--no-ff` | Phase A |
| D5 | Branch type list | `feat fix refactor docs chore ci release` | Phase A |
| D6 | Guard language and where its tests run | The brief's Node guard, adapted; `node --test` in the local gate | Phase B |
| D7 | Where per-area rules live | Path-scoped `.claude/rules/<area>.md` (alternative: nested `AGENTS.md` + shim) | Phase C |
| D8 | Status page | `docs/status.md`; no status in any guide | Phase C |
| D9 | Design index | `.tasks/analysis/README.md` with a status column; folder paths unchanged | Phase A |
| D10 | Guide check | `scripts/check_guides.py` (stdlib), local gate + pre-commit hook, not in CI | Phase C |
| D11 | Committed `.claude/settings.json` | Drop the machine-specific rules; add deny rules and the guard | Phase B |
| D12 | Stale memory of the old repo path | Drop the committed pointer; the owner decides whether to delete the folder | Any time |
| D13 | Owner-only platform cleanup | Merge commits only, delete-on-merge on, delete merged branches | Any time |
| D14 | A `v0.3.0` release during the plan | Land the status page (C1) first; reconcile the alpha tag on that page | Phase C |
| D15 | A release runbook | `docs/releasing.md`, short, owner steps marked | Phase C |
| D16 | The `.bat` rule's wording | "Only find the venv and run one Python entry point" | Phase C |

---

## The plan (details in `08`)

| Phase | Shape | What | CI |
|---|---|---|---|
| A | PR 1, alone, first | The grant in `AGENTS.md` §12; `CLAUDE.md` imports `AGENTS.md`; contradicting git lines removed; the design index | none (docs only) |
| B | PR 2 | `.claude/hooks/git-guard.mjs` + tests; deny rules and hook in `.claude/settings.json`; machine-specific rules out; changelog | none (`.claude/**`, `*.md`) |
| C | Umbrella PR 3, sub-branches C1–C6 | C1 status page · C2 `CLAUDE.md` skeleton + extraction audit · C3 root-guide moves · C4 area guides (shape, then tightening) · C5 root-guide tightening · C6 guide check + gate | one run (ruff on the check script) |
| D | On the umbrella, then after merge | Citations and anchors by script; audits balance; dry reads; guard live tries; `/context all` before/after; `/doctor prompt-audit` | — |

A large-doc split (step 7 in the brief) is **not needed**. The largest page in `docs/` is
`docs/architecture.md` at 13,564 characters, and no runbook cites a doc that would split.
`CHANGELOG.md` (20,972) is larger, but it is history and is never split.

---

## Not verified in this phase

- **Measured by the owner afterwards:** token counts (`/context all`) and `/doctor prompt-audit`, in
  `records/03_prompt_audit.md`. Elsewhere in this folder, sizes are characters (code points, from
  the stored LF blobs).
- **Hook argument expansion.** The docs show `${CLAUDE_PROJECT_DIR}` in a hook's `command`, not in
  its `args`.
- **Workspace trust for hooks.** Whether hooks in a committed `.claude/settings.json` wait for trust.
  The docs say deny and ask rules apply at once and allow rules wait.
- **Nested `AGENTS.md` loading.** The docs imply that a nested `AGENTS.md` is not read in the default
  mode when a root `CLAUDE.md` exists. To test in Phase D if D7 picks nested files.
- **HTML comments in `AGENTS.md`.** The docs say block HTML comments are stripped from `CLAUDE.md`,
  but don't say whether that applies to an `AGENTS.md` read through the setting.
- **Wheel contents (only if D7 picks nested files).** Whether hatchling would ship nested guides
  under `src/ytmd/` in the wheel.

## The owner's next steps

1. ~~Run `/context all` and `/doctor prompt-audit`.~~ Done 2026-11-24 (`records/03_prompt_audit.md`).
2. ~~Answer the decisions.~~ Done 2026-11-24: all recommendations accepted. Confirm or change the
   corrected D1 budget (≤ 5,200 tokens).
3. Get this folder onto `main` before Phase A. A Phase A session starts from `main` (grant step 2),
   and the plan file has to be there. The folder is on `docs/agent-guides-audit` (`015cd7d`, not
   pushed), with the decision updates as a second commit. Push, open the PR and merge it; it is
   docs only and starts no CI run.
4. Prompt the next session with `proceed with Phase A in
   .tasks/analysis/20261124_agent-guides-and-git-grant/08_implementation_plan.md`. Paste the grant
   text from `06` §6 under that prompt: until Phase A merges, the prompt is the only place the
   grant exists.
