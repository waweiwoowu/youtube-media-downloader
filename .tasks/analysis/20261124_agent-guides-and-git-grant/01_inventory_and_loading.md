# 01 — Inventory, loading, and what the always-loaded text is

All sizes are from the **stored blobs** at `e18de06` (LF line endings). Characters are Unicode code
points counted by script (`records/02_scripts.md`), not bytes. The working tree is CRLF
(`core.autocrlf=true` from the system gitconfig, no `.gitattributes`), so a count taken on the
working tree is one character per line higher. There is no CJK text in any guide. The non-ASCII
characters are `§`, `—`, `→` and box-drawing characters, so bytes overstate characters by 0.5–7%.

---

## 1. How the guides load: the brief's model checked against the docs

Checked on 2026-11-24 against code.claude.com (memory, settings, permissions and hooks pages), for
Claude Code **2.1.317** as installed here. Every version floor the docs name is met.

| Mechanism | What the docs say | This repo, this machine |
|---|---|---|
| Root `CLAUDE.md` | Loads whole at launch (skipped only over 4 MiB). "Target under 200 lines per CLAUDE.md file." | 130 lines, loads |
| `@path` imports | "Imported files are expanded and loaded into context alongside the CLAUDE.md that references them" and "don't reduce its context cost". Max 4 hops. Paths resolve from the importing file. Import parsing skips code spans. | `CLAUDE.md` has **no** `@AGENTS.md`; its `AGENTS.md` mentions are in backticks |
| `AGENTS.md`, default mode (`claude-md-or-agents-md`) | Read "only when you have no `CLAUDE.md` in your working directory or above it" | **Not read** by default, because a root `CLAUDE.md` exists |
| `AGENTS.md`, `claude-md-and-agents-md` | "Your `CLAUDE.md` and `AGENTS.md` files together … Claude Code skips an `AGENTS.md` it has already loaded" | **Set in `~/.claude/settings.json`** (`pluginConfigs` → `cc-plugin-agents-md@builtin`), so both load here |
| Where that setting may live | "Claude Code reads the entry from `~/.claude/settings.json`, a `--settings` file, or managed settings, and ignores it in project and local settings files" | It can't be committed. Cloud sessions don't read user settings (settings page), so there `AGENTS.md` is not loaded |
| A `CLAUDE.md` that names `AGENTS.md` in words | "Claude sees `AGENTS.md` only if it decides to open the file … replace the sentence with an `@AGENTS.md` import" | `CLAUDE.md` L7–9 is exactly this |
| Subdirectory `CLAUDE.md` | Loads on demand "once Claude reads, writes, or edits another file in that subdirectory", with its imports | None exist |
| Subdirectory `AGENTS.md` | Read on demand "when Claude opens a file there with the Read tool and that subdirectory has none of the three `CLAUDE.md` files", described under the no-root-`CLAUDE.md` case | None exist. With a root `CLAUDE.md` in default mode, expect **not** read (unverified; see `00`) |
| `.claude/rules/*.md` | No `paths:` means it loads at launch. With `paths:` it loads "when Claude uses the Read, Write, or Edit tool on a matching file", or on `cat`/`head` of one | None exist |
| On-demand size cap | Subdirectory `CLAUDE.md` (and its imports) and path-scoped rules: 40,000 characters on a 200K window, 150,000 on a 1M window (later models). "Claude receives only the start of it." Applied since v2.1.309. | — (the plan's cap of 30,000 leaves margin on a 200K window) |
| Auto memory | First 200 lines or 25 KB of `MEMORY.md` in `~/.claude/projects/<project>/memory/`; "`<project>` path is derived from the git repository" | The current slug's folder is **empty**. The old slug (the repo's previous path) holds two stale files (`05` §5) |
| HTML comments | "Block-level HTML comments … in CLAUDE.md files are stripped before the content is injected" | Unused. Free maintainer notes, e.g. "§ numbers are cited elsewhere" |
| Measuring | `/context all` lists **Memory files**; `/doctor prompt-audit` (v2.1.283+) finds stale or conflicting instructions; a startup warning fires over the recommended length | The owner ran both on 2026-11-24 (`records/03_prompt_audit.md`). `AGENTS.md` shows under Memory files as "Project" |

**Consequence.** On this machine both guides load and cost the full 21,470 characters. Anywhere
else (a cloud session, another machine, a reset user config), only `CLAUDE.md` loads. The canonical
rules then reach the session only if it chooses to open `AGENTS.md`. `CLAUDE.md` holds a copy of
nearly every rule, so the effect today is duplication, not loss. But each new rule added only to
`AGENTS.md` (§5's engine details, §10's CI rules) is missing from those sessions.

---

## 2. Inventory

| File | Lines | Chars | Bytes | Loads |
|---|---|---|---|---|
| `CLAUDE.md` | 130 | 7,669 | 7,728 | **launch** |
| `AGENTS.md` | 240 | 13,801 | 13,962 | **launch, on this machine only** (user setting) |
| `README.md` | 122 | 5,134 | 5,146 | never (read by choice) |
| `CHANGELOG.md` | 294 | 20,972 | 21,054 | never |
| `docs/architecture.md` | 247 | 13,564 | 14,574 | never |
| `docs/configuration.md` | 200 | 10,004 | 10,042 | never |
| `docs/contributing.md` | 156 | 8,665 | 8,685 | never |
| `docs/index.md` | 59 | 3,414 | 3,442 | never |
| `docs/installation.md` | 101 | 4,208 | 4,230 | never |
| `docs/library.md` | 225 | 10,967 | 11,034 | never |
| `docs/troubleshooting.md` | 162 | 9,170 | 9,240 | never |
| `docs/usage.md` | 216 | 10,349 | 10,414 | never |
| `.tasks/analysis/**` (24 files, 3 folders) | 3,434 | 222,717 | — | never |
| `.claude/settings.json` (tracked) | 23 | — | 1,223 | settings, not context |
| `~/.claude/settings.json` | 58 | — | 1,386 | settings, not context |
| `~/.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/CLAUDE.md` | absent | | | |
| `.claude/rules/`, `.claude/skills/`, `.claude/commands/`, `.claude/agents/`, `.claude/hooks/` | absent | | | |
| `.claude/settings.local.json` (repo), `~/.claude/settings.local.json` | absent | | | |
| Memory, current slug: `MEMORY.md` | absent (folder empty) | | | would load at launch |
| Memory, old slug: `MEMORY.md` + `refactor-plan-progress.md` | 1 + 90 | 180 + 6,208 | | never (another project slug) |
| Other tools' rule files (none found) | — | | | |

Other tools' locations checked, none present: `.github/copilot-instructions.md`,
`.github/instructions/`, `.cursorrules`, `.cursor/rules/`, `GEMINI.md`, `.gemini/`,
`.windsurfrules`, `.windsurf/rules/`, `.clinerules`, `CONVENTIONS.md`, `.aider.conf.yml`,
`.junie/guidelines.md`, `.kiro/steering/`, `.devin/rules/`, `.codex/`, `AGENTS.override.md`,
`.agents/`. Claude Code is the only agent tool this repo is set up for.

Baselines for the later extraction audits, by `git show HEAD:<file> | grep -c '^\s*- '`:

- `CLAUDE.md`: 19 bullets, 4 numbered items, 9 real headings (13 `#` lines, 4 of them inside a code
  block);
- `AGENTS.md`: 37 bullets, 2 numbered items, 16 headings;
- `docs/contributing.md`: 33 bullets.

---

## 3. The launch set

| Part | Chars | Controlled by the repo? |
|---|---|---|
| `CLAUDE.md` | 7,669 | yes |
| `AGENTS.md` | 13,801 | yes, but loaded by a user setting |
| Auto memory (current slug) | 0 | no (machine-local) |
| User `CLAUDE.md`, rules | 0 | no |
| Harness: system prompt 3.9k, tools 21k, skills 5.9k, MCP tools and instructions 1.4k (tokens) | — | no |
| **Repo total** | **21,470** | |

**Tokens**, from the owner's `/context all` on 2026-11-24 (`records/03_prompt_audit.md`):

| Memory file | Chars | Tokens (before) | Chars per token | Tokens (after Phase C) |
|---|---|---|---|---|
| `CLAUDE.md` | 7,669 | 3.2k | 2.40 | |
| `AGENTS.md` | 13,801 | 5.7k | 2.42 | |
| **Both** | **21,470** | **8.9k** | **2.41** | target ≤ 5,200 (D1) |

The guides are 21.7% of the 41.1k tokens that load at launch; the rest belongs to the harness. At
2.41 characters per token (dense Markdown: code spans, paths, punctuation), a token estimate made
from a typical 3.5–4 characters per token would undercount by about a third.

---

## 4. The always-loaded text by class

Method:
- `CLAUDE.md` and `AGENTS.md` were split into 124 units (43 + 81): headings, paragraphs, bullets and
  code blocks.
- Each unit was labelled by hand. A unit that changes class mid-text is split at a marker phrase.
  The script and the labels are in `records/02_scripts.md` (`units.py`, `classify.py`).

Classes:
- **rule**: what to do or never do;
- **description**: what the code is or does, which the code shows;
- **procedure**: commands and steps;
- **history**: where past designs live;
- **status**: what is released or how the platform is set;
- **structure**: headings and boilerplate.

| Class | `CLAUDE.md` | `AGENTS.md` | Both | Share |
|---|---|---|---|---|
| rule | 4,300 | 6,969 | 11,269 | **53.0%** |
| description | 1,467 | 4,302 | 5,769 | **27.1%** |
| procedure | 1,225 | 1,247 | 2,472 | **11.6%** |
| history | 346 | 555 | 901 | 4.2% |
| status | 0 | 92 | 92 | 0.4% |
| structure | 265 | 510 | 775 | 3.6% |
| **Total in units** | 7,603 | 13,675 | 21,278 | |

Where the non-rule text is:

- **Description (27%).**
  - The package map in `CLAUDE.md` "What this is" (C07–C14).
  - The §3 tree (1,188 chars). `docs/architecture.md#package-layout` has the same tree.
  - §5 "How it works" and "Engine self-update" (1,217 chars). `docs/architecture.md` has
    "The 403 resilience policy" and "Engine updates & the launcher".
  - The §10 CI paragraph. `docs/contributing.md#continuous-integration` has it.
  - The §8 dependency list. `pyproject.toml` has it.
  - "UA headers are off by default". `clients.yaml` shows it.
- **Procedure (12%).**
  - The command blocks in `CLAUDE.md` "Common commands" and `AGENTS.md` §2 and §9. `docs/index.md`
    "Quick reference", `docs/installation.md` and `docs/contributing.md` have them.
  - The two-step 403 playbook. `docs/troubleshooting.md#http-403--forbidden` has it.
- **History (4%).** Pointers to the 2026-06 and 2026-08 design folders, in both guides.
- **Status (<1%).** Two fragments: "Current release: `0.2.1`" (§11) and "(they're only safe because
  the Free plan has no branch protection)" (§10).

Status fragments are few, but they are the ones that go stale (`02`). Description and procedure
are the bulk that can leave the launch set. The docs say `/doctor` "cuts content Claude can derive
from the codebase, such as directory layouts, dependency lists, and architecture overviews".

---

## 5. Growth

Blob sizes in bytes, at each commit that touched either guide:

| Commit | Date | `AGENTS.md` | `CLAUDE.md` | Sum |
|---|---|---|---|---|
| `1c8f2e0` | 2026-06-03 | 9,300 | 4,807 | 14,107 |
| `f699e99` | 2026-06-13 | 9,658 | 5,775 | 15,433 |
| `422f528` | 2026-08-30 | 10,579 | 6,498 | 17,077 |
| `13d1e99` | 2026-09-16 | 12,353 | 7,536 | 19,889 |
| `b0039f3` | 2026-10-19 | 13,013 | 7,728 | 20,741 |
| `b3f5ef3` | 2026-11-17 | 13,962 | 7,728 | **21,690** |

The sum grew 54% in under six months. Of the last seven PRs (#6–#12), five added text to the guides
(#6, #8, #9, #10, #12), and three of them (#6, #8, #9) to both files at once. Without a rule that
each fact has one home,
the launch set grows with every feature.
