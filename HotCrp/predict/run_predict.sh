#!/usr/bin/env bash
# run_predict.sh <spec_version> <k>   Spec-only prediction check for one feature (run in WSL).
# A fresh agent container sees only the sealed folder from make_inputs.py (specs <= k, users, tests without answers)
# and writes predictions.json. Output: HotCrp/predict/v<version>/<k>-<F>/ (prompt, predictions, transcript, cost).
# compare.py then sets the predictions against the recorded reference answers.
set -euo pipefail
VER=$1; K=$2; UPTO=${UPTO:-}   # UPTO=110: final-specs pass (output folder v<VER>final)
HERE=$(realpath "$(dirname "$0")"); HC=$(realpath "$HERE/..")
F=$(python3 -c "import json;print(json.load(open('$HC/tests2/features.json'))[$K]['id'])")
OUT=$HERE/v$VER${UPTO:+final}/$(printf '%03d' "$K")-$F; mkdir -p "$OUT"
W=$HOME/features/predict/v$VER${UPTO:+final}/$K/work
python3 "$HC/predict/make_inputs.py" "$K" "$W" $UPTO > "$OUT/inputs.txt"
if [ -n "$UPTO" ]; then P=$HERE/prompt_final.txt; else P=$HERE/prompt.txt; fi
sed "s/{F}/$F/g" "$P" > "$OUT/prompt.txt"
IMAGE=hotcrp-agent:1; MODEL=claude-opus-5-5
CREDS=/mnt/c/Users/$USER/.claude/.credentials.json
REDACT_LIST=$HOME/features/hotcrp-runs/redact.txt
C="hcpredict-v$VER${UPTO:+final}-$K"
trap 'docker rm -f "$C" >/dev/null 2>&1 || true' EXIT
chmod -R a+rwX "$W"
docker rm -f "$C" >/dev/null 2>&1 || true
docker run -d --name "$C" --network scb-cellnet --memory 4g -v "$(realpath "$CREDS")":/creds/credentials.json:ro -v "$W":/work \
  -e HOME=/agent-home -e HTTPS_PROXY=http://scb-egress-agent:8888 -e HTTP_PROXY=http://scb-egress-agent:8888 \
  -e https_proxy=http://scb-egress-agent:8888 -e http_proxy=http://scb-egress-agent:8888 \
  -e NO_PROXY=localhost,127.0.0.1 -e no_proxy=localhost,127.0.0.1 "$IMAGE" sleep infinity >/dev/null
docker exec --user 1000:1000 "$C" bash -c 'mkdir -p ~/.claude && cp /creds/credentials.json ~/.claude/.credentials.json && chmod 600 ~/.claude/.credentials.json'
S=$(date +%s)
set +e
timeout 90m docker exec -i --user 1000:1000 -w /work "$C" bash -c "claude -p \"\$(cat /dev/stdin)\" --model $MODEL \
   --strict-mcp-config --mcp-config '{\"mcpServers\":{}}' --output-format stream-json --verbose \
   --disallowedTools WebSearch WebFetch --disable-slash-commands --dangerously-skip-permissions" \
   < "$OUT/prompt.txt" > "$OUT/transcript.jsonl" 2> "$OUT/agent.stderr"
echo $? > "$OUT/agent_exit"; set -e
echo $(( $(date +%s) - S )) > "$OUT/wall_s"
docker rm -f "$C" >/dev/null
cp "$W/predictions.json" "$OUT/predictions.json" 2>/dev/null || echo '{}' > "$OUT/predictions.json"
python3 "$HERE/redact.py" "$OUT" "$REDACT_LIST"
python3 - "$OUT" <<'PY'
import json, sys, os
res = {}
for l in open(os.path.join(sys.argv[1], 'transcript.jsonl'), errors='replace'):
    try:
        e = json.loads(l)
    except ValueError:
        continue
    if e.get('type') == 'result':
        res = e
print(f"{os.path.basename(sys.argv[1])}: cost ${res.get('total_cost_usd', 0):.2f}, {res.get('subtype', 'no result')}")
open(os.path.join(sys.argv[1], 'cost_usd'), 'w').write(str(res.get('total_cost_usd', '')))
PY
