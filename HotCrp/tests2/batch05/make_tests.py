"""Batch 5 tests (N041-N048: review preferences and assignment tools, incl. automatic assignment), written in-session
by an LLM as data, recorded from the HotCRP reference.

Same format as batches 1-4 (../batch04/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links: N041 and N047 through their own operations (/revpref; /autoassign, /job), N042 through its
setting keys sent to POST /settings (setup mode with the paired check), N043 through the search keywords pref: and
prefexp:, N044 and N045 through assignment / search-action names, N046 through its request keys (`assignments`,
`search`) or the search action get/pcassignments, N048 through the autoassigner names `clear` and `prefconflict`
(the `autoassigners` fragment key: set-up mode with the paired check, or direct when the check names the autoassigner).

Automatic assignment runs as a background job: POST /autoassign answers 202 with a job id, and the job finishes
some 20-60 ms later. runner2 has no wait step, so every autoassign is followed by POLLS polls of GET /job (each poll
is an ordinary request that a client following the job would make); in the probes the job was done after at most
4 polls, so the margin is large. Exact automatic assignments are arbitrary where several answers are equally good:
those tests are invariant tests (asserted properties); recorded tests are used only where the result is forced.

Run: python3 HotCrp/tests2/batch05/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4 = 'jon@cs.ucl.ac.uk'                             # PC member
A1 = 'kohler@seas.harvard.edu'                      # no PC role
DEADLINE = '2030-01-01 00:00'
POLLS = 40


# ---- set-up building blocks (as in batches 1-4) --------------------------------------------------
def settings(body, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/settings', json=body, **kw)

def open_submissions():
    return settings({'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def paper(author, title, submitted=True):
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'},
                json={'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': submitted})

TITLES = ['Alpha paper', 'Beta paper', 'Gamma paper', 'Delta paper', 'Epsilon paper']
def papers(n, drafts=()):
    """open submissions, then n papers by Kohler (numbers 1..n); numbers in `drafts` stay drafts"""
    return [open_submissions()] + [paper(A1, TITLES[i], submitted=(i + 1) not in drafts) for i in range(n)]

def assign(rows, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/assign', json=rows, **kw)

def assignf(form, who=C, query=None, **kw):
    """POST /assign with form fields (the `assignments` parameter carries JSON or CSV)"""
    s = dict(**{'as': who}, method='POST', path='/assign', form=form, **kw)
    if query:
        s['query'] = query
    return s

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def search(who, q, **extra):
    return get(who, '/search', q=q, **extra)

def action(who, act, q, **extra):
    return dict(**{'as': who}, method='POST', path='/searchaction', form=dict(action=act, q=q, **extra))

def getaction(who, act, q, **extra):
    return get(who, '/searchaction', action=act, q=q, **extra)

def setpref(who, p, value, u=None, **kw):
    form = {'pref': value}
    if u:
        form['u'] = u
    return dict(**{'as': who}, method='POST', path=f'/{p}/revpref', form=form, **kw)

def getpref(who, p, u=None):
    return get(who, f'/{p}/revpref', **({'u': u} if u else {}))

def review(who, p):
    return dict(**{'as': who}, method='POST', path='/review', query={'p': str(p)}, json={'OveMer': 3, 'RevExp': 2, 'submitted': True})

def reviews(who, p):
    return get(who, '/reviews', p=p)

def autoassign(form, who=C, wait=True, **kw):
    """POST /autoassign, saving the job id, then POLLS polls of GET /job (the job is done long before the last one)"""
    s = dict(**{'as': who}, method='POST', path='/autoassign', form=form, **kw)
    if wait:
        s['save'] = {'job': 'job'}
    return [s] + ([get(C, '/job', job='${job}') for _ in range(POLLS)] if wait else [])

def job(output=True):
    return get(C, '/job', job='${job}', **({'output': 'string'} if output else {}))


T = []
def test(feature, purpose, steps, check, compare, control=None, group=None, asserts=None):
    """control = (request, fields): the same question asked by a user who IS allowed (for "cannot see" tests)."""
    t = dict(id=f'{feature}-{sum(t["feature"] == feature for t in T) + 1:02d}',
             feature=feature, purpose=purpose, steps=steps, check=check, compare=compare)
    if control:
        t['control'] = dict(request=control[0], compare=control[1])
    if group:
        t['group'] = group
        t['assert'] = asserts
    T.append(t)


IDS = ['ids']
PREF = ['value', 'pref', 'prefexp']
REV = ['reviews[].reviewer_email', 'reviews[].rtype', 'reviews[].status']
P3P = papers(3)

# ---- N041 review preferences -------------------------------------------------------------------------------
test('N041', 'a PC member sets a preference with expertise: value 10X, pref 10, prefexp X', P3P, setpref(P1, 1, '10X'), PREF)
test('N041', 'GET /{p}/revpref returns the stored preference; a lower-case expertise letter is stored upper-case',
     P3P + [setpref(P1, 1, '7z')], getpref(P1, 1), PREF)
test('N041', 'without a preference, value is "" and pref 0, and prefexp is absent', P3P, getpref(P1, 1), PREF)
test('N041', 'a later preference replaces the earlier one', P3P + [setpref(P1, 2, '10X'), setpref(P1, 2, '-5')], getpref(P1, 2), PREF)
test('N041', 'a preference that is not a number is refused (200, ok false, field pref)', P3P, setpref(P1, 1, 'abc'), PREF)
test('N041', 'an unknown expertise letter is refused', P3P, setpref(P1, 1, '3Q'), PREF)
test('N041', 'a PC member may not read another member\'s preference with u; a chair may',
     P3P + [setpref(P1, 1, '10X')], getpref(P2, 1, u=P1), PREF, control=(getpref(C, 1, u=P1), PREF))
test('N041', 'a chair sets another PC member\'s preference with u; the member reads it as their own',
     P3P + [setpref(C, 2, '4Y', u=P2)], getpref(P2, 2), PREF)
test('N041', 'a user without a PC role cannot enter a preference (403)', P3P, setpref(A1, 1, '3'), PREF)

# ---- N042 preference range and locking -------------------------------------------------------------------
RANGE = P3P + [settings({'preference_min': -20, 'preference_max': 20})]
test('N042', 'with preference_max 20, a preference of 30 is refused (field pref)', P3P + [settings({'preference_max': 20})],
     setpref(P1, 1, '30'), PREF)
test('N042', 'with preference_min -20, a preference of -21 is refused', RANGE, setpref(P1, 1, '-21'), PREF)
test('N042', 'the range also applies to a chair setting another member\'s preference', RANGE, setpref(C, 1, '50', u=P2), PREF)
LOCK = P3P + [setpref(P1, 1, '3'), settings({'preference_editable': False})]
test('N042', 'with preference_editable off, a PC member\'s change is refused (ok false, no field) and the answer reports the '
     'unchanged preference', LOCK, setpref(P1, 1, '5'), PREF)
test('N042', 'with preference_editable off, the PC member\'s preference stays as it was',
     LOCK + [setpref(P1, 1, '5', expect_fail=True)], getpref(P1, 1), PREF)
test('N042', 'GET /settings reports preference_min, preference_max and preference_editable',
     P3P + [settings({'preference_min': -20, 'preference_max': 20, 'preference_editable': False})], get(C, '/settings'),
     ['settings.preference_min', 'settings.preference_max', 'settings.preference_editable'])
test('N042', 'preference_min greater than 0 is refused (field preference_min)', P3P, settings({'preference_min': 10, 'preference_max': 50}),
     ['valid'])
test('N042', 'preference_max must be a whole number (field preference_max)', P3P, settings({'preference_max': 'abc'}), ['valid'])

# ---- N043 preference search ------------------------------------------------------------------------------
PS = papers(4) + [setpref(P1, 1, '3'), setpref(P1, 2, '3X'), setpref(P1, 3, '-2'),
                  setpref(P2, 1, '5Y'), setpref(P2, 4, '3Z'), setpref(P3, 4, '-100')]
test('N043', 'pref:3 finds the papers where the caller\'s own preference is 3', PS, search(P1, 'pref:3'), IDS)
test('N043', 'pref:<0 finds the caller\'s negative preferences', PS, search(P1, 'pref:<0'), IDS)
test('N043', 'a chair searches a named member\'s preferences: pref:varghese>0', PS, search(C, 'pref:varghese>0'), IDS)
test('N043', 'a PC member cannot search another member\'s preferences by name; a chair can', PS, search(P1, 'pref:varghese>0'), IDS,
     control=(search(C, 'pref:varghese>0'), IDS))
test('N043', 'a PC member can search the preferences of the PC as a whole: pref:pc>0', PS, search(P1, 'pref:pc>0'), IDS)
test('N043', 'pref:2:>0 finds papers where at least two PC members have a positive preference', PS, search(C, 'pref:2:>0'), IDS)
test('N043', 'prefexp:=X finds the caller\'s preferences with expertise X', PS, search(P1, 'prefexp:=X'), IDS)
test('N043', 'a chair searches a named member\'s expertise: prefexp:varghese=Z', PS, search(C, 'prefexp:varghese=Z'), IDS)
test('N043', 'pref:pc<=-100 (a PC member, whole PC) finds papers where some PC member gave -100 or less', PS, search(P1, 'pref:pc<=-100'), IDS)

# ---- N044 bulk preferences -------------------------------------------------------------------------------
ASG = ['valid', 'assignments[].pid', 'assignments[].action', 'assignments[].email', 'assignments[].preference']
test('N044', 'the pref assignment action sets members\' preferences (with expertise); it is reported as action "preference"', P3P,
     assign([{'pid': 1, 'action': 'pref', 'email': P1, 'preference': 5},
             {'pid': 2, 'action': 'pref', 'email': P2, 'preference': 4, 'expertise': 'Y'}]), ASG)
test('N044', 'after the chair\'s pref assignment, the member reads the preference with GET /{p}/revpref',
     P3P + [assign([{'pid': 1, 'action': 'pref', 'email': P1, 'preference': 5}])], getpref(P1, 1), PREF)
test('N044', 'an empty preference in a pref assignment clears the preference',
     P3P + [setpref(P1, 1, '5'), assign([{'pid': 1, 'action': 'pref', 'email': P1, 'preference': ''}])], getpref(P1, 1), PREF)
test('N044', 'a PC member cannot set another member\'s preference with the pref action (403)', P3P,
     assign([{'pid': 1, 'action': 'pref', 'email': P2, 'preference': 6}], who=P1), ASG)
test('N044', 'the setpref search action sets the caller\'s preference on every paper of the search', P3P,
     action(P1, 'setpref', '1 2', preference='3'), ASG)
test('N044', 'a chair\'s setpref with reviewer sets that member\'s preference',
     P3P + [action(C, 'setpref', '1-3', preference='-1', expertise='Y', reviewer=P3)], getpref(P3, 2), PREF)
test('N044', 'uploadpref reads a preference file of "paper,preference" lines', P3P,
     action(P1, 'uploadpref', '', preffile='1,10X\n2,-3\n'), ASG)
test('N044', 'get/revpref downloads the caller\'s preference file (CSV with paper, title, preference)',
     P3P + [setpref(P1, 1, '3'), setpref(P1, 3, '4X')], getaction(P1, 'get/revpref', '1-3'), ['_raw'])
test('N044', 'get/allrevpref downloads every PC member\'s preferences (chair)',
     P3P + [setpref(P1, 1, '3'), setpref(P2, 1, '9'), setpref(P3, 2, '-1Y')], getaction(C, 'get/allrevpref', '1-3'), ['_raw'])

# ---- N045 more review assignment actions ---------------------------------------------------------------------
RA = ['valid', 'assignments[].pid', 'assignments[].action', 'assignments[].email']
FOUR = [{'pid': 1, 'action': 'review', 'email': P1, 'review_type': 'primary'},
        {'pid': 1, 'action': 'review', 'email': P2, 'review_type': 'secondary'},
        {'pid': 1, 'action': 'review', 'email': P3, 'review_type': 'pc'},
        {'pid': 1, 'action': 'review', 'email': P4, 'review_type': 'meta'}]
test('N045', 'the review action takes a review_type (primary, secondary, pc, meta); rows are reported by review kind', P3P,
     assign(FOUR), RA)
test('N045', 'reviews assigned with review_type have review types 4, 3, 2 and 5', P3P + [assign(FOUR)], reviews(C, 1), REV)
test('N045', 'review_type external for a PC member gives an optional PC review; pcreview does the same', P3P,
     assign([{'pid': 2, 'action': 'pcreview', 'email': P1}, {'pid': 2, 'action': 'review', 'email': P2, 'review_type': 'external'}]), RA)
test('N045', 'the review action changes the type of an existing review (primary to secondary)',
     P3P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}]),
            assign([{'pid': 1, 'action': 'review', 'email': P1, 'review_type': 'secondary'}])], reviews(C, 1), REV)
test('N045', 'clearprimaryreview leaves a secondary review alone; clearsecondaryreview removes it',
     P3P + [assign([{'pid': 1, 'action': 'secondary', 'email': P1}, {'pid': 1, 'action': 'secondary', 'email': P2}])],
     assign([{'pid': 1, 'action': 'clearprimaryreview', 'email': P1}, {'pid': 1, 'action': 'clearsecondaryreview', 'email': P2}]), RA)
test('N045', 'clearpcreview removes an optional PC review; the other reviews stay',
     P3P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'pcreview', 'email': P3}]),
            assign([{'pid': 1, 'action': 'clearpcreview', 'email': P3}])], reviews(C, 1), REV)
UNSUB = P3P + [settings({'review_open': True}), assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2}]),
               review(P1, 1), review(P2, 1), assign([{'pid': 1, 'action': 'unsubmitreview', 'email': P1}])]
test('N045', 'unsubmitreview returns a complete review to draft; the other review stays complete', UNSUB, reviews(C, 1), REV)
test('N045', 'after unsubmitreview the reviewer sees only her own review again', UNSUB, reviews(P1, 1), REV)
test('N045', 'an unknown review_type is refused (403, valid false)', P3P,
     assign([{'pid': 1, 'action': 'review', 'email': P1, 'review_type': 'bogus'}]), RA)

# ---- N046 assignment options and formats ---------------------------------------------------------------------
ROWS = json.dumps([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'secondary', 'email': P2},
                   {'pid': 2, 'action': 'tag', 'tag': 'hot'}])
CSV = 'pid,action,email,tag\n1,primary,estrin@usc.edu,\n2,secondary,varghese@ccrc.wustl.edu,\n2,tag,,hot\n'
ROWSOUT = ['valid', 'assignment_count', 'assignment_header', 'assignments[].pid', 'assignments[].action', 'assignments[].email',
           'assignments[].tag']
test('N046', 'format=summary reports only the count, the distinct actions and the affected papers', P3P,
     assignf({'assignments': ROWS}, query={'format': 'summary'}), ['valid', 'assignment_count', 'assignment_actions', 'assignment_pids'])
test('N046', 'a dry run with format=none reports only the count (and dry_run)', P3P,
     assignf({'assignments': CSV}, query={'format': 'none', 'dry_run': '1'}),
     ['valid', 'dry_run', 'assignment_count', 'assignments', 'assignment_actions'])
test('N046', 'format=csv returns the atomic assignments as CSV text in output', P3P,
     assignf({'assignments': CSV}, query={'format': 'csv', 'dry_run': '1'}), ['valid', 'assignment_count', 'output', 'output_mimetype', 'output_size'])
test('N046', 'p restricts the request to one paper: rows naming other papers are ignored', P3P,
     assignf({'assignments': ROWS}, query={'p': '2'}), ROWSOUT)
test('N046', 'CSV assignment data in the assignments parameter, reported as JSON rows with a header', P3P,
     assignf({'assignments': CSV}), ROWSOUT)
test('N046', 'search: after the assignment the answer carries the search result and the changed papers\' tags', P3P,
     assignf({'assignments': ROWS, 'search': 'q=#hot'}), ['valid', 'ids', 'papers[].pid', 'papers[].tags'])
test('N046', 'a lone object (not an array) is one assignment', P3P,
     assignf({'assignments': json.dumps({'pid': 1, 'action': 'primary', 'email': P1})}), ROWSOUT)
test('N046', 'an unknown action in CSV data refuses the request (403, valid false)', P3P,
     assignf({'assignments': 'pid,action\n1,frobnicate\n'}), ROWSOUT)
test('N046', 'get/pcassignments downloads the PC review assignments as an assignment file',
     P3P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'secondary', 'email': P2}])],
     getaction(C, 'get/pcassignments', '1-3'), ['_raw'])

# ---- N047 automatic review assignment ---------------------------------------------------------------------------
U3 = json.dumps([P1, P2, P3])
JOB = ['status', 'valid', 'exit_status', 'assignment_pids']
test('N047', 'review autoassignment forced by u: count 2 with two PC members gives both of them every paper (job output)',
     P3P + autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '2', 'u': json.dumps([P1, P2])}), job(), JOB + ['output'])
test('N047', 'preferences drive the assignment: each paper goes to the member who prefers it',
     P3P + [setpref(P1, 1, '20'), setpref(P2, 2, '20'), setpref(P3, 3, '20')]
     + autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '1', 'u': U3}), job(), JOB + ['output'])
test('N047', 'count 2 over all PC members: paper 1 gets exactly 2 distinct reviewers and its conflicted member is not one of them',
     P3P + [assign([{'pid': 1, 'action': 'conflict', 'email': P1}])]
     + autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '2'}), reviews(C, 1), [], group='invariant',
     asserts=[{'field': 'reviews[].reviewer_email', 'op': 'len_eq', 'value': 2},
              {'field': 'reviews[].reviewer_email', 'op': 'unique'},
              {'field': 'reviews[].reviewer_email', 'op': 'not_contains', 'value': P1}])
test('N047', 'max_load 1 caps each member at one review: with count 2 over three members, Estrin gets exactly one paper',
     P3P + autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '2', 'u': U3, 'param': json.dumps(['max_load=1'])}),
     search(C, 're:estrin'), [], group='invariant',
     asserts=[{'field': 'ids', 'op': 'len_eq', 'value': 1}, {'field': 'ids', 'op': 'all_in', 'value': [1, 2, 3]}])
test('N047', 'param rtype=secondary assigns secondary reviews (type 3)',
     P3P + autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '1', 'u': U3, 'param': json.dumps(['rtype=secondary'])}),
     reviews(C, 2), [], group='invariant',
     asserts=[{'field': 'reviews[].rtype', 'op': 'eq', 'value': [3]}, {'field': 'reviews[].reviewer_email', 'op': 'all_in', 'value': [P1, P2, P3]}])
test('N047', 'disjoint members are never assigned the same paper: with Estrin and Varghese disjoint, Diot reviews every paper',
     P3P + autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '2', 'u': U3, 'disjoint': json.dumps([P1 + ',' + P2])}),
     search(C, 're:christophe.diot@sophia.inria.fr'), [], group='invariant',
     asserts=[{'field': 'ids', 'op': 'eq', 'value': [1, 2, 3]}])
test('N047', 'review_ensure assigns only papers that have fewer than count reviews',
     P3P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}])]
     + autoassign({'autoassigner': 'review_ensure', 'q': '1-3', 'count': '1', 'u': U3}), job(output=False), JOB)
test('N047', 'review_per_pc count 1: each of the three members gets exactly one of the three papers',
     P3P + autoassign({'autoassigner': 'review_per_pc', 'q': '1-3', 'count': '1', 'u': U3}), search(C, 're:estrin'), [], group='invariant',
     asserts=[{'field': 'ids', 'op': 'len_eq', 'value': 1}, {'field': 'ids', 'op': 'all_in', 'value': [1, 2, 3]}])
test('N047', 'a PC member cannot run autoassignment (403)', P3P,
     autoassign({'autoassigner': 'review', 'q': '1-3', 'count': '1'}, who=P1, wait=False)[0], ['status'])

# ---- N048 autoassign clean-up methods (linked through the autoassigner names clear / prefconflict) -------------
A2 = P3P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'secondary', 'email': P2},
                    {'pid': 2, 'action': 'pcreview', 'email': P3}, {'pid': 2, 'action': 'conflict', 'email': P4}])]
test('N048', 'clear type=primary removes primary review assignments; the secondary stays',
     A2 + autoassign({'autoassigner': 'clear', 'q': '1-3', 'param': json.dumps(['type=primary'])}), reviews(C, 1), REV)
test('N048', 'clear type=pc removes optional PC reviews',
     A2 + autoassign({'autoassigner': 'clear', 'q': '1-3', 'param': json.dumps(['type=pc'])}), reviews(C, 2), REV)
test('N048', 'clear with u removes only those members\' assignments',
     A2 + autoassign({'autoassigner': 'clear', 'q': '1-3', 'u': json.dumps([P2]), 'param': json.dumps(['type=secondary'])}),
     reviews(C, 1), REV)
test('N048', 'clear type=conflict removes conflicts',
     A2 + autoassign({'autoassigner': 'clear', 'q': '1-3', 'param': json.dumps(['type=conflict'])}), get(C, '/2/paper'),
     ['paper.pc_conflicts'])
test('N048', 'clear without a valid type is refused at once (400, field type, status failed)', A2,
     autoassign({'autoassigner': 'clear', 'q': '1-3', 'param': json.dumps(['type=review'])}, wait=False)[0], ['status'])
test('N048', 'prefconflict turns a preference of -100 or less into a conflict (-99 does not)',
     P3P + [setpref(P1, 1, '-100'), setpref(P2, 1, '-99')] + autoassign({'autoassigner': 'prefconflict', 'q': '1-3'}), get(C, '/1/paper'),
     ['paper.pc_conflicts'])
test('N048', 'prefconflict acts only on the papers of the search',
     P3P + [setpref(P1, 1, '-100'), setpref(P1, 2, '-150')] + autoassign({'autoassigner': 'prefconflict', 'q': '2'}),
     getaction(C, 'get/pcconf', '1-3'), ['_raw'])
test('N048', 'a PC member cannot run prefconflict (403)', P3P + [setpref(P1, 1, '-100')],
     autoassign({'autoassigner': 'prefconflict', 'q': '1-3'}, who=P1, wait=False)[0], ['status'])

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
