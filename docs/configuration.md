# Configuration

Almost all tunable behavior lives in one data file —
[`src/ytmd/resilience/clients.yaml`](../src/ytmd/resilience/clients.yaml) — plus one environment
variable, `YTMD_LOG_LEVEL`, and a small per-user [engine update state](#engine-update-state) file. The
design goal: when YouTube changes and downloads start failing, you adapt by **editing data**, not
Python. See [Troubleshooting](troubleshooting.md) for when to reach for
each knob and [Architecture](architecture.md#the-403-resilience-policy) for how it's applied.

- [clients.yaml](#clientsyaml)
  - [engine](#engine)
  - [formats](#formats)
  - [defaults](#defaults)
  - [user_agents](#user_agents)
  - [ladder](#ladder) — the ordered 403 recovery
- [How a 403 walks the ladder](#how-a-403-walks-the-ladder)
- [Logging](#logging)
- [Where the file is read from](#where-the-file-is-read-from)
- [Engine update state](#engine-update-state) — channel + update checks (per user, outside the repo)

## clients.yaml

The packaged defaults:

```yaml
engine:
  min_version: "2026.8.19"         # informational: the yt-dlp this config was validated against

formats:
  audio:
    primary: "bestaudio/best"
    fallbacks:
      - "bestaudio[ext=m4a]"       # AAC (140) if the best-ranked stream 403s
      - "best[height<=720]/best"   # single progressive stream when DASH audio 403s
  video:
    primary: "bestvideo+bestaudio/best"
    fallbacks:
      - "best[height<=720]/best"

defaults:
  player_clients: null             # null = let yt-dlp choose (most robust; don't pin one)

user_agents:
  enabled: false                   # off: use yt-dlp's own per-client headers
  pool: []

ladder:
  # Client swaps first — a client swap, not cookies, fixes a SABR/format 403. Each
  # step is tolerated on failure, so listing sometimes-broken clients is safe.
  - name: client_tv
    player_clients: [tv, web_embedded]
  - name: client_web
    player_clients: [web_safari, web, mweb]
  # Cookies next — for age-/rate-gated videos (often unavailable).
  - name: cookies_chrome
    cookies_from_browser: chrome
  - name: cookies_firefox
    cookies_from_browser: firefox
  - name: cookies_edge
    cookies_from_browser: edge
  - name: no_cookies_web
    cookies_from_browser: null
    player_clients: [web_safari, web]
  # Last-ditch clients (under SABR often only 360p progressive), then progressive.
  - name: client_android
    player_clients: [android, ios]
  - name: no_proxy
    proxy: null
  - name: format_fallback
    format_fallbacks: true
```

### engine

| Key | Meaning |
|-----|---------|
| `min_version` | The yt-dlp version this config was last validated against. **Informational only** — nothing enforces it; the real fix is `ytmd --update-engine`. |

The update **channel** (stable / nightly) is deliberately not configured here: it's a per-user choice,
stored in the [engine update state](#engine-update-state).

### formats

`primary` is the yt-dlp `format` selector tried first for each kind (`audio`/`video`). `fallbacks` is
an ordered list tried later, but only when the `format_fallback` [ladder step](#ladder) is reached on a
403. The audio default lets yt-dlp rank the audio-only streams (YouTube's quality tier first, then
codec), which today picks Opus (format 251, ~130 kbps, full 20 kHz band) over AAC (140, ~130 kbps, cut
at 16 kHz). Its fallbacks are `m4a` (140) and then a single combined progressive stream (e.g. 18) when
DASH audio fails.

> Don't add `[ext=m4a]` to the audio `primary`: when 140 is missing from a session it selects 139, a
> ~49 kbps HE-AAC stream, even while a ~130 kbps Opus stream is available. If you change the audio
> `primary`, also change `_source_audio` in [`core/quality.py`](../src/ytmd/core/quality.py), which
> names the source stream in the GUI/CLI and sizes the WAV; `tests/unit/test_audio_selection.py`
> fails until the two agree.

> These selectors are the authoritative ones used at download time (read via the config). The constants
> in [`core/formats.py`](../src/ytmd/core/formats.py) are only profile defaults — edit them **here**.

### defaults

| Key | Meaning |
|-----|---------|
| `player_clients` | The yt-dlp YouTube "player client(s)" for the **first** (happy-path) attempt. Defaults to `null` = let yt-dlp choose its own default client set. This is the most robust option: it tracks yt-dlp's upstream fixes and, on a current engine, returns full-quality formats. **Don't pin a single client here as a "SABR workaround"** — clients that look good in theory (`tv`, `web_safari`) can *break extraction entirely* on a given video (e.g. `tv`'s "The page needs to be reloaded"), and forcing one overrides the working default. Swap clients in the [ladder](#ladder) (tolerated on failure) instead. The real fix for a 403 is updating yt-dlp. |

### user_agents

| Key | Meaning |
|-----|---------|
| `enabled` | `false` (default) means yt-dlp uses its own per-client headers — usually best, since a hand-rolled UA that disagrees with the impersonated client can *hurt*. Set `true` to inject a browser-like User-Agent. |
| `pool` | Optional list of UA strings to rotate through when `enabled: true`. Empty = use the built-in default pool in [`resilience/headers.py`](../src/ytmd/resilience/headers.py). |

### ladder

The ordered list of recovery attempts tried **after** the first attempt returns 403. Each entry
overlays the base attempt; the **first step that succeeds wins**. Step keys:

| Key | Effect |
|-----|--------|
| `name` | Label for logs (e.g. `cookies_chrome`). |
| `cookies_from_browser` | Load cookies from a browser: `chrome` / `firefox` / `edge` / … (maps to yt-dlp's `cookiesfrombrowser` tuple). An authenticated session sidesteps a lot of bot-gating. |
| `player_clients` | List of YouTube clients to try, e.g. `[android, ios]` or `[tv, web_embedded]`. |
| `proxy` | Set/clear the proxy for this attempt. |
| `format_fallbacks: true` | Expands into one attempt per `formats.*.fallbacks` entry (downloads only; ignored during info-extraction, which has no format selection). |

**Override semantics:** a key you *omit* inherits the base attempt's value; an explicit `null`
*clears* it (e.g. `no_cookies_web` sets `cookies_from_browser: null` to drop cookies). So you can layer
"try Chrome cookies", then "try a different client", then "drop cookies and use the web client".

**Editing the ladder is the main lever.** To adapt when YouTube shifts:

- add a `cookies_from_browser` step for the browser you're actually signed into;
- add/reorder `player_clients` steps (whichever client currently works — `DEBUG` logs tell you which
  step won, so promote it toward the top);
- add format selectors under `formats.*.fallbacks`;
- keep the `format_fallback` step last as a catch-all.

No Python change and no rebuild are needed — it's data.

## How a 403 walks the ladder

1. The **base** attempt runs (constructor cookies/proxy + `defaults.player_clients`).
2. If it raises a **non-403** error (private video, unavailable, region-locked), it fails **fast** —
   the ladder is *not* tried (no point retrying a private video).
3. If it raises **403**, each ladder step is tried in order. A step that fails for any reason (including
   a browser whose cookies aren't installed) is tolerated and the next step is tried.
4. The first success returns. If every step is exhausted, the error surfaces with guidance to update
   the engine.

This is implemented by `run_with_resilience` in [`resilience/policy.py`](../src/ytmd/resilience/policy.py);
see [Architecture](architecture.md#the-403-resilience-policy).

## Logging

`YTMD_LOG_LEVEL` (default `INFO`) is honored by both entry points (`ytmd`, `ytmd-gui`). The library
itself never configures logging.

| Level | Shows |
|-------|-------|
| `WARNING` | only problems (e.g. a ladder step failing). |
| `INFO` (default) | which ladder step is being tried / won, available audio formats. |
| `DEBUG` | every extraction/download attempt with its yt-dlp options, the detected JS runtimes, per-format details — use this to diagnose a 403. |

```bash
# PowerShell
$env:YTMD_LOG_LEVEL = "DEBUG"; ytmd "<url>" --mp3
# bash
YTMD_LOG_LEVEL=DEBUG ytmd "<url>" --mp3
```

## Where the file is read from

The packaged `clients.yaml` is loaded via `importlib.resources` and **cached** for the process, so it
works the same in a checkout and inside the PyInstaller bundle (the build copies it in as package
data). `resilience.config.load_config(path=...)` can load an alternate file, but the GUI/CLI use the
packaged one. To change behavior, edit the packaged file in your checkout (or in the bundle's
`ytmd/resilience/clients.yaml`).

## Engine update state

Engine update checks keep a small per-user JSON file **outside the repo**, so checking for and
installing engine updates never changes a git-tracked file:

| OS | Location |
|----|----------|
| Windows | `%LOCALAPPDATA%\ytmd\engine_state.json` |
| Linux / macOS | `$XDG_STATE_HOME/ytmd/engine_state.json` (default `~/.local/state/ytmd/engine_state.json`) |

| Key | Meaning |
|-----|---------|
| `channel` | `stable` (default) or `nightly`. Set it with *Help → Update channel* or `ytmd --update-engine --channel …`. |
| `auto_check` | `true` (default) checks for a newer engine at GUI startup. Set `false` to turn the update notice off; manual updates still work. |
| `last_check_utc`, `last_check_latest` | When PyPI was last asked (at most once a day) and the newest release it reported — reused until the next check. |
| `last_check_requires_python` | The Python that release needs (e.g. `>=3.11`), from the same answer; `null` when unknown. |
| `python_notice_for` | The release whose "needs a newer Python" notice the GUI last showed at startup (once per release). |
| `last_update_utc` | When an update last succeeded; the startup notice stays hidden for 3 days after it. |
| `last_update_result` | The outcome a relaunched GUI reports once, then clears. |
| `last_known_good_version` | Reserved for a future rollback feature (unused). |
| `schema_version` | File format version; a file written by an older version is upgraded when loaded. |

The app maintains this file; you rarely need to touch it. It's safe to delete — a missing or corrupt
file just means the defaults (stable channel, startup check on).
