#!/usr/bin/env bash
# run_all.sh <version> [from_k] [to_k] [parallel]   Prediction check over a range of features, N at a time (WSL).
# Features that already have predictions.json with content are skipped (so the script can be restarted).
set -uo pipefail
VER=$1; FROM=${2:-0}; TO=${3:-110}; PAR=${4:-4}; HERE=$(realpath "$(dirname "$0")")
seq "$FROM" "$TO" | while read -r k; do
  d=$(ls -d "$HERE/v$VER${UPTO:+final}/$(printf '%03d' "$k")-"* 2>/dev/null | head -1)
  if [ -n "$d" ] && [ -s "$d/predictions.json" ] && [ "$(cat "$d/predictions.json")" != "{}" ]; then continue; fi
  echo "$k"
done | xargs -P "$PAR" -I{} bash -c "bash '$HERE/run_predict.sh' '$VER' {} || echo 'FAILED k={}'"
echo "DONE predict v$VER${UPTO:+final} $FROM..$TO"
