# D. Findings

> **Snapshot from 2026-11-11, before the fix.** I1, P1, P2, P3 and P6 are resolved by R1 (2026-11-14),
> and P5 is partly resolved. The per-item status is in `07 §4`.

## Correct and working as intended

| ID | Finding | Evidence |
|---|---|---|
| C1 | A real **audio-only** stream (itag 140, AAC-LC 129.5 kbps, 44.1 kHz) is downloaded first and then converted. On the normal path the app never downloads a video or progressive stream for audio. | [run][log] |
| C2 | **Exactly one lossy step: AAC → MP3.** FixupM4a is a lossless remux. | [run] |
| C3 | **CBR 192 kbps is applied exactly as requested.** The user's bitrate reaches the encoder through `quality_overlay` and holds across every 403 ladder attempt. | [code][measured] |
| C4 | **No resampling**, stereo kept, a float path into LAME, and **no filters or normalization**. | [run] |
| C5 | Gapless and encoder-delay info are handled: the `Info` tag is written, and the decoded MP3 lines up sample-exactly with its source. | [measured] |
| C6 | **No unnecessary intermediate files** (no PCM or WAV temp), and the source is deleted after conversion. | [run][log] |
| C7 | **No ffprobe needed.** yt-dlp falls back to `ffmpeg -i` to detect the codec. | [run] |
| C8 | The GUI/CLI "source audio" label truthfully describes the stream actually downloaded (today). | [run] |
| C9 | **Correct fallback with no M4A:** 251 is picked. A combined (video) stream is only the last resort. | [run] |
| C10 | WAV alone gives 16-bit PCM at the source rate. MP3 + WAV converts the WAV from the MP3. Both behave as documented. | [run][code] |
| C11 | **The 192 kbps CBR default fits your use case.** | `03 §6` |

## Potential improvements (not defects)

| ID | Improvement | Benefit | Action |
|---|---|---|---|
| P1 | Prefer the **best-ranked** stream (251) instead of the best M4A (140). | 20 kHz instead of 16 kHz bandwidth at the same bitrate tier. Follows yt-dlp's maintained ranking and the project's own no-hard-coding rule. **Audible benefit for you: unlikely.** | R1 |
| P2 | `_source_audio` (`core/quality.py:204`) copies the selector by hand in Python. Any `clients.yaml` edit silently breaks the GUI's source label and the WAV size estimate. | Keeps the label and estimate truthful. | R2 (must ship with R1) |
| P3 | The rationale "251 tends to 403" in `clients.yaml:21`, `core/formats.py:7-11` and `docs/configuration.md:86` is out of date. | Prevents a wrong rationale from steering future edits. | R3 |
| P4 | Cosmetic: WAV_PROFILE's `preferredquality: "192"` adds a `-b:a 192.0k` that does nothing for PCM. | Cleaner arguments. | Optional O3 |
| P5 | Cosmetic: the MP3 inherits meaningless M4A container tags and gets no title or artist tag. | Tidier library tagging. | Optional O2 |
| P6 | The FixupM4a remux before a transcode is redundant (lossless, about 0.1 s). | Negligible. | **No action.** It disappears under R1, because the source is WebM. |
| P7 | Keeping the original AAC instead of the MP3 would be about ⅓ smaller, with one lossy generation fewer. | Storage. | Optional O1 (a feature) |

## Actual issues requiring attention

### I1 — HE-AAC fallback trap (Medium, latent) — **fixed by R1, see `07`**

**What happens.** If itag 140 is missing while 139 is present, `bestaudio[ext=m4a]` picks **139**
(HE-AAC, about 49 kbps, with the treble synthesized by SBR). It does so even when **251** (Opus, about
130 kbps) is available.

- **How it was checked:** yt-dlp's own selector engine was run against the real format lists of two of
  your tracks (`02 §3`).
- **Seen in the supplied log?** No; 140 was always present.
- **Can it be triggered?** Yes. The log shows SABR-related format skipping (`client_tv` step), which is
  the situation in which single itags drop out.

**Impact.** A silent quality loss in the final MP3: the 192 kbps encode faithfully reproduces a
49 kbps source. The GUI label would read "AAC, 49 kbps, 22.05 kHz", but nothing warns.

**Fix.** R1, or R1-alt (`05`).

**No other defects were found in the download or conversion path.**

## Out of scope (noted only)

- **Repeated extraction.** Every download extracts the video again: the probe, then one extraction
  per selected format. The log shows "Extracting URL" twice for one format, and three times for MP3 +
  MP4 (`07 §6`). This costs time and requests, not quality.
- **MP4 audio.** The MP4 path re-encodes its audio (Opus 251 → AAC 192k). That is documented behavior.
  It was not analyzed here, but the 2026-11-14 owner run confirms it happens in the Merger step
  (`07 §6`).
