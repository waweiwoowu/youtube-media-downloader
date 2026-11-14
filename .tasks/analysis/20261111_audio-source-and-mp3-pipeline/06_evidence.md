# Evidence & Method

> This covers the 2026-11-11 analysis. The evidence for the R1 implementation (tests before and after,
> and the live run on 2026-11-14) is in `07_implementation.md` §2–§3.

## 1. Environment and side effects

| Item | Value |
|---|---|
| yt-dlp | 2026.10.26 (`.venv`), the same version as the supplied GUI log |
| ffmpeg | 8.1.1-essentials_build (gyan.dev), the repo-root `ffmpeg.exe`. No ffprobe present. |
| JS runtime | Node (`C:/Program Files/nodejs/node.EXE`), found by `_get_js_runtimes` |
| Repo | `main` at `44de12a`, clean |
| Network | 2 metadata probes (Tracks A and B), 1 app-path MP3 download plus 1 raw itag-251 download (Track A) |
| Writes | Only to the session scratch folder. **No file in the repo was modified**, apart from adding this analysis folder. |

- **Track A**: `HvbggieqqUk`, NMIXX "Superior" (Official Audio), 156.06 s.
- **Track B**: `e91HyUPLaMM`, "ELEVEN" (art track), 178 s.

## 2. Code read **[code]**

**This repo:**

- `src/ytmd/downloader.py`: `probe` 89, `_extract_info` 134, `_primary_selector` 186, `_download` 283,
  `_download_format` 321, `download_audio_mp3` 359.
- `src/ytmd/core/formats.py`: selector constants 12-15, MP3/WAV/MP4 profiles 41-72.
- `src/ytmd/core/quality.py`: `quality_overlay` 114, `_source_audio` 204, `_wav_size` 213,
  `_describe_audio` 222.
- `src/ytmd/controller.py`: `run_downloads` 56 (the MP3+WAV rule at 73).
- `src/ytmd/postprocess/convert.py`: `mp3_to_wav` 13 (the ffmpeg command at 24-27).
- `src/ytmd/resilience/clients.yaml` 19-29; `config.py` 62; `strategies.py` `build_attempts`;
  `policy.py`.
- `src/ytmd/gui/app.py` 53; `src/ytmd/cli.py` 48, 140.
- History: commit `c9bbe6c` (2026-02-24, where the m4a preference was introduced);
  `.tasks/analysis/20260603_*` and `20260828_*`.

**Installed yt-dlp** (`.venv/Lib/site-packages/yt_dlp/`):

- `postprocessor/ffmpeg.py`:
  - `ACODECS` 50,
  - `stream_copy_opts` 213,
  - `get_audio_codec` 232 (the ffprobe → `ffmpeg -i` fallback),
  - `real_run_ffmpeg` 326 (adds `-movflags +faststart` to every output),
  - `FFmpegExtractAudioPP` 432-535 (`_quality_args`: > 10 means bitrate, ≤ 10 means VBR `-q:a`),
  - `FFmpegFixupM4aPP` 870.
- `YoutubeDL.py`:
  - the selector filters 2589-2606 (`ba` = `vcodec == 'none'`; `b` = both codecs present),
  - the fixup trigger 3606-3648.
- `utils/_utils.py`: the `FormatSorter` default order 5363, the `acodec` preference order 5376.

## 3. Format lists and selector evaluation **[run]**

`probe_formats.py` calls the app's own `YouTubeMediaDownloader(url).probe()` (default client set, the
same path as the GUI) and dumps `info["formats"]`. `eval_selectors.py` then runs yt-dlp's real selector
engine on the saved list, with no network:

```python
ydl = yt_dlp.YoutubeDL({"quiet": True})
sel = ydl.build_format_selector(spec)
picked = list(sel({"formats": fmts, "has_merged_format": True, "incomplete_formats": False}))
```

yt-dlp's debug output confirmed the order the list is sorted in:

```
[debug] Sort order given by extractor: quality, res, fps, hdr:12, source, vcodec, channels, acodec, lang, proto
[debug] Formats sorted by: hasvid, ie_pref, quality, res, fps, hdr:12(7), source, vcodec, channels, acodec, lang, proto, size, br, asr, vext, aext, hasaud, id
```

The audio-only formats for Track A, in sorted order (worst → best), excerpted:

```
233  mp4  acodec=None       quality=-1  m3u8_native
234  mp4  acodec=None       quality=-1  m3u8_native
139  m4a  mp4a.40.5  48.823 kbps  asr 22050  quality 2.0  filesize   952,853
249  webm opus       50.359 kbps  asr 48000  quality 2.0
250  webm opus       66.292 kbps  asr 48000  quality 2.0
140  m4a  mp4a.40.2 129.512 kbps  asr 44100  quality 3.0  filesize 2,526,476
251  webm opus      130.546 kbps  asr 48000  quality 3.0  filesize 2,546,007
```

Track B: 140 at 129.506 kbps, 251 at 132.573 kbps, and the same itag set. The selector results for both
tracks are in `02 §3`, and they were identical.

## 4. The app's own MP3 path, run verbosely **[run]**

`run_pipeline.py` wraps the downloader's `_create_ydl` test seam to add `verbose: True` (which prints
the ffmpeg command lines) and `keepvideo: True` (which keeps the source for analysis). **Neither option
changes the format choice or the encode arguments.** The options the app built, printed before the
wrapping:

```
format= bestaudio[ext=m4a]/bestaudio/best
postprocessors= [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]
postprocessor_args= None
```

Key output lines (paths shortened):

```
[info] HvbggieqqUk: Downloading 1 format(s): 140
[FixupM4a] Correcting container of "…\app.m4a"
[debug] ffmpeg command line: ffmpeg.exe -y -loglevel repeat+info -i file:…\app.m4a -map 0 -dn -ignore_unknown -c copy -f mp4 -movflags +faststart file:…\app.temp.m4a
[debug] ffmpeg command line: ffmpeg.exe -i file:…\app.m4a
[ExtractAudio] Destination: …\app.mp3
[debug] ffmpeg command line: ffmpeg.exe -y -loglevel repeat+info -i file:…\app.m4a -vn -acodec libmp3lame -b:a 192.0k -movflags +faststart file:…\app.mp3
```

**Offline postprocessor runs.** These used yt-dlp's real `FFmpegExtractAudioPP(ydl,
preferredcodec=…, preferredquality=…).run({"filepath": copy, "ext": …})` on *copies* of the downloaded
sources:

```
wav  from 140 : ffmpeg -y -loglevel repeat+info -i in.m4a  -vn -b:a 192.0k -movflags +faststart in.wav
mp3  from 251 : ffmpeg -y -loglevel repeat+info -i in.webm -vn -acodec libmp3lame -b:a 192.0k -movflags +faststart in.mp3
mp3 320 / 128 : … -acodec libmp3lame -b:a 320.0k / 128.0k …
```

Resulting streams (`ffmpeg -i`):

```
app.m4a (source)   aac (LC), 44100 Hz, stereo, fltp, 127 kb/s
src251.webm        opus,     48000 Hz, stereo, fltp
app.mp3 (app)      mp3,      44100 Hz, stereo, fltp, 192 kb/s, start 0.025057
mp3 from 251       mp3,      48000 Hz, stereo, fltp, 192 kb/s
wav from 140       pcm_s16le, 44100 Hz, stereo, s16, 1411 kb/s
```

## 5. Measurements **[measured]**

**CBR header.** In the app's MP3, `Info` appears at byte offset about 180. LAME writes `Info` for CBR
and `Xing` for VBR.

**Format negotiation** (`ffmpeg -loglevel verbose`, same arguments): the filter graph input is
`samplefmt:fltp samplerate:44100 chlayout:stereo` and the output stream is `mp3, 44100 Hz, stereo,
fltp, delay 1105, 192 kb/s`. There is no `aresample`/`aformat` conversion. For Opus it is 48000 → 48000.

**Band energy** (the RMS level above each cutoff):

```bash
rms() { ffmpeg -nostats -i "$1" -af "${2}astats=measure_perchannel=none:measure_overall=RMS_level" -f null - 2>&1 | grep -m1 "RMS level dB"; }
hp()  { echo "highpass=f=$1:poles=2,highpass=f=$1:poles=2,highpass=f=$1:poles=2,highpass=f=$1:poles=2,"; }   # 8th order
```

| RMS dBFS | full | >15k | >16k | >17k | >18k | >19k | >20k |
|---|---|---|---|---|---|---|---|
| AAC 140 (source) | −9.06 | −57.8 | −65.7 | −76.2 | −90.5 | −109.6 | −123.4 |
| Opus 251 (source) | −9.05 | −54.2 | −58.4 | −62.8 | −67.3 | −73.0 | −81.6 |
| MP3 192 from 140 (app output) | −9.33 | −57.9 | −65.7 | −76.3 | −90.5 | −109.2 | −118.3 |
| MP3 192 from 251 | −9.3 | — | −60.3 | −66.4 | −73.6 | −82.9 | −95.8 |
| MP3 320 from 140 | −9.1 | — | −65.6 | −76.2 | −90.5 | −109.1 | −118.1 |

**Spectrograms.** `showspectrumpic` (s=900x380, log colour scale, 0–24 kHz, a 60 s excerpt). The AAC
image shows a clear edge at about 16 kHz, while Opus shows content up to about 20 kHz. Each MP3 keeps
its source's shape. To regenerate one:

```bash
ffmpeg -ss 40 -t 60 -i <file> -lavfi "aformat=channel_layouts=mono,showspectrumpic=s=900x380:legend=1:scale=log:fscale=lin:stop=24000:drange=110" out.png
```

**Peaks and overs.** These were measured with `astats` and by counting samples beyond ±1.0 in the raw
float32 decode:

| Decoded file | Peak | Samples beyond ±1.0 |
|---|---|---|
| AAC 140 | +1.33 dBFS | 9,067 / 13,764,608 (0.066%) |
| Opus 251 | +1.83 dBFS | 16,746 / 14,976,314 (0.112%) |
| MP3 128 from 140 | — | 0.020% |
| MP3 192 from 140 | +1.19 dBFS | 0.022% |
| MP3 320 from 140 | — | 0.067% |
| MP3 192 from 251 | — | 0.052% |
| WAV (s16) from 140 | pinned at full scale | 9,078 (0.066%) |

**Residual SNR.** This is `10·log10(Σref² / Σ(test−ref)²)` on the float32 decodes. A ±3-sample offset
search was run on a 20 s window, and the best offset was 0 in every case. The decoded lengths were
identical, which confirms gapless trimming.

| Test vs reference | SNR |
|---|---|
| MP3 128 vs AAC 140 | 20.10 dB |
| MP3 192 vs AAC 140 | 25.92 dB |
| MP3 320 vs AAC 140 | 37.93 dB |
| MP3 192 vs Opus 251 | 25.30 dB |

**File sizes (Track A):**

| File | Bytes | MiB |
|---|---|---|
| source AAC 140 (after FixupM4a) | 2,524,741 | 2.41 |
| source Opus 251 | 2,546,007 | 2.43 |
| MP3 128 | 2,498,285 | 2.38 |
| MP3 192 (app) | 3,747,356 | 3.57 |
| MP3 192 from 251 | 3,745,773 | 3.57 |
| MP3 320 | 6,245,498 | 5.96 |
| WAV (from source) | 27,529,294 | 26.25 |

## 6. Documentation consulted **[docs]**

- **yt-dlp README** (`master`):
  - `b`/`best` = "best quality format that contains both video and audio";
  - `ba`/`bestaudio` = "best quality audio-only format. Equivalent to `best*[vcodec=none]`";
  - the `acodec` sort preference `flac/alac > wav/aiff > opus > vorbis > aac > mp4a > mp3 > …`;
  - "extractors may override this default order";
  - `--audio-quality`: 0–10 is VBR, or a specific bitrate.
- **FFmpeg codecs documentation, libmp3lame:**
  - `b` sets the "bitrate … for CBR or ABR",
  - `abr` enables ABR,
  - `q` sets VBR quality,
  - `joint_stereo` and `reservoir` default to 1.
- **`ffmpeg -h encoder=libmp3lame`** (local): supported sample rates include 44100 and 48000; sample
  formats are s32p, fltp, s16p.

## 7. What remains an assumption

1. **How often itag 140 alone is missing** in a real session. The trap is verified; how often it fires
   is not.
2. **Whether 251 currently 403s more than 140.** There's no evidence that it does (`02 §6`); the soak
   test in `05 §7` settles it.
3. **Opus's perceptual efficiency advantage over AAC at about 128 kbps.** This rests on public listening
   tests; it was not tested here.
4. **LAME's default algorithm quality (`-q 3`)** under ffmpeg. ffmpeg doesn't set it, and it can't be
   read from the file.
5. **Audibility of any difference measured here.** Waveform SNR and band energy are not perceptual
   measures. Your ABX result is the only evidence about audibility, and it says lossy-vs-lossless
   differences are not distinguishable for you.
6. **Band-energy figures** come from cascaded IIR high-pass filters. They are approximations, valid for
   comparing these files with each other, not as absolute cutoffs.
