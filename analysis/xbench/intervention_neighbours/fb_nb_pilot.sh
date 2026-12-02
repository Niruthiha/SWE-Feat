#!/usr/bin/env bash
# fb_nb_pilot.sh - NEIGHBOURS arm pilot (FeatureBench, no pandas): 8 tasks x nb arm, plus fresh goalrw base for the 3 tasks
# without one (base runs for the other 5 reused from 2026-11-24/25). Seed 1, MAX_ROUNDS=1, one cell at a time.
# HALTS (runs/NB_PILOT_HALT) on: rc 3, a session-limit message, a prompt-hash mismatch, a gate failure (rc 6), or no hook log in an nb cell.
set -uo pipefail
H=~/features/fbrun/featurebench/harness; cd $H
LOG=runs/nb_pilot.log; ST=runs/nb_pilot-state.tsv; touch $ST
log () { echo "$(date -Iseconds) $*" | tee -a "$LOG"; }
halt () { log "HALT: $*"; echo "$*" > runs/NB_PILOT_HALT; exit 3; }
[ -f runs/NB_PILOT_HALT ] && { log "NB_PILOT_HALT present ($(cat runs/NB_PILOT_HALT)); remove it to continue"; exit 2; }
export CLAUDE_CREDS=/mnt/c/Users/$USER/.claude/.credentials.json MAX_ROUNDS=1
PATH=$HOME/features/xb_analysis/.venv/bin:$PATH
CELLS="nb:sphinx-doc__sphinx.e347e59c.test_build_gettext.2721e644.lv1
base:sphinx-doc__sphinx.e347e59c.test_build_gettext.2721e644.lv1
nb:mwaskom__seaborn.7001ebe7.test_relational.f23eb542.lv1
nb:mwaskom__seaborn.7001ebe7.test_regression.ce8c62e2.lv1
nb:mwaskom__seaborn.7001ebe7.test_line.25304a8b.lv1
base:pydata__xarray.97f3a746.test_backends_chunks.fa55f68a.lv1
nb:pydata__xarray.97f3a746.test_backends_chunks.fa55f68a.lv1
nb:sphinx-doc__sphinx.e347e59c.test_ext_napoleon_docstring.50dabe1f.lv1
nb:astropy__astropy.b0db0daa.test_vo.8fd473ce.lv1
nb:mlflow__mlflow.93dab383.test_git_versioning.b91d0418.lv1
base:mlflow__mlflow.93dab383.test_git_versioning.b91d0418.lv1"
log "== NB PILOT start: $(echo "$CELLS" | wc -l) cells, seed 1, MAX_ROUNDS=1"
for c in $CELLS; do
  arm=${c%%:*}; t=${c#*:}
  grep -qP "^$t\t$arm\t(done|invalid)" $ST && continue
  docker info >/dev/null 2>&1 || halt "docker down"
  case $t in mwaskom*|astropy*) export AGENT_MEM=6g;; *) unset AGENT_MEM;; esac
  case $arm in base) ENVS="GOALRW=1";; nb) ENVS="GOALRW=1 NEIGHBOURS=1";; esac
  PF=tasks/$t/prompt_goalrw.txt
  log "##### cell $arm $t"
  env $ENVS ./run_cell.sh "$t" 1 > "runs/cell-nbpilot-$arm-$t-s1.log" 2>&1; rc=$?
  rd=$(sed -n 's/^cell complete: //p' "runs/cell-nbpilot-$arm-$t-s1.log" | tail -1)
  [ -z "$rd" ] && rd=$(ls -dt runs/2026*-s1-goalrw* 2>/dev/null | head -1)
  verdict=verdict=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('verdict','?'))" "$rd/metrics.json" 2>/dev/null)
  [ "$rc" = 6 ] && { printf '%s\t%s\tinvalid\t%s\trc=6 gate\n' "$t" "$arm" "$rd" >> $ST; halt "neighbours gate FAIL in $t"; }
  lim=0; [ -n "$rd" ] && grep -lqE 'hit your (session|usage|weekly) limit|reached your specified API usage limits' "$rd"/rounds/r*/transcript.jsonl 2>/dev/null && lim=1
  if [ "$rc" = 3 ] || [ "$lim" = 1 ]; then
    printf '%s\t%s\tinvalid\t%s\trc=%s limit=%s\n' "$t" "$arm" "$rd" "$rc" "$lim" >> $ST
    halt "agent unavailable / session limit in $arm $t (rc=$rc limit=$lim)"; fi
  want=$(sha256sum "$PF" | cut -d' ' -f1); got=$(sha256sum "$rd/rounds/r00/prompt.txt" 2>/dev/null | cut -d' ' -f1)
  pok=$([ "$want" = "$got" ] && echo ok || echo MISMATCH)
  r0=$(cat "$rd/rounds/r00/accept_result" 2>/dev/null | tr -d '[:space:]')
  usd=$(python3 -c "import json,sys;m=json.load(open(sys.argv[1]));print(round(m.get('cost_usd',0),2), m.get('cost_layers',{}).get('attempt1_oneshot','?'))" "$rd/metrics.json" 2>/dev/null)
  notes=-; [ "$arm" = nb ] && { notes=$(grep -c '"note": true' "$rd/neighbours/log.jsonl" 2>/dev/null || echo 0); [ -s "$rd/neighbours/log.jsonl" ] || { printf '%s\t%s\tdone\t%s\trc=%s NO_HOOK_LOG\n' "$t" "$arm" "$rd" "$rc" >> $ST; halt "no hook log in nb $t"; }; }
  printf '%s\t%s\tdone\t%s\trc=%s %s prompt=%s r0=%s usd=%s notes=%s\n' "$t" "$arm" "$rd" "$rc" "$verdict" "$pok" "$r0" "$usd" "$notes" >> $ST
  log "RUN_DONE $arm $t rc=$rc $verdict prompt=$pok r0=$r0 usd=$usd notes=$notes"
  [ "$pok" = ok ] || halt "round-0 prompt hash mismatch in $arm $t"
done
bash audit_isolation.sh > runs/nb_pilot_audit_final.txt 2>&1; log "== FINAL AUDIT: $(tail -1 runs/nb_pilot_audit_final.txt)"
log "NB_PILOT_DONE"
