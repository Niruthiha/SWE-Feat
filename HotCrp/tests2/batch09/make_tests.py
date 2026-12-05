"""Batch 9 tests (N073-N080: decisions, decision search, decision visibility, authors seeing their reviews, review
anonymity, review field visibility and conditions, revealing authors of accepted papers, final versions), written
in-session by an LLM as data, recorded from the HotCRP reference.

Same format as batches 1-8 (../batch08/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links:
  N073 through its operations GET/POST /{p}/decision, the request key `decision` (POST /{p}/decision, /assign rows,
       the `decision` setting, the search action's parameter), the assignment actions decision / cleardecision and the
       search action decide;
  N074 through the keyword dec: and the scopes acc / accepted;
  N075 through the settings decision_visibility_author(_condition) and decision_visibility_reviewer (set-up, paired check);
  N076 through review_visibility_author(_condition) (set-up, paired check);
  N077 through review_blind and the per-review key `blind` of POST /review;
  N078 through the nested review-form keys rf[].visibility and rf[].condition;
  N079 through accepted_author_visibility (on by default, so every set-up turns it off);
  N080 through final_open/_soft/_done/_grace, the paper key `final`, the keyword has: and the search action get/final.

Decision IDs: the two built-in decisions have fixed IDs (1 Accepted, -1 Rejected) and are compared; IDs of decisions
created through settings are not. Display text (decision_html, reviewer names, *_text) and wording are never compared.

Run: python3 HotCrp/tests2/batch09/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs (C2 is not a sysadmin)
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4, P5 = 'jon@cs.ucl.ac.uk', 'jj@cse.ucsc.edu'      # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper unless stated)
X1 = 'van@ee.lbl.gov'                               # no PC role, external reviewer
X2 = 'randy@cs.berkeley.edu'                        # no PC role (author of a second paper in one test)
DEADLINE = '2030-01-01 00:00'
PAST1, PAST2 = '2020-01-01 00:00', '2020-01-02 00:00'
PDFF = '%PDF-1.4\n% final\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


# ---- set-up building blocks (as in batches 1-8) --------------------------------------------------
def settings(body, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/settings', json=body, **kw)

def open_submissions():
    return settings({'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def paper(author, title, extra=None):
    j = {'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': True}
    j.update(extra or {})
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'}, json=j)

TITLES = ['Alpha paper', 'Beta paper', 'Gamma paper', 'Delta paper']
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

def dec(p, d, who=C, **kw):
    """POST /{p}/decision with form decision=d"""
    return dict(**{'as': who}, method='POST', path=f'/{p}/decision', form={'decision': d}, **kw)

def decide(rows):
    """decisions through /assign rows {pid: decision name}"""
    return assign([{'pid': p, 'action': 'decision', 'decision': d} for p, d in rows.items()])

def final(p, who=A1):
    return dict(**{'as': who}, method='POST', path='/paper', query={'p': str(p)},
                json={'final': {'content': PDFF, 'mimetype': 'application/pdf'}})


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


P2P, P3P = papers(2), papers(3)
ASG = ['assignments[].pid', 'assignments[].action', 'assignments[].decision']
D12 = decide({1: 'Accepted', 2: 'Rejected'})                       # paper 1 accepted, paper 2 rejected
DVA = settings({'decision_visibility_author': 'yes'})

# ---- N073 decisions --------------------------------------------------------------------------------------------
test('N073', 'a chair sets paper 1\'s decision by name: the answer gives the positive ID 1 of "Accepted" and editable',
     P2P, dec(1, 'Accepted'), ['decision', 'editable'])
test('N073', 'GET /{p}/decision after the decision was set (chair): Accepted is 1', P2P + [dec(1, 'Accepted')],
     get(C, '/1/decision'), ['decision', 'editable'])
test('N073', 'a decision can be given by ID: "-1" is Rejected', P2P, dec(2, '-1'), ['decision'])
test('N073', 'a PC member who does not administer the paper may not set a decision (403); a chair may', P2P,
     dec(1, 'Accepted', who=P1), ['decision'], control=(dec(1, 'Accepted'), ['decision']))
test('N073', 'an unknown decision name is refused (403, no field)', P2P, dec(1, 'Bogus'), ['decision'])
test('N073', 'with the default visibility a PC member reads decision 0 and no editable flag; the chair reads 1',
     P2P + [dec(1, 'Accepted')], get(P3, '/1/decision'), ['decision', 'editable'],
     control=(get(C, '/1/decision'), ['decision']))
test('N073', 'the assignment actions decision and cleardecision (a cleardecision row is answered as decision "none")',
     P2P, assign([{'pid': 1, 'action': 'decision', 'decision': 'Accepted'}, {'pid': 2, 'action': 'cleardecision'}]),
     ['valid'] + ASG)
test('N073', 'the search action decide sets the decision of every paper the search finds', P3P,
     dict(**{'as': C}, method='POST', path='/searchaction', form={'action': 'decide', 'decision': 'Rejected', 'q': '1 3'}),
     ['valid'] + ASG)
test('N073', 'a paper\'s administrator (manager) may set the decision of her paper', P2P +
     [dict(**{'as': C}, method='POST', path='/1/manager', form={'manager': P1})], dec(1, 'Accepted', who=P1),
     ['decision', 'editable'])
test('N073', 'decision types added in settings (accept, desk_reject, maybe categories): the chair\'s paper shows the '
     'decision name and the status follows the category',
     P3P + [settings({'decision': [{'name': 'Short paper', 'category': 'accept'},
                                   {'name': 'Desk reject', 'category': 'desk_reject'},
                                   {'name': 'Discuss more', 'category': 'maybe'}]}),
            dec(1, 'Short paper'), dec(2, 'Desk reject'), dec(3, 'Discuss more')],
     get(C, '/2/paper'), ['paper.decision', 'paper.status'], control=(get(C, '/3/paper'), ['paper.decision', 'paper.status']))
test('N073', 'POST /settings with a new decision type lists it after Accepted, before Rejected (names and categories)',
     P2P, settings({'decision': [{'name': 'Short paper', 'category': 'accept'}]}),
     ['valid', 'settings.decision[].name', 'settings.decision[].category'])
test('N073', 'an unknown decision category is refused (field decision/1/category)', P2P,
     settings({'decision': [{'name': 'Maybe later', 'category': 'bogus'}]}), ['valid'])
test('N073', 'a chair conflicted with paper 2 sets its decision; the answer shows him 0, the other chair reads 1',
     P2P + [assign([{'pid': 2, 'action': 'conflict', 'email': C2}])], dec(2, 'Accepted', who=C2), ['decision'],
     control=(get(C, '/2/decision'), ['decision']))

# ---- N074 decision search -----------------------------------------------------------------------------------------
DS = P3P + [D12]                                               # 1 accepted, 2 rejected, 3 none
test('N074', 'dec:yes finds the accepted paper', DS, search(C, 'dec:yes'), ['ids'])
test('N074', 'dec:no finds the rejected paper', DS, search(C, 'dec:no'), ['ids'])
test('N074', 'dec:any finds papers with a decision; dec:none the others', DS, search(C, 'dec:any'), ['ids'],
     control=(search(C, 'dec:none'), ['ids']))
test('N074', 'dec:NAME matches decision names partially and ignores case (dec:acc, dec:REJ)', DS, search(C, 'dec:acc'),
     ['ids'], control=(search(C, 'dec:REJ'), ['ids']))
test('N074', 'the accepted collection: t=acc lists the accepted papers', DS, search(C, '', t='acc'), ['ids'])
test('N074', 'desk_reject counts as no, maybe as neither (decision types added in settings)',
     [open_submissions()] + [paper(A1, t) for t in TITLES] + [settings({'review_open': True}),
      settings({'decision': [{'name': 'Short paper', 'category': 'accept'}, {'name': 'Desk reject', 'category': 'desk_reject'},
                             {'name': 'Discuss more', 'category': 'maybe'}]}),
      decide({1: 'Short paper', 2: 'Desk reject', 3: 'Discuss more', 4: 'Rejected'})],
     search(C, 'dec:no'), ['ids'], control=(search(C, 'dec:yes'), ['ids']))
test('N074', 'with the default visibility a PC member\'s dec:yes finds nothing; the chair\'s finds paper 1', DS,
     search(P1, 'dec:yes'), ['ids'], control=(search(C, 'dec:yes'), ['ids']))
test('N074', 'with the default visibility the author\'s dec:any over her own papers finds nothing', DS,
     search(A1, 'dec:any', t='a'), ['ids'], control=(search(C, 'dec:any'), ['ids']))
test('N074', 'negation: -dec:yes finds the rejected and the undecided paper', DS, search(C, '-dec:yes'), ['ids'])

# ---- N075 decision visibility ---------------------------------------------------------------------------------------
DV = P3P + [D12, assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'conflict', 'email': P2}])]
test('N075', 'with decision_visibility_author "yes", the author\'s paper shows the decision and the accepted status',
     DV + [DVA], get(A1, '/1/paper'), ['paper.decision', 'paper.status'])
test('N075', 'with "yes", the author reads the rejected paper\'s decision -1', DV + [DVA], get(A1, '/2/decision'), ['decision'])
test('N075', 'with "condition" and the condition dec:yes, the author\'s dec:any finds only the accepted paper',
     DV + [settings({'decision_visibility_author': 'condition', 'decision_visibility_author_condition': 'dec:yes'})],
     search(A1, 'dec:any', t='a'), ['ids'])
test('N075', 'with "condition" #x and only paper 2 tagged x, the author reads 0 for paper 1 and -1 for paper 2',
     DV + [dict(**{'as': C}, method='POST', path='/2/tags', form={'tags': 'x'}),
           settings({'decision_visibility_author': 'condition', 'decision_visibility_author_condition': '#x'})],
     get(A1, '/1/decision'), ['decision'], control=(get(A1, '/2/decision'), ['decision']))
test('N075', 'with decision_visibility_reviewer "yes", a PC member who reviews neither paper finds both decisions',
     DV + [settings({'decision_visibility_reviewer': 'yes'})], search(P3, 'dec:any'), ['ids'])
test('N075', 'with "unconflicted", the PC member conflicted with paper 1 reads 0; an unconflicted one reads 1',
     DV + [settings({'decision_visibility_reviewer': 'unconflicted'})], get(P2, '/1/decision'), ['decision'],
     control=(get(P3, '/1/decision'), ['decision']))
test('N075', 'with "yes", even the conflicted PC member reads the decision', DV + [settings({'decision_visibility_reviewer': 'yes'})],
     get(P2, '/1/decision'), ['decision'])
test('N075', 'with decision_visibility_reviewer "yes" the author still reads 0; a PC member reads 1',
     DV + [settings({'decision_visibility_reviewer': 'yes'})], get(A1, '/1/decision'), ['decision'],
     control=(get(P3, '/1/decision'), ['decision']))
test('N075', 'decisions visible to authors are visible to the PC too (decision_visibility_reviewer stays "no")',
     DV + [DVA], get(P3, '/1/paper'), ['paper.decision', 'paper.status'])
test('N075', 'GET /settings reports the three decision visibility settings',
     DV + [settings({'decision_visibility_author': 'condition', 'decision_visibility_author_condition': 'dec:yes',
                     'decision_visibility_reviewer': 'unconflicted'})], get(C, '/settings'),
     ['settings.decision_visibility_author', 'settings.decision_visibility_author_condition',
      'settings.decision_visibility_reviewer'])
test('N075', 'an unknown decision_visibility_reviewer value is refused', DV,
     settings({'decision_visibility_reviewer': 'all'}), ['valid'])

# ---- N076 authors see their reviews ---------------------------------------------------------------------------------
FULL = {'OveMer': 3, 'RevExp': 2, 'PapSum': 'Summary text', 'ComAut': 'For authors', 'ComPC': 'For PC only', 'submitted': True}
RA = P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'secondary', 'email': P2}]),
            review(P1, 1, FULL)]
RVA = settings({'review_visibility_author': 'yes'})
AV = ['reviews[].ordinal', 'reviews[].status', 'reviews[].OveMer', 'reviews[].RevExp', 'reviews[].PapSum',
      'reviews[].ComAut', 'reviews[].ComPC', 'reviews[].reviewer_email']
test('N076', 'with review_visibility_author "yes", the author reads the complete review without the PC-only comments '
     'and without the reviewer\'s identity', RA + [RVA], reviews(A1, 1), AV)
test('N076', 'unfinished reviews are not shown to the author (only the complete one, ordinal A)',
     RA + [review(P2, 1, {'OveMer': 2, 'RevExp': 3, 'submitted': False}), RVA], reviews(A1, 1),
     ['reviews[].ordinal', 'reviews[].status', 'reviews[].OveMer'])
test('N076', 'the author reads one review by its ordinal (GET /1/review?r=A)', RA + [RVA], get(A1, '/1/review', r='A'),
     ['review.ordinal', 'review.OveMer', 'review.ComAut', 'review.ComPC', 'review.reviewer_email'])
test('N076', 'ordinals follow the order in which reviews were completed (Varghese first is A)',
     P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2}]),
            review(P2, 1, {'OveMer': 4, 'RevExp': 2, 'submitted': True}), review(P1, 1), RVA],
     reviews(A1, 1), ['reviews[].ordinal', 'reviews[].OveMer'])
test('N076', 'with "condition" dec:yes, the author of the rejected paper 2 sees no review; of the accepted paper 1, yes',
     P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'primary', 'email': P1}]),
            review(P1, 1), review(P1, 2), D12,
            settings({'review_visibility_author': 'condition', 'review_visibility_author_condition': 'dec:yes'})],
     reviews(A1, 2), ['reviews[].ordinal'], control=(reviews(A1, 1), ['reviews[].ordinal', 'reviews[].OveMer']))
test('N076', 'once reviews are visible, the author\'s score search finds her paper', RA + [RVA],
     search(A1, 'ovemer:3', t='a'), ['ids'])
test('N076', 'an author may not read the reviews of a paper she did not write (404); its author may',
     papers(1) + [paper(X2, 'Other paper'), assign([{'pid': 2, 'action': 'primary', 'email': P1}]), review(P1, 2), RVA],
     reviews(A1, 2), ['reviews[].ordinal'], control=(reviews(X2, 2), ['reviews[].ordinal', 'reviews[].OveMer']))
test('N076', 'GET /settings reports review_visibility_author and its condition',
     RA + [settings({'review_visibility_author': 'condition', 'review_visibility_author_condition': 'dec:yes'})],
     get(C, '/settings'), ['settings.review_visibility_author', 'settings.review_visibility_author_condition'])
test('N076', 'an unknown review_visibility_author value is refused', RA, settings({'review_visibility_author': 'sometimes'}),
     ['valid'])

# ---- N077 review anonymity ---------------------------------------------------------------------------------------------
RB = P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2}])]
ID = ['reviews[].ordinal', 'reviews[].blind', 'reviews[].reviewer_email']
test('N077', 'with review_blind "open", the author sees who wrote each review (reviewer_email) and no blind flag',
     RB + [settings({'review_visibility_author': 'yes', 'review_blind': 'open'}), review(P1, 1)], reviews(A1, 1), ID)
test('N077', 'with "optional", a reviewer who asks for anonymity (blind true) stays anonymous; one who does not is named',
     RB + [settings({'review_visibility_author': 'yes', 'review_blind': 'optional'}),
           review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'blind': True, 'submitted': True}),
           review(P2, 1, {'OveMer': 4, 'RevExp': 2, 'blind': False, 'submitted': True})], reviews(A1, 1), ID)
test('N077', 'with "optional", a review submitted without the blind key is not anonymous',
     RB + [RVA, settings({'review_blind': 'optional'}), review(P1, 1)], reviews(A1, 1), ID)
test('N077', 'with "blind" (the default), a reviewer\'s blind false is ignored: the author sees no identity',
     RB + [RVA, review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'blind': False, 'submitted': True})], reviews(A1, 1), ID)
test('N077', 'with "open", a reviewer\'s blind true is ignored: the author sees the identity',
     RB + [settings({'review_visibility_author': 'yes', 'review_blind': 'open'}),
           review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'blind': True, 'submitted': True})], reviews(A1, 1), ID)
test('N077', 'with "open", the chair\'s review list carries no blind flag', RB + [settings({'review_blind': 'open'}), review(P1, 1)],
     reviews(C, 1), ID)
test('N077', 'with "open", the author reads one review with its reviewer (GET /1/review?r=A)',
     RB + [settings({'review_visibility_author': 'yes', 'review_blind': 'open'}), review(P1, 1)], get(A1, '/1/review', r='A'),
     ['review.ordinal', 'review.blind', 'review.reviewer_email'])
test('N077', 'GET /settings reports review_blind', RB + [settings({'review_blind': 'optional'})], get(C, '/settings'),
     ['settings.review_blind'])
test('N077', 'an unknown review_blind value is refused', RB, settings({'review_blind': 'maybe'}), ['valid'])

# ---- N078 review field visibility and conditions --------------------------------------------------------------------------
RF = P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2},
                    {'pid': 1, 'action': 'externalreview', 'email': X1}]),
            RVA, review(P1, 1, FULL), review(P2, 1), review(X1, 1, {'OveMer': 2, 'RevExp': 1, 'submitted': True})]
def vis(*pairs):
    return settings({'rf': [{'id': i, 'visibility': v} for i, v in pairs]})
TX = ['reviews[].ordinal', 'reviews[].PapSum', 'reviews[].ComAut', 'reviews[].ComPC']
test('N078', 'a field made "pconly" (Paper summary) disappears from the author\'s reviews', RF + [vis(('t01', 'pconly'))],
     reviews(A1, 1), TX)
test('N078', 'a "pconly" field is hidden from an external reviewer too', RF + [vis(('t01', 'pconly'))], reviews(X1, 1), TX)
test('N078', 'a PC member sees a "pconly" field (Paper summary) but not an "admin" field (Comments for PC) of another '
     'reviewer', RF + [vis(('t01', 'pconly'), ('t03', 'admin'))], reviews(P2, 1), TX)
test('N078', 'an external reviewer sees a "re" field (Paper summary) but not a "pconly" one (Comments for authors)',
     RF + [vis(('t01', 're'), ('t02', 'pconly'))], reviews(X1, 1), TX)
test('N078', 'an "audec" field is hidden from the author while the decision is not visible to her', RF + [vis(('t01', 'audec'))],
     reviews(A1, 1), TX)
test('N078', 'once the decision is visible to the author, she sees the "audec" field but not a "pconly" one',
     RF + [vis(('t01', 'audec'), ('t02', 'pconly')), dec(1, 'Accepted'), DVA], reviews(A1, 1), TX)
test('N078', 'a field with condition #x (Overall merit) is left out of the review of a paper not tagged x',
     P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'primary', 'email': P1}]),
            dict(**{'as': C}, method='POST', path='/1/tags', form={'tags': 'x'}),
            settings({'rf': [{'id': 's01', 'condition': '#x'}]}), review(P1, 1), review(P1, 2, {'RevExp': 2, 'submitted': True})],
     reviews(C, 2), ['reviews[].status', 'reviews[].OveMer', 'reviews[].RevExp'])
test('N078', 'GET /settings reports each review field\'s visibility and condition',
     P2P + [settings({'rf': [{'id': 't01', 'visibility': 'audec'}, {'id': 's02', 'condition': '#x'}]})], get(C, '/settings'),
     ['settings.rf[].id', 'settings.rf[].visibility', 'settings.rf[].condition'])
test('N078', 'an unknown field visibility is refused (field rf/1/visibility)', P2P,
     settings({'rf': [{'id': 't01', 'visibility': 'everyone'}]}), ['valid'])

# ---- N079 revealing authors of accepted papers --------------------------------------------------------------------------
AA = P3P + [D12, assign([{'pid': 1, 'action': 'conflict', 'email': P5}]), DVA]
AAV0 = settings({'accepted_author_visibility': False})
test('N079', 'with accepted_author_visibility off, a PC member does not see the authors of the accepted (blind) paper',
     AA + [AAV0], get(P1, '/1/paper'), ['paper.authors[].email', 'paper.decision'])
test('N079', 'with it off, a PC member\'s au:kohler finds nothing (on: the accepted paper only)', AA + [AAV0],
     search(P1, 'au:kohler'), ['ids'])
test('N079', 'with it off, the accepted paper\'s PC conflicts are hidden from the PC again (conflict:any finds nothing)',
     AA + [AAV0], search(P1, 'conflict:any'), ['ids'])
test('N079', 'with it off, the accepted paper\'s pc_conflicts are left out of a PC member\'s view', AA + [AAV0],
     get(P3, '/1/paper'), ['paper.pc_conflicts'])
test('N079', 'POST /settings turns accepted_author_visibility off (it is on by default)', AA,
     settings({'accepted_author_visibility': False}), ['valid', 'settings.accepted_author_visibility'])
test('N079', 'GET /settings reports accepted_author_visibility', AA + [AAV0], get(C, '/settings'),
     ['settings.accepted_author_visibility'])
test('N079', 'a non-boolean accepted_author_visibility is refused', AA, settings({'accepted_author_visibility': 'maybe'}),
     ['valid'])

# ---- N080 final versions ---------------------------------------------------------------------------------------------------
FV = P2P + [D12, DVA]
FO = settings({'final_open': True, 'final_soft': DEADLINE})
FIN = ['change_list', 'paper.final.hash', 'paper.final.mimetype', 'paper.final.size']
test('N080', 'with final versions open and paper 1 accepted, the author attaches a final version', FV + [FO], final(1), FIN)
test('N080', 'has:final finds the accepted paper whose final version was attached; the same upload on the rejected paper '
     'was ignored', FV + [FO, final(1), final(2)], search(C, 'has:final'), ['ids'])
test('N080', '-has:final finds the papers without a final version', FV + [FO, final(1)], search(C, '-has:final'), ['ids'])
test('N080', 'after the hard deadline the author\'s upload is refused (field status:submitted)',
     FV + [settings({'final_open': True, 'final_soft': PAST1, 'final_done': PAST2})], final(1), ['valid', 'change_list'])
test('N080', 'after the soft deadline but before the hard one, the upload is accepted',
     FV + [settings({'final_open': True, 'final_soft': PAST1, 'final_done': DEADLINE})], final(1), FIN)
test('N080', 'a grace period extends the hard deadline', FV + [settings({'final_open': True, 'final_soft': PAST1,
     'final_done': PAST1, 'final_grace': '100000 days'})], final(1), FIN)
test('N080', 'a chair may attach a final version after the hard deadline',
     FV + [settings({'final_open': True, 'final_soft': PAST1, 'final_done': PAST2})], final(1, who=C), FIN)
test('N080', 'the author downloads the final version (GET /document dt=final)', FV + [FO, final(1)],
     get(A1, '/document', p='1', dt='final'), ['_raw'])
test('N080', 'the search action get/final downloads the final version of one paper', FV + [FO, final(1)],
     get(C, '/searchaction', action='get/final', q='1'), ['_raw'])
test('N080', 'the document list shows the final version as dt "final"', FV + [FO, final(1)], get(C, '/documentlist', p='1'),
     ['document_history[].dt', 'document_history[].hash', 'document_history[].active'])
test('N080', 'GET /settings reports final_open and the deadlines', FV + [settings({'final_open': True, 'final_soft': PAST1,
     'final_done': DEADLINE})], get(C, '/settings'), ['settings.final_open', 'settings.final_soft', 'settings.final_done'])
test('N080', 'an invalid final_soft date is refused', FV, settings({'final_soft': 'not a date'}), ['valid'])

# Written but left out after run 1, to keep at most 9 tests per feature (all were kept by runner2 in run 1; IDs stay stable):
DROPPED = {'N073-03': 'decision by ID; N073-01/02 already show the IDs',
           'N073-05': 'unknown decision name (403, no field)',
           'N073-09': 'manager sets the decision (N069 rights; probe result kept in NOTES)',
           'N073-12': 'unknown decision category (field decision/1/category)',
           'N075-07': 'conflicted PC member under "yes"; N075-06 covers the conflict rule',
           'N075-11': 'unknown decision_visibility_reviewer value',
           'N080-03': '-has:final; N080-02 covers has:final',
           'N080-07': 'chair upload after the hard deadline (kept in NOTES)',
           'N080-12': 'invalid final_soft date'}
T = [t for t in T if t['id'] not in DROPPED]

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
