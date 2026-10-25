plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "vn.live.assistant"
    compileSdk = 35

    defaultConfig {
        applicationId = "vn.live.assistant"
        minSdk = 34
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0-a1"
        testInstrumentationRunner = "vn.live.assistant.brain.LedgerInstrumentationRunner"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    // A3: chỉ tài nguyên JVM test; không đóng vector vào APK.
    sourceSets.getByName("test").resources.srcDir("src/test/resources")
    buildFeatures {
        compose = true
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(composeBom)
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.ui:ui")
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("junit:junit:4.13.2") // SQLite thật, runner offline riêng
    testImplementation("com.google.code.gson:gson:2.10.1") // A3 vector JSON, chỉ test
}

// A5 lát 1: catalog UI chỉ tên/ID, sinh từ manifest trong chính checkout/archive.
val profileUiAsset = layout.buildDirectory.dir("generated/profile-ui-assets")
val generateProfileUi by tasks.registering(Exec::class) {
    val manifest = rootProject.file("../profiles/manifest.toml")
    val generator = rootProject.file("tools/sinh_danh_sach_ho_so.py")
    inputs.files(manifest, generator)
    outputs.dir(profileUiAsset)
    commandLine("python3", "-I", generator.absolutePath, manifest.absolutePath,
        profileUiAsset.get().file("settings/profiles.json").asFile.absolutePath)
}
android.sourceSets.getByName("main").assets.srcDir(profileUiAsset)
tasks.named("preBuild").configure { dependsOn(generateProfileUi) }

// T6.5b: system prompt đã ghép đúng byte recipe PC; riêng với catalog metadata UI/STT cũ.
val profilePromptAsset = layout.buildDirectory.dir("generated/profile-prompt-assets")
val generateProfilePrompt by tasks.registering(Exec::class) {
    val source = rootProject.file("../profiles")
    val legacy = file("src/main/assets/profiles/catalog.json")
    val generator = rootProject.file("tools/sinh_prompt_ho_so.py")
    inputs.files(fileTree(source), legacy, generator)
    outputs.dir(profilePromptAsset)
    commandLine("python3", "-I", generator.absolutePath, source.absolutePath, legacy.absolutePath,
        profilePromptAsset.get().file("profiles/system-prompts.json").asFile.absolutePath)
}
android.sourceSets.getByName("main").assets.srcDir(profilePromptAsset)
tasks.named("preBuild").configure { dependsOn(generateProfilePrompt) }
