# youtube-media-downloader — Refactor & Restructure Analysis

**Date:** 2026-06-03
**Author:** engineering analysis pass (Claude)
**Scope:** The whole project — the `YouTubeMediaDownloader` core (`youtube_downloader.py`, 635 lines), the Tkinter GUI (`youtube_gui.py`, 279 lines), the Windows `.bat` tooling, packaging (`requirements.txt`, PyInstaller), and — the headline pain point — the recurring **HTTP 403 / "Forbidden"** failures whenever YouTube changes its site or player.
**Status:** Analysis only. **No code was changed.** This directory is a new artifact under `.tasks/analysis/`; the two `.py` files, the `.bat` scripts, and `requirements.txt` are untouched.

---

## 0. How to read this analysis

| File | What it covers |
|------|----------------|
| `00_overview.md` | This file. Executive summary, the verdict on "rebuild for cleanliness," the 403 strategy in one paragraph, top findings, and recommended sequencing. |
| `01_current_state_assessment.md` | Honest read of the code as it stands: the god class, the near-duplicate download methods, the **silently-broken `cookies-from-browser`** option, the global-logging side effect, the dead `use_incognito` flag, the UTF-16 `requirements.txt` freeze, the committed `ffmpeg.exe`. With line refs. |
| `02_target_project_structure.md` | The proposed **ideal Python project layout** — `src/` package, module-by-responsibility split (`core/`, `resilience/`, `postprocess/`, `cli/`, `gui/`), `pyproject.toml` packaging, typed errors, and a current→target file map. |
| `03_403_resilience_strategy.md` | The deep dive on the recurring problem. Why 403s keep happening, why the current mitigations are brittle (and partly inert), and a **config-driven resilience layer** so adapting to YouTube changes is a data edit, not a code edit. |
| `04_packaging_testing_tooling.md` | `pyproject.toml`, dependency hygiene, ffmpeg sourcing, the test suite that doesn't exist yet, lint/format/type gates, CI, and the PyInstaller build. |
| `05_action_plan.md` | Prioritized, sequenced, risk-rated plan. What is safe to do first, what each step unblocks, and how to keep the app runnable the whole way. |

---

## 1. Verdict on the headline request

### "Rebuild / refactor the whole project to make it cleaner and well-structured"

**The *idea* is sound and the *macro* design is already right** — a reusable core library (`YouTubeMediaDownloader`) with a thin GUI on top is the correct shape. The problems are **not** the architecture; they are:

1. **One 635-line god class** that owns URL parsing, logging config, info extraction, header/UA generation, JS-runtime detection, browser detection, format detection, six near-duplicate download methods, a sprawl of retry lambdas, *and* audio conversion. Every concern is welded to every other.
2. **Near-verbatim duplication** of the three download methods (`download_audio_mp3` / `download_audio_wav` / `download_video_mp4`) and again of their `_internal` variants — the same `ydl_opts` + try/except + 403-branch repeated six times.
3. **A flat, unpackaged repo** — two top-level modules, no `src/` package, no `pyproject.toml`, a `requirements.txt` that is actually a UTF-16 `pip freeze` dump, and a 422 KB `ffmpeg.exe` committed into git.
4. **Zero tests**, so any refactor today is a leap of faith.
5. **Real latent bugs** the structure hides — most importantly the `cookies-from-browser` option is set under the wrong key and is **silently ignored by yt-dlp** (`01 §3.1`), so the entire browser-cookie fallback path is a no-op. The `use_incognito` flag is stored and passed around but **never actually read** anywhere.

So "cleaner and well-structured" = **package it (`src/ytmd/`), split the god class by responsibility, collapse the six download methods into one parametrized path, add a test net, and fix the latent bugs while they're exposed.** This is a refactor, not a rewrite — the public surface (`download_audio_mp3`, etc.) can be preserved or thinly wrapped.

### The recurring **403 / Forbidden** problem (the real reason to do this)

**The single highest-leverage fix is keeping `yt-dlp` itself current** — the overwhelming majority of YouTube 403s are yt-dlp falling behind a player/signature change, fixed upstream within days. Everything else (user-agent rotation, format juggling, cookies) is secondary and, as written, partly inert.

The structural fix is to **stop hard-coding the things YouTube keeps changing** (player clients, format IDs like `251`/`140`/`18`, user-agent strings frozen at "Chrome 131", the fallback order) into Python, and move them into an **externalized, ordered resilience policy** loaded from a config file. Then, when YouTube shifts again, the fix is: bump `yt-dlp`, and/or edit a YAML list — **not** hunt through a 635-line class and re-deploy. Full design in `03`.

### The missing `AGENTS.md` / `CLAUDE.md`

Created in this pass (repo root) — they are documentation, not code, and were explicitly requested. They describe the **current** repo accurately and point here for the planned target state, so they are useful immediately and honest about what hasn't been built yet.

---

## 2. Top findings at a glance

| # | Finding | Severity | Kind | Detail |
|---|---------|----------|------|--------|
| 1 | `cookies-from-browser` set under wrong yt-dlp key → **silently ignored**; the whole browser-cookie 403 fallback is a no-op | **High** | Correctness bug | `01 §3.1`, `03 §4` |
| 2 | `use_incognito` stored, threaded through strategies, **never read** — dead, misleading flag | Medium | Dead code | `01 §3.2` |
| 3 | `logging.basicConfig(level=DEBUG)` in `__init__` — library reconfigures the **root logger** on every instantiation, forces global DEBUG | Medium | Side effect | `01 §2.4` |
| 4 | 635-line god class; 6 near-duplicate download methods + 3 `_internal` twins | High (maintenance) | Structure | `01 §1`, `02 §3` |
| 5 | Brittle hard-coded UA list ("Chrome 131…"), format IDs, and fallback order baked into Python | **High** (the 403 churn) | Structure | `03 §2–3` |
| 6 | No `src/` package, no `pyproject.toml`; `requirements.txt` is a UTF-16 `pip freeze` (transitive deps pinned) | Medium | Packaging | `01 §4`, `04 §1–2` |
| 7 | `ffmpeg.exe` (binary) committed to the repo | Medium | Hygiene | `01 §4`, `04 §3` |
| 8 | **Zero tests**, no lint/type/format gate, no CI | Medium | Quality | `04 §4–5` |
| 9 | Per-call mutation of `self.cookies_from_browser/proxy/...` in `_download_with_strategy` — not thread-safe; GUI downloads run on threads | Medium | Concurrency | `01 §3.3` |
| 10 | Duplicate dict key `"Video unavailable"` in `_handle_download_error`; README's inline `requirements.txt` (`yt-dlp`, `pydub`) disagrees with the real file | Low | Drift | `01 §3.4`, `04 §2` |

---

## 3. Recommended sequencing (keep it runnable the whole way)

This is a single-developer desktop app with no production data and no second consumer of the library, so there's no flag-day risk — but there are also **no tests**, so the order is chosen to build a safety net *before* the structural moves.

1. **Land a test net + fix the cheap, isolated bugs first** (`05` Phase 0). Add `pytest`, a few unit tests around the pure functions (URL normalization, title sanitization, format selection, the error-message mapper), and fix the `cookies-from-browser` key, the dead `use_incognito`, the duplicate dict key, and the global-logging side effect. These are small, verifiable, and make every later claim of "behavior preserved" checkable.
2. **Package it** (`05` Phase 1, `02`): introduce `src/ytmd/` + `pyproject.toml`, move the two modules in *as-is* under the package, replace the UTF-16 freeze with a curated `pyproject` dependency set + a locked dev set, and stop committing `ffmpeg.exe`.
3. **Split the god class by responsibility** (`05` Phase 2, `02 §3`): `core/` (extract, formats, url), `postprocess/` (convert), with the orchestrator made thin. Collapse the six download methods into one parametrized download path.
4. **Build the resilience layer** (`05` Phase 3, `03`): extract the 403 fallback ladder into an ordered, **config-driven** policy (`resilience/`), externalize player-clients/formats/UAs into `clients.yaml`, and add a one-command `yt-dlp` self-update / update path.
5. **Decouple the GUI** (`05` Phase 4): a `controller` mediates GUI ↔ core so the Tk widgets never touch yt-dlp directly; optionally add a real CLI (`python -m ytmd`) that today only exists as an `if __name__ == "__main__"` smoke test.
6. **Tooling & CI** (`05` Phase 5, `04`): ruff + mypy + pytest in a GitHub Actions workflow; document the build.

Steps 1–2 are pure setup and reversible. Step 4 is the one that pays down the recurring 403 tax. See `05_action_plan.md` for the itemized, risk-rated version.
