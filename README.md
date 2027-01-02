# kntp

A Kotlin Multiplatform SNTP client with a Swift API.

## Quick start

Replace `VERSION` with a [release version](https://github.com/stoyickerorg/kntp/releases).
Create one `SynchronizedSNTPClient` to start polling automatically. Reuse it for
subsequent reads and stop synchronization when you no longer need it.

<details name="quick-start" open>
<summary><strong>Kotlin · Gradle</strong></summary>

**Install** the dependency from Maven Central in your app's `dependencies` block
or in `commonMain.dependencies` for Kotlin Multiplatform.

```kotlin
implementation("io.github.stoyicker.kntp:kntp:VERSION")
```

On Linux, use the same Kotlin API and Gradle dependency for JVM and native apps.
For Kotlin/Native, Gradle selects the variant for `linuxX64()` or `linuxArm64()`.
Both native targets require glibc.

**Read the network time**

```kotlin
import io.github.stoyicker.kntp.NTPServer
import io.github.stoyicker.kntp.SynchronizedSNTPClient

suspend fun printNetworkTime() {
  val client = SynchronizedSNTPClient(NTPServer("time.google.com"))
  try {
    println(client.epochTime())
  } finally {
    client.disableSynchronization()
  }
}
```

</details>

<details name="quick-start">
<summary><strong>Swift · Swift Package Manager</strong></summary>

**Install** on Apple platforms with Swift 6.2 or newer. In `Package.swift`,
add this entry to the package's `dependencies` array.

```swift
.package(url: "https://github.com/stoyickerorg/kntp.git", from: "VERSION")
```

Add the product to your target's `dependencies` array.

```swift
.product(name: "KNTP", package: "kntp")
```

**Read the network time**

```swift
import KNTP

let client = SynchronizedSNTPClient(NTPServer(hostName: "time.google.com"))
defer { client.disableSynchronization() }

if let time = client.currentEpochTime {
    print(time)
} else {
    print(try await client.epochTime())
}
```

</details>

The first read can wait indefinitely while offline. For an immediate answer,
use `client.currentEpochTime` and handle a missing estimate.

To control when polling starts, create an `SNTPClient` instead and call
`enableSynchronization()` when ready.

[Sample apps](samples) · [Supported targets](COMPATIBILITY.md) · [Contributing](CONTRIBUTING.md)

## License

The kntp contributors forked and modified [TIDAL NetworkTime](https://github.com/tidal-music/networktime).
See the [Apache 2.0 license](LICENSE) and [fork notice](NOTICE).
