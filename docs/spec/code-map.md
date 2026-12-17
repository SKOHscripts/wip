# Code map

_Role: describe how the code of a repository of the suite is organised (packages, modules, declarations, imports, and
the specs that cite them) from a single source, and check that specs only describe code that exists. One generator
for wip, HERMES and Kairos, configured per repository. Files covered: `tools/make_code_map.py`,
`.github/workflows/checks.yml`, `CLAUDE.md` (§ Workflow). Tests: `tools/test_make_code_map.py`._

Status: implemented on 2026-12-14. Ticket: [#17](https://github.com/SKOHscripts/wip/issues/17). Merged from the HERMES
generator (Python and Kotlin, `--check`, its page rendered by the HERMES documentation site) and the Kairos generator
(Kotlin, one box per package, a standalone `--html` page with `--stamp` and `--web`), which came from the same origin
and had diverged.

## 1. Business need

### Problem and goal

- **Coding agents and contributors working in a clone**, whatever tool they use, must locate a feature without reading
  dozens of files. They need a short, always-correct summary: for each module, what it declares, what it imports, and
  which spec describes it.
- **Contributors** want to see how a repository is organised at a glance, without cloning it, on a public page that
  stays up to date.
- **Bijectivity** between specs and code must not rely on memory alone. A machine catches the direction it can: a spec
  that cites a file, a function or a test that does not exist.
- **One generator**: HERMES and Kairos each kept a copy, and the copies drifted (one read Python and checked
  citations, the other drew packages and wrote its own page). A fix made in one was lost to the other.

### Users and roles

Contributors and coding agents read the index and the page; CI runs the check and publishes the page; each repository
configures the generator. Nobody needs a permission.

### Requirements

- **R1.** When `python3 <wip>/tools/make_code_map.py --index [filter]` runs from a repository's root, the generator
  writes Markdown to standard output, one section per package, for the Python and the Kotlin sources. Each module line
  gives its path, line count, public top-level declarations, project imports, and the specs that cite it, or
  "no spec". The filter keeps the modules whose dotted name or path contains it.
- **R2.** A spec cites a source file with a backticked token ending in `.py`, `.kt` or `.kts`: a full path, a path
  tail, or a bare file name. A path abbreviated with "..." or "…" is read from after the last ellipsis. A `::name`
  suffix points to a declaration of the file: a top-level function, class or assigned name, a class member as
  `Class.method`, `Class::method` or `method` alone; in Kotlin, any declaration, nested ones included. A glob such as
  `test_*.py` or a bare extension is not a citation. A module is linked to every spec that cites it.
- **R3.** When `--check` runs, the generator exits with status 1 if an implemented spec cites a `.py`, `.kt` or `.kts`
  file that matches no file of the repository, or a `::name` that the matched files do not declare. It lists each
  error. A spec whose status line starts with "Status:" and says "not implemented" is skipped. Production modules that
  no spec cites are listed as warnings and do not fail the run.
- **R4.** The generator models the code map as a graph and a list. In a "file" graph, one column per package, one box
  per module, one curve per import, and a list that shows each module's file, declarations, imports and specs. In a
  "package" graph, one column per source directory, in the order the repository gives, one box per package, a curve
  when a file of one package imports a file of another, and a list that shows each package's column, dependencies,
  specs, and each of its files with its declarations and specs. Files and specs link to GitHub at the mapped commit
  (or `main` without one), unless a documentation site gives its own links.
- **R5.** For the same code, the graph, the list and the index are identical byte for byte.
- **R6.** A repository configures the generator in `code-map.json` at its root: its GitHub URL, its source
  directories, its spec folder, a Kotlin package prefix left out of names, the kind of graph and its page template.
  Every setting is optional; without the file, the whole repository is read, specs are in `docs/spec`, and the graph
  is a "file" graph. The `wip` directory at the top of a source directory, where a tool pins the suite, is never
  read; a `wip` folder deeper down, such as the package folder of a shared module, is read.
- **R7.** When `--html FILE` runs, the generator fills the repository's template with the graph, the list, the commit
  given by `--stamp` and the links between nodes for the page's script, and writes the page. The template holds
  everything else (menu, style, script) and may keep placeholders of its own for the repository's publishing to fill.
  Without a template in `code-map.json`, the command exits with 2 and says so.
- **R8.** wip's CI runs the check on wip's own code and specs.

### Business rules and data

- `code-map.json` keys: `repo` (for example `https://github.com/SKOHscripts/Kairos`), `src` (directories relative to
  the root, default `["."]`), `specs` (default `docs/spec`), `strip` (for example `com.skohscripts.kairos.`), `graph`
  (`file` or `package`), `template` (path relative to the root). `--src` overrides `src`. The documentation site
  takes the repository's URL from `repo` too (`docs-site.md` R18).
- Production module: any `.py` or `.kt` file in a source directory. Excluded: files named conftest.py, test_*.py or
  *_test.py, anything under a `tests` directory, Kotlin files in a test source set (a directory named `test` or ending
  in `Test`, such as `commonTest`), and the directories `.git`, `.venv`, `venv`, `__pycache__`, `node_modules`,
  `build`, `dist`, `_site`, `.gradle`, `.kotlin`, `.idea`, and `wip` at the top of a source directory. Gradle scripts
  (`.kts`) are not modules, but they can be cited.
- Python public declaration: a top-level `class`, `def` or `async def` whose name does not start with `_`.
- Kotlin module: one per file, named after its package (without the `strip` prefix) and file name
  (`core.stats.Stats`). When two source sets hold the same file (`expect` and `actual`), each name ends with
  `@<source set>`.
- Kotlin declaration: a top-level `class`, `interface`, `object`, `fun`, `val`, `var` or `typealias` that is not
  `private`, shown with its `data`, `sealed`, `enum`, `abstract` or `value` modifier.
- Kotlin project import: `import a.b.C` (or `a.b.C.member`) points to the files of the longest project package `a.b`
  that declare `C`; `import a.b.*` points to every file of `a.b`. An import of generated code (resources, build
  constants) points to nothing: no project file declares it.
- Python project import: an `import` or `from … import` anywhere in the module, including inside functions, that
  resolves to another project module. Relative imports are resolved against the module's package. `from pkg import
  name` points to the module `pkg.name` if it exists, otherwise to `pkg`. A script's own directory is on its import
  path, so a bare `import check_labels` in `tools/apply_labels.py` points to its sibling `tools.check_labels`.
- A package's `__init__` file without declarations only re-exports, so it never raises the "no spec" warning.
- Page placeholders: `@@SVG@@`, `@@LIST@@`, `@@STAMP@@` (`Commit <12 characters>.` or nothing) and `@@DATA@@` (JSON
  `{"modules": [{"id", "imports"}]}`, with `</` escaped).

### Errors and edge cases

- An empty source tree gives an empty index, an empty graph and a passing check.
- A Python file that does not parse makes the generator fail with Python's `SyntaxError`: CI must not publish a map
  of broken code.
- A source directory that does not exist is skipped, so the map works before the code is written.
- `--html` without a template: exit 2, `make_code_map: --html needs a "template" in <root>/code-map.json`.

### Non-functional requirements

- Standard library only, Python ≥ 3.11. Kairos (55 packages, several hundred files) is mapped in well under a second.
- No network: it reads the checkout it runs in.

### Success criteria

- R1: modules, declarations, filter and "no spec"
  (`tools/test_make_code_map.py::CodeMapTest::test_reads_modules_and_public_declarations`,
  `tools/test_make_code_map.py::CodeMapTest::test_index_filter_and_unlinked_modules`); imports resolve, external ones
  are ignored (`tools/test_make_code_map.py::CodeMapTest::test_relative_absolute_and_nested_imports_resolve`); Kotlin
  packages, declarations, imports and spec links
  (`tools/test_make_code_map.py::KotlinTest::test_reads_kotlin_declarations_and_imports`).
- R2: full path, abbreviated path and bare name link files to specs
  (`tools/test_make_code_map.py::CodeMapTest::test_links_files_to_specs`); `::Class::method`, a method alone and a
  module constant (`tools/test_make_code_map.py::SuiteTest::test_pytest_style_citation`).
- R3: a consistent tree passes, dead references are reported, unimplemented specs are skipped, and the exit code
  follows (`tools/test_make_code_map.py::CodeMapTest::test_check_passes_on_a_consistent_tree`,
  `tools/test_make_code_map.py::CodeMapTest::test_check_reports_code_the_spec_describes_but_does_not_exist`,
  `tools/test_make_code_map.py::CodeMapTest::test_check_skips_specs_not_implemented_yet`,
  `tools/test_make_code_map.py::CodeMapTest::test_main_check_exit_code`,
  `tools/test_make_code_map.py::KotlinTest::test_check_kotlin_citations`).
- R4: one curve per import, links at the mapped commit or set by the caller
  (`tools/test_make_code_map.py::CodeMapTest::test_graph_and_list`); a "package" graph
  (`tools/test_make_code_map.py::SuiteTest::test_package_graph`).
- R5: same input, same graph and list (`tools/test_make_code_map.py::CodeMapTest::test_output_is_deterministic`).
- R6: the configuration and its defaults, the `wip` directory skipped at the top only
  (`tools/test_make_code_map.py::SuiteTest::test_config_sets_sources_specs_and_prefix`).
- R7: the template filled, its own placeholders kept, exit 2 without it
  (`tools/test_make_code_map.py::SuiteTest::test_html_page_from_the_template`).
- R8: the "wip checks" workflow is green on `main` (checked on GitHub, not by a unit test).
- Parity, checked on 2026-12-14 on the HERMES and Kairos checkouts before their copies were removed: HERMES index and
  check identical byte for byte; Kairos packages, files, declarations and spec links identical, with 17 dependency
  lines fewer, each one an import of generated code that the old generator matched by package prefix.

### Out of scope / deferred

- A call graph between functions: unstable from one commit to the next and hard to read. Modules are enough.
- An index file committed to a repository: it would go stale between commits; generating it on demand is always
  correct.
- Failing on modules without a spec: deferred to a traceability check (SKOHscripts/hermes#26), see § Decisions.
- The documentation site: its own generator ([docs-site spec](docs-site.md)) renders the page in the site from
  `data`, `svg` and `module_list`.
- Running `--check` in Kairos: its older French specs cite files loosely; it starts when they are rewritten
  (decision 0004).

## 2. Technical solution

### Design

`tools/make_code_map.py` works in four passes:

1. `load_config` reads `code-map.json` over `DEFAULTS`. `read_sources` walks the source directories (`source_files`,
   `is_test`). `read_python` parses each Python file with `ast`: `declarations` keeps the public top-level
   declarations, and `raw_imports` collects `(name, fallback)` pairs, resolved to the longest known module that
   prefixes them. `read_kotlin_sources` reads each Kotlin file line by line (`read_kotlin`, regular expressions
   `KT_PACKAGE_RE`, `KT_IMPORT_RE`, `KT_DECL_RE`), removes the `strip` prefix from packages and imports alike, and
   resolves imports through the declarations of each package. Each module keeps the source directory it was found
   under (`Module.top`).
2. `read_specs` reads `<specs>/*.md`: the title (the first `# ` line), the tokens (`spec_tokens`, regular expression
   `SPEC_TOKEN_RE`, `::A::b` read as `A.b`), and whether the spec is implemented (`NOT_IMPLEMENTED_RE`).
3. `link_specs` links modules to specs with `matches`. That function also serves `check`, so the index and the check
   agree on what a citation is.
4. Outputs: `index` (Markdown), `check` (errors and warnings, using `names_in` for `::name`: `top_level_names` in
   Python, `kotlin_names` in Kotlin), `data` (the model: file nodes, or package nodes grouped by `column` of their
   source directory), `svg` (the graph, laid out in Python), `module_list` or `package_list` (the list, links from
   `_hrefs` unless the caller gives its own) and `page` (the template filled).

### Data model and migrations

The JSON model (`--json`): `stamp`, `repo`, `spec_dir`, `graph`, `specs` (file → title), `packages` (the columns, in
order) and `modules` (the nodes: `id`, `label`, `package` (its column), `lines`, `decls`, `imports`, `specs`, plus
`path` for a file node or `files` for a package node). HERMES's documentation site reads `modules[].id` and
`modules[].imports`, unchanged from its own generator.

### Interfaces

| Option | Effect |
|--------|--------|
| `--root DIR` | Repository root (default: the current directory). |
| `--src DIR…` | Source directories relative to the root (default: `src` of `code-map.json`). |
| `--index [FILTER]` | Markdown index on standard output. |
| `--check` | Bijectivity check: errors and warnings on standard error, exit 1 on error. |
| `--json FILE` | Writes the model (sorted keys). |
| `--html FILE` | Writes the page from the template; exit 2 without one. |
| `--stamp TEXT` | Commit recorded in the model, shown on the page and used in its links. |

Python interface for a documentation site: `build`, `load_config`, `CONFIG`, `data`, `svg`,
`module_list(model, spec_href, file_href)`, `names_in`, `matches`, `source_files`, `NOT_IMPLEMENTED_RE`.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `tools/make_code_map.py::read_sources`, `tools/make_code_map.py::read_python`, `tools/make_code_map.py::raw_imports`, `tools/make_code_map.py::read_kotlin_sources`, `tools/make_code_map.py::read_kotlin`, `tools/make_code_map.py::index` | `tools/test_make_code_map.py::CodeMapTest::test_index_filter_and_unlinked_modules`, `tools/test_make_code_map.py::KotlinTest::test_reads_kotlin_declarations_and_imports` |
| R2 | `tools/make_code_map.py::spec_tokens`, `tools/make_code_map.py::matches`, `tools/make_code_map.py::link_specs`, `tools/make_code_map.py::top_level_names` | `tools/test_make_code_map.py::CodeMapTest::test_links_files_to_specs`, `tools/test_make_code_map.py::SuiteTest::test_pytest_style_citation` |
| R3 | `tools/make_code_map.py::check`, `tools/make_code_map.py::names_in`, `tools/make_code_map.py::kotlin_names`, `tools/make_code_map.py::main` | `tools/test_make_code_map.py::CodeMapTest::test_main_check_exit_code`, `tools/test_make_code_map.py::KotlinTest::test_check_kotlin_citations` |
| R4 | `tools/make_code_map.py::data`, `tools/make_code_map.py::column`, `tools/make_code_map.py::svg`, `tools/make_code_map.py::module_list`, `tools/make_code_map.py::package_list`, `tools/make_code_map.py::_hrefs` | `tools/test_make_code_map.py::CodeMapTest::test_graph_and_list`, `tools/test_make_code_map.py::SuiteTest::test_package_graph` |
| R5 | `tools/make_code_map.py::build` (everything sorted) | `tools/test_make_code_map.py::CodeMapTest::test_output_is_deterministic` |
| R6 | `tools/make_code_map.py::load_config`, `tools/make_code_map.py::DEFAULTS`, `tools/make_code_map.py::SKIP_DIRS`, `tools/make_code_map.py::SUBMODULE`, `tools/make_code_map.py::source_files` | `tools/test_make_code_map.py::SuiteTest::test_config_sets_sources_specs_and_prefix` |
| R7 | `tools/make_code_map.py::page`, `tools/make_code_map.py::main` | `tools/test_make_code_map.py::SuiteTest::test_html_page_from_the_template` |
| R8 | `.github/workflows/checks.yml` | the workflow run |

### Decisions and pitfalls

- **In-house generator rather than a plugin** (decided for Kairos on 2026-11-15, kept for the suite). A page that
  updates itself must be produced by CI, without any assistant. The same script also produces the local index, so
  there is one source.
- **The HERMES generator is the base** (2026-12-14): it already read Python and Kotlin and checked citations. Kairos
  brought the "package" graph, the package list and the standalone page.
- **One option for the grain of the graph** (2026-12-14): a repository of a few dozen modules reads well with one box
  per file (HERMES); one of several hundred files needs one box per package, in its Gradle modules (Kairos). Both are
  built from the same file-level model.
- **The page's chrome stays in each repository** (2026-12-14): menu, fonts, colours and the page's script are in its
  template. wip holds no tool's identity; a placeholder of the repository (Kairos `@@WEB@@`) passes through untouched.
- **Configuration in a file at the repository's root**, not in options (2026-12-14): contributors and agents run
  `--index` often, and the publishing workflow and the local command must read the same settings.
- **The whole repository by default, `wip` skipped** (2026-12-14): HERMES needs no source list (its Gradle modules are
  found as they appear), and the submodule's code belongs to wip's own map. Only the top `wip` folder is skipped
  (2026-12-17, #23): the package folder `com/skohscripts/wip/` of the shared Kotlin modules was skipped too, and wip's
  own map lost them.
- **Imports resolve to declarations, not package prefixes** (2026-12-14): the old Kairos generator linked an import of
  generated code (`ui.generated.resources.Res`, `core.KairosBuild`) to the package of the same prefix, a dependency
  that does not exist in the sources.
- **Links at the mapped commit** (2026-12-14): a page published from a commit links to the files as they were; the
  old generators linked to `main`.
- **Kotlin read with regular expressions** (2026-12-04): Python has no Kotlin parser, and the Kotlin PSI would need a
  JVM for a few dozen lines of work. Limits, accepted: a declaration starts on one line (annotations on the same line
  are skipped), and a nested declaration is told apart by its indentation.
- **`ast` rather than regular expressions for Python** (2026-11-25): Python ships a parser, so declarations and
  imports are exact.
- **A method may be cited alone** (2026-12-14), in Python as in Kotlin: wip's specs cite tests as
  `tools/test_make_gantt.py::test_render_markdown` and as
  `tools/test_sync_claude.py::SyncClaudeTest::test_copy_is_identical`.
- **`from pkg import name` resolution**: without the `(name, fallback)` pair, `from . import redmine` would count both
  `app.clients` and `app.clients.redmine` as dependencies.
- **"No spec" is a warning, not an error** (2026-11-25, kept): coverage gaps become errors in a traceability check,
  domain by domain (SKOHscripts/hermes#26). The `shortcut:` comment in `main` marks it.
- **Only `.py`, `.kt` and `.kts` citations are checked**: workflow, template and configuration files are cited too, but
  stay unchecked until a spec cites one by mistake.
- **The page embeds only the links between nodes as JSON**: files, declarations and specs are already in the HTML.
- **Edges inside a column** are arcs on its right, bounded by the gap between two columns so they never cross the
  next one.

### Open questions

None.

### Impacts on existing specs

- HERMES `docs/spec/code-map.md` and Kairos `docs/spec/carte-du-code.md` point to this spec for the generator and keep
  what is their own (the command in `CLAUDE.md`, the site page, the template) (SKOHscripts/hermes#35,
  SKOHscripts/Kairos#313).
