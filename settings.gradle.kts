// Modified by kntp contributors.
import java.nio.file.Paths

rootProject.name = "kntp"

pluginManagement {
  repositories {
    // The Plugin Portal's 1.10.3 JAR and module differ from the signed Central files.
    exclusiveContent {
      forRepository { mavenCentral() }
      filter { includeModule("org.jetbrains.compose", "compose-gradle-plugin") }
    }
    google()
    gradlePluginPortal()
    mavenCentral()
  }
}

include(":kntp")
include(":samples:android")
listOf("android", "jvm", "shared")
  .forEach {
    include(":samples-multiplatform-kotlin-$it")
    project(":samples-multiplatform-kotlin-$it").projectDir = Paths.get("samples")
      .resolve("multiplatform-kotlin")
      .resolve(it)
      .toFile()
  }

dependencyResolutionManagement {
  repositories {
    google()
    mavenCentral()
  }
}

// An isolated directory lets CI export just this build's task outputs.
providers.gradleProperty("taskCacheDir").orNull?.let { path ->
  buildCache {
    local {
      directory = file(path)
    }
  }
}

// Keep the extractor's compiler constraint out of consumer builds.
if (providers.gradleProperty("codeql").isPresent) {
  dependencyResolutionManagement.versionCatalogs.create("libs") {
    version("kotlin", "2.4.21")
    version("android-build", "9.3.1")
  }
}
