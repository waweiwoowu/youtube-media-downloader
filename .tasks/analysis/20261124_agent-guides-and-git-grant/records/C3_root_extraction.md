# Record C3 — Phase C3: moves out of `AGENTS.md`

**Date:** 2026-11-24
**Branch:** `docs/agent-guides-restructure-c3-root-moves`, from the umbrella
`docs/agent-guides-restructure` at `bf20d2d` (the C2 merge). Before branching:
`git fetch --prune origin`. The session was on the umbrella with phases left, so it stayed. The
umbrella was level with `origin/docs/agent-guides-restructure`, and `origin/main` was still
`bdc327f`, so there was nothing to merge in.
**Plan:** `08_implementation_plan.md`, Phase C, C3
**Session permission:** the standing grant in `AGENTS.md` §12.

## Commits

| # | Commit | Subject | Files |
|---|---|---|---|
| C3.1 | `2eeaf0a` | `docs(architecture): complete the package layout tree` | `docs/architecture.md` |
| C3.2 | `edce439` | `docs(agents): point section 2 to the docs for setup and commands` | `AGENTS.md` |
| C3.3 | `9ffb20f` | `docs(agents): point section 3 to the package layout in the docs` | `AGENTS.md` |
| C3.4 | `ff43385` | `docs(agents): move the resilience internals to an area rule` | `AGENTS.md`, `.claude/rules/resilience.md` |
| C3.5 | `4e8066d` | `docs(agents): move the GUI-only rules to an area rule` | `AGENTS.md`, `.claude/rules/gui.md` |
| C3.6 | `92c5f05` | `docs(agents): point section 9 to the build steps in the docs` | `AGENTS.md` |
| C3.7 | `a524877` | `docs(agents): move the test rules to an area rule` | `AGENTS.md`, `.claude/rules/tests.md` |
| C3.8 | `39bc198` | `docs(agents): move the CI-file rule to an area rule` | `AGENTS.md`, `.claude/rules/ci.md` |
| C3.9 | `96fb285` | `docs(contributing): link the conventions to their rules` | `docs/contributing.md` |
| C3.10 | (this commit) | `docs(analysis): record C3` | this file, `.tasks/analysis/README.md` |

C3.2–C3.8 are moves only. The text is word for word, and the only new text in `AGENTS.md` is one
stub line per section that lost detail. C3.1 is the docs-tree fix the plan asks for before the
tree goes. C3.9 is the rewording the plan keeps separate. Each rules file is created with its
`paths:` frontmatter in the same commit as its move. The sub-branch is merged into the umbrella with
`git merge --no-ff` after C3.10.

## The moves

**Old place** is a line range of `AGENTS.md` at `bf20d2d`. Unit IDs are `units.py`'s
(`records/01_measurements.md` §2). **Check** is the audit script's result: the block is found in
its destination exactly as it was, and no longer in `AGENTS.md`.

| Unit | Old place | What | New home | Check |
|---|---|---|---|---|
| A37 | §5 L118 | "How it works (`resilience/`):" | `.claude/rules/resilience.md` | verbatim, 29 chars |
| A38 | §5 L119–122 | `config.py` / `strategies.py` / `policy.py` / `engine.py` roles | `.claude/rules/resilience.md` | verbatim, 354 |
| A39 | §5 L123–124 | UA headers off by default; `user_agents.enabled` | `.claude/rules/resilience.md` | verbatim, 128 |
| A41 | §5 L128–136 | Engine self-update: launcher, exit 42, channel, state outside the repo, frozen builds | `.claude/rules/resilience.md` | verbatim, 834 |
| A46 | §6 L148–149 | The GUI view is view-only; `root.after`; never block the Tk loop | `.claude/rules/gui.md` | verbatim, 193 |
| A48 | §6 L152–153 | The supervised GUI never runs pip; `YTMD_LAUNCHER=1`; exit 42 | `.claude/rules/gui.md` | verbatim, 191 |
| A64 | §10 L195–197 | Tests: the `network` marker; pure modules offline; tests never touch the engine state | `.claude/rules/tests.md` | verbatim, 261 |
| A68 | §10 L205–207 | Never negate a path a check reads; remove the filters if checks become required | `.claude/rules/ci.md` | verbatim after removing its two-space sub-bullet indent, 211 |

## The duplicates deleted

Each line of the four command blocks is checked line by line. **Check** is the number of its key
phrases found in the named section of the page.

| Unit | Old line | Line (abridged) | Found in | Check |
|---|---|---|---|---|
| A14 | §2 L32 | `python -m venv .venv` | `docs/installation.md` "Install from a checkout" | 1/1 |
| A14 | §2 L33 | `.venv\Scripts\activate  # Windows  (source .venv/bin/activate elsewhere)` | `docs/contributing.md#dev-setup` | 2/2 |
| A14 | §2 L34 | `pip install -e ".[dev]"  # app + dev tooling` | `docs/installation.md` "Install from a checkout" | 2/2 |
| A17 | §2 L43 | `ytmd-gui  # GUI via the launcher (= python -m ytmd.launcher)` | `docs/usage.md` L20–21 (`ytmd-gui`, and `python -m ytmd.launcher` "the same, from a shell") | 2/2 |
| A17 | §2 L44 | `ytmd <url> --mp3 --mp4 -o ./out  # CLI download` | `docs/index.md` "Quick reference" | 2/2 |
| A17 | §2 L45 | `ytmd <url>  # CLI extract-only (title + available formats)` | `docs/index.md` "Quick reference" | 2/2 |
| A17 | §2 L46 | `ytmd --check-engine  # engine version + whether an update is recommended` | `docs/index.md` "Quick reference" | 2/2 |
| A17 | §2 L47 | `ytmd --update-engine  # update yt-dlp (--channel nightly for pre-releases)` | `docs/index.md` "Quick reference" | 2/2 |
| A20 | §3 L55 | `src/ytmd/` | `docs/architecture.md#package-layout` | 1/1 |
| A20 | §3 L56 | `__init__.py  # re-exports YouTubeMediaDownloader, __version__` | same | 3/3 |
| A20 | §3 L57 | `__main__.py  # python -m ytmd -> cli.main` | same | 2/2 |
| A20 | §3 L58 | `cli.py  # argparse CLI (download, --check-engine, --update-engine)` | same | 1/1 |
| A20 | §3 L59 | `controller.py  # DownloadController: orchestration shared by GUI + CLI` | same | 2/2 |
| A20 | §3 L60 | `downloader.py  # YouTubeMediaDownloader — the core orchestrator` | same | 1/1 |
| A20 | §3 L61 | `errors.py  # typed exception hierarchy + friendly_message / is_forbidden` | same | 2/2 |
| A20 | §3 L62 | `launcher.py  # supervisor: runs the GUI, applies engine updates between runs` | same | 1/1 |
| A20 | §3 L63 | `core/  # url.py, sanitize.py, formats.py, quality.py (pure domain logic)` | same | 6/6 |
| A20 | §3 L64 | `resilience/  # the 403 story + the engine updater (clients.yaml, policy, engine, …)` | same (C3.1) | 4/4 |
| A20 | §3 L65 | `postprocess/  # ffmpeg.py (discovery + configure_ffmpeg), convert.py (mp3->wav)` | same | 5/5 |
| A20 | §3 L66 | `gui/  # app.py (Tk view), __init__/__main__` | same (`__init__.py`: C3.1) | 4/4 |
| A20 | §3 L67 | `tests/  # pytest (unit/), conftest.py` | same (C3.1) | 1/1 |
| A20 | §3 L68 | `scripts/  # fetch_ffmpeg.py, build_exe.py, launch_gui.py` | same (C3.1) | 1/1 |
| A20 | §3 L69 | `docs/  # human-facing guides (start at docs/index.md)` | same (C3.1) | 1/1 |
| A20 | §3 L70 | `pyproject.toml  # packaging + tool config; requirements.lock is the pinned set` | same (C3.1) | 1/1 |
| A60 | §9 L183 | `python scripts/fetch_ffmpeg.py  # ffmpeg.exe at repo root` | `docs/contributing.md#building-the-standalone-exe` | 2/2 |
| A60 | §9 L184 | `python scripts/build_exe.py  # -> dist/YouTubeMediaDownloader.exe` | same | 1/1 |

**The two trees, before C3.1.** The `docs/architecture.md` tree already had every `src/ytmd/` entry
of the `AGENTS.md` tree, in more detail. It lacked five lines (`gui/__init__.py` and the top-level
`tests/`, `scripts/`, `docs/` and `pyproject.toml`) and the words "the engine updater" in the
`resilience/` comment. C3.1 added them, with the `AGENTS.md` comments word for word.
`gui/__init__.py` reads "re-exports main", which is what the file does. No test reads
`docs/architecture.md` (`TEST_INPUTS` is empty).

**Also removed, structural:** the eight code fences of those four blocks; the `### Run` heading,
which A17 left empty; and blank lines. The audit's diff check finds no other removed line.

## The stubs: the only new lines in `AGENTS.md`

| Section | Stub |
|---|---|
| §2 (`### Setup`) | Setup and commands: `docs/installation.md`, `docs/usage.md`, `docs/contributing.md#dev-setup`. (`06` §2.1, word for word) |
| §3 | The package layout: `docs/architecture.md#package-layout`. |
| §5 | How it works, UA headers and engine self-update: `.claude/rules/resilience.md`. |
| §6 | - **GUI view and the supervised GUI:** `.claude/rules/gui.md`. |
| §9 | Build steps: `docs/contributing.md#building-the-standalone-exe`. |
| §10 | - **Tests:** `pytest` (offline by default); the test rules: `.claude/rules/tests.md`. |
| §10 (CI) | a sub-bullet: the rules for editing the CI files: `.claude/rules/ci.md`; |

All twelve `## §N` headings are unchanged. Kept in place: §2 "Prerequisites" and the `.bat`
paragraph; §3's module boundaries; §5's update-then-config steps, the typed ladder-exhausted
`ForbiddenError` (A40) and both design pointers; §6's shared controller and CLI bullets; §9's
`build.bat` and frozen-engine paragraph; §10's Lint/type bullet, the CI paragraph, and the
`TEST_INPUTS` and merge-order sub-bullets.

## The rules files

| File | `paths:` | Tracked files matched | Size | Bullets (content + globs) |
|---|---|---|---|---|
| `.claude/rules/resilience.md` | `src/ytmd/resilience/**/*`, `src/ytmd/launcher.py`, `src/ytmd/downloader.py` | 8, 1, 1 | 1,473 | 3 + 3 |
| `.claude/rules/gui.md` | `src/ytmd/gui/**/*` | 3 | 440 | 2 + 1 |
| `.claude/rules/tests.md` | `tests/**/*` | 19 | 311 | 1 + 1 |
| `.claude/rules/ci.md` | `.github/**/*` | 3 | 254 | 1 + 1 |

- Each glob is checked twice: the audit's own matcher (`**/` = any depth, `*` = one segment) and
  git's `:(glob)` pathspec. Both give the counts above.
- Each body holds the template's title line (`# <area>: rules`) and moved blocks only. The audit
  counts zero other lines. The remaining template headings arrive with C4's shape commit.
- `.claude/**` is `none` for the CI planner and negated in `ci.yml`, so the files start no run.

## C3.9: the Conventions of `docs/contributing.md`

The eight bullets restated 13 rules (`03` §2). Each now names its topic and links to the section
of `AGENTS.md` that holds the rule:

| Topic | Old wording (abridged) | Link | The rule there |
|---|---|---|---|
| Branches, commits, pushes; commit format | grant summary; "Conventional Commits, no emojis" | §12 | the grant; step 4 |
| The public API | "Preserve the public API … so the GUI/CLI keep working" | §4 | "Public API (keep stable …)" |
| 403 fixes | "update `yt-dlp` and edit `clients.yaml` before touching extraction code" | §5 | steps 1–2 |
| What not to reintroduce | ladder; per-format methods; UTF-16 `requirements.txt`; `ffmpeg.exe`; `basicConfig` | §5, §4, §8, §7, §4 | "do not re-hard-code a ladder"; "Don't reintroduce per-format methods"; "Do **not** reintroduce … `requirements.txt`"; "`ffmpeg.exe` is **not** committed"; "the library only does `logging.getLogger`" |
| Docs that match the behavior | "update the relevant page here and the top-level docs" | §1 | "keep `docs/` in sync when behavior changes" (also §12 step 5) |
| The changelog | "Add to `[Unreleased]` …" | §11 | the changelog rule |
| What never to commit | `downloads/`, `dist/`, `build/`, `__pycache__/`, the venv, `ffmpeg.exe` | §12 | the never-list |

- Every link resolves to a heading (`citations.py`, below), and each label's `§N` matches its
  anchor's number (14 of 14 `AGENTS.md` section links in `docs/`).
- Kept for people: Library API, Configuration, Troubleshooting, the `clients.yaml` link,
  Conventional Commits, `CHANGELOG.md`, Keep a Changelog, SemVer.
- Code spans the section no longer shows, all in `AGENTS.md` at the linked section: `yt-dlp` (§5),
  `clients.yaml` (§5), `[Unreleased]` (§11, §12), `downloads/`, `dist/`, `build/`, `__pycache__/`
  (§12).
- Before the push, C3.9 was amended once (local only) to restore the `clients.yaml` link, which the
  first wording had dropped.

## Gate

Scripts: `citations.py` from `records/02_scripts.md`, word for word, run on the blobs of each rev
through a small wrapper; the C3 audit script and a blob-size helper in the session scratchpad (not
committed). The audit script was written at C3.4. It ran on the staged tree before C3.4–C3.8, and
on `HEAD` after C3.9, which covers C3.2 and C3.3 as well (C3.2's lines were also found by `grep`
before that commit). The staged run after C3.8 and the `HEAD` run give the same output.

### Audit summary (exit 0)

```
1. moves: 8 of 8 verbatim (A68 after removing its sub-bullet indent); all gone from AGENTS.md
2. duplicates: 26 of 26 lines with every key phrase at the docs page; all gone from AGENTS.md
3. diff: removed lines outside the listed blocks: 0; added lines: 7, all listed stubs;
   ## headings unchanged: 12
4. rules files: 4 with paths: frontmatter; 6 globs, each matching tracked files; bodies hold
   only the title and moved blocks
5. code spans of the removed text: 29, all found in the new set (AGENTS.md, CLAUDE.md,
   .claude/rules/*.md, docs/*.md)
== 0 failure(s)
```

### Citations (`citations.py` on blobs; before = umbrella `bf20d2d`, after = C3.9 `96fb285`)

| | Before | After |
|---|---|---|
| `AGENTS.md §N` citations (all resolve) | 141 in 24 files | 140 in 24 files |
| Unresolved `§N` citations | 0 | **0** |
| "Other" `§` mentions (not checked by the script) | 3 in 2 files | 13 in 4 files |
| Cross-file anchors checked / unresolved | 73 / 19 | 85 / 19 |
| Same-file anchors checked / unresolved | 79 / 3 | 79 / 3 |

- **−1 `AGENTS.md §N`, +1 "other":** "(see §5)" moved with A48 from `AGENTS.md` into
  `.claude/rules/gui.md`, where the script doesn't classify a bare `§5`. It still means `AGENTS.md`
  §5, which loads with every rules file (see deviation 5).
- **The other +9 "other":** C3.9's links whose label is a bare `§N`, checked by the anchor pass
  and by the label check above.
- **+12 anchors, all resolving:** 9 net from C3.9, and the stubs `docs/contributing.md#dev-setup`,
  `docs/architecture.md#package-layout` and `docs/contributing.md#building-the-standalone-exe`.
  (`docs/status.md#hosts` moved with A68 and is still counted once.)
- **No new unresolved anchor**: the 19 + 3 are the same entries as on the umbrella.

### Sizes and bullet counts (blobs)

| File | Rev | Lines | Chars | Bullets |
|---|---|---|---|---|
| `AGENTS.md` | umbrella (`bf20d2d`) | 291 | 16,439 | 56 |
| `AGENTS.md` | C3 | 239 | 12,867 | 52 |
| `CLAUDE.md` | both | 26 | 1,541 | 9 |
| `.claude/rules/*.md` (4) | C3 | 56 | 2,478 | 7 + 6 globs |
| `docs/architecture.md` | before / after | 247 / 252 | 13,564 / 13,915 | 19 / 19 |
| `docs/contributing.md` | before / after | 204 / 212 | 11,618 / 12,065 | 39 / 38 |
| **Launch set** | umbrella (`bf20d2d`) | | **17,980** | |
| **Launch set** | C3 | | **14,408** | |

- **Bullets:** `AGENTS.md` lost the seven moved bullets (A38, A39, A41, A46, A48, A64, A68) and gained
  three stub bullets (§6, §10 Tests, §10 CI): 56 − 7 + 3 = 52. The rules files hold those seven.
- **`AGENTS.md`:** −3,572 characters (−22%). The rules files hold 2,478 characters that load only
  with a matching file.
- **Against D1** (≤ 12,500 characters, about 5,200 tokens): the launch set is down 3,572, to
  14,408. **C5 must cut another 1,908** from `AGENTS.md` (12,867 now, so at most 10,959). C4
  changes only the rules files. `06` §2.1 expects `AGENTS.md` at about 9,500–10,500 after C5.

### Other checks

- `ruff check .` and `mypy src`: pass. `pytest -q`: 172 passed. `node --test ".claude/hooks/*.test.mjs"`:
  205 passed.
- `git diff --name-status bf20d2d...HEAD` after C3.9: `A` the four rules files; `M AGENTS.md`,
  `docs/architecture.md`, `docs/contributing.md`. C3.10 adds this file and the index row.
- `ci_plan.py` classifies every changed path `none` (`*.md`, `docs/*`, `.claude/*`), and no test reads
  them. **CI:** none expected for C3.
- **No doc made wrong.** `docs/status.md` and `docs/releasing.md` cite `AGENTS.md` §10 for the gate,
  which still names pytest, ruff and mypy. `pyproject.toml:4` ("See AGENTS.md for the layout")
  stays true through the §3 stub.

## Deviations and readings of the plan

1. **`TEST_INPUTS` (A67) stays in §10.** `06` disagrees with itself here. §2.1 keeps it in §10 as a
   cross-cutting rule, and §4 lists it among the tests-area units. The C3 table moves only "CI-file
   sub-bullets" to the CI rule, and that file loads only for `.github/` files, which a session
   adding a test doesn't touch first. Leaving it in the always-loaded file loses nothing. C4 may
   point to it from `tests.md`. If the owner prefers the tests file as its one home, it moves in C4
   with an audit row.
2. **"CI-file sub-bullets" read as A68 alone.** The merge-order sub-bullet (A69) is an owner rule
   that `06` §2.1 keeps in §10. Its "detail" (the `verified-tree` skip) is that rule's reason, so
   it stays with it.
3. **A40 stays in §5,** as `06` §2.1 keeps it. Its closing "through the restart flow below" now
   reaches that flow through the §5 stub. That's a C5 wording item: name
   `.claude/rules/resilience.md`.
4. **The moved text keeps its old punctuation.** A68 starts in lower case and ends with ";", as it
   did as a sub-bullet. C4's tightening rewrites both.
5. **`.claude/rules/gui.md` says "(see §5)".** Rules files load beside `AGENTS.md`, so it reads as
   `AGENTS.md` §5. But the exit-42 detail it points to now lives in `.claude/rules/resilience.md`.
   That's a C4 tightening item for `gui.md`.
6. **Globs are written `dir/**/*`**, the "all files under" form in Claude Code's own examples, where
   `06` §4 writes the area as `dir/**`. Both match the same tracked files here.
7. **Each rules file has its title line now.** The other template headings come in C4, as the plan
   says.
8. **The §10 Tests stub names `pytest` (offline by default).** Without it, the always-loaded gate
   would name only ruff and mypy until C5.
9. **Left for C5,** because the C3 table doesn't list them, though `06` §2.1 sends them out of
   `AGENTS.md`:
   - §10's CI paragraph (one job, billing, the planner, Python versions, docs-only runs), which
     duplicates `docs/contributing.md#continuous-integration` (448 characters up to its "Rules"
     line);
   - §8's dependency list;
   - §5's playbook steps, which `06` reduces to the one-line order rule;
   - §2's prerequisites. Their facts are in `docs/installation.md#prerequisites`, but the 3.10
     floor is also a constraint on the code, which C5 should keep as a rule.

   C5 is a rewording pass, so any of these it drops needs an audit row. Together with the
   rule-shape rewording they are where the 1,908 characters come from.

## Not verified here

- **That the rules load.** Reading `src/ytmd/gui/__init__.py` in this session didn't load
  `.claude/rules/gui.md`. The files were created after the session started, and Claude Code likely
  reads the rules folder at launch, so this proves nothing either way. Phase D step 5, in a fresh
  session, checks for a `Loaded .claude/rules/<area>.md` line.
- **Token counts:** `/context all` on `main` after the umbrella merges (Phase D, step 4).

## Next

C4 on `docs/agent-guides-restructure-c4-area-guides`, from the umbrella: give each rules file the
template headings (moves only), then tighten each file in its own commit. Carry deviations 1, 4
and 5 into it.
