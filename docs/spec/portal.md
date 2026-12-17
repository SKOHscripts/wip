# Portal

_Role: the [wip] site, where users read what the suite is, how far it has come and what comes next. Files covered:
`tools/make_portal.py`, `portal/` (page sources), `portal/compatibility.json`, `.github/workflows/portal.yml`,
`README.md`. Tests: `tools/test_make_portal.py`._

Status: implemented on 2026-12-06; R7 to R11 implemented on 2026-12-17. Tickets:
[#19](https://github.com/SKOHscripts/wip/issues/19) (this spec), [#20](https://github.com/SKOHscripts/wip/issues/20)
(build and publish), [#36](https://github.com/SKOHscripts/wip/issues/36) (compatibility page),
[#21](https://github.com/SKOHscripts/wip/issues/21) (suite bar and search index). Decisions:
[0002](../decisions/0002-sites-first.md), [0005](../decisions/0005-coherent-versions.md) (point 4).

## 1. Business need

### Problem and goal

Users come to the suite through its site ([decision 0002](../decisions/0002-sites-first.md)), and wip has none. What a
user needs is scattered: the suite's description and the progress in the README, the plan and the decisions in
Markdown files on GitHub. The portal gathers them at `https://skohscripts.github.io/wip/`, in English and French,
content first: its look is provisional until the suite theme ([#1](https://github.com/SKOHscripts/wip/issues/1)).

### Users and roles

- **Visitor**: discovers the suite, follows its progress, goes on to HERMES or Kairos.
- **Owner**: writes the pages in Markdown and sees them published on every push.
- **User of a tool**: checks which wip, and which versions of the other tool, a release of HERMES or Kairos goes with.

### Requirements

- **R1.** On every push to `main`, and after every run of the daily Gantt refresh, the portal is built and published
  at `https://skohscripts.github.io/wip/`.
- **R2.** The portal has these pages, in English at the root and in French under `/fr/`, each reachable from a menu on
  every page:
  - **Home** (`/`): what [wip] is, the two tools with a link to each tool's site, why they work together, where the
    suite stands.
  - **Progress and roadmap** (`/progress/`): the progress table and the Gantt chart of the open work in waves
    ([gantt spec](gantt.md) R10 and R6), then the five steps of the plan with their goal and exit criterion.
  - **Compatibility** (`/compatibility/`): the compatibility table of the releases of HERMES and Kairos (R7).
  - **Story** (`/story/`): why the suite exists and where each tool comes from.
  - **Plan** (`/plan/`): `docs/plan/README.md`, rendered.
  - **Decisions** (`/decisions/`): a register (number, title, status, date) and one page per file of
    `docs/decisions/`.
- **R3.** The plan and the decisions exist only in English: their French menu entries say so and lead to the English
  pages. Home, Progress, Compatibility and Story exist in both languages, and each page links to its other language; a page that
  exists only in English links to the French home.
- **R4.** The Gantt chart is drawn in HTML and CSS from the same schedule as `docs/plan/gantt.md`: one row per issue,
  grouped by section, its bar in its wave, decisions marked, each issue linked to GitHub. It needs no script.
- **R5.** `python3 tools/make_portal.py --out DIR` writes the site into DIR; with `--check`, it builds in memory and
  exits with status 1, listing each error with its file, when a page source is missing in one language, a relative
  link points to nothing, or a placeholder is unknown. CI runs `--check` on every push.
- **R6.** The README of wip keeps its title, its two-sentence pitch with a link to the portal, its "Progress" heading
  with one sentence and a link to `/progress/`, and its licence. The table of planned content leaves for the plan page.
- **R7.** The Compatibility page shows, for HERMES then Kairos, a table of the tool's final releases, newest first:
  the tool version, the wip version its `wip` pin matches, and the versions of the other tool its `suite.json`
  declares compatible ([decision 0005](../decisions/0005-coherent-versions.md), point 4). It is built from the
  snapshot of R8, never written by hand.
- **R8.** `python3 tools/make_portal.py --fetch` reads, for each final release tag of HERMES and Kairos, the commit of
  the `wip` submodule at that tag, the wip release tag on that commit, and the tool's `suite.json` at that tag, and
  writes them to `portal/compatibility.json`, so that two fetches of the same state give the same file. When a read
  fails, it writes nothing, names the failure and exits with status 1.
- **R9.** The daily refresh of the suite Gantt ([gantt spec](gantt.md) R12) also runs `--fetch`, and commits
  `portal/compatibility.json` when it changed; the portal republishes after it (R1). A release of a tool appears on
  the page at the next refresh, a day later at most, or at once when the owner starts the refresh from the Actions tab.
- **R10.** Every page of the portal starts with the suite bar ([suite-bar spec](suite-bar.md) R1), in the page's
  language, with the portal marked as the current site; the portal serves the bar's files.
- **R11.** The build writes the portal's `search-index.json` at its root in the suite's format (suite-bar R6): one
  entry per heading section of every page, in both languages, so that the bar's search finds the portal's pages.

### Business rules and data

- Page sources: `portal/en/<page>.md` and `portal/fr/<page>.md` for Home (`index`), Progress (`progress`),
  Compatibility (`compatibility`) and Story (`story`). A source may contain `{{progress}}`, `{{gantt}}`, `{{steps}}`
  and `{{compatibility}}`, replaced at build time.
- Progress and Gantt come from `docs/plan/issues.json` through `tools/make_gantt.py` (`schedule`, `render_progress`):
  the portal shows what the daily refresh committed.
- The steps come from the "Steps" table of `docs/plan/README.md`.
- Titles of issues stay in English on the French pages: they are GitHub's.
- Links in the sources are relative paths to repository files, so they also work on GitHub. At build time, a link to
  a published source becomes a link to its page (a page source, the plan, a decision, `docs/decisions/` for the
  register, and `docs/plan/gantt.md` for the Progress page, which shows the chart); a link to any other file of the
  repository becomes its GitHub address; an external link or an anchor is kept. Links between pages are relative, so
  the portal works under any address.
- The Compatibility page source holds `{{compatibility}}`: for each tool, a heading with its name, then its table
  (R7). Columns: "<tool> version", "wip version", "Compatible <other tool> versions" ("Version de <tool>",
  "Version de wip", "Versions compatibles de <other tool>").
- **Rows** are the tool's final releases, its `vX.Y.Z` tags, newest first by version number. Pre-release tags
  (`-beta.N`, `-alpha.N`) are not rows: they never satisfy a range ([versions spec](versions.md)).
- **Before versions**: a release whose tag has no `wip` submodule was made before the tool pinned wip.
  Consecutive such releases make one row: "<lowest> to <highest> (<n> releases)" ("<lowest> à
  <highest> (<n> versions)"), or the version alone when there is one, with "before versions" ("avant les versions")
  in the two other columns.
- **wip version**: the version of the wip tag whose commit is the pin, linked to its release; when several tags share
  that commit, the greatest. A pin that no wip tag points to reads "not a release (<first 7 characters of the
  commit>)" ("pas une version publiée (…)").
- **Compatible versions**: the range of `suite.json` for the other tool, as written (`>=4.8.0 <5.0.0`); `*` reads "any
  version" ("toute version"). No `suite.json` at the tag reads "not declared" ("non déclaré"); a `suite.json` that
  the R5 check of the [versions spec](versions.md) refuses reads "invalid suite.json" ("suite.json invalide").
- The tool version links to its tag on GitHub (`…/releases/tag/vX.Y.Z`).
- `portal/compatibility.json` holds, per tool (`hermes`, `kairos`), one entry per final release, newest first:
  `version`, `pin` (the commit, or null without a `wip` submodule), `wip` (the matching wip version, or null) and
  `compatible` (the range, null without `suite.json`, `"invalid"`). Public data only: versions, commits and ranges.
- **Search index** (R11): per page, one entry for the text under its title and one per level-2 to level-6 heading,
  with the heading's anchor (none for the title), in the order of the build (English pages, French pages, plan,
  decisions, register). `p` is the page's title, `s` its menu entry in its language ("Progress and roadmap",
  "Avancement et feuille de route", "Decisions" for a decision), `l` its language, `i` empty: the portal has no IDs. A
  section without text and without anchor is left out. Generated blocks (progress, Gantt, steps, compatibility) are
  indexed as the page shows them.

### Errors and edge cases

- A decision file whose first line under the title is not a status line fails the build with its path.
- An empty `docs/plan/issues.json` gives "There is no open work." in place of the chart.
- A tool with no final release (HERMES on 2026-12-17) shows "No release yet." ("Aucune version publiée pour
  l’instant.") under its heading, in place of its table.
- `portal/compatibility.json` missing: the page reads "No compatibility data yet." ("Pas encore de données de
  compatibilité.") in place of the tables, and the build passes.
- During `--fetch`, a 404 of the contents API means "absent" (no `wip` submodule, no `suite.json` at the tag). Any
  other failure, such as a rate limit, a network error, a `gh` error or tags that `git ls-remote` cannot read, stops
  the fetch: it prints the error, writes nothing and exits with status 1, so a failure can never turn a release into
  "before versions". When `gh` or `git` is not installed, it prints "<gh or git> is not installed" and exits with
  status 1, writing nothing. In the daily run, the step fails, nothing is committed, the run is red and GitHub notifies the
  owner; the page keeps the last table.

### Non-functional requirements

- Standard library only: the portal does not need the pinned dependencies of the documentation site (`--fetch` calls
  the `gh` and `git` command lines).
- No third party at run time: no script, font or stylesheet from another origin. No JavaScript but the suite bar's
  (R10): its head line and `suite/suite.js`, served by the portal; every page reads and every link works without it.
- Each page readable at 360 px wide without horizontal scrolling, the Gantt chart excepted, which scrolls inside its
  own box.

### Success criteria

- R1: the workflow builds on push and after "Suite Gantt refresh" (`tools/test_make_portal.py::PortalTest.test_workflow_triggers`).
- R2, R3: the built site holds every page in its languages, with the menu and the language link (`tools/test_make_portal.py::PortalTest.test_pages_and_menu`).
- R2: the Markdown subset renders without loss (`tools/test_make_portal.py::PortalTest.test_markdown_subset`); links to the sites of the suite keep the repository's case (`tools/test_make_portal.py::PortalTest.test_site_links_keep_the_repository_case`).
- R4: the chart puts each issue in its wave and links it (`tools/test_make_portal.py::PortalTest.test_gantt_html`).
- R5: a missing French source, a broken link, an unknown placeholder and a bad status line are reported (`tools/test_make_portal.py::PortalTest.test_check_reports_errors`); `--out` writes the site (`tools/test_make_portal.py::PortalTest.test_out_writes_the_site`); the repository's portal builds (`tools/test_make_portal.py::PortalTest.test_repository_portal_builds`).
- R6: the README holds the portal links and no planned-content table (`tools/test_make_portal.py::PortalTest.test_readme_points_to_portal`).
- R7: the table groups the releases before versions, links each version, and shows a pin that is no release, a
  missing, a `*` and an invalid `suite.json`, a tool without release and a missing snapshot, in both languages (`tools/test_make_portal.py::PortalTest.test_compatibility_html`); the page is built in both languages and in the menu (`tools/test_make_portal.py::PortalTest.test_pages_and_menu`).
- R8: from fake tags and API answers, the fetch keeps final releases only, reads the pin and `suite.json` only where
  they exist, and gives the same file twice (`tools/test_make_portal.py::PortalTest.test_compatibility_is_fetched`); a rate limit, unreadable tags or `gh` missing exit with status 1 and leave the file as it was (`tools/test_make_portal.py::PortalTest.test_fetch_failure_writes_nothing`).
- R9: the daily workflow runs `--fetch` with the built-in token and commits the snapshot only on change (`tools/test_make_portal.py::PortalTest.test_compatibility_refresh_workflow`).
- R10: every page carries the bar's head and markup in its language, with its root, the portal current, and the bar's
  files served; no other script; the stylesheet's dark colours honour the reader's choice (`tools/test_make_portal.py::PortalTest.test_pages_carry_the_suite_bar`).
- R11: one entry per heading section in both languages, with its menu entry and its language, each pointing to a page
  and an anchor that exist (`tools/test_make_portal.py::PortalTest.test_search_index`); the index's format is checked
  by the suite-bar spec's R6.

### Out of scope / deferred

- **Design**: provisional styling only (decision 0002, point 4); the suite theme comes with #1.
- **Custom domain**: [#22](https://github.com/SKOHscripts/wip/issues/22).
- **Rebuilding the portal on the shared documentation generator** ([docs-site spec](docs-site.md)), as decision 0002
  plans: the generator is in wip since [#18](https://github.com/SKOHscripts/wip/issues/18), and the portal keeps
  `make_portal.py` until that is done.
- **Compatibility**: the released versions inside a range are not listed, the range is shown as written; the versions
  of wip have no table of their own (`CHANGELOG.md` and its releases list them); a tool's release does not refresh the
  page at once, since a tool cannot start a wip workflow without a personal token (as for the Gantt, [gantt spec](gantt.md)).

## 2. Technical solution

### Design

`tools/make_portal.py` reads the sources, renders Markdown with a small renderer for the subset the pages use
(`markdown`: headings with anchors, paragraphs, nested lists, tables, block quotes, fenced code, bold, italic, inline
code, links, images), inserts the generated blocks, wraps each page in one HTML template (`wrap`: menu, language
link, footer, and the suite bar of `suite_bar.head` and `suite_bar.bar`), and writes `index.html` files, one folder
per page, with a provisional `style.css`, the bar's files (`suite_bar.files`) and `search-index.json`. It imports
`make_gantt` for the schedule (`schedule`, `group_of`) and the progress bars (`bar`):

- `build(root, snapshot)` returns every file of the site, or raises `BuildError` with all the errors at once;
- `make_href` rewrites the links of a page (business rules), and `page_of_source` says which page a file becomes;
- `progress_html`, `gantt_html` and `steps_markdown` produce `{{progress}}`, `{{gantt}}` and `{{steps}}`
  (`compatibility_html` produces `{{compatibility}}`, below); a placeholder stands alone in its paragraph;
- the decision register reads each decision's title and status line (`STATUS`);
- `search_entries` cuts each rendered page at the headings `markdown` wrote (`HEADING`), so the index's anchors are
  the page's own, and `plain` turns each part into text (`BLOCK_TAG`); `section_of` gives the menu entry of a page,
  for the menu and for `s` (R11);
- `STYLE` gives its dark colours (`DARK`) under the system's dark setting unless the reader chose light in the bar,
  and when they chose dark (suite-bar R12, its Interfaces step 4);
- `compatibility_html` produces `{{compatibility}}` from `portal/compatibility.json` (R7);
- `fetch_compatibility` builds that snapshot (R8): the final tags of wip, HERMES and Kairos come from
  `versions.remote_tags` (`git ls-remote`, annotated tags peeled, no API call), and for each final tag of a tool,
  `make_gantt.gh_api` reads `repos/<repository>/contents/wip?ref=vX.Y.Z` (a `type: submodule` answer gives the pin in
  `sha`) and, when there is a pin, `contents/suite.json?ref=vX.Y.Z` (base64 `content`), whose range `suite_range`
  takes once `versions.suite_problems` accepts the file; `contents` turns a 404 into "absent" and lets any other
  error through. `main` writes the file only once the whole fetch has succeeded.

`.github/workflows/gantt.yml` ("Suite Gantt refresh") runs `python3 tools/make_portal.py --fetch` after the Gantt
fetch, with the same built-in token, and commits `portal/compatibility.json` apart from the Gantt files, so that each
commit names its issue (R9).

`.github/workflows/portal.yml` runs on `push` to `main`, on `workflow_run` of "Suite Gantt refresh", and by hand; it
builds into a folder and deploys it with the official Pages actions. The Gantt refresh commits with the built-in
token, which starts no `push` workflow: `workflow_run` is what republishes the portal after it.

### Interfaces

```bash
python3 tools/make_portal.py --out _site   # build
python3 tools/make_portal.py --check       # CI
python3 tools/make_portal.py --fetch       # refresh portal/compatibility.json from GitHub (gh, git)
```

`--out`, `--check` and `--fetch` exclude one another. `--fetch` needs `gh` authenticated (any token reads the public
repositories) and makes one API call per final release of a tool, plus one per release that pins wip: 35 on
2026-12-17, far below the 1,000 calls an hour of the built-in token.

One-time setting by the owner: Settings → Pages → Source: "GitHub Actions".

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `.github/workflows/portal.yml` | `tools/test_make_portal.py::PortalTest.test_workflow_triggers` |
| R2, R3 | `tools/make_portal.py::build`, `wrap`, `markdown`, `make_href`, `progress_html`, `steps_markdown`, `portal/en/*.md`, `portal/fr/*.md` | `tools/test_make_portal.py::PortalTest.test_pages_and_menu`, `test_markdown_subset`, `test_site_links_keep_the_repository_case` |
| R4 | `tools/make_portal.py::gantt_html` | `tools/test_make_portal.py::PortalTest.test_gantt_html` |
| R5 | `tools/make_portal.py::main`, `build`, `.github/workflows/checks.yml` | `tools/test_make_portal.py::PortalTest.test_check_reports_errors`, `test_out_writes_the_site`, `test_repository_portal_builds` |
| R6 | `README.md` | `tools/test_make_portal.py::PortalTest.test_readme_points_to_portal` |
| R7 | `tools/make_portal.py::compatibility_html`, `portal/en/compatibility.md`, `portal/fr/compatibility.md` | `tools/test_make_portal.py::PortalTest.test_compatibility_html`, `test_pages_and_menu` |
| R8 | `tools/make_portal.py::fetch_compatibility`, `contents`, `suite_range`, `main`, `portal/compatibility.json` | `tools/test_make_portal.py::PortalTest.test_compatibility_is_fetched`, `test_fetch_failure_writes_nothing` |
| R9 | `.github/workflows/gantt.yml` | `tools/test_make_portal.py::PortalTest.test_compatibility_refresh_workflow` |
| R10 | `tools/make_portal.py::wrap`, `tools/make_portal.py::build`, `tools/make_portal.py::STYLE`, `tools/make_portal.py::DARK` | `tools/test_make_portal.py::PortalTest.test_pages_carry_the_suite_bar` |
| R11 | `tools/make_portal.py::search_entries`, `tools/make_portal.py::plain`, `tools/make_portal.py::section_of`, `tools/make_portal.py::build` | `tools/test_make_portal.py::PortalTest.test_search_index` |

### Decisions and pitfalls

- **A minimal generator now** (owner, 2026-12-06): the portal comes before the shared generator of #18. Rejected:
  waiting for #18, which leaves users without a site for a whole step.
- **Standard library, a Markdown subset** (2026-12-06): `tools/` stays dependency-free; the pages are ours, so their
  Markdown can stay simple. Rejected: `markdown-it-py`, which #18 may bring with the shared generator.
  Pitfall: bold around a link, `**[name](url)**`, is not rendered and shows its asterisks; write the bold inside the
  label, `[**name**](url)` (#41, 2026-12-17).
- **Gantt in HTML and CSS** (2026-12-06): the portal serves no third-party script, and Mermaid would have to be bundled
  (several MB). Rejected: Mermaid in the page; an SVG rendered in CI with Node. It is a table: one column per wave,
  the bar a filled cell, its wave and "decision to take" written for screen readers. The Kairos version markers of
  the Mermaid chart are left out; the progress table shows the versions.
- **README: a link only** (owner, 2026-12-06, answer to this spec's open question): the README keeps its "Progress"
  heading with a sentence and a link to the portal; the generated table leaves it ([gantt spec](gantt.md) R11
  withdrawn). Rejected: keeping the daily table on the README as well.
- **Links written as repository paths** (2026-12-06): the sources stay readable on GitHub and checked by the build
  (R5), which maps them to pages. Rejected: writing portal URLs in the sources, which no offline check can follow and
  GitHub shows broken.
- **The register is generated** (2026-12-06): number, title, status and date come from each decision file, so a new
  decision appears without editing an index. A decision without a valid status line fails the build.
- **Pitfall**: a hidden label (`visually-hidden`, absolutely positioned) escapes a scrolling table unless the table is
  positioned: without `position: relative` the page scrolled sideways at 360 px.
- **Pitfall**: `actions/checkout` takes `ref: main`, so a run started by `workflow_run` builds the commit the Gantt
  refresh just pushed, not the one that started the refresh.
- **The same renderer in Kairos** (2026-12-06): Kairos needs a standard-library Markdown renderer for its own pages
  (Kairos spec `site-utilisateur.md`) and holds a copy, in its own conventions, until the shared generator of #18.
- **GitHub Pages paths are case-sensitive** (2026-12-06): a project site lives under its repository's name as written,
  `skohscripts.github.io/Kairos/`; `/kairos/` is a 404. The first portal linked the lowercase form;
  `test_site_links_keep_the_repository_case` checks every `skohscripts.github.io/<name>` link of the portal sources, the
  docs and the README against `wip`, `hermes` and `Kairos`.

- **A committed snapshot, refreshed daily** (2026-12-17, #36): decision 0005 says "the portal build reads" the tags;
  the build reads them through `portal/compatibility.json`, written by the daily refresh, as the progress comes from
  `docs/plan/issues.json`. This reads the decision, it does not reopen it: the table stays derived from the tags and
  is never written by hand. Why: `--check` and the tests stay offline and deterministic, a change shows as a diff, and
  a failed read keeps the last table instead of publishing an empty or wrong one. Rejected: reading the API at every
  portal build, which puts the network in the build and has nothing to fall back on. Confirmed by the owner on
  2026-12-17: the daily refresh suits.
- **Its own file, in `portal/`** (2026-12-17): the data belongs to one page of the portal, and a key inside
  `docs/plan/issues.json`, rewritten every morning, would mix the plan with the releases. Rejected: a key in
  `issues.json`; `docs/plan/`, which holds the plan.
- **Fetched by `make_portal.py --fetch`, run from the Gantt refresh** (2026-12-17): one workflow keeps the portal's
  data fresh, and `portal.yml` already republishes after it (`workflow_run`). Rejected: extending
  `make_gantt.py --fetch`, which belongs to the plan; a third workflow, which `portal.yml` would have to follow too.
  The two snapshots are committed apart, `[#30]` and `[#36]`, so the history says what changed. One failed fetch
  fails the run and commits neither, like any failure of the Gantt refresh.
- **Existing readers, no new client** (2026-12-17): tags through `versions.remote_tags`, which already peels annotated
  tags and keeps final releases only, and costs no API call; the contents API through `make_gantt.gh_api`, as the
  Gantt does. `suite.json` is judged by `versions.suite_problems`, the same rule as the tools' CI.
- **Final releases only** (2026-12-17): a beta is not a release a user is told to install, and the versions spec
  never lets one satisfy a range. Rejected: betas and alphas as rows, 22 more for Kairos today.
- **"Before versions" from the data, grouped** (2026-12-17): a tag without a `wip` submodule predates the tool's pin;
  no date is kept by hand. A release pinned at a wip commit before wip 1.0.0 would read "not a release (…)", not
  "before versions"; no such tag exists (checked on 2026-12-17: Kairos 4.7.0 is the first tag with a pin). The 33 Kairos releases before 4.7.0 read the same, so they make one row with their count.
  Rejected: one row each (33 identical rows above nothing useful); a cutoff date (a constant to maintain, and tags
  carry no date in `git ls-remote`).
- **Only a 404 means absent** (2026-12-17). Pitfall: `gh api` fails the same way on a 404 and on a rate limit; taking
  every failure as "absent" would turn 4.7.0 into "before versions" and the bot would commit it.
- **The range as written** (2026-12-17): the column says what the tool declares; listing the matching releases would
  need the other tool's tags in each row for no use while every range is `*`.
- **Menu: after "Progress and roadmap"** (2026-12-17): both pages are generated from GitHub data; the table is
  reference matter a user looks up, unlike the Story. French: "Compatibilité".
- **The suite bar above the portal's own header** (2026-12-17, #21): the bar is the same on the three sites, and each
  site keeps its own header under it, so the portal's "[wip]" link to its home in the page's language stays. Rejected:
  dropping the header's name on the portal only, which would make it the one site whose header differs.
- **The index cut from the rendered page** (2026-12-17, #21): the renderer already wrote each heading with its anchor;
  cutting its HTML there gives the same anchors as the page, with no second Markdown parser. Rejected: parsing the
  sources again, which could disagree with the page on an anchor. Generated blocks are indexed: the compatibility
  headings and the Gantt's issue titles are what a reader searches for; the Gantt's hidden "Wave n" labels come with
  them.
- **Both languages in one index** (2026-12-17, #21): one file at the root, as for HERMES; `l` lets the bar show each
  section once, in the page's language (suite-bar R10). Rejected: one index per language.

### Open questions

None. Q1 (README: progress table or link only) was answered on 2026-12-06: link only.

### Impacts on existing specs (applied)

- R10 and R11 (2026-12-17, #21) come from the [suite-bar spec](suite-bar.md); the non-functional "no JavaScript at
  all" has the bar's script as its one exception, and the out-of-scope entry about #21 is gone.

- `gantt.md`: R11 (README section) withdrawn; R12 republishes the portal through `workflow_run`.
- `docs/plan/README.md` and `CLAUDE.md`: the portal is where users read the plan and the progress.
- R7 to R9 (2026-12-17): `gantt.md` R12 and its design say that the refresh also runs `make_portal.py --fetch` and
  commits `portal/compatibility.json`; `CLAUDE.md` names the file and its refresh.
