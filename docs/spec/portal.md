# Portal

_Role: the [wip] site, where users read what the suite is, how far it has come and what comes next. Files covered:
`tools/make_portal.py`, `portal/` (page sources), `.github/workflows/portal.yml`, `README.md`. Tests:
`tools/test_make_portal.py`._

Status: specified on 2026-12-06, not implemented. Tickets: [#19](https://github.com/SKOHscripts/wip/issues/19)
(this spec), [#20](https://github.com/SKOHscripts/wip/issues/20) (build and publish). Decision:
[0002](../decisions/0002-sites-first.md).

## 1. Business need

### Problem and goal

Users come to the suite through its site ([decision 0002](../decisions/0002-sites-first.md)), and wip has none. What a
user needs is scattered: the suite's description and the progress in the README, the plan and the decisions in
Markdown files on GitHub. The portal gathers them at `https://skohscripts.github.io/wip/`, in English and French,
content first: its look is provisional until the suite theme ([#1](https://github.com/SKOHscripts/wip/issues/1)).

### Users and roles

- **Visitor**: discovers the suite, follows its progress, goes on to HERMES or Kairos.
- **Owner**: writes the pages in Markdown and sees them published on every push.

### Requirements

- **R1.** On every push to `main`, and after every run of the daily Gantt refresh, the portal is built and published
  at `https://skohscripts.github.io/wip/`.
- **R2.** The portal has these pages, in English at the root and in French under `/fr/`, each reachable from a menu on
  every page:
  - **Home** (`/`): what [wip] is, the two tools with a link to each tool's site, why they work together, where the
    suite stands.
  - **Progress and roadmap** (`/progress/`): the progress table and the Gantt chart of the open work in waves
    ([gantt spec](gantt.md) R10 and R6), then the five steps of the plan with their goal and exit criterion.
  - **Story** (`/story/`): why the suite exists and where each tool comes from.
  - **Plan** (`/plan/`): `docs/plan/README.md`, rendered.
  - **Decisions** (`/decisions/`): a register (number, title, status, date) and one page per file of
    `docs/decisions/`.
- **R3.** The plan and the decisions exist only in English: their French menu entries say so and lead to the English
  pages. Home, Progress and Story exist in both languages, and each page links to its other language.
- **R4.** The Gantt chart is drawn in HTML and CSS from the same schedule as `docs/plan/gantt.md`: one row per issue,
  grouped by section, its bar in its wave, decisions marked, each issue linked to GitHub. It needs no script.
- **R5.** `python3 tools/make_portal.py --out DIR` writes the site into DIR; with `--check`, it builds in memory and
  exits with status 1, listing each error with its file, when a page source is missing in one language, a relative
  link points to nothing, or a placeholder is unknown. CI runs `--check` on every push.
- **R6.** The README of wip keeps its title, its two-sentence pitch with a link to the portal, its "Progress" heading
  with one sentence and a link to `/progress/`, and its licence. The table of planned content leaves for the plan page.

### Business rules and data

- Page sources: `portal/en/<page>.md` and `portal/fr/<page>.md` for Home (`index`), Progress (`progress`) and Story
  (`story`). A source may contain `{{progress}}`, `{{gantt}}` and `{{steps}}`, replaced at build time.
- Progress and Gantt come from `docs/plan/issues.json` through `tools/make_gantt.py` (`schedule`, `render_progress`):
  the portal shows what the daily refresh committed.
- The steps come from the "Steps" table of `docs/plan/README.md`.
- Titles of issues stay in English on the French pages: they are GitHub's.

### Errors and edge cases

- A decision file whose first line under the title is not a status line fails the build with its path.
- An empty `docs/plan/issues.json` gives "There is no open work." in place of the chart.

### Non-functional requirements

- Standard library only, like every script of `tools/`.
- No third party at run time: no script, font or stylesheet from another origin; no JavaScript at all.
- Each page readable at 360 px wide without horizontal scrolling, the Gantt chart excepted, which scrolls inside its
  own box.

### Success criteria

- R1: the workflow builds on push and after "Suite Gantt refresh" (`tools/test_make_portal.py::test_workflow_triggers`).
- R2, R3: the built site holds every page in its languages, with the menu and the language link (`tools/test_make_portal.py::test_pages_and_menu`).
- R4: the chart puts each issue in its wave and links it (`tools/test_make_portal.py::test_gantt_html`).
- R5: a missing French source, a broken link and an unknown placeholder are reported (`tools/test_make_portal.py::test_check_reports_errors`).
- R6: the README holds the portal links and no planned-content table (`tools/test_make_portal.py::test_readme_points_to_portal`).

### Out of scope / deferred

- **Design**: provisional styling only (decision 0002, point 4); the suite theme comes with #1.
- **Suite bar and search across the three sites**: [#21](https://github.com/SKOHscripts/wip/issues/21).
- **Custom domain**: [#22](https://github.com/SKOHscripts/wip/issues/22).
- **The shared documentation generator**: [#18](https://github.com/SKOHscripts/wip/issues/18) replaces
  `make_portal.py` when it comes.

## 2. Technical solution

### Design

`tools/make_portal.py` reads the sources, renders Markdown with a small renderer for the subset the pages use
(headings, paragraphs, lists, tables, emphasis, code, links), inserts the generated blocks, wraps each page in one
HTML template (menu, language link, footer), and writes `index.html` files, one folder per page. It imports
`make_gantt` for the schedule and the progress.

`.github/workflows/portal.yml` runs on `push` to `main`, on `workflow_run` of "Suite Gantt refresh", and by hand; it
builds into a folder and deploys it with the official Pages actions. The Gantt refresh commits with the built-in
token, which starts no `push` workflow: `workflow_run` is what republishes the portal after it.

### Interfaces

```bash
python3 tools/make_portal.py --out _site   # build
python3 tools/make_portal.py --check       # CI
```

One-time setting by the owner: Settings → Pages → Source: "GitHub Actions".

### Traceability

To be filled when implemented.

### Decisions and pitfalls

- **A minimal generator now** (owner, 2026-12-06): the portal comes before the shared generator of #18. Rejected:
  waiting for #18, which leaves users without a site for a whole step.
- **Standard library, a Markdown subset** (2026-12-06): `tools/` stays dependency-free; the pages are ours, so their
  Markdown can stay simple. Rejected: `markdown-it-py`, which #18 may bring with the shared generator.
- **Gantt in HTML and CSS** (2026-12-06): the portal serves no third-party script, and Mermaid would have to be bundled
  (several MB). Rejected: Mermaid in the page; an SVG rendered in CI with Node.

### Open questions

- Q1: Does the README keep the progress table generated yesterday ([gantt spec](gantt.md) R11), or only a link to
  `/progress/`? This spec assumes the link (decision 0002, point 2).

### Impacts on existing specs

- `gantt.md`: R11 (README section) is withdrawn if Q1 is answered "link only"; the daily refresh (R12) also republishes
  the portal through `workflow_run`.
- `docs/plan/README.md` and `CLAUDE.md`: the portal is where users read the plan and the progress.
