// Placeholder module (docs/spec/shared-kotlin.md R6): proves that the four targets build and test. Not shared API: no
// tool depends on it, and the first real module (wip#24) removes it.
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kmp.library)
}

kotlin {
    jvmToolchain(21)
    jvm()
    // SDK levels of Kairos (kmp/core/build.gradle.kts there).
    android {
        namespace = "com.skohscripts.wip.skeleton"
        compileSdk = 37
        minSdk = 26
        withHostTest {}
    }
    @OptIn(org.jetbrains.kotlin.gradle.ExperimentalWasmDsl::class)
    wasmJs { nodejs() }
    linuxX64()

    sourceSets {
        commonTest.dependencies {
            implementation(kotlin("test"))
        }
    }
}
