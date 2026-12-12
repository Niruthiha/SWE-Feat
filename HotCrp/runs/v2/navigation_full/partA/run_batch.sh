#!/usr/bin/env bash
# Run many blind sessions in parallel: run_batch.sh <jobs file> <parallel>
# Each line of the jobs file: <session_dir> <input_file> [schema_file]. Sessions whose out.json exists are skipped.
# (Fixed after the first notes batch: a trailing blank on a line makes xargs -L join it with the next line.)
HERE=$(cd "$(dirname "$0")" && pwd)
JOBS="$1"; P="${2:-5}"
grep -v '^\s*$' "$JOBS" | while read -r D IN SCH; do
  [ -f "$D/out.json" ] && continue
  if [ -n "$SCH" ]; then printf '%s %s %s\n' "$D" "$IN" "$SCH"; else printf '%s %s\n' "$D" "$IN"; fi
done | xargs -P "$P" -L 1 bash -c 'bash "'"$HERE"'/run_session.sh" "$0" "$1" "$2"'
echo BATCH_DONE
