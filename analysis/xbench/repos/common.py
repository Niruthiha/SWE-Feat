"""common.py -- shared helpers. Reuses (by exec) the definitions of ana_dist/build_locdist.py (which itself reuses
xb_extract.py's prod() filter and transcript parsing), so filters, diff parsing and import-graph construction are identical."""
import os, re, json, subprocess
from pathlib import Path
import numpy as np, pandas as pd
os.environ['GIT_NO_LAZY_FETCH'] = '1'
O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'
A = Path.home() / 'features/xb_analysis'
_src = (AD / 'build_locdist.py').read_text()
NS = {'__file__': str(AD / 'build_locdist.py')}
exec(_src[:_src.index('# ---------------------------------------------------------------- transcripts')], NS)
_t = _src[_src.index('# ---------------------------------------------------------------- transcripts'):_src.index('# ---------------------------------------------------------------- main')]
exec(_t, NS)
prod, TEST_RE, SKIP_DIR = NS['prod'], NS['TEST_RE'], NS['SKIP_DIR']
parse_diff, dirdist, mod2, dparts = NS['parse_diff'], NS['dirdist'], NS['mod2'], NS['dparts']
make_repo, overlay_adj, bfs, imp_measures, graph_file, lang_exts = (NS[k] for k in ('make_repo', 'overlay_adj', 'bfs', 'imp_measures', 'graph_file', 'lang_exts'))
load_events, first_round, categorize, touched_paths, match_gold = (NS[k] for k in ('load_events', 'first_round', 'categorize', 'touched_paths', 'match_gold'))
FB_REPO = NS['FB_REPO']
SRC_EXT = {'python': ('.py',), 'go': ('.go',), 'ts': NS['JS_EXT'], 'js': NS['JS_EXT'], 'rust': ('.rs',)}
ALL_CODE_EXT = ('.py', '.go', '.rs') + NS['JS_EXT']

def fix_lang(M):
    """runs whose reference patch has no code-language majority ('other', 2 flipt runs): use the repo's language from its other runs"""
    M = M.copy(); maj = M[M.lang != 'other'].groupby('repo').lang.agg(lambda s: s.value_counts().index[0])
    M['lang_patch'] = M.lang
    M.loc[M.lang == 'other', 'lang'] = M.loc[M.lang == 'other', 'repo'].map(maj)
    return M

def gitdir_for(bench, repo, task_iid=None):
    if bench == 'featurebench':
        key = next(k for k in FB_REPO if k in repo.lower()); return A / 'repos' / FB_REPO[key] / '.git'
    return O / 'clones' / re.sub(r'[^A-Za-z0-9]', '_', repo)

def git(gd, *a, inp=None):
    return subprocess.run(['git', '--git-dir', str(gd)] + list(a), capture_output=True, input=inp, env=os.environ)

def ls_tree(gd, sha):
    r = git(gd, 'ls-tree', '-r', '--name-only', sha)
    if r.returncode: raise RuntimeError(r.stderr.decode()[-300:])
    return r.stdout.decode(errors='replace').splitlines()

def cat_files(gd, sha, paths):
    if not paths: return {}, 0
    out = git(gd, 'cat-file', '--batch', inp=''.join(f'{sha}:{p}\n' for p in paths).encode()).stdout
    res = {}; i = 0; missing = 0
    for p in paths:
        nl = out.index(b'\n', i); hdr = out[i:nl].decode(); i = nl + 1
        if hdr.endswith('missing') or hdr.endswith('ambiguous'): missing += 1; continue
        size = int(hdr.split()[2]); res[p] = out[i:i + size].decode(errors='replace'); i += size + 1
    return res, missing

def is_src(p, lang):
    return p.endswith(SRC_EXT[lang]) and prod(p) and not SKIP_DIR.search(p) and not p.endswith('.d.ts')

def suffix_index(paths):
    """map every path suffix (by components) to the set of full paths -> resolve transcript paths like /app/x/y.py"""
    idx = {}
    for p in paths:
        parts = p.split('/')
        for k in range(len(parts)):
            idx.setdefault('/'.join(parts[k:]), set()).add(p)
    return idx

def resolve(path, paths_set, idx):
    path = path.replace('\\', '/').strip()
    if path in paths_set: return path
    parts = [x for x in path.split('/') if x not in ('', '.')]
    for k in range(len(parts)):
        s = '/'.join(parts[k:])
        if s in paths_set: return s
        c = idx.get(s)
        if c and len(c) == 1 and k > 0: return next(iter(c))
    return None
