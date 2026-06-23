#!/usr/bin/env bash
# Extract the delivered SAMPLE.rar into ./data so the parser and tests can run.
# Tries unrar, then 7z, then bsdtar.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RAR="${1:-$ROOT/SAMPLE.rar}"
DEST="${2:-$ROOT/data}"

if [[ ! -f "$RAR" ]]; then
  echo "SAMPLE.rar not found at: $RAR" >&2
  exit 1
fi

mkdir -p "$DEST"

if command -v unrar >/dev/null 2>&1; then
  unrar x -o+ "$RAR" "$DEST/"
elif command -v 7z >/dev/null 2>&1; then
  7z x -y -o"$DEST" "$RAR"
elif command -v bsdtar >/dev/null 2>&1; then
  bsdtar -xf "$RAR" -C "$DEST"
else
  echo "Need one of: unrar, 7z, bsdtar to extract the .rar" >&2
  exit 1
fi

echo "Extracted to: $DEST"
find "$DEST" -name 'CREATE_*.ZIP' | wc -l | xargs echo "Delivery archives:"
