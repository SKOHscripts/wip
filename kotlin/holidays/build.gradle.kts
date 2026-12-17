// Public holidays and working days (docs/spec/holidays.md), shared by HERMES and Kairos.
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kmp.library)
}

kotlin {
    jvmToolchain(21)
    jvm()
    // SDK levels of Kairos (kmp/core/build.gradle.kts there).
    android {
        namespace = "com.skohscripts.wip.holidays"
        compileSdk = 37
        minSdk = 26
        withHostTest {}
    }
    @OptIn(org.jetbrains.kotlin.gradle.ExperimentalWasmDsl::class)
    wasmJs { nodejs() }
    linuxX64()

    sourceSets {
        commonMain.dependencies {
            // LocalDate is in every signature: a tool gets it with the module.
            api(libs.kotlinx.datetime)
        }
        commonTest.dependencies {
            implementation(kotlin("test"))
        }
    }
}
