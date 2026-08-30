# 07 — Open Questions (decisions for the user)

Each has a recommendation so implementation can proceed the moment these are settled. Nothing here
blocks Phase 0–1; they mainly shape Phases 3–5.

---

### Q1 — Default channel: stable or nightly?
yt-dlp's **nightly** is its *recommended* channel for regular users and carries YouTube fixes days
before stable; **stable** is more conservative.

- **Recommendation:** default **stable**, with **nightly** one click away ("Get the latest fix
  (nightly)"). Optionally auto-suggest nightly *specifically after a 403 that stable didn't fix.*
- **Why:** safe by default, fast when it matters. Reversible via the channel setting + rollback.

### Q2 — Auto-update silently, or always ask?
Fully automatic vs. consented ("A newer engine is available — Update & restart?").

- **Recommendation:** **always ask** (one click), never silent. An update forces a restart and hits
  the network — surprising to do unprompted. A setting `auto_check: true` controls only the *check/
  nudge*, not silent installs.
- **Why:** matches the prior analysis's rule ("don't auto-update silently — make it one explicit
  action") and avoids yanking the app out from under an active session.

### Q3 — How far do we support the frozen `.exe`? (the pivotal scope call)
Pip isn't available in a PyInstaller build (`03 §5`, `05 §2`).

- **Options:** (a) **check-and-notify only** for frozen builds [S, low risk]; (b) **external
  git-ignored engine dir** that overrides the bundled copy and is updated in place [L, high risk, but
  unifies frozen+source and realizes the "external engine" idea]; (c) sidecar `yt-dlp.exe` with
  native `-U` [L, biggest change].
- **Recommendation:** ship **(a)** first so frozen users at least get an honest nudge; pursue **(b)**
  as the stretch goal if the `.exe` is a primary distribution channel. Decide whether the `.exe` is
  actually a first-class target before investing in (b).
- **Need from you:** is the standalone `.exe` a main way you (or users) run this, or mostly the venv?

### Q4 — Also self-update the **app** (`ytmd`), not just the engine?
Engine updates fix 403s; app updates ship new `clients.yaml`/features.

- **Recommendation:** **out of scope for v1.** Keep the feature about the **engine**. Revisit an app
  self-update (git pull for source; PyPI/`pip -U` if ever published) as a separate effort — it has
  different risks (local changes, merge conflicts) and doesn't fix 403s.

### Q5 — Invest in the PO-token provider now, or reserve room?
The `bgutil-ytdlp-pot-provider` is the durable answer to the PO-token 403 class but needs a Node/Deno
sidecar and plugin wiring (`03 §6`).

- **Recommendation:** **reserve room now** (a documented, inert `po_token:` section in `clients.yaml`),
  **implement later** only if fresh-engine + nightly still leaves recurring PO-token 403s. Don't block
  v1 on it.

### Q6 — Where does the state file live?
- **Options:** out-of-repo per-user dir (`%LOCALAPPDATA%\ytmd\`) vs. an in-repo git-ignored file.
- **Recommendation:** **out-of-repo per-user dir.** Nothing to `.gitignore`, nothing to accidentally
  commit, works identically for source and frozen installs, and is the conventional home for app
  state. (This also fully addresses the original "don't dirty git" worry — see `02 §4`.)

### Q7 — Naming
- **Branch:** `feat/auto-update-engine` (proposed). Alternatives: `feat/self-updating-engine`,
  `feat/resilient-updates`.
- **Analysis dir:** `20260828_auto-update-engine` (this directory).
- **UI wording:** prefer **"download engine"** over "yt-dlp" / "ytmd version" in user-facing text, to
  avoid the engine-vs-app conflation (`02 §3`). Confirm you're happy with these.

---

## One-line recommendations

| Q | Recommendation |
|---|---|
| Q1 channel | Stable default; nightly one click (auto-suggest nightly after a stubborn 403). |
| Q2 auto vs ask | Always ask; only the *check* is automatic. |
| Q3 frozen exe | Check-and-notify first; external engine dir as stretch — pending how much the `.exe` matters. |
| Q4 app self-update | Out of scope for v1 (engine only). |
| Q5 PO-token provider | Reserve config room now; implement later if needed. |
| Q6 state file | Out-of-repo per-user dir. |
| Q7 naming | `feat/auto-update-engine`; say "download engine" in the UI. |
