# 03 — Update & Restart Mechanisms: a survey (with research)

This is the "how could we do it" menu. Each option is rated on fit for our two install shapes:
**(S) source/venv install** (the dev + `install.bat` path) and **(F) frozen `.exe`** (PyInstaller,
`build.bat`). Sources for the yt-dlp facts are listed at the bottom.

---

## 1. Updating the engine — the channels

yt-dlp ships three release channels; the choice matters because 403 fixes land on nightly first.

| Channel | Cadence | Install (pip) | When to use |
|---|---|---|---|
| **stable** (default) | ~monthly | `pip install -U "yt-dlp[default]"` | Conservative default. |
| **nightly** (yt-dlp's *recommended* channel for regular users) | any day the code changes, ~pre-midnight UTC | `pip install -U --pre "yt-dlp[default]"` | **Best fit for "prevent 403".** Carries the YouTube fix days before stable. |
| **master** | per-commit | `pip install --force-reinstall "yt-dlp[default] @ https://github.com/yt-dlp/yt-dlp/archive/master.tar.gz"` | Bleeding edge; needs build tooling. Overkill for us. |

Key facts (from the yt-dlp wiki / docs):

- **yt-dlp's own `-U` self-updater updates only the *standalone binary*, not pip installs.** A pip
  install (our source case) must update via `pip install -U`. This is exactly what our
  `resilience/engine.update_engine()` already does — good, and it means the currently-inert
  `clients.yaml: engine.update_channel` knob can be wired up simply by adding `--pre` for nightly.
- Our `pyproject` depends on `yt-dlp[default]`, so updates should preserve the `[default]` extra
  (brotli/certifi/mutagen/websockets), i.e. update `"yt-dlp[default]"`, not bare `yt-dlp`.

**Recommendation:** make the channel a setting (default **stable**, one-click **nightly**), and have
`update_engine()` build the pip args from it (`--pre` for nightly). This finally gives the
`update_channel` YAML field a real effect.

## 2. Detecting that an update is warranted

| Signal | How | Cost | Notes |
|---|---|---|---|
| **Reactive — a 403 the ladder can't beat** | Already implemented: ladder-exhausted → typed `ForbiddenError` → GUI prompt (`01 §3`) | free | The safety net. Fires exactly when it matters. |
| **Proactive — newer version on PyPI** | Query `https://pypi.org/pypi/yt-dlp/json` (stable) or the yt-dlp nightly release feed; compare to `yt_dlp.version.__version__` | 1 HTTPS call, **throttle to ≤ once/day** via the state file | Prevents the 403. Must be non-blocking and fail-silent offline. |
| **Proactive — "engine older than N days"** | Compare installed version's date to today | free (no network) | Cheap nudge even offline: "engine is 40 days old; consider updating." |

**Recommendation:** do both proactive checks cheaply (age-based, no network) plus a throttled PyPI
check, and keep the reactive prompt as the guaranteed backstop.

## 3. Why in-process update *cannot* just "take effect" — the restart requirement

`pip install -U yt-dlp` rewrites files on disk, but the running Python process has **already
imported** `yt_dlp` (dozens of submodules, plus C-extension deps like brotli). You cannot reliably
swap that live:

- `importlib.reload(yt_dlp)` reloads one module object but leaves stale references, half-reloaded
  submodules, and already-bound imports throughout our code and yt-dlp's — a classic source of
  heisenbugs. **Not viable.**
- Therefore **every update must be followed by a fresh process.** This is the pivotal constraint the
  whole UX is built around, and it's why the user's "restart" instinct is right.

## 4. Restart patterns (the heart of the design)

### Option A — Launcher / supervisor process ✅ (recommended)
A thin long-lived parent owns the GUI as a child:

```
run_gui.bat / ytmd-gui  ->  python -m ytmd.launcher
    loop:
        code = run  python -m ytmd.gui   (child process; inherits console)
        if code == UPDATE_REQUESTED(42):
            run the engine update (visible progress)     # GUI is closed here — no file-in-use risk
            continue                                      # relaunch a fresh GUI with the new engine
        else:
            break
```

- **(S)** clean. **(F)** clean *if* the launcher is the frozen entrypoint (PyInstaller `--onefile`
  can re-exec itself).
- No orphan processes, no GUI-spawns-GUI handoff, update happens while the GUI is *not* running.
- Cost: one new tiny module + making `run_gui.bat`/entrypoints call it.

### Option B — `os.execv` self-re-exec (lighter, source-friendly)
The GUI runs the update in a subprocess (with a small progress window), then replaces its own
process image:

```python
update_engine(channel)                 # blocking subprocess, GUI shows progress
os.execv(sys.executable, [sys.executable, "-m", "ytmd.gui"])   # fresh process, re-imports yt_dlp
```

- **(S)** works well. **(F)** `sys.executable` is the *bundled exe*, and `os.execv` on Windows has
  quirks (the launching `.bat` can print "Terminate batch job (Y/N)?"). Usable but rougher.
- No supervisor needed. Slightly more magic; harder to show a clean "restarting…" UX.

### Option C — GUI spawns updater, updater spawns GUI (the user's literal proposal)
- Works, but is the most failure-prone: two handoffs, potential orphans/duplicate windows, focus
  stealing, and races if the user reopens the app mid-update. Recommend folding its *intent* into
  Option A.

### Option D — Detached "restart helper" script
GUI writes a request file and launches a tiny helper (`.py`/`.bat`) that waits for the GUI to exit,
updates, and relaunches. Essentially a one-shot supervisor. Fine, but Option A generalizes it.

**Recommendation:** **Option A (launcher/supervisor)** as the primary, with **Option B (`os.execv`)**
as a fallback/`--no-launcher` path for source users who run `python -m ytmd.gui` directly.

## 5. The frozen `.exe` problem (the genuinely hard case)

> **Decision (2026-08-30): out of scope — the frozen `.exe` is dropped (`07 Q3`).** The survey below
> is retained for reference/rationale only; none of it will be built. The feature targets source/venv
> installs, where `pip -U` works. The only residual is a one-line "run from source" notice if the app
> ever detects `sys.frozen`.

PyInstaller bundles `yt_dlp` *inside* the exe. Consequences:

- **No pip** in the frozen runtime → `pip install -U` fails (our `update_engine()` already returns
  *"Could not run the updater"* there).
- **`yt-dlp -U` doesn't apply** — that self-updater is for yt-dlp's *own* standalone binary, not a
  module baked into someone else's exe.

Workable strategies (pick in `07 Q3`):

1. **External engine directory (override).** Keep the bundled yt-dlp as a floor, but at startup
   prepend a **git-ignored, user-writable** dir (e.g. `%LOCALAPPDATA%\ytmd\engine\`) to `sys.path`.
   "Update" = download the latest `yt-dlp` wheel/zip into that dir; on restart it shadows the bundled
   copy. This unifies (S) and (F) *and* is exactly the "git-ignored engine state" the user imagined —
   for a real reason. More engineering (dependency vendoring, integrity checks).
2. **Check-and-notify only for frozen builds.** The exe detects staleness and tells the user to grab
   a new `ytmd` release (which rebundles a fresh yt-dlp). Simplest; weakest "forever" story.
3. **Ship yt-dlp as a sidecar binary** (the official standalone `yt-dlp.exe`) that our app invokes,
   and use its native `-U`. Biggest architectural change; abandons the in-process library API.

**Recommendation:** target the **source/venv** install first (Option A + pip). For frozen builds,
start with **(2) check-and-notify**, and treat **(1) external engine dir** as the stretch goal that
also happens to realize the user's `.env`-style vision cleanly.

## 6. The durable endgame — a PO-token provider (root cause (c))

Updating the engine cannot fix a 403 whose cause is *"YouTube now demands a PO token here."* The
maintained answer is a **provider plugin** that mints per-video tokens on the side:

- `bgutil-ytdlp-pot-provider` (Brainicism) runs alongside (as an HTTP service or a script) and
  yt-dlp picks up tokens automatically; manual token extraction is *no longer recommended* because
  tokens are now bound to the video ID.
- Integration cost is real: it needs a Node/Deno-based generator and a plugin install, plus
  `clients.yaml` wiring. This is why it's an **optional, later** phase — but the config shape should
  reserve room (a `po_token` section) so it can slot in without a redesign.

## 7. Summary scorecard

| Mechanism | (S) source | (F) frozen | Effort | Verdict |
|---|---|---|---|---|
| pip `-U` stable/nightly (`update_engine` + channel) | ✅ | ❌ (no pip) | S | **Core of the feature** |
| PyPI staleness check (throttled) | ✅ | ✅ | S | **Add** — proactive nudge |
| `importlib.reload` | ❌ | ❌ | — | **Rejected** — unreliable |
| Launcher/supervisor (Opt A) | ✅ | — | M | **Confirmed restart path** (`07 Q8`) |
| `os.execv` re-exec (Opt B) | ✅ | — | S | Fallback for direct `python -m ytmd.gui` (no launcher) |
| GUI-spawns-GUI (Opt C, user's) | ⚠️ | ⚠️ | M | Fold intent into Opt A |
| External engine dir | ✅ | ✅ | L | **Dropped** (`07 Q3`) — was the frozen path; frozen is out of scope |
| PO-token provider | ✅ | ✅ | L | Optional endgame for the PO-token 403 class |

---

## Sources

- yt-dlp release channels & pip nightly/master install; `-U` applies to the binary only —
  [yt-dlp Installation wiki](https://github.com/yt-dlp/yt-dlp/wiki/Installation),
  [Self-Update Mechanism (DeepWiki)](https://deepwiki.com/yt-dlp/yt-dlp/6.4-self-update-mechanism),
  [yt-dlp on PyPI](https://pypi.org/project/yt-dlp/).
- "The page needs to be reloaded" is version-specific and fixed by updating; sometimes triggered by
  cookies —
  [yt-dlp#14610](https://github.com/yt-dlp/yt-dlp/issues/14610),
  [yt-dlp#17389](https://github.com/yt-dlp/yt-dlp/issues/17389),
  [yt-dlp#17405](https://github.com/yt-dlp/yt-dlp/issues/17405),
  [VRChat bug report (fixed in 2026.03.17)](https://feedback.vrchat.com/bug-reports/p/yt-dlp-20260303-youtube-1080p-web-web-safari-formats-unavailable-the-page-needs).
- SABR / PO tokens & the provider plugin (manual tokens deprecated; now per-video) —
  [PO Token Guide (yt-dlp wiki)](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide),
  [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider),
  [yt-dlp#14390 (SABR forced even with token)](https://github.com/yt-dlp/yt-dlp/issues/14390).
