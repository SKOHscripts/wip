# Common labels

_Role: keep the label families common to the three repositories of the suite (type, state, suite step) in step with
the one file that defines them. Files covered: `.github/labels.json`, `tools/check_labels.py`,
`tools/apply_labels.py`, `.github/workflows/labels.yml`. Tests: `tools/test_check_labels.py`,
`tools/test_apply_labels.py`._

Status: implemented on 2026-12-14. Ticket: [#8](https://github.com/SKOHscripts/wip/issues/8).

## 1. Business need

### Problem and goal

The common labels were created by hand in wip, HERMES and Kairos on 2026-12-04. A label added or recoloured in
`.github/labels.json` would have to be changed by hand three times, and the copies would drift. Goal: each repository
applies the file to itself, on a schedule and on demand, with its own `GITHUB_TOKEN`, so that no personal token is
shared between repositories. Domain labels stay local and are never touched.

### Users and roles

- **Maintainer**: edits `.github/labels.json` in wip; the tools pick the change up when their `wip` pin moves.
- **Workflow**: the labels workflow of each repository, with that repository's `GITHUB_TOKEN`.

### Requirements

- **R1.** The labels applied are those of `.github/labels.json` in the wip checkout that holds the script: wip itself,
  or the `wip` submodule of a tool at its pinned commit.
- **R2.** For each label of the file, the repository ends with a label of that name, colour and description: created
  when missing, updated when it exists.
- **R3.** No label is ever deleted: a label of the repository missing from the file is kept.
- **R4.** `--dry-run` prints the commands and changes nothing.
- **R5.** An invalid file (the rules of `tools/check_labels.py`) applies nothing and exits with 1. A failed call is
  counted, the other labels are still applied, and the command exits with 1.
- **R6.** A workflow in each of the three repositories runs the script every week, on demand, and in wip when the file
  changes on `main`, with the repository's own `GITHUB_TOKEN` and the `issues: write` permission only.

### Business rules and data

- `.github/labels.json`: a list of `{name, color, description}`, checked by `tools/check_labels.py`.
- Summary line: `labels: <n> label(s) applied to <owner/name>, <k> failure(s)`.

### Errors and edge cases

- A label whose name differs only in case: GitHub matches names without case, so it is updated, renamed to the file's
  case.
- `gh` missing or not authenticated: each call fails; the command exits with 1 and the workflow run is red.

### Non-functional requirements

- Python standard library and the `gh` command line, present on GitHub's runners.

### Success criteria

- R1: `tools/test_apply_labels.py::ApplyLabelsTest::test_source_is_own_checkout`.
- R2, R3: `tools/test_apply_labels.py::ApplyLabelsTest::test_upserts_each_label_and_never_deletes`.
- R4: `tools/test_apply_labels.py::ApplyLabelsTest::test_dry_run_runs_nothing`.
- R5: `tools/test_apply_labels.py::ApplyLabelsTest::test_invalid_file_applies_nothing`,
  `tools/test_apply_labels.py::ApplyLabelsTest::test_failed_call_exits_1`.
- R6: the workflows `.github/workflows/labels.yml` of wip, HERMES and Kairos; checked by reading them, not by a test.

### Out of scope / deferred

- Domain labels: local to each repository.
- Deleting or renaming a common label: done by hand in the three repositories, then in the file.

## 2. Technical solution

### Design

- `tools/apply_labels.py`: `commands(labels, repo)` builds one `gh label create <name> --color … --description …
  --force` per label, which creates the label or updates the existing one; `main()` validates the file with
  `check_labels.problems`, then runs (or prints, with `--dry-run`) each command.
- `.github/workflows/labels.yml` in wip runs `python3 tools/apply_labels.py --repo "$GITHUB_REPOSITORY"`; HERMES and
  Kairos run `python3 wip/tools/apply_labels.py` after a checkout with `submodules: true`.

### Data model and migrations

None.

### Interfaces

| Command | Effect | Exit code |
|---|---|---|
| `python3 tools/apply_labels.py --repo OWNER/NAME` | Create or update each common label | 0, 1 on an invalid file or a failed call |
| `python3 tools/apply_labels.py --repo OWNER/NAME --dry-run` | Print the commands | 0, 1 on an invalid file |

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `tools/apply_labels.py::LABELS` | `tools/test_apply_labels.py::ApplyLabelsTest::test_source_is_own_checkout` |
| R2, R3 | `tools/apply_labels.py::commands` | `tools/test_apply_labels.py::ApplyLabelsTest::test_upserts_each_label_and_never_deletes` |
| R4, R5 | `tools/apply_labels.py::main` | `tools/test_apply_labels.py::ApplyLabelsTest` |
| R6 | `.github/workflows/labels.yml` | — |

### Decisions and pitfalls

- **Each repository applies the file to itself** (2026-12-14): its own `GITHUB_TOKEN` can write its labels, so no
  personal token is shared, as #8 asks. Rejected: one workflow in wip writing the three repositories, which needs a
  personal token with access to all three.
- **`gh label create --force` rather than the REST API by hand**: one call creates or updates, and `gh` is on every
  runner. Rejected: a third-party label-sync action, which deletes unknown labels unless configured otherwise.
- **Weekly, not daily**: the file changes rarely, and a tool takes a change only when its pin moves.

### Open questions

None.

### Impacts on existing specs

None.
