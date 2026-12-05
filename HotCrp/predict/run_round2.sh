#!/usr/bin/env bash
# Round 2 of the v2 check: per-feature pass on the features flagged or changed in round 1, then the final-specs pass.
HERE=$(realpath "$(dirname "$0")")
printf '%s\n' 3 9 20 25 54 59 66 79 86 89 95 | xargs -P 3 -I{} bash -c "bash '$HERE/run_predict.sh' 2 {} || echo 'FAILED k={}'"
python3 "$HERE/compare.py" 2
UPTO=110 bash "$HERE/run_all.sh" 2 0 110 3
python3 "$HERE/compare.py" 2final
