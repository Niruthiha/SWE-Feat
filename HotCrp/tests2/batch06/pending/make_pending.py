"""Batch 6 pending tests: tests that runner2 (machinery v6) cannot link, recorded with a scratch runner that adds the
three rules proposed in PROPOSAL.md. Writes pending/tests.json and pending/features_pending.json.

  N050 per-round deadlines are components of N049's `review` setting (`review[].soft`, `review[].done`): rule 1
       (nested request keys);
  N057 display ordinals (`r=A`) on GET /{p}/review: rule 2 (parameter values);
  N058 offline review forms sent as text/plain bodies to POST /review and POST /reviews: rule 3 (body content types).

Run: python3 HotCrp/tests2/batch06/pending/make_pending.py
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import make_tests as M          # building blocks and users (re-running it rewrites batch06/tests.json unchanged)

C, P1, P2, P3, A1 = M.C, M.P1, M.P2, M.P3, M.A1
PAST, P2P = M.PAST, M.P2P
review, reviews, get, settings, assign = M.review, M.reviews, M.get, M.settings, M.assign
REVS, ONE = M.REVS, M.ONE

T = []
def test(feature, purpose, steps, check, compare, control=None):
    t = dict(id=f'{feature}-{sum(t["feature"] == feature for t in T) + 1:02d}P',
             feature=feature, purpose=purpose, steps=steps, check=check, compare=compare)
    if control:
        t['control'] = dict(request=control[0], compare=control[1])
    T.append(t)

# ---- N050 deadlines inside the `review` setting (rule 1: nested keys) ---------------------------------------
CLOSED = P2P + [review(P1, 1, {'OveMer': 2, 'RevExp': 2, 'submitted': True}),
                settings({'review': [{'id': 1, 'soft': PAST, 'done': PAST}]})]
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

# ---- N057 display ordinals as r (rule 2: parameter values) -----------------------------------------------------
ORD = P2P + [review(P1, 1), review(P2, 1, {'OveMer': 4, 'RevExp': 3, 'submitted': True}), review(P3, 1, {'OveMer': 1})]
test('N057', 'GET /{p}/review accepts a display ordinal: r=B is the second complete review', ORD, get(C, '/1/review', r='B'), ONE)
test('N057', 'a draft has no ordinal: r=C does not exist (404, field r)', ORD, get(C, '/1/review', r='C'), ONE)

# ---- N058 offline review forms (rule 3: text/plain bodies) ------------------------------------------------------
def text(who, path, body, query=None, **kw):
    s = dict(**{'as': who}, method='POST', path=path, raw=body, content_type='text/plain', **kw)
    if query:
        s['query'] = query
    return s
FORM1 = ('==+== Begin Review #1\n==+== Paper #1\n\n==+== Review Readiness\nReady\n\n==*== Overall merit\n4\n\n'
         '==*== Reviewer expertise\n2\n\n==*== Paper summary\nNice work.\n\n==+== End Review\n')
DRAFT1 = '==+== Paper #1\n==*== Overall merit\n2\n==*== Reviewer expertise\n3\n'
TWO = ('==+== Paper #1\n==+== Review Readiness\nReady\n==*== Overall merit\n2\n==*== Reviewer expertise\n3\n'
       '==+== Paper #2\n==+== Review Readiness\nReady\n==*== Overall merit\n5\n==*== Reviewer expertise\n1\n')
BAD = '==+== Paper #1\n==+== Review Readiness\nReady\n==*== Overall merit\n7\n==*== Reviewer expertise\n1\n'
F = ONE + ['review.RevExp', 'review.PapSum']
test('N058', 'an offline form posted as text/plain creates the review; "Ready" submits it', P2P, text(P1, '/review', FORM1, {'p': '1'}), F)
test('N058', 'a form without the Review Readiness section saves a draft', P2P, text(P1, '/review', DRAFT1, {'p': '1'}), F)
test('N058', 'POST /review applies only the section for paper p; the other section is ignored',
     P2P + [text(P2, '/review', TWO, {'p': '2'})], get(C, '/reviews', q='1-2'), REVS + ['reviews[].pid'])
test('N058', 'POST /reviews applies every section of a form, one status entry per paper', P2P, text(P2, '/reviews', TWO),
     ['status_list[].valid', 'status_list[].pid', 'reviews[].OveMer', 'reviews[].status'])
test('N058', 'a choice outside the field\'s values is not stored, so the review stays a draft', P2P,
     text(P1, '/review', BAD, {'p': '1'}), F)
test('N058', 'a form changes an existing review: the score changes, other fields stay',
     P2P + [review(P1, 1, {'OveMer': 2, 'RevExp': 2, 'PapSum': 'First take.', 'submitted': True})],
     text(P1, '/review', '==+== Paper #1\n==*== Overall merit\n5\n', {'p': '1'}), F)

FRAG = [
    {'id': 'N050', 'in': ['review[].soft', 'review[].done', 'review[].external_soft', 'review[].external_done'],
     'out': ['settings.review[].soft', 'settings.review[].done']},
    {'id': 'N057', 'values': ['GET /{p}/review r=^[A-Z]+$']},
    {'id': 'N058', 'content_types': ['POST /review text/plain', 'POST /reviews text/plain']},
]
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
json.dump(FRAG, open(HERE / 'features_pending.json', 'w', encoding='utf-8'), indent=1)
print(len(T), 'pending tests')
