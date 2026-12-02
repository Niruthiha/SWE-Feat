#!/bin/bash
H=$(cd "$(dirname "$0")" && pwd)
bash $H/fetch_swepro.sh 2>&1 | tee $H/fetch_swepro.log
~/features/xb_analysis/.venv/bin/python $H/dryrun_swepro.py 2>&1 | tee $H/dryrun_swepro.log
