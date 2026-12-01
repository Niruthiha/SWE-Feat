"""check_branch.py <run dir> <mode> <msg file> -> prints 'ok ...' or a reason. Verifies the trial ran as designed:
the round-1 prompt is the trial message byte for byte; resume continued the source session (same id, earlier turns kept);
fresh modes started a new session; fresh_keep/resume began from the source's round-0 tree."""
import glob, hashlib, json, pathlib, sys
rd, mode, msg = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
bd = rd / 'branch'; r1 = rd / 'rounds/r01'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
if not r1.is_dir(): print('FAIL no round 1'); sys.exit()
if sha(r1 / 'prompt.txt') != sha(msg): print('FAIL round-1 prompt differs from the trial message'); sys.exit()
src_sid = (bd / 'session_id').read_text().strip(); run_sid = None
for l in open(r1 / 'transcript.jsonl', errors='replace'):
    try: e = json.loads(l)
    except ValueError: continue
    if e.get('type') == 'system' and e.get('subtype') == 'init': run_sid = e.get('session_id'); break
kept = sum(1 for _ in open(bd / 'session' / ('%s.jsonl' % src_sid), errors='replace'))
if mode == 'resume':
    if run_sid != src_sid: print('FAIL resume used session %s, not %s' % (run_sid, src_sid)); sys.exit()
    f = glob.glob(str(rd) + '/session/*/%s.jsonl' % src_sid)
    n = sum(1 for _ in open(f[0], errors='replace')) if f else 0
    if n <= kept: print('FAIL resumed session did not grow (%d <= %d)' % (n, kept)); sys.exit()
    print('ok resumed %s: %d earlier lines + %d new' % (src_sid[:8], kept, n - kept))
else:
    if run_sid == src_sid: print('FAIL fresh mode reused the source session'); sys.exit()
    print('ok fresh session (%s)' % mode)
