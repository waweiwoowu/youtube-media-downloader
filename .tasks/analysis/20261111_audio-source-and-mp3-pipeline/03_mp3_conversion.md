# C. Conversion Analysis

> **Snapshot from 2026-11-11, before the fix.** This file describes the code as analyzed then (source
> itag 140 / AAC / 44.1 kHz). Since R1 (2026-11-14) the default source is 251 (WebM/Opus, 48 kHz),
> FixupM4a no longer runs, and MP3s are 48 kHz. See `07_implementation.md`.

## 1. The exact encode **[run]**

Captured from yt-dlp's verbose output while running the app's own `download_audio_mp3` path:

```
ffmpeg -y -loglevel repeat+info -i file:<name>.m4a -vn -acodec libmp3lame -b:a 192.0k -movflags +faststart file:<name>.mp3
```

| Argument | Comes from | Effect |
|---|---|---|
| `-vn` | yt-dlp `FFmpegExtractAudioPP.run_ffmpeg` | Drops any video (there is none) |
| `-acodec libmp3lame` | yt-dlp `ACODECS['mp3']` | Uses the LAME MP3 encoder |
| `-b:a 192.0k` | yt-dlp `_quality_args`: `preferredquality` 192 > 10, so it is treated as a bitrate | CBR 192 kbps |
| `-movflags +faststart` | yt-dlp adds it to *every* ffmpeg output | An MP4-muxer flag the MP3 muxer ignores. Harmless |

**Not present:** `-ar` (sample rate), `-ac` (channels), `-af` (filters), `-q:a` / `-abr` (VBR or ABR),
`-compression_level`, and any loudness or volume option.

## 2. CBR or VBR? → **CBR**

- **[code]** libmp3lame given `-b:a`, without `-q:a` or `-abr 1`, encodes at a constant bitrate.
- **[docs]** The FFmpeg codec docs say libmp3lame's `b` sets the "bitrate … for CBR or ABR". ABR needs
  `abr=1`, and VBR is selected with `q`.
- **[measured]** The MP3's Xing-family header is **`Info`**. LAME writes `Info` for CBR and `Xing` for
  VBR. ffmpeg reports 192 kb/s, and the file is 3,747,356 B / 156.06 s = 192.1 kbps including tags.
- **Is the requested bitrate applied correctly?** Yes. The GUI/CLI choice reaches the encoder through
  `quality_overlay`, and holds across every 403 ladder attempt. Caveat: yt-dlp treats a
  `preferredquality` of **≤ 10** as a VBR quality level (`-q:a`). The GUI and CLI can't produce that,
  since their lowest choice is 96.

## 3. Sample rate, channels, sample format **[run]**

Running the same encode with `-loglevel verbose` shows:

| Source | Decoder output | Encoder input | Inserted conversions |
|---|---|---|---|
| AAC 140 | `fltp`, 44100 Hz, stereo | `fltp`, 44100 Hz, stereo | **none** |
| Opus 251 | `fltp`, 48000 Hz, stereo | `fltp`, 48000 Hz, stereo | **none** |

- **There is no resampling.** The sample rate and stereo layout are kept. Samples stay 32-bit float all
  the way into LAME, with no 16-bit truncation step before the encode.
- ffmpeg leaves several LAME settings at their defaults:
  - joint stereo on (per-frame choice of L/R or mid/side, which is right for music),
  - bit reservoir on **[docs: `ffmpeg -h encoder=libmp3lame`]**,
  - LAME's default algorithm quality (`-q 3` per LAME's help text) **[assumption]**. ffmpeg doesn't set
    it, and it can't be read back from the file.
- LAME applies its own bitrate-dependent low-pass filter inside the encoder. At 192 kbps its roll-off
  starts at about 18 kHz (§5, Opus source). For the AAC source that doesn't matter, because the AAC is
  already cut at 16 kHz.

## 4. Normalization, filters, intermediate files

- **No filters, no loudnorm, no ReplayGain, no volume change.**
- **Intermediate files:**
  1. The downloaded source. This is needed.
  2. FixupM4a's `<name>.temp.m4a`, a lossless remux renamed over the source. It is redundant when the
     next step transcodes anyway, but harmless: about 0.1 s and 2.4 MB of disk writes.
  - There is **no** PCM or WAV intermediate. Decoding and encoding stream inside a single ffmpeg process.
- **Gapless playback** **[measured]**:
  - LAME's `Info` tag records the encoder delay (1105 samples) and padding, and ffmpeg trims both on
    decode.
  - The decoded MP3 has exactly the source's sample count, and it lines up at offset 0.
  - So no silence is added at the start of a track.
- **Metadata** **[run]**:
  - ffmpeg copies the M4A container's global tags into the MP3 as ID3 frames (`major_brand`,
    `minor_version`, `compatible_brands`, `encoder`). They are meaningless but harmless.
  - No title or artist tag is written. This is cosmetic only (see `05` O2).

## 5. How much the AAC/Opus → MP3 step degrades the audio **[measured]**

Converting from one lossy codec to another always adds a second layer of quantization noise. Measured
on Track A (156 s):

| Output | From | Waveform SNR vs its own decoded source | File size |
|---|---|---|---|
| MP3 128 CBR | AAC 140 | 20.1 dB | 2.38 MiB |
| **MP3 192 CBR (app default)** | AAC 140 | **25.9 dB** | **3.57 MiB** |
| MP3 320 CBR | AAC 140 | 37.9 dB | 5.96 MiB |
| MP3 192 CBR | Opus 251 | 25.3 dB | 3.57 MiB |
| *(source, for reference)* | AAC 140 / Opus 251 | — | 2.41 / 2.43 MiB |

**How to read the SNR column.** This is a *waveform* measure, not a perceptual one. Perceptual codecs
deliberately put their noise where the music masks it, so around 25 dB is normal for an MP3 that sounds
transparent, and a higher number does not mean "audibly better". What the numbers do show:

- The transcode adds real noise, though masked.
- Each step up in bitrate reduces that noise.
- At 192 kbps, MP3s made from AAC and from Opus end up equally close to their sources.

**Bandwidth:**

- The MP3 made from AAC keeps the AAC's bandwidth exactly. At 192 kbps no further treble is lost (the
  320 kbps encode matches to within 0.4 dB in every band).
- The MP3 made from Opus keeps most of Opus's extra treble up to about 18 kHz, with LAME's low-pass
  above that.

| Band (RMS dBFS) | Opus 251 | MP3 192 from 251 | MP3 192 from 140 (today) |
|---|---|---|---|
| > 16 kHz | −58.4 | −60.3 | −65.7 |
| > 17 kHz | −62.8 | −66.4 | −76.3 |
| > 18 kHz | −67.3 | −73.6 | −90.5 |
| > 19 kHz | −73.0 | −82.9 | −109.2 |

**Peaks.** The decoded sources already go above full scale: AAC peaks at +1.33 dBFS and Opus at
+1.83 dBFS, with 0.07–0.11% of samples over. That is normal for loud modern masters after lossy
encoding. The MP3 stores these overs, since the whole path is float, so **the app adds no clipping**.
Whether a player clips them on playback is up to the player.

**Is the encoding configuration right for music listening?** Yes: CBR 192 kbps, joint stereo, the
native sample rate, a float path, and no processing.

## 6. Is 192 kbps a sensible default? → **Yes, keep CBR 192**

- **Headroom over the source.** The source is about 130 kbps AAC or Opus. MP3 is the least efficient of
  the three codecs, and about 1.5× the source bitrate lets it re-encode without obvious second-generation
  artifacts **[assumption — common practice]**.
- **128 kbps is the risky step down.** It is where transcode artifacts (pre-echo on transients, "swirly"
  cymbals and hi-hats, which dense, bright K-pop productions expose) become likely. Its measured residual
  is 5.8 dB worse than at 192.
- **256 / 320 cost +33% / +67% storage.** They are measurably closer in waveform. But your own test is
  the deciding evidence: 192 vs 320 vs WAV, and an ABX at 48%, which is chance level.
- **CBR vs VBR.** LAME `-V2` (`-q:a 2`, averaging about 190 kbps) is the classic "transparent for most
  listeners" setting, and often a few percent smaller at equal quality. **Not recommended here:**
  - the GUI's exact size estimates and its bitrate picker assume CBR,
  - the saving is small,
  - the current result satisfies you.

  If it's ever wanted, it's a config-level switch: yt-dlp maps `preferredquality: "2"` to `-q:a 2.0`.

## 7. Would keeping the original stream help?

| | Keep the source (AAC 140 as .m4a) | MP3 192 (today) |
|---|---|---|
| Lossy generations | 1 | 2 |
| Size (Track A) | **2.41 MiB** | 3.57 MiB (+48%) |
| Information content | as served by YouTube | ≤ source (cannot exceed it) |
| Compatibility | Broad (phones, iTunes/Apple Music, most players); weaker on some car stereos and old hardware | Universal |

- yt-dlp can produce this without re-encoding: `preferredcodec: "m4a"` stream-copies an AAC source
  (`yt_dlp/postprocessor/ffmpeg.py:490`) **[code]**.
- **For you: no audible gain, but a real storage gain** of about a third, if every player you use
  handles M4A.
- This is a **new output option, not a fix**. It is listed as optional O1 in `05`.
- **It interacts with R1.** With the source switched to Opus, "keep original" would produce `.opus`
  files, which are less widely supported. If you'd want this option one day, AAC-first (R1-alt) suits it
  better.

## 8. The WAV paths

- **WAV alone.** The command is `ffmpeg -i <src> -vn -b:a 192.0k <name>.wav`, which gives `pcm_s16le`
  at the source rate (44.1 kHz from 140).
  - The `-b:a` comes from WAV_PROFILE's `preferredquality: "192"`. It does nothing for PCM. It also
    replaces yt-dlp's own `-f wav`, which doesn't matter because the `.wav` extension picks the muxer.
  - Overs above full scale are hard-clipped by the 16-bit conversion: **9,078 samples (0.066%)** on
    Track A, exactly the decoded AAC's overs. They are isolated and under 1.5 dB, so not audible in
    practice; any 16-bit playback of the same source does the same. Informational only.
- **MP3 + WAV.** The WAV is a lossless decode of the MP3, as documented. It is about 7× the MP3's size
  (26.25 MiB) with only the MP3's content. Correct as documented.
