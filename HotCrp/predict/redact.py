"""Scrub private strings (one per line in the redact list, kept outside the repo) and account/org UUIDs from a log folder;
exit non-zero if any remain. Same rules as the redaction step of runs/run_feature.sh.
Usage: python3 redact.py <folder> <redact_list>"""
import os, re, sys

log, lst = sys.argv[1], sys.argv[2]
private = [l.strip() for l in open(lst) if l.strip()]
uuid_keys = re.compile(r'"(organizationUuid|accountUuid|organization_uuid|account_uuid)"\s*:\s*"([0-9a-f-]{36})"')
home = os.path.expanduser('~')
found = set()


def scrub(text):
    for m in uuid_keys.finditer(text):
        found.add(m.group(2))
    for u in found:
        text = text.replace(u, '<redacted-uuid>')
    for p in private:
        text = text.replace(p, '<redacted>')
    return text.replace(home, '~')


for n in os.listdir(log):
    p = os.path.join(log, n)
    if os.path.isfile(p):
        t = open(p, errors='replace').read()
        open(p, 'w').write(scrub(t))
bad = [n for n in os.listdir(log) if os.path.isfile(os.path.join(log, n))
       and (lambda t: any(s in t for s in private) or any(u in t for u in found)
            or uuid_keys.search(t.replace('<redacted-uuid>', 'x')))(open(os.path.join(log, n), errors='replace').read())]
if bad:
    sys.exit(f'REDACTION FAILED in {bad}')
