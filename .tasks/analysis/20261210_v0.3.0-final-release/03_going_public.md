# 03 — Going public

## 1. What becomes visible

When the repository is public, everyone can see:

- the files, including `.tasks/` and `.claude/` (G2);
- **every commit, with its author and committer name and e-mail**;
- every blob ever committed, including deleted files;
- the tags and releases;
- the pull requests and their comments;
- the old Actions runs and their logs.

The file scan found nothing secret (`01` F14). The history holds two things worth a decision (`01` F10, F11):

1. **`ffmpeg.exe`**, committed 2025-05-26 and removed 2026-06-03. It's a shared build configured with
   `--enable-gpl --enable-version3`, so it's licensed GPLv3. Publishing the history distributes it, and the GPL then
   asks for its corresponding source to be offered.
2. **Identity:** 125 of 148 commits carry a personal e-mail address, 10 of them a full name.

## 2. Three ways to publish

| | A. Publish as is | B. Rewrite in place | C. A fresh public repository from a filtered copy |
|---|---|---|---|
| How | Settings → Change visibility | `git filter-repo`, then force-push every branch and tag to this repository | `git filter-repo` on a bare clone; rename this repository (it stays private, then archived); create a new public one under the old name; push the filtered copy |
| The binary | **Stays** in the history | Gone from branches and tags, but GitHub marks pull-request refs (`refs/pull/`) **read-only**, so the old commits, and the blob, stay reachable from PR pages and by their ids. GitHub's guide sends you to its Support for the rest | **Gone** |
| Identity | Stays | The same PR-ref problem | **Mapped** to the GitHub no-reply address and the display name you choose (`--mailmap`) |
| Commit ids cited in docs and `.tasks/` | Valid | All change | All change, and the private archive keeps the originals. filter-repo writes an old → new map; commit it as `.tasks/analysis/commit-map.txt` so every cited id can be traced |
| PR numbers (`PR #22`) | Valid | Valid | Plain text pointing at the private archive. They are only text in Markdown files |
| Tags and the changelog's compare links | Valid | Valid | **Kept**: filter-repo rewrites tags too, and the links use the same repository URL |
| Effort | 1 minute | 30 minutes, and an unfixable leak | 30–45 minutes, scripted below |

**Decided on 2026-12-11: C** (G1). It's the only way that removes both problems for good, at the cost of new commit
ids, which the map file explains. A would have needed one line in the README's credits saying that an old commit
contained an FFmpeg build, licensed GPLv3, whose source is at ffmpeg.org: a good-faith pointer, not full compliance.
B leaves both problems reachable.

### The steps for C (the owner, after `v0.3.0` is tagged here)

```bash
# 1. A bare clone (branches and tags), outside the working copy. Not --mirror: that also copies
#    GitHub's read-only refs/pull/*, which the push in step 5 can't write.
git clone --bare https://github.com/<owner>/youtube-media-downloader.git ytmd-public.git
cd ytmd-public.git

# 2. Drop the binary; map every identity to one name and the GitHub no-reply address
#    mailmap.txt lines look like:  Display Name <ID+login@users.noreply.github.com> <old@address>
git filter-repo --invert-paths --path ffmpeg.exe --mailmap ../mailmap.txt

# 3. Check
git log --all --oneline -- ffmpeg.exe              # prints nothing
git log --all --format='%an <%ae>' | sort -u       # only the no-reply identity (and GitHub's for merges)
git tag -l                                         # v0.1.0 … v0.3.0, all present
cp filter-repo/commit-map ../commit-map.txt        # old → new ids, for step 6
```

4. On GitHub, rename this repository to `youtube-media-downloader-private` (Settings → General). It stays private.
5. Create a new **public**, empty repository named `youtube-media-downloader`. Then, from `ytmd-public.git`:
   `git push --mirror https://github.com/<owner>/youtube-media-downloader.git`.
6. Clone the public repository fresh, outside the old working copy. `commit-map.txt` goes under `.tasks/analysis/`,
   with a two-line header saying where it came from, on the last docs-only branch (`04` Phase F, step 6), committed
   as `docs(analysis): add the map of rewritten commit ids`.
7. Create the `v0.3.0` GitHub release on the public repository (`docs/releasing.md` step 8).
8. Archive `youtube-media-downloader-private` (Settings → Archive). Its PRs, CI runs and old releases stay there,
   readable by you.

filter-repo runs only in a fresh clone. If it stops with "this does not look like a fresh clone", you're in the wrong
folder: don't add `--force`.

The old local clone has the old history. Rename its folder, and work only in the fresh clone from then on.

## 3. The content check

| Area | Finding | Action |
|---|---|---|
| Secrets, tokens, cookies, keys | None in any tracked file | — |
| Local paths | Claude Code's project-folder names and one temp path in `.tasks/` records mention a Windows user folder | None needed; harmless (G2) |
| `.claude/settings.json` | Repo-relative commands; the guard's deny rules | Keep: it shows how agent sessions were fenced |
| `.tasks/` | 46 files of design history, written for the owner, with measured numbers | Keep (G2). Phase E adds a line to its README: written during development, kept as a record |
| `LICENSE` | MIT, `Copyright (c) 2025-2026 <owner>` | Keep |

## 4. The public face (Phase E)

**`README.md`, top to bottom:**

1. The language line: `English · [繁體中文](README_zh.md)` (G12).
2. What it is, in one paragraph.
3. **Status:** *"v0.3.0 is the final release. The project is complete and no longer developed. The app keeps
   working by updating its download engine (Help → Update download engine)."*
4. A screenshot of the window: `docs/images/gui.png`, taken by the owner.
5. Quick start, Windows first:
   1. Install Python 3.11 or newer: python.org's *Python install manager*, which it recommends for most users.
   2. Download the ZIP. Before unzipping it: right-click → Properties → **Unblock** (`01` F20).
   3. Double-click `install.bat`. It builds the environment and downloads ffmpeg; Deno comes with the app.
   4. Double-click `start.bat`.

   Other systems: a venv and `pip install -e .`, plus ffmpeg on PATH.
6. Features, as today, plus tags and "compatible MP4".
7. **Use responsibly:** *"YouTube's Terms of Service restrict downloading. Download only what you have the right to
   save, for personal use."*
8. **Credits:**
   - yt-dlp (Unlicense) and yt-dlp-ejs;
   - Deno (MIT), installed by pip through yt-dlp's `deno` extra;
   - FFmpeg, downloaded by `install.bat` from gyan.dev and not part of this repository, under its own license (the
     gyan.dev builds are GPLv3).
9. Documentation table; development; license.

**Other files:**

| File | Change |
|---|---|
| `README_zh.md` | New: one page in Traditional Chinese for people who don't program (G12). The draft is `07` |
| `docs/status.md` | A final status: last release, archived, CI on the public repository, what was never built |
| `docs/contributing.md` | *"The project is complete; issues and pull requests are closed. Forks are welcome under the MIT license."* The dev setup stays, for forks |
| `.github/workflows/ci.yml` | The header comment no longer says "private, billed". Public repositories run standard runners free, so the planner now saves time rather than money. **No behavior change** |
| `.tasks/analysis/README.md` | This folder's row. "Won't do" on 20260828 Phase 4 and the 20261124 dry reads. One line on what the folders are |

## 5. GitHub settings after publishing

| Setting | Value |
|---|---|
| Description | "Desktop app and CLI to download YouTube video and audio (MP4/MP3/WAV), built on yt-dlp and FFmpeg" |
| Topics | `youtube`, `yt-dlp`, `downloader`, `ffmpeg`, `tkinter`, `python` |
| Issues, Wiki, Projects, Discussions | **Off** (G8) |
| Security | Check that secret scanning and push protection are on, and Dependabot alerts too (Settings → Code security) |
| Releases | `v0.3.0` marked Latest; older tags without releases are fine |
| Branch rules | Now possible on a public repo; not worth it with an archive two weeks away |

## 6. The `.exe` (G6, G9)

**Not attached, decided on 2026-12-11**, for three reasons:

1. **It can't update its engine** (`AGENTS.md` §9), so it stops working at YouTube's next change, and nobody will
   rebuild it.
2. **It bundles FFmpeg.** The usual Windows builds are GPL, so attaching it means shipping FFmpeg's license and
   offering its source.
3. **It was never smoke-tested** (R11 of 20260603), and unsigned `.exe` files from GitHub meet Windows SmartScreen
   warnings.

The source install (`install.bat`, `start.bat`) updates its own engine and is what the README offers.

G9 goes one step further: Phase D removes the build itself, its scripts and the code that ran only inside it, so the
public repository doesn't offer what no one maintains (`02` D1).

## 7. Archiving (G7)

Two weeks after the public release, if nothing critical came up, archive the repository: Settings → Archive. It
becomes read-only. Forks, stars and downloads keep working, and it can be unarchived if ever needed. The README's
status line already says the project is complete.
