// Shared Kotlin Multiplatform modules of the [wip] suite (docs/spec/shared-kotlin.md, decision 0006). Built on its
// own by wip's CI, and by HERMES and Kairos as a Gradle included build of their `wip` submodule: nothing is published.
rootProject.name = "wip"

// Only the repositories Kairos uses, which F-Droid accepts (decision 0006, point 4).
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
    }
}

include(":holidays")
include(":forecast")
include(":contract")
