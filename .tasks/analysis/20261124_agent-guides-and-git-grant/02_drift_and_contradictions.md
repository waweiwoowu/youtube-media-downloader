# 02 — Drift and contradictions

## 1. Method

Each statement with a date, version, number or file path in `CLAUDE.md` and `AGENTS.md` was checked
against these sources:
- the git tags and history;
- the manifests (`pyproject.toml`, `requirements.lock`, `src/ytmd/__init__.py`);
- the CI files (`.github/workflows/ci.yml`, `.github/scripts/ci_plan.py`);
- the GitHub API;
- the code named in the statement.

Then every inline code span in the two guides (284) was checked by script (`codespans.py` in
`records/02_scripts.md`). A path-like span must name a tracked file or folder. Any other span must
appear literally in a tracked file other than the two guides and the changelog. Every span
resolves except 26 distinct ones (repeats counted once). All 26 are expected, and there is no
stale identifier among them:
- ignored paths (`dist/`, `downloads/`, `build/`, `__pycache__/`, `ffmpeg.exe`);
- extensions (`.bat`, `.exe`);
- examples (`docs/changelog-on-every-change`, `YYYYMMDD_<name>/`);
- the changelog group names;
- the Windows state path;
- `MIN_DOWNLOAD_INTERVAL = 30s`, where the code says `= 30  # seconds`.

So at the level of names the guides are true. The drift is in statements of **status**, in
**incomplete lists**, and in **rules that the code or the practice no longer matches**.

---

## 2. Stale or wrong

| # | Statement (where) | Fact (source) | Kind | Fixed by |
|---|---|---|---|---|
| S1 | "Current release: `0.2.1`." (`AGENTS.md` §11) | `v0.2.1` is the last **stable** release (GitHub "Latest", 2026-06-13). Also tagged: `v0.3.0-alpha.1`, a lightweight tag on `22b6fce` (the merge of PR #6, 2026-09-16). It has no GitHub release and no changelog section. `pyproject.toml` `version` and `ytmd.__version__` say `0.2.1` at that tag and on `main` (`git show v0.3.0-alpha.1:pyproject.toml`) | status in a guide, incomplete | C1 moves it to `docs/status.md`; reconciling the tag is the owner's (D14) |
| S2 | Two design folders named (`CLAUDE.md` "Source of truth", `AGENTS.md` §1) | Three exist. `20261111_audio-source-and-mp3-pipeline` (PR #11) is missing | incomplete history list | Phase A design index; the guides point to it |
| S3 | **Status:** "Analysis only. No code was changed." (`20260603_refactor-and-restructure/00_overview.md`) | Built: PR #1 (2026-06-12), released as `v0.2.0`. The folder's own `06_post_implementation_review.md` reports it delivered | design-folder status | The index's status column; the folder's text stays (history) |
| S4 | "The auto-update-engine feature is designed under …" (`AGENTS.md` §1) | Built: Phases 0–3 merged in PR #6 (2026-09-16), Phase 4 deferred (the folder's "Implementation status (2026-09-15)") | reads as pending | Index |
| S5 | "`.pre-commit-config.yaml` runs them on commit." (`AGENTS.md` §10) | Only after `pre-commit install`. `.git/hooks/` here holds only the samples. `docs/contributing.md` says it right | false on this machine | C5 rewording; installing it is the owner's (D10) |
| S6 | "`pip install -U yt-dlp`" (`CLAUDE.md` L62) | `AGENTS.md` §5, `docs/troubleshooting.md:24` and `docs/library.md:208` say `pip install -U "yt-dlp[default]"`. `update_engine()` upgrades `yt-dlp[default]` to keep the recommended extras (changelog `[Unreleased]` → Changed) | contradiction | C2: the 403 order lives in §5 only |
| S7 | "keep them one-line wrappers" (`CLAUDE.md` L85–89), "one-liners" (`AGENTS.md` §2) | `install.bat` is 64 lines (a recreate prompt, error checks, ffmpeg instructions), `run_gui.bat` 33, `build.bat` 26. None holds application logic; each finds the venv and runs one Python entry point | rule against code | D16 rewording in C5; no `.bat` change in this plan |
| S8 | Branch types `feat fix refactor docs chore` (`AGENTS.md` §12, `CLAUDE.md`, `docs/contributing.md`) | PRs also used `hotfix/v0.2.1` (#2) and `release/v0.2.1` (#5) | rule against practice | D5, in the grant |
| S9 | Saved memory `refactor-plan-progress.md` (old slug, written 2026-06-11) | Says "pytest matrix 3.9–3.13" (now 3.10 + 3.14, with 3.10–3.14 on tags). Lists `pydub`/`audioop-lts` (removed). Says "working toward tag `v0.2.0`" (`v0.2.1` released, alpha tagged). Says the committed allowlist "still names deleted modules" (fixed). Says "60 tests". Links `[[repo-conventions]]`, which doesn't exist | stale memory | D12 |
| S10 | `.claude/settings.json` L4, L10, L20 | Absolute paths of this machine: another project's folder (L4), and the old memory folder (`cd` rule at L10, `additionalDirectories` at L20) | machine-specific, in a tracked file | D11, Phase B |
| S11 | "This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository." (`CLAUDE.md` L3) | `/init` boilerplate with no content | noise | Dropped in C2 |
| S12 | "they're only safe because the Free plan has no branch protection" (`AGENTS.md` §10) | True today (the API answers 403) | platform status in a guide | C1 moves the fact to `docs/status.md`; the rule stays |

Added from the owner's `/doctor prompt-audit` (`records/03_prompt_audit.md`, F5, F7 and F8):

| # | Statement (where) | Fact | Kind | Fixed by |
|---|---|---|---|---|
| S13 | "— this is mandatory." (`CLAUDE.md:112`); "— this is mandatory, not optional." (`AGENTS.md:219`) | The rule is already a bold heading and is stated three times; the emphasis was in the first draft (`ee529b9`), not added after a failure | pressure language | C2 (`CLAUDE.md`), C5: keep the rule, drop the intensifier |
| S14 | "Additive since: `.quality_options` …" (`AGENTS.md:89`) | Phrased relative to an older API the reader never saw | relative wording | C5: "Also public: …" |
| S15 | "don't reintroduce a UTF-16 `requirements.txt`" (`CLAUDE.md:100`) against "Do **not** reintroduce a hand-edited or UTF-16 `requirements.txt`" (`AGENTS.md:179`) | No `requirements.txt` exists; the UTF-16 part is history, and the two guides ban different things | history wording; contradiction X8 | C2, C5: "don't add a hand-edited `requirements.txt`" |

Outside this plan's scope: `install.bat` L54–58 tells the user to download ffmpeg by hand and
doesn't mention `scripts/fetch_ffmpeg.py`. That is runtime text, which this plan doesn't change.
It is listed for a later fix.

---

## 3. Checked and true

| Statement | Evidence |
|---|---|
| Python 3.10+, because `yt-dlp-ejs` needs it | `pyproject.toml` `requires-python = ">=3.10"` and the comment on L25 |
| `MIN_DOWNLOAD_INTERVAL` 30 s | `src/ytmd/downloader.py:63` |
| The GUI exits 42, and `YTMD_LAUNCHER=1` marks a supervised GUI | `launcher.py:26`, `launcher.py:61`, `gui/app.py:455` |
| `controller.check_engine`, `engine.can_self_update()` | `controller.py:120`, `resilience/engine.py:35` |
| Engine state at `%LOCALAPPDATA%\ytmd\engine_state.json` | `resilience/engine_state.py:3,42,50–51` |
| `tests/unit/test_launcher.py` guards that the launcher and CLI don't load `yt_dlp` | `test_launcher.py:10–14` |
| UA headers are off by default | `clients.yaml:46–49` (`enabled: false`) |
| Every file in the §3 tree is tracked | `git ls-files` |
| The library never calls `logging.basicConfig` | Only `cli.py:120` and `gui/app.py:520` call it |
| No `"403" in str(e)` in the code | Only the `errors.py:3` docstring mentions it |
| One `_download` path; per-format methods are thin wrappers | `downloader.py:283–369` |
| `yt_dlp` is imported only by the downloader | `downloader.py:7` |
| `requirements.lock` is pip-compile output in UTF-8 | its header |
| Runtime deps and entry points | `pyproject.toml` L20–42 |
| CI: one `check` job; 3.10 + 3.14 on PRs and `main`; 3.10–3.14 on tags and manual runs; docs-only changes start no run; the `verified-tree-<hash>` artifact; `TEST_INPUTS` empty | `ci.yml` L8–52, L65–78, L172–186; `ci_plan.py:70` |
| The private repo has no branch protection | API: HTTP 403 "Upgrade to GitHub Pro or make this repository public" |

---

## 4. Contradictions

| # | Between | What | Resolution |
|---|---|---|---|
| X1 | `CLAUDE.md` ↔ `AGENTS.md`, `docs/` | The `pip install -U` form (S6) | C2 |
| X2 | `AGENTS.md` §10 ↔ `docs/contributing.md` | Whether pre-commit runs on its own (S5) | C5 |
| X3 | `CLAUDE.md` ↔ how the files load | "Read it [AGENTS.md] before non-trivial changes" assumes `AGENTS.md` isn't loaded. Here it is (user setting); elsewhere it isn't, and then "it overrides anything inferred from the code" applies only if the session opens it | Phase A: `@AGENTS.md` |
| X4 | Three guides ↔ the plan's grant | "Don't commit or push unless asked" in `CLAUDE.md`, `AGENTS.md` §12 and `docs/contributing.md` "Conventions" | Phase A changes all three in one PR |
| X5 | The guides ↔ practice | Branch types (S8) | D5 |
| X6 | The guides ↔ the `.bat` files | "One-line" (S7) | D16 |
| X7 | The harness ↔ the grant | Claude Code's built-in instructions say "Commit or push only when the user asks. If on the default branch, branch first." | The grant says in words that it is the owner's standing ask (`06` §6) |
| X8 | `CLAUDE.md:100` ↔ `AGENTS.md:179` | Which `requirements.txt` is banned: "UTF-16" against "hand-edited or UTF-16" (S15; found by the owner's prompt audit) | C2, C5 |

No other rule contradicts another. The two guides agree everywhere else, because one copies the
other.

---

## 5. Released history that disagrees with git (to list, never to edit)

- `CHANGELOG.md` `## [v0.1.0] - 2025-05-29` disagrees with the tag. The tag `v0.1.0` points at
  `c59f849`, dated 2025-10-01, and the GitHub release is also dated 2025-10-01. The heading also
  carries a `v` prefix that `[0.2.0]` and `[0.2.1]` don't. That section is released history and
  keeps its text.
- `20260603_refactor-and-restructure/01_current_state_assessment.md` and
  `04_packaging_testing_tooling.md` link to GitHub line anchors (`README.md#L14`, `#L18`, `#L22`,
  `#L104-L107`, `CHANGELOG.md#L8`, `#L47`), seven links in all. Those lines have since moved. The
  link check (C6) lists them under "history" and doesn't fail on them.
