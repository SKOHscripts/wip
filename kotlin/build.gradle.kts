// Plugins declared once here, applied by each module, at the versions of Kairos (gradle/libs.versions.toml).
plugins {
    alias(libs.plugins.kotlin.multiplatform) apply false
    alias(libs.plugins.android.kmp.library) apply false
}

// A tool depends on `com.skohscripts.wip:<module>`, without a version: Gradle substitutes the module of this build.
subprojects {
    group = "com.skohscripts.wip"
}
