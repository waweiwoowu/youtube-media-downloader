# 04 — Proposed Architecture

The recommended design for the source/venv install (the common case), with the frozen-`.exe` path
noted where it differs. It keeps the existing module boundaries (`AGENTS.md §3`): pure `core/`,
config-driven `resilience/`, view-only `gui/`, orchestration in `controller`.

---

## 1. Shape at a glance

```
                         ┌──────────────────────────────────────────┐
run_gui.bat / ytmd-gui ─▶│  ytmd.launcher  (thin supervisor, NEW)   │
                         │  loop: spawn GUI child; on exit code 42   │
                         │        run engine update; relaunch        │
                         └───────────────┬──────────────────────────┘
                                         │ spawns / relaunches
                                         ▼
                         ┌──────────────────────────────────────────┐
                         │  ytmd.gui  (view; mostly unchanged)       │
                         │  • startup: controller.check_engine()     │  proactive nudge
                         │  • on unrecoverable 403: existing prompt  │  reactive (shipped)
                         │  • "Update engine" (menu / prompt) ──────▶│  request restart-to-update
                         └───────────────┬──────────────────────────┘
                                         │ uses
                                         ▼
     controller ──▶ resilience/engine.py (update_engine + version/staleness/channel, EXTENDED)
                └─▶ resilience/engine_state.py  (git-ignored state read/write, NEW)
```

Two genuinely new pieces: **`ytmd.launcher`** (supervisor) and **`resilience/engine_state.py`**
(git-ignored state). Everything else is a small extension of code that already exists.

## 2. The restart flow (source/venv, Option A from `03 §4`)

1. User (or the reactive 403 prompt, or the startup nudge) chooses **Update engine**.
2. The GUI does **not** run pip itself. It sets an intent (channel) and **exits with code `42`**
   (`ENGINE_UPDATE_REQUESTED`). It first refuses if a download is in flight (`05 §4`).
3. The **launcher** sees `42`, and — with the GUI now closed — runs `engine.update_engine(channel)`
   in a **small progress window/console**, writes the outcome to the state file, then **loops** and
   spawns a fresh GUI. The new process imports the updated `yt_dlp`.
4. On success the relaunched GUI shows "Engine updated to X — try again." On failure it shows the
   error and starts normally on the old engine (no worse than today).

For users who launch `python -m ytmd.gui` **without** the launcher, fall back to **Option B**
(`os.execv` re-exec) so the feature still works, just less tidily.

## 3. Detection flows

**Reactive (already shipped, keep):** ladder-exhausted 403 → typed `ForbiddenError` → GUI prompt →
step 2 above. This is the guaranteed backstop.

**Proactive (new, cheap):** at GUI startup, off the UI thread, `controller.check_engine()`:
- Always: compute the installed engine's **age**; if older than N days (setting, default ~14) show a
  non-blocking banner: *"Download engine is 40 days old — Update?"*.
- Throttled (≤ once/day via the state file): one `GET pypi.org/pypi/yt-dlp/json` (or nightly feed);
  if a newer version exists, upgrade the banner to *"A newer engine is available — Update?"*.
- Any network failure is swallowed silently — never block or error a launch because a check failed.

## 4. The git-ignored state file (`engine_state.py`)

Purpose is **not** "avoid dirtying git" (an engine update doesn't dirty git — `02 §4`). It is:
throttling, remembering the channel, and rollback info. Location: a per-user dir, e.g.
`%LOCALAPPDATA%\ytmd\engine_state.json` (Windows) / `~/.local/state/ytmd/…` — *outside the repo
entirely*, so there is nothing to ignore or accidentally commit. (If a user insists on an in-repo
file, add it to `.gitignore`; but out-of-repo is cleaner.)

```json
{
  "channel": "stable",                  // "stable" | "nightly"  (user setting)
  "last_check_utc": "2026-08-28T06:00:00Z",
  "last_known_good_version": "2026.8.19",
  "last_update_result": {"ok": true, "version": "2026.8.19", "when": "…"},
  "auto_check": true                     // proactive startup check on/off
}
```

- Schema-versioned and fully optional: if the file is missing/corrupt, fall back to safe defaults
  (channel=stable, auto_check=true, no throttle memory). Never let a bad state file break launch.
- `last_known_good_version` enables a **rollback** action (`pip install "yt-dlp==<ver>"`) if a fresh
  engine regresses (`05 §6`).

## 5. Extensions to `resilience/engine.py`

Small, additive — preserve `update_engine()`'s `(ok, message)` contract used by the CLI/GUI today:

- `update_engine(channel="stable")` → build pip args: `["-m","pip","install","-U","yt-dlp[default]"]`
  plus `--pre` when `channel=="nightly"`. (Wires up the inert `update_channel` knob.)
- `current_version()` (exists) + `installed_age_days()` (new; parse the yt-dlp calendar version).
- `latest_available(channel)` (new; PyPI JSON / nightly feed; returns `None` offline).
- `is_update_recommended(state)` (new, pure-ish) → combines age + latest + last_check to a
  yes/no + reason, so the GUI/CLI just render it.

## 6. CLI parity (`cli.py`)

The CLI should mirror the capability so headless/power users benefit and so it's testable without Tk:

- `ytmd --update-engine [--channel stable|nightly]` — already exists; add `--channel`.
- `ytmd --check-engine` — print installed version, age, whether an update is recommended, exit 0/others.
- The CLI needs no launcher: it's short-lived, so it just prints "updated; re-run your command."

## 7. What deliberately does **not** change

- **`defaults.player_clients` stays `null`.** The `tv`-pin lesson (`01 §5`) is now a rule: never pin
  a fragile client as the happy path. The engine's own default is the happy path.
- **`clients.yaml` remains a fallback lever**, not a routine per-release edit. No auto-writing to it.
- **The pure `core/` and the download path** are untouched; this feature lives in
  `resilience/` + `controller` + a new `launcher`, with only view hooks in `gui/`.
- **The three `.bat` files stay in the repo root** (per the user's turn-2 decision); `run_gui.bat`
  just calls the launcher entrypoint instead of `python -m ytmd.gui` directly.

## 8. How this answers the user's proposal, point by point

| User's idea | Verdict | This design |
|---|---|---|
| Detect if the user should update | ✅ adopt | Reactive prompt (shipped) + proactive startup check (`§3`). |
| Update button stops the GUI | ✅ adopt | GUI exits `42`; launcher updates with GUI closed (`§2`). |
| A "new simple GUI for download/update" | ➖ simplify | A small progress window in the launcher; a whole second GUI is unnecessary. |
| Write the version to a git-ignored `.env` | ✅ reframe | Out-of-repo `engine_state.json` for throttle/channel/rollback — not to dodge git (`§4`, `02 §4`). |
| Auto-restart the GUI after update | ✅ adopt | The launcher's loop *is* the restart (`§2`). |
| Extend `fix/…` → `feat/…` | ✅ | Rename branch; this dir is the feature's design of record. |
