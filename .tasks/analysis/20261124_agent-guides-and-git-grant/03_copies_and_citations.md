# 03 — Copies and citations

## 1. `CLAUDE.md` is a second copy of `AGENTS.md`

Unit IDs are those printed by `units.py` (`records/01_measurements.md` §2): `C` units are from
`CLAUDE.md`, `A` units from `AGENTS.md`. Every content unit of `CLAUDE.md` has a counterpart in
`AGENTS.md`. Six small details exist only in `CLAUDE.md`, and each already has a home or gets one
in the plan.

| `CLAUDE.md` unit (lines) | Counterpart in `AGENTS.md` | Detail only in `CLAUDE.md` | Where that detail lives |
|---|---|---|---|
| C02 (L3) `/init` boilerplate | — | — | dropped |
| C04 (L7–12) authority; design folders | A02, A06 | — | |
| C05 (L14–16) keep `docs/` in sync | A07 | — | |
| C07–C14 (L20–32) package map | A05, A20 (§3 tree) | — | |
| C16 (L36–55) commands | A14, A17, A60; A64–A65 | the `--name song` example; "install.bat, then run_gui.bat"; "run via the venv interpreter" | `docs/usage.md:101,130`; `docs/installation.md:70–71`; `docs/contributing.md:24` and the new `CLAUDE.md` environment notes |
| C18–C20 (L59–65) the 403 problem and order | A34–A36 | `pip install -U yt-dlp` (the wrong form, `02` S6) | dropped; §5 has the right form |
| C21 (L67–69) mechanism, design pointer | A38, A42 | — | |
| C23 (L73–74) no hard-coded ladder, no per-format methods | A27, A29 | — | |
| C24 (L75–76) lazy extraction | A26 | — | |
| C25 (L77) no `basicConfig` in the library | A30 | — | |
| C26 (L78–80) typed errors; typed exhausted 403 | A28, A40 | — | |
| C27 (L81–82) UA headers off by default | A39 | — | |
| C28 (L83–84) orchestration in the controller | A45, A46 | — | |
| C29 (L85–89) `.bat` bridges | A15 | — | |
| C30 (L90–93) a fresh process for an engine update | A21, A41, A48 | — | |
| C31 (L94–96) engine state outside the repo | A41, A64 | the path `%LOCALAPPDATA%\ytmd\engine_state.json` | `docs/configuration.md:186` |
| C32 (L97–99) ffmpeg discovery; ffmpeg only | A51, A52 | — | |
| C33 (L100) deps in `pyproject.toml` | A56, A57 | — | |
| C34 (L101) `ffmpeg.exe` not committed | A53 | — | |
| C36 (L105–108) the public API | A24 | "(or provide thin wrappers)" | kept in the §4 rule (C5) |
| C38 (L112–116) the changelog | A73 | — | |
| C40–C42 (L120–127) the git workflow | A76 | "If on a topic branch, keep same-concern work there and recommend a new, named branch for unrelated work"; the message "in a fenced code block" | the grant (`06` §6), steps 2 and 7 |
| C43 (L129–130) no generated artifacts | A80 | — | |

`CLAUDE.md` holds 7,338 characters of content outside headings, which is **34% of the launch set**,
and all of it repeats `AGENTS.md`.

---

## 2. The same rule in several files

Each rule of the two guides was searched for by key phrase in all tracked guides and docs
(`copies.py`). **33 of 36 rules are stated in more than one file**, not counting `CHANGELOG.md`.
The search uses regexes, so a few hits are mentions rather than restatements. Those were removed
from the table below.

| Rule | `CLAUDE.md` | `AGENTS.md` | Docs, README | Code, config |
|---|---|---|---|---|
| R01 `AGENTS.md` is authoritative | 7 | 3–4, 22 | README 106; architecture 4–5; contributing 4; index 6–7; library 9 | — |
| R02 keep `docs/` in sync | 15 | 22–23 | contributing 130 | — |
| R03 the 403 fix is config, not a hard-coded ladder | 60, 73 | 102, 112–113 | contributing 128 | — |
| R04 403 order: engine, then `clients.yaml`, then code | 62–65 | 115–119, 237 | contributing 125; troubleshooting 19+; index 27–31; usage 141 | — |
| R05 one download path, no per-format methods | 73 | 96–97 | architecture 143+; contributing 128 | — |
| R06 extraction is lazy | 75–76 | 94–95 | library 48; architecture 103+ | — |
| R07 the library never calls `logging.basicConfig` | 77 | 103–104 | architecture 244; contributing 129 | `downloader.py:66` comment |
| R08 branch on error types, never `"403" in str(e)` | 78 | 98–101 | — | `errors.py:3` |
| R09 a ladder-exhausted 403 is a `ForbiddenError` | 79–80 | 128–130 | — | — |
| R10 UA headers off; `user_agents.enabled` | 81–82 | 126–127 | configuration 43, 106+ | `clients.yaml:46–49` |
| R11 orchestration in `DownloadController`; `root.after` | 83–84 | 147–152 | library 102 | — |
| R12 `.bat` files are thin bridges | 85–89 | 39–42, 189 | contributing 149; installation 70–73 | comments in `run_gui.bat`, `build.bat` |
| R13 an engine update needs a fresh process | 90–93 | 77–80, 131–139, 155–156 | architecture 196+; library 211; usage 76 | — |
| R14 engine state outside the repo; tests isolate it | 94–96 | 136–137, 199–200 | architecture 227–228; configuration 179+; contributing 42–43; usage 79 | `engine_state.py` docstring |
| R15 ffmpeg discovery is central | 97 | 162–165 | architecture 187+; library 185–190 | — |
| R16 ffmpeg only, never ffprobe | 98–99 | 166–168 | — | — |
| R17 deps in `pyproject.toml`; no UTF-16 `requirements.txt` | 100 | 176–179 | contributing 128 | — |
| R18 `ffmpeg.exe` is not committed | 101 | 169–170, 238–239 | contributing 129, 133–134 | `.gitignore` 89–94 |
| R19 preserve the public API | 103–108 | 86–90, 236 | contributing 124; library 9 | — |
| R20 a changelog entry for every code change | 110–116 | 219–225, 235 | contributing 131–132 | — |
| R21 commit or push only when asked | 120 | 231 | contributing 121 | — |
| R22 Conventional Commits, no emojis | 127 | 231 | contributing 123 | — |
| R23 branch types; a concrete branch name | 122–126 | 231–234 | contributing 121–122 | — |
| R24 no generated or ignored artifacts | 129–130 | 238–239 | contributing 133–134 | — |
| R25 `core/`, `strategies`, `policy` are pure | — | 76–77 | architecture 46 | — |
| R26 quality is a user choice (`format_sort`) | — | 91–93 | architecture 161; library 127 | — |
| R27 rate limit and sanitization are intentional | — | 105–106 | — | — |
| R28 network tests are marked and excluded | 49 | 198–199 | README 98; contributing 31–36 | `pyproject.toml:55`; `ci.yml:150–151` |
| R29 ruff and mypy must pass | — | 201 | contributing 52 | — |
| R30 a test that reads outside `src/` and `tests/` goes in `TEST_INPUTS` | — | 207 | contributing 95–98 | `ci_plan.py` docstring and L67–70 |
| R31 never negate a path a check reads | — | 208–209 | contributing 97–98, 107–109 | `ci.yml:10–15`; `ci_plan.py:46–47` |
| R32 merge PRs one at a time, after CI | — | 210–211 | contributing 99–104 | — |
| R33 dated `.tasks` folders are read-only | 10 | 16, 217–218 | — | — |
| R34 don't silently diverge from a plan | — | 240 | — | — |
| R35 the supervised GUI never runs pip | — | 155–156 | — | — |
| R36 a frozen `.exe` can't self-update | — | 138, 189–192 | README 116; architecture 231; contributing 152–153; installation 99–101; library 211 | — |

Patterns:

- **Inside `AGENTS.md`, §12 restates §4 (R19), §5 (R04) and §11 (R20)** and points to them by
  number. Those are three copies in one file.
- **`docs/contributing.md` "Conventions" restates 13 rules in 8 bullets** (R02–R05, R07, R17–R24).
- **The CI rules (R30–R32) each exist in four places:** `AGENTS.md` §10, `docs/contributing.md`,
  the `ci.yml` comments and the `ci_plan.py` docstring. The two code-side copies sit at the point
  of use, and they are the only ones a reader of `ci.yml` sees. They stay. The guide copy should be
  one rule line plus a pointer.
- **The `docs/` pages are references for people; the guides should state rules.** Where a docs
  page restates a rule, the plan replaces the restatement with a link to its home (C3). The page
  keeps whatever is specific to people.

---

## 3. Citations: the interface

### 3.1 `§` citations in tracked files

| Target | Count | Files |
|---|---|---|
| `AGENTS.md` section headings themselves | 12 | `AGENTS.md` |
| `AGENTS.md` sections cited **inside** `AGENTS.md` | 5 | L102 (§5), L156 (§5), L235 (§11), L236 (§4), L237 (§5) |
| `AGENTS.md` sections cited **from other files** | 4 | see below |
| `CLAUDE.md` sections | 0 | `CLAUDE.md` has no numbered sections |
| Cross-references inside the design folders (`01 §3.1`, `03 §4`, …) | 214 | 25 files: the 24 design-folder files and one code comment (`engine_state.py:8`) |
| Other | 1 | `src/ytmd/launcher.py:11` → a design-folder file's §3 |

External citations of `AGENTS.md`. These numbers can't move:

| Citing file:line | Cites |
|---|---|
| `CLAUDE.md:116` | `AGENTS.md §11` |
| `.tasks/analysis/20260603_refactor-and-restructure/07_recommendations.md:66` | `AGENTS.md §4` |
| `.tasks/analysis/20260828_auto-update-engine/04_proposed_architecture.md:4` | `AGENTS.md §3` |
| `.tasks/analysis/20260828_auto-update-engine/06_implementation_plan.md:20` | "`CLAUDE.md`/`AGENTS.md` §5 pointer" |

Every citation resolves today: each cited number is a `## §N` heading.

### 3.2 Code and config that cite the guides or the design folders

| File:line | Cites |
|---|---|
| `pyproject.toml:4–5` | "See AGENTS.md for the layout and `.tasks/analysis/20260603_refactor-and-restructure/` for the refactor history" |
| `src/ytmd/__init__.py:7` | `.tasks/analysis/20260603_refactor-and-restructure/` |
| `src/ytmd/launcher.py:11` | `.tasks/analysis/20260828_auto-update-engine/03_update_mechanisms_survey.md` §3 |
| `src/ytmd/resilience/clients.yaml:9` | `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md` |
| `src/ytmd/resilience/engine_state.py:8` | `04 §4` (the 20260828 folder) |
| `.github/workflows/ci.yml:6` | `docs/contributing.md#continuous-integration` |
| `.claude/settings.json:5–6` | allow rules that `grep` the headings of `AGENTS.md` and `CLAUDE.md` |

Editing `pyproject.toml` triggers a full CI run. So the plan keeps `AGENTS.md` §3 as a stub that
points to the layout, which keeps the comment in `pyproject.toml:4` true without an edit there.

### 3.3 Anchors

- **Cross-file `file.md#fragment` links: 28.** All resolve except 7 GitHub line anchors (`#L14`
  style) in the 20260603 folder, which are history (`02` §5). The checker's one other hit was its
  own error: it read the period after `ci.yml:6`'s anchor as part of the anchor.
- **Same-file `](#…)` links in Markdown: 74, all resolve.**
- **Anchors other files depend on:**
  - `docs/contributing.md#continuous-integration`, from `AGENTS.md:206`, `CHANGELOG.md:66` and
    `ci.yml:6`;
  - `docs/architecture.md#package-layout`, from `docs/contributing.md:115`;
  - `docs/configuration.md#engine-update-state`, from `docs/contributing.md:42`;
  - each docs page's own table of contents.
- **`AGENTS.md` heading ids under GitHub's slug rules.** No link uses them yet. A future link must
  use these exact ids. `§` and `—` are dropped, which leaves a double hyphen:
  `#1--repository-overview`, `#2--getting-started`, `#3--project-structure`,
  `#4--core-library-conventions-downloaderpy`,
  `#5--the-403--forbidden-problem-read-before-touching-downloads`, `#6--gui--cli-conventions`,
  `#7--ffmpeg`, `#8--dependencies--packaging`, `#9--build-standalone-exe`, `#10--tooling--ci`,
  `#11--task-tracking--changelog`, `#12--working-agreements`.

### 3.4 What the plan keeps stable

1. **`## §1` … `## §12` in `AGENTS.md`:** numbers and titles unchanged. A section whose detail
   moves keeps its heading and a one-line pointer.
2. **Every design-folder path** under `.tasks/analysis/`, because code comments in five files
   cite them. The new index sits beside the folders (`.tasks/analysis/README.md`), not over them.
3. **The headings that carry the anchors in §3.3.**
4. **Released history:** the `[0.2.1]`, `[0.2.0]` and `[v0.1.0]` changelog sections, and the
   dated design folders (except their status line and the `records/` added later).
