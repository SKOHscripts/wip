# Suite theme preview

First visual proof of the [wip] suite theme ([issue #1](https://github.com/SKOHscripts/wip/issues/1)), for the owner to
judge before any generator, spec or adoption. It applies the direction "Cadran as the grammar of the suite" confirmed
on the issue, with JetBrains Mono as the monospace. Nothing here is published, generated or used by another file.

## What is here

| File | What it is |
|---|---|
| `tokens.css` | Every colour, radius, spacing, type size and font of the pages, light and dark |
| `theme.css` | The shared components (suite bar, frame, card, buttons, chips, fields, segmented row, data table), on the tokens only |
| `portal-home.html` | The portal's home, with point 5 of the direction |
| `portal-progress.html` | The portal's Progress and roadmap page, with point 5 |
| `hermes.html` | A HERMES release-readiness screen: forecast, filters, a table of 25 work items (point 4) |
| `kairos.html` | Kairos's day view in the Cadran style, drawn in HTML with the same tokens (point 6) |
| `fonts/` | JetBrains Mono 2.304, regular and bold, as published in its official release, and its licence (SIL OFL 1.1) |

The content is invented (trackers at `tracker.example.org` and `issues.example.net`), except the portal pages, which
show the suite's own public progress as of 2026-12-18.

## How to look at them

Each page loads the real `tools/suite/suite.js` of this repository for the suite bar (theme choice and search), so
serve the repository's root, not this folder:

```bash
python3 -m http.server 8000 --bind 127.0.0.1    # from the repository's root
# then open http://127.0.0.1:8000/docs/theme/preview/portal-home.html
```

The suite bar's search finds nothing here: no `search-index.json` sits next to the pages, and the bar reads only its
own site's index on another address. The moon button of the suite bar switches light and dark and keeps the choice (`localStorage` key `wip-theme`), as on
the published sites; with no choice the pages follow the system. No page requests anything from another origin: the
monospace is served from `fonts/`, the text uses the system's font, the icons are inline SVG.

`theme.css` replaces `tools/suite/suite.css` here: the published bar's stylesheet holds its own colours, which the
token rule forbids. Its layout is copied, its colours come from the tokens.

## Tokens and where they come from

The values are Cadran's (Kairos `docs/spec/style-cadran.md` and `kmp/ui/.../theme/CadranTheme.kt`). The accent and the
reserved colours were computed with `CadranTheme.family` (HCT, tone 45 in light, 70 in dark) through the same library
Kairos uses for its theme (`materialyoucolor` 3.0.4).

| Token | Light | Dark | Source in Kairos |
|---|---|---|---|
| `--page` | `#F2F2F7` | `#000000` | `background`, `surface` (CadranTheme `LightGreys` / `DarkGreys`, `page`) |
| `--card` | `#FFFFFF` | `#1C1C1E` | `surfaceContainerLow`, `surfaceContainer` (`card`) |
| `--raised` | `#FFFFFF` | `#2C2C2E` | `surfaceContainerHigh` (`raised`): search results, menus |
| `--fill` | `#E5E5EA` | `#3A3A3C` | `surfaceContainerHighest` (`fill`): chips, segmented rail, secondary button |
| `--text` | `#000000` | `#FFFFFF` | `onSurface` (`label`) |
| `--text-2` | `#636366` | `#AEAEB2` | `onSurfaceVariant` (`secondaryLabel`) |
| `--outline` | `#8A8A8E` | `#8E8E93` | `outline`: field borders |
| `--separator` | `#C6C6C8` | `#38383A` | `outlineVariant` (`separator`) |
| `--inverse`, `--on-inverse` | `#1C1C1E`, `#FFFFFF` | `#F2F2F7`, `#000000` | `inverseSurface`, `inverseOnSurface`: Kairos's now card |
| `--segment-on` | `#FFFFFF` | `#636366` | `CadranSegment`: the chosen segment's pill |
| `--veil-hover`, `--veil-press` | `#F2F2F2`, `#E6E6E6` | `#272729`, `#333334` | `CadranHighlight`: content colour at 5 % and 10 %, flattened on `--card` |
| `--accent`, `--on-accent` | `#1B63E1`, `#FFFFFF` | `#88A9FF`, `#001847` | `primary`, `onPrimary`: `family(0x2F6FED)`, the ocean |
| `--accent-inverse` | `#88A9FF` | `#1B63E1` | `inversePrimary`: the ocean's family in the other theme |
| `--on-accent-inverse` | `#001847` | `#FFFFFF` | Not Kairos's value: see "Found while drawing" below |
| `--select`, `--on-select` | `#DCE2F9`, `#404659` | `#404659`, `#DCE2F9` | `secondaryContainer`, `onSecondaryContainer` of `KairosColors.kt` (Material, ocean seed) |
| `--red`, `--red-container`, `--on-red-container` | `#D31615`, `#FFDAD5`, `#380C08` | `#FF8A7B`, `#6F362F`, `#FFDAD5` | `error*`: `family(IOS_RED 0xFF3B30)` |
| `--green`, `--green-container`, `--on-green-container` | `#007C2E`, `#BFEFBD`, `#002107` | `#30C456`, `#264F2B`, `#BFEFBD` | `KairosExtraColors.ok*`: `family(IOS_GREEN 0x34C759)` |
| `--purple`, `--purple-container`, `--on-purple-container` | `#9B3DCA`, `#F6D9FF`, `#2B0F39` | `#DA8CFF`, `#593B67`, `#F6D9FF` | `tertiary*`: `family(IOS_PURPLE 0xAF52DE)`, deep work only |
| `--logo-*` | `#FFEEDC`, `#FFCC85`, `#C28417`, `#2B251C` | same | `docs/DESIGN_SYSTEM.md`, logo: the honey stays in both themes |
| `--radius-chip`, `--radius-field`, `--radius-card`, `--radius-large`, `--radius-dialog` | 8, 10, 12, 16, 22 px | same | `CadranTheme.shapes`; buttons and badges are pills |
| `--radius-segment-rail`, `--radius-segment`, `--segment-height` | 9, 7, 28 px | same | `CadranSegmentedRow`, `CadranSegment` |
| `--type-*`, `--line-*` | 36/44 to 12/16 | same | `kairosTypography`: Material 3's default scale, `titleLarge` 22/28; Cadran sets titles bold, letter spacing 0 |
| `--press-opacity` | 0.45 | same | `cadranPressDim`: a button pales to 45 % while pressed |
| `--target` | 48 px | same | Kairos's touch targets (`docs/spec/accessibilite.md`) |
| `--font-text` | system UI stack | same | Direction point 3 (Roboto on Android, as Cadran) |
| `--font-mono` | JetBrains Mono | same | Direction point 3, the owner's choice |

The spacing (`--space-0` to `--space-8`, 2 to 48 px on a 4 px step), the measure (`--measure`, 70 characters), the page
width and the column widths are the preview's own; Kairos has no web values for them.

## Contrast

Ratios of the token pairs the pages use (WCAG 2 relative luminance). Text needs 4.5:1; borders, the critical bar of a
task and the check icon (non-text) need 3:1.

| Pair (foreground on background) | Light | Dark | Needed |
|---|---|---|---|
| `text` on `page` | 18.8:1 | 21.0:1 | 4.5:1 |
| `text` on `card` | 21.0:1 | 17.0:1 | 4.5:1 |
| `text` on `fill` | 16.7:1 | 11.3:1 | 4.5:1 |
| `text` on `veil-hover` | 18.8:1 | 14.9:1 | 4.5:1 |
| `text` on `segment-on` | 21.0:1 | 6.0:1 | 4.5:1 |
| `text-2` on `page` | 5.4:1 | 9.5:1 | 4.5:1 |
| `text-2` on `card` | 6.0:1 | 7.7:1 | 4.5:1 |
| `text-2` on `fill` | 4.8:1 | 5.1:1 | 4.5:1 |
| `text-2` on `veil-hover` | 5.3:1 | 6.7:1 | 4.5:1 |
| `accent` on `page` | 4.8:1 | 9.2:1 | 4.5:1 |
| `accent` on `card` | 5.4:1 | 7.4:1 | 4.5:1 |
| `accent` on `veil-hover` (a link in a hovered row) | 4.8:1 | 6.5:1 | 4.5:1 |
| `on-accent` on `accent` | 5.4:1 | 7.5:1 | 4.5:1 |
| `on-select` on `select` | 7.3:1 | 7.3:1 | 4.5:1 |
| `on-red-container` on `red-container` | 13.3:1 | 7.2:1 | 4.5:1 |
| `on-green-container` on `green-container` | 13.4:1 | 7.3:1 | 4.5:1 |
| `on-purple-container` on `purple-container` | 13.2:1 | 7.3:1 | 4.5:1 |
| `on-inverse` on `inverse` | 17.0:1 | 18.8:1 | 4.5:1 |
| `accent-inverse` on `inverse` | 7.4:1 | 4.8:1 | 4.5:1 |
| `on-accent-inverse` on `accent-inverse` | 7.5:1 | 5.4:1 | 4.5:1 |
| `outline` on `page` | 3.1:1 | 6.4:1 | 3:1 |
| `outline` on `card` | 3.4:1 | 5.2:1 | 3:1 |
| `red` on `card` | 5.4:1 | 7.4:1 | 3:1 |
| `green` on `card` | 5.4:1 | 7.4:1 | 3:1 |
| `accent` on `fill` | 4.3:1 | 5.0:1 | 3:1, so never text |

The Gantt's bars use `text-2` (open work) and `text` (the border of a decision) on `card`: 6.0:1 and 21.0:1 in light,
7.7:1 and 17.0:1 in dark. The accent is never used as text on `--fill`: that is why the secondary button's label is `--text` (Cadran's own
reason).

### Found while drawing

Kairos's now card puts its Stop button in `inversePrimary` with `onPrimaryContainer` text. In Cadran this pair is
`#304578` on `#88A9FF` (4.1:1) in light and `#DAE2FF` on `#1B63E1` (4.2:1) in dark, under 4.5:1. The preview uses the
inverse family's own text instead (`#001847` / `#FFFFFF`, 7.5:1 and 5.4:1). Worth a Kairos issue if the owner agrees.

## The direction, point by point

1. **Tokens are Cadran's values.** `tokens.css`, table above: neutral greys never tinted, the accent at tone 45 / 70,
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
5. **Portal experience.** Home: one card per tool with one action each; the title stays `[wip]`, the name of the suite, in the
   monospace (owner, 2026-12-18: "work in progress" is told on the Story page, not in the title); the header's brand is
   gone, the suite bar carries it; prose at 70 characters while cards and tables use the width; a "Where the suite
   stands" summary that leads to Progress. Progress: the three-line summary first (in progress, next, decisions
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
- **`theme.css` replaces `tools/suite/suite.css`** rather than restyling it, because the bar's stylesheet holds raw
  colours. Set aside: loading both and overriding the colours.
- **HERMES's table scrolls inside its card (70 % of the window's height)**, which keeps the sticky header working while
  the table scrolls sideways on a phone. Set aside: the header sticky to the page, which needs the card not to scroll.
- **HERMES's key column also stays in view** when the table scrolls sideways; point 4 does not ask for it.
- **"Blocked" is an outlined chip, not red.** Red is reserved for error and overrun: in HERMES it marks the days late.
- **Kairos's Stop button text** departs from Kairos on purpose (see "Found while drawing").
- **The owner approved these pages on 2026-12-18**, with one change, made here: the home page's title is `[wip]`. The
  neutral Gantt bars and the text progress bars stay: their terminal look is wanted.

## Not decided yet

- The spec of the theme, the token file's final format and place, and the generators of the sites' and HERMES's CSS.
- How Kairos checks `CadranTheme.kt` against the tokens.
- The French pages, the portal's other pages (Compatibility, Story, Plan, Decisions) and the documentation-site
  generator's look.
- Dark-mode shadow strength, the HERMES application's navigation beyond one screen, and the sizes of the monospace next
  to the system font on each platform (`--type-mono-ratio`).
- Breakpoints stay in the pages' CSS: a media query cannot read a custom property.
