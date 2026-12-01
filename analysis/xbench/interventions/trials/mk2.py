import pathlib
p = pathlib.Path('$SCRATCH/trials/ds_trials2.sh'); s = p.read_text()
def rep(a, b):
    global s; assert s.count(a) == 1, a[:50]; s = s.replace(a, b)
rep('# One cell at a time; resumable (a recorded task/arm is skipped). ARMS="..." restricts the arms.',
    '# v2 (user 2026-11-30: prioritise by value per token): order A3, oracle, A6, A5, A4, A7, edges, ledger, literal, specfirst.\n'
    '# Non-oracle trials run only on the 6 tasks fixable from visible information; gql, helm, pest (ceiling) get the oracle only.\n'
    '# A cell whose run already completed but was not recorded (its driver was stopped) is adopted, not re-run.\n'
    '# One cell at a time; resumable (a recorded task/arm is skipped). ARMS="..." restricts the arms.')
rep('ARMS="${ARMS:-A1 A5 A6 A7 A4 A3 ledger literal specfirst edges oracle}"',
    'ARMS="${ARMS:-A3 oracle A6 A5 A4 A7 edges ledger literal specfirst}"\n'
    'FIX="fd-deterministic-multi-key-sorting ipython-session-bundle-replay oxvg-structural-selector-preservation textual-kitty-key-phases csstree-shorthand-expansion-compression termenv-preserve-ansi-resets"\n'
    'tasks_for () { [ "$1" = oracle ] && echo "$T" || echo "$FIX"; }')
rep('''  CL="runs/cell-br_$a-$t-s1.log"; log "##### trial $a ($m) $t"; CSTART=$(date -Iseconds)
  env MAX_ROUNDS=1 MEM=8g MAX_USD=20 BRANCH_FROM="$src" BRANCH_ARM="$a" BRANCH_MODE="$m" BRANCH_MSG="$DS/$f" ./run_cell.sh "$t" 1 > "$CL" 2>&1; rc=$?''',
    '''  CL="runs/cell-br_$a-$t-s1.log"
  if [ -f "$CL" ] && grep -q '^cell complete: ' "$CL" && ! grep -qF "$(sed -n 's/^cell complete: //p' "$CL" | tail -1)" $DARM; then
    log "##### trial $a ($m) $t: adopting the completed, unrecorded run"; rc=0
    CSTART=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['started'])" "$(sed -n 's/^cell complete: //p' "$CL" | tail -1)/manifest.json")
  else
    log "##### trial $a ($m) $t"; CSTART=$(date -Iseconds)
    env MAX_ROUNDS=1 MEM=8g MAX_USD=20 BRANCH_FROM="$src" BRANCH_ARM="$a" BRANCH_MODE="$m" BRANCH_MSG="$DS/$f" ./run_cell.sh "$t" 1 > "$CL" 2>&1; rc=$?
  fi''')
rep('''pgrep -f 'run_cell.sh' >/dev/null && { log "trials: another cell is running, not started"; exit 5; }''',
    '''while pgrep -f 'run_cell.sh' >/dev/null; do sleep 20; done   # let a cell from the stopped v1 driver finish, then adopt it''')
rep('''for a in $ARMS; do for t in $T; do tcell $t $a; done; log "trials: arm $a done"; done''',
    '''tcell fd-deterministic-multi-key-sorting A5   # adopt the A5 cell the v1 driver was running
for a in $ARMS; do for t in $(tasks_for $a); do tcell $t $a; done; log "trials: arm $a done"; done''')
rep('log "trials: start, arms: $ARMS"', 'log "trials v2: start, arms: $ARMS"')
p.write_text(s); print('ds_trials2.sh written')
