# 03 — The 403 / "Forbidden" resilience strategy

This is the recurring pain point: every time YouTube updates its site or player, downloads start failing with **HTTP 403 Forbidden**, and the fix today means editing a 635-line class and re-shipping. This file explains *why* it keeps happening and proposes a design where adapting is a **config edit + a dependency bump**, not a code change.

---

## 1. Why 403s keep happening (root causes, ranked)

YouTube actively fights automated extraction. A 403 almost always means one of these, in rough order of frequency:

1. **`yt-dlp` is behind a player change.** YouTube periodically changes its player JavaScript, the `n`-parameter ("nsig") transform, and signature ciphering. When that happens, *every* extractor breaks until yt-dlp ships a fix — usually within hours to days. **This is the dominant cause, and no amount of local code cleverness fixes it — only an up-to-date yt-dlp does.**
2. **Missing/invalid PO Token (`pot`).** YouTube increasingly requires a "Proof-of-Origin" token for many clients/formats. Without it, the manifest may extract but the media URL returns 403. This needs cookies and/or a PO-token provider.
3. **Player-client mismatch.** Different "clients" (`web`, `web_safari`, `android`, `ios`, `tv`, `web_embedded`, `mweb`) expose different formats and have different gating. A format from one client can 403 when fetched without that client's context. The classic symptom this code already fights: DASH audio `251` (opus) / `140` (m4a) 403s while the combined progressive stream `18` still works.
4. **No session / bot-gating.** Unauthenticated requests from a "fresh" client get challenged ("Sign in to confirm you're not a bot"). Browser cookies or a logged-in session sidestep much of this.
5. **Stale or mismatched headers.** A user-agent that doesn't match the client being impersonated, or a frozen UA, can trip detection. (Minor compared to 1–4, and yt-dlp largely manages its own headers per client — see §5.)
6. **Rate / IP reputation.** Too many requests, datacenter IPs, or a flagged proxy.

The current code targets **3, 4, 5, 6** with hard-coded tactics — and (per `01 §3.1`) its **cookie tactic (4) is silently inert**. It does nothing structural about **1 and 2**, which are the biggest levers.

---

## 2. Why the current mitigations are brittle

| Current tactic | Where | Why it ages badly |
|----------------|-------|-------------------|
| Hard-coded UA list "Chrome 131 / Firefox 132…" | [youtube_downloader.py:17-28](../../../youtube_downloader.py#L17-L28) | Frozen at a point in time; "Chrome 131" looks more suspicious every month. Maintained by hand, in code. |
| Hard-coded format IDs & selectors (`251`, `140`, `18`, `m4a` preference) | [:335-341](../../../youtube_downloader.py#L335-L341) | The exact IDs that 403 shift with YouTube's backend; encoded as Python constants + comments. |
| Fixed retry ladder as inline lambdas | [:347-374](../../../youtube_downloader.py#L347-L374) | Order and membership are baked in; changing "try X before Y" is a code edit. |
| Browser-cookie fallback | [:310](../../../youtube_downloader.py#L310), [:356-357](../../../youtube_downloader.py#L356-L357) | **Inert** — wrong option key (`01 §3.1`). |
| `js_runtimes` detection | [:156](../../../youtube_downloader.py#L156) | Right idea (nsig needs a JS runtime) but the option schema must track yt-dlp; verify key names per release. |
| No upgrade path for yt-dlp | — | The #1 fix (bump yt-dlp) requires the user to manually reinstall; nothing prompts or automates it. |

The throughline: **the things YouTube changes most often are the things hardest to change here** — they're spread through a long class as constants, comments, and lambdas.

---

## 3. The design: a data-driven resilience policy

Invert it. Keep the *playbook* (the current code's instincts are good); make the *specifics* data.

### 3.1 Externalize the volatile knobs into `resilience/clients.yaml`

```yaml
# resilience/clients.yaml — edit THIS when YouTube shifts; no code change, no redeploy.
# Ordered: each entry is one attempt. First success wins. Stop on non-403 errors.

yt_dlp:
  # Pin for reproducibility, but make the bump a one-line change. See §6.
  min_version: "2025.12.8"
  update_channel: "stable"        # stable | nightly | master

defaults:
  player_clients: [web_safari, web, tv, mweb]   # extractor_args youtube:player_client
  prefer_free_formats: false
  cookies_from_browser: null       # e.g. chrome | firefox | edge ; null = none

audio:
  primary_format: "bestaudio[ext=m4a]/bestaudio/best"
  fallbacks:
    - "bestaudio[ext=m4a]"         # m4a (140) before opus (251) — 251 tends to 403 first
    - "best[height<=720]/best"     # progressive combined (18) when DASH audio 403s

video:
  primary_format: "bestvideo+bestaudio/best"
  fallbacks:
    - "best[height<=720]/best"     # single progressive stream when bestvideo+bestaudio 403s

# The ordered ladder tried on a 403. Each step overlays the base options.
ladder:
  - name: cookies_chrome     # try browser session first — biggest real lever
    cookies_from_browser: chrome
  - name: client_android
    player_clients: [android, ios]
  - name: client_tv
    player_clients: [tv, web_embedded]
  - name: no_cookies_web
    cookies_from_browser: null
    player_clients: [web_safari, web]
  - name: format_fallback    # walk the per-kind fallback list above
    use_format_fallbacks: true

user_agents:                 # optional; prefer yt-dlp's own per-client UA (see §5)
  enabled: false
  pool: []
```

Now "YouTube changed something" is handled by **editing YAML**: add a client, reorder the ladder, flip cookies on, drop a dead format. No touching Python, no rebuild, no PyInstaller cycle. A power user can even ship their own `clients.yaml` override.

### 3.2 The policy engine (`resilience/policy.py`)

```python
def run_with_resilience(attempt: Callable[[Options], T], base: Options, policy: Policy) -> T:
    try:
        return attempt(base)                       # the happy path
    except ForbiddenError:
        last = None
        for step in policy.ladder:                 # ordered, from clients.yaml
            opts = base.overlay(step)              # PURE: new Options, no self-mutation
            try:
                log.info("403 → retrying with step %s", step.name)
                return attempt(opts)
            except ForbiddenError as e:
                last = e
                continue                           # only 403s advance the ladder
        raise last                                 # exhausted → surface the real failure
```

Key properties this fixes from today's code:

- **Pure overlays, not `self` mutation** — kills the thread-safety hazard (`01 §3.3`).
- **Typed `ForbiddenError`** drives the loop — no `"403" in str(e)` (`01 §2.3`).
- **Order/content is data** — the ladder lives in YAML, not in lambda literals.
- **Stops on non-403** — a private/region-locked video fails fast with the right message instead of pointlessly walking the whole ladder.
- **Logs which step won** — so you *learn* what currently works against YouTube and can promote it to the front of the ladder.

### 3.3 Observability: learn what's working
Log every ladder step and its outcome at INFO. Over a few failures you'll see, e.g., "`client_android` succeeds 9/10 times right now" — promote it. The current `_log_available_audio_formats` ([:249](../../../youtube_downloader.py#L249)) is a good instinct; generalize it into structured per-attempt logging so the resilience layer is **diagnosable**, which matters precisely because the failure mode changes over time.

---

## 4. Fix the cookie path while you're here

Cookies are the single most effective practical 403 mitigation (root cause **4**), and the current implementation is a **no-op** (`01 §3.1`). In the new `resilience/strategies.py`, build the option correctly:

```python
def with_cookies(browser: str | None) -> Options:
    if not browser:
        return Options()
    # yt-dlp Python API: a TUPLE under `cookiesfrombrowser`, not the CLI string key.
    return Options(cookiesfrombrowser=(browser, None, None, None))
```

Verify against the installed yt-dlp (2025.12.8), then make "use my Chrome session" a real, working first rung of the ladder — which is also what the dead `use_incognito` flag (`01 §3.2`) was *trying* to be. Either wire it to something real (incognito has no cookies, so it's the *opposite* of the cookie strategy) or delete it.

---

## 5. Headers: stop hand-maintaining user agents

yt-dlp sets appropriate per-client headers (including UA) itself for each `player_client`. A hand-rolled UA pool ([:17](../../../youtube_downloader.py#L17)) that disagrees with the client yt-dlp is impersonating can *hurt* more than help, and it's pure maintenance debt frozen at "Chrome 131." Recommendation:

- **Default to yt-dlp's own headers** (drop the manual UA injection unless measured to help).
- Keep an **optional** UA override in `clients.yaml` (`user_agents.enabled: true`) for the rare case it's needed — but off by default.
- If a UA is wanted, source a current one at runtime rather than freezing a list (e.g. a single modern Chrome UA constant updated with the yt-dlp bump), so there's exactly one thing to age.

---

## 6. The biggest lever: keep yt-dlp current (root cause #1)

No local design beats an up-to-date extractor. Bake the upgrade path in:

1. **Loose floor, easy bump.** In `pyproject.toml`, depend on `yt-dlp>=<floor>` and treat the floor as a routine bump. Pin the *exact* version only in the dev/lock file for reproducibility.
2. **A self-update affordance.** Provide `python -m ytmd --update-engine` (and a GUI menu item) that runs `yt-dlp -U` (or `pip install -U yt-dlp`) and reports the new version. When a user hits 403s, "update the engine" should be one click/command, not a reinstall.
3. **Optional self-heal on exhaustion.** If the whole ladder fails with 403 *and* the installed yt-dlp is older than N days, surface a clear, actionable message: *"YouTube likely changed something; update the download engine (button)."* Don't auto-update silently — make it one explicit action.
4. **Consider the nightly channel** for power users (`update_channel: nightly` in YAML) — yt-dlp's nightly often carries the YouTube fix before the stable release.
5. **(Advanced) PO-token provider.** For the `pot`-required 403s (root cause #2), document the `bgutil-ytdlp-pot-provider` plugin as an optional install and let `clients.yaml` reference it. Out of scope for the first pass, but the config shape should leave room for it.

---

## 7. What "handling the next 403" looks like, before vs. after

| | **Today** | **After this refactor** |
|---|-----------|--------------------------|
| Diagnose | Read DEBUG logs from a 635-line class | Structured per-attempt logs name the failing/succeeding step |
| #1 fix (stale yt-dlp) | Manual reinstall, undocumented | `--update-engine` / GUI button; prompted on exhaustion |
| Add a player client | Edit Python, rebuild | Add one line to `clients.yaml` |
| Reorder fallbacks | Rewrite lambda list | Reorder YAML `ladder` |
| Turn on cookies | **Broken** (wrong key) | Working first rung; toggle in YAML |
| Drop a dead format ID | Edit constants + comments | Edit YAML `fallbacks` |
| Ship the fix to users | New build / new `.exe` | Edit a data file (or bump one dep) |

The goal isn't to *never* see a 403 — that's not achievable against an adversary that changes weekly. The goal is to make **recovery cheap and local**: a dependency bump and a YAML edit, instead of surgery on a monolith. See `05` for where this lands in the sequence (Phase 3).
