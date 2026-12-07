"""Concern metrics (Eaddy et al. 2008) and interface size, from the run history.

Usage (WSL, from HotCrp/runs):  python3 concerns.py <cond> <k> [<cond> <k> ...]
Writes v2/metrics/<cond>_k<k>_concerns.json and prints a summary.

Concerns = the features (one per step). Each line of code after step k is assigned to the feature that last
wrote it: the snapshots after steps 0..k are compared in order (difflib, line by line, per file); a line
inserted or changed at step j belongs to feature j. A file that appears under a new name starts fresh, so its
lines belong to the step that created it. Blank lines and comment-only lines are left out.

Components, two levels:
- file: each .py file;
- definition: each top-level function or class (lines outside them form one component per file).

Eaddy, Zimmermann, Sherwood, Garg, Murphy, Nagappan and Aho (2008), "Do crosscutting concerns cause defects?":
  Conc(s, t) = lines of concern s in component t / lines of concern s;
  DOSC(s) = 1 - |T|/(|T|-1) * sum_t (Conc(s, t) - 1/|T|)^2        degree of scattering, 0 = in one component;
  Dedi(t, s) = lines of t assigned to s / lines of t;
  DOTC(t) = 1 - |S|/(|S|-1) * sum_s (Dedi(t, s) - 1/|S|)^2        degree of tangling, 0 = one concern.
T = all components, S = all concerns present. Reported as mean and median over concerns (DOSC) and over
components weighted by lines (DOTC), plus the simpler counts: components per feature, features per component.

Interface size (for information hiding), per module (file):
- declared public share: top-level names (functions, classes, assignments) not starting with "_" / all;
- used share: top-level definitions referred to from another module / all top-level definitions;
- interface width: number of distinct definitions of the module that other modules use.
"""
import ast, difflib, json, statistics as st, sys, tarfile
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure_modularity import Snapshot  # noqa: E402

FEATS = json.load(open(HERE.parent / 'tests2' / 'features.json'))


def step_dirs(cond, k):
    out = {}
    for p in (HERE / cond).iterdir():
        h = p.name.split('-')[0]
        if p.is_dir() and h.isdigit() and int(h) <= k and (p / 'code_snapshot.tar').exists():
            out[int(h)] = p
    return out


def read_tar(p):
    files = {}
    with tarfile.open(p / 'code_snapshot.tar') as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith('.py'):
                files[m.name[2:] if m.name.startswith('./') else m.name] = t.extractfile(m).read().decode('utf-8', 'replace').splitlines()
    return files


def provenance(cond, k):
    """file -> list of feature ids, one per line, for the code after step k. Earlier steps can live in another
    condition (a *_plain condition starts from its base design's snapshot after step 100)."""
    dirs = step_dirs(cond, k)
    first = min(dirs)
    if first > 0:                                   # continue the history of the base design
        base = cond.rsplit('_plain', 1)[0]
        dirs = {**step_dirs(base, first - 1), **dirs}
    prev, prov = {}, {}
    for j in sorted(dirs):
        fid = FEATS[j]['id']
        cur = read_tar(dirs[j])
        newprov = {}
        for f, lines in cur.items():
            if f in prev:
                old, op = prev[f], prov[f]
                if old == lines:
                    newprov[f] = op
                    continue
                pv = [fid] * len(lines)
                for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, lines, autojunk=False).get_opcodes():
                    if tag == 'equal':
                        pv[j1:j2] = op[i1:i2]
                newprov[f] = pv
            else:
                newprov[f] = [fid] * len(lines)
        prev, prov = cur, newprov
    return prev, prov


def eaddy(comp_lines):
    """comp_lines: component -> Counter(concern -> lines). Returns DOSC/DOTC summaries."""
    T = [t for t in comp_lines if sum(comp_lines[t].values())]
    conc_tot = Counter()
    for t in T:
        conc_tot.update(comp_lines[t])
    S = [s for s in conc_tot if conc_tot[s]]
    nT, nS = len(T), len(S)
    dosc = {}
    for s in S:
        if nT < 2:
            dosc[s] = 0.0
            continue
        ss = sum((comp_lines[t].get(s, 0) / conc_tot[s] - 1 / nT) ** 2 for t in T)
        dosc[s] = 1 - nT / (nT - 1) * ss
    dotc, w = {}, {}
    for t in T:
        tot = sum(comp_lines[t].values())
        w[t] = tot
        if nS < 2:
            dotc[t] = 0.0
            continue
        ss = sum((comp_lines[t].get(s, 0) / tot - 1 / nS) ** 2 for s in S)
        dotc[t] = 1 - nS / (nS - 1) * ss
    comps_per_feature = [sum(1 for t in T if comp_lines[t].get(s)) for s in S]
    feats_per_comp = [len([s for s in comp_lines[t] if comp_lines[t][s]]) for t in T]
    wmean = sum(dotc[t] * w[t] for t in T) / sum(w.values()) if T else None
    return dict(components=nT, concerns=nS,
                DOSC_mean=round(st.mean(dosc.values()), 4), DOSC_median=round(st.median(dosc.values()), 4),
                DOTC_mean=round(st.mean(dotc.values()), 4), DOTC_weighted_mean=round(wmean, 4),
                components_per_feature_median=st.median(comps_per_feature), components_per_feature_mean=round(st.mean(comps_per_feature), 2),
                features_per_component_median=st.median(feats_per_comp), features_per_component_mean=round(st.mean(feats_per_comp), 2))


def code_line(l):
    s = l.strip()
    return bool(s) and not s.startswith('#')


def analyse(cond, k):
    files, prov = provenance(cond, k)
    file_lines, def_lines = {}, {}
    trees = {}
    for f, lines in files.items():
        c = Counter(prov[f][i] for i, l in enumerate(lines) if code_line(l))
        file_lines[f] = c
        try:
            tr = ast.parse('\n'.join(lines))
        except SyntaxError:
            continue
        trees[f] = tr
        owner = {}
        for n in tr.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                start = min([n.lineno] + [d.lineno for d in n.decorator_list])
                for i in range(start - 1, n.end_lineno):
                    owner[i] = f'{f}:{n.name}'
        for i, l in enumerate(lines):
            if code_line(l):
                key = owner.get(i, f'{f}:<module>')
                def_lines.setdefault(key, Counter())[prov[f][i]] += 1
    res = dict(condition=cond, k=k, file_level=eaddy(file_lines), definition_level=eaddy(def_lines))

    # interface size
    snap = Snapshot({f: '\n'.join(v) + '\n' for f, v in files.items()})
    used = defaultdict(set)
    for f in snap.trees:
        mods, names = snap.imports(f)
        for local, (tf, nm) in names.items():
            if tf != f:
                used[tf].add(nm)
        for n in ast.walk(snap.trees[f]):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in mods and mods[n.value.id] != f:
                used[mods[n.value.id]].add(n.attr)
    decl, use_share, width = [], [], []
    for f, tr in snap.trees.items():
        names = [n.name for n in tr.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        names += [t.id for n in tr.body if isinstance(n, (ast.Assign, ast.AnnAssign))
                  for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)]
        defs = [n.name for n in tr.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        if names:
            decl.append(sum(1 for x in names if not x.startswith('_')) / len(names))
        if defs:
            u = used.get(f, set()) & set(defs)
            use_share.append(len(u) / len(defs))
            width.append(len(u))
    d = lambda v: dict(mean=round(st.mean(v), 4), median=round(st.median(v), 4), max=round(max(v), 4)) if v else None
    res['interface'] = dict(modules=len(snap.trees), declared_public_share=d(decl), used_share=d(use_share), interface_width=d(width))
    out = HERE / 'v2' / 'metrics' / f"{cond.replace('/', '_')}_k{k}_concerns.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    for cond, k in zip(a[::2], a[1::2]):
        print(json.dumps(analyse(cond, int(k)), indent=1))
