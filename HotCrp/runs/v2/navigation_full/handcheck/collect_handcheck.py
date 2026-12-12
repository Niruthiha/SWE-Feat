"""Collect one hand-check round: <scratch>/x/<round_dir>/cNN/out.json -> handcheck/<round>/<step>.json and <round>_findings.csv.
Usage (from the repository root): python3 HotCrp/runs/v2/navigation_full/handcheck/collect_handcheck.py <session_root> <round>
e.g. ... $SCRATCH/x/h2 round2"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
root, rnd = sys.argv[1], sys.argv[2]
ids = {r['id']: r['step'] for r in csv.DictReader(open(os.path.join(HERE, 'sample_handcheck.csv')))}
os.makedirs(os.path.join(HERE, rnd), exist_ok=True)
rows, tot = [], dict(ev=0, nd=0, ev_err=0, nd_err=0, cost=0.0)
for cid, step in sorted(ids.items()):
    o = json.load(open(os.path.join(root, cid, 'out.json')))
    so = o.get('structured_output') or json.loads(o.get('result') or '{}')
    so = dict(id=cid, step=step, cost_usd=o.get('total_cost_usd', 0), **so)
    json.dump(so, open(os.path.join(HERE, rnd, step + '.json'), 'w'), indent=1)
    tot['ev'] += so['n_event_rows_checked']; tot['nd'] += so['n_needed_rows_checked']
    tot['ev_err'] += len(so['event_errors']); tot['nd_err'] += len(so['needed_file_errors']); tot['cost'] += so['cost_usd']
    for e in so['event_errors']:
        rows.append([step, 'event', f"#{e['call']}", e['field'], e['table_says'], e['should_be'], e['why']])
    for e in so['needed_file_errors']:
        rows.append([step, 'needed', e['file'], e['field'], e['table_says'], e['should_be'], e['why']])
    for p in so['rule_problems']:
        rows.append([step, 'rule', '', '', '', '', p])
    print(f"{step:28s} events {so['n_event_rows_checked']:3d} errors {len(so['event_errors']):2d} | needed {so['n_needed_rows_checked']:2d} errors {len(so['needed_file_errors'])} | rule remarks {len(so['rule_problems'])}")
with open(os.path.join(HERE, rnd + '_findings.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['step', 'kind', 'item', 'field', 'table_says', 'should_be', 'why']); w.writerows(rows)
print(tot)
