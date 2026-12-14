# Shared issue forms and pull-request template

_Role: write the issue forms and the pull-request template of the suite once, in wip, and keep an identical copy of them
in HERMES and Kairos, checked in their CI. Files covered: `.github/ISSUE_TEMPLATE/bug_report.yml`,
`.github/ISSUE_TEMPLATE/planned_work.yml`, `.github/ISSUE_TEMPLATE/decision.yml`, `.github/pull_request_template.md`,
`tools/sync_claude.py`. Tests: `tools/test_templates.py`, `tools/test_sync_claude.py`._

Status: implemented on 2026-12-14. Ticket: [#9](https://github.com/SKOHscripts/wip/issues/9).

## 1. Business need

### Problem and goal

Kairos had five issue forms and a pull-request template, HERMES a pull-request template only, wip none. The two PR
templates asked for the same things in different words, and a rule of the suite (no AI attribution, approval of a new
spec, a test citing its requirement) was in one and not the other. GitHub reads the templates from each repository's
own `.github/`, so each repository needs the files in place.

Goal: one set of templates, written in wip, copied into each tool and checked in its CI like the shared Claude Code
files ([decision 0003](../decisions/0003-one-pin-per-tool.md), point 2). A repository adds its own parts without
editing the common text.

### Users and roles

- **Reporter**: anyone who opens an issue in one of the three repositories.
- **Contributor**: opens a pull request, or a planned-work or decision issue.
- **Template maintainer**: edits a template, in wip only. **Tool maintainer**: refreshes the copies with the pin.

### Requirements

- **R1.** wip holds three issue forms: a bug report (summary, steps, expected, actual, version and platform required;
  logs and anything else optional; label `bug`), planned work (context, need, done when) and a decision to take
  (context, options with a recommendation, done when; label `decision`).
- **R2.** wip holds one pull-request template whose sections are, in order: summary with `Closes #`, added, changed,
  removed, decisions, spec and documentation, verification, commits, notes for the reviewer. Its verification sends
  the contributor to the checks of the repository's `CLAUDE.md`.
- **R3.** No template names a tool, and each says it is maintained in wip and never edited in a copy.
- **R4.** A repository adds its own parts in files of its own, never inside a common file: its own issue forms next
  to the common ones (for example a feedback form), its `ISSUE_TEMPLATE/config.yml`, and its checks, languages and
  site rules in its `CLAUDE.md`, which the PR template points to. The copy and the check leave these files alone.
- **R5.** `python3 wip/tools/sync_claude.py --into <root>` copies the PR template and each issue form of wip into
  `<root>/.github/`, and `--check` reports each one that is missing or differs, with the same exit codes as the
  shared skills (`docs/spec/shared-skills.md`, R5 to R7).

### Business rules and data

- **Common template**: `.github/pull_request_template.md` and every file of `.github/ISSUE_TEMPLATE/` in wip. wip has
  no `config.yml`, so each repository keeps its own.
- **Own template**: a file of a tool's `.github/ISSUE_TEMPLATE/` that wip does not have.

### Errors and edge cases

- A tool's own form with the name of a common one (today Kairos `bug_report.yml` and `planned_work.yml`): the copy
  replaces it; the check reports it until then.
- A common form removed from wip: its old copy stays in the tools and the check does not see it, as for a removed skill
  (`docs/spec/shared-skills.md`, Out of scope).

### Non-functional requirements

- Python standard library only; no YAML parser: the tests read the forms as text.
- English only: the templates are read by users of every language, like the issues.

### Success criteria

- R1: `tools/test_templates.py::TemplatesTest::test_forms_and_fields`.
- R2: `tools/test_templates.py::TemplatesTest::test_pr_template_sections_in_order`.
- R3: `tools/test_templates.py::TemplatesTest::test_name_no_tool_and_say_where_maintained`.
- R4, R5: `tools/test_sync_claude.py::SyncClaudeTest::test_templates_are_copied_and_checked`.

### Out of scope / deferred

- **Labels**: `.github/labels.json` and their workflow ([#8](https://github.com/SKOHscripts/wip/issues/8),
  `docs/spec/labels.md`).
- **Marked regions inside a common template** that a tool fills in: rejected (Decisions).

## 2. Technical solution

### Design

- The four files above, merged from the Kairos forms and the PR templates of HERMES and Kairos: what was particular
  to one tool (its platforms, its areas, its checklists) is left to the tool's own forms and `CLAUDE.md`.
- `tools/sync_claude.py`: `single_files(source)` lists the suite rules, the PR template and each issue form of wip;
  `plan()` compares each with the tool's copy only when wip has it, so a tool's own forms are never reported or
  deleted.

### Data model and migrations

None.

### Interfaces

The commands of `docs/spec/shared-skills.md` § Interfaces: one copy and one check cover the skills, the suite rules and
the templates.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/planned_work.yml`, `.github/ISSUE_TEMPLATE/decision.yml` | `tools/test_templates.py::TemplatesTest::test_forms_and_fields` |
| R2 | `.github/pull_request_template.md` | `tools/test_templates.py::TemplatesTest::test_pr_template_sections_in_order` |
| R3 | the four templates | `tools/test_templates.py::TemplatesTest::test_name_no_tool_and_say_where_maintained` |
| R4, R5 | `tools/sync_claude.py::single_files`, `tools/sync_claude.py::plan` | `tools/test_sync_claude.py::SyncClaudeTest::test_templates_are_copied_and_checked` |

### Decisions and pitfalls

- **A repository adds its own parts in files of its own** (2026-12-14, owner's choice): own forms next to the common
  ones, checks in `CLAUDE.md`. Rejected: a marked region inside a common template that the check skips, more code
  for a few lines.
- **The same tool copies the templates and the Claude Code files** (2026-12-14): one command and one CI step per tool,
  one pin. `sync_claude.py` keeps its name, which is already in the tools' documentation.
- **The bug form asks for the platform as free text**, not a list: the platforms differ between the tools.
- **Planned work carries no type label**: it may be an enhancement, a bug, documentation or infrastructure; the form
  says to add one.

### Open questions

None.

### Impacts on existing specs

- `docs/spec/shared-skills.md`: the copy and the check also cover the templates; its source is the root of wip.
