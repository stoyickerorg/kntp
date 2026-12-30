// Modified by kntp contributors.
plugins {
  alias(libs.plugins.android.library)
  alias(libs.plugins.compose)
  alias(libs.plugins.kotlin.compose)
  alias(libs.plugins.kotlin.multiplatform)
}

kotlin {
  android {
    namespace = "io.github.stoyicker.kntp.sample.shared"
    compileSdk = 37
    minSdk = 26
  }
  applyDefaultHierarchyTemplate()
  jvm()
  listOf(
    iosX64(),
    iosArm64(),
    iosSimulatorArm64(),
  ).forEach {
    it.binaries
      .framework {
        baseName = project.name
        binaryOption("bundleId", "io.github.stoyicker.kntp.sample.shared")
        binaryOption("bundleShortVersionString", version as String)
        binaryOption("bundleVersion", version as String)
      }
  }

  sourceSets {
    commonMain.dependencies {
      implementation(libs.compose.runtime)
      implementation(libs.compose.foundation)
      implementation(libs.compose.material3)
      implementation(libs.kotlinx.coroutines.core)
      implementation(libs.kotlinx.datetime)
      implementation(project(":kntp"))
    }
  }
}
