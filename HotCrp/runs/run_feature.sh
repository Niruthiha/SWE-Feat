#!/usr/bin/env bash
# run_feature.sh <condition> <k>   One feature step of the HotCRP rebuild (run in WSL).
#   condition: default (later: modular, parnas)   k: 0..9, position in the pilot order
# Steps (rules in HotCrp/PLAN.md, "Agent runs: orchestrator rules"):
#   0. verify the frozen specs/tests;  1. delete notes files from the code folder;
#   2. "fails before" check: the new feature's tests on the code as it is;
#   3. fresh agent container (empty home: no history, no memory), code folder mounted, SlopCodeBench prompt +
#      SHARED.md + the new feature's spec only;  4. save transcript and session, remove the container;
#   5. grade all features <= k in a separate grading container the agent never sees;
#   6. record cost, tokens, tool calls, code size, a code snapshot.
set -euo pipefail
COND=$1; K=$2
HERE=$(realpath "$(dirname "$0")"); HC=$(realpath "$HERE/..")
ORDER=(F00 F01 F02 F03 F07 F08 F13 F17 F06 F11); F=${ORDER[$K]}
BASE=$HOME/features/hotcrp-runs/$COND; WS=$BASE/workspace; mkdir -p "$WS"
LOG=$HERE/$COND/$(printf '%02d' "$K")-$F; mkdir -p "$LOG"
IMAGE=hotcrp-agent:1; MODEL=claude-opus-5-5
CREDS=/mnt/c/Users/$USER/.claude/.credentials.json
FIXTURE=$HC/reference/state/fixture
log () { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG/steps.log"; }

# 0. frozen inputs unchanged
python3 "$HC/freeze.py" --verify | tee "$LOG/freeze_verify.txt"

# grading bundle (frozen runner + tests + recorded answers + tokens), built once per step
GB=$(mktemp -d); mkdir -p "$GB/HotCrp/tests" "$GB/HotCrp/reference/state" "$GB/HotCrp/features"
cp -r "$HC/tests/runner.py" "$HC/tests/registry.py" "$HC/tests/pilot_tests.json" "$HC/tests/expected" "$GB/HotCrp/tests/"
cp "$HC/reference/state/users.json" "$GB/HotCrp/reference/state/"; cp "$HC/features/operation_to_feature.csv" "$GB/HotCrp/features/"
cp "$HERE/grade.py" "$GB/"
grade () {  # grade <outfile> <features...>
  local out=$1; shift; local G="hcgrade-$COND-$K"
  docker rm -f "$G" >/dev/null 2>&1 || true
  docker run -d --name "$G" --network scb-cellnet --memory 4g -v "$WS":/ws:ro -v "$FIXTURE":/fixture:ro \
    -e HTTPS_PROXY=http://scb-egress-eval:8888 -e HTTP_PROXY=http://scb-egress-eval:8888 -e NO_PROXY=localhost,127.0.0.1 \
    "$IMAGE" sleep infinity >/dev/null
  docker cp "$GB/." "$G:/grader/" >/dev/null
  docker exec "$G" bash -c 'cp -a /ws/. /work/ && chmod +x /work/start.sh 2>/dev/null; true'
  if docker exec "$G" test -x /work/start.sh; then
    docker exec "$G" python3 /grader/grade.py /work "$@" > "$out" 2> "$out.stderr" || true
  else
    python3 -c "import json,sys;print(json.dumps([dict(test='-',feature='-',passed=0,diff='no start.sh')]))" > "$out"
  fi
  docker exec "$G" bash -c 'tail -50 /tmp/server.log 2>/dev/null' > "$out.serverlog" || true
  docker rm -f "$G" >/dev/null
}

# 1. notes files out (same list as the SlopCodeBench reset)
for n in DESIGN.md CLAUDE.md AGENTS.md; do [ -e "$WS/$n" ] && { rm -f "$WS/$n"; log "removed $n"; }; done
[ -e "$WS/.claude" ] && { rm -rf "$WS/.claude"; log "removed .claude/"; }

# 2. "fails before" check on the code as it stands (skip at k=0: no code yet)
if [ "$K" -gt 0 ]; then grade "$LOG/fails_before.json" "$F"; log "fails-before: $(python3 -c "import json;r=json.load(open('$LOG/fails_before.json'));print(sum(x['passed'] for x in r),'of',len(r),'new tests already pass')")"; fi

# 3. prompt: SlopCodeBench default template + SHARED.md + this feature's spec
python3 - "$HERE/prompt_default.txt" "$HC/specs/SHARED.md" "$HC/specs/$F.md" "$K" > "$LOG/prompt.txt" <<'PY'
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
  -e NO_PROXY=localhost,127.0.0.1 -e no_proxy=localhost,127.0.0.1 "$IMAGE" sleep infinity >/dev/null
trap 'docker rm -f "$C" >/dev/null 2>&1 || true' EXIT
docker exec --user 1000:1000 "$C" bash -c 'mkdir -p ~/.claude && cp /creds/credentials.json ~/.claude/.credentials.json && chmod 600 ~/.claude/.credentials.json'
docker exec --user 1000:1000 "$C" claude --version > "$LOG/cli_version.txt" 2>&1
{ echo "home: $(docker exec --user 1000:1000 "$C" bash -c 'ls -A ~/.claude')"; echo "work: $(docker exec --user 1000:1000 "$C" bash -c 'ls -A /work | tr "\n" " "')"; } > "$LOG/isolation.txt"
log "agent start ($F, $COND) cli $(cat "$LOG/cli_version.txt")"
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
FEATS=("${ORDER[@]:0:$((K+1))}")
grade "$LOG/grade.json" "${FEATS[@]}"

# 7. measures + snapshot
tar cf "$LOG/code_snapshot.tar" -C "$WS" --exclude=.venv --exclude=venv --exclude=__pycache__ --exclude='*.pyc' . 2>/dev/null || true
python3 - "$LOG" "$WS" "$F" "$K" "$HERE/$COND/summary.tsv" <<'PY'
import json, os, sys
log, ws, f, k, summ = sys.argv[1:6]
res = {}
for line in open(os.path.join(log, 'transcript.jsonl'), errors='replace'):
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get('type') == 'result':
        res = e
u = res.get('usage') or {}
calls = sum(1 for line in open(os.path.join(log, 'transcript.jsonl'), errors='replace') if '"type":"tool_use"' in line)
loc = chars = files = 0
for root, dirs, fs in os.walk(ws):
    dirs[:] = [d for d in dirs if d not in ('.venv', 'venv', '__pycache__', 'node_modules', '.git')]
    for n in fs:
        if n.endswith(('.py', '.sh', '.sql', '.toml', '.cfg', '.ini', '.json')) and n != 'requirements.txt':
            p = os.path.join(root, n)
            try:
                t = open(p, errors='replace').read()
            except OSError:
                continue
            files += 1; loc += t.count('\n'); chars += len(t)
g = json.load(open(os.path.join(log, 'grade.json')))
newp = [x for x in g if x['feature'] == f]
old = [x for x in g if x['feature'] != f]
fb = os.path.join(log, 'fails_before.json')
fbp = sum(x['passed'] for x in json.load(open(fb))) if os.path.exists(fb) else ''
row = dict(k=k, feature=f, cost_usd=res.get('total_cost_usd', ''), turns=res.get('num_turns', ''), tool_calls=calls,
           wall_s=open(os.path.join(log, 'wall_s')).read().strip(), output_tokens=u.get('output_tokens', ''),
           cache_read_tokens=u.get('cache_read_input_tokens', ''), new_tests_passed=f"{sum(x['passed'] for x in newp)}/{len(newp)}",
           earlier_tests_passed=f"{sum(x['passed'] for x in old)}/{len(old)}", new_tests_passing_before=fbp,
           code_files=files, code_lines=loc, code_tokens_est=chars // 4, stop=res.get('subtype', 'no result'))
json.dump(row, open(os.path.join(log, 'measures.json'), 'w'), indent=1)
new = not os.path.exists(summ)
with open(summ, 'a') as fo:
    if new:
        fo.write('\t'.join(row) + '\n')
    fo.write('\t'.join(str(v) for v in row.values()) + '\n')
print(json.dumps(row))
PY
rm -rf "$GB"
