import pathlib, shutil
P = pathlib.Path('$HOME/features/SWE-Feat/deepswe/harness/run_cell.sh'); s = P.read_text()
assert 'BRANCH_FROM' not in s, 'already patched'
shutil.copy(P, str(P) + '.pre_branch.bak')
def rep(old, new):
    global s; assert s.count(old) == 1, old[:60]; s = s.replace(old, new)
# 1. arm name + prompt for branch cells (before RUN_DIR exists)
rep('PROMPT_SHA=$(sha256sum "$PROMPT" | cut -d\' \' -f1); SESSION_ID=',
 '# BRANCH_FROM=<run dir> (2026-11-30): start from that run\'s FAILED round 0 instead of a new one (see branch block below).\n'
 'if [ -n "${BRANCH_FROM:-}" ]; then [ "$ARM" = baseline ] || { echo "BRANCH_FROM runs on the baseline arm only" >&2; exit 1; }\n'
 '  case "${BRANCH_ARM:-}" in \'\'|*[!a-z0-9_]*) echo "bad BRANCH_ARM" >&2; exit 1;; esac\n'
 '  case "${BRANCH_MODE:-}" in resume|fresh_keep|fresh_reset) ;; *) echo "bad BRANCH_MODE" >&2; exit 1;; esac\n'
 '  [ -f "${BRANCH_MSG:-}" ] || { echo "no BRANCH_MSG file" >&2; exit 1; }\n'
 '  ARM="br_$BRANCH_ARM"; PROMPT="$BRANCH_MSG"; RUN_ID="$RUN_ID-$ARM"; fi\n'
 'PROMPT_SHA=$(sha256sum "$PROMPT" | cut -d\' \' -f1); SESSION_ID=')
# 2. set up the branch right before the loop
rep('# ---- 3. run-to-acceptance loop',
 '# ---- 2c. branch: the source run\'s round-0 tree (and, for resume, its session cut at the end of round 0) ----------------\n'
 '# resume: same session, BRANCH_MSG as the retry message. fresh_keep: round-0 tree kept, new session with BRANCH_MSG as its\n'
 '# prompt. fresh_reset: pristine tree, new session (a new first attempt whose prompt is BRANCH_MSG). Exactly one round.\n'
 'BR_ON=0\n'
 'if [ -n "${BRANCH_FROM:-}" ]; then BR_ON=1; BR_DIR="$RUN_DIR/branch"; mkdir -p "$BR_DIR"\n'
 '  python3 "$HERE/instruments/branch/branch_prep.py" "$BRANCH_FROM" "$BR_DIR" > "$BR_DIR/prep.log" 2>&1 || { echo "branch prep failed: $(tail -2 "$BR_DIR/prep.log")" >&2; exit 7; }\n'
 '  cp -f "$BRANCH_MSG" "$BR_DIR/msg.txt"; printf \'{"from": "%s", "mode": "%s", "arm": "%s"}\n\' "$BRANCH_FROM" "$BRANCH_MODE" "$BRANCH_ARM" > "$BR_DIR/branch.json"\n'
 '  if [ "$BRANCH_MODE" != fresh_reset ]; then\n'
 '    docker cp "$BR_DIR/r00.diff.patch" "$CONTAINER:/tmp/.branch.patch"; docker exec --user 0:0 "$CONTAINER" chown 1000:1000 /tmp/.branch.patch\n'
 '    docker exec --user 1000:1000 "$CONTAINER" bash -c "cd $WORK && git apply --whitespace=nowarn /tmp/.branch.patch && rm -f /tmp/.branch.patch" || { echo "branch: round-0 diff did not apply" >&2; exit 7; }\n'
 '  fi\n'
 '  if [ "$BRANCH_MODE" = resume ]; then SESSION_ID=$(cat "$BR_DIR/session_id"); PD="/agent-home/.claude/projects/$(echo "$WORK" | sed \'s#/#-#g\')"\n'
 '    docker exec --user 1000:1000 "$CONTAINER" mkdir -p "$PD"; docker cp "$BR_DIR/session/." "$CONTAINER:$PD/"\n'
 '    docker exec --user 0:0 "$CONTAINER" chown -R 1000:1000 /agent-home/.claude/projects; fi\n'
 '  echo "  branch: $BRANCH_ARM ($BRANCH_MODE) from $(basename "$BRANCH_FROM"): $(cat "$BR_DIR/prep.log")" >&2\n'
 'fi\n\n'
 '# ---- 3. run-to-acceptance loop')
# 3. start at round 1, one round only
rep(r"printf 'round\tkind\taccept",
 '[ "$BR_ON" = 1 ] && { ROUND=1; BLIND=1; }\n' + r"printf 'round\tkind\taccept")
rep('  else KIND=blind; PF="$HERE/blind_msg.txt"; CLI_ARGS=(--resume "$SESSION_ID"); fi\n',
 '  else KIND=blind; PF="$HERE/blind_msg.txt"; CLI_ARGS=(--resume "$SESSION_ID"); fi\n'
 '  if [ "$BR_ON" = 1 ] && [ "$ROUND" = 1 ]; then KIND=branch; PF="$BR_DIR/msg.txt"\n'
 '    if [ "$BRANCH_MODE" = resume ]; then CLI_ARGS=(--resume "$SESSION_ID"); else CLI_ARGS=(--session-id "$SESSION_ID"); fi; fi\n')
# 4. cost of a missing round 0 must not abort the cell
rep('COST_ATTEMPT1=$(python3 "$HERE/cell_cost.py" "$RUN_DIR" 0);', 'COST_ATTEMPT1=$(python3 "$HERE/cell_cost.py" "$RUN_DIR" 0 2>/dev/null || echo "");')
P.write_text(s); print('patched')
