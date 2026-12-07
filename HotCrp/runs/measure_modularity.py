"""Static modularity measures of the rebuilt code, per feature step.

Usage (WSL, from HotCrp/runs):  python3 measure_modularity.py v2/default v2/modular
Reads <cond>/<k>-<F>/code_snapshot.tar (the agent's code after step k; Python only) and writes
<cond>/modularity.csv, plus MODULARITY.md and modularity_chart.svg in the parent folder of the first condition.

Two dependency graphs per snapshot.

1. FILE graph: one node per .py file. Edge A -> B when A uses something defined in B, the rule of MacCormack,
   Rusnak and Baldwin (2006: a file depends on another when it calls a function defined there):
   - a static import (`import x.y`, `from .x import y`, `from . import x`; relative imports resolved), or
   - a use of an injected shared object: `services.<attr>` -> the file defining the class named by the
     `Services` field `<attr>`; a use of `store` / `router` -> the file defining `Store` / `Router`.
     Receiving the `services` container adds no edge to the file that defines the container (changed
     2026-12-07: the old rule linked every module taking `services` to that file, which in the
     information-hiding code is server.py, and created a 59-module cycle that no import or call has).
   Two variants are also written: imports only (file_pc_imports) and the old rule (file_pc_container).
2. DEFINITION graph: one node per top-level function or class (a class's methods belong to the class node).
   Edge u -> v when u's body refers to v: by name in the same file, by a name imported from v's file, by
   `module.v`, or through `services.<attr>` (-> the attr's class). Method calls on other objects
   (`obj.m()`) cannot be resolved statically; two versions are reported:
   - strict: those calls ignored;
   - lenient: `obj.m()` linked to the class that defines a method `m` when exactly one class in the
     package defines it and the name is not a method of a built-in type (dict.get, list.append, str.split, ...),
     so calls on ordinary data are not linked to a class that happens to share the name.
   The definition graph is the one comparable across designs: the default design keeps almost all code in
   one file, so its file graph has a single node.

Measures on each graph (n nodes, reachability including each node itself):
- propagation cost (MacCormack, Rusnak and Baldwin 2006): the share of (u, v) pairs where a change to v
  can reach u through dependencies, i.e. density of the transitive closure with the diagonal; lower = a
  change spreads to fewer parts;
- core: the largest group of mutually dependent nodes (strongly connected component), as a share of n;
- fan-out mean, fan-in max, edge density.

Change impact, from snapshot k-1 to k (what the agent actually touched to build feature k):
- existing definitions modified, as a share of the definitions before the step (AST compared without
  positions, so moving code does not count);
- existing files modified, as a share of the files before the step;
- files touched (modified or added).
Limits: static analysis only (no getattr/dynamic dispatch); comments and docstrings count as changes
only when inside a definition's docstring.
"""
import ast, csv, hashlib, io, json, re, sys, tarfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILTIN_METHODS = set().union(*(dir(t) for t in (dict, list, str, set, bytes, tuple, int, float, frozenset)))
INJECTED = {'store': 'Store', 'router': 'Router', 'services': 'Services'}


def load(tar_path):
    files = {}
    with tarfile.open(tar_path) as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith('.py'):
                name = m.name[2:] if m.name.startswith('./') else m.name
                files[name] = t.extractfile(m).read().decode('utf-8', 'replace')
    return files


def modname(path):
    p = path[:-3].replace('/', '.')
    return p[:-9] if p.endswith('.__init__') else p


class Snapshot:
    def __init__(self, files):
        self.trees = {}
        for f, src in files.items():
            try:
                self.trees[f] = ast.parse(src)
            except SyntaxError:
                pass
        self.mod2file = {modname(f): f for f in self.trees}
        self.defs = {}                          # (file, name) -> node
        for f, tr in self.trees.items():
            for n in tr.body:
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    self.defs[(f, n.name)] = n
        self.class_file = defaultdict(list)     # class name -> files
        self.method_owner = defaultdict(set)    # method name -> {(file, class)}
        for (f, name), n in self.defs.items():
            if isinstance(n, ast.ClassDef):
                self.class_file[name].append(f)
                for b in n.body:
                    if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)) and not b.name.startswith('__') and b.name not in BUILTIN_METHODS:
                        self.method_owner[b.name].add((f, name))
        self.services_field = {}                # attr -> class name, from the Services dataclass
        for (f, name), n in self.defs.items():
            if name == 'Services' and isinstance(n, ast.ClassDef):
                for b in n.body:
                    if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name):
                        a = b.annotation
                        cname = a.id if isinstance(a, ast.Name) else a.attr if isinstance(a, ast.Attribute) else None
                        if cname:
                            self.services_field[b.target.id] = cname

    def resolve_from(self, f, node):
        """module name a `from X import ...` refers to, absolute."""
        if node.level == 0:
            return node.module or ''
        pkg = modname(f).split('.')
        if not f.endswith('__init__.py'):
            pkg = pkg[:-1]
        pkg = pkg[:len(pkg) - (node.level - 1)] if node.level > 1 else pkg
        return '.'.join(pkg + ([node.module] if node.module else []))

    def imports(self, f):
        """(module aliases: local name -> file, imported names: local name -> (file, name))"""
        mods, names = {}, {}
        for n in ast.walk(self.trees[f]):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in self.mod2file:
                        mods[a.asname or a.name] = self.mod2file[a.name]
            elif isinstance(n, ast.ImportFrom):
                base = self.resolve_from(f, n)
                for a in n.names:
                    sub = f'{base}.{a.name}' if base else a.name
                    if sub in self.mod2file:              # from pkg import module
                        mods[a.asname or a.name] = self.mod2file[sub]
                    elif base in self.mod2file:           # from module import name
                        names[a.asname or a.name] = (self.mod2file[base], a.name)
        return mods, names

    def class_target(self, cname, prefer=None):
        fs = self.class_file.get(cname) or []
        if not fs:
            return None
        return (prefer if prefer in fs else fs[0], cname)

    def file_graph(self, mode='calls'):
        """mode 'calls' (main, as MacCormack et al. 2006: A depends on B when A uses something defined in B):
             imports, `services.<attr>` -> the file of the attr's class, and a use of `store` / `router` -> the
             file of Store / Router. Receiving the `services` container, or naming a parameter, adds nothing.
           mode 'imports': static imports only.
           mode 'container' (the rule used before 2026-12-07): as 'calls', plus any `services`/`store`/`router`
             name or parameter -> the file that defines Services / Store / Router."""
        g = {f: set() for f in self.trees}
        for f in self.trees:
            mods, names = self.imports(f)
            for tf in mods.values():
                g[f].add(tf)
            for tf, _ in names.values():
                g[f].add(tf)
            if mode == 'imports':
                g[f].discard(f)
                continue
            for n in ast.walk(self.trees[f]):
                if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'services':
                    c = self.services_field.get(n.attr)
                    t = c and self.class_target(c)
                    if t:
                        g[f].add(t[0])
                elif isinstance(n, ast.Name) and n.id in INJECTED and (mode == 'container' or n.id != 'services'):
                    t = self.class_target(INJECTED[n.id])
                    if t:
                        g[f].add(t[0])
                elif mode == 'container' and isinstance(n, ast.arg) and n.arg in INJECTED:
                    t = self.class_target(INJECTED[n.arg])
                    if t:
                        g[f].add(t[0])
            g[f].discard(f)
        return g

    def def_graph(self, lenient):
        g = {d: set() for d in self.defs}
        for f in self.trees:
            mods, names = self.imports(f)
            local = {name for (ff, name) in self.defs if ff == f}
            for (ff, name), node in self.defs.items():
                if ff != f:
                    continue
                src = (f, name)
                for n in ast.walk(node):
                    tgt = []
                    if isinstance(n, ast.Name):
                        if n.id in local:
                            tgt.append((f, n.id))
                        elif n.id in names and names[n.id] in self.defs:
                            tgt.append(names[n.id])
                        elif n.id in INJECTED and n.id != 'services':   # same rule as file_graph('calls')
                            t = self.class_target(INJECTED[n.id]); t and tgt.append(t)
                    elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                        v = n.value.id
                        if v in mods and (mods[v], n.attr) in self.defs:
                            tgt.append((mods[v], n.attr))
                        elif v == 'services' and n.attr in self.services_field:
                            t = self.class_target(self.services_field[n.attr]); t and tgt.append(t)
                        elif lenient and v not in mods and len(self.method_owner.get(n.attr, ())) == 1:
                            tgt.append(next(iter(self.method_owner[n.attr])))
                    elif lenient and isinstance(n, ast.Attribute) and len(self.method_owner.get(n.attr, ())) == 1:
                        tgt.append(next(iter(self.method_owner[n.attr])))
                    for t in tgt:
                        if t != src and t in g:
                            g[src].add(t)
        return g


def measures(g):
    """propagation cost, core share, mean fan-out, max fan-in, density."""
    nodes = list(g)
    n = len(nodes)
    if n == 0:
        return dict(n=0, edges=0, pc=None, core=None, fanout=None, fanin_max=None, density=None)
    idx = {v: i for i, v in enumerate(nodes)}
    adj = [[idx[w] for w in g[v] if w in idx] for v in nodes]
    # Tarjan SCC, iterative
    index, low, on, st, comp = [None] * n, [0] * n, [False] * n, [], [-1] * n
    comps, counter = [], 0
    for s in range(n):
        if index[s] is not None:
            continue
        work = [(s, 0)]
        index[s] = low[s] = counter; counter += 1; st.append(s); on[s] = True
        while work:
            v, i = work[-1]
            if i < len(adj[v]):
                work[-1] = (v, i + 1)
                w = adj[v][i]
                if index[w] is None:
                    index[w] = low[w] = counter; counter += 1; st.append(w); on[w] = True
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
                        w = st.pop(); on[w] = False; comp[w] = len(comps); c.append(w)
                        if w == v:
                            break
                    comps.append(c)
    # Tarjan emits components in reverse topological order: successors first
    reach = [0] * len(comps)
    for ci, c in enumerate(comps):
        r = 0
        for v in c:
            r |= 1 << v
            for w in adj[v]:
                if comp[w] != ci:
                    r |= reach[comp[w]]
        reach[ci] = r
    total = sum(bin(reach[comp[v]]).count('1') for v in range(n))
    edges = sum(len(a) for a in adj)
    fanin = [0] * n
    for a in adj:
        for w in a:
            fanin[w] += 1
    return dict(n=n, edges=edges, pc=total / n / n, core=max(len(c) for c in comps) / n,
                fanout=edges / n, fanin_max=max(fanin), density=edges / (n * (n - 1)) if n > 1 else 0.0)


def fingerprints(snap):
    fp = {}
    for (f, name), node in snap.defs.items():
        fp[(f, name)] = hashlib.sha1(ast.dump(node, include_attributes=False).encode()).hexdigest()
    return fp


def file_fp(files):
    out = {}
    for f, src in files.items():
        try:
            out[f] = hashlib.sha1(ast.dump(ast.parse(src)).encode()).hexdigest()
        except SyntaxError:
            out[f] = hashlib.sha1(src.encode()).hexdigest()
    return out


def run(cond):
    D = HERE / cond
    steps = sorted((int(p.name.split('-')[0]), p) for p in D.iterdir()
                   if p.is_dir() and re.match(r'^\d+-', p.name) and (p / 'code_snapshot.tar').exists())
    rows, prev = [], None
    for k, p in steps:
        files = load(p / 'code_snapshot.tar')
        s = Snapshot(files)
        fg, dgs, dgl = measures(s.file_graph()), measures(s.def_graph(False)), measures(s.def_graph(True))
        fi, fc = measures(s.file_graph('imports')), measures(s.file_graph('container'))
        fp, ffp = fingerprints(s), file_fp(files)
        row = dict(k=k, feature=p.name.split('-', 1)[1], py_files=len(files), defs=len(s.defs),
                   file_pc=fg['pc'], file_core=fg['core'], file_fanout=fg['fanout'], file_fanin_max=fg['fanin_max'],
                   file_pc_imports=fi['pc'], file_core_imports=fi['core'],
                   file_pc_container=fc['pc'], file_core_container=fc['core'],
                   def_pc_strict=dgs['pc'], def_core_strict=dgs['core'], def_fanout_strict=dgs['fanout'],
                   def_pc_lenient=dgl['pc'], def_core_lenient=dgl['core'], def_fanout_lenient=dgl['fanout'])
        if prev:
            pfp, pffp = prev
            common = [d for d in pfp if d in fp]
            row['defs_modified'] = sum(1 for d in common if fp[d] != pfp[d])
            row['defs_added'] = sum(1 for d in fp if d not in pfp)
            row['share_defs_modified'] = row['defs_modified'] / len(pfp) if pfp else None
            mod_f = [f for f in pffp if f in ffp and ffp[f] != pffp[f]]
            add_f = [f for f in ffp if f not in pffp]
            row['files_modified'] = len(mod_f)
            row['files_added'] = len(add_f)
            row['share_files_modified'] = len(mod_f) / len(pffp) if pffp else None
        rows.append(row)
        prev = (fp, ffp)
        print(cond, k, row['py_files'], row['defs'], round(fg['pc'], 3), round(dgs['pc'], 3), round(dgl['pc'], 3),
              row.get('share_defs_modified'), flush=True)
    keys = list(rows[-1].keys())
    with open(D / 'modularity.csv', 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    for c in sys.argv[1:]:
        run(c)
