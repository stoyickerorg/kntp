#!/usr/bin/env bash
set -euo pipefail

version=2.0.0
digest=863fb449dff3d682a28eef9d00efec86e7da80228a413a11d235eda7472478e5
target="build/ktlint-$version/ktlint"

if [[ ! -f "$target" ]]; then
  mkdir -p "$(dirname "$target")"
  tmp=$(mktemp "$target.XXXXXX")
  trap 'rm -f "$tmp"' EXIT
  curl -fsSL --retry 3 "https://github.com/ktlint/ktlint/releases/download/$version/ktlint" -o "$tmp"
  echo "$digest  $tmp" | shasum -a 256 -c -
  mv "$tmp" "$target"
else
  echo "$digest  $target" | shasum -a 256 -c -
fi
chmod u+x "$target"
git ls-files -z -- '*.kt' '*.kts' | xargs -0 "$target"
