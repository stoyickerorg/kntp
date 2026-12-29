# kntp

A Kotlin multiplatform implementation of an SNTP client.

The kntp contributors forked and modified [TIDAL NetworkTime](https://github.com/tidal-music/networktime).
See the [Apache 2.0 license](LICENSE) and [fork notice](NOTICE).

## Importing

<details open>
<summary><b>Gradle</b></summary>

```kotlin
repositories {
  mavenCentral()
}

dependencies {
  implementation("io.github.stoyickerorg.kntp:kntp:$VERSION")
}
```

</details>

<details open>
<summary><b>Swift Package Manager</b></summary>

```swift
dependencies: [
    .package(
        url: "https://github.com/stoyickerorg/kntp.git",
        .upToNextMajor(from: "$VERSION")
      )
]
```

Add the `KNTP` product to your target and use `import KNTP`. The standalone
Objective-C framework retains its `KNTP` prefix.

</details>

Version numbers can be found under [Releases](https://github.com/stoyickerorg/kntp/releases).

## Usage

Construct `SNTPClient(NTPServer("time.google.com"))` with synchronization off.
Call `enableSynchronization()` to start polling and `disableSynchronization()` to stop.
Read `client.currentEpochTime` for the latest estimate or null. In a coroutine,
`client.epochTime()` suspends until a backup or network result is available.
Use a timeout if the device may stay offline. Both APIs return time since the Unix
epoch as a Kotlin Duration.

Use `SynchronizedSNTPClient(NTPServer("time.google.com"))` to start
polling immediately. Stop it when the client is no longer needed.

In Kotlin, import `io.github.stoyickerorg.kntp.SynchronizedSNTPClient` to use the
factory. It returns an ordinary `SNTPClient`. Synchronization starts asynchronously.

### Swift

The `KNTP` product requires Swift 6.2 or later and uses native `Duration`.
It supports iOS 18, tvOS 18 and macOS 15 or later.
Both reads return elapsed time since the Unix epoch. Inside an async throwing
function, the immediate read returns `nil` until the first estimate is available,
and the async read waits for one.

```swift
import KNTP

let server = NTPServer(hostName: "time.google.com", queryReadTimeout: .milliseconds(1_500))
let client = SynchronizedSNTPClient(server, synchronizationInterval: .seconds(30))
defer { client.disableSynchronization() }

let immediate: Duration? = client.currentEpochTime
let time: Duration = try await client.epochTime()
```

Use `SNTPClient(server)` to start with synchronization disabled. Both forms
accept multiple servers or an array using `ntpServers:`. The interval defaults
to 64 seconds and the backup path to `nil`, as in Kotlin. A `nil` root delay
or dispersion limit means unlimited. The bridge truncates durations toward
zero to whole milliseconds. Use a synchronization interval of at least 1 ms.

## Linux

The Kotlin Multiplatform dependency selects Linux x64 and arm64 automatically.
These targets use glibc, POSIX address resolution and connected UDP sockets.
Blocking system DNS resolution can outlast the configured timeout. Socket reads
check cancellation between nonblocking receives. See [the target policy](COMPATIBILITY.md).
