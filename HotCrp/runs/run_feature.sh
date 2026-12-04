#!/usr/bin/env bash
# run_feature.sh <condition> <k>   One feature step of the HotCRP rebuild (run in WSL).
#   condition: default (later: modular, parnas)
#   k: position in the full feature order (HotCrp/tests2/features.json): 0..9 = the pilot features F00..F11,
#      10.. = catalogue features N001.. (batch by batch)
# Steps (rules in HotCrp/PLAN.md, "Agent runs: orchestrator rules"):
#   0. verify the frozen inputs (pilot freeze + every batch freeze up to this feature);
#   1. delete notes files from the code folder;  2. "fails before" check: the new feature's tests on the code as it is;
#   3. fresh agent container (empty home: no history, no memory; 100k working context), code folder mounted,
#      SlopCodeBench prompt + SHARED.md + the new feature's spec only;  4. save transcript and session;
#   5. grade all features <= k in a separate grading container the agent never sees;
#   6. record cost, tokens, tool calls, peak context, compactions, code size, size label, a code snapshot.
set -euo pipefail
COND=$1; K=$2
HERE=$(realpath "$(dirname "$0")"); HC=$(realpath "$HERE/..")
mapfile -t ORDER < <(python3 -c "import json;[print(f['id']) for f in json.load(open('$HC/tests2/features.json'))]")
F=${ORDER[$K]}
read -r BATCH SIZE < <(python3 -c "import json;f=[x for x in json.load(open('$HC/tests2/features.json')) if x['id']=='$F'][0];print(f.get('batch') or 0, f.get('size') or '-')")
if [ "$BATCH" = 0 ]; then SPEC="$HC/specs/$F.md"; else SPEC="$HC/specs/$(printf 'batch%02d' "$BATCH")/$F.md"; fi
[ -f "$SPEC" ] || { echo "no spec $SPEC" >&2; exit 3; }
BASE=$HOME/features/hotcrp-runs/$COND; WS=$BASE/workspace; mkdir -p "$WS"
LOG=$HERE/$COND/$(printf '%03d' "$K")-$F; [ "$K" -lt 10 ] && LOG=$HERE/$COND/$(printf '%02d' "$K")-$F
mkdir -p "$LOG"
IMAGE=hotcrp-agent:1; MODEL=claude-opus-5-5
# Working context window (user, 2026-12-04): 100k tokens, the CLI minimum. Claude Code summarises older history
# ("compaction") near the limit. The 10 base features peaked at 56k per request, so they were unaffected.
CTX_WINDOW=${CTX_WINDOW:-100000}
CREDS=/mnt/c/Users/$USER/.claude/.credentials.json
FIXTURE=$HC/reference/state/fixture
log () { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG/steps.log"; }

# 0. frozen inputs unchanged: the pilot freeze, and every batch freeze up to this feature's batch
python3 "$HC/freeze.py" --verify | tee "$LOG/freeze_verify.txt"
for b in $(seq 1 "$BATCH"); do python3 "$HC/freeze2.py" "$(printf 'batch%02d' "$b")" --verify | tee -a "$LOG/freeze_verify.txt"; done

# grading bundle: runner2 + registry + all tests and recorded answers + tokens
GB=$(mktemp -d); mkdir -p "$GB/HotCrp/tests" "$GB/HotCrp/reference/state"
cp -r "$HC/tests/pilot_tests.json" "$HC/tests/expected" "$GB/HotCrp/tests/"
cp -r "$HC/tests2" "$GB/HotCrp/tests2"; rm -rf "$GB/HotCrp/tests2/__pycache__"
cp "$HC/reference/state/users.json" "$GB/HotCrp/reference/state/"
cp "$HERE/grade2.py" "$GB/"
grade () {  # grade <outfile> <last feature id>
  local out=$1 last=$2 G="hcgrade-$COND-$K"
  docker rm -f "$G" >/dev/null 2>&1 || true
  docker run -d --name "$G" --network scb-cellnet --memory 4g -v "$WS":/ws:ro -v "$FIXTURE":/fixture:ro \
    -e HTTPS_PROXY=http://scb-egress-eval:8888 -e HTTP_PROXY=http://scb-egress-eval:8888 -e NO_PROXY=localhost,127.0.0.1 \
    "$IMAGE" sleep infinity >/dev/null
  docker cp "$GB/." "$G:/grader/" >/dev/null
  docker exec "$G" bash -c 'cp -a /ws/. /work/ && chmod +x /work/start.sh 2>/dev/null; true'
  if docker exec "$G" test -x /work/start.sh; then
    docker exec "$G" python3 /grader/grade2.py /work "$last" > "$out" 2> "$out.stderr" || true
  else
    python3 -c "import json;print(json.dumps([dict(test='-',feature='-',group='recorded',passed=0,diff='no start.sh')]))" > "$out"
  fi
  docker exec "$G" bash -c 'tail -50 /tmp/server.log 2>/dev/null' > "$out.serverlog" || true
  docker rm -f "$G" >/dev/null
}

# 1. notes files out (same list as the SlopCodeBench reset)
for n in DESIGN.md CLAUDE.md AGENTS.md; do [ -e "$WS/$n" ] && { rm -f "$WS/$n"; log "removed $n"; }; done
[ -e "$WS/.claude" ] && { rm -rf "$WS/.claude"; log "removed .claude/"; }

# 2. "fails before" check: this feature's tests on the code as it stands (skip at k=0: no code yet)
if [ "$K" -gt 0 ]; then
  grade "$LOG/fails_before_all.json" "$F"
  python3 -c "import json;r=[x for x in json.load(open('$LOG/fails_before_all.json')) if x['feature']=='$F'];json.dump(r,open('$LOG/fails_before.json','w'))"
  log "fails-before: $(python3 -c "import json;r=json.load(open('$LOG/fails_before.json'));print(sum(x['passed'] for x in r),'of',len(r),'new tests already pass')")"
fi

# 3. prompt: SlopCodeBench default template + SHARED.md + this feature's spec
python3 - "$HERE/prompt_default.txt" "$HC/specs/SHARED.md" "$SPEC" "$K" > "$LOG/prompt.txt" <<'PY'
import sys
tpl, shared, spec, k = open(sys.argv[1]).read(), open(sys.argv[2]).read(), open(sys.argv[3]).read(), int(sys.argv[4])
cont = ("Use a virtual environment and ensure that a `requirements.txt` is present with any dependencies you need to solve the problem."
        if k == 0 else "Keep using the same virtual environment you started with, update `requirements.txt` with any new dependencies you need.")
print(tpl.replace('{CONT_LINE}', cont).replace('{SPEC}', shared.strip() + '\n\n---\n\n' + spec.strip()), end='')
PY
sha256sum "$LOG/prompt.txt" | cut -d' ' -f1 > "$LOG/prompt.sha256"

# 4. fresh agent container
C="hcagent-$COND-$K"; docker rm -f "$C" >/dev/null 2>&1 || true
docker run -d --name "$C" --network scb-cellnet --memory 8g -v "$(realpath "$CREDS")":/creds/credentials.json:ro -v "$WS":/work \
  -e HOME=/agent-home -e HTTPS_PROXY=http://scb-egress-agent:8888 -e HTTP_PROXY=http://scb-egress-agent:8888 \
  -e https_proxy=http://scb-egress-agent:8888 -e http_proxy=http://scb-egress-agent:8888 \
  -e NO_PROXY=localhost,127.0.0.1 -e no_proxy=localhost,127.0.0.1 \
  -e CLAUDE_CODE_AUTO_COMPACT_WINDOW="$CTX_WINDOW" \
  "$IMAGE" sleep infinity >/dev/null
trap 'docker rm -f "$C" >/dev/null 2>&1 || true' EXIT
docker exec --user 1000:1000 "$C" bash -c 'mkdir -p ~/.claude && cp /creds/credentials.json ~/.claude/.credentials.json && chmod 600 ~/.claude/.credentials.json'
docker exec --user 1000:1000 "$C" claude --version > "$LOG/cli_version.txt" 2>&1
{ echo "context window: $(docker exec "$C" printenv CLAUDE_CODE_AUTO_COMPACT_WINDOW)"
  echo "home: $(docker exec --user 1000:1000 "$C" bash -c 'ls -A ~/.claude')"
  echo "work: $(docker exec --user 1000:1000 "$C" bash -c 'ls -A /work | tr "\n" " "')"; } > "$LOG/isolation.txt"
log "agent start ($F, batch $BATCH, size $SIZE, $COND) cli $(cat "$LOG/cli_version.txt"), context $CTX_WINDOW"
S=$(date +%s)
set +e
docker exec -i --user 1000:1000 -w /work "$C" bash -c "claude -p \"\$(cat /dev/stdin)\" --model $MODEL \
   --strict-mcp-config --mcp-config '{\"mcpServers\":{}}' --output-format stream-json --verbose \
   --disallowedTools WebSearch WebFetch --disable-slash-commands --dangerously-skip-permissions" \
   < "$LOG/prompt.txt" > "$LOG/transcript.jsonl" 2> "$LOG/agent.stderr"
echo $? > "$LOG/agent_exit"; set -e
echo $(( $(date +%s) - S )) > "$LOG/wall_s"
log "agent done: exit $(cat "$LOG/agent_exit"), $(cat "$LOG/wall_s") s"

# 5. session files (never the credentials), then remove the container
docker exec --user 1000:1000 "$C" bash -c 'cd ~/.claude && tar cf - projects 2>/dev/null' > "$LOG/session.tar" || true
docker rm -f "$C" >/dev/null

# 6. grade all features so far
grade "$LOG/grade.json" "$F"

# 7. measures + snapshot
tar cf "$LOG/code_snapshot.tar" -C "$WS" --exclude=.venv --exclude=venv --exclude=__pycache__ --exclude='*.pyc' . 2>/dev/null || true
CTX_WINDOW="$CTX_WINDOW" BATCH="$BATCH" SIZE="$SIZE" python3 - "$LOG" "$WS" "$F" "$K" "$HERE/$COND/summary.tsv" <<'PY'
import json, os, sys
log, ws, f, k, summ = sys.argv[1:6]
res, calls, peak, compactions = {}, 0, 0, 0
for line in open(os.path.join(log, 'transcript.jsonl'), errors='replace'):
    if '"type":"tool_use"' in line:
        calls += line.count('"type":"tool_use"')
    if 'compact_boundary' in line:
        compactions += 1
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get('type') == 'result':
        res = e
    m = e.get('message')
    uu = m.get('usage') if isinstance(m, dict) else None
    if uu:
        peak = max(peak, uu.get('input_tokens', 0) + uu.get('cache_read_input_tokens', 0) + uu.get('cache_creation_input_tokens', 0))
u = res.get('usage') or {}
loc = chars = files = 0
for root, dirs, fs in os.walk(ws):
    dirs[:] = [d for d in dirs if d not in ('.venv', 'venv', '__pycache__', 'node_modules', '.git')]
    for n in fs:
        if n.endswith(('.py', '.sh', '.sql', '.toml', '.cfg', '.ini', '.json')) and n != 'requirements.txt':
            try:
                t = open(os.path.join(root, n), errors='replace').read()
            except OSError:
                continue
            files += 1; loc += t.count('\n'); chars += len(t)
g = json.load(open(os.path.join(log, 'grade.json')))
def frac(xs): return f"{sum(x['passed'] for x in xs)}/{len(xs)}"
new_rec = [x for x in g if x['feature'] == f and x.get('group', 'recorded') == 'recorded']
new_inv = [x for x in g if x['feature'] == f and x.get('group') == 'invariant']
old_rec = [x for x in g if x['feature'] != f and x.get('group', 'recorded') == 'recorded']
old_inv = [x for x in g if x['feature'] != f and x.get('group') == 'invariant']
fb = os.path.join(log, 'fails_before.json')
fbp = sum(x['passed'] for x in json.load(open(fb))) if os.path.exists(fb) else ''
row = dict(k=k, feature=f, batch=os.environ.get('BATCH', ''), size=os.environ.get('SIZE', ''),
           cost_usd=res.get('total_cost_usd', ''), turns=res.get('num_turns', ''), tool_calls=calls,
           wall_s=open(os.path.join(log, 'wall_s')).read().strip(), output_tokens=u.get('output_tokens', ''),
           cache_read_tokens=u.get('cache_read_input_tokens', ''),
           new_tests_passed=frac(new_rec), new_invariant_passed=frac(new_inv),
           earlier_tests_passed=frac(old_rec), earlier_invariant_passed=frac(old_inv), new_tests_passing_before=fbp,
           code_files=files, code_lines=loc, code_tokens_est=chars // 4, peak_context=peak, compactions=compactions,
           context_window=os.environ.get('CTX_WINDOW', ''), stop=res.get('subtype', 'no result'))
json.dump(row, open(os.path.join(log, 'measures.json'), 'w'), indent=1)
summ2 = summ.replace('.tsv', '_v2.tsv')        # new column set; the pilot's summary.tsv is left as it was
with open(summ2, 'a') as fo:
    if fo.tell() == 0:
        fo.write('\t'.join(row) + '\n')
    fo.write('\t'.join(str(v) for v in row.values()) + '\n')
print(json.dumps(row))
PY
rm -rf "$GB"
