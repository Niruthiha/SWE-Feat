"""Standard modularity, coupling, cohesion and complexity metrics of a rebuilt codebase (Python), at one feature step.

Usage (WSL, from HotCrp/runs):  python3 metrics_suite.py <cond> <k> [<cond> <k> ...]
   e.g.  python3 metrics_suite.py v2/default 100 v2/modular 100
Writes v2/metrics/<cond>_k<k>.json and prints a summary; metrics_table.py builds the comparison table.

Static analysis of the code snapshot after step k (code_snapshot.tar). A "module" is one .py file (the unit of
import in Python). Dependencies between modules come from measure_modularity.Snapshot.file_graph (static
imports plus the injected `services`/`store`/`router` objects).

Metric families (definitions follow the cited sources; deviations are stated):
1. Size: files, lines (non-blank, non-comment), functions, classes, lines per file.
2. Complexity (McCabe 1976): cyclomatic complexity per function or method: 1 + decision points (if/elif,
   conditional expression, for, while, except, each extra operand of and/or, each comprehension and its ifs,
   match cases).
3. Module coupling (Martin 2002, applied per module, not per package):
   Ca (afferent: modules that depend on this one), Ce (efferent: modules this one depends on),
   instability I = Ce / (Ca + Ce); abstractness A = abstract classes / classes (abstract = derives from ABC or
   Protocol, or has an @abstractmethod or a method that only raises NotImplementedError); distance
   D = |A + I - 1| for modules that define classes.
4. Dependency structure:
   - propagation cost and core (MacCormack, Rusnak and Baldwin 2006): density of the transitive closure incl.
     the diagonal; largest strongly connected component / n;
   - cycles: strongly connected components with more than one module;
   - Lakos (1996): CCD = sum over modules of the number of modules each one depends on, directly or
     indirectly, itself included; ACD = CCD / n; NCCD = CCD / CCD of a balanced binary tree of n modules,
     (n+1) * log2(n+1) - n. NCCD < 1: flatter than a balanced tree; > 1: more vertical / tightly coupled.
5. Class metrics (Chidamber and Kemerer 1994), per top-level class:
   WMC = sum of the methods' cyclomatic complexity; DIT = depth of inheritance (bases inside the code base
   followed, an outside base counts 1, none 0); NOC = direct subclasses in the code base; CBO = other classes
   coupled to it, in either direction, in the definition graph (strict: unresolved obj.m() calls ignored);
   RFC = methods + distinct names called from its methods (approximation).
6. Cohesion: LCOM4 (Hitz and Montazeri 1995) = connected components of the graph of a class's methods, linked
   when they use a common self attribute or one calls the other (constructor __init__ excluded, as it touches
   every attribute); 1 = cohesive. TCC (Bieman and Kang 1995) = share of method pairs that directly use a
   common attribute (classes with at least two such methods).
   Module LCOM4 (adaptation for module-level code): components of a module's top-level functions and classes,
   linked when one refers to the other or both use a common module-level name defined in the module.
Not computed: Decoupling Level (Mo et al., ICSE 2016) needs the design-rule-hierarchy tool chain (DV8);
Modularization Quality (Mancoridis et al.) needs a clustering of modules, which a flat package does not give.
"""
import ast, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure_modularity import Snapshot, load, measures  # noqa: E402

OUT = HERE / 'v2' / 'metrics'


def cyclomatic(fn):
    c = 1
    for n in ast.walk(fn):
        if n is not fn and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(n, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler)):
            c += 1
        elif isinstance(n, ast.BoolOp):
            c += len(n.values) - 1
        elif isinstance(n, ast.comprehension):
            c += 1 + len(n.ifs)
        elif hasattr(ast, 'match_case') and isinstance(n, ast.match_case):
            c += 1
    return c


def code_lines(src):
    return sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith('#'))


def dist(v):
    v = sorted(v)
    if not v:
        return dict(n=0)
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]
    return dict(n=len(v), mean=round(st.mean(v), 3), median=st.median(v), p90=q(0.9), max=v[-1])


def methods_of(cls):
    return [b for b in cls.body if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef))]


def self_attrs(fn):
    return {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'self'}


def components(nodes, edges):
    parent = {v: v for v in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in edges:
        parent[find(a)] = find(b)
    return len({find(v) for v in nodes})


def is_abstract(cls):
    for b in cls.bases:
        name = b.id if isinstance(b, ast.Name) else b.attr if isinstance(b, ast.Attribute) else ''
        if name in ('ABC', 'Protocol', 'ABCMeta'):
            return True
    for m in methods_of(cls):
        for d in m.decorator_list:
            if (isinstance(d, ast.Name) and d.id == 'abstractmethod') or (isinstance(d, ast.Attribute) and d.attr == 'abstractmethod'):
                return True
        body = [s for s in m.body if not (isinstance(s, ast.Expr) and isinstance(getattr(s, 'value', None), ast.Constant))]
        if len(body) == 1 and isinstance(body[0], ast.Raise):
            e = body[0].exc
            e = e.func if isinstance(e, ast.Call) else e
            if isinstance(e, ast.Name) and e.id == 'NotImplementedError':
                return True
    return False


def scc(g):
    """strongly connected components (iterative Tarjan)"""
    nodes = list(g)
    idx = {v: i for i, v in enumerate(nodes)}
    adj = [[idx[w] for w in g[v] if w in idx] for v in nodes]
    n = len(nodes)
    index, low, on, stack, comps, counter = [None] * n, [0] * n, [False] * n, [], [], 0
    for s in range(n):
        if index[s] is not None:
            continue
        work = [(s, 0)]
        index[s] = low[s] = counter; counter += 1; stack.append(s); on[s] = True
        while work:
            v, i = work[-1]
            if i < len(adj[v]):
                work[-1] = (v, i + 1)
                w = adj[v][i]
                if index[w] is None:
                    index[w] = low[w] = counter; counter += 1; stack.append(w); on[w] = True
                    work.append((w, 0))
                elif on[w]:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    c = []
                    while True:
                        w = stack.pop(); on[w] = False; c.append(nodes[w])
                        if w == v:
                            break
                    comps.append(c)
    return comps


def reach_counts(g):
    """number of nodes each node reaches, itself included"""
    out = {}
    for s in g:
        seen, todo = {s}, [s]
        while todo:
            v = todo.pop()
            for w in g.get(v, ()):
                if w not in seen:
                    seen.add(w); todo.append(w)
        out[s] = len(seen)
    return out


def analyse(cond, k):
    d = next(p for p in (HERE / cond).iterdir()
             if p.is_dir() and p.name.split('-')[0].isdigit() and int(p.name.split('-')[0]) == k)
    files = load(d / 'code_snapshot.tar')
    s = Snapshot(files)
    res = dict(condition=cond, k=k, feature=d.name.split('-', 1)[1])

    # 1. size
    loc = {f: code_lines(src) for f, src in files.items()}
    funcs, classes = [], []
    for f, tr in s.trees.items():
        for n in tr.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs.append((f, n))
            elif isinstance(n, ast.ClassDef):
                classes.append((f, n))
    res['size'] = dict(files=len(files), lines=sum(loc.values()), top_level_functions=len(funcs), classes=len(classes),
                       methods=sum(len(methods_of(c)) for _, c in classes), lines_per_file=dist(list(loc.values())))

    # 2. complexity
    cc = [cyclomatic(fn) for _, fn in funcs] + [cyclomatic(m) for _, c in classes for m in methods_of(c)]
    res['complexity'] = dict(cyclomatic=dist(cc), share_over_10=round(sum(1 for x in cc if x > 10) / len(cc), 4) if cc else None)

    # 3-4. module coupling and dependency structure
    g = s.file_graph()
    ca = defaultdict(int)
    for v, ws in g.items():
        for w in ws:
            ca[w] += 1
    ce = {v: len(ws) for v, ws in g.items()}
    inst = {v: ce[v] / (ce[v] + ca[v]) for v in g if ce[v] + ca[v]}
    cls_by_file = defaultdict(list)
    for f, c in classes:
        cls_by_file[f].append(c)
    absn = {f: sum(is_abstract(c) for c in cs) / len(cs) for f, cs in cls_by_file.items()}
    dmain = {f: abs(absn[f] + inst.get(f, 0) - 1) for f in absn}
    comps = scc(g)
    cyc = [c for c in comps if len(c) > 1]
    n = len(g)
    rc = reach_counts(g)
    ccd = sum(rc.values())
    bbt = (n + 1) * math.log2(n + 1) - n if n else 1
    m = measures(g)
    res['module_coupling'] = dict(Ca=dist([ca[v] for v in g]), Ce=dist(list(ce.values())),
                                  instability=dist(list(inst.values())),
                                  abstract_classes=sum(is_abstract(c) for _, c in classes),
                                  abstractness=dist(list(absn.values())),
                                  distance_main_sequence=dist(list(dmain.values())),
                                  share_modules_D_over_0_7=round(sum(1 for x in dmain.values() if x > 0.7) / len(dmain), 4) if dmain else None)
    res['dependency_structure'] = dict(modules=n, dependencies=m['edges'], propagation_cost=round(m['pc'], 4), core=round(m['core'], 4),
                                       cycles=len(cyc), modules_in_cycles=sum(len(c) for c in cyc),
                                       largest_cycle=max((len(c) for c in cyc), default=0),
                                       CCD=ccd, ACD=round(ccd / n, 2) if n else None, NCCD=round(ccd / bbt, 3) if n else None)

    # 5-6. classes: CK and cohesion
    dg = s.def_graph(False)
    rev = defaultdict(set)
    for u, vs in dg.items():
        for v in vs:
            rev[v].add(u)
    is_cls = {k2 for k2, node in s.defs.items() if isinstance(node, ast.ClassDef)}
    base_of = {}
    for f, c in classes:
        base_of[(f, c.name)] = [b.id if isinstance(b, ast.Name) else b.attr if isinstance(b, ast.Attribute) else '' for b in c.bases]
    name_to_cls = defaultdict(list)
    for f, c in classes:
        name_to_cls[c.name].append((f, c.name))

    def dit(key, seen=()):
        bases = [b for b in base_of.get(key, []) if b and b != 'object']
        if not bases or key in seen:
            return 0
        best = 1
        for b in bases:
            if b in name_to_cls:
                best = max(best, 1 + dit(name_to_cls[b][0], seen + (key,)))
        return best
    noc = defaultdict(int)
    for key, bs in base_of.items():
        for b in bs:
            for t in name_to_cls.get(b, []):
                noc[t] += 1
    wmc, dits, nocs, cbos, rfcs, lcom4, tcc = [], [], [], [], [], [], []
    for f, c in classes:
        key = (f, c.name)
        ms = methods_of(c)
        wmc.append(sum(cyclomatic(x) for x in ms))
        dits.append(dit(key))
        nocs.append(noc[key])
        cbos.append(len({t for t in dg.get(key, set()) | rev.get(key, set()) if t in is_cls and t != key}))
        called = {n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id for x in ms for n in ast.walk(x)
                  if isinstance(n, ast.Call) and isinstance(n.func, (ast.Attribute, ast.Name))}
        rfcs.append(len(ms) + len(called))
        work = [x for x in ms if x.name != '__init__']
        if len(work) >= 2:
            names = {x.name for x in work}
            attrs = {x.name: self_attrs(x) - names for x in work}
            calls = {x.name: self_attrs(x) & names for x in work}
            edges = [(a.name, b.name) for i, a in enumerate(work) for b in work[i + 1:]
                     if (attrs[a.name] & attrs[b.name]) or b.name in calls[a.name] or a.name in calls[b.name]]
            lcom4.append(components([x.name for x in work], edges))
            pairs = len(work) * (len(work) - 1) / 2
            tcc.append(sum(1 for i, a in enumerate(work) for b in work[i + 1:] if attrs[a.name] & attrs[b.name]) / pairs)
    res['classes_CK'] = dict(WMC=dist(wmc), DIT=dist(dits), NOC=dist(nocs), CBO=dist(cbos), RFC=dist(rfcs))
    res['cohesion'] = dict(LCOM4=dist(lcom4), share_LCOM4_over_1=round(sum(1 for x in lcom4 if x > 1) / len(lcom4), 4) if lcom4 else None,
                           TCC=dist([round(x, 3) for x in tcc]))
    mlcom = []
    for f, tr in s.trees.items():
        tops = [k2 for k2 in s.defs if k2[0] == f]
        if len(tops) < 2:
            continue
        local = {k2[1] for k2 in tops}
        assigned = {t.id for n in tr.body if isinstance(n, (ast.Assign, ast.AnnAssign))
                    for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)}
        uses = {k2[1]: {x.id for x in ast.walk(s.defs[k2]) if isinstance(x, ast.Name)} for k2 in tops}
        edges = [(a, b) for i, a in enumerate(sorted(local)) for b in sorted(local)[i + 1:]
                 if b in uses[a] or a in uses[b] or (uses[a] & uses[b] & assigned)]
        mlcom.append(components(sorted(local), edges))
    res['cohesion']['module_LCOM4'] = dist(mlcom)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{cond.replace('/', '_')}_k{k}.json").write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    for cond, k in zip(a[::2], a[1::2]):
        r = analyse(cond, int(k))
        print(json.dumps(r, indent=1))
