# Design history

These folders were written during development, by the owner and agent sessions, and are kept as a
record. The project ends with the last folder's Phase F (the `v0.3.0` release and the archive);
nothing after it is planned.

One folder per design, `YYYYMMDD_<topic>/`, oldest first; read its `00_overview.md` first. A
folder is written once. Afterwards only its status line, progress rows, "as built" notes and
`records/` are added to. A later folder supersedes an earlier one where they differ. **This table
is the one place a folder's status is kept**; a phase's record commit updates its row. Code
comments cite these paths, so a folder never moves.

Commit ids and PR numbers cited before 2026-12-22 are those of the private repository this one was
copied from: [`commit-map.txt`](commit-map.txt) maps each old commit id to its id here. The four
commits after `35c82cb` were rewritten once more when the public repository was re-created:
[`commit-map-identity-fix.txt`](commit-map-identity-fix.txt) maps them.

| Folder | What | Status |
|---|---|---|
| [`20260603_refactor-and-restructure`](20260603_refactor-and-restructure/00_overview.md) | the `src/ytmd` package, config-driven 403 recovery, tooling | built (PR #1); released in `v0.2.0`; reviewed in `06` |
| [`20260828_auto-update-engine`](20260828_auto-update-engine/00_overview.md) | engine staleness check, launcher, update and relaunch | Phases 0–3 built (PR #6, 2026-09-16); Phase 4 (the PO-token provider) won't be done; tagged `v0.3.0-alpha.1` (a tag only); released in the pre-release `v0.3.0-alpha.2` (2026-11-27); not in a stable release |
| [`20261111_audio-source-and-mp3-pipeline`](20261111_audio-source-and-mp3-pipeline/00_overview.md) | audio stream selection, MP3 conversion check | R1 built (PR #11, 2026-11-14); released in the pre-release `v0.3.0-alpha.2` (2026-11-27); not in a stable release |
| [`20261124_agent-guides-and-git-grant`](20261124_agent-guides-and-git-grant/00_overview.md) | agent guides, the standing git grant, the guard | Phase 1 audit done; decisions accepted 2026-11-24; Phase A merged (PR #14, 2026-11-24); Phase B merged (PR #15, 2026-11-24); Phase C merged (PR #16, 2026-11-25; `records/C1_status.md` … `records/C6_guide_check.md`); Phase D recorded (`records/D_verification.md`): launch set 14,119 characters, 5.8k tokens (8.9k before); D1 (≤ 5,200) missed, accepted by the owner 2026-11-25; `/status` shows no length warning; the `network` marker is deselected by default (2026-11-25); `scripts/check_guides.py` has unit tests, in `TEST_INPUTS` (2026-11-25); the guard's live tries passed, all four area guides seen loading, the pre-commit hook installed, and the guide check's own test fixed to pass on `main` (2026-11-27); the guard and the guide check (dev tooling) are in `v0.3.0-alpha.2`'s notes; the dry reads won't be done (2026-12-18); the guard was removed on 2026-12-31 (`chore/one-guard`): the owner's `dev-kit` repository has one for all projects |
| [`20261210_v0.3.0-final-release`](20261210_v0.3.0-final-release/00_overview.md) | the last cycle: Python 3.11 floor, tags and compatible MP4, final cleanups, Windows install and start, a Chinese README, going public, archive | all decisions made (G1–G8 2026-12-11, G9–G14 2026-12-16); Phase A built and merged (PR #25, 2026-12-16); Phase B built and merged (PR #26, 2026-12-17); Phase C built and merged (PR #29, 2026-12-17); Phase D built and merged (PR #30, 2026-12-17), the owner's check passed (2026-12-17); Phase E built and merged (PR #31, 2026-12-18); Phase F: `release/v0.3.0` merged (PR #32) and tagged `v0.3.0`; published as a new public repository with its GitHub release (2026-12-22); the last docs-only branch merged (2026-12-22); its commits carried a personal e-mail address, so the public repository was re-created from a corrected copy (2026-12-22, `04` As built, the identity fix); the archive is the owner's |

## Won't do

Ideas the designs raised and the project ends without. Each was reasonable; none belonged in the
final release ([`02_changes.md` §6](20261210_v0.3.0-final-release/02_changes.md#6-out-of-scope)):

- playlists, batch downloads, job lists, a paste field for jobs;
- an HTTP service, Docker, Telegram, an MCP server;
- other sites (Instagram, Threads…);
- the PO-token provider (20260828 Phase 4): PO-token 403s never recurred;
- a single-instance guard (20260828 F8) and a shared logging helper (20260603 R7);
- the four dry reads (20261124 Phase D);
- a Chinese window, or Chinese `docs/` (only `README_zh.md` is in Chinese);
- a desktop shortcut made by `install.bat`, an installer (`.msi`), code signing.
