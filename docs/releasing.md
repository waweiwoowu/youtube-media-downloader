# Releasing

How a version goes from `[Unreleased]` to a tag. A session (or the owner) prepares the release on a
branch; **the owner** merges, tags and publishes, because
[`AGENTS.md` §12](../AGENTS.md#12--working-agreements) keeps merges, tags, GitHub releases and `.exe`
publishing for the owner. The current release is on the [status page](status.md#release).

## Prepare, on `release/vX.Y.Z`

1. Pick the number by [SemVer](https://semver.org) from what `[Unreleased]` holds.
2. Set it in both version files, which must agree: `version` in [`pyproject.toml`](../pyproject.toml)
   and `__version__` in [`src/ytmd/__init__.py`](../src/ytmd/__init__.py).
   - **A pre-release** (`X.Y.Z-alpha.N`, `-beta.N`, `-rc.N`) is written there in Python's form,
     `X.Y.ZaN`, `X.Y.ZbN` or `X.Y.ZrcN`: that is what pip and `importlib.metadata` report, so
     `__version__` matches them. The branch, the tag, the changelog heading and the GitHub release
     keep the SemVer form (`v0.3.0-alpha.2` ↔ `0.3.0a2`).
   - Use `alpha` while the cycle still takes features, `beta` once it doesn't, and `rc` for a
     candidate that ships unchanged if nothing breaks.
3. Cut the section in [`CHANGELOG.md`](../CHANGELOG.md):
   - rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD`, give it a one-paragraph summary, and
     put a new, empty `## [Unreleased]` above it;
   - at the bottom, point `[Unreleased]` at `compare/vX.Y.Z...HEAD`, and add an `[X.Y.Z]` line
     that compares the previous tag with `vX.Y.Z`.
   - A released section is never edited afterwards, a pre-release's included. So the stable
     release after a pre-release lists only what came since, and its summary says it includes
     the pre-release; its GitHub release notes may combine both.
4. Run the gate ([`AGENTS.md` §10](../AGENTS.md#10--tooling--ci)) and commit as
   `chore(release): vX.Y.Z`.
5. Push the branch and open the PR. CI runs every check, because `pyproject.toml` changed.

## Publish (the owner)

6. Merge the PR with a merge commit, once its CI run has passed.
7. Tag the merge commit with an annotated tag and push the tag. CI then runs the full Python range
   on it.

   ```bash
   git tag -a vX.Y.Z -m "vX.Y.Z" <merge-commit>
   git push origin vX.Y.Z
   ```

8. Create the GitHub release from the tag, with the changelog section as its notes and a "Full
   changelog" compare link, e.g. `gh release create vX.Y.Z --title vX.Y.Z --notes-file <notes.md>`.
   Mark a `-alpha`, `-beta` or `-rc` tag as a pre-release (`--prerelease`), so the last stable
   release stays marked Latest.
9. Optional: build the `.exe` ([Building](contributing.md#building-the-standalone-exe)), smoke-test
   it, and attach it with `gh release upload vX.Y.Z dist/YouTubeMediaDownloader.exe`. No release
   has carried one so far.

## Afterwards

10. Re-read the facts on the [status page](status.md) and update it, on a docs-only branch (CI
    doesn't start).
