#!/usr/bin/env python3
"""Turn the drafted codebook (codebook_draft_raw.md, or a revised codebook_vN.md) into the text coders see and a JSON schema.
Drops note ids and drafter caveats; replaces 'code N' cross-references by the code's name.
usage: make_coding_codebook.py <codebook.md> <out_text> <out_schema.json>"""
import re, sys, json
src, out_txt, out_schema = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
s = s[s.index('## A.'):]
s = re.split(r'\n## Recurring behaviours|\n# One-off', s)[0]
names = dict(re.findall(r'\*\*(\d+)\. `(\w+)`\*\*', s))
def sub_codes(m):
    nums = re.findall(r'\d+', m.group(0))
    return '(' + ', '.join(f'`{names[n]}`' for n in nums if n in names) + ')'
s = re.sub(r'\(codes? \d+(?:, \d+)*(?: or \d+)?\)', sub_codes, s)
s = re.sub(r'\n- \*\*Notes:\*\*[^\n]*', '', s)
s = re.sub(r' \(N\d\d, \d+\)', '', s)
s = re.sub(r'\(N\d\d, \d+\)', '', s)
s = re.sub(r'\s*The note [^\n]*', '', s)
open(out_txt, 'w', encoding='utf-8').write(s.strip() + '\n')
codes = list(names.values())
schema = {'type': 'object', 'properties': {c: {'type': 'object', 'properties': {
    'present': {'type': 'boolean'}, 'lines': {'type': 'array', 'items': {'type': 'integer'}},
    'evidence': {'type': 'string'}}, 'required': ['present', 'lines', 'evidence']} for c in codes},
    'required': codes}
json.dump(schema, open(out_schema, 'w'), indent=0)
print(len(codes), 'codes')
