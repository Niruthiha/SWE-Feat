#!/usr/bin/env python3
"""repo_metrics.py -- Step 2: repository characteristics at each task's base commit.
Per (repo, base commit): task-language production source files (prod() filter of xb_extract.py, vendored dirs and .d.ts
excluded) and their non-blank LOC; all-language code files; directory depth mean/max; files per directory; package
units (dirs holding source files = Go packages / Python dirs; level-2 path prefixes as in build_locdist mod2(); manifest
roots: package.json (ts/js), Cargo.toml (rust), go.mod (go), pyproject.toml/setup.py (python));
import graph (build_locdist.py code; python/go/ts/js; Rust not computed): nodes, edges, density, mean degree, largest
component share, mean shortest path and reachable-pair share (BFS from <=300 sampled sources, uncapped).
Per run: reference-file import structure (pairs within 1 hop, files with another reference file within 1 hop, mean hops,
cap 6, unconnected = 7) and for SWE-bench Pro (not computed before) the agent-side a0_imp_* and per-file import hops
from the seed (same definitions as build_locdist.py).
Read-only on inputs. FeatureBench: local repos (git cat-file); others: depth-1 fetches in ./clones."""
import sys, json, random
from collections import deque
from common import *
M = pd.read_csv(O / 'run_meta.csv'); L = pd.read_csv(AD / 'runs_locdist.csv')[['run', 'lang', 'seed']]
M = fix_lang(M.merge(L, on='run'))
sbp_gold = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp_gold[j['instance_id']] = j['patch']
W = Path('/mnt/c/Users/$USER/SWE-Feat'); H = Path.home() / 'features/SWE-Feat/deepswe/harness'
MANI = {'ts': ('package.json',), 'js': ('package.json',), 'rust': ('Cargo.toml',), 'go': ('go.mod',), 'python': ('pyproject.toml', 'setup.py')}
FIXT = re.compile(r'(^|/)(fixtures?|__fixtures__|test-?fixtures|examples?|node_modules)/')
random.seed(11)

def graph_stats(adj, nodes):
    n = len(nodes); e = sum(len(adj.get(u, ())) for u in nodes) // 2
    seen = set(); comps = []
    for s in nodes:
        if s in seen: continue
        q = deque([s]); seen.add(s); c = 0
        while q:
            u = q.popleft(); c += 1
            for v in adj.get(u, ()):
                if v not in seen: seen.add(v); q.append(v)
        comps.append(c)
    src = random.sample(sorted(nodes), min(300, n)) if n else []
    dsum = 0; dcnt = 0; reach = 0
    for s in src:
        dist = {s: 0}; q = deque([s])
        while q:
            u = q.popleft()
            for v in adj.get(u, ()):
                if v not in dist: dist[v] = dist[u] + 1; q.append(v)
        dsum += sum(dist.values()); dcnt += len(dist) - 1; reach += len(dist) - 1
    return dict(g_nodes=n, g_edges=e, g_density=2 * e / (n * (n - 1)) if n > 1 else np.nan, g_mean_degree=2 * e / n if n else np.nan,
                g_lcc_share=max(comps) / n if n else np.nan, g_mean_sp=dsum / dcnt if dcnt else np.nan,
                g_reach_share=reach / (len(src) * (n - 1)) if n > 1 and src else np.nan)

def gold_text(r):
    if r.bench == 'swebench_pro': return sbp_gold.get(r.iid) or sbp_gold.get('instance_' + r.iid) or ''
    return Path(r.gold).read_text(errors='replace')
def r0_diff(r):
    if r.bench == 'deepswe': rd = H / 'runs' / r.run
    else: rd = W / {'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[r.bench] / 'runs' / r.run
    return (rd / 'rounds/r00/diff.patch').read_text(errors='replace')

REPO_ROWS = []; RUN_ROWS = []; FILE_ROWS = []
groups = M.groupby(['bench', 'repo', 'base_commit', 'lang'], sort=False)
only = sys.argv[1:]
for (bench, repo, sha, lang), g in groups:
    if only and bench not in only: continue
    gd = gitdir_for(bench, repo)
    rec = dict(bench=bench, repo=repo, base_commit=sha, lang=lang, runs=len(g))
    try:
        paths = ls_tree(gd, sha)
    except Exception as e:
        rec['error'] = 'ls-tree: ' + str(e)[:120]; REPO_ROWS.append(rec); print(rec, flush=True); continue
    src = [p for p in paths if is_src(p, lang)]
    anycode = [p for p in paths if p.endswith(ALL_CODE_EXT) and prod(p) and not SKIP_DIR.search(p) and not p.endswith('.d.ts')]
    exts = lang_exts(lang)
    gfiles = [p for p in paths if exts and graph_file(p, exts)]
    meta = [p for p in paths if p.endswith(('go.mod', 'package.json')) and not SKIP_DIR.search(p)]
    want = sorted(set(src) | set(gfiles) | set(meta))
    cont, miss = cat_files(gd, sha, want)
    loc = sum(sum(1 for l in cont[p].splitlines() if l.strip()) for p in src if p in cont)
    depth = [len(dparts(p)) for p in src]
    dirs = {}
    for p in src: dirs[os.path.dirname(p)] = dirs.get(os.path.dirname(p), 0) + 1
    mani = [p for p in paths if os.path.basename(p) in MANI[lang] and not FIXT.search(p)]
    rec.update(files_total=len(paths), src_files=len(src), anycode_files=len(anycode), src_loc=loc, blobs_missing=miss, blobs_wanted=len(want),
               depth_mean=float(np.mean(depth)) if depth else np.nan, depth_max=max(depth) if depth else np.nan,
               src_dirs=len(dirs), files_per_dir_mean=float(np.mean(list(dirs.values()))) if dirs else np.nan,
               files_per_dir_median=float(np.median(list(dirs.values()))) if dirs else np.nan,
               mod2_units=len({mod2(p) for p in src}), manifest_roots=len(mani))
    repo_obj = None
    if exts:
        gc = {p: cont[p] for p in gfiles if p in cont}; mt = {p: cont[p] for p in meta if p in cont}
        try:
            repo_obj = make_repo(lang, gc, mt, paths)
            rec.update(graph_stats(repo_obj.base_adj, set(gc)))
        except Exception as e:
            rec['error'] = 'graph: ' + repr(e)[:120]
    REPO_ROWS.append(rec)
    print(f"{bench[:5]} {repo:35s} {sha[:8]} {lang:6s} src {rec['src_files']:6d} loc {loc:8d} miss {miss} nodes {rec.get('g_nodes')} edges {rec.get('g_edges')} sp {rec.get('g_mean_sp')}", flush=True)
    # ---- per run
    for r in g.itertuples():
        G = parse_diff(gold_text(r)); a0 = parse_diff(r0_diff(r))
        row = dict(bench=bench, run=r.run, repo=repo, base_commit=sha)
        if repo_obj is not None:
            nb, _ = overlay_adj(repo_obj, G)
            cf = sorted(p for p in G if graph_file(p, exts))
            hs = []; near = {p: 0 for p in cf}
            for i, a in enumerate(cf):
                d = bfs(nb, a)
                for b in cf[i + 1:]:
                    h = d.get(b, 7); hs.append(h)
                    if h <= 1: near[a] = 1; near[b] = 1
            row.update(ref_graph_files=len(cf), ref_pairs=len(hs), ref_pairs_1hop_share=float(np.mean([h <= 1 for h in hs])) if hs else np.nan,
                       ref_files_with_1hop_neighbour_share=float(np.mean(list(near.values()))) if len(cf) > 1 else np.nan,
                       ref_imp_mean_recomputed=float(np.mean(hs)) if hs else (0.0 if cf else np.nan),
                       ref_pairs_unconnected_share=float(np.mean([h == 7 for h in hs])) if hs else np.nan)
            # degree of reference files in the base graph (how central the change sites are)
            degs = [len(repo_obj.base_adj.get(p, ())) for p in cf if p in repo_obj.base]
            row['ref_mean_degree'] = float(np.mean(degs)) if degs else np.nan
            ia, _ = imp_measures(repo_obj, a0, 'a0_'); row.update({k + '_recomputed': v for k, v in ia.items()})
            seed = r.seed if isinstance(r.seed, str) and r.seed else None
            if seed and graph_file(seed, exts):
                nb_a, _ = overlay_adj(repo_obj, {**G, **({seed: a0[seed]} if seed in a0 and seed not in G else {})})
                ds = bfs(nb_a, seed)
                for f in G:
                    if f == seed: continue
                    FILE_ROWS.append(dict(bench=bench, run=r.run, file=f, imp_hops_recomputed=(ds.get(f, 7) if graph_file(f, exts) else np.nan)))
        # reference-file tree position
        row['ref_files'] = len(G); row['ref_depth_mean'] = float(np.mean([len(dparts(p)) for p in G])) if G else np.nan
        row['ref_dir_size_mean'] = float(np.mean([dirs.get(os.path.dirname(p), 0) for p in G])) if G else np.nan
        RUN_ROWS.append(row)
suffix = ('_' + '_'.join(only)) if only else ''
pd.DataFrame(REPO_ROWS).to_csv(O / f'repo_metrics{suffix}.csv', index=False)
pd.DataFrame(RUN_ROWS).to_csv(O / f'run_repo_metrics{suffix}.csv', index=False)
pd.DataFrame(FILE_ROWS).to_csv(O / f'perfile_imphops{suffix}.csv', index=False)
print('done', len(REPO_ROWS), len(RUN_ROWS), len(FILE_ROWS))
