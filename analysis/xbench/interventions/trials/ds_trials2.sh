#!/usr/bin/env bash
# user 2026-11-30: trials for turning a failed first attempt into an accepted one, cheaper. Every trial branches from the SAME
# failed round 0 (arm scoperetry, seed 1, plain prompt) of 9 DeepSWE tasks and runs exactly ONE round:
#   resume (same session):     A1 blind retry, A5 assumption flip, A6 independent reviewer
#   fresh session, code kept:  A7 fresh eyes
#   fresh session, clean code: A3 plain restart, A4 restart with a note, B1 ledger, B2 literal, B4 spec-first, B3 edges, D oracle
# v2 (user 2026-11-30: prioritise by value per token): order A3, oracle, A6, A5, A4, A7, edges, ledger, literal, specfirst.
# Non-oracle trials run only on the 6 tasks fixable from visible information; gql, helm, pest (ceiling) get the oracle only.
# A cell whose run already completed but was not recorded (its driver was stopped) is adopted, not re-run.
# One cell at a time; resumable (a recorded task/arm is skipped). ARMS="..." restricts the arms.
set -uo pipefail
S=$SCRATCH
DS=~/features/SWE-Feat/deepswe/harness
eval "$(sed -n '/^FB=/,/^HALTFLAGS=/p' $S/fb_deep.sh)"
T="fd-deterministic-multi-key-sorting ipython-session-bundle-replay oxvg-structural-selector-preservation textual-kitty-key-phases csstree-shorthand-expansion-compression gql-incremental-graphql-delivery helm-array-merge-strategies pest-character-class-coalescing termenv-preserve-ansi-resets"
ARMS="${ARMS:-A3 oracle A6 A5 A4 A7 edges ledger literal specfirst}"
FIX="fd-deterministic-multi-key-sorting ipython-session-bundle-replay oxvg-structural-selector-preservation textual-kitty-key-phases csstree-shorthand-expansion-compression termenv-preserve-ansi-resets"
tasks_for () { [ "$1" = oracle ] && echo "$T" || echo "$FIX"; }
mode () { case $1 in A1|A5|A6) echo resume;; A7) echo fresh_keep;; *) echo fresh_reset;; esac; }
msgf () { case $2 in A1|A5|A6|A7|A4) echo trials/$1/$2.txt;; A3) echo tasks/$1/prompt.txt;; *) echo tasks/$1/prompt_$2.txt;; esac; }

tcell () { # tcell <task> <arm>
  local t=$1 A=$2 a m f src rd rc CL CSTART ok GST=runs/gen-state.tsv DARM=runs/deep-arms.tsv; cd $DS
  m=$(mode $A); f=$(msgf $t $A); src=$(cat trials/$t/source); a=$(echo "$A" | tr 'A-Z' 'a-z')
  grep -qP "^$t\tbr_$a\t1\t" $DARM && return 0
  [ -f "$f" ] || { log "trials: skip $t $a (no $f)"; return 0; }
  CL="runs/cell-br_$a-$t-s1.log"
  if [ -f "$CL" ] && grep -q '^cell complete: ' "$CL" && ! grep -qF "$(sed -n 's/^cell complete: //p' "$CL" | tail -1)" $DARM; then
    log "##### trial $a ($m) $t: adopting the completed, unrecorded run"; rc=0
    CSTART=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['started'])" "$(sed -n 's/^cell complete: //p' "$CL" | tail -1)/manifest.json")
  else
    log "##### trial $a ($m) $t"; CSTART=$(date -Iseconds)
    env MAX_ROUNDS=1 MEM=8g MAX_USD=20 BRANCH_FROM="$src" BRANCH_ARM="$a" BRANCH_MODE="$m" BRANCH_MSG="$DS/$f" ./run_cell.sh "$t" 1 > "$CL" 2>&1; rc=$?
  fi
  rd=$(sed -n 's/^cell complete: //p' "$CL" | tail -1)
  if [ -n "$rd" ]; then mkdir -p "$rd/traces_readable"
    for tr in "$rd"/rounds/r*/transcript.jsonl; do r=$(basename "$(dirname "$tr")"); python3 instruments/tools_trace2txt.py "$tr" > "$rd/traces_readable/$r.txt" 2>/dev/null; done
    docker logs --since "$CSTART" hcexp-egress > "$rd/egress_proxy.log" 2>&1; echo subscription > "$rd/auth.txt"; fi
  docker ps -a --format '{{.Names}}' | grep -E '^(dscell|acc-dscell)' | xargs -r docker rm -f >/dev/null 2>&1
  if [ "$rc" = 3 ] || { [ -n "$rd" ] && grep -lqE 'hit your (session|usage|weekly) limit' "$rd"/rounds/r*/transcript.jsonl 2>/dev/null; }; then
    log "HALT: agent unavailable in trial $a $t (cell not recorded, will re-run)"; exit 3; fi
  [ -z "$rd" ] && { log "HALT: trial $a $t did not complete (rc=$rc)"; tail -5 "$CL" | tee -a $LOG; exit 2; }
  ok=$(python3 $S/trials/check_branch.py "$rd" "$m" "$DS/$f")
  printf '%s\tcell_exit_%s\t%s\n' "$t" "$rc" "$rd" >> $GST; printf '%s\t%s\t%s\t%s\t%s\n' "$t" "br_$a" 1 "$rd" "$ok" >> $DARM
  log "RUN_DONE trial $a $t rc=$rc check=$ok $(awk -F'\t' 'NR>1{printf "r%s=%s($%s) ", $1, $3, $7}' $rd/rounds.tsv)"
  case "$ok" in ok*) ;; *) log "HALT: trial check failed: $ok"; exit 3;; esac
  python3 audit_runs.py $GST runs/gen_audit.json > runs/gen_audit.txt 2>&1 || { log "HALT: DS audit crashed"; exit 4; }
  if grep -E '^FLAGS' runs/gen_audit.txt | grep -qE "$HALTFLAGS"; then grep -E '^FLAGS' runs/gen_audit.txt | grep -E "$HALTFLAGS" | tee -a $LOG; log "HALT: DS isolation flag"; exit 4; fi
}

cd $DS; [ "${CHECK_ONLY:-0}" = 1 ] && { for a in $ARMS; do for t in $T; do echo "$a $(mode $a) $(msgf $t $a) $( [ -f $(msgf $t $a) ] && echo present || echo MISSING)"; done; done | sort | uniq -c | sort -rn | head -40; exit 0; }
while pgrep -f 'run_cell.sh' >/dev/null; do sleep 20; done   # let a cell from the stopped v1 driver finish, then adopt it
log "trials v2: start, arms: $ARMS"
for a in $ARMS; do for t in $(tasks_for $a); do tcell $t $a; done; log "trials: arm $a done"; done
log "== trials DONE"
