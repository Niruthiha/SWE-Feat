"""Dry run of the import-neighbours hook on the 21 recorded FeatureBench first attempts (no API, no agent).
For each run:
  1. Rebuild the tree the agent saw: base commit (git archive) + mask.patch (the code FeatureBench removes).
  2. Build the import graph with the hook's own `build`.
  3. Replay the round-0 tool calls through the hook's edit detection, to find where it would fire and on which file.
  4. Compare with the actual first edit (the extractor's rule), and check whether the needed files the agent
     found late or never would have been listed.
Outputs: dryrun_fb.csv (one row per run) and a printed summary. Writes nothing outside this folder and a temp dir.
Paths: $HOME/features/... (WSL); FeatureBench tasks/runs in the live harness and the repo."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd
HOME = Path.home(); H = Path(__file__).resolve().parent
REPO = H.parents[2]                                        # SWE-Feat repo root
sys.path.insert(0, str(REPO / 'featurebench/harness/instruments'))
import neighbours_hook as NB
FBH = HOME / 'features/fbrun/featurebench'; RP = HOME / 'features/xb_analysis/repos'
FB_REPO = {'sphinx': 'sphinx-doc_sphinx', 'seaborn': 'mwaskom_seaborn', 'mlflow': 'mlflow_mlflow', 'pandas': 'pandas-dev_pandas', 'astropy': 'astropy_astropy', 'xarray': 'pydata_xarray'}
src = (HOME / 'features/xb_analysis/xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
load_events, first_round, categorize, touched_paths, prod = ns['load_events'], ns['first_round'], ns['categorize'], ns['touched_paths'], ns['prod']
PF = pd.read_csv(REPO / 'analysis/xbench/places_distance/perfile_misses_featurebench.csv')

def calls(tr):
    out = []
    for e in first_round(load_events(tr)):
        if e.get('type') != 'assistant': continue
        for c in (e.get('message', {}).get('content') or []):
            if isinstance(c, dict) and c.get('type') == 'tool_use': out.append((c.get('name'), c.get('input') or {}))
    return out

rows = []
for run in sorted(PF.run.unique()):
    d = REPO / 'featurebench/runs' / run
    iid = json.load(open(d / 'metrics.json'))['instance_id']; T = FBH / 'tasks' / iid
    meta = json.load(open(T / 'meta.json'))
    key = next(k for k in FB_REPO if k in meta['repo'].lower() or k in iid.lower())
    tmp = Path(tempfile.mkdtemp(prefix='nbdry_'))
    try:
        subprocess.run(f'git -C {RP / FB_REPO[key]} archive {meta["base_commit"]} | tar -x -C {tmp}', shell=True, check=True)
        ap = subprocess.run(['git', 'apply', '--unsafe-paths', f'--directory=.', str(T / 'mask.patch')], cwd=tmp, capture_output=True, text=True)
        gpath = tmp / '_graph.json'
        NB.build(str(tmp), str(gpath)); G = json.load(open(gpath))
        files = set(G['imports']) | set(G['imported_by'])
        tr = d / 'attempt1.transcript.jsonl' if (d / 'attempt1.transcript.jsonl').exists() else d / 'transcript.jsonl'
        C = calls(tr)
        fire_i = fire_f = None; true_i = None
        for i, (name, inp) in enumerate(C):
            t = NB.edit_targets(name, inp, '/testbed', '/testbed', files)
            if t and fire_i is None: fire_i, fire_f = i, t[0]
            cats, cmd = categorize(name, inp)
            if 'edit' in cats and true_i is None and any(prod(p.replace('/testbed/', '')) for p in touched_paths(name, inp, cmd)): true_i = i
        # variant B: a note at the first edit of EACH new production file -> union of 1-hop neighbours of every edited file
        # (counted only for neighbours shown before the needed file was first touched)
        seen_at = {}; edited_order = []; shown_B = {}; listed_so_far = []; note_sizes = []
        # combined arm (C): the 'first' note held before the first edit lands, then 'each' notes with shared state
        first_list = [x for x in G['imported_by'].get(fire_f, [])[:NB.CAP] + G['imports'].get(fire_f, [])[:NB.CAP] if x != fire_f] if fire_f else []
        C_edited, C_listed, C_shown, C_sizes = [], [], {}, []
        for i, (name, inp) in enumerate(C):
            if i == fire_i:
                C_listed += [x for x in first_list if x not in C_listed]
                for x in first_list: C_shown.setdefault(x, i)
            newC = [f for f in NB.edit_targets(name, inp, '/testbed', '/testbed', files) if f not in C_edited]
            if newC:
                msgC, shC = NB.note_each(G, newC, set(C_edited) | set(C_listed)); C_edited += newC; C_listed += shC
                if msgC: C_sizes.append(len(shC))
                for x in shC: C_shown.setdefault(x, i)
            cats, cmd = categorize(name, inp)
            for p in touched_paths(name, inp, cmd):
                rel = p.replace('/testbed/', ''); seen_at.setdefault(rel, i)
            new = [f for f in NB.edit_targets(name, inp, '/testbed', '/testbed', files) if f not in edited_order]
            if new:                                            # exactly the hook's 'each' logic (PostToolUse, after call i)
                msg, shown = NB.note_each(G, new, set(edited_order) | set(listed_so_far))
                edited_order += new; listed_so_far += shown
                if msg: note_sizes.append(len(shown))
                for x in shown: shown_B.setdefault(x, i)
        misfire = '' if fire_i == true_i else f'hook@{fire_i} {C[fire_i][0] if fire_i is not None else ""} vs true@{true_i}: ' + (str(C[true_i][1].get("command", C[true_i][1].get("file_path", "")))[:160].replace(chr(10), " ") if true_i is not None else '')
        nb = set(G['imported_by'].get(fire_f, [])) | set(G['imports'].get(fire_f, [])) if fire_f else set()
        shown = set(G['imported_by'].get(fire_f, [])[:NB.CAP]) | set(G['imports'].get(fire_f, [])[:NB.CAP]) if fire_f else set()
        pf = PF[(PF.run == run) & (PF.new_file == 0)]
        missed = set(pf[pf.missed == 1].file); needed = set(pf.file)
        rows.append(dict(run=run, mask_applied=ap.returncode == 0, graph_files=G['files'], fire_call=fire_i, true_first_edit_call=true_i,
                         fires_at_first_edit=(fire_i == true_i), fire_file=fire_f, n_neighbours=len(nb), n_listed=len(shown),
                         needed=len(needed), needed_missed=len(missed), missed_in_neighbours=len(missed & nb), missed_listed=len(missed & shown),
                         needed_listed=len(needed & shown), listed_not_needed=len(shown - needed),
                         B_files_noted=len(edited_order), B_notes=len(note_sizes), B_note_median=(sorted(note_sizes)[len(note_sizes) // 2] if note_sizes else 0), B_listed=len(shown_B),
                         B_listed_needed=len(set(shown_B) & needed),
                         B_missed_listed_in_time=sum(1 for m in missed if m in shown_B and shown_B[m] < seen_at.get(m, 10**9)),
                         B_never_listed=sum(1 for m in set(pf[pf.never == 1].file) if m in shown_B), never=int(pf.never.sum()),
                         C_notes=len(C_sizes) + (1 if first_list else 0), C_listed=len(C_shown), C_listed_needed=len(set(C_shown) & needed),
                         C_missed_listed_before_first_edit=sum(1 for m in missed if m in first_list),
                         C_missed_listed_in_time=sum(1 for m in missed if m in C_shown and C_shown[m] < seen_at.get(m, 10**9)),
                         C_never_listed=sum(1 for m in set(pf[pf.never == 1].file) if m in C_shown),
                         misfire=misfire))
        print(rows[-1], flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
R = pd.DataFrame(rows); R.to_csv(H / 'dryrun_fb.csv', index=False)
print('\nruns', len(R), '| mask applied', int(R.mask_applied.sum()), '| hook fires', int(R.fire_call.notna().sum()),
      '| fires exactly at the first production edit', int(R.fires_at_first_edit.sum()))
print('neighbours per note: median', R.n_neighbours.median(), '| listed (cap 15+15): median', R.n_listed.median(), 'max', R.n_listed.max())
print('missed needed files:', int(R.needed_missed.sum()), '| among the neighbours:', int(R.missed_in_neighbours.sum()), '| actually listed:', int(R.missed_listed.sum()))
print('listed files that are needed:', int(R.needed_listed.sum()), 'of', int(R.n_listed.sum()))
print('VARIANT B (note after each newly edited file): notes per run median', R.B_notes.median(), '| files per note median', R.B_note_median.median(),
      '| distinct files listed median', R.B_listed.median(), '| listed that are needed', int(R.B_listed_needed.sum()), 'of', int(R.B_listed.sum()),
      '| missed needed files listed before the agent first touched them:', int(R.B_missed_listed_in_time.sum()), 'of', int(R.needed_missed.sum()),
      '| never-touched needed files listed:', int(R.B_never_listed.sum()), 'of', int(R.never.sum()))
print('COMBINED (first + each): notes per run median', R.C_notes.median(), '| missed listed before the first edit lands:', int(R.C_missed_listed_before_first_edit.sum()),
      '| missed listed before first touch:', int(R.C_missed_listed_in_time.sum()), 'of', int(R.needed_missed.sum()),
      '| never-touched listed:', int(R.C_never_listed.sum()), 'of', int(R.never.sum()), '| precision', int(R.C_listed_needed.sum()), 'of', int(R.C_listed.sum()))
for m in R.misfire:
    if m: print('MISFIRE', m)
