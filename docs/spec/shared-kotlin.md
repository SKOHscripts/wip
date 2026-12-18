# Shared Kotlin build

_Role: build, test and hand over to HERMES and Kairos the Kotlin Multiplatform modules they share, from one Gradle
build in wip ([decision 0006](../decisions/0006-shared-kotlin-build.md)). Files covered: `kotlin/settings.gradle.kts`,
`kotlin/build.gradle.kts`, `kotlin/gradle/libs.versions.toml`, `kotlin/gradle/wrapper/gradle-wrapper.properties`,
`kotlin/gradlew`, `kotlin/skeleton/build.gradle.kts`, `kotlin/skeleton/src/commonMain/kotlin/com/skohscripts/wip/skeleton/Skeleton.kt`,
`.github/workflows/checks.yml`, `.gitignore`. Tests:
`kotlin/skeleton/src/commonTest/kotlin/com/skohscripts/wip/skeleton/SkeletonTest.kt`, `tools/test_shared_kotlin.py`._

Status: implemented on 2026-12-17. Ticket: [#23](https://github.com/SKOHscripts/wip/issues/23).

## 1. Business need

### Problem and goal

HERMES and Kairos need the same Kotlin code: public holidays and working days
([#24](https://github.com/SKOHscripts/wip/issues/24)), then the exchange contract
([#25](https://github.com/SKOHscripts/wip/issues/25)). Kept in each tool, the two copies would drift, as the code map
generators did. Goal: one Gradle build in wip that compiles and tests the shared modules for every target the tools
ship, that a tool compiles as part of its own build from its `wip` submodule, and that never breaks Kairos's F-Droid
build. This spec covers the build and its CI; each shared module has its own spec.

### Users and roles

- **Contributors of wip**: write shared modules and run the build.
- **wip's CI**: builds and tests the shared build on every push, every pull request and before every wip release.
- **HERMES and Kairos**: include the build from their `wip` submodule and depend on its modules (their side of #24).
- **F-Droid**: rebuilds Kairos from source, submodule included.

### Requirements

- **R1.** When `./gradlew build` runs in `kotlin/`, every module compiles for the JVM, Android, wasmJs and linuxX64,
  and its common tests run on the JVM, the Android host, wasmJs (Node.js) and linuxX64. Any compile error or failed
  test fails the command.
- **R2.** On every push to `main`, every pull request, and when "wip release" runs, wip's checks run R1 in a job of
  their own, next to the documents' checks; a failure fails the checks, and so stops a release.
- **R3.** When a tool's Gradle settings include `wip/kotlin` as a build (`includeBuild`), a dependency on
  `com.skohscripts.wip:<module>` without a version resolves to that module of the included build, compiled from the
  sources at the tool's pin. Nothing is published to any repository.
- **R4.** The build takes its versions from Kairos (decision 0006, point 2): its catalog holds only the entries its
  modules use, under Kairos's keys and at Kairos's versions; its wrapper is Kairos's Gradle; its modules use Java 21
  and Kairos's `compileSdk` and `minSdk`.
- **R5.** The build resolves plugins and dependencies from Google's Maven repository and Maven Central only, and
  plugins also from the Gradle plugin portal: the repositories Kairos uses and F-Droid accepts.
- **R6.** A module lives in `kotlin/<module>/`, declares the four targets of R1, has its code in the package
  `com.skohscripts.wip.<module>` and the Gradle group `com.skohscripts.wip`, and has its own spec in `docs/spec/`.
  Until the first real module exists, the build holds one placeholder, `skeleton`, with one common declaration and one
  common test. It is not shared API: no tool depends on it, and #24 removes it.

### Business rules and data

- Versions on 2026-12-17, from Kairos at `aa9ffd6`: Kotlin `2.4.20`, Android Gradle plugin `9.4.1`, Gradle `9.8.0`,
  Java 21, `compileSdk` 37, `minSdk` 26.
- Catalog keys used today: `[versions]` `kotlin`, `agp`; `[plugins]` `kotlin-multiplatform`, `android-kmp-library`.
  Kairos's catalog has the same keys with the same values.
- The placeholder's declaration: `SUITE_NAME`, the suite's name as written in prose, `"[wip]"`.
- An upgrade (decision 0006, point 2): wip first, as a major of wip, then the tools move their catalogs and their pins
  together.

### Errors and edge cases

- **No Android SDK**: a task of another target runs (`./gradlew :skeleton:jvmTest`); a task that needs the Android
  target fails with the Android Gradle plugin's "SDK location not found" message, which names `ANDROID_HOME` and
  `sdk.dir` in `kotlin/local.properties` (ignored by Git). CI installs platform 37.
- **First run**: Gradle, the Kotlin/Native toolchain and Node.js are downloaded once, to the user's Gradle and
  Kotlin/Native folders, and only for the targets a task needs; offline, the build fails with Gradle's download
  error.
- **A version that differs from Kairos's**: wip's CI cannot see it, since wip does not read Kairos. Only the tools can
  compare the two catalogs (decision 0006, point 2.5); that check is not written yet.
- **A tool cloned without its submodule**: the tool's own settings must stop with a clear message (decision 0006,
  point 5); this build cannot, since it is not there.

### Non-functional requirements

- **Cost**: the Kotlin job runs in parallel with the documents' checks. A cold `./gradlew build` took 2 min 37 s on a
  workstation on 2026-12-17, Kotlin/Native and Node.js downloads included; its duration on GitHub is not measured yet.
- **Reproducibility**: nothing in the build depends on the date, the machine or the environment (F-Droid rebuilds
  Kairos and compares the APK byte for byte).
- **Licence**: every dependency is free software (AGPL-compatible) published on the repositories of R5.

### Success criteria

- R1: the common test passes on the four targets
  (`kotlin/skeleton/src/commonTest/kotlin/com/skohscripts/wip/skeleton/SkeletonTest.kt::suiteNameIsTheSameOnEveryTarget`,
  run by `./gradlew build` locally and in CI).
- R2: the checks workflow has a Kotlin job that runs the build
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_wip_checks_build_the_kotlin_modules`), and it is green on GitHub
  (checked on GitHub, not by a unit test).
- R3: a copy of Kairos that includes the build compiles a module that uses `SUITE_NAME` (the consumer probe of
  2026-12-17, in "Decisions and pitfalls"; from #24 on, the tools' own CI).
- R4: the catalog holds only `kotlin`, `agp` and their two plugins, and the wrapper is Gradle 9.8.0
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_versions_are_the_ones_of_kairos`); their equality with Kairos's
  was read in Kairos's files on 2026-12-17; the tools will check it once their check exists (decision 0006, point
  2.5).
- R5: the settings declare no other repository
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_repositories_are_the_ones_f_droid_accepts`).
- R6: the placeholder follows the module layout and its test runs (`SkeletonTest.kt::suiteNameIsTheSameOnEveryTarget`).

### Out of scope / deferred

- The holidays module (#24) and the exchange contract (#25): their own specs.
- Including the build in Kairos and HERMES, the missing-submodule message, `submodules: true` in their CI and in the
  Kairos F-Droid recipe, and the catalog equality check: the tools' side of #24.
- Android instrumented tests: the shared modules hold no Android-specific code.
- A wasm test in a browser, as Kairos runs: Node.js runs the same Kotlin/wasm code without installing Chrome.
- A convention plugin, publishing, other targets: rejected by decision 0006.

## 2. Technical solution

### Design

- `kotlin/settings.gradle.kts`: the root project's name, `wip`, the repositories (R5) and the modules. A tool's build
  still names the included build after its folder, `kotlin`.
- `kotlin/build.gradle.kts`: the plugins declared once (`apply false`), as Kairos does, and the group
  `com.skohscripts.wip` set on every module, which Gradle needs to substitute a tool's dependency (R3).
- `kotlin/gradle/libs.versions.toml`: the versions (R4). `kotlin/gradle/wrapper/` and `kotlin/gradlew`: Kairos's
  wrapper, copied (the same jar; `gradlew.bat` stored with Git's line endings).
- `kotlin/skeleton/build.gradle.kts`: the four targets (`jvm()`, `android { … withHostTest {} }`, `wasmJs { nodejs() }`,
  `linuxX64()`), `jvmToolchain(21)`, and `kotlin("test")` for the common tests.
- `kotlin/skeleton/src/commonMain/kotlin/com/skohscripts/wip/skeleton/Skeleton.kt::SUITE_NAME`: the placeholder's one
  declaration.
- `.github/workflows/checks.yml`, job `kotlin`: Java 21 (Temurin), Gradle's setup action, Android platform 37, then
  `./gradlew --no-daemon build` in `kotlin/`.
- `.gitignore`: the Gradle output of `kotlin/` (`.gradle/`, `.kotlin/`, `build/`, `local.properties`).

### Data model and migrations

None.

### Interfaces

- **For a tool**: `includeBuild("../wip/kotlin")` in the settings script of Kairos, in `kmp/`
  (`includeBuild("wip/kotlin")` from a build at the root of its repository), then
  `implementation("com.skohscripts.wip:<module>")` in a source set.
- **For a contributor**: `./gradlew build` in `kotlin/`, with an Android SDK.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `kotlin/skeleton/build.gradle.kts`, `kotlin/build.gradle.kts` | `SkeletonTest.kt::suiteNameIsTheSameOnEveryTarget` |
| R2 | `.github/workflows/checks.yml` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_wip_checks_build_the_kotlin_modules` |
| R3 | `kotlin/settings.gradle.kts`, `kotlin/build.gradle.kts` | the consumer probe of 2026-12-17 (below) |
| R4 | `kotlin/gradle/libs.versions.toml`, `kotlin/gradle/wrapper/gradle-wrapper.properties`, `kotlin/skeleton/build.gradle.kts` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_versions_are_the_ones_of_kairos` |
| R5 | `kotlin/settings.gradle.kts` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_repositories_are_the_ones_f_droid_accepts` |
| R6 | `kotlin/skeleton/src/commonMain/kotlin/com/skohscripts/wip/skeleton/Skeleton.kt::SUITE_NAME`, `kotlin/settings.gradle.kts` | `SkeletonTest.kt::suiteNameIsTheSameOnEveryTarget` |

### Decisions and pitfalls

- **Layout, upgrade procedure, F-Droid requirements**: decision 0006 (2026-12-17), proposals to be confirmed by the
  owner.
- **The Kotlin job lives in `checks.yml`** (2026-12-17): "wip release" calls that workflow, so the release gate builds
  the Kotlin modules without a copy that could drift (as `versions.md` decided for the other checks). Rejected: a
  workflow of its own filtered on `kotlin/**`, which the release would have to call too, for a saving of runner time
  that costs nothing on a public repository.
- **wasm tests on Node.js** (2026-12-17): rejected: Kairos's Karma and headless Chrome, which add a browser to install
  and a configuration file, for code that does not touch the browser.
- **Kairos's wrapper copied, not generated** (2026-12-17): the wrapper jar and scripts are those F-Droid already
  scans in Kairos.
- **Android host tests on** (`withHostTest {}`, 2026-12-17): the common tests also run against the Android variant,
  for one line. Kairos's `core` does not enable them; the Android Gradle plugin warns when `commonTest` exists without
  them.
- **The placeholder is `SUITE_NAME`** (2026-12-17): a constant the four targets compile and a tool can read, nothing a
  tool could come to rely on. Not shared API, so #24 removes it without a major of wip.
- **Consumer probe** (2026-12-17, R3): a clone of Kairos at `aa9ffd6`, with this build copied at `wip/`,
  `includeBuild("../wip/kotlin")` in its settings script, `implementation("com.skohscripts.wip:skeleton")` in
  the common dependencies of `kmp/core` and one common file reading `SUITE_NAME`: `:core:compileKotlinJvm`,
  `:core:compileAndroidMain` and `:core:compileKotlinWasmJs` succeed, the included build's tasks run as
  `:kotlin:skeleton:…`, and the compiled JVM class holds `"[wip]"`. Kairos's tests, its F-Droid build and HERMES were
  not run.
- **Pitfall: the included build takes its folder's name** (2026-12-17): `:kotlin:<module>` in the tool's build, not
  `:wip:…` (decision 0006, Pitfalls).

### Open questions

None. The owner confirms the proposals of decision 0006 in the pull request that brings this build.
