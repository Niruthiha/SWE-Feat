#!/usr/bin/env python3
"""Variant second coder (stricter reliability check): same codes and definitions, codes in shuffled order (seed 7),
reworded instruction, shuffled schema order. usage: make_variant_coder.py <coder_codebook.md> <out_prompt.txt> <out_schema.json>"""
import json, random, re, sys
src, out_p, out_s = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
blocks = re.findall(r'(\*\*\d+\. `\w+`\*\*.*?)(?=\n\*\*\d+\. `|\n## |\Z)', s, re.S)
random.Random(7).shuffle(blocks)
blocks = [re.sub(r'^\*\*\d+\. ', '**', b.strip()) for b in blocks]
intro = ("You will mark behaviours in a recorded session of an AI coding agent. The session is printed after the list "
         "of behaviours; every line begins with a line number and '|'.\n\n"
         "Work through the behaviours one at a time. For each one, search the session for lines that satisfy its "
         "'Present' rule, then check them against its 'Does not count' rule. Mark it present only if you can cite such lines. "
         "Cite up to 5 line numbers and quote the key words as evidence; for an absent behaviour leave the lines empty. "
         "Use only what the session shows, and do not evaluate the agent.\n\n===== BEHAVIOURS =====\n\n")
open(out_p, 'w', encoding='utf-8').write(intro + '\n\n'.join(blocks) + '\n')
codes = [re.match(r'\*\*`(\w+)`', b).group(1) for b in blocks]
schema = {'type': 'object', 'properties': {c: {'type': 'object', 'properties': {
    'present': {'type': 'boolean'}, 'lines': {'type': 'array', 'items': {'type': 'integer'}},
    'evidence': {'type': 'string'}}, 'required': ['present', 'lines', 'evidence']} for c in codes}, 'required': codes}
json.dump(schema, open(out_s, 'w'), indent=0)
print(len(codes))
