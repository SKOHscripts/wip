# Changelog

The versions of wip ([decision 0005](docs/decisions/0005-coherent-versions.md), `docs/spec/versions.md`): one section
per release, newest first. From 1.7.0, Release Please writes each section from the commits, in its release pull
request: this file is never edited by hand. A new major starts with "BREAKING CHANGES": what HERMES and Kairos must
change to move their `wip` pin to it.

## [1.11.0](https://github.com/SKOHscripts/wip/compare/v1.10.0...v1.11.0) (2026-12-31)


### Features

* **site:** show the images and videos that a page names [[#87](https://github.com/SKOHscripts/wip/issues/87)] ([df8cf32](https://github.com/SKOHscripts/wip/commit/df8cf328e6ee2086392bf52ebf6e05dbb680acd0))


### Bug fixes

* **templates:** name no tool in the version field of the bug form ([fc5b48a](https://github.com/SKOHscripts/wip/commit/fc5b48a8cd6c3d0caaa9bd9855bbca36a9b99584))
* **templates:** say where to read the version in HERMES ([74f85fd](https://github.com/SKOHscripts/wip/commit/74f85fddfd7de0cd9f9fad03a4735b382d5c81cb))

## [1.10.0](https://github.com/SKOHscripts/wip/compare/v1.9.0...v1.10.0) (2026-12-27)


### Features

* **contract:** read and write packs and reports in one module [[#25](https://github.com/SKOHscripts/wip/issues/25)] ([2ff738b](https://github.com/SKOHscripts/wip/commit/2ff738b16a9fad3a189c98d5e9f0fcf5b25e4d53))
* **forecast:** add the random generator by identity [[#81](https://github.com/SKOHscripts/wip/issues/81)] ([fa204c4](https://github.com/SKOHscripts/wip/commit/fa204c4d7108504181cba4859ba7ee550517a606))
* **forecast:** add the shared module, with the percentile rank [[#81](https://github.com/SKOHscripts/wip/issues/81)] ([bbad62f](https://github.com/SKOHscripts/wip/commit/bbad62f7052492e580d5b02860e3ef348deda9ff))
* **forecast:** add the SplitMix64 mix and its constant [[#81](https://github.com/SKOHscripts/wip/issues/81)] ([5329c9a](https://github.com/SKOHscripts/wip/commit/5329c9ab9d166269d9135f44210cdd074f343920))
* **forecast:** add the weighted percentile [[#81](https://github.com/SKOHscripts/wip/issues/81)] ([676a17e](https://github.com/SKOHscripts/wip/commit/676a17ebd69e15aa3c8796c0af585fbfa693f22f))
* **forecast:** add the weighted survival curve [[#81](https://github.com/SKOHscripts/wip/issues/81)] ([c65de61](https://github.com/SKOHscripts/wip/commit/c65de6156c409f3db121cee4f9748ae1db593b0a))


### Bug fixes

* **plan:** count the issues of a phase or a version one by one [[#82](https://github.com/SKOHscripts/wip/issues/82)] ([e40ba9a](https://github.com/SKOHscripts/wip/commit/e40ba9af3087f3cac55dd5e356324dde17f471e8))

## [1.9.0](https://github.com/SKOHscripts/wip/compare/v1.8.0...v1.9.0) (2026-12-26)


### Features

* **skills:** ask for suggestions with figures in the suite rules [[#77](https://github.com/SKOHscripts/wip/issues/77)] ([cdb1362](https://github.com/SKOHscripts/wip/commit/cdb13625fc255d627a6e49127af2d755f9686137))

## [1.8.0](https://github.com/SKOHscripts/wip/compare/v1.7.0...v1.8.0) (2026-12-25)


### Features

* **theme:** soften the ink, add state tints, card edge and Inter [[#74](https://github.com/SKOHscripts/wip/issues/74)] ([4950a2f](https://github.com/SKOHscripts/wip/commit/4950a2fdac139084de5adc169c78ab925ff4612f))

## [1.7.0](https://github.com/SKOHscripts/wip/compare/v1.6.0...v1.7.0) (2026-12-24)


### Features

* **site:** keep at least 2,000 characters of each search entry [[#62](https://github.com/SKOHscripts/wip/issues/62)] ([3df3e71](https://github.com/SKOHscripts/wip/commit/3df3e71276f6d551f98f8d36693f71ce5c78e2bb))
* **skills:** state the release routine in the suite rules [[#67](https://github.com/SKOHscripts/wip/issues/67)] ([3374281](https://github.com/SKOHscripts/wip/commit/3374281009213239eeef45ce766ab39dd3dda133))
* **theme:** add the figures, two-row navigation and folded panel [[#69](https://github.com/SKOHscripts/wip/issues/69)] ([68b6aa7](https://github.com/SKOHscripts/wip/commit/68b6aa74a3f71cb9373960f9ab52c53ce7107261))
* **theme:** soften the black of the dark theme [[#64](https://github.com/SKOHscripts/wip/issues/64)] ([ae4e537](https://github.com/SKOHscripts/wip/commit/ae4e537f44626dcaada233fbba617b33211b9103))

## 1.6.0 (2026-12-21)

Nothing to change in a tool: moving a pin from 1.5.0 needs no change in HERMES or Kairos.

### Added

- `python3 wip/tools/versions.py shared-build --gradle <directory>`: a tool that includes the shared Kotlin build
  checks in its CI that its version catalog and its Gradle wrapper agree with the shared build's (decision 0006, point
  2.5; `docs/spec/shared-kotlin.md` R7).

### Fixed

- Shared Kotlin module `holidays`: the table is regenerated from python-holidays 0.111, which moves one Irish public
  holiday (2001-09-14 added, 2011-09-14 removed). It is the table Kairos 4.8.0 ships (`docs/spec/holidays.md`,
  § Refresh).

## 1.5.0 (2026-12-19)

Nothing changes in what the tools already take from wip: moving a pin from 1.4.0 needs no change in HERMES or Kairos.

### Added

- Suite theme: the font of the printed documents, Noto Sans 2.015 in regular, bold, italic and bold italic, as
  TrueType files with their licence in `theme/print/`. A tool embeds them in the PDF files it writes; the sites do
  not serve them (`docs/spec/theme.md` R10, #61).

## 1.4.0 (2026-12-18)

Nothing changes in what the tools already take from wip: moving a pin from 1.3.0 needs no change in HERMES or Kairos.
Their documentation sites and the suite bar take the suite theme with the pin. A site that draws the suite bar outside
the generator gets the theme's colours from `suite_bar.files()` as before; to show JetBrains Mono it also serves the
files of `suite_bar.fonts()`.

### Added

- Suite theme: one token file `theme/tokens.json`, colours in light and dark, sizes and font faces, and its generator
  `tools/make_theme.py`, which writes `tools/suite/tokens.css`; its `--check` fails when the stylesheet is behind the
  tokens or when a stylesheet of wip holds a literal value (`docs/spec/theme.md`, #1).
- Suite bar: `suite_bar.fonts()`, the font files a site serves under `suite/fonts/`; JetBrains Mono is hosted with its
  licence (#1).
- Portal: the home page shows each tool's latest release and where the suite stands; the progress page opens with what
  is in progress and what comes next (#1).

### Changed

- Documentation-site generator, suite bar and portal are drawn from the theme's tokens; JetBrains Mono replaces IBM
  Plex in the documentation sites (#1).
- Suite bar: `suite_bar.head()` links `tokens.css` first, and `suite_bar.files()` also returns `tokens.css` and
  `theme.css` (#1).
- Portal: its header no longer repeats the `[wip]` link, which the suite bar carries (#1).

## 1.3.0 (2026-12-18)

Nothing changes in what the tools already take from wip: moving a pin from 1.2.0 needs no change in HERMES or Kairos.
A tool whose documents are not in English may add `"lang"` to its `docs-site.json`; a tool that cut the texts of its
own search index to stay within the budget may drop that cut.

### Added

- Documentation-site generator: `docs-site.json` takes `lang`, the language of the tool's documents; the generator
  keeps `search-index.json` within the suite's budget by cutting the entry texts, with a warning; the "map" links
  appear only when "Code map" is among the `sections` (#50).
- Suite bar: its texts in German, Spanish, Italian and Russian; in a page of a language it has no texts in, it is in
  English and says so with `lang="en"` (#45).
- Suite bar: a site may have a sub-site with its own search index, shown as its own group of results; Kairos's
  specifications under `docs/` are the first (#49).
- Shared Kotlin build `kotlin/`, which a tool includes from its `wip` submodule with `includeBuild`, and its `kotlin`
  job in wip's checks ([decision 0006](docs/decisions/0006-shared-kotlin-build.md), #23).
- Shared Kotlin module `holidays`: public holidays of 13 countries and working-day arithmetic, moved from Kairos, with
  its table generator `tools/make_holidays.py` (#24).

### Changed

- Code map: only a `wip` folder at the top of a source directory is skipped as the pinned submodule (#23).

## 1.2.0 (2026-12-18)

Moving a pin from 1.1.0: a tool that builds its site with the generator adds `"site"` to its `docs-site.json`
(`"hermes"` or `"Kairos"`), since the pages' own search field is replaced by the suite bar's; without the key the pages
still build, with no bar and no search field. Nothing else changes in what the tools take from wip.

### Added

- Documentation-site generator: the pages show the suite bar, with the search across the sites and the shared light or
  dark choice, when `docs-site.json` sets `site` (#42).
- Documentation-site generator: a spec with no `Status:` line of the suite format has no badge and is in no count, and
  the home page says how many there are; a README link to one of its own headings below the introduction goes to the
  repository (#44).

### Changed

- Documentation-site generator: the search field of the pages is the suite bar's; the results are grouped by site, no
  longer by section (#42).
- Documentation-site generator: an image from another origin fails the build, except in the home description taken
  from the README, where it is left out, as is indented HTML (#44).
- Decision 0005: the release gate of Kairos starts with 4.8.0 (#34).

## 1.1.0 (2026-12-17)

Nothing changes in what the tools already take from wip: moving a pin from 1.0.0 needs no change in HERMES or Kairos.

### Added

- Documentation-site generator `tools/make_site.py`, set by each tool's `docs-site.json` (repository URL from
  `code-map.json`), with its pinned dependencies `tools/requirements-site.txt`; wip's checks run its `--check` in
  place of the link check (#18).
- Suite bar and search across the three sites (`tools/suite/`, `tools/suite_bar.py`): one search index format for the
  sites, the portal shows the bar and publishes its index, and HERMES and Kairos take it from their `wip` submodule
  (#21).
- Portal: compatibility page of the releases of HERMES and Kairos, derived every day from their tags (#36).

### Fixed

- Portal: HERMES and Kairos are bold links on the home page, without their asterisks (#41).

## 1.0.0 (2026-12-14)

The first release. HERMES and Kairos pin it from their `wip` submodule (decision 0003).

### Added

- Suite rules (`.claude/suite.md`) and the shared Claude Code skills `spec` (with the spec template), `commit` and
  `monte-carlo`, copied into each tool and checked by `tools/sync_claude.py`.
- Issue forms (bug, planned work, decision) and the pull-request template of the suite, copied and checked the same
  way.
- Common labels (`.github/labels.json`), applied to each repository by `tools/apply_labels.py`.
- Code map generator `tools/make_code_map.py`, set by each tool's `code-map.json`: index, spec/code check and page.
- Version checks `tools/versions.py`: `suite.json` of each tool and the release gate of decision 0005.
- Portal, plan, suite Gantt and decisions 0001 to 0005.
