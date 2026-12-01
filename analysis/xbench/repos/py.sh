#!/bin/bash
# usage: py.sh script.py [args]  -- strips CR from the script and runs it with the analysis venv
O=$SCRATCH/ana_repos
s=$1; shift
sed -i 's/\r$//' $O/$s
cd $O && ~/features/xb_analysis/.venv/bin/python $O/$s "$@"
