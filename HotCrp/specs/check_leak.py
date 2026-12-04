"""Leak check: the specifications must not name HotCRP's internal code.

Forbidden names are harvested from HotCRP's source (the checker may read it; the rebuilding agent never
does): class/interface/trait names, function names, PHP file names, database table and column names.
Names that are part of the public API (they appear in devel/openapi.json or devel/apidoc/*.md) are
excluded. Only code-shaped names are checked (contain an inner capital, an underscore, or end in .php);
plain lowercase words such as "load" or "paper" cannot be told apart from English.
Also forbidden outright: the words HotCRP and PHP.

Run in WSL from the repo root:  python3 HotCrp/specs/check_leak.py
Writes HotCrp/specs/leak_report.txt; exit code 1 if anything is found.
"""
import glob, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = Path(os.environ.get('HOTCRP_DIR', Path.home() / 'features/hotcrp-ref/hotcrp'))

forbidden = {}
for f in glob.glob(str(SRC / '**' / '*.php'), recursive=True):
    if '/test/' in f or '/vendor/' in f:
        continue
    forbidden.setdefault(Path(f).name, 'file')
    forbidden.setdefault(Path(f).stem, 'file')
    txt = open(f, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'^\s*(?:abstract\s+|final\s+|readonly\s+)*(?:class|interface|trait|enum)\s+(\w+)', txt, re.M):
        forbidden.setdefault(m.group(1), 'class')
    for m in re.finditer(r'\bfunction\s+&?(\w+)\s*\(', txt):
        forbidden.setdefault(m.group(1), 'function')
schema = (SRC / 'src' / 'schema.sql').read_text(encoding='utf-8', errors='replace')
for m in re.finditer(r'CREATE TABLE `(\w+)`', schema):
    forbidden[m.group(1)] = 'table'
for m in re.finditer(r'^\s+`(\w+)`\s+\w', schema, re.M):
    forbidden.setdefault(m.group(1), 'column')

public = set()
pub_text = (SRC / 'devel' / 'openapi.json').read_text(encoding='utf-8')
pub_text += ''.join(open(p, encoding='utf-8').read() for p in glob.glob(str(SRC / 'devel' / 'apidoc' / '*.md')))
# also public: what the API itself returns to any chair (assignment actions, setting descriptions, search actions)
pub_text += ''.join(open(p, encoding='utf-8').read() for p in glob.glob(str(HERE.parent / 'features' / 'public_api' / '*.json')))
public |= set(re.findall(r'[A-Za-z_][A-Za-z0-9_.]*', pub_text))


def code_shaped(n):
    return n.endswith('.php') or '_' in n or re.search(r'[a-z][A-Z]|^[A-Z][a-z]+[A-Z]', n) is not None


forbidden = {n: k for n, k in forbidden.items() if len(n) >= 4 and code_shaped(n) and n not in public}

hits = []
SPECDIR = HERE / sys.argv[1] if len(sys.argv) > 1 else HERE   # e.g. batch01
for spec in sorted(p for p in SPECDIR.glob("*.md") if p.name not in ("README.md", "AUDIT.md")):   # never shown to the agent
    for i, line in enumerate(spec.read_text(encoding='utf-8').splitlines(), 1):
        for w in ('HotCRP', 'PHP'):
            if re.search(r'\b' + w + r'\b', line, re.I):
                hits.append(f'{spec.name}:{i}: "{w}"  | {line.strip()[:120]}')
        for tok in set(re.findall(r'[A-Za-z_][A-Za-z0-9_.]*', line)):
            if tok in forbidden:
                hits.append(f'{spec.name}:{i}: {tok} ({forbidden[tok]})  | {line.strip()[:120]}')

report = [f'forbidden names harvested: {len(forbidden)} (after removing public API names)',
          f'specs checked: {len([p for p in SPECDIR.glob("*.md") if p.name not in ("README.md", "AUDIT.md")])} in {SPECDIR.name}', f'hits: {len(hits)}', ''] + hits
(SPECDIR / 'leak_report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
print('\n'.join(report[:3] + hits[:40]))
sys.exit(1 if hits else 0)
