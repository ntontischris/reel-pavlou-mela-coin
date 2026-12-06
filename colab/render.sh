#!/usr/bin/env bash
# Start a render in the background so no notebook cell stays busy. Usage: render.sh <quality> [extra args]
# Progress: bash status.sh ; output: /content/out/
Q="${1:-draft}"
shift
mkdir -p /content/out
OUT="/content/out/reel_${Q}_$(date +%H%M).mp4"
cd /content/reel && nohup npx -y hyperframes render --quality "$Q" --browser-gpu -o "$OUT" "$@" > /content/render.log 2>&1 &
echo "started -> $OUT"
