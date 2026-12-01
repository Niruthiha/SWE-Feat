import json, re, random
from pathlib import Path
O = Path(__file__).resolve().parent
Q = [json.loads(l) for l in open(O / 'quote_candidates.jsonl')]
random.seed(7)
KEY = re.compile(r'(?i)signature|interface|how .{0,30}(works|implemented|defined)|implementation|look at|check|understand|definition|API|returns?|accepts?|takes')
for kind in ('grep', 'read', 'exec_dep_pure', 'exec_dep_with_own'):
    xs = [q for q in Q if q['kind'] == kind and len(q['text'].strip(' |')) > 20]
    xs = [q for q in xs if KEY.search(q['text'])] or xs
    print(f'\n######## {kind}: {len(xs)} with text')
    for q in random.sample(xs, min(14, len(xs))):
        print(f"[{q['bench'][:5]} {q['run'][16:60]} ci {q['ci']} {q['file']} {q['spec']} frac {q['frac']}]\n   CMD: {q['cmd'][:150]}\n   TXT: {q['text'][:420]}")
