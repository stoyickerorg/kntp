# kntp

Get network time in a Kotlin Multiplatform or Swift app without changing the device clock.
kntp uses SNTP to keep a local clock estimate in sync with an NTP server.

## Quick start

Create one `SynchronizedSNTPClient` to start polling automatically. Reuse it for
subsequent reads and stop synchronization when you no longer need it.

```kotlin
import io.github.stoyickerorg.kntp.NTPServer
import io.github.stoyickerorg.kntp.SynchronizedSNTPClient

suspend fun printNetworkTime() {
  val client = SynchronizedSNTPClient(NTPServer("time.google.com"))
  try {
    println(client.epochTime())
  } finally {
    client.disableSynchronization()
  }
}
```

The first read can wait indefinitely while offline. For an immediate answer,
use `client.currentEpochTime` and handle a missing estimate.

<details>
<summary>Show the Swift equivalent</summary>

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

To control when polling starts, create an `SNTPClient` instead and call
`enableSynchronization()` when ready.

## Install

Replace `VERSION` with a [release version](https://github.com/stoyickerorg/kntp/releases).

**Gradle** · Add the dependency from Maven Central to your app or shared source set.

```kotlin
implementation("io.github.stoyickerorg.kntp:kntp:VERSION")
```

**Swift Package Manager** · Add `https://github.com/stoyickerorg/kntp.git`
in Xcode and select the `KNTP` product for your target. Requires Swift 6.2 or newer.

[Sample apps](samples) · [Supported targets](COMPATIBILITY.md) · [Contributing](CONTRIBUTING.md)

## License

The kntp contributors forked and modified [TIDAL NetworkTime](https://github.com/tidal-music/networktime).
See the [Apache 2.0 license](LICENSE) and [fork notice](NOTICE).
