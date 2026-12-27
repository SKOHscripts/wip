# Shared Kotlin build

_Role: build, test and hand over to HERMES and Kairos the Kotlin Multiplatform modules they share, from one Gradle
build in wip ([decision 0006](../decisions/0006-shared-kotlin-build.md)). Files covered: `kotlin/settings.gradle.kts`,
`kotlin/build.gradle.kts`, `kotlin/gradle/libs.versions.toml`, `kotlin/gradle/wrapper/gradle-wrapper.properties`,
`kotlin/gradlew`, `.github/workflows/checks.yml`, `.gitignore`, `tools/versions.py` (its `shared-build` command);
each module's own files are covered by its spec ([holidays](holidays.md), [forecast](shared-forecast.md),
[contract](exchange-contract.md)). Tests: `tools/test_shared_kotlin.py`, and each module's common tests._

Status: implemented on 2026-12-17. Ticket: [#23](https://github.com/SKOHscripts/wip/issues/23).

## 1. Business need

### Problem and goal

HERMES and Kairos need the same Kotlin code: public holidays and working days
([#24](https://github.com/SKOHscripts/wip/issues/24)), the small calculations under the forecasts
([#81](https://github.com/SKOHscripts/wip/issues/81)), and the exchange contract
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
  Until the first real module existed, the build held one placeholder, `skeleton`; the `holidays` module
  ([#24](https://github.com/SKOHscripts/wip/issues/24)) replaced it.
- **R7.** `python3 wip/tools/versions.py shared-build --gradle <directory>`, run from a tool's root, fails, naming
  each difference, when a version of the shared catalog is missing from the catalog of the tool's Gradle build in
  `<directory>` or has another value there, or when the two Gradle wrappers name different distributions (decision
  0006, point 2.5). The tool's CI runs it.

### Business rules and data

- Versions on 2026-12-17, from Kairos at `aa9ffd6`: Kotlin `2.4.20`, Android Gradle plugin `9.4.1`, Gradle `9.8.0`,
  Java 21, `compileSdk` 37, `minSdk` 26.
- Catalog keys used today: `[versions]` `kotlin`, `agp`, `datetime` (kotlinx-datetime `0.8.0`, for `holidays` and
  `contract`), `serialization` (kotlinx-serialization-json `1.11.0`, for `contract`); `[libraries]` `kotlinx-datetime`,
  `kotlinx-serialization-json`; `[plugins]` `kotlin-multiplatform`, `android-kmp-library`. Kairos's catalog has the same
  keys with the same values (read at `db677b7b` on 2026-12-18, and at `c7d4dc26` on 2026-12-27 for `serialization`).
- An upgrade (decision 0006, point 2): wip first, as a major of wip, then the tools move their catalogs and their pins
  together.

### Errors and edge cases

- **No Android SDK**: a task of another target runs (`./gradlew :holidays:jvmTest`); a task that needs the Android
  target fails with the Android Gradle plugin's "SDK location not found" message, which names `ANDROID_HOME` and
  `sdk.dir` in `kotlin/local.properties` (ignored by Git). CI installs platform 37.
- **First run**: Gradle, the Kotlin/Native toolchain and Node.js are downloaded once, to the user's Gradle and
  Kotlin/Native folders, and only for the targets a task needs; offline, the build fails with Gradle's download
  error. The wasmJs tests also fetch the npm package `@js-joda/core`, which kotlinx-datetime declares for that target,
  from the Yarn registry; its lock file, `kotlin/kotlin-js-store/`, is regenerated by each build and not committed.
- **A version that differs from Kairos's**: wip's CI cannot see it, since wip does not read Kairos. Only the tools can
  compare the two catalogs (decision 0006, point 2.5), with the command of R7.
- **A tool cloned without its submodule**: the tool's own settings must stop with a clear message (decision 0006,
  point 5); this build cannot, since it is not there.

### Non-functional requirements

- **Cost**: the Kotlin job runs in parallel with the documents' checks. A cold `./gradlew build` took 2 min 37 s on a
  workstation on 2026-12-17, Kotlin/Native and Node.js downloads included; its duration on GitHub is not measured yet.
- **Reproducibility**: nothing in the build depends on the date, the machine or the environment (F-Droid rebuilds
  Kairos and compares the APK byte for byte).
- **Licence**: every dependency is free software (AGPL-compatible) published on the repositories of R5.

### Success criteria

- R1: the common tests of every module pass on the four targets, run by `./gradlew build` locally and in CI; for
  example `kotlin/holidays/src/commonTest/kotlin/com/skohscripts/wip/holidays/PublicHolidaysTest.kt::theThirteenCountriesOfTheSixLanguages`.
- R2: the checks workflow has a Kotlin job that runs the build
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_wip_checks_build_the_kotlin_modules`), and it is green on GitHub
  (checked on GitHub, not by a unit test).
- R3: a copy of Kairos that includes the build compiles against a shared module (the consumer probes of 2026-12-17
  and 2026-12-18, in "Decisions and pitfalls"; once a tool includes the build, its own CI).
- R4: the catalog holds only `kotlin`, `agp`, `datetime`, `serialization`, their two plugins, `kotlinx-datetime` and
  `kotlinx-serialization-json`, and the wrapper is Gradle 9.8.0
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_versions_are_the_ones_of_kairos`); their equality with Kairos's
  is checked in each tool's CI (R7).
- R5: the settings declare no other repository
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_repositories_are_the_ones_f_droid_accepts`).
- R6: every module follows the layout (`tools/test_shared_kotlin.py::SharedKotlinTest.test_modules_follow_the_layout`).
- R7: equal files pass; a missing key, another value, another wrapper and a missing file are each named
  (`tools/test_shared_kotlin.py::SharedKotlinTest.test_a_tool_checks_its_versions_against_the_shared_build`).

### Out of scope / deferred

- The holidays module (#24), the forecast module (#81) and the exchange contract (#25): their own specs.
- Including the build in Kairos and HERMES, the missing-submodule message, `submodules: true` in their CI and in the
  Kairos F-Droid recipe, and running the check of R7 in their CI: the tools' side of #24.
- Comparing Java 21, `compileSdk` and `minSdk` with the tool's: they sit in build scripts, not in a catalog, and
  move rarely; they stay under review (R4).
- What R7 asks of a tool that does not build for Android: HERMES's catalog has no `agp` entry today, so the check
  would fail there; settled when HERMES includes the build.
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
- Each module's build script, `kotlin/holidays/build.gradle.kts`, `kotlin/forecast/build.gradle.kts` and
  `kotlin/contract/build.gradle.kts` today: the four targets (`jvm()`, `android { … withHostTest {} }`,
  `wasmJs { nodejs() }`, `linuxX64()`), `jvmToolchain(21)`, and `kotlin("test")` for the common tests.
- `.github/workflows/checks.yml`, job `kotlin`: Java 21 (Temurin), Gradle's setup action, Android platform 37, then
  `./gradlew --no-daemon build` in `kotlin/`.
- `.gitignore`: the Gradle output of `kotlin/` (`.gradle/`, `.kotlin/`, `build/`, `local.properties`,
  `kotlin-js-store/`).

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
| R1 | `kotlin/holidays/build.gradle.kts`, `kotlin/forecast/build.gradle.kts`, `kotlin/contract/build.gradle.kts`, `kotlin/build.gradle.kts` | `PublicHolidaysTest.kt::theThirteenCountriesOfTheSixLanguages`, and every common test |
| R2 | `.github/workflows/checks.yml` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_wip_checks_build_the_kotlin_modules` |
| R3 | `kotlin/settings.gradle.kts`, `kotlin/build.gradle.kts` | the consumer probes of 2026-12-17 and 2026-12-18 (below) |
| R4 | `kotlin/gradle/libs.versions.toml`, `kotlin/gradle/wrapper/gradle-wrapper.properties`, `kotlin/holidays/build.gradle.kts`, `kotlin/forecast/build.gradle.kts`, `kotlin/contract/build.gradle.kts` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_versions_are_the_ones_of_kairos` |
| R5 | `kotlin/settings.gradle.kts` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_repositories_are_the_ones_f_droid_accepts` |
| R6 | `kotlin/settings.gradle.kts`, `kotlin/holidays/build.gradle.kts`, `kotlin/forecast/build.gradle.kts`, `kotlin/contract/build.gradle.kts` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_modules_follow_the_layout` |
| R7 | `tools/versions.py::shared_build_problems`, `tools/versions.py::main` | `tools/test_shared_kotlin.py::SharedKotlinTest.test_a_tool_checks_its_versions_against_the_shared_build` |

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
- **The placeholder was `SUITE_NAME`** (2026-12-17): a constant the four targets compile and a tool can read, nothing
  a tool could come to rely on. Not shared API, so #24 removed it, with its module `skeleton`, without a major of wip
  (2026-12-18).
- **Consumer probe** (2026-12-17, R3): a clone of Kairos at `aa9ffd6`, with this build copied at `wip/`,
  `includeBuild("../wip/kotlin")` in its settings script, `implementation("com.skohscripts.wip:skeleton")` in
  the common dependencies of `kmp/core` and one common file reading `SUITE_NAME`: `:core:compileKotlinJvm`,
  `:core:compileAndroidMain` and `:core:compileKotlinWasmJs` succeed, the included build's tasks run as
  `:kotlin:skeleton:…`, and the compiled JVM class holds `"[wip]"`. Kairos's tests, its F-Droid build and HERMES were
  not run. The second probe, of the `holidays` module on 2026-12-18, is in `holidays.md` ("Decisions and pitfalls"), and
  those of the `forecast` and `contract` modules, in both tools on 2026-12-27, are in `shared-forecast.md` and
  `exchange-contract.md`.
- **Pitfall: the included build takes its folder's name** (2026-12-17): `:kotlin:<module>` in the tool's build, not
  `:wip:…` (decision 0006, Pitfalls).

### Open questions

None. The owner confirms the proposals of decision 0006 in the pull request that brings this build.
