# Usage

Two front-ends drive the same engine: a **GUI** and a **CLI**. Both ultimately call the shared
`DownloadController` (see [Architecture](architecture.md)). To use it from your own Python, see the
[Library API](library.md).

- [GUI](#gui)
  - [Choosing quality](#choosing-quality)
  - [Keeping the download engine current](#keeping-the-download-engine-current)
- [CLI](#cli)
- [Output formats](#output-formats)
  - [Tags and cover art](#tags-and-cover-art)
- [Filenames & output folder](#filenames--output-folder)
- [Proxies](#proxies)
- [Logging](#logging)
- [Rate limiting](#rate-limiting)

## GUI

```bash
start.bat                 # Windows: double-click it; the app opens with no console window
ytmd-gui                  # the GUI, run under the launcher (what start.bat starts)
python -m ytmd.launcher   # the same, from a shell, with its output in that shell
python -m ytmd.gui        # the GUI alone — engine updates then need a manual restart
```

Workflow:

1. **Paste a YouTube URL.** The app fetches the title/formats automatically ~1 second after you stop
   typing (no button to press). Playlist `watch?v=…&list=…` URLs are reduced to the single video.
2. **Edit the filename** if you like (it defaults to the sanitized video title).
3. **Choose the output folder** (Browse…), defaults to a `downloads` folder in the current directory
   (created at startup if it doesn't exist).
4. **(Optional) Set a proxy** — see [Proxies](#proxies).
5. **Tick one or more formats** (WAV / MP3 / MP4; **MP3** is ticked by default) — each shows its
   estimated file size — **pick a quality** if you want something other than the default (see
   [Choosing quality](#choosing-quality)), and click **Download**. Progress shows in the bar.
   **Add tags and cover art**, under the formats, is ticked by default: the MP3 and MP4 get the
   video's title, artist and thumbnail ([Tags and cover art](#tags-and-cover-art)). Untick it for
   bare files; like the other picks, the choice carries over to the next video.
6. **Help → Update download engine** updates `yt-dlp` — the first thing to try when downloads start
   failing with 403 (see [Troubleshooting](troubleshooting.md)). The window closes, the engine updates,
   and the app reopens by itself and reports the result (e.g. `yt-dlp 2026.07.04 -> 2026.08.19`). If a
   download (or fetch) is blocked by a 403 that recovery can't fix, the app **offers the same update
   right there**. An update is refused while a download is running.

The window stays responsive during fetches and downloads (they run on background threads).

### Choosing quality

The quality pickers fill in at the same moment as the filename: the automatic fetch already returns
every stream YouTube offers for that video, so there's no extra wait or network call.

- **Video quality (MP4)** lists the resolutions this video actually has (e.g. `2160p`, `1080p60`,
  `720p`), each with the estimated MP4 size. The top entry is the default — the best available. A
  lower pick caps the resolution; it never blocks a download.
- **Compatible (H.264, up to 1080p)**, under the video picker, is off by default. The best stream is
  often **AV1**, a newer codec that older phones, many TVs, editing apps and some upload pages can't
  play. With this ticked, the MP4 holds **H.264** video, which plays nearly anywhere; YouTube offers it
  up to about 1080p, so the list then shows only those resolutions (with their sizes). A video with
  no H.264 stream still downloads, in the codec yt-dlp ranks next (VP9 before AV1). The summary
  under the pickers names the codec the MP4 will hold (`MP4 video: AV1`, `MP4 video: H.264`).
- **Audio quality (MP3)** sets the MP3 bitrate: 320 / 256 / 192 (default) / 128 / 96 kbps, each with
  its estimated size. The summary underneath shows the source stream it's made from (e.g.
  `Opus, 131 kbps, 48 kHz`) — a bitrate above the source makes a bigger file, not a better one.
- **WAV** is lossless PCM, so it has no quality choice; its estimated size shows on its checkbox.

Each picker is enabled only while its format is ticked. Each format checkbox shows that format's
estimated size. The summary under the pickers has two lines: the video's length and source audio,
then the MP4's codec (when MP4 is ticked) and the **estimated total** for everything ticked. The
window keeps its size whatever is ticked.
Your picks carry over to the next video (the closest resolution it offers is chosen).

Estimates come from YouTube's reported stream sizes (or bitrate × length when a stream doesn't report
one) and land within a few percent of the real file. Sizes use 1024-based units, as Windows Explorer
shows them.

### Keeping the download engine current

- **Update notice.** At startup — in the background, at most once a day — the app asks PyPI whether a
  newer `yt-dlp` release exists. If one does, a clickable notice appears at the bottom of the window;
  clicking it runs the update above. When PyPI can't be reached, or on the nightly channel (whose builds
  that check can't see), the notice appears instead once your engine is 14+ days old. After any
  successful update — even "already up to date" — it stays hidden for 3 days. The check never delays
  the launch, and nothing is installed until you click. When the newest release needs a newer Python
  than yours, the notice says that instead, once per release, and the update action shows the same
  text rather than running an update that would change nothing
  ([Troubleshooting](troubleshooting.md#the-engine-needs-a-newer-python)).
- **Help → Update channel** switches between **Stable** (default) and **Nightly** — yt-dlp's
  pre-release builds, which often carry a YouTube fix days before stable. The choice is remembered.
- **Why the app restarts:** a running program can't swap in a new `yt-dlp`, so an update only takes
  effect in a fresh process. `start.bat` and `ytmd-gui` run the GUI under a small launcher that
  updates while the window is closed, then reopens it. A message says so first, because the window
  is gone for up to a minute. Started as `python -m ytmd.gui`, the app
  updates in place and asks you to restart it yourself.
- Your channel and the check timestamps live in a small per-user file outside the repo — see
  [Configuration → Engine update state](configuration.md#engine-update-state).

## CLI

```bash
ytmd <url> [--mp3] [--wav] [--mp4] [--video-quality HEIGHT] [--h264] [--audio-quality KBPS]
           [--no-tags] [-o DIR] [--name NAME] [--proxy URL]
ytmd <url>                      # no format flags -> extract-only (lists qualities + sizes)
ytmd --check-engine [--proxy URL]
ytmd --update-engine [--channel stable|nightly] [--proxy URL]
```

| Flag | Meaning | Default |
|------|---------|---------|
| `url` (positional) | YouTube URL | — |
| `--mp3` | download audio as MP3 | off |
| `--wav` | download audio as WAV | off |
| `--mp4` | download video as MP4 | off |
| `--video-quality HEIGHT` | cap the MP4 resolution, e.g. `1080`, `720` (the largest available at or under it; the smallest if none fits) | best available |
| `--h264` | compatible MP4: prefer H.264 video, which plays on older devices (up to about 1080p; see [Choosing quality](#choosing-quality)) | the best stream, often AV1 |
| `--audio-quality KBPS` | MP3 bitrate: `320`, `256`, `192`, `128`, `96` | `192` |
| `--no-tags` | leave out the tags and cover art ([Tags and cover art](#tags-and-cover-art)) | tags and cover added to MP3 and MP4 |
| `-o`, `--output-dir DIR` | output directory | `./downloads` |
| `--name NAME` | output filename without extension | the video title |
| `--proxy URL` | proxy for yt-dlp; also used by `--check-engine` / `--update-engine` | none |
| `--check-engine` | print the engine version and age, the latest release, the channel, and whether an update is recommended; then exit | — |
| `--update-engine` | update `yt-dlp` and exit (the new version is used from your next command) | — |
| `--channel {stable,nightly}` | channel for `--update-engine`; an explicit choice is remembered | remembered choice, else `stable` |
| `-h`, `--help` | show help | — |

`python -m ytmd <url> …` is equivalent to the `ytmd` script.

```text
$ ytmd --check-engine
Download engine: yt-dlp 2026.08.19 (27 days old)
Latest available: 2026.8.19
Channel: stable
The download engine is up to date.
```

(`Latest available` is omitted when PyPI can't be reached.) When the newest release needs a newer
Python than the one the app runs on, the last line says so instead of recommending an update
([Troubleshooting](troubleshooting.md#the-engine-needs-a-newer-python)):

```text
$ ytmd --check-engine
Download engine: yt-dlp 2026.10.21 (56 days old)
Latest available: 2026.12.6 (needs Python >=3.11)
Channel: stable
A newer engine (2026.12.6) needs Python 3.11+; this is Python 3.10.12. Install a newer Python, then run install.bat again and answer Y to rebuild the environment.
```

### Examples

```bash
# Extract-only: print the title, available formats, and every quality with its estimated size
ytmd "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Single MP3 into the default ./downloads
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp3

# MP4 + WAV into ./out, named "song"
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp4 --wav -o ./out --name song

# A 720p MP4 and a 320 kbps MP3
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp4 --video-quality 720 --mp3 --audio-quality 320

# An MP4 that plays on an older TV or phone (H.264), at most 720p
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp4 --h264 --video-quality 720

# An MP3 without tags or cover art
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp3 --no-tags

# Through a SOCKS proxy
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp3 --proxy socks5://127.0.0.1:1080

# Is the download engine current?
ytmd --check-engine

# When downloads start 403ing, update the engine first
ytmd --update-engine

# ...or switch to yt-dlp's nightly builds, which often carry the fix sooner (remembered)
ytmd --update-engine --channel nightly
```

Extract-only lists what `--video-quality` / `--audio-quality` can pick, with each resolution's
video codec. When `--h264` would give a different list, it follows (a 4K HDR video here):

```text
Duration: 5:14
Video quality (MP4; --video-quality HEIGHT):
  2160p60 HDR  ~928.6 MB   AV1
  1080p60 HDR  ~198.0 MB   AV1
  720p60 HDR   ~125.5 MB   AV1
  360p60 HDR   ~28.3 MB    AV1
Compatible (H.264; --h264):
  1080p60      ~165.4 MB   H.264
  720p60       ~97.0 MB    H.264
  360p         ~19.2 MB    H.264
Audio quality (MP3; --audio-quality KBPS), from Opus, 133 kbps, 48 kHz:
  320 kbps     ~12.0 MB
  192 kbps     ~7.2 MB
  …
WAV (lossless):  ~57.5 MB
```

A download prints an `Estimated size: ~…` line first, then a `Downloading: NN.N%` line during the
transfer and one `… saved at: <path>` line per produced file.

## Output formats

| Format | What you get | Notes |
|--------|--------------|-------|
| **MP3** | audio, MP3 @ 192 kbps (or the chosen bitrate) | made from the best-ranked audio-only stream (Opus on YouTube today; AAC `m4a` if that one 403s), re-encoded to MP3 via ffmpeg at the source's sample rate |
| **WAV** | audio, WAV | uncompressed 16-bit PCM at the source's sample rate |
| **MP4** | video + audio, MP4 | merges the best video (or the chosen resolution) + audio; video copied, audio normalized to AAC 192 kbps. The video is often AV1; *Compatible* / `--h264` makes it H.264 ([Choosing quality](#choosing-quality)) |

**MP3 + WAV together is special:** the MP3 is downloaded once and then *converted* to WAV (rather than
downloaded a second time). This is handled by the controller and applies to both the GUI and CLI. The
WAV then inherits the MP3's encoding, so a low MP3 bitrate also lowers the WAV's fidelity; tick WAV on
its own for a WAV straight from the source.

A format is only offered/attempted if it's actually available for that video (e.g. an audio-only
upload won't offer MP4).

### Tags and cover art

By default the MP3 and the MP4 carry the video's **tags** (title, artist or uploader, upload date, the
video's address and its description), its **chapters** when it has them, and its **thumbnail as cover
art**, so a music player or phone shows a name and a picture instead of a file name. Untick **Add tags and cover art** in the GUI, or
pass `--no-tags`, for files without them.

- These are the same steps as yt-dlp's `--embed-metadata --embed-thumbnail --convert-thumbnails jpg`:
  the thumbnail is converted to JPEG, ffmpeg writes the tags, and the cover goes in with ffmpeg (MP3)
  or mutagen (MP4, installed with yt-dlp). They add a few seconds and about the size of the picture.
- **The WAV is never tagged:** WAV's tag support is poor. MP3 + WAV still downloads the MP3 once,
  cover included, and the converted WAV holds the audio alone.
- **On YouTube "Topic" uploads** (auto-generated music channels), the artist tag also lists the
  songwriters, because that is what yt-dlp reads from YouTube.
- If the thumbnail can't be fetched, the download still succeeds, without a cover.

## Filenames & output folder

- Titles are sanitized for the filesystem: the characters `\ / * ? : " < > |` become `_`, Unicode is
  preserved, and the name is capped at 100 characters.
- `--name` / the GUI filename box overrides the title. Don't include an extension — it's added per
  format.
- The output directory is created if missing; the app verifies it's writable before downloading.
- **A file of the same name is replaced.** Downloading a video again (say, with *Compatible* ticked
  this time) writes over the earlier MP3, WAV or MP4 of the same name. The GUI asks first, listing
  the files, and **No** is the default; to keep both, answer No and change the filename. The CLI
  doesn't ask: it prints `Replacing the existing file: <path>` for each one. A replaced file can't be
  recovered, even if the new download then fails.

## Proxies

Pass any proxy URL yt-dlp understands, e.g. `http://host:port`, `https://host:port`, or
`socks5://127.0.0.1:1080`. CLI: `--proxy`. GUI: the *Proxy (optional)* field. A proxy can help with
IP-reputation or region issues (see [Troubleshooting](troubleshooting.md)).

## Logging

`start.bat` has no console: the app's output goes to `%LOCALAPPDATA%\ytmd\logs\ytmd.log`, rewritten
at each start (the previous run is kept as `ytmd.log.1`). If the app stops unexpectedly, a message
box points there.

Set `YTMD_LOG_LEVEL` to control verbosity (default `INFO`). `DEBUG` is invaluable when chasing a 403 —
it logs each extraction/download attempt, which resilience ladder step ran, and the available audio
formats.

```bash
# PowerShell
$env:YTMD_LOG_LEVEL = "DEBUG"; ytmd "<url>" --mp3
# bash
YTMD_LOG_LEVEL=DEBUG ytmd "<url>" --mp3
```

See [Configuration → Logging](configuration.md#logging) for what each level shows.

## Rate limiting

The downloader enforces a **minimum 30-second interval between downloads** to avoid tripping YouTube
rate limits. When you request multiple separately-downloaded formats (e.g. MP3 *and* MP4), expect a
pause between them. (MP3+WAV does not incur this twice — the WAV is converted, not re-downloaded.)
