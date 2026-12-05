"""Batch 7 tests (N059-N066: external reviews, metareviews, ratings, review downloads), written in-session by an LLM as
data, recorded from the HotCRP reference.

Same format as batches 1-6 (../batch06/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links:
  N059 through its operation POST /{p}/requestreview, the assignment action externalreview, the keyword ext:, the scope
       t=req and its keys (given_name/family_name/affiliation for a new reviewer, review_default_external_round);
  N060 through its operations POST /{p}/acceptreview and POST /{p}/declinereview (direct, or set-up with paired check);
  N061 / N063 through their settings (review_proposal; review_visibility_external, review_identity_visibility_external);
  N062 through review_proposal_editable and approvesubreview (the requester's approval, form-encoded POST /review);
  N064 through the assignment actions metareview / clearmetareview, the keyword meta: and review_identity_visibility_meta;
  N065 through its operations GET/POST /{p}/reviewrating, the keyword rate: and the settings review_rating(_visibility);
  N066 through the search actions get/scores, get/revcsv, get/revaucsv, get/rev, get/revdraft.

Review IDs are never compared; they are saved and reused. The review number of a requested review is learned with a
chair's empty POST /review?u=<reviewer>&create_users=0 (it changes nothing: the status stays "empty"; see NOTES.md).
Message wording, `review_site_relative` (it can carry a capability token), `review_token`, and text renderings of
reviews (they contain the conference name and score descriptions) are never compared. CSV downloads are compared whole.

Run: python3 HotCrp/tests2/batch07/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4, P5 = 'jon@cs.ucl.ac.uk', 'jj@cse.ucsc.edu'      # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper)
X1 = 'van@ee.lbl.gov'                               # no PC role, not an author (Lawrence Berkeley National Laboratory)
X2 = 'randy@cs.berkeley.edu'                        # no PC role, not an author (University of California, Berkeley)
DEADLINE = '2030-01-01 00:00'


# ---- set-up building blocks (as in batches 1-6) --------------------------------------------------
def settings(body, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/settings', json=body, **kw)

def open_submissions():
    return settings({'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def paper(author, title, affiliation=None):
    a = {'email': author}
    if affiliation:
        a['affiliation'] = affiliation
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'},
                json={'title': title, 'abstract': 'An abstract.', 'authors': [a], 'submitted': True})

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

def review(who, p, body=None, query=None, **kw):
    """POST /review with a JSON body (default: a complete review, OveMer 3, RevExp 2)"""
    q = {'p': str(p)}
    q.update(query or {})
    return dict(**{'as': who}, method='POST', path='/review', query=q,
                json=body if body is not None else {'OveMer': 3, 'RevExp': 2, 'submitted': True}, **kw)

def reviews(who, p):
    return get(who, '/reviews', p=str(p))

def request(who, p, email, **form):
    return dict(**{'as': who}, method='POST', path=f'/{p}/requestreview', form=dict(email=email, **form))

def lookup(email, p=1, var='rx'):
    """a chair's empty POST /review for reviewer `email`: answers the existing review with its number, changes nothing"""
    return review(C, p, {}, {'u': email, 'create_users': '0'}, save={var: 'review.rid'})

def accept(who, r, p=1, **kw):
    return dict(**{'as': who}, method='POST', path=f'/{p}/acceptreview', form={'r': r}, **kw)

def decline(who, r, p=1, reason=None, **kw):
    f = {'r': r}
    if reason:
        f['reason'] = reason
    return dict(**{'as': who}, method='POST', path=f'/{p}/declinereview', form=f, **kw)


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


RV = ['reviews[].reviewer_email', 'reviews[].rtype', 'reviews[].status']
RVS = RV + ['reviews[].OveMer']
IDF = ['reviews[].reviewer_email', 'reviews[].OveMer']
P2P = papers(2)
A11 = assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2}])

# ---- N059 external review requests ---------------------------------------------------------------------------
test('N059', 'a PC member with a primary assignment on paper 1 requests a review from a user without a PC role: action '
     '"request"', P2P + [A11], request(P1, 1, X1), ['action'])
test('N059', 'after the request, the chair\'s GET /reviews lists the requested user\'s review: external (rtype 1), empty',
     P2P + [A11, request(P1, 1, X1)], reviews(C, 1), RV)
test('N059', 'the requested user may read paper 1', P2P + [A11, request(P1, 1, X1)], get(X1, '/1/paper'),
     ['paper.pid', 'paper.title'])
test('N059', 'a PC member with no assignment on the paper may not request a review (403); an assigned member may',
     P2P + [A11], request(P3, 1, X1), [], control=(request(P1, 1, X1), ['action']))
test('N059', 'a chair requests a review from a person without an account, giving name and affiliation: the review is '
     'external and names the new email',
     P2P + [request(C, 1, 'newcomer@example.org', given_name='Nova', family_name='Comer', affiliation='Example Lab')],
     reviews(C, 1), RV)
test('N059', 'ext:any finds the papers with an external review (paper 1, not paper 2)', P2P + [A11, request(P1, 1, X1)],
     search(C, 'ext:any'), ['ids'])
test('N059', 'the assignment action externalreview gives a non-PC user an external review; for a PC member it becomes a '
     'PC review', P2P, assign([{'pid': 1, 'action': 'externalreview', 'email': X1},
                              {'pid': 1, 'action': 'externalreview', 'email': P4}]),
     ['assignments[].action', 'assignments[].email'])
test('N059', 't=req lists the papers on which the caller requested a review: paper 1, not paper 2 (where she is also '
     'primary)', P2P + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'primary', 'email': P1}]),
                        request(P1, 1, X1)], search(P1, '', t='req'), ['ids'])
test('N059', 'with rounds R1, R2 and review_default_external_round R2, a requested review is in round R2; the PC reviews '
     'are not', P2P + [A11, settings({'review': [{'name': 'R1'}, {'name': 'R2'}], 'review_default_external_round': 'R2'}),
                       request(P1, 1, X1)], reviews(C, 1), RV + ['reviews[].round'])

# ---- N060 accepting and declining ------------------------------------------------------------------------------
RQ = P2P + [A11, request(P1, 1, X1), request(P1, 1, X2), lookup(X1, 1, 'rx'), lookup(X2, 1, 'ry')]
test('N060', 'the requested reviewer accepts the request: action "accept"', RQ, accept(X1, '${rx}'), ['action'])
test('N060', 'after accepting, the review\'s status is "acknowledged"; the other request stays "empty"',
     RQ + [accept(X1, '${rx}')], reviews(C, 1), RV)
test('N060', 'another external reviewer may not accept someone else\'s request (403, field r); the reviewer may', RQ,
     accept(X2, '${rx}'), [], control=(accept(X1, '${rx}'), ['action']))
test('N060', 'the requested reviewer declines with a reason: action "decline", the reason is echoed', RQ,
     decline(X2, '${ry}', reason='Too busy this month'), ['action', 'reason'])
test('N060', 'after declining, the review is gone from GET /reviews', RQ + [decline(X2, '${ry}', reason='Too busy')],
     reviews(C, 1), RV)
test('N060', 'after a decline, a PC member\'s new request for the same person is refused (400, field email)',
     RQ + [decline(X2, '${ry}', reason='Too busy')], request(P1, 1, X2), [])
test('N060', 'after a decline, a chair can request the same person again with override=1', RQ + [decline(X2, '${ry}')],
     request(C, 1, X2, override='1'), ['action'])
test('N060', 'a primary review cannot be declined (403, field r)', RQ + [lookup(P1, 1, 'rp')], decline(P1, '${rp}'), [])
test('N060', 'accepting a declined request reinstates it, acknowledged',
     RQ + [decline(X2, '${ry}'), accept(X2, '${ry}')], reviews(C, 1), RV)

# ---- N061 PC proposals -------------------------------------------------------------------------------------------
def prop(v):
    return settings({'review_proposal': v})
test('N061', 'with review_proposal "approval_required", a PC member\'s request answers action "propose"',
     P2P + [A11, prop('approval_required')], request(P1, 1, X1), ['action'])
test('N061', 'with "approval_required", the proposal creates no review', P2P + [A11, prop('approval_required'),
     request(P1, 1, X1)], reviews(C, 1), RV)
test('N061', 'with "approval_required", the proposed person cannot read the paper (404)',
     P2P + [A11, prop('approval_required'), request(P1, 1, X1)], get(X1, '/1/paper'), ['paper.pid'])
test('N061', 'with "approval_required", the chair\'s request for the proposed person takes effect: action "request"',
     P2P + [A11, prop('approval_required'), request(P1, 1, X1)], request(C, 1, X1), ['action'])
test('N061', 'with "no", a PC member may not request external reviews at all (403)', P2P + [A11, prop('no')],
     request(P1, 1, X1), [])
AFF = [open_submissions(), paper(A1, 'Alpha paper', 'UC Berkeley'), settings({'review_open': True}),
       assign([{'pid': 1, 'action': 'primary', 'email': P1}])]
test('N061', 'with "yes", a request for a person with a potential conflict (an author of the paper is at the same '
     'university) takes effect directly; by default it would be a proposal', AFF + [prop('yes')], request(P1, 1, X2),
     ['action'])
test('N061', 'GET /settings reports review_proposal', P2P + [prop('approval_required')], get(C, '/settings'),
     ['settings.review_proposal'])
test('N061', 'an unknown review_proposal value is refused (field review_proposal)', P2P, prop('maybe'), ['valid'])

# ---- N062 requester-approved subreviews ----------------------------------------------------------------------------
def editable(v):
    return settings({'review_proposal_editable': v})
def SUB(v):
    return P2P + [editable(v), A11, request(P1, 1, X1), lookup(X1, 1, 'rx')]
def approve(who, r='${rx}', **kw):
    return dict(**{'as': who}, method='POST', path='/review', query={'p': '1', 'r': r}, form={'approvesubreview': '1'}, **kw)
test('N062', 'with review_proposal_editable "approval_required", the external reviewer\'s submitted review is '
     '"delivered", not complete', SUB('approval_required'), review(X1, 1), ['review.rtype', 'review.status'])
test('N062', 'the requester approves the delivered review (approvesubreview): its status becomes "approved"',
     SUB('approval_required') + [review(X1, 1), approve(P1)], reviews(C, 1), RVS)
test('N062', 'another PC reviewer of the paper may not approve it (403, field r); the requester may',
     SUB('approval_required') + [review(X1, 1)], approve(P2), [], control=(approve(P1), ['review.status']))
test('N062', 'with "approval_required", a delivered review is hidden from another PC reviewer who has completed his own',
     SUB('approval_required') + [review(X1, 1), review(P2, 1, {'OveMer': 4, 'RevExp': 2, 'submitted': True})],
     reviews(P2, 1), RVS)
test('N062', 'with "yes", the requester may edit the external review she requested',
     SUB('yes') + [review(X1, 1)], review(P1, 1, {'OveMer': 5}, {'r': '${rx}'}),
     ['review.reviewer_email', 'review.status', 'review.OveMer'])
test('N062', 'with "yes", the requester sees the external review although her own review is not started',
     SUB('yes') + [review(X1, 1)], reviews(P1, 1), RVS)
test('N062', 'with "approval_private", the review is delivered too, and the requester sees it',
     SUB('approval_private') + [review(X1, 1)], reviews(P1, 1), RVS)
test('N062', 'GET /settings reports review_proposal_editable', P2P + [editable('approval_required')], get(C, '/settings'),
     ['settings.review_proposal_editable'])
test('N062', 'an unknown review_proposal_editable value is refused', P2P, editable('maybe'), ['valid'])

# ---- N063 external reviewers' view of other reviews ------------------------------------------------------------------
def EXT(body):
    return P2P + [settings(body), A11, request(P1, 1, X1),
                  review(P2, 1, {'OveMer': 4, 'RevExp': 2, 'submitted': True}, save={'r2': 'review.rid'})]
NEVER = {'review_visibility_external': 'never'}
test('N063', 'with review_visibility_external "never", an external reviewer who has completed his review sees only his '
     'own', EXT(NEVER) + [review(X1, 1)], reviews(X1, 1), RVS)
test('N063', 'with "never", reading another reviewer\'s review with GET /{p}/review is refused (403)',
     EXT(NEVER) + [review(X1, 1)], get(X1, '/1/review', r='${r2}'), ['review.OveMer'])
test('N063', 'with "never", a score search by the external reviewer finds nothing (ovemer:4)',
     EXT(NEVER) + [review(X1, 1)], search(X1, 'ovemer:4'), ['ids'])
INEVER = {'review_identity_visibility_external': 'never'}
test('N063', 'with review_identity_visibility_external "never", the external reviewer sees the other review without '
     'reviewer_email', EXT(INEVER) + [review(X1, 1)], reviews(X1, 1), IDF)
test('N063', 'with identity "never", re:varghese by the external reviewer finds nothing', EXT(INEVER) + [review(X1, 1)],
     search(X1, 're:varghese'), ['ids'])
test('N063', 'with identity "always", the external reviewer finds the other reviewer by name (re:varghese) before '
     'completing his own review', EXT({'review_identity_visibility_external': 'always'}), search(X1, 're:varghese'),
     ['ids'])
test('N063', 'GET /settings reports both settings', P2P + [settings({'review_visibility_external': 'never',
     'review_identity_visibility_external': 'always'})], get(C, '/settings'),
     ['settings.review_visibility_external', 'settings.review_identity_visibility_external'])
test('N063', 'an unknown review_visibility_external value is refused', P2P, settings({'review_visibility_external': 'sometimes'}),
     ['valid'])
test('N063', 'review_identity_visibility_external has no "if_assigned" choice (refused)', P2P,
     settings({'review_identity_visibility_external': 'if_assigned'}), ['valid'])

# ---- N064 metareviews ------------------------------------------------------------------------------------------------
def meta(who, p=1):
    return assign([{'pid': p, 'action': 'metareview', 'email': who}])
test('N064', 'a metareview assignment creates a review of type metareview (rtype 5)', P2P + [A11, meta(P3)], reviews(C, 1), RV)
test('N064', 'the metareviewer reads the other reviews before writing her own',
     P2P + [A11, review(P1, 1, {'OveMer': 4, 'RevExp': 2, 'submitted': True}), meta(P3)], reviews(P3, 1), RVS)
test('N064', 'the metareviewer\'s submitted review is complete and has rtype 5', P2P + [A11, meta(P3)], review(P3, 1),
     ['review.rtype', 'review.status'])
test('N064', 'a user without a PC role cannot be a metareviewer (403)', P2P, meta(X1), [])
test('N064', 'clearmetareview removes a metareview that was not started', P2P + [meta(P4, 2)],
     assign([{'pid': 2, 'action': 'clearmetareview', 'email': P4}]), ['assignments[].action', 'assignments[].email'])
test('N064', 'clearmetareview is refused once the metareviewer has written her review (403)',
     P2P + [meta(P3), review(P3, 1)], assign([{'pid': 1, 'action': 'clearmetareview', 'email': P3}]), [])
test('N064', 'meta:any finds the papers with a metareview', P2P + [meta(P3)], search(C, 'meta:any'), ['ids'])
VIS = settings({'review_visibility_pc': 'always'})
test('N064', 'with review_identity_visibility_meta "never", a PC member sees the metareview without reviewer_email',
     P2P + [VIS, settings({'review_identity_visibility_meta': 'never'}), meta(P3), review(P3, 1)], reviews(P4, 1), IDF)
test('N064', 'with "if_assigned", a PC member with no assignment on the paper does not see the metareviewer\'s identity',
     P2P + [VIS, settings({'review_identity_visibility_meta': 'if_assigned'}), A11, meta(P3), review(P3, 1)],
     reviews(P4, 1), IDF)

# ---- N065 review ratings ----------------------------------------------------------------------------------------------
RT = P2P + [A11, review(P1, 1, {'OveMer': 4, 'RevExp': 2, 'submitted': True}, save={'r1': 'review.rid'}),
            review(P2, 1, {'OveMer': 2, 'RevExp': 2, 'submitted': True}, save={'r2': 'review.rid'})]
RAT = ['ratings', 'user_rating']
def rate(who, r, value, **kw):
    return dict(**{'as': who}, method='POST', path='/1/reviewrating', query={'r': r}, form={'user_rating': value}, **kw)
def rating(who, r):
    return get(who, '/1/reviewrating', r=r)
test('N065', 'a PC reviewer rates another reviewer\'s review "good": ratings and user_rating are "good"', RT,
     rate(P2, '${r1}', 'good'), RAT)
test('N065', 'a second rating with two flags: the aggregate lists every flag; the rater\'s own rating is the two flags',
     RT + [rate(P2, '${r1}', 'good')], rate(C, '${r1}', 'short vague'), RAT)
test('N065', 'the review\'s author may not rate her own review (403); another reviewer may', RT, rate(P1, '${r1}', 'good'), [],
     control=(rate(P2, '${r1}', 'good'), RAT))
test('N065', 'a PC member who may not see the review may not read its ratings (403, field r); a rater may',
     RT + [rate(P2, '${r1}', 'good')], rating(P4, '${r1}'), RAT, control=(rating(P2, '${r1}'), RAT))
test('N065', 'with review_rating_visibility "yes", the review\'s author sees the aggregate of a single rating (without '
     'user_rating: she may not rate her own review)', RT + [settings({'review_rating_visibility': 'yes'}),
     rate(P2, '${r1}', 'good')], rating(P1, '${r1}'), RAT)
test('N065', 'rate:good finds the paper with a positively rated review', RT + [rate(P2, '${r1}', 'good')],
     search(C, 'rate:good'), ['ids'])
test('N065', 'clearall by a PC member is refused, and the ratings stay: the chair still reads the aggregate',
     RT + [rate(P2, '${r1}', 'good'), rate(C, '${r1}', 'short'), rate(P2, '${r1}', 'clearall', expect_fail=True)],
     rating(C, '${r1}'), RAT)
test('N065', 'with review_rating "no", no one may rate (403)', RT + [settings({'review_rating': 'no'})],
     rate(P2, '${r1}', 'good'), RAT)
test('N065', 'an unknown rating flag is refused (400, field user_rating)', RT, rate(P2, '${r1}', 'excellent'), RAT)

# ---- N066 review downloads ------------------------------------------------------------------------------------------------
DL = papers(3) + [A11, assign([{'pid': 2, 'action': 'primary', 'email': P1}]),
                  review(P1, 1, {'OveMer': 4, 'RevExp': 2, 'PapSum': 'Nice work.', 'submitted': True}),
                  review(P2, 1, {'OveMer': 2, 'RevExp': 3, 'submitted': True}),
                  review(P1, 2, {'OveMer': 1})]
def sa(who, action, q='all'):
    return get(who, '/searchaction', action=action, q=q)
test('N066', 'get/scores: a CSV with one row per complete review (paper, title, review, reviewer, email, scores); the '
     'draft on paper 2 is left out', DL, sa(C, 'get/scores'), ['_raw'])
test('N066', 'get/scores on a search whose only review is a draft: nothing to download (JSON, ok true)', DL,
     sa(C, 'get/scores', '2'), [])
test('N066', 'get/revcsv: a CSV with every review field, text fields included', DL, sa(C, 'get/revcsv'), ['_raw'])
test('N066', 'get/revaucsv: the author view leaves out reviewer names, emails and PC-only fields', DL,
     sa(C, 'get/revaucsv'), ['_raw'])
test('N066', 'a PC member who may not see the reviews gets an error (400) instead of scores; a reviewer gets the CSV', DL,
     sa(P4, 'get/scores'), [], control=(sa(P1, 'get/scores'), ['_raw']))
test('N066', 'the review downloads are not offered to a user without a PC role (405); a chair gets the CSV', DL,
     sa(A1, 'get/scores'), [], control=(sa(C, 'get/scores'), ['_raw']))
test('N066', 'get/revdraft (drafts included) is a chair download: a PC member gets 405; a chair gets the text', DL,
     sa(P1, 'get/revdraft'), [], control=(sa(C, 'get/revdraft'), []))
test('N066', 'the review downloads are GET actions: a POST of get/scores answers 405', DL,
     dict(**{'as': C}, method='POST', path='/searchaction', form={'action': 'get/scores', 'q': 'all'}), [])
test('N066', 'with reviewer identities hidden from the PC, a PC member\'s get/scores has no reviewer columns',
     DL + [settings({'review_visibility_pc': 'always', 'review_identity_visibility_pc': 'never'})], sa(P4, 'get/scores'),
     ['_raw'])

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
