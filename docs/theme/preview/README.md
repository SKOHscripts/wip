# Suite theme preview

The first visual proof of the [wip] suite theme ([issue #1](https://github.com/SKOHscripts/wip/issues/1)), approved by
the owner on 2026-12-18, kept as the record of that decision. It applied the direction "Cadran as the grammar of the
suite" confirmed on the issue, with JetBrains Mono as the monospace.

Its values and components are now the theme's ([spec](../../spec/theme.md)): the tokens are in
[`theme/tokens.json`](../../../theme/tokens.json), each colour with its source in Kairos, generated into
`tools/suite/tokens.css`; the components are in `tools/suite/theme.css`; the fonts in `tools/suite/fonts/`. The
preview holds no value of its own any more. The portal's home and progress pages it drew are the real portal now.

## What is here

| File | What it is |
|---|---|
| `hermes.html` | A HERMES release-readiness screen: forecast, filters, a table of 25 work items (point 4) |
| `kairos.html` | Kairos's day view in the Cadran style, drawn in HTML with the same tokens (point 6) |
| `hermes-to-do.html`, `hermes-work-items.html`, `hermes-milestones.html` | Three pages of HERMES with the softer look, approved on 2026-12-24 (see "The HERMES pages of 2026-12-24") |

Every page loads the theme's real stylesheets from `tools/suite/` and keeps only its own layout inline. The content is
invented (trackers at `tracker.example.org` and `issues.example.net`, the project `example-group/example-project`).

## How to look at them

The pages load `tools/suite/` of this repository, so serve the repository's root, not this folder:

```bash
python3 -m http.server 8000 --bind 127.0.0.1    # from the repository's root
# then open http://127.0.0.1:8000/docs/theme/preview/hermes.html
```

The suite bar's search finds nothing here: no `search-index.json` sits next to the pages. The moon button of the suite
bar switches light and dark and keeps the choice (`localStorage` key `wip-theme`), as on the published sites; with no
choice the pages follow the system. The three HERMES pages of 2026-12-24 carry no suite bar, as the application has
none: they follow the system, or the choice made with the moon button of the two screens. No page requests anything
from another origin.

## Contrast

The contrast of every pair the sites use, light and dark, is in the [theme spec](../../spec/theme.md) (R6) and checked
by its tests.

## Found while drawing

Kairos's now card puts its Stop button in `inversePrimary` with `onPrimaryContainer` text. In Cadran this pair is
`#304578` on `#88A9FF` (4.1:1) in light and `#DAE2FF` on `#1B63E1` (4.2:1) in dark, under 4.5:1. The preview uses the
inverse family's own text instead (`#001847` / `#FFFFFF`, 7.5:1 and 5.4:1). Worth a Kairos issue if the owner agrees.

## The direction, point by point

1. **Tokens are Cadran's values.** `theme/tokens.json` now: neutral greys never tinted, the accent at tone 45 / 70,
   the three reserved colours with exclusive use (red: P0, overrun, late; green: done; purple: deep work, on the Kairos
   page only), shapes 12 / 10 / 22 and pills, bold titles without letter spacing.
2. **One accent, the ocean.** Links, the one primary button of each page ("Export the readiness report", "Add"),
   focus rings, the current item (HERMES's "Releases" tab, Kairos's "Day"). The Gantt's bars are neutral: open work
   filled in `--text-2`, a decision hollow with a `--text` border, and named by a chip.
3. **System font for text, JetBrains Mono for identity and data.** The `[wip]` mark of the suite bar, identifiers
   (`wip#32`, `PAY-1190`, `R3`), versions, dates, figures, the text progress bars of the portal.
4. **Data tables.** `hermes.html`: the table sits in a card, separators between rows only, header sticky in the card,
   figures in monospace and right-aligned, the grey veil on the hovered row, status as a chip with a word. The key
   column also stays in view when the table scrolls sideways. The portal's tables follow the same rules.
5. **Portal experience**, built in the portal since. Home: one card per tool with one action each; the title stays
   `[wip]`, the name of the suite, in the monospace (owner, 2026-12-18: "work in progress" is told on the Story page,
   not in the title); the header's brand is gone, the suite bar carries it; prose at 70 characters while cards and
   tables use the width; a "Where the suite stands" summary that leads to Progress. Progress: the three-line summary first (in progress, next, decisions
   awaited), then one foldable block per tool (its progress, then its open work in waves), a legend, and a sticky first
   column in each Gantt. Focus rings everywhere (2 px accent, offset 2 px).
6. **Kairos stays as it is.** `kairos.html` reproduces the day view in Cadran from the spec: grey page, white cards
   without outline, the day brief as the one tinted block (`secondaryContainer`), the now card on `inverseSurface`, the
   segmented row (grey rail, white pill, no check mark), outlined fields at 10 px, chips and badges as pills, P0 in the
   error container with the red bar of a critical task, deep work in purple, the rail at 600 px and wider (accent icon
   and label, no pill), a top bar and a row of chips below 600 px. No capture of a real Cadran screen was available:
   the page follows `style-cadran.md` and the Material store screenshots, not a capture.

## Choices the direction left open

- **Progress blocks start open.** The page reads like today's, and folding is the reader's choice. Set aside: blocks
  closed by default, the figure of each in its summary line, which gives a shorter page but hides the Gantt at first.
- **Gantt bars in neutrals, told apart by shape.** Set aside: work in the accent and decisions in black, the first try,
  which made the accent the loudest colour of the page and the decisions white blocks in dark.
- **The suite bar on `--card`, with a separator**, like Cadran's bars. Set aside: the bar on `--page`, which melts into
  the portal's grey page.
- **The bar's stylesheet restyled on the tokens** (first drawn as a replacement for `tools/suite/suite.css`, which held
  raw colours; restyled in place since).
- **HERMES's table scrolls inside its card (70 % of the window's height)**, which keeps the sticky header working while
  the table scrolls sideways on a phone. Set aside: the header sticky to the page, which needs the card not to scroll.
- **HERMES's key column also stays in view** when the table scrolls sideways; point 4 does not ask for it.
- **"Blocked" is an outlined chip, not red.** Red is reserved for error and overrun: in HERMES it marks the days late.
- **Kairos's Stop button text** departs from Kairos on purpose (see "Found while drawing").
- **The owner approved these pages on 2026-12-18**, with one change: the home page's title is `[wip]`. The neutral Gantt
  bars and the text progress bars stay: their terminal look is wanted.

## The HERMES pages of 2026-12-24

After the first real use of HERMES, the owner found its pages too abrupt and asked for a softer look that keeps their
character (SKOHscripts/hermes#204). Three pages were drawn with the content of HERMES's demo, in light and in dark
with the softer black ([#64](https://github.com/SKOHscripts/wip/issues/64)), at 1280 and 360 px, and approved on
2026-12-24:

- **The navigation on two rows**: Home and five headings (Work items, Releases, Links, Report, Settings), then the
  pages of the current heading. Nothing opens under the pointer, and both rows wrap on a phone.
- **One line under the title**, in the secondary colour: the project and the last refresh.
- **A card of figures**: each number in the monospace, over its name.
- **Chips** for states, labels and completeness, with the word always; "to watch" as an outline.
- **One main button at most** ("Copy for the team"); a page that only reads has none; "Refresh" is a text button.
- **The filters on one line**: a segmented row with the counts, the lists, the search.
- **Folded panels** after the content, for the long help and the settings of a page.
- **Tables** in a card that scrolls sideways on a phone, without a limited height: the page scrolls.
- **What a copy takes** stays on a light sheet with its inline styles, in dark too: a mail reads no stylesheet.

The figures, the navigation on two rows and the folded panel became components of the theme
([#69](https://github.com/SKOHscripts/wip/issues/69)); the pages keep only their layout. Two things differ from the
pages as approved, both on the folded panel: a sign at the end of its title says that it opens ("+", then "−"), and
on a phone the line that says what it holds goes under the title instead of beside it. The content of a panel is not
drawn.

## What came after

The spec of the theme, the token file, its generator and the switch of the portal and the documentation site are in the
[theme spec](../../spec/theme.md), with what is still open in its "Out of scope / deferred".
