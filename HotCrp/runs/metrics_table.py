"""Comparison table of metrics_suite.py results.

Usage (WSL, from HotCrp/runs):  python3 metrics_table.py <k> <cond> [<cond> ...]   e.g. 100 v2/default v2/modular
Prints a markdown table (one column per condition) from v2/metrics/<cond>_k<k>.json.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
K, CONDS = sys.argv[1], sys.argv[2:]
R = {c: json.load(open(HERE / 'v2' / 'metrics' / f"{c.replace('/', '_')}_k{K}.json")) for c in CONDS}
for c in CONDS:
    q = HERE / 'v2' / 'metrics' / f"{c.replace('/', '_')}_k{K}_concerns.json"
    if q.exists():
        R[c].update(json.load(open(q)))

ROWS = [
    ('Size', None, None),
    ('Python files', 'size', 'files'), ('Lines of code', 'size', 'lines'),
    ('Top-level functions', 'size', 'top_level_functions'), ('Classes', 'size', 'classes'),
    ('Lines per file (median / max)', 'size', ('lines_per_file', 'median', 'max')),
    ('Complexity (McCabe)', None, None),
    ('Cyclomatic complexity per function (mean / p90 / max)', 'complexity', ('cyclomatic', 'mean', 'p90', 'max')),
    ('Share of functions with complexity > 10', 'complexity', 'share_over_10'),
    ('Module coupling (Martin)', None, None),
    ('Fan-in = afferent coupling Ca (mean / max)', 'module_coupling', ('Ca', 'mean', 'max')),
    ('Fan-out = efferent coupling Ce (mean / median / max)', 'module_coupling', ('Ce', 'mean', 'median', 'max')),
    ('Instability I (mean)', 'module_coupling', ('instability', 'mean')),
    ('Abstract classes', 'module_coupling', 'abstract_classes'),
    ('Distance from main sequence D (mean)', 'module_coupling', ('distance_main_sequence', 'mean')),
    ('Dependency structure', None, None),
    ('Module dependencies', 'dependency_structure', 'dependencies'),
    ('Propagation cost (MacCormack)', 'dependency_structure', 'propagation_cost'),
    ('Core (largest cycle share)', 'dependency_structure', 'core'),
    ('Import cycles / modules in cycles', 'dependency_structure', ('', 'cycles', 'modules_in_cycles')),
    ('CCD / ACD / NCCD (Lakos)', 'dependency_structure', ('', 'CCD', 'ACD', 'NCCD')),
    ('Classes (Chidamber–Kemerer)', None, None),
    ('WMC (mean / max)', 'classes_CK', ('WMC', 'mean', 'max')),
    ('DIT (max) / NOC (max)', 'classes_CK', ('', ('DIT', 'max'), ('NOC', 'max'))),
    ('CBO (mean / max)', 'classes_CK', ('CBO', 'mean', 'max')),
    ('RFC (mean / max)', 'classes_CK', ('RFC', 'mean', 'max')),
    ('Cohesion', None, None),
    ('LCOM4 per class (mean; share > 1)', 'cohesion', ('', ('LCOM4', 'mean'), 'share_LCOM4_over_1')),
    ('TCC per class (mean)', 'cohesion', ('TCC', 'mean')),
    ('Module LCOM4 (mean / max)', 'cohesion', ('module_LCOM4', 'mean', 'max')),
    ('Information hiding (interface size)', None, None),
    ('Used share: definitions other modules use (mean)', 'interface', ('used_share', 'mean')),
    ('Declared public share: names without _ (mean)', 'interface', ('declared_public_share', 'mean')),
    ('Interface width: definitions used elsewhere (mean / max)', 'interface', ('interface_width', 'mean', 'max')),
    ('Concerns (Eaddy et al. 2008; concern = feature)', None, None),
    ('Scattering DOSC, files (mean)', 'file_level', 'DOSC_mean'),
    ('Tangling DOTC, files (mean, line-weighted)', 'file_level', 'DOTC_weighted_mean'),
    ('Scattering DOSC, functions/classes (mean)', 'definition_level', 'DOSC_mean'),
    ('Tangling DOTC, functions/classes (mean, line-weighted)', 'definition_level', 'DOTC_weighted_mean'),
    ('Files per feature / features per file (median)', 'file_level', ('', 'components_per_feature_median', 'features_per_component_median')),
    ('Functions/classes per feature / features per function (median)', 'definition_level', ('', 'components_per_feature_median', 'features_per_component_median')),
]


def fmt(x):
    if isinstance(x, float):
        return f'{x:.3f}'.rstrip('0').rstrip('.') if abs(x) < 1000 else f'{x:.0f}'
    return '–' if x is None else str(x)


def cell(r, sec, spec):
    if sec not in r:
        return '–'
    s = r[sec]
    if isinstance(spec, str):
        return fmt(s.get(spec))
    head, *rest = spec
    if head:
        d = s.get(head, {})
        return ' / '.join(fmt(d.get(x)) for x in rest)
    out = []
    for x in rest:
        out.append(fmt(s.get(x[0], {}).get(x[1])) if isinstance(x, tuple) else fmt(s.get(x)))
    return ' / '.join(out)


print(f"| Metric (after feature {K}) | " + ' | '.join(c.split('/')[-1] for c in CONDS) + ' |')
print('|---|' + '---|' * len(CONDS))
for lab, sec, spec in ROWS:
    if sec is None:
        print(f'| **{lab}** |' + ' |' * len(CONDS))
    else:
        print(f'| {lab} | ' + ' | '.join(cell(R[c], sec, spec) for c in CONDS) + ' |')
