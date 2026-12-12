#!/usr/bin/env python3
"""Turn the drafted codebook (codebook_draft_raw.md, or a revised version) into the text coders see and a JSON schema.
Adapted from analysis/navigation/partA/make_coding_codebook.py for this drafter's format: drops the 'Basis' and
'Coding notes' sections, the one-off list, every 'Notes:' line (note ids), note references in examples
('N04, L198: ' and '(as in N08)'), '(note's wording)' markers; replaces 'code N' cross-references by the code's name.
usage: make_coding_codebook.py <codebook.md> <out_text> <out_schema.json> [codes_to_drop,comma-separated]"""
import re, sys, json
src, out_txt, out_schema = sys.argv[1:4]
drop = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[4] else set()
s = open(src, encoding='utf-8').read()
s = s[s.index('## A.'):]
s = re.split(r'\n## One-off|\n## Coding notes', s)[0]
names = dict(re.findall(r'\*\*(\d+)\. `(\w+)`\*\*', s))
def sub_codes(m):
    nums = re.findall(r'\d+', m.group(0))
    return '(' + ', '.join(f'`{names[n]}`' for n in nums if n in names) + ')'
s = re.sub(r'\((?:codes?|code) \d+(?:(?:, | and | or )\d+)*\)', sub_codes, s)
s = re.sub(r'\bcode (\d+)\b', lambda m: f'`{names.get(m.group(1), m.group(0))}`', s)
s = re.sub(r'\n- \*\*Notes:\*\*[^\n]*', '', s)
s = re.sub(r'N\d\d, L[\d-]+(?:, L[\d-]+)*: ', '', s)
s = re.sub(r' ?\((?:as in )?N\d\d\)', '', s)
s = re.sub(r' ?\(note\'s wording\)', '', s)
s = re.sub(r'\. The note says[^\n]*', '.', s)
# drop codes
blocks = re.split(r'(?=\n\*\*\d+\. `)', s)
keep = [b for b in blocks if not any(f'`{d}`**' in b for d in drop)]
s = ''.join(keep)
open(out_txt, 'w', encoding='utf-8').write(s.strip() + '\n')
codes = [c for c in names.values() if c not in drop]
schema = {'type': 'object', 'properties': {c: {'type': 'object', 'properties': {
    'present': {'type': 'boolean'}, 'lines': {'type': 'array', 'items': {'type': 'integer'}},
    'evidence': {'type': 'string'}}, 'required': ['present', 'lines', 'evidence']} for c in codes},
    'required': codes}
json.dump(schema, open(out_schema, 'w'), indent=0)
print(len(codes), 'codes')
