#!/bin/bash
D=$SCRATCH/ana_dist
cd $D
sed -i 's/\r$//' $D/stats_locdist.py
time ~/features/xb_analysis/.venv/bin/python $D/stats_locdist.py > $D/stats_log.txt 2>&1
tail -20 $D/stats_log.txt
