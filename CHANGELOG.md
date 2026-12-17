# Changelog

The versions of wip ([decision 0005](docs/decisions/0005-coherent-versions.md), `docs/spec/versions.md`): one section
per release, newest first. A new major starts with "Breaking changes": what HERMES and Kairos must change to move their
`wip` pin to it.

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
