# 07 — Recommendations & follow-ups

A prioritized punch-list closing the findings in `06_post_implementation_review.md §4`. The refactor is
**done and green** (60 tests, ruff, mypy all pass); everything here is optional finish-work. Nothing below
changes user-visible behavior except where called out.

Legend — **Effort:** XS < ~1h · S < ~½ day · M ~1–2 days. **Risk:** chance of breaking working behavior.
IDs map to `06 §4` (`F#` code, `D#` docs/hygiene).

---

## Tier 1 — Cheap, high-clarity (do these first)

| # | Task | Effort | Risk | Ref |
|---|------|:---:|:---:|-----|
| R1 | **Purge the stale "future Phase" comments** in shipped files so they stop contradicting reality: `pyproject.toml` ([:3-5](../../../pyproject.toml#L3-L5), [:41](../../../pyproject.toml#L41), [:71](../../../pyproject.toml#L71)), `core/formats.py` ([:9](../../../src/ytmd/core/formats.py#L9)), `resilience/headers.py` ([:4-6](../../../src/ytmd/resilience/headers.py#L4-L6)), `resilience/__init__.py` ([:1](../../../src/ytmd/resilience/__init__.py#L1)). Rewrite in the present tense (what the code *is*), not the roadmap. | XS | none | D1 |
| R2 | **Fix the two wrong path references** to a nonexistent `ytmd/_ffmpeg.py`: `scripts/fetch_ffmpeg.py` ([:7](../../../scripts/fetch_ffmpeg.py#L7)) and `.claude/settings.json` ([:23](../../../.claude/settings.json#L23)) → `src/ytmd/postprocess/ffmpeg.py`. | XS | none | D3, D4 |
| R3 | **Prune `.claude/settings.json`** of allowlist entries pointing at deleted files/commands ([:9](../../../.claude/settings.json#L9), [:14](../../../.claude/settings.json#L14), [:16](../../../.claude/settings.json#L16), [:11-13](../../../.claude/settings.json#L11-L13)). Consider moving the personal allowlist to a gitignored `settings.local.json` (it also embeds machine-specific absolute paths). | XS | none | D4 |
| R4 | **Reword `test_api.py`** "the 0.4 removal" → "Phase 0 (item 0.4)" so it doesn't read like version 0.4. | XS | none | D5 |

These are pure documentation/config edits — no runtime impact, no test changes needed.

---

## Tier 2 — Small code cleanups (close the design loop)

| # | Task | Effort | Risk | Ref |
|---|------|:---:|:---:|-----|
| R5 | **Collapse the format-selector duplication to one source.** Pick one: **(a)** delete the unused constants + the `selector` field from `core/formats.py` ([:10-14](../../../src/ytmd/core/formats.py#L10-L14), [:26](../../../src/ytmd/core/formats.py#L26)) and keep `clients.yaml` authoritative; or **(b)** keep `FormatProfile.selector` as the *default* and have `_primary_selector` fall back to it when the YAML omits a primary. (a) is simpler and matches the shipped behavior. Add a one-line test that the download path's `format` equals the config primary (already covered by `test_download.py::test_download_builds_opts_from_profile_and_config`). | S | low | F1 |
| R6 | **Resolve the inert engine knobs.** Either (a) **use** `update_channel` (`nightly` → `pip install -U --pre yt-dlp` or the `yt-dlp -U --update-to nightly` path) and add a `min_version` floor check that strengthens the exhaustion message ("installed X < recommended Y — update"), per `03 §6.3-6.4`; or (b) drop `min_version`/`update_channel` from the dataclass and YAML and keep the updater channel-agnostic. Don't leave them parsed-but-ignored. | S–M | low | F2 |
| R7 | **Extract the duplicated logging setup.** Add a tiny `ytmd/logging_setup.py` (the `02` `logging.py`) with `configure()` reading `YTMD_LOG_LEVEL`; call it from `cli.main` and `gui.app.main` instead of the copy-pasted `basicConfig` block ([cli.py:70-73](../../../src/ytmd/cli.py#L70-L73), [gui/app.py:270-273](../../../src/ytmd/gui/app.py#L270-L273)). | XS | low | D2 |

---

## Tier 3 — Hardening (optional; improves the public contract)

| # | Task | Effort | Risk | Ref |
|---|------|:---:|:---:|-----|
| R8 | **Keep the public error surface typed.** In `_download_format`/`_run_probe`, raise a `YtmdError` subclass (e.g. re-raise `ForbiddenError`, or wrap in a `DownloadFailedError(YtmdError)` carrying the friendly message) instead of bare `Exception`, and **preserve `from e`** in the download path. Front-ends keep `str(e)`; programmatic callers regain `except ForbiddenError`. | S | low–med | F3 |
| R9 | **Make `is_forbidden` status-aware.** When the error (or its `__cause__`) is a `yt_dlp.utils.HTTPError`/`DownloadError` with a status, branch on `status == 403`; keep the substring check only as a fallback. Add cases to `test_errors.py`. | S | low | F4 |
| R10 | **(Deferred from `02`) A real `config.py` `Settings`** for `MIN_DOWNLOAD_INTERVAL`, `DEFAULT_OUTPUT_DIR`, and output paths via env/file — *only if* a second knob actually needs to be user-tunable. Today they're fine as class constants; don't add the indirection speculatively. | M | low | `06 §3` |

---

## Tier 4 — Verify-only (no code; confirm the things this pass couldn't run)

| # | Task | Effort | Ref |
|---|------|:---:|-----|
| R11 | **Smoke-test the PyInstaller build once.** `build_exe.py` adds `clients.yaml` as `--add-data … ytmd/resilience`, but `importlib.resources.files("ytmd.resilience")` inside a frozen one-file exe wasn't exercised here. Build, run, and confirm `load_config()` resolves in the bundle (and ffmpeg is found). | S | `04 §6` |
| R12 | **Add Python 3.14 to the CI matrix** (or consciously cap at 3.13). The dev venv is 3.14.2 and the suite passes; `requirements.lock` was generated under 3.14. CI currently tops out at 3.13. | XS | `06 §0` |
| R13 | **One opt-in network smoke test.** `04 §4` planned `integration/test_download_smoke.py` behind `@pytest.mark.network`; the marker exists in `pyproject.toml` but there's no test using it. A single tiny real download (run locally, never in CI) would catch yt-dlp-contract breakage early. | S | `04 §4` |

---

## Suggested minimum slice

If only an hour: **R1 + R2 + R3 + R4** (kill the misleading comments and the dead config references) — they
have zero risk and remove the only things in the repo that actively misstate its own state. Then **R5** and
**R7** when convenient to finish the externalization cleanly.

---

## What to explicitly *not* do

- **Don't** re-expand the single `_download` path or reintroduce per-format methods — the collapse is correct
  (`AGENTS.md §4`).
- **Don't** move the hard-coded UA list "to be safe" — it's intentionally opt-in and off (`03 §5`); R5/R6 are
  about *removing* dead duplication, not adding more knobs.
- **Don't** add `config.py` (R10) until a real second consumer needs it — `06 §3` flags the omission, but
  speculative settings plumbing is the kind of complexity this refactor removed.
