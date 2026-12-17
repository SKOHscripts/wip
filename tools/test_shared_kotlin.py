"""Tests of the shared Kotlin build's configuration (docs/spec/shared-kotlin.md). The Kotlin code itself is tested by
Gradle, in kotlin/."""
import re
import tomllib
import unittest
from pathlib import Path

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
        """shared-kotlin R4: only the entries the modules use, at the values read in Kairos on 2026-12-17 and
        2026-12-18 (catalog keys, wrapper, Java and SDK levels). An upgrade changes them here with the build (decision
        0006, point 2)."""
        catalog = tomllib.loads((KOTLIN / "gradle" / "libs.versions.toml").read_text(encoding="utf-8"))
        self.assertEqual({"kotlin": "2.4.20", "agp": "9.4.1", "datetime": "0.8.0"}, catalog["versions"])
        self.assertEqual({"kotlin-multiplatform", "android-kmp-library"}, set(catalog["plugins"]))
        self.assertEqual({"kotlinx-datetime": {"module": "org.jetbrains.kotlinx:kotlinx-datetime",
                                               "version": {"ref": "datetime"}}}, catalog["libraries"])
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


if __name__ == "__main__":
    unittest.main()
