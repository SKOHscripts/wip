# Suite Gantt

_Role: order the open work of the three repositories in waves, without dates, show it as one Gantt chart with the
overall progress, and keep both up to date every day for the portal. Files covered: `tools/make_gantt.py`,
`docs/plan/issues.json`, `docs/plan/gantt.md`, `.github/workflows/checks.yml`, `.github/workflows/gantt.yml`. Tests:
`tools/test_make_gantt.py`._

Status: implemented on 2026-12-05. Tickets: [#28](https://github.com/SKOHscripts/wip/issues/28) (chart),
[#30](https://github.com/SKOHscripts/wip/issues/30) (progress, daily refresh). Amended on 2026-12-06: the progress
and the chart left the README for the [portal](portal.md) (R11 withdrawn).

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

The chart and the overall progress belong where visitors look first, kept up to date every day without anyone
running a command (owner's request of 2026-12-05). Since 2026-12-06, that place is the portal's progress page
([portal spec](portal.md), [decision 0002](../decisions/0002-sites-first.md)); the README only links to it.

### Users and roles

- **Owner**: reads the chart to choose what to start, plans the Kairos versions and the HERMES phases from it, and
  refreshes it after changing issues.
- **Contributor or coding agent**: reads the chart to see where an issue stands and what it waits for.
- **Visitor**: reads the progress and the chart on the portal to see how far the suite has come.

### Requirements

- **R1.** When run with `--fetch`, the tool reads every open issue of SKOHscripts/wip, SKOHscripts/hermes and
  SKOHscripts/Kairos (pull requests excluded) with its title, labels, milestone and open "blocked by" issues, and writes
  them to `docs/plan/issues.json`, sorted by repository then number, so that two fetches of the same state give the
  same file.
- **R2.** When it generates the chart, the tool gives every scheduled issue a wave: 1 when nothing open blocks it,
  otherwise one more than the highest wave among its blockers.
- **R3.** An issue in an ordered milestone is also blocked by every scheduled issue of the nearest earlier milestone
  of the same repository that has one. A milestone named `Phase N - …` (HERMES phases) is ordered by N, one named
  `X.Y.Z` (Kairos and wip versions) by its version. A milestone that matches neither form, such as the former
  `Backlog`, is not ordered.
- **R4.** An issue labelled `epic` is not a row: its step is the section that holds its sub-issues.
- **R5.** An issue labelled `deferred`, or blocked directly or through other issues by a deferred issue, gets no wave.
  It is listed in a "Deferred" table with what holds it.
- **R6.** The tool writes `docs/plan/gantt.md`: a Mermaid Gantt chart whose axis counts waves, one section per group,
  then a table per wave that links each issue, then the "Deferred" table. Groups: for wip, the `suite: N` step; for
  HERMES and Kairos, the milestone, in milestone order, `Backlog` and "no milestone" last. A wip issue without a
  step goes to "outside the steps", after the steps. The axis shows 59 waves at most: beyond, the tool writes nothing
  and exits with status 1.
- **R7.** In the chart, an issue labelled `decision` is highlighted, and each Kairos version gets a milestone marker
  at the end of the last wave of its issues.
- **R8.** When the "blocked by" links and the milestone order form a cycle, the tool writes nothing, prints the
  issues of the cycle and exits with status 1.
- **R9.** When run with `--check`, the tool rebuilds the chart from `docs/plan/issues.json` and exits with status 1
  if `docs/plan/gantt.md` differs, naming the stale file and the command that refreshes it. CI runs this check on
  every push.
- **R10.** The snapshot also holds the progress, and `docs/plan/gantt.md` shows it as a table, one row per part,
  before the chart (the portal shows the same table, [portal spec](portal.md) R2): each suite step (the closed and total sub-issues of its epic), each HERMES phase
  (closed and total issues of its milestone, open or closed), and each Kairos version still open (the same count). A row reads a
  10-character bar, a percentage rounded down, and "closed / total"; a part without issues reads a dash and "0 / 0".
- **R11.** Withdrawn on 2026-12-06 (owner): the README no longer holds a generated section; it links to the portal's
  progress page ([portal spec](portal.md) R6).
- **R12.** A workflow runs `--fetch` every day and on demand, and commits the snapshot and the chart to `main` only
  when one of them changed. It needs no secret. Each run republishes the portal ([portal spec](portal.md) R1). The
  same run refreshes the compatibility table of the portal and commits it apart ([portal spec](portal.md) R9).

### Business rules and data

- A blocker that is closed, that is not in the snapshot (another repository, or not an issue), or that is an epic,
  never delays anything.
- A milestone with no scheduled issue is skipped by R3: the next milestone is ordered after the previous non-empty one.
- `docs/plan/issues.json` holds public issue data only: repository, number, title, labels, milestone title and
  blockers as `repository#number`. No body, no author, no date.
- Rows read `repository#number title`, the title cut at 60 characters with `…`.
- Progress counts an epic's sub-issue summary (`sub_issues_summary`), and the issues of a milestone one by one, pull
  requests left out: never the counters of the milestone (§ Decisions). A closed Kairos version is history and leaves
  the table; a closed HERMES phase stays, at 100 %. `Backlog` and any unordered milestone are not progress.

### Errors and edge cases

- `gh` missing or not authenticated during `--fetch`: the tool prints the `gh` error and exits with status 1 without
  touching the snapshot.
- An empty snapshot gives a chart with no section and a sentence saying there is no open work.
- The daily run fails like `--fetch` (gh error, cycle, too many waves): the workflow run is red, GitHub notifies the
  owner, and nothing is committed.
- A title containing `:`, `;` or `#`, which Mermaid reads as syntax, is rewritten in the chart (`:` becomes ` -`,
  `;` becomes `,`, `#` becomes `№`, so rows read `wip№8`); the tables keep the exact title, `|` escaped.

### Non-functional requirements

- Python standard library only (`--fetch` calls the `gh` command line).
- Generation is offline and deterministic: the same snapshot always gives the same file, byte for byte.

### Success criteria

- R1: two fetches written from the same API answers give identical files, sorted (`tools/test_make_gantt.py::test_snapshot_is_sorted_and_stable`).
- R2: a chain of three issues gets waves 1, 2, 3; a closed or unknown blocker leaves wave 1 (`tools/test_make_gantt.py::test_waves_follow_blockers`).
- R3: a HERMES Phase 2 issue comes after the Phase 1 issues, an empty Phase between is skipped, and `Backlog` is not ordered (`tools/test_make_gantt.py::test_milestones_are_ordered`).
- R4: an epic is not a row (`tools/test_make_gantt.py::test_epics_are_not_rows`).
- R5: a deferred issue and an issue it blocks are in the Deferred table, with no wave (`tools/test_make_gantt.py::test_deferred_issues_have_no_wave`).
- R6, R7: the generated Markdown holds the expected sections, rows, decision highlight, version markers and tables (`tools/test_make_gantt.py::test_render_markdown`); an empty snapshot gives a sentence (`tools/test_make_gantt.py::test_empty_snapshot`); 61 waves exit with status 1 (`tools/test_make_gantt.py::test_too_many_waves`).
- R8: a cycle exits with status 1 and names its issues (`tools/test_make_gantt.py::test_cycle_is_reported`).
- R9: `--check` passes on a fresh chart and fails when it is stale (`tools/test_make_gantt.py::test_check_detects_stale_chart`), and the committed one is fresh (`tools/test_make_gantt.py::test_repository_chart_is_fresh`).
- R10: progress is fetched from the epics and the issues of the ordered milestones, whatever the counters of these say, closed Kairos versions left out (`tools/test_make_gantt.py::test_progress_is_fetched`); bars, rounding and empty parts (`tools/test_make_gantt.py::test_progress_table`).
- R12: the workflow is scheduled daily and on demand, and commits only on change (`tools/test_make_gantt.py::test_refresh_workflow`).

### Out of scope / deferred

- **Dates and durations**: the axis counts waves, not weeks (owner's choice of 2026-12-05). Dates stay
  [#15](https://github.com/SKOHscripts/wip/issues/15).
- **Writing to the GitHub Project**: its API needs a token this tooling does not have; the Project keeps its own
  views.
- **Refresh on every issue change**: set aside on 2026-12-05 (R12 runs daily). A change in HERMES or Kairos can only
  start a wip workflow with a personal token stored in the three repositories.
- **Creating Kairos milestones**: the chart shows the milestones that exist. Kairos plans its versions in its own
  repository (`docs/ROADMAP.md` there).

## 2. Technical solution

### Design

`tools/make_gantt.py`, one module:

- `fetch()` calls `gh api` for `repos/SKOHscripts/<repo>/issues?state=open` (`issues_of`, paged with
  `per_page=100&page=N`) and `repos/SKOHscripts/<repo>/issues/<n>/dependencies/blocked_by`, and returns the snapshot;
  `fetch_progress()` adds `progress` from `repos/SKOHscripts/wip/issues?labels=epic&state=all`,
  `repos/SKOHscripts/<repo>/milestones` and the issues of each milestone (`issues_of`, `milestone=<n>&state=all`).
- `schedule(snapshot)` builds the blocking graph (links, then the milestone order of R3 through `milestone_order`),
  sets aside epics and deferred issues, and computes waves by a depth-first search; it raises `CycleError` with the
  cycle's issues.
- `render(snapshot, plan)` returns the Markdown of `docs/plan/gantt.md` from `render_progress` (table and `bar`) and
  `render_chart` (sections from `group_of`); `render_chart` raises `TooManyWaves` beyond `MAX_WAVES`.
- `main(argv)` handles `--fetch`, `--check` and the default (generate), and writes nothing when any step fails.
- `.github/workflows/gantt.yml` runs `--fetch` at 05:23 UTC every day and from the Actions tab, with the built-in
  token (`GH_TOKEN`, `contents: write`), then `python3 tools/make_portal.py --fetch` ([portal spec](portal.md) R9),
  then commits as `github-actions[bot]` and pushes when `git diff` is not empty: the Gantt files in one commit
  (`[#30]`), `portal/compatibility.json` in another (`[#36]`), each only when it changed. A failed step commits
  neither.

### Interfaces

Command line, from the repository root:

```bash
python3 tools/make_gantt.py --fetch   # refresh docs/plan/issues.json from GitHub, then regenerate
python3 tools/make_gantt.py           # regenerate docs/plan/gantt.md from the snapshot
python3 tools/make_gantt.py --check   # CI: fail if the chart is stale
```

Mermaid has no dateless axis. Wave *n* spans from second *n* to second *n + 1* of an arbitrary minute
(`2000-01-01 00:00:SS`, `dateFormat YYYY-MM-DD HH:mm:ss`), and the axis shows only the seconds (`axisFormat %-S`,
`tickInterval 1second`): it reads 1, 2, 3, whatever the reader's time zone, and no calendar appears. A Kairos version
marker is a zero-length `milestone` task at the end of its last wave.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `tools/make_gantt.py::fetch`, `gh_api` | `tools/test_make_gantt.py::test_snapshot_is_sorted_and_stable` |
| R2, R3, R4, R5, R8 | `tools/make_gantt.py::schedule`, `milestone_order` | `tools/test_make_gantt.py::test_waves_follow_blockers`, `test_milestones_are_ordered`, `test_epics_are_not_rows`, `test_deferred_issues_have_no_wave`, `test_cycle_is_reported` |
| R6, R7 | `tools/make_gantt.py::render`, `group_of`, `chart_text` | `tools/test_make_gantt.py::test_render_markdown`, `test_empty_snapshot`, `test_too_many_waves` |
| R9 | `tools/make_gantt.py::main`, `.github/workflows/checks.yml` | `tools/test_make_gantt.py::test_check_detects_stale_chart`, `test_repository_chart_is_fresh` |
| R10 | `tools/make_gantt.py::fetch_progress`, `issues_of`, `render_progress`, `bar` | `tools/test_make_gantt.py::test_progress_is_fetched`, `test_progress_table` |
| R12 | `.github/workflows/gantt.yml` | `tools/test_make_gantt.py::test_refresh_workflow` |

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
- **Axis in seconds of a minute** (2026-12-05): tried first, `dateFormat X` (seconds since the epoch) made Mermaid
  ignore every start date and draw each bar from 0; the seconds of a fixed minute parse, and keep the axis free of
  time zones. Its cost is the 59-wave limit, far above the 10 waves of the first chart.
- **Milestones in wip too** (owner, 2026-12-22): every open issue of the suite has a milestone, so wip has its versions,
  ordered by R3 like those of Kairos. The chart still groups the issues of wip by step (R6), and the progress table
  does not count its versions (R10): a step says more than a version of wip.
- **Kairos milestones** (2026-12-05): the owner approved versions 4.7.0 to 4.10.0 for the suite issues of Kairos;
  the owner created them the same day, and the chart shows them since the next fetch.
- **Daily refresh, committed to `main`** (owner, 2026-12-05): a scheduled run needs only the built-in token, because
  the three repositories are public, and a direct commit follows the repository's rule (decision of 2026-12-04).
  Rejected: a refresh on every issue change (a personal token in three repositories), a weekly run (up to a week
  late), a pull request per refresh (the README stays stale until someone merges).
- **Progress and chart side by side** (owner, 2026-12-05): the progress table says how far the suite has come, the
  chart what comes next. Rejected: the table alone with a link, and the chart alone. They first sat on the README;
  since 2026-12-06 they are on the portal and the README links there (owner, [decision 0002](../decisions/0002-sites-first.md)).
  Rejected then: keeping the table on the README as well, a second copy for the same readers.
- **No refresh date in the chart** (2026-12-05): a date would change every day and make the workflow commit daily
  even when nothing moved; the commit history dates each change.
- **The issues are counted, the counters of a milestone are not read** (2026-12-27,
  [#82](https://github.com/SKOHscripts/wip/issues/82)): `open_issues` and `closed_issues` go wrong when an issue moves
  to another milestone or closes, and stay wrong. That day, five milestones were wrong: HERMES phase 2 read 0 of 1 and
  held nothing, phase 4 read 1 of 2 with both closed. The summary of an epic was right for the five epics, and is kept.
- **Percentages rounded down** (2026-12-05): 100 % only when everything is closed. GitHub rounds its own sub-issue
  percentage, so 3 of 14 reads 21 % in both.
- **Pitfall**: Mermaid reads `:` in a task name as the separator of its data, `;` as a line end and `#` as the start
  of an entity; `chart_text` rewrites them.

### Open questions

None.
