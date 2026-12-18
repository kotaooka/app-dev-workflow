#!/usr/bin/env bash
pick_python() {
  local p
  for p in python3 python py; do
    if command -v "$p" >/dev/null 2>&1 && "$p" -c "import zipfile" >/dev/null 2>&1; then
      echo "$p"
      return 0
    fi
  done
  echo "Python not found" >&2
  return 1
}

make_zip() {
  local base="$1" out="$2"
  shift 2
  if command -v zip >/dev/null 2>&1; then
    (cd "$base" && zip -qr "$out" "$@")
  else
    local py
    py="$(pick_python)"
    "$py" "$(dirname "${BASH_SOURCE[0]}")/zip_dir.py" "$base" "$out" "$@"
  fi
}
