S=$SCRATCH/trials
sed -i 's/\r$//' $S/check_branch.py
cd ~/features/SWE-Feat/deepswe/harness
rd=$(awk -F'\t' '$2=="br_a1" && $1=="fd-deterministic-multi-key-sorting"{print $4}' runs/deep-arms.tsv | tail -1); echo "$rd"
ok=$(python3 $S/check_branch.py "$rd" resume "$PWD/trials/fd-deterministic-multi-key-sorting/A1.txt"); echo "check: $ok"
python3 - "$rd" "$ok" <<'PY'
import sys
rd, ok = sys.argv[1], sys.argv[2]; p = 'runs/deep-arms.tsv'
L = open(p).read().splitlines(); n = 0
for i, l in enumerate(L):
    f = l.split('\t')
    if len(f) >= 5 and f[3] == rd: f[4] = ok; L[i] = '\t'.join(f); n += 1
open(p, 'w').write('\n'.join(L) + '\n'); print('updated', n)
PY
python3 audit_runs.py runs/gen-state.tsv runs/gen_audit.json > runs/gen_audit.txt 2>&1; echo "audit rc=$?"; grep -E '^FLAGS' runs/gen_audit.txt | sort | uniq -c
