# 05 — Decisions

Each decision had options and exactly one recommendation. All fourteen are decided; none is open.

**2026-12-11:**
- The owner took the recommendation for all of G1–G8.
- The owner also asked for four changes:
  - drop the `.exe` build;
  - rename `run_gui.bat`;
  - hide the console window;
  - a Chinese README.
- G9–G14 turn those requests, plus two findings they led to (`01` F17, F18), into decisions.

**2026-12-16:** the owner decided G9–G14: all as recommended, except G12, which is `README_zh.md`.

## Decided on 2026-12-11

| # | Decision | Decided | Why | Phase |
|---|---|---|---|---|
| **G1** | The history before going public (`03` §2) | **C: a fresh public repository from a filtered copy** | The only way that removes both the GPLv3 `ffmpeg.exe` and the identity data for good. B leaves both reachable through pull-request refs | F |
| **G2** | `.tasks/` and `.claude/` in the public repository | **Keep** | They show how the app was designed and how agent sessions were fenced. The scan found nothing secret | F |
| **G3** | The new Python floor | **3.11** | It's yt-dlp's own floor. A2 makes the next bump a clear message instead of a loop | A |
| **G4** | Tags and cover art | **On by default**, with a checkbox and `--no-tags` | Music players and phones show title and artwork. Turning it off is one click | B |
| **G5** | "Compatible MP4 (H.264)" | **Include, off by default** | The fix for AV1 files that don't play, while the default keeps the best quality | B |
| **G6** | A Windows `.exe` with v0.3.0 | **None** | It can't update its engine, it would ship a GPL FFmpeg, and it was never smoke-tested (`03` §6) | F |
| **G7** | Archive after the release | **Yes**, after two weeks without a critical report | Read-only says "complete" more clearly than any README line. It can be undone | F |
| **G8** | Issues on the public repository | **Off** | No one will answer them | F |

## Decided on 2026-12-16

The owner took the recommendation for G9–G11, G13 and G14, and chose `README_zh.md` for G12.

| # | Decision | Options that were weighed | Decided | Why | Phase |
|---|---|---|---|---|---|
| **G9** | The `.exe` build itself (`01` F19) | keep the build scripts · remove the scripts, keep the frozen-build code · remove everything | **Remove everything:** `build.bat`, `scripts/build_exe.py`, `scripts/launch_gui.py`, the `build` extra, the docs, and the code that runs only inside a frozen build | No release shipped an `.exe`, and G6 ships none. An archived repo can't keep a build working. Code that runs only inside a build nobody can make is untested and misleading. `scripts/fetch_ffmpeg.py` stays, because `install.bat` uses it (G14) | D |
| **G10** | `run_gui.bat`'s new name | keep it · `start.bat` · `run.bat` · the app's name | **`start.bat`**, with no copy under the old name | It pairs with `install.bat`, and a non-programmer knows what it does. In a terminal, type `start.bat`: `start` alone is a cmd command | D |
| **G11** | How to hide the console (requested) | `pythonw` only · `pythonw` + a log file + a message after a crash · a VBScript launcher | **`pythonw` + log + crash message** | Without a console, errors need somewhere to go. A `.vbs` launcher would avoid the console's brief flash, but Microsoft is removing VBScript from Windows. Developers keep the console with `.venv\Scripts\python.exe -m ytmd.launcher` | D |
| **G12** | The Chinese README (requested) | `README_zh.md` · `README.zh-TW.md`; one page · all of `docs/` | **`README_zh.md`**, one page in Traditional Chinese for people who don't program; the English docs stay the reference | The owner's choice: no Simplified Chinese page is planned, so the short name is unambiguous here. The page itself says 繁體中文 in its language line. One page is what a beginner reads, and one page can be kept true. Draft: `07` | E |
| **G13** | The JavaScript runtime yt-dlp needs (`01` F18) | users install Node.js · install Deno with the app | **Install Deno with the app**, through yt-dlp's own `deno` extra. Exception: Windows on ARM, where no Deno package exists | yt-dlp calls YouTube "deprecated" without one, with formats missing. With Deno installed by `install.bat`, the README loses a whole step. Cost: a 43 MB download, 101 MB on disk | D |
| **G14** | ffmpeg (`01` F17) | users download it by hand · `install.bat` downloads it when none is found | **`install.bat` downloads it**, with the repo's own `scripts/fetch_ffmpeg.py`, from gyan.dev or, when that fails, from gyan.dev's GitHub mirror | One less manual step. The download goes from gyan.dev to the user's machine, so the project still distributes no FFmpeg. gyan.dev itself answered 503 on 2026-12-11, hence the mirror (`06` §9) | D |
