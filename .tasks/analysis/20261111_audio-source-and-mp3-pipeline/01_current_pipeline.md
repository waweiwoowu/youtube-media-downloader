# A. Current Pipeline (traced)

> **Snapshot from 2026-11-11, before the fix.** This file describes the code as analyzed then (source
> itag 140 / AAC / 44.1 kHz). Since R1 (2026-11-14) the default source is 251 (WebM/Opus, 48 kHz),
> FixupM4a no longer runs, and MP3s are 48 kHz. See `07_implementation.md`.

## 1. Flow: an MP3 download, end to end

```
GUI: MP3 ticked, 192 kbps (default)                 CLI: ytmd <url> --mp3 [--audio-quality N]
  gui/app.py:53  _audio_kbps = MP3_DEFAULT_KBPS       cli.py:140  QualitySelection(audio_kbps=None|N)
        └───────────────────────────┬──────────────────────────────┘
                                    ▼
controller.DownloadController.run_downloads()                       controller.py:56
  MP3 only → downloader.download_audio_mp3(out, name, bitrate=…)   (MP3+WAV → see §4)
                                    ▼
YouTubeMediaDownloader._download_format(MP3_PROFILE, …)             downloader.py:321
  format available? · ffmpeg found? · 30 s rate limit · output dir writable
  run_with_resilience(base, ladder, attempt)          → 403s walk the clients.yaml ladder
                                    ▼
YouTubeMediaDownloader._download(profile, …, params, quality)       downloader.py:283
  format          = clients.yaml formats.audio.primary  = "bestaudio[ext=m4a]/bestaudio/best"
  postprocessors  = [{key: FFmpegExtractAudio, preferredcodec: mp3, preferredquality: "192"}]
                    (quality_overlay, core/quality.py:114, swaps in the user's bitrate)
  ffmpeg_location = repo ffmpeg.exe / PATH / PyInstaller bundle  (postprocess/ffmpeg.py)
                                    ▼
yt_dlp.YoutubeDL(opts).download([url])     ← ONE call from the app; yt-dlp then runs these in order:
  1. extract_info: a second extraction (the probe already did one); formats sorted worst → best
  2. format selection → itag 140  (AAC-LC 129.5 kbps, 44.1 kHz, audio-only DASH)
  3. HTTP download of the raw stream → "<name>.m4a"      (bytes as served; no ffmpeg)
  4. FixupM4a (yt-dlp auto-fixup: container == m4a_dash)
       ffmpeg -y -loglevel repeat+info -i <name>.m4a -map 0 -dn -ignore_unknown -c copy -f mp4
              -movflags +faststart <name>.temp.m4a       → lossless remux, renamed over <name>.m4a
  5. FFmpegExtractAudio
       ffmpeg -i <name>.m4a                               → codec probe (works without ffprobe)
       ffmpeg -y -loglevel repeat+info -i <name>.m4a -vn -acodec libmp3lame -b:a 192.0k
              -movflags +faststart <name>.mp3            → THE ONLY LOSSY STEP: AAC → MP3
  6. delete <name>.m4a     ("Deleting original file … (pass -k to keep)")
                                    ▼
returns "<out>/<name>.mp3"
```

The command lines above are copied from yt-dlp's `--verbose` output while running the app's own
`download_audio_mp3` path **[run]**, and they match the supplied console log **[log]**.

## 2. Download then convert, or one operation?

**Both, depending on how you look at it.**

- From the app's side it is **one operation**: a single `ydl.download([url])` call, with the
  conversion set up as a yt-dlp postprocessor (`downloader.py:310-312`).
- Inside yt-dlp it is **download first, then convert**:
  1. The real audio-only stream is saved to disk byte for byte, as YouTube served it.
  2. Two separate ffmpeg processes then run on that file: the remux, then the encode.

The app runs no ffmpeg of its own on the MP3 path. Its only direct ffmpeg call is
`postprocess/convert.py` (MP3 → WAV, used when both are ticked).

## 3. Components involved

| Concern | Where | Detail |
|---|---|---|
| Format list retrieval | `downloader.py:134` `_extract_info` → `YoutubeDL.extract_info(url, download=False)`; again inside `ydl.download()` | Two extractions per download, so "Extracting URL" appears twice per item **[log]** |
| Source selector (authoritative) | `resilience/clients.yaml:22` `formats.audio.primary`, read via `config.primary_selector("audio")` (`downloader.py:186`) | `bestaudio[ext=m4a]/bestaudio/best` |
| Selector constants | `core/formats.py:12-15` (`AUDIO_FORMAT_PREFER_M4A`, …) and `resilience/config.py:62` (parse default) | Defaults only. `FormatProfile.selector` is **never read** at runtime **[code]** |
| 403 format fallbacks | `clients.yaml:23-25` | `bestaudio[ext=m4a]`, then `best[height<=720]/best`. Used only by the final `format_fallback` ladder step; earlier steps re-run the primary selector on another client |
| Bitrate | `core/formats.py:41-53` MP3_PROFILE `preferredquality: "192"`; `core/quality.py:114` `quality_overlay` | GUI default 192 (`gui/app.py:53`). The CLI `--audio-quality` allows only 320/256/192/128/96 (`cli.py:48`) |
| Encode arguments | yt-dlp `FFmpegExtractAudioPP` (`yt_dlp/postprocessor/ffmpeg.py:432-535`) | `preferredquality > 10` → `-b:a {q}k`; `mp3` → `libmp3lame` (`ACODECS`, `ffmpeg.py:50`) |
| Container fixup | yt-dlp `FFmpegFixupM4aPP` (`ffmpeg.py:870`), triggered by `YoutubeDL` fixup (default `detect_or_warn`) | Stream copy only |
| Source label (GUI/CLI) and WAV size estimate | `core/quality.py:204` `_source_audio` + `:222` `_describe_audio` | **Copies the selector by hand.** Today it says "AAC, 130 kbps, 44.1 kHz", which matches the stream actually downloaded **[run]** |
| Retention | yt-dlp `keepvideo` (default False; the app never sets it) | Source deleted after conversion **[log][run]** |

## 4. The WAV paths

- **WAV only** uses the same `_download` with WAV_PROFILE (`core/formats.py:55-62`), i.e.
  `FFmpegExtractAudio(preferredcodec="wav", preferredquality="192")`. **[run]** The resulting command
  is:

  ```
  ffmpeg -y -loglevel repeat+info -i <name>.m4a -vn -b:a 192.0k -movflags +faststart <name>.wav
  ```

  - There is no `-acodec`, because yt-dlp's `wav` entry has no encoder. The `.wav` muxer's default,
    `pcm_s16le`, is used.
  - The `-b:a` has no effect on PCM.
  - Output **[measured]**: 16-bit, 44.1 kHz, stereo, 1411 kb/s.
- **MP3 + WAV** (`controller.py:73-79`): the MP3 is downloaded once. Then `postprocess/convert.py:24-27`
  runs:

  ```
  ffmpeg -y -hide_banner -loglevel error -i <name>.mp3 -acodec pcm_s16le <name>.wav
  ```

  The WAV is therefore a PCM copy of the MP3, as documented.

## 5. Documentation vs implementation

| Documented behavior (`docs/usage.md` unless noted) | Verdict | Evidence |
|---|---|---|
| Uses yt-dlp to retrieve the available formats | ✓ | `_extract_info` **[code]** |
| The GUI shows source codec, bitrate, and sample rate | ✓ | Label "AAC, 130 kbps, 44.1 kHz" = itag 140, the stream actually downloaded **[run]** |
| MP3 conversion prefers the `m4a` source stream | ✓ | itag 140 in every download in the log, and in the run **[log][run]** |
| FFmpeg re-encodes to MP3 at the selected bitrate | ✓ | `-acodec libmp3lame -b:a 192.0k`; the file is 192 kb/s CBR **[run][measured]** |
| MP3 default bitrate is 192 kbps | ✓ | `MP3_DEFAULT_KBPS`; GUI default; CLI `None` → profile 192 **[code]** |
| WAV alone: from the source, 16-bit PCM at the source sample rate | ✓ | pcm_s16le, 44100 Hz **[measured]** |
| MP3 + WAV: WAV converted from the MP3, not downloaded twice | ✓ | `controller.py:73` + `convert.py` **[code]**; the log's ELEVEN WAV was a separate WAV-only run |
| `docs/configuration.md:86`: "251 tends to 403 on the media request" | **Not supported by current evidence** | See `02 §6` |
