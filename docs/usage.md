# Usage

Two front-ends drive the same engine: a **GUI** and a **CLI**. Both ultimately call the shared
`DownloadController` (see [Architecture](architecture.md)). To use it from your own Python, see the
[Library API](library.md).

- [GUI](#gui)
  - [Keeping the download engine current](#keeping-the-download-engine-current)
- [CLI](#cli)
- [Output formats](#output-formats)
- [Filenames & output folder](#filenames--output-folder)
- [Proxies](#proxies)
- [Logging](#logging)
- [Rate limiting](#rate-limiting)

## GUI

```bash
ytmd-gui                  # the GUI, run under the launcher (what run_gui.bat starts)
python -m ytmd.launcher   # the same, from a shell
python -m ytmd.gui        # the GUI alone — engine updates then need a manual restart
```

Workflow:

1. **Paste a YouTube URL.** The app fetches the title/formats automatically ~1 second after you stop
   typing (no button to press). Playlist `watch?v=…&list=…` URLs are reduced to the single video.
2. **Edit the filename** if you like (it defaults to the sanitized video title).
3. **Choose the output folder** (Browse…), defaults to a `downloads` folder in the current directory
   (created at startup if it doesn't exist).
4. **(Optional) Set a proxy** — see [Proxies](#proxies).
5. **Tick one or more formats** (WAV / MP3 / MP4) and click **Download**. Progress shows in the bar.
6. **Help → Update download engine** updates `yt-dlp` — the first thing to try when downloads start
   failing with 403 (see [Troubleshooting](troubleshooting.md)). The window closes, the engine updates,
   and the app reopens by itself and reports the result (e.g. `yt-dlp 2026.07.04 -> 2026.08.19`). If a
   download (or fetch) is blocked by a 403 that recovery can't fix, the app **offers the same update
   right there**. An update is refused while a download is running.

The window stays responsive during fetches and downloads (they run on background threads).

### Keeping the download engine current

- **Update notice.** At startup — in the background, at most once a day — the app asks PyPI whether a
  newer `yt-dlp` release exists. If one does, a clickable notice appears at the bottom of the window;
  clicking it runs the update above. When PyPI can't be reached, or on the nightly channel (whose builds
  that check can't see), the notice appears instead once your engine is 14+ days old. After any
  successful update — even "already up to date" — it stays hidden for 3 days. The check never delays
  the launch, and nothing is installed until you click.
- **Help → Update channel** switches between **Stable** (default) and **Nightly** — yt-dlp's
  pre-release builds, which often carry a YouTube fix days before stable. The choice is remembered.
- **Why the app restarts:** a running program can't swap in a new `yt-dlp`, so an update only takes
  effect in a fresh process. `run_gui.bat` and `ytmd-gui` run the GUI under a small launcher that
  updates while the window is closed, then reopens it. Started as `python -m ytmd.gui`, the app
  updates in place and asks you to restart it yourself.
- Your channel and the check timestamps live in a small per-user file outside the repo — see
  [Configuration → Engine update state](configuration.md#engine-update-state).

## CLI

```bash
ytmd <url> [--mp3] [--wav] [--mp4] [-o DIR] [--name NAME] [--proxy URL]
ytmd <url>                      # no format flags -> extract-only
ytmd --check-engine [--proxy URL]
ytmd --update-engine [--channel stable|nightly] [--proxy URL]
```

| Flag | Meaning | Default |
|------|---------|---------|
| `url` (positional) | YouTube URL | — |
| `--mp3` | download audio as MP3 (192 kbps) | off |
| `--wav` | download audio as WAV | off |
| `--mp4` | download video as MP4 | off |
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

(`Latest available` is omitted when PyPI can't be reached.)

### Examples

```bash
# Extract-only: print the title and which formats are available (no download)
ytmd "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Single MP3 into the default ./downloads
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp3

# MP4 + WAV into ./out, named "song"
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp4 --wav -o ./out --name song

# Through a SOCKS proxy
ytmd "https://youtu.be/dQw4w9WgXcQ" --mp3 --proxy socks5://127.0.0.1:1080

# Is the download engine current?
ytmd --check-engine

# When downloads start 403ing, update the engine first
ytmd --update-engine

# ...or switch to yt-dlp's nightly builds, which often carry the fix sooner (remembered)
ytmd --update-engine --channel nightly
```

The CLI prints a `Downloading: NN.N%` line during the transfer and one `… saved at: <path>` line per
produced file.

## Output formats

| Format | What you get | Notes |
|--------|--------------|-------|
| **MP3** | audio, MP3 @ 192 kbps | prefers the `m4a` source stream, re-encodes to MP3 via ffmpeg |
| **WAV** | audio, WAV | uncompressed PCM |
| **MP4** | video + audio, MP4 | merges best video+audio; video copied, audio normalized to AAC 192 kbps |

**MP3 + WAV together is special:** the MP3 is downloaded once and then *converted* to WAV (rather than
downloaded a second time). This is handled by the controller and applies to both the GUI and CLI.

A format is only offered/attempted if it's actually available for that video (e.g. an audio-only
upload won't offer MP4).

## Filenames & output folder

- Titles are sanitized for the filesystem: the characters `\ / * ? : " < > |` become `_`, Unicode is
  preserved, and the name is capped at 100 characters.
- `--name` / the GUI filename box overrides the title. Don't include an extension — it's added per
  format.
- The output directory is created if missing; the app verifies it's writable before downloading.

## Proxies

Pass any proxy URL yt-dlp understands, e.g. `http://host:port`, `https://host:port`, or
`socks5://127.0.0.1:1080`. CLI: `--proxy`. GUI: the *Proxy (optional)* field. A proxy can help with
IP-reputation or region issues (see [Troubleshooting](troubleshooting.md)).

## Logging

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
