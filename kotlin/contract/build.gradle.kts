// The files that HERMES and Kairos exchange (docs/spec/exchange-contract.md): the pack of work, the report of progress.
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kmp.library)
}

// The example files as a Kotlin source: a test on Android, wasmJs or linuxX64 cannot open a folder of the repository.
val generateExamples = tasks.register("generateExamples") {
    val examples = layout.projectDirectory.dir("examples")
    val generated = layout.buildDirectory.dir("generated/examples")
    inputs.dir(examples)
    outputs.dir(generated)
    doLast {
        val entries = examples.asFile.listFiles().orEmpty().sortedBy { it.name }.joinToString("") { file ->
            val text = file.readText().replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n").replace("$", "\\$")
            "    \"${file.name}\" to \"$text\",\n"
        }
        generated.get().file("Examples.kt").asFile
            .writeText("package com.skohscripts.wip.contract\n\ninternal val EXAMPLES = mapOf(\n$entries)\n")
    }
}

kotlin {
    jvmToolchain(21)
    jvm()
    // SDK levels of Kairos (kmp/core/build.gradle.kts there).
    android {
        namespace = "com.skohscripts.wip.contract"
        compileSdk = 37
        minSdk = 26
        withHostTest {}
    }
    @OptIn(org.jetbrains.kotlin.gradle.ExperimentalWasmDsl::class)
    wasmJs { nodejs() }
    linuxX64()

    sourceSets {
        commonMain.dependencies {
            // LocalDate is in the classes of both files.
            api(libs.kotlinx.datetime)
            implementation(libs.kotlinx.serialization.json)
        }
        commonTest {
            kotlin.srcDir(generateExamples)
            dependencies {
                implementation(kotlin("test"))
            }
        }
    }
}
