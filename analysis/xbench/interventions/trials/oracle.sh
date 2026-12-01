C=$SCRATCH/ana_fail/clarifications
cd ~/features/SWE-Feat/deepswe/harness
for f in $C/*.txt; do t=$(basename $f .txt); { cat tasks/$t/prompt.txt; printf '\n'; tr -d '\r' < $f; printf '\n'; } > tasks/$t/prompt_oracle.txt; echo "$t $(wc -w < tasks/$t/prompt_oracle.txt) words"; done
