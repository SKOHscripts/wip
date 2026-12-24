# Suite theme

_Role: the look shared by the sites of the [wip] suite: one file of tokens (every colour, light and dark, and every
font, type size, radius, spacing and size), the generator that writes them as CSS custom properties, the shared
components, the fonts, the font of the printed documents, and the check that the sites read only tokens. Files
covered: `theme/tokens.json`, `theme/print/`, `tools/make_theme.py`, `tools/suite/tokens.css`,
`tools/suite/theme.css`, `tools/suite/fonts/`, `docs/theme/preview/`.
Tests: `tools/test_make_theme.py`._

Status: implemented on 2026-12-18. Ticket: [#1](https://github.com/SKOHscripts/wip/issues/1). Adoption by the tools:
SKOHscripts/hermes#37, SKOHscripts/Kairos#316. The dark greys softened on 2026-12-23
([#64](https://github.com/SKOHscripts/wip/issues/64)); Kairos follows in SKOHscripts/Kairos#379. Three components
added on 2026-12-24 with the HERMES pages that use them ([#69](https://github.com/SKOHscripts/wip/issues/69)).

## 1. Business need

### Problem and goal

Each site of the suite had its own provisional look: the portal its own colours, the documentation site the HERMES
design charter (IBM Plex), the suite bar a third palette. A reader going from one to the other saw three products, and
none of them looked like Kairos, the tool people use every day. Issue #1 asked for one identity, in wip, that the
portal and both tools take.

The owner approved the direction "Cadran as the grammar of the suite" and a static preview on 2026-12-18
(`docs/theme/preview/`): Kairos's Cadran values, one accent, the system font for text and JetBrains Mono for identity
and data, cards on a grey page. The goal now: the values in one place, generated into what each site loads, the
portal and the documentation site switched to it, and a check that keeps every value in that one place.

### Users and roles

- **Reader**: anyone on a page of the portal, of a documentation site built by the generator, or of a site that takes
  the suite bar, in a light or dark theme, on a phone or a desktop.
- **Owner**: changes a value in the tokens, runs the generator, commits both files.
- **Tool**: HERMES or Kairos, which take the theme from their `wip` pin, through the suite bar's files today and through
  their own generators later (§ Interfaces).

### Requirements

- **R1.** The suite's tokens are one file: every colour with a light and a dark value, every other value (fonts, font
  weights, type sizes and line heights, radii, spacings, widths and heights) once, and the font faces with their files.
  A value of the sites that is not in the file does not exist.
- **R2.** When the owner runs `python3 tools/make_theme.py`, it writes the theme's stylesheet from the tokens: the font
  faces, every value and the light colours as custom properties of the page, the dark colours under the system's dark
  setting unless the reader chose light in the suite bar, and under the reader's choice of dark; the browser's
  `color-scheme` follows the choice (suite-bar R12, R13). It prints "tools/suite/tokens.css written".
- **R3.** When the generated stylesheet differs from what the tokens give, `python3 tools/make_theme.py --check` exits
  with status 1 and says "tools/suite/tokens.css: behind theme/tokens.json; run python3 tools/make_theme.py and commit
  it", and writes nothing. CI runs it on every push and pull request.
- **R4.** When the tokens cannot be used, the generator and the check exit with status 1, write nothing and list each
  problem, prefixed with "theme/tokens.json: ": the file is not JSON, or not an object with `color` (object), `value`
  (object) and `font-face` (list); a name is not lower-case words joined by "-"; a colour's `light` or `dark` is not
  `#RRGGBB` or `#RRGGBBAA` in upper case; a value's name is also a colour's; a value is empty or holds ";", "{" or "}";
  a font face lacks a family, an integer weight or a `.woff2` file name, or its file is not in `tools/suite/fonts/`.
- **R5.** When a stylesheet of the portal, of the documentation site or of the suite bar (§ Business rules) writes a
  value instead of reading a token, `--check` exits with status 1 and names each one as "<file>:<line>: <declaration>:
  use a token of theme/tokens.json". A value is: a colour (`#…`, a colour function such as `rgb()` or `hsl()`, a basic
  colour name such as `white`); a length other than 0 in `px`, `rem`, `em`, `ch`, `ex`, `pt`, `cm`, `mm`, `in`, `pc`
  or `q`; a `font-family` other than one `var(--font-…)` or `inherit`; a `font` shorthand other than `inherit`; a
  `font-size`, `line-height`, `font-weight` or `letter-spacing` that does not start with `var(` and is not `inherit`,
  `normal` or `0`. Not a value: the condition of an `@media` rule (a media query cannot read a custom property), 0,
  percentages, viewport units, `fr`, times and other unitless numbers, keywords, comments.
- **R6.** In both themes, every pair of colours the sites use for text reaches a contrast of 4.5:1, and every pair
  used for a border, a bar or a mark reaches 3:1 (WCAG 2 relative luminance), as § Business rules lists them.
- **R7.** When a page of a site that takes the suite bar loads, it loads the theme's stylesheet before any other, with
  the bar's head (suite-bar § Interfaces). The portal and the documentation site then load the shared components,
  then their own layout; a documentation site with no suite bar loads the theme's stylesheet itself. Their look follows
  § Business rules.
- **R8.** The sites serve the fonts themselves: JetBrains Mono, regular and bold, with its licence (SIL OFL 1.1), under
  `suite/fonts/`; text uses the system's font. No page requests a font, a stylesheet or a script from another origin.
  A site that serves the suite bar's text files but not its fonts shows the system's monospace instead, with no error.
- **R9.** The preview of the approved direction stays in `docs/theme/preview/` as its record: its README (the
  direction point by point, the choices left open, what drawing found), the two screens approved on 2026-12-18, a
  HERMES screen and a Kairos screen, and the three HERMES pages approved on 2026-12-24 (To do, Work items,
  Milestones). Every page loads the theme's real stylesheets from `tools/suite/` and holds no token and no value of
  its own; the three pages take the figures, the navigation on two rows and the folded panel from the shared
  components, and keep only their own layout.

### Business rules and data

- **Tokens** (`theme/tokens.json`, § Interfaces): 33 colours and 84 values on 2026-12-24. The colours, the fonts, the
  shapes and the type scale are Cadran's (Kairos's style-cadran.md spec and CadranTheme.kt), and each colour says which
  value of Kairos it is (`source`); the spacing, the measure and the widths of the pages are the sites' own, since
  Kairos has no web values for them. Seven dark greys are chosen here, and Cadran takes them: `page` `#18181B`, `card`
  `#232327`, `raised` `#2F2F34`, `fill` `#3D3D42`, `separator` `#404046`, and the two veils that follow the card,
  `veil-hover` `#2E2E32` and `veil-press` `#39393D` (§ Decisions and pitfalls).
  The direction, point by point, is in `docs/theme/preview/README.md`:
  - neutral greys never tinted by the accent: `page` (the background), `card`, `raised` (search results), `fill`
    (chips, the secondary button), `text`, `text-2`, `outline` (field borders), `separator`;
  - one accent, the ocean (`accent`, `on-accent`): links, the one primary button of a screen, focus rings, the current
    item; `select` and `on-select` for a chosen item;
  - three reserved colours, each with one use: red for error, overrun and late, green for done, purple for deep work
    (Kairos only), each with its container for a chip;
  - shapes: chips 8 px, fields 10 px, cards 12 px, dialogs 22 px, buttons and badges as pills; titles bold, no letter
    spacing; Material 3's type scale (`type-*` and `line-*`, size and line height in px);
  - spacing on a 4 px step (`space-0` to `space-8`: 2, 4, 8, 12, 16, 20, 24, 32, 48 px); prose at 70 characters
    (`measure`), cards and tables at the width of the page;
  - the system's font for text (`font-text`), JetBrains Mono for identity and data (`font-mono`): the "[wip]" mark,
    identifiers (`wip#32`, `R3`), versions, figures, the text progress bars.
- **The sites' stylesheets** that R5 reads: `tools/suite/suite.css` (the suite bar), `tools/suite/theme.css` (the shared
  components), `tools/site/style.css` (the documentation site), `tools/portal/style.css` (the portal). The theme's own
  stylesheet, `tools/suite/tokens.css`, is generated and is where the values are.
- **Shared components** (`tools/suite/theme.css`), approved with the preview: the page's base (background, text, font,
  headings, links, focus ring of 2 px in the accent, 2 px away, monospace for code, identifiers and figures), the page
  frame (header, footer, prose width), the card, buttons (one primary per screen, pills, paler at 45 % while pressed),
  chips (a word always, a colour never alone; "to watch" as an outline, never amber), fields, the segmented row, and
  the data table (in a card, separators between rows only, header sticky, figures right-aligned, the grey veil on the
  hovered row). Approved on the three HERMES pages of 2026-12-24:
  - **the figures** (`.figures` on a description list, `.figure` on each number, inside a card): the key numbers of a
    page, each in the bold monospace over its name in the secondary colour; the list wraps in columns of at least
    `figure-min` (7rem), so five figures stand on one line on a desktop and two by two on a phone; a figure may carry
    a chip or a note beside it;
  - **the navigation on two rows** (`.tabs`, then `.subtabs`, each a `nav` that holds a list): the headings, then the
    pages of the current heading. The current heading is in the accent (`aria-current="true"`, or `"page"` when the
    heading is itself the page); the current page is in the text colour, bold, underlined in the accent
    (`aria-current="page"`, or `"true"` on a page that the page shown is under, such as the list of an item being
    edited). An entry the reader may not open is not a link: an element with
    `aria-disabled="true"`, greyed. Both rows wrap, every entry is 48 px high, and nothing opens under the pointer;
    the line under the header belongs to the page's layout, since a heading with one page has no second row;
  - **the folded panel** (`.fold` on a `details` element): a card closed on its title, which may carry a line in the
    secondary colour that says what the panel holds (`.muted` in the `summary`); the line goes under the title when
    both do not fit. A sign at the end of the title says the state, "+" closed and "−" open.
- **Contrast** (R6), light and dark, on 2026-12-23:

  | Pair (foreground on background) | Light | Dark | Needed |
  |---|---|---|---|
  | `text` on `page`, `card`, `raised`, `fill`, `veil-hover`, `veil-press` | 16.7:1 or more | 10.8:1 or more | 4.5:1 |
  | `text-2` on `page` | 5.4:1 | 8.0:1 | 4.5:1 |
  | `text-2` on `card`, `raised` | 6.0:1 | 7.1:1, 6.0:1 | 4.5:1 |
  | `text-2` on `fill` (a chip) | 4.8:1 | 4.9:1 | 4.5:1 |
  | `text-2` on `veil-hover` | 5.3:1 | 6.1:1 | 4.5:1 |
  | `accent` on `page`, `card`, `veil-hover` (links) | 4.8:1, 5.4:1, 4.8:1 | 7.7:1, 6.8:1, 5.9:1 | 4.5:1 |
  | `on-accent` on `accent` | 5.4:1 | 7.5:1 | 4.5:1 |
  | `on-select` on `select` | 7.3:1 | 7.3:1 | 4.5:1 |
  | `on-red-container` on `red-container`, `on-green-container` on `green-container` | 13.3:1 | 7.2:1 | 4.5:1 |
  | `red`, `green` on `card` (the traceability table's gaps and checks) | 5.4:1 | 6.8:1 | 4.5:1 |
  | `outline` on `page`, `card` (field borders) | 3.1:1, 3.4:1 | 5.4:1, 4.8:1 | 3:1 |
  | `text-2`, `text`, `accent` on `card` (Gantt bars, a decision's border, the code map's selection) | 6.0:1 or more | 6.8:1 or more | 3:1 |

  The accent is never text on `fill` (4.3:1 in light) nor on `select` (4.2:1): a code span inside a link has no fill,
  and a requirement reached by its link is shown on a card with the accent's bar, not on `select`.

### Errors and edge cases

- A token renamed or removed while a stylesheet still reads it: the stylesheet's `var()` reads nothing and the
  property falls back to its initial value. The check does not see it; the tests of the sites and a look at the pages
  do. A token is renamed in every stylesheet in the same change.
- A colour with an alpha (`shadow-color`, `#RRGGBBAA`): CSS reads it as written; a Kotlin generator reorders it
  (§ Interfaces).
- A browser without custom properties: the page shows the browser's default colours and fonts, readable, unthemed.
- A stylesheet the list of R5 does not name (a tool's own, the preview's pages): not checked.
- A colour equal in both themes (the Kairos logo's honey): written in both, like the others.

### Non-functional requirements

- **Standard library only** for the generator and the check; no build step for the sites: plain CSS files.
- **Weight**: the theme's stylesheet and components together under 20 kB uncompressed (15.8 kB on 2026-12-24); the two
  fonts 187 kB, loaded only by pages that show the monospace.
- **Accessibility**: R6; focus visible on every control (2 px accent ring); the reader's light or dark choice from the
  first paint (suite-bar R13).
- **R10.** The suite keeps the font of its printed documents with the theme: Noto Sans, regular, bold, italic and
  bold italic, as TrueType files with their licence (SIL OFL 1.1), in `theme/print/`. A tool embeds them in the PDF
  files it writes; the sites serve none of them.
- **Compatibility**: any browser with CSS custom properties; no `light-dark()` (suite-bar, Decisions).
- **No third party**: R8.

### Success criteria

- R1: the repository's tokens are valid and hold the colours, fonts, values and font files the sites use
  (`tools/test_make_theme.py::ThemeTest.test_tokens_are_valid`).
- R2: the font faces, the values and the light colours on `:root`, the same dark values under both selectors, and
  `color-scheme` for each choice; the repository's file is the generator's output
  (`tools/test_make_theme.py::ThemeTest.test_css_of_the_tokens`).
- R3, R4: `--check` passes on the repository; a file behind its tokens and malformed tokens exit 1 with their message
  and write nothing; without `--check` the file is written (`tools/test_make_theme.py::ThemeTest.test_check_finds_a_file_behind`);
  each problem of R4 has its sentence (`tools/test_make_theme.py::ThemeTest.test_problems`).
- R5: each kind of value is found with its line, and what is not a value is not
  (`tools/test_make_theme.py::ThemeTest.test_literals`); the four stylesheets read only tokens, and a colour added to
  one fails the check with its file and line (`tools/test_make_theme.py::ThemeTest.test_stylesheets_read_only_tokens`).
- R6: every pair of the table, in both themes (`tools/test_make_theme.py::ThemeTest.test_contrast`).
- R7, R8: the bar's files serve the tokens and the components, its head loads the tokens first, the fonts and their
  licence are served and are the ones the tokens name, nothing from another origin
  (`tools/test_make_theme.py::ThemeTest.test_served_with_the_bar`); the portal's and the documentation site's pages load
  the tokens, the components and their own layout in that order (`tools/test_make_portal.py::PortalTest.test_pages_carry_the_suite_bar`,
  `tools/test_make_site.py::SiteTest.test_stylesheet_follows_choice`, `tools/test_make_site.py::SiteTest.test_no_third_party_resource`);
  the pages looked at in Firefox at 1280 and 360 px, light and dark (manual check, listed in the pull request).
- R9: the preview's pages load the real stylesheets, the layout each keeps reads only tokens, and the three HERMES
  pages use the figures, the navigation on two rows and the folded panel without styling them
  (`tools/test_make_theme.py::ThemeTest.test_preview_reads_the_tokens`); the three pages looked at in Chromium at
  1280 and 360 px, light and dark, none scrolling sideways (manual check, 2026-12-24).
- R10: the four faces are TrueType files, their licence is beside them, and the sites serve none of them
  (`tools/test_make_theme.py::ThemeTest.test_print_font`).

### Out of scope / deferred

- **Arrows and symbols in a printed document**: Noto Sans covers Latin, Greek, Cyrillic, punctuation and currency
  signs, not the arrows ("→") nor the other symbol blocks; a tool's PDF shows its replacement character for them. A
  second font for symbols when a document needs them.
- **A monospace for printed documents**: JetBrains Mono is kept as WOFF2, for the pages; a PDF keeps the monospace
  built into the format for its code.

- **Kairos's Kotlin scheme**: SKOHscripts/Kairos#316. Kairos keeps its Cadran values in Kotlin, and a test compares
  them with the tokens of its pin (its style-cadran.md spec, R14). This spec gives the format and how a scheme behind
  the tokens is caught (§ Interfaces).
- **HERMES's application CSS**: SKOHscripts/hermes#37. Its documentation site takes the theme from the generator as soon
  as it moves its pin.
- **One page layout for the portal and the documentation sites**: each keeps its own on the theme
  ([portal spec](portal.md) § Decisions, [#57](https://github.com/SKOHscripts/wip/issues/57)).
- **French design copy**: the direction and this spec are in English; the portal's French pages take the theme as the
  English ones do.
- **A logo** for [wip]: the mark is the name, in the monospace.
- **Open points of the preview**, unchanged: the shadow's strength in dark, the size of the monospace next to the
  system font on each platform (`type-mono-ratio`, 0.92 em). HERMES's navigation beyond one screen is answered by the
  navigation on two rows.
- **A table that keeps its header against the page and scrolls sideways in its card on a phone**: the three pages
  lift the height limit of `.table-card` in their own layout; HERMES decides how its tables scroll
  (SKOHscripts/hermes#204).
- **The header of an application** (its name, its project, its session, the line under it): each tool's layout; the
  theme gives the two rows of the navigation only.

## 2. Technical solution

### Design

- `theme/tokens.json`: the tokens (R1, § Interfaces).
- `tools/make_theme.py`, standard library only:
  - `problems(tokens, root)` returns the sentences of R4, `[]` when the tokens are valid;
  - `css(tokens)` returns the theme's stylesheet (R2): the `@font-face` rules, then `:root` with
    `color-scheme: light dark`, every value and the light colours, then the dark colours under
    `@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) }` and under `:root[data-theme="dark"]`,
    then `color-scheme: light` or `dark` for a kept choice;
  - `literals(text)` returns the `(line, declaration)` of R5 for a stylesheet: comments blanked with their lines kept,
    then the declarations of each innermost `{…}` block, so a selector (`#suite-results`) and an `@media` condition
    are never read as values;
  - `main(argv, root)` writes `tools/suite/tokens.css`, or with `--check` compares it and runs `literals` on
    `STYLESHEETS`.
- `tools/suite/tokens.css`, generated, and `tools/suite/theme.css`, the shared components (§ Business rules), sit with
  the suite bar's files, so `suite_bar.files()` serves them to every site that takes the bar, and
  `suite_bar.head(root)` links `suite/tokens.css` before `suite/suite.css` (R7). `tools/suite/suite.css` draws the bar
  on the tokens.
- `tools/suite/fonts/`: `JetBrainsMono-Regular.woff2` and `JetBrainsMono-Bold.woff2` (JetBrains Mono 2.304, as
  published in its official release) and `OFL.txt`. `suite_bar.fonts()` returns them as `{served path: bytes}`, under
  `suite/fonts/`, where the `url("fonts/…")` of `tokens.css` finds them (R8).
- `theme/print/`: `NotoSans-Regular.ttf`, `NotoSans-Bold.ttf`, `NotoSans-Italic.ttf` and `NotoSans-BoldItalic.ttf`
  (Noto Sans 2.015, the unhinted TrueType files of its official release, unchanged) and `OFL.txt` (R10). No function
  of wip reads them: a tool takes them from its pin when it builds.
- The portal ([portal spec](portal.md)): every page loads `suite/tokens.css` and the bar's stylesheet (through
  `suite_bar.head`), `suite/theme.css`, then `style.css`, which `tools/portal/style.css` holds.
- The documentation site ([docs-site spec](docs-site.md) R19): `tools/site/page.html` loads `suite/theme.css`, then
  `style.css` (`tools/site/style.css`); with a `site`, the bar's head before them; without, `suite/tokens.css` alone.
  The generator serves `suite_bar.files()` and `suite_bar.fonts()`.
- `docs/theme/preview/`: `README.md`, `hermes.html` and `kairos.html`, which link `../../../tools/suite/tokens.css`,
  `suite.css`, `theme.css` and the bar's script, and `hermes-to-do.html`, `hermes-work-items.html` and
  `hermes-milestones.html`, which link `tokens.css` and `theme.css` and carry no suite bar, as the application has
  none: they follow the system, or the choice kept by the bar of the two screens (R9).

### Data model and migrations

- The tokens of § Interfaces. No migration: the sites' old palettes (the portal's `STYLE` and `DARK`, the
  documentation site's charter, the bar's `--suite-*`) are gone, replaced by the tokens' names.

### Interfaces

```bash
python3 tools/make_theme.py           # write tools/suite/tokens.css from theme/tokens.json
python3 tools/make_theme.py --check   # CI: exit 1 when tokens.css is behind, or a stylesheet writes a value (R3, R5)
```

**`theme/tokens.json`**, UTF-8 JSON, the format a tool's generator reads (Kairos's Kotlin scheme, SKOHscripts/Kairos#316;
HERMES's application, SKOHscripts/hermes#37):

| Key | Type | Meaning |
|---|---|---|
| `about` | text | What the file is; read by no tool. |
| `color` | object | Name → `{"light": "#RRGGBB", "dark": "#RRGGBB", "source": text}`. An alpha comes last, CSS's order: `#RRGGBBAA`; a Kotlin `Color(0xAARRGGBB)` moves it first. `source` names the Kairos value it is (a Material 3 role of `ColorScheme`, a `CadranTheme` or `KairosExtraColors` value), for the reader and for a tool that maps the tokens onto Material roles; generators of CSS ignore it. |
| `value` | object | Name → CSS value, as written in the stylesheet: `px` (a `dp` or `sp` in Kotlin), `em`, `rem`, `ch`, `vh`, a font stack, a weight, a number, or a value reading other tokens (`shadow`). |
| `font-face` | list | `{"family", "weight", "file"}`: a WOFF2 file of `tools/suite/fonts/`. |

Names are lower-case words joined by "-", and become `--<name>` in CSS. A tool reads the file of its `wip` pin
(`wip/theme/tokens.json`), and its check fails when its own values differ from it: by regenerating its file, as
`make_holidays.py --check` does for the holiday table ([holidays spec](holidays.md)), or by a test that compares the
two, as Kairos does for its Cadran scheme (R14 of its style-cadran.md spec). Since a tool's release refuses a
pin that is not the latest wip release of its major ([versions spec](versions.md)), a scheme behind the latest tokens
fails at the tool's release at the latest. A site that takes the bar holds no copy at all: it serves the files of its
pin (`suite_bar.files()`, `suite_bar.fonts()`), so it cannot drift.

**`suite_bar`** (suite-bar § Interfaces): `files()` now also returns `suite/tokens.css` and `suite/theme.css`;
`fonts()` returns the fonts; `head(root)` links `suite/tokens.css` first. Their signatures do not change.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `theme/tokens.json`, `tools/suite/fonts/` | `tools/test_make_theme.py::ThemeTest.test_tokens_are_valid` |
| R2 | `tools/make_theme.py::css`, `tools/make_theme.py::main`, `tools/suite/tokens.css` | `tools/test_make_theme.py::ThemeTest.test_css_of_the_tokens` |
| R3 | `tools/make_theme.py::main`, `.github/workflows/checks.yml` | `tools/test_make_theme.py::ThemeTest.test_check_finds_a_file_behind` |
| R4 | `tools/make_theme.py::problems`, `tools/make_theme.py::main` | `tools/test_make_theme.py::ThemeTest.test_problems`, `tools/test_make_theme.py::ThemeTest.test_check_finds_a_file_behind` |
| R5 | `tools/make_theme.py::literals`, `tools/make_theme.py::STYLESHEETS`, `tools/suite/suite.css`, `tools/suite/theme.css`, `tools/site/style.css`, `tools/portal/style.css` | `tools/test_make_theme.py::ThemeTest.test_literals`, `tools/test_make_theme.py::ThemeTest.test_stylesheets_read_only_tokens` |
| R6 | `theme/tokens.json` | `tools/test_make_theme.py::ThemeTest.test_contrast` |
| R7 | `tools/suite_bar.py::head`, `tools/suite_bar.py::files`, `tools/suite/theme.css`, `tools/make_portal.py::wrap`, `tools/site/page.html`, `tools/make_site.py::page` | `tools/test_make_theme.py::ThemeTest.test_served_with_the_bar`, `tools/test_make_portal.py::PortalTest.test_pages_carry_the_suite_bar`, `tools/test_make_site.py::SiteTest.test_stylesheet_follows_choice` |
| R8 | `tools/suite_bar.py::fonts`, `tools/suite/fonts/`, `tools/make_portal.py::build`, `tools/make_site.py::build` | `tools/test_make_theme.py::ThemeTest.test_served_with_the_bar`, `tools/test_make_site.py::SiteTest.test_no_third_party_resource` |
| R9 | `docs/theme/preview/README.md`, `docs/theme/preview/hermes.html`, `docs/theme/preview/kairos.html`, `docs/theme/preview/hermes-to-do.html`, `docs/theme/preview/hermes-work-items.html`, `docs/theme/preview/hermes-milestones.html`, `tools/suite/theme.css` | `tools/test_make_theme.py::ThemeTest.test_preview_reads_the_tokens` |
| R10 | `theme/print/` | `tools/test_make_theme.py::ThemeTest.test_print_font` |

### Decisions and pitfalls

- **The owner's choices** (2026-12-18, approving the preview): the retro, terminal look stays: the text progress bars
  in block characters and the Gantt's bars in neutrals, told apart by shape (open work filled, a decision hollow and
  named by a chip). `[wip]` is the name and the title of the portal's home page, in the monospace; "work in progress",
  its reading, is told on the Story page. The tone is professional, for an IT project manager: no decoration for its
  own sake. Kairos's Cadran theme is the source of the values and does not change.
- **A softer black in dark, reopening "does not change"** (owner, 2026-12-23,
  [#64](https://github.com/SKOHscripts/wip/issues/64)): after the first real use of HERMES, the owner asked for a
  softer black everywhere in the suite, and chose the set on the HERMES screen, the Kairos screen and the portal drawn
  with each candidate. The page was pure black, `#000000`, Cadran's value; it is `#18181B`, and the greys above it
  rise with it so that a card still stands out of the page (1.13:1, against 1.23:1 on black): `card` `#232327`,
  `raised` `#2F2F34`, `fill` `#3D3D42`. `separator` goes from `#38383A` to `#404046`, to stay as visible on the
  lighter card, and the veils are computed again on the new card (the text colour at 5 % and 10 %). For these seven
  values the tokens are now the source, and Cadran follows them in the pull request that moves Kairos's pin
  (SKOHscripts/Kairos#379); `source` still names the value of Kairos each one is. `on-inverse` stays `#000000` (a
  text on a light surface) and so does `shadow-color`. Every pair of R6 stays over its threshold; the tightest,
  `text-2` on a chip, goes from 5.1:1 to 4.9:1. Rejected: a page at `#121214` with greys one step lower (it still
  reads as black); the page alone at `#121214`, the rest as it was (the cards come too close to the page, 1.10:1).
- **A new value of a token is released as a minor** (2026-12-23, [#64](https://github.com/SKOHscripts/wip/issues/64)):
  the tokens are data that a tool mirrors, and § Interfaces counts on the gate of the tools' releases, which holds
  within a major, to catch a scheme behind them. The changelog of such a release says what a tool that keeps a copy
  changes when it moves its pin. A token removed or renamed is a major, as any name a tool reads.
- **Three components from the HERMES pages** (owner, 2026-12-24, [#69](https://github.com/SKOHscripts/wip/issues/69)):
  after the first real use of HERMES the owner asked for a softer look (SKOHscripts/hermes#204) and approved three of
  its pages drawn on the theme. The figures, the navigation on two rows and the folded panel had no component, and
  the pages styled them by themselves: they move here, so that HERMES writes no component of its own and Kairos's
  site may take them. The names are those of the approved pages (`.figures`, `.figure`, `.tabs`, `.subtabs`,
  `.fold`); the screen of 2026-12-18 already used the first three for its own layout and renders the same, pixel for
  pixel, with the components loaded. Renaming one is a major, as any name a tool reads.
- **A sign on the folded panel, added to the approved pages** (2026-12-24, #69): the pages drew a closed panel as a
  title on a card, with nothing that says it opens; the component adds "+" and "−" at the end of the title, in the
  secondary colour. The browser's own triangle is hidden: it sits before the title and breaks the alignment of the
  titles with the cards above them.
- **The line of a folded panel wraps under its title** (2026-12-24, #69): on the approved pages a long line stood
  beside the title on a phone and broke the title in two. Same content, same order.
- **The weight budget goes from 16 to 20 kB** (2026-12-24, #69): the three components bring the two files to 15.8 kB.
  The budget guards against a framework coming in, and keeps the room it had when it was set (a quarter).
- **`figure-min`, a token for one component** (2026-12-24, #69): the width under which the figures wrap is a length,
  and R5 lets no stylesheet write one.
- **Noto Sans for printed documents** (2026-12-19, the owner's choice, [#61](https://github.com/SKOHscripts/wip/issues/61)):
  a page reads the system's font, and a PDF has none: it embeds a font or keeps to the fonts built into the format,
  which lack "œ" and every script but Western Latin. The files are TrueType because that is what PDF engines embed;
  unhinted, because hinting serves screens and a third of each file; four faces, because an engine does not slant a
  missing italic: emphasis would print upright. They stay out of `tools/suite/fonts/`, which the sites serve whole.
  Rejected: JetBrains Mono for the whole document (it reads as a listing), a font of the machine found at run time
  (a document that changes with the machine).
- **One JSON file as the source** (2026-12-18): both the CSS here and Kairos's Kotlin scheme are generated from it;
  Python reads it with its standard library and a Gradle task with any JSON parser. Rejected: `tokens.css` as the
  source (Kotlin would parse CSS); the W3C design-token format (types, aliases and groups for 116 flat values); YAML
  (not in Python's standard library).
- **Served with the suite bar** (2026-12-18): every site of the suite already serves `suite_bar.files()` and puts
  `suite_bar.head()` in its pages, so putting the generated file in `tools/suite/` and linking it from `head()` themes
  them with no change on their side. Rejected: a `theme/` folder each generator serves (one more call in each); an
  `@import` in `suite.css` (a second request after the first, before the first paint).
- **The fonts through `fonts()`, bytes, apart from `files()`** (2026-12-18): `files()` returns text and its readers
  encode or write it as text; adding bytes to it would break them. A site that does not serve `fonts()` falls back to
  the system's monospace (R8), which keeps the change compatible. Rejected: changing `files()` to bytes (a major
  version of wip for a font).
- **Names without a prefix** (2026-12-18): `--page`, `--text`, `--accent`, as approved in the preview. A site's own
  stylesheet loaded after `tokens.css` that defines the same name wins over the token on its pages; the Kairos site
  defines none since 2026-12-22 (its `site-theme.md` spec, R1; `--md-*` before), and the documentation site and the
  portal are this repository's. Rejected: a `--wip-` prefix on
  116 names, read in every declaration.
- **The check reads lengths and type too, not only colours** (2026-12-18): the issue asks for spacing and type from the
  tokens; a `12px` padding is a value as much as a colour. Allowed are what cannot be a token (an `@media` condition),
  what is no value (0, `100%`, `100vh`), and what the theme does not set (times, opacities). Pitfall: `calc()` needs a
  unit on 0 (`var(--bar, 0px)`), so a 0 with a unit is allowed.
- **The documentation site leaves IBM Plex** (2026-12-18): the direction (point 3) gives the system's font for text and
  JetBrains Mono for data to every site; the charter's IBM Plex was the documentation site's look "until the suite
  theme" ([docs-site spec](docs-site.md)). Its fonts are removed from `tools/site/fonts/`.
- **`color-scheme` with the colours** (2026-12-18): the rules that narrow `color-scheme` to a kept choice move from the
  bar's stylesheet to the generated one, next to the dark colours they go with, so the tokens alone give a page both
  themes.
- **The dark colours written twice** (suite-bar, 2026-12-17): under the system's setting and under the reader's choice;
  generated, so the two blocks cannot differ.
- **`on-accent-inverse` departs from Kairos** (2026-12-18): Kairos's now card pairs `inversePrimary` with
  `onPrimaryContainer`, 4.1:1 in light and 4.2:1 in dark; the token uses the inverse family's own text, 7.5:1 and 5.4:1
  (preview README, "Found while drawing"). Worth a Kairos issue if the owner agrees.
- **The preview keeps its record, not its tokens** (2026-12-18): its `tokens.css` and `theme.css` were the first copy
  of the values and components; left in place they would drift from the real ones. The token file holds every value of
  the preview, the components moved to `tools/suite/theme.css`, and the HERMES and Kairos pages now load them. The two
  portal pages of the preview are gone: the portal is built that way now. Rejected: freezing a second `tokens.css`.

### Open questions

None.
