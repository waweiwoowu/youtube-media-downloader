# Record 02 — The measurement scripts (verbatim)

These are the scripts that produced `01_measurements.md`, copied word for word. To measure again
(Phase D):
1. Write each script to a scratch folder with a file tool, not by typing it into a shell: shells eat
   backslashes, and backticks run as commands.
2. Run it from the repo root with the venv's Python and `PYTHONIOENCODING=utf-8`, e.g.
   `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe <scratch>/citations.py`.

They use only the standard library and read tracked files through `git ls-files -z`, so untracked
files are never measured. None of them writes to the repo. `inventory.py` names this machine's two
memory folders; adjust those two paths on another machine.

## `units.py`

Splits a Markdown guide into units (heading, paragraph, bullet, code block). Unit IDs (C01…, A01…) are what `03` §1 and `classify.py` refer to.

````python
"""Split a Markdown guide into units (heading, paragraph, bullet, code block, rule line).

Usage: python units.py <file> [<file> ...]
Prints one line per unit: <file-tag>:<id> L<start>-<end> <chars> | <first 90 chars>
Characters are Unicode code points (len(str)), not bytes.
"""
import re
import sys
from pathlib import Path


def units(text: str):
    lines = text.split("\n")
    out = []  # (start, end, kind, text)
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            j = i + 1
            while j < n and not lines[j].startswith("```"):
                j += 1
            out.append((i + 1, j + 1, "code", "\n".join(lines[i:j + 1])))
            i = j + 1
            continue
        if re.match(r"^#{1,6} ", line):
            out.append((i + 1, i + 1, "heading", line))
            i += 1
            continue
        if line.strip() == "---":
            out.append((i + 1, i + 1, "hr", line))
            i += 1
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.) ", line)
        if m:
            indent = len(m.group(1))
            j = i + 1
            while j < n and lines[j].strip() and not re.match(r"^(\s*)([-*]|\d+\.) ", lines[j]) \
                    and not lines[j].startswith("```") and not re.match(r"^#{1,6} ", lines[j]):
                j += 1
            # nested bullets become their own units
            out.append((i + 1, j, "bullet" if indent == 0 else "subbullet", "\n".join(lines[i:j])))
            i = j
            continue
        j = i + 1
        while j < n and lines[j].strip() and not re.match(r"^(\s*)([-*]|\d+\.) ", lines[j]) \
                and not lines[j].startswith("```") and not re.match(r"^#{1,6} ", lines[j]):
            j += 1
        out.append((i + 1, j, "para", "\n".join(lines[i:j])))
        i = j
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        p = Path(arg)
        tag = p.stem[:1].upper()  # A = AGENTS, C = CLAUDE
        text = p.read_text(encoding="utf-8")
        total = len(text)
        us = units(text)
        print(f"== {p.name}: {total} chars, {len(text.splitlines())} lines, {len(us)} units")
        for k, (s, e, kind, t) in enumerate(us, 1):
            first = t.replace("\n", " ")[:90]
            print(f"{tag}{k:02d} L{s}-{e} {kind:<9} {len(t):>5} | {first}")
````

## `classify.py`

The hand labels of every unit, and the class shares in `01` §4. Imports `units.py` from the same folder.

````python
"""Classify the always-loaded guides (CLAUDE.md, AGENTS.md) unit by unit and report shares.

Labels are assigned by hand below (one entry per unit printed by units.py). A unit can switch
class mid-text: each later (class, marker) pair starts at the first occurrence of `marker`.
Classes: rule, status, history, description, procedure, structure (headings / rules / boilerplate).
Characters are Unicode code points. Run: python -I classify.py <repo-root>
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from units import units  # noqa: E402

R, S, H, D, P, X = "rule", "status", "history", "description", "procedure", "structure"

LABELS = {
    "CLAUDE.md": {
        1: [(X, None)],
        2: [(D, None)],  # "/init" boilerplate: "This file provides guidance to Claude Code..."
        3: [(X, None)],
        4: [(R, None), (H, "The refactor history")],
        5: [(R, None)],
        6: [(X, None)],
        **{k: [(D, None)] for k in range(7, 15)},  # "What this is" package map
        15: [(X, None)],
        16: [(P, None)],  # common commands
        17: [(X, None)],
        18: [(D, None), (R, "Recovery is")],
        19: [(P, None)],
        20: [(P, None)],
        21: [(D, None), (H, "Full design:")],
        22: [(X, None)],
        23: [(R, None)], 24: [(R, None)], 25: [(R, None)], 26: [(R, None)],
        27: [(D, None)],  # UA headers off by default: a config default the YAML shows
        28: [(R, None)], 29: [(R, None)], 30: [(R, None)], 31: [(R, None)], 32: [(R, None)],
        33: [(R, None)], 34: [(R, None)],
        35: [(X, None)],
        36: [(R, None)],
        37: [(X, None)],
        38: [(R, None)],
        39: [(X, None)],
        40: [(R, None)], 41: [(R, None)], 42: [(R, None)], 43: [(R, None)],
    },
    "AGENTS.md": {
        1: [(X, None)],
        2: [(R, None)],
        3: [(X, None)], 4: [(X, None)],
        5: [(D, None)],
        6: [(H, None)],
        7: [(D, None), (R, "This file (`AGENTS.md`)")],
        8: [(X, None)], 9: [(X, None)], 10: [(X, None)],
        11: [(D, None)],  # Python 3.10+ and why (pyproject shows it)
        12: [(P, None)],
        13: [(X, None)],
        14: [(P, None)],
        15: [(D, None), (R, "These `.bat` files")],
        16: [(X, None)],
        17: [(P, None)],
        18: [(X, None)], 19: [(X, None)],
        20: [(D, None)],  # the tree
        21: [(R, None)],
        22: [(X, None)], 23: [(X, None)],
        24: [(R, None)], 25: [(R, None)], 26: [(R, None)], 27: [(R, None)], 28: [(R, None)],
        29: [(R, None)], 30: [(R, None)], 31: [(R, None)],
        32: [(X, None)], 33: [(X, None)],
        34: [(D, None), (R, "The recovery is")],
        35: [(P, None)], 36: [(P, None)],
        37: [(D, None)], 38: [(D, None)],
        39: [(D, None)],
        40: [(R, None)],
        41: [(D, None), (H, "Design:")],
        42: [(H, None)],
        43: [(X, None)], 44: [(X, None)],
        45: [(R, None)], 46: [(R, None)],
        47: [(D, None)],
        48: [(R, None)],
        49: [(X, None)], 50: [(X, None)],
        51: [(R, None)], 52: [(R, None), (H, "(pydub,")], 53: [(R, None)],
        54: [(X, None)], 55: [(X, None)],
        56: [(R, None), (D, "runtime deps")],
        57: [(R, None)],
        58: [(X, None)], 59: [(X, None)],
        60: [(P, None)],
        61: [(D, None)],
        62: [(X, None)], 63: [(X, None)],
        64: [(R, None)], 65: [(R, None)],
        66: [(D, None), (R, "Keep it green."), (D, "Rules (details")],
        67: [(R, None)], 68: [(R, None), (S, "(they're only safe")], 69: [(R, None)],
        70: [(X, None)], 71: [(X, None)],
        72: [(R, None)],
        73: [(R, None), (S, "Current release:")],
        74: [(X, None)], 75: [(X, None)],
        76: [(R, None)], 77: [(R, None)], 78: [(R, None)], 79: [(R, None)], 80: [(R, None)],
        81: [(R, None)],
    },
}


def split_unit(text, spec):
    cuts = []
    for cls, marker in spec:
        pos = 0 if marker is None else text.find(marker)
        if pos < 0:
            raise SystemExit(f"marker not found: {marker!r} in {text[:60]!r}")
        cuts.append((pos, cls))
    cuts.sort()
    parts = []
    for i, (pos, cls) in enumerate(cuts):
        end = cuts[i + 1][0] if i + 1 < len(cuts) else len(text)
        parts.append((cls, text[pos:end]))
    return parts


def main(root):
    grand = defaultdict(int)
    for name, labels in LABELS.items():
        text = (Path(root) / name).read_text(encoding="utf-8")
        us = units(text)
        if len(us) != len(labels):
            raise SystemExit(f"{name}: {len(us)} units but {len(labels)} labels")
        per = defaultdict(int)
        for k, (_s, _e, _kind, t) in enumerate(us, 1):
            for cls, part in split_unit(t, labels[k]):
                per[cls] += len(part)
        unit_chars = sum(per.values())
        print(f"{name}: {len(text)} chars in file, {unit_chars} in units (rest is blank lines)")
        for cls in (R, D, P, H, S, X):
            print(f"  {cls:<12}{per[cls]:>6}  {100 * per[cls] / unit_chars:5.1f}%")
            grand[cls] += per[cls]
    total = sum(grand.values())
    print(f"BOTH: {total} chars in units")
    for cls in (R, D, P, H, S, X):
        print(f"  {cls:<12}{grand[cls]:>6}  {100 * grand[cls] / total:5.1f}%")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
````

## `copies.py`

The rule catalogue in `03` §2: where each rule is stated.

````python
"""Rule catalogue: where each rule of the always-loaded guides is (re)stated.

Each rule has one or more regexes (case-insensitive, searched per line). The script reports, per
rule, the files and line numbers that match, so copies show up as rules with >1 file.
Run from the repo root: python copies.py
"""
import re
import subprocess
import sys
from pathlib import Path

RULES = [
    ("R01", "AGENTS.md is authoritative; overrides inference", [r"authoritative", r"overrides anything inferred"]),
    ("R02", "keep docs/ in sync when behavior changes", [r"keep (them|`?docs/`?) in sync", r"keep docs honest"]),
    ("R03", "403 recovery is config-driven; no hard-coded ladder", [r"re-hard-code", r"hard-coded 403 ladder", r"no 403 retry logic by hand"]),
    ("R04", "403 fix order: update yt-dlp, then clients.yaml, then code", [r"update (the engine|`?yt-dlp`?) first", r"for 403 fixes"]),
    ("R05", "one download path / FormatProfile; no per-format methods", [r"per-format (download )?methods"]),
    ("R06", "extraction is lazy; construction does no network", [r"extraction is lazy", r"construction does no network", r"does no network"]),
    ("R07", "library never calls logging.basicConfig", [r"basicConfig"]),
    ("R08", "typed errors; never branch on \"403\" in str(e)", [r'"403" in str\(e\)']),
    ("R09", "ladder-exhausted 403 re-raised as ForbiddenError", [r"(exhausted|ladder-exhausted) 403", r"not a bare `?Exception"]),
    ("R10", "UA headers off by default; user_agents.enabled", [r"user_agents\.enabled"]),
    ("R11", "orchestration in DownloadController; GUI view-only; root.after", [r"root\.after", r"orchestration lives in"]),
    ("R12", ".bat files are thin bridges", [r"thin (bridge|shim)", r"one-line (bridge|wrapper)"]),
    ("R13", "engine update needs a fresh process; keep yt_dlp out of launcher imports", [r"fresh process", r"hot-reload", r"exits? (with `?EXIT_UPDATE_REQUESTED`? )?\(?42"]),
    ("R14", "engine update state outside the repo; tests isolate it", [r"outside the repo", r"real (per-user )?engine (update )?state", r"engine_state\.json"]),
    ("R15", "ffmpeg discovery centralized (configure_ffmpeg)", [r"configure_ffmpeg"]),
    ("R16", "only ffmpeg, never ffprobe", [r"never `?ffprobe", r"needs? no `?ffprobe", r"needs ffprobe"]),
    ("R17", "deps in pyproject; no UTF-16 requirements.txt", [r"UTF-16"]),
    ("R18", "ffmpeg.exe is not committed", [r"ffmpeg\.exe`? is \*?\*?not\*?\*? committed", r"committed `?ffmpeg\.exe", r"never committed", r"`ffmpeg\.exe` is not committed"]),
    ("R19", "preserve the public API", [r"preserve the public", r"keep stable"]),
    ("R20", "CHANGELOG entry on every code change, same turn", [r"changelog", r"\[Unreleased\]"]),
    ("R21", "don't commit or push unless asked", [r"commit or push unless"]),
    ("R22", "Conventional Commits, no emojis", [r"conventional commits"]),
    ("R23", "branch prefixes feat/fix/refactor/docs/chore + concrete name", [r"feat/\*", r"concrete, ready-to-use branch"]),
    ("R24", "don't commit generated/ignored artifacts", [r"generated/ignored artifacts"]),
    ("R25", "core/ and strategies/policy are pure", [r"are \*\*pure\*\*", r"pure \(no network"]),
    ("R26", "quality is a user choice; MP4 cap is format_sort res:N", [r"user choice, not a 403", r"res:N", r"format_sort"]),
    ("R27", "rate limiting + Unicode sanitization intentional", [r"MIN_DOWNLOAD_INTERVAL"]),
    ("R28", "network tests marked and excluded", [r"-m network"]),
    ("R29", "ruff + mypy must pass", [r"must pass"]),
    ("R30", "test reading a file outside src/tests -> TEST_INPUTS", [r"TEST_INPUTS"]),
    ("R31", "never negate a path a check reads; drop filters if checks required", [r"negat", r"paths` lists"]),
    ("R32", "merge PRs one at a time after CI passes", [r"one at a time"]),
    ("R33", ".tasks date-stamped folders are read-only", [r"read-only history", r"read-only;"]),
    ("R34", "don't silently diverge from .tasks plans", [r"silently diverge"]),
    ("R35", "supervised GUI never runs pip", [r"never runs pip"]),
    ("R36", "frozen .exe can't self-update", [r"can't update its (download )?engine", r"can_self_update"]),
]

FILES_GLOBS = ["CLAUDE.md", "AGENTS.md", "README.md", "docs/*.md", ".github/workflows/ci.yml",
               ".github/scripts/ci_plan.py", ".gitignore", "pyproject.toml", "CHANGELOG.md"]


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def main():
    files = []
    all_tracked = tracked()
    for g in FILES_GLOBS:
        files += sorted(p for p in all_tracked if Path(p).match(g) and "/" in g or p == g)
    seen = []
    for f in files:
        if f not in seen:
            seen.append(f)
    texts = {f: Path(f).read_text(encoding="utf-8").splitlines() for f in seen}
    multi = 0
    for rid, desc, pats in RULES:
        hits = {}
        for f, lines in texts.items():
            for n, line in enumerate(lines, 1):
                if any(re.search(p, line, re.I) for p in pats):
                    hits.setdefault(f, []).append(n)
        guide_files = [f for f in hits if f != "CHANGELOG.md"]
        if len(guide_files) > 1:
            multi += 1
        where = "; ".join(f"{f}:{','.join(map(str, ns[:6]))}{'…' if len(ns) > 6 else ''}"
                          for f, ns in hits.items())
        print(f"{rid} [{len(guide_files)} files] {desc}\n      {where}")
    print(f"\n{multi} of {len(RULES)} rules are stated in more than one file (CHANGELOG excluded).")


if __name__ == "__main__":
    sys.exit(main())
````

## `codespans.py`

The drift check in `02` §1: every inline code span must still exist.

````python
"""Drift check: does every code-span token in the always-loaded guides still exist in the repo?

For each `code span` in CLAUDE.md and AGENTS.md:
  * path-like tokens (contain '/' or end in a known extension) must resolve to a tracked file or
    directory, tried as-is, under src/ytmd/, under src/ytmd/<any subpackage>/, or as a suffix of a
    tracked path;
  * other tokens must appear literally in at least one tracked file other than CLAUDE.md,
    AGENTS.md and CHANGELOG.md (the changelog is history, not evidence).
Prints the tokens that fail, then a count. Run from the repo root.
"""
import re
import subprocess
from pathlib import PurePosixPath

GUIDES = ["CLAUDE.md", "AGENTS.md"]
EXTS = (".py", ".md", ".yaml", ".yml", ".toml", ".json", ".bat", ".lock", ".txt", ".exe", ".ico", ".cfg")


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def main():
    files = tracked()
    dirs = set()
    for f in files:
        parts = PurePosixPath(f).parts
        for i in range(1, len(parts)):
            dirs.add("/".join(parts[:i]))
    corpus = {}
    for f in files:
        if f in GUIDES or f == "CHANGELOG.md" or f.endswith((".ico", ".exe")):
            continue
        try:
            corpus[f] = open(f, encoding="utf-8").read()
        except UnicodeDecodeError:
            pass
    subpkgs = sorted(d for d in dirs if d.startswith("src/ytmd/") and d.count("/") == 2)

    def path_ok(tok):
        t = tok.strip().rstrip("/").replace("\\", "/")
        t = re.sub(r"^\./", "", t)
        cands = [t, f"src/ytmd/{t}"] + [f"{d}/{t}" for d in subpkgs]
        if any(c in files or c in dirs for c in cands):
            return True
        return any(f.endswith("/" + t) for f in files) or any(d.endswith("/" + t) for d in dirs)

    failures, total = [], 0
    for g in GUIDES:
        text = open(g, encoding="utf-8").read()
        # fenced blocks are procedures; check only inline spans
        text_wo_fences = re.sub(r"```.*?```", "", text, flags=re.S)
        for ln_no, line in enumerate(text_wo_fences.splitlines(), 1):
            for tok in re.findall(r"`([^`]+)`", line):
                total += 1
                t = tok.strip()
                looks_path = ("/" in t or t.endswith(EXTS)) and " " not in t and "*" not in t \
                    and "<" not in t and not t.startswith(("http", "pip ", "--"))
                if looks_path:
                    if not path_ok(t):
                        failures.append((g, t, "path not tracked"))
                    continue
                # literal search; for call-like tokens also try the bare name
                probes = {t}
                m = re.match(r"^\.?([A-Za-z_][\w.]*)\s*\(", t)
                if m:
                    probes.add(m.group(1).split(".")[-1])
                probes.add(t.lstrip("."))
                if not any(any(p in body for body in corpus.values()) for p in probes):
                    failures.append((g, t, "not found in any tracked file"))
    seen = set()
    for g, t, why in failures:
        if (g, t) in seen:
            continue
        seen.add((g, t))
        print(f"{g}: `{t}` -> {why}")
    print(f"\n{len(seen)} unresolved of {total} inline code spans checked (duplicates collapsed).")


if __name__ == "__main__":
    main()
````

## `citations.py`

`§` citations and Markdown anchors, checked with GitHub's slug rules (`03` §3). A first version of the C6 guide check.

````python
"""Citations of the guides: every `§N` and every Markdown anchor in tracked files.

1. `§` citations, classified by what they point at:
   - AGENTS.md: "AGENTS.md §N" anywhere, or a bare "(§N)" inside AGENTS.md itself;
   - CLAUDE.md: "CLAUDE.md §N";
   - analysis: "0N §x", "NN_name.md §x" (cross-references inside .tasks/analysis);
   - other.
   Each AGENTS.md target N must be the number of an "## §N" heading.
2. Anchors: "<file>.md#fragment" in links or code spans, checked against the target's headings
   using GitHub's slug rules (lowercase; drop punctuation and symbols except '-' and '_'; spaces to
   '-'; a repeated slug gets -1, -2 ...).
Run from the repo root.
"""
import re
import subprocess
import unicodedata
from collections import Counter, defaultdict
from pathlib import PurePosixPath


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def slug(text):
    text = re.sub(r"`", "", text.strip().lower())
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in "-_" or ch == " ":
            kept.append(ch)
        elif cat[0] in "LNM":
            kept.append(ch)
        # P* and S* (punctuation, symbols) are dropped, e.g. '§', '—', '&', '.', '(', ')'
    return "".join(kept).replace(" ", "-")


def heading_ids(md_text):
    ids, counts = [], Counter()
    in_fence = False
    for line in md_text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        m = None if in_fence else re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            base = slug(m.group(2))
            n = counts[base]
            ids.append(base if n == 0 else f"{base}-{n}")
            counts[base] += 1
    return ids


def main():
    files = tracked()
    texts = {}
    for f in files:
        if f.endswith((".ico", ".exe")):
            continue
        try:
            texts[f] = open(f, encoding="utf-8").read()
        except UnicodeDecodeError:
            pass

    agents_sections = set(re.findall(r"^## §(\d+)\b", texts["AGENTS.md"], re.M))
    by_kind = defaultdict(list)
    for f, body in texts.items():
        for ln, line in enumerate(body.splitlines(), 1):
            for m in re.finditer(r"§\s?(\d+(?:\.\d+)*)", line):
                before = line[:m.start()]
                num = m.group(1)
                if re.search(r"AGENTS\.md`?\s*$", before) or (f == "AGENTS.md" and re.search(r"\($|[ (]$", before) and not re.search(r"\b0\d\s*$|\.md`?\s*$", before)):
                    kind = "AGENTS.md"
                elif re.search(r"CLAUDE\.md`?\s*$", before):
                    kind = "CLAUDE.md"
                elif f == "AGENTS.md" and before.rstrip().endswith("##"):
                    kind = "heading"
                elif re.search(r"(\b0\d|\d\d_[\w-]+\.md`?)\s*$", before) or f.startswith(".tasks/"):
                    kind = "analysis"
                else:
                    kind = "other"
                by_kind[kind].append((f, ln, num, line.strip()[:110]))

    print("== § citations by target")
    for kind in ("AGENTS.md", "CLAUDE.md", "heading", "analysis", "other"):
        rows = by_kind.get(kind, [])
        files_n = len({r[0] for r in rows})
        print(f"{kind:<10} {len(rows):>4} citations in {files_n} files")
    print("\n== every citation of AGENTS.md / CLAUDE.md sections (the interface)")
    for kind in ("AGENTS.md", "CLAUDE.md"):
        for f, ln, num, ctx in by_kind.get(kind, []):
            top = num.split(".")[0]
            ok = (top in agents_sections) if kind == "AGENTS.md" else False
            print(f"  {f}:{ln}  {kind} §{num}  {'OK' if ok else 'UNRESOLVED'}  | {ctx}")
    print("\n== 'other' § mentions (outside .tasks, not a guide citation)")
    for f, ln, num, ctx in by_kind.get("other", []):
        print(f"  {f}:{ln}  §{num} | {ctx}")
    print("\n== § citations from code, scripts, config (not .md)")
    for kind, rows in by_kind.items():
        for f, ln, num, ctx in rows:
            if not f.endswith(".md"):
                print(f"  {f}:{ln} [{kind}] §{num} | {ctx}")

    print("\n== anchors: <file>.md#fragment in tracked files")
    ids_cache = {}
    bad = 0
    total = 0
    for f, body in texts.items():
        for ln, line in enumerate(body.splitlines(), 1):
            for m in re.finditer(r"(?:\]\(|`|\s|^)((?:\.\./|\./)?[\w./-]*?\.md)#([^)\s`]+)", line):
                target, frag = m.group(1), m.group(2)
                base = PurePosixPath(f).parent
                cand = str(PurePosixPath(base, target)) if not target.startswith(("docs/", ".tasks/")) and f.endswith(".md") else target
                cand = str(PurePosixPath(*[p for p in PurePosixPath(cand).parts]))
                # normalise ../
                parts = []
                for p in PurePosixPath(cand).parts:
                    if p == "..":
                        parts.pop() if parts else None
                    elif p != ".":
                        parts.append(p)
                cand = "/".join(parts)
                if cand not in texts:
                    cand2 = target.lstrip("./")
                    cand = cand2 if cand2 in texts else cand
                total += 1
                if cand not in texts:
                    print(f"  {f}:{ln}  {target}#{frag}  TARGET FILE MISSING")
                    bad += 1
                    continue
                ids = ids_cache.setdefault(cand, heading_ids(texts[cand]))
                if frag not in ids:
                    print(f"  {f}:{ln}  {target}#{frag}  NO SUCH HEADING in {cand}")
                    bad += 1
    print(f"  {total} cross-file anchors checked, {bad} unresolved")

    print("\n== same-file anchors (](#frag)) in .md files")
    sbad = stotal = 0
    for f, body in texts.items():
        if not f.endswith(".md"):
            continue
        ids = heading_ids(body)
        for ln, line in enumerate(body.splitlines(), 1):
            for m in re.finditer(r"\]\(#([^)\s]+)\)", line):
                stotal += 1
                if m.group(1) not in ids:
                    sbad += 1
                    print(f"  {f}:{ln}  #{m.group(1)}  NO SUCH HEADING")
    print(f"  {stotal} same-file anchors checked, {sbad} unresolved")

    print("\n== AGENTS.md heading ids (what a link to a section would use)")
    for i in heading_ids(texts["AGENTS.md"]):
        if i[:1].isdigit():
            print(f"  #{i}")


if __name__ == "__main__":
    main()
````

## `inventory.py`

Lines, characters (code points), bytes, CJK, bullets, and where other tools' rule files would be. It reads the working tree; for blob sizes use `git show HEAD:<file>` as in `01_measurements.md` §9.

````python
"""Inventory of instruction-bearing files: lines, characters (code points), bytes, CJK, bullets.

Characters are len() of the UTF-8-decoded text (code points), NOT bytes: `wc -m` in some
shells counts bytes. Also reports which known rule-file locations of other tools exist.
Run from the repo root: python inventory.py
"""
import os
import re
import subprocess
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
CUR_SLUG = HOME / ".claude/projects/c--Users-admin-source-repos-youtube-media-downloader/memory"
OLD_SLUG = HOME / ".claude/projects/c--Users-admin-repo-youtube-media-downloader/memory"

OTHER_TOOLS = [
    ".github/copilot-instructions.md", ".github/instructions", ".cursorrules", ".cursor/rules",
    "GEMINI.md", ".gemini", ".windsurfrules", ".windsurf/rules", ".clinerules", "CONVENTIONS.md",
    ".aider.conf.yml", ".junie/guidelines.md", ".kiro/steering", ".devin/rules", ".codex",
    "AGENTS.override.md", ".agents", "CLAUDE.local.md", ".claude/CLAUDE.md", ".claude/rules",
    ".claude/skills", ".claude/commands", ".claude/agents", ".claude/hooks", ".claude/settings.local.json",
]


def is_cjk(ch):
    o = ord(ch)
    return (0x3000 <= o <= 0x30FF) or (0x3400 <= o <= 0x4DBF) or (0x4E00 <= o <= 0x9FFF) or \
        (0xF900 <= o <= 0xFAFF) or (0xFF00 <= o <= 0xFFEF) or (0xAC00 <= o <= 0xD7AF)


def stats(path):
    raw = Path(path).read_bytes()
    text = raw.decode("utf-8")
    lines = text.count("\n") + (0 if text.endswith("\n") or not text else 1)
    return {
        "lines": lines,
        "chars": len(text),
        "bytes": len(raw),
        "nonascii": sum(1 for c in text if ord(c) > 127),
        "cjk": sum(1 for c in text if is_cjk(c)),
        "bullets": len(re.findall(r"^\s*[-*] ", text, re.M)),
        "headings": len(re.findall(r"^#{1,6} ", text, re.M)),
    }


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def row(label, path, loads):
    s = stats(path)
    print(f"| {label} | {s['lines']} | {s['chars']:,} | {s['bytes']:,} | {s['nonascii']} | {s['cjk']} | "
          f"{s['bullets']} | {s['headings']} | {loads} |")
    return s


def main():
    files = tracked()
    print("| File | Lines | Chars | Bytes | Non-ASCII | CJK | Bullets | Headings | Loads |")
    print("|---|---|---|---|---|---|---|---|---|")
    launch = 0
    for f, loads in [("CLAUDE.md", "launch (project CLAUDE.md)"),
                     ("AGENTS.md", "launch, only via the user setting claude-md-and-agents-md")]:
        launch += row(f, f, loads)["chars"]
    for f in ["README.md", "CHANGELOG.md"] + sorted(p for p in files if p.startswith("docs/")):
        row(f, f, "never (read by choice)")
    tasks = sorted(p for p in files if p.startswith(".tasks/"))
    tchars = sum(stats(p)["chars"] for p in tasks)
    tlines = sum(stats(p)["lines"] for p in tasks)
    print(f"| .tasks/analysis/** ({len(tasks)} files) | {tlines} | {tchars:,} | - | - | - | - | - | never (read by choice) |")
    for f in [".claude/settings.json", ".github/workflows/ci.yml", ".github/scripts/ci_plan.py",
              ".pre-commit-config.yaml"]:
        row(f, f, "settings / tooling (not context)")
    print(f"\nRepo launch set (guide text only): {launch:,} chars")

    print("\n== user-level and memory")
    for label, p, loads in [
        ("~/.claude/settings.json", HOME / ".claude/settings.json", "settings (not context)"),
        ("~/.claude/CLAUDE.md", HOME / ".claude/CLAUDE.md", "launch if present"),
        ("memory (current slug)/MEMORY.md", CUR_SLUG / "MEMORY.md", "launch if present (first 200 lines / 25KB)"),
        ("memory (old slug)/MEMORY.md", OLD_SLUG / "MEMORY.md", "never: another project's slug"),
        ("memory (old slug)/refactor-plan-progress.md", OLD_SLUG / "refactor-plan-progress.md", "never"),
    ]:
        if p.exists():
            row(label, p, loads)
        else:
            print(f"| {label} | absent | | | | | | | {loads} |")

    print("\n== other tools' rule files and Claude Code project extras")
    for p in OTHER_TOOLS:
        print(f"  {'PRESENT' if Path(p).exists() else 'absent '}  {p}")


if __name__ == "__main__":
    main()
````

## `secrets_scan.py`

Secret-shaped lines and machine paths, by line number, never the value (`05` §4).

````python
"""Report secret-shaped lines in agent configuration and memory files: FILE:LINE + pattern name.

Never prints the matched value. Also flags machine-specific absolute paths in committed config.
Usage: python secrets_scan.py <file> [<file> ...]
"""
import re
import sys

PATTERNS = {
    "github token": r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}",
    "openai/anthropic-style key": r"\bsk-(ant-)?[A-Za-z0-9_-]{16,}",
    "aws access key": r"\bAKIA[0-9A-Z]{16}\b",
    "slack token": r"\bxox[baprs]-[A-Za-z0-9-]{10,}",
    "bearer/authorization": r"(?i)\b(bearer|authorization)\b\s*[:=]?\s*[A-Za-z0-9._-]{16,}",
    "password/secret/token assignment": r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\b\s*[\"']?\s*[:=]\s*[\"']?[^\s\"',}]{6,}",
    "long hex/base64 blob": r"\b[A-Fa-f0-9]{40,}\b|\b[A-Za-z0-9+/]{48,}={0,2}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "absolute user path": r"(?i)(//c/Users/|c:[\\/]+Users[\\/]+|/home/[a-z])",
}


def main(paths):
    for p in paths:
        try:
            lines = open(p, encoding="utf-8").read().splitlines()
        except OSError as e:
            print(f"{p}: cannot read ({e.__class__.__name__})")
            continue
        hits = 0
        for n, line in enumerate(lines, 1):
            for name, pat in PATTERNS.items():
                if re.search(pat, line):
                    print(f"{p}:{n}: {name}")
                    hits += 1
        if not hits:
            print(f"{p}: no secret-shaped lines")


if __name__ == "__main__":
    main(sys.argv[1:])
````
