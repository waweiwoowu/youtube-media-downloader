# 01 — Session History: how a "fix" became a "feature"

This records the full arc of the 2026-08-28 working session, because the *why* behind the feature is
easy to lose. It is deliberately blow-by-blow, including the wrong turns — those are the most
instructive part.

---

## 1. The starting symptom (user report #1)

The user tried to download a YouTube clip as **MP4** and got a wall of `HTTP Error 403: Forbidden`.
The log showed the app's config-driven 403 recovery ladder walking:

- `cookies_chrome` / `cookies_firefox` / `cookies_edge` → all failed (locked Chrome/Edge cookie DBs,
  yt-dlp#7271; no Firefox installed).
- `client_android` → **"succeeded"** — but only by grabbing format **18** (360p progressive), because
  the `android` client's good formats were skipped (`SABR-only streaming experiment`) and `ios`
  needed a PO token. The MP4 request `401+251` (4K + opus) 403'd mid-download at 27.5%, then the
  ladder silently delivered a **360p** file and reported success.

Two problems were visible: (a) the 403 itself, and (b) a **silent catastrophic quality
downgrade** — the ladder treated a 360p progressive fallback as a "win".

## 2. First fix attempt — lead with the `tv` client (turn 1)

Reasoning at the time: YouTube's SABR experiment breaks `android`/`android_vr`/`web`; the `tv` client
was reputed to still serve plain HTTPS DASH. So `clients.yaml` was edited to:

- `defaults.player_clients: [tv, web_safari]` — pin the happy path to `tv`.
- Reorder the ladder so **client swaps came before cookies**, keeping `android`/`ios` (progressive)
  and the explicit `format_fallback` genuinely last.

Tests/docs/CHANGELOG updated; verified only at the unit level (could not hit YouTube from the
analysis box). **Committed as `be30dd3` — "fix(resilience): lead with tv client so SABR 403s don't
fall back to 360p".** *This later proved to be the wrong lever* (see §5).

## 3. A detour that clarified the real goal (turn 2)

The user asked to add an `update.bat` in a new directory and move `build.bat`/`install.bat`/
`run_gui.bat` there. Mid-turn they course-corrected twice:

1. "Better to run `ytmd --update-engine` inside `run_gui.bat` when it 403s, rather than a new
   `update.bat`."
2. Clarified that by "`run_gui.bat`" they meant **the Python GUI (`ytmd.gui`) / core scripts**, not
   the batch file — and to keep the three `.bat` files where they are.

Key realization surfaced here: **a `.bat` file cannot observe a 403 that happens inside the running
GUI**, and **`pip install -U` cannot hot-reload the already-imported `yt_dlp`** — an update needs a
restart. So the update affordance belongs in the app, and the honest UX is "update → restart → retry".

Implemented instead:
- A **ladder-exhausted 403 is now re-raised as a typed `ForbiddenError`** (carrying the friendly
  "update the engine" message) instead of a bare `Exception`, so the front-end can branch on type.
- The **GUI offers to update the engine** when a fetch/download hits an unrecoverable 403
  (`_offer_engine_update`), and the update-success dialog now says a restart is required.
- The three `.bat` files were left untouched in the repo root.

**Committed as `3f366dd` — "feat(gui): offer to update the download engine when a 403 blocks a
download".** This is, in hindsight, the seed of the feature this directory now plans.

## 4. The regression report (user report #2)

After updating (via the dialog) and clicking through, the user hit a **new** error, looping:

```
[youtube] dzwuR99Ry98: Downloading tv player API JSON
ERROR: [youtube] dzwuR99Ry98: The page needs to be reloaded.
```

…repeated. "It keeps looping. I don't think the 403 error is fixed."

## 5. Root-cause dig — and finding two bugs (turn 3)

Diagnosis on the analysis box (yt-dlp updated to latest, then the video probed with several clients):

| Fact discovered | Meaning |
|---|---|
| Installed engine was **yt-dlp 2026.7.4**; latest stable was **2026.8.19** | The engine was ~8 weeks stale — the true root cause. |
| On 2026.8.19, the **DEFAULT** client returned **48 formats, up to 2160p (4K), with real URLs** | yt-dlp's own default works fine on a current engine. |
| On 2026.8.19, forcing **`tv`** → "The page needs to be reloaded"; **`web_safari`/`web`/`mweb`** → "format not available"; **`android`** → only 360p | **The `be30dd3` "lead with `tv`" change was actively harmful** — it pinned the happy path to a client that *fails extraction*, and because a non-403 error on the first attempt *fails fast*, the ladder never even ran. Hence the loop. |

**Bug #1 (regression I introduced):** pinning `defaults.player_clients` to `tv`/`web_safari` breaks
extraction on a current engine. **Fix:** revert `defaults.player_clients` to `null` (use yt-dlp's own
default), keep a tolerant client-swap ladder, bump advisory `min_version` to `2026.8.19`.

**Bug #2 (latent, revealed by the engine update):** `get_available_formats()` reported `mp4: False`
for the video. It only considered MP4 available if a **single combined** video+audio stream existed —
but modern YouTube serves **separate** DASH video/audio streams (0 combined here), which the app
already merges. So the GUI would have refused the MP4 with "MP4 format is not available". The old
engine's 360p combined stream (format 18) had been masking this. **Fix:** MP4 is available whenever
any video stream exists.

### Verification (end-to-end, against the real video)
- Engine updated 2026.7.4 → **2026.8.19**.
- App MP3 path: **3 MiB fetched → 4.68 MB `.mp3`, no 403.**
- App MP4 merge path (capped to 144p to stay small): separate video+audio → **merged `.mp4`, no 403.**
- `available_formats` for the video: **`{mp4: True, mp3: True, wav: True}`**.
- 66 unit tests pass; ruff + mypy clean.

These fixes (revert + MP4 availability + tests + docs + CHANGELOG) were left **uncommitted** at the
end of turn 3 (7 files), pending the branch decision.

## 6. Confirmation and the pivot (user report #3 → this analysis)

The user confirmed success — a full **4K MP4 downloaded** on the real GUI:

```
[info] dzwuR99Ry98: Downloading 1 format(s): 401+251
[download] 100% of 288.43MiB ... [Merger] Merging formats into "...ANTIFRAGILE... .mp4"
```

Then they raised the real ask: *YouTube keeps changing; fixing this by hand every time is painful.
Make updating automatic so we "prevent 403 forever."* Proposed a detect → updater-GUI → git-ignored
`.env` → auto-restart flow, asked to **rename the branch `fix/… → feat/…`** and extend scope from a
fix to a feature, and requested this **analysis-only** pass first.

## 7. The through-line

Every hard-won lesson of this session points the same way:

1. **The engine is the lever.** Both failures the user saw (the SABR 403 and "the page needs to be
   reloaded") were **stale-engine** symptoms, cured by an update. My config edits either didn't help
   or actively hurt.
2. **Restart is mandatory** after an update — the whole UX must be built around it.
3. **Config is a fallback, not a routine knob** — and a pip engine update doesn't dirty git.

So the feature is: *make "keep the engine fresh, then restart" a first-class, mostly-automatic
capability.* The rest of this directory designs it.

## 8. Commit trail (for reference)

| Commit | Content | State |
|---|---|---|
| `be30dd3` | `fix(resilience): lead with tv client…` | Committed — **partly reverted** in turn 3 (the `tv` base pin was wrong; ladder reorder retained). |
| `3f366dd` | `feat(gui): offer to update the download engine when a 403 blocks a download` | Committed — **kept** (typed `ForbiddenError` + GUI prompt; seed of this feature). |
| _(uncommitted, turn 3)_ | Revert `tv` base → `null`; fix `get_available_formats` MP4; `min_version` 2026.8.19; tests/docs/CHANGELOG | Pending the branch rename + a commit. |
