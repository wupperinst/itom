# Releasing ITOM

This is the checklist for publishing a new ITOM version. Releases are made from `main` only.

## Version numbers

Versions have the form `vMAJOR.MINOR.PATCH` ([Semantic Versioning](https://semver.org/)), adapted to a
model framework:

| Part | Goes up when | Examples |
|---|---|---|
| MAJOR | Existing inputs (Excel input format, config keys) or output formats stop working | a renamed input sheet, a removed config key that is still needed |
| MINOR | New features that keep old inputs working, **or a fix that changes model results** | a new parameter and constraint, a corrected equation |
| PATCH | Fixes and speed-ups that do not change results of scenarios that worked before | faster LP build with identical LP files, documentation, crash fixes |

When in doubt whether results change, build a reference scenario with the old and the new code and
compare the LP files with `tools/compare_builds.sh` (identical LP files mean identical results).

Test versions before a larger release are tagged `vX.Y.Z-rc1`, `-rc2`, ... and marked as pre-release on GitHub.

## Where the version is written

- `src/_version.py` is the only place where the version number is written.
- The documentation (`docs/source/conf.py`) and `run.py` read it from there.
- `src/tinyomo.py` is a copy from the [tinyomo](https://github.com/wupperinst/tinyomo) repository; its
  header names the tinyomo commit it was copied from. Update that line whenever the copy is updated.

## Checklist

1. **Changes are on `main`.** Everything for the release has been merged through pull requests.
2. **Release branch.** Create `release/X.Y.Z` from `main`.
3. **Version and changelog.**
   - Set `__version__` in `src/_version.py`.
   - In `CHANGELOG.md`, add the section `## [X.Y.Z] - YYYY-MM-DD` with Results change, Added, Changed,
     Fixed and Documentation, and the link to the release at the bottom.
4. **Checks.**
   - tinyomo tests (in the tinyomo repository): `python -m unittest discover -s tests`
   - Sparse enumeration test (needs a scenario's CSV input in `input/`):
     `python -m unittest tests.test_sparse_enumeration`
   - Documentation builds without warnings, in an environment with only `docs/requirements.txt`
     installed (as on Read the Docs): `python -m sphinx -b html docs/source docs/build`
   - Build a reference scenario with the previous release and the new code
     (`tools/compare_builds.sh`). Identical LP files: no results change. Otherwise solve it and record the
     change of the objective value in the Results change section.
5. **Pull request** of `release/X.Y.Z` into `main`, reviewed by a second person, then merged.
6. **Tag** the merge commit on `main` with an annotated tag and push it:

   ```bash
   git tag -a vX.Y.Z -m "ITOM X.Y.Z"
   git push origin vX.Y.Z
   ```

7. **GitHub release** from the tag, with the changelog section as release notes:

   ```bash
   gh release create vX.Y.Z --repo wupperinst/itom --title "ITOM X.Y.Z" --notes-file <notes.md> --verify-tag
   ```

8. **Documentation.** Check that Read the Docs built the new version and that `stable` points to it.

## Fixes for a published release

If a fix is needed for a release while `main` already contains changes for the next MINOR or MAJOR
version, create `release/X.Y` from the tag `vX.Y.Z`, apply the fix there (and on `main`), and release
`vX.Y.(Z+1)` from that branch.

## One-time settings (repository and Read the Docs admins)

- **GitHub**: protect `main` (changes only through reviewed pull requests) and protect tags matching `v*`
  against being moved or deleted (Settings → Rules → Rulesets).
- **Read the Docs** (project `itom`, Admin):
  - Versions: activate the tags that should be documented. `stable` then follows the highest
    version tag automatically, `latest` follows `main`.
  - Automation rules: add the rule "Activate version" for tags matching *SemVer versions*, so that each
    new release tag is built and listed without manual steps.
  - Settings: set the default version to `stable`, so readers land on the documentation of the latest
    release.
