// The calculations under the forecasts (docs/spec/shared-forecast.md), shared by HERMES and Kairos.
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kmp.library)
}

kotlin {
    jvmToolchain(21)
    jvm()
    // SDK levels of Kairos (kmp/core/build.gradle.kts there).
    android {
        namespace = "com.skohscripts.wip.forecast"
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
