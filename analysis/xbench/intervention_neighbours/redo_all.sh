#!/bin/bash
# Re-apply the arm to the live harness and re-run every no-API check: self-test, in-container gate, both dry runs.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd $H/../../.. && pwd); L=$HOME/features/fbrun/featurebench/harness; PY=$HOME/features/xb_analysis/.venv/bin/python
for f in hook_selftest.sh gate_all_fb.sh patch_run_cell.py dryrun_fb.py dryrun_swepro.py; do sed -i 's/\r$//' $H/$f; done
bash $H/hook_selftest.sh || exit 1
cp $R/featurebench/harness/instruments/neighbours_hook.py $L/instruments/neighbours_hook.py
[ -f $L/run_cell.sh.pre_neighbours.bak ] && cp $L/run_cell.sh.pre_neighbours.bak $L/run_cell.sh
python3 $H/patch_run_cell.py $L/run_cell.sh && bash -n $L/run_cell.sh && echo SYNTAX OK || exit 1
sed -i 's#^rm -rf $L/runs/nbgate-\* 2>/dev/null; ##' $H/gate_all_fb.sh
bash $H/gate_all_fb.sh 2>&1 | grep -v safe.directory | grep -v '^\s*$' | tail -30
echo '=== FB dry run'; $PY $H/dryrun_fb.py 2>&1 | grep -v '^{' | tail -12
echo '=== SWE-Pro dry run'; $PY $H/dryrun_swepro.py 2>&1 | grep -v '^{' | tail -30
