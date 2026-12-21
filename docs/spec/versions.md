# Versions of the suite

_Role: number the versions of wip, and give HERMES and Kairos the checks that keep their releases coherent with wip
and with each other ([decision 0005](../decisions/0005-coherent-versions.md)). Files covered: `CHANGELOG.md`,
`tools/versions.py`, `.github/workflows/release.yml`, `.github/workflows/checks.yml`. Tests:
`tools/test_versions.py`._

Status: implemented on 2026-12-14. Ticket: [#35](https://github.com/SKOHscripts/wip/issues/35).

## 1. Business need

### Problem and goal

HERMES and Kairos pin wip at a commit, and nothing tells which wip a release of a tool was built with, whether that wip
was still current, or which versions of the other tool it works with. The owner will not check this by hand
(decision 0005). Goal: wip has numbered releases, each tool declares the versions of the other it accepts, and CI
refuses a release that breaks these rules, so that the compatibility table of the portal
([#36](https://github.com/SKOHscripts/wip/issues/36)) can be derived from the tags alone.

### Users and roles

- **Owner**: starts a wip release from the Actions tab, writes its `CHANGELOG.md` section, and starts the tools'
  releases.
- **Workflows**: "wip release" in wip; the checks and release workflows of HERMES and Kairos, which run the script from
  their `wip` submodule (SKOHscripts/Kairos#329, SKOHscripts/hermes#44, SKOHscripts/hermes#27).

### Requirements

- **R1.** `CHANGELOG.md`, at the root of wip, has one section per released version, newest first, headed
  `## X.Y.Z (YYYY-MM-DD)`. A major version's section, except the first release, starts with a `### Breaking changes`
  subsection that says what a tool must change to move to it.
- **R2.** When the owner starts "wip release" on `main` with a version `X.Y.Z`, the workflow runs the checks of wip,
  then checks the version (R3). If every check passes, it tags `vX.Y.Z` on the commit it checked and publishes a GitHub
  release whose notes are the version's `CHANGELOG.md` section. Otherwise it tags nothing and the run fails with the
  reason.
- **R3.** `python3 tools/versions.py wip-release X.Y.Z` fails, naming the reason, when the version is not of the form
  `X.Y.Z`, is not greater than the greatest `vX.Y.Z` tag of wip, has no `CHANGELOG.md` section, or has a
  `### Breaking changes` subsection that does not match its kind: missing from a new major (except the first release),
  present in a minor or a patch.
- **R4.** `python3 tools/versions.py notes X.Y.Z` prints the body of the version's `CHANGELOG.md` section, without
  its heading.
- **R5.** `python3 wip/tools/versions.py suite --tool <hermes|kairos>`, run from a tool's root, fails, naming the
  problem, when `suite.json` is missing, is not valid JSON, or is not exactly
  `{"compatible": {"<other tool>": "<range>"}}` with a valid range (rules below).
- **R6.** `python3 wip/tools/versions.py release --tool <hermes|kairos>`, run from a tool's root, checks R5, then fails
  when:
  - the `wip` pin (the commit of the checkout that holds the script) is not the commit of a `vX.Y.Z` tag of wip;
  - a greater `vX.Y.Z` tag of wip exists with the same major: the error names it;
  - a range other than `*` contains no final release of the other tool.

  A greater major of wip prints a notice and does not fail.
- **R7.** When the tags of a repository cannot be read, `release` and `wip-release` fail: a release is never let
  through unchecked.

### Business rules and data

- **wip versions**: `vX.Y.Z` tags on `main`, the first one `v1.0.0`. **Major**: a change that forces a tool to change
  something to keep building or passing its checks with the new pin (a generator's options or `code-map.json` keys, a
  template placeholder, the path or the required sections of a shared file, later the API of a shared Kotlin module).
  **Minor**: an addition a tool may ignore. **Patch**: a fix or a documentation change.
- **The tools**: `hermes` is SKOHscripts/hermes, `kairos` is SKOHscripts/Kairos; each one's "other tool" is the other.
  A tool's final releases are its `vX.Y.Z` tags; `vX.Y.Z-beta.N` tags are pre-releases and never satisfy a range.
- **`suite.json`**, at a tool's root: `{"compatible": {"<other tool>": "<range>"}}`.
- **Ranges**: `*` (no dependency: any version, or none released yet), or one or two comparators separated by a space,
  each an operator among `>=`, `>`, `<=`, `<` followed by `X.Y.Z`. With two comparators, one is a lower bound and the
  other an upper bound, and the range they make is not empty. Examples: `>=4.8.0`, `>=4.8.0 <5.0.0`.
- **Messages**: one line per problem, `versions: <file or subject>: <problem>`; a notice is a GitHub Actions
  `::notice::` line.

### Errors and edge cases

- **No wip tag yet**: `release` fails, since the pin can be no release; `wip-release` accepts any valid version as the
  first one, with no `### Breaking changes` required.
- **Annotated or lightweight tags**: both are read; an annotated tag stands for the commit it points to.
- **The same commit tagged twice**: the greatest tag is taken.
- **Empty `wip/`** (a clone without submodules): the script is not there, so the command fails at once; each tool's
  `CLAUDE.md` says to run `git submodule update --init`.
- **"wip release" started on another branch, or twice at once**: it refuses any ref other than `main`, and a second run
  waits for the first.

### Non-functional requirements

- Python standard library and `git`, present on GitHub's runners. Tags are read with `git ls-remote` over HTTPS: the
  repositories are public, so no token is needed to read them.

### Success criteria

- R1, R3: `tools/test_versions.py::VersionsTest.test_wip_release_rules`,
  `tools/test_versions.py::VersionsTest.test_breaking_changes_match_the_kind`, and
  `tools/test_versions.py::VersionsTest.test_repository_changelog_is_valid` on the real `CHANGELOG.md`.
- R2: the run of "wip release" that tags `v1.0.0` (checked on GitHub, not by a unit test).
- R4: `tools/test_versions.py::VersionsTest.test_notes_print_the_section`.
- R5: `tools/test_versions.py::VersionsTest.test_suite_file_rules`, `tools/test_versions.py::VersionsTest.test_ranges`.
- R6: `tools/test_versions.py::VersionsTest.test_release_gate`,
  `tools/test_versions.py::VersionsTest.test_newer_major_is_a_notice`,
  `tools/test_versions.py::VersionsTest.test_range_needs_a_final_release`.
- R7: `tools/test_versions.py::VersionsTest.test_unreadable_tags_fail`.

### Out of scope / deferred

- Running `suite` and `release` in the tools: SKOHscripts/Kairos#329 (gate from the first tag after 4.8.0-beta.1),
  SKOHscripts/hermes#44 and SKOHscripts/hermes#27.
- The compatibility table of the portal: [#36](https://github.com/SKOHscripts/wip/issues/36).
- Contract tests between the tools: added by the pull request that creates the first dependency (decision 0005,
  point 3).
- Writing `CHANGELOG.md` from the commits: the owner writes each section, and R3 refuses a release without one.

## 2. Technical solution

### Design

- `tools/versions.py`, standard library only:
  - `parse_version` and `parse_range` read versions and ranges; `satisfies(version, range)` tests one against the
    other.
  - `remote_tags(repo, run)` reads the `vX.Y.Z` tags of a repository with `git ls-remote --tags`, as a map from
    version to commit (an annotated tag's `^{}` line gives its commit); `run` is injected so that tests never touch
    the network. A failed call raises `TagsUnreadable`, which `main` reports as a problem (R7).
  - `changelog_sections(text)` splits `CHANGELOG.md` into versions; `changelog_problems` checks the whole file (R1),
    with `kind_problem` for the "Breaking changes" rule it shares with R3; `wip_release_problems`, `suite_problems`
    and `release_problems` return the list of problems of R3, R5 and R6; `main` dispatches the subcommands and exits with
    1 when a list is not empty.
  - `shared_build_problems` and the `shared-build` command compare a tool's Gradle versions with the shared Kotlin
    build's: they belong to [the shared build's spec](shared-kotlin.md) (R7 there).
  - The pin is `git -C <wip root> rev-parse HEAD`, the wip root being the checkout that holds the script, as for
    `tools/apply_labels.py`.
- `.github/workflows/release.yml` ("wip release"): `workflow_dispatch` with the input `version`, permission
  `contents: write`, concurrency group `release`. Job 1 calls `.github/workflows/checks.yml` (which gains a
  `workflow_call` trigger), so the shared Kotlin build is tested too (`shared-kotlin.md` R2). Job 2, after it, refuses
  a ref other than `main`, runs `versions.py wip-release`, writes the notes with `versions.py notes`, then `gh release create vX.Y.Z --target "$GITHUB_SHA" --title "wip X.Y.Z" --notes-file …`,
  which creates the tag and the release in one call.
- `CHANGELOG.md`: written with the first release, `1.0.0`, listing what wip holds then.

### Data model and migrations

None.

### Interfaces

| Command | Run from | Effect | Exit code |
|---|---|---|---|
| `python3 tools/versions.py wip-release X.Y.Z` | wip | R3 | 0, 1 with the problems |
| `python3 tools/versions.py notes X.Y.Z` | wip | R4 | 0, 1 when the section is missing |
| `python3 wip/tools/versions.py suite --tool T [--root DIR]` | a tool | R5 | 0, 1 with the problems |
| `python3 wip/tools/versions.py release --tool T [--root DIR]` | a tool | R5 and R6 | 0, 1 with the problems |

`T` is `hermes` or `kairos`; `--root` defaults to the current directory.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `CHANGELOG.md`, `tools/versions.py::changelog_sections`, `tools/versions.py::changelog_problems`, `tools/versions.py::kind_problem` | `tools/test_versions.py::VersionsTest.test_repository_changelog_is_valid` |
| R2 | `.github/workflows/release.yml`, `.github/workflows/checks.yml` | the run that tags `v1.0.0` |
| R3 | `tools/versions.py::wip_release_problems`, `tools/versions.py::kind_problem` | `tools/test_versions.py::VersionsTest.test_wip_release_rules`, `tools/test_versions.py::VersionsTest.test_breaking_changes_match_the_kind` |
| R4 | `tools/versions.py::main` | `tools/test_versions.py::VersionsTest.test_notes_print_the_section` |
| R5 | `tools/versions.py::suite_problems`, `tools/versions.py::parse_range` | `tools/test_versions.py::VersionsTest.test_suite_file_rules`, `tools/test_versions.py::VersionsTest.test_ranges` |
| R6 | `tools/versions.py::release_problems`, `tools/versions.py::satisfies` | `tools/test_versions.py::VersionsTest.test_release_gate`, `tools/test_versions.py::VersionsTest.test_newer_major_is_a_notice`, `tools/test_versions.py::VersionsTest.test_range_needs_a_final_release` |
| R7 | `tools/versions.py::remote_tags`, `tools/versions.py::TagsUnreadable`, `tools/versions.py::main` | `tools/test_versions.py::VersionsTest.test_unreadable_tags_fail` |

### Decisions and pitfalls

- **One script for wip and the tools** (2026-12-14): versions and ranges are parsed in one place, so wip's release and
  the tools' gates agree on what a version is. The tools run it from their pin, like the other shared tooling
  (decision 0005, point 6).
- **`git ls-remote` rather than the GitHub API** (2026-12-14): no token, no API rate limit, the same call for wip and
  both tools, and annotated tags are peeled by git. Rejected: the API, which needs pagination and a token to avoid its
  limits.
- **A small range grammar of our own** (2026-12-14): `*` and at most two comparators cover "no dependency" and "from
  this version to the next major". Rejected: npm-style ranges (`^`, `~`, `||`), which need a library or much more code
  for no current use.
- **Pre-releases never satisfy a range** (2026-12-14): a dependency is declared on what users can install; Kairos betas
  are not final.
- **`### Breaking changes` is checked against the version** (2026-12-14): a major without migration notes, or a minor
  that hides a break, is the mistake nobody will think to check by hand.
- **`gh release create` makes the tag** (2026-12-14): one call, with the workflow's own token. Pitfall: a tag pushed
  with that token starts no other workflow, so the release workflow runs the checks itself, before tagging.
- **The checks run through `workflow_call`** (2026-12-14): the release runs exactly the checks of `checks.yml`, never a
  copy that could drift.
- **The owner writes `CHANGELOG.md`** (2026-12-14), as decision 0005 says. Rejected: Release Please, as in Kairos, which
  works through release pull requests in a repository that takes direct pushes.

### Open questions

None.

### Impacts on existing specs

None.
