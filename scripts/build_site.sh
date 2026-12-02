#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$root/dist/site}"
version="$(python3 "$root/scripts/check_skill.py" --print-version)"

rm -rf "$out"
mkdir -p "$out"
cp -r "$root/site/index.html" "$root/site/assets" "$root/site/fonts" "$out/"
find "$out" -type f \( -name '*.html' -o -name '*.js' \) -exec sed -i "s/__VERSION__/${version}/g" {} +
if grep -rq "__VERSION__" "$out"; then
  echo "version placeholder left in $out" >&2
  exit 1
fi
echo "$out (v${version})"
