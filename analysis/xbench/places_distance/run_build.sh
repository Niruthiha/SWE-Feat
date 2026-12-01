#!/bin/bash
export GIT_NO_LAZY_FETCH=1
D=$SCRATCH/ana_dist
cd $D
~/features/xb_analysis/.venv/bin/python $D/build_locdist.py "$@" 2>&1 | tee $D/build_log_${1:-all}.txt | tail -${TAILN:-40}
