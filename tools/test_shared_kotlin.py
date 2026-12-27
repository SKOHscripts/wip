"""Tests of the shared Kotlin build's configuration (docs/spec/shared-kotlin.md). The Kotlin code itself is tested by
Gradle, in kotlin/."""
import contextlib
import io
import re
import tempfile
import tomllib
import unittest
from pathlib import Path

import versions

ROOT = Path(__file__).resolve().parent.parent
KOTLIN = ROOT / "kotlin"


class SharedKotlinTest(unittest.TestCase):
    def test_wip_checks_build_the_kotlin_modules(self):
        """shared-kotlin R2: wip's checks, which "wip release" calls, have a job that builds and tests kotlin/ with
        Java 21 and Android platform 37."""
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        job = workflow[workflow.index("\n  kotlin:"):]
        self.assertIn("working-directory: kotlin", job)
        self.assertIn('java-version: "21"', job)
        self.assertIn("platforms;android-37.0", job)
        self.assertIn("./gradlew --no-daemon build", job)
        release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("uses: ./.github/workflows/checks.yml", release)

    def test_versions_are_the_ones_of_kairos(self):
        """shared-kotlin R4: only the entries the modules use, at the values read in Kairos on 2026-12-17, 2026-12-18 and
        2026-12-27 (catalog keys, wrapper, Java and SDK levels). An upgrade changes them here with the build (decision
        0006, point 2)."""
        catalog = tomllib.loads((KOTLIN / "gradle" / "libs.versions.toml").read_text(encoding="utf-8"))
        self.assertEqual({"kotlin": "2.4.20", "agp": "9.4.1", "datetime": "0.8.0", "serialization": "1.11.0"},
                         catalog["versions"])
        self.assertEqual({"kotlin-multiplatform", "android-kmp-library"}, set(catalog["plugins"]))
        self.assertEqual({name: {"module": f"org.jetbrains.kotlinx:{name}", "version": {"ref": version}}
                          for name, version in (("kotlinx-datetime", "datetime"),
                                                ("kotlinx-serialization-json", "serialization"))}, catalog["libraries"])
        wrapper = (KOTLIN / "gradle" / "wrapper" / "gradle-wrapper.properties").read_text(encoding="utf-8")
        self.assertIn("gradle-9.8.0-bin.zip", wrapper)
        for module in (p.parent for p in KOTLIN.glob("*/build.gradle.kts")):
            script = (module / "build.gradle.kts").read_text(encoding="utf-8")
            with self.subTest(module=module.name):
                self.assertIn("jvmToolchain(21)", script)
                self.assertIn("compileSdk = 37", script)
                self.assertIn("minSdk = 26", script)

    def test_repositories_are_the_ones_f_droid_accepts(self):
        """shared-kotlin R5: plugins and dependencies come from Google's Maven repository, Maven Central and the
        Gradle plugin portal only."""
        settings = (KOTLIN / "settings.gradle.kts").read_text(encoding="utf-8")
        blocks = re.findall(r"repositories \{([^}]*)\}", settings)
        self.assertEqual(2, len(blocks))
        declared = {line.strip() for block in blocks for line in block.splitlines() if line.strip()}
        self.assertEqual({"google()", "mavenCentral()", "gradlePluginPortal()"}, declared)
        for script in [KOTLIN / "build.gradle.kts", *KOTLIN.glob("*/build.gradle.kts")]:
            self.assertNotIn("repositories", script.read_text(encoding="utf-8"), script)

    def test_modules_follow_the_layout(self):
        """shared-kotlin R6: each module is included, has its namespace and its code in the package
        com.skohscripts.wip.<module>, and a spec that cites its build script."""
        settings = (KOTLIN / "settings.gradle.kts").read_text(encoding="utf-8")
        specs = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs" / "spec").glob("*.md"))
        modules = [p.parent.name for p in KOTLIN.glob("*/build.gradle.kts")]
        self.assertTrue(modules)
        for module in modules:
            with self.subTest(module=module):
                self.assertIn(f'include(":{module}")', settings)
                script = (KOTLIN / module / "build.gradle.kts").read_text(encoding="utf-8")
                self.assertIn(f'namespace = "com.skohscripts.wip.{module}"', script)
                self.assertIn(f"`kotlin/{module}/build.gradle.kts`", specs)
                sources = list((KOTLIN / module / "src").glob("*/kotlin/**/*.kt"))
                self.assertTrue(sources)
                for kt in sources:
                    self.assertIn(f"/kotlin/com/skohscripts/wip/{module}/", kt.as_posix())
                    self.assertIn(f"package com.skohscripts.wip.{module}\n", kt.read_text(encoding="utf-8"))

    def test_a_tool_checks_its_versions_against_the_shared_build(self):
        """shared-kotlin R7: a tool whose catalog and wrapper agree with the shared build passes; a missing key,
        another value, another Gradle and a missing file are each named."""
        with tempfile.TemporaryDirectory() as folder:
            tool, shared = Path(folder) / "tool", Path(folder) / "shared"
            for root, kotlin, gradle in ((shared, "2.4.20", "9.8.0"), (tool, "2.4.20", "9.8.0")):
                (root / "gradle" / "wrapper").mkdir(parents=True)
                (root / "gradle" / "libs.versions.toml").write_text(
                    f'[versions]\nkotlin = "{kotlin}"\ndatetime = "0.8.0"\n', encoding="utf-8")
                (root / "gradle" / "wrapper" / "gradle-wrapper.properties").write_text(
                    f"distributionUrl=https\\://services.gradle.org/distributions/gradle-{gradle}-bin.zip\n",
                    encoding="utf-8")
            self.assertEqual(versions.shared_build_problems(tool, shared), [])
            # A tool may hold more versions than the shared build uses.
            (tool / "gradle" / "libs.versions.toml").write_text(
                '[versions]\nkotlin = "2.5.0"\ncompose = "1.0.0"\n', encoding="utf-8")
            (tool / "gradle" / "wrapper" / "gradle-wrapper.properties").write_text(
                "distributionUrl=https\\://services.gradle.org/distributions/gradle-9.9.0-bin.zip\n", encoding="utf-8")
            problems = versions.shared_build_problems(tool, shared)
            self.assertEqual(3, len(problems))
            self.assertIn("kotlin is 2.5.0, the shared build has 2.4.20", problems[0])
            self.assertIn("datetime is missing, the shared build has 0.8.0", problems[1])
            self.assertIn("gradle-9.9.0-bin.zip, the shared build has", problems[2])
            (tool / "gradle" / "libs.versions.toml").unlink()
            self.assertEqual([f"versions: {tool / 'gradle' / 'libs.versions.toml'}: missing"],
                             versions.shared_build_problems(tool, shared))
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(1, versions.main(["shared-build", "--gradle", str(tool)]))
        # The shared build agrees with itself: the command, as a tool's CI runs it.
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, versions.main(["shared-build", "--gradle", str(KOTLIN)]))


if __name__ == "__main__":
    unittest.main()
