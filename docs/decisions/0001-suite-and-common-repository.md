# [wip], a suite of two tools, and its common repository

Status: accepted on 2026-12-04.

## Context

Two tools by the same author are meant to work together while each stays usable alone:

- [HERMES](https://github.com/SKOHscripts/hermes) steers a team's product work from its trackers: backlog,
  dependencies, work queues, forecasts. It is being rewritten in Kotlin Multiplatform
  ([HERMES decision 0001](https://skohscripts.github.io/hermes/decisions/0001-kotlin-multiplatform-rewrite/)).
- [Kairos](https://github.com/SKOHscripts/Kairos) plans a person's day and, in its Team space, a team's load and
  exchanges. It is already a Kotlin Multiplatform application, published on Android (including F-Droid), the desktop
  and the web.

[HERMES decision 0007](https://skohscripts.github.io/hermes/decisions/0007-kairos-integration/) frames how they work
together. Beyond the exchange formats, they share needs: forecasting and machine learning
([HERMES decision 0008](https://skohscripts.github.io/hermes/decisions/0008-ml-forecasting/)), public holidays and
working days, design, documentation tooling. A common public face can also show why the two tools are worth using
together.

## Decision

### 1. The suite is called [wip]

*Work in progress*: the tools are always being improved, and the name is a nod to software development.

- In prose, on the portal and in the tools, it is written **[wip]**, with the brackets.
- Where brackets are not allowed (repository name, URL paths, package and module names), it is written `wip`.

### 2. A common repository: `SKOHscripts/wip`

It holds what both tools share, and nothing that belongs to only one of them:

| Content | Origin |
|---|---|
| The [wip] portal | This decision, point 3 |
| Design tokens and their generators: CSS for HERMES and the sites, a Material 3 theme in Kotlin for Kairos | Theme work, deferred (below) |
| The suite bar and the search component shared by the sites | Point 3 |
| The documentation-site generator, once Kairos adopts it | HERMES `tools/make_site.py` |
| The exchange contract: pack and report formats | HERMES decision 0007, option C |
| The small calculations under the forecasts: percentile rank, mix, generators, survival curve, weighted percentile. Estimators, calibration and Monte Carlo engines stay in each tool ([decision 0007](0007-shared-forecasting-code.md)) | HERMES decision 0008, narrowed on 2026-12-26 |
| Public holidays and working days, common to both tools | Kairos `jours-feries.md` (13 built-in countries, imported calendars) and the working-day rules of HERMES |

Code moves here when a second tool needs it, not before. What exactly is extracted is decided, piece by piece, in its
own specification in this repository.

### 3. Federated sites: the final architecture

Each tool keeps its own site, built and deployed by its own repository. The portal is the only site this repository
publishes.

| Address | Content | Built by |
|---|---|---|
| `skohscripts.github.io/wip/` | The [wip] portal: what the suite is, why use the tools together, links, search across both | `SKOHscripts/wip` |
| `skohscripts.github.io/Kairos/` | Unchanged: download page, web version, code map, story, privacy policy | `SKOHscripts/Kairos` |
| `skohscripts.github.io/hermes/` | Unchanged: documentation site | `SKOHscripts/hermes` |

The three sites share the same origin. This makes possible, with no server and no third party:

- one search across the portal and both tools, reading each site's search index;
- one light or dark preference for all three;
- the same suite bar on every site, linking them together.

**These addresses never change.** A custom domain may come later: set on the account's user site, GitHub applies it to
the project sites too, so the paths stay the same.

### 4. The portal is in English and French

Only these two languages, for the portal. Each tool keeps its own languages (six for Kairos, English for HERMES).
Which language is the default is decided in the portal specification.

### 5. How the tools use the common code

- **Kotlin code** comes in as a Git submodule pinned to a commit, built as a Gradle included build. F-Droid builds
  Kairos from source and accepts submodules. It does not accept GitHub Packages, which needs a token even to read a
  public package, nor JitPack. Maven Central can come later if a use outside the suite appears.
- **Site assets** (theme, suite bar, search component) are copied into each tool at a pinned version. A check in each
  tool's CI reports a copy that is behind. Nothing is loaded from the portal at run time: each site must display
  correctly on its own.
- **Each tool stays usable alone** ([HERMES decision 0007](https://skohscripts.github.io/hermes/decisions/0007-kairos-integration/),
  principle 1). The common code is a build dependency, never a service the tools need at run time. Neither tool reads
  the other's data or internals: shared code is library code, not a shortcut between the two.

### 6. Licence

GNU Affero General Public License v3.0 or later, like both tools, so that code moves in both directions without a
licence change.

## Deferred: the [wip] theme

The suite gets its own identity: palette, typography, logo, shared by the portal and both tools. It matters for
visibility, so it is its own piece of work, done later and tracked in [#1](https://github.com/SKOHscripts/wip/issues/1).

Two constraints are already known:

- It is neither the current HERMES charter nor plain Material 3. In 2026-09, Kairos replaced a charter very close to
  the HERMES one (slate grey, blue accent, IBM Plex) because it looked too "generated".
- Kairos draws its interface with Material 3 components. The theme must therefore be expressible as a Material 3
  color scheme and type scale, generated from the same tokens as the CSS.

Until then, the portal uses a provisional theme, and each tool keeps its own.

## Options considered

**A. Federated sites, one common repository (chosen).** The cost is three deployments and a version check on the
shared assets.

**B. One site built by the common repository.** It would gather the portal and both tools' pages in a single
deployment. Rejected:

- Kairos publishing would have to move here: release-driven download page, web build, pages in six languages.
- A Kairos release would need a token stored in each repository to rebuild the common site, since a workflow's default
  token cannot trigger another repository.
- Kairos's and HERMES's own Pages sites would have to be turned off.
- Kairos's public face would depend on another repository, against "each tool usable alone".

What B would bring is reachable with A: the shared search and suite bar give one experience, and sharing the
documentation generator gives one documentation format.

## Consequences

- HERMES records that it joins the suite in its decision 0009, which amends decisions 0007 (shared code now has a
  home) and 0008 (where shared forecasting code lives).
- Kairos tracks joining the suite in an issue. Its specifications describe its code, so nothing enters them before
  the code does.
- This repository's layout (Gradle modules, portal sources, CI) is specified when the first piece arrives.
