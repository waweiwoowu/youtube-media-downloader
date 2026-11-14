# B. Source Selection Analysis

> **Snapshot from 2026-11-11, before the fix.** This file describes the code as analyzed then (source
> itag 140 / AAC / 44.1 kHz). Since R1 (2026-11-14) the default source is 251 (WebM/Opus, 48 kHz),
> FixupM4a no longer runs, and MP3s are 48 kHz. See `07_implementation.md`.

## 1. What the selector actually means

`bestaudio[ext=m4a]/bestaudio/best` is tried left to right:

1. `bestaudio[ext=m4a]`: the best-ranked format that is **audio-only** (`vcodec == none`) **and** has
   `ext == m4a`.
2. `bestaudio`: the best-ranked audio-only format in any container.
3. `best`: the best format holding **both** video and audio (progressive, e.g. itag 18 at 360p).

The yt-dlp README **[docs]** defines `ba`/`bestaudio` as "the best quality **audio-only** format.
Equivalent to `best*[vcodec=none]`", and `b`/`best` as "the best quality format that **contains both**
video and audio". The installed source agrees (`YoutubeDL.py:2599-2606`) **[code]**. So the app
**does** tell audio-only streams from combined ones: a combined stream is only the last resort.

**"Best-ranked" means last in yt-dlp's sorted format list.** For YouTube the extractor sets the sort
order to `quality, res, fps, hdr:12, source, vcodec, channels, acodec, lang, proto`. This comes from
yt-dlp's debug line "Sort order given by extractor" **[run]**.

So YouTube's own quality tier (`quality`) counts first, then codec preference. The `acodec` order is
`flac/alac > wav/aiff > opus > vorbis > aac > mp4a > mp3 > …` **[docs][code `utils/_utils.py:5376`]**.
Bitrate (`br`) only counts after those.

## 2. What YouTube offers: two of your tracks **[run]**

- **Track A**: `HvbggieqqUk`, NMIXX "Superior" (Official Audio), 156 s.
- **Track B**: `e91HyUPLaMM`, "ELEVEN" (auto-generated art track), 178 s.

Both show the same itag set as every track in the supplied log.

| itag | Container | Codec | kbps (A / B) | Sample rate | YouTube tier (`quality`) | Picked by |
|---|---|---|---|---|---|---|
| 233, 234 | mp4 (HLS) | not reported | – | – | −1 (lowest) | — |
| 139 | m4a | **HE-AAC** (`mp4a.40.5`) | 48.8 / 48.8 | 22.05 kHz core (SBR → 44.1) | 2 (low) | app, **if 140 is missing** |
| 249 | webm | Opus | 50.4 / 51.7 | 48 kHz | 2 (low) | — |
| 250 | webm | Opus | 66.3 / 67.7 | 48 kHz | 2 (low) | — |
| **140** | m4a | **AAC-LC** (`mp4a.40.2`) | 129.5 / 129.5 | 44.1 kHz | **3 (medium)** | **app (today)** |
| **251** | webm | **Opus** | 130.5 / 132.6 | 48 kHz | **3 (medium)** | **yt-dlp `bestaudio`** |
| 18 | mp4 | AAC-LC + 360p video | (combined) | 44.1 kHz | – | last resort (`best`) |

**140 and 251 sit in the same tier at essentially the same bitrate.** Only the codec differs.

## 3. Selector outcomes, using yt-dlp's real selector on the real format lists **[run]**

Results were the same for both tracks (script in `06 §3`):

| Scenario | **current** `bestaudio[ext=m4a]/bestaudio/best` | **R1** `bestaudio/best` | **R1-alt** `bestaudio[ext=m4a][acodec=mp4a.40.2]/bestaudio/best` |
|---|---|---|---|
| All formats (today) | 140 | 251 | 140 |
| **140 missing** | **139 (≈49 kbps HE-AAC)** | 251 | 251 |
| 251 missing | 140 | 140 | 140 |
| No m4a at all | 251 | 251 | 251 |
| No Opus | 140 | 140 | 140 |
| No DASH audio (HLS 233/234 + 18 only) | 234 | 234 | 234 |

The brief's questions, answered:

- **Does it always prefer M4A?** Yes, whenever any audio-only m4a stream exists. That includes the
  49 kbps one.
- **If both AAC and Opus are available, which is picked?** AAC (140).
- **Is the pick necessarily the highest-quality stream?** No. See §4.
- **Could it accidentally pick a lower-quality source?** **Yes: the "140 missing" row.**
  - HE-AAC at about 49 kbps rebuilds the treble with SBR from a 22 kHz-rate core. For music that is a
    large, audible drop, and it happens while a 130 kbps stream sits unused.
  - It never happened in your log (140 was always present), but the trigger conditions are real. During
    the `client_tv` ladder step, your log shows yt-dlp warning *"Some tv client https formats have been
    skipped as they are missing a URL … SABR-only streaming experiment"*. That is exactly the situation
    in which individual itags drop out of a session.
  - How often 140 *alone* goes missing can't be measured here **[assumption]**.
  - The 192 kbps MP3 would then faithfully encode a 49 kbps source. Nothing warns. Only the GUI's
    "Source audio" line would show it, because `_source_audio` copies the same preference: it would
    read "AAC, 49 kbps, 22.05 kHz".
- **Does it fall back correctly when M4A isn't available?** Yes, to 251.
- **Does it distinguish audio-only from combined streams?** Yes: `bestaudio` means `vcodec == none`,
  and `best` (combined) is only the last resort.

## 4. Is 140 the highest-quality option? Measured: no **[measured]**

The measurement uses Track A. Each value is the RMS level (dBFS) of what is left above each cutoff,
after an 8th-order high-pass. The full-band level is −9.1 dBFS for both streams.

| Band | AAC 140 | Opus 251 | Opus has more by |
|---|---|---|---|
| > 15 kHz | −57.8 | −54.2 | 3.6 dB |
| > 16 kHz | −65.7 | −58.4 | 7.3 dB |
| > 17 kHz | −76.2 | −62.8 | 13.4 dB |
| > 18 kHz | −90.5 | −67.3 | 23.2 dB |
| > 19 kHz | −109.6 | −73.0 | 36.6 dB |
| > 20 kHz | −123.4 | −81.6 | 41.8 dB |

- **140 cuts off hard at about 16 kHz**: YouTube's AAC encoder applies a low-pass filter.
- **251 keeps content up to about 20 kHz.**
- A spectrogram of the two shows the same thing (`06 §5`).
- At the same bitrate tier, Opus is also generally the more efficient codec. That is well established
  in public listening tests but not tested here **[assumption]**.

**What this means for you.** The extra band is 16–20 kHz content about 50 dB below the music. Adult
hearing is weak there, and your ABX result (48% ≈ chance) says lossy-vs-lossless differences don't
register for you. **The better source is measurable, but you are unlikely to hear it.** The case for
switching rests on correctness and robustness, not on audibility.

## 5. Why M4A was preferred: advantages and disadvantages

**History.** Commit `c9bbe6c` (2026-02-24), *"fix: prefer m4a over opus for audio and add 403
diagnostics — Prefer bestaudio[ext=m4a]/bestaudio/best to avoid 403 on opus (251)"*. The reason was
carried into the comment at `clients.yaml:21`, the one at `core/formats.py:7-11`, and
`docs/configuration.md:86`.

**Advantages of preferring M4A (140):**

- **Compatibility.** AAC in M4A is the most widely playable *source* file. That only matters if the
  source is kept, and today it is deleted after conversion to MP3.
- **Sample rate.** A 44.1 kHz source makes a 44.1 kHz MP3 (CD rate). That is convention only: 48 kHz
  is an equally standard MP3 rate (MPEG-1 Layer III defines 32, 44.1 and 48 kHz).
- **Predictability.** itag 140 has had the same parameters for many years **[assumption]**.
- **403 workaround.** It was a historical one. See §6 for why it no longer holds.

**Disadvantages:**

- **Not the best-ranked stream.** It has a 16 kHz bandwidth against Opus's 20 kHz, at the same tier
  and bitrate.
- **It overrides yt-dlp's maintained ranking with a hard-coded YouTube quirk.** Removing that kind of
  hard-coding was the stated goal of the 2026-06 refactor (`20260603_refactor-and-restructure/00_overview.md`:
  *"stop hard-coding the things YouTube keeps changing (… format IDs like `251`/`140`/`18` …)"*).
- **The 139 trap** (§3).
- **It requires a FixupM4a remux pass.** The cost is negligible (`03 §4`).

## 6. Does "251 tends to 403" still hold?

The current evidence shows no meaningful difference between the two streams:

- **[log]** The only 403 in your session was on **140** (`roHWN9fL2SM`, base attempt). The
  `client_tv` ladder step recovered it.
- **[log]** The same session downloaded **251** without error, as the audio half of the MP4 `401+251`
  request.
- **[history]** The 2026-08 incident (`20260828_auto-update-engine/01_session_history.md §1`) was a
  combined `401+251` MP4 request on a stale engine. After the engine update, the same `401+251`
  download succeeded (§6 there).
- **Mechanism.** Current YouTube 403s come from the session or client (PO tokens, SABR), which affect
  every itag of a session alike, not one codec **[assumption, consistent with the above]**.
  *Later confirmed (2026-11-14, `07 §7`): a 403 on 251 was recovered by a client swap that
  downloaded the same itag 251.*

If 251 ever does 403, the ladder's last step (`format_fallback`) still tries `bestaudio[ext=m4a]`
first (`clients.yaml:24`). Switching the primary selector therefore keeps an AAC safety net.

## 7. Verdict

**The current strategy is safe and consistent, and usually within a whisker of the best.** But
"prefer M4A" is not "prefer best", and it has one real failure mode (I1 in `04`).

The recommendation in `05` is **R1**: `bestaudio/best`. It picks the best-ranked stream and removes
the trap. **R1-alt** fixes only the trap and keeps today's AAC choice.
