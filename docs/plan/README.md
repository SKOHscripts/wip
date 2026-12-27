# [wip] plan

How the suite is planned across its three repositories: SKOHscripts/wip, SKOHscripts/hermes and SKOHscripts/Kairos.
Founding decision: [0001](../decisions/0001-suite-and-common-repository.md).

## Rules

- **Every action is an issue**, in the repository where the work happens. A choice to make is an issue labelled
  `decision`; what is postponed on purpose also carries `deferred`, so nothing is left to chance.
- **Steps**: each step below has an epic in this repository. Its sub-issues are the step's issues in the three
  repositories, and each carries the step's `suite: N` label. This page never lists them, the epics do.
- **Order**: "blocked by" links, within a step and across steps. An issue can start when nothing blocks it. The
  [suite Gantt](gantt.md) shows the whole order in waves, from these links and the milestone order
  (`tools/make_gantt.py`, [spec](../spec/gantt.md)). A workflow refreshes it every day; users read it, with the
  overall progress, on the portal's [progress page](https://skohscripts.github.io/wip/progress/).
- **Versions**: the milestones of each repository. Kairos and wip have the versions they release (Kairos
  `docs/ROADMAP.md`), HERMES the phases of its
  [plan](https://github.com/SKOHscripts/hermes/blob/main/docs/plan/README.md).
- **Nothing outside the milestones** (owner, 2026-12-22): every open issue of the three repositories has a milestone,
  except the feedback of a user until it is sorted, and what will not be done is closed as "not planned", with its
  reason in the issue. There is no `Backlog`: a request that comes back reopens its issue.
- **Dates**: none, by the owner's choice of 2026-12-22 ([#15](https://github.com/SKOHscripts/wip/issues/15), to reopen
  if the GitHub Project's roadmap view is needed). The [suite Gantt](gantt.md) counts waves instead.
- **Decisions to take**: the
  [open issues labelled `decision` in the three repositories](https://github.com/search?q=repo%3ASKOHscripts%2Fwip+repo%3ASKOHscripts%2Fhermes+repo%3ASKOHscripts%2FKairos+is%3Aissue+is%3Aopen+label%3Adecision&type=issues).
- **Questions to the owner**: the private register named in [`.claude/suite.md`](../../.claude/suite.md#questions-to-the-owner).

Labels: one type (`bug`, `enhancement`, `documentation`, `infrastructure`, `decision`, `epic`), a state while the
issue cannot start (`needs-decision`, `needs-spec`, `deferred`), and the step. The exact list is
[`.github/labels.json`](../../.github/labels.json); domain labels stay local to each repository.

## Steps

| Step | Goal | Exit criterion | Epic |
|---|---|---|---|
| 1. Foundations | The three repositories work the same way, with nothing kept twice: labels, templates, Claude Code skills, contributor conventions, planning | HERMES and Kairos use what wip holds; a drifting copy is reported by CI | [#2](https://github.com/SKOHscripts/wip/issues/2) |
| 2. Shared tooling | One code-map generator and one documentation-site generator, in wip | The HERMES and Kairos copies are gone | [#3](https://github.com/SKOHscripts/wip/issues/3) |
| 3. Portal | `skohscripts.github.io/wip/` in English and French; suite bar and search across the three sites | Portal online; both tools' sites show the suite bar and take part in the search | [#4](https://github.com/SKOHscripts/wip/issues/4) |
| 4. Theme | The suite's own identity, then its adoption by the portal and both tools | The three use the theme generated from the wip tokens | [#5](https://github.com/SKOHscripts/wip/issues/5) |
| 5. Shared code | Kotlin Multiplatform modules used by both tools: holidays and working days, exchange contract, forecasting (the three exist; the last two wait for their use in the tools) | Each module used by both tools; each tool still builds and works alone, F-Droid included | [#6](https://github.com/SKOHscripts/wip/issues/6) |

Steps overlap: a step's issues start as soon as nothing blocks them. The theme comes after the portal because it is
designed on real screens; until then the portal uses a provisional theme.

## Dependencies on the tools' own plans

- **Step 5 builds on Kairos's toolchain**: the HERMES technical stack (SKOHscripts/hermes#4, accepted on 2026-12-09)
  takes Kairos's Kotlin version and base libraries, and the shared Kotlin build follows Kairos too: Kairos leads,
  HERMES follows ([decision 0006](../decisions/0006-shared-kotlin-build.md)).
- **HERMES uses the shared holidays** in its vertical slices, after its walking skeleton (SKOHscripts/hermes#27).
- **The exchange contract serves HERMES phase 8** (SKOHscripts/hermes#29). The analysis of shared forecasting code
  (#26) ended on 2026-12-26: five small calculations are shared, in the module `forecast` (#81), which HERMES takes in
  SKOHscripts/hermes#277 and Kairos in SKOHscripts/Kairos#393
  ([decision 0007](../decisions/0007-shared-forecasting-code.md)).
- **Kairos keeps its own release rhythm**: a suite issue in Kairos joins a version when it is planned there.
