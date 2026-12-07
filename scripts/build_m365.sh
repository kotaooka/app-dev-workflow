#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
source "$root/scripts/build_lib.sh"
out="${1:-$root/dist/app-dev-workflow-m365.zip}"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

mkdir -p "$work/references" "$work/scripts"
cp "$root/m365/SKILL.md" "$work/"
cp "$root"/m365/references/*.md "$work/references/"
"$(pick_python)" "$root/scripts/m365_refs.py" "$root" "$work/references"
cp "$root/assets/check-web.mjs" "$work/scripts/"
cp "$root/LICENSE" "$work/LICENSE.txt"

mkdir -p "$(dirname "$out")"
rm -f "$out"
out="$(cd "$(dirname "$out")" && pwd)/$(basename "$out")"
make_zip "$work" "$out" .
echo "$out"
