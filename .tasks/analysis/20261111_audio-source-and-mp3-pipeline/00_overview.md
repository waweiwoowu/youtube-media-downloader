# Audio Source Selection & MP3 Conversion — Verification

**Date:** 2026-11-11
**Author:** engineering analysis pass (Claude)
**Branch:** analyzed on `main` (clean, `44de12a`). The analysis and the fix both live on
`fix/audio-source-selection`.
**Scope:** Check that the MP3 path, and the WAV paths that share it, download the right YouTube audio
stream and convert it to MP3 192 kbps without needless quality loss. This is **not** a general audit
or a redesign.
**Status:** **R1 implemented and verified (2026-11-14), see `07`.** Files `01`–`06` are the 2026-11-11
analysis, made before any code changed, and describe the code as it was then. Media used for
measurement was written to a session scratch folder, never the repo.
**Verified against:** yt-dlp **2026.10.26** (the engine in the supplied GUI log), ffmpeg **8.1.1**
(gyan.dev essentials, the repo-root `ffmpeg.exe`), Windows 11, Node as the JS runtime.

---

## Verdict

**The conversion pipeline is correct and lean.** One yt-dlp call downloads a real audio-only DASH
stream: itag **140**, AAC-LC, about 130 kbps, 44.1 kHz. yt-dlp then remuxes it losslessly and runs one
ffmpeg decode→encode to **CBR 192 kbps MP3** with libmp3lame. There is:

- no resampling,
- no filter or normalization,
- no PCM intermediate.

Gapless info stays intact, and the source is deleted afterwards.

**The one real defect is in source selection.** `bestaudio[ext=m4a]/bestaudio/best` means "best
*M4A*", not "best audio":

- It skips the Opus stream (**251**). That stream has the same bitrate and a wider band, and yt-dlp
  itself ranks it first.
- **If 140 is ever missing, it quietly falls back to 139.** That is HE-AAC at about 49 kbps, picked
  even when 251 (about 130 kbps) is available.

The fix is a one-line selector change in `clients.yaml`, plus keeping the GUI's source label in sync.

**MP3 192 kbps is a sound default for your use. The conversion needs no change.**

## Direct answers (brief §6)

| # | Question | Answer |
|---|----------|--------|
| 1 | Is the source selection strategy correct? | **Partly.** It reliably gets the best AAC stream (140), and only ever an audio-only stream on the normal path. But that is not the best-ranked stream, and the fallback has a latent bug (139). → `02`, `04 I1` |
| 2 | Does preferring M4A guarantee the best source? | **No.** It guarantees the best *M4A* stream. yt-dlp ranks Opus 251 higher, and it measures about 4 kHz wider at the same bitrate. With 140 absent, the M4A preference picks a 49 kbps stream. → `02 §3–§4` |
| 3 | Keep preferring M4A, or take the best audio-only stream whatever the container? | **Take the best audio-only stream** (`bestaudio/best`), and keep `bestaudio[ext=m4a]` as the first 403 fallback. The output is MP3, so the source container doesn't matter. Current evidence doesn't support the original reason ("251 tends to 403"). Expect **no audible change** for you; the real gains are removing the 139 trap and no longer hard-coding a YouTube quirk. A conservative AAC-first alternative is in `05`. |
| 4 | Is the FFmpeg conversion pipeline optimal? | **Yes, for this purpose.** One decode→encode, CBR at the requested bitrate, native sample rate and channels, a float path into LAME, no filters. The only leftovers are harmless no-ops (`-movflags +faststart` on an MP3, and `-b:a` on a PCM WAV). → `03` |
| 5 | Is MP3 192 kbps sensible? | **Yes, keep CBR 192.** At about 1.5× the source bitrate, it gives MP3's less efficient codec headroom. 128 is the risky step down. 256 and 320 cost +33% and +67% storage for differences your ABX (≈ chance) shows you can't hear. → `03 §6` |
| 6 | Would keeping the original AAC/Opus help? | **Not audibly for you.** It would mean one lossy generation fewer, and files **about 33% smaller** than the MP3 (2.41 vs 3.57 MiB measured). It only makes sense if all your players handle M4A or Opus. It is a new feature, not a fix. → `03 §7` |
| 7 | Actual bugs or quality issues? | **One:** the HE-AAC 139 fallback. It is latent and never happened in your logs. Everything else is correct or cosmetic. → `04` |

## How to read this analysis

| File | Covers |
|------|--------|
| `01_current_pipeline.md` | **(A)** The traced execution path: exact files, functions, selectors, ffmpeg command lines, and file lifecycle. Also checks the docs against the code. |
| `02_source_selection.md` | **(B)** How the stream is chosen, real format lists from two of your tracks, what-if scenarios, M4A vs Opus, and the "251 403s" claim. |
| `03_mp3_conversion.md` | **(C)** The ffmpeg/LAME settings, the measured output, transcode loss, the 192 kbps question, keeping the original, and the WAV paths. |
| `04_findings.md` | **(D)** Correct / potential improvements / actual issues. |
| `05_fix_plan.md` | **(E)** The smallest changes, why, an implementation and verification plan, rollback, and what *not* to change. |
| `06_evidence.md` | How each claim was checked: scripts, commands, raw numbers, and what is still an assumption. |
| `07_implementation.md` | **(F)** What R1 changed, the tests (written first), the live verification, the status of each finding, and the owner's remaining steps. |

## Evidence labels used throughout

- **[code]**: read in this repo, or in the installed yt-dlp 2026.10.26 source.
- **[run]**: seen by running the app's own code path, or yt-dlp's real postprocessor or selector.
- **[measured]**: numbers from ffmpeg analysis of the actual downloaded and converted files.
- **[log]**: from the console log supplied with the brief.
- **[docs]**: official yt-dlp / FFmpeg documentation.
- **[assumption]**: reasoned but not verified here. These are listed in `06 §7`.

## Decision and outcome

`05` recommended **R1** (`bestaudio/best`), with **R1-alt**
(`bestaudio[ext=m4a][acodec=mp4a.40.2]/bestaudio/best`) as the AAC-first alternative.

**The user chose R1 on 2026-11-14.** It is implemented with R2 and R3 on `fix/audio-source-selection`:

- I1 is fixed and guarded by a regression test.
- The GUI/CLI source label follows the real selector, enforced by a test that runs yt-dlp's own
  selector.
- A live run downloads 251 and produces a CBR 192 kbps, 48 kHz MP3.
- The owner's GUI check and soak test (2026-11-14) found no problems:
  - the label matches, and the estimates are exact;
  - all 20 MP3s came from 251;
  - there was 1 403 in 20 audio downloads, the same rate as before on 140. The first ladder step
    recovered it on the same itag 251.

  See `07 §6–§7`. **Ready to merge.**
