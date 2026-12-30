plugins {
  alias(libs.plugins.consumer.jvm)
}

val candidate = providers.gradleProperty("candidateRepository")
repositories {
  exclusiveContent {
    forRepository {
      maven {
        url = uri(candidate.getOrElse("https://repo.maven.apache.org/maven2/"))
      }
    }
    filter { includeGroup("io.github.stoyickerorg.kntp") }
  }
  mavenCentral()
}

val releaseVersion = providers.gradleProperty("releaseVersion").get()

dependencies {
  implementation("io.github.stoyickerorg.kntp:kntp:$releaseVersion")
}
