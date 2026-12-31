# Portal

_Role: the [wip] site, where users read what the suite is, how far it has come and what comes next. Files covered:
`tools/make_portal.py`, `tools/portal/style.css`, `portal/` (page sources), `portal/compatibility.json`,
`.github/workflows/portal.yml`, `README.md`. Tests: `tools/test_make_portal.py`._

Status: implemented on 2026-12-06; R7 to R11 implemented on 2026-12-17; on the suite theme on 2026-12-18 (R2, R4 and
R10 amended, R12 and R13 added, [#1](https://github.com/SKOHscripts/wip/issues/1)); rendered by the suite's
documentation-site generator on 2026-12-19 (R5 amended, R14 added,
[#57](https://github.com/SKOHscripts/wip/issues/57)). Tickets:
[#19](https://github.com/SKOHscripts/wip/issues/19) (this spec), [#20](https://github.com/SKOHscripts/wip/issues/20)
(build and publish), [#36](https://github.com/SKOHscripts/wip/issues/36) (compatibility page),
[#21](https://github.com/SKOHscripts/wip/issues/21) (suite bar and search index). Decisions:
[0002](../decisions/0002-sites-first.md), [0005](../decisions/0005-coherent-versions.md) (point 4).

## 1. Business need

### Problem and goal

Users come to the suite through its site ([decision 0002](../decisions/0002-sites-first.md)), and wip has none. What a
user needs is scattered: the suite's description and the progress in the README, the plan and the decisions in
Markdown files on GitHub. The portal gathers them at `https://skohscripts.github.io/wip/`, in English and French, in the
suite theme ([theme spec](theme.md)).

### Users and roles

- **Visitor**: discovers the suite, follows its progress, goes on to HERMES or Kairos.
- **Owner**: writes the pages in Markdown and sees them published on every push.
- **User of a tool**: checks which wip, and which versions of the other tool, a release of HERMES or Kairos goes with.

### Requirements

- **R1.** On every push to `main`, and after every run of the daily Gantt refresh, the portal is built and published
  at `https://skohscripts.github.io/wip/`.
- **R2.** The portal has these pages, in English at the root and in French under `/fr/`, each reachable from a menu on
  every page:
  - **Home** (`/`): its title "[wip]", the suite's name, in the monospace; what [wip] is; the two tools, one card each
    with one link to the tool's site (R13); why they work together; where the suite stands (R12).
  - **Progress and roadmap** (`/progress/`): where the suite stands (R12); then a legend and one foldable block per
    repository, wip, HERMES and Kairos, open, its share of closed issues in its summary line ("<done> / <total>
    closed · <percent> %"): the progress of its suite steps, phases or versions, each a text bar of 10 block
    characters with its percentage and its counts ([gantt spec](gantt.md) R10), then its open work in waves (R4);
    then the five steps of the plan with their goal and exit criterion.
  - **Compatibility** (`/compatibility/`): the compatibility table of the releases of HERMES and Kairos (R7).
  - **Story** (`/story/`): why the suite exists and where each tool comes from.
  - **Plan** (`/plan/`): `docs/plan/README.md`, rendered.
  - **Decisions** (`/decisions/`): a register (number, title, status, date) and one page per file of
    `docs/decisions/`.
- **R3.** The plan and the decisions exist only in English: their French menu entries say so and lead to the English
  pages. Home, Progress, Compatibility and Story exist in both languages, and each page links to its other language; a page that
  exists only in English links to the French home.
- **R4.** The Gantt chart is drawn in HTML and CSS from the same schedule as `docs/plan/gantt.md`, one chart per
  repository, every chart on the waves of the whole suite: one row per issue, grouped by section, its bar in its wave,
  each issue linked to GitHub with its full title on hover. Bars are neutral and told apart by shape: open work filled,
  a decision hollow and marked by a chip "decision" ("décision"). A repository with no open work reads "There is no
  open work." It needs no script.
- **R5.** `python3 tools/make_portal.py --out DIR` writes the site into DIR; with `--check`, it builds in memory and
  exits with status 1, listing each error with its file, when a page source is missing in one language, a relative
  link points to a file that does not exist or to an anchor its page does not have (the error gives the line), a
  placeholder is unknown, or a decision has no status line. CI runs `--check` on every push.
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
  language, with the portal marked as the current site, then the portal's header: its menu and the link to the other
  language, with no name of its own (the bar's "[wip]" is the page's mark). The portal serves the bar's files and the
  theme's fonts, and every page is drawn in the suite theme ([theme spec](theme.md) R7): the theme's tokens, its
  components, then the portal's own layout.
- **R11.** The build writes the portal's `search-index.json` at its root in the suite's format (suite-bar R6): one
  entry per heading section of every page, in both languages, so that the bar's search finds the portal's pages.
- **R12.** Where a page source holds `{{summary}}`, the portal shows where the suite stands in three lines, in a card:
  "In progress" ("En cours"): for wip, HERMES and Kairos in that order, its first unfinished step, phase or version
  ("<repository> · <part>", linked to its epic or milestone) with its counts "<done>/<total>"; "Next" ("Ensuite"): the
  unfinished part after it, linked; "Decisions awaited" ("Décisions attendues"): the number of scheduled issues
  labelled `decision`, then each one, linked, in the order of the Gantt (wave, then repository and number). A line with
  nothing reads "None" ("Aucune").
- **R13.** On Home, each level-3 section of the source is a card, and the cards that follow one another sit in one
  grid; a card whose title is a tool's name (HERMES, Kairos) carries a chip with the tool's newest release from the
  compatibility snapshot (R7), in the monospace, or "No release yet" ("Aucune version publiée") when it has none; with
  no snapshot, no chip. In a card, the first paragraph is the description, the next ones are smaller and grey, and the
  last one, a link alone, is the card's one action.
- **R14.** The portal's pages are rendered by the suite's documentation-site generator
  ([docs-site spec](docs-site.md)), as the pages of the tools' documentation sites are: its Markdown (CommonMark and
  tables), its heading anchors (docs-site R8), its rewriting of links and its issue links (docs-site R11), its
  errors on links (docs-site R16), and its images and videos (docs-site R26). The portal's own are its list of pages in two languages (R2, R3), its header (R10),
  its generated blocks (R2, R4, R7, R12, R13) and its search index (R11). `--fetch` (R8) runs without the generator
  and its dependencies.

### Business rules and data

- Page sources: `portal/en/<page>.md` and `portal/fr/<page>.md` for Home (`index`), Progress (`progress`),
  Compatibility (`compatibility`) and Story (`story`). A source may contain `{{summary}}`, `{{progress}}` (the legend
  and the blocks of R2, the Gantt charts inside them), `{{steps}}` and `{{compatibility}}`, replaced at build time.
  Only these sources take placeholders: in the plan or in a decision, `{{…}}` is text.
- Progress and Gantt come from `docs/plan/issues.json` through `tools/make_gantt.py` (`schedule`, `group_of`, `bar`):
  the portal shows what the daily refresh committed. A percentage is rounded down, 100 % only when all is done; a
  part with no issue shows "—" and "0 / 0". In a block, a section's name drops the repository's ("Step 1
  foundations", "Phase 0 - Framing", "Backlog"), and a title longer than 60 characters is cut with "…".
- The name: "[wip]" is the title of Home; "work in progress", its reading, is told on the Story page (owner,
  2026-12-18).
- Tables, the rendered ones and the compatibility tables, sit in a card and scroll sideways inside it.
- The steps come from the "Steps" table of `docs/plan/README.md`.
- Titles of issues stay in English on the French pages: they are GitHub's.
- Links in the sources are relative paths to repository files, so they also work on GitHub. At build time, a link to
  a published source becomes a link to its page (a page source, the plan, a decision, `docs/decisions/` for the
  register, and `docs/plan/gantt.md` for the Progress page, which shows the chart); a link to any other file of the
  repository becomes its GitHub address; an external link is kept. A link to an anchor names a heading of the page's
  Markdown source, in the page or in another one: an anchor that source does not have is an error (R5), the headings
  of a generated block included, which are not link targets. Links between pages are relative, so the portal works
  under any address.
- An issue number written `#n` in the text of a page, outside a link and outside code, links to issue `n` of wip
  (docs-site R11). The generator's other references (requirements, code citations, spec file names, feature IDs) are
  not linked: the portal publishes no spec, no inventory and no code map.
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
- An empty `docs/plan/issues.json` gives "There is no open work." in place of each chart, "No progress data yet."
  ("Pas encore de données d’avancement.") in place of each progress table, and "None" on each line of the summary.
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

- The build and the check need the pinned dependencies of the documentation-site generator
  (`tools/requirements-site.txt`, [docs-site spec](docs-site.md)). `--fetch` runs on the standard library alone, with
  the `gh` and `git` command lines: the daily refresh installs nothing.
- No third party at run time: no script, font or stylesheet from another origin; the theme's fonts are served by the
  portal under `suite/fonts/`. No JavaScript but the suite bar's (R10): its head line and `suite/suite.js`, served by
  the portal; every page reads, every link works and every block opens and folds without it. No page carries a
  `style` attribute or element: the look is in the stylesheets.
- Each page readable at 360 px wide without horizontal scrolling, the Gantt chart excepted, which scrolls inside its
  own box.

### Success criteria

- R1: the workflow builds on push and after "Suite Gantt refresh", with the generator's pinned dependencies (`tools/test_make_portal.py::PortalTest.test_workflow_triggers`).
- R2, R3: the built site holds every page in its languages, with the menu and the language link (`tools/test_make_portal.py::PortalTest.test_pages_and_menu`).
- R2: links to the sites of the suite keep the repository's case (`tools/test_make_portal.py::PortalTest.test_site_links_keep_the_repository_case`).
- R4: the chart of a repository puts each of its issues in its wave, links it, marks a decision with its chip, says
  when there is no open work, and runs to the last wave of the suite (`tools/test_make_portal.py::PortalTest.test_gantt_html`).
- R2, R4: the legend, then one open block per repository with its total, its text bars and its chart, in both
  languages (`tools/test_make_portal.py::PortalTest.test_progress_blocks`).
- R5: a missing French source, a broken link and a missing anchor with their line, an unknown placeholder and a bad status line are reported (`tools/test_make_portal.py::PortalTest.test_check_reports_errors`); `--out` writes the site (`tools/test_make_portal.py::PortalTest.test_out_writes_the_site`); the repository's portal builds (`tools/test_make_portal.py::PortalTest.test_repository_portal_builds`).
- R6: the README holds the portal links and no planned-content table (`tools/test_make_portal.py::PortalTest.test_readme_points_to_portal`).
- R7: the table groups the releases before versions, links each version, and shows a pin that is no release, a
  missing, a `*` and an invalid `suite.json`, a tool without release and a missing snapshot, in both languages (`tools/test_make_portal.py::PortalTest.test_compatibility_html`); the page is built in both languages and in the menu (`tools/test_make_portal.py::PortalTest.test_pages_and_menu`).
- R8: from fake tags and API answers, the fetch keeps final releases only, reads the pin and `suite.json` only where
  they exist, and gives the same file twice (`tools/test_make_portal.py::PortalTest.test_compatibility_is_fetched`); a rate limit, unreadable tags or `gh` missing exit with status 1 and leave the file as it was (`tools/test_make_portal.py::PortalTest.test_fetch_failure_writes_nothing`).
- R9: the daily workflow runs `--fetch` with the built-in token and commits the snapshot only on change (`tools/test_make_portal.py::PortalTest.test_compatibility_refresh_workflow`).
- R10: every page carries the bar's head and markup in its language, with its root, the portal current, the theme's
  components and the portal's layout after them, and no name in its header; the bar's files and the fonts served; no
  other script, no `style`; the portal's stylesheet is `tools/portal/style.css` and holds no colour (`tools/test_make_portal.py::PortalTest.test_pages_carry_the_suite_bar`).
- R11: one entry per heading section in both languages, with its menu entry and its language, each pointing to a page
  and an anchor that exist (`tools/test_make_portal.py::PortalTest.test_search_index`); the index's format is checked
  by the suite-bar spec's R6.
- R12: the first unfinished part and the next one per repository, a finished or empty part skipped, the decisions
  awaited, "None" for empty lines, in both languages (`tools/test_make_portal.py::PortalTest.test_summary_html`).
- R13: Home's title in the monospace, its level-3 sections as cards in one grid, a release chip, "No release yet", no
  chip without a snapshot or for a title that is no tool, other pages without cards (`tools/test_make_portal.py::PortalTest.test_home_cards`).
- R14: a page renders CommonMark as the documentation sites do (bold around a link, nested lists, a table in the
  theme's card, code, a quote), with the generator's anchors, links and issue links; a decision keeps its status line
  and a `{{…}}` as text; no page carries a heading link, a badge or the sidebar of the documentation site
  (`tools/test_make_portal.py::PortalTest.test_pages_are_rendered_by_the_shared_generator`); an image that a page names
  is copied (`tools/test_make_portal.py::PortalTest.test_images_are_copied`);
  `make_portal.py` loads without the generator's dependencies, as `--fetch` needs
  (`tools/test_make_portal.py::PortalTest.test_fetch_needs_no_site_dependency`).

### Out of scope / deferred

- **Custom domain**: [#22](https://github.com/SKOHscripts/wip/issues/22).
- **The documentation sites' page layout** (sidebar, table of contents, heading links, status badges): the portal
  keeps its own header and pages (R10), the approved look; and `make_site.py --out` does not build the portal, which
  is no configuration of the documentation site; see § Decisions.
- **Compatibility**: the released versions inside a range are not listed, the range is shown as written; the versions
  of wip have no table of their own (`CHANGELOG.md` and its releases list them); a tool's release does not refresh the
  page at once, since a tool cannot start a wip workflow without a personal token (as for the Gantt, [gantt spec](gantt.md)).

## 2. Technical solution

### Design

`tools/make_portal.py` lists the portal's pages and has the documentation-site generator, `tools/make_site.py`,
render them (R14; [docs-site spec](docs-site.md) § Interfaces). `build` makes a `Site` with one `Doc` per page: the
page sources of each language, the plan, each decision, and the register, written in Markdown from each decision's
title and status line (the generator's `DECISION_STATUS_RE`). A `Doc` without text stands for `docs/plan/gantt.md` at
the Progress page's address, so that a link to the chart leads there. The generator's `parse` gives each page its
tokens and anchors, `Renderer.rewrite` its links, their checks and the issue links, and the generator's Markdown
renderer (`markdown`) its HTML, with tables in the theme's `table-card`. The generator leaves a page's title to the
template: `build` writes it, in the monospace on Home (R13). It then inserts the generated blocks, wraps each page in
the portal's one HTML template (`wrap`: the suite bar of `suite_bar.head` and `suite_bar.bar`, `suite/theme.css`,
then `style.css`; the header's menu and language link, footer; links from the generator's `rel`), and writes
`index.html` files, one folder per page, with `style.css` (the text of `tools/portal/style.css`, `STYLESHEET`), the
bar's and the theme's files (`suite_bar.files`, `suite_bar.fonts`, the fonts written as bytes) and
`search-index.json`. It imports `make_gantt` for the schedule (`schedule`, `group_of`) and the progress bars (`bar`),
and `make_site` inside `build` only, so that `--fetch` loads without the generator's dependencies:

- `build(root, snapshot)` returns every file of the site, or raises `BuildError` with all the errors at once: the
  portal's (a missing source, an unknown placeholder, a status line) and the generator's (links, with their line);
- `summary_html`, `progress_html` and `steps_markdown` produce `{{summary}}`, `{{progress}}` and `{{steps}}`
  (`compatibility_html` produces `{{compatibility}}`, below); a placeholder stands alone in its paragraph.
  `{{steps}}` is Markdown, put in the source before it is rendered, so the lines after it are counted from there in
  an error; the others are HTML, put in place of their paragraph once the page is rendered;
  `parts` gives each repository's steps, phases or versions, `progress_html` calls `gantt_html` per repository, and
  `issue_link` writes an issue's link in the monospace;
- `cards` turns Home's level-3 sections into cards (`CARD`), with the release chip from `portal/compatibility.json`,
  after the home's title gets the class `brand` (R13);
- `search_entries` cuts each rendered page at the headings the generator wrote (`HEADING`), so the index's anchors are
  the page's own, and `plain` turns each part into text (`BLOCK_TAG`); `section_of` gives the menu entry of a page,
  for the menu and for `s` (R11);
- the colours, light and dark, are the theme's tokens: `tools/portal/style.css` holds the portal's layout only (the
  cards, the summary, the blocks, the Gantt, the text bars), on the tokens ([theme spec](theme.md) R5);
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
pip install --require-hashes -r tools/requirements-site.txt   # once, in a virtual environment: for --out and --check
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
| R2, R3 | `tools/make_portal.py::build`, `wrap`, `progress_html`, `parts`, `steps_markdown`, `portal/en/*.md`, `portal/fr/*.md` | `tools/test_make_portal.py::PortalTest.test_pages_and_menu`, `test_site_links_keep_the_repository_case`, `test_progress_blocks` |
| R4 | `tools/make_portal.py::gantt_html`, `tools/make_portal.py::issue_link` | `tools/test_make_portal.py::PortalTest.test_gantt_html`, `test_progress_blocks` |
| R5 | `tools/make_portal.py::main`, `build`, `.github/workflows/checks.yml` | `tools/test_make_portal.py::PortalTest.test_check_reports_errors`, `test_out_writes_the_site`, `test_repository_portal_builds` |
| R6 | `README.md` | `tools/test_make_portal.py::PortalTest.test_readme_points_to_portal` |
| R7 | `tools/make_portal.py::compatibility_html`, `portal/en/compatibility.md`, `portal/fr/compatibility.md` | `tools/test_make_portal.py::PortalTest.test_compatibility_html`, `test_pages_and_menu` |
| R8 | `tools/make_portal.py::fetch_compatibility`, `contents`, `suite_range`, `main`, `portal/compatibility.json` | `tools/test_make_portal.py::PortalTest.test_compatibility_is_fetched`, `test_fetch_failure_writes_nothing` |
| R9 | `.github/workflows/gantt.yml` | `tools/test_make_portal.py::PortalTest.test_compatibility_refresh_workflow` |
| R10 | `tools/make_portal.py::wrap`, `tools/make_portal.py::build`, `tools/make_portal.py::STYLESHEET`, `tools/make_portal.py::main`, `tools/portal/style.css` | `tools/test_make_portal.py::PortalTest.test_pages_carry_the_suite_bar` |
| R11 | `tools/make_portal.py::search_entries`, `tools/make_portal.py::plain`, `tools/make_portal.py::section_of`, `tools/make_portal.py::build` | `tools/test_make_portal.py::PortalTest.test_search_index` |
| R12 | `tools/make_portal.py::summary_html`, `tools/make_portal.py::parts` | `tools/test_make_portal.py::PortalTest.test_summary_html` |
| R13 | `tools/make_portal.py::cards`, `tools/make_portal.py::CARD`, `tools/make_portal.py::build`, `portal/en/index.md`, `portal/fr/index.md` | `tools/test_make_portal.py::PortalTest.test_home_cards` |
| R14 | `tools/make_portal.py::build`, `tools/make_site.py::markdown`, `tools/make_site.py::parse`, `tools/make_site.py::Renderer.rewrite`, `.github/workflows/portal.yml` | `tools/test_make_portal.py::PortalTest.test_pages_are_rendered_by_the_shared_generator`, `tools/test_make_portal.py::PortalTest.test_fetch_needs_no_site_dependency`, `tools/test_make_portal.py::PortalTest.test_images_are_copied` |

### Decisions and pitfalls

- **A minimal generator now** (owner, 2026-12-06): the portal comes before the shared generator of #18. Rejected:
  waiting for #18, which leaves users without a site for a whole step. **Done on 2026-12-19** (#57): the shared
  generator renders the portal's pages, see "The generator's passes" below.
- **Standard library, a Markdown subset** (2026-12-06; **superseded on 2026-12-19**, #57): `tools/` stayed
  dependency-free and the portal had a renderer of its own for the Markdown its pages used. It is gone: the pages are
  rendered by `markdown-it-py`, through the generator, and so is its pitfall (bold around a link, `**[name](url)**`,
  showed its asterisks, #41).
- **The generator's passes, the portal's own pages and layout** (2026-12-19, #57). What the two generators held twice
  was the engine: a Markdown renderer, the rewriting and the checks of links, the anchors. The portal takes them
  from `make_site.py`, so a rule of Markdown or of links is written once for the three sites. What `make_portal.py`
  keeps is the portal's own: its pages in two languages, its header and menu, its blocks generated from data, its
  search index over them, `--fetch`. Rejected: building the portal with `make_site.py --out` from a configuration:
  the generator would gain a second page layout, pages in two languages side by side, pages outside its sections
  and a hook for blocks generated from data, all for one consumer, and HERMES and Kairos would carry them at every
  pin (the docs-site spec rejects configurable sections on the same ground); giving the portal the documentation
  layout (sidebar, table of contents), a new look the owner did not ask for: the portal's look is the approved base
  (2026-12-18, [theme spec](theme.md)).
- **No heading link, no status badge** (2026-12-19, #57): `build` runs the generator's `Renderer.rewrite`, not
  `Renderer.render`, which adds a link icon to every heading (docs-site R8) that the documentation site's stylesheet
  draws; and a decision is a page like the others, so its status line stays a line of text under its title, where the
  generator would turn it into a badge. The pages read as before. Rejected: taking both, a change of look.
- **What changed for a reader** (2026-12-19, #57), found by building the portal before and after and comparing the 16
  pages one by one: the addresses, the titles, the menu, the generated blocks and the texts are the same, and so are
  the screenshots of 7 pages other than a decision, light and dark, pixel for pixel. Three things differ. An issue
  number written `#n` is a link: 18 on the decisions 0002 to 0006. Bold around code is rendered: one entry of decision
  0006 showed its asterisks. The anchor of a heading follows the generator's rule (docs-site R8), which writes one
  hyphen where the former renderer, like GitHub, wrote one per space: two headings of the French Story page, written
  "Kairos : …" and "HERMES : …", moved from `#kairos--une-…` to `#kairos-une-…`; no page linked to them, and the
  search index follows. In the HTML, links between pages are written from the portal's root (`../../fr/story/` where
  `../story/` was) and lead to the same pages.
- **The build needs the generator's dependencies, the fetch does not** (2026-12-19, #57): `portal.yml` installs
  `tools/requirements-site.txt` on Python 3.11, as `checks.yml` does. `make_portal.py` imports `make_site` inside
  `build`, so the daily refresh keeps running `--fetch` on the runner's Python. Rejected: installing the
  dependencies in the daily refresh, where a failed download would stop the Gantt refresh for a step that does not
  use them.
- **Gantt in HTML and CSS** (2026-12-06): the portal serves no third-party script, and Mermaid would have to be bundled
  (several MB). Rejected: Mermaid in the page; an SVG rendered in CI with Node. It is a table: one column per wave,
  the bar a cell with its wave written for screen readers; a decision is named by its chip (2026-12-18, below). The Kairos version markers of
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
  The portal's is gone since #57; Kairos's copy is Kairos's to keep or replace.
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
  site keeps its own header under it. Its first form kept the portal's "[wip]" link in the header; **reopened on
  2026-12-18** (#1): the owner approved the theme preview, whose header has no name, since the bar's "[wip]" is the
  page's mark and the menu's "Home" leads home in the page's language; two "[wip]" one above the other read as a
  stutter. Rejected: keeping both.
- **The look comes from the theme** (2026-12-18, #1): the portal's own palette (`STYLE`, `DARK`) is gone; its
  stylesheet moved from a Python string to `tools/portal/style.css`, so that the theme's check reads it as CSS
  ([theme spec](theme.md) R5). Rejected: keeping the string and checking it from Python.
- **One block per repository, the charts on one axis** (2026-12-18, #1, the approved preview): a reader follows one
  tool at a time, and the blocks start open so the page reads as before and folding is the reader's choice. Every
  chart has the waves of the whole suite, so wave 3 sits in the same column in every block. Rejected: one chart for
  the suite (the former page, 60 rows before the first Kairos one); blocks closed by default (the Gantt hidden at
  first).
- **Neutral bars, a decision hollow and named by a chip** (owner, 2026-12-18): the terminal look is wanted, and the
  accent stays for links. The chip replaces the hidden "decision to take", so sighted readers and screen readers read
  the same word. Rejected: the accent for work and a solid block for decisions, the first try.
- **The summary's rules** (2026-12-18, #1): "in progress" is the first unfinished part in each repository's order
  (steps by number, phases by number, versions by version), "next" the one after; both come from the snapshot, so the
  daily refresh keeps them true with no word to update. `issues.json` has no dates, so the decisions are listed in the
  Gantt's order rather than by age. Rejected: the part with the most closed issues (it jumps between parts); writing
  the lines by hand in the sources (stale within a day).
- **Cards from level-3 sections** (2026-12-18, #1): the tools' texts stay in the Markdown sources, where the owner
  writes them in both languages, and the build only frames them; the chip comes from data. Rejected: the tools' texts
  in Python; a card syntax of the portal's own in the Markdown.
- **The index cut from the rendered page** (2026-12-17, #21): the renderer already wrote each heading with its anchor;
  cutting its HTML there gives the same anchors as the page, with no second Markdown parser. Rejected: parsing the
  sources again, which could disagree with the page on an anchor. Still the portal's own after #57: the generator
  indexes Markdown tokens, and the generated blocks are HTML. Generated blocks are indexed: the compatibility
  headings and the Gantt's issue titles are what a reader searches for; the Gantt's hidden "Wave n" labels come with
  them.
- **Both languages in one index** (2026-12-17, #21): one file at the root, as for HERMES; `l` lets the bar show each
  section once, in the page's language (suite-bar R10). Rejected: one index per language.

### Open questions

None. Q1 (README: progress table or link only) was answered on 2026-12-06: link only.

### Impacts on existing specs (applied)

- R10 and R11 (2026-12-17, #21) come from the [suite-bar spec](suite-bar.md); the non-functional "no JavaScript at
  all" has the bar's script as its one exception, and the out-of-scope entry about #21 is gone.
- R2, R4, R10, R12, R13 (2026-12-18, #1) come from the [theme spec](theme.md): the out-of-scope entry "Design" is
  gone.
- R14 (2026-12-19, #57): the [docs-site spec](docs-site.md) names the Python interface the portal uses and
  `Renderer.rewrite`, and its out-of-scope entry about the portal says what the portal keeps; the
  [theme spec](theme.md) rewrites its out-of-scope entry about #57; `CLAUDE.md` says that the portal's build needs the
  generator's dependencies.

- `gantt.md`: R11 (README section) withdrawn; R12 republishes the portal through `workflow_run`.
- `docs/plan/README.md` and `CLAUDE.md`: the portal is where users read the plan and the progress.
- R7 to R9 (2026-12-17): `gantt.md` R12 and its design say that the refresh also runs `make_portal.py --fetch` and
  commits `portal/compatibility.json`; `CLAUDE.md` names the file and its refresh.
