#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
source "$root/scripts/build_lib.sh"
out="${1:-$root/dist/app-dev-workflow.skill}"
with_profile="${2:-}"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

dest="$work/app-dev-workflow"
mkdir -p "$dest"
cp "$root/SKILL.md" "$root/profile.example.md" "$root/LICENSE" "$dest/"
cp -r "$root/references" "$root/assets" "$dest/"
find "$dest" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$dest" -type f -name '*.pyc' -delete
if [ "$with_profile" = "--with-profile" ]; then
  if [ ! -f "$root/profile.md" ]; then
    echo "profile.md not found" >&2
    exit 1
  fi
  cp "$root/profile.md" "$dest/"
fi

mkdir -p "$(dirname "$out")"
rm -f "$out"
out="$(cd "$(dirname "$out")" && pwd)/$(basename "$out")"
make_zip "$work" "$out" app-dev-workflow
echo "$out"
