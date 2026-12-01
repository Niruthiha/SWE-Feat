set -euo pipefail
S=$SCRATCH/trials
H=~/features/SWE-Feat/deepswe/harness; cd $H
pgrep -f run_cell.sh >/dev/null && { echo "a cell is running"; exit 1; }
mkdir -p instruments/branch; cp $S/branch_prep.py instruments/branch/
grep -q BRANCH_FROM run_cell.sh || python3 $S/patch_runcell.py
bash -n run_cell.sh && echo "run_cell syntax ok"
T="fd-deterministic-multi-key-sorting ipython-session-bundle-replay oxvg-structural-selector-preservation textual-kitty-key-phases csstree-shorthand-expansion-compression gql-incremental-graphql-delivery helm-array-merge-strategies pest-character-class-coalescing termenv-preserve-ansi-resets"
python3 $S/gen_trials.py $T
# free checks: prep each source, and apply its round-0 diff to the pristine agent image offline
for t in $T; do
  src=$(cat trials/$t/source); D=$(mktemp -d); chmod 755 $D
  python3 instruments/branch/branch_prep.py "$src" $D | sed "s/^/$t: /"
  chmod -R a+rX $D
  work=$(sed -n 's/^WORKDIR //p' $src/prep.log)
  docker run --rm --network none --user 0:0 -v $D:/b:ro --entrypoint bash "dsexp-agent:$t" -c "cd $work && git apply --check --whitespace=nowarn /b/r00.diff.patch && echo '  diff applies cleanly'" 2>&1 | tail -2
  rm -rf $D
done
