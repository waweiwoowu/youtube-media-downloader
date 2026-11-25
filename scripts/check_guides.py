#!/usr/bin/env python3
"""Guide check: section citations, relative links and anchors, and area-guide sizes.

Reads the tracked files of a checkout (``git ls-files``) and checks that:

1. every ``AGENTS.md §N`` or ``CLAUDE.md §N`` citation, in any tracked text file, names an
   ``## §N`` heading of that guide. A bare ``§N`` inside ``AGENTS.md`` or ``.claude/rules/`` counts
   as an ``AGENTS.md`` citation;
2. every relative Markdown link (inline, image or reference-style) in a tracked ``.md`` file, and
   every code span of the form ``path.md#fragment``, points at a tracked file or directory, and
   its ``#fragment`` at a heading of the target (GitHub's slug rules);
3. every area guide (``.claude/rules/*.md``) is under 30,000 characters.

History isn't failed: a problem in a dated design folder (``.tasks/analysis/YYYYMMDD_*/``) or in a
released section of ``CHANGELOG.md`` is listed as a note. The launch set (``CLAUDE.md`` +
``AGENTS.md``, which load in every session) is reported against its budget, not failed.

Standard library only. Exits 0 when nothing fails, 1 on a failure, 2 if the root isn't a git
checkout. Design: ``.tasks/analysis/20261124_agent-guides-and-git-grant/`` (decision D10).

    python scripts/check_guides.py
    python scripts/check_guides.py --verbose                  # list every note, not counts
    python scripts/check_guides.py --root path/to/checkout
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

AREA_GUIDE_LIMIT = 30_000  # characters, per area guide (D10)
LAUNCH_SET = ("CLAUDE.md", "AGENTS.md")
LAUNCH_BUDGET = 12_500  # characters (D1); reported, not failed
GUIDES = ("AGENTS.md", "CLAUDE.md")

HISTORY_DIR = re.compile(r"^\.tasks/analysis/\d{8}_[^/]+/")
FENCE = re.compile(r"^\s{0,3}(```|~~~)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"""<a\s[^>]*\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.I)
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
INLINE_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)")
REF_LINK = re.compile(r"^\s{0,3}\[[^\]]+\]:\s+<?(\S+?)>?(?:\s|$)")
SPAN_ANCHOR = re.compile(r"^((?:\.{1,2}/)*[\w./-]+\.md)#([^\s#]+)$")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^//")
GUIDE_CITATION = re.compile(r"`?\b(AGENTS|CLAUDE)\.md`?\s*§\s?(\d+)")
BARE_SECTION = re.compile(r"(?<![\w.`§])§\s?(\d+)")


class Report:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.notes: list[str] = []

    def add(self, history: bool, where: str, message: str) -> None:
        (self.notes if history else self.failures).append(f"{where}  {message}")


def tracked_files(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True
    ).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def read_texts(root: Path, files: list[str]) -> dict[str, str]:
    texts = {}
    for name in files:
        try:
            raw = (root / name).read_bytes()
        except OSError:  # tracked but deleted in the working tree
            continue
        if b"\0" in raw:
            continue
        try:
            texts[name] = raw.decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError:
            continue
    return texts


def slug(text: str) -> str:
    """GitHub's heading id: lowercase, punctuation and symbols dropped, spaces to hyphens."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # a link in a heading keeps its text
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    kept = [
        ch
        for ch in text
        if ch in "-_ " or unicodedata.category(ch)[0] in "LNM"
    ]
    return "".join(kept).replace(" ", "-")


def anchors(text: str) -> set[str]:
    ids: set[str] = set()
    counts: Counter[str] = Counter()
    in_fence = False
    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        ids.update(HTML_ANCHOR.findall(line))
        m = HEADING.match(line)
        if m:
            base = slug(m.group(1))
            n = counts[base]
            ids.add(base if n == 0 else f"{base}-{n}")
            counts[base] += 1
    return ids


def resolve(source: str, target: str) -> str | None:
    """Join a relative link target onto its source file's folder; None if it leaves the repo."""
    parts: list[str] = []
    for part in PurePosixPath(PurePosixPath(source).parent, target).parts:
        if part == "..":
            if not parts:
                return None
            parts.pop()
        elif part not in (".", ""):
            parts.append(part)
    return "/".join(parts)


def history_lines(name: str, text: str) -> list[bool]:
    """Per line: is it history (a dated design folder, or a released CHANGELOG section)?"""
    lines = text.split("\n")
    if HISTORY_DIR.match(name):
        return [True] * len(lines)
    if name != "CHANGELOG.md":
        return [False] * len(lines)
    flags, released = [], False
    for line in lines:
        if line.startswith("## ["):
            released = not line.startswith("## [Unreleased]")
        flags.append(released)
    return flags


class Checker:
    def __init__(self, texts: dict[str, str], files: list[str]) -> None:
        self.texts = texts
        self.files = set(files)
        self.dirs = {str(p) for f in files for p in PurePosixPath(f).parents if str(p) != "."}
        self.report = Report()
        self.sections = {
            g: set(re.findall(r"^## §(\d+)\b", texts.get(g, ""), re.M)) for g in GUIDES
        }
        self._anchors: dict[str, set[str]] = {}
        self.counts = Counter[str]()

    def anchors_of(self, name: str) -> set[str]:
        if name not in self._anchors:
            self._anchors[name] = anchors(self.texts.get(name, ""))
        return self._anchors[name]

    # 1. section citations -------------------------------------------------------------------
    def check_citations(self, name: str, text: str, history: list[bool]) -> None:
        bare_is_agents = name == "AGENTS.md" or name.startswith(".claude/rules/")
        for ln, line in enumerate(text.split("\n"), 1):
            for m in GUIDE_CITATION.finditer(line):
                self._cite(name, ln, history[ln - 1], f"{m.group(1)}.md", m.group(2))
            if not bare_is_agents:
                continue
            for m in BARE_SECTION.finditer(line):
                before = line[: m.start()]
                if re.search(r"(\.md`?|\b\d\d`?)\s*$", before) or before.rstrip().endswith("#"):
                    continue  # a guide citation counted above, an analysis note, or a heading
                self._cite(name, ln, history[ln - 1], "AGENTS.md", m.group(1))

    def _cite(self, name: str, ln: int, history: bool, guide: str, number: str) -> None:
        self.counts["citations"] += 1
        if number not in self.sections[guide]:
            self.report.add(history, f"{name}:{ln}", f"{guide} §{number}: no '## §{number}' heading")

    # 2. links and anchors -------------------------------------------------------------------
    def check_links(self, name: str, text: str, history: list[bool]) -> None:
        in_fence = False
        for ln, line in enumerate(text.split("\n"), 1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            where, hist = f"{name}:{ln}", history[ln - 1]
            spans = [m.group(2).strip() for m in CODE_SPAN.finditer(line)]
            bare = CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line)
            targets = [m.group(1) for m in INLINE_LINK.finditer(bare)]
            ref = REF_LINK.match(bare)
            if ref:
                targets.append(ref.group(1))
            for target in targets:
                self._link(name, where, hist, target)
            for span in spans:
                m = SPAN_ANCHOR.match(span)
                if m:
                    self._span(name, where, hist, m.group(1), m.group(2))

    def _link(self, name: str, where: str, history: bool, target: str) -> None:
        if SCHEME.match(target):
            return  # a URL, mailto:, ...
        path, _, fragment = target.partition("#")
        path, fragment = unquote(path), unquote(fragment)
        self.counts["links"] += 1
        if not path:
            dest: str | None = name
        else:
            dest = resolve(name, path)
            if dest is None or (dest not in self.files and dest not in self.dirs):
                self.report.add(history, where, f"link {target}: no tracked file or folder")
                return
        self._fragment(where, history, target, dest, fragment)

    def _span(self, name: str, where: str, history: bool, path: str, fragment: str) -> None:
        self.counts["links"] += 1
        dest = path if path in self.files else resolve(name, path)
        if dest not in self.files:
            self.report.add(history, where, f"`{path}#{fragment}`: no tracked file")
            return
        self._fragment(where, history, f"{path}#{fragment}", dest, fragment)

    def _fragment(self, where: str, history: bool, shown: str, dest: str | None, fragment: str) -> None:
        if not fragment or dest is None or not dest.endswith(".md"):
            return  # no fragment, or a code file's line anchor: GitHub's, not a heading
        if fragment not in self.anchors_of(dest):
            self.report.add(history, where, f"{shown}: no such heading in {dest}")

    # 3. sizes -------------------------------------------------------------------------------
    def check_sizes(self) -> tuple[list[tuple[str, int]], int]:
        guides = sorted(
            (f, len(t)) for f, t in self.texts.items()
            if f.startswith(".claude/rules/") and f.endswith(".md")
        )
        for name, size in guides:
            if size >= AREA_GUIDE_LIMIT:
                self.report.add(
                    False, name, f"{size:,} characters: an area guide must stay under "
                    f"{AREA_GUIDE_LIMIT:,}"
                )
        launch = sum(len(self.texts.get(f, "")) for f in LAUNCH_SET)
        return guides, launch

    def run(self) -> tuple[list[tuple[str, int]], int]:
        for name, text in self.texts.items():
            history = history_lines(name, text)
            self.check_citations(name, text, history)
            if name.endswith(".md"):
                self.check_links(name, text, history)
        return self.check_sizes()


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="the checkout to check (default: this script's repository)")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="list each unresolved citation or link in history, not just a count")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # "§" on a console whose code page lacks it
        sys.stdout.reconfigure(errors="replace")
    root = args.root.resolve()
    try:
        files = tracked_files(root)
    except (OSError, subprocess.CalledProcessError):
        print(f"check_guides: {root} is not a git checkout", file=sys.stderr)
        return 2

    checker = Checker(read_texts(root, files), files)
    guides, launch = checker.run()
    report = checker.report

    for line in report.failures:
        print(f"FAIL  {line}")
    if args.verbose:
        for line in report.notes:
            print(f"note  {line}  (history: listed, not failed)")
    else:
        per_file = Counter(line.split(":", 1)[0] for line in report.notes)
        for name, n in sorted(per_file.items()):
            print(f"note  {name}: {n} unresolved in history, not failed (--verbose lists them)")
    sizes = ", ".join(f"{PurePosixPath(n).name} {s:,}" for n, s in guides) or "none"
    print(f"area guides (limit {AREA_GUIDE_LIMIT:,} characters each): {sizes}")
    over = launch - LAUNCH_BUDGET
    budget = f"{over:,} over" if over > 0 else f"{-over:,} under"
    print(f"launch set ({' + '.join(LAUNCH_SET)}): {launch:,} characters; "
          f"budget {LAUNCH_BUDGET:,}, {budget} (reported, not failed)")
    print(f"checked {len(checker.texts)} files: {checker.counts['citations']} section citations, "
          f"{checker.counts['links']} links and anchors; "
          f"{_plural(len(report.failures), 'failure')}, {_plural(len(report.notes), 'note')}")
    return 1 if report.failures else 0


if __name__ == "__main__":
    sys.exit(main())
