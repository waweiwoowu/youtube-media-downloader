# 02 — Problem Analysis

Before designing anything, get the problem exactly right. Several of the session's wrong turns came
from fuzzy mental models, and the user's own framing contains one misconception worth dissolving.

---

## 1. The 403 is (almost always) a *stale-engine* symptom

`yt-dlp` extracts a YouTube video by executing YouTube's obfuscated player JavaScript to compute
signatures/tokens and to enumerate stream URLs. YouTube changes that machinery frequently. When it
does, the *installed* yt-dlp is briefly wrong, and downloads fail — commonly as **HTTP 403**, and
increasingly as adjacent errors like **"The page needs to be reloaded"** (a `tv`/`mweb`/`web`
playability response) or **"Requested format is not available"** (formats got skipped). yt-dlp's
maintainers ship a fix, usually within hours-to-days. So:

> The 403 the user sees is rarely a bug in *our* code or config. It is the gap between "YouTube
> changed" and "the installed yt-dlp caught up." **Closing that gap = updating the engine.**

This is not a hunch. In this session, two distinct failures (SABR 403 on 2026.7.4; "page needs to be
reloaded" on the `tv` client) were **both** resolved the moment the engine went to 2026.8.19
(`01 §5`). The public issue tracker shows the "page needs to be reloaded" family repeatedly opened
and closed by version bumps (`03`, sources).

## 2. The escalation ladder of *why* YouTube 403s — and what each needs

| Root cause | What it looks like | What actually fixes it |
|---|---|---|
| **(a) yt-dlp lag** (the ~80–90% case) | Sudden 403 / "page needs to be reloaded" / format-skips after YouTube pushes a change | **Update the engine** (stable, or nightly for the fresh fix). *This feature.* |
| **(b) SABR-only streaming** | `Some … formats have been skipped … SABR-only streaming experiment` | A client/version that still exposes non-SABR formats, **or** a valid PO token. Newer engines pick working clients automatically. |
| **(c) PO token required** | `… require a GVS PO Token which was not provided` | A **PO-token provider** (`bgutil-ytdlp-pot-provider`) that mints per-video tokens on the side. Manual tokens are no longer recommended (now bound to video ID). |
| **(d) IP / bot-gating** | `Sign in to confirm you're not a bot`, rate-limit | Cookies from a signed-in browser, a different IP/proxy. *Not* fixed by updates. |

**Implication for scope:** the feature targets **(a)** directly and **(b)** indirectly (fresh
engines choose working clients). **(c)** is the durable endgame and needs the PO-token provider —
larger, optional, designed-for-but-not-blocked-on (`03 §6`, `07 Q5`). **(d)** is orthogonal and
already served by the cookie ladder / proxy field.

## 3. The three "versions" people conflate (this matters)

The user said "update the **`ytmd`** version" and "update `clients.yaml` each release." Three
distinct things are in play, and the fix for 403 touches only one:

| Thing | What it is | Where it lives | Fixes 403? | How you'd "update" it |
|---|---|---|---|---|
| **The engine — `yt-dlp`** | The extractor/downloader library | venv `site-packages/` (or bundled in the `.exe`) | **Yes — this is the lever** | `pip install -U yt-dlp` (or `--pre` for nightly) |
| **The app — `ytmd`** | This project (GUI/CLI/controller/resilience) | the repo / editable install | No (except by shipping new `clients.yaml`) | `git pull` + `pip install -e .`, or a PyPI release |
| **The config — `clients.yaml`** | The 403 recovery ladder & selectors | tracked file in the repo | Rarely — it's a *fallback lever* | hand-edit (should be **infrequent**) |

The session proved the middle and right columns are **not** the routine fix. The engine is. Naming
this clearly in the UI ("Update download **engine**") avoids the user's conflation.

## 4. The misconception to dissolve: "updates dirty git"

The user's discomfort — *"it's dumb that git status would change on each update"* — rests on a false
premise. Trace what a normal engine update actually writes:

```
pip install -U yt-dlp
  → writes/updates files under  .venv/Lib/site-packages/yt_dlp/…   (git-ignored: the venv is not tracked)
  → touches NOTHING under version control
```

**An engine update does not change any git-tracked file.** The only tracked things that mention a
version are advisory/reproducibility artifacts that do **not** need to move per release:

- `clients.yaml: engine.min_version` — advisory only; nothing enforces it. Bumped once this session
  as a note; not a per-update step.
- `pyproject.toml: yt-dlp[default]>=<floor>` — a loose floor; bump rarely.
- `requirements.lock` — a pinned dev snapshot; regenerated deliberately, not on every user update.

So the feature does **not** need a git-ignored file *to avoid dirtying git* — that problem doesn't
exist for the common case. A small git-ignored **state** file is still useful, but for other reasons
(`04 §4`): throttling the "check for update" so it doesn't hit PyPI on every launch, remembering the
user's channel choice, and recording a last-known-good version for rollback.

## 5. Why config-first was the wrong instinct (retro)

The refactor's `03_403_resilience_strategy.md` correctly ranked "keep yt-dlp current" as the #1
lever and config as secondary. This session violated that ranking — it reached for a
`clients.yaml` client-pin *before* updating the engine — and got burned (`01 §5`). The lesson,
now encoded as a design principle: **the app should push the engine update first and treat config
edits as the rare fallback.** The feature operationalizes that ordering.

## 6. What the feature must actually deliver (requirements)

Distilled from the session and the user's ask:

1. **Detect** a stale/failing engine:
   - *Reactive:* on a 403 the ladder can't beat (already shipped: the typed `ForbiddenError` + GUI
     prompt, `01 §3`).
   - *Proactive:* on startup, occasionally check whether a newer engine exists and nudge — so the
     403 is prevented, not just recovered from.
2. **Update** the engine with **consent**, honoring a **channel** (stable / nightly), and report
   progress and the resulting version.
3. **Relaunch** cleanly so the new engine is loaded — because a restart is mandatory (`03 §3`).
4. **Stay git-clean** — no tracked file changes as part of a routine update.
5. **Degrade honestly** where it can't help — the frozen `.exe` (no pip), offline, or a genuine
   PO-token/bot-gate case — with a clear message instead of a false promise.
6. **Not regress** the working default path (the `tv`-pin lesson): never pin a fragile client; keep
   yt-dlp's own default as the happy path.
