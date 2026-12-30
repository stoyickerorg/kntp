"""Type-check each XCFramework slice with each compatible stable Xcode."""
import os
import plistlib
import re
import subprocess
import tempfile
from pathlib import Path


def toolchains():
    apps = Path("/Applications")
    candidates = sorted({
        path.resolve() for path in apps.glob("Xcode*.app")
        if re.fullmatch(r"Xcode(?:_[0-9.]+)?", path.stem)
    })
    if not os.getenv("ALL_XCODES"):
        selected = Path(subprocess.check_output(["xcode-select", "-p"], text=True).strip()).resolve()
        candidates = [app for app in candidates if app in selected.parents]
    for app in candidates:
        env = dict(os.environ, DEVELOPER_DIR=str(app / "Contents/Developer"))
        info = subprocess.check_output(["xcrun", "swiftc", "--version"], env=env, text=True)
        version = re.search(r"Swift version (\d+)\.(\d+)", info)
        if not version:
            raise RuntimeError(f"Unknown Swift compiler in {app}: {info}")
        if tuple(map(int, version.groups())) >= (6, 2):
            yield app


def targets(framework):
    with (framework / "Info.plist").open("rb") as stream:
        libraries = plistlib.load(stream)["AvailableLibraries"]
    expected = {
        ("macos", ""): {"arm64"},
        ("ios", ""): {"arm64"},
        ("tvos", ""): {"arm64"},
        ("ios", "simulator"): {"arm64", "x86_64"},
        ("tvos", "simulator"): {"arm64"},
    }
    for lib in libraries:
        key = lib["SupportedPlatform"], lib.get("SupportedPlatformVariant", "")
        expected[key].difference_update(lib["SupportedArchitectures"])
    if any(expected.values()):
        raise ValueError(f"Missing Apple architectures: {expected}")
    for library in libraries:
        platform = library["SupportedPlatform"]
        variant = library.get("SupportedPlatformVariant", "")
        sdk = {
            ("macos", ""): "macosx",
            ("ios", ""): "iphoneos",
            ("ios", "simulator"): "iphonesimulator",
            ("tvos", ""): "appletvos",
            ("tvos", "simulator"): "appletvsimulator",
        }[platform, variant]
        for arch in library["SupportedArchitectures"]:
            yield sdk, arch, platform, variant, framework / library["LibraryIdentifier"]


def check(framework, source):
    apps = list(toolchains())
    if not apps:
        raise RuntimeError("No stable Xcode with Swift 6.2 or newer found")
    for app in apps:
        env = dict(os.environ, DEVELOPER_DIR=str(app / "Contents/Developer"))

        def sdk_info(sdk, option):
            return subprocess.check_output(
                ["xcrun", "--sdk", sdk, option], text=True, env=env
            ).strip()

        subprocess.run(["swift", "package", "dump-package"], env=env, check=True,
                       stdout=subprocess.DEVNULL)
        for sdk, arch, platform, variant, folder in targets(framework):
            version = "11.0" if platform == "macos" else "12.0"
            if variant and arch == "arm64":
                version = "14.0"
            binary = folder / "KNTPCore.framework" / "KNTPCore"
            headers = subprocess.check_output(
                ["xcrun", "otool", "-arch", arch, "-l", binary], text=True, env=env
            )
            minimums = re.findall(r"^\s*minos (\d+\.\d+)", headers, re.M)
            if not minimums or any(tuple(map(int, v.split("."))) > tuple(map(int, version.split(".")))
                                   for v in minimums):
                raise ValueError(f"{binary} {arch} exceeds {version} or lacks deployment metadata")
            os_name = "macosx" if platform == "macos" else platform
            swift_version = "15.0" if platform == "macos" else "18.0"
            target = f"{arch}-apple-{os_name}{swift_version}"
            if variant:
                target += "-" + variant
            print(app.name, target, flush=True)
            compiler = [
                "xcrun", "--sdk", sdk, "swiftc", "-swift-version", "6", "-target", target,
                "-sdk", sdk_info(sdk, "--show-sdk-path"), "-F", folder,
            ]
            # Import the overlay from a separate compilation unit as a consumer would.
            module = source.parent / "KNTP.swiftmodule"
            subprocess.run(compiler + [
                "-emit-module", "-module-name", "KNTP", "-emit-module-path", module,
                *sorted(Path("Sources/KNTP").glob("*.swift")),
            ], env=env, check=True)
            subprocess.run(compiler + [
                "-typecheck", "-I", source.parent, source,
            ], env=env, check=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "Probe.swift"
        # Compile the published usage example at the SwiftPM deployment minimum.
        readme = Path("README.md").read_text()
        example = readme.split("```swift\nimport KNTP\n", 1)[1].split("```", 1)[0]
        probe.write_text(
            "import KNTP\n"
            "func read() async throws {\n" + example +
            "\n}\n"
        )
        check(Path("KNTPCore.xcframework"), probe)
