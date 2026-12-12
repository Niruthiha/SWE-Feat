#!/usr/bin/env python3
"""Exit 0 if a claude -p --output-format json file is a successful result (and has structured output when asked)."""
import json, sys
j = json.load(open(sys.argv[1], encoding='utf-8'))
need_struct = len(sys.argv) > 2 and sys.argv[2] == 'schema'
if j.get('is_error') or j.get('subtype') != 'success': sys.exit(2)
if need_struct and not j.get('structured_output'): sys.exit(3)
if not need_struct and not (j.get('result') or '').strip(): sys.exit(4)
