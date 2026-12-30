// Modified by kntp contributors.
import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.plugin.mpp.apple.XCFramework
import javax.xml.parsers.DocumentBuilderFactory

plugins {
  alias(libs.plugins.kotlin.multiplatform)
  alias(libs.plugins.android.library)
  alias(libs.plugins.kotlin.serialization)
  alias(libs.plugins.vanniktech.publish)
}

group = "io.github.stoyickerorg.kntp"

kotlin {
  android {
    namespace = "io.github.stoyickerorg.kntp"
    compileSdk = 37
    minSdk = 21
    withHostTest {}
    compilerOptions.jvmTarget.set(JvmTarget.JVM_1_8)
  }
  jvm { compilerOptions.jvmTarget.set(JvmTarget.JVM_1_8) }
  linuxX64()
  linuxArm64()

  val frameworkName = if (providers.gradleProperty("swiftPackage").isPresent) "KNTPCore" else "KNTP"
  val framework = XCFramework(frameworkName)
  listOf(
    macosArm64(),
    iosX64(),
    iosArm64(),
    iosSimulatorArm64(),
    tvosSimulatorArm64(),
    tvosArm64(),
  ).forEach { target ->
    target.compilations.getByName("main").cinterops.create("NetworkFrameworkWorkaround")
    target.binaries.framework {
      baseName = frameworkName
      isStatic = true
      binaryOption("bundleId", "io.github.stoyickerorg.kntp")
      binaryOption("bundleShortVersionString", project.version.toString())
      binaryOption("bundleVersion", project.version.toString())
      freeCompilerArgs += "-Xoverride-konan-properties=minVersion.ios=12.0;" +
        "minVersion.tvos=12.0;minVersion.macos=11.0"
      framework.add(this)
    }
  }
  applyDefaultHierarchyTemplate()
  sourceSets {
    all { languageSettings.optIn("kotlin.experimental.ExperimentalObjCName") }
    val jvmAndAndroidMain by creating { dependsOn(commonMain.get()) }
    androidMain.get().dependsOn(jvmAndAndroidMain)
    jvmMain.get().dependsOn(jvmAndAndroidMain)
    commonTest.dependencies {
      implementation(kotlin("test"))
      implementation(libs.kotlinx.coroutines.test)
    }
    commonMain.dependencies {
      api(libs.kotlinx.coroutines.core)
      implementation(libs.kotlinx.serialization.json.okio)
      implementation(libs.okio)
    }
  }
}

tasks.withType<JavaCompile>().configureEach {
  sourceCompatibility = "1.8"
  targetCompatibility = "1.8"
}

mavenPublishing {
  pom {
    name.set(project.name)
    description.set("SNTP client for JVM, Android, Linux, Apple and Kotlin Multiplatform hosts.")
    inceptionYear.set("2023")
    url.set("https://github.com/stoyickerorg/kntp")
    developers {
      developer {
        id.set("stoyicker")
        name.set("stoyicker")
      }
    }
    licenses {
      license {
        name.set("The Apache License, Version 2.0")
        url.set("https://www.apache.org/licenses/LICENSE-2.0.txt")
        distribution.set("https://www.apache.org/licenses/LICENSE-2.0.txt")
      }
    }
    scm {
      connection.set("scm:git:git://github.com/stoyickerorg/kntp.git")
      developerConnection.set("scm:git:ssh://github.com:stoyickerorg/kntp.git")
      url.set("https://github.com/stoyickerorg/kntp/tree/main")
    }
  }
}

// Keep the license with Maven artifacts when copied out of the repository.
tasks.withType<Jar>().configureEach {
  from(rootProject.files("LICENSE", "NOTICE")) { into("META-INF") }
}

tasks.withType<Zip>().matching { it.name.matches(Regex("bundle.*Aar")) }.configureEach {
  from(rootProject.files("LICENSE", "NOTICE")) { into("META-INF") }
}

val jvmTests = tasks.named<Test>("jvmTest")
tasks.register<Test>("testOnJava8") {
  val suite = jvmTests.get()
  testClassesDirs = suite.testClassesDirs
  classpath = suite.classpath
  javaLauncher.set(javaToolchains.launcherFor { languageVersion.set(JavaLanguageVersion.of(8)) })
}

@CacheableTask
abstract class VerifyPublications : DefaultTask() {
  @get:InputFiles
  @get:PathSensitive(PathSensitivity.NONE)
  abstract val poms: ConfigurableFileCollection

  @get:Input
  abstract val coordinates: ListProperty<String>

  @get:OutputFile
  abstract val report: RegularFileProperty

  @TaskAction
  fun verify() {
    val parser = DocumentBuilderFactory.newInstance().apply {
      setFeature("http://apache.org/xml/features/disallow-doctype-decl", true)
    }.newDocumentBuilder()
    val found = poms.files.map { file ->
      val root = parser.parse(file).documentElement
      val children = root.childNodes
      listOf("groupId", "artifactId", "version").joinToString(":") { field ->
        (0 until children.length).map(children::item).single { it.nodeName == field }.textContent
      }
    }.sorted()
    check(found == coordinates.get()) { "Expected ${coordinates.get()}, found $found" }
    report.get().asFile.writeText(found.joinToString("\n"))
  }
}

val generatedPoms = tasks.withType<GenerateMavenPom>()
val nativeTargets =
  providers.fileContents(rootProject.layout.projectDirectory.file("gradle/native-targets.txt"))
    .asText.get().lines().filter(String::isNotBlank).map { it.replace("_", "") }
val onMac = providers.systemProperty("os.name").get().startsWith("Mac")
val publishableTargets =
  listOf("jvm", "android") + nativeTargets.filter { onMac || it.startsWith("linux") }
val expectedCoordinates = (publishableTargets.map { "kntp-${it.lowercase()}" } + "kntp")
  .map { "$group:$it:$version" }.sorted()

tasks.register<VerifyPublications>("verifyPublications") {
  poms.from(generatedPoms)
  coordinates.set(expectedCoordinates)
  report.set(layout.buildDirectory.file("reports/publications.txt"))
}

// Signing and Central credentials belong exclusively to promotion.
publishing.repositories.maven {
  name = "candidate"
  url = layout.buildDirectory.dir("candidate").get().asFile.toURI()
}
