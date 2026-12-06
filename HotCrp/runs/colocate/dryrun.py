"""Dry run for the co-location variants (no code is changed).

Usage (WSL, from HotCrp/runs):  python3 colocate/dryrun.py [seed]
Base: the modular code after feature 100 (v2/modular/100-*/code_snapshot.tar).

Eligibility (frozen at feature 100): a production domain module (confapp/*.py, not a feature file, not shared
infrastructure) that has exactly one direct production importer, that importer is a feature file
(confapp/features/*.py), and nothing else refers to it at run time (no other import of any form, no reference
through the injected `services` object, no dynamic import). Modules any file imports dynamically are flagged.

Variants: A = base; the eligible list is shuffled once with the seed; B, C, D merge the first third, two thirds
and all of it, each module into its single importing feature file (whole module, logic unchanged).
The merged import graph is the base graph with each merged module contracted into its importer.

Exposure: which eligible modules features 101-110 are likely to touch, from the run history. Each module is
linked to the features whose steps created or edited it; each upcoming feature is linked to the earlier
features its spec names (F.., N..). Writes colocate/DRYRUN.md and colocate/eligible.json.
"""
import ast, hashlib, json, random, re, sys, tarfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
sys.path.insert(0, str(RUNS))
from measure_modularity import Snapshot, measures, load  # noqa: E402

HC = RUNS.parent
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261206
MOD = RUNS / 'v2' / 'modular'
INFRA = {'store', 'router', 'responses', 'roles', 'services', 'server', '__init__', '__main__'}
FEATS = json.load(open(HC / 'tests2' / 'features.json'))
UPCOMING = list(range(101, 111))


def step_dir(k):
    return next(MOD.glob(f'{k:03d}-*' if k >= 10 else f'{k:02d}-*'))


files = load(step_dir(100) / 'code_snapshot.tar')
snap = Snapshot(files)
lines = {f: s.count('\n') for f, s in files.items()}
is_feature = lambda f: f.startswith('confapp/features/')
stem = lambda f: f.rsplit('/', 1)[-1][:-3]

# direct production importers of each module (any import form) and other run-time references
importers = defaultdict(set)
for f in snap.trees:
    mods, names = snap.imports(f)
    for tf in list(mods.values()) + [t for t, _ in names.values()]:
        if tf != f:
            importers[tf].add(f)
services_refs = defaultdict(set)          # module -> files using it through services.<attr>
for f, tr in snap.trees.items():
    for n in ast.walk(tr):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'services':
            c = snap.services_field.get(n.attr)
            t = c and snap.class_target(c)
            if t:
                services_refs[t[0]].add(f)
dynamic = sorted(f for f, s in files.items() if re.search(r'importlib|__import__\(|import_module', s))

eligible, reasons = [], defaultdict(int)
for f in sorted(snap.trees):
    if is_feature(f) or not f.startswith('confapp/') or stem(f) in INFRA or f.count('/') != 1:
        continue
    imp = importers.get(f, set())
    if len(imp) != 1:
        reasons['importers != 1' if imp else 'no importer'] += 1
        continue
    (owner,) = imp
    if not is_feature(owner):
        reasons['single importer is not a feature file'] += 1
        continue
    if services_refs.get(f, set()) - {owner}:
        reasons['also reached through services'] += 1
        continue
    # name clash: a top-level name of the module already defined in the owner
    own_names = {n.name for n in snap.trees[owner].body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    mod_names = {n.name for n in snap.trees[f].body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    clash = sorted(own_names & mod_names)
    eligible.append(dict(module=f, owner=owner, lines=lines[f], defs=len(mod_names), clash=clash))

order = [e['module'] for e in eligible]
random.Random(SEED).shuffle(order)
n = len(order)
levels = {'A': [], 'B': order[:n // 3], 'C': order[:2 * n // 3], 'D': order}
owner_of = {e['module']: e['owner'] for e in eligible}

base_graph = snap.file_graph()


def contract(g, merged):
    rep = lambda v: owner_of[v] if v in merged else v
    h = defaultdict(set)
    for v, ws in g.items():
        h[rep(v)]
        for w in ws:
            if rep(w) != rep(v):
                h[rep(v)].add(rep(w))
    return dict(h)


def sizes(merged):
    sz = dict(lines)
    for m in merged:
        sz[owner_of[m]] += sz.pop(m)
    return sz


# history: which features created or edited each module
hist = defaultdict(set)
prev = {}
for k in range(0, 101):
    try:
        d = step_dir(k)
    except StopIteration:
        continue
    cur = {}
    with tarfile.open(d / 'code_snapshot.tar') as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith('.py'):
                cur[m.name[2:]] = hashlib.sha1(t.extractfile(m).read()).hexdigest()
    for f, h in cur.items():
        if prev.get(f) != h:
            hist[f].add(FEATS[k]['id'])
    prev = cur

up_refs = {}
for k in UPCOMING:
    fid = FEATS[k]['id']
    b = FEATS[k].get('batch') or 0
    text = (HC / 'specs' / f'batch{b:02d}' / f'{fid}.md').read_text(encoding='utf-8')
    ch = re.search(r'## Changes to earlier features(.*?)(\n## |\Z)', text, re.S)
    up_refs[fid] = (set(re.findall(r'\b([FN]\d{2,3})\b', ch.group(1) if ch else '')) - {fid},
                    set(re.findall(r'\b([FN]\d{2,3})\b', text)) - {fid})

out = [f'# Co-location variants: dry run (no code changed)', '',
       f'Base: modular code after feature 100: {len(files)} Python files, {sum(lines.values())} lines. Seed {SEED}.', '',
       '## Eligibility', '',
       f'Eligible modules: **{n}**. Not eligible (domain modules only): ' +
       ', '.join(f'{k}: {v}' for k, v in sorted(reasons.items())) + '.',
       f'Files with dynamic imports (to review): {", ".join(dynamic) or "none"}.',
       f'Name clashes with the owner (need review before merging): {sum(1 for e in eligible if e["clash"])}.', '',
       '| order | module | merged into | lines | defs | in B | in C | in D | created/edited at features |',
       '|---|---|---|---|---|---|---|---|---|']
for i, m in enumerate(order, 1):
    e = next(x for x in eligible if x['module'] == m)
    out.append(f"| {i} | {stem(m)} | features/{stem(e['owner'])} | {e['lines']} | {e['defs']} | "
               f"{'x' if m in levels['B'] else ''} | {'x' if m in levels['C'] else ''} | x | "
               f"{', '.join(sorted(hist.get(m, [])))} |")
out += ['', '## Predicted structure of each variant', '',
        '| variant | modules merged | Python files | lines moved into feature files | largest file | mean feature-file lines | file propagation cost | file core | fan-out mean | fan-in max |',
        '|---|---|---|---|---|---|---|---|---|---|']
for v, merged in levels.items():
    g = contract(base_graph, set(merged))
    m = measures(g)
    sz = sizes(set(merged))
    feat_sz = [s for f, s in sz.items() if is_feature(f)]
    out.append(f"| {v} | {len(merged)} | {len(sz)} | {sum(lines[x] for x in merged)} | {max(sz.values())} | "
               f"{sum(feat_sz) / len(feat_sz):.0f} | {m['pc']:.3f} | {m['core']:.3f} | {m['fanout']:.2f} | {m['fanin_max']} |")
out += ['', 'The dependency graph between functions and classes is the same in every variant (only placement changes).', '',
        '## Exposure: do features 101–110 touch the eligible code?', '',
        'A module is linked to the features whose steps created or edited it; an upcoming feature to the earlier '
        'features its spec names under "Changes to earlier features" (narrow) or anywhere (broad).', '',
        '| k | feature | title | names (changes section) | eligible modules linked (narrow) | broad |', '|---|---|---|---|---|---|']
for k in UPCOMING:
    fid = FEATS[k]['id']
    narrow, broad = up_refs[fid]
    b = FEATS[k].get('batch') or 0
    title = (HC / 'specs' / f'batch{b:02d}' / f'{fid}.md').read_text(encoding='utf-8').splitlines()[0].split('·', 1)[-1].strip()
    ln = sorted(stem(m) for m in order if hist.get(m, set()) & narrow)
    lb = sorted(stem(m) for m in order if hist.get(m, set()) & broad)
    out.append(f"| {k} | {fid} | {title} | {', '.join(sorted(narrow))} | {', '.join(ln) or '–'} | {len(lb)} |")
touched = {m for k in UPCOMING for m in order if hist.get(m, set()) & up_refs[FEATS[k]['id']][0]}
out += ['', f'Eligible modules linked to at least one upcoming feature (narrow): {len(touched)} of {n}; '
        f"in B: {len(touched & set(levels['B']))}, C: {len(touched & set(levels['C']))}, D: {len(touched)}.",
        'This is a prediction from names; actual exposure is measured in the pilot from the files the agent reads and edits.', '']
(HERE / 'DRYRUN.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
json.dump(dict(seed=SEED, order=order, owner=owner_of, levels=levels), open(HERE / 'eligible.json', 'w'), indent=1)
print('\n'.join(out))
