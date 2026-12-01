#!/bin/bash
export GIT_NO_LAZY_FETCH=1
D=$SCRATCH/beh_proc
cd $D
f=$1; shift
sed -i 's/\r$//' $D/$f
~/features/xb_analysis/.venv/bin/python $D/$f "$@" 2>&1 | tail -${TAILN:-150}
