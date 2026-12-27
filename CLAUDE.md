# CLAUDE.md

Guidance for Claude Code, and for any contributor, in the [wip] repository.

The rules shared by the three repositories of the suite come first, from `.claude/suite.md`; the rules below are this
repository's own, and win where they differ.

@.claude/suite.md

## What this repository is

The common repository of **[wip]**, a suite of two tools, [HERMES](https://github.com/SKOHscripts/hermes) and
[Kairos](https://github.com/SKOHscripts/Kairos), that work together while each stays usable on its own. Why and how:
[decision 0001](docs/decisions/0001-suite-and-common-repository.md).

It holds what both tools share, and nothing that belongs to only one of them: the portal, the suite theme, the suite
bar and search, the documentation tooling, the exchange contract, shared forecasting code, public holidays and working
days, and the planning of the suite. Code moves here when a second tool needs it, not before. Today the repository
holds decisions, the plan, the common labels, the portal, the suite theme, the suite bar and search, the shared Claude
Code files and GitHub templates, the code map generator, the documentation-site generator, the version checks, the
build of the shared Kotlin modules, and three of them: the public holidays and working days, the calculations under
the forecasts, and the exchange contract.

- `docs/decisions/`: one file per decision, `NNNN-title.md`, starting with
  `Status: <proposed | accepted | rejected | superseded by NNNN> on YYYY-MM-DD.` A recorded decision is never
  re-decided silently: reopen it explicitly, in a new decision if needed.
- `docs/plan/README.md`: the steps of the suite, their exit criteria, their epics.
- `.github/labels.json`: the label families common to the three repositories, applied to each of them every week by
  `tools/apply_labels.py` ([spec](docs/spec/labels.md)).
- `.github/ISSUE_TEMPLATE/` and `.github/pull_request_template.md`: the issue forms and pull-request template of the
  suite, copied into HERMES and Kairos by `tools/sync_claude.py` like the shared Claude Code files
  ([spec](docs/spec/templates.md)).
- `portal/`: the portal's pages in English (`en/`) and French (`fr/`), built with the plan and the decisions by
  `tools/make_portal.py`, which renders them with the documentation-site generator ([spec](docs/spec/portal.md)),
  and `portal/compatibility.json`, the compatibility table of the releases of HERMES and Kairos, refreshed every day
  with the Gantt (`python3 tools/make_portal.py --fetch`).
- `tools/suite/` and `tools/suite_bar.py`: the suite bar shown on the three sites, its search across their
  `search-index.json` files, in one format, and the light or dark choice they share; the portal and the
  documentation-site generator show it (the generator's `site` key in `docs-site.json`), and HERMES and Kairos take it
  from their `wip` submodule ([spec](docs/spec/suite-bar.md)).
- `theme/tokens.json` and `tools/make_theme.py`: the suite theme, one file of tokens (every colour, light and dark,
  and every other value of the sites' look) and its generator, which writes `tools/suite/tokens.css` and checks that
  the portal's, the documentation site's and the bar's stylesheets read only tokens; `tools/suite/theme.css` holds
  the shared components and `tools/suite/fonts/` JetBrains Mono, under the SIL Open Font License 1.1
  ([spec](docs/spec/theme.md)). `docs/theme/preview/` keeps the record of the approved direction.
- `.claude/skills/` and `.claude/suite.md`: the Claude Code skills and the suite rules shared by the three
  repositories, written here only; HERMES and Kairos hold copies checked against them by `tools/sync_claude.py`
  ([spec](docs/spec/shared-skills.md)).
- `.claude/settings.json`: turns off the AI attribution that Claude Code adds to commits, as the `commit` skill asks. Each
  repository has its own; `tools/sync_claude.py` does not copy it.
- `tools/`: Python scripts used by CI, each with its tests (`tools/test_*.py`), on the standard library alone except
  the documentation-site generator `tools/make_site.py`, whose dependencies are pinned with their hashes in
  `tools/requirements-site.txt` ([spec](docs/spec/docs-site.md)), the portal's build, which runs that generator
  (`tools/make_portal.py --fetch` does not), and the holiday table generator
  `tools/make_holidays.py`, which imports python-holidays only to write or check the table; its tests run without it
  ([spec](docs/spec/holidays.md)). HERMES and Kairos run it, and the code map generator,
  from their `wip` submodule; wip runs its check on its own documents (`docs-site.json`).
- `CHANGELOG.md` and `tools/versions.py`: the versions of wip and the version checks HERMES and Kairos run at their
  releases ([decision 0005](docs/decisions/0005-coherent-versions.md), [spec](docs/spec/versions.md)).
  `release-please-config.json`, `.release-please-manifest.json` and `version.txt` belong to Release Please, which
  writes the changelog.
- `kotlin/`: the Gradle build of the shared Kotlin Multiplatform modules, one directory per module, on the JVM,
  Android, wasmJs and linuxX64, at the versions of Kairos; HERMES and Kairos include it from their `wip` submodule as a
  Gradle included build ([decision 0006](docs/decisions/0006-shared-kotlin-build.md),
  [spec](docs/spec/shared-kotlin.md)). Its modules today: `holidays`, the public holidays of 13 countries and the
  working-day arithmetic, whose table `tools/make_holidays.py` generates ([spec](docs/spec/holidays.md)),
  `forecast`, the small calculations under the forecasts of both tools ([spec](docs/spec/shared-forecast.md)), and
  `contract`, the files that HERMES and Kairos exchange, with their example files
  ([spec](docs/spec/exchange-contract.md)).

## Releases

wip is released as `vX.Y.Z` (decision 0005, [spec](docs/spec/versions.md)), in two steps:

1. Merge the release pull request "chore(release): wip X.Y.Z" that the workflow "wip release PR" keeps open on `main`.
   Release Please writes it from the commits since the last release: the section of `CHANGELOG.md`, and the version
   (a major when a commit is marked breaking, else a minor when one is a `feat`, else a patch). Never edit that pull
   request, `CHANGELOG.md`, `version.txt` or `.release-please-manifest.json` by hand.
2. Right after, start "wip release" from the Actions tab with that version. It runs the checks, refuses a version that
   breaks the rules (`python3 tools/versions.py wip-release X.Y.Z` says why), then tags and publishes the release.

A tool's release fails when its pin is not the latest wip release of its major: release wip first when `main` has
changes the tools need.

When a tool's release refuses a stale holiday table (its gate runs `wip/tools/make_holidays.py --check` with the
latest python-holidays): run `pip install --upgrade holidays` and `python3 tools/make_holidays.py` here, push the
table in a `fix(holidays)` commit, release wip (a patch), then move the tool's pin ([spec](docs/spec/holidays.md)).

## Language

Everything here is in English, code and comments included. The portal's content is in English and French. The older
French specs of Kairos stay as they are until they change ([decision 0004](docs/decisions/0004-one-specification-format.md)).

## Workflow

1. **Specify first**, as the `spec` skill describes, with its template `.claude/skills/spec/template.md`. Locate code
   with `python3 tools/make_code_map.py --index <filter>` ([spec](docs/spec/code-map.md)), the generator HERMES and
   Kairos run from their `wip` submodule. Tests live in `tools/test_*.py`, and each test
   that proves a requirement starts its docstring with it (`"""shared-skills R5: …"""`); Kotlin tests live in the
   `commonTest` source set of their module, and start their KDoc the same way (`/** shared-kotlin R1: … */`).
2. **Users read the portal**, `skohscripts.github.io/wip/` ([decision 0002](docs/decisions/0002-sites-first.md),
   [spec](docs/spec/portal.md)): what the suite is, its story, progress, roadmap, compatibility, plan and decisions.
3. **Push directly to `main`.** Owner's decision of 2026-12-04, for this repository only: it replaces the pull
   requests of the suite rules. HERMES and Kairos keep them. The one pull request of wip is the release pull request
   (§ Releases).
4. **Commit scopes**: `decisions`, `plan`, `labels`, `ci`, `workflow`, `tools`, `readme`, `portal`, `theme`, `skills`,
   `templates`, `codemap`, `site`, `kotlin` (the Gradle build in `kotlin/`), `holidays`, `contract`, `forecast`.
5. **Commit types choose the version and the changelog** (§ Releases): the subject is the changelog's line, written
   for a tool that moves its pin. `feat` is an addition a tool may use, a shared skill, rule or template included;
   `fix` a correction; a change that forces a tool to change something carries `!` and a `BREAKING CHANGE:` footer
   that says what to change. `docs`, `ci`, `chore`, `test` and `style` are not listed: the plan, the decisions, the
   portal's content and wip's own CI.

## Planning

- **Epics**: each step of the suite plan has an epic here whose sub-issues are the step's issues in all three
  repositories. The plan points to the epics and never lists their issues.
- **Versions** are the milestones: Kairos versions, HERMES phases, and the versions of this repository. Every open issue
  has one, in the three repositories; what will not be done is closed, with its reason in the issue
  ([plan](docs/plan/README.md)).
- **Dates**: none, on purpose ([#15](https://github.com/SKOHscripts/wip/issues/15)); the Gantt counts waves.
- **Gantt**: a workflow refreshes the suite Gantt and the progress every day (`.github/workflows/gantt.yml`,
  [spec](docs/spec/gantt.md)), and the portal republishes them. To see a planning change at once, run
  `python3 tools/make_gantt.py --fetch` and commit `docs/plan/issues.json` and `docs/plan/gantt.md`, or start the
  workflow from the Actions tab.
- Update the plan only when a step's goal or exit criterion changes.

## Checks

```bash
pip install --require-hashes -r tools/requirements-site.txt   # once, in a virtual environment: the site generator, the portal
python3 -m unittest discover -s tools -p 'test_*.py'   # the suite bar's script runs in Node, skipped without it
python3 tools/check_labels.py
python3 tools/make_code_map.py --check   # the specs cite only files, functions and tests that exist
python3 tools/make_gantt.py --check   # the suite Gantt matches its snapshot
python3 tools/make_portal.py --check  # the portal builds: pages in both languages, links, placeholders, decisions
python3 tools/make_site.py --check    # wip's documents: links and anchors, requirement references, decision files
python3 tools/make_theme.py --check   # the theme's CSS matches its tokens, and the sites' stylesheets read only tokens
(cd kotlin && ./gradlew build)       # the shared Kotlin modules on the four targets; needs Java 21 and an Android SDK
```

CI (`.github/workflows/checks.yml`) runs the same checks on every push and pull request, the Kotlin build in a job of
its own.
