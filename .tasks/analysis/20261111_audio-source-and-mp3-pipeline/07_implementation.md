# F. Implementation Record: R1

**Date:** 2026-11-14
**Decision:** **R1** (`bestaudio/best`), chosen by the user on 2026-11-14. R1-alt was not taken.
**Branch:** `fix/audio-source-selection`. It was renamed from `docs/audio-pipeline-verification-analysis`
so that one branch carries both the analysis (commit `119f361`) and the fix.
**Verified against:** yt-dlp 2026.10.26, ffmpeg 8.1.1 (repo-root `ffmpeg.exe`), Python venv `.venv`.

---

## 1. What changed

The changes are R1, R2 and R3 from `05`, as planned. The architecture, public API, 403 ladder logic,
bitrate, ffmpeg arguments and dependencies are unchanged.

| File | Change |
|---|---|
| `src/ytmd/resilience/clients.yaml` | `formats.audio.primary` changed from `bestaudio[ext=m4a]/bestaudio/best` to **`bestaudio/best`**. The comment now gives the real reason and warns against re-adding `[ext=m4a]`. Fallbacks are unchanged (`bestaudio[ext=m4a]`, then `best[height<=720]/best`). |
| `src/ytmd/resilience/config.py` | The parse default for `audio.primary` matches the YAML. |
| `src/ytmd/core/formats.py` | `AUDIO_FORMAT_PREFER_M4A` is renamed to `AUDIO_FORMAT_DEFAULT = "bestaudio/best"` (it had no other references), and the comment is rewritten. `MP3_PROFILE` and `WAV_PROFILE` use the new constant. |
| `src/ytmd/core/quality.py` | R2: `_source_audio` drops the m4a pool, so it returns the last audio-only stream, falling back to a stream that has audio. The docstring names the drift-guard test. |
| `tests/unit/test_audio_selection.py` | **New.** It runs the packaged selectors through yt-dlp's real format-selection code (see §2). |
| `tests/unit/test_quality.py` | `test_source_audio_mirrors_the_m4a_preference` becomes `test_source_audio_is_the_best_ranked_audio_stream` (`Opus, 129 kbps, 48 kHz`). The WAV size test now expects 48 kHz. Adds `test_source_audio_skips_he_aac_when_140_is_missing`. |
| `tests/unit/test_config.py` | Expects `bestaudio/best`, and asserts that `bestaudio[ext=m4a]` is still the first audio fallback. |
| `docs/usage.md` | Updates the source-label example, the CLI sample output (label and WAV size), and the MP3 row of *Output formats*. |
| `docs/configuration.md` | Updates the YAML snippet. The out-of-date reason "251 tends to 403" is replaced with the real ranking rule, plus a warning about `[ext=m4a]` and about keeping `_source_audio` in sync. |
| `docs/library.md` | Updates the example output comment. |
| `docs/troubleshooting.md` | The format-fallback step now names AAC `m4a` (140) as the first audio fallback. |
| `docs/architecture.md` | One sentence on the drift guard. |
| `CHANGELOG.md` | `[Unreleased]` gets a **Changed** entry (best-ranked source; 48 kHz) and a **Fixed** entry (I1). |

Two changes go beyond the `05 §5` table:

- **The drift guard lives in its own test module**, so `test_quality.py` stays free of `yt_dlp`.
- **`troubleshooting.md` and `architecture.md`** are touched, because they described the audio
  fallbacks and the label logic.

## 2. Tests, written before the fix

`tests/unit/test_audio_selection.py` uses a real format list, cut down from Track A's probe on
2026-11-11 and kept in yt-dlp's sort order:

- the storyboard,
- HLS 233/234, whose codec isn't reported,
- the DASH audio streams 139, 249, 250, 140 and 251,
- one video-only stream,
- progressive stream 18.

It runs each selector the way yt-dlp's own download path does: `YoutubeDL._select_formats(formats,
build_format_selector(spec))`, with `check_formats: False` so nothing touches the network.

| Test | Guards |
|---|---|
| `test_primary_selector_picks_the_best_ranked_audio[6 scenarios]` | The packaged `audio_primary` picks 251 / 251 / 140 / 140 / 251 / 18 for all streams, 140 missing, 251 missing, no Opus, no m4a, and progressive only. |
| `test_source_label_names_the_stream_the_download_selects[6 scenarios]` | **Drift guard.** The GUI/CLI label (`_source_audio`) names the same stream yt-dlp actually selects. A future `clients.yaml` edit that isn't copied into `core/quality.py` fails here. |
| `test_never_drops_to_he_aac_while_a_full_rate_stream_exists` | **I1 regression.** With 140 missing, the pick is 251 and the label reads `Opus, 131 kbps, 48 kHz`. |
| `test_m4a_stays_the_first_403_fallback` | The ladder's `format_fallback` still offers AAC 140 first, and 18 when no DASH audio is left. |

**Before the fix**, run against the unchanged selector, three tests failed as intended. The 139 pick is
I1, reproduced in a test:

```
test_primary_selector_picks_the_best_ranked_audio[all streams]   AssertionError: assert '140' == '251'
test_primary_selector_picks_the_best_ranked_audio[140 missing]   AssertionError: assert '139' == '251'
test_never_drops_to_he_aac_while_a_full_rate_stream_exists       AssertionError: assert '139' == '251'
3 failed, 11 passed
```

The drift-guard rows passed both before and after the fix. That is expected: the old label code
mirrored the old selector, and the new label code mirrors the new one.

**After the fix:**

| Check | Result |
|---|---|
| `pytest` (full suite) | **172 passed.** The baseline before any change was 157. |
| `ruff check .` | All checks passed |
| `mypy src` | No issues in 25 source files |

**About `_select_formats`.** It is a private yt-dlp method. It is the exact call yt-dlp's own download
path makes (`YoutubeDL.py:3084`), and it computes the selector context the same way. If a future
yt-dlp renames it, this test fails with an `AttributeError`, not a wrong answer. In that case fix the
`_pick` helper, not the assertions.

## 3. End-to-end verification on a real track **[run]**

Run on 2026-11-14 with the CLI and Track A (`HvbggieqqUk`, 156 s). Output went to the session scratch
folder, not the repo, with `YTMD_LOG_LEVEL=DEBUG`.

| Check (`05 §7`) | Expected | Result |
|---|---|---|
| `ytmd <url>` (extract only) | `… from Opus, 131 kbps, 48 kHz` | `Audio quality (MP3; --audio-quality KBPS), from Opus, 131 kbps, 48 kHz:` ✅ |
| Selector passed to yt-dlp | `'format': 'bestaudio/best'` | Shown in the yt-dlp options in the debug log ✅ |
| Stream downloaded (MP3) | `Downloading 1 format(s): 251` | ✅ The source is `superior_r1.webm`, 2.43 MiB |
| FixupM4a | does not run | No `[FixupM4a]` line ✅ |
| Source cleanup | deleted | `Deleting original file … superior_r1.webm` ✅ |
| MP3 output | 48000 Hz, stereo, 192 kb/s CBR | `mp3, 48000 Hz, stereo, fltp, 192 kb/s`, with an **`Info`** header (CBR) at byte 81 ✅ |
| MP3 size vs estimate | ~3.6 MB | 3,745,773 B = 3.57 MiB ✅ |
| Gapless info | encoder delay recorded | `start: 0.023021` = 1105 / 48000 ✅ |
| WAV-only output | 48 kHz 16-bit | `pcm_s16le, 48000 Hz, stereo` ✅ |
| WAV size vs estimate | ~28.6 MB | 29,952,706 B = 28.57 MiB, against an estimate of 29,952,044 B (+662 B of extra WAV header chunks) ✅ |
| 403s | none expected | None, and no ladder step was used ✅ |

**Side benefit (P5).** The MP3's tags now carry only `encoder`. The meaningless M4A brand tags
(`major_brand`, `minor_version`, `compatible_brands`) came from the M4A container and are gone with a
WebM source. Title and artist tags are still not written; that remains optional O2.

## 4. Status of the findings (`04`)

| ID | Status after R1 |
|---|---|
| **I1** (HE-AAC 139 trap) | **Fixed.** A regression test guards it. |
| P1 (best-ranked stream) | **Done.** The source is 251. |
| P2 (hand-copied selector) | **Done**, and guarded by the drift test. |
| P3 (outdated "251 403s" rationale) | **Done** in `clients.yaml`, `core/formats.py` and `docs/configuration.md`. |
| P4 (`-b:a` on WAV) | Unchanged (optional O3). |
| P5 (tags) | **Partly resolved as a side effect**: the junk tags are gone. Title and artist are still optional O2. |
| P6 (FixupM4a remux) | **Gone.** It doesn't run for a WebM source. |
| P7 (keep original) | Unchanged (optional O1). The kept file would now be `.opus`. |
| C1–C11 | Still hold. C1 and C8 now describe 251 (Opus, 48 kHz) where they said 140. |

## 5. Still to do: owner actions

1. **GUI check.** ✅ **Done** (§7): the label reads `Source audio: Opus, 131 kbps, 48 kHz`, and the
   estimates match the files.
2. **Soak test.** ✅ **Done** (§7): 20 MP3 and 6 MP4 downloads from the full console log. There was
   1 403 (on 251), recovered by the first ladder step. AAC 140 was never needed.
3. **Merge.** Push `fix/audio-source-selection` and open a PR into `main`.
4. **Existing library.** There is no need to re-download MP3s made from 140. The difference is above
   16 kHz and inaudible for you (`02 §4`, `03 §5`).

**Rollback.** The fix is one self-contained `fix(audio): …` commit, separate from the analysis
commits, so `git revert` of that commit restores the old selector, label code, tests and docs together.
To switch to R1-alt instead, change the `primary:` line in `clients.yaml` and the `config.py` default
to `bestaudio[ext=m4a][acodec=mp4a.40.2]/bestaudio/best`, and restore the m4a pool in `_source_audio`
using the filter from `05 §4`. The drift guard and the scenario table in `test_audio_selection.py` show
which expectations change (all streams → 140).

## 6. Owner live check in the GUI (2026-11-14) **[log][measured]**

The owner ran `run_gui.bat` (yt-dlp 2026.10.26) and downloaded one track, IVE "SNAKESKIN" MV
(`szV_1oOjIzw`, 205 s), as **MP3 and MP4** in the same job. The console log was supplied, and the two
output files were inspected with `ffmpeg -i`.

| What | Seen | Verdict |
|---|---|---|
| Probe: audio streams offered | `233, 234, 139, 249, 250, 140, 251`, the usual set with 140 present | Normal path ✅ |
| MP3: stream downloaded | `Downloading 1 format(s): 251` → `….webm` (3.20 MiB) | R1 working in the GUI ✅ |
| MP3: post-processing | No `[FixupM4a]`; `[ExtractAudio] … .mp3`; `Deleting original file … .webm` | As designed ✅ |
| MP3 file | `mp3, 48000 Hz, stereo, fltp, 192 kb/s`, start 0.023021 (encoder delay recorded); tags: `encoder` only; 4,930,605 B | CBR 192, 48 kHz, gapless info intact ✅ |
| MP4: streams downloaded | `400+251` (AV1 2560×1440 + Opus) | Unchanged by R1: the video selector is `bestvideo+bestaudio/best` ✅ |
| MP4: `[VideoConvertor] Not converting … already is in target format mp4` | The file is `av1` video + **`aac (LC)` 48000 Hz, 196 kb/s** | **Expected, not a problem** (see below) ✅ |
| 403s | No `403 recovery` lines | ✅ (soak 1/≈20) |

**Why the VideoConvertor line is harmless.** `MP4_PROFILE.postprocessor_args`
(`-c:v copy -c:a aac -b:a 192k`) is passed to yt-dlp as a plain list (`downloader.py:307`).
yt-dlp's `cli_configuration_args` (`utils/_utils.py:3611`) applies a list-form `postprocessor_args`
to **every** ffmpeg postprocessor, the **Merger** included. So the Opus → AAC 192k re-encode already
happens during the merge, and the VideoConvertor then finds a finished `.mp4` and skips it. The file
confirms it: the audio is AAC-LC, the video is copied as AV1 1440p, and the size is 79.9 MB. This
matches `docs/usage.md` ("video copied, audio normalized to AAC 192 kbps"). R1 doesn't touch this
path: the MP4 already used 251 for its audio before the fix.

**Other notes from the log (no action):**

- **The double space in the file name is in the YouTube title itself.**
  `yt-dlp --print title` gives `IVE 아이브 'SNAKESKIN'  MV`. It is not a sanitizer bug.
- **`Extracting URL` appears three times for this job**: the probe, then one extraction per selected
  format (MP3, MP4). This is the known extra-extraction cost (`04`, out of scope). It costs time and
  requests, not quality.
- **`Sleeping 5.00 / 6.00 seconds as required by the site`** is yt-dlp's own pacing before a YouTube
  media download, not the app's.

## 7. GUI label check and soak test (2026-11-14) **[run][measured]**

**GUI label.** The owner's screenshot of the main window, with IVE "SNAKESKIN" (`szV_1oOjIzw`, 3:25)
fetched, MP3 192 kbps and MP4 1440p ticked:

| GUI shows | Actual file (§6) | Verdict |
|---|---|---|
| `Source audio: Opus, 131 kbps, 48 kHz` | MP3 made from 251, 48000 Hz | ✅ The label names the stream downloaded |
| MP3 `~4.7 MB` | 4,930,605 B = 4.70 MiB | ✅ exact |
| MP4 `~76.0 MB` (1440p) | 79,922,996 B = 76.22 MiB | ✅ within 0.3% |
| WAV `~37.5 MB` (not ticked) | 205 s × 48000 × 2 ch × 2 B + 44 = 37.54 MiB, at the **48 kHz** source rate | ✅ follows the new source (it would read ~34.5 MB at 44.1 kHz) |
| `Estimated total ~80.7 MB` | 4.7 + 76.0 | ✅ |

**Soak test** **[log]**. The owner's full GUI console log for 15:42–16:53 was supplied: 24 probes and
26 download jobs (20 MP3, 6 MP4), all on yt-dlp 2026.10.26.

| # | Video | MP3 | Stream | 403? |
|---|---|---|---|---|
| 1 | `szV_1oOjIzw` | IVE 'SNAKESKIN' MV | 251 | — |
| 2 | `e91HyUPLaMM` | ELEVEN | 251 | — |
| 3 | `4pjWi5POJvI` | Take It | 251 | — |
| 4 | `l-jZOXa7gQY` | LOVE DIVE | 251 | **Yes, on the base attempt.** `client_tv` downloaded **251** in ~3.6 s |
| 5 | `pXbugSyo0tI` | 02. ROYAL | 251 | — |
| 6 | `CVxTT38_J4c` | 01. After LIKE | 251 | — |
| 7 | `K_ONXvktaIY` | 02. My Satisfaction | 251 | — |
| 8 | `8ZcfwNisYso` | 01. Blue Blood | 251 | — |
| 9 | `Bdzv7JBvkis` | 02. I AM | 251 | — |
| 10 | `r572qh2__-U` | 03. Kitsch | 251 | — |
| 11 | `1L1F7mqOzvU` | 04. Lips | 251 | — |
| 12 | `PfWBbPV2Sos` | 05. Heroine | 251 | — |
| 13 | `ZlJNkflJjA4` | 06. Mine | 251 | — |
| 14 | `27Tvv1JE3QU` | 07. 섬찟 (Hypnosis) | 251 | — |
| 15 | `wdwpSu5816A` | 08. NOT YOUR GIRL | 251 | — |
| 16 | `qq8R7dTuMfQ` | 01. BLACKHOLE | 251 | — |
| 17 | `Jt7lcS77pto` | IVE 'NOT YOUR GIRL' Special Clip | 251 | — |
| 18 | `gYTDhHGK6TQ` | 02. BANG BANG | 251 | — |
| 19 | `1Lmy7qwmSMc` | IVE 'BLACKHOLE' MV | 251 | — |
| 20 | `aEozUW0fVww` | 09. 궁금해 (Next Page) | 251 | — |

The **MP4s** were `szV_1oOjIzw` (`400+251`), plus `F0B7HDiY-10`, `6ZUIwj3FgUY`, `pG6iaOMV46I`,
`Jt7lcS77pto` and `1Lmy7qwmSMc` (`401+251`). All 6 had no 403, and each logged the expected
`[VideoConvertor] Not converting` line (§6).

**Results:**

- **Source stream.** 20 of 20 MP3s were made from 251. None used `[FixupM4a]`, and every `.webm`
  source was deleted. The 4 MP3s still in `downloads/` are 48 kHz, CBR 192 (`Info` header).
- **403 rate.** 1 in 20 audio downloads (5%), and 0 in 6 MP4s, which also fetch 251. The 2026-11-11
  log, before the fix, had 1 in 15 (6.7%), on 140. That is the same rate within noise. The ladder
  never got past its first step, and the AAC `format_fallback` was never used.
- **Is a 403 tied to the codec?** No. The download that 403'd on 251 got **the same itag 251** a
  moment later on another player client. So the 403 belonged to the session or client, not the
  stream, which is what `02 §6` assumed. That assumption is now backed by a direct observation.
- **One detail, not acted on.** The failing base attempt was the only *download* extraction served
  YouTube player `8cd7dd12`; every other download got `fad7e4e9`. (`8cd7dd12` also showed up on two
  probes that weren't followed by a download.) A single case can't show cause and effect. It fits the
  usual pattern of YouTube A/B-testing a player version, which the ladder and engine updates handle.
- **I1's trigger never occurred.** All 24 probes listed the full set
  (`233, 234, 139, 249, 250, 140, 251`), with 140 always present. That is expected: I1 is a rare,
  latent case, and its guard is the regression test.

**Conclusion.** R1 holds up in real use: every MP3 came from 251, and the 403 rate on 251 matches the
earlier rate on 140. R1-alt is not needed. Every check in `05 §7` is done. **Ready to merge.**

