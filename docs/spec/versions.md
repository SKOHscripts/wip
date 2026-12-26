# Versions of the suite

_Role: number the versions of wip, and give HERMES and Kairos the checks that keep their releases coherent with wip
and with each other ([decision 0005](../decisions/0005-coherent-versions.md)). Files covered: `CHANGELOG.md`,
`tools/versions.py`, `.github/workflows/release.yml`, `.github/workflows/release-please.yml`,
`.github/workflows/checks.yml`, `release-please-config.json`, `.release-please-manifest.json`, `version.txt`. Tests:
`tools/test_versions.py`._

Status: implemented on 2026-12-14; the changelog is written by Release Please since 2026-12-24
([#67](https://github.com/SKOHscripts/wip/issues/67)), which the first release pull request, that of 1.7.0, still has
to prove on GitHub (R8, R10). Ticket: [#35](https://github.com/SKOHscripts/wip/issues/35).

## 1. Business need

### Problem and goal

HERMES and Kairos pin wip at a commit, and nothing tells which wip a release of a tool was built with, whether that wip
was still current, or which versions of the other tool it works with. The owner will not check this by hand
(decision 0005). Goal: wip has numbered releases, each tool declares the versions of the other it accepts, and CI
refuses a release that breaks these rules, so that the compatibility table of the portal
([#36](https://github.com/SKOHscripts/wip/issues/36)) can be derived from the tags alone.

### Users and roles

- **Owner**: merges the release pull request, starts the wip release from the Actions tab, and starts the tools'
  releases.
- **Workflows**: "wip release PR" and "wip release" in wip; the checks and release workflows of HERMES and Kairos,
  which run the script from their `wip` submodule (SKOHscripts/Kairos#329, SKOHscripts/hermes#44,
  SKOHscripts/hermes#27).

### Requirements

- **R1.** `CHANGELOG.md`, at the root of wip, has one section per released version, newest first. From 1.7.0 a
  section is written by Release Please (R8) and headed `## [X.Y.Z](<link to its changes>) (YYYY-MM-DD)`; the sections
  up to 1.6.0, written by hand, are headed `## X.Y.Z (YYYY-MM-DD)`. A major version's section, except the first
  release, starts with a subsection that says what a tool must change to move to it: `### ⚠ BREAKING CHANGES` from
  Release Please, `### Breaking changes` by hand.
- **R2.** When the owner starts "wip release" on `main` with a version `X.Y.Z`, the workflow runs the checks of wip,
  then checks the version (R3). If every check passes, it tags `vX.Y.Z` on the commit it checked and publishes a GitHub
  release whose notes are the version's `CHANGELOG.md` section. Otherwise it tags nothing and the run fails with the
  reason.
- **R3.** `python3 tools/versions.py wip-release X.Y.Z` fails, naming the reason, when the version is not of the form
  `X.Y.Z`, is not greater than the greatest `vX.Y.Z` tag of wip, has no `CHANGELOG.md` section, or has a
  breaking-changes subsection (R1) that does not match its kind: missing from a new major (except the first release),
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
- **R8.** After each push to `main`, the workflow "wip release PR" keeps one pull request open, named
  "chore(release): wip X.Y.Z", when a commit since the last release is of a listed type (rules below). That pull
  request writes the section of `X.Y.Z` in `CHANGELOG.md`, one line per listed commit under the heading of its type,
  and sets `version.txt` and `.release-please-manifest.json` to `X.Y.Z`. `X.Y.Z` is read from the same commits: the
  next major when one is marked breaking, else the next minor when one is a `feat`, else the next patch. The workflow
  tags nothing and publishes nothing: "wip release" (R2) stays the only way to release.
- **R9.** The first section of `CHANGELOG.md`, `version.txt` and `.release-please-manifest.json` name the same version:
  a section written by hand fails the checks.
- **R10.** After "wip release" has published a version, it marks the merged release pull request as tagged (its label
  `autorelease: pending` becomes `autorelease: tagged`), so that the next release pull request can open.

### Business rules and data

- **wip versions**: `vX.Y.Z` tags on `main`, the first one `v1.0.0`. **Major**: a change that forces a tool to change
  something to keep building or passing its checks with the new pin (a generator's options or `code-map.json` keys, a
  template placeholder, the path or the required sections of a shared file, later the API of a shared Kotlin module).
  **Minor**: an addition a tool may ignore. **Patch**: a fix or a documentation change.
- **The version, from the commits** (R8). Release Please applies these kinds to the commits since the last release: a
  commit marked breaking, with `!` after its type or scope and a `BREAKING CHANGE:` footer that says what a tool must
  change, gives a major, and its footer opens the section; else a `feat` gives a minor; else a patch. So a commit's
  type says what a tool gets: `feat` for an addition a tool may use, a shared skill, rule or template included, `fix`
  for a correction. A `Release-As: X.Y.Z` footer in a commit forces the number.
- **Listed types**: `feat` ("Features"), `fix` ("Bug fixes"), `perf` ("Performance"), `revert` ("Reverts"),
  `refactor` ("Refactoring"), `build` ("Build"), `deps` ("Dependencies"). `docs`, `ci`, `chore`, `test` and `style`
  are not listed and, alone, open no release pull request: a documentation change is released with the next listed
  commit.
- **The release pull request** is the one pull request of wip, which otherwise takes direct pushes: nobody edits it,
  `CHANGELOG.md`, `version.txt` or `.release-please-manifest.json` by hand. The routine of a release: merge it, then
  start "wip release" with its version.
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
- **"wip release" started before the release pull request is merged**: R3 refuses, since the section is missing.
- **A push between the merge of the release pull request and "wip release"**: Release Please opens no pull request
  while the merged one is marked pending, and the tag takes that commit without a line for it. Start "wip release"
  right after the merge.
- **A commit missing from the release pull request**: seen in Kairos (2026-12-23) with commits written before the last
  release and merged after it. Before merging, compare the lines with `git log v<last release>..main`; a later commit
  carries a missing line at the bottom of its message, after an empty line and written as a subject.
- **Actions not allowed to open pull requests** (repository setting "Allow GitHub Actions to create and approve pull
  requests"): "wip release PR" fails and says so; nothing else is affected.

### Non-functional requirements

- Python standard library and `git`, present on GitHub's runners. Tags are read with `git ls-remote` over HTTPS: the
  repositories are public, so no token is needed to read them.

### Success criteria

- R1, R3: `tools/test_versions.py::VersionsTest.test_wip_release_rules`,
  `tools/test_versions.py::VersionsTest.test_breaking_changes_match_the_kind`,
  `tools/test_versions.py::VersionsTest.test_reads_the_sections_release_please_writes`, and
  `tools/test_versions.py::VersionsTest.test_repository_changelog_is_valid` on the real `CHANGELOG.md`.
- R2: the run of "wip release" that tags `v1.0.0` (checked on GitHub, not by a unit test).
- R4: `tools/test_versions.py::VersionsTest.test_notes_print_the_section`.
- R5: `tools/test_versions.py::VersionsTest.test_suite_file_rules`, `tools/test_versions.py::VersionsTest.test_ranges`.
- R6: `tools/test_versions.py::VersionsTest.test_release_gate`,
  `tools/test_versions.py::VersionsTest.test_newer_major_is_a_notice`,
  `tools/test_versions.py::VersionsTest.test_range_needs_a_final_release`.
- R7: `tools/test_versions.py::VersionsTest.test_unreadable_tags_fail`.
- R8: `tools/test_versions.py::VersionsTest.test_release_please_lists_what_a_tool_gets` on the configuration, and the
  release pull request of 1.7.0, opened by "wip release PR" (checked on GitHub, not by a unit test).
- R9: `tools/test_versions.py::VersionsTest.test_release_files_name_the_last_section`, on the real files too.
- R10: the release pull request of 1.7.0 carries `autorelease: tagged` after "wip release" (checked on GitHub).

### Out of scope / deferred

- Running `suite` and `release` in the tools: SKOHscripts/Kairos#329 (gate from the first tag after 4.8.0-beta.1),
  SKOHscripts/hermes#44 and SKOHscripts/hermes#27.
- The compatibility table of the portal: [#36](https://github.com/SKOHscripts/wip/issues/36).
- Contract tests between the tools: added by the pull request that creates the first dependency (decision 0005,
  point 3).
- Rewriting the sections up to 1.6.0 in the form Release Please gives: they stay as written (§ Decisions).
- The same routine in the tools: Kairos has it (its `docs/spec/distribution.md`), HERMES takes it in
  SKOHscripts/hermes#208.

## 2. Technical solution

### Design

- `tools/versions.py`, standard library only:
  - `parse_version` and `parse_range` read versions and ranges; `satisfies(version, range)` tests one against the
    other.
  - `remote_tags(repo, run)` reads the `vX.Y.Z` tags of a repository with `git ls-remote --tags`, as a map from
    version to commit (an annotated tag's `^{}` line gives its commit); `run` is injected so that tests never touch
    the network. A failed call raises `TagsUnreadable`, which `main` reports as a problem (R7).
  - `changelog_sections(text)` splits `CHANGELOG.md` into versions, reading both headings of R1;
    `changelog_problems` checks the whole file (R1), with `kind_problem` for the breaking-changes rule it shares with
    R3; `wip_release_problems`, `suite_problems` and `release_problems` return the list of problems of R3, R5 and R6;
    `release_files_problems(root)` returns those of R9, and has no command: the test runs it on the repository;
    `main` dispatches the subcommands and exits with 1 when a list is not empty.
  - `shared_build_problems` and the `shared-build` command compare a tool's Gradle versions with the shared Kotlin
    build's: they belong to [the shared build's spec](shared-kotlin.md) (R7 there).
  - The pin is `git -C <wip root> rev-parse HEAD`, the wip root being the checkout that holds the script, as for
    `tools/apply_labels.py`.
- `.github/workflows/release.yml` ("wip release"): `workflow_dispatch` with the input `version`, permission
  `contents: write`, concurrency group `release`. Job 1 calls `.github/workflows/checks.yml` (which gains a
  `workflow_call` trigger), so the shared Kotlin build is tested too (`shared-kotlin.md` R2). Job 2, after it, refuses
  a ref other than `main`, runs `versions.py wip-release`, writes the notes with `versions.py notes`, then `gh release create vX.Y.Z --target "$GITHUB_SHA" --title "wip X.Y.Z" --notes-file …`,
  which creates the tag and the release in one call; then, with the permission `pull-requests: write`, it creates the
  label `autorelease: tagged` when it is missing and moves each merged pull request from `autorelease: pending` to it
  (R10).
- `.github/workflows/release-please.yml` ("wip release PR"): on a push to `main` and on demand, permissions
  `contents: write`, `pull-requests: write` and `actions: write`, concurrency group `release-please`.
  `googleapis/release-please-action` (v5.0.4, pinned by its commit) opens or updates the release pull request (branch
  `release-please--branches--main`, label `autorelease: pending`); when it did, the workflow starts `checks.yml` on
  that branch, which is why `checks.yml` has a `workflow_dispatch` trigger.
- Release Please reads its settings on GitHub, at the root of `main`:
  - `release-please-config.json`: `release-type` `simple`, `include-component-in-tag` false (tags `vX.Y.Z`),
    `skip-github-release` true, the title "chore(release): wip ${version}", the sections of the listed types, and one
    package, `.`, with no `release-as`: the commits give the number;
  - `.release-please-manifest.json`: the last released version, which the release pull request raises;
  - `version.txt`: the same version, written by the `simple` release type; nothing reads it but R9.
- `CHANGELOG.md`: written with the first release, `1.0.0`, listing what wip holds then; by hand up to `1.6.0`, by
  Release Please from `1.7.0`, under the paragraph that opens the file.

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
| R1 | `CHANGELOG.md`, `tools/versions.py::changelog_sections`, `tools/versions.py::changelog_problems`, `tools/versions.py::kind_problem` | `tools/test_versions.py::VersionsTest.test_repository_changelog_is_valid`, `tools/test_versions.py::VersionsTest.test_reads_the_sections_release_please_writes` |
| R2 | `.github/workflows/release.yml`, `.github/workflows/checks.yml` | the run that tags `v1.0.0` |
| R3 | `tools/versions.py::wip_release_problems`, `tools/versions.py::kind_problem` | `tools/test_versions.py::VersionsTest.test_wip_release_rules`, `tools/test_versions.py::VersionsTest.test_breaking_changes_match_the_kind` |
| R4 | `tools/versions.py::main` | `tools/test_versions.py::VersionsTest.test_notes_print_the_section` |
| R5 | `tools/versions.py::suite_problems`, `tools/versions.py::parse_range` | `tools/test_versions.py::VersionsTest.test_suite_file_rules`, `tools/test_versions.py::VersionsTest.test_ranges` |
| R6 | `tools/versions.py::release_problems`, `tools/versions.py::satisfies` | `tools/test_versions.py::VersionsTest.test_release_gate`, `tools/test_versions.py::VersionsTest.test_newer_major_is_a_notice`, `tools/test_versions.py::VersionsTest.test_range_needs_a_final_release` |
| R7 | `tools/versions.py::remote_tags`, `tools/versions.py::TagsUnreadable`, `tools/versions.py::main` | `tools/test_versions.py::VersionsTest.test_unreadable_tags_fail` |
| R8 | `.github/workflows/release-please.yml`, `release-please-config.json`, `.release-please-manifest.json`, `version.txt` | `tools/test_versions.py::VersionsTest.test_release_please_lists_what_a_tool_gets`, the release pull request of 1.7.0 |
| R9 | `tools/versions.py::release_files_problems` | `tools/test_versions.py::VersionsTest.test_release_files_name_the_last_section` |
| R10 | `.github/workflows/release.yml` | the label of the release pull request of 1.7.0 after its release |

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
- **Release Please writes `CHANGELOG.md`** (owner, 2026-12-24, #67). This reopens "The owner writes `CHANGELOG.md`"
  of 2026-12-14, which had rejected Release Please because it works through release pull requests in a repository that
  takes direct pushes: the owner wants one release routine in the three repositories, and the release pull request is
  the one pull request wip keeps. Decision 0005 asks for a `CHANGELOG.md` section at a release, which stays true.
  Rejected: keeping the sections written by hand, the one step of a release the suite would do in two ways.
- **The commits give the number, not a file** (2026-12-24): wip builds nothing that carries a version, and the kinds
  of decision 0005 are those Release Please reads from `!`, `feat` and the rest. Kairos gives the number instead
  (`release-as`), since its build carries one. Pitfall: a change that forces a tool to change something and is not
  marked `!` is released as a minor; 1.7.0 is one, by the owner's choice (`theme.md` § Decisions).
- **`docs`, `ci`, `chore`, `test` and `style` are not listed** (2026-12-24): in wip they are the plan, the decisions,
  the portal's content, wip's own CI and the daily refreshes of the Gantt and of the compatibility table, which change
  nothing for a tool that moves its pin. Kairos lists `docs` and `ci`, which its users read. Pitfall: a change to a
  shared skill, rule or template is something the tools get: typed `docs`, it is released without a line.
- **"wip release" stays the only step that tags** (2026-12-24): `skip-github-release`, as in Kairos, so that the
  checks of R2 run on the commit that is tagged. Rejected: letting Release Please tag when its pull request is merged,
  which releases without those checks.
- **Both headings are read, and the old sections stay as written** (2026-12-24). Rejected: rewriting 1.0.0 to 1.6.0
  in the generated form, for links to commits their lines never named.
- **The three files must agree** (R9, 2026-12-24): a section written by hand above the last release would pass R3,
  and Release Please, which knows only its manifest, would then write a second section for the same version.
- **The section of 1.7.0 written by hand on 2026-12-23 was removed** (2026-12-24) for the one Release Please writes.
  Its paragraph on what Kairos changes with that pin has no place in a generated section: it is in `theme.md` and
  SKOHscripts/Kairos#379.
- **Actions on Node.js 24** (2026-12-26, #73). The runners force onto Node.js 24 the actions that target Node.js 20, and
  say so in every run. Each action of wip's workflows is on the first major that declares `node24`, the ones HERMES and
  Kairos run: `actions/checkout@v5`, `actions/setup-java@v5`, `actions/setup-python@v6`,
  `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5`, `gradle/actions/setup-gradle@v5`, and
  `googleapis/release-please-action` 5.0.4, still pinned by its commit, whose inputs are those of 4.4.1. Rejected: the
  latest major of each, a larger step than the warning asks for and other versions than the rest of the suite.
- **Pitfall: a pull request opened with the workflow's own token starts no workflow.** "wip release PR" starts
  `checks.yml` on the branch itself, as Kairos does for its release pull request.
- **Pitfall: `autorelease: pending`.** Release Please, which did not create the release, opens no other release pull
  request while a merged one keeps that label ("untagged, merged release PRs outstanding"): hence R10.

### Open questions

None.

### Impacts on existing specs

None.
