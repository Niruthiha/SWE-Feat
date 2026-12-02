#!/bin/bash
# In-container gate for the NEIGHBOURS arm on every FeatureBench task in the 21 analysed runs.
# NB_GATE_ONLY=1: the cell builds the masked tree, installs /opt/neighbours as root, runs the gate, and exits before
# the agent exists. No API use (the key below is a placeholder that is never read by anything).
R=$(cd "$(dirname "$0")/../../.." && pwd); L=$HOME/features/fbrun/featurebench/harness
OUT=$R/analysis/xbench/intervention_neighbours/gate_fb.tsv; printf 'iid\texit\tsummary\n' > $OUT
for run in $(python3 -c "import csv,sys;print(chr(10).join(sorted({r['run'] for r in csv.DictReader(open(sys.argv[1]))})))" $R/analysis/xbench/places_distance/perfile_misses_featurebench.csv); do
  iid=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['instance_id'])" $R/featurebench/runs/$run/metrics.json)
  grep -q "^$iid	" $OUT && continue
  log=$(mktemp); (cd $L && ANTHROPIC_API_KEY=placeholder-agent-never-started NB_GATE_ONLY=1 GOALRW=1 NEIGHBOURS=1 ./run_cell.sh $iid 1) > $log 2>&1; e=$?
  printf '%s\t%s\t%s\n' "$iid" "$e" "$(grep -E 'neighbours|gate|REFUSED|failed|FAIL' $log | tail -3 | tr '\n\t' '  ' | cut -c1-400)" >> $OUT
  tail -2 $log; rm -f $log
done
echo DONE; cat $OUT
