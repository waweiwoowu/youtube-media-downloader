# Design history

One folder per design, `YYYYMMDD_<topic>/`, oldest first; read its `00_overview.md` first. A
folder is written once. Afterwards only its status line, progress rows, "as built" notes and
`records/` are added to. A later folder supersedes an earlier one where they differ. **This table
is the one place a folder's status is kept**; a phase's record commit updates its row. Code
comments cite these paths, so a folder never moves.

| Folder | What | Status |
|---|---|---|
| [`20260603_refactor-and-restructure`](20260603_refactor-and-restructure/00_overview.md) | the `src/ytmd` package, config-driven 403 recovery, tooling | built (PR #1); released in `v0.2.0`; reviewed in `06` |
| [`20260828_auto-update-engine`](20260828_auto-update-engine/00_overview.md) | engine staleness check, launcher, update and relaunch | Phases 0–3 built (PR #6, 2026-09-16); Phase 4 deferred; tagged `v0.3.0-alpha.1`; not in a stable release |
| [`20261111_audio-source-and-mp3-pipeline`](20261111_audio-source-and-mp3-pipeline/00_overview.md) | audio stream selection, MP3 conversion check | R1 built (PR #11, 2026-11-14); unreleased |
| [`20261124_agent-guides-and-git-grant`](20261124_agent-guides-and-git-grant/00_overview.md) | agent guides, the standing git grant, the guard | Phase 1 audit done; decisions accepted 2026-11-24; Phase A merged (PR #14, 2026-11-24); Phase B merged (PR #15, 2026-11-24); Phase C in progress on the umbrella `docs/agent-guides-restructure` (pushed): C1 built (`records/C1_status.md`); C2 built (`records/C2_claude_extraction.md`); C3 built (`records/C3_root_extraction.md`); C4 built (`records/C4_area_guides.md`); C5 built, size budget missed by 1,477 characters, owner to decide (`records/C5_tightening.md`); C6 built (`records/C6_guide_check.md`); Phase D steps 1–3 done on the umbrella (`records/D_verification.md`); umbrella handed over for review; steps 4–7 after the merge |
