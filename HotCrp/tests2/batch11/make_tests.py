"""Batch 11 tests (N093: clickthrough terms), written in-session by an LLM as data, recorded from the HotCRP reference.

Same format as batches 1-10 (../batch10/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links (registered in features_batch.json):
  N093 through its operation POST /clickthrough (direct) and the settings review_terms / submission_terms (set-up,
       paired check: without the terms the review is saved, or the control reviewer's review is saved).

The agreement is identified by `clickthrough_id`. The reference accepts any 40-digit hexadecimal identifier and
counts an acceptance for the review terms only when the identifier is the SHA-1 (hex) of the current review_terms
text (probe; see NOTES.md). The tests therefore send sha1(<terms text>), computed here from the text they set.
Clickthrough acceptance is sent as form parameters (a JSON body is not recorded: probe).
Display text and message wording are never compared.

Run: python3 HotCrp/tests2/batch11/make_tests.py
"""
import hashlib, json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs (C2 is not a sysadmin)
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper)
X1 = 'van@ee.lbl.gov'                               # no PC role, external reviewer
DEADLINE = '2030-01-01 00:00'


# ---- set-up building blocks (as in batches 1-10) --------------------------------------------------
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
    return [open_submissions()] + [paper(A1, TITLES[i]) for i in range(n)] + [settings({'review_open': True})]

def assign(rows, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/assign', json=rows, **kw)

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def review(who, p, body=None, **kw):
    return dict(**{'as': who}, method='POST', path='/review', query={'p': str(p)},
                json=body if body is not None else {'OveMer': 3, 'RevExp': 2, 'submitted': True}, **kw)

def sha1(text):
    return hashlib.sha1(text.encode()).hexdigest()

def click(who, text=None, kind='review', cid=None, accept='1', **kw):
    """POST /clickthrough accepting the terms whose text is `text` (identifier sha1(text)), as form parameters"""
    f = {'clickthrough_id': cid if cid is not None else sha1(text), 'clickthrough_type': kind}
    if accept is not None:
        f['accept'] = accept
    return dict(**{'as': who}, method='POST', path='/clickthrough', form=f, **kw)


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


# Base: paper 1 by Kohler; Estrin, Varghese and Huitema (chair) are primary reviewers, Van Jacobson an external reviewer.
BASE = papers(1) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2},
                            {'pid': 1, 'action': 'primary', 'email': C2}, {'pid': 1, 'action': 'review', 'email': X1}])]
RT = '<p>Reviewers must keep submissions confidential.</p>'
RT2 = '<p>Reviewers must keep submissions confidential and destroy copies.</p>'
ST = '<p>Authors confirm the work is original.</p>'
TERMS = settings({'review_terms': RT})
RV = ['valid']
RS = ['valid', 'review.status', 'review.OveMer']

# ---- N093 clickthrough terms --------------------------------------------------------------------------------------------
test('N093', 'with review terms set, a PC reviewer who has not accepted them cannot submit a review (400, no field)',
     BASE + [TERMS], review(P1, 1), RV)
test('N093', 'after accepting the review terms (clickthrough_id = SHA-1 of the terms text) the review is saved; a '
     'reviewer who has not accepted them is still refused', BASE + [TERMS, click(P1, RT)], review(P1, 1), RS,
     control=(review(P2, 1), RV))
test('N093', 'accepting the submission terms does not count for the review terms: the review is refused',
     BASE + [settings({'review_terms': RT, 'submission_terms': ST}), click(P1, ST, kind='submission')], review(P1, 1), RV)
test('N093', 'changing the review terms text asks for acceptance again: an edit of a saved review is refused',
     BASE + [TERMS, click(P1, RT), review(P1, 1), settings({'review_terms': RT2})],
     review(P1, 1, {'OveMer': 4, 'RevExp': 2, 'submitted': True}), RV)
test('N093', 'a chair reviewer is not asked to accept the terms: Huitema\'s review is saved while Estrin is refused',
     BASE + [TERMS], review(C2, 1), RS, control=(review(P1, 1), RV))
test('N093', 'an external reviewer is refused too until accepting', BASE + [TERMS], review(X1, 1), RV)
test('N093', 'an external reviewer who accepted the terms submits the review', BASE + [TERMS, click(X1, RT)],
     review(X1, 1), RS, control=(review(P1, 1), RV))
test('N093', 'saving a draft review (not submitted) is refused as well', BASE + [TERMS],
     review(P1, 1, {'OveMer': 3, 'RevExp': 2}), RV)
test('N093', 'without accept the clickthrough records nothing (ok false), and the review stays refused',
     BASE + [TERMS, click(P1, RT, accept=None, expect_fail=True)], review(P1, 1), RV)
test('N093', 'a clickthrough identifier that is not a SHA-1 hex string is refused (200, ok false); the terms\' own '
     'identifier is accepted (no terms need to be set)', BASE, click(P1, cid='not-a-terms-id'), [], control=(click(P1, RT), []))
test('N093', 'without a token the clickthrough is refused (401)', BASE, click(None, RT), [])
test('N093', 'GET /settings reports both terms texts', BASE + [settings({'review_terms': RT, 'submission_terms': ST})],
     get(C, '/settings'), ['settings.review_terms', 'settings.submission_terms'])

# Kept in run 2 but left out to keep at most 9 tests per feature (IDs of the others stay stable; behaviour in NOTES.md):
DROPPED = {'N093-06': 'external reviewer refused before accepting; N093-07 (control) and N093-01 cover it',
           'N093-11': 'no token: 401, as for every operation',
           'N093-12': 'GET /settings echoes both terms texts'}
T = [t for t in T if t['id'] not in DROPPED]

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
