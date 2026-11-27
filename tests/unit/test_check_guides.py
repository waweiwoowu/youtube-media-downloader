"""Tests for scripts/check_guides.py, the guide check (section citations, links, area-guide sizes).

The script lives outside the package, so it is loaded by path. Every test builds its own small
set of files, in memory or as a throwaway git checkout under `tmp_path`, and never reads the
repo's own Markdown: a docs-only change must not need pytest (`TEST_INPUTS` in ci_plan.py lists
only the script).
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_guides.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("check_guides", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


cg = _load_script()

AGENTS = "# Guide\n\n## §1 — One\n\n## §3 — Three & more\n"


def run_checker(texts: dict[str, str], other_files: tuple[str, ...] = ()):
    """Check `texts` as the tracked files (plus `other_files`, tracked but not read)."""
    checker = cg.Checker(texts, [*texts, *other_files])
    checker.run()
    return checker


def failures(texts: dict[str, str], other_files: tuple[str, ...] = ()) -> list[str]:
    return run_checker(texts, other_files).report.failures


# slug / anchors -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "heading,expected",
    [
        ("§10 — Tooling & CI", "10--tooling--ci"),
        ("Step 7: what wasn't verified, and what was seen", "step-7-what-wasnt-verified-and-what-was-seen"),
        ("See [the docs](x.md) now", "see-the-docs-now"),
        ("A <code>tag</code> here", "a-tag-here"),
        ("snake_case and kebab-case", "snake_case-and-kebab-case"),
        ("Café 日本", "café-日本"),
        ("  Trimmed  ", "trimmed"),
    ],
)
def test_slug_follows_github_rules(heading, expected):
    assert cg.slug(heading) == expected


def test_anchors_number_duplicates_and_read_html_ids():
    text = (
        "# Notes\n"
        "## Notes\n"
        "### Notes ###\n"
        '<a id="custom"></a>\n'
        "<a name='legacy'></a>\n"
    )
    assert cg.anchors(text) == {"notes", "notes-1", "notes-2", "custom", "legacy"}


def test_anchors_skip_headings_inside_fences():
    text = "# Real\n```\n# Not a heading\n```\n~~~\n## Also not\n~~~\n## After\n"
    assert cg.anchors(text) == {"real", "after"}


# resolve / history_lines --------------------------------------------------------------------


@pytest.mark.parametrize(
    "source,target,expected",
    [
        ("docs/a.md", "b.md", "docs/b.md"),
        ("docs/a.md", "../b.md", "b.md"),
        ("docs/a.md", "./c/../d.md", "docs/d.md"),
        ("a.md", "docs/", "docs"),
        ("a.md", "../outside.md", None),
        ("docs/a.md", "../../outside.md", None),
    ],
)
def test_resolve_joins_onto_the_source_folder(source, target, expected):
    assert cg.resolve(source, target) == expected


def test_history_lines_marks_dated_folders_and_released_changelog_sections():
    text = "a\nb"
    assert cg.history_lines(".tasks/analysis/20260101_x/00_overview.md", text) == [True, True]
    assert cg.history_lines(".tasks/analysis/README.md", text) == [False, False]
    assert cg.history_lines("docs/a.md", text) == [False, False]

    changelog = "# Changelog\n## [Unreleased]\nnew\n## [0.1.0] - 2026-01-01\nold"
    assert cg.history_lines("CHANGELOG.md", changelog) == [False, False, False, True, True]


# 1. section citations -----------------------------------------------------------------------


def test_citation_of_an_existing_section_passes():
    checker = run_checker({"AGENTS.md": AGENTS, "docs/a.md": "See `AGENTS.md` §3 and AGENTS.md §1.\n"})
    assert checker.report.failures == []
    assert checker.counts["citations"] == 2


def test_citation_of_a_missing_section_fails():
    found = failures({"AGENTS.md": AGENTS, "src/x.py": "# rule: AGENTS.md §9\n"})
    assert found == ["src/x.py:1  AGENTS.md §9: no '## §9' heading"]


def test_claude_md_citation_needs_a_claude_md_section():
    # The check reads this file too, and the repo's CLAUDE.md has no section 1: spell the
    # section sign as an escape, so the source holds no citation for it to fail on.
    found = failures(
        {"AGENTS.md": AGENTS, "CLAUDE.md": "# Claude\n", "docs/a.md": "`CLAUDE.md` \u00a71\n"}
    )
    assert found == ["docs/a.md:1  CLAUDE.md \u00a71: no '## \u00a71' heading"]


def test_bare_section_counts_in_agents_md_and_area_guides_only():
    texts = {
        "AGENTS.md": AGENTS + "\nSee §2.\n",
        ".claude/rules/gui.md": "See §4.\n",
        "docs/a.md": "Elsewhere a bare §7 is not a guide citation.\n",
    }
    assert sorted(failures(texts)) == [
        ".claude/rules/gui.md:1  AGENTS.md §4: no '## §4' heading",
        "AGENTS.md:7  AGENTS.md §2: no '## §2' heading",
    ]


def test_bare_section_skips_headings_guide_citations_and_analysis_notes():
    text = AGENTS + "\nSee `AGENTS.md` §1, and `03` §8 of the analysis.\n"
    checker = run_checker({"AGENTS.md": text})
    assert checker.report.failures == []
    assert checker.counts["citations"] == 1  # the guide citation, not counted twice


def test_citation_in_history_is_a_note_not_a_failure():
    checker = run_checker({"AGENTS.md": AGENTS, ".tasks/analysis/20260101_x/a.md": "AGENTS.md §12\n"})
    assert checker.report.failures == []
    assert checker.report.notes == [
        ".tasks/analysis/20260101_x/a.md:1  AGENTS.md §12: no '## §12' heading"
    ]


# 2. links and anchors -----------------------------------------------------------------------


def test_links_to_tracked_files_folders_and_headings_pass():
    texts = {
        "docs/a.md": (
            "# Top\n"
            "[file](b.md) [up](../README.md) [heading](b.md#second-part) [self](#top)\n"
            "[folder](../src/) ![image](img/logo.png) [code line](../src/x.py#L10)\n"
            "[spaced](my%20notes.md)\n"
        ),
        "docs/b.md": "# B\n## Second part\n",
        "docs/my notes.md": "# Notes\n",
        "README.md": "# Readme\n",
    }
    checker = run_checker(texts, ("src/x.py", "docs/img/logo.png"))
    assert checker.report.failures == []
    assert checker.counts["links"] == 8


def test_link_to_an_untracked_file_fails():
    found = failures({"docs/a.md": "intro\n[gone](missing.md)\n"})
    assert found == ["docs/a.md:2  link missing.md: no tracked file or folder"]


def test_link_that_leaves_the_repo_fails():
    found = failures({"a.md": "[out](../elsewhere.md)\n"})
    assert found == ["a.md:1  link ../elsewhere.md: no tracked file or folder"]


def test_link_to_a_missing_heading_fails():
    texts = {"docs/a.md": "[x](b.md#nope) [y](#also-nope)\n", "docs/b.md": "# B\n"}
    assert failures(texts) == [
        "docs/a.md:1  b.md#nope: no such heading in docs/b.md",
        "docs/a.md:1  #also-nope: no such heading in docs/a.md",
    ]


def test_reference_style_link_is_checked():
    found = failures({"a.md": "See [the guide][g].\n\n[g]: missing.md\n"})
    assert found == ["a.md:3  link missing.md: no tracked file or folder"]


def test_urls_code_spans_and_fences_are_not_links():
    text = (
        "[web](https://example.com/missing.md) [mail](mailto:a@b.c) [proto](//cdn/x.md)\n"
        "`[not a link](missing.md)`\n"
        "```\n[inside a fence](missing.md)\n```\n"
    )
    checker = run_checker({"a.md": text})
    assert checker.report.failures == []
    assert checker.counts["links"] == 0


def test_links_are_checked_in_markdown_files_only():
    assert failures({"src/x.py": "# [link](missing.md)\n"}) == []


def test_code_span_anchor_resolves_from_the_repo_root_then_the_source_folder():
    texts = {
        "docs/a.md": "`docs/b.md#part` and `b.md#part` and `docs/b.md#nope`\n",
        "docs/b.md": "# B\n## Part\n",
    }
    checker = run_checker(texts)
    assert checker.report.failures == ["docs/a.md:1  docs/b.md#nope: no such heading in docs/b.md"]
    assert checker.counts["links"] == 3


def test_code_span_anchor_to_an_untracked_file_fails():
    found = failures({"a.md": "Read `docs/gone.md#intro`.\n"})
    assert found == ["a.md:1  `docs/gone.md#intro`: no tracked file"]


def test_broken_links_in_history_are_notes():
    texts = {
        ".tasks/analysis/20260101_x/a.md": "[old](removed.md)\n",
        "CHANGELOG.md": (
            "# Changelog\n## [Unreleased]\n[new](missing.md)\n## [0.1.0]\n[old](missing.md)\n"
        ),
    }
    checker = run_checker(texts)
    assert checker.report.failures == ["CHANGELOG.md:3  link missing.md: no tracked file or folder"]
    assert sorted(checker.report.notes) == [
        ".tasks/analysis/20260101_x/a.md:1  link removed.md: no tracked file or folder",
        "CHANGELOG.md:5  link missing.md: no tracked file or folder",
    ]


# 3. sizes -----------------------------------------------------------------------------------


def test_area_guide_under_the_limit_passes_and_at_the_limit_fails():
    texts = {
        ".claude/rules/small.md": "x" * (cg.AREA_GUIDE_LIMIT - 1),
        ".claude/rules/big.md": "x" * cg.AREA_GUIDE_LIMIT,
        ".claude/rules/notes.txt": "x" * cg.AREA_GUIDE_LIMIT,  # not a Markdown guide
    }
    checker = cg.Checker(texts, list(texts))
    guides, _ = checker.check_sizes()
    assert guides == [
        (".claude/rules/big.md", cg.AREA_GUIDE_LIMIT),
        (".claude/rules/small.md", cg.AREA_GUIDE_LIMIT - 1),
    ]
    assert checker.report.failures == [
        ".claude/rules/big.md  30,000 characters: an area guide must stay under 30,000"
    ]


def test_launch_set_is_reported_not_failed():
    texts = {"AGENTS.md": "a" * cg.LAUNCH_BUDGET, "CLAUDE.md": "c" * 10}
    checker = cg.Checker(texts, list(texts))
    _, launch = checker.check_sizes()
    assert launch == cg.LAUNCH_BUDGET + 10
    assert checker.report.failures == []


# reading a checkout, and main() -------------------------------------------------------------


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    """A throwaway git checkout; returns a function that writes and stages files in it."""
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):  # e.g. set when run from a hook
        monkeypatch.delenv(var, raising=False)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)

    def add(files: dict[str, bytes | str]) -> Path:
        for name, content in files.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = content.encode("utf-8") if isinstance(content, str) else content
            path.write_bytes(data)
        subprocess.run(
            ["git", "-C", str(tmp_path), "-c", "core.autocrlf=false", "add", "--", *files],
            check=True,
        )
        return tmp_path

    return add


def test_read_texts_normalizes_crlf_and_skips_binary_and_non_utf8(checkout):
    root = checkout({
        "a.md": b"# A\r\nline\r\n",
        "logo.png": b"\x89PNG\x00\x01",
        "latin1.txt": "café".encode("latin-1"),
    })
    files = cg.tracked_files(root)
    assert sorted(files) == ["a.md", "latin1.txt", "logo.png"]
    (root / "latin1.txt").unlink()  # tracked but deleted in the working tree: skipped too
    assert cg.read_texts(root, files) == {"a.md": "# A\nline\n"}


def test_main_passes_a_clean_checkout(checkout, capsys):
    root = checkout({
        "AGENTS.md": AGENTS,
        "CLAUDE.md": "@AGENTS.md\n",
        "docs/a.md": "# A\nSee `AGENTS.md` §1 and [B](b.md#part).\n",
        "docs/b.md": "# B\n## Part\n",
        ".claude/rules/gui.md": "# gui\nSee §3.\n",
    })
    assert cg.main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "FAIL" not in out
    assert "area guides (limit 30,000 characters each): gui.md 14" in out
    assert "under (reported, not failed)" in out
    assert out.rstrip().endswith(
        "checked 5 files: 2 section citations, 1 links and anchors; 0 failures, 0 notes"
    )


def test_main_fails_and_lists_each_failure(checkout, capsys):
    root = checkout({
        "AGENTS.md": AGENTS,
        "docs/a.md": "See AGENTS.md §5.\n[gone](missing.md)\n",
    })
    assert cg.main(["--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert "FAIL  docs/a.md:1  AGENTS.md §5: no '## §5' heading" in out
    assert "FAIL  docs/a.md:2  link missing.md: no tracked file or folder" in out
    assert "2 failures, 0 notes" in out


def test_main_counts_history_notes_and_lists_them_with_verbose(checkout, capsys):
    root = checkout({".tasks/analysis/20260101_x/a.md": "[old](removed.md)\n[older](gone.md)\n"})
    assert cg.main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "note  .tasks/analysis/20260101_x/a.md: 2 unresolved in history, not failed" in out

    assert cg.main(["--root", str(root), "--verbose"]) == 0
    out = capsys.readouterr().out
    assert (
        "note  .tasks/analysis/20260101_x/a.md:1  link removed.md: no tracked file or folder"
        "  (history: listed, not failed)"
    ) in out


def test_main_returns_2_outside_a_checkout(tmp_path, monkeypatch, capsys):
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))  # no repo above it either
    assert cg.main(["--root", str(tmp_path)]) == 2
    assert "is not a git checkout" in capsys.readouterr().err
