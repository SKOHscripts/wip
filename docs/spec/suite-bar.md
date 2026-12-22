# Suite bar and search

_Role: the bar that links the three sites of the suite, searches all three at once and keeps one light or dark
preference for all of them, and the search index format the three sites share. Files covered: `tools/suite_bar.py`,
`tools/suite/suite.js`, `tools/suite/suite.css`. Tests: `tools/test_suite_bar.py`._

Status: implemented on 2026-12-17 (amended on 2026-12-18: #45 six languages; #49 a sub-site's index; #1 the suite
theme: the bar drawn on its tokens, which `files()` and `head()` now carry, and the fonts served by `fonts()`), and used by the documentation-site generator on 2026-12-17
([#42](https://github.com/SKOHscripts/wip/issues/42)). Ticket: [#21](https://github.com/SKOHscripts/wip/issues/21).
Decisions: [0001](../decisions/0001-suite-and-common-repository.md) (points 3 and 5),
[0002](../decisions/0002-sites-first.md).

## 1. Business need

### Problem and goal

The suite has three sites on one origin, `skohscripts.github.io`: the portal (`/wip/`), the HERMES documentation site
(`/hermes/`) and the Kairos site (`/Kairos/`). A reader of one does not see the other two, the HERMES site searches
only itself, and each site follows the system's light or dark setting with no way to choose. Decision 0001 (point 3)
plans what one origin allows with no server and no third party: the same bar on every site, linking them; one search
reading each site's search index; one light or dark preference for all three.

The goal: a component in wip that any of the three sites takes, one search index format for the three, and the portal
using both. The documentation-site generator shows the bar on the pages it builds (#42, [docs-site spec](docs-site.md)
R19), so the HERMES site has it once it sets its `site` (SKOHscripts/hermes#36) and the Kairos site once it is built
by the generator (SKOHscripts/Kairos#314); Kairos's own search index is SKOHscripts/Kairos#315.

### Users and roles

- **Reader**: anyone on a page of one of the three sites, with or without JavaScript, with a mouse, a keyboard or a
  screen reader, on a phone or a desktop.
- **Site**: the generator that builds a site's pages (the portal's, the documentation-site generator, the Kairos site's
  script). It shows the bar, serves its files and publishes its own search index.

The sites are public and read-only. Nobody needs a permission.

### Requirements

#### The bar

- **R1.** When a page of a site that takes the bar is shown, the page starts with the suite bar: the suite's name
  "[wip]" linking to the portal (its French home on a page in French), the links "HERMES" and "Kairos" to the two
  tools' sites, a search field and a light or dark control. The link of the site the page belongs to is marked as the
  current one.
- **R2.** When JavaScript does not run, the bar shows the name and the two links, which work; the search field and
  the theme control are not shown and cannot be focused.
- **R3.** When the page is 360 px wide, the bar fits without horizontal scrolling: the name, the links and the theme
  control on the first line, the search field alone on the next line at the bar's full width, and the results no
  wider than the bar. On a wider page, the bar holds one line: the name and the links on the left, the theme control
  and the search field on the right.
- **R4.** With the keyboard and a screen reader:
  - Tab reaches the name, the two links, the theme control and the search field, in that order, which is also their
    order on the screen;
  - `/` focuses the search field, unless the reader is typing in a field;
  - in the field, Down and Up move through the results, Enter opens the selected result (the first one when none is
    selected), Escape closes the results, and Escape again leaves the field;
  - the name and the links are a navigation landmark named "[wip] suite" ("Suite [wip]"); the field is a combobox
    whose results are a list box, one group per site named after the site; the number of results, or the "no result"
    sentence, is announced without moving the focus; the theme control is a toggle button named "Dark theme"
    ("Thème sombre"), pressed while the dark theme is shown.
- **R5.** When the page's language is one of the bar's six (`en`, `fr`, `de`, `es`, `it`, `ru`), the bar's texts are
  in that language (§ Business rules) and the bar carries no `lang` attribute: the page's `<html lang>` already says
  it. In any other language, the texts are in English and the bar carries `lang="en"`, so that a screen reader
  pronounces them, and the results list inside the bar, in English. (Amended on 2026-12-18, #45: German, Spanish,
  Italian and Russian added; the `lang` on the English fallback.)

#### One search index format

- **R6.** When a site of the suite has a search, it publishes its search index at its root as `search-index.json`, in
  the format of § Business rules, at most 1.5 MB, or more when the documentation-site generator reaches the floor of its
  cut (`docs-site.md` R24). A site that publishes none yet (Kairos on 2026-12-17) is searched as
  soon as it does, with no change to the bar.

#### Search across the sites

- **R7.** When the reader first focuses the search field of a page served from `https://skohscripts.github.io`, the bar
  starts fetching, at once, the current site's index from its own root and the two other sites' indexes from their
  roots on the same origin (`/wip/`, `/hermes/`, `/Kairos/`), and the index of each sub-site (R14), from its folder
  (`/Kairos/docs/`). It fetches them once per page view.
- **R8.** When the page is served from any other origin (a local preview, a fork's Pages), the bar fetches the current
  site's indexes only, and its results stay inside the current site: its own index and, when it has a sub-site, the
  sub-site's (R14, R15). The bar's links still lead to the published sites.
- **R9.** As the reader types, the results of every index loaded so far appear, grouped by index: the current site
  first, then the others in the bar's order ([wip], HERMES, Kairos), each group under the site's name; a sub-site's
  group follows its site's group (R14), under the name of R14. Within a group, the results are ranked as § Business
  rules says, at most 8 per group. Each result shows its heading, its page and a
  snippet with the matching words highlighted, and opens its page, at its anchor, on its site. An index that arrives
  while results are shown updates them. When no loaded index has a result, the list says "No result for "<query>""
  ("Aucun résultat pour « <query> »").
- **R10.** When an index holds entries in several languages, an entry with a language is a result only when its
  language is the page's language or, when that index has no entry in the page's language, when it is English. An
  entry without a language is always a result: a sub-site's index with no language (the specifications, in English)
  is read whole on a page in any language, and the site's own index is filtered by the page's language, on a page of
  the sub-site as on any other.
- **R11.** When an index, a sub-site's included, is missing (an HTTP 404 or any other error status), cannot be
  fetched, is not JSON, or is not a JSON array, that index gives no result and the others still answer, its site's
  other index too, with no error shown to the reader.
  An entry that breaks the format is left out, and the rest of its index is kept. When no index loads at all, a search
  says "No result for "<query>"".

#### A sub-site's index

- **R14.** When the suite has a site with a sub-site (§ Business rules: Kairos, whose specifications are the sub-site
  `docs/`), the bar of every page of the three sites reads the sub-site's index, `search-index.json` in the sub-site's
  folder, besides its site's own (R7, R8). Its results make a group of their own, named "<site> · <word>" with the
  word in the bar's language ("Kairos · specifications", "Kairos · spécifications"), and limited to 8 as any group
  (R9): neither index crowds the other out. The group follows its site's group. An index that cannot be read (R11)
  leaves the other group as it is. A result opens its page at an address relative to the sub-site's folder.
- **R15.** When the page belongs to a sub-site (a page of the generated specifications site of Kairos), its current
  site is the site and its sub-site together: the bar reads both indexes, from the page's own site, even off the
  suite's origin (R8), the sub-site's from the page's root and the site's from the folder above it. The sub-site's
  group comes first, then the site's, then the other sites: the reader of a specification more likely looks for
  another specification, and the user pages are one group below.

#### One light or dark preference

- **R12.** When the reader has never chosen, each page follows the system's light or dark setting. When the reader
  presses the theme control, the page switches to the other theme at once, and the choice is kept for the three
  sites. When the reader chooses the theme the system uses, the choice is forgotten, and the pages follow the system
  again.
- **R13.** When a page of a site that takes the bar loads with a kept choice, it is shown in that theme from its first
  paint, with no flash of the other theme. A kept value other than "light" or "dark" is ignored. When the browser
  refuses to read or keep the choice (storage disabled), the pages follow the system, the control still switches the
  current page, and no error is shown.

### Business rules and data

- **The three sites** and their **sub-sites**, in the bar's order:

  | Key | Name | Address |
  |-----|------|---------|
  | `wip` | [wip] | `https://skohscripts.github.io/wip/` (`…/wip/fr/` on a French page) |
  | `hermes` | HERMES | `https://skohscripts.github.io/hermes/` |
  | `Kairos` | Kairos | `https://skohscripts.github.io/Kairos/` (capital K: Pages paths keep the repository's case) |

  A site may have **one sub-site**: a folder of its address, built by the documentation-site generator, with a search
  index of its own and a word that names it in the group's label. Kairos has one:

  | Site | Folder | Word in the label: en, fr, de, es, it, ru |
  |------|--------|--------------------------------------------|
  | `Kairos` | `docs/` (`https://skohscripts.github.io/Kairos/docs/`) | "specifications", "spécifications", "Spezifikationen", "especificaciones", "specifiche", "спецификации" |

  A sub-site's group is named "<name of the site> · <word>" ("Kairos · specifications"); a language the bar has no
  texts for takes the English word (R5).

- **Texts of the bar**, in the bar's six languages. The theme control and the quotes follow the Kairos app's and
  site's own words for the same notions (`theme_dark`, `filter_search`, « » or „ “ per language). Russian has three
  plural forms, so its "several results" puts the number after a colon and needs no declension:

  | Use | English | French |
  |-----|---------|--------|
  | Name of the landmark | "[wip] suite" | "Suite [wip]" |
  | Label and placeholder of the field | "Search the suite" | "Rechercher dans la suite" |
  | Name of the results | "Search results" | "Résultats de la recherche" |
  | One result | "1 result" | "1 résultat" |
  | Several results | "<n> results" | "<n> résultats" |
  | No result | "No result for "<query>"" | "Aucun résultat pour « <query> »" |
  | Theme control | "Dark theme" | "Thème sombre" |

  | Use | German | Spanish |
  |-----|--------|---------|
  | Name of the landmark | "[wip]-Suite" | "Suite [wip]" |
  | Label and placeholder of the field | "In der Suite suchen" | "Buscar en la suite" |
  | Name of the results | "Suchergebnisse" | "Resultados de la búsqueda" |
  | One result | "1 Ergebnis" | "1 resultado" |
  | Several results | "<n> Ergebnisse" | "<n> resultados" |
  | No result | "Kein Ergebnis für „<query>“" | "Ningún resultado para «<query>»" |
  | Theme control | "Dunkles Design" | "Tema oscuro" |

  | Use | Italian | Russian |
  |-----|---------|---------|
  | Name of the landmark | "Suite [wip]" | "Набор [wip]" |
  | Label and placeholder of the field | "Cerca nella suite" | "Искать в наборе" |
  | Name of the results | "Risultati della ricerca" | "Результаты поиска" |
  | One result | "1 risultato" | "1 результат" |
  | Several results | "<n> risultati" | "Результатов: <n>" |
  | No result | "Nessun risultato per «<query>»" | "Нет результатов для «<query>»" |
  | Theme control | "Tema scuro" | "Темная тема" |

  The German, Spanish, Italian and Russian texts await the review of the owner or of a speaker (#45).

- **Search index** (`search-index.json` at a site's root): UTF-8 JSON, an array of entries, one per heading section of
  a page (a site may add entries, such as one per requirement), in the site's reading order. Each entry is an object:

  | Key | Type | Required | Meaning |
  |-----|------|----------|---------|
  | `u` | text | yes | The address of the section, relative to the folder that holds the index (the site's root, or the sub-site's folder for its own index): no leading "/" and no scheme; "" is the home page, a page ends with "/", an anchor follows "#" (`spec/code-map/#r3`, `fr/progress/#steps`). |
  | `p` | text | yes | The page's title. |
  | `s` | text | yes | The part of the site the page belongs to (the documentation site's sidebar section, the portal's menu entry). |
  | `h` | text | yes | The section's heading; the page's title for the text before its first heading. |
  | `x` | text | yes | The section's plain text: no Markdown, no HTML, spaces collapsed. May be "". |
  | `i` | list of texts | yes | The IDs found in the section (requirement and feature IDs, file names). May be empty. |
  | `l` | text | no | The page's language, as in its `<html lang>`: only in a site with pages in several languages. |

  A reader of the index ignores any other key, so a site may add one without breaking the others. An entry that lacks a
  required key, has one of the wrong type, or whose `u` starts with "/" or a scheme (`javascript:`) is left out (R11).
- **Ranking**, the documentation site's (docs-site R12), now shared: a query is split into words, accents and case
  ignored; an entry is a result when its page, heading, text and IDs together hold every word. Its score: 1000 when
  one of its IDs is the whole query, otherwise 400 when one of its IDs is one of the words; plus, for each word, 20
  when the heading or the page's title holds it, and 1 per time the entry holds it, up to 5. Best score first; equal
  scores keep the index's order.
- **Kept choice**: the browser's local storage of the origin, key `wip-theme`, value `light` or `dark`. One key for the
  three sites, since they share one origin; nothing else is kept, and nothing leaves the browser.

### Errors and edge cases

- Kairos before SKOHscripts/Kairos#315: its index is a 404, its group never appears (R11).
- A slow site: the results of the others show first, and its group joins them when its index arrives (R9).
- The same section in two languages on the portal: one result, in the page's language (R10).
- An empty query, or spaces only: the results close and nothing is announced.
- An index too large for its budget is still read: the budget is the producing site's test (R6), not the bar's.
- The reader's choice and the system disagree and the system changes while a page is open: a kept choice wins; with
  none, the page and the control's pressed state follow the system's change.

### Non-functional requirements

- **No third party, no request outside the suite**: the bar's files are served by each site itself, from the version
  of wip it pins (decision 0001, point 5); no script, stylesheet, font or image from another origin. The bar fetches
  nothing but the three `search-index.json` files of R7, on the page's own origin.
- **No build step**: plain HTML, CSS and JavaScript files, with no dependency.
- **Weight**: the bar's script and stylesheet together under 20 kB, uncompressed. The indexes load only on the first
  focus of the field (R7).
- **Accessibility**: WCAG 2.1 AA contrast for the bar in both themes; R4 for the keyboard and screen readers.
- **Compatibility**: any browser with CSS custom properties shows the bar and both themes; the search and the kept
  choice need JavaScript (R2). No CSS feature newer than custom properties and `color-scheme` is needed.

### Success criteria

- R1, R2, R4: the bar's markup has the name, the links with the current one marked, the French portal link, the
  hidden field and control, the landmark, combobox, list box, live region and toggle, and its texts in English and in
  French (`tools/test_suite_bar.py::SuiteBarTest.test_bar_markup`).
- R5: the bar of each of the six languages shows its seven texts, with no `lang`; a language it has no texts for
  (`pt`, `de-AT`, none) shows English and `lang="en"`; every language has the same seven texts, each with the
  placeholders of the English one (`tools/test_suite_bar.py::SuiteBarTest.test_texts_in_six_languages`,
  `tools/test_suite_bar.py::SuiteBarTest.test_fallback_carries_lang`).
- R3: the stylesheet puts the search field on its own line under 40 rem (640 px) and keeps the results within the bar
  (`tools/test_suite_bar.py::SuiteBarTest.test_stylesheet`); looked at in Firefox at 360 px and on a desktop, light and dark (manual
  check, listed in the pull request).
- R6: the portal's index and wip's documentation-site index follow the format, the latter without `l`, and stay under
  1.5 MB (`tools/test_suite_bar.py::SuiteBarTest.test_index_format`); the HERMES site built before and after this
  change has the same `search-index.json` (manual check, listed in the pull request).
- R7, R8, R14, R15: on the suite's origin, the three indexes and the sub-site's; elsewhere, the current site's own and
  its sub-site's only, from a page of the site and from a page of the sub-site
  (`tools/test_suite_bar.py::SuiteBarTest.test_sources_by_origin`).
- R9: three indexes give results grouped by site, the current site first, ranked, at most 8 per group, each linking
  into its site (`tools/test_suite_bar.py::SuiteBarTest.test_results_grouped_by_site`).
- R10: entries in the page's language, English when the index has none in it, entries without a language always
  (`tools/test_suite_bar.py::SuiteBarTest.test_language_of_entries`).
- R11: a 404, a network error, invalid JSON and a JSON object skip their index and keep the others; a malformed entry
  is left out alone (`tools/test_suite_bar.py::SuiteBarTest.test_failed_index_is_skipped`); a sub-site's index that
  fails leaves its site's group, and the reverse (`tools/test_suite_bar.py::SuiteBarTest.test_subsite_groups`).
- R14: the Kairos link of every bar carries the sub-site's folder and its group's name in the bar's six languages and
  in English for another; a site without a sub-site carries none
  (`tools/test_suite_bar.py::SuiteBarTest.test_subsite_markup`). From the portal, a tool's site, a page of Kairos and
  a page of its sub-site, with relative roots as each is built, a query that matches both Kairos indexes shows two
  groups, each limited to 8, each with the address of its own folder, and the results open the right page
  (`tools/test_suite_bar.py::SuiteBarTest.test_subsite_groups`).
- R15: the sub-site's group comes first on a page of the sub-site, and its site's index is read from the folder above
  the page's root (`tools/test_suite_bar.py::SuiteBarTest.test_sources_by_origin`,
  `tools/test_suite_bar.py::SuiteBarTest.test_subsite_groups`); the generator marks the pages of a site that has a
  sub-site ([docs-site spec](docs-site.md) R19).
- R12: the next kept value from the shown and the system theme (`tools/test_suite_bar.py::SuiteBarTest.test_theme_choice`).
- R13: the line in the page's head applies "dark" or "light", ignores another value and survives a storage that throws
  (`tools/test_suite_bar.py::SuiteBarTest.test_theme_before_first_paint`).
- No third party, weight: the bar's files and markup load nothing from another origin, the theme's fonts being served
  with them; the bar's script and stylesheet weigh under 20 kB
  (`tools/test_suite_bar.py::SuiteBarTest.test_no_third_party_resource`).
- The bar's stylesheet reads only the theme's tokens, with no colour of its own, and the `color-scheme` that a kept
  choice forces is the tokens' (`tools/test_suite_bar.py::SuiteBarTest.test_stylesheet`).

### Out of scope / deferred

- **A search index on the Kairos site**: SKOHscripts/Kairos#315. The bar on the Kairos site comes with its
  generator, SKOHscripts/Kairos#314.
- **A custom domain** ([#22](https://github.com/SKOHscripts/wip/issues/22)): the addresses of the three sites are
  written in the bar; a domain changes them there, in one place.
- Fuzzy matching, search suggestions, search analytics, a search page of its own: not asked.
- Keeping the choice in sync with other tabs already open: a page takes the kept choice when it loads.
- A third "follow the system" position on the control: R12 gives the way back to the system.

## 2. Technical solution

### Design

- `tools/suite/suite.js`, one plain script, holds the search engine and the bar. It defines `wipSuite`, a global in the
  browser and the module's exports in Node (for the tests):
  - the engine, moved from `tools/site/site.js`, which now uses only its `fold` (docs-site R12, R19): `fold`, `escapeHtml`, `terms`,
    `prepare` (the format check of R11 and the folded text of each entry), `search` (the ranking), `snippet`;
  - the suite: `sources` (R7, R8), `load` (R11), `language` (R10), `searchAll` (R9) and `nextTheme` (R12);
  - when the page has a `.suite-bar`, it unhides the field and the control (R2), wires the combobox and the `/` key
    (R4), and the theme control (R12). Without a bar, it does nothing, so a page loads it for the engine alone.
- `tools/suite/suite.css`: the bar's look on the suite theme's tokens ([theme spec](theme.md)), its line break at
  phone width (R3) and the visually hidden texts. The tokens, `tools/suite/tokens.css`, generated, give the colours
  light and dark and the `color-scheme` that a kept choice forces (R12, R13); `tools/suite/theme.css` holds the
  theme's shared components, and `tools/suite/fonts/` its fonts.
- `tools/suite_bar.py`, standard library only, imported by the Python generators of the three sites: `SITES` and
  `TEXT` (§ Business rules), `head(root)` and `bar(site, language, root)`, the markup each page carries, and
  `files()`, the component's text files, served under `suite/` (the bar's script and stylesheet, the theme's tokens and
  components), `fonts()`, the theme's fonts and their licence, served under `suite/fonts/` (bytes), and `SUBSITES`,
  the sub-sites (R14).
- The portal shows the bar on every page and writes its own index ([portal spec](portal.md) R10, R11). The
  documentation-site generator shows it on every page of a repository that configures a `site`, and keeps its own
  search index (docs-site R19).

### Data model and migrations

- The search index of § Business rules. The documentation site's index is that format as it is written today, with no
  `l`: its bytes do not change.
- Local storage: `wip-theme` = `light` | `dark`, absent when the reader follows the system.

### Interfaces

**For a site that takes the bar** (the portal and the documentation-site generator, [docs-site spec](docs-site.md)
R19, which HERMES and Kairos run from their `wip`; Kairos's own script next), from the wip it pins:

1. Serve each file of `suite_bar.files()` (path → text) under its path, at the site's root: `suite/suite.js`,
   `suite/suite.css`, `suite/tokens.css`, `suite/theme.css`; and each file of `suite_bar.fonts()` (path → bytes):
   `suite/fonts/`. A site that serves `files()` alone, as before the theme, shows the system's monospace in place of
   JetBrains Mono, with no error ([theme spec](theme.md) R8).
2. In every page's `<head>`, before its own stylesheet and before any deferred script of its own that uses the
   engine (deferred scripts run in document order), `suite_bar.head(root)`, where `root` is the relative address of
   the site's root from the page (`./`, `../`, `../../`; `./` for a page at the root, never empty): the theme's tokens,
   the bar's stylesheet, the line that applies a kept choice before the first paint (R13) and the deferred script. A page loads it once:
   a second copy of the script would wire the bar twice.
3. First in `<body>`, before a skip link, `suite_bar.bar(site, language, root, sub)`, where `site` is `wip`, `hermes` or `Kairos`, `language`
   the page's `<html lang>`, and `sub` (default false) says that the page is in the site's sub-site (R15): only the
   documentation-site generator sets it, for a `site` that has one.
4. Take its colours from the theme's tokens (`suite/tokens.css`, loaded by `head`), which give the light ones by
   default and the dark ones both under `:root[data-theme="dark"]` and, inside `@media (prefers-color-scheme: dark)`,
   under `:root:not([data-theme="light"])`, with the `color-scheme` of the kept choice. A site with colours of its own
   gives its dark ones under the same two selectors: a dark block under `prefers-color-scheme` alone ignores the
   choice.
5. Publish its `search-index.json` at its root (R6), and test it against the format and the budget. A site with a
   sub-site (Kairos) also gets its sub-site's index, written by the generator at the generated site's root, which is
   the sub-site's folder (R14).
6. A page without the bar may load `suite/suite.js` for the engine alone, as the documentation-site generator does for
   a repository with no `site` (docs-site R19): the script then only defines `wipSuite`, whose `fold` and the other
   functions it uses.

**Markup** of `bar(site, language, root, sub)`: a `div.suite-bar` with `lang="en"` when the page's language has no
texts (R5), `data-site`, `data-root`, `data-in-sub` when `sub` (R15) and the texts the script shows (`data-one`,
`data-many`, `data-none`, where `{n}` and `{q}` stand for the count and the query); in it a `nav`
named by R4 with the three links (`data-site` on each, `aria-current="true"` on the current one, and on the link of a
site with a sub-site `data-sub`, its folder, and `data-sub-label`, the name of its group in the bar's language, R14), then the
`button.suite-theme` (`aria-pressed`, `hidden`) with an inline icon and its visually hidden name, then a
`div.suite-search` (`role="search"`, `hidden`) with a visually hidden label, the `input#suite-search` combobox
(`aria-controls="suite-results"`, `aria-expanded`), the list box `#suite-results` (`hidden`) and the live region
`#suite-status`.

**`wipSuite`**, for the bar and the tests:

| Function | Result |
|----------|--------|
| `prepare(data)` | The entries of an index that follow the format, each with its folded text; `null` when `data` is not an array. |
| `search(index, query)` | The matching entries, best first: `{e, score, n}`. |
| `sources(site, root, links, origin, inSub)` | The indexes to read, current site first: `{site, label, base}`; `links` are the bar's (`{site, label, href, sub, subLabel}`), `origin` the page's, `inSub` whether the page is in the sub-site (R15). A site's sub-site follows it, and comes first when `inSub`. |
| `load(source, fetch, lang)` | A promise of the source with its `index` (prepared, filtered by `language`), or `null` on any failure. |
| `language(index, lang)` | The entries a page in `lang` shows (R10). |
| `searchAll(loaded, query)` | Per source with results, in order: `{site, label, base, hits, total}`, at most 8 hits. |
| `nextTheme(dark, systemDark)` | The value to keep after a press: `"light"`, `"dark"`, or `null` to forget the choice. |

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1, R2, R4 | `tools/suite_bar.py::bar`, `tools/suite_bar.py::SITES`, `tools/suite/suite.js` | `tools/test_suite_bar.py::SuiteBarTest.test_bar_markup` |
| R5 | `tools/suite_bar.py::bar`, `tools/suite_bar.py::TEXT` | `tools/test_suite_bar.py::SuiteBarTest.test_texts_in_six_languages`, `tools/test_suite_bar.py::SuiteBarTest.test_fallback_carries_lang` |
| R3 | `tools/suite/suite.css` | `tools/test_suite_bar.py::SuiteBarTest.test_stylesheet` |
| R6 | `tools/suite/suite.js` (`prepare`), `tools/make_site.py::search_entries`, `tools/make_portal.py::search_entries` | `tools/test_suite_bar.py::SuiteBarTest.test_index_format` |
| R7, R8, R14, R15 | `tools/suite/suite.js` (`sources`), `tools/suite_bar.py::SUBSITES`, `tools/suite_bar.py::bar` | `tools/test_suite_bar.py::SuiteBarTest.test_sources_by_origin`, `tools/test_suite_bar.py::SuiteBarTest.test_subsite_markup`, `tools/test_suite_bar.py::SuiteBarTest.test_subsite_groups` |
| R9 | `tools/suite/suite.js` (`search`, `searchAll`, `snippet`) | `tools/test_suite_bar.py::SuiteBarTest.test_results_grouped_by_site` |
| R10 | `tools/suite/suite.js` (`language`) | `tools/test_suite_bar.py::SuiteBarTest.test_language_of_entries` |
| R11 | `tools/suite/suite.js` (`load`, `prepare`) | `tools/test_suite_bar.py::SuiteBarTest.test_failed_index_is_skipped` |
| R12 | `tools/suite/suite.js` (`nextTheme`) | `tools/test_suite_bar.py::SuiteBarTest.test_theme_choice` |
| R13 | `tools/suite_bar.py::head`, `tools/suite/tokens.css` | `tools/test_suite_bar.py::SuiteBarTest.test_theme_before_first_paint` |
| Third party, weight | `tools/suite_bar.py::files`, `tools/suite_bar.py::fonts`, `tools/suite_bar.py::head` | `tools/test_suite_bar.py::SuiteBarTest.test_no_third_party_resource` |

### Decisions and pitfalls

- **One script for the engine and the bar** (2026-12-17): the documentation site's search moves into
  `tools/suite/suite.js` and `tools/site/site.js` keeps only its own interface, so the suite has one search engine
  and one ranking. Rejected: a second engine in the bar; a separate engine file, one more file for every site to copy
  and load; joining the files at build time, a build step.
- **A Python helper writes the markup** (2026-12-17): the three sites are built by Python scripts, and HERMES and
  Kairos already run wip's from their `wip` submodule. `suite_bar.py` holds the links and the texts once. Rejected: an
  HTML template that each generator fills (three fillers of the same placeholders); markup copied by hand.
- **`lang="en"` on the fallback only** (2026-12-18, #45): the attribute goes on the bar's `div`, the one element that
  holds the texts, the field's placeholder and the results the script writes inside it. When the bar has the page's
  language it carries none, since the same value is redundant and would change every page already built. Rejected:
  `lang` always, on the bar of every page (a changed byte in every page of the tools for no gain); one on each
  text (the results list is written by the script); leaving it to the consumer, who cannot reach the results list.
  The match is on the whole `<html lang>`, so `de-AT` reads English with `lang="en"`: a regional tag is not guessed.
- **Russian "several results" with a colon** (2026-12-18, #45): "Результатов: <n>" is right for every number, where
  "<n> результата" and "<n> результатов" need Russian's three plural forms and the bar has two (one, several).
  Rejected: a plural rule per language in the script, for one language.
- **The script's texts in the markup** (2026-12-17): `data-one`, `data-many` and `data-none` carry them, so the script
  has no table of languages and a site's language comes with its markup. Rejected: a table of texts in the script.
- **The bar's links say which indexes to read** (2026-12-17): `sources` reads the links of the bar and keeps those on
  the page's origin, so the addresses are written once, in `suite_bar.py`, and a local preview or a fork reads its own
  index only (R8). Rejected: a list of addresses in the script, a second place to change for #22.
- **A sub-site is declared in `suite_bar.SUBSITES`, next to `SITES`** (2026-12-18, #49): every site's bar must know
  Kairos's sub-site, the portal's and HERMES's included, and they all take `tools/suite_bar.py` from wip; a table of
  the suite is the one place they share. It is a separate table, and `SITES` keeps its three-value rows, so that
  nothing that reads `SITES` changes. Rejected: a declaration on the tool's side (`docs-site.json`, Kairos's script):
  it would reach the pages of that tool only, and the portal and HERMES would not know it; a fourth value in each
  `SITES` row (every reader of the rows changes); a fifth entry in `SITES` named `Kairos/docs` (a fourth link in every
  bar, and a site the reader never navigates to).
- **The sub-site is the one the generator builds** (2026-12-18, #49): a site with a sub-site has its pages built by
  the generator under the sub-site's folder, so `make_site.py` passes `sub=True` for every page of a `site` that
  has one: no key in `docs-site.json`. The bar's `data-in-sub` says it, and the script goes up the folder's depth
  (`../` per folder) from the page's root to reach the site's index. Rejected: a `docs-site.json` key (a second
  place that can disagree with `SUBSITES`, and a tool's configuration change for what the suite already knows); the
  script guessing from the address (off the suite's origin, a local preview has no address to compare).
- **"Current site" off the suite's origin is the site with its sub-site** (2026-12-18, #49): R8 keeps a preview and a
  fork from reading another site. A page of Kairos or of its sub-site reads both of Kairos's indexes, from its own
  root and the folder above; where a fork serves the sub-site alone, the site's index is a 404, skipped (R11). That
  is the same site's address, not another site's. Rejected: the generated site's index only off the origin (a local
  preview of the sub-site then never finds a user page, and the preview of both together cannot be checked).
- **The sub-site's group comes first on its own pages** (2026-12-18, #49): the rule "the current site first" (R9)
  applied to the page the reader is on, the specifications, with the user pages right after. On the user pages and
  every other page, the site's group first, its sub-site's right after: the sub-site stays near the site it belongs
  to instead of going last. Rejected: the same order on every page (a reader of the specifications sees user pages
  first); the sub-site last everywhere (a group far from its site).
- **Two indexes, not one merged** (2026-12-18, #49): merging them was tried by the Kairos site: the specifications
  and code names took the first places of the eight shown, ahead of the user pages. A group of its own has its own
  limit. The search index format does not change.
- **The word in the label belongs to the sub-site, not to the bar's texts** (2026-12-18, #49): "specifications" is
  Kairos's sub-site's name, not one of the bar's seven texts, so `SUBSITES` holds it per language. Rejected: an
  eighth text in each language of `TEXT` (the texts would carry the names of one site's sub-site).
- **Grouped by site, not mixed** (2026-12-17): a reader sees where a result lives before opening it, and the current
  site comes first because it is what they are reading. Rejected: one list ranked across sites.
- **A language key, optional** (2026-12-17): the portal is in English and French and Kairos in six languages; without
  `l`, each section would be found once per language. Optional, so the HERMES index stays as it is. Rejected: one index
  per language (a file name per language for every reader to know); leaving duplicates.
- **A malformed entry is left out alone** (2026-12-17): one bad entry does not hide a whole site; an index that is not
  an array cannot be read at all. A `u` with a scheme or a leading "/" is refused: it is put after the site's root in a
  link, and on a page at the root, `javascript:` would run.
- **The theme follows the system until a choice** (2026-12-17): a press switches to the other theme; choosing the
  system's own theme forgets the choice (R12). Rejected: a three-position control, more to read for a choice rarely
  undone.
- **Dark colours under two selectors** (2026-12-17): `:root[data-theme="dark"]`, and
  `:root:not([data-theme="light"])` inside `prefers-color-scheme: dark`. Every browser with custom properties honours
  both the system and the choice, and a site's existing dark block only changes its selector. The cost is the dark
  values written twice, by the theme's generator ([theme spec](theme.md) R2), from one source. Rejected: `light-dark()`, one declaration per
  colour. Pitfall: a browser without it (Safari before 17.5, 2024) keeps the custom property but computes each
  `var()` that uses it to `unset`, so the Gantt's bars and the results' background vanish rather than fall back.
- **The kept choice applied by a line in the head** (2026-12-17): it runs before the first paint, so no flash.
  Rejected: an external blocking script, one more request before every first paint.
- **Hidden without JavaScript by the `hidden` attribute** (2026-12-17): the script removes it, so a page whose script
  failed to load shows no control that does nothing. Rejected: a class set by the head line, which shows the controls
  even when the script never arrives.
- **8 results per site** (2026-12-17): three groups fit a phone's screen with their snippets. The documentation site
  showed 6 per section and 40 in all, in its own interface, until it took the bar (docs-site R12, #42).

### Open questions

None.

### Impacts on existing specs (applied)

- [Portal spec](portal.md): R10 (every page carries the bar) and R11 (the build writes `search-index.json`, one entry
  per heading section of every page, in both languages, each with `l` and its menu entry as `s`); the non-functional
  "no JavaScript at all" has the bar's script and head line as its one exception; the out-of-scope entry about #21 is
  gone; its stylesheet's dark colours honour the reader's choice (Interfaces, step 4).
- [Docs-site spec](docs-site.md): the business rule on the search index points to this format instead of defining it;
  `tools/site/site.js` uses the engine of `tools/suite/suite.js`, which the generator serves as `suite/suite.js`; the
  out-of-scope entry about #21 points to SKOHscripts/hermes#36.
- `CLAUDE.md`: the repository holds the suite bar and search; the unit tests run the bar's script in Node.
- [Docs-site spec](docs-site.md) (2026-12-17, #42): R19 shows the bar on the generated pages; the page's own search
  field and its top-bar placement (R6, R12) are replaced by the bar's.
