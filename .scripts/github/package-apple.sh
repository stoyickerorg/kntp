#!/usr/bin/env bash
set -euo pipefail
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/samples"
cp -R samples/swiftui "$work/samples/"
cp -R Sources Tests README.md "$work/"
python3 .scripts/github/candidate.py local >"$work/Package.swift"
ditto kntp/build/XCFrameworks/release/KNTPCore.xcframework "$work/KNTPCore.xcframework"
cp LICENSE NOTICE "$work/KNTPCore.xcframework/"
cd "$work"
python3 "$root/.scripts/github/check-apple.py"
swift test
xcodebuild -project samples/swiftui/Clock.xcodeproj -scheme Clock \
  -destination "generic/platform=iOS Simulator" CODE_SIGNING_ALLOWED=NO build
if [[ ${1:-} == release ]]; then
  dest="$root/build/release"
  mkdir -p "$dest"
  ditto -c -k --keepParent KNTPCore.xcframework "$dest/KNTPCore.xcframework.zip"
  swift package compute-checksum "$dest/KNTPCore.xcframework.zip" >"$dest/swift.sha256"
fi
