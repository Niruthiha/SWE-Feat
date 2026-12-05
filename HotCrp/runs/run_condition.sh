#!/usr/bin/env bash
# run_condition.sh <condition> [from_k] [to_k]  Runs feature steps in order; stops only on infrastructure failure.
# No cost cap (user, 2026-12-04: "cost is fine ... delete the cost limits"); the running total is still printed.
set -uo pipefail
COND=$1; FROM=${2:-0}; TO=${3:-110}; HERE=$(realpath "$(dirname "$0")")
SPEC_VERSION=${SPEC_VERSION:-1}; export SPEC_VERSION   # run_feature.sh reads it
if [ "$SPEC_VERSION" = 1 ]; then RD=$HERE/$COND; else RD=$HERE/v$SPEC_VERSION/$COND; fi
for k in $(seq "$FROM" "$TO"); do
  bash "$HERE/run_feature.sh" "$COND" "$k" || { echo "STOP: step $k failed (infrastructure)"; exit 1; }
  d=$(ls -d "$RD/"$(printf "%02d" "$k")-* "$RD/"$(printf "%03d" "$k")-* 2>/dev/null | head -1)
  grep -q '"type":"result"' "$d/transcript.jsonl" || { echo "STOP: no result event at step $k"; exit 1; }
  python3 - "$RD/summary_v2.tsv" "$k" <<'PY'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1]), delimiter='\t'))
cost = lambda r: float(r['cost_usd'] or 0)
last = [r for r in rows if r['k'] == sys.argv[2]][-1]
total = sum(cost(r) for r in {r['k']: r for r in rows}.values())
print(f"step {sys.argv[2]}: ${cost(last):.2f}, total ${total:.2f}")
PY
done
echo "DONE $COND (spec v$SPEC_VERSION) $FROM..$TO"
