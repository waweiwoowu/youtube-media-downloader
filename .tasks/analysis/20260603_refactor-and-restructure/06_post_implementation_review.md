# 06 — Post-implementation review

**Date:** 2026-06-11
**Author:** engineering verification pass (Claude)
**Scope:** Verify the **shipped** refactor (commits `a4ce25e` → `ac4c083`, phases 1–5) against the plan
in `00`–`05`. Read the code, ran the tooling, checked the docs.
**Status:** Review only. **No code was changed** in this pass; this file and `07` are the only new artifacts.

---

## 0. How this review was done

- Read every shipped module under `src/ytmd/`, every test under `tests/`, the packaging/tooling files
  (`pyproject.toml`, `requirements.lock`, CI, pre-commit, `scripts/`, the `.bat` shims), and the docs
  (`AGENTS.md`, `CLAUDE.md`, `README.md`, `CHANGELOG.md`).
- Ran the gates on the dev venv: `pytest`, `ruff check .`, `mypy src`.
- Spot-checked claims that are easy to get wrong: `ffmpeg.exe` tracking, `clients.yaml` package-data
  resolution, the public API surface, and which config knobs are actually consumed.

### Evidence (this pass)

| Gate | Command | Result |
|------|---------|--------|
| Tests | `pytest -q` | **60 passed** in ~0.05s |
| Lint | `ruff check .` | **All checks passed** |
| Types | `mypy src` | **Success: no issues found in 22 source files** |
| Binary hygiene | `git ls-files \| grep ffmpeg` | only `scripts/fetch_ffmpeg.py` + `postprocess/ffmpeg.py`; **`ffmpeg.exe` not tracked**, gitignored, present in working tree |
| Package data | `importlib.resources.files("ytmd.resilience")/"clients.yaml"` | **resolves + exists** |
| Import | `import ytmd` | `ytmd 0.2.0`, loads from `src/ytmd/__init__.py` |

Note: the local interpreter is **Python 3.14.2** — *above* the CI matrix ceiling (3.13) — and the suite
still passes. `requirements.lock` was generated under 3.14 (see header). See `07` for the matrix note.

---

## 1. Verdict

**The refactor delivered what the plan promised.** Every phase in `05_action_plan.md` landed, the public
API is intact, the god class is gone, the 403 layer is config-driven, and the quality gates are green.
This is a clean, faithful execution of the analysis — not a partial or drifted one.

What remains is **finish-work, not rework**: a little dead code left behind by the externalization, two
config knobs that are parsed but inert, the public error surface that collapses typed errors to bare
`Exception`, and a scatter of **stale "future Phase" comments** in shipped files that now contradict the
finished state. None of these affect behavior today; all are cheap to close. They are itemized here and
turned into a punch-list in `07`.

---

## 2. Scorecard — plan vs. shipped

Legend: ✅ done · ✅* done with a follow-up noted in §4 · ⚠️ partial.

### Phase 0 — safety net + cheap bug fixes
| Item | Status | Evidence |
|------|:---:|----------|
| 0.1 pytest/ruff/mypy + `tests/` skeleton | ✅ | `pyproject.toml` `[tool.*]`, `tests/` (12 files) |
| 0.2 characterization tests on pure logic | ✅ | `test_url.py`, `test_sanitize.py`, `test_formats.py`, `test_errors.py` |
| 0.3 `cookiesfrombrowser` tuple fix | ✅ | [strategies.py:30](../../../src/ytmd/resilience/strategies.py#L30); pinned by `test_strategies.py::test_build_overlay_cookies_is_a_tuple` |
| 0.4 remove dead `use_incognito` | ✅ | gone from constructor; `test_api.py::test_use_incognito_removed_from_constructor` |
| 0.5 duplicate `"Video unavailable"` key | ✅ | single entry [errors.py:36](../../../src/ytmd/errors.py#L36) |
| 0.6 `logging.basicConfig` out of `__init__` | ✅ | library uses `getLogger` ([downloader.py:49](../../../src/ytmd/downloader.py#L49)); entry points configure (§4 D1 caveat) |

### Phase 1 — package it
| Item | Status | Evidence |
|------|:---:|----------|
| 1.1 `src/ytmd/` + `pyproject.toml` | ✅ | installable; `import ytmd` → 0.2.0 |
| 1.2 replace UTF-16 freeze + lock + build extra | ✅ | `requirements.lock` (UTF-8, pip-compile); `pyinstaller` in `[build]` |
| 1.3 stop committing `ffmpeg.exe` | ✅ | untracked + gitignored; `scripts/fetch_ffmpeg.py` present |
| 1.4 entry points | ✅ | `ytmd`, `ytmd-gui`, `python -m ytmd`, `python -m ytmd.gui` |

### Phase 2 — dissolve the god class
| Item | Status | Evidence |
|------|:---:|----------|
| 2.1 pure units (url/formats/headers/sanitize) | ✅ | `core/`, `resilience/headers.py` |
| 2.2 typed errors + classify; drop `"403" in str(e)` | ✅* | typed hierarchy + central classify, **but `is_forbidden` still substring-matches** — §4 F4 |
| 2.3 collapse 6 download methods → 1 | ✅ | single [`_download`](../../../src/ytmd/downloader.py#L238) + `FormatProfile` table |
| 2.4 lazy `probe()` | ✅ | no I/O in `__init__`; `test_probe.py` |
| 2.5 `postprocess/convert.py` + centralized ffmpeg | ✅ | `postprocess/ffmpeg.py::configure_ffmpeg` |

### Phase 3 — resilience layer
| Item | Status | Evidence |
|------|:---:|----------|
| 3.1 externalize knobs → `clients.yaml` | ✅* | done, **but the old format constants were left behind as dead code** — §4 F1 |
| 3.2 pure-overlay ladder + structured logging | ✅ | [policy.py](../../../src/ytmd/resilience/policy.py); `test_policy.py` |
| 3.3 pure strategies, correct cookie tuple, no `self` mutation | ✅ | [strategies.py](../../../src/ytmd/resilience/strategies.py) |
| 3.4 yt-dlp's own headers; UA opt-in | ✅ | `ua_enabled: false`; `test_strategies.py::test_build_overlay_omits_ua_headers_by_default` |
| 3.5 `--update-engine` + exhaustion guidance | ✅* | CLI flag + GUI menu + `_exhausted_403_message`; **`min_version`/`update_channel` parsed but inert** — §4 F2 |
| 3.6 policy unit tests | ✅ | `test_policy.py` (order, fail-fast, tolerate, exhaust) |

### Phase 4 — decouple GUI + real CLI
| Item | Status | Evidence |
|------|:---:|----------|
| 4.1 controller owns threading/progress; view-only GUI | ✅ | `controller.py`, `gui/app.py` marshals via `root.after` |
| 4.2 real CLI | ✅ | `cli.py` (`--mp3/--wav/--mp4 -o --name --proxy`); `test_cli.py` |
| 4.3 GUI + CLI share the engine; ffmpeg not duplicated | ✅ | both call `configure_ffmpeg()` once |

### Phase 5 — tooling, CI, docs
| Item | Status | Evidence |
|------|:---:|----------|
| 5.1 CI ruff+mypy+pytest, matrix 3.9–3.13 | ✅ | `.github/workflows/ci.yml` |
| 5.2 pre-commit | ✅ | `.pre-commit-config.yaml` |
| 5.3 `build_exe.py` + `.bat` shim | ✅ | `scripts/build_exe.py`; `build.bat` is a shim |
| 5.4 README / LICENSE / CHANGELOG 0.2.0 / fix link | ✅ | `LICENSE` tracked; CHANGELOG `[0.2.0]`; links use `waweiwoowu` |
| 5.5 keep AGENTS/CLAUDE in sync with layout | ✅* | both match the **actual** layout, **but stale "Phase N (future)" comments remain in shipped code** — §4 D1 |

**Net: 100% of the plan shipped; ~7 minor follow-ups (§4), none behavioral.**

---

## 3. Structural deviations from the target (`02`)

The shipped layout differs from `02_target_project_structure.md` in a few places. Most are **improvements
or reasonable simplifications**; two target ideas were quietly dropped. Recording them so `02` and reality
are reconciled (`02` was framed as "the file the rebuild should be measured against").

| `02` proposed | Shipped | Assessment |
|---------------|---------|------------|
| `gui/controller.py` | top-level `controller.py` | **Better.** The CLI uses it too; it isn't GUI-specific. |
| `cli/main.py` | `cli.py` | Equivalent; simpler for one module. |
| `core/downloader.py`, `core/extractor.py` | top-level `downloader.py` (extraction folded in) | Fine; `core/` stayed pure, extraction is the one networked unit. |
| (n/a) | added `resilience/config.py`, `resilience/engine.py` | **Good additions** — config loader + the engine updater. |
| `config.py` — `Settings` (paths, defaults, rate limit via env/file) | **dropped** | `MIN_DOWNLOAD_INTERVAL`/`DEFAULT_OUTPUT_DIR` are class constants ([downloader.py:44-45](../../../src/ytmd/downloader.py#L44-L45)). Acceptable YAGNI for a single-dev app, but it's a real omission vs. `02` — note it, see `07`. |
| `logging.py` — shared helper, entry points only | **dropped** | The `basicConfig(... YTMD_LOG_LEVEL ...)` block is **duplicated verbatim** in `cli.py` and `gui/app.py` — see §4 D2. |

The package boundaries that matter — pure `core/` + pure `resilience/strategies`/`policy`, network only in
`downloader.py` — hold exactly as designed.

---

## 4. Findings (post-implementation)

Severity reflects impact *today*. None change current behavior; they are correctness-of-design and
hygiene items. Code findings are `F#`, doc/hygiene `D#`. The punch-list with effort/risk is in `07`.

### Code

**F1 — Dead format constants + unused `FormatProfile.selector` (Low, cleanup).**
Phase 3 moved the selectors into `clients.yaml`, and the download path reads them from there
([downloader.py:141-143, 244](../../../src/ytmd/downloader.py#L141-L143) → `config.primary_selector`). But the
old constants and the profile field were **left in place**:
- [formats.py:10-14](../../../src/ytmd/core/formats.py#L10-L14) — `AUDIO_FORMAT_PREFER_M4A`, `AUDIO_FORMAT_M4A_ONLY`,
  `AUDIO_FALLBACK_COMBINED`, `VIDEO_FORMAT_DEFAULT`, `VIDEO_FALLBACK_SINGLE`. Three have **zero** references;
  the other two are referenced only to populate the dead `selector` field.
- `FormatProfile.selector` ([formats.py:26](../../../src/ytmd/core/formats.py#L26)) is **set but never read** — `_download`
  uses `params.format_spec or self._primary_selector(profile)`, which goes to the config.

So the format strings now have **two sources of truth** (these constants *and* `clients.yaml`), and the
code uses the YAML one — exactly the duplication the refactor set out to remove. `ruff` (E/F/W) doesn't flag
module-level constants or unused dataclass fields, so this slipped the gate. Resolve to one source.

**F2 — `min_version` / `update_channel` parsed but inert (Low).**
`config.py` parses both ([config.py:34-35, 71-72](../../../src/ytmd/resilience/config.py#L34-L72)) and they're in
`clients.yaml`, but nothing consumes them: `engine.update_engine` always runs `pip install -U yt-dlp` and
ignores the channel ([engine.py:29](../../../src/ytmd/resilience/engine.py#L29)); no path compares the installed
version to `min_version`. The YAML calls `update_channel` "advisory", so it's semi-acknowledged — but a
knob that's read from config and does nothing is a (mild, benign) echo of the `use_incognito` smell this
refactor killed. The plan (`03 §6.3-6.4`) intended both to *do* something (nightly channel; a version-floor
hint on ladder exhaustion). Either wire them in or mark them advisory in the dataclass and drop the YAML keys.

**F3 — Public error surface collapses typed errors to bare `Exception` (Low–Med).**
The internal layers are nicely typed, but the orchestration boundary throws that away:
- [`_run_probe`](../../../src/ytmd/downloader.py#L101-L103): `except ForbiddenError as e: raise Exception(...) from e`
- [`_download_format`](../../../src/ytmd/downloader.py#L293-L296): `except ForbiddenError ...: raise Exception(...)` and
  `except Exception as e: raise Exception(friendly_message(e))` — **and drops `from e`** (the probe path keeps it).

A programmatic caller of `download_audio_mp3` can no longer `except ForbiddenError` — it gets a generic
`Exception`. (`FormatUnavailableError` raised *before* the try at [:275](../../../src/ytmd/downloader.py#L275) does stay
typed.) The GUI/CLI only `str()` the error, so this is invisible today, but it under-delivers `02 §3.4`'s
"branch on types" at the one surface that's actually public. Prefer a typed `YtmdError` subclass and keep
`from e` for the chain. Two non-fatal sub-nits: the inconsistent `from e`, and the lost cause chain in the
download path.

**F4 — `is_forbidden` is still substring matching (Low).**
[errors.py:51-54](../../../src/ytmd/errors.py#L51-L54): `"403" in text or "Forbidden" in text`. The *goal* of `02 §3.4`
("classify once, at the boundary") is met — this is the single classifier and the rest of the code branches
on `ForbiddenError`. But the classifier itself is stringly-typed, not status-code-based, so it can
false-positive (an unrelated error whose text contains "403"/"Forbidden") and can miss a 403 surfaced
without those words. Low risk; tighten by inspecting yt-dlp's `HTTPError`/`DownloadError.exc_info` when present.

### Docs / hygiene — the analysis made doc-sync an explicit deliverable (`05` 5.5), so these count

**D1 — Stale "future Phase" comments in shipped code/config (Med, doc drift).**
Several shipped files still describe the finished work as upcoming, which actively misleads:
- [pyproject.toml:3-5](../../../pyproject.toml#L3-L5): "the god-class split … is **Phase 2+**; this file only packages
  what exists." (All phases shipped.)
- [pyproject.toml:41](../../../pyproject.toml#L41): "`ytmd <url>` — extract-only **for now** (full CLI is Phase 4.2)."
  This directly contradicts the working `--mp3/--wav/--mp4` CLI two files over.
- [pyproject.toml:71](../../../pyproject.toml#L71), [formats.py:9](../../../src/ytmd/core/formats.py#L9),
  [headers.py:4-6](../../../src/ytmd/resilience/headers.py#L4-L6), [resilience/__init__.py:1](../../../src/ytmd/resilience/__init__.py#L1):
  all frame the Phase-3 externalization as future ("move … in Phase 3", "kept verbatim here for now so Phase
  2 stays behavior-preserving"). Phase 3 shipped. (`headers.py`'s UA pool is, in fact, still hard-coded here —
  the *mechanism* to override via YAML exists, but the list never moved; tie-in with the plan's `03 §5`.)

**D2 — `logging.basicConfig` duplicated across entry points (Low).**
[cli.py:70-73](../../../src/ytmd/cli.py#L70-L73) and [gui/app.py:270-273](../../../src/ytmd/gui/app.py#L270-L273) carry the
identical `basicConfig(level=YTMD_LOG_LEVEL, format=...)` block. The behavior is correct (library never calls
it), but this is the `logging.py` helper that `02` specified, inlined twice. Extract a one-liner
`ytmd.logging_setup.configure()` (or similar) and call it from both.

**D3 — `scripts/fetch_ffmpeg.py` points at a nonexistent module (Low).**
[fetch_ffmpeg.py:7](../../../scripts/fetch_ffmpeg.py#L7): "the app (`src/ytmd/_ffmpeg.py`) … look for it." There is no
`_ffmpeg.py`; it's `src/ytmd/postprocess/ffmpeg.py`. A leftover from an intermediate name (see D4 — the same
wrong name appears in `.claude/settings.json`).

**D4 — Committed `.claude/settings.json` carries refactor cruft (Low, repo hygiene).**
`.claude/settings.json` is tracked and its allowlist still references files/commands that no longer exist:
- [:9](../../../.claude/settings.json#L9) `pip install -r requirements.txt` (file gone — it's `requirements.lock`/pyproject)
- [:14](../../../.claude/settings.json#L14) `ruff check youtube_downloader.py youtube_gui.py` (both deleted)
- [:16](../../../.claude/settings.json#L16) `import youtube_gui; … youtube_gui.YouTubeMediaDownloader` (module deleted — would error)
- [:23](../../../.claude/settings.json#L23) `from ytmd._ffmpeg import locate_ffmpeg` (wrong path — would error; mirrors D3)
- [:11-13](../../../.claude/settings.json#L11-L13) one-off `yt-dlp` introspection commands from the cookie-bug dig — stale clutter

They're allowlist entries (not hooks), so nothing *breaks* — but it's committed cruft, and the file also
embeds machine-specific absolute paths. Consider pruning to current commands and/or moving the personal
allowlist to `settings.local.json` (gitignored).

**D5 — Minor wording (trivial).** `test_api.py`'s docstring/comment say "the **0.4** removal of the dead
`use_incognito` flag" — that's *action-plan item 0.4*, but it reads like *version* 0.4 (the package is
0.2.0). Reword to "Phase 0 (item 0.4)".

---

## 5. What's notably good (verified, worth recording)

So the verdict isn't only a list of nits — these were checked and hold:

- **Public API preserved end-to-end**, and *locked by a test* (`test_api.py`) — the whole point of treating
  this as a refactor. The GUI/CLI drive it through `DownloadController` unchanged.
- **The headline 403 design is real, not aspirational.** The ladder is data ([clients.yaml](../../../src/ytmd/resilience/clients.yaml)),
  overlays are pure (no `self` mutation → the old thread-safety hazard is gone), the loop fails fast on a
  non-403 first attempt and tolerates per-step failures, and `test_policy.py` regression-tests all of it.
  "Handle the next 403" is now *bump yt-dlp + edit YAML*, exactly as `03 §7` promised.
- **The Phase-0 bug fixes are all in and pinned by tests**: the `cookiesfrombrowser` **tuple** (the silent
  no-op), the removed `use_incognito`, the de-duplicated error key, and the library no longer touching the
  root logger.
- **6 download methods → 1** parametrized path + a `FormatProfile` table; `deepcopy` of postprocessors per
  call avoids the shared-mutable-dict trap.
- **Lazy `probe()`** — construction does no network I/O (test-verified), so the GUI and "fetch info" are
  cleanly separable.
- **Packaging/tooling are honest**: UTF-8 `requirements.lock` via pip-compile, `ffmpeg.exe` out of git,
  loose runtime floors + `yt-dlp[default]` + `yt-dlp-ejs` for the JS runtime, CI matrix 3.9–3.13, pre-commit,
  a lint/typed `build_exe.py` with `.bat` shims, and `clients.yaml` shipped as package data (resolution
  verified).
- **Docs match the *layout*** (AGENTS/CLAUDE/README describe the real tree and the 403 playbook accurately);
  the drift is only the in-code "future Phase" comments in D1.

See `07_recommendations.md` for the prioritized cleanup list.
