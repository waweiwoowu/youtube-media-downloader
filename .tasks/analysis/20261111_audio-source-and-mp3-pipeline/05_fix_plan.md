# E. Recommendations & Fix Plan

> **Decision (2026-11-14): R1.** It is implemented with R2 and R3 on `fix/audio-source-selection`.
> What was actually done, and how it was verified, is recorded in `07_implementation.md`.

## 1. Summary

| ID | Change | Fixes | Status |
|---|---|---|---|
| **R1** | `clients.yaml` → `formats.audio.primary: "bestaudio/best"` | I1, P1 | **Chosen; implemented** (`07`) |
| R1-alt | `formats.audio.primary: "bestaudio[ext=m4a][acodec=mp4a.40.2]/bestaudio/best"` | I1 only | Not chosen (kept as the fallback option) |
| **R2** | Make `core/quality.py::_source_audio` copy the new selector, and add a test that catches drift | P2 | **Implemented** |
| **R3** | Update the out-of-date constants, comments, docs, and tests; add a CHANGELOG entry | P3 | **Implemented** |
| — | Bitrate, CBR, ffmpeg arguments, the MP3+WAV rule | — | **No change** |
| O1–O3 | Keep-original output, tags, WAV no-op argument | P4, P5, P7 | Optional; not recommended now |

**Total footprint:** one YAML line plus a few lines of Python, with tests, docs, and the changelog. No
change to the architecture, the public API, the 403 ladder logic, or dependencies.

## 2. R1 — let yt-dlp rank the audio (recommended)

```yaml
# src/ytmd/resilience/clients.yaml
formats:
  audio:
    # Let yt-dlp rank the audio-only streams: YouTube's quality tier first, then codec
    # (opus > aac). On YouTube today that is Opus 251 (~130 kbps, full 20 kHz band) over
    # AAC 140 (~130 kbps, 16 kHz). Don't filter on ext=m4a here: when 140 is missing,
    # [ext=m4a] picks 139 (HE-AAC ~49 kbps) over a ~130 kbps Opus stream.
    primary: "bestaudio/best"
    fallbacks:
      - "bestaudio[ext=m4a]"       # AAC (140) if the best-ranked stream 403s
      - "best[height<=720]/best"   # single progressive stream (e.g. 18) when DASH audio 403s
```

**Why** (all verified in `02`):

- **It fixes I1.** 251 beats 139 on YouTube's tier (`quality` 3 vs 2) before codec is even compared.
- **It picks the best-ranked stream.** Today that is 251, with a 20 kHz band against 140's 16 kHz, at
  the same bitrate.
- **It follows yt-dlp's maintained ranking** instead of a hard-coded YouTube quirk, which is the
  principle behind the 2026-06 refactor. Future changes (new tiers, DRC variants, choosing the
  original-language track) are handled upstream.
- **The 403 safety net is unchanged.** The ladder's final `format_fallback` step still tries
  `bestaudio[ext=m4a]` first.

**Expected benefit:**

- A silent quality failure (I1) is removed.
- The source gains about 4 kHz of bandwidth.
- **Honest expectation: no audible change for your listening.** At 192 kbps the MP3's waveform SNR
  against its source is the same either way (25.3 vs 25.9 dB, `03 §5`).

**Side effects:**

- **MP3s become 48 kHz**, the Opus rate. There is no resampling, and 48 kHz is a standard MP3 rate.
  Size is unchanged, because CBR size depends only on bitrate and length.
- **WAV-only output becomes 48 kHz 16-bit**, about 8.8% larger.
- **FixupM4a no longer runs** for a WebM source, which removes one ffmpeg pass.
- **The GUI/CLI source label** reads `Opus, 131 kbps, 48 kHz`.
- **Risk:** if 251 turns out to 403 more often than 140 for you, downloads get slower. Before the
  format fallback, the ladder walks the client swaps, and each costs an extraction plus a few seconds.
  The evidence says this won't happen (`02 §6`); the soak test in §7 confirms it.

## 3. R1-alt — keep AAC first, exclude HE-AAC

```yaml
    primary: "bestaudio[ext=m4a][acodec=mp4a.40.2]/bestaudio/best"
```

- Keeps today's exact behavior on the normal path (140), and fixes I1: when 140 is missing it picks
  251, never 139. Verified in `02 §3`.
- `mp4a.40.2` is AAC-LC, so a 256 kbps AAC-LC stream (itag 141, Premium only) would still qualify.
- **Choose this if** you prefer *no behavior change* on the normal path over the wider-band source, or
  if you might later add a keep-original output (O1), where M4A compatibility matters.
- The R2 and R3 work is the same. The expected label stays `AAC, …, 44.1 kHz`.

## 4. R2 — keep the source label truthful

`_source_audio` (`core/quality.py:204-210`) feeds three things: the GUI's "Source audio: …" line, the
CLI's "from …" line, and the WAV size estimate. It copies the selector by hand, so it must change in
the same commit.

**For R1:**

```python
def _source_audio(formats):
    """The stream MP3/WAV are made from — mirrors the default audio selector,
    ``bestaudio/best`` (``formats.audio.primary`` in clients.yaml). ``formats`` is in yt-dlp's
    sort order (worst -> best), so that is the last audio-only stream."""
    audio_only = [f for f in formats if f.get("vcodec") == "none" and _has(f, "acodec")]
    pool = audio_only or [f for f in formats if _has(f, "acodec")]
    return pool[-1] if pool else None
```

**For R1-alt:** keep today's code, but change the m4a pool to
`[f for f in audio_only if f.get("ext") == "m4a" and f.get("acodec") == "mp4a.40.2"]`.

One edge case, already present today and not worth fixing: if the *only* audio-only streams are HLS
233/234 (codec not reported), yt-dlp picks 234 while the label falls back to the combined stream.

**Drift guard (recommended).** Add a unit test that runs **yt-dlp's real selector engine** with the
*packaged* `clients.yaml` primary selector over the test fixture, and asserts that the stream it picks
is the one `_source_audio` describes. A future YAML edit then can't silently break the label.
`core/quality.py` stays pure; only the test imports `yt_dlp`, which is already installed for tests. A
sketch:

```python
import yt_dlp
from ytmd.resilience.config import load_config

def _pick(selector, formats):
    sel = yt_dlp.YoutubeDL({"quiet": True}).build_format_selector(selector)
    return next(sel({"formats": formats, "has_merged_format": True, "incomplete_formats": False}))

def test_source_label_describes_the_stream_the_download_selects():
    picked = _pick(load_config().audio_primary, FORMATS)
    assert build_quality_options(_info(FORMATS)).source_audio == _describe_audio(picked)
```

**Regression test for I1** (it fails today and passes after R1 or R1-alt):

```python
def test_source_audio_skips_he_aac_when_140_is_missing():
    formats = [
        _audio("139", "m4a", 48.8, asr=22050, acodec="mp4a.40.5"),   # sorted worst -> best
        _audio("251", "webm", 130.5, asr=48000, acodec="opus"),
    ]
    assert build_quality_options(_info(formats)).source_audio.startswith("Opus")
    assert _pick(load_config().audio_primary, formats)["format_id"] == "251"
```

## 5. R3 — files to touch

| File | Change |
|---|---|
| `src/ytmd/resilience/clients.yaml:21-25` | R1 (or R1-alt) and the new comment above. Fallbacks stay as they are. |
| `src/ytmd/resilience/config.py:62` | Change the parse default `audio.get("primary", …)` to the new selector. |
| `src/ytmd/core/formats.py:7-15, 43, 57` | Replace `AUDIO_FORMAT_PREFER_M4A` with e.g. `AUDIO_FORMAT_DEFAULT = "bestaudio/best"` and rewrite the comment. These are profile defaults only (`FormatProfile.selector` is never read), but keep them consistent. `AUDIO_FORMAT_M4A_ONLY` stays as the fallback constant. |
| `src/ytmd/core/quality.py:204-210` | R2. |
| `tests/unit/test_config.py:8` | Expect the new primary selector; also assert `"bestaudio[ext=m4a]" in c.audio_fallbacks`. |
| `tests/unit/test_quality.py:105-113` | R1: rename `test_source_audio_mirrors_the_m4a_preference` and expect `"Opus, 129 kbps, 48 kHz"`. The WAV size test expects `48000`. Add the I1 regression test and the drift guard. (R1-alt: the label and WAV expectations stay as they are.) |
| `tests/unit/test_cli.py:117` | Unaffected: its fixture has a single m4a stream. Re-run to confirm. |
| `docs/usage.md:54, 157, 171` | Update the example label, the CLI sample output, and the MP3 row of "Output formats" (e.g. "uses the best-ranked audio-only stream — Opus 251 today, AAC 140 as the 403 fallback"). |
| `docs/configuration.md:31-33, 86` | Update the YAML snippet, and replace the "251 tends to 403" reason with the new one. |
| `docs/library.md:119` | Update the example output comment. |
| `CHANGELOG.md` `[Unreleased]` | See below. |

*As implemented:* the drift guard and the yt-dlp-driven scenario tests went into a new
`tests/unit/test_audio_selection.py`, which keeps `test_quality.py` free of `yt_dlp`.
`docs/troubleshooting.md` (the audio fallbacks) and `docs/architecture.md` (one sentence on the guard)
were updated too. See `07 §1`.

**CHANGELOG draft (R1):**

```markdown
### Changed
- **MP3/WAV are made from the best-ranked audio stream**, not always the `m4a` one. yt-dlp's own
  ranking (YouTube's quality tier, then codec) now picks Opus 251 (~130 kbps, full 20 kHz band) over
  AAC 140 (~130 kbps, cut at 16 kHz); `m4a` stays the first format fallback on a 403. MP3s made from
  an Opus source are 48 kHz (no resampling). `clients.yaml` `formats.audio.primary` is now
  `bestaudio/best`; the GUI/CLI "source audio" line follows it.

### Fixed
- **Audio no longer silently drops to the ~49 kbps HE-AAC stream (139)** when the ~130 kbps AAC
  stream (140) is missing from a session while a ~130 kbps Opus stream is available.
```

With R1-alt, keep only the `Fixed` entry and add "AAC 140 stays the preferred source".

## 6. Implementation order

1. Create the branch `fix/audio-source-selection` from `main`. *(As done: the analysis branch was renamed
   to this, so it carries the analysis commit and the fix.)*
2. Write the tests first: the I1 regression test (fails today) and the drift guard (passes today).
3. Apply R1 (or R1-alt): the YAML, the `config.py` default, and the `core/formats.py` constants.
4. Apply R2 (`_source_audio`).
5. Update the existing tests (`test_config`, `test_quality`).
6. Update the docs and `CHANGELOG.md`.
7. Run `pytest`, `ruff check .` and `mypy src` (with the venv interpreter).

## 7. Verification

**Automated:** the new and updated unit tests, plus the full suite, ruff, and mypy.

**Manual (R1):**

1. `ytmd <url>` (extract only) should show `Audio quality (MP3 …), from Opus, 131 kbps, 48 kHz`.
2. `ytmd <url> --mp3 -o <tmp>`. The log should show:
   - `Downloading 1 format(s): 251`,
   - **no** `[FixupM4a]` line,
   - `[ExtractAudio] Destination: ….mp3`.

   Then `ffmpeg -i <file>.mp3` should report `48000 Hz, stereo, … 192 kb/s`.
3. GUI: the "Source audio" line and the MP3/WAV size estimates match the run.
4. **Soak test:** use the app normally for about 20 downloads. Compare the number of
   `403 recovery: trying ladder step` lines with earlier sessions (your 2026-11-11 log had 1 in 15 audio
   downloads).

**Rollback:** revert the one YAML line, or switch to R1-alt. No code path depends on which codec is
chosen.

## 8. Explicitly *not* recommended

| Idea | Why not |
|---|---|
| Raise to 256/320, or lower to 128 | 320 adds 67% storage with no difference you can hear (your ABX). 128 risks audible transcode artifacts. |
| Switch CBR → VBR (`-V2`) | A few percent smaller at best, and it makes the GUI's exact size estimates approximate. |
| Resample Opus sources to 44.1 kHz | Adds a processing step to fix nothing. |
| Loudness normalization or headroom (gain reduction) | Alters the master. The overs are inaudible and aren't clipped in the MP3. |
| Disable FixupM4a (`fixup: never`) | Saves about 0.1 s, and leaves an odd DASH file behind if post-processing fails. It's moot under R1. |
| Change the MP3+WAV rule | A documented trade-off, outside this brief. |

## 9. Optional, only if wanted later (features, not fixes)

- **O1 — keep-original audio output.** `preferredcodec: "m4a"` stream-copies an AAC source. It is about
  ⅓ smaller than MP3 192 with one lossy generation fewer, but compatibility depends on your players.
  It pairs best with R1-alt.
- **O2 — tags.** Strip the meaningless container tags (`-map_metadata -1`), and/or add yt-dlp's
  `FFmpegMetadata` (+ `EmbedThumbnail`) for title, artist, and cover art in a music library.
- **O3 — drop `preferredquality` from WAV_PROFILE.** This removes the no-op `-b:a` for PCM. Cosmetic.

## 10. Decision

**R1** (best-ranked stream) **or R1-alt** (AAC first, HE-AAC excluded); the R2 and R3 work follows
either way. **The user chose R1 on 2026-11-14.**
