#!/usr/bin/env python3
"""CI planner: decide, from the changed files, what the `check` job in ci.yml must run.

It is the first step of that job and runs on the runner's preinstalled ``python3`` before anything
is installed, so it uses the standard library only (and must stay valid on Python 3.11+).

Locally it is a dry run that prints the plan:

    python .github/scripts/ci_plan.py --base origin/main --head HEAD
    python .github/scripts/ci_plan.py --event push --base HEAD~1 --head HEAD
    python .github/scripts/ci_plan.py --files src/ytmd/cli.py docs/usage.md
    python .github/scripts/ci_plan.py --event workflow_dispatch

Rules
-----
* **Fail open.** No diff, a git error, a file no rule below classifies, or any crash means "run
  everything". A planner bug may cost a billed minute; it must never skip a check. ci.yml gates its
  steps on ``!= 'false'`` / ``!= 'none'``, so even missing outputs mean "run".
* **A manual run (workflow_dispatch) and a tag push always run everything**, on the full Python
  range (``PYTHONS_FULL`` in ci.yml). Pull requests and pushes to main use ``PYTHONS_CHECK`` (the
  oldest and newest supported).
* **Each changed file is classified by the first matching rule in RULES** and costs:

    full      toolchain and build inputs   ruff over every file + mypy + pytest
    src       src/**                        ruff on the changed files + mypy + pytest
    tests     tests/** and TEST_INPUTS      ruff on the changed files + pytest
    lint      other Python files            ruff on the changed files
    lint-all  what ruff sees or how files   ruff over every file
              read at checkout (.gitignore,
              .gitattributes, ruff.toml)
    none      docs, and files no check      nothing
              reads (.bat, .ico, ...)

  A partial ruff run lints only the changed Python files that still exist, with ``--force-exclude``
  so ruff's own excludes and .gitignore still apply. mypy (``mypy src``, cross-module) and pytest
  (the whole offline suite takes seconds) never run partially.
* **After a merge, skip what the PR already verified.** On a push to a branch, if a successful PR
  run already uploaded the ``verified-tree-<tree hash>`` artifact for this exact tree (from this
  repository, not a fork), the plan is "nothing". On any API error, it runs. Why that is safe:
  the "Record the verified tree" steps in ci.yml.
* **Single component.** The package is one component, so there is no dependency graph to walk.
  The cross-file coupling that matters is a test reading a file outside ``src/`` and ``tests/``:
  register such a file in TEST_INPUTS, or a change to it alone won't run pytest. Today those are
  ``scripts/check_guides.py`` and ``scripts/fetch_ffmpeg.py``, which their tests in
  ``tests/unit/`` load by path. The only
  non-Python file the tests read is ``src/ytmd/resilience/clients.yaml``, already under ``src/``.

ci.yml's workflow-level ``paths`` filter skips a run entirely for docs and files no check reads.
Never negate a path there that a check reads; the ``none`` rules below are the reference list.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
import urllib.request
from dataclasses import dataclass, field

FULL, SRC, TESTS, LINT, LINT_ALL, NONE = "full", "src", "tests", "lint", "lint-all", "none"

MARKER_PREFIX = "verified-tree-"
ZERO_SHA = "0" * 40
PYTHON_SUFFIXES = (".py", ".pyi", ".ipynb")  # what ruff lints

# Files outside src/ and tests/ that a test reads (fixtures, docs a test parses, ...). A change to
# one of them runs pytest. Add the pattern here when you write such a test, and if it is a doc
# pattern, re-include it in ci.yml's `paths` filter too (`**/*.py` already is).
TEST_INPUTS: tuple[str, ...] = (
    "scripts/check_guides.py",  # tests/unit/test_check_guides.py
    "scripts/fetch_ffmpeg.py",  # tests/unit/test_fetch_ffmpeg.py
)

# (fnmatch pattern, kind, why). First match wins. `*` also matches `/`, so `docs/*` is the whole
# docs tree and `*.md` is every Markdown file in the repo.
RULES: tuple[tuple[str, str, str], ...] = (
    # Docs-looking files the package build reads: hatchling puts them into the metadata.
    ("README.md", FULL, "package readme (pyproject `readme`), read by the build"),
    ("LICEN[CS]E*", FULL, "license file, bundled by the build"),
    ("COPYING*", FULL, "license file, bundled by the build"),
    ("NOTICE*", FULL, "license file, bundled by the build"),
    ("AUTHORS*", FULL, "license file, bundled by the build"),
    *((pattern, TESTS, "read by a test (TEST_INPUTS)") for pattern in TEST_INPUTS),
    ("src/*", SRC, "package source / package data"),
    ("tests/*", TESTS, "test suite"),
    # Toolchain: everything.
    ("pyproject.toml", FULL, "manifest, dependencies and tool config"),
    ("requirements*", FULL, "dependency lock"),
    ("setup.cfg", FULL, "tool config"),
    ("setup.py", FULL, "build config"),
    ("mypy.ini", FULL, "mypy config"),
    (".mypy.ini", FULL, "mypy config"),
    ("pytest.ini", FULL, "pytest config"),
    ("tox.ini", FULL, "tool config"),
    ("conftest.py", FULL, "root pytest config"),
    (".github/workflows/*", FULL, "CI workflow"),
    (".github/scripts/*", FULL, "CI script"),
    (".github/actions/*", FULL, "CI action"),
    # What ruff sees, or how files read after checkout: ruff over every file.
    ("ruff.toml", LINT_ALL, "ruff config"),
    (".ruff.toml", LINT_ALL, "ruff config"),
    (".gitignore", LINT_ALL, "ruff skips gitignored paths"),
    ("*/.gitignore", LINT_ALL, "ruff skips gitignored paths"),
    (".gitattributes", LINT_ALL, "changes line endings at checkout"),
    (".editorconfig", LINT_ALL, "editor whitespace rules"),
    # Any other Python file (scripts/, ...): `ruff check .` lints it; mypy only checks src/ and
    # no test imports it.
    *((f"*{suffix}", LINT, "Python file outside src/ and tests/") for suffix in PYTHON_SUFFIXES),
    # Docs: nothing.
    ("docs/*", NONE, "docs"),
    (".tasks/*", NONE, "analysis notes"),
    ("*.md", NONE, "Markdown"),
    # Files no check reads: nothing.
    ("*.bat", NONE, "Windows shim (not run in CI)"),
    ("*.ico", NONE, "app icon, read by the GUI window"),
    (".claude/*", NONE, "Claude Code settings"),
    (".pre-commit-config.yaml", NONE, "pre-commit config (CI runs the tools directly)"),
    (".github/dependabot.yml", NONE, "Dependabot config"),
)


@dataclass
class Plan:
    lint: str = "all"  # all | changed | none
    lint_files: list[str] = field(default_factory=list)
    types: bool = True
    tests: bool = True
    python_set: str = "check"  # check | full
    marker: bool = True  # a PR run records the verified tree when it passes
    notes: list[str] = field(default_factory=list)

    @property
    def install(self) -> bool:
        return self.lint != "none" or self.types or self.tests

    @classmethod
    def everything(cls, note: str, python_set: str = "check") -> Plan:
        return cls(python_set=python_set, notes=[note])

    @classmethod
    def nothing(cls, note: str) -> Plan:
        return cls(lint="none", types=False, tests=False, marker=False, notes=[note])


def log(message: str) -> None:
    print(message, file=sys.stderr)


def warn(message: str) -> None:
    # A workflow-command annotation in CI; plain text locally.
    prefix = "::warning title=ci_plan::" if os.environ.get("GITHUB_ACTIONS") == "true" else "warning: "
    log(prefix + message)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def classify(path: str) -> tuple[str, str]:
    for pattern, kind, why in RULES:
        if fnmatch.fnmatchcase(path, pattern):
            return kind, why
    return FULL, "no rule classifies it: fail open"


def changed_files(base: str, head: str) -> list[tuple[str, str]] | None:
    """(status, path) pairs between two commits, or None if git can't diff them."""
    try:
        out = git("diff", "--name-status", "--no-renames", "-z", base, head)
    except (subprocess.CalledProcessError, OSError) as exc:
        detail = getattr(exc, "stderr", "") or exc
        warn(f"git diff {base} {head} failed: {str(detail).strip()}")
        return None
    fields = out.split("\0")
    return [(fields[i], fields[i + 1]) for i in range(0, len(fields) - 1, 2)]


def plan_for_files(files: list[tuple[str, str]]) -> Plan:
    if not files:
        return Plan.everything("empty diff: nothing to narrow, fail open")
    kinds: set[str] = set()
    notes: list[str] = []
    lintable: list[str] = []
    for status, path in files:
        kind, why = classify(path)
        kinds.add(kind)
        notes.append(f"{kind:<8} {status} {path}  ({why})")
        if status != "D" and path.endswith(PYTHON_SUFFIXES) and kind != NONE:
            lintable.append(path)

    if FULL in kinds or LINT_ALL in kinds:
        lint = "all"
    elif lintable:
        lint = "changed"
    else:
        lint = "none"
    plan = Plan(
        lint=lint,
        lint_files=lintable if lint == "changed" else [],
        types=bool(kinds & {FULL, SRC}),
        tests=bool(kinds & {FULL, SRC, TESTS}),
        notes=notes,
    )
    plan.marker = plan.install
    return plan


def tree_already_verified(tree: str) -> bool:
    """True if a non-expired verified-tree artifact for `tree` exists from this repository."""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    if not (token and repo):
        warn("no GH_TOKEN/GITHUB_REPOSITORY: can't look up the verified-tree marker, running")
        return False
    url = f"{api}/repos/{repo}/actions/artifacts?name={MARKER_PREFIX}{tree}&per_page=20"
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.load(response)
        hits = []
        for artifact in data["artifacts"]:
            run = artifact.get("workflow_run") or {}
            head_repo, repo_id = run.get("head_repository_id"), run.get("repository_id")
            if not artifact.get("expired") and head_repo is not None and head_repo == repo_id:
                hits.append(run.get("id"))
    except Exception as exc:  # any failure (network, HTTP, JSON shape) means "run"
        warn(f"verified-tree lookup failed ({exc!r}): running")
        return False
    if hits:
        log(f"Tree {tree} already passed verify on its PR (run {hits[0]}) - skipping.")
    return bool(hits)


def push_before_sha() -> str | None:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh).get("before")
    except (OSError, ValueError):
        return None


def build_plan(args: argparse.Namespace) -> Plan:
    in_ci = os.environ.get("GITHUB_ACTIONS") == "true"
    event, ref, head = args.event, args.ref, args.head

    if event == "workflow_dispatch" or ref.startswith("refs/tags/"):
        return Plan.everything(f"{event} on {ref or 'a manual run'}: always run everything",
                               python_set="full")

    if args.files:
        return plan_for_files([("?", path.replace("\\", "/")) for path in args.files])

    if event == "pull_request":
        # The checkout is GitHub's test merge of the PR into its base; its first parent is the base.
        base = args.base or f"{head}^1"
    elif event == "push":
        if args.lookup if args.lookup is not None else in_ci:
            tree = git("rev-parse", f"{head}^{{tree}}").strip()
            if tree_already_verified(tree):
                return Plan.nothing(f"tree {tree} already passed verify on its PR run")
        base = args.base or push_before_sha()
        if not base or base == ZERO_SHA:
            return Plan.everything("push without a previous commit to diff against: fail open")
        if in_ci:
            # The checkout is shallow; fetch the push's `before` commit to diff against it.
            try:
                git("cat-file", "-e", f"{base}^{{commit}}")
            except subprocess.CalledProcessError:
                try:
                    git("fetch", "--no-tags", "--depth=1", "origin", base)
                except subprocess.CalledProcessError as exc:
                    warn(f"could not fetch {base}: {exc.stderr.strip()}")
    else:
        return Plan.everything(f"unexpected event {event!r}: fail open")

    files = changed_files(base, head)
    if files is None:
        return Plan.everything("could not diff: fail open")
    return plan_for_files(files)


def python_versions(python_set: str) -> list[str]:
    raw = os.environ.get("PYTHONS_FULL" if python_set == "full" else "PYTHONS_CHECK", "")
    return raw.split()


def emit(plan: Plan, event: str) -> None:
    pythons = python_versions(plan.python_set)
    outputs = {
        "install": str(plan.install).lower(),
        "lint": plan.lint,
        "lint_files": "\n".join(plan.lint_files),
        "types": str(plan.types).lower(),
        "tests": str(plan.tests).lower(),
        # Empty when the env isn't set (dry run): ci.yml then falls back to PYTHONS_FULL.
        "pythons": "\n".join(pythons),
        "marker": str(plan.marker).lower(),
    }

    shown_pythons = " ".join(pythons) or f"PYTHONS_{plan.python_set.upper()} from ci.yml"
    print(f"event:   {event}")
    for note in plan.notes:
        print(f"  {note}")
    print(f"install: {outputs['install']}")
    print(f"ruff:    {plan.lint}" + (f" ({len(plan.lint_files)} files)" if plan.lint_files else ""))
    for path in plan.lint_files:
        print(f"           {path}")
    print(f"mypy:    {outputs['types']}")
    print(f"pytest:  {outputs['tests']}")
    print(f"python:  {shown_pythons}")
    print(f"marker:  {outputs['marker']}" + ("" if event == "pull_request" else " (PR runs only)"))

    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        lines = []
        for key, value in outputs.items():
            if "\n" in value:
                lines += [f"{key}<<CI_PLAN_EOF", value, "CI_PLAN_EOF"]
            else:
                lines.append(f"{key}={value}")
        with open(output_path, "a", encoding="utf-8") as fh:  # one write: no half-written plan
            fh.write("\n".join(lines) + "\n")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        rows = [
            "### CI plan",
            "",
            "| step | plan |",
            "| --- | --- |",
            f"| ruff | {plan.lint if plan.lint != 'none' else 'skipped'} |",
            f"| mypy | {'runs' if plan.types else 'skipped'} |",
            f"| pytest | {'runs' if plan.tests else 'skipped'} |",
            f"| python | {shown_pythons if plan.install else '-'} |",
            "",
            "<details><summary>Why</summary>",
            "",
            "```",
            *plan.notes,
            "```",
            "</details>",
        ]
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(rows) + "\n")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--event", default=os.environ.get("GITHUB_EVENT_NAME", "pull_request"),
                        help="pull_request | push | workflow_dispatch (default: $GITHUB_EVENT_NAME)")
    parser.add_argument("--ref", default=os.environ.get("GITHUB_REF", ""),
                        help="the run's ref; refs/tags/* means a tag run (default: $GITHUB_REF)")
    parser.add_argument("--base", help="diff from this rev (default: HEAD^1 for a PR, the "
                        "push's `before` for a push)")
    parser.add_argument("--head", default="HEAD", help="diff to this rev (default: HEAD)")
    parser.add_argument("--files", nargs="+", help="classify these paths instead of a diff")
    lookup = parser.add_mutually_exclusive_group()
    lookup.add_argument("--lookup", dest="lookup", action="store_true", default=None,
                        help="on a push, look up the verified-tree marker (default: in CI only; "
                        "needs GH_TOKEN and GITHUB_REPOSITORY)")
    lookup.add_argument("--no-lookup", dest="lookup", action="store_false")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        plan = build_plan(args)
    except Exception as exc:  # fail open on anything
        warn(f"planner crashed ({exc!r}): running everything")
        plan = Plan.everything("planner crashed: fail open", python_set="full")
    emit(plan, args.event)
    return 0


if __name__ == "__main__":
    sys.exit(main())
