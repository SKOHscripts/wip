# CLAUDE.md

Guidance for Claude Code, and for any contributor, in the [wip] repository.

## What this repository is

The common repository of **[wip]**, a suite of two tools, [HERMES](https://github.com/SKOHscripts/hermes) and
[Kairos](https://github.com/SKOHscripts/Kairos), that work together while each stays usable on its own. Why and how:
[decision 0001](docs/decisions/0001-suite-and-common-repository.md).

It holds what both tools share, and nothing that belongs to only one of them: the portal, the suite theme, the suite
bar and search, the documentation tooling, the exchange contract, shared forecasting code, public holidays and working
days, and the planning of the suite. Code moves here when a second tool needs it, not before. Today the repository
holds decisions, the plan, the common labels, the portal and the shared Claude Code skills.

- `docs/decisions/`: one file per decision, `NNNN-title.md`, starting with
  `Status: <proposed | accepted | rejected | superseded by NNNN> on YYYY-MM-DD.` A recorded decision is never
  re-decided silently: reopen it explicitly, in a new decision if needed.
- `docs/plan/README.md`: the steps of the suite, their exit criteria, their epics.
- `.github/labels.json`: the label families common to the three repositories.
- `portal/`: the portal's pages in English (`en/`) and French (`fr/`), built with the plan and the decisions by
  `tools/make_portal.py` ([spec](docs/spec/portal.md)).
- `.claude/skills/`: the Claude Code skills shared by the three repositories, written here only; HERMES and Kairos
  hold copies checked against them by `tools/sync_skills.py` ([spec](docs/spec/shared-skills.md)).
- `tools/`: standard-library Python scripts used by CI, each with its tests (`tools/test_*.py`).

## Language

Everything is in English: code, comments, documentation, issues, pull requests, commits. The portal's content is in
English and French. Each tool keeps its own languages for its interface and its site. Specs are in English in the three
repositories; the older French specs of Kairos stay as they are until they change
([decision 0004](docs/decisions/0004-one-specification-format.md)).

## Public repository

Never commit customer, employer or instance-specific data: no organisation names, server names, internal URLs,
tokens or real exports. Examples use invented names.

## Workflow

1. **Specify first.** Each shared piece gets a spec in `docs/spec/` before its code, approved by the owner, as the
   `spec` skill describes. The suite has one spec format ([decision 0004](docs/decisions/0004-one-specification-format.md)):
   `.claude/skills/spec/template.md`. Here, there is no code map yet: locate code with `grep` in `tools/` and
   `docs/spec/`. Tests live in `tools/test_*.py`, and each test that proves a requirement starts its docstring with
   it (`"""shared-skills R5: …"""`).
2. **Users read the site.** What helps a user (what the suite is, its story, progress, roadmap, plan, decisions)
   goes on the portal first, `skohscripts.github.io/wip/` ([decision 0002](docs/decisions/0002-sites-first.md),
   [spec](docs/spec/portal.md)); the README keeps only headings, one sentence and a link per user section. The same
   rule holds in HERMES and Kairos.
3. **Push directly to `main`.** Owner's decision of 2026-12-04, for this repository only. HERMES and Kairos are
   different: every change reaches their `main` through a pull request.
4. **Commits**: English conventional commits, `type(scope): description [#n]`, imperative, 72 characters at most,
   one logical change each. No AI attribution (no `Co-Authored-By` line, no session link), no emojis. An issue of
   another repository is cited in the body as `SKOHscripts/<repository>#n`.
   Scopes: `decisions`, `plan`, `labels`, `ci`, `workflow`, `tools`, `readme`, `portal`, `theme`, `skills`,
   `templates`, `codemap`, `site`, `holidays`, `contract`, `forecast`.

## Planning

- **Every action is an issue**, in the repository where the work happens. A choice to make is an issue labelled
  `decision`; a choice or a piece of work postponed on purpose also carries `deferred`. Nothing is left implicit: what
  is postponed still gets its issue.
- **Order**: the `suite: N` label gives the step of the plan; within and across steps, GitHub "blocked by" links give
  the order. Each step has an epic in this repository whose sub-issues are the step's issues in all three
  repositories. The plan points to the epics and never lists their issues.
- **Versions** are the milestones of each tool: Kairos versions (a suite issue stays in `Backlog` until a version takes
  it), HERMES phases. This repository has no milestones.
- **Labels**: the common families (type, state, suite step) come from `.github/labels.json` and are the same in the
  three repositories; domain labels stay local. Every issue gets one type, a state label while it cannot start
  (`needs-decision`, `needs-spec`, `deferred`), and its `suite: N` label when it belongs to the plan.
- **Dates** are not set yet ([#15](https://github.com/SKOHscripts/wip/issues/15)).
- **Gantt**: a workflow refreshes the suite Gantt and the progress every day (`.github/workflows/gantt.yml`,
  [spec](docs/spec/gantt.md)), and the portal republishes them. To see a planning change at once, run
  `python3 tools/make_gantt.py --fetch` and commit `docs/plan/issues.json` and `docs/plan/gantt.md`, or start the
  workflow from the Actions tab.
- When an issue is done: tick its "Done when" boxes and close it. Update the plan only when a step's goal or exit
  criterion changes.

## Questions to the owner

The owner keeps a private register of open questions about the three repositories:
<https://github.com/SKOHscripts/dotfiles/issues/76>, readable only with access to that private repository.

- Before asking the owner a question, read the register: the answer may be there.
- Add every question that is not answered in the conversation as a new row (number, date, repository, question,
  context and options, answer, state). The register is in French, the owner's language.
- When a question is answered, record the answer where it belongs (decision, issue, spec), then mark the row
  « appliquée » with the link. Never ask again a question that has an answer.
- A session that cannot reach the register asks the owner directly and says the question belongs in it.

## Rules for shared code (decision 0001)

- Each tool stays usable alone: shared code is a build dependency, never a service needed at run time, and neither
  tool reads the other's data or internals.
- Each tool pins what it takes from here with one submodule at `wip/`; only the `.github/` templates and the shared
  `.claude/skills/` are copied, and checked against it ([decision 0003](docs/decisions/0003-one-pin-per-tool.md)).
- Licence: GNU Affero General Public License v3.0 or later, like both tools.

## Checks

```bash
python3 -m unittest discover -s tools -p 'test_*.py'
python3 tools/check_labels.py
python3 tools/make_gantt.py --check   # the suite Gantt matches its snapshot
python3 tools/make_portal.py --check  # the portal builds: pages in both languages, links, placeholders, decisions
lychee --offline --no-progress './**/*.md'   # links between Markdown files, when lychee is installed
```

CI (`.github/workflows/checks.yml`) runs the same checks on every push.
