# 07 — Decisions for the owner

**Answered 2026-11-24: "accept the recommendations".** Every decision below, D1–D16, takes its
recommended option. One correction needs the owner's confirmation:

- **D1, corrected.** Its recommendation joined two numbers, "≤ 3,500 tokens" and "about 12,500
  characters". The owner's `/context all` (`records/03_prompt_audit.md`) measured 2.41 characters
  per token, so those two numbers no longer agree:
  - 3,500 tokens is about 8,400 characters, which can't hold the grant plus the cross-cutting rules
    without cutting rules;
  - 12,500 characters is about 5,200 tokens.

  The plan keeps the character target that `06` §10 is built on. **The budget is ≤ 5,200 tokens.**
  The record says so, and the owner can still name another number.

Decisions are grouped by the phase that needs them.

---

## Needed before Phase A

### D2 — Which root file is canonical, and how does it load?
- **A (recommended):** `AGENTS.md` is canonical, and `CLAUDE.md` starts with `@AGENTS.md`. The
  guide then loads in every session: on this machine, in cloud sessions, and on other machines. The
  docs say an imported `AGENTS.md` "never makes Claude read `AGENTS.md` twice", whatever the
  user setting. The user setting `claude-md-and-agents-md` can stay; it no longer matters for this
  repo.
- B: rely on the user setting, as today. The canonical guide stays missing in cloud sessions and on
  any other machine.
- C: delete `CLAUDE.md` and let Claude read `AGENTS.md` natively. That loses the place for the
  session protocol and harness notes the brief asks for.

### D3 — Adopt the standing grant (`06` §6)?
- **Recommended: adopt as drafted.** For this repo, the draft adds the following to the brief's
  never-list:
  - publishing a `.exe` build;
  - editing or deleting a GitHub release;
  - changing a repository, Actions or Dependabot setting;
  - committing `ffmpeg.exe` or generated artifacts.

  It says outright that it is the owner's standing ask, which overrides the harness's built-in
  "commit only when asked" (`04` §4).
- Variant: grant everything except pushing, so the owner pushes. That costs a manual push for every
  PR.

### D4 — Branch shape for a phased plan
- **A (recommended):** one umbrella `<type>/<name>`, plus one sub-branch per phase merged into it
  with `git merge --no-ff`, and one PR for the umbrella. This is new to this repo, which so far has
  landed phases as linear commits on one branch (#1, #6). It keeps each phase reviewable and
  revertable inside one PR. Its first use is Phase C here.
- B: keep today's practice, one branch with a commit or more per phase.
- C: one PR per phase. That means more PRs, but docs-only PRs cost no CI.

### D5 — Branch types
- **Recommended:** `feat fix refactor docs chore ci release`. This adds `ci` and `release`, which
  practice already needed, and folds `hotfix` into `fix`, because `fix/v0.2.1-…` says the same
  thing. The name format stays `<type>/<kebab-name>`.
- Alternative: keep the five written types and use `chore/` for CI and releases, as PR #12 did.

### D9 — The design index
- **Recommended:** `.tasks/analysis/README.md`, with a status column (draft in `06` §3.2), as the
  one place a design folder's status is kept. Folder paths stay unchanged, because code comments in
  five files cite them. The guides link to the index instead of listing folders.
- Alternative: a `design/` folder as in the brief. That would mean moving 24 files, against the code
  comments and the "history keeps its paths" rule. Not recommended.

---

## Needed before Phase B

### D6 — Guard language, and where its tests run
- **A (recommended):** the brief's Node `git-guard.mjs` with the adaptations G1–G5 from `06` §8.3.
  Tests run with `node --test .claude/hooks/` in the local gate. CI is untouched: the planner
  classifies `.claude/*` as `none`, and the workflow negates `.claude/**`. Node 24 is installed here,
  and the same guard can serve every repo of the owner's.
- B: a Python port (`.claude/hooks/git_guard.py`) with pytest tests in `tests/unit/`. The guard
  file would need registering in `TEST_INPUTS` so that a change to it alone runs pytest. That gains
  CI coverage at the cost of a port and one more planner rule.

### D11 — The committed `.claude/settings.json`
- **Recommended:**
  - remove the machine-specific and one-off allow rules (L4–8, L10–12) and `additionalDirectories`
    (L19–21);
  - keep the gate and setup commands;
  - add the deny rules and the hook (`06` §8);
  - move any personal rule to an untracked `.claude/settings.local.json`.

  **The Phase B prompt must ask for the permission edit in words** (`05` §6).
- Alternative: leave the allow list as it is and only add deny rules and the hook.

---

## Needed before Phase C

### D1 — A token budget for the launch set
- **Accepted, as corrected (see the top of this page): at most 5,200 tokens for `CLAUDE.md` plus
  `AGENTS.md` (including any imports), as `/context all` reports them.** That is the 12,500-character
  target at the measured 2.41 characters per token. "Before" is 8.9k tokens (3.2k + 5.7k), so the
  target is a 42% cut. The first recommendation said 3,500 tokens; that figure came from an
  estimated ~3.6 characters per token, which the measurement disproved. If the target is missed,
  the record says so and the owner decides; no rule is cut to make the number.

### D7 — Where the per-area rules live
- **B (recommended):** path-scoped `.claude/rules/<area>.md` for resilience, gui, tests and ci
  (`06` §4). These load on the same trigger as a nested guide, in every instruction mode. They don't
  ship in the wheel and they start no CI run. They are Claude-only, but this repo is set up for no
  other agent tool.
- A: nested `AGENTS.md` plus a one-line `CLAUDE.md` shim in each folder. This is cross-tool, but it
  needs a wheel exclude in `pyproject.toml`, `none` rules in `ci_plan.py`, and re-negations in
  `ci.yml`: three config files and one full CI run.
- 0: no area guides now. Everything stays in the root guide at about 13,000 characters, to revisit
  once it passes 300 lines.

### D8 — The status page
- **Recommended:** `docs/status.md` (draft in `06` §3.1), linked from `CLAUDE.md` and
  `docs/index.md`. No guide holds status. Every fact on the page names where it was read, and the
  page carries a "Last checked" date.

### D10 — The guide check
- **Recommended:** `scripts/check_guides.py`, Python standard library only, run against
  `git ls-files -z`. It:
  - checks that every `<guide> §N` citation is a heading;
  - checks every relative link and `#fragment` by GitHub's slug rules (released changelog sections
    and dated design folders are listed, not failed);
  - fails on any area guide over 30,000 characters;
  - exits 1 on a failure.

  It goes in the gate in `AGENTS.md` §10, and in `.pre-commit-config.yaml` as a local hook on `*.md`
  files. It doesn't run in CI, because docs-only changes start no run. The owner may run
  `pre-commit install` on this machine (`02` S5).
- Alternative: the brief's Node checker. A Python repo with Python CI is better served by Python.

### D14 — A `v0.3.0` release during the plan?
- If a release is planned soon: land **C1 (the status page) first**, so the release edits one page
  instead of a guide.
- Either way, `v0.3.0-alpha.1` doesn't agree with the version files (`0.2.1`), and the changelog has
  no section for it. Reconciling that changes runtime version files, which are outside this plan.
  It is recorded on the status page as the owner's call.

### D15 — A release runbook
- **Recommended:** `docs/releasing.md` in C1, about 40 lines:
  1. bump `pyproject.toml` `version` and `ytmd.__version__`;
  2. cut the changelog section and its compare links;
  3. open a `release/vX.Y.Z` PR;
  4. then the owner's steps, marked as such: merge, tag, GitHub release, `.exe` build.

  The never-list hands these steps to the owner, so they should be written down where the owner can
  follow them.
- Alternative: no runbook; status only.

### D16 — The `.bat` rule's wording
- **Recommended:** "**The `.bat` files only find the venv and run one Python entry point;** all
  behavior lives in Python." That is true of all three files today, and "one-line" isn't. No `.bat`
  changes in this plan.
- Alternative: keep "one-line" and shorten the `.bat` files. That is a runtime change, outside this
  plan.

---

## Any time (the owner's own actions; outside the plan's branches)

### D12 — Stale memory under the repo's old path
- **Recommended:** D11 drops the committed `additionalDirectories` pointer. Then delete the old
  folder `~/.claude/projects/c--Users-admin-repo-youtube-media-downloader/` if you like. Nothing in
  it is a rule that the repo doesn't already record (`05` §5). Don't migrate it to the new path:
  stale status would come back at launch.

### D13 — Platform cleanup (platform settings and remote deletions are the owner's by the grant)
- **Recommended:**
  1. *Settings → General → Pull Requests:* turn off squash and rebase merges, so only merge commits
     remain. This enforces what practice and the grant already do.
  2. Turn on "Automatically delete head branches".
  3. Delete `origin/feat/auto-update-engine`, which #6 merged on 2026-09-16.
  4. Locally, delete `chore/ci-selective-checks`, `fix/audio-source-selection` and
     `feat/auto-update-engine`. All three are merged, and `git branch --merged origin/main` lists
     them.
