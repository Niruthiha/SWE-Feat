#!/bin/bash
# usage: bash run.sh <script.py> [args]  -- runs with the analysis virtualenv, log to <script>.log
cd /mnt/c/Users/$USER/SWE-Feat/analysis/xbench/interfaces
$HOME/features/xb_analysis/.venv/bin/python "$@" > "${1%.py}.log" 2>&1
echo exit $?
tail -25 "${1%.py}.log"
