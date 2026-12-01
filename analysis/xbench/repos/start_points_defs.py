"""exposes defs_of() from start_points.py without running it"""
import re
from pathlib import Path
_s = (Path(__file__).resolve().parent / 'start_points.py').read_text()
_ns = {'re': re}
exec(_s[_s.index('DEFRE = {'):_s.index('# ---------------------------------------------------------------- prompt tokens')], _ns)
defs_of = _ns['defs_of']
