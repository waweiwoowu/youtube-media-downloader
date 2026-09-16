# 05 — Risks & Edge Cases

Every way the feature can go wrong, with the mitigation. Ordered roughly by likelihood × impact.

---

## 1. The update didn't actually land in *this* environment ⚠️ (already observed)

**Seen this session:** the user clicked "update" yet stayed on yt-dlp 2026.7.4. Almost certainly the
GUI was running from a **different interpreter** than the one being updated (e.g. a system Python or
a stale shortcut, not `.venv`), or the process wasn't restarted.

- **Mitigations:** always update `sys.executable`'s environment (we do). After update, **show the
  before→after version** ("2026.7.4 → 2026.8.19") so a no-op is obvious. Make the launcher the only
  blessed entrypoint so the running interpreter == the updated interpreter. On startup, log the
  interpreter path + engine version so mismatches are diagnosable.

## 2. Frozen `.exe`: pip is absent — OUT OF SCOPE (`07 Q3`)

`pip install -U` fails inside PyInstaller (`03 §5`), so a frozen build can't self-update its engine.
**This is no longer a risk we carry** — the frozen `.exe` is dropped from scope; the feature targets
source/venv installs only.

- **Residual (trivial) guard:** if the app ever detects `sys.frozen`, don't show a broken "Update"
  action — show a one-line *"this build can't self-update its engine; run from source"* notice.
  That's the whole obligation. No `sys.frozen` update branch, no external engine dir, no sidecar.

## 3. Nightly/`--pre` pulls a broken build

Nightly is fresh but occasionally regresses.

- **Mitigations:** keep **stable** the default; nightly is opt-in. Record `last_known_good_version`
  and offer **rollback** (`pip install "yt-dlp[default]==<ver>"`). Consider "try nightly only when
  stable didn't fix the 403."

## 4. Updating while a download is in progress

Restarting mid-download loses the download; updating files under a busy process can also fail.

- **Mitigation:** the GUI **refuses** the update-restart while a download/fetch thread is active
  ("Finish or cancel the current download first"). The launcher only updates once the GUI has fully
  exited, so no yt-dlp files are in use.

## 5. Update/restart loop

If detection keeps firing (e.g. offline PyPI check misread, or the "newer version" never installs on
a frozen build), the app could nag or bounce every launch.

- **Mitigations:** throttle proactive checks to ≤ once/day via the state file; after an update
  attempt, record it and **don't re-prompt for the same target version**; cap "update→restart" to one
  automatic cycle per launch, then fall through to normal start even if still failing.

## 6. A fresh engine regresses a previously-working video

Updates usually fix, but can change behavior (format selection, a new required PO token).

- **Mitigations:** `last_known_good_version` + one-click rollback; the reactive 403 prompt remains, so
  a *new* breakage still surfaces the same recovery path; never delete the old version until the new
  one is confirmed importable.

## 7. Windows process-handoff quirks

`os.execv` (Option B) can leave the parent `.bat` printing *"Terminate batch job (Y/N)?"*; double
GUI windows if a spawn races.

- **Mitigations:** prefer the **launcher** (Option A) which avoids `execv`; if `execv` is used, launch
  detached from the `.bat` (or have the `.bat` `call` the launcher and exit). Single-instance guard
  (a lockfile/named mutex) to prevent double windows.

## 8. Network / offline / proxy

Checks and updates need the network; some users run behind the app's own proxy field or none.

- **Mitigations:** all proactive checks fail **silently** and never block launch. Reuse the user's
  configured proxy for both the PyPI check and pip (pass `--proxy`/`HTTPS_PROXY`). Clear "couldn't
  reach the update server" messaging on manual attempts only.

## 9. Permissions / AV / global installs

Updating a system or read-only site-packages can hit permission errors; AV sometimes flags
downloaded binaries.

- **Mitigations:** in a venv this is normally fine (user-writable). Detect a read-only environment and
  advise a venv/`--user` install; surface pip's stderr verbatim on failure. For the external-engine-
  dir approach, write only under the per-user state dir.

## 10. `requirements.lock` / reproducibility drift

Auto-updating the running engine makes the live version diverge from the pinned `requirements.lock`.

- **Mitigation:** that's **acceptable and expected** — the lock is for reproducible *dev* installs,
  not the user's live engine (`02 §4`). Document it. Optionally, a dev-only `--write-lock` could
  regenerate the lock deliberately; never do it as part of a user update.

## 11. Security posture

Auto-installing "latest from PyPI" is trust-on-first-use of the yt-dlp maintainers + PyPI. That's the
same trust the project already makes; note it, don't expand it.

- **Mitigations:** install only the pinned package name `yt-dlp[default]` from PyPI (no arbitrary
  URLs except the explicit, user-chosen master channel). Keep master opt-in and clearly labeled.
  Never execute post-update code beyond importing the module.

## 12. Concurrency / double-launch of the updater

Two app instances both deciding to update.

- **Mitigation:** single-instance guard at the launcher; the state file write is last-writer-wins and
  tolerant of a stale lock (timeout).

---

### Risk heat map

| Risk | Likelihood | Impact | Priority |
|---|---|---|---|
| #1 wrong-interpreter no-op | High | High | **Must fix** (version echo + blessed entrypoint) |
| #4 update during download | Medium | High | **Must fix** (refuse while busy) |
| ~~#2 frozen exe no pip~~ | — | — | **Out of scope** (`07 Q3`); trivial `sys.frozen` notice only |
| #5 update loop | Medium | Medium | Fix (throttle + one-cycle cap) |
| #3 nightly regression | Low–Med | Medium | Mitigate (stable default + rollback) |
| #6 fresh-engine regression | Low | Medium | Mitigate (rollback) |
| #7 execv quirks | Med (Option B only) | Low–Med | Avoid via launcher |
| #8–#12 | Low | Low–Med | Handle defensively |
