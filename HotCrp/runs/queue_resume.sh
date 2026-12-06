#!/usr/bin/env bash
# Resume the design queue: queue_resume.sh <design> <from_k>. Runs <design> from_k..100, <design>_plain 101..110,
# then the remaining designs in (parnas, modular_reuse) after it. Stops on any STOP.
set -u
R=/mnt/c/Users/$USER/SWE-Feat/HotCrp/runs; cd $R
START=$1; FROM=$2; go=0
for D in parnas modular_reuse; do
  [ "$D" = "$START" ] && go=1; [ $go = 1 ] || continue
  F=0; [ "$D" = "$START" ] && F=$FROM
  echo "[$(date +%H:%M)] start $D $F..100" >> v2/queue_designs.log
  SPEC_VERSION=2 bash run_condition.sh $D $F 100 >> v2/${D}_driver.log 2>&1
  grep -q "DONE $D (spec v2) $F..100" v2/${D}_driver.log || { echo "[$(date +%H:%M)] $D stopped; queue halted" >> v2/queue_designs.log; exit 1; }
  B=$HOME/features/hotcrp-runs/v2; mkdir -p $B/${D}_plain/after; rsync -a $B/$D/after/100/ $B/${D}_plain/after/100/
  echo "[$(date +%H:%M)] start ${D}_plain 101..110" >> v2/queue_designs.log
  SPEC_VERSION=2 bash run_condition.sh ${D}_plain 101 110 >> v2/${D}_plain_driver.log 2>&1
  grep -q "DONE ${D}_plain (spec v2) 101..110" v2/${D}_plain_driver.log || { echo "[$(date +%H:%M)] ${D}_plain stopped; queue halted" >> v2/queue_designs.log; exit 1; }
done
echo "[$(date +%H:%M)] queue done" >> v2/queue_designs.log
