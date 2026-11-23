# Record 03 — The owner's `/context all` and `/doctor prompt-audit` (2026-11-24)

The owner ran both in fresh sessions on `main` at `e18de06`, Claude Code 2.1.317, model
`claude-opus-5-5` with a 1M-token context window. The output was pasted back into the Phase 1
session. It is recorded here as data. Nothing in it was applied.

## 1. `/context all` (a fresh session: Messages = 10 tokens)

| Category | Tokens | Share of 1M |
|---|---|---|
| System prompt | 3.9k | 0.4% |
| System tools | 21k | 2.1% |
| MCP tools | 693 | 0.1% |
| MCP server instructions | 717 | 0.1% |
| **Memory files** | **8.9k** | 0.9% |
| Skills | 5.9k | 0.6% |
| Messages | 10 | 0.0% |
| **Loaded at launch** | **41.1k** | 4% |
| (deferred, not loaded: MCP tools 2.1k, system tools 26k) | | |

| Memory file | Type | Tokens | Chars (blob) | Chars per token |
|---|---|---|---|---|
| `CLAUDE.md` | Project | 3.2k | 7,669 | 2.40 |
| `AGENTS.md` | Project | 5.7k | 13,801 | 2.42 |
| **Both** | | **8.9k** | **21,470** | **2.41** |

What this settles:

- **`AGENTS.md` is listed under Memory files, as "Project".** That confirms the user setting loads it
  (`01` §1).
- **The repo's guides are 21.7% of what loads at launch** (8.9k of 41.1k). The other 78% belongs to
  the harness: tools, skills and the system prompt. Cutting the guides to the Phase C target saves
  about 3.7k tokens, roughly 9% of the launch set.
- **The guides run at 2.41 characters per token,** not the ~3.6 assumed in Phase 1. Markdown dense
  with code spans, paths and punctuation tokenizes finely. At this ratio:
  - the 12,500-character target is about 5,200 tokens;
  - the 3,500-token figure first proposed for D1 would mean about 8,400 characters, which can't
    hold the grant (about 2,700 characters, or 1.1k tokens) plus the cross-cutting rules without
    cutting rules.

  D1 is corrected in `07`.
- **The 1M window.** The on-demand cap for subdirectory guides and path-scoped rules is 150,000
  characters here; on a 200K window it is 40,000. The plan's 30,000 cap fits both.

## 2. `/doctor prompt-audit`

Its scope:
- **Audited:** the two root guides.
- **Skipped:** settings files, `.mcp.json`, `~/.claude.json` and auto memory.
- **Reported only:** the synced Anthropic skills. A sync would overwrite any edit to them.

It found no nested guides, no rules, skills, commands or agents in the project, and no plugins
installed. It checked about 45 paths and 30 symbols, commands and flags, and found them accurate.
It read this folder as data and agreed with S1, S5, S6 and S7.

### Its findings, and where the plan handles each

| # | Location | Finding | Audit's confidence | Phase 1 item | Handled in |
|---|---|---|---|---|---|
| F1 | `CLAUDE.md:62` | `pip install -U yt-dlp` contradicts `AGENTS.md:116`, `docs/troubleshooting.md:24` and `engine.py:26` (`yt-dlp[default]`) | High | S6, X1 | C2 (the section leaves `CLAUDE.md`) |
| F2 | `AGENTS.md:201` | "runs them on commit" holds only after `pre-commit install` | High | S5, X2 | C5 |
| F3 | `AGENTS.md:40`, `CLAUDE.md:86` | "one-liners" / "one-line wrappers" against `.bat` files of 64, 33 and 26 lines | High | S7, X6 | C5 (D16 wording); C2 for `CLAUDE.md` |
| F4 | `AGENTS.md:225` | "Current release: `0.2.1`" is status added by hand at release time; `v0.3.0-alpha.1` exists | Medium | S1 | C1 (moves to `docs/status.md`) |
| F5 | `CLAUDE.md:112`, `AGENTS.md:219` | Pressure language: "this is mandatory" / "this is mandatory, not optional". The rule is already bold and stated three times | Medium | **new** (S13) | C5 (and C2 for `CLAUDE.md`) |
| F6 | `CLAUDE.md:57` | "— read this" in a file that always loads | Medium | **new** | C2 (the heading leaves `CLAUDE.md`) |
| F7 | `AGENTS.md:89` | "Additive since:" is wording relative to an older API | Medium | **new** (S14) | C5 |
| F8 | `CLAUDE.md:100`, `AGENTS.md:179` | "reintroduce a UTF-16 `requirements.txt`" is history wording, and the two files differ ("UTF-16" against "hand-edited or UTF-16") | Medium | **new** (S15, X8) | C5 (C2 for `CLAUDE.md`) |

Its flags (low confidence; no edit proposed):

| Flag | Phase 1 position |
|---|---|
| `CLAUDE.md:7–8` "Read it before …": an `@AGENTS.md` import would make the load explicit | Finding 1; D2 (accepted) adds the import in Phase A |
| 2 of 4 design folders listed; "is designed under" reads as pending | S2, S4; the design index in Phase A (it counted this untracked folder as the fourth) |
| "Don't reintroduce …" on the ladder and per-format rules | Kept as they are: the reason sits beside the rule. C5 may reword them into the rule shape, keeping the meaning |
| Synced skills: no stale patterns | Outside the repo; no action |
| The `CLAUDE.md`/`AGENTS.md` duplication is "not a finding where the copies agree" | **Differs from Phase 1.** The copy costs 3.2k tokens in every session, and every copy that disagrees (F1, F3, F8) started as one that agreed. Phase C removes it |

One difference: the audit kept the `/init` header line of `CLAUDE.md`. The C2 skeleton drops it
(S11) because it carries no instruction.

### Its proposed patch (not applied)

The patch was saved at
`C:\Users\admin\AppData\Local\Temp\claude\9bc8e304fbd900c5\1da1c40c-fb81-4b9a-917a-35e52bf8fb5d\scratchpad\audit\prompt-audit.patch`
(3,731 bytes). On 2026-11-24, `git apply --check` passed against `e18de06`; it touches
`CLAUDE.md` (10 lines) and `AGENTS.md` (13 lines). Temp folders get cleaned, so the hunks are kept
here:

```diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -57 @@  (F6)
-## The 403 problem (the recurring pain point — read this)
+## The 403 problem (the recurring pain point)
@@ -62 @@  (F1)
-1. **Update the engine first** — `ytmd --update-engine` (or `pip install -U yt-dlp`). Most YouTube
+1. **Update the engine first** — `ytmd --update-engine` (other routes: AGENTS.md §5). Most YouTube
@@ -86 @@  (F3)
-  only to spare the user `.venv\Scripts\activate` + typing the command; keep them one-line wrappers
+  only to spare the user `.venv\Scripts\activate` + typing the command; keep them thin wrappers
@@ -100 @@  (F8)
-- **Deps live in `pyproject.toml`** (+ `requirements.lock`); don't reintroduce a UTF-16 `requirements.txt`.
+- **Deps live in `pyproject.toml`** (+ `requirements.lock`); don't add a hand-edited `requirements.txt`.
@@ -112 @@  (F5)
-**Whenever a turn modifies code, also update `CHANGELOG.md` in the same turn — this is mandatory.**
+**Whenever a turn modifies code, also update `CHANGELOG.md` in the same turn.**
--- a/AGENTS.md
+++ b/AGENTS.md
@@ -40 @@  (F3)
-are **thin bridges** to the Python entry points — one-liners that spare you `.venv\Scripts\activate`
+are **thin bridges** to the Python entry points — short wrappers that spare you `.venv\Scripts\activate`
@@ -89 @@  (F7)
-  `.convert_mp3_to_wav(path)`. Additive since: `.quality_options`, and the optional
+  `.convert_mp3_to_wav(path)`. Also public: `.quality_options`, and the optional
@@ -179 @@  (F8)
-- Do **not** reintroduce a hand-edited or UTF-16 `requirements.txt`.
+- Don't add a hand-edited `requirements.txt`.
@@ -201 @@  (F2)
-- **Lint/type:** `ruff check .` and `mypy src` must pass. `.pre-commit-config.yaml` runs them on commit.
+- **Lint/type:** `ruff check .` and `mypy src` must pass. `.pre-commit-config.yaml` runs them on commit
+  once its hook is installed (`docs/contributing.md#pre-commit`); without the hook, run them yourself.
@@ -219 @@  (F5)
-- **`CHANGELOG.md` is updated on every code change — this is mandatory, not optional.** It follows
+- **`CHANGELOG.md` is updated on every code change.** It follows
@@ -225 @@  (F4)
-  don't need an entry. Current release: `0.2.1`.
+  don't need an entry.
```

**How the plan uses it.** The patch is not applied as a separate change.
- Its `CLAUDE.md` hunks rewrite lines that C2 removes.
- F4 is a move to the status page (C1), not a deletion.
- The `AGENTS.md` wordings for F2, F3, F5, F7 and F8 are carried into C5 as written, unless the
  rule shape needs more.
- Applying it now instead is one command: `git apply <patch>`. That would be a guide change outside
  the plan, so it is the owner's call; the phases would then build on it without conflict.
