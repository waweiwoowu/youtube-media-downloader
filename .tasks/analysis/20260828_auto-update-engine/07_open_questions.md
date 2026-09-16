# 07 — Decisions (resolved)

**Status: RESOLVED — decisions confirmed by the user on 2026-08-30.**
This file originally posed the open questions with recommendations; the user accepted the
recommendations, with one change: **the frozen `.exe` is dropped from scope entirely** (not
"check-and-notify first" — just out of scope). The Q-numbering is preserved because other files
cross-reference it (`07 Q3`, `07 Q5`, `07 Q6`).

---

### Q1 — Default channel: stable or nightly?
**DECISION: stable by default; nightly one click away** (auto-suggest nightly specifically after a
403 that stable didn't fix). Safe by default, fast when it matters; reversible via the channel
setting + rollback.
*Status 2026-09-15:* stable default + one-click nightly shipped (*Help → Update channel*,
`--channel`); the auto-suggest-nightly part and rollback are post-merge follow-ups F1/F2 (`06`).

### Q2 — Auto-update silently, or always ask?
**DECISION: always ask** (one click). Only the *check/nudge* is automatic (`auto_check`); installs
are never silent. An update forces a restart and hits the network — never do it unprompted.

### Q3 — How far do we support the frozen `.exe`?
**DECISION: dropped — the frozen `.exe` is out of scope for this feature (and being retired
generally).** Confirmed by the user: the PyInstaller `.exe` was built for friends in the past and
was itself the source of the "annoyed on every YouTube update" pain; going forward the user will
**share the GitHub source and have people run `run_gui.bat`** (a plain source/venv install), which is
"cleaner and fast." The user may remove the `.exe`/PyInstaller path entirely later, but that removal
is out of scope here too.

Consequences of dropping it (these simplify the whole feature):
- The auto-update targets **source/venv installs only**, where `pip install -U` works.
- No `sys.frozen` branch, no external-engine-dir vendoring, no sidecar `yt-dlp.exe` — all the hardest
  parts of the survey (`03 §5`, old `06` Phase 4) are **cut**.
- We may keep a *tiny* courtesy: if the app ever detects it's running frozen, show a one-line "this
  build can't self-update its engine — run from source" message. Optional, trivial, non-blocking.

### Q4 — Also self-update the app (`ytmd`), not just the engine?
**DECISION: out of scope for v1.** The feature is about the **engine** (`yt-dlp`). App self-update
(git pull / PyPI) is a separate effort with different risks and doesn't fix 403s.

### Q5 — PO-token provider now, or reserve room?
**DECISION: reserve room now, implement later.** Add a documented, inert `po_token:` section to
`clients.yaml` so `bgutil-ytdlp-pot-provider` can slot in without a redesign; only build it if
fresh-engine + nightly still leaves recurring PO-token 403s (`03 §6`).
*Status 2026-09-15:* deferred with Phase 4 — nothing reserved on this branch (an inert section would
be unused config); revisit only if PO-token 403s recur (`06`, follow-up F3).

### Q6 — Where does the state file live?
**DECISION: out-of-repo per-user dir** (`%LOCALAPPDATA%\ytmd\engine_state.json` on Windows; the XDG
state dir elsewhere). Nothing to `.gitignore`, nothing to accidentally commit. This also fully
settles the user's original "don't dirty git" concern — an engine update touches no tracked file
(`02 §4`).

### Q7 — Naming
**DECISION:** branch **`feat/auto-update-engine`** (already renamed); analysis dir
`20260828_auto-update-engine`; user-facing wording says **"download engine"** (not "yt-dlp" / "ytmd
version"), to avoid the engine-vs-app conflation (`02 §3`).

### Q8 — Restart mechanism (surfaced *after* dropping the `.exe`)
Dropping the frozen `.exe` removed the launcher's main advantage (a clean frozen entrypoint), so the
choice deserved a second look for a **source-only, Windows, `run_gui.bat`-first** app:

- **A. Python launcher module** (`ytmd/launcher.py`) that `run_gui.bat` and `ytmd-gui` both call — it
  supervises the GUI child and updates between runs. One mechanism, cross-platform, **testable**,
  covers every entrypoint. ~40 lines; **no measurable startup cost**.
- **B. `os.execv` self-re-exec** — no new module, but Windows/`.bat` quirks and a rougher "restarting"
  UX.
- **C. `run_gui.bat` supervisor loop** — the batch checks exit code `42`, runs the update, re-launches.
  Zero new modules and closest to the user's original instinct, but Windows-only, not testable, and
  doesn't cover the `ytmd-gui` / `python -m ytmd.gui` entrypoints.

**DECISION: A (python launcher), confirmed 2026-08-30.** The user also clarified a hard constraint:
`run_gui.bat` must stay a **clean one-line bridge** to the Python (it exists only to spare them
`.venv\Scripts\activate` + the command, and "`run_gui.bat`" always refers to the Python it launches).
That *requires* the supervisor/restart logic to live in Python, which **rules out C** (logic in the
`.bat`). So: `run_gui.bat` will call `python -m ytmd.launcher`; all restart/update logic lives in
`ytmd/launcher.py`. See `04 §2`.

---

## Decisions summary

| Q | Decision |
|---|---|
| Q1 channel | **Stable** default; **nightly** one click (auto-suggest nightly after a stubborn 403). |
| Q2 auto vs ask | **Always ask**; only the check is automatic. |
| Q3 frozen exe | **Dropped — out of scope.** Source/venv (`run_gui.bat`) only. |
| Q4 app self-update | **Out of scope** for v1 (engine only). |
| Q5 PO-token provider | **Reserve config room now**, implement later if needed. |
| Q6 state file | **Out-of-repo** per-user dir. |
| Q7 naming | `feat/auto-update-engine`; say **"download engine"** in the UI. |
| Q8 restart mechanism | **Python launcher (A) — confirmed.** `run_gui.bat` stays a one-line bridge to `python -m ytmd.launcher`; no logic in the `.bat` (rules out C). |
