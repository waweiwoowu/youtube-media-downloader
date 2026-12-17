# Design history

One folder per design, `YYYYMMDD_<topic>/`, oldest first; read its `00_overview.md` first. A
folder is written once. Afterwards only its status line, progress rows, "as built" notes and
`records/` are added to. A later folder supersedes an earlier one where they differ. **This table
is the one place a folder's status is kept**; a phase's record commit updates its row. Code
comments cite these paths, so a folder never moves.

| Folder | What | Status |
|---|---|---|
| [`20260603_refactor-and-restructure`](20260603_refactor-and-restructure/00_overview.md) | the `src/ytmd` package, config-driven 403 recovery, tooling | built (PR #1); released in `v0.2.0`; reviewed in `06` |
| [`20260828_auto-update-engine`](20260828_auto-update-engine/00_overview.md) | engine staleness check, launcher, update and relaunch | Phases 0–3 built (PR #6, 2026-09-16); Phase 4 deferred; tagged `v0.3.0-alpha.1` (a tag only); released in the pre-release `v0.3.0-alpha.2` (2026-11-27); not in a stable release |
| [`20261111_audio-source-and-mp3-pipeline`](20261111_audio-source-and-mp3-pipeline/00_overview.md) | audio stream selection, MP3 conversion check | R1 built (PR #11, 2026-11-14); released in the pre-release `v0.3.0-alpha.2` (2026-11-27); not in a stable release |
| [`20261124_agent-guides-and-git-grant`](20261124_agent-guides-and-git-grant/00_overview.md) | agent guides, the standing git grant, the guard | Phase 1 audit done; decisions accepted 2026-11-24; Phase A merged (PR #14, 2026-11-24); Phase B merged (PR #15, 2026-11-24); Phase C merged (PR #16, 2026-11-25; `records/C1_status.md` … `records/C6_guide_check.md`); Phase D recorded (`records/D_verification.md`): launch set 14,119 characters, 5.8k tokens (8.9k before); D1 (≤ 5,200) missed, accepted by the owner 2026-11-25; `/status` shows no length warning; the `network` marker is deselected by default (2026-11-25); `scripts/check_guides.py` has unit tests, in `TEST_INPUTS` (2026-11-25); the guard's live tries passed, all four area guides seen loading, the pre-commit hook installed, and the guide check's own test fixed to pass on `main` (2026-11-27); the guard and the guide check (dev tooling) are in `v0.3.0-alpha.2`'s notes; not yet run: the dry reads |
| [`20261210_v0.3.0-final-release`](20261210_v0.3.0-final-release/00_overview.md) | the last cycle: Python 3.11 floor, tags and compatible MP4, final cleanups, Windows install and start, a Chinese README, going public, archive | all decisions made (G1–G8 2026-12-11, G9–G14 2026-12-16); Phase A built and merged (PR #25, 2026-12-16); Phase B built and merged (PR #26, 2026-12-17); Phase C built and merged (PR #29, 2026-12-17); Phase D built on `feat/windows-install-and-start` (2026-12-17), PR pending and the owner's check to run; Phases E–F not started |
