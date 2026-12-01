#!/usr/bin/env python3
"""start_points.py -- Step 3: what the agent starts from, per run.
PROMPT: chars, words; path-like tokens that resolve to a repo file/dir; code-like identifiers (backticked, snake_case,
  camelCase, dotted) and whether they occur in / are defined in production code at the starting state, and whether they are
  defined in a reference file. 'specific' identifier = defined in <= 3 production files. Reference files pointed to by the
  prompt: by path (same rule as xb_extract nav_prompt: full path, or basename > 6 chars), by a specific identifier they
  define, or either. Starting state: base commit (SWE-Pro, DS); base commit + mask.patch (FB).
FB MASKING: for each reference file, at base+mask: (a) names it defined at module level at base (defs, classes, assignments,
  import-bound re-exports) that are gone; (b) other python files (prod / visible tests) whose imports of the file now dangle
  (from-import of a removed name, attribute access mod.name on an imported module alias, import of a deleted module);
  (c) names used in the file itself that became undefined (Load names not bound anywhere in the file, not builtins, not
  undefined at base; skipped if a star import is present); (d) __all__ entries that no longer exist.
TRANSCRIPT (round 0, main thread): first file opened (Read tool or bash read of a repo path), first edited production file
  (= seed of build_locdist), whether each is a reference file / named by the prompt / defines a specific prompt identifier;
  error signals in tool output before the first edit (ImportError, NameError, undefined, cannot find name, ...).
Read-only on inputs; temporary mask-application dirs inside ./tmp_mask are deleted."""
import ast, builtins, shutil, tempfile, sys
from collections import defaultdict
from common import *
M = pd.read_csv(O / 'run_meta.csv'); L = pd.read_csv(AD / 'runs_locdist.csv')[['run', 'lang', 'seed', 'seed_in_gold']]
M = fix_lang(M.merge(L, on='run'))
sbp_gold = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp_gold[j['instance_id']] = j['patch']
FBT = Path.home() / 'features/fbrun/featurebench/tasks'
BUILTINS = set(dir(builtins)) | {'__file__', '__name__', '__doc__', '__all__', '__path__', '__spec__', '__loader__', '__package__',
                                 '__builtins__', '__version__', '__class__', '__qualname__', '__module__', '__annotations__', '__debug__'}
DEFRE = {
    'python': [re.compile(r'^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_]\w*)', re.M), re.compile(r'^([A-Za-z_]\w*)\s*(?::[^=\n]*)?=(?!=)', re.M)],
    'go': [re.compile(r'^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)', re.M), re.compile(r'^\s*type\s+([A-Za-z_]\w*)', re.M),
           re.compile(r'^(?:const|var)\s+([A-Za-z_]\w*)', re.M), re.compile(r'^\t([A-Za-z_]\w*)\s+(?:=|[A-Za-z*\[\]])', re.M)],
    'ts': [re.compile(r'\b(?:function\*?|class|interface|type|enum|namespace)\s+([A-Za-z_$][\w$]*)'),
           re.compile(r'\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*[=:]'),
           re.compile(r'^\s+(?:(?:public|private|protected|static|async|readonly|override|get|set)\s+)*([A-Za-z_$][\w$]*)\s*(?:<[^>]*>)?\([^)]*\)\s*[:{]', re.M),
           re.compile(r'^\s+([A-Za-z_$][\w$]*)\s*[?]?:\s', re.M)],
    'rust': [re.compile(r'\b(?:fn|struct|enum|trait|type|const|static|mod|union)\s+([A-Za-z_]\w*)'), re.compile(r'macro_rules!\s*(\w+)')]}
DEFRE['js'] = DEFRE['ts']
WORD = re.compile(r'[A-Za-z_$][\w$]*')
def defs_of(text, lang):
    s = set()
    for rx in DEFRE[lang]: s.update(rx.findall(text))
    return s

# ---------------------------------------------------------------- prompt tokens
BT = re.compile(r'`([^`\n]{1,200})`')
PATHTOK = re.compile(r'(?<![\w/])((?:[\w.@-]+/)+[\w.@-]+/?|[\w-]+\.(?:py|go|ts|tsx|js|jsx|mjs|cjs|rs))(?![\w/])')
IDTOK = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*')
STOP = {'self', 'None', 'True', 'False', 'null', 'true', 'false', 'this', 'return', 'import', 'from', 'class', 'def', 'func', 'const'}
def code_like(t):
    return ('_' in t.strip('_') or re.search(r'[a-z][A-Z]', t) or re.search(r'[A-Z][a-z]+[A-Z]', t) or '.' in t)
def prompt_tokens(text):
    ids = set(); bt = BT.findall(text)
    for span in bt:
        for t in IDTOK.findall(span):
            if len(t) >= 3 and t not in STOP: ids.add(t)
    for t in IDTOK.findall(BT.sub(' ', text)):
        if len(t) >= 4 and code_like(t) and not re.fullmatch(r'[a-z]+\.[a-z]{2,4}', t) and t not in STOP: ids.add(t)
    # dotted -> also each component (a.b.c -> c, and the full token)
    out = set()
    for t in ids:
        out.add(t)
        for c in t.split('.'):
            if len(c) >= 3 and c not in STOP and (code_like(c) or t in ''.join(bt)): out.add(c)
    paths = {m.rstrip('/') for m in PATHTOK.findall(text) if not m.startswith(('http', 'www.')) and '://' not in m}
    return out, paths, len(bt)

def named_by_prompt(g, prompt):  # identical rule to xb_extract.behaviour nav 'prompt'
    return g in prompt or ('/' in g and os.path.basename(g) in prompt and len(os.path.basename(g)) > 6)

# ---------------------------------------------------------------- python static helpers (FB masking)
def py_modname(p):
    parts = p[:-3].split('/')
    if parts[-1] == '__init__': parts = parts[:-1]
    names = ['.'.join(parts)]
    if parts and parts[0] in ('src', 'lib', 'python') and len(parts) > 1: names.append('.'.join(parts[1:]))
    return names
def toplevel_names(tree):
    s = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): s.add(n.name)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name): s.add(x.id)
        elif isinstance(n, (ast.AnnAssign, ast.AugAssign)) and isinstance(n.target, ast.Name): s.add(n.target.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                if a.name != '*': s.add((a.asname or a.name).split('.')[0])
        elif isinstance(n, (ast.If, ast.Try, ast.With)):
            for x in ast.walk(n):
                if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): s.add(x.name)
                elif isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): s.add(x.id)
                elif isinstance(x, (ast.Import, ast.ImportFrom)):
                    for a in x.names:
                        if a.name != '*': s.add((a.asname or a.name).split('.')[0])
    return s
def bound_and_loaded(tree):
    bound, loaded, star = set(), set(), False
    for x in ast.walk(tree):
        if isinstance(x, ast.Name):
            (bound if isinstance(x.ctx, (ast.Store, ast.Del)) else loaded).add(x.id)
        elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): bound.add(x.name)
        elif isinstance(x, ast.arg): bound.add(x.arg)
        elif isinstance(x, (ast.Import, ast.ImportFrom)):
            for a in x.names:
                if a.name == '*': star = True
                else: bound.add((a.asname or a.name).split('.')[0])
        elif isinstance(x, ast.ExceptHandler) and x.name: bound.add(x.name)
        elif isinstance(x, (ast.Global, ast.Nonlocal)): bound.update(x.names)
        elif hasattr(ast, 'MatchAs') and isinstance(x, ast.MatchAs) and x.name: bound.add(x.name)
        elif hasattr(ast, 'MatchStar') and isinstance(x, ast.MatchStar) and x.name: bound.add(x.name)
    return bound, loaded, star
def undefined(text):
    try: t = ast.parse(text)
    except Exception: return None
    b, l, star = bound_and_loaded(t)
    if star: return None
    return l - b - BUILTINS
def dunder_all(tree):
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__all__' for t in n.targets) and isinstance(n.value, (ast.List, ast.Tuple)):
            return {e.value for e in n.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return set()
def imports_of(tree, fpath):
    """yield (module, name or None, alias) for from-imports and imports; relative imports resolved against fpath"""
    pkg = fpath[:-3].split('/')[:-1] if not fpath.endswith('__init__.py') else fpath.split('/')[:-1]
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            if n.level:
                up = pkg[:len(pkg) - n.level + 1] if n.level - 1 <= len(pkg) else []
                mod = '.'.join(up + ([n.module] if n.module else []))
            else: mod = n.module or ''
            for a in n.names: out.append(('from', mod, a.name, a.asname or a.name))
        elif isinstance(n, ast.Import):
            for a in n.names: out.append(('import', a.name, None, a.asname or a.name.split('.')[0]))
    return out

def apply_mask(gd, sha, mask_text, tmpbase):
    files = re.findall(r'^diff --git a/(\S+) b/(\S+)', mask_text, re.M)
    paths = sorted({b for a, b in files})
    base, _ = cat_files(gd, sha, paths)
    tmp = Path(tempfile.mkdtemp(dir=tmpbase))
    try:
        for p, t in base.items():
            (tmp / p).parent.mkdir(parents=True, exist_ok=True); (tmp / p).write_text(t)
        (tmp / '_mask.patch').write_text(mask_text)
        r = subprocess.run(['git', 'apply', '--whitespace=nowarn', '_mask.patch'], cwd=tmp, capture_output=True)
        if r.returncode: raise RuntimeError('mask apply failed: ' + r.stderr.decode()[-200:])
        masked = {}
        for p in paths:
            q = tmp / p; masked[p] = q.read_text(errors='replace') if q.exists() else None  # None = deleted by mask
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return base, masked

def fb_masking(r, gd, paths, G):
    mask = (FBT / r.iid / 'mask.patch').read_text(errors='replace')
    tb = O / 'tmp_mask'; tb.mkdir(exist_ok=True)
    base_m, masked_m = apply_mask(gd, r.base_commit, mask, tb)
    pyfiles = [p for p in paths if p.endswith('.py') and not SKIP_DIR.search(p)]
    cont, _ = cat_files(gd, r.base_commit, pyfiles)
    state = dict(cont); state.update({p: t for p, t in masked_m.items() if t is not None})
    for p, t in masked_m.items():
        if t is None: state.pop(p, None)
    # gold check: share of gold '+' lines that are mask '-' lines
    gold_plus = {l[1:].strip() for l in Path(r.gold).read_text(errors='replace').splitlines() if l.startswith('+') and not l.startswith('+++') and l[1:].strip()}
    mask_minus = {l[1:].strip() for l in mask.splitlines() if l.startswith('-') and not l.startswith('---') and l[1:].strip()}
    gold_in_mask = len(gold_plus & mask_minus) / max(1, len(gold_plus))
    # module -> ref file; removed names per ref file
    refpy = [g for g in G if g.endswith('.py')]
    removed = {}; modmap = {}
    for g in refpy:
        bt = cont.get(g) if g in cont else base_m.get(g)
        mt = state.get(g)
        try: bn = toplevel_names(ast.parse(bt)) if bt else set()
        except Exception: bn = set()
        try: mn = toplevel_names(ast.parse(mt)) if mt else set()
        except Exception: mn = set()
        removed[g] = (bn - mn) if mt is not None else {'<module deleted>'}
        for nm in py_modname(g): modmap[nm] = g
    hits = defaultdict(lambda: dict(self_undef=0, all_dangling=0, imp_prod=0, imp_test=0, importers=set()))
    # (c)+(d) self
    for g in refpy:
        mt = state.get(g); bt = cont.get(g) or base_m.get(g)
        if mt is None: continue
        ub, um = undefined(bt) if bt else set(), undefined(mt)
        if um is not None: hits[g]['self_undef'] = len(um - (ub or set()))
        try:
            da = dunder_all(ast.parse(mt)); mn = toplevel_names(ast.parse(mt))
            hits[g]['all_dangling'] = len(da - mn)
        except Exception: pass
    # (b) importers
    for f, t in state.items():
        if not t or not any(nm.split('.')[-1] in t for nm in modmap): continue
        try: tree = ast.parse(t)
        except Exception: continue
        aliases = {}
        for kind, mod, name, alias in imports_of(tree, f):
            if kind == 'from':
                if mod in modmap:
                    g = modmap[mod]
                    if g != f and (name in removed[g] or '<module deleted>' in removed[g]):
                        hits[g]['imp_test' if TEST_RE.search(f) else 'imp_prod'] += 1; hits[g]['importers'].add(f)
                    elif g != f: pass
                full = (mod + '.' + name) if mod else name
                if full in modmap and modmap[full] != f:
                    g = modmap[full]; aliases[alias] = g
                    if '<module deleted>' in removed[g]:
                        hits[g]['imp_test' if TEST_RE.search(f) else 'imp_prod'] += 1; hits[g]['importers'].add(f)
            else:
                if mod in modmap and modmap[mod] != f:
                    g = modmap[mod]; aliases[alias if alias != mod.split('.')[0] or '.' not in mod else mod] = g
                    if '<module deleted>' in removed[g]:
                        hits[g]['imp_test' if TEST_RE.search(f) else 'imp_prod'] += 1; hits[g]['importers'].add(f)
        if aliases:
            for x in ast.walk(tree):
                if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id in aliases:
                    g = aliases[x.value.id]
                    if x.attr in removed[g]:
                        hits[g]['imp_test' if TEST_RE.search(f) else 'imp_prod'] += 1; hits[g]['importers'].add(f)
    rows = []
    for g in refpy:
        h = hits[g]
        rows.append(dict(file=g, removed_names=len(removed[g]) if '<module deleted>' not in removed[g] else -1, deleted=int('<module deleted>' in removed[g]),
                         self_undef=h['self_undef'], all_dangling=h['all_dangling'], dangling_importers_prod=h['imp_prod'],
                         dangling_importers_test=h['imp_test'], n_importer_files=len(h['importers']),
                         disc_self=int(h['self_undef'] > 0 or h['all_dangling'] > 0), disc_import=int(h['imp_prod'] + h['imp_test'] > 0),
                         disc_any=int(h['self_undef'] > 0 or h['all_dangling'] > 0 or h['imp_prod'] + h['imp_test'] > 0)))
    return rows, state, gold_in_mask, len(mask_minus)

# ---------------------------------------------------------------- transcript
ERR = re.compile(r'ImportError|ModuleNotFoundError|cannot import name|NameError|is not defined|has no attribute|undefined: |Cannot find name|'
                 r'has no exported member|is not exported|unresolved import|cannot find (?:value|function|type)|undefined (?:method|field|reference)|not declared by package')
def calls_of(tr):
    ev = first_round(load_events(tr)); res = {}
    for e in ev:
        if e.get('type') == 'user':
            for c in (e.get('message', {}).get('content') or []):
                if isinstance(c, dict) and c.get('type') == 'tool_result':
                    cc = c.get('content'); res[c.get('tool_use_id')] = cc if isinstance(cc, str) else '\n'.join(x.get('text', '') for x in (cc or []) if isinstance(x, dict))
    calls = []
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                inp = c.get('input') or {}; cats, cmd = categorize(c.get('name'), inp)
                calls.append((c.get('name'), inp, cats, cmd, res.get(c.get('id'), '') or ''))
    return calls

# ---------------------------------------------------------------- main
CACHE = {}; RUN = []; FBF = []; IDS = []
only = sys.argv[1:]
for r in M.itertuples():
    if only and r.bench not in only: continue
    lang = r.lang; gd = gitdir_for(r.bench, r.repo)
    key = (r.bench, r.repo, r.base_commit, lang)
    if key not in CACHE:
        paths = ls_tree(gd, r.base_commit)
        src = [p for p in paths if is_src(p, lang)]
        cont, miss = cat_files(gd, r.base_commit, src)
        CACHE.clear(); CACHE[key] = (paths, src, cont, miss)
    paths, src, cont, miss = CACHE[key]
    pset = set(paths); idx = suffix_index(paths); dirset = {os.path.dirname(p) for p in paths}
    gt = (sbp_gold.get(r.iid) or sbp_gold.get('instance_' + r.iid) or '') if r.bench == 'swebench_pro' else Path(r.gold).read_text(errors='replace')
    G = parse_diff(gt)
    state = cont; row = dict(bench=r.bench, run=r.run, task=r.task, ref_files=len(G), blobs_missing=miss)
    if r.bench == 'featurebench':
        rows, st, gim, mm = fb_masking(r, gd, paths, G)
        for x in rows: FBF.append(dict(run=r.run, task=r.task, **x))
        state = {p: st.get(p) for p in src if st.get(p) is not None}
        for p in G:
            if p.endswith('.py') and st.get(p) is not None: state[p] = st[p]
        fd = pd.DataFrame(rows)
        row.update(fb_gold_plus_in_mask_minus=gim, fb_mask_removed_lines=mm,
                   fb_disc_any_share=fd.disc_any.mean() if len(fd) else np.nan, fb_disc_import_share=fd.disc_import.mean() if len(fd) else np.nan,
                   fb_disc_self_share=fd.disc_self.mean() if len(fd) else np.nan, fb_deleted_files=int(fd.deleted.sum()) if len(fd) else 0)
    prompt = Path(r.prompt).read_text(errors='replace')
    ids, ptoks, nbt = prompt_tokens(prompt)
    # definitions and words at the starting state (production files of the task language)
    defs_by_file = {p: defs_of(t, lang) for p, t in state.items() if t}
    def_count = defaultdict(int)
    for p, s in defs_by_file.items():
        for x in s: def_count[x] += 1
    words = set()
    for t in state.values():
        if t: words.update(WORD.findall(t))
    idl = sorted(ids)
    last = {t: t.split('.')[-1] for t in idl}
    occurs = [t for t in idl if last[t] in words]
    defined = [t for t in idl if def_count.get(last[t], 0) > 0]
    specific = [t for t in idl if 0 < def_count.get(last[t], 0) <= 3]
    refdefs = {g: defs_by_file.get(g, set()) for g in G}
    def_in_ref = [t for t in idl if any(last[t] in s for s in refdefs.values())]
    spec_set = {last[t] for t in specific}
    ref_by_sym = {g for g, s in refdefs.items() if s & spec_set}
    ref_by_path = {g for g in G if named_by_prompt(g, prompt)}
    path_hits = [t for t in ptoks if t in pset or t in dirset or resolve(t, pset, idx) or any(d.endswith('/' + t) or d == t for d in dirset if t.count('/') >= 1 and len(t) > 4)]
    row.update(prompt_chars=len(prompt), prompt_words=len(prompt.split()), prompt_code_spans=nbt, prompt_ids=len(idl), prompt_ids_occur=len(occurs),
               prompt_ids_defined=len(defined), prompt_ids_specific=len(specific), prompt_ids_defined_in_ref=len(def_in_ref),
               prompt_path_tokens=len(ptoks), prompt_paths_in_repo=len(path_hits),
               ref_named_by_path_share=len(ref_by_path) / max(1, len(G)), ref_pointed_by_symbol_share=len(ref_by_sym) / max(1, len(G)),
               ref_pointed_any_share=len(ref_by_path | ref_by_sym) / max(1, len(G)))
    IDS.append(dict(run=r.run, ids=';'.join(idl[:80]), specific=';'.join(specific[:40])))
    # ---- transcript
    calls = calls_of(r.transcript)
    fe = next((i for i, c in enumerate(calls) if 'edit' in c[2]), len(calls))
    first_open = None; first_open_i = None; first_prod_open = None
    for i, (n, inp, cats, cmd, out) in enumerate(calls):
        if 'read' not in cats and n != 'Read': continue
        for p in touched_paths(n, inp, cmd):
            q = resolve(p, pset, idx)
            if q:
                if first_open is None: first_open, first_open_i = q, i
                if first_prod_open is None and prod(q): first_prod_open = q
        if first_open and first_prod_open: break
    seed = r.seed if isinstance(r.seed, str) and r.seed else None
    def flags(f, pre):
        if not f: return {pre + 'is_ref': np.nan, pre + 'named': np.nan, pre + 'sym': np.nan}
        return {pre + 'is_ref': int(f in G), pre + 'named': int(named_by_prompt(f, prompt)),
                pre + 'sym': int(bool(defs_by_file.get(f, set()) & spec_set))}
    row.update(first_open=first_open or '', first_open_call=first_open_i if first_open_i is not None else np.nan, first_prod_open=first_prod_open or '',
               seed=seed or '', calls_pre_edit_tr=fe)
    row.update(flags(first_open, 'fo_')); row.update(flags(first_prod_open, 'fpo_')); row.update(flags(seed, 'seed_'))
    # error signals before the first edit
    errs = [c for c in calls[:fe] if ERR.search(c[4] or '')]
    refmods = {os.path.basename(g) for g in G} | {os.path.splitext(os.path.basename(g))[0] for g in G if len(os.path.splitext(os.path.basename(g))[0]) > 4}
    row.update(pre_edit_error_calls=len(errs), pre_edit_error_any=int(len(errs) > 0),
               pre_edit_error_mentions_ref=int(any(any(m in (c[4] or '') for m in refmods) for c in errs)))
    RUN.append(row)
    print(f"{r.bench[:5]} {r.task[:34]:34s} ids {len(idl):3d} spec {len(specific):3d} inref {len(def_in_ref):3d} ref_path {row['ref_named_by_path_share']:.2f} ref_sym {row['ref_pointed_by_symbol_share']:.2f} "
          f"fo {str(first_open)[-30:]:30s} fo_ref {row['fo_is_ref']} seed_ref {row['seed_is_ref']} err {len(errs)} fb_disc {row.get('fb_disc_any_share', '')}", flush=True)
suffix = ('_' + '_'.join(only)) if only else ''
pd.DataFrame(RUN).to_csv(O / f'start_points{suffix}.csv', index=False)
pd.DataFrame(FBF).to_csv(O / f'fb_masking_perfile{suffix}.csv', index=False)
pd.DataFrame(IDS).to_csv(O / f'prompt_ids{suffix}.csv', index=False)
shutil.rmtree(O / 'tmp_mask', ignore_errors=True)
print('done', len(RUN))
