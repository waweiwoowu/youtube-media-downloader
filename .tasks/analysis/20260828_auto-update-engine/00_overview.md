# youtube-media-downloader — Auto-Update Engine Feature Analysis

**Date:** 2026-08-28
**Author:** engineering analysis pass (Claude)
**Branch:** `fix/sabr-403-lead-with-tv-client` → to be renamed `feat/auto-update-engine`
**Scope:** Turn a recurring, manual chore ("YouTube 403'd again → update yt-dlp / edit
`clients.yaml`") into a **feature**: the app detects a stale/failing download engine, updates it
with consent, and relaunches itself cleanly so the fix takes effect. **Target: the source/venv
install (`run_gui.bat`) only** — the frozen PyInstaller `.exe` is **out of scope** (`07 Q3`).
**Status:** **Analysis only. No code changed in this pass.** The fixes described in
`01_session_history.md` (engine bump, `tv` revert, MP4-availability fix, GUI 403 prompt) were made
in earlier turns on this branch and are the *starting point*; this directory plans the feature that
grows out of them.
**Decisions:** all `07` decisions locked on 2026-08-30 — recommendations accepted, the frozen `.exe`
**dropped** (source/venv only), and the restart mechanism confirmed as the **Python launcher**
(`07 Q8`; `run_gui.bat` stays a one-line bridge to `python -m ytmd.launcher`).
**Implementation status (2026-09-15):** Phases 0–3 shipped, plus a post-Phase-3 nudge fix and
pre-merge hardening; every definition-of-done item is met (DoD #3 verified live); Phase 4 is
deferred, and the remaining ideas are listed as post-merge follow-ups in `06`.

---

## 0. How to read this analysis

| File | What it covers |
|------|----------------|
| `00_overview.md` | This file. The pivot from *fix* to *feature*, the strategy in one paragraph, the verdict on the user's proposal, and recommended sequencing. |
| `01_session_history.md` | The full narrative of the chat session that led here — every symptom, wrong turn, and discovery — so the "why" is preserved. Includes the two bugs found and the exact commits. |
| `02_problem_analysis.md` | Why 403s recur (yt-dlp lag → SABR → PO tokens), the **three different "versions"** people conflate (engine vs app vs config), why "edit `clients.yaml` every release" is the wrong mental model, and the key realization that **a pip engine update does not dirty git**. |
| `03_update_mechanisms_survey.md` | Research-backed survey of *how* you can update the engine and restart: `pip -U` (stable/nightly/master), yt-dlp's own `-U` (binary only), why in-process module reload is a dead end, the restart patterns (`os.execv` vs a supervisor/launcher vs a separate updater), the frozen-`.exe` problem, and the PO-token provider option. With sources. |
| `04_proposed_architecture.md` | The recommended design. Evaluates the user's "stop GUI → updater GUI → write `.env` → relaunch" proposal, keeps what's right, fixes what's fragile, and lands on a **launcher/supervisor** architecture with a git-ignored engine state, consent, and channel selection. |
| `05_risks_and_edge_cases.md` | Everything that can go wrong — failed/partial updates, the frozen `.exe`, Windows process handoff, update loops, offline use, `requirements.lock` drift, security — and the mitigation for each. |
| `06_implementation_plan.md` | Phased, risk-rated plan: modules to add, existing code touchpoints, testing strategy, and the branch rename. Keeps the app runnable at every step. |
| `07_open_questions.md` | The decisions only the user can make (default channel, auto vs. consent, frozen-`.exe` scope, whether to also self-update `ytmd`), each with a recommendation. |

---

## 1. The strategy in one paragraph

The overwhelming majority of YouTube 403s are **yt-dlp lagging a YouTube change**, fixed upstream
within hours-to-days. The single highest-leverage, lowest-effort defense is therefore **keeping the
engine current** — not editing config. This feature makes "keep the engine current" *automatic and
safe*: **detect** that the engine is stale or failing (proactively on startup, and reactively on a
403 the ladder can't beat), **update** it with the user's consent (choosing the stable *or* the
faster **nightly** channel), record what we did in a **git-ignored** state file so the repo stays
clean, and **relaunch** the process so the freshly-installed engine is actually loaded. Config
(`clients.yaml`) stays a rarely-touched fallback lever, not a per-release chore.

## 2. Verdict on the user's proposal

The user's instinct is **correct in shape** and one detail is based on a misconception:

- ✅ **"A process restart is required."** Right, and non-negotiable — pip cannot hot-swap the
  already-imported `yt_dlp` module (see `03 §3`). Any update must be followed by a fresh process.
- ✅ **"Track state in a git-ignored file, not a tracked one."** Right instinct. We should keep a
  git-ignored engine/state file (last-checked timestamp, chosen channel, last-known-good version).
- ⚠️ **"Editing `clients.yaml` on every release / git status changing on each update is dumb."**
  **This fear is mostly unfounded.** Updating the engine is `pip install -U yt-dlp`, which writes to
  the venv's `site-packages` — **it does not touch any git-tracked file** (`02 §4`). You do *not*
  need to edit `clients.yaml` per release; the `min_version` bump done this session was a one-off
  advisory note, not a routine step. So the "git dirties on every update" problem largely dissolves.
- 🔧 **"GUI stops → a new updater GUI starts → after download, restart the GUI."** The intent is
  right but "the GUI spawns an updater which spawns the GUI" invites orphaned processes, focus
  stealing, and race conditions. A cleaner realization of the same idea is a **thin launcher/
  supervisor** that owns the GUI as a child and does updates *between* runs (`04 §3`). The
  `os.execv` self-re-exec is a lighter alternative for the source install.

**Bottom line:** build the feature, adopt the launcher pattern instead of GUI-spawns-GUI, and drop
the `.env`-for-versions worry down to a small git-ignored *state* file used for throttling and
channel choice — not for dodging a git-dirtiness problem that doesn't really exist.

## 3. What "prevent 403 forever" realistically means

It is not achievable in an absolute sense — YouTube is an adversary that changes weekly (`02 §2`).
What *is* achievable is making 403s **rare and self-healing**:

1. **Fresh engine, automatically** (this feature) kills the ~80–90% of 403s that are pure yt-dlp lag.
2. **Nightly channel** closes most of the remaining gap — it often carries the YouTube fix days
   before stable (`03 §1`).
3. **A PO-token provider** (`bgutil-ytdlp-pot-provider`) addresses the deeper SABR/PO-token class
   that an update alone can't fix (`02 §2`, `03 §6`). This is the true "endgame" lever and is a
   larger, optional follow-on — the architecture should leave room for it but not block on it.

## 4. Recommended sequencing (see `06` for the itemized version)

1. **Engine state + detection** — a git-ignored state file; a throttled startup "is a newer engine
   available?" check; wire the already-inert `update_channel` knob to real stable/nightly installs.
2. **The launcher/supervisor** — `python -m ytmd` (or `run_gui.bat`) starts a supervisor that runs
   the GUI as a child and performs updates between runs; GUI signals "update & restart" via an exit
   code. Keep a source-install `os.execv` fast path.
3. **Wire detection → the existing 403 prompt** (already shipped this session) and the new startup
   nudge into that restart flow.
4. **(Optional, later) PO-token provider** integration behind a `clients.yaml` toggle.

Steps 1–3 deliver the feature for the source/venv case and are low-risk. Step 4 is the durable
endgame. (The frozen-`.exe` story that used to sit here is **dropped** — `07 Q3`.)
