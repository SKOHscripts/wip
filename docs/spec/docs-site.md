# Documentation site

_Role: build the documentation site of a repository of the suite (specifications, decisions, plan, inventory,
contributor guide, traceability, code map) with a sidebar, tables of contents, full-text search, and links between the
documents, the code and the code map, and check its documents for broken links and references. One generator for wip,
HERMES and Kairos, configured per repository. Files covered: `tools/make_site.py`, `tools/site/` (page template,
stylesheet, script), `tools/requirements-site.txt`, `docs-site.json` and `code-map.json` (wip's
configuration), `.github/workflows/checks.yml`. Tests: `tools/test_make_site.py`._

Status: implemented on 2026-12-17; amended and implemented on 2026-12-17 by [#42](https://github.com/SKOHscripts/wip/issues/42)
(R6, R12, R13 and R18 amended, R19 added); amended on 2026-12-18 by [#44](https://github.com/SKOHscripts/wip/issues/44)
(R4, R10 and R16 amended, R20 to R22 added), by [#50](https://github.com/SKOHscripts/wip/issues/50)
(R18 and R19 amended, R23 to R25 added) and by [#49](https://github.com/SKOHscripts/wip/issues/49) (R19
amended: a `site` with a sub-site); amended on 2026-12-18 by [#1](https://github.com/SKOHscripts/wip/issues/1) (R19
amended, the suite theme); amended on 2026-12-19 by [#57](https://github.com/SKOHscripts/wip/issues/57) (the portal
renders its pages with the generator's passes: § Interfaces, no requirement changed); amended on 2026-12-31 by
[#87](https://github.com/SKOHscripts/wip/issues/87) (R26 added, the images and the videos). Ticket:
[#18](https://github.com/SKOHscripts/wip/issues/18).
Moved from the HERMES generator and its spec (HERMES `docs/spec/docs-site.md`, implemented on 2026-12-04), whose
requirements keep their numbers; what was HERMES's own became configuration.

## 1. Business need

### Problem and goal

HERMES built its documentation site with its own generator: specs, decisions, plan, inventory, traceability, code map
and search, published at `https://skohscripts.github.io/hermes/`. wip needs the same checks for its own decisions, plan
and specs, Kairos needs a site for its specifications (SKOHscripts/Kairos#314), and the portal may reuse it. A copy per
repository would drift, as the code map generators did ([code map spec](code-map.md)). The generator moves to wip, and
what was HERMES's own (its name, its repository, its sections, its "About" pages, its decision format, its logo)
becomes the configuration of each repository.

The goal: every repository of the suite builds its site, or checks its documents, with the same generator from its
`wip` submodule, and HERMES's published site does not change when it switches (SKOHscripts/hermes#35).

### Users and roles

- **Owner and contributors**: read and search the specs, decisions and plan; follow a requirement to its test and its
  code.
- **Reviewers and colleagues**: read the documentation without cloning the repository.
- **Each repository of the suite**: configures the generator, runs its check in CI, and publishes the site when it
  has one.
- **Coding agents**: keep using the Markdown index of the code map (`code-map.md` R1); the site adds
  nothing they need.

The site is public and read-only. Nobody needs a permission.

### Requirements

#### Publication

- **R1.** (withdrawn on 2026-12-17, when the generator moved to wip: publishing the site is each tool's own workflow,
  specified in that tool. wip does not publish this site, see Out of scope.)
- **R2.** On every push to `main` and every pull request of wip, wip's checks run the generator's check on wip's own
  documents. Any build error (R16) fails them.

#### Content

- **R3.** The sidebar starts with "Overview" (the home page), then shows the sections the repository lists in its
  configuration (R18), in the order of that list. The sections a repository can list:
  - "About": the pages the configuration names, in its order, from `docs/about/<page>.md`;
  - "Plan": `docs/plan/*.md`;
  - "Inventory": `docs/inventory/*.md`, one page per domain;
  - "Specifications": `docs/spec/*.md`, one page per spec, in the order of the index in `docs/spec/README.md` when
    there is one, by file name otherwise;
  - "Decisions": the register of R9, then one page per file of `docs/decisions/`;
  - "Traceability": the matrix of R10;
  - "Code map": the page of R7;
  - "Contributor guide": `CLAUDE.md`, then the shared skills `spec`, `commit` and `monte-carlo`.

  A section that is not listed is not built, and a listed section without any page is left out of the sidebar.
- **R4.** The home page shows the README's description of the repository, then the line "About <name>:" with a link
  to each "About" page when there is one, the phases table of the plan when it has one, the count of specs per status
  (implemented, specified, not implemented), and a card per listed section that has pages, with its page count. A spec
  without a status line in the suite format (R20) is in none of the three counts: the line says how many there are.
- **R5.** A decision is a file `docs/decisions/NNNN-<slug>.md` (four digits, never reused). Its title is its first
  line, and its first non-empty line under the title is
  `Status: <proposed | accepted | rejected | superseded by NNNN> on YYYY-MM-DD.`, followed by ` Issue: #<n>.`, which is
  required when the configuration says so (R18) and allowed otherwise. The site shows the status as a badge on the page
  and in the register.

#### Navigation

- **R6.** Every page has:
  - a top bar with the repository's logo, when it has one, and its name (link to the home page), and a link to the
    repository; it has no search field of its own, the search is the suite bar's (R12, R19) above it;
  - a left sidebar with every section and its pages, the current page highlighted and its section expanded;
  - an "On this page" table of contents built from the page's level-2 and level-3 headings, highlighting the heading
    being read;
  - a footer with "Edit this page" (the source file on GitHub) and "Generated from <short commit> on <YYYY-MM-DD>".

  At 360 px wide, the sidebar opens from a menu button, the table of contents folds into a block at the top of the
  page, and the page never scrolls horizontally (wide tables and code blocks scroll inside their own box).
- **R7.** The code map (`code-map.md` R4) is a page of the site at `/code/`, with the same top bar and
  sidebar. Each module's specs link to their site page, not to GitHub.
- **R8.** Every heading has a stable anchor derived from its text, and a link icon on hover or focus to copy its URL.
  Every requirement `**Rn.**` of a spec has the anchor `rn` (`/spec/code-map/#r3`). Every feature ID of an inventory
  (`GRD-01`) has its own anchor.

#### Links between documents, code and decisions

- **R9.** The "Decisions" section opens on a **register**: one row per decision file (number, title, status, date) and
  one row per entry of every spec's "Decisions and pitfalls" section (its bold lead, its date, its spec). The register
  is sorted by date, newest first, and filtered as the user types.
- **R10.** The "Traceability" page shows, for every feature ID of the inventory, the requirements that cite it, the
  tests that prove them (from the success criteria), whether each test exists, and the code files of the spec's
  traceability table. Below, the same columns list every requirement of every spec. Gaps are shown in their own
  column, in words and not by colour alone: "no requirement", "no test", "test not found", "test does not cite its
  requirement", and "not implemented yet" for a requirement of a spec whose status line says it is not implemented
  (R20).
- **R11.** In every rendered document:
  - a relative Markdown link to another document (`[spec](code-map.md)`, `../decisions/0001-…md#context`) becomes a
    link to its site page, and a link to another file of the repository a link to that file on GitHub;
  - a backticked citation of a source file (`.py`, `.kt`, `.kts`), with or without `::name`, becomes a link to the file
    on GitHub at the published commit (at the declaration's line for `::name`), followed by a link to the module in the
    code map;
  - a requirement reference written `<spec> Rn` or `` `<spec>.md` Rn `` (`code-map R3`) becomes a link to that
    requirement, and a bare `Rn` inside a spec becomes a link to the spec's own requirement;
  - a backticked spec file name (`` `code-map.md` ``) becomes a link to the spec's page;
  - a feature ID (`GRD-01`) becomes a link to its inventory row;
  - `#<n>` becomes a link to the GitHub issue or pull request `n` of the repository.

#### Search

- **R12.** The search is the suite bar's (R19), and its field is the page's only one: it searches the full text of
  every page (titles, headings, body, requirement and feature IDs, cited file names) through the site's
  `search-index.json`. Results, their keyboard behaviour (the `/` key, arrow keys, Enter, Escape) and the "No result"
  sentence are those of [suite-bar R4 and R9](suite-bar.md). An exact ID or file name (`R3`, `GRD-01`, `make_site.py`)
  is still listed first, by the suite's ranking. Amended by #42: the site's own grouping of results by sidebar
  section, 6 per section and 40 in all, is withdrawn: the bar groups by site, 8 per site. A site with no `site` key
  (R18) has no search field.
- **R13.** The search works from the published files alone: no service, no third party. Amended by #42: besides its
  own `search-index.json`, a page served from the suite's origin fetches the two other sites' indexes there, as
  suite-bar R7 says, and nothing else.

#### Code map and Kotlin

- **R14.** (withdrawn on 2026-12-17: reading Kotlin is the code map generator's, `code-map.md` R1.)

#### Build

- **R15.** For the same repository content, configuration and `--stamp`, the generated site is identical byte for
  byte, apart from the date of the footer.
- **R16.** The build fails, listing each error with its file and line, when a document has: a relative link to a file
  or anchor that does not exist; a requirement reference or feature ID that does not exist; two requirements with the
  same ID in one spec; a decision file whose name or status line breaks R5. It also fails when an "About" page of the
  configuration is missing, or its logo does not exist. It also fails when a document shows an image whose address is
  on another origin (`http://`, `https://` or `//`): the site loads nothing from another origin (§ Non-functional
  requirements), and the home description is the one place where such images are left out instead (R21). A code
  citation that does not resolve fails the build in a spec, unless its status line says it is not implemented, as in
  `code-map.md` R3.
- **R17.** `python3 <wip>/tools/make_site.py --out DIR`, run from a repository's root, writes the site into DIR. With
  `--check`, it builds in memory, reports the errors of R16 and writes nothing. With `--stamp TEXT`, the footer shows
  TEXT as the commit. On any error it writes nothing and exits with status 1; without `--out` or `--check`, it prints
  its usage and exits with status 2.

#### Configuration

- **R18.** A repository configures the site in `docs-site.json` at its root: its name, its logo, its sections (R3),
  its "About" pages, whether a decision's status line names its issue (R5), since #42 its `site` among the
  suite's (R19), and since #50 the language of its documents (R23). The repository's GitHub URL is the `repo` of its `code-map.json` (`code-map.md` R6). When
  `docs-site.json` is missing or not valid JSON, has no name or no sections, lists an unknown section, has a `site`
  that is not one of the suite's or a `lang` that is not a language tag, or when `code-map.json` gives no `repo`, the generator writes nothing and exits with
  status 2, naming the file and the problem.
- **R19.** When `docs-site.json` has a `site` (R18), every page of the site, the code map's too, starts with the suite
  bar of that site ([suite-bar spec](suite-bar.md)), above the page's top bar (R6), in the page's language when the
  bar has its texts in it, in English otherwise (R23), with the link of that site marked as the current one. The page takes the bar from `tools/suite_bar.py`, which writes its markup and its
  `<head>` lines; the site serves the bar's files under `suite/` and the theme's fonts under `suite/fonts/`. The page
  shows the kept light or dark choice from its first paint, and its colours, the theme's tokens, honour that choice:
  the dark colours apply when the reader chose dark, or when the reader chose nothing and the system is dark
  (suite-bar R12, R13, § Interfaces step 4). With a `site` or without, every page loads the theme's tokens first, then
  its shared components, then the site's stylesheet ([theme spec](theme.md) R7).
  The bar scrolls away with the page while the top bar stays at the top: the sidebar and the "On this page" block
  stay fully reachable at any scroll position, at desktop and phone width, because their height leaves out the part of
  the bar still on screen (and at phone width the open sidebar starts under the top bar, wherever the page is scrolled).
  When the `site` has a sub-site in the suite (suite-bar R14: `Kairos`, whose sub-site is `docs/`), the generated site
  is that sub-site, published at its folder, and every page tells its bar so (suite-bar R15): the bar then also reads
  the site's own index, from the folder above the generated site's root, and shows the generated site's group first.
  The generator takes it from the `site` alone, with no key of its own. A `site` with no sub-site (`hermes`, `wip`) marks
  nothing.
  When there is no `site`, the pages show no bar, no search field and no theme control, and follow the system's light
  or dark setting; every other requirement is unchanged. Without JavaScript, the bar shows its name and links
  (suite-bar R2).

- **R20.** A spec's status badge, and the counts of R4 and R10, come from its `Status:` line, the one of the suite's
  format (`Status: implemented …` or `Status: specified …, not implemented`), and from nothing else. A spec with no
  line that starts with `Status:` has no badge, is not counted as implemented, specified or not implemented, shows no
  "not implemented yet" gap; its code citations stay checked as an implemented spec's are (R16). Status lines in
  another format, such as the French ones of the older specs of Kairos, are not read (§ Open questions).
- **R21.** The home description (R4) leaves out every line of the README introduction that starts with `<`, indented
  or not, since the generator does not render HTML. It also leaves out every image whose address is on another origin,
  such as the badges of a README written for GitHub, with the link that wraps nothing else; a paragraph left empty is
  dropped. The other pages are not changed by this rule: R16 fails the build on such an image.
- **R22.** A link of the README description to one of the README's own headings that is not in the description (such as
  `#development`, below its first level-2 heading) becomes a link to that heading of the README on the repository, at
  the published commit (R11). A link to a heading the README does not have is still an error (R16).

- **R23.** `docs-site.json` has an optional `lang`, the language of the repository's documents, as a language tag
  (`en`, `fr`, `pt-BR`; default `en`). A page's `<html lang>` is the language of its content: `lang` for the
  repository's documents and for the home page (whose description is the README's), `en` for the pages the generator
  writes whole (the decision register, the traceability matrix, the code map) and for the shared skills (R3), which are
  in English. The generator's own words stay English, and whatever of them sits in a page in another language carries
  `lang="en"`: the skip link, the top bar, the sidebar (its section names and the labels the generator gives, such as
  "Overview" and "Index and template"; each page title carries the language of its page), "On this page", the status
  badges, the footer, the link of each heading and the "map" link of a citation, and on the home page its title, its
  headings, counts and section cards, the line "About <name>:" and "Phases". The suite bar gets the page's language
  when it has texts in it (`en` or `fr`, suite-bar R5), otherwise English in an element with `lang="en"`. With `lang`
  `en` nothing is added, and a page is what it was. The search entries carry no `l` whatever `lang` is (§ Decisions).
- **R24.** The search index stays within the budget of suite-bar R6, 1,500,000 bytes of JSON. When the index built
  from the full texts is larger, the text `x` of every entry is cut to the largest number of characters, the same for
  all entries, with which the index fits, and the spaces left at the end of a cut text are dropped. Nothing else is
  cut or removed: every entry keeps its `u`, `p`, `s`, `h` and `i`, so a title, a heading, a requirement or feature ID
  and a file name still find their entry. No text is cut under 2,000 characters: an index that does not fit with that
  length is written with it, over the budget. The build reports a warning with the size, the budget and the length,
  and, at that floor, by how much the index is over. An index that does not fit even without any text is an error. An
  index within the budget is written as before, byte for byte.
- **R25.** A cited file is always linked to the file on the repository (R11). The "map" link that follows it, to the
  module in the code map, exists only when the "Code map" section is listed (R3, R7); otherwise the citation has the
  link to the file alone, and no page of the site links to `code/`. There is no setting to point those links at a
  code map built elsewhere (§ Decisions).
- **R26.** An image that a page names, by an address relative to its document, is copied into the site under `media/`,
  at its path in the repository, and shown there, as wide as the text at most. Nothing else is copied. When the address
  ends in `.mp4`, the page shows a video instead, as wide as the text, in a frame of 16 by 9: the controls of the
  browser, the picture of the same name in `.jpg` until the person presses play, and the text of the image as its name
  and as the link that a browser without video shows. It never plays by itself, and the file is not asked for before
  play. The build fails, as in R16, when the image, the video or its picture is not a file of the repository, or when a
  video has no text.

### Business rules and data

- `docs-site.json` keys:

  | Key | Type | Default | Meaning |
  |-----|------|---------|---------|
  | `name` | text, required | | The repository's name, in the top bar and the titles: "HERMES", "[wip]". |
  | `sections` | list, required, not empty | | The sections after "Overview", in sidebar order, among "About", "Plan", "Inventory", "Specifications", "Decisions", "Traceability", "Code map", "Contributor guide". |
  | `logo` | path relative to the root | none | An SVG file, served as `logo.svg`: the icon of the pages and the image of the top bar. |
  | `about` | list of `[page, label]` | `[]` | The "About" pages: source `docs/about/<page>.md`, sidebar label. |
  | `decision_issue` | boolean | `false` | A decision's status line must end with ` Issue: #<n>.` (R5). |
  | `site` | text | none | The repository's site among the suite's, as the key of suite-bar § Business rules: `wip`, `hermes` or `Kairos` (capital K), case included. Any other value stops the build (R18). Without it, the pages carry no suite bar (R19). |
| `lang` | language tag | `en` | The language of the repository's documents, written in the `lang` attribute of their pages (R23). Anything that is not a tag (letters, then `-` and subtags) stops the build (R18). |

- Site URLs, one folder per page: `/`, `/about/` (page `index`), `/about/<page>/`, `/plan/` (`docs/plan/README.md`),
  `/plan/<name>/`, `/inventory/<domain>/`, `/spec/` (`docs/spec/README.md`), `/spec/<name>/`, `/decisions/`
  (register), `/decisions/<NNNN-slug>/`, `/traceability/`, `/code/`, `/guide/` (`CLAUDE.md`), `/guide/<skill>/`.
- The home description is the README's text before its first level-2 heading, without its HTML lines and the images
  from another origin (R21).
- The phases table is the table under the `## Phases` heading of `docs/plan/README.md`. It is shown on the home page,
  and in place of the line `<!-- phases -->` of an "About" page.
- The "Specifications" section opens on `docs/spec/README.md`, "Index and template", when it exists. A spec missing
  from that index is published at the end of the section and listed as a warning; without an index, there is no
  warning.
- A feature ID matches `[A-Z]{3}-[0-9]{2}`. The first three letters name the inventory file through its front line
  `Prefix: GRD`.
- A requirement reference in another document is a spec file name without `.md`, a space, then `R` and a number.
- A spec cites a feature in plain text. A feature ID in a code span is an example: it is not linked and does not count
  in the traceability matrix.
- A requirement's tests are the backticked `file::name` citations of its success criteria line, which starts with the
  requirement IDs (`R1, R2:` or `R1 to R3:`). Its code is the citations of its row in the traceability table.
- A test cites its requirement when its docstring (Python) or KDoc (Kotlin) starts with the spec name and the
  requirement (`sync R3: …`, or `sync R3, R4: …`).
- Inventory files cite the reference implementation of a tool, a different repository: their code citations are
  shown as code, never linked or checked.
- A code citation links to GitHub at the commit given by `--stamp` (`main` without it), so the links of a published
  page always show the code that page was generated from.
- The search index is `search-index.json` at the site's root, in the suite's format ([suite-bar spec](suite-bar.md),
  § Business rules), with no `l` (R23): one entry per heading section, plus one per requirement and per feature so that
  an ID lands on its line; `s` is the entry's sidebar section (R3), `i` the requirement and feature IDs and the cited
  file names found in it. Its texts are cut when the index is over the budget (R24). Its ranking is the suite's.
- The skills' front matter (`name`, `description`) is shown as the page title and lead, not as raw text.
- The footer of the "Traceability" and "Code map" pages links to the generator that builds them: under `wip/tools/`
  in a repository that pins wip, under `tools/` in wip.

### Errors and edge cases

- Empty folder (`docs/decisions/` before the first decision): the section exists and says "No decision yet."
- A page with no level-2 heading has no "On this page" block.
- A document that is not valid UTF-8 fails the build with its path.
- No logo: the top bar shows the name alone, at every width, and the pages have no icon.
- JavaScript disabled: every page and link works. Search, the theme control, the "On this page" highlight and the
  sidebar menu at phone width need JavaScript; without it, the bar's field and control are hidden (suite-bar R2) and
  the sidebar is shown above the content.
- No `site` in the configuration (wip's own documents, which are checked and not published; a repository that is not a
  site of the suite): no bar, no search field, no theme control, as before the suite bar existed, minus the page's own
  search field. The search index is still written. A fork of a tool keeps the tool's `site`: off the suite's origin,
  the bar searches the fork's own index only (suite-bar R8).
- An issue reference `#n` is not checked: issues live on GitHub, outside the build.

### Non-functional requirements

- **No third party at runtime**: no script, stylesheet, font or image from another origin. Fonts are served by the
  site.
- **Design**: the suite theme ([theme spec](theme.md)): its tokens for every colour, font, size and spacing, its
  components (cards, chips, fields, tables), the system font for text and JetBrains Mono for identity and data. The
  theme follows the system light or dark setting, or the reader's choice kept by the suite bar when the page shows it
  (R19).
- **Accessibility**: WCAG 2.1 AA contrast; every control reachable and usable with the keyboard; a "Skip to content"
  link; the sidebar menu and the search results announced to screen readers (`aria-expanded`, `role="listbox"`).
- **Performance**: building the documentation of a repository of the suite takes under 10 s on a CI runner. A page
  weighs under 200 kB without the search index; the search index stays under 1.5 MB uncompressed and loads only when
  the search field is first focused. A search returns in under 50 ms on that index.
- **Dependencies**: Python ≥ 3.11; `markdown-it-py` and `mdit-py-plugins` pinned with hashes in
  `tools/requirements-site.txt`. The other scripts of `tools/` keep running with the standard library alone; the unit
  tests of `tools/` need the pinned dependencies, since they include this generator's.

### Success criteria

- R2: wip's checks install the pinned dependencies and run the check, and wip's documents build without error
  (`tools/test_make_site.py::SiteTest.test_wip_checks_run_the_site_check`).
- R3, R4, R5: `tools/test_make_site.py::SiteTest.test_sections_order_and_home_counts`,
  `tools/test_make_site.py::SiteTest.test_about_section`,
  `tools/test_make_site.py::SiteTest.test_decision_status_badge`.
- R6, R8: `tools/test_make_site.py::SiteTest.test_page_layout_sidebar_toc_footer`,
  `tools/test_make_site.py::SiteTest.test_anchors_for_headings_requirements_and_features`.
- R7: `tools/test_make_site.py::SiteTest.test_code_map_links_to_spec_pages`.
- R9: `tools/test_make_site.py::SiteTest.test_decision_register_rows_and_order`.
- R10: `tools/test_make_site.py::SiteTest.test_traceability_gaps`.
- R11: `tools/test_make_site.py::SiteTest.test_links_documents_code_requirements_features_issues`.
- R24: `tools/test_make_site.py::SiteTest.test_index_is_cut_to_the_budget`,
  `tools/test_make_site.py::SiteTest.test_index_cut_keeps_a_floor`.
- R12, R13: `tools/test_make_site.py::SiteTest.test_search_index_content_and_size`; the page has no field of its own
  (`tools/test_make_site.py::SiteTest.test_suite_bar_on_every_page`); the search behaviour is checked in a browser on a
  published site at 360 px and on desktop, in light and dark themes (manual check, listed in the pull request of the
  repository that publishes it).
- R15: `tools/test_make_site.py::SiteTest.test_output_is_deterministic`.
- R16, R17: `tools/test_make_site.py::SiteTest.test_build_errors_with_file_and_line`,
  `tools/test_make_site.py::SiteTest.test_about_broken_link`,
  `tools/test_make_site.py::SiteTest.test_check_mode_writes_nothing`.
- R18: `tools/test_make_site.py::SiteTest.test_configuration`.
- R20, and R4 and R10 as amended: `tools/test_make_site.py::SiteTest.test_spec_without_status_line_has_no_badge_and_no_count`.
- R21: `tools/test_make_site.py::SiteTest.test_home_leaves_out_indented_html_and_foreign_images`.
- R22: `tools/test_make_site.py::SiteTest.test_readme_link_to_heading_below_the_description`.
- R16, as amended for images: `tools/test_make_site.py::SiteTest.test_image_from_another_origin_is_an_error`.
- R19: `tools/test_make_site.py::SiteTest.test_suite_bar_on_every_page`,
  `tools/test_make_site.py::SiteTest.test_subsite_pages_tell_their_bar`,
  `tools/test_make_site.py::SiteTest.test_no_bar_without_site`,
  `tools/test_make_site.py::SiteTest.test_stylesheet_follows_choice`,
  `tools/test_make_site.py::SiteTest.test_room_under_the_bar`; the placement itself, the bar's search, theme control
  and `/` key on a generated page, the look light and dark, at 360 px and on desktop (a sidebar and a table of contents
  taller than the window, at several scroll positions): manual check in Firefox, listed in the pull request (the
  placement is plain DOM measurement, which the unit tests cannot run).
- R23: `tools/test_make_site.py::SiteTest.test_page_language`.
- R25: `tools/test_make_site.py::SiteTest.test_code_map_links_need_the_section`.
- R26: `tools/test_make_site.py::SiteTest.test_images_of_the_repository_are_served`,
  `tools/test_make_site.py::SiteTest.test_video_of_the_repository`.
- Non-functional, third party: `tools/test_make_site.py::SiteTest.test_no_third_party_resource`.
- Parity with HERMES, the proof for SKOHscripts/hermes#35: the HERMES site built by its own generator and by this one
  with the HERMES configuration, same commit and `--stamp`, compared with `diff -r` (manual check, results in the pull
  request).

### Out of scope / deferred

- **Publishing wip's site**: not asked by #18; the portal already publishes wip's plan and decisions. wip runs the
  check only.
- **Building the portal with `make_site.py --out`**: since #57 the portal renders its pages with this generator's
  passes (§ Interfaces), which is what [decision 0002](../decisions/0002-sites-first.md) planned, and keeps its own
  list of pages, page template and generated blocks ([portal spec](portal.md) R14). The portal is not a
  configuration of this site: see the portal spec's § Decisions.
- **Each tool's adoption**: HERMES drops its copy and runs this one from its `wip` submodule
  (SKOHscripts/hermes#35); Kairos builds its site with it (SKOHscripts/Kairos#314).
- **Each tool's adoption of the bar**: HERMES sets `"site": "hermes"` when it takes this version of wip
  (SKOHscripts/hermes#36), Kairos `"site": "Kairos"` (SKOHscripts/Kairos#314). The bar itself is R19.
- **Bar and page top bar in one**: the bar sits above the top bar and scrolls away with the page; see § Decisions.
- **A look per repository**: every site uses the stylesheet, script and fonts of `tools/site/` until the suite theme
  ([#1](https://github.com/SKOHscripts/wip/issues/1)); see § Decisions.
- **Link checks of the Markdown files outside the site**: the check covers the documents of the listed sections and
  the README's description. In wip, `CHANGELOG.md`, the rest of the README, `.claude/suite.md`, the spec template and
  the pull-request template are no longer checked; the portal's pages are checked by the portal's own build
  (`portal.md` R5).
- Syntax highlighting of code blocks: it would add a dependency for little value in specs, which quote little code.
- Versioned documentation (one site per release).
- Translations of the generator's own words ("On this page", the section names, the badges…): they stay English,
  marked as such (R23); see § Decisions.
- A setting to point the code map links at a code map built elsewhere: see § Decisions (R25).
- Subtitles, several sizes or formats of a video, and frames other than 16 by 9 (R26): no document needs them.
- Making coverage gaps fail the build (feature without requirement, requirement without test). The matrix shows them;
  turning them into errors, domain by domain, is SKOHscripts/hermes#26.
- API documentation generated from KDoc (Dokka): reconsidered once there is Kotlin code to document.

## 2. Technical solution

### Design

- `tools/make_site.py` works in passes over `Doc` records, one per page, gathered in a `Site` that holds the
  configuration:
  0. `load_config` reads `docs-site.json` over `DEFAULTS`, checks it against `SECTIONS`, and takes `repo` from the code
     map's configuration; a problem raises `ConfigError` (R18).
  1. `collect` reads the sources of the listed sections (§ Business rules), with the decision status lines (R5).
     `tool_source` gives the source shown in the footer of the generated pages.
  2. `parse` turns Markdown into tokens with `markdown-it-py` (CommonMark, tables, and the front matter and task list
     plugins of `mdit-py-plugins`; raw HTML is escaped), drops the title (shown by the template) and sets the anchors
     of headings, requirements, features and "Decisions and pitfalls" entries (R8).
  3. `Renderer.rewrite` rewrites the token stream (R11): `Renderer.relative` for links, `Renderer.citation` for code
     spans, `Renderer.references` for requirement, feature and issue references in text. Code blocks are separate
     tokens, so they are never touched. `Renderer.render` runs it, then adds the table of contents and the link of
     each heading (R6, R8) and renders the page; `search_entries` then builds the page's part of the search index.
  4. `home`, `register` (with `pitfalls`), `traceability` (with `criteria`, `test_state`, `test_doc`) and `code_page`
     build the generated pages of the listed sections; `page` puts each one in the template with `sidebar` and `toc`.
- It imports the code map generator, its sibling `tools/make_code_map.py`, for the model (modules, declarations,
  `names_in` for `::name`) and its configuration. There is one source for citations, so the site, the code map and
  its `--check` agree on what a citation is.
- `tools/site/page.html` is the single page template; `page` fills its placeholders (`@@NAME@@`, `@@ICON@@`,
  `@@LOGO@@`, `@@TITLE@@`, `@@NAV@@`, `@@BODY@@`…). `page.html` links the theme's components, `suite/theme.css`,
  then `tools/site/style.css`, which holds the site's layout on the theme's tokens and no value of its own
  ([theme spec](theme.md) R5): the top bar, the sidebar, the tables of contents, the badges as the theme's chips, the
  register, the code map.
  `tools/site/site.js` sets `--bar`, the height of the suite bar still on screen, on load, scroll and resize; the
  stylesheet takes it off the height of the sidebar and of the table of contents, and puts the phone-width sidebar
  under it and the top bar, one mechanism for both widths. It also highlights the table of contents, opens the sidebar
  menu, filters the register and drives the code map graph; it has no search. The
  search and the theme control are the suite bar's ([suite-bar spec](suite-bar.md)): `page` takes the markup and the
  `<head>` lines of `tools/suite_bar.py` (`bar`, `head`) when the configuration has a `site` (R19; `sub=True` when the
  site has a sub-site), and without one
  the theme's tokens and the script line, since `site.js` uses the engine's `fold` for the filters; `build` serves
  `suite_bar.files()` (`suite/tokens.css`, `suite/suite.css`, `suite/theme.css`, `suite/suite.js`) and
  `suite_bar.fonts()` (`suite/fonts/`), and every page loads the script before `site.js`. The dark colours, by the
  kept choice or the system, are the tokens' (suite-bar § Interfaces step 4).
- The code map page puts `make_code_map.svg` and `make_code_map.module_list` in the same template, with spec links to
  site pages.
- wip's configuration: `docs-site.json` lists "Plan", "Specifications", "Decisions" and "Contributor guide", without
  a logo; `code-map.json` gives wip's repository URL. `.github/workflows/checks.yml` installs
  `tools/requirements-site.txt` on Python 3.11 before the unit tests, and runs `make_site.py --check`.

### Interfaces

| Option | Effect |
|--------|--------|
| `--out DIR` | Writes the site into DIR, creating it if needed. |
| `--check` | Builds in memory, prints the errors (R16) on standard error, exits 1 if there is one. |
| `--stamp TEXT` | Commit shown in the footer and used by the links to the code (CI passes `$GITHUB_SHA`). |
| `--root DIR` | Repository root (default: the current directory). |

```bash
pip install --require-hashes -r wip/tools/requirements-site.txt   # once, in a virtual environment
python3 wip/tools/make_site.py --check                             # in a tool; `tools/` in wip
python3 wip/tools/make_site.py --out _site && python3 -m http.server -d _site   # local preview
```

Python interface for the portal ([portal spec](portal.md) R14), which renders its own pages with the passes above:
`markdown`, `Site`, `Doc`, `parse`, `Renderer.rewrite`, `rel`, `slug`, `first_title`, `DECISION_STATUS_RE`. A `Site`
made by hand needs `repo` and `sections` in its configuration; with no source files (`Site.files` empty), a code
citation stays plain code.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R2 | `.github/workflows/checks.yml`, `docs-site.json`, `code-map.json` | `tools/test_make_site.py::SiteTest.test_wip_checks_run_the_site_check` |
| R3 | `tools/make_site.py::collect`, `tools/make_site.py::sidebar` | `tools/test_make_site.py::SiteTest.test_sections_order_and_home_counts`, `tools/test_make_site.py::SiteTest.test_about_section` |
| R4 | `tools/make_site.py::home`, `tools/make_site.py::phases_table` | `tools/test_make_site.py::SiteTest.test_sections_order_and_home_counts`, `tools/test_make_site.py::SiteTest.test_about_section` |
| R5 | `tools/make_site.py::collect`, `tools/make_site.py::badge` | `tools/test_make_site.py::SiteTest.test_decision_status_badge` |
| R6 | `tools/make_site.py::page`, `tools/make_site.py::sidebar`, `tools/make_site.py::toc`, `tools/site/page.html`, `tools/site/site.js` | `tools/test_make_site.py::SiteTest.test_page_layout_sidebar_toc_footer` |
| R7 | `tools/make_site.py::code_page`, `tools/make_code_map.py::module_list` | `tools/test_make_site.py::SiteTest.test_code_map_links_to_spec_pages` |
| R8 | `tools/make_site.py::parse`, `tools/make_site.py::Renderer.render` | `tools/test_make_site.py::SiteTest.test_anchors_for_headings_requirements_and_features` |
| R9 | `tools/make_site.py::register`, `tools/make_site.py::pitfalls` | `tools/test_make_site.py::SiteTest.test_decision_register_rows_and_order` |
| R10 | `tools/make_site.py::traceability`, `tools/make_site.py::criteria`, `tools/make_site.py::test_state`, `tools/make_site.py::test_doc` | `tools/test_make_site.py::SiteTest.test_traceability_gaps` |
| R11 | `tools/make_site.py::Renderer.rewrite`, `tools/make_site.py::Renderer.inline`, `tools/make_site.py::Renderer.relative`, `tools/make_site.py::Renderer.citation`, `tools/make_site.py::Renderer.references` | `tools/test_make_site.py::SiteTest.test_links_documents_code_requirements_features_issues` |
| R12, R13 | `tools/make_site.py::search_entries`, `tools/make_site.py::build`, `tools/suite/suite.js` | `tools/test_make_site.py::SiteTest.test_search_index_content_and_size`, `tools/test_make_site.py::SiteTest.test_suite_bar_on_every_page` |
| R15 | `tools/make_site.py::build` (sorted output, compact JSON) | `tools/test_make_site.py::SiteTest.test_output_is_deterministic` |
| R16 | `tools/make_site.py::collect`, `tools/make_site.py::parse`, `tools/make_site.py::Renderer.relative`, `tools/make_site.py::Renderer.citation`, `tools/make_site.py::Renderer.inline`, `tools/make_site.py::build` | `tools/test_make_site.py::SiteTest.test_build_errors_with_file_and_line`, `tools/test_make_site.py::SiteTest.test_about_broken_link`, `tools/test_make_site.py::SiteTest.test_image_from_another_origin_is_an_error` |
| R17 | `tools/make_site.py::main` | `tools/test_make_site.py::SiteTest.test_check_mode_writes_nothing` |
| R18 | `tools/make_site.py::load_config`, `tools/make_site.py::DEFAULTS`, `tools/make_site.py::SECTIONS`, `tools/make_site.py::ConfigError`, `tools/make_site.py::page`, `tools/make_site.py::main` | `tools/test_make_site.py::SiteTest.test_configuration` |
| R19 | `tools/make_site.py::page`, `tools/make_site.py::build`, `tools/make_site.py::load_config`, `tools/site/page.html`, `tools/site/style.css`, `tools/suite_bar.py::bar`, `tools/suite_bar.py::head`, `tools/suite_bar.py::files`, `tools/suite_bar.py::fonts` | `tools/test_make_site.py::SiteTest.test_suite_bar_on_every_page`, `tools/test_make_site.py::SiteTest.test_subsite_pages_tell_their_bar`, `tools/test_make_site.py::SiteTest.test_no_bar_without_site`, `tools/test_make_site.py::SiteTest.test_stylesheet_follows_choice`, `tools/test_make_site.py::SiteTest.test_room_under_the_bar` |
| R20 | `tools/make_site.py::collect`, `tools/make_site.py::home`, `tools/make_site.py::traceability` | `tools/test_make_site.py::SiteTest.test_spec_without_status_line_has_no_badge_and_no_count` |
| R21 | `tools/make_site.py::home`, `tools/make_site.py::drop_foreign_images` | `tools/test_make_site.py::SiteTest.test_home_leaves_out_indented_html_and_foreign_images` |
| R22 | `tools/make_site.py::home`, `tools/make_site.py::anchors_of`, `tools/make_site.py::Renderer.relative` | `tools/test_make_site.py::SiteTest.test_readme_link_to_heading_below_the_description` |
| R23 | `tools/make_site.py::lang_attr`, `tools/make_site.py::doc_lang`, `tools/make_site.py::page`, `tools/make_site.py::sidebar`, `tools/make_site.py::toc`, `tools/make_site.py::badge`, `tools/make_site.py::home`, `tools/make_site.py::load_config`, `tools/site/page.html` | `tools/test_make_site.py::SiteTest.test_page_language` |
| R24 | `tools/make_site.py::fit_index`, `tools/make_site.py::build` | `tools/test_make_site.py::SiteTest.test_index_is_cut_to_the_budget`, `tools/test_make_site.py::SiteTest.test_index_cut_keeps_a_floor` |
| R25 | `tools/make_site.py::Renderer.citation` | `tools/test_make_site.py::SiteTest.test_code_map_links_need_the_section` |
| R26 | `tools/make_site.py::Renderer.picture`, `tools/make_site.py::Renderer.media`, `tools/make_site.py::build`, `tools/site/style.css` | `tools/test_make_site.py::SiteTest.test_images_of_the_repository_are_served`, `tools/test_make_site.py::SiteTest.test_video_of_the_repository` |
| Third party | `tools/make_site.py::build` (fonts served by the site, `tools/suite_bar.py::fonts`) | `tools/test_make_site.py::SiteTest.test_no_third_party_resource` |

### Decisions and pitfalls

- **In-house generator on `markdown-it-py`, rather than MkDocs Material** (2026-12-04, HERMES). The features that
  matter here (citations linked to code and code map, requirement and feature references, decision register,
  traceability matrix) need the model the code map already builds; with MkDocs, each would be a plugin around a theme
  we would have to override. A Markdown parser is the only part not worth writing: CommonMark has too many edge cases.
  Rejected: a standard-library-only Markdown subset (fragile), MkDocs Material (theme and plugin coupling).
- **Plan, inventory and decisions versioned in the repository** (2026-12-04, owner's choice for HERMES). Issues cannot
  be checked by CI or linked one-to-one with specs; files can.
- **Search index loaded on first focus**: pages stay light, and the index is fetched once.
- **A video is written as an image** (2026-12-31, #87): `![what it shows](film.mp4)`. The generator renders no HTML
  (R21), and GitHub shows the text as a link. Rejected: HTML allowed in the documents, for one element; a player of our
  own, when the browser's is reached with the keyboard and speaks the person's language.
- **The picture of a video is found by its name** (2026-12-31, #87), so that it cannot be forgotten: without it, a
  browser shows an empty frame, since nothing of the file is loaded before play.
- **Before #87, an image of the repository was a broken one**: its address was left as it was written, nothing was
  copied, and the build said nothing.
- **IBM Plex served by the site** (2026-12-04, owner's choice for HERMES; **superseded on 2026-12-18** by the suite
  theme, [#1](https://github.com/SKOHscripts/wip/issues/1): the system font and JetBrains Mono, served under
  `suite/fonts/`). The charter's typefaces, with no third
  party. Only the Latin-1 subsets of the weights used are shipped (Sans 400, 500, 600, 700 and Mono 400, 500, 600,
  plus the Sans "Pi" subset for arrows and mathematical signs): about 170 kB, each file loaded only when a page uses it.
- **Body text at 15 px, interface at 13 px** (2026-12-04; **superseded on 2026-12-18** by the theme's type scale,
  body 16 px and interface 14 px, [theme spec](theme.md)). The charter's 13 px base is for a dense application. Long
  specs are read, not scanned, so the prose is larger; the sidebar, tables of contents and tables keep 13 px.
- **The matrix also lists every requirement** (2026-12-04). A requirement that covers no inventory feature, and every
  requirement of a repository without an inventory, still shows its tests and gaps.
- **Anchors computed by the generator, not by a plugin** (2026-12-04). Requirement, feature and decision anchors need
  the same "taken" set as heading anchors to stay unique, and a GitHub-like slug keeps links copied from GitHub working.
- **One page source for the code map** (2026-12-04). The site renders the graph and the module list from the code map
  generator in its own template.
- **Moved, not rewritten** (2026-12-17). The HERMES generator, its tests and its assets come over unchanged apart from
  the configuration, so the HERMES site stays the same (parity, § Success criteria). Requirements and test names keep
  their HERMES numbers and names; R1 and R14, which belong to the tool's workflow and to the code map, are withdrawn
  rather than renumbered.
- **Configuration in `docs-site.json` at the repository's root** (2026-12-17), like `code-map.json`: the publishing
  workflow, the CI check and a local preview read the same settings, and a tool runs the generator from its `wip`
  submodule with no option. Rejected: options on the command line (repeated in each workflow); keys added to
  `code-map.json` (that file configures another generator, `code-map.md` R6).
- **The repository URL comes from `code-map.json`** (2026-12-17): one place per repository. The site is built on the
  code map's model anyway. wip gains a `code-map.json` holding only `repo`.
- **A fixed set of sections, listed and ordered by the repository** (2026-12-17). What differs between wip and HERMES
  is which sections exist, not where their files are: both keep `docs/plan`, `docs/spec` and `docs/decisions`.
  Rejected: configurable folders and section types, which no repository needs today.
- **`decision_issue`** (2026-12-17). HERMES decisions always name their issue and its check must stay; wip's decision
  0001 predates its issues, and wip's `CLAUDE.md` does not ask for one. Rejected: relaxing the format for every
  repository, which would silently drop a HERMES check.
- **"About" pages listed in the configuration** (2026-12-17). The four HERMES user pages were a constant of the
  generator (HERMES `user-pages.md`); their sources stay in `docs/about/`, their order and labels move to the
  configuration. A missing page names `docs-site.json` instead of the HERMES spec.
- **An optional logo** (2026-12-17). wip has none. Without it, the template's `@@ICON@@` and `@@LOGO@@` stay empty,
  and at phone width the stylesheet hides the name only when a logo precedes it (`.brand img + span`), so the brand
  link never ends up empty.
- **One look for every site until the suite theme** (2026-12-17; **done on 2026-12-18**: the suite theme replaced the
  charter for the three, [theme spec](theme.md)). The stylesheet and fonts of `tools/site/` carry the
  HERMES design charter. The [code map spec](code-map.md) leaves each page's chrome to its repository; here the whole
  site is the chrome, and moving it is what keeps HERMES's site unchanged. The suite theme
  ([#1](https://github.com/SKOHscripts/wip/issues/1)) replaces it for the three. Rejected: an override of `tools/site/`
  per repository, which no repository needs before the theme.
- **The shared skills are a constant** (2026-12-17): `spec`, `commit` and `monte-carlo`, in that order, are the skills
  of the suite, held by wip and copied by the tools.
- **Run from the repository's root** (2026-12-17): `--root` defaults to the current directory, as for the code map; the
  HERMES default, the parent of `tools/`, would be the `wip` submodule once the generator runs from there. The code map
  generator is imported as a sibling, so the HERMES check for an empty `wip/` is gone: an empty submodule has no
  `make_site.py` to run.
- **No spec index, no warning** (2026-12-17): wip has no `docs/spec/README.md`, so every spec would be "missing from the
  index"; the warning only means something when an index exists.
- **The footer source of generated pages** (2026-12-17): the generator under `wip/tools/` when the repository pins wip,
  `tools/` otherwise (`tool_source`). Pitfall: GitHub does not browse into a submodule, so that link from a tool's
  site leads to the submodule entry; the HERMES code map page already linked its generator that way.
- **The check replaces the link check of wip** (2026-12-17). It checks links and their anchors, which the former check
  did not: it found `docs/plan/README.md` linking to `CLAUDE.md#questions-to-the-owner`, a heading of
  `.claude/suite.md` that `CLAUDE.md` imports but GitHub does not show. Rejected: keeping both checks for the few
  Markdown files outside the site (§ Out of scope).
- **The bar above the top bar, not merged with it** (2026-12-17, #42). The bar is the helper's markup, shared by the
  three sites; the page's top bar keeps the menu button, the brand and the repository link, so no second copy of the
  bar's markup and no second layout of it. The bar scrolls away; the top bar stays sticky, and `--bar` (the bar's visible height) keeps the sidebar and the table
  of contents within the window. The name appears in both,
  the bar's link being the site's front door and the brand the documentation's home. Rejected: merging the two into
  one bar (the page's menu button and brand would live in the helper's markup, for one consumer); a sticky bar (two
  sticky layers take a third of a phone's height).
- **An optional `site` key; without it, no bar and no search** (2026-12-17, #42). An existing configuration keeps
  building and its pages keep working, minus the page's own search field. wip's own documents are checked and not
  published, and a repository that is not one of the suite's sites has no sites to link: it needs no bar. wip sets no
  `site`. Rejected: a required key (every tool's build would stop at the next pin: a major version, decision 0005); a
  bar with no current site (the bar reads its own site's index only when a link is the current one, so it would
  change suite-bar R7 and its script for a case with no user); keeping the page's own search field when there is no
  `site` (a second search implementation, which #42 removes); defaulting to `wip` (wip's documents are not at the
  portal's root).
- **A `site` with a sub-site is built as that sub-site, with no key** (2026-12-18, #49). `SUBSITES` of
  `tools/suite_bar.py` (suite-bar R14) says which sites have a sub-site, and the generator builds the sub-site (the
  specifications of Kairos), so `page` passes `sub=True` to the bar for those sites and the bar's script finds the
  site's index above the generated site. Rejected: a `docs-site.json` key such as `subsite` (a second place that can
  disagree with the suite's list, and a change of every tool's configuration); a generator option on the command
  line (the pages' markup would depend on how the build was started).
- **The page's own search is replaced, not kept beside the bar's** (2026-12-17, #42). One field, one ranking, one
  keyboard behaviour for the suite. Lost: the results grouped by the site's sidebar section (R12). Rejected: both
  fields (what #42 is about: "stays one field").
- **The bar comes first in the page, the skip link second** (2026-12-17, #42): suite-bar R1 says the page starts with
  the bar, as the portal does, and the skip link still skips the top bar and the sidebar. Rejected: the skip link
  first, which breaks the contract's order for every site.
- **The bar's language is English** (2026-12-17, #42): the pages are `lang="en"`. Amended by #50: the bar follows the
  page's language when it has texts in it (R23).
- **A spec with no status line gets no badge, and is counted nowhere** (2026-12-18, #44). The badge said "implemented"
  for every spec without a `Status:` line: 67 of 68 on Kairos, including one abandoned, which is false. Not counting it
  as anything, rather than as "specified", keeps the page from claiming what the file does not say; the home page says
  how many specs are in that case. Its code citations stay strict, as in the code map check (`code-map.md` R3), which reads the same line: one rule for
  the two tools.
  Rejected: counting it as "specified" (just as unproven); an "unknown" badge (a badge with no status is noise on 66
  pages); reading the French lines (the owner's question, § Open questions).
- **Foreign images: dropped from the home description, an error elsewhere** (2026-12-18, #44). The README is written
  for GitHub, where badges are fine, and its introduction is reused on the home page: dropping them there keeps the
  README as it is. In a spec or a decision, the author wrote the page for this site, so the image is a mistake the
  check must report. The NFR "nothing from another origin" is thus enforced for the one way content can load something,
  Markdown images (raw HTML is not rendered, so no script, stylesheet or font can come from a document). Rejected:
  failing on the home description too (every README with a badge would have to be edited, which Kairos cannot do for
  the site's sake); dropping foreign images on every page (an author would not see the gap); fetching and serving the
  badges (a network call at build time, and stale badges).
- **Indented HTML is dropped by looking at the first non-blank character** (2026-12-18, #44). An indented `<p>` is an
  HTML block, and four spaces make it a code block: both showed as text. Rejected: enabling HTML rendering (a document
  could then load a script or an image from another origin).
- **A README link to a heading below the description goes to the README on GitHub** (2026-12-18, #44). The heading is
  not on the home page, and the README on the repository is where it is. A link to a heading the README lacks stays an
  error, so a typo is found. Not handled: `README.md#heading`, which is not written in a README for GitHub.
- **The generator's words stay English, marked `lang="en"`, rather than translated** (2026-12-18, #50). A French
  site (Kairos: 68 specs) was read by screen readers in an English voice. The page takes the repository's language
  from one key, and what the generator writes is marked, because text in another language than its page must say so.
  Translating the interface would need a table of texts per language (the suite bar's covers two), and a page in a
  third language would need the marks anyway; the marks work for every language and add no text. The cost: a French
  page keeps a few English words (menu, "On this page", badges). Rejected: translating (a table to maintain for
  every language, and the marks still needed for the others); `lang="en"` on every page whatever the documents are
  (the bug); a language per document (a front-matter key in 68 files, for a site that is in one language). Pages
  that are English whatever `lang` says: the generated ones and the shared skills, which the repository copies from
  wip. The accessible names (`aria-label`) of the navigation blocks, of the menu button and of the heading links take
  the language of their element, so they carry the marks too.
- **No `l` on the search entries of a site in another language** (2026-12-18, #50). Suite-bar R10 shows an entry
  with a language only on pages in that language, or in English when the index has none in the page's language: a
  French-only index with `l: "fr"` would never show on an English page (the portal, HERMES), and the specs would
  be unfindable from the suite's search, while `l` exists to tell the languages of one site's pages apart ("only in a
  site with pages in several languages", suite-bar § Business rules). Without `l`, they are results on every page,
  and the reader meets a French spec, which is what the site is. Revisit when a site has pages in several languages.
- **The index budget is kept by cutting every text to the same length** (2026-12-18, #50). Kairos's 68 long specs
  made 2.15 MB, over the budget; each entry's text carries the words of one section, so cutting them all to one length
  (a binary search on the length, a few serialisations) keeps every title, heading, ID and file
  name, which the search ranks first, and loses only the tail of the longest sections. One length for all is easy to
  state and to reproduce (R15). A site that is within the budget is unchanged, so HERMES's index is the same bytes.
  Rejected: raising the budget (it is the shared contract of suite-bar R6, read by every page of the three sites on
  the first search: the cost is the reader's); a `docs-site.json` key for the length (the author would tune a number
  the generator can compute); dropping entries or whole pages (an ID or a title would no longer be found); a cut
  proportional to each text (no simple statement of what is lost); compressing (the budget is uncompressed bytes). The
  length is in characters of the text, the budget in bytes: the cut is measured on the bytes written, so a script with
  accents or wide characters gets a shorter cut, never an index over the budget.
- **The cut is the expected state of a site over the budget** (2026-12-21, #60). HERMES's site crossed the budget
  one day after Kairos's, with about a tenth of its text over it. The choice of #50 stands for both: the warning of R24
  is how such a site builds, not a defect to clear, and each tool's own spec of its site says so. Rejected again: a
  larger budget (same reason); an index split by section and fetched on demand, which costs a second format and
  script in the suite bar for the tail of the longest sections, when every title, heading and ID is still found.
  The cut stops at 2,000 characters (next point).
- **A floor of 2,000 characters, over the budget if needed** (2026-12-22, #62). Under that length, sections of ordinary
  size lose text, and Kairos's site was already cut to 1,583 when the point above was written. Measured on that day,
  with the floor: wip 457 KB, whole; HERMES cut to 4,655, within the budget, unchanged; Kairos 1.71 MB, 14 % over
  (about 510 KB compressed), with 274 of its 1,713 texts cut. Rejected: a lower threshold, which accepts that the end of
  ordinary sections is not searchable; an index split by section, for the reasons above. To reconsider if a first
  search becomes too slow. A tool whose own test holds this index under 1.5 MB relaxes it when it moves its pin.
  Measured again on 2026-12-27: HERMES is at the floor too, 1.88 MB for 2,347 texts, 25 % over (452 KB compressed);
  Kairos is at 1.79 MB, 20 % over (531 KB compressed). Compressed, which is how the sites send it, neither has grown
  into a slow first search, so the choice stands.
- **A citation without the code map section links to the file only** (2026-12-18, #50). The "map" link led to
  `<site>/code/`, a page that does not exist when "Code map" is not listed. The link to the file on the repository was
  already there, so the citation keeps it and drops the second link; there is nothing to configure. Rejected: plain
  code with no link (it loses the link to the file, which works); a `code_map` key giving the address of a code map
  built elsewhere: Kairos has one at `/Kairos/code/`, but it is built in "package" graph mode, where the page's
  anchors are package ids (`core:core.alerts`) and its files have none, while the links are `#<module name>`; they
  would lead to the top of that page. Reconsider the key if that page gains the anchors, or the links learn the
  package mode.
- **`Renderer.rewrite` apart from `Renderer.render`** (2026-12-19, #57). The portal needs the links, their checks
  and the references of a page without the table of contents, the heading links and the search entries of a
  documentation page. `render` calls `rewrite` first, so a documentation page is what it was, byte for byte.
  Rejected: an option of `render` that turns the rest off (a flag read in three places); the portal looping over the
  tokens itself (a second copy of the order of the passes).
- **Python set up in CI** (2026-12-17): `pip install` into the runner's system Python is refused (PEP 668), so the
  checks use `actions/setup-python` with 3.11, the version the suite's tools target, as HERMES does.

### Open questions

- **Status lines in another format** (#44, for the owner). The older specs of Kairos (66 of 68) state their status in
  French (`État :`, `Statut :`), and no badge is shown for them (R20). Reading those lines would put a second format in
  the generator and in the suite's spec skill, which says one format (decision 0004). Left to the owner: read them,
  migrate those specs, or leave the badge off.

### Impacts on existing specs (applied)

- [Suite-bar spec](suite-bar.md) (2026-12-17, #42): the generator is a consumer of the bar; its integration contract
  gains what a page template needs (the engine-only case stays for a page with no bar); the entry about
  SKOHscripts/hermes#36 is no longer deferred.
- [Suite-bar spec](suite-bar.md) (2026-12-17, #21): the format of the search index moved there, unchanged, and the
  search engine of `tools/site/site.js` moved to `tools/suite/suite.js`, served as `suite/suite.js`.

- [Portal spec](portal.md) (2026-12-19, #57): its pages are rendered by this generator (its R14); its own Markdown
  renderer and link rewriting are gone, and its build needs this generator's dependencies.
- [Portal spec](portal.md): "Standard library only, like every script of `tools/`" becomes standard library only for
  the portal; the "Links written as repository paths" decision names the portal's own check instead of the link check;
  the out-of-scope entry about #18 says the generator is in wip and the portal does not use it yet.
- [Code map spec](code-map.md): the out-of-scope entry about #18 points here; the Python interface for a documentation
  site adds `load_config` and `CONFIG`; `repo` is also read by the documentation site.
- [Shared skills spec](shared-skills.md) and [Gantt spec](gantt.md): "standard library only, like the other tools"
  loses "like the other tools".
- `CLAUDE.md`: the repository holds the documentation-site generator; `tools/` is standard library except the site
  generator's pinned dependencies; the checks install them and run `make_site.py --check` instead of lychee.
