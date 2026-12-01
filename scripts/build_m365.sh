#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$root/dist/app-dev-workflow-m365.zip}"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

mkdir -p "$work/references" "$work/scripts"
cp "$root/m365/SKILL.md" "$work/"
cp "$root"/m365/references/*.md "$work/references/"
for f in spec design plan testing debug web; do
  cp "$root/references/$f.md" "$work/references/"
done
cp "$root/assets/check-web.mjs" "$work/scripts/"
cp "$root/LICENSE" "$work/LICENSE.txt"

mkdir -p "$(dirname "$out")"
rm -f "$out"
out="$(cd "$(dirname "$out")" && pwd)/$(basename "$out")"
(cd "$work" && zip -qr "$out" .)
echo "$out"
