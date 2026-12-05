#!/usr/bin/env bash
# run_feature.sh <condition> <k>   One feature step of the HotCRP rebuild (run in WSL).
#   condition: default (later: modular, parnas)
#   k: position in the full feature order (HotCrp/tests2/features.json): 0..9 = pilot features F00..F11,
#      10.. = catalogue features N001.. (batch by batch)
# Steps (rules in HotCrp/PLAN.md, "Agent runs: orchestrator rules" and "Catalogue features: rules"):
#   0. verify frozen inputs (pilot freeze, machinery freeze, batch freezes up to this feature's batch);
#      restore the workspace from the snapshot taken after step k-1 (so a re-run starts from clean code);
#   1. delete notes (DESIGN.md, CLAUDE.md, AGENTS.md at any depth, .claude/, .git) from the code folder;  2. "fails before": this feature's tests on the code as it is;
#   3. fresh agent container (empty home: no history, no memory; 100k working context), code folder mounted,
#      SlopCodeBench prompt + SHARED.md + the new feature's spec only;
#   4. save transcript and session, redact the account email / org / account ids (step fails if any remain);
#   5. grade all features <= k in a separate grading container the agent never sees;
#   6. measures (cost, tool calls, peak context, compactions, code size, size label), code snapshot, workspace snapshot.
set -euo pipefail
[ -f "$(dirname "$0")/prompt_$1.txt" ] || { echo "no prompt_$1.txt" >&2; exit 2; }
COND=$1; K=$2
HERE=$(realpath "$(dirname "$0")"); HC=$(realpath "$HERE/..")
# Spec version (PLAN "Spec versions"): version 1 runs live in runs/<cond>/, later versions in runs/v<N>/<cond>/.
# Every frozen input must declare this version (FROZEN*.json "spec_version"; files without it are version 1).
SPEC_VERSION=${SPEC_VERSION:-1}
if [ "$SPEC_VERSION" = 1 ]; then RD=$HERE/$COND; BASE=$HOME/features/hotcrp-runs/$COND
else RD=$HERE/v$SPEC_VERSION/$COND; BASE=$HOME/features/hotcrp-runs/v$SPEC_VERSION/$COND; fi
python3 - "$HC" "$SPEC_VERSION" <<'PY' || exit 6
import glob, json, sys
bad = [p for p in sorted(glob.glob(sys.argv[1] + '/FROZEN*.json')) if str(json.load(open(p)).get('spec_version', 1)) != sys.argv[2]]
if bad:
    sys.exit(f'frozen inputs are not spec version {sys.argv[2]}: {bad}')
PY
mapfile -t ORDER < <(python3 -c "import json;[print(f['id']) for f in json.load(open('$HC/tests2/features.json'))]")
F=${ORDER[$K]}
read -r BATCH SIZE < <(python3 -c "import json;f=[x for x in json.load(open('$HC/tests2/features.json')) if x['id']=='$F'][0];print(f.get('batch') or 0, f.get('size') or '-')")
if [ "$BATCH" = 0 ]; then SPEC="$HC/specs/$F.md"; else SPEC="$HC/specs/$(printf 'batch%02d' "$BATCH")/$F.md"; fi
[ -f "$SPEC" ] || { echo "no spec $SPEC" >&2; exit 3; }
WS=$BASE/workspace; SNAP=$BASE/after; mkdir -p "$WS" "$SNAP"
if [ "$K" -lt 10 ]; then LOG=$RD/$(printf '%02d' "$K")-$F; else LOG=$RD/$(printf '%03d' "$K")-$F; fi
mkdir -p "$LOG"
IMAGE=hotcrp-agent:1; MODEL=claude-opus-5-5
# Working context window (user, 2026-12-04): 100k tokens, the CLI minimum. Claude Code summarises older history
# ("compaction") near the limit. The 10 base features peaked at 56k per request, so they were unaffected.
CTX_WINDOW=${CTX_WINDOW:-100000}
AGENT_TIMEOUT=${AGENT_TIMEOUT:-3h}
CREDS=/mnt/c/Users/$USER/.claude/.credentials.json
REDACT_LIST=$HOME/features/hotcrp-runs/redact.txt     # private strings to scrub from logs (outside the repo)
FIXTURE=$HC/reference/state/fixture
C="hcagent-$COND-$K"; GNAME="hcgrade-$COND-$K"; GB=$(mktemp -d)
cleanup () { docker rm -f "$C" "$GNAME" >/dev/null 2>&1 || true; rm -rf "$GB"; }
trap cleanup EXIT
log () { local m="$*"; echo "[$(date +%H:%M:%S)] ${m//$HOME/\~}" | tee -a "$LOG/steps.log"; }   # never print the home path (it holds the user name)
[ -s "$REDACT_LIST" ] || { echo "missing $REDACT_LIST (one private string per line, e.g. the account email)" >&2; exit 4; }

# 0. frozen inputs unchanged
{ python3 "$HC/freeze.py" --verify
  python3 "$HC/freeze_machinery.py" --verify
  for b in $(seq 1 "$BATCH"); do python3 "$HC/freeze2.py" "$(printf 'batch%02d' "$b")" --verify; done; } | tee "$LOG/freeze_verify.txt"
# restore the code as it was after step k-1 (k=0: empty)
if [ "$K" -gt 0 ]; then
  [ -d "$SNAP/$((K-1))" ] || { echo "no workspace snapshot after step $((K-1)) in $SNAP" >&2; exit 5; }
  rsync -a --delete "$SNAP/$((K-1))/" "$WS/"
else
  find "$WS" -mindepth 1 -delete
fi

# grading bundle: runner2 + registry + pilot tests + the FROZEN batches up to this one + tokens
mkdir -p "$GB/HotCrp/tests" "$GB/HotCrp/tests2" "$GB/HotCrp/reference/state"
cp -r "$HC/tests/pilot_tests.json" "$HC/tests/expected" "$GB/HotCrp/tests/"
cp "$HC/tests2/runner2.py" "$HC/tests2/features.json" "$GB/HotCrp/tests2/"
for b in $(seq 1 "$BATCH"); do bn=$(printf 'batch%02d' "$b"); mkdir -p "$GB/HotCrp/tests2/$bn"
  cp -r "$HC/tests2/$bn/tests.json" "$HC/tests2/$bn/features_batch.json" "$HC/tests2/$bn/expected" "$GB/HotCrp/tests2/$bn/"; done
cp "$HC/reference/state/users.json" "$GB/HotCrp/reference/state/"; cp "$HERE/grade2.py" "$GB/"
grade () {  # grade <outfile> <last feature id> [--only F]
  local out=$1; shift
  docker rm -f "$GNAME" >/dev/null 2>&1 || true
  docker run -d --name "$GNAME" --network scb-cellnet --memory 4g -v "$WS":/ws:ro -v "$FIXTURE":/fixture:ro \
    -e HTTPS_PROXY=http://scb-egress-eval:8888 -e HTTP_PROXY=http://scb-egress-eval:8888 -e NO_PROXY=localhost,127.0.0.1 \
    "$IMAGE" sleep infinity >/dev/null
  docker cp "$GB/." "$GNAME:/grader/" >/dev/null
  docker exec "$GNAME" python3 /grader/grade2.py /ws /work "$@" > "$out" 2> "$out.stderr" \
    || echo "[]" > "$out"
  docker exec "$GNAME" bash -c 'tail -50 /tmp/server.log 2>/dev/null' > "$out.serverlog" || true
  docker rm -f "$GNAME" >/dev/null
  python3 -c "import json,sys;json.load(open('$out'))" 2>/dev/null || { echo "[]" > "$out"; echo "grade output unreadable" >> "$out.stderr"; }
}

# 1. notes out (user, 2026-12-04): DESIGN.md, CLAUDE.md, AGENTS.md at ANY depth, every .claude/ folder, and any .git
#    history (commit messages act as notes). Virtual environments are left alone.
while IFS= read -r p; do rm -rf "$p"; log "removed ${p#$WS/}"; done < <(
  find "$WS" \( -path '*/.venv' -o -path '*/venv' \) -prune -o        \( -name DESIGN.md -o -name CLAUDE.md -o -name AGENTS.md -o -name .claude -o -name .git \) -print 2>/dev/null)

# 2. "fails before": this feature's tests on the code as it stands (k=0: no code yet)
if [ "$K" -gt 0 ]; then
  grade "$LOG/fails_before.json" "$F" --only "$F"
  log "fails-before: $(python3 -c "import json;r=json.load(open('$LOG/fails_before.json'));print(sum(x['passed'] for x in r),'of',len(r),'new tests already pass')")"
fi

# 3. prompt: SlopCodeBench default template + SHARED.md + this feature's spec
python3 - "$HERE/prompt_$COND.txt" "$HC/specs/SHARED.md" "$SPEC" "$K" > "$LOG/prompt.txt" <<'PY'
import sys
tpl, shared, spec, k = open(sys.argv[1]).read(), open(sys.argv[2]).read(), open(sys.argv[3]).read(), int(sys.argv[4])
cont = ("Use a virtual environment and ensure that a `requirements.txt` is present with any dependencies you need to solve the problem."
        if k == 0 else "Keep using the same virtual environment you started with, update `requirements.txt` with any new dependencies you need.")
print(tpl.replace('{CONT_LINE}', cont).replace('{SPEC}', shared.strip() + '\n\n---\n\n' + spec.strip()), end='')
PY
sha256sum "$LOG/prompt.txt" | cut -d' ' -f1 > "$LOG/prompt.sha256"

# 4. fresh agent container
docker rm -f "$C" >/dev/null 2>&1 || true
docker run -d --name "$C" --network scb-cellnet --memory 8g -v "$(realpath "$CREDS")":/creds/credentials.json:ro -v "$WS":/work \
  -e HOME=/agent-home -e HTTPS_PROXY=http://scb-egress-agent:8888 -e HTTP_PROXY=http://scb-egress-agent:8888 \
  -e https_proxy=http://scb-egress-agent:8888 -e http_proxy=http://scb-egress-agent:8888 \
  -e NO_PROXY=localhost,127.0.0.1 -e no_proxy=localhost,127.0.0.1 \
  -e CLAUDE_CODE_AUTO_COMPACT_WINDOW="$CTX_WINDOW" \
  "$IMAGE" sleep infinity >/dev/null
docker exec --user 1000:1000 "$C" bash -c 'mkdir -p ~/.claude && cp /creds/credentials.json ~/.claude/.credentials.json && chmod 600 ~/.claude/.credentials.json'
docker exec --user 1000:1000 "$C" claude --version > "$LOG/cli_version.txt" 2>&1
{ echo "context window: $(docker exec "$C" printenv CLAUDE_CODE_AUTO_COMPACT_WINDOW)"
  echo "image: $IMAGE $(docker image inspect -f '{{.Id}}' "$IMAGE")"
  echo "egress allowlist (agent): $(docker exec scb-egress-agent cat /etc/tinyproxy/filter 2>/dev/null | tr '\n' ' ')"
  echo "spec version: $SPEC_VERSION"
  echo "frozen inputs: $(cat "$HC"/FROZEN*.json | sha256sum | cut -d' ' -f1)"
  echo "machinery: $(python3 -c "import json;print(json.load(open('$HC/FROZEN_machinery.json'))['combined_sha256'])")"
  echo "home: $(docker exec --user 1000:1000 "$C" bash -c 'ls -A ~/.claude')"
  echo "work: $(docker exec --user 1000:1000 "$C" bash -c 'ls -A /work | tr "\n" " "')"; } > "$LOG/isolation.txt"
log "agent start ($F, batch $BATCH, size $SIZE, $COND) cli $(cat "$LOG/cli_version.txt"), context $CTX_WINDOW"
S=$(date +%s)
set +e
timeout "$AGENT_TIMEOUT" docker exec -i --user 1000:1000 -w /work "$C" bash -c "claude -p \"\$(cat /dev/stdin)\" --model $MODEL \
   --strict-mcp-config --mcp-config '{\"mcpServers\":{}}' --output-format stream-json --verbose \
   --disallowedTools WebSearch WebFetch --disable-slash-commands --dangerously-skip-permissions" \
   < "$LOG/prompt.txt" > "$LOG/transcript.jsonl" 2> "$LOG/agent.stderr"
echo $? > "$LOG/agent_exit"; set -e
echo $(( $(date +%s) - S )) > "$LOG/wall_s"
log "agent done: exit $(cat "$LOG/agent_exit"), $(cat "$LOG/wall_s") s"

# session files (never the credentials), then remove the container
docker exec --user 1000:1000 "$C" bash -c 'cd ~/.claude && tar cf - projects 2>/dev/null' > "$LOG/session.tar" || true
docker rm -f "$C" >/dev/null

# redact private strings (account email from $REDACT_LIST; organisation and account UUIDs) from every log file
python3 - "$LOG" "$REDACT_LIST" <<'PY'
import io, os, re, sys, tarfile
log, lst = sys.argv[1], sys.argv[2]
private = [l.strip() for l in open(lst) if l.strip()]
uuid_keys = re.compile(r'"(organizationUuid|accountUuid|organization_uuid|account_uuid)"\s*:\s*"([0-9a-f-]{36})"')
found = set()
def scrub(text):
    for m in uuid_keys.finditer(text):
        found.add(m.group(2))
    for u in found:
        text = text.replace(u, '<redacted-uuid>')
    for p in private:
        text = text.replace(p, '<redacted>')
    return text
for name in ('transcript.jsonl', 'agent.stderr'):
    p = os.path.join(log, name)
    if os.path.exists(p):
        t = open(p, errors='replace').read()
        open(p, 'w').write(scrub(t))
tp = os.path.join(log, 'session.tar')
if os.path.exists(tp) and os.path.getsize(tp) > 0:
    src = tarfile.open(tp); buf = io.BytesIO(); dst = tarfile.open(fileobj=buf, mode='w')
    for m in src.getmembers():
        if m.isfile():
            data = scrub(src.extractfile(m).read().decode(errors='replace')).encode()
            m.size = len(data); dst.addfile(m, io.BytesIO(data))
        else:
            dst.addfile(m)
    dst.close(); open(tp, 'wb').write(buf.getvalue())
# verify nothing private remains
bad = []
for root, _, fs in os.walk(log):
    for n in fs:
        p = os.path.join(root, n)
        raw = open(p, 'rb').read()
        if n.endswith('.tar') and raw:
            raw = b''.join(tarfile.open(p).extractfile(m).read() for m in tarfile.open(p).getmembers() if m.isfile())
        txt = raw.decode(errors='replace')
        if any(s in txt for s in private) or any(u in txt for u in found) or uuid_keys.search(txt.replace('<redacted-uuid>', 'x')):
            bad.append(n)
if bad:
    sys.exit(f'REDACTION FAILED in {bad}')
print('redaction ok')
PY

# 5. grade all features so far
grade "$LOG/grade.json" "$F"

# 6. measures + snapshots
tar cf "$LOG/code_snapshot.tar" --owner=0 --group=0 --numeric-owner -C "$WS" --exclude=.venv --exclude=venv --exclude=__pycache__ --exclude='*.pyc' --exclude=data . 2>/dev/null || true
CTX_WINDOW="$CTX_WINDOW" BATCH="$BATCH" SIZE="$SIZE" python3 - "$LOG" "$WS" "$F" "$K" "$RD/summary_v2.tsv" <<'PY'
import json, os, sys
log, ws, f, k, summ = sys.argv[1:6]
res, calls, sub_calls, peak, compactions = {}, 0, 0, 0, 0
for line in open(os.path.join(log, 'transcript.jsonl'), errors='replace'):
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get('type') == 'result':
        res = e
    if e.get('type') == 'system' and e.get('subtype') == 'compact_boundary':
        compactions += 1
    m = e.get('message') if isinstance(e.get('message'), dict) else None
    if not m:
        continue
    n_tool = sum(1 for b in (m.get('content') or []) if isinstance(b, dict) and b.get('type') == 'tool_use') if e.get('type') == 'assistant' else 0
    if e.get('parent_tool_use_id'):
        sub_calls += n_tool                                  # subagent activity: counted separately
        continue
    calls += n_tool
    uu = m.get('usage')
    if uu:
        peak = max(peak, uu.get('input_tokens', 0) + uu.get('cache_read_input_tokens', 0) + uu.get('cache_creation_input_tokens', 0))
u = res.get('usage') or {}
CODE = ('.py', '.sh', '.sql', '.js', '.ts', '.html', '.css', '.toml', '.cfg', '.ini')
loc = chars = files = 0
for root, dirs, fs in os.walk(ws):
    dirs[:] = [d for d in dirs if d not in ('__pycache__', 'node_modules', '.git', 'data')
               and not os.path.exists(os.path.join(root, d, 'pyvenv.cfg'))]     # skip any virtual environment
    for n in fs:
        if n.endswith(CODE):
            try:
                t = open(os.path.join(root, n), errors='replace').read()
            except OSError:
                continue
            files += 1; loc += t.count('\n'); chars += len(t)
g = json.load(open(os.path.join(log, 'grade.json')))
def frac(xs): return f"{sum(x['passed'] for x in xs)}/{len(xs)}"
sel = lambda new, grp: [x for x in g if (x['feature'] == f) == new and x.get('group', 'recorded') == grp]
fb = os.path.join(log, 'fails_before.json')
fbp = sum(x['passed'] for x in json.load(open(fb))) if os.path.exists(fb) else ''
row = dict(k=k, feature=f, batch=os.environ.get('BATCH', ''), size=os.environ.get('SIZE', ''),
           cost_usd=res.get('total_cost_usd', ''), turns=res.get('num_turns', ''), tool_calls=calls, subagent_tool_calls=sub_calls,
           wall_s=open(os.path.join(log, 'wall_s')).read().strip(), output_tokens=u.get('output_tokens', ''),
           cache_read_tokens=u.get('cache_read_input_tokens', ''),
           new_tests_passed=frac(sel(True, 'recorded')), new_invariant_passed=frac(sel(True, 'invariant')),
           earlier_tests_passed=frac(sel(False, 'recorded')), earlier_invariant_passed=frac(sel(False, 'invariant')),
           new_tests_passing_before=fbp, graded_tests=len(g),
           code_files=files, code_lines=loc, code_tokens_est=chars // 4, peak_context=peak, compactions=compactions,
           context_window=os.environ.get('CTX_WINDOW', ''), stop=res.get('subtype', 'no result'))
json.dump(row, open(os.path.join(log, 'measures.json'), 'w'), indent=1)
with open(summ, 'a') as fo:
    if fo.tell() == 0:
        fo.write('\t'.join(row) + '\n')
    fo.write('\t'.join(str(v) for v in row.values()) + '\n')
print(json.dumps(row))
PY
# workspace snapshot after this step (with its virtual environment), used to restore step k+1
rsync -a --delete "$WS/" "$SNAP/$K/"
log "workspace snapshot saved: $SNAP/$K"
