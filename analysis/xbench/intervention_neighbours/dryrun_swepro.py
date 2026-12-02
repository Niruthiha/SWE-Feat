"""Dry run of the import-neighbours hook on the recorded SWE-bench Pro first attempts (no API, no agent).
Same logic as dryrun_fb.py. SWE-bench Pro does not remove code, so the tree the agent saw is the task's base commit.
Trees come from shallow bare clones in $HOME/features/xb_analysis/nb_clones (fetch_swepro.sh): source files only, written
with `git cat-file` into a temp dir (blobs > 1 MB were filtered at fetch; none are source files we need).
Repo root in the agent's container: /app. Outputs dryrun_swepro.csv and a printed summary."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd
os.environ['GIT_NO_LAZY_FETCH'] = '1'
HOME = Path.home(); H = Path(__file__).resolve().parent; REPO = H.parents[2]
sys.path.insert(0, str(REPO / 'featurebench/harness/instruments'))
import neighbours_hook as NB
CL = HOME / 'features/xb_analysis/nb_clones'
src = (HOME / 'features/xb_analysis/xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
load_events, first_round, categorize, touched_paths, prod = ns['load_events'], ns['first_round'], ns['categorize'], ns['touched_paths'], ns['prod']
PF = pd.read_csv(REPO / 'analysis/xbench/places_distance/perfile_misses_swebench_pro.csv')
GOLD = {}
for l in open(HOME / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); GOLD[j['instance_id']] = j
ROOT = '/app'
CODE = re.compile(r'\.(py|go|ts|tsx|js|jsx|mjs|cjs|mts|cts)$|(^|/)go\.mod$')

def tree(repo, sha, out):
    d = CL / re.sub(r'[^A-Za-z0-9]', '_', repo)
    ls = subprocess.run(['git', '-C', str(d), 'ls-tree', '-r', '-l', sha], capture_output=True, text=True, check=True).stdout
    ents = [(l.split()[2], l.split('\t', 1)[1]) for l in ls.splitlines() if l.split()[1] == 'blob' and CODE.search(l.split('\t', 1)[1])]
    p = subprocess.Popen(['git', '-C', str(d), 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    n = 0
    for h, path in ents:
        p.stdin.write((h + '\n').encode()); p.stdin.flush()
        hdr = p.stdout.readline().decode().split()
        if len(hdr) < 3 or hdr[1] == 'missing': continue
        data = p.stdout.read(int(hdr[2])); p.stdout.read(1)
        f = out / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(data); n += 1
    p.stdin.close(); p.wait()
    return n

def calls(tr):
    out = []
    for e in first_round(load_events(tr)):
        if e.get('type') != 'assistant': continue
        for c in (e.get('message', {}).get('content') or []):
            if isinstance(c, dict) and c.get('type') == 'tool_use': out.append((c.get('name'), c.get('input') or {}))
    return out

rows = []
for run in sorted(PF.run.unique()):
    d = REPO / 'swebench-pro/runs' / run
    tm = json.load(open(d / 'task_meta.json')); iid = tm['instance_id']
    g = GOLD.get(iid) or GOLD.get(iid.replace('instance_', '', 1))
    tmp = Path(tempfile.mkdtemp(prefix='nbdry_'))
    try:
        nfiles = tree(tm.get('repo') or g['repo'], g['base_commit'], tmp)
        gpath = tmp / '_graph.json'; NB.build(str(tmp), str(gpath)); G = json.load(open(gpath))
        files = set(G['imports']) | set(G['imported_by'])
        C = calls(d / 'transcript.jsonl')
        fire_i = fire_f = true_i = None
        seen_at, edited, shown_B, listed, sizes = {}, [], {}, [], []
        for i, (name, inp) in enumerate(C):
            t = NB.edit_targets(name, inp, ROOT, ROOT, files)
            if t and fire_i is None: fire_i, fire_f = i, t[0]
            cats, cmd = categorize(name, inp)
            tp = touched_paths(name, inp, cmd)
            if 'edit' in cats and true_i is None and any(prod(p.replace(ROOT + '/', '')) for p in tp): true_i = i
            for p in tp: seen_at.setdefault(p.replace(ROOT + '/', ''), i)
            new = [f for f in t if f not in edited]
            if new:
                msg, sh = NB.note_each(G, new, set(edited) | set(listed)); edited += new; listed += sh
                if msg: sizes.append(len(sh))
                for x in sh: shown_B.setdefault(x, i)
        nb1 = set(G['imported_by'].get(fire_f, [])[:NB.CAP]) | set(G['imports'].get(fire_f, [])[:NB.CAP]) if fire_f else set()
        pf = PF[(PF.run == run) & (PF.new_file == 0)]
        missed, needed = set(pf[pf.missed == 1].file), set(pf.file)
        gf = {f for f in needed if f in files}
        rows.append(dict(run=run, lang=tm.get('lang'), stratum=tm.get('stratum'), src_files=nfiles, graph_files=G['files'], graph_linked=len(files),
                         fire_call=fire_i, true_first_edit_call=true_i, fires_at_first_edit=(fire_i == true_i), fire_file=fire_f,
                         needed=len(needed), needed_in_graph=len(gf), needed_missed=len(missed), never=int(pf.never.sum()),
                         first_missed_listed=sum(1 for m in missed if m in nb1), first_listed=len(nb1), first_listed_needed=len(nb1 & needed),
                         B_notes=len(sizes), B_note_median=(sorted(sizes)[len(sizes) // 2] if sizes else 0), B_listed=len(shown_B),
                         B_listed_needed=len(set(shown_B) & needed),
                         B_missed_listed_in_time=sum(1 for m in missed if m in shown_B and shown_B[m] < seen_at.get(m, 10**9)),
                         B_never_listed=sum(1 for m in set(pf[pf.never == 1].file) if m in shown_B)))
        print({k: rows[-1][k] for k in ('run', 'lang', 'graph_files', 'fires_at_first_edit', 'needed_missed', 'B_missed_listed_in_time', 'B_listed')}, flush=True)
    except Exception as e:
        print('ERROR', run, repr(e)[:200], flush=True); rows.append(dict(run=run, error=repr(e)[:200]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
R = pd.DataFrame(rows); R.to_csv(H / 'dryrun_swepro.csv', index=False)
ok = R[R.get('error', pd.Series(index=R.index, dtype=object)).isna()] if 'error' in R else R
def summ(D, tag):
    print(f'\n[{tag}] runs {len(D)} | hook fires {int(D.fire_call.notna().sum())} | exactly at first production edit {int(D.fires_at_first_edit.sum())}')
    print(f'  missed needed files {int(D.needed_missed.sum())} | first: listed {int(D.first_missed_listed.sum())} | precision {int(D.first_listed_needed.sum())}/{int(D.first_listed.sum())}')
    print(f'  each: notes/run median {D.B_notes.median()} | missed listed before first touch {int(D.B_missed_listed_in_time.sum())} of {int(D.needed_missed.sum())}'
          f' | never-touched listed {int(D.B_never_listed.sum())} of {int(D.never.sum())} | precision {int(D.B_listed_needed.sum())}/{int(D.B_listed.sum())}')
summ(ok, 'all')
for lg, D in ok.groupby('lang'): summ(D, lg)
