---
paths:
  - "src/ytmd/resilience/**/*"
  - "src/ytmd/launcher.py"
  - "src/ytmd/downloader.py"
---

# resilience: rules

## Map

How it works (`resilience/`):
- `config.py` loads `clients.yaml`; `strategies.py` turns an `AttemptParams` into a yt-dlp options
  overlay (pure — no instance mutation); `policy.py`'s `run_with_resilience` runs the base attempt
  and, on `ForbiddenError`, walks the ladder (fail-fast on a non-403 first attempt; tolerant of
  per-step failures); `engine.py` checks and updates yt-dlp.

## Rules

- UA headers are **off by default** (yt-dlp uses its own per-client headers); re-enable via
  `user_agents.enabled` in the YAML.
- **Engine self-update (source/venv installs).** pip can't hot-reload an imported `yt_dlp`, so an update
  needs a fresh process: `run_gui.bat` / `ytmd-gui` start `ytmd.launcher`, which runs the GUI as a
  child. Every GUI update action (menu, startup notice, 403 prompt) exits with `EXIT_UPDATE_REQUESTED`
  (42) — refused while a download runs — and the launcher updates on the remembered channel, records the
  outcome, and relaunches. A daily, fail-silent startup check (`controller.check_engine`) shows a notice
  when PyPI has a newer release. Per-user state (channel, throttle, last update) lives **outside the
  repo** in `resilience/engine_state.py`'s file — the channel is not a `clients.yaml` setting. Frozen
  builds can't self-update (`engine.can_self_update()`). Design:
  `.tasks/analysis/20260828_auto-update-engine/`.

## Gotchas

## Tests

## Read more
