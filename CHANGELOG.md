# Changelog

The versions of wip ([decision 0005](docs/decisions/0005-coherent-versions.md), `docs/spec/versions.md`): one section
per release, newest first. A new major starts with "Breaking changes": what HERMES and Kairos must change to move their
`wip` pin to it.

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
