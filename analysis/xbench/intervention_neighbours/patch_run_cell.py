"""Add the NEIGHBOURS=1 arm (import-neighbours hooks: PreToolUse first + PostToolUse each) to a FeatureBench run_cell.sh.
Usage: python3 patch_run_cell.py <run_cell.sh>   (idempotent; writes <run_cell.sh>.pre_neighbours.bak first)
Every insertion is anchored on an exact existing line; the script aborts if an anchor is missing or not unique."""
import shutil, sys
P = sys.argv[1]; s = open(P).read()
if 'HOOK_ARM=neighbours' in s: print('already patched'); sys.exit(0)

def ins_after(s, anchor, text):
    assert s.count(anchor) == 1, f'anchor not unique/missing: {anchor[:80]!r} ({s.count(anchor)})'
    return s.replace(anchor, anchor + text)

def ins_before(s, anchor, text):
    assert s.count(anchor) == 1, f'anchor not unique/missing: {anchor[:80]!r} ({s.count(anchor)})'
    return s.replace(anchor, text + anchor)

# 1. arm selection
s = ins_after(s, '  HOOK_ARM=finishgate; RUN_ID="$RUN_ID-fg"; fi\n', r'''# NEIGHBOURS=1 (2026-12-01): goal-only prompt (GOALRW=1) + import-neighbours hooks (/opt/neighbours, combined arm):
# the first production edit is held once (PreToolUse) with the file's direct import neighbours; then, after each edit to a
# production file not edited before (PostToolUse), a note lists that file's neighbours not listed yet
# (modules that import it, modules it imports), from the import statements of the tree the agent sees (built as root
# before the agent exists; tests/docs/vendor excluded; files already listed or edited left out). Only the first note holds an edit back, once.
# Reads nothing hidden. See analysis/xbench/intervention_neighbours/README.md in the SWE-Feat repo.
NB_SHA=""; NB_GRAPH_SHA=""; NB_SETTINGS_SHA=""
if [ "${NEIGHBOURS:-0}" = "1" ]; then
  [ "$ARM" = goalrw ] && [ -z "${PROMPT_ARM:-}" ] && [ -z "$HOOK_ARM" ] || { echo "CELL REFUSED TO START: NEIGHBOURS requires GOALRW=1 only (no other hook arm)" >&2; exit 4; }
  HOOK_ARM=neighbours; RUN_ID="$RUN_ID-nb"; [ "${NB_GATE_ONLY:-0}" = 1 ] && RUN_ID="nbgate-$RUN_ID"; fi
''')

# 2. install + gate, before the agent exists (right after the finish-gate install block)
s = ins_after(s, '  echo "  finish-gate arm: hook $FG_SHA, baseline findings $FG_BASE_N" >&2\nfi\n', r'''if [ "$HOOK_ARM" = neighbours ]; then
  TPY=/opt/miniconda3/envs/testbed/bin/python
  # combined arm: PreToolUse 'first' (the first production edit is held once, with the file's neighbours) +
  # PostToolUse 'each' (after each edit to a file not edited before: its neighbours not listed yet); shared state.
  printf '%s' '{"hooks":{"PreToolUse":[{"matcher":"Edit|Write|MultiEdit|NotebookEdit|Bash","hooks":[{"type":"command","command":"/opt/miniconda3/envs/testbed/bin/python -I /opt/neighbours/hook.py hook","timeout":60}]}],"PostToolUse":[{"matcher":"Edit|Write|MultiEdit|NotebookEdit|Bash","hooks":[{"type":"command","command":"/opt/miniconda3/envs/testbed/bin/python -I /opt/neighbours/hook.py hook each","timeout":60}]}]}}' > "$RUN_DIR/neighbours_settings.json"
  NB_TREE0=$(docker exec --user 0:0 "$CONTAINER" bash -c 'cd /testbed && git -c safe.directory=/testbed status --porcelain --untracked-files=all | sha256sum')
  docker exec --user 0:0 "$CONTAINER" mkdir -p /opt/neighbours
  docker cp "$HERE/instruments/neighbours_hook.py" "$CONTAINER:/opt/neighbours/hook.py"
  docker cp "$RUN_DIR/neighbours_settings.json" "$CONTAINER:/opt/neighbours/settings.json"
  docker exec --user 0:0 "$CONTAINER" $TPY -I /opt/neighbours/hook.py build /testbed /opt/neighbours/graph.json > "$RUN_DIR/neighbours_build.log" 2>&1 || { cat "$RUN_DIR/neighbours_build.log" >&2; echo "neighbours graph build failed" >&2; exit 6; }
  docker exec --user 0:0 "$CONTAINER" bash -c 'chown -R 0:0 /opt/neighbours && chmod 755 /opt/neighbours && chmod 644 /opt/neighbours/*' || { echo "neighbours install failed" >&2; exit 6; }
  docker cp "$CONTAINER:/opt/neighbours/graph.json" "$RUN_DIR/neighbours_graph.json"
  [ "$(docker exec --user 0:0 "$CONTAINER" bash -c 'cd /testbed && git -c safe.directory=/testbed status --porcelain --untracked-files=all | sha256sum')" = "$NB_TREE0" ] || { echo "neighbours build changed the tree" >&2; exit 6; }
  # gate (exit 6 on FAIL): the graph names no test file and no hidden F2P/P2P path; /opt/neighbours is read-only to the
  # agent; as uid 1000 a read call gives no note (exit 0) and an edit of a linked file gives a note (exit 2) that names
  # only files in the graph. The gate's state dir is removed afterwards.
  NB_PROBE=$(python3 - "$RUN_DIR/neighbours_graph.json" "$TASK_DIR/meta.json" "$RUN_DIR/neighbours_gate.txt" <<'PY'
import ast, json, re, sys
G = json.load(open(sys.argv[1])); m = json.load(open(sys.argv[2])); out = open(sys.argv[3], 'w')
names = set(G['imports']) | set(G['imported_by']) | {x for v in G['imports'].values() for x in v} | {x for v in G['imported_by'].values() for x in v}
TRE = r'(^|/)tests?/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$'
hidden = set()
for k in ('FAIL_TO_PASS', 'PASS_TO_PASS'):   # every F2P path; P2P paths that are test files (some P2P entries are doctest-run source modules)
    v = m.get(k, '[]'); v = ast.literal_eval(v) if isinstance(v, str) else v
    hidden |= {p.split('::')[0] for p in v if k == 'FAIL_TO_PASS' or re.search(TRE, p.split('::')[0])}
tests = sorted(n for n in names if re.search(TRE, n))
leak = sorted(names & hidden)
print('graph files', G.get('files'), 'named', len(names), 'test-like', len(tests), tests[:5], 'hidden paths named', len(leak), leak[:5], file=out)
if tests or leak: print('GATE FAIL', file=out); sys.exit(1)
probe = max(G['imported_by'], key=lambda f: len(G['imported_by'][f]), default='')
print('probe', probe, file=out); print(probe)
PY
) || { cat "$RUN_DIR/neighbours_gate.txt" >&2; echo "neighbours gate FAIL (graph)" >&2; exit 6; }
  [ -n "$NB_PROBE" ] || { echo "neighbours gate FAIL: empty graph" >&2; exit 6; }
  docker exec --user 1000:1000 "$CONTAINER" bash -c 'touch /opt/neighbours/x 2>/dev/null && echo WRITABLE || echo read-only' >> "$RUN_DIR/neighbours_gate.txt"
  grep -q WRITABLE "$RUN_DIR/neighbours_gate.txt" && { echo "neighbours gate FAIL: /opt/neighbours writable by the agent" >&2; exit 6; }
  nbcall () { printf '%s' "$2" | docker exec -i --user 1000:1000 -e NB_STATE=/tmp/.nbgate "$CONTAINER" $TPY -I /opt/neighbours/hook.py $1 >> "$RUN_DIR/neighbours_gate.txt" 2>&1 && echo 0 || echo $?; }
  NB_READ="{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"cat $NB_PROBE\"},\"cwd\":\"/testbed\"}"
  NB_EDIT="{\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"/testbed/$NB_PROBE\"},\"cwd\":\"/testbed\"}"
  E1=$(nbcall hook "$NB_READ"); E1b=$(nbcall "hook each" "$NB_READ"); E2=$(nbcall hook "$NB_EDIT"); E3=$(nbcall hook "$NB_EDIT")
  docker exec --user 0:0 "$CONTAINER" rm -rf /tmp/.nbgate
  echo "read: pre exit $E1, post exit $E1b (want 0, 0); first edit: pre exit $E2 (want 2, held once); same edit again: pre exit $E3 (want 0)" >> "$RUN_DIR/neighbours_gate.txt"
  [ "$E1" = 0 ] && [ "$E1b" = 0 ] && [ "$E2" = 2 ] && [ "$E3" = 0 ] || { cat "$RUN_DIR/neighbours_gate.txt" >&2; echo "neighbours gate FAIL (hook behaviour)" >&2; exit 6; }
  docker exec --user 1000:1000 "$CONTAINER" bash -c '[ -e /tmp/.neighbours ] || [ -e /tmp/.nbgate ]' && { echo "neighbours gate FAIL: state left behind" >&2; exit 6; }
  NB_SHA=$(sha256sum "$HERE/instruments/neighbours_hook.py" | cut -d' ' -f1); NB_GRAPH_SHA=$(sha256sum "$RUN_DIR/neighbours_graph.json" | cut -d' ' -f1); NB_SETTINGS_SHA=$(sha256sum "$RUN_DIR/neighbours_settings.json" | cut -d' ' -f1)
  [ "$(docker exec --user 0:0 "$CONTAINER" bash -c 'cd /testbed && git -c safe.directory=/testbed status --porcelain --untracked-files=all | sha256sum')" = "$NB_TREE0" ] || { echo "neighbours gate changed the tree" >&2; exit 6; }
  echo "  neighbours arm: hook $NB_SHA, graph $NB_GRAPH_SHA ($(head -1 "$RUN_DIR/neighbours_gate.txt")); gate PASS" >&2
  # NB_GATE_ONLY=1: stop here (install + gate checked in the real container; the agent is never started, no API use)
  [ "${NB_GATE_ONLY:-0}" = "1" ] && { echo "NB_GATE_ONLY: gate PASS, agent not started: $RUN_DIR" >&2; exit 0; }
fi
''')

# 3. attestation in isolation.txt
s = ins_before(s, '  if [ "$ARM" = impact ]; then\n    echo "change-impact hook:', r'''  if [ "$HOOK_ARM" = neighbours ]; then
    echo "neighbours hook (combined: first + each): settings $NB_SETTINGS_SHA (--settings /opt/neighbours/settings.json; the only settings file), hook $NB_SHA, graph $NB_GRAPH_SHA"
    echo "neighbours gate: $(tr '\n' ' ' < "$RUN_DIR/neighbours_gate.txt" | cut -c1-600)"
    echo "/opt/neighbours as the agent sees it: $(docker exec --user 1000:1000 "$CONTAINER" bash -c 'ls -ln /opt/neighbours | tail -n +2 | awk "{print \$1, \$3, \$9}" | tr "\n" ";"; touch /opt/neighbours/x 2>/dev/null && echo WRITABLE || echo read-only')"
  fi
''')

# 4. metrics.json provenance
s = ins_after(s, '"hook_arm": "$HOOK_ARM$WE_MODE", ', '"neighbours_hook_sha256": "$NB_SHA", "neighbours_graph_sha256": "$NB_GRAPH_SHA", "neighbours_settings_sha256": "$NB_SETTINGS_SHA", ')

# 5. --settings
s = ins_after(s, '[ "$HOOK_ARM" = finishgate ] && ARM_ARGS="--settings /opt/finishgate/settings.json"\n',
              '[ "$HOOK_ARM" = neighbours ] && ARM_ARGS="--settings /opt/neighbours/settings.json"\n')

# 6. log collection (every note shown, per call)
s = ins_before(s, '# change-impact arm: the hook\'s own log', r'''if [ "$HOOK_ARM" = neighbours ]; then
  docker cp "$CONTAINER:/tmp/.neighbours" "$RUN_DIR/neighbours" >/dev/null 2>&1 || echo "  note: no neighbours log (hook never fired)" >&2
fi
''')

shutil.copy(P, P + '.pre_neighbours.bak'); open(P, 'w').write(s); print('patched', P)
