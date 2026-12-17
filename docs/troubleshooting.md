# Troubleshooting

Most problems with any YouTube downloader come down to YouTube changing something. This page is the
playbook.

- [HTTP 403 / Forbidden](#http-403--forbidden) ← the big one
- ["Couldn't reach YouTube" / `getaddrinfo failed`](#couldnt-reach-youtube--getaddrinfo-failed)
- [The app doesn't open](#the-app-doesnt-open)
- [An engine update didn't take effect](#an-engine-update-didnt-take-effect)
- [The update notice keeps coming back](#the-update-notice-keeps-coming-back)
- [The engine needs a newer Python](#the-engine-needs-a-newer-python)
- [Reading the logs](#reading-the-logs)
- [ffmpeg not found](#ffmpeg-not-found)
- ["Sign in to confirm you're not a bot"](#sign-in-to-confirm-youre-not-a-bot)
- [A format isn't available](#a-format-isnt-available)
- [Private / unavailable / region-locked / copyright](#private--unavailable--region-locked--copyright)
- [JS runtime / nsig errors](#js-runtime--nsig-errors)
- [Slow or paused between downloads](#slow-or-paused-between-downloads)
- [Still stuck](#still-stuck)

## HTTP 403 / Forbidden

This is the recurring failure. Work through it in order — earlier steps fix the large majority:

1. **Update the engine.** **Help → Update download engine** in the GUI (the app closes, updates, and
   reopens by itself), `ytmd --update-engine` in a terminal, or `pip install -U "yt-dlp[default,deno]"`.
   Most 403s are `yt-dlp` lagging a YouTube player change and are fixed upstream within hours/days — no
   code or config edit needed. **Try this first, every time.** If the newest stable release doesn't fix
   it yet, switch to the **nightly** channel (*Help → Update channel → Nightly*, or
   `ytmd --update-engine --channel nightly`) and update again — nightly often has the fix days earlier.
2. **Turn on browser cookies.** Cookies from a signed-in browser sidestep most bot-gating. The default
   [ladder](configuration.md#ladder) already tries Chrome → Firefox → Edge; make sure the step matches
   a browser you're actually logged into YouTube on (and that the browser is closed if it locks its
   cookie DB). You can reorder so your browser is tried first.
3. **Try other player clients.** Edit [`clients.yaml`](../src/ytmd/resilience/clients.yaml) and add/reorder
   `player_clients` steps (`android`, `ios`, `tv`, `web_embedded`, `web_safari`, `web`, `mweb`). Run
   with `YTMD_LOG_LEVEL=DEBUG` to see **which step succeeds**, then move it toward the top.
4. **Fall back on formats.** The `format_fallback` ladder step walks `formats.*.fallbacks` — for
   audio, AAC `m4a` (140) and then a single progressive stream (18) when DASH audio (140/251) 403s.
   Add selectors there if needed.
5. **Try a proxy / different network.** Datacenter IPs and flagged addresses get challenged more.
   `--proxy` (CLI) or the GUI proxy field.

The whole point of the design is that steps 2–4 are **config edits**, not code changes — see
[Configuration](configuration.md). If the entire ladder is exhausted, the error message itself reminds
you to update the engine — and in the GUI a **403 pops up a prompt to update the download engine on
the spot**. Answer *Yes*: started via `start.bat` or `ytmd-gui`, the app restarts itself on the new
engine, so just retry (started as `python -m ytmd.gui`, restart it yourself first).

## "Couldn't reach YouTube" / `getaddrinfo failed`

This is **not** a YouTube or app problem: your computer couldn't reach YouTube at all. In the log it
looks like `Failed to resolve 'www.youtube.com' ([Errno 11001] getaddrinfo failed)` (a failed DNS
lookup; `11002` is the "try again" variant), `Connection refused`, or `timed out`, usually after
yt-dlp's `Retrying (1/3)...` lines. The GUI shows it as a **Network Error**.

- Check the connection (Wi-Fi dropped? captive portal?), and any VPN, proxy, firewall or DNS filter.
  A DNS lookup that fails for only some hosts (e.g. `manifest.googlevideo.com`) is an early sign of
  the same problem.
- Then just try again: after a failed download the form stays filled in, so click **Download**
  again; after a failed fetch, edit the URL field to fetch again.
- It is never retried through the 403 ladder, and updating the engine won't help.

## The app doesn't open

`start.bat` has no console, so its errors go to a log file: `%LOCALAPPDATA%\ytmd\logs\ytmd.log`
(paste the path into File Explorer's address bar). It holds the last run; the one before is
`ytmd.log.1`. If the app stopped unexpectedly, a message box names the same file.

- *"The app is not installed yet"*: run `install.bat` first.
- Nothing at all, or the log ends in an error: run the launcher in a terminal, from the app's
  folder, to see everything as it happens:
  `.venv\Scripts\python.exe -m ytmd.launcher`.
- After *Help → Update download engine*, the window closes for up to a minute while the engine
  updates, then reopens by itself. Wait for it rather than starting the app again.

## An engine update didn't take effect

- **Check what's installed.** `ytmd --check-engine` prints the engine version; the GUI logs
  `ytmd GUI starting: interpreter=…, yt-dlp=…` at startup. Every update reports before → after
  (`yt-dlp 2026.07.04 -> 2026.08.19`), so "already up to date" means pip found nothing newer on your
  channel.
- **Wrong Python.** The update goes into the environment the app runs from. The launcher writes
  `[ytmd] launcher: interpreter …` first (in the log, when started with `start.bat`) — it should be
  the project's `.venv`. A system Python or an old
  shortcut runs (and updates) a different copy.
- **Not restarted.** A running app keeps the engine it started with. `start.bat` / `ytmd-gui` restart
  automatically; after updating from `python -m ytmd.gui` or the CLI, start the app again.

## The update notice keeps coming back

The startup notice appears when PyPI has a release newer than yours, or — when PyPI can't be reached, or
on the nightly channel — when your engine is 14+ days old. It stays hidden for 3 days after a successful
update. If it keeps returning:

- **A newer release exists but didn't install** (e.g. a lagging package mirror): run
  `ytmd --update-engine` in a terminal to see pip's message. When the new release needs a newer Python,
  the app says so instead of offering the update: see
  [The engine needs a newer Python](#the-engine-needs-a-newer-python).
- **You're offline, or PyPI is blocked:** the age-based notice is expected; update when you're back
  online. Behind a proxy, use the CLI — `ytmd --update-engine --proxy URL` — since the GUI's engine
  check and update don't use a proxy.
- **To turn the startup check off**, set `"auto_check": false` in the
  [engine update state file](configuration.md#engine-update-state). Manual updates keep working.

## The engine needs a newer Python

yt-dlp drops each Python version after its end of life (it needs 3.11+ since 2026.10.26). When the
newest release needs a newer Python than the one the app runs on, pip can't install it, so the app
says so instead of offering an update that would change nothing:

```text
A newer engine (2026.12.6) needs Python 3.11+; this is Python 3.10.12. Install a newer Python, then
run install.bat again and answer Y to rebuild the environment.
```

The GUI shows it once per engine release at the bottom of the window, and again when you choose
*Update download engine* (from the menu or after a 403). `ytmd --check-engine` prints it every time.

1. Install a newer Python ([python.org](https://www.python.org/downloads/)).
2. Run `install.bat` again and answer **Y** to rebuild the environment: the old one is tied to the old
   Python.

The engine you have keeps working until YouTube changes something it can't handle.

## Reading the logs

The app started with `start.bat` writes to `%LOCALAPPDATA%\ytmd\logs\ytmd.log` (the run before:
`ytmd.log.1`). Run with `DEBUG` to see exactly what happened:

```bash
# PowerShell
$env:YTMD_LOG_LEVEL = "DEBUG"; ytmd "<url>" --mp3
# bash
YTMD_LOG_LEVEL=DEBUG ytmd "<url>" --mp3
```

Look for:

- `403 recovery: trying ladder step '<name>'` / `… step '<name>' succeeded` — tells you which approach
  currently works against YouTube. Promote the winner to the top of the ladder.
- `Available audio formats (id, ext, acodec, protocol): …` — what the extractor actually returned.
- The yt-dlp options printed per attempt — confirms cookies/clients/proxy were applied.

## ffmpeg not found

Conversion (MP3/WAV/MP4 post-processing) needs `ffmpeg`. If you see an ffmpeg/converter error:

- Confirm it's discoverable: `ffmpeg -version` from the same shell.
- On Windows, run `install.bat` again, or `python scripts/fetch_ffmpeg.py` in the venv: it places
  `ffmpeg.exe` at the repo root, from gyan.dev or, when gyan.dev fails, its GitHub mirror. When both
  fail it prints the manual steps: download `ffmpeg-release-essentials.zip` from
  [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) and copy its `bin\ffmpeg.exe` into the app's
  folder, or add ffmpeg to `PATH`.
- The app searches `PATH`, then the repo root. See
  [Installation → ffmpeg](installation.md#ffmpeg).

## "Sign in to confirm you're not a bot"

This is bot-gating. The app maps it to a friendly "YouTube is requesting verification" message.
Remedies, in order: **update the engine**, then **enable browser cookies** for a signed-in browser (the
single most effective mitigation), then try a different client/proxy. See
[HTTP 403](#http-403--forbidden).

## A format isn't available

If a download reports a format is unavailable, the video genuinely lacks it — e.g. an audio-only upload
has no MP4, so only MP3/WAV are offered. Run `ytmd <url>` (extract-only) to see the available formats
for that video.

## Private / unavailable / region-locked / copyright

These are **not** 403s and are not retried (failing fast is intentional — no ladder step can fix a
private video). You'll get a clear message:

| Symptom in the error | Meaning |
|----------------------|---------|
| "private" | the video is private |
| "Video unavailable" | removed or otherwise unavailable |
| "copyright" | blocked for copyright reasons |
| region / geo restrictions | try a [proxy](usage.md#proxies) in an allowed region |

## JS runtime / nsig errors

YouTube requires solving JavaScript challenges (the `n`-signature) for many formats. The install
puts Deno in the environment, beside Python, through yt-dlp's `deno` extra, and the app passes its
path to yt-dlp; it also uses Node or Bun from `PATH`. If extraction fails with nsig/JS messages or a
warning about a missing JavaScript runtime:

- Check that `deno.exe` is in `.venv\Scripts` (`deno` in `.venv/bin` elsewhere). If not, run
  `install.bat` again (answer Y), or `pip install -e .` in the venv. An engine update
  (*Help → Update download engine*) also installs it.
- On **Windows on ARM** there's no Deno package: install [Deno](https://deno.com/) or
  [Node.js](https://nodejs.org/) 22+ and make sure it's on `PATH`.
- Run with `YTMD_LOG_LEVEL=DEBUG`: yt-dlp's `[debug] JS runtimes:` line lists what it found.

Then retry, and update the engine.

## Slow or paused between downloads

Expected: the downloader enforces a **30-second minimum between downloads** to avoid rate limits, so
requesting e.g. MP3 *and* MP4 pauses between them. MP3+WAV does not pause twice — the WAV is converted
from the MP3, not re-downloaded. See [Usage → Rate limiting](usage.md#rate-limiting).

## Still stuck

- Re-run with `YTMD_LOG_LEVEL=DEBUG` and read [the logs](#reading-the-logs).
- Confirm `yt-dlp` is current (`ytmd --check-engine`, then `ytmd --update-engine`) and try the same
  URL with `yt-dlp` directly to isolate whether it's a yt-dlp issue or an `ytmd` one.
- Background on why 403s happen and the full recovery design:
  [`.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md`](../.tasks/analysis/20260603_refactor-and-restructure/03_403_resilience_strategy.md).
