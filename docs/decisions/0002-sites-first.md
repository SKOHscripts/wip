# Users read the sites; the GitHub READMEs point to them

Status: accepted on 2026-12-06. Issue: #32.

## Context

Each repository of the suite tells its users what the tool is, how to install and use it, what it does and what comes
next. Most of that lives in the GitHub READMEs today: about 1,000 lines in each of the two Kairos READMEs (English and
French), the progress and the Gantt chart of the suite in the wip README. The sites hold less: the Kairos download page,
its story and habits pages; the HERMES documentation site, written for contributors; and no wip site yet.

Users come to a product through its site rather than through GitHub. A README is hard to navigate at that length,
exists in two languages where the Kairos site has six, and mixes what a user needs with what a contributor needs.

## Decision

The owner's decision of 2026-12-06, for wip, HERMES and Kairos:

1. **The site is where users read.** Everything that helps a user goes on the tool's site first: what the tool is and
   why it exists, its story, how to install it, how to use it, its features, its settings, its roadmap and its
   progress. A new user-facing feature is documented on the site.
2. **A README keeps the headings and points to the site.** Each user section of a README becomes its heading, at
   most one sentence, and a link to the page of the site that holds the content. The download buttons and the
   sections for contributors (development, translating, licence) stay in full: contributors do read GitHub.
3. **wip gets its site now**: a minimal portal at `skohscripts.github.io/wip/`
   ([#19](https://github.com/SKOHscripts/wip/issues/19), [#20](https://github.com/SKOHscripts/wip/issues/20)),
   content first, with a provisional theme, ahead of the shared documentation generator
   ([#18](https://github.com/SKOHscripts/wip/issues/18)), which replaces its generator later.
4. **Content before design.** This change moves and writes content. The look of the three sites gets a complete pass
   later, with the suite theme ([#1](https://github.com/SKOHscripts/wip/issues/1)).
5. **Languages**: new Kairos pages are written in French and English first; the four other languages of the Kairos site
   link to the English pages until they are translated, in their own issue. wip pages follow the portal's rule
   (English and French). HERMES stays in English.

## Consequences

- Each repository's workflow (its `CLAUDE.md`) says that user documentation goes on the site, and the README only
  points to it.
- In Kairos, the rule "one feature = a card, a bullet and a row of the README" becomes "a card, a bullet and a row of the
  site's feature page", and its test reads the site (Kairos spec `docs/spec/liste-fonctionnalites.md`, reopened).
- Each repository specifies its own pages before writing them: wip `docs/spec/portal.md`, HERMES
  `docs/spec/user-pages.md`, Kairos `docs/spec/site-utilisateur.md`.

## Rejected

- **Keeping the READMEs as the main documentation, with the sites as mirrors**: two copies of the same text drift,
  and the users the owner expects come through the sites.
- **Moving everything, contributor sections included**: contributors work on GitHub, and a README without its
  development section sends them away for no gain.
