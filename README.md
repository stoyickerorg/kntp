# kntp

A Kotlin Multiplatform SNTP client with a Swift API.

## Quick start

Create one `SynchronizedSNTPClient` to start polling automatically. Reuse it for
subsequent reads and stop synchronization when you no longer need it.

<details name="quick-start" open>
<summary><strong>Kotlin</strong></summary>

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
<summary><strong>Swift</strong></summary>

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

## Install

<details name="install" open>
<summary><strong>Gradle</strong></summary>

Add the Maven Central dependency to your app or to `commonMain.dependencies`
in a Kotlin Multiplatform project. Replace `VERSION` with a
[release version](https://github.com/stoyickerorg/kntp/releases).

```kotlin
implementation("io.github.stoyicker.kntp:kntp:VERSION")
```

For Kotlin/Native on Linux, Gradle selects the matching variant for
`linuxX64()` or `linuxArm64()`. Both require glibc.

</details>

<details name="install">
<summary><strong>Swift Package Manager</strong></summary>

In Xcode, add `https://github.com/stoyickerorg/kntp.git` as a package dependency
and select the `KNTP` product for your target. Requires Swift 6.2 or newer.

</details>

[Sample apps](samples) · [Supported targets](COMPATIBILITY.md) · [Contributing](CONTRIBUTING.md)

## License

The kntp contributors forked and modified [TIDAL NetworkTime](https://github.com/tidal-music/networktime).
See the [Apache 2.0 license](LICENSE) and [fork notice](NOTICE).
