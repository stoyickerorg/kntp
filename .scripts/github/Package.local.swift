// swift-tools-version:6.2
// Modified by kntp contributors.
import PackageDescription

let package = Package(
  name: "KNTP",
  platforms: [.iOS(.v18), .tvOS(.v18), .macOS(.v15)],
  products: [.library(name: "KNTP", targets: ["KNTP"])],
  targets: [
    .binaryTarget(name: "KNTPCore", path: "KNTPCore.xcframework"),
    .target(
      name: "KNTP",
      dependencies: ["KNTPCore"],
      linkerSettings: [.linkedFramework("Network"), .linkedFramework("CFNetwork")]
    ),
    .testTarget(name: "KNTPTests", dependencies: ["KNTP"])
  ]
)
