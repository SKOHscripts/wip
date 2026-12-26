# Shared Claude Code skills and suite rules

_Role: write each Claude Code skill and the rules common to the suite once, in wip, and keep an identical copy of them
in HERMES and Kairos, checked in their CI. Files covered: `.claude/skills/commit/SKILL.md`,
`.claude/skills/spec/SKILL.md`, `.claude/skills/spec/template.md`, `.claude/skills/monte-carlo/SKILL.md`,
`.claude/suite.md`, `CLAUDE.md`,
`tools/sync_claude.py`. Tests: `tools/test_sync_claude.py`._

Status: implemented on 2026-12-09. Tickets: [#10](https://github.com/SKOHscripts/wip/issues/10) (mechanism, `commit`),
[#14](https://github.com/SKOHscripts/wip/issues/14) (`spec`), [#12](https://github.com/SKOHscripts/wip/issues/12) (suite
rules), [#11](https://github.com/SKOHscripts/wip/issues/11) (`monte-carlo`).

## 1. Business need

### Problem and goal

The three repositories of the suite give Claude Code the same instructions in several copies. The `commit` skill exists
in HERMES and in Kairos, about 95 % identical: only the scopes, the checks before pushing and a few lines of context
differ. The copies have already drifted: the Kairos copy lists the HERMES-style types but not the changelog rules of its
own `CLAUDE.md`, and wip, which has the same commit rules, has no copy at all. A rule fixed in one copy stays wrong in
the others. The spec-first workflow is in the same state: `hermes-spec` and `kairos-spec` describe the same steps, and
since decision 0004 the same format, in two texts and two languages. So are the three `CLAUDE.md` files: each repeats
the four steps, traceability, public repositories, planning and licence, and Kairos lacks the planning rules of the
suite and the owner's question register that the two others have.

Goal: one text per shared skill, and one text of suite rules, written in wip. Each tool holds a copy that its CI compares with wip, so a copy
cannot drift silently. What differs between the repositories moves out of the skill into each repository's
`CLAUDE.md`, which the skill reads; each `CLAUDE.md` imports the suite rules and keeps only its own.

The copy is the mechanism because it is the only one that works in every kind of session: a cloud session of Claude
Code neither adds a plugin marketplace declared by the repository nor initialises its submodules
([decision 0003](../decisions/0003-one-pin-per-tool.md), points 2 and 3, and Pitfalls).

### Users and roles

- **Contributor** (the owner, a human contributor or Claude Code) committing in wip, HERMES or Kairos: uses the skill.
- **Skill maintainer**: edits a shared skill, in wip only.
- **Tool maintainer**: refreshes the copies of a tool when its `wip` submodule moves forward.

### Requirements

- **R1.** When a contributor commits in wip, HERMES or Kairos, Claude Code offers a skill named `commit` whose
  `SKILL.md` is byte for byte the one in wip.
- **R2.** The `commit` skill states the rules common to the suite: English conventional commits
  `type(scope): description [#n]`, imperative mood, 72 characters at most for the subject (suffix included) and the
  body lines, one logical change per commit, partial staging without interactive flags, no AI attribution, no emojis,
  no secrets, and an issue of another repository of the suite cited in the body as `SKOHscripts/<repository>#n`.
- **R3.** The `commit` skill names no single tool. For what differs between repositories (scopes, extra types or
  changelog rules, checks before pushing, what ships in the same commit as the code), it sends the contributor to the
  repository's `CLAUDE.md`; when that file lists no scopes, to the scopes already used in `git log`.
- **R4.** The `commit` skill says, in its own text, that it is maintained in wip and that a copy elsewhere is never
  edited in place.
- **R5.** When a tool maintainer runs `python3 wip/tools/sync_claude.py --into <root>`, every shared skill of wip is
  copied into `<root>/.claude/skills/<name>/`: same files, same bytes. A file of such a directory that wip does not
  have is deleted. A skill of `<root>` that wip does not share is left untouched. The command prints one line per file
  written or deleted, then a summary line.
- **R6.** When run with `--check` instead, nothing is written. The command lists every file that differs, is missing
  or is extra in the copies of the shared skills, and exits with 1 if there is at least one; otherwise it prints a
  summary line and exits with 0.
- **R7.** When `<root>` is not a directory, the command exits with 2 and says so, without writing anything.
- **R8.** wip uses its shared skills in place: its `.claude/skills/` is the source of the copies, not a copy.
- **R9.** When a contributor specifies, implements or reviews a change in wip, HERMES or Kairos, Claude Code offers a
  skill named `spec`, copied like `commit` (R1), that states the spec-first workflow of the suite in this order:
  search before designing, frame the need with questions that each carry a recommended answer, write the spec,
  review it, get approval, implement tests first, trace in the spec, and document for users only a user-facing
  feature.
- **R10.** The `spec` skill carries the one spec template of the suite (decision 0004) as a file of its own: a business
  need (problem and goal, users and roles, requirements, business rules and data, errors and edge cases,
  non-functional requirements, success criteria, out of scope) then a technical solution (design, data model and
  migrations, interfaces, traceability, decisions and pitfalls, open questions, impacts on existing specs), in this
  order.
- **R11.** The `spec` skill names no single tool. For what differs between repositories (locating code, test paths and
  how a test cites its requirement, checks, where user documentation goes, older spec formats, companion skills), it
  sends the contributor to the repository's `CLAUDE.md`, and says that `CLAUDE.md` wins.
- **R12.** The `spec` skill requires the owner's approval of a new spec before production code; a small change to an
  existing spec may go ahead once stated.
- **R13.** The `spec` skill requires each test that proves a requirement to start its doc comment with the spec's
  domain and the requirement (`sync R3: …`).
- **R14.** The `spec` skill says that a spec in an older format stays as it is until it must change, and is then
  rewritten whole in the common format, in English, in the same pull request (decision 0004).
- **R15.** The rules common to the suite are one file, copied and checked like the skills (R5, R6): the copy writes it
  next to the skills of the tool, and the check reports it when it is missing or differs.
- **R16.** The suite rules state what the three repositories share: the suite and its shared code, seeing what the
  owner does not see (R21), the four steps, traceability, the languages of collaboration, public repositories,
  commits, pull requests and the changelogs Release Please writes from them, planning, the owner's question register
  and the licence.
- **R17.** The suite rules say that a repository's `CLAUDE.md` wins where it differs, and that they are maintained in
  wip and never edited in a copy.
- **R18.** wip's `CLAUDE.md` imports the suite rules on a line of its own and keeps only wip's own rules, without
  repeating the shared ones.
- **R19.** When a contributor writes, tests or displays a probabilistic simulation in a tool of the suite, Claude Code
  offers a skill named `monte-carlo`, copied like `commit` (R1), that states the common method: pure and seeded
  functions in `commonMain`, one `kotlin.random.Random(seed)`, no hidden order, common random numbers derived with
  SplitMix64, one scheduling engine, honest outputs (P50 · P85, seed, source, "unreliable"), nearest-rank percentiles,
  guards, the statistical tests to write, performance and display. It says, in its own text, that it is maintained in
  wip.
- **R20.** The `monte-carlo` skill names no single tool. For what belongs to one repository (its forecasting spec and
  code, its performance budget, its design charter, a reference implementation), it sends the contributor to the
  repository's `CLAUDE.md` and forecasting spec, which win.
- **R21.** The suite rules ask whoever works in the three repositories, person or model, to make HERMES show the
  steering person what they do not see, and to tell the owner, as they go, what they may not see: a fact with its figure
  and its source, what it changes, what to do, what it costs; three suggestions at most in an answer; nothing outside
  the request carried out before the owner's agreement; machine learning and Monte Carlo only where a replay shows
  that they beat a simple count.

### Business rules and data

- **Shared skill**: a directory `.claude/skills/<name>/` of wip that holds a `SKILL.md`. Every skill of wip is shared;
  wip has no local-only skill.
- **Suite rules**: the file `.claude/suite.md` of wip. Each `CLAUDE.md` of the suite imports it with the line
  `@.claude/suite.md`, which Claude Code replaces by the file's content.
- **Source**: the wip checkout that holds the running `sync_claude.py` (the script's own repository), so a tool
  always copies from its pinned submodule, never from the network.
- **Copy**: `<root>/.claude/skills/<name>/` in a tool, for each shared `<name>`, and `<root>/.claude/suite.md`. Files
  are compared byte for byte. Nothing else of `<root>/.claude/` is touched (settings, local skills). The same command
  copies the GitHub templates (`docs/spec/templates.md`).
- `--into` defaults to the current directory.
- Summary line: `claude: <n> shared skill(s), the suite rules and the templates, <k> file(s) written, <d> deleted`
  (copy) or `claude check: <n> shared skill(s), the suite rules and the templates, <k> difference(s)` (check).

### Errors and edge cases

- `<root>` missing or not a directory: exit 2, message `sync_claude: <root> is not a directory`, nothing written.
- `<root>/.claude/skills/` missing: created by the copy; reported as missing files by the check.
- A tool keeps a local skill with the name of a shared one (today: `commit` in HERMES and Kairos): the copy replaces
  it; the check reports its differences until then.
- `--into` pointing at wip itself: source and copy are the same files; the check finds no difference and the copy
  writes nothing.
- A skill removed from wip: its old copy stays in the tools and the check does not see it (Out of scope).
- A tool whose `CLAUDE.md` does not import the suite rules yet: the copy is present but not loaded; adding the import
  line is part of each tool's adoption (Impacts on the tools).

### Non-functional requirements

- Python standard library only; runs on Linux, macOS and Windows.
- No network access: the source is the local checkout.
- The copy is deterministic: two runs in a row write nothing the second time.

### Success criteria

- R1: a copy made by `sync_claude.py` is identical to the source
  (`tools/test_sync_claude.py::SyncClaudeTest::test_copy_is_identical`); the HERMES and Kairos CI run the check
  (Impacts on the tools).
- R2: the skill holds each common rule
  (`tools/test_sync_claude.py::CommitSkillTest::test_states_common_rules`).
- R3: the skill names neither HERMES nor Kairos and points to `CLAUDE.md`
  (`tools/test_sync_claude.py::CommitSkillTest::test_names_no_tool`).
- R4: the skill says where it is maintained
  (`tools/test_sync_claude.py::CommitSkillTest::test_says_where_it_is_maintained`).
- R5: copy into an empty root, over a stale copy with an extra file, next to a local skill
  (`tools/test_sync_claude.py::SyncClaudeTest::test_copy_is_identical`,
  `tools/test_sync_claude.py::SyncClaudeTest::test_copy_deletes_extra_files`,
  `tools/test_sync_claude.py::SyncClaudeTest::test_copy_keeps_local_skills`,
  `tools/test_sync_claude.py::SyncClaudeTest::test_second_copy_writes_nothing`).
- R6: check on an identical, a modified, a missing and an extra file
  (`tools/test_sync_claude.py::SyncClaudeTest::test_check_passes_on_identical_copy`,
  `tools/test_sync_claude.py::SyncClaudeTest::test_check_reports_each_difference`).
- R7: missing root (`tools/test_sync_claude.py::SyncClaudeTest::test_missing_root_exits_2`).
- R8: the source is wip's own `.claude/skills/`
  (`tools/test_sync_claude.py::SyncClaudeTest::test_source_is_own_checkout`).
- R9: the steps appear in order (`tools/test_sync_claude.py::SpecSkillTest::test_states_steps_in_order`), and the
  skill is shared (`tools/test_sync_claude.py::SpecSkillTest::test_says_where_it_is_maintained`).
- R10: the template holds both parts and their sections in order
  (`tools/test_sync_claude.py::SpecSkillTest::test_template_sections_in_order`).
- R11: no tool named, `CLAUDE.md` wins (`tools/test_sync_claude.py::SpecSkillTest::test_names_no_tool`).
- R12, R13, R14: the approval, test-citation and older-format rules are stated
  (`tools/test_sync_claude.py::SpecSkillTest::test_states_suite_rules`).
- R15: the suite rules are copied, and a missing or edited copy is reported
  (`tools/test_sync_claude.py::SyncClaudeTest::test_suite_rules_are_copied_and_checked`).
- R16: each shared rule is stated (`tools/test_sync_claude.py::SuiteRulesTest::test_states_shared_rules`).
- R17: the local rule wins, the file is maintained in wip (`tools/test_sync_claude.py::SuiteRulesTest::test_local_rules_win`).
- R21: the rule on suggestions and its bounds are stated
  (`tools/test_sync_claude.py::SuiteRulesTest::test_asks_for_suggestions`).
- R18: wip imports the rules and does not repeat them (`tools/test_sync_claude.py::SuiteRulesTest::test_wip_imports_the_rules`).
- R19: the method is stated and the skill is shared
  (`tools/test_sync_claude.py::MonteCarloSkillTest::test_states_common_method`).
- R20: no tool named, `CLAUDE.md` and the spec win (`tools/test_sync_claude.py::MonteCarloSkillTest::test_names_no_tool`).

### Out of scope / deferred

- **Removing a shared skill** from the tools: done by hand in the same pull requests that move their pin, when it
  happens. A list of the copied skills, kept in each tool, would let the check see it; not worth it for a rare event.
- **A check that a spec follows the template** (sections present, requirements numbered): the shared traceability
  check and site generator ([#17](https://github.com/SKOHscripts/wip/issues/17),
  [#18](https://github.com/SKOHscripts/wip/issues/18)).
- **The owner's dotfiles copy of `commit`**: outside the suite; the owner replaces it or keeps it.
- **Adding the submodule, the copy and the CI check to each tool**: SKOHscripts/hermes#34 and SKOHscripts/Kairos#312
  (Impacts on the tools).

## 2. Technical solution

### Design

- `.claude/skills/commit/SKILL.md`: the shared skill. It merges the HERMES and Kairos copies, keeps their common
  rules, and replaces every tool-specific passage with a pointer to the repository's `CLAUDE.md`.
- `.claude/skills/spec/SKILL.md` and `.claude/skills/spec/template.md`: the shared spec workflow and template. They
  merge `hermes-spec` (its steps, self-review and bijectivity checklist, and the template of HERMES
  `docs/spec/README.md`) and `kairos-spec` (its site step), with the owner's choices of 2026-12-09 (Decisions).
- `.claude/skills/monte-carlo/SKILL.md`: the shared simulation method. It merges `hermes-monte-carlo` (English) and
  `kairos-monte-carlo` (French), keeps their common principles, statistics, tests, performance and display rules, and
  replaces every tool-specific passage with a pointer to the repository's `CLAUDE.md` and forecasting spec.
- `.claude/suite.md`: the suite rules, taken from the parts of the three `CLAUDE.md` files that said the same thing,
  with the owner's choices of 2026-12-09 (Decisions). wip's `CLAUDE.md` imports it and keeps its own rules: its
  content, the push to `main`, its commit scopes, its epics and Gantt, its checks.
- `tools/sync_claude.py`: `shared_skills(source)` lists the shared skills; `single_files(source)` lists the files that
  stand alone (suite rules, and the templates of `docs/spec/templates.md`); `shared_files(source)` lists every shared
  file; `plan(source, root)` compares each shared file with its copy and returns each file that is missing, differs or is extra; `apply()` writes the
  missing and differing files and deletes the extra ones with the directories they leave empty; `main()` applies the
  plan (copy) or prints it (check).

### Interfaces

Command line, run from a tool's root once its `wip` submodule is checked out:

| Command | Effect | Exit code |
|---|---|---|
| `python3 wip/tools/sync_claude.py --into .` | Copy the shared skills and the suite rules | 0, or 2 on a bad root |
| `python3 wip/tools/sync_claude.py --check --into .` | Report differences | 0, 1 on a difference, 2 on a bad root |

Each repository's `CLAUDE.md` carries what the skills leave to it: the commit scopes, any extra type or changelog
rule, the checks before pushing, how to locate code, the test paths and how a test cites its requirement, where user
documentation goes, any older spec format, and the repository's exceptions to the suite rules.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `tools/sync_claude.py` | `tools/test_sync_claude.py::SyncClaudeTest::test_copy_is_identical` |
| R2 | `.claude/skills/commit/SKILL.md` | `tools/test_sync_claude.py::CommitSkillTest::test_states_common_rules` |
| R3 | `.claude/skills/commit/SKILL.md` | `tools/test_sync_claude.py::CommitSkillTest::test_names_no_tool` |
| R4 | `.claude/skills/commit/SKILL.md` | `tools/test_sync_claude.py::CommitSkillTest::test_says_where_it_is_maintained` |
| R5 | `tools/sync_claude.py::plan`, `tools/sync_claude.py::apply`, `tools/sync_claude.py::main` | `tools/test_sync_claude.py::SyncClaudeTest` |
| R6 | `tools/sync_claude.py::main` | `tools/test_sync_claude.py::SyncClaudeTest::test_check_reports_each_difference` |
| R7 | `tools/sync_claude.py::main` | `tools/test_sync_claude.py::SyncClaudeTest::test_missing_root_exits_2` |
| R8 | `tools/sync_claude.py::shared_skills` | `tools/test_sync_claude.py::SyncClaudeTest::test_source_is_own_checkout` |
| R9 | `.claude/skills/spec/SKILL.md` | `tools/test_sync_claude.py::SpecSkillTest::test_states_steps_in_order`, `tools/test_sync_claude.py::SpecSkillTest::test_says_where_it_is_maintained` |
| R10 | `.claude/skills/spec/template.md` | `tools/test_sync_claude.py::SpecSkillTest::test_template_sections_in_order` |
| R11 | `.claude/skills/spec/SKILL.md` | `tools/test_sync_claude.py::SpecSkillTest::test_names_no_tool` |
| R12, R13, R14 | `.claude/skills/spec/SKILL.md` | `tools/test_sync_claude.py::SpecSkillTest::test_states_suite_rules` |
| R15 | `tools/sync_claude.py::shared_files`, `tools/sync_claude.py::plan` | `tools/test_sync_claude.py::SyncClaudeTest::test_suite_rules_are_copied_and_checked` |
| R16 | `.claude/suite.md` | `tools/test_sync_claude.py::SuiteRulesTest::test_states_shared_rules` |
| R17 | `.claude/suite.md` | `tools/test_sync_claude.py::SuiteRulesTest::test_local_rules_win` |
| R18 | `CLAUDE.md` | `tools/test_sync_claude.py::SuiteRulesTest::test_wip_imports_the_rules` |
| R19 | `.claude/skills/monte-carlo/SKILL.md` | `tools/test_sync_claude.py::MonteCarloSkillTest::test_states_common_method` |
| R20 | `.claude/skills/monte-carlo/SKILL.md` | `tools/test_sync_claude.py::MonteCarloSkillTest::test_names_no_tool` |
| R21 | `.claude/suite.md` | `tools/test_sync_claude.py::SuiteRulesTest::test_asks_for_suggestions` |

### Decisions and pitfalls

- **Copies checked in CI rather than a plugin marketplace or links into the submodule** (2026-12-09, owner's choice):
  [decision 0003](../decisions/0003-one-pin-per-tool.md), point 3.
- **The source lives in wip's own `.claude/skills/`** (2026-12-09), not in a separate `skills/` folder: wip uses the
  skills as they are, with no copy of its own to keep. Rejected: a `skills/` folder copied into wip too, one more copy.
- **What differs goes to `CLAUDE.md`, not to a second file next to the skill** (2026-12-09): `CLAUDE.md` is always
  loaded, already holds each repository's rules (wip already lists its scopes there), and a per-repository file would
  need its own copy rules.
- **The check fails on a difference, unlike the pin check of decision 0003**, which only prints a notice: a copy that
  differs from its own pinned submodule is always an edit in the wrong place, never wip moving ahead.
- **One `spec` skill for the suite; `hermes-spec` and `kairos-spec` go** (2026-12-09, owner's choice). Rejected: thin
  local skills on top of a shared core, two layers to read for one workflow, when `CLAUDE.md` already holds each
  repository's rules.
- **The template is a file of the skill, its only source** (2026-12-09, owner's choice): HERMES `docs/spec/README.md`
  points to it instead of holding its own copy. Rejected: keeping the template in HERMES, which would make a tool the
  source of a suite rule.
- **Approval before code for every new spec, in the three repositories** (2026-12-09, owner's choice): the HERMES rule,
  which `kairos-spec` did not state.
- **Each test cites its requirement, for specs in the common format** (2026-12-09, owner's choice): older Kairos specs
  have no requirement IDs to cite; their tests start citing when the spec is rewritten.
- **"<the tool>" in the requirement pattern** (2026-12-09): the template names no tool, like the skill (R11).

- **The suite rules are a file each `CLAUDE.md` imports, not a skill** (2026-12-09, owner's choice): a skill loads only
  when it matches a task, and these rules must always be in context. Rejected: importing `wip/.claude/suite.md`
  straight from the submodule, which cloud sessions leave empty.
- **One tool for every shared Claude Code file, renamed `sync_claude.py`** (2026-12-09, owner's choice), while wip was
  its only user. Rejected: a second tool for one file.
- **One `monte-carlo` skill in English; `hermes-monte-carlo` and `kairos-monte-carlo` go** (2026-12-14,
  [#11](https://github.com/SKOHscripts/wip/issues/11)): the method is the same. What was local (file paths, the
  structure of each engine, budgets, the design charter, the reference implementation of the rewrite) stays in each
  tool's forecasting spec and `CLAUDE.md`.
- **A repository's `CLAUDE.md` wins over the suite rules** (2026-12-09, owner's choice): wip pushes to `main` where the
  suite rules ask for pull requests.
- **Pull-request details stay in each repository** (2026-12-09, owner's choice): description sections, drafts and
  templates differ until the common templates ([#9](https://github.com/SKOHscripts/wip/issues/9)); the suite rules
  keep only "every change through a pull request, in English".

- **Suggestions are a suite rule, not a skill** (2026-12-26, owner's request): every model must have them in mind in
  every session, and a skill loads only when it matches a task. Three at most, with a figure, because a list of ideas in
  every answer would soon be skipped.

### Open questions

- None.

### Impacts on the tools

Reported in the issues of the tools, which adopt the skills and the suite rules. In both: copy `.claude/suite.md`,
import it at the top of `CLAUDE.md` with `@.claude/suite.md`, and remove from `CLAUDE.md` what the suite rules already
say, keeping the tool's own rules and its exceptions. Kairos keeps its own rules in French.


- **HERMES** (SKOHscripts/hermes#34): add the `wip` submodule, replace `.claude/skills/commit/` by the copy, list the
  commit scopes and the checks before pushing in `CLAUDE.md`, run `sync_claude.py --check` in CI
  (`docs/spec/continuous-integration.md`). For `spec`: replace `hermes-spec` by the copy, point the "Template" section of `docs/spec/README.md` to
  `.claude/skills/spec/template.md`, and list in `CLAUDE.md` the code map command, the test paths and the test
  citation forms (`/** sync R3: … */` in Kotlin, `"""code-map R3: …"""` in Python).
- **Kairos** (SKOHscripts/Kairos#312): the same, with the changelog rules of its `CLAUDE.md` (types and sections of
  Release Please) kept there, and the check in its CI workflow. For `spec`: replace `kairos-spec` by the copy, and keep
  in `CLAUDE.md` what it held of its own (the site and feature catalogue rules, `kairos-ecran` for screens), plus the
  older French specs and the test citation form for rewritten ones.
