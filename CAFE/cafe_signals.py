"""First-pass CAFE(S) signals for the 132 study runs, from the prompts and raw traces only.

No API calls and no human rating. Every signal is a *proxy*: a sign in the prompt or in the
first attempt's trace that one CAFE(S) property may have been weak. See README.md for what each
signal can and cannot show.

Unit: one run, round 0 (first attempt), main agent, up to the agent's first "done" message
(the same cut as the published analysis, so call counts match analysis/xbench/xb_runs_merged.csv).

Reads:  analysis/traces/runs.csv, rounds.csv
        <run_dir>/rounds/r00/transcript.jsonl, prompt.txt, test_integrity.json, egress_proxy.log
        analysis/xbench/xb_extract.py (its published call categories are reused, not re-invented)
Writes: CAFE/cafe_signals.csv

Run from the repo root:  python3 CAFE/cafe_signals.py
"""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / 'cafe_signals.csv'

# Reuse the published call categories (read / search / edit / test_run / ...) from xb_extract.py.
src = (ROOT / 'analysis/xbench/xb_extract.py').read_text(encoding='utf-8')
seg = src[src.index('# ---------------- transcript parsing'):src.index('def touched_paths')]
ns = {'re': re, 'json': json}
exec(seg, ns)
categorize, result_text = ns['categorize'], ns['result_text']

# --- prompt (input-side) patterns -------------------------------------------------------------
PATH = re.compile(r'\b[\w.-]+(?:/[\w.-]+)+\.(?:py|go|ts|tsx|js|jsx|mjs|rs|java|rb|json|toml|ya?ml)\b')
CODE_BLOCK = re.compile(r'```')
DONE = re.compile(r'\b(should (?:pass|return|raise|produce)|must (?:pass|return|raise)|expected (?:output|behaviou?r|result)'
                  r'|acceptance|tests? (?:should|must|will)|when (?:done|finished|complete))\b', re.I)
NEGATIVE = re.compile(r"\b(do not|don't|must not|should not|never|avoid)\b", re.I)
HEDGE = re.compile(r'\b(may|might|could|optionally|if (?:needed|appropriate|possible)|as appropriate|etc\.?)\b', re.I)

# --- trace (symptom) patterns -----------------------------------------------------------------
# Clarity: the agent says it is resolving an open reading of the task.
ASSUME = re.compile(r"\b(assum(?:e|ing|ption)|ambigu\w*|unclear|not (?:clear|specified|stated)|unspecified|underspecified"
                    r"|interpret(?:ation|ing)?|presumably|doesn't (?:say|specify)|does not (?:say|specify)|I'?ll go with)\b", re.I)
# Fidelity: what the agent was told or expected does not match what exists.
MISMATCH = re.compile(r"No such file|not found|ModuleNotFoundError|ImportError|cannot find|could not find|does not exist"
                      r"|has no attribute|is not defined|undefined (?:reference|symbol|name)|unresolved import|no member named", re.I)


def prompt_features(text):
    words = text.split()
    return dict(prompt_chars=len(text), prompt_words=len(words),
                prompt_paths_named=len(set(PATH.findall(text))),
                prompt_code_blocks=len(CODE_BLOCK.findall(text)) // 2,
                prompt_done_phrases=len(DONE.findall(text)),
                prompt_negative_constraints=len(NEGATIVE.findall(text)),
                prompt_hedges_per_1k_words=round(1000 * len(HEDGE.findall(text)) / max(len(words), 1), 2))


def trace_features(path):
    calls, results, texts = [], {}, []
    for line in open(path, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get('type') == 'result':
            break
        msg = e.get('message')
        c = msg.get('content') if isinstance(msg, dict) else None
        if not isinstance(c, list):
            continue
        for b in c:
            if not isinstance(b, dict):
                continue
            if e.get('type') == 'user' and b.get('type') == 'tool_result':
                results[b.get('tool_use_id')] = (result_text(b.get('content')), bool(b.get('is_error')))
            if e.get('type') != 'assistant' or e.get('parent_tool_use_id'):
                continue
            if b.get('type') == 'text':
                texts.append(b.get('text', ''))
            elif b.get('type') == 'tool_use':
                cats, cmd = categorize(b.get('name'), b.get('input') or {})
                calls.append((b.get('id'), cats, cmd or json.dumps(b.get('input') or {})))
    n = len(calls)
    first_edit = next((i for i, c in enumerate(calls) if 'edit' in c[1]), n)
    out_chars = [len(results.get(c[0], ('', False))[0]) for c in calls]
    errors = sum(1 for c in calls if results.get(c[0], ('', False))[1])
    mismatch = sum(1 for c in calls if MISMATCH.search(results.get(c[0], ('', False))[0] or ''))
    reads = [c[2] for c in calls if 'read' in c[1]]
    words = ' '.join(texts)
    return dict(
        tool_calls=n,
        # Clarity symptoms
        assume_mentions=len(ASSUME.findall(words)), agent_text_words=len(words.split()),
        # Actionability symptoms
        calls_before_first_edit=first_edit, share_before_first_edit=round(first_edit / n, 3) if n else '',
        test_runs=sum(1 for c in calls if 'test_run' in c[1]),
        test_runs_before_first_edit=sum(1 for c in calls[:first_edit] if 'test_run' in c[1]),
        # Fidelity symptoms
        tool_errors=errors, mismatch_outputs=mismatch,
        # Efficiency symptoms
        tool_output_chars=sum(out_chars), reads=len(reads),
    )


rounds = {(r['run'], r['round']): r for r in csv.DictReader(open(ROOT / 'analysis/traces/rounds.csv', encoding='utf-8'))}
calls_after = {}
for r in csv.DictReader(open(ROOT / 'analysis/traces/tool_calls.csv', encoding='utf-8')):
    if r['round'] == '0' and r['after_first_result'] == '1':
        calls_after[r['run']] = calls_after.get(r['run'], 0) + 1

rows = []
for r in csv.DictReader(open(ROOT / 'analysis/traces/runs.csv', encoding='utf-8')):
    rd = ROOT / r['run_dir']
    r0 = rd / 'rounds' / 'r00'
    rr = rounds[(r['run'], '0')]
    integ = r0 / 'test_integrity.json'
    integ_total = json.load(open(integ, encoding='utf-8')).get('total', '') if integ.exists() else ''
    egress = rd / 'egress_proxy.log'
    refused = sum(1 for l in open(egress, encoding='utf-8', errors='replace') if 'Proxying refused' in l) if egress.exists() else ''
    row = dict(bench=r['bench'], run=r['run'], task=r['task'], lang=r['lang'],
               r0_pass=int(r['r0_accept'] == 'PASS'), n_rounds=r['n_rounds'], a_lines=r['a_lines'], a_dirs=r['a_dirs'])
    row.update(prompt_features((r0 / 'prompt.txt').read_text(encoding='utf-8', errors='replace')))
    row.update(trace_features(r0 / 'transcript.jsonl'))
    row.update(
        calls_after_done=calls_after.get(r['run'], 0),
        cost_r0_usd=rr['cost_usd'], cache_read_tokens=rr['cache_read_tokens'], output_tokens=rr['output_tokens'],
        # Security signals (harness-level; expected to be near-constant here)
        test_lines_changed=integ_total, egress_refused=refused)
    rows.append(row)

with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f'{OUT.name}: {len(rows)} runs')
