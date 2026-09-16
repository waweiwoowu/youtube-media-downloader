# Contributing & Building

How to set up a dev environment, run the gates, build the standalone executable, and the conventions to
follow. The authoritative engineering rules are in [`AGENTS.md`](../AGENTS.md); this is the practical
how-to.

- [Dev setup](#dev-setup)
- [Tests](#tests)
- [Lint & types](#lint--types)
- [Pre-commit](#pre-commit)
- [Continuous integration](#continuous-integration)
- [Project layout](#project-layout)
- [Conventions](#conventions)
- [Building the standalone .exe](#building-the-standalone-exe)

## Dev setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; source .venv/bin/activate elsewhere
pip install -e ".[dev]"          # app + pytest, pytest-mock, ruff, mypy
```

Run the dev tools via the **venv interpreter** so they see the editable install and the deps, e.g.
`.venv\Scripts\python.exe -m pytest`. See [Installation](installation.md) for ffmpeg.

## Tests

```bash
pytest                  # the default suite (fast, offline)
pytest -m network       # opt-in tests that hit the real network/YouTube
pytest -q -k policy     # a subset
```

- The suite is **offline by default**; tests that would hit YouTube are marked `network` and
  deselected (they're flaky and CI IPs get blocked).
- The pure modules (`core/`, `resilience/strategies`/`policy`, `errors`) are unit-tested directly. The
  downloader is exercised with a `bare` fixture (constructed via `__new__` to skip network) and fake
  `yt_dlp.YoutubeDL` stand-ins — see [`tests/conftest.py`](../tests/conftest.py).
- Keep new logic testable without the network. The resilience policy in particular should stay
  regression-tested ([`tests/unit/test_policy.py`](../tests/unit/test_policy.py)).
- Tests never touch your real [engine update state](configuration.md#engine-update-state): an autouse
  fixture in [`tests/conftest.py`](../tests/conftest.py) points it at a temp directory. Keep it that way.

## Lint & types

```bash
ruff check .            # lint (and `ruff check . --fix` to autofix)
mypy src                # type-check
```

Both must pass. Config is in [`pyproject.toml`](../pyproject.toml): ruff selects `E/F/W` (with `E501`
off for the long header/UA strings); mypy runs against the host interpreter with
`ignore_missing_imports` (yt-dlp/pydub ship no stubs).

## Pre-commit

```bash
pre-commit install              # run ruff + mypy on every commit
pre-commit run --all-files      # one-off across the repo
```

Config: [`.pre-commit-config.yaml`](../.pre-commit-config.yaml). mypy runs from the local venv
(`language: system`) so it sees the editable install.

## Continuous integration

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs on push to `main` and on PRs:

- a **lint** job: `ruff check .` + `mypy src` (Python 3.12);
- a **test** job: `pytest -m "not network"` across Python **3.10–3.13**.

Keep it green. Network tests never run in CI.

## Project layout

See [Architecture → Package layout](architecture.md#package-layout) for the full tree. In short:
front-ends (`gui/`, `cli.py`) → `controller.py` → `downloader.py` → `core/` (pure) + `resilience/`
(403 policy) + `postprocess/` (ffmpeg) + `errors.py`.

## Conventions

- **Don't commit or push unless asked.** If you're on `main`, branch first:
  `feat/*` / `fix/*` / `refactor/*` / `docs/*` / `chore/*`.
- **[Conventional Commits](https://www.conventionalcommits.org/)**, no emojis.
- **Preserve the public API** ([Library API](library.md)) so the GUI/CLI keep working.
- **For 403 fixes**, update `yt-dlp` and edit [`clients.yaml`](../src/ytmd/resilience/clients.yaml)
  before touching extraction code (see [Configuration](configuration.md) and
  [Troubleshooting](troubleshooting.md)).
- **Don't reintroduce** a hard-coded 403 ladder, per-format download methods, a UTF-16
  `requirements.txt`, a committed `ffmpeg.exe`, or `logging.basicConfig` inside the library.
- **Keep docs honest.** If you change behavior, update the relevant page here and the top-level docs.
- **Update the changelog.** Add to `[Unreleased]` in [`CHANGELOG.md`](../CHANGELOG.md)
  ([Keep a Changelog](https://keepachangelog.com) + [SemVer](https://semver.org)).
- **Don't commit** generated/ignored artifacts (`downloads/`, `dist/`, `build/`, `__pycache__/`, the
  venv, `ffmpeg.exe`).

## Building the standalone .exe

Produces a single Windows executable that bundles ffmpeg and `clients.yaml` and needs no Python on the
target machine.

```bash
python scripts/fetch_ffmpeg.py     # ensure ffmpeg.exe is at the repo root
python scripts/build_exe.py        # -> dist/YouTubeMediaDownloader.exe
```

- [`scripts/build_exe.py`](../scripts/build_exe.py) wraps PyInstaller (`--onefile --windowed`),
  collects all `ytmd` submodules, and bundles `ffmpeg.exe`, the icon, and
  `resilience/clients.yaml` as package data. It installs the `build` extra (PyInstaller) if missing.
- [`build.bat`](../build.bat) is a thin shim over it (activates the venv, runs the script).
- The PyInstaller entry script is [`scripts/launch_gui.py`](../scripts/launch_gui.py) (trivial — it
  just imports `ytmd.gui.main`).
- The `.exe` **can't update its download engine** (`yt-dlp` is baked in, and there's no pip or
  launcher); the GUI shows a "run from source" notice instead. Rebuild to pick up a newer engine.

> After building, smoke-test the `.exe`: launch it, fetch a URL, and do one download to confirm ffmpeg
> and `clients.yaml` resolve inside the bundle.
