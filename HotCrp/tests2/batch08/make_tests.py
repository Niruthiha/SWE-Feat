"""Batch 8 tests (N067-N072: discussion leads, shepherds, submission administrators, automatic lead and shepherd
assignment, conflict search and visibility, conflicted PC members' access), written in-session by an LLM as data,
recorded from the HotCRP reference.

Same format as batches 1-7 (../batch07/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links:
  N067 through its operations GET/POST /{p}/lead, the assignment actions lead / clearlead, the search action get/lead,
       the keyword lead: and the setting review_visibility_lead;
  N068 likewise through /{p}/shepherd, shepherd / clearshepherd, get/shepherd, shepherd: and shepherd_visibility;
  N069 through GET/POST /{p}/manager and the actions administrator / clearadministrator (set-up with paired check
       when a manager's rights are checked through earlier operations);
  N070 through the autoassigner names lead and shepherd (direct when the check is the POST /autoassign itself,
       otherwise set-up with the paired check on a later read of the leads or shepherds);
  N071 through the keywords conflict: and reconflict: and the setting conflict_visibility;
  N072 through the setting submission_visibility_conflict (set-up with the paired check).

Automatic assignment runs as a background job (as in batch 5): POST /autoassign answers 202 with a job id, and each
autoassign is followed by POLLS polls of GET /job. Where several leads are equally good the exact choice is arbitrary;
those tests are invariant tests or compare an answer that is the same whichever choice is made.
Display names (lead_html, color_classes, display fields) and message wording are never compared.

Run: python3 HotCrp/tests2/batch08/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs (C2 is not a sysadmin)
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4, P5 = 'jon@cs.ucl.ac.uk', 'jj@cse.ucsc.edu'      # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper)
X1 = 'van@ee.lbl.gov'                               # no PC role, not an author
DEADLINE = '2030-01-01 00:00'
POLLS = 30
PDF1 = '%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


# ---- set-up building blocks (as in batches 1-7) --------------------------------------------------
def settings(body, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/settings', json=body, **kw)

def open_submissions():
    return settings({'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def paper(author, title, extra=None):
    j = {'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': True}
    j.update(extra or {})
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'}, json=j)

TITLES = ['Alpha paper', 'Beta paper', 'Gamma paper']
def papers(n):
    """open submissions, n submitted papers by Kohler (numbers 1..n), then open reviewing"""
    return [open_submissions()] + [paper(A1, TITLES[i]) for i in range(n)] + [settings({'review_open': True})]

def assign(rows, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/assign', json=rows, **kw)

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def search(who, q, **kw):
    return get(who, '/search', q=q, **kw)

def review(who, p, body=None, **kw):
    return dict(**{'as': who}, method='POST', path='/review', query={'p': str(p)},
                json=body if body is not None else {'OveMer': 3, 'RevExp': 2, 'submitted': True}, **kw)

def reviews(who, p):
    return get(who, '/reviews', p=str(p))

def role(kind, who, p, value, **kw):
    """POST /{p}/lead | /{p}/shepherd | /{p}/manager with form {kind: value}"""
    return dict(**{'as': who}, method='POST', path=f'/{p}/{kind}', form={kind: value}, **kw)

def sa(who, action, q='all'):
    return get(who, '/searchaction', action=action, q=q)

def autoassign(form, who=C, wait=True):
    """POST /autoassign, saving the job id, then POLLS polls of GET /job (the job is done long before the last one)"""
    s = dict(**{'as': who}, method='POST', path='/autoassign', form=form)
    if wait:
        s['save'] = {'job': 'job'}
    return [s] + ([get(C, '/job', job='${job}') for _ in range(POLLS)] if wait else [])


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


P2P = papers(2)
RV = ['reviews[].reviewer_email', 'reviews[].status', 'reviews[].OveMer']
ASG = ['assignments[].pid', 'assignments[].action', 'assignments[].email']

# ---- N067 discussion leads -----------------------------------------------------------------------------------
LEAD1 = P2P + [role('lead', C, 1, P1)]
test('N067', 'a chair sets the discussion lead of paper 1: the answer names the lead', P2P, role('lead', C, 1, P1), ['lead'])
test('N067', 'any PC member reads the lead', LEAD1, get(P2, '/1/lead'), ['lead'])
test('N067', 'the paper\'s author (no PC role) may not read the lead (403); a chair may', LEAD1, get(A1, '/1/lead'), ['lead'],
     control=(get(C, '/1/lead'), ['lead']))
test('N067', 'a PC member who does not administer paper 2 may not set its lead (403); a chair may', P2P,
     role('lead', P1, 2, P1), ['lead'], control=(role('lead', C, 2, P1), ['lead']))
test('N067', 'a PC member conflicted with the paper cannot be its lead (403); an unconflicted one can',
     [open_submissions(), paper(A1, 'Alpha paper', {'pc_conflicts': {P5: True}}), settings({'review_open': True})],
     role('lead', C, 1, P5), ['lead'], control=(role('lead', C, 1, P4), ['lead']))
test('N067', 'lead:estrin finds paper 1 and lead:none finds paper 2 (a PC member searching)', LEAD1,
     search(P2, 'lead:estrin'), ['ids'], control=(search(P2, 'lead:none'), ['ids']))
test('N067', 'the assignment actions lead and clearlead: clearlead removes paper 2\'s lead, paper 1 keeps its own',
     P2P + [assign([{'pid': 1, 'action': 'lead', 'email': P1}, {'pid': 2, 'action': 'lead', 'email': P3}]),
            assign([{'pid': 2, 'action': 'clearlead'}])], sa(C, 'get/lead'), ['_raw'])
REV1 = P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P2}]), review(P2, 1)]
test('N067', 'the lead reads the submitted reviews of her paper without having reviewed it (review_visibility_lead is '
     'on by default)', REV1 + [role('lead', C, 1, P1)], reviews(P1, 1), RV)
test('N067', 'with review_visibility_lead off, the lead sees no reviews before writing her own; she is still the lead',
     REV1 + [settings({'review_visibility_lead': False}), role('lead', C, 1, P1)], reviews(P1, 1), RV,
     control=(get(P1, '/1/lead'), ['lead']))

# ---- N068 shepherds --------------------------------------------------------------------------------------------
SH1 = P2P + [role('shepherd', C, 1, P3)]
test('N068', 'a chair sets the shepherd of paper 1: the answer names the shepherd', P2P, role('shepherd', C, 1, P3),
     ['shepherd'])
test('N068', 'a PC member reads the shepherd', SH1, get(P4, '/1/shepherd'), ['shepherd'])
test('N068', 'the paper\'s author may not read the shepherd (403), although shepherd_visibility is on by default; a '
     'chair may', SH1, get(A1, '/1/shepherd'), ['shepherd'], control=(get(C, '/1/shepherd'), ['shepherd']))
test('N068', 'a PC member who does not administer paper 2 may not set its shepherd (403); a chair may', P2P,
     role('shepherd', P3, 2, P3), ['shepherd'], control=(role('shepherd', C, 2, P3), ['shepherd']))
test('N068', 'a user without a PC role cannot be a shepherd (403)', P2P, role('shepherd', C, 1, X1), ['shepherd'])
test('N068', 'shepherd:diot finds paper 1, shepherd:none paper 2', SH1, search(P4, 'shepherd:diot'), ['ids'],
     control=(search(P4, 'shepherd:none'), ['ids']))
test('N068', 'get/shepherd downloads a CSV of the shepherds (papers without one are left out)', SH1,
     sa(C, 'get/shepherd'), ['_raw'])
test('N068', 'the assignment actions shepherd and clearshepherd', P2P + [assign([{'pid': 1, 'action': 'shepherd', 'email': P3},
     {'pid': 2, 'action': 'shepherd', 'email': P4}])], assign([{'pid': 2, 'action': 'clearshepherd'}]), ASG)
test('N068', 'GET /settings reports shepherd_visibility after it is turned off', P2P + [settings({'shepherd_visibility': False})],
     get(C, '/settings'), ['settings.shepherd_visibility'])

# ---- N069 submission administrators ------------------------------------------------------------------------------
M1 = P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P2}, {'pid': 2, 'action': 'primary', 'email': P2}]),
            review(P2, 1), review(P2, 2)]
MG = M1 + [role('manager', C, 1, P1)]
test('N069', 'a chair makes a PC member the administrator of paper 1: the answer names the manager', M1,
     role('manager', C, 1, P1), ['manager'])
test('N069', 'the paper\'s author may not read the manager (403); a PC member may', MG, get(A1, '/1/manager'), ['manager'],
     control=(get(P4, '/1/manager'), ['manager']))
test('N069', 'the administrator sees the authors of her paper although submissions are blind', MG,
     get(P1, '/1/paper'), ['paper.authors[].email'])
test('N069', 'the administrator assigns a review on her paper', MG,
     assign([{'pid': 1, 'action': 'primary', 'email': P3}], who=P1), ['valid'] + ASG)
test('N069', 'the administrator may not assign on another paper (403); on her own she may', MG,
     assign([{'pid': 2, 'action': 'primary', 'email': P3}], who=P1), ['valid'],
     control=(assign([{'pid': 1, 'action': 'primary', 'email': P3}], who=P1), ['valid']))
test('N069', 'the administrator reads every review of her paper without having reviewed it', MG, reviews(P1, 1), RV)
test('N069', 't=alladmin lists the papers the PC member administers', MG, search(P1, '', t='alladmin'), ['ids'])
test('N069', 'a PC member may not set a manager (403); a chair who is not a sysadmin may', M1,
     role('manager', P1, 1, P4), ['manager'], control=(role('manager', C2, 1, P4), ['manager']))
test('N069', 'the assignment actions administrator and clearadministrator', M1 + [assign([{'pid': 1, 'action': 'administrator', 'email': P1},
     {'pid': 2, 'action': 'administrator', 'email': P4}]), assign([{'pid': 2, 'action': 'clearadministrator'}])],
     search(C, '', t='alladmin'), ['ids'], control=(get(C, '/1/manager'), ['manager']))

# ---- N070 automatic lead and shepherd assignment --------------------------------------------------------------
# paper 1: Estrin complete, Varghese empty; paper 2: Varghese complete, Diot empty; paper 3: Diot empty
B = papers(3) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2},
                         {'pid': 2, 'action': 'primary', 'email': P2}, {'pid': 2, 'action': 'primary', 'email': P3},
                         {'pid': 3, 'action': 'primary', 'email': P3}]),
                 review(P1, 1), review(P2, 2)]
def AA(kind='lead', u=None, param=None, q='all'):
    f = {'autoassigner': kind, 'q': q}
    if u:
        f['u'] = json.dumps(u)
    if param:
        f['param'] = json.dumps(param)
    return autoassign(f)
test('N070', 'automatic lead assignment gives each paper one of its reviewers with a complete review; a paper without '
     'one gets no lead', B + AA(), sa(C, 'get/lead'), ['_raw'])
test('N070', 'automatic shepherd assignment follows the same rule', B + AA('shepherd'), sa(C, 'get/shepherd'), ['_raw'])
test('N070', 'reviewers with unfinished reviews are not eligible: restricted to Varghese and Diot, only paper 2 (where '
     'Varghese completed his review) gets a lead', B + AA(u=[P2, P3]), search(C, 'lead:any'), ['ids'])
test('N070', 'allow_incomplete makes assigned reviewers with unfinished reviews eligible: Diot leads papers 2 and 3',
     B + AA(u=[P3], param=['allow_incomplete=1']), search(C, 'lead:diot'), ['ids'])
test('N070', 'papers that already have a lead keep it; the others are assigned', B + [role('lead', C, 1, P4)] + AA(),
     sa(C, 'get/lead'), ['_raw'])
test('N070', 'max_load=1: Varghese (eligible on papers 1 and 2 with allow_incomplete) leads exactly one of them',
     B + AA(u=[P2], param=['allow_incomplete=1', 'max_load=1']), search(C, 'lead:varghese'), [], group='invariant',
     asserts=[{'field': 'ids', 'op': 'len_eq', 'value': 1}, {'field': 'ids', 'op': 'all_in', 'value': [1, 2]}])
TWO = papers(2) + [assign([{'pid': p, 'action': 'primary', 'email': e} for p in (1, 2) for e in (P1, P2)]),
                   review(P1, 1), review(P2, 1), review(P1, 2), review(P2, 2)]
test('N070', 'with two complete reviewers on each paper, every paper gets a lead and it is one of them (Estrin or '
     'Varghese), never another PC member', TWO + AA(), search(C, 'lead:estrin OR lead:varghese'), [],
     group='invariant', asserts=[{'field': 'ids', 'op': 'eq', 'value': [1, 2]}])
test('N070', 'a PC member may not run automatic lead assignment (403)', B,
     dict(**{'as': P1}, method='POST', path='/autoassign', form={'autoassigner': 'lead', 'q': 'all'}), ['status'])
test('N070', 'an unknown score field is refused at once (400, field score, status failed)', B,
     dict(**{'as': C}, method='POST', path='/autoassign', form={'autoassigner': 'lead', 'q': 'all',
                                                                   'param': json.dumps(['score=xyz'])}), ['status'])

# ---- N071 conflict search and conflict visibility ------------------------------------------------------------------
CF = [open_submissions(), paper(A1, 'Alpha paper', {'pc_conflicts': {P1: True, P2: True, P3: True}}),
      paper(A1, 'Beta paper', {'pc_conflicts': {P1: True}}), paper(A1, 'Gamma paper'), settings({'review_open': True})]
test('N071', 'conflict:me finds the papers the caller is conflicted with', CF, search(P1, 'conflict:me'), ['ids'])
test('N071', 'a chair finds the papers a named PC member is conflicted with (conflict:estrin)', CF,
     search(C, 'conflict:estrin'), ['ids'])
test('N071', 'with blind submissions, a PC member\'s conflict:estrin finds nothing; a chair\'s finds papers 1 and 2', CF,
     search(P4, 'conflict:estrin'), ['ids'], control=(search(C, 'conflict:estrin'), ['ids']))
test('N071', 'conflict:any finds the papers with at least one conflicted PC member; conflict:none the others', CF,
     search(C, 'conflict:any'), ['ids'], control=(search(C, 'conflict:none'), ['ids']))
test('N071', 'conflict:>=3 finds the paper with three conflicted PC members', CF, search(C, 'conflict:>=3'), ['ids'])
RC = [open_submissions(), paper(A1, 'Alpha paper', {'pc_conflicts': {P4: True}}), paper(A1, 'Beta paper'),
      paper(A1, 'Gamma paper'), settings({'review_open': True}),
      assign([{'pid': 3, 'action': 'primary', 'email': P4}, {'pid': 2, 'action': 'primary', 'email': P5}])]
test('N071', 'reconflict:3 finds the papers a reviewer of paper 3 (Crowcroft) is conflicted with; reconflict:2 finds none',
     RC, search(C, 'reconflict:3'), ['ids'], control=(search(C, 'reconflict:2'), ['ids']))
test('N071', 'with conflict_visibility "yes", a PC member sees a blind paper\'s pc_conflicts', CF + [settings({'conflict_visibility': 'yes'})],
     get(P4, '/1/paper'), ['paper.pc_conflicts'])
test('N071', 'with conflict_visibility "no", a PC member does not see pc_conflicts even of an open (non-blind) paper',
     CF + [settings({'author_visibility': 'open'}), settings({'conflict_visibility': 'no'})], get(P4, '/1/paper'),
     ['paper.authors[].email', 'paper.pc_conflicts'])
test('N071', 'an unknown conflict_visibility value is refused (field conflict_visibility)', CF,
     settings({'conflict_visibility': 'maybe'}), ['valid'])

# ---- N072 conflicted PC members' access to papers ----------------------------------------------------------------------
DV = [open_submissions(), paper(A1, 'Alpha paper', {'pc_conflicts': {P1: True}, 'submission': {'content': PDF1, 'mimetype': 'application/pdf'}}),
      paper(A1, 'Beta paper'), settings({'review_open': True, 'document_early_visibility': True})]
def SVC(v):
    return DV + [settings({'submission_visibility_conflict': v})]
DOC = lambda who: get(who, '/document', p='1', dt='0')
test('N072', 'with "no", a conflicted PC member cannot open the paper (404)', SVC('no'), get(P1, '/1/paper'), ['paper.title'])
test('N072', 'with "no", the paper is left out of the conflicted member\'s search', SVC('no'), search(P1, 'all'), ['ids'])
test('N072', 'with "no", the paper is left out of the conflicted member\'s paper list', SVC('no'),
     get(P1, '/papers', q='all'), ['papers[].pid'])
test('N072', 'with "no", conflict:me no longer finds the paper for the conflicted member', SVC('no'), search(P1, 'conflict:me'),
     ['ids'])
test('N072', 'with "no-pdf", the conflicted member opens the paper, but without its document', SVC('no-pdf'),
     get(P1, '/1/paper'), ['paper.title', 'paper.submission.hash'])
test('N072', 'with "no-pdf", the conflicted member may not download the document (403)', SVC('no-pdf'), DOC(P1), ['_raw'])
test('N072', 'with "no-pdf", the conflicted member\'s document list is empty', SVC('no-pdf'),
     get(P1, '/documentlist', p='1'), ['document_history[].hash'])
test('N072', 'GET /settings reports submission_visibility_conflict', SVC('no-pdf'), get(C, '/settings'),
     ['settings.submission_visibility_conflict'])
test('N072', 'an unknown submission_visibility_conflict value is refused', DV,
     settings({'submission_visibility_conflict': 'nopdf'}), ['valid'])

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
