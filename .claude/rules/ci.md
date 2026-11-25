---
paths:
  - ".github/**/*"
---

# ci: rules

CI is one `check` job. The repository is private, so every Actions minute is billed, and each job
is rounded up to a whole minute. The job's first step, the planner, picks from the changed files
which of ruff, mypy and pytest to run. Read this before you edit a file under `.github/`.

## Map

| File | What it does |
|---|---|
| `.github/workflows/ci.yml` | The `check` job; the `paths` lists that skip docs-only changes; `PYTHONS_CHECK` / `PYTHONS_FULL`; the step that records the `verified-tree-<hash>` artifact |
| `.github/scripts/ci_plan.py` | The planner: each changed file takes the first matching rule in `RULES`; `TEST_INPUTS`; a local dry run |
| `.github/dependabot.yml` | One grouped GitHub Actions bump a week; starts no run |

## Rules

- **Never add a path a check reads to the workflow's `paths` negations.** Check: the planner
  classes every negated path `none` (`python .github/scripts/ci_plan.py --files <path>`). Why: a
  change to that path alone would start no run, and its check would be skipped.
- **Remove both `paths` lists if checks ever become required.** They're only safe while no check
  can be required. Check: `docs/status.md#hosts` says whether branch protection is available. Why:
  a required check whose workflow never starts stays "Expected" forever.
- **Keep the `pull_request` and `push` `paths` lists identical.** Check: compare the two lists in
  `ci.yml`. Why: otherwise a change starts a PR run but no run on `main`, or the other way round.
- **The planner fails open, and stays so.** A file no rule classifies, a git error or a crash means
  "run everything". Check: `--files foo.xyz` prints "fail open" and a full plan. Why: a planner bug
  may cost a billed minute; it must never skip a check. A new kind of file gets a rule in `RULES`,
  above any broader pattern, because the first match wins.
- **`ci_plan.py` uses the standard library only and stays valid on Python 3.10.** Check: its
  imports. Why: it runs on the runner's preinstalled `python3`, before anything is installed.
- **Batch CI changes in one PR.** Check: the PR touches `.github/` once. Why: any change to the
  workflow or the planner is classed `full` and runs everything.

## Gotchas

- **`*` in a `RULES` pattern matches `/` too** (`fnmatch`), so `docs/*` is the whole docs tree.
  Symptom: a pattern catches deeper paths than you meant.
- **Path filters don't apply to tag pushes.** A `v*` tag always runs, on the full Python range.
- **A PR run is cancelled when you push again; runs on `main` and tags never are** (`concurrency`).
- **The `main` push run skips its checks only for a tree a passing PR run recorded.** Symptom: a PR
  merged before its run finished, or after another PR landed, repeats the checks on `main`. The
  merge-order rule is `AGENTS.md` §10.

## Tests

No test covers the CI files. Preview a plan offline, with no API calls:
`.venv\Scripts\python.exe .github/scripts/ci_plan.py --base origin/main --head HEAD`, or classify
paths with `--files <paths>`. Lint the planner with `.venv\Scripts\python.exe -m ruff check
.github/scripts/ci_plan.py`. A real run needs a PR, or *Actions → CI → Run workflow*.

## Read more

- `docs/contributing.md#continuous-integration`: what runs when, for people.
- The comments at the top of `ci.yml`, and the `ci_plan.py` docstring.
- `AGENTS.md` §10 (the gate, `TEST_INPUTS`, the merge order) and `docs/status.md#hosts`.
