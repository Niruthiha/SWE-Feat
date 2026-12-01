cd ~/features/SWE-Feat/deepswe/harness; mkdir -p runs_aborted
for d in runs/*-fd-deterministic-multi-key-sorting-s1-br_a5; do [ -d "$d" ] && ! grep -qF "$d" runs/deep-arms.tsv && mv "$d" runs_aborted/ && echo "archived $d"; done
mv runs/cell-br_a5-fd-deterministic-multi-key-sorting-s1.log runs_aborted/ 2>/dev/null
grep -c 'adopt the A5' $SCRATCH/trials/ds_trials2.sh
bash -n $SCRATCH/trials/ds_trials2.sh && echo syntax ok
