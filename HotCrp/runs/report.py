"""Per-feature report for one condition: cost, tool calls, compactions, pass/fail, failures by cause, code size,
share of the existing code the agent read; plus a cost-per-feature chart (SVG) marking where the code passed
100k and 150k tokens.

Usage (WSL, repo root):  python3 HotCrp/runs/report.py <run folder, e.g. default>
Inputs:  runs/<cond>/<k>-<F>/ (transcript.jsonl, grade.json, measures.json or summary.tsv row, code_snapshot.tar)
         runs/<cond>/CAUSES.csv  (test, cause, note): the reviewed cause of every failing test: agent | spec | test.
         Failing tests with no entry are counted as "unreviewed".
         runs/DROPPED.txt  tests removed from grading (one id per line, # comments).
Output:  runs/<cond>/report.csv, runs/<cond>/REPORT.md, runs/<cond>/cost_chart.svg

"Share of the code read": of the code lines that existed when the step started (code files in the snapshot after
step k-1), the share the agent displayed through its tools: Read (offset/limit), and in Bash `cat`, `sed -n 'a,bp'`,
`head`, `tail` on a file, and the line numbers printed by `grep -n`. A lower bound in one sense (output piped
through other filters is not parsed) and approximate in another (line numbers drift once the agent edits a file).
"""
import csv, io, json, re, shlex, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
COND = sys.argv[1]
D = HERE / COND
CODE = ('.py', '.sh', '.sql', '.js', '.ts', '.html', '.css', '.toml', '.cfg', '.ini')
DROPPED = {l.split('#')[0].strip() for l in open(HERE / 'DROPPED.txt')} - {''} if (HERE / 'DROPPED.txt').exists() else set()
CAUSE = {}
if (D / 'CAUSES.csv').exists():
    for r in csv.DictReader(open(D / 'CAUSES.csv', encoding='utf-8')):
        CAUSE[r['test']] = r['cause']


def steps():
    out = []
    for p in sorted(D.iterdir()):
        m = re.match(r'^(\d+)-(\w+)$', p.name)
        if m and (p / 'grade.json').exists():
            out.append((int(m.group(1)), m.group(2), p))
    return sorted(out)


def code_lines(tar_path):
    """{relative path: number of lines} of the code files in a snapshot."""
    res = {}
    if not tar_path.exists():
        return res
    with tarfile.open(tar_path) as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith(CODE):
                res[m.name.lstrip('./')] = t.extractfile(m).read().decode(errors='replace').count('\n')
    return res


def norm(path):
    p = path.strip().strip('"\'')
    for pre in ('/work/', './'):
        if p.startswith(pre):
            p = p[len(pre):]
    return p


def lines_read(transcript, files):
    """{file: set(line numbers)} the agent displayed, for files in `files` (main agent and subagents)."""
    seen = {f: set() for f in files}
    uses = {}
    def add(f, a, b):
        f = norm(f)
        if f in seen:
            n = files[f]
            seen[f].update(range(max(1, a), min(n, b) + 1))
    for line in open(transcript, errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        m = e.get('message') if isinstance(e.get('message'), dict) else None
        if not m or not isinstance(m.get('content'), list):
            continue
        for b in m['content']:
            if not isinstance(b, dict):
                continue
            if b.get('type') == 'tool_use':
                uses[b['id']] = (b['name'], b.get('input') or {})
                if b['name'] == 'Read':
                    i = b['input']; off = int(i.get('offset') or 1); lim = int(i.get('limit') or 2000)
                    add(i.get('file_path', ''), off, off + lim - 1)
                if b['name'] == 'Bash':
                    parse_bash(b['input'].get('command', ''), add, files)
            elif b.get('type') == 'tool_result' and uses.get(b.get('tool_use_id'), ('',))[0] == 'Bash':
                cmd = uses[b['tool_use_id']][1].get('command', '')
                if 'grep' in cmd and '-n' in cmd:
                    txt = b['content'] if isinstance(b['content'], str) else ''.join(
                        c.get('text', '') for c in b['content'] if isinstance(c, dict))
                    targets = [norm(t) for t in re.findall(r'[\w./-]+\.(?:py|sh|sql|js|ts|html|css)', cmd)]
                    single = [t for t in targets if t in files]
                    for l in txt.splitlines():
                        mm = re.match(r'^([\w./-]+):(\d+)[:-]', l)
                        if mm and norm(mm.group(1)) in files:
                            add(mm.group(1), int(mm.group(2)), int(mm.group(2)))
                        else:
                            mm = re.match(r'^(\d+)[:-]', l)
                            if mm and len(single) == 1:
                                add(single[0], int(mm.group(1)), int(mm.group(1)))
    return seen


def parse_bash(cmd, add, files):
    for seg in re.split(r'&&|\|\||;|\n', cmd):
        first = seg.split('|')[0].strip()
        try:
            w = shlex.split(first)
        except ValueError:
            continue
        if not w:
            continue
        fs = [x for x in w[1:] if norm(x) in files]
        if w[0] == 'cat':
            for f in fs:
                add(f, 1, files[norm(f)])
        elif w[0] == 'sed' and '-n' in w:
            for prog in w[1:]:
                for a, b2 in re.findall(r'(\d+),(\d+)p', prog):
                    for f in fs:
                        add(f, int(a), int(b2))
        elif w[0] in ('head', 'tail'):
            n = 10
            for i, x in enumerate(w):
                if x == '-n' and i + 1 < len(w) and w[i + 1].lstrip('+').isdigit():
                    n = int(w[i + 1].lstrip('+'))
                elif re.fullmatch(r'-\d+', x):
                    n = int(x[1:])
            for f in fs:
                tot = files[norm(f)]
                add(f, 1, n) if w[0] == 'head' else add(f, tot - n + 1, tot)


def transcript_counts(path):
    res, calls, comp = {}, 0, 0
    for line in open(path, errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get('type') == 'result':
            res = e
        if e.get('type') == 'system' and e.get('subtype') == 'compact_boundary':
            comp += 1
        m = e.get('message') if isinstance(e.get('message'), dict) else None
        if e.get('type') == 'assistant' and m and not e.get('parent_tool_use_id'):
            calls += sum(1 for b in (m.get('content') or []) if isinstance(b, dict) and b.get('type') == 'tool_use')
    return float(res.get('total_cost_usd') or 0), calls, comp


rows, prev_tar = [], None
for k, F, p in steps():
    cost, calls, comp = transcript_counts(p / 'transcript.jsonl')
    g = [x for x in json.load(open(p / 'grade.json')) if x['test'] not in DROPPED]
    new = [x for x in g if x['feature'] == F]
    fails = [x['test'] for x in g if not x['passed']]
    by = {'agent': 0, 'spec': 0, 'test': 0, 'unreviewed': 0}
    for t in fails:
        by[CAUSE.get(t, 'unreviewed')] += 1
    before = code_lines(prev_tar) if prev_tar else {}
    tot = sum(before.values())
    rd = sum(len(v) for v in lines_read(p / 'transcript.jsonl', before).values()) if tot else 0
    meas = json.load(open(p / 'measures.json')) if (p / 'measures.json').exists() else {}
    after = code_lines(p / 'code_snapshot.tar')
    rows.append(dict(k=k, feature=F, cost_usd=round(cost, 4), tool_calls=calls, compactions=comp,
                     new_passed=sum(x['passed'] for x in new), new_total=len(new),
                     result='pass' if not fails else 'fail', failing_tests=len(fails),
                     fail_agent=by['agent'], fail_spec=by['spec'], fail_test=by['test'], fail_unreviewed=by['unreviewed'],
                     failing=' '.join(fails),
                     code_lines=sum(after.values()), code_tokens_est=meas.get('code_tokens_est', ''),
                     code_lines_at_start=tot, lines_read=rd, share_read=round(rd / tot, 3) if tot else ''))
    prev_tar = p / 'code_snapshot.tar'

# code tokens for pilot steps without measures.json: from summary.tsv
if (D / 'summary.tsv').exists():
    old = {r['k']: r for r in csv.DictReader(open(D / 'summary.tsv'), delimiter='\t')}
    for r in rows:
        if r['code_tokens_est'] == '' and str(r['k']) in old:
            r['code_tokens_est'] = int(old[str(r['k'])]['code_tokens_est'])

with open(D / 'report.csv', 'w', newline='', encoding='utf-8') as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def cross(th):
    return next((r for r in rows if r['code_tokens_est'] != '' and int(r['code_tokens_est']) >= th), None)


# ---- chart (hand-written SVG: no plotting library in the WSL image) ----
W, H, L, R, T, B = 960, 380, 60, 20, 40, 50
n = len(rows); ymax = max(r['cost_usd'] for r in rows) * 1.1
x = lambda i: L + (W - L - R) * (i + 0.5) / n
y = lambda v: T + (H - T - B) * (1 - v / ymax)
bw = max(1.0, (W - L - R) / n - 2)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
       f'<rect width="{W}" height="{H}" fill="#fff"/>',
       f'<text x="{L}" y="20" font-size="14" fill="#222">Agent cost per feature ({COND} condition), USD</text>']
step = 0.5 if ymax < 4 else 1.0
v = 0.0
while v <= ymax:
    svg.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e5e5e5"/>'
               f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end" fill="#666">{v:.1f}</text>')
    v += step
for i, r in enumerate(rows):
    h = y(0) - y(r['cost_usd'])
    col = '#2a6fdb' if r['result'] == 'pass' else '#d9822b'
    svg.append(f'<rect x="{x(i) - bw / 2:.1f}" y="{y(r["cost_usd"]):.1f}" width="{bw:.1f}" height="{h:.1f}" rx="1" fill="{col}">'
               f'<title>k={r["k"]} {r["feature"]}: ${r["cost_usd"]:.2f}, {r["tool_calls"]} tool calls, '
               f'{r["compactions"]} compactions, code {r["code_tokens_est"]} tokens, {r["result"]}</title></rect>')
    if r['k'] % 10 == 0:
        svg.append(f'<text x="{x(i):.1f}" y="{H - B + 15}" text-anchor="middle" fill="#666">{r["k"]}</text>')
for th, lab in ((100000, '100k'), (150000, '150k')):
    c = cross(th)
    if c:
        i = rows.index(c)
        svg.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{T}" y2="{y(0):.1f}" stroke="#444" stroke-dasharray="4 3"/>'
                   f'<text x="{x(i) + 4:.1f}" y="{T + 12}" fill="#222">code passes {lab} tokens (k={c["k"]}, {c["feature"]})</text>')
svg.append(f'<text x="{(L + W - R) / 2}" y="{H - 12}" text-anchor="middle" fill="#444">feature step k (build order)</text>')
svg.append(f'<rect x="{W - 250}" y="{T - 30}" width="10" height="10" fill="#2a6fdb"/><text x="{W - 236}" y="{T - 21}" fill="#444">all tests pass</text>'
           f'<rect x="{W - 150}" y="{T - 30}" width="10" height="10" fill="#d9822b"/><text x="{W - 136}" y="{T - 21}" fill="#444">some test fails</text>')
svg.append('</svg>')
(D / 'cost_chart.svg').write_text('\n'.join(svg), encoding='utf-8')

# ---- REPORT.md ----
last = rows[-1]
tot_cost = sum(r['cost_usd'] for r in rows)
c100, c150 = cross(100000), cross(150000)
fin = last['failing'].split()
fin_by = {c: sum(1 for t in fin if CAUSE.get(t, 'unreviewed') == c) for c in ('agent', 'spec', 'test', 'unreviewed')}
shares = [r['share_read'] for r in rows if r['share_read'] != '']
md = [f'# Per-feature report: {COND}', '',
      f'{len(rows)} feature steps; agent cost ${tot_cost:.2f}; tool calls {sum(r["tool_calls"] for r in rows)}; '
      f'compactions {sum(r["compactions"] for r in rows)}.',
      f'Code passed 100k tokens at k={c100["k"]} ({c100["feature"]}) and 150k at k={c150["k"]} ({c150["feature"]}).' if c100 and c150 else '',
      f'Final grading (after the last step): {last["failing_tests"]} failing tests: agent {fin_by["agent"]}, spec {fin_by["spec"]}, '
      f'test {fin_by["test"]}, unreviewed {fin_by["unreviewed"]}.',
      f'Share of the existing code the agent read per step: median {sorted(shares)[len(shares) // 2]:.2f}.' if shares else '',
      f'Dropped tests (not graded): {", ".join(sorted(DROPPED)) or "none"}.', '',
      'A step "fails" if any graded test (new or earlier) fails after it. Causes come from CAUSES.csv (reviewed by hand): '
      '**agent** (the spec states the behaviour; the code does not do it), **spec** (the spec is missing, wrong or misleading), '
      '**test** (the test relies on behaviour no spec states, or is otherwise invalid).', '',
      '![cost per feature](cost_chart.svg)', '',
      '| k | feature | cost $ | tool calls | compactions | new tests | result | fails: agent / spec / test / unrev. | code lines | code tokens | share of code read |',
      '|---|---|---|---|---|---|---|---|---|---|---|']
for r in rows:
    md.append(f'| {r["k"]} | {r["feature"]} | {r["cost_usd"]:.2f} | {r["tool_calls"]} | {r["compactions"]} | {r["new_passed"]}/{r["new_total"]} | '
              f'{r["result"]} | {r["fail_agent"]} / {r["fail_spec"]} / {r["fail_test"]} / {r["fail_unreviewed"]} | {r["code_lines"]} | '
              f'{r["code_tokens_est"]} | {r["share_read"] if r["share_read"] != "" else "-"} |')
(D / 'REPORT.md').write_text('\n'.join(x for x in md if x is not None) + '\n', encoding='utf-8')
print('\n'.join(md[:7]))
