"""Batch 6 tests (N049-N058: review rounds, review form and review visibility), written in-session by an LLM as data,
recorded from the HotCRP reference.

Same format as batches 1-5 (../batch05/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links:
  N049 through its operation POST /{p}/reviewround, the search keyword round:, and its keys (`review` and
       `review_default_round` sent to POST /settings, `review_round` in assignment rows);
  N050 through `override` (only honoured in a form-encoded POST /review on the reference; see NOTES.md) and through
       the nested keys `review[].soft` / `review[].done` (deadlines inside N049's `review` setting);
  N051 through GET /reviewfieldlibrary, the `rf` setting and the JSON keys of the fields it creates (`Nov`, `Cla`, `TopCov`);
  N052 / N053 through their settings `review_visibility_pc` / `review_identity_visibility_pc` (set-up mode, paired check);
  N054 through `create_users` (a chair writing a review for an existing reviewer sends create_users=0, so a typing
       error in the email cannot create an account);
  N055 through `if_vtag_match`; N056 through GET /{p}/reviewhistory; N057 through `rq` (GET /reviews) and `rid`
       (review objects sent to POST /reviews), and display ordinals through the parameter value `r=^[A-Z]+$`
       on GET /{p}/review (fragment key `values`);
  N058 through text/plain bodies sent to POST /review and POST /reviews (fragment key `content_types`).
The nested-key, `values` and `content_types` rules were added to runner2 after this batch's first runs; the tests
that need them were first recorded as a pending set (ids with a P suffix; see iterations.md for the mapping).

Review IDs and version tags are never compared (they are created-object IDs; version tags are not counters on the
reference). Message wording, the `reviewer` HTML and `modified_at` are never compared.

Run: python3 HotCrp/tests2/batch06/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4, P5 = 'jon@cs.ucl.ac.uk', 'jj@cse.ucsc.edu'      # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper)
X1 = 'van@ee.lbl.gov'                               # no PC role, not an author
DEADLINE = '2030-01-01 00:00'
PAST = '2020-01-01 00:00'


# ---- set-up building blocks (as in batches 1-5) --------------------------------------------------
def settings(body, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/settings', json=body, **kw)

def open_submissions():
    return settings({'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def paper(author, title):
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'},
                json={'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': True})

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

def search(who, q):
    return get(who, '/search', q=q)

def review(who, p, body=None, query=None, **kw):
    """POST /review with a JSON body (default: a complete review, OveMer 3, RevExp 2)"""
    q = {'p': str(p)}
    q.update(query or {})
    return dict(**{'as': who}, method='POST', path='/review', query=q,
                json=body if body is not None else {'OveMer': 3, 'RevExp': 2, 'submitted': True}, **kw)

def freview(who, p, form, query=None, **kw):
    """POST /review with form fields (the only way `override` is honoured on the reference)"""
    q = {'p': str(p)}
    q.update(query or {})
    return dict(**{'as': who}, method='POST', path='/review', query=q, form=form, **kw)

def reviews(who, p):
    return get(who, '/reviews', p=str(p))

def postreviews(who, items, query=None, **kw):
    s = dict(**{'as': who}, method='POST', path='/reviews', json=items, **kw)
    if query:
        s['query'] = query
    return s

def delete(who, p, query, **kw):
    return dict(**{'as': who}, method='DELETE', path=f'/{p}/review', query=query, **kw)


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


REVS = ['reviews[].reviewer_email', 'reviews[].status', 'reviews[].OveMer']
ONE = ['review.reviewer_email', 'review.status', 'review.OveMer']
P2P = papers(2)
P3P = papers(3)

# ---- N049 review rounds -----------------------------------------------------------------------------------
ROUNDS = settings({'review': [{'name': 'R1'}, {'name': 'R2'}], 'review_default_round': 'R2'})
RND = ['reviews[].reviewer_email', 'reviews[].round']
test('N049', 'with rounds R1 and R2 and default round R2, a newly assigned review is in round R2; the review written '
     'before the rounds existed has no round', P2P + [review(P1, 1), ROUNDS, assign([{'pid': 1, 'action': 'primary', 'email': P2}])],
     reviews(C, 1), RND)
test('N049', 'POST /{p}/reviewround moves a review into another round',
     P2P + [ROUNDS, review(P1, 1, save={'rid': 'review.rid'}),
            dict(**{'as': C}, method='POST', path='/1/reviewround', form={'r': '${rid}', 'round': 'R1'})],
     reviews(C, 1), RND)
test('N049', 'reviewround to a round that does not exist is refused (400, field round); no rounds are defined',
     P2P + [review(P1, 1, save={'rid': 'review.rid'})],
     dict(**{'as': C}, method='POST', path='/1/reviewround', form={'r': '${rid}', 'round': 'R9'}), [])
test('N049', 'a PC member may not move a review between rounds (403), even her own; a chair may',
     P2P + [ROUNDS, review(P1, 1, save={'rid': 'review.rid'})],
     dict(**{'as': P1}, method='POST', path='/1/reviewround', form={'r': '${rid}', 'round': 'R1'}), [],
     control=(dict(**{'as': C}, method='POST', path='/1/reviewround', form={'r': '${rid}', 'round': 'R1'}), []))
test('N049', 'a review assignment row may name its round with review_round',
     P2P + [ROUNDS, assign([{'pid': 1, 'action': 'primary', 'email': P2, 'review_round': 'R1'},
                            {'pid': 1, 'action': 'secondary', 'email': P3}])],
     reviews(C, 1), RND)
test('N049', 'round:R1 finds the papers with a review in round R1',
     P2P + [ROUNDS, review(P1, 1), assign([{'pid': 2, 'action': 'primary', 'email': P2, 'review_round': 'R1'}])],
     search(C, 'round:R1'), ['ids'])
test('N049', 'GET /settings reports the round names and the default round', P2P + [ROUNDS], get(C, '/settings'),
     ['settings.review[].name', 'settings.review_default_round'])
test('N049', 'a round name with a space is refused (field review/1/name)', P2P, settings({'review': [{'id': 1, 'name': 'R 1'}]}),
     ['valid'])
test('N049', 'review_default_round must name a round in use (field review_default_round)', P2P,
     settings({'review_default_round': 'Nope'}), ['valid'])

# ---- N050 review deadlines (linked through `override`) ------------------------------------------------------
CLOSED = P2P + [review(P1, 1, {'OveMer': 2, 'RevExp': 2, 'submitted': True}, save={'rid': 'review.rid'}),
                settings({'review': [{'id': 1, 'soft': PAST, 'done': PAST}]})]
def without_override(step):
    """control: the same request without override (refused while the deadline has passed)"""
    return (dict(step, form={k: v for k, v in step['form'].items() if k != 'override'}), [])
OV1 = freview(C, 1, {'override': '1', 'OveMer': '4'}, {'r': '${rid}'})
test('N050', 'after the hard deadline, a chair edits a review with override=1 (form fields): saved; the same request '
     'without override is refused (control)', CLOSED, OV1, ONE, control=without_override(OV1))
OV2 = freview(C, 1, {'override': '1', 'OveMer': '2', 'RevExp': '1', 'submitted': '1'}, {'u': P2})
test('N050', 'after the hard deadline, a chair creates a review for a PC member with override=1 (saved as a draft: '
     'a form field `submitted` does not submit); without override the request is refused (control)', CLOSED,
     OV2, ONE + ['review.RevExp'], control=without_override(OV2))
test('N050', 'the overridden edit is what the reviewer then reads',
     CLOSED + [freview(C, 1, {'override': '1', 'OveMer': '5'}, {'r': '${rid}'})], reviews(P1, 1), REVS)
OV4 = freview(C, 2, {'override': '1', 'OveMer': '1', 'RevExp': '4'})
test('N050', 'after the hard deadline, a chair writes her own new review with override=1 (a draft, as in N050-02); '
     'without override it is refused (control)', CLOSED, OV4, ONE, control=without_override(OV4))
OV5 = freview(C, 1, {'override': '1', 'OveMer': '5'}, {'r': '${rid}', 'dry_run': '1'})
test('N050', 'override=1 with dry_run=1 is valid but saves nothing (dry_run true, no review in the answer); the same dry '
     'run without override is refused (control)', CLOSED, OV5, ['valid', 'dry_run', 'review.OveMer'], control=without_override(OV5))
test('N050', 'after a chair\'s overridden edit, the review is still closed to its reviewer; the chair\'s edit stands',
     CLOSED + [freview(C, 1, {'override': '1', 'OveMer': '4'}, {'r': '${rid}'}),
               review(P1, 1, {'OveMer': 1}, expect_fail=True)], reviews(C, 1), REVS)
# deadlines inside N049's `review` setting: linked through the nested keys review[].soft / review[].done
# (formerly pending N050-01P ... N050-06P)
test('N050', 'after the round\'s hard deadline, a PC member\'s edit of her own review is refused (400, no field)', CLOSED,
     review(P1, 1, {'OveMer': 4, 'submitted': True}), ONE)
test('N050', 'after the hard deadline, a PC member cannot start a new review (400)', CLOSED, review(P2, 1), ONE)
test('N050', 'deadlines are per round: with R1 closed and R2 open, the reviewer of an R1 review is refused',
     P2P + [settings({'review': [{'name': 'R1', 'soft': PAST, 'done': PAST}, {'name': 'R2'}]}),
            assign([{'pid': 1, 'action': 'primary', 'email': P1, 'review_round': 'R1'},
                    {'pid': 2, 'action': 'primary', 'email': P1, 'review_round': 'R2'}])],
     review(P1, 1), ONE)
test('N050', 'GET /settings reports the round deadlines (with the site\'s time zone)',
     P2P + [settings({'review': [{'id': 1, 'soft': '2029-06-01 00:00', 'done': '2029-07-01 00:00'}]})], get(C, '/settings'),
     ['settings.review[].soft', 'settings.review[].done'])
test('N050', 'a soft deadline after the hard deadline is refused (fields review/1/soft and review/1/done)', P2P,
     settings({'review': [{'id': 1, 'soft': '2030-01-01 00:00', 'done': '2029-01-01 00:00'}]}), ['valid'])
test('N050', 'a deadline that is not a date is refused (field review/1/soft)', P2P,
     settings({'review': [{'id': 1, 'soft': 'garbage'}]}), ['valid'])

# ---- N051 custom review form ---------------------------------------------------------------------------------
NOV = settings({'rf': [{'name': 'Novelty', 'type': 'checkbox', 'order': 6}]})
CLA = settings({'rf': [{'name': 'Clarity', 'type': 'dropdown', 'required': True, 'order': 6,
                        'values': [{'symbol': 'A', 'name': 'Clear'}, {'symbol': 'B', 'name': 'Muddy'}]}]})
TOP = settings({'rf': [{'name': 'Topics covered', 'type': 'checkboxes', 'order': 6,
                        'values': [{'symbol': 'A', 'name': 'Theory', 'order': 1}, {'symbol': 'B', 'name': 'Systems', 'order': 2}]}]})
test('N051', 'GET /reviewfieldlibrary lists the field templates and field types', P2P, get(C, '/reviewfieldlibrary'),
     ['samples[].type', 'samples[].name', 'types[].name'])
test('N051', 'a PC member may not read the review field library (403)', P2P, get(P1, '/reviewfieldlibrary'), [])
test('N051', 'after adding a checkbox field "Novelty", a review sets it with key Nov and the answer reports it', P2P + [NOV],
     review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'Nov': True, 'submitted': True}), ONE + ['review.Nov'])
test('N051', 'after removing Reviewer expertise, a review with only Overall merit is complete and has no RevExp',
     P2P + [settings({'rf': [{'id': 's02', 'delete': True}]})], review(P1, 1, {'OveMer': 4, 'submitted': True}),
     ONE + ['review.RevExp'])
test('N051', 'a value outside a dropdown field\'s symbols is not stored; the required field is then missing, so the review '
     'stays a draft', P2P + [CLA], review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'Cla': 'C', 'submitted': True}), ONE + ['review.Cla'])
test('N051', 'a dropdown field takes its symbol (B); with the required field set the review is complete', P2P + [CLA],
     review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'Cla': 'B', 'submitted': True}), ONE + ['review.Cla'])
test('N051', 'a checkboxes field takes a list of symbols; GET /reviews reports it', P2P + [TOP,
     review(P1, 1, {'OveMer': 3, 'RevExp': 2, 'TopCov': ['A', 'B'], 'submitted': True}),
     review(P2, 1, {'OveMer': 2, 'RevExp': 2, 'TopCov': ['B'], 'submitted': True})], reviews(C, 1), REVS + ['reviews[].TopCov'])
test('N051', 'GET /settings reports the review form with the added field (name, type, required, choice symbols)', P2P + [CLA],
     get(C, '/settings'), ['settings.rf[].name', 'settings.rf[].type', 'settings.rf[].required', 'settings.rf[].values[].symbol'])
test('N051', 'an unknown field type is refused (field rf/1/type)', P2P, settings({'rf': [{'name': 'Bad', 'type': 'slider'}]}),
     ['valid'])

# ---- N052 PC review visibility policy -------------------------------------------------------------------------
TWO = P2P + [review(P1, 1, save={'r1': 'review.rid'}), review(P2, 1, {'OveMer': 4, 'RevExp': 3, 'submitted': True})]
def vis(v):
    return settings({'review_visibility_pc': v})
test('N052', 'with "always", a PC member with no review of paper 1 sees both reviews', TWO + [vis('always')], reviews(P4, 1), REVS)
test('N052', 'with "always", a PC member with no review reads one review with GET /{p}/review',
     TWO + [vis('always')], get(P4, '/1/review', r='${r1}'), ONE)
test('N052', 'with "never", a PC member whose own review is complete sees only her own review', TWO + [vis('never')],
     reviews(P1, 1), REVS)
test('N052', 'with "assignment_not_incomplete", an assigned PC member whose review is not started sees only his own '
     'assignment; an unassigned PC member sees both reviews',
     TWO + [vis('assignment_not_incomplete'), assign([{'pid': 1, 'action': 'primary', 'email': P3}])], reviews(P3, 1), REVS,
     control=(reviews(P5, 1), REVS))
test('N052', 'with "all_assignments_complete", a PC member with an unfinished assignment on another paper sees no reviews of '
     'paper 1; a PC member with no assignments sees them',
     TWO + [vis('all_assignments_complete'), assign([{'pid': 2, 'action': 'primary', 'email': P4}])], reviews(P4, 1), REVS,
     control=(reviews(P5, 1), REVS))
test('N052', 'with "all_assignments_complete", a PC member who has completed his only assignment (paper 2) sees the '
     'reviews of paper 1, which he did not review',
     TWO + [vis('all_assignments_complete'), assign([{'pid': 2, 'action': 'primary', 'email': P3}]),
            review(P3, 2, {'OveMer': 2, 'RevExp': 1, 'submitted': True})], reviews(P3, 1), REVS)
test('N052', 'GET /settings reports review_visibility_pc', P2P + [vis('assignment_not_incomplete')], get(C, '/settings'),
     ['settings.review_visibility_pc'])
test('N052', 'an unknown review_visibility_pc value is refused (field review_visibility_pc)', P2P, vis('sometimes'), ['valid'])

# ---- N053 reviewer identity visibility to the PC -----------------------------------------------------------------
SEEN = TWO + [vis('always')]
def ident(v):
    return settings({'review_identity_visibility_pc': v})
IDF = ['reviews[].reviewer_email', 'reviews[].OveMer']
test('N053', 'with "never", a PC member sees the reviews of paper 1 without reviewer_email', SEEN + [ident('never')],
     reviews(P4, 1), IDF)
test('N053', 'with "never", a reviewer still sees her own reviewer_email but not the other reviewer\'s', SEEN + [ident('never')],
     reviews(P1, 1), IDF)
test('N053', 'with "never", GET /{p}/review omits reviewer_email of another member\'s review', SEEN + [ident('never')],
     get(P4, '/1/review', r='${r1}'), ['review.reviewer_email', 'review.OveMer'])
test('N053', 'with "never", re:estrin by another PC member finds nothing', SEEN + [ident('never')], search(P4, 're:estrin'), ['ids'])
test('N053', 'with "after_review", an assigned PC member who has not finished his review does not see identities',
     SEEN + [ident('after_review'), assign([{'pid': 1, 'action': 'primary', 'email': P3}])], reviews(P3, 1), IDF)
test('N053', 'with "if_assigned", an unassigned PC member does not see identities', SEEN + [ident('if_assigned')],
     reviews(P4, 1), IDF)
test('N053', 'GET /settings reports review_identity_visibility_pc', P2P + [ident('if_assigned')], get(C, '/settings'),
     ['settings.review_identity_visibility_pc'])
test('N053', 'an unknown review_identity_visibility_pc value is refused', P2P, ident('sometimes'), ['valid'])

# ---- N054 chair review administration (linked through create_users) -------------------------------------------
def forr(who, p, body=None, **kw):
    """a chair's POST /review for reviewer `who` (u), refusing to create an account (create_users=0)"""
    return review(C, p, body, {'u': who, 'create_users': '0'}, **kw)
RT = REVS + ['reviews[].rtype']
test('N054', 'a chair writes a review for a PC member with u; it is the member\'s PC review', P2P + [forr(P1, 1)], reviews(C, 1), RT)
test('N054', 'with create_users=0, a chair\'s review for an unknown email is refused (400, field reviewerEmail)', P2P,
     review(C, 1, None, {'u': 'newcomer@example.org', 'create_users': '0'}), ['valid'])
test('N054', 'a chair\'s review for a member may set review_type primary on creation', P2P +
     [forr(P2, 1, {'OveMer': 2, 'RevExp': 2, 'review_type': 'primary', 'submitted': True})], reviews(C, 1), RT)
test('N054', 'a chair\'s review for a user without a PC role is an external review (rtype 1)', P2P + [forr(X1, 1)], reviews(C, 1), RT)
test('N054', 'DELETE with dry_run=1 reports the deletion but the review stays',
     P2P + [forr(P1, 1, save={'rid': 'review.rid'}), delete(C, 1, {'r': '${rid}', 'dry_run': '1'})], reviews(C, 1), RT)
test('N054', 'DELETE removes one review; the other stays',
     P2P + [forr(P1, 1, save={'rid': 'review.rid'}), forr(P2, 1, {'OveMer': 4, 'RevExp': 3, 'submitted': True}),
            delete(C, 1, {'r': '${rid}'})], reviews(C, 1), RT)
test('N054', 'a chair edits a member\'s existing review (named with r); the reviewer reads the new score',
     P2P + [review(P1, 1, save={'rid': 'review.rid'}), review(C, 1, {'OveMer': 5}, {'r': '${rid}', 'create_users': '0'})],
     reviews(P1, 1), RT)
test('N054', 'review_type cannot change the type of an existing review (400, field reviewType)',
     P2P + [forr(P4, 2, {'OveMer': 2, 'RevExp': 2, 'submitted': True})],
     review(C, 2, {'OveMer': 3, 'review_type': 'primary'}, {'u': P4}), ['valid'])

# ---- N055 review versions and edit conflicts ------------------------------------------------------------------
V = P2P + [review(P1, 1, {'OveMer': 2, 'RevExp': 2, 'submitted': True}, save={'rid': 'review.rid', 'v1': 'review.version'})]
VE = V + [review(P1, 1, {'OveMer': 3})]
CF = ['valid', 'conflict']
test('N055', 'an edit with an out-of-date if_vtag_match is refused as an edit conflict (400, conflict true, field if_vtag_match)',
     VE, review(P1, 1, {'OveMer': 4}, {'if_vtag_match': '${v1}'}), CF)
test('N055', 'if_vtag_match=0 (only a review that does not exist yet) is refused for a reviewer who already has a review', V,
     review(P1, 1, {'OveMer': 4}, {'if_vtag_match': '0'}), CF)
test('N055', 'an edit with the current version tag is saved',
     V + [review(P1, 1, {'OveMer': 4}, {'if_vtag_match': '${v1}'})], reviews(C, 1), REVS)
test('N055', 'if_vtag_match=0 creates a review for a reviewer who has none',
     V + [review(P2, 1, {'OveMer': 4, 'RevExp': 1, 'submitted': True}, {'if_vtag_match': '0'})], reviews(C, 1), REVS)
test('N055', 'a dry run with an out-of-date version tag reports the conflict too (dry_run true)', VE,
     review(P1, 1, {'OveMer': 4}, {'if_vtag_match': '${v1}', 'dry_run': '1'}), CF + ['dry_run'])
test('N055', 'DELETE with an out-of-date if_vtag_match is refused as an edit conflict', VE,
     delete(C, 1, {'r': '${rid}', 'if_vtag_match': '${v1}'}), CF)
test('N055', 'a review object in POST /reviews may carry its own if_vtag_match: 0 (a number) fails for an existing review', V,
     postreviews(P1, [{'pid': 1, 'OveMer': 5, 'if_vtag_match': 0}]), [])
test('N055', 'if_vtag_match as a POST /reviews parameter applies to every item: an out-of-date tag fails', VE,
     postreviews(P1, [{'pid': 1, 'OveMer': 5}], query={'if_vtag_match': '${v1}'}), [])

# ---- N056 review history ------------------------------------------------------------------------------------------
H = V + [review(P1, 1, {'OveMer': 3}), review(P1, 1, {'OveMer': 5})]
HV = ['pid', 'versions[].object', 'versions[].status', 'versions[].OveMer', 'versions[].RevExp']
def hist(who, **q):
    return get(who, '/1/reviewhistory', r='${rid}', **q)
test('N056', 'after two edits, the reviewer reads three versions, newest first: the current review, then deltas holding '
     'the changed fields', H, hist(P1), HV)
test('N056', 'expand=1 returns every version as a full review object', H, hist(P1, expand='1'), HV)
test('N056', 'another PC member may not read the history (403); the reviewer may', H, hist(P2), [], control=(hist(P1), HV))
test('N056', 'a chair reads the history of a member\'s review', H, hist(C), HV + ['versions[].reviewer_email'])
test('N056', 'a review never edited has one version, a full review object', V, hist(P1), HV)
test('N056', 'a draft that is later submitted: the history shows the status change',
     P2P + [review(P1, 1, {'OveMer': 2}, save={'rid': 'review.rid'}), review(P1, 1, {'RevExp': 3, 'submitted': True})],
     hist(P1, expand='1'), HV)
test('N056', 'an unknown review number is refused (404, field r)', V, get(P1, '/1/reviewhistory', r='99'), [])
test('N056', 'the paper\'s author may not read the history', V, hist(A1), [], control=(hist(C), HV))

# ---- N057 bulk reviews and review selection -------------------------------------------------------------------------
Q = P3P + [review(P1, 1, save={'r1': 'review.rid'}), review(P2, 1, {'OveMer': 4, 'RevExp': 3, 'submitted': True}, save={'r2': 'review.rid'}),
           review(P1, 2, {'OveMer': 1, 'RevExp': 1, 'submitted': True}, save={'r3': 'review.rid'})]
QR = ['reviews[].pid', 'reviews[].reviewer_email', 'reviews[].OveMer']
SL = ['status_list[].valid', 'status_list[].pid']
test('N057', 'GET /reviews with a search (q=1-3) and rq=OveMer:>3 returns only the matching reviews', Q,
     get(C, '/reviews', q='1-3', rq='OveMer:>3'), QR)
test('N057', 'rq=re:estrin returns one reviewer\'s reviews across the papers of the search', Q,
     get(C, '/reviews', q='1-3', rq='re:estrin'), QR)
test('N057', 'rq and u together are refused (400, field rq)', Q, get(C, '/reviews', q='1-3', rq='re:estrin', u=P1), QR)
test('N057', 'rq does not reveal reviews the caller may not see: a PC member without reviews gets none; a chair gets them', Q,
     get(P3, '/reviews', q='1-3', rq='re:estrin'), QR, control=(get(C, '/reviews', q='1-3', rq='re:estrin'), QR))
test('N057', 'a chair edits two reviews in one POST /reviews, each named by pid and rid', Q,
     postreviews(C, [{'pid': 1, 'rid': '${r1}', 'OveMer': 5}, {'pid': 1, 'rid': '${r2}', 'OveMer': 1}]),
     SL + ['reviews[].reviewer_email', 'reviews[].OveMer'])
test('N057', 'a review object whose rid belongs to another paper is invalid (ok false, field rid)', Q,
     postreviews(C, [{'pid': 2, 'rid': '${r1}', 'OveMer': 5}]), SL)
test('N057', 'rid "new" for a reviewer who already has a review of the paper fails as an edit conflict', Q,
     postreviews(P1, [{'pid': 1, 'rid': 'new', 'OveMer': 2}]), SL + ['status_list[].conflict'])
test('N057', 'items are independent: the valid item is saved although the other one is invalid',
     Q + [postreviews(C, [{'pid': 2, 'rid': '${r3}', 'OveMer': 4}, {'pid': 2, 'rid': '${r1}', 'OveMer': 5}], expect_fail=True)],
     get(C, '/reviews', q='1-3'), QR)
# display ordinals as r: linked through the parameter value r=^[A-Z]+$ on GET /{p}/review (formerly N057-01P, -02P)
ORD = P2P + [review(P1, 1), review(P2, 1, {'OveMer': 4, 'RevExp': 3, 'submitted': True}), review(P3, 1, {'OveMer': 1})]
test('N057', 'GET /{p}/review accepts a display ordinal: r=B is the second complete review', ORD, get(C, '/1/review', r='B'), ONE)
test('N057', 'a draft has no ordinal: r=C does not exist (404, field r)', ORD, get(C, '/1/review', r='C'), ONE)

# ---- N058 offline review forms: text/plain bodies (formerly N058-01P ... N058-06P) -----------------------------
def text(who, path, body, query=None, **kw):
    s = dict(**{'as': who}, method='POST', path=path, raw=body, content_type='text/plain', **kw)
    if query:
        s['query'] = query
    return s
FORM1 = ('==+== Begin Review #1\n==+== Paper #1\n\n==+== Review Readiness\nReady\n\n==*== Overall merit\n4\n\n'
         '==*== Reviewer expertise\n2\n\n==*== Paper summary\nNice work.\n\n==+== End Review\n')
DRAFT1 = '==+== Paper #1\n==*== Overall merit\n2\n==*== Reviewer expertise\n3\n'
TWOF = ('==+== Paper #1\n==+== Review Readiness\nReady\n==*== Overall merit\n2\n==*== Reviewer expertise\n3\n'
        '==+== Paper #2\n==+== Review Readiness\nReady\n==*== Overall merit\n5\n==*== Reviewer expertise\n1\n')
BAD = '==+== Paper #1\n==+== Review Readiness\nReady\n==*== Overall merit\n7\n==*== Reviewer expertise\n1\n'
FF = ONE + ['review.RevExp', 'review.PapSum']
test('N058', 'an offline form posted as text/plain creates the review; "Ready" submits it', P2P, text(P1, '/review', FORM1, {'p': '1'}), FF)
test('N058', 'a form without the Review Readiness section saves a draft', P2P, text(P1, '/review', DRAFT1, {'p': '1'}), FF)
test('N058', 'POST /review applies only the section for paper p; the other section is ignored',
     P2P + [text(P2, '/review', TWOF, {'p': '2'})], get(C, '/reviews', q='1-2'), REVS + ['reviews[].pid'])
test('N058', 'POST /reviews applies every section of a form, one status entry per paper', P2P, text(P2, '/reviews', TWOF),
     ['status_list[].valid', 'status_list[].pid', 'reviews[].OveMer', 'reviews[].status'])
test('N058', 'a choice outside the field\'s values is not stored, so the review stays a draft', P2P,
     text(P1, '/review', BAD, {'p': '1'}), FF)
test('N058', 'a form changes an existing review: the score changes, other fields stay',
     P2P + [review(P1, 1, {'OveMer': 2, 'RevExp': 2, 'PapSum': 'First take.', 'submitted': True})],
     text(P1, '/review', '==+== Paper #1\n==*== Overall merit\n5\n', {'p': '1'}), FF)

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
