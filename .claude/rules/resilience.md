---
paths:
  - "src/ytmd/resilience/**/*"
  - "src/ytmd/launcher.py"
  - "src/ytmd/downloader.py"
---

# resilience: rules

How a download survives YouTube's 403s (`resilience/`), and how the download engine (yt-dlp)
updates itself. Read this before you change what an attempt sends to yt-dlp, the 403 `ladder`, or
the update flow. The order of a 403 fix (engine first, then `clients.yaml`, then code) is
`AGENTS.md` §5.

## Map

| File | What it does |
|---|---|
| `resilience/clients.yaml` | The data: format selectors, the first attempt's player clients, UA headers, the ordered 403 `ladder` |
| `resilience/config.py` | `config.py` loads `clients.yaml` into a `ResilienceConfig` with its `LadderStep`s, and caches it for the process |
| `resilience/strategies.py` | `strategies.py` turns an `AttemptParams` into a yt-dlp options overlay (pure — no instance mutation), and resolves the ladder into attempts (`build_attempts`) |
| `resilience/policy.py` | `policy.py`'s `run_with_resilience` runs the base attempt and, on `ForbiddenError`, walks the ladder (fail-fast on a non-403 first attempt; tolerant of per-step failures) |
| `resilience/engine.py` | `engine.py` checks and updates yt-dlp (`update_engine`, `latest_release`, `python_satisfies`, `can_self_update`) |
| `resilience/engine_state.py` | The per-user state file, outside the repo |
| `resilience/headers.py` | The UA pool, used only when `user_agents.enabled` is on |
| `launcher.py` | `ytmd.launcher`: runs the GUI as a child, and updates the engine between runs |
| `downloader.py` | The one caller: `probe()` and `_download` each wrap their attempt in `run_with_resilience` |

## Rules

- **UA headers stay off by default.** Check: `user_agents.enabled: false` in `clients.yaml`; turn
  them on there, never in code. Why: yt-dlp uses its own per-client headers, and a UA that disagrees
  with the client can hurt more than help.
- **The first attempt lets yt-dlp choose its player clients; client swaps go in the `ladder`.**
  Check: `defaults.player_clients` is `null`. Why: a pinned client (`tv`, `web_safari`) can break
  extraction outright on some videos, while a ladder step is tolerated when it fails.
- **Keep the ladder's order: client swaps, then cookies, then the last-ditch clients and
  `format_fallback`.** Check: read the `ladder` top to bottom against its comments. Why: the
  last-ditch clients often expose only the 360p stream (format 18), and a 360p "success" early in
  the ladder once hid a broken high-quality download.
- **A selector edit changes `core/quality.py` with it.** Check:
  `tests/unit/test_audio_selection.py` and `test_video_selection.py` pass; they run the packaged
  selectors through yt-dlp's own format selection. Why: `core/quality.py` restates
  `formats.audio.primary` to label the source stream and size the WAV, and yt-dlp's video pick
  (codec included) to list the MP4's choices, so the two must agree.
- **An engine update needs a fresh process (source/venv installs).** pip can't hot-reload an
  imported `yt_dlp`. So `run_gui.bat` / `ytmd-gui` start `ytmd.launcher`, which runs the GUI as a
  child. Every GUI update action (menu, startup notice, 403 prompt) exits with
  `EXIT_UPDATE_REQUESTED` (42), refused while a download runs. The launcher then updates on the
  remembered channel, records the outcome, and relaunches. Check: `tests/unit/test_launcher.py`.
  Why: in a process that has imported `yt_dlp`, the update lands on disk but the old engine keeps
  running, and on Windows pip can't replace the files it holds.
- **The startup check runs at most daily and fails silently.** `controller.check_engine` shows a
  notice when PyPI has a newer release. Check: `engine_state.should_check` (24 hours), and
  `check_engine_async` swallows every error. Why: a launch must never wait on, or fail because of,
  PyPI.
- **Per-user state (channel, throttle, last update) lives outside the repo**, in
  `resilience/engine_state.py`'s file. The channel is not a `clients.yaml` setting. Check:
  `engine_state.state_dir()` uses `%LOCALAPPDATA%` or the XDG state directory; `clients.yaml`
  has no `engine:` block. Why: an engine update must never change a tracked file,
  and the channel is one user's choice, not shared config.

## Gotchas

- **A misspelled ladder key is ignored without a word.** `config.py` reads only `name`,
  `format_fallbacks` and the keys in `_AUTH_KEYS` (`cookies_from_browser`, `player_clients`,
  `proxy`). Symptom: the step runs as a copy of the base attempt under its new name. In a step, an
  omitted key inherits the base attempt and an explicit `null` clears it.
- **`clients.yaml` is cached for the process** (`load_config()` with no path). Symptom: an edit
  has no effect until the app restarts.
- **`format_fallbacks` steps are skipped during extraction** (`build_attempts(..., kind=None)` in
  `probe()`). Symptom: a 403 while fetching the title never reaches the progressive fallback.
- **A 403 after the whole ladder usually means a stale engine, not a missing step.** Run with
  `YTMD_LOG_LEVEL=DEBUG` to see each step fail before you reorder anything.
- **A frozen build can't self-update** (`engine.can_self_update()` is `False`): every update action
  shows `FROZEN_UPDATE_NOTICE` instead (`AGENTS.md` §9).

## Tests

All offline:
`.venv\Scripts\python.exe -m pytest tests/unit/test_policy.py tests/unit/test_strategies.py tests/unit/test_config.py tests/unit/test_engine.py tests/unit/test_engine_state.py tests/unit/test_launcher.py`.
The autouse fixture in `tests/conftest.py` points the engine state at a temp directory. No test
reaches YouTube or PyPI. A real 403 can only be checked by hand, with `YTMD_LOG_LEVEL=DEBUG`.

## Read more

- `docs/architecture.md#the-403-resilience-policy` and
  `docs/architecture.md#engine-updates--the-launcher`.
- `docs/configuration.md#clientsyaml` (every key) and `docs/configuration.md#engine-update-state`.
- `docs/troubleshooting.md#http-403--forbidden`, the user's playbook.
- `AGENTS.md` §3 (which modules stay pure; nothing the launcher imports loads `yt_dlp`) and
  `AGENTS.md` §5 (the order of a 403 fix).
- Design: `.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md` and
  `.tasks/analysis/20260828_auto-update-engine/`.
