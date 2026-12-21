# Build of the shared Kotlin modules

Status: accepted on 2026-12-17. Issue: #23.

Details [decision 0001](0001-suite-and-common-repository.md), point 5, and point 1 of
[decision 0003](0003-one-pin-per-tool.md) for the Kotlin code.

## Context

Step 5 of the [plan](../plan/README.md) moves Kotlin Multiplatform code into wip: public holidays and working days
first ([#24](https://github.com/SKOHscripts/wip/issues/24)), then the exchange contract
([#25](https://github.com/SKOHscripts/wip/issues/25)). Each tool takes it from its `wip` submodule, built as a Gradle
included build (decisions 0001 and 0003). An included build is compiled by the tool's own Gradle, next to the tool's
own modules, so its Kotlin, Gradle, Android and library versions must be ones the tool can build with:

- **Kairos** is released on Android, the desktop and the web, and F-Droid rebuilds its APK from source and checks that
  it is identical to the published one. Its versions are pinned in `kmp/gradle/libs.versions.toml` and
  `kmp/gradle/wrapper/gradle-wrapper.properties`: Kotlin 2.4.20, Android Gradle plugin 9.4.1, Gradle 9.8.0, Java 21,
  `compileSdk` 37 and `minSdk` 26 (SKOHscripts/Kairos at `aa9ffd6`, 2026-12-17).
- **HERMES** is being rewritten in Kotlin Multiplatform: a desktop JVM application and WALL-E, a Kotlin/Native robot
  on linuxX64. Its technical stack (HERMES decision 0003) already takes the Kotlin version and base libraries of
  Kairos.

Decision 0001 left the layout of this repository's Gradle modules to "when the first piece arrives". Issue #23 asks for
the layout, a version alignment rule, the targets, and a Gradle skeleton with its CI.

## Decision

The owner decided points 2 and 3 on 2026-12-17. Points 1, 4 and 5, and the upgrade procedure of point 2, are a
proposal of the change that implements this decision, **to be confirmed by the owner** in its pull request.

### 1. Layout (proposal to confirm)

- One Gradle build in `kotlin/` at the root of wip, with its own `settings.gradle.kts` (`rootProject.name = "wip"`),
  version catalog (`kotlin/gradle/libs.versions.toml`) and Gradle wrapper. The rest of the repository (Python tools,
  portal, documents) stays outside it.
- One directory per module, `kotlin/<module>/`, a Kotlin Multiplatform module whose code is in the package
  `com.skohscripts.wip.<module>` and whose Android namespace is the same. Every module has the Gradle group
  `com.skohscripts.wip`, set once in `kotlin/build.gradle.kts`.
- A tool includes the build from its settings, by its path in the submodule: `includeBuild("../wip/kotlin")` from
  Kairos `kmp/settings.gradle.kts`, `includeBuild("wip/kotlin")` from a HERMES build at the repository root. It then
  depends on a module by its coordinates without a version, `implementation("com.skohscripts.wip:<module>")`, and
  Gradle substitutes the module of the included build. Nothing is published to any repository (decision 0001).
- Until the first real module exists, the build holds one placeholder module, `kotlin/skeleton/`, so that CI proves
  the four targets build and test. It is not shared API: no tool depends on it, and the first real module (#24)
  removes it.

### 2. Version alignment: Kairos leads, HERMES follows

The owner's words of 2026-12-17: **Kairos leads, HERMES follows.** Kairos is released and built by F-Droid, so its
Kotlin, Gradle and library versions are the reference. The shared build uses them, and HERMES uses the same (HERMES
decision 0003).

How an upgrade goes (proposal to confirm):

1. The shared build holds exactly the versions it uses, equal to Kairos's: the Kotlin and Android Gradle plugin
   versions of its catalog, under the same keys as Kairos's catalog, the Gradle version of its wrapper, Java 21, and
   the `compileSdk` and `minSdk` of its modules. A module that needs a library (kotlinx-datetime for #24) adds it to
   the catalog at Kairos's version, under Kairos's key.
2. When Kairos moves one of these versions, **wip changes first**: a wip change sets the new version, and wip's CI
   proves the four targets. Then the Kairos pull request that upgrades moves its own catalog and its `wip` pin together;
   its CI, F-Droid build included, proves the pair. HERMES moves when it takes that wip release.
3. Such a change in wip is a **major** of wip (decision 0005): a tool that moves its pin past it must raise its own
   versions in the same pull request, since the tool's Gradle then builds the shared modules with the shared build's
   plugins next to its own, a pair that only equal versions make tested. A Kairos release pinned on the previous major
   gets a notice, not a failure (decision 0005, point 2), so Kairos is never blocked by wip moving first.
4. A version Kairos moves that the shared build does not use changes nothing in wip.
5. **Where equality is checked**: only where both catalogs are present, in each tool's CI, which has the `wip`
   submodule. wip's CI cannot see the tools' catalogs and checks nothing about them. The check is
   `python3 wip/tools/versions.py shared-build` (wip 1.6.0, `docs/spec/shared-kotlin.md` R7), written with the first
   tool that includes the build, Kairos.

### 3. Targets

The owner's words of 2026-12-17: **JVM, Android, wasmJs, and linuxX64.** The JVM for HERMES and the Kairos desktop,
Android and wasmJs for Kairos, linuxX64 for WALL-E, the native HERMES robot, whose core needs working days. Every
shared module builds for the four, and its common tests run on the JVM, the Android host, wasmJs and linuxX64 in wip's
CI.

### 4. What F-Droid requires of the shared build (proposal to confirm)

- **Sources only, from the submodule**: F-Droid builds the pinned commit, submodule included, and nothing else. The
  Kairos recipe (`fdroid/com.skohscripts.kairos.yml`) needs `submodules: true` in its build entry from the first
  Kairos version that includes the build; without it, `wip/` is empty on the build server.
- **Free dependencies from the repositories Kairos already uses**: Google's Maven repository, Maven Central and, for
  plugins, the Gradle plugin portal. No other repository, no GitHub Packages, no JitPack (decision 0001).
- **No binary code in the sources** but the Gradle wrapper jar, as in Kairos. F-Droid's scanner reads the whole
  submodule, not only `kotlin/`: today it also finds the fonts of the documentation site (`tools/site/fonts/`, WOFF2
  files under the SIL Open Font License), data rather than code, to be confirmed by Kairos's F-Droid check. The
  included build runs under Kairos's Gradle; wip's wrapper serves only wip's own CI and contributors.
- **Reproducible**: the build generates nothing from the date, the machine or the environment, so that the APK F-Droid
  rebuilds stays identical to the published one.
- The proof is Kairos's own F-Droid check (`fdroid-check.yml` there), once Kairos includes the build. wip's CI does not
  run F-Droid's build.
- **Checked on 2026-12-21** (SKOHscripts/Kairos#317, with the `holidays` module): F-Droid's build checked the submodule
  out at the pin, its scanner removed only the two Gradle wrapper jars (Kairos's and wip's) and let the fonts of the
  documentation site through, and the APK it built was identical to the one of Kairos's own CI. The recipe of
  F-Droid's data repository gets `submodules: true` with Kairos 4.9.0, the first version built this way.

### 5. What stays in each tool (proposal to confirm)

- The `includeBuild` line and the dependencies on shared modules, in the tool's Gradle files.
- A clear failure when the submodule is missing: the tool's settings check that `wip/kotlin/settings.gradle.kts`
  exists and otherwise stop with "run git submodule update --init" (decision 0003, Pitfalls).
- `submodules: true` in every CI checkout that builds Kotlin, and in the Kairos F-Droid recipe.
- The check that the tool's catalog and the shared catalog agree (point 2.5).
- Kairos's F-Droid check (`fdroid-check.yml` there) run with the submodule: scanner, build and reproducibility.
- Everything that belongs to one tool only: application modules, packaging, the tool's own libraries (Compose,
  SQLDelight, Ktor) and their versions, as long as the shared build does not use them.

## Consequences

- wip holds a Gradle build in `kotlin/`, specified by its own spec (`docs/spec/shared-kotlin.md`), and
  wip's checks build and test it on every push and pull request, and before every wip release.
- #24 replaces the placeholder module with the holidays module; #25 adds the exchange contract next to it.
- The tools' side of #24 includes the build in Kairos and HERMES, with the points of 5 above.
- A Kotlin, Android Gradle plugin or Gradle upgrade of Kairos that the shared build uses becomes two pull requests, wip
  first, and a major of wip.

## Pitfalls

- **Automatic substitution needs the group**: without `group = "com.skohscripts.wip"` in the shared build, a tool's
  dependency on `com.skohscripts.wip:<module>` fails with "Could not find", and nothing says why.
- **The tool's Gradle builds the included build**: wip's wrapper is not used then. A Gradle version that wip's CI
  never ran is caught only by the tool's CI, hence the same Gradle version in both.
- **A build uses only the targets it asks for**: a JVM task of the shared build runs with no Android SDK and downloads
  no Kotlin/Native toolchain (checked on 2026-12-17: `:skeleton:jvmTest` with no SDK configured, and no
  `~/.konan` folder afterwards). In the consumer probe of the spec, Kairos's `:core:compileAndroidMain` with the
  build included left an empty Kotlin/Native folder (`KONAN_DATA_DIR`), so Kairos's F-Droid build, which asks for
  Android only, should download no Kotlin/Native; HERMES's JVM build should need no Android SDK. Both are to be
  confirmed by the tools' own CI. Compiling the Android target needs the platform of `compileSdk`: wip's CI installs
  platform 37, as Kairos's CI does.
- **The included build is named after its folder**: Gradle shows its tasks as `:kotlin:<module>:…` in the tool's
  build, not `:wip:…` (checked on 2026-12-17), whatever `rootProject.name` says. A tool with a build or module of its
  own named `kotlin` gives the included build another name in its `includeBuild` call.

## Rejected

- **HERMES leads, or each tool its own versions**: rejected by the owner on 2026-12-17. Kairos is the released tool,
  and F-Droid rebuilds it; a shared build on other versions would break it.
- **Targets beyond the four** (iOS, macOS, Windows native, JS): no tool builds them. Each target added costs every
  shared module and every CI run.
- **The Gradle build at the root of wip**: Gradle files and Kotlin sources would mix with the Python tools and the
  documents, and a tool would include the whole repository.
- **One Gradle build per module**: one included build per module in each tool, one wrapper and one catalog each, for
  modules that must share their versions anyway.
- **Publishing the modules** (Maven Central, GitHub Packages, JitPack): decisions 0001 and 0003.
- **wip reading Kairos's catalog** (a relative path to a Kairos checkout, or a download in wip's CI): wip would no
  longer build alone nor for HERMES, and a change in Kairos would turn wip's CI red, which decision 0003 refuses for the
  pins.
- **A convention plugin or a shared `build-logic`**: one module today; Kairos repeats its few lines per module, and so
  does wip until the repetition costs more than the plugin.
