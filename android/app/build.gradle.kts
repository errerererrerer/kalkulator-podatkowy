import java.util.Properties

plugins {
    id("com.android.application")
    id("com.chaquo.python")
    id("org.jetbrains.kotlin.plugin.compose")
}

// The build needs Python 3.13. Without this setting Chaquopy looks for python3.13 on the PATH.
val localSettings = Properties().apply {
    providers.fileContents(rootProject.layout.projectDirectory.file("local.properties"))
        .asText.orNull?.let { load(it.reader()) }
}
val pythonForBuild: String? = localSettings.getProperty("python.build")
    ?: providers.environmentVariable("KALKULATOR_PYTHON").orNull

// The calculations live once in the repository, in taxcalc/; the app gets a fresh copy at every build.
val pythonSources: Provider<Directory> = layout.buildDirectory.dir("python-sources")
val copyTaxcalc = tasks.register<Sync>("copyTaxcalc") {
    from(rootProject.layout.projectDirectory.dir("../taxcalc")) {
        into("taxcalc")
        exclude("**/__pycache__/**")
    }
    into(pythonSources)
}

android {
    namespace = "com.errerererrerer.kalkulator"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.errerererrerer.kalkulator"
        minSdk = 28
        targetSdk = 37
        versionCode = 3
        versionName = "0.3.0"
        ndk {
            abiFilters += "arm64-v8a"
        }
    }

    buildTypes {
        debug {
            ndk {
                // for an emulator on a PC
                abiFilters += "x86_64"
            }
        }
    }

    packaging {
        // compressed, because the APK is sent to the phone as a file
        dex.useLegacyPackaging = true
        jniLibs.useLegacyPackaging = true
    }

    buildFeatures {
        compose = true
    }
}

chaquopy {
    defaultConfig {
        version = "3.13"
        pythonForBuild?.let { buildPython(it) }
    }
    sourceSets {
        getByName("main") {
            srcDir(pythonSources)
        }
    }
}

tasks.matching { it.name.startsWith("merge") && it.name.endsWith("PythonSources") }.configureEach {
    dependsOn(copyTaxcalc)
}

// Python and Kotlin tests read the same requests and results.
tasks.withType<Test>().configureEach {
    inputs.file(rootProject.layout.projectDirectory.file("../tests/phone_cases.json"))
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.09.00"))
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.13.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.11.1")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.11.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.13.0")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")
}
