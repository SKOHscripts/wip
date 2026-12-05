# Suite Gantt

_Role: order the open work of the three repositories in waves, without dates, and show it as one Gantt chart. Files
covered: `tools/make_gantt.py`, `docs/plan/issues.json`, `docs/plan/gantt.md`, `.github/workflows/checks.yml`. Tests:
`tools/test_make_gantt.py`._

Status: specified on 2026-12-05, not implemented. Ticket: to be opened in SKOHscripts/wip (step 1, foundations).

## 1. Business need

### Problem and goal

The suite is planned across three repositories (wip, HERMES, Kairos) with labels, milestones and "blocked by" links
([plan](../plan/README.md)). Nothing shows the whole order at a glance: what can start now, what comes next, where
the HERMES phases and the Kairos versions fall against the suite steps. The GitHub Project that gathers the three
repositories has a roadmap view, but it needs dates, and dates are deferred
([#15](https://github.com/SKOHscripts/wip/issues/15)).

The goal is a Gantt chart whose horizontal axis is a **wave** instead of a date. Wave 1 holds what can start now;
an issue sits in the wave after its last blocker. When dates come, a wave becomes a period and the chart gets a
calendar, without changing the order.

### Users and roles

- **Owner**: reads the chart to choose what to start, plans the Kairos versions and the HERMES phases from it, and
  refreshes it after changing issues.
- **Contributor or coding agent**: reads the chart to see where an issue stands and what it waits for.

### Requirements

- **R1.** When run with `--fetch`, the tool reads every open issue of SKOHscripts/wip, SKOHscripts/hermes and
  SKOHscripts/Kairos (pull requests excluded) with its title, labels, milestone and "blocked by" issues, and writes
  them to `docs/plan/issues.json`, sorted by repository then number, so that two fetches of the same state give the
  same file.
- **R2.** When it generates the chart, the tool gives every scheduled issue a wave: 1 when nothing open blocks it,
  otherwise one more than the highest wave among its blockers.
- **R3.** An issue in an ordered milestone is also blocked by every scheduled issue of the nearest earlier milestone
  of the same repository that has one. HERMES milestones are ordered by their phase number (`Phase N - …`); Kairos
  milestones by their version (`X.Y.Z`). `Backlog`, and any milestone that matches neither form, is not ordered.
- **R4.** An issue labelled `epic` is not a row: its step is the section that holds its sub-issues.
- **R5.** An issue labelled `deferred`, or blocked directly or through other issues by a deferred issue, gets no wave.
  It is listed in a "Deferred" table with what holds it.
- **R6.** The tool writes `docs/plan/gantt.md`: a Mermaid Gantt chart whose axis counts waves, one section per group,
  then a table per wave that links each issue, then the "Deferred" table. Groups: for wip, the `suite: N` step; for
  HERMES and Kairos, the milestone, in milestone order, `Backlog` and "no milestone" last.
- **R7.** In the chart, an issue labelled `decision` is highlighted, and each Kairos version gets a milestone marker
  at the end of the last wave of its issues.
- **R8.** When the "blocked by" links and the milestone order form a cycle, the tool writes nothing, prints the
  issues of the cycle and exits with status 1.
- **R9.** When run with `--check`, the tool rebuilds the chart from `docs/plan/issues.json` and exits with status 1
  if `docs/plan/gantt.md` differs, naming the command that refreshes it. CI runs this check on every push.

### Business rules and data

- A blocker that is closed, or that is not in the snapshot (another repository, or not an issue), never delays
  anything.
- A milestone with no scheduled issue is skipped by R3: the next milestone is ordered after the previous non-empty one.
- `docs/plan/issues.json` holds public issue data only: repository, number, title, labels, milestone title and
  blockers as `repository#number`. No body, no author, no date.
- Rows read `repository#number title`, the title cut at 60 characters with `…`.

### Errors and edge cases

- `gh` missing or not authenticated during `--fetch`: the tool prints the `gh` error and exits with status 1 without
  touching the snapshot.
- An empty snapshot gives a chart with no section and a sentence saying there is no open work.
- A title containing `:` or `#`, which Mermaid reads as syntax, is escaped so that the chart still renders.

### Non-functional requirements

- Python standard library only, like the other scripts of `tools/` (`--fetch` calls the `gh` command line).
- Generation is offline and deterministic: the same snapshot always gives the same file, byte for byte.

### Success criteria

- R1: two fetches written from the same API answers give identical files, sorted (`tools/test_make_gantt.py::test_snapshot_is_sorted_and_stable`).
- R2: a chain of three issues gets waves 1, 2, 3; a closed or unknown blocker leaves wave 1 (`tools/test_make_gantt.py::test_waves_follow_blockers`).
- R3: a HERMES Phase 2 issue comes after the Phase 1 issues, an empty Phase between is skipped, and `Backlog` is not ordered (`tools/test_make_gantt.py::test_milestones_are_ordered`).
- R4: an epic is not a row (`tools/test_make_gantt.py::test_epics_are_not_rows`).
- R5: a deferred issue and an issue it blocks are in the Deferred table, with no wave (`tools/test_make_gantt.py::test_deferred_issues_have_no_wave`).
- R6, R7: the generated Markdown holds the expected sections, rows, decision highlight, version markers and tables (`tools/test_make_gantt.py::test_render_markdown`).
- R8: a cycle exits with status 1 and names its issues (`tools/test_make_gantt.py::test_cycle_is_reported`).
- R9: `--check` passes on a fresh chart and fails on a stale one (`tools/test_make_gantt.py::test_check_detects_stale_chart`).

### Out of scope / deferred

- **Dates and durations**: the axis counts waves, not weeks (owner's choice of 2026-12-05). Dates stay
  [#15](https://github.com/SKOHscripts/wip/issues/15).
- **Writing to the GitHub Project**: its API needs a token this tooling does not have; the Project keeps its own
  views.
- **Scheduled refresh** by a workflow: the owner refreshes by hand after planning changes. A scheduled run can come
  later in its own issue.
- **Creating Kairos milestones**: the chart shows the milestones that exist. Kairos plans its versions in its own
  repository (`docs/ROADMAP.md` there).

## 2. Technical solution

### Design

`tools/make_gantt.py`, one module:

- `fetch()` calls `gh api` for `repos/SKOHscripts/<repo>/issues?state=open` (paged with `per_page=100&page=N`) and
  `repos/SKOHscripts/<repo>/issues/<n>/dependencies/blocked_by`, and returns the snapshot.
- `schedule(snapshot)` builds the blocking graph (links, then the milestone order of R3), sets aside epics and
  deferred issues, and computes waves by a topological sort; it raises `CycleError` with the cycle's issues.
- `render(snapshot, plan)` returns the Markdown of `docs/plan/gantt.md`.
- `main(argv)` handles `--fetch`, `--check` and the default (generate).

### Interfaces

Command line, from the repository root:

```bash
python3 tools/make_gantt.py --fetch   # refresh docs/plan/issues.json from GitHub, then regenerate
python3 tools/make_gantt.py           # regenerate docs/plan/gantt.md from the snapshot
python3 tools/make_gantt.py --check   # CI: fail if the chart is stale
```

The chart uses Mermaid's `dateFormat X` (seconds since the epoch) with `axisFormat %s` and `tickInterval 1second`:
wave *n* spans from second *n* to second *n + 1*, so the axis reads 1, 2, 3 and no calendar appears.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `tools/make_gantt.py::fetch` | `tools/test_make_gantt.py::test_snapshot_is_sorted_and_stable` |
| R2, R3, R4, R5, R8 | `tools/make_gantt.py::schedule` | `tools/test_make_gantt.py::test_waves_follow_blockers`, `test_milestones_are_ordered`, `test_epics_are_not_rows`, `test_deferred_issues_have_no_wave`, `test_cycle_is_reported` |
| R6, R7 | `tools/make_gantt.py::render` | `tools/test_make_gantt.py::test_render_markdown` |
| R9 | `tools/make_gantt.py::main`, `.github/workflows/checks.yml` | `tools/test_make_gantt.py::test_check_detects_stale_chart` |

### Decisions and pitfalls

- **Waves, not relative weeks** (owner, 2026-12-05): no estimate is needed. Rejected: S/M/L sizes and a weekly
  capacity, which would ask for estimates nobody has yet.
- **Milestones are ordered** (2026-12-05): with "blocked by" links alone, the HERMES cutover (Phase 6) falls in wave 1
  next to the inventory, because the phases carry few links. Rejected: links only.
- **A committed snapshot** (2026-12-05): generation and its CI check stay offline and deterministic, and a planning
  change shows as a diff. Rejected: fetching in CI at every push, which makes the check depend on the network and
  fail whenever an issue changes.
- **Mermaid in Markdown** (2026-12-05): GitHub renders it, and wip has no site yet. The portal
  ([#20](https://github.com/SKOHscripts/wip/issues/20)) can show the same file later. Rejected: a generated HTML page
  or an external artifact.
- **Pitfall**: Mermaid reads `:` in a task name as the separator of its data; the title is escaped.

### Open questions

- None once this spec is approved.

### Impacts on existing specs

- `docs/plan/README.md`: the "Dates" rule links to the chart, and the order section names `tools/make_gantt.py`.
- `CLAUDE.md`: "Checks" adds `python3 tools/make_gantt.py --check`; "Planning" says to refresh the chart after a
  planning change.
- `.github/workflows/checks.yml`: one more step, the R9 check.
