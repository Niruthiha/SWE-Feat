"""How the agent navigated code larger than its context window: extension phase, features 101-110, four designs.

Usage (WSL, from HotCrp/runs):  python3 navigation.py      -> v2/navigation.csv (one row per design and feature)

Per step (main agent; no step used subagents):
- code_tokens: estimated tokens of the code at the end of the step (summary_v2.tsv); window: context window (100k).
- calls by kind, from each Bash command's first word: search (grep, rg, find, ls, tree, wc, git), read (cat, sed -n,
  head, tail, nl, awk), edit (Write/Edit tools, sed -i, heredocs, python writing files), run (servers, curl, tests).
- before_edit: tool calls before the first edit.
- lines_read / share: distinct lines of the code that existed at the start of the step that the agent displayed
  (Read; cat, sed -n, head, tail, incl. output piped into head / sed -n; grep -n hits). `cd` is tracked.
- files_read; modified: existing files whose content changed; mod_read: of those, how many the agent displayed.
- precision: share of the lines read that lie in files the step then modified.
- comp: compactions; peak: peak context tokens; reread: files displayed both before and after a compaction;
  displayed: lines displayed counting repeats (displayed / lines_read = re-reading overhead).
"""
import sys, json, re, glob, shlex, csv, collections, tarfile, hashlib, posixpath
from pathlib import Path
RUNS = Path(__file__).resolve().parent
CODE = ('.py', '.sh', '.sql', '.js', '.ts', '.html', '.css', '.toml', '.cfg', '.ini')
def code_lines(tar_path):
    res = {}
    with tarfile.open(tar_path) as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith(CODE):
                res[m.name.lstrip('./')] = t.extractfile(m).read().decode(errors='replace').count('\n')
    return res
ROOT='/work'
def resolve(tok, cwd):
    tok=tok.strip().strip('"\'')
    p=tok if tok.startswith('/') else posixpath.normpath(posixpath.join(cwd, tok))
    return p[len(ROOT)+1:] if p.startswith(ROOT+'/') else None
def lines_read(transcript, files):
    seen={f:set() for f in files}; uses={}; cwd=[ROOT]; phase=[0]; byphase={}; total=[0]
    def add(rel,a,b):
        if rel in seen:
            n=files[rel]; r=range(max(1,a),min(n,b)+1); seen[rel].update(r); total[0]+=len(r)
            if len(r): byphase.setdefault(rel,set()).add(phase[0])
    def bash(cmd):
        grep_ctx=[]
        for seg in re.split(r'&&|\|\||;|\n', cmd):
            parts=seg.split('|'); first=parts[0].strip()
            try: w=shlex.split(first)
            except ValueError: continue
            if not w: continue
            if w[0]=='cd':
                if len(w)>1:
                    d=w[1] if w[1].startswith('/') else posixpath.normpath(posixpath.join(cwd[0],w[1]))
                    cwd[0]=d
                continue
            # limits from later pipeline stages
            lim=None; rng=None
            for p in parts[1:]:
                p=p.strip()
                m=re.match(r'head\s+(?:-n\s*)?-?(\d+)',p)
                if m: lim=int(m.group(1))
                m=re.search(r"sed\s+-n\s+'?(\d+),(\d+)p",p)
                if m: rng=(int(m.group(1)),int(m.group(2)))
            fs=[r for r in (resolve(x,cwd[0]) for x in w[1:] if not x.startswith('-')) if r in seen]
            if w[0] in ('cat','nl'):
                if rng:
                    for f in fs[:1]: add(f,*rng)
                elif lim is not None:
                    left=lim
                    for f in fs:
                        take=min(left,files[f]); add(f,1,take); left-=take
                        if left<=0: break
                else:
                    for f in fs: add(f,1,files[f])
            elif w[0]=='sed' and '-n' in w:
                for prog in w[1:]:
                    for a,b in re.findall(r'(\d+),(\d+)p',prog):
                        for f in fs: add(f,int(a),int(b))
                    for a in re.findall(r'(?:^|;)(\d+),\$p',prog):
                        for f in fs: add(f,int(a),files[f])
            elif w[0] in ('head','tail'):
                n=10
                for i,x in enumerate(w):
                    if x=='-n' and i+1<len(w) and w[i+1].lstrip('+').isdigit(): n=int(w[i+1].lstrip('+'))
                    elif re.fullmatch(r'-n?\d+',x): n=int(re.sub(r'\D','',x))
                for f in fs: add(f,1,n) if w[0]=='head' else add(f,files[f]-n+1,files[f])
            elif w[0] in ('grep','rg'):
                grep_ctx.append((cwd[0], fs))
        return grep_ctx
    for line in open(transcript, errors='replace'):
        try: e=json.loads(line)
        except ValueError: continue
        if e.get("type")=="system" and e.get("subtype")=="compact_boundary": phase[0]+=1; continue
        m=e.get('message') if isinstance(e.get('message'),dict) else None
        if not m or not isinstance(m.get('content'),list): continue
        for b in m['content']:
            if not isinstance(b,dict): continue
            if b.get('type')=='tool_use':
                i=b.get('input') or {}
                if b['name']=='Read':
                    off=int(i.get('offset') or 1); lim=int(i.get('limit') or 2000)
                    add(resolve(i.get('file_path',''),cwd[0]),off,off+lim-1)
                    uses[b['id']]=('Read',None)
                elif b['name']=='Bash':
                    uses[b['id']]=('Bash',bash(i.get('command','')))
            elif b.get('type')=='tool_result':
                u=uses.get(b.get('tool_use_id'))
                if not u or u[0]!='Bash' or not u[1]: continue
                txt=b['content'] if isinstance(b['content'],str) else ''.join(c.get('text','') for c in b['content'] if isinstance(c,dict))
                gcwd,gfs=u[1][-1]
                for l in txt.splitlines():
                    mm=re.match(r'^([\w./-]+\.\w+)[:-](\d+)[:-]',l)
                    if mm:
                        r=resolve(mm.group(1),gcwd)
                        if r in seen: add(r,int(mm.group(2)),int(mm.group(2))); continue
                    mm=re.match(r'^(\d+)[:-]',l)
                    if mm and len(gfs)==1: add(gfs[0],int(mm.group(1)),int(mm.group(1)))
    return seen, byphase, total[0]
def contents(tar):
    out={}
    with tarfile.open(tar) as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith(CODE): out[m.name.lstrip('./')]=hashlib.md5(t.extractfile(m).read()).hexdigest()
    return out
SEARCH={'grep','rg','find','ls','tree','wc','git'}; READ={'cat','sed','head','tail','less','nl','awk'}
def classify(cmd):
    first=re.split(r'&&|\|\||;|\n',cmd.strip())[0].strip()
    w=first.split()
    w0=w[0] if w else ''
    if w0=='cd' and len(re.split(r'&&|;',cmd))>1: return classify(re.split(r'&&|;',cmd,1)[1])
    if w0 in SEARCH: return 'search'
    if w0 in READ and not re.search(r'sed\s+-i',first) and '>' not in first: return 'read'
    if re.search(r'sed\s+-i|apply_patch|cat\s*>|<<|python3? - |\.write\(',cmd) and not re.search(r'curl|pytest|unittest',cmd): return 'edit'
    if re.search(r'curl|pytest|unittest|start\.sh|server|python3? .*test|sqlite3|kill|sleep',cmd): return 'run'
    return 'other'
def events(path):
    """ordered main-agent tool uses and compaction markers"""
    ev=[]; sub=0
    for line in open(path,errors='replace'):
        try: e=json.loads(line)
        except ValueError: continue
        if e.get('type')=='system' and e.get('subtype')=='compact_boundary': ev.append(('COMPACT',None)); continue
        m=e.get('message') if isinstance(e.get('message'),dict) else None
        if e.get('type')!='assistant' or not m: continue
        for b in m.get('content') or []:
            if isinstance(b,dict) and b.get('type')=='tool_use':
                if e.get('parent_tool_use_id'): sub+=1; continue
                ev.append((b['name'],b.get('input') or {}))
    return ev,sub
def step_dirs(c,base):
    out=[]
    for k in range(101,111):
        d=glob.glob(str(RUNS/'v2'/c/f'{k}-*'))[0]; prev=glob.glob(str(RUNS/'v2'/(c if k>101 else base)/f'{k-1:03d}-*'))+glob.glob(str(RUNS/'v2'/(c if k>101 else base)/f'{k-1}-*'))
        out.append((k,Path(d),Path(prev[0])))
    return out
summ={}
for c,base in (('default','default'),('modular_plain','modular'),('parnas_plain','parnas'),('modular_reuse_plain','modular_reuse')):
    srow={r['k']:r for r in csv.DictReader(open(RUNS/'v2'/c/'summary_v2.tsv'),delimiter='\t')}
    rows=[]
    for k,d,prev in step_dirs(c,base):
        before=code_lines(prev/'code_snapshot.tar'); tot=sum(before.values())
        ca,cb=contents(prev/'code_snapshot.tar'),contents(d/'code_snapshot.tar')
        modified={f for f in ca if f in cb and ca[f]!=cb[f]}
        seen,byphase,disp=lines_read(d/"transcript.jsonl",before)
        readfiles={f for f,v in seen.items() if v}
        rd=sum(len(v) for v in seen.values())
        ev,sub=events(d/'transcript.jsonl')
        cats=collections.Counter(); first_edit=None; n=0; comp_idx=[]
        for i,(name,inp) in enumerate(ev):
            if name=='COMPACT': comp_idx.append(n); continue
            n+=1
            if name=='Bash': cat=classify(inp.get('command',''))
            elif name in ('Edit','Write','MultiEdit','NotebookEdit'): cat='edit'
            elif name=='Read': cat='read'
            elif name in ('Task','Agent'): cat='subagent'
            else: cat='other'
            cats[cat]+=1
            if cat=='edit' and first_edit is None: first_edit=n
        reread=sum(1 for f,p in byphase.items() if len(p)>1)
        r=srow[str(k)]
        rows.append(dict(k=k,code_tokens=int(r['code_tokens_est']),window=int(r['context_window']),peak=int(r['peak_context']),comp=int(r['compactions']),
            calls=n,sub=sub,search=cats['search'],read=cats['read'],edit=cats['edit'],run=cats['run'],other=cats['other']+cats['subagent'],
            before_edit=first_edit-1 if first_edit else n, files_at_start=len(before), lines_at_start=tot,lines_read=rd,share=rd/tot,
            files_read=len(readfiles),modified=len(modified),mod_read=len(modified&readfiles),
            prec=(sum(len(seen[f]) for f in modified&readfiles)/rd if rd else 0), reread=reread,displayed=disp,
            new_ok=r['new_tests_passed']))
    summ[c]=rows
w = csv.DictWriter(open(RUNS / 'v2' / 'navigation.csv', 'w', newline=''), fieldnames=['design'] + list(rows[0]))
w.writeheader()
for c, R in summ.items():
    for x in R: w.writerow({'design': c, **x})
