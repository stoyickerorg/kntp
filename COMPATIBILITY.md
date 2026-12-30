# kntp compatibility policy

These are library targets. A sample app can require a newer runtime.

| Publication | Minimum runtime goal | Architectures |
| --- | --- | --- |
| JVM | Java 8 bytecode | Standard JVM |
| Android | API 21 | AAR, no bundled native libraries |
| Linux | Kotlin/Native with glibc | x86_64 and arm64 |
| iOS | 12 on device, 14 on Apple silicon simulator | arm64 devices, arm64 and x86_64 simulators |
| tvOS | 12 on device, 14 on Apple silicon simulator | arm64 devices, arm64 and x86_64 simulators |
| macOS | 11 | arm64 and x86_64 |

The minimums are release requirements. Passing compile checks alone does not
demonstrate runtime support. Test on the oldest available and latest runtimes
before claiming a new minimum. Keep Intel artifacts until their removal is
announced in release notes and shipped in a major release. Changing a minimum
OS or JVM requirement also requires a major release. Record a replacement or
last compatible release for consumers.

Check each native dependency's published variants before changing versions.
Build on Apple silicon for Apple platforms. A single XCFramework contains all
Apple slices and each Swift compiler imports the same archive.

## SwiftPM

The `KNTP` product requires Swift 6.2 or later and uses Swift `Duration`.
Its deployment minimums are iOS 18, tvOS 18 and macOS 15.
The Apple minimums in the table apply to Kotlin/Native and
the underlying framework. CI checks the binary deployment metadata against
those minimums and compiles the Swift API at the SwiftPM minimums.

### Swift export

Keep the SwiftPM adapter while [Kotlin Swift export](https://kotlinlang.org/docs/native-swift-export-mappings.html)
requires callers to supply default arguments and exports value classes as
wrappers. The public API accepts Swift `Duration` and allows callers to override
one timeout while taking the defaults for all other settings.

Evaluate a replacement by running the existing Swift package tests unchanged
against the generated product. Also run the README and SwiftUI builds and
check the framework deployment metadata for each supported architecture.
