S=$SCRATCH/trials
python3 $S/mk2.py && sed -i 's/\r$//' $S/ds_trials2.sh && bash -n $S/ds_trials2.sh && echo "v2 syntax ok"
pgrep -af run_cell.sh | head -2
P=$(pgrep -f 'bash .*trials/ds_trials.sh$'); echo "v1 driver pid(s): $P"
[ -n "$P" ] && kill $P && echo "v1 driver stopped (its running cell continues)"
sleep 2; pgrep -af 'ds_trials.sh$' || echo "no v1 driver left"; pgrep -f run_cell.sh >/dev/null && echo "cell still running: yes"
