"""Tests of the code map (docs/spec/code-map.md): python3 -m unittest discover -s tools -p 'test_*.py'."""
import contextlib
import io
import json
import pathlib
import tempfile
import unittest

import make_code_map as cm


class CodeMapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.write("app/__init__.py", "")
        self.write("app/models.py", """class Task:
    def total(self):
        return 0


def _hidden():
    pass


async def fetch():
    pass
""")
        self.write("app/config.py", "def get_settings():\n    return {}\n")
        self.write("app/clients/__init__.py", "from .gitlab import GitLabClient\n")
        self.write("app/clients/gitlab.py", """import httpx

from ..models import Task
from . import redmine


class GitLabClient:
    def update(self):
        from app.config import get_settings  # function-level import still counts
        return get_settings()
""")
        self.write("app/clients/redmine.py", "class RedmineClient:\n    pass\n")
        # Tests are not production modules, but specs may cite them.
        self.write("tests/test_models.py", "def test_task():\n    pass\n")
        self.write(".venv/lib/site.py", "x = 1\n")
        self.write("docs/spec/sync.md", "# Sync\n\nStatus: implemented.\n\nFiles: `app/clients/gitlab.py`, "
                   "`app/.../clients/redmine.py`. Tests: `tests/test_models.py::test_task`.\n")
        self.write("docs/spec/models.md", "# Models\n\nThe model lives in `models.py` (`models.py::Task.total`). "
                   "Globs and extensions are not citations: `test_*.py`, `.py`.\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def modules(self):
        return {m.name: m for m in cm.build(self.root)[0]}

    def test_reads_modules_and_public_declarations(self):
        """code-map R1: modules, public declarations, line counts and packages; tests and .venv are skipped."""
        modules = self.modules()
        self.assertEqual(["app", "app.clients", "app.clients.gitlab", "app.clients.redmine", "app.config", "app.models"],
                         sorted(modules))  # neither tests/ nor .venv/
        self.assertEqual(["class Task", "async def fetch"], modules["app.models"].decls)  # _hidden is private
        self.assertEqual(11, modules["app.models"].lines)
        self.assertEqual("app.clients", modules["app.clients.gitlab"].package)
        self.assertEqual("app.clients", modules["app.clients"].package)  # a package's __init__ sits in its own column

    def test_relative_absolute_and_nested_imports_resolve(self):
        """code-map R1: relative, absolute, function-level and sibling-script imports resolve; external ones are
        ignored."""
        modules = self.modules()
        # `from ..models`, `from . import redmine`, the function-level `from app.config`; httpx is external.
        self.assertEqual(["app.clients.redmine", "app.config", "app.models"], modules["app.clients.gitlab"].imports)
        self.assertEqual(["app.clients.gitlab"], modules["app.clients"].imports)  # `from .gitlab` inside __init__
        self.assertEqual([], modules["app.models"].imports)
        self.write("tools/make_report.py", "import make_index\nimport json\n")
        self.write("tools/make_index.py", "X = 1\n")
        self.assertEqual(["tools.make_index"], self.modules()["tools.make_report"].imports)  # sibling script

    def test_links_files_to_specs(self):
        """code-map R2: a full path, an abbreviated path and a bare file name link a module to its spec."""
        modules = self.modules()
        self.assertEqual(["sync.md"], modules["app.clients.gitlab"].specs)
        self.assertEqual(["sync.md"], modules["app.clients.redmine"].specs)  # path abbreviated with "..."
        self.assertEqual(["models.md"], modules["app.models"].specs)  # bare file name
        self.assertEqual("Sync", cm.read_specs(self.root)["sync.md"]["title"])

    def test_index_filter_and_unlinked_modules(self):
        """code-map R1: the index filters on name or path and marks modules with no spec."""
        modules = cm.build(self.root)[0]
        text = cm.index(modules, "clients/")
        self.assertIn("## app.clients · 3 modules", text)
        self.assertNotIn("app/models.py", text)
        self.assertIn("imports app.clients.redmine, app.config, app.models · specs sync.md", text)
        whole = cm.index(modules)
        self.assertIn("(2 packages, 6 modules)", whole)
        self.assertIn("`app/config.py` (2) def get_settings · no spec", whole)

    def test_check_passes_on_a_consistent_tree(self):
        """code-map R3: a consistent tree has no error; an uncited module is a warning."""
        modules, specs = cm.build(self.root)
        errors, warnings = cm.check(self.root, modules, specs)
        self.assertEqual([], errors)
        self.assertIn("app/config.py: cited by no spec", warnings)

    def test_check_reports_code_the_spec_describes_but_does_not_exist(self):
        """code-map R3: a missing file or `::name` is an error."""
        self.write("docs/spec/ghost.md", "# Ghost\n\n`app/ghost.py`, `tests/test_models.py::test_gone`, "
                   "`models.py::Task.missing`.\n")
        errors = cm.check(self.root, *cm.build(self.root))[0]
        self.assertEqual([
            "docs/spec/ghost.md: `app/ghost.py` matches no file",
            "docs/spec/ghost.md: `tests/test_models.py::test_gone` not found in tests/test_models.py",
            "docs/spec/ghost.md: `models.py::Task.missing` not found in app/models.py",
        ], errors)

    def test_check_skips_specs_not_implemented_yet(self):
        """code-map R3: a spec not implemented yet is not checked."""
        self.write("docs/spec/next.md", "# Next\n\nStatus: specified on 2026-11-25, not implemented.\n\n`app/next.py`.\n")
        self.assertEqual([], cm.check(self.root, *cm.build(self.root))[0])

    def test_main_check_exit_code(self):
        """code-map R3: --check exits 1 on an error, 0 otherwise."""
        self.assertEqual(0, cm.main(["--root", str(self.root), "--check"]))
        self.write("docs/spec/ghost.md", "# Ghost\n\n`app/ghost.py`.\n")
        self.assertEqual(1, cm.main(["--root", str(self.root), "--check"]))

    def test_output_is_deterministic(self):
        """code-map R5: the same code gives the same graph and list, byte for byte."""
        model = cm.data(*cm.build(self.root), None)
        again = cm.data(*cm.build(self.root), None)
        self.assertEqual((cm.svg(model), cm.module_list(model)), (cm.svg(again), cm.module_list(again)))

    def test_graph_and_list(self):
        """code-map R4: one curve per import, and the list links each module to its file and its specs."""
        model = cm.data(*cm.build(self.root), None)
        self.assertIn('data-from="app.clients.gitlab" data-to="app.models"', cm.svg(model))
        self.assertIn("/blob/main/docs/spec/sync.md", cm.module_list(model))
        self.write(cm.CONFIG, '{"repo": "https://github.com/o/r"}')
        stamped = cm.data(*cm.build(self.root), "abc123", cm.load_config(self.root))
        self.assertIn("https://github.com/o/r/blob/abc123/docs/spec/sync.md", cm.module_list(stamped))
        site = cm.module_list(model, spec_href=lambda s: f"../spec/{s[:-3]}/", file_href=lambda p: f"src:{p}")
        self.assertIn('<a href="../spec/sync/">Sync</a>', site)
        self.assertIn('<a href="src:app/clients/gitlab.py">', site)


class KotlinTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.write("core/build.gradle.kts", "plugins { kotlin(\"multiplatform\") }\n")
        self.write("core/src/commonMain/kotlin/org/hermes/core/Sync.kt", """package org.hermes.core

import org.hermes.core.model.Task
import org.hermes.core.model.*
import kotlinx.datetime.LocalDate

/** The result of a sync. */
data class SyncResult(val count: Int)

private fun helper() = 1

@Suppress("unused") fun sync(tasks: List<Task>): SyncResult = SyncResult(tasks.size)

fun <T> List<T>.second(): T = this[1]

val VERSION = "1"
""")
        self.write("core/src/commonMain/kotlin/org/hermes/core/model/Task.kt", """package org.hermes.core.model

sealed interface Item

data class Task(val id: Int) : Item {
    fun total(): Int = 0
}

typealias Tasks = List<Task>

internal object Registry
""")
        self.write("core/src/commonMain/kotlin/org/hermes/core/Platform.kt",
                   "package org.hermes.core\n\nexpect fun platform(): String\n")
        self.write("core/src/jvmMain/kotlin/org/hermes/core/Platform.kt",
                   "package org.hermes.core\n\nactual fun platform(): String = \"jvm\"\n")
        self.write("core/src/commonTest/kotlin/org/hermes/core/SyncTest.kt", """package org.hermes.core

import kotlin.test.Test

class SyncTest {
    /** sync R1: counts the tasks. */
    @Test
    fun countsTasks() {}
}
""")
        self.write("docs/spec/sync.md", "# Sync\n\nStatus: implemented.\n\n`core/src/commonMain/kotlin/.../Sync.kt`, "
                   "`Task.kt::Task.total`, `core/build.gradle.kts`, `core/.../SyncTest.kt::SyncTest.countsTasks`, "
                   "`SyncTest.kt::countsTasks`.\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def test_reads_kotlin_declarations_and_imports(self):
        """code-map R1, R2: package, non-private top-level declarations and project imports of Kotlin files; test source
        sets are skipped and expect/actual files are told apart by their source set."""
        modules = {m.name: m for m in cm.build(self.root)[0]}
        self.assertEqual(["org.hermes.core.Platform@commonMain", "org.hermes.core.Platform@jvmMain",
                          "org.hermes.core.Sync", "org.hermes.core.model.Task"], sorted(modules))
        sync = modules["org.hermes.core.Sync"]
        self.assertEqual("org.hermes.core", sync.package)
        self.assertEqual(["data class SyncResult", "fun sync", "fun second", "val VERSION"], sync.decls)
        self.assertEqual(["org.hermes.core.model.Task"], sync.imports)  # kotlinx is external
        self.assertEqual(["sealed interface Item", "data class Task", "typealias Tasks", "object Registry"],
                         modules["org.hermes.core.model.Task"].decls)
        self.assertEqual(["sync.md"], sync.specs)

    def test_check_kotlin_citations(self):
        """code-map R3: `.kt` and `.kts` citations are checked like `.py` ones, members and test methods included."""
        self.assertEqual([], cm.check(self.root, *cm.build(self.root))[0])
        self.write("docs/spec/ghost.md", "# Ghost\n\n`core/.../Ghost.kt`, `Sync.kt::missing`, `Task.kt::Task.gone`.\n")
        self.assertEqual([
            "docs/spec/ghost.md: `Ghost.kt` matches no file",
            "docs/spec/ghost.md: `Sync.kt::missing` not found in core/src/commonMain/kotlin/org/hermes/core/Sync.kt",
            "docs/spec/ghost.md: `Task.kt::Task.gone` not found in core/src/commonMain/kotlin/org/hermes/core/model/Task.kt",
        ], cm.check(self.root, *cm.build(self.root))[0])
        self.assertEqual(8, cm.names_in(self.root / "core/src/commonTest/kotlin/org/hermes/core/SyncTest.kt")["countsTasks"])


class SuiteTest(unittest.TestCase):
    """What the generator gained in wip, to serve every repository of the suite."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.write("kmp/core/src/commonMain/kotlin/org/k/core/model/Model.kt",
                   "package org.k.core.model\n\ndata class Task(val id: Long)\n")
        self.write("kmp/core/src/commonMain/kotlin/org/k/core/stats/Stats.kt",
                   "package org.k.core.stats\n\nimport org.k.core.model.Task\nimport org.k.ui.generated.Res\n\n"
                   "fun total(t: Task) = 0\n")
        self.write("kmp/ui/src/commonMain/kotlin/org/k/ui/stats/StatsScreen.kt",
                   "package org.k.ui.stats\n\nimport org.k.core.stats.total\nimport org.k.core.model.Task\n\n"
                   "fun StatsScreen() = Unit\n")
        self.write("kmp/tools/make_x.py", "X = 1\n")  # outside "src": not read
        self.write("wip/tools/make_y.py", "Y = 1\n")  # the suite's submodule: never read
        self.write("docs/specs/stats.md", "# Stats\n\n`core/stats/Stats.kt`, `tools/test_x.py::XTest::test_y`.\n")
        self.write("tools/test_x.py", "class XTest:\n    def test_y(self):\n        pass\n")
        self.config = {"repo": "https://github.com/o/k", "src": ["kmp/ui", "kmp/core"], "specs": "docs/specs",
                       "strip": "org.k.", "graph": "package", "template": "page.html"}
        self.write(cm.CONFIG, json.dumps(self.config))
        self.write("page.html", "<nav>@@WEB@@</nav>@@SVG@@<main>@@LIST@@</main><p>@@STAMP@@</p>"
                                "<script>@@DATA@@</script>")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def test_config_sets_sources_specs_and_prefix(self):
        """code-map R6: code-map.json names the sources, the spec folder and the package prefix to leave out; the wip
        submodule is never read, but a deeper `wip` folder, a package of the shared modules, is."""
        modules, specs = cm.build(self.root)
        self.assertEqual(["core.model.Model", "core.stats.Stats", "ui.stats.StatsScreen"], [m.name for m in modules])
        self.assertEqual(["core.model.Model"], modules[1].imports)  # the generated Res is not project code
        self.assertEqual(["stats.md"], modules[1].specs)
        self.assertEqual({**cm.DEFAULTS, **self.config}, cm.load_config(self.root))
        self.assertEqual(cm.DEFAULTS, cm.load_config(self.root / "kmp"))  # no file: the defaults
        self.write("kotlin/h/src/commonMain/kotlin/com/skohscripts/wip/h/H.kt", "package com.skohscripts.wip.h\n")
        everything = [m.path for m in cm.build(self.root, ["."])[0]]
        self.assertNotIn("wip/tools/make_y.py", everything)
        self.assertIn("kotlin/h/src/commonMain/kotlin/com/skohscripts/wip/h/H.kt", everything)

    def test_pytest_style_citation(self):
        """code-map R3: `file.py::Class::method` is checked as `Class.method`; a method or a module constant may be
        cited alone."""
        self.assertEqual([("tools/test_x.py", "XTest.test_y")], cm.spec_tokens("`tools/test_x.py::XTest::test_y`"))
        config = cm.load_config(self.root)
        modules, specs = cm.build(self.root, config=config)
        self.assertEqual([], cm.check(self.root, modules, specs, config["specs"])[0])
        self.assertEqual(1, cm.names_in(self.root / "tools/test_x.py")["XTest"])
        self.assertEqual(2, cm.names_in(self.root / "tools/test_x.py")["test_y"])  # a method cited alone
        self.write("tools/consts.py", "LIMIT = 3\n")
        self.assertEqual({"LIMIT": 1}, cm.names_in(self.root / "tools/consts.py"))  # a module constant
        self.write("docs/specs/ghost.md", "# Ghost\n\n`tools/test_x.py::XTest::test_gone`.\n")
        modules, specs = cm.build(self.root, config=config)
        self.assertEqual(["docs/specs/ghost.md: `tools/test_x.py::XTest.test_gone` not found in tools/test_x.py"],
                         cm.check(self.root, modules, specs, config["specs"])[0])

    def test_package_graph(self):
        """code-map R4: a "package" graph has one node per package, columns in the order of "src", and a package
        imports what its files import."""
        model = cm.data(*cm.build(self.root), None, cm.load_config(self.root))
        self.assertEqual(["ui", "core"], model["packages"])
        self.assertEqual(["ui:ui.stats", "core:core.model", "core:core.stats"], [m["id"] for m in model["modules"]])
        nodes = {m["id"]: m for m in model["modules"]}
        self.assertEqual(["core:core.model", "core:core.stats"], nodes["ui:ui.stats"]["imports"])
        self.assertEqual(["stats.md"], nodes["core:core.stats"]["specs"])
        self.assertEqual("kmp/core/src/commonMain/kotlin/org/k/core/stats/Stats.kt",
                         nodes["core:core.stats"]["files"][0]["path"])
        self.assertIn('aria-label="core.stats"', cm.svg(model))
        self.assertIn('data-from="ui:ui.stats" data-to="core:core.model"', cm.svg(model))

    def test_html_page_from_the_template(self):
        """code-map R7: --html fills the repository's template and leaves its own placeholders; without a template it
        exits with 2."""
        out = self.root / "site" / "code" / "index.html"
        self.assertEqual(0, cm.main(["--root", str(self.root), "--html", str(out), "--stamp", "abcdef1234567890"]))
        text = out.read_text(encoding="utf-8")
        self.assertIn("<nav>@@WEB@@</nav><svg", text)
        self.assertIn('<details class="pkg" id="core:core.stats"', text)
        self.assertIn("https://github.com/o/k/blob/abcdef1234567890/kmp/core/", text)
        self.assertIn("<p>Commit abcdef123456.</p>", text)
        self.assertIn('{"id": "ui:ui.stats", "imports": ["core:core.model", "core:core.stats"]}', text)
        self.write(cm.CONFIG, "{}")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2, cm.main(["--root", str(self.root), "--html", str(out)]))


if __name__ == "__main__":
    unittest.main()
