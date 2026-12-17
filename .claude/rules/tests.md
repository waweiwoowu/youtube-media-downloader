---
paths:
  - "tests/**/*"
---

# tests: rules

The pytest suite: `tests/unit/`, with the shared fixtures in `tests/conftest.py`. It runs offline,
in seconds, on every change to `src/` or `tests/`. `tests/network/` holds the opt-in tests that
reach YouTube. Read this before you add or change a test.

## Map

| File | What it holds |
|---|---|
| `tests/conftest.py` | `_isolated_engine_state` (autouse: the engine state goes to `tmp_path`) and `bare` (a downloader built with `__new__`, so no network and no `__init__`) |
| `tests/unit/test_<module>.py` | One file per module or concern: `test_policy.py`, `test_strategies.py`, `test_download.py` (with a fake `yt_dlp.YoutubeDL`), … |
| `tests/unit/test_launcher.py` | The launcher loop, and the guard that the launcher and the CLI never load `yt_dlp` (`AGENTS.md` §3) |
| `tests/unit/test_audio_selection.py` | Runs the packaged selectors through yt-dlp's own format selection, offline |
| `tests/unit/test_video_selection.py` | The same for the MP4's video stream: yt-dlp's own sorting, with the overlay's `format_sort`, on a measured 4K probe |
| `tests/unit/test_convert.py` | MP3 → WAV; one test needs a real ffmpeg and skips without it |
| `tests/unit/test_check_guides.py` | `scripts/check_guides.py`, loaded by path (so it's in `TEST_INPUTS`); builds its own checkouts in `tmp_path` and never reads the repo's Markdown |
| `tests/unit/test_fetch_ffmpeg.py` | `scripts/fetch_ffmpeg.py`, loaded by path (in `TEST_INPUTS`); every download goes through a fake opener |
| `tests/network/test_smoke.py` | Marked `network`: one real MP3 download, checked for audio, a title tag and a cover; skips without ffmpeg. Local only, never in CI |

## Rules

- **A test that needs the network is marked `network`; every other test runs offline.** Run the
  marked ones with `pytest -m network`. Check: a plain `pytest`, which deselects them through
  `addopts`, passes with no connection. Why: YouTube is flaky and blocks CI IPs.
- **Keep the pure modules unit-tested without the network:** `core/`, `resilience/strategies.py`
  and `policy.py`, `errors.py`. Check: their tests call the module directly, with no `bare` and no
  fake `YoutubeDL`. Why: the 403 policy is the logic that breaks when YouTube changes, so it stays
  regression-tested (`tests/unit/test_policy.py`).
- **Tests must never touch the real per-user engine state.** `tests/conftest.py` isolates it.
  Check: nothing overrides `_isolated_engine_state` (it sets `LOCALAPPDATA` and `XDG_STATE_HOME` to
  `tmp_path`) or passes a real path to `engine_state`. Why: otherwise a test run rewrites the
  developer's update channel and check throttle.

## Gotchas

- **A `-m` on the command line replaces the one in `addopts`.** `pytest -m network` runs only the
  marked tests, as intended. Symptom: any other `-m` expression, such as `-m "not slow"`, brings
  the network tests back unless it says `and not network`.
- **A test that reads a file outside `src/` and `tests/` doesn't run when only that file
  changes,** unless it is registered in `TEST_INPUTS` (the rule is `AGENTS.md` §10).
- **The `yt_dlp` import guard runs in a fresh interpreter,** because this test process has already
  loaded `yt_dlp`. Symptom: an eager `import yt_dlp` reachable from `ytmd.launcher` or `ytmd.cli`
  fails `test_update_processes_do_not_load_yt_dlp`.
- **`load_config()` caches the packaged `clients.yaml` for the process,** and returns the same
  object each call. A test that needs another ladder builds its own `ResilienceConfig` and
  `LadderStep`s, as `tests/unit/test_strategies.py` does; it never edits the cached one.
- **A skip is not a pass.** `-ra` lists skips at the end; the ffmpeg test in `test_convert.py`
  skips when `find_ffmpeg()` finds nothing.

## Tests

- The suite: `.venv\Scripts\python.exe -m pytest -q` (it deselects `network`, as CI does).
- One file or one test: `.venv\Scripts\python.exe -m pytest tests/unit/test_policy.py -k ladder`.
- The network: only tests marked `network`, with `-m network`.

## Read more

- `docs/contributing.md#tests`.
- `AGENTS.md` §10 (the gate and `TEST_INPUTS`) and `AGENTS.md` §3 (the `yt_dlp` import guard).
- `TEST_INPUTS` itself: `.github/scripts/ci_plan.py`.
