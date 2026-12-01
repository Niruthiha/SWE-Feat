cd ~/features/SWE-Feat/deepswe/harness
cp audit_runs.py audit_runs.py.pre_branch.bak
python3 - <<'PY'
p = 'audit_runs.py'; s = open(p).read()
old = '    for line2 in open(rd / "rounds/r00/transcript.jsonl"):\n'
new = '    # branched cells (BRANCH_FROM) start at round 1: read the setup from the first round this cell ran\n    for line2 in open(sorted(rd.glob("rounds/r*/transcript.jsonl"))[0]):\n'
assert s.count(old) == 1; open(p, 'w').write(s.replace(old, new)); print('audit patched')
PY
python3 audit_runs.py runs/gen-state.tsv runs/gen_audit.json > runs/gen_audit.txt 2>&1; echo "audit rc=$?"; grep -E '^FLAGS' runs/gen_audit.txt | sort | uniq -c
grep -B2 -A30 'br_a1' runs/gen_audit.txt | grep -iE 'FLAGS|mcp|skills|plugins|needles|cred|egress|hidden' | head
