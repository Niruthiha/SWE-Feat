#!/usr/bin/env bash
# After modular_plain 101..110: freeze the new prompts, then for each design D in (parnas, modular_reuse):
# D 0..100 with its design prompt, then D_plain 101..110 (plain prompt) on D's feature-100 code. Stops on any STOP.
set -u
HC=/mnt/c/Users/$USER/SWE-Feat/HotCrp; R=$HC/runs; L=$R/v2/modular_plain_driver.log
until grep -qE "DONE modular_plain|STOP" $L; do sleep 30; done
grep -q "DONE modular_plain" $L || { echo "modular_plain did not finish; nothing started"; exit 1; }
cd $HC
grep -q prompt_parnas.txt freeze_machinery.py || sed -i "s#H / 'runs/prompt_modular.txt',#H / 'runs/prompt_modular.txt', H / 'runs/prompt_modular_plain.txt', H / 'runs/prompt_parnas.txt', H / 'runs/prompt_parnas_plain.txt', H / 'runs/prompt_modular_reuse.txt', H / 'runs/prompt_modular_reuse_plain.txt',#" freeze_machinery.py
SPEC_VERSION=2 python3 freeze_machinery.py | tee -a $R/v2/queue_designs.log
cd $R
for D in parnas modular_reuse; do
  echo "[$(date +%H:%M)] start $D 0..100" >> v2/queue_designs.log
  SPEC_VERSION=2 bash run_condition.sh $D 0 100 >> v2/${D}_driver.log 2>&1
  grep -q "DONE $D (spec v2) 0..100" v2/${D}_driver.log || { echo "[$(date +%H:%M)] $D stopped; queue halted" >> v2/queue_designs.log; exit 1; }
  B=$HOME/features/hotcrp-runs/v2; mkdir -p $B/${D}_plain/after; rsync -a $B/$D/after/100/ $B/${D}_plain/after/100/
  echo "[$(date +%H:%M)] start ${D}_plain 101..110" >> v2/queue_designs.log
  SPEC_VERSION=2 bash run_condition.sh ${D}_plain 101 110 >> v2/${D}_plain_driver.log 2>&1
  grep -q "DONE ${D}_plain (spec v2) 101..110" v2/${D}_plain_driver.log || { echo "[$(date +%H:%M)] ${D}_plain stopped; queue halted" >> v2/queue_designs.log; exit 1; }
done
echo "[$(date +%H:%M)] queue done" >> v2/queue_designs.log
