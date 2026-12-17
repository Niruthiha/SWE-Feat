"""Module depth (Ousterhout; visible vs hidden information in Baldwin and Clark, Design Rules ch. 3), per step.

Usage (WSL, from HotCrp/runs):  python3 measure_depth.py v2/default v2/modular v2/parnas v2/modular_reuse ...
Reads <cond>/<k>-<F>/code_snapshot.tar (the agent's code after step k) and writes
  <cond>/depth.csv          one row per snapshot: depth summaries for the whole codebase;
  <cond>/depth_files.csv    one row per file in every snapshot (k, file, lines, visible names, depth, reach, ...);
  <cond>/depth_classes.csv  one row per class in every snapshot.
Then `python3 measure_depth.py --steps` joins the per-file rows with the files each step had to change
(navigation_full/needed_found.csv) and the step costs (analysis/context_cost/effort_hotcrp_steps.csv)
and writes v2/depth_steps.csv plus the tables printed to v2/depth_tables.txt.

Definitions (static analysis, standard library only; parsing rules shared with measure_modularity.py):
- code lines: non-blank lines that are not only a comment (docstrings count).
- FILE level. A file's VISIBLE NAMES are what other files must know to use it:
  * a top-level name (function, class, constant) imported from it by another file, or used as `module.name`;
  * a class reached through `services.<attr>`, `store` or `router` (the injected shared objects);
  * a method of a class defined in the file, when another file that depends on this file (file graph, the
    'calls' rule of measure_modularity.py) accesses `.method` (dunders and methods of built-in types ignored).
  depth = code lines / visible names. Files with no visible name (entry points, scripts) are fully hidden:
  counted separately, left out of depth medians.
  reach = how many other files depend on the file directly or through a chain (Baldwin and Clark: how many
  designs "see" this information, so how far a change to it can spread).
- CLASS level (comparable across designs, because the default design keeps nearly everything in one file):
  a class's visible methods are those whose name is accessed as `.method` anywhere outside the class's own
  body (any file). class depth = class code lines / max(1, visible methods). When two classes share a method
  name, both count it (an overcount of visibility, so depth is a lower bound).
- PASS-THROUGH function (Ousterhout's red flag of a shallow module): a function or method whose body, apart
  from a docstring, is one statement that calls another function with exactly its own parameters, in order
  (`self` dropped), returned or not.
Limits: dynamic access (getattr, dispatch tables keyed by strings) is invisible; a method name used on an
unrelated object of a depending file counts as visible.
"""
import ast, csv, math, random, re, statistics, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_modularity import load, Snapshot, BUILTIN_METHODS, INJECTED  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def code_lines(src_lines, a, b):
    n = 0
    for ln in src_lines[a - 1:b]:
        s = ln.strip()
        if s and not s.startswith('#'):
            n += 1
    return n


def is_pass_through(fn):
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    if len(body) != 1:
        return False
    st = body[0]
    call = st.value if isinstance(st, (ast.Return, ast.Expr)) else None
    if not isinstance(call, ast.Call) or call.keywords and any(k.arg is None for k in call.keywords):
        return False
    params = [a.arg for a in fn.args.posonlyargs + fn.args.args]
    if params and params[0] in ('self', 'cls'):
        params = params[1:]
    params += [a.arg for a in fn.args.kwonlyargs]
    args = [a.id if isinstance(a, ast.Name) else None for a in call.args]
    args += [k.value.id if isinstance(k.value, ast.Name) else None for k in call.keywords]
    return len(params) > 0 and args == params


def functions(tree):
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield n


def analyse(files):
    s = Snapshot(files)
    lines = {f: files[f].splitlines() for f in s.trees}
    fgraph = s.file_graph()                               # f -> files f depends on
    # reach: number of other files that depend on f, transitively
    rev = defaultdict(set)
    for a, bs in fgraph.items():
        for b in bs:
            rev[b].add(a)
    reach = {}
    for f in s.trees:
        seen, stack = set(), [f]
        while stack:
            v = stack.pop()
            for u in rev[v]:
                if u not in seen and u != f:
                    seen.add(u); stack.append(u)
        reach[f] = len(seen)

    # methods per class, and the classes per file
    classes = {}                                          # (file, class) -> ClassDef
    for (f, name), node in s.defs.items():
        if isinstance(node, ast.ClassDef):
            classes[(f, name)] = node
    def methods(node):
        return {b.name for b in node.body if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef))
                and not b.name.startswith('__') and b.name not in BUILTIN_METHODS}

    # attribute names accessed per file, and outside each class body
    attrs_in_file = {f: {n.attr for n in ast.walk(t) if isinstance(n, ast.Attribute)} for f, t in s.trees.items()}
    attr_count_file = {}
    for f, t in s.trees.items():
        c = defaultdict(int)
        for n in ast.walk(t):
            if isinstance(n, ast.Attribute):
                c[n.attr] += 1
        attr_count_file[f] = c
    total_attr = defaultdict(int)
    for c in attr_count_file.values():
        for k, v in c.items():
            total_attr[k] += v

    # visible names per file
    visible = defaultdict(set)
    for g in s.trees:
        mods, names = s.imports(g)
        for tf, name in names.values():
            if tf != g:
                visible[tf].add(name)
        for n in ast.walk(s.trees[g]):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                v = n.value.id
                if v in mods and mods[v] != g:
                    visible[mods[v]].add(n.attr)
                elif v == 'services' and n.attr in s.services_field:
                    t = s.class_target(s.services_field[n.attr])
                    if t and t[0] != g:
                        visible[t[0]].add(t[1])
            elif isinstance(n, ast.Name) and n.id in INJECTED and n.id != 'services':
                t = s.class_target(INJECTED[n.id])
                if t and t[0] != g:
                    visible[t[0]].add(t[1])
    for (f, cname), node in classes.items():
        ms = methods(node)
        for g in s.trees:
            if g != f and f in fgraph[g]:
                for m in ms & attrs_in_file[g]:
                    visible[f].add(f'{cname}.{m}')

    file_rows = []
    for f, t in s.trees.items():
        L = code_lines(lines[f], 1, len(lines[f]))
        fns = list(functions(t))
        pt = sum(1 for fn in fns if is_pass_through(fn))
        tops = [n for n in t.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        nv = len(visible[f])
        file_rows.append(dict(file=f, lines=L, functions=len(fns), top_defs=len(tops), visible=nv,
                              depth=(L / nv) if nv else None, reach=reach[f], pass_through=pt,
                              is_test=int('test' in f.split('/')[-1])))

    class_rows = []
    for (f, cname), node in classes.items():
        L = code_lines(lines[f], node.lineno, node.end_lineno)
        ms = methods(node)
        inside = defaultdict(int)
        for n in ast.walk(node):
            if isinstance(n, ast.Attribute):
                inside[n.attr] += 1
        vis = {m for m in ms if total_attr[m] - inside[m] > 0}
        allm = [b for b in node.body if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef))]
        class_rows.append(dict(file=f, cls=cname, lines=L, methods=len(allm), visible_methods=len(vis),
                               depth=L / max(1, len(vis)),
                               pass_through=sum(1 for b in allm if is_pass_through(b))))
    return file_rows, class_rows


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def run(cond):
    D = HERE / cond
    steps = sorted((int(p.name.split('-')[0]), p) for p in D.iterdir()
                   if p.is_dir() and re.match(r'^\d+-', p.name) and (p / 'code_snapshot.tar').exists())
    summ, frows, crows = [], [], []
    for k, p in steps:
        fr, cr = analyse(load(p / 'code_snapshot.tar'))
        src = [r for r in fr if not r['is_test']]
        lines_all = sum(r['lines'] for r in src)
        vis_all = sum(r['visible'] for r in src)
        fns = sum(r['functions'] for r in src)
        pts = sum(r['pass_through'] for r in src)
        row = dict(k=k, feature=p.name.split('-', 1)[1], files=len(src), lines=lines_all,
                   files_with_interface=sum(1 for r in src if r['visible']),
                   visible_names=vis_all,
                   file_depth_median=med(r['depth'] for r in src),
                   lines_per_visible_name=(lines_all / vis_all) if vis_all else None,
                   classes=len(cr), class_depth_median=med(r['depth'] for r in cr),
                   class_lines_per_visible_method=(sum(r['lines'] for r in cr) / max(1, sum(r['visible_methods'] for r in cr))) if cr else None,
                   functions=fns, pass_through=pts, pass_through_share=pts / fns if fns else None,
                   small_files_under_30=sum(1 for r in src if r['lines'] < 30),
                   reach_max=max((r['reach'] for r in src), default=0))
        summ.append(row)
        for r in fr:
            frows.append(dict(k=k, **r))
        for r in cr:
            crows.append(dict(k=k, **r))
        print(cond, k, row['files'], row['lines'], row['file_depth_median'], row['class_depth_median'],
              round(row['pass_through_share'] or 0, 3), flush=True)
    for name, rows in (('depth.csv', summ), ('depth_files.csv', frows), ('depth_classes.csv', crows)):
        with open(D / name, 'w', newline='') as fo:
            w = csv.DictWriter(fo, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)


# ---------- step level: depth of the files each step had to change, against its cost ----------

def ranks(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for t in range(i, j + 1):
            r[o[t]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else 0.0


def resid(y, x):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxx = sum((v - mx) ** 2 for v in x)
    b = sum((u - mx) * (v - my) for u, v in zip(x, y)) / sxx if sxx else 0.0
    return [v - my - b * (u - mx) for u, v in zip(x, y)]


def resid_multi(y, Xs):
    """residuals of y after least squares on the columns Xs (plus a constant)."""
    n = len(y)
    X = [[1.0] + [x[i] for x in Xs] for i in range(n)]
    q = len(X[0])
    A = [[sum(X[r][i] * X[r][j] for r in range(n)) for j in range(q)] for i in range(q)]
    b = [sum(X[r][i] * y[r] for r in range(n)) for i in range(q)]
    for i in range(q):
        for j in range(i + 1, q):
            f = A[j][i] / A[i][i]
            for k in range(q):
                A[j][k] -= f * A[i][k]
            b[j] -= f * b[i]
    c = [0.0] * q
    for i in reversed(range(q)):
        c[i] = (b[i] - sum(A[i][k] * c[k] for k in range(i + 1, q))) / A[i][i]
    return [y[r] - sum(c[i] * X[r][i] for i in range(q)) for r in range(n)]


def partial_spearman(x, y, controls, perms=2000, seed=1):
    """rank correlation of x and y after removing what the ranks of the controls explain; permutation p."""
    rc = [ranks(c) for c in controls]
    ex, ey = resid_multi(ranks(x), rc), resid_multi(ranks(y), rc)
    r = pearson(ex, ey)
    rnd = random.Random(seed)
    hits = 0
    e2 = ey[:]
    for _ in range(perms):
        rnd.shuffle(e2)
        if abs(pearson(ex, e2)) >= abs(r) - 1e-12:
            hits += 1
    return r, (hits + 1) / (perms + 1)


def steps_join():
    nf = ROOT / 'HotCrp/runs/v2/navigation_full/needed_found.csv'
    ef = ROOT / 'analysis/context_cost/effort_hotcrp_steps.csv'
    needed = defaultdict(set)
    for r in csv.DictReader(open(nf, newline='')):
        needed[(r['design'], int(r['k']))].add(r['file'])
    cost = {}
    for r in csv.DictReader(open(ef, newline='')):
        cost[(r['group'], int(r['k']))] = r
    out, tables = [], []
    for cond in ('default', 'modular', 'parnas', 'modular_reuse', 'modular_plain', 'parnas_plain', 'modular_reuse_plain'):
        base = cond.replace('_plain', '')
        # per-file rows of the snapshot before each step: build dirs hold k <= 100, plain dirs k >= 101
        files_at = defaultdict(dict)
        for c in {base, cond}:
            p = HERE / 'v2' / c / 'depth_files.csv'
            if p.exists():
                for r in csv.DictReader(open(p, newline='')):
                    files_at[int(r['k'])][r['file']] = r
        for (g, k), cr in cost.items():
            if g != cond or (k - 1) not in files_at:
                continue
            before = files_at[k - 1]
            nd = [before[f] for f in needed.get((cond, k), ()) if f in before]
            depths = [float(r['depth']) for r in nd if r['depth']]
            out.append(dict(design=cond, phase=cr['phase'], k=k, needed_files=len(nd),
                            needed_depth_median=med(depths), needed_depth_min=min(depths) if depths else None,
                            needed_visible_sum=sum(int(r['visible']) for r in nd),
                            needed_reach_max=max((int(r['reach']) for r in nd), default=None),
                            needed_pass_through=sum(int(r['pass_through']) for r in nd),
                            code_lines=float(cr['code_lines'] or 0), cost_usd=float(cr['cost_usd']),
                            usd_find=float(cr['usd_find']), usd_edit=float(cr['usd_edit']),
                            usd_thinking=float(cr['usd_thinking']), turns=int(cr['turns'])))
    out.sort(key=lambda r: (r['design'], r['k']))
    with open(HERE / 'v2' / 'depth_steps.csv', 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)

    T = []
    for title, ctl in (('codebase size (code lines)', ('code_lines',)),
                       ('codebase size AND the number of pre-existing files the step changed', ('code_lines', 'needed_files'))):
        T.append('Within each design, build phase, steps that changed at least one pre-existing file with an interface.')
        T.append(f'Partial rank correlation with the cost measure, holding {title} fixed; permutation p (2,000 shuffles).')
        T.append(f"{'design':15} {'n':>4} {'measure':24} {'find $':>14} {'edit $':>14} {'thinking $':>14} {'total $':>14} {'turns':>14}")
        for d in ('modular', 'parnas', 'modular_reuse'):
            rows = [r for r in out if r['design'] == d and r['phase'] == 'build' and r['needed_depth_median'] is not None]
            ms = ['needed_depth_median', 'needed_visible_sum', 'needed_reach_max'] + (['needed_files'] if len(ctl) == 1 else [])
            for m in ms:
                cells = []
                for y in ('usd_find', 'usd_edit', 'usd_thinking', 'cost_usd', 'turns'):
                    r, p = partial_spearman([x[m] for x in rows], [x[y] for x in rows], [[x[c] for x in rows] for c in ctl])
                    cells.append(f'{r:+.2f} (p={p:.3f})')
                T.append(f"{d:15} {len(rows):>4} {m:24} " + ' '.join(f'{c:>14}' for c in cells))
        T.append('')
    T.append('Design summary at the end of the build (step 100); source files only, tests left out.')
    T.append(f"{'design':15} {'files':>6} {'lines':>7} {'visible':>8} {'lines/visible':>14} {'file depth med':>15} {'needed depth med':>17} {'pass-through':>13} {'reach max':>10}")
    for d in ('default', 'modular', 'parnas', 'modular_reuse'):
        S = [r for r in csv.DictReader(open(HERE / 'v2' / d / 'depth.csv', newline='')) if int(r['k']) <= 100]
        L = S[-1]
        nd = [r['needed_depth_median'] for r in out if r['design'] == d and r['phase'] == 'build' and r['needed_depth_median'] is not None]
        f = lambda v, fmt: format(float(v), fmt) if v not in ('', None) else '-'
        T.append(f"{d:15} {L['files']:>6} {L['lines']:>7} {L['visible_names']:>8} {f(L['lines_per_visible_name'], '.1f'):>14} "
                 f"{f(L['file_depth_median'], '.1f'):>15} {(format(med(nd), '.1f') if nd else '-'):>17} "
                 f"{L['pass_through']+'/'+L['functions']:>13} {L['reach_max']:>10}")
    txt = '\n'.join(T)
    (HERE / 'v2' / 'depth_tables.txt').write_text(txt + '\n')
    print(txt)


if __name__ == '__main__':
    if sys.argv[1:] == ['--steps']:
        steps_join()
    else:
        for c in sys.argv[1:]:
            run(c)
