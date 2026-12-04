"""Pilot test cases for the 10 pilot features (generated in-session by an LLM, written as data).

A test = set-up steps + one checked request + the fields to compare.
  step/check: {"as": email or None, "method", "path", "query", "json" | "form", "save": {var: field}, "expect_fail"}
  "${var}" in a path, query or body is replaced by a value saved earlier.
Every state is created through the API by set-up steps, starting from the users-only state.
Writes pilot_tests.json. Run: python3 HotCrp/tests/pilot_tests.py
"""
import json
from pathlib import Path

C = 'chair@_.com'                                  # chair
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
A1, A2 = 'kohler@seas.harvard.edu', 'van@ee.lbl.gov'  # authors (no PC role)
DEADLINE = '2030-01-01 00:00'

# ---- set-up building blocks ------------------------------------------------------------------
def open_submissions():
    return dict(**{'as': C}, method='POST', path='/settings',
                json={'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def open_reviews(self_assign=True):
    return dict(**{'as': C}, method='POST', path='/settings', json={'review_open': True, 'review_self_assign': self_assign})

def paper(author, title, var='pid', submitted=True, abstract='An abstract.', extra=None):
    body = {'title': title, 'abstract': abstract, 'authors': [{'email': author}], 'submitted': submitted}
    body.update(extra or {})
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'}, json=body, save={var: 'pid'})

def review(pc, var='pid', merit=3, expertise=2, submitted=True, text=None):
    body = {'OveMer': merit, 'RevExp': expertise, 'submitted': submitted}
    if text:
        body['PapSum'] = text
    return dict(**{'as': pc}, method='POST', path='/review', query={'p': '${%s}' % var}, json=body)

def tag(pc, add, var='pid'):
    return dict(**{'as': pc}, method='POST', path='/${%s}/tags' % var, form={'add_tags': add})

def comment(who, text, visibility='rev', var='pid'):
    return dict(**{'as': who}, method='POST', path='/${%s}/comment' % var, json={'text': text, 'visibility': visibility})

def conflict(author, pc, var='pid'):
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': '${%s}' % var},
                json={'pc_conflicts': {pc: True}})

def assign(rows, who=C):
    return dict(**{'as': who}, method='POST', path='/assign', json=rows)

def get(who, path, **q):
    return dict(**{'as': who}, method='GET', path=path, query=q)


T = []
def test(feature, purpose, steps, check, compare, control=None):
    """control = (request, fields): a user who IS allowed to see the object; used by "cannot see" tests."""
    t = dict(id=f'{feature}-{sum(t["feature"] == feature for t in T) + 1:02d}', feature=feature,
             purpose=purpose, steps=steps, check=check, compare=compare)
    if control:
        t['control'] = dict(request=control[0], compare=control[1])
    T.append(t)

WHO = ['email', 'given_name', 'family_name', 'affiliation', 'roles']
PAPER = ['paper.pid', 'paper.title', 'paper.abstract', 'paper.status', 'paper.submitted']

# ---- F00 sign-in and identity ---------------------------------------------------------------
test('F00', 'chair identifies', [], get(C, '/whoami'), WHO)
test('F00', 'PC member identifies', [], get(P1, '/whoami'), WHO)
test('F00', 'author (no role) identifies', [], get(A1, '/whoami'), WHO)
test('F00', 'no token is refused', [], get(None, '/whoami'), [])

# ---- F01 site settings -------------------------------------------------------------------------
test('F01', 'chair reads conference name', [], get(C, '/settings'),
     ['settings.conference_name', 'settings.conference_abbreviation'])
test('F01', 'chair renames the conference', [dict(**{'as': C}, method='POST', path='/settings',
     json={'conference_name': 'Pilot Conference 2030'})], get(C, '/settings'), ['settings.conference_name'])
test('F01', 'PC member cannot change settings', [], dict(**{'as': P1}, method='POST', path='/settings',
     json={'conference_name': 'Hijacked'}), [])
test('F01', 'author cannot read settings', [], get(A1, '/settings'), [])
test('F01', 'an empty conference abbreviation is accepted', [], dict(**{'as': C}, method='POST', path='/settings',
     json={'conference_abbreviation': ''}), ['valid'])

# ---- F02 people and the PC ----------------------------------------------------------------------
test('F02', 'look up a user by email', [], get(C, '/user', email=P1), ['match', 'email', 'given_name', 'family_name', 'affiliation'])
test('F02', 'look up an unknown email', [], get(C, '/user', email='nobody@example.org'), ['match'])
test('F02', 'PC member lists the PC', [], get(P1, '/pc'), ['pc[].email', 'pc[].name', 'pc[].affiliation'])
test('F02', 'an author sees the PC list, without email addresses', [], get(A1, '/pc'), ['pc[].email', 'pc[].name'])
test('F02', 'chair reads account status', [], get(C, '/account', email=P1), ['email', 'disabled'])
test('F02', 'chair disables an account', [dict(**{'as': C}, method='POST', path='/account', query={'email': P2},
     form={'disable': 1})], get(C, '/account', email=P2), ['email', 'disabled'])
test('F02', 'PC member cannot disable an account', [], dict(**{'as': P1}, method='POST', path='/account',
     query={'email': P2}, form={'disable': 1}), [])

# ---- F03 submit and edit papers ------------------------------------------------------------------
test('F03', 'author creates a draft', [open_submissions()],
     dict(**{'as': A1}, method='POST', path='/paper', query={'p': 'new'},
          json={'title': 'Draft One', 'abstract': 'Abstract one.', 'authors': [{'email': A1}], 'submitted': False}),
     ['pid', 'paper.title', 'paper.abstract', 'paper.status', 'paper.authors[].email'])
test('F03', 'author views own submitted paper', [open_submissions(), paper(A1, 'Submitted One')],
     get(A1, '/${pid}/paper'), PAPER + ['paper.authors[].email', 'paper.contacts[].email'])
test('F03', 'PC member views a submitted paper (blind)', [open_submissions(), paper(A1, 'Blind One')],
     get(P1, '/${pid}/paper'), PAPER + ['paper.authors[].email'])
test('F03', 'PC member cannot view a draft', [open_submissions(), paper(A1, 'Hidden Draft', submitted=False)],
     get(P1, '/${pid}/paper'), [])
test('F03', 'author edits the title', [open_submissions(), paper(A1, 'Old Title'),
     dict(**{'as': A1}, method='POST', path='/paper', query={'p': '${pid}'}, json={'title': 'New Title'})],
     get(A1, '/${pid}/paper'), ['paper.title'])
test('F03', 'another author cannot view the paper', [open_submissions(), paper(A1, 'Private One')],
     get(A2, '/${pid}/paper'), [])
test('F03', 'chair lists all papers', [open_submissions(), paper(A1, 'First', 'p1'), paper(A2, 'Second', 'p2'),
     paper(A2, 'Third draft', 'p3', submitted=False)], get(C, '/papers', q='all'),
     ['papers[].pid', 'papers[].title', 'papers[].status'])
test('F03', 'creating a paper is refused while submissions are closed', [],
     dict(**{'as': A1}, method='POST', path='/paper', query={'p': 'new'},
          json={'title': 'Too Early', 'abstract': 'x', 'authors': [{'email': A1}], 'submitted': True}), [])
test('F03', 'chair deletes a paper', [open_submissions(), paper(A1, 'To Delete'),
     dict(**{'as': C}, method='DELETE', path='/${pid}/paper')], get(C, '/${pid}/paper'), [])

# ---- F07 search -----------------------------------------------------------------------------------------
SEARCH_SETUP = [open_submissions(), paper(A1, 'Scalable timers', 'p1'), paper(A2, 'Reliable multicast', 'p2'),
                paper(A1, 'Timer wheels draft', 'p3', submitted=False)]
test('F07', 'title word search (chair)', SEARCH_SETUP, get(C, '/search', q='timers'), ['ids'])
test('F07', 'all submitted papers (PC member)', SEARCH_SETUP, get(P1, '/search', q='all'), ['ids'])
test('F07', 'title-field search', SEARCH_SETUP, get(C, '/search', q='ti:multicast'), ['ids'])
test('F07', 'author search (chair)', SEARCH_SETUP, get(C, '/search', q='au:kohler'), ['ids'])
test('F07', 'author search is blind for PC members', SEARCH_SETUP, get(P1, '/search', q='au:kohler'), ['ids'])
test('F07', 'an author searches only own papers', SEARCH_SETUP, get(A2, '/search', q='all', t='a'), ['ids'])
test('F07', 'no match', SEARCH_SETUP, get(C, '/search', q='zebra'), ['ids'])

# ---- F08 tags --------------------------------------------------------------------------------------------
TAG_SETUP = [open_submissions(), paper(A1, 'Tagged paper')]
test('F08', 'PC member adds a tag', TAG_SETUP + [tag(P1, 'interesting')], get(P1, '/${pid}/tags'), ['tags'])
test('F08', 'another PC member sees a shared tag', TAG_SETUP + [tag(P1, 'interesting')], get(P2, '/${pid}/tags'), ['tags'])
test('F08', 'a private tag is hidden from others', TAG_SETUP + [tag(P1, '~mine')], get(P2, '/${pid}/tags'), ['tags'],
     control=(get(P1, '/${pid}/tags'), ['tags']))
test('F08', 'search by tag (cross-cutting: search)', TAG_SETUP + [tag(P1, 'hot')], get(P2, '/search', q='#hot'), ['ids'])
test('F08', 'tags appear on the paper for PC (cross-cutting: papers)', TAG_SETUP + [tag(P1, 'hot')],
     get(P2, '/${pid}/paper'), ['paper.tags'])
test('F08', 'authors do not see tags (cross-cutting: papers)', TAG_SETUP + [tag(P1, 'hot')],
     get(A1, '/${pid}/paper'), ['paper.tags'], control=(get(P2, '/${pid}/paper'), ['paper.tags']))
test('F08', 'list all tags', TAG_SETUP + [tag(P1, 'alpha'), tag(P2, 'beta')], get(P3, '/alltags'), ['tags'])
test('F08', 'remove a tag', TAG_SETUP + [tag(P1, 'alpha beta'),
     dict(**{'as': P1}, method='POST', path='/${pid}/tags', form={'remove_tags': 'alpha'})], get(P1, '/${pid}/tags'), ['tags'])

# ---- F13 write and read reviews (self-assigned) -----------------------------------------------------------
REV_SETUP = [open_submissions(), paper(A1, 'Reviewed paper'), open_reviews()]
REV = ['review.pid', 'review.rtype', 'review.status', 'review.OveMer', 'review.RevExp', 'review.reviewer_email']
test('F13', 'PC member saves a draft review', REV_SETUP, review(P1, submitted=False), REV)
test('F13', 'PC member submits a review', REV_SETUP, review(P1, merit=4, expertise=3, text='Solid work.'),
     REV + ['review.PapSum'])
test('F13', 'review missing required fields stays a draft', REV_SETUP,
     dict(**{'as': P1}, method='POST', path='/review', query={'p': '${pid}'}, json={'OveMer': 2, 'submitted': True}),
     ['review.status', 'review.OveMer', 'review.RevExp'])
test('F13', 'chair reads all reviews', REV_SETUP + [review(P1, merit=4, expertise=3), review(P2, merit=2, expertise=2)], get(C, '/reviews', p='${pid}'),
     ['reviews[].pid', 'reviews[].status', 'reviews[].OveMer', 'reviews[].RevExp', 'reviews[].reviewer_email'])
test('F13', 'PC member without own review cannot see reviews yet', REV_SETUP + [review(P1, merit=4, expertise=3)],
     get(P3, '/reviews', p='${pid}'), ['reviews[].OveMer'], control=(get(C, '/reviews', p='${pid}'), ['reviews[].OveMer']))
test('F13', 'PC member sees others after submitting own', REV_SETUP + [review(P1, merit=4, expertise=3), review(P2, merit=2, expertise=2)],
     get(P2, '/reviews', p='${pid}'), ['reviews[].OveMer', 'reviews[].reviewer_email'])
test('F13', 'author cannot see reviews', REV_SETUP + [review(P1, merit=4, expertise=3)], get(A1, '/reviews', p='${pid}'), [],
     control=(get(C, '/reviews', p='${pid}'), ['reviews[].OveMer']))
test('F13', 'self-review refused when self-assignment is off', [open_submissions(), paper(A1, 'Closed paper'),
     open_reviews(self_assign=False)], review(P1), [],
     control=(get(C, '/settings'), ['settings.review_open', 'settings.review_self_assign']))

# ---- F17 comments ------------------------------------------------------------------------------------------
COM_SETUP = [open_submissions(), paper(A1, 'Discussed paper'), open_reviews()]
COM = ['comment.pid', 'comment.text', 'comment.visibility', 'comment.author_email']
test('F17', 'PC member comments', COM_SETUP, comment(P1, 'Interesting idea.'), COM)
test('F17', 'chair reads comments', COM_SETUP + [comment(P1, 'First note.'), comment(P2, 'Second note.')],
     get(C, '/comments', p='${pid}'), ['comments[].text', 'comments[].author_email'])
test('F17', 'a PC member without a review still sees a reviewer-visibility comment', COM_SETUP + [comment(P1, 'Reviewers only.')],
     get(P3, '/comments', p='${pid}'), ['comments[].text'])
test('F17', 'reviewer sees reviewer-visibility comment', COM_SETUP + [review(P2, merit=3, expertise=2), comment(P1, 'Reviewers only.')],
     get(P2, '/comments', p='${pid}'), ['comments[].text'])
test('F17', 'author cannot see PC comments', COM_SETUP + [comment(P1, 'Internal.')],
     get(A1, '/comments', p='${pid}'), ['comments[].text'], control=(get(C, '/comments', p='${pid}'), ['comments[].text']))
test('F17', 'author cannot comment by default', COM_SETUP, comment(A1, 'Please accept.', visibility='au'), [])

# ---- F06 conflicts of interest (cross-cutting) ----------------------------------------------------------------
CON_SETUP = [open_submissions(), paper(A1, 'Conflicted paper'), open_reviews()]
test('F06', 'author declares a PC conflict', CON_SETUP + [conflict(A1, P1)], get(A1, '/${pid}/paper'), ['paper.pc_conflicts'])
test('F06', 'conflicted PC member cannot self-assign a review', CON_SETUP + [conflict(A1, P1)], review(P1), [])
test('F06', 'a PC member who reviewed, then is declared conflicted, sees only their own review',
     CON_SETUP + [review(P1, merit=4, expertise=3), review(P2, merit=3, expertise=2), conflict(A1, P1)],
     get(P1, '/reviews', p='${pid}'), ['reviews[].OveMer', 'reviews[].reviewer_email'])
test('F06', 'conflicted PC member cannot see tags', CON_SETUP + [tag(P2, 'hot'), conflict(A1, P1)],
     get(P1, '/${pid}/tags'), ['tags'])
test('F06', 'a PC member who reviewed, then is declared conflicted, cannot see comments',
     CON_SETUP + [review(P1, merit=4, expertise=3), review(P2, merit=3, expertise=2), comment(P2, 'Discuss.'), conflict(A1, P1)],
     get(P1, '/comments', p='${pid}'), ['comments[].text'])
test('F06', 'conflicted paper and tag search', CON_SETUP + [tag(P2, 'hot'), conflict(A1, P1)], get(P1, '/search', q='#hot'), ['ids'])
test('F06', 'potential conflicts are suggested', [open_submissions(),
     paper(A1, 'Same-affiliation paper', extra={'authors': [{'email': A1}, {'email': 'someone@usc.edu', 'name': 'Some One', 'affiliation': 'University of Southern California'}]})],
     get(A1, '/potentialconflicts', p='${pid}'), ['potential_conflicts[].uid', 'potential_conflicts[].email', 'potential_conflicts[].type'])

# ---- F11 assignments (cross-cutting) ----------------------------------------------------------------------
ASG_SETUP = [open_submissions(), paper(A1, 'Assigned paper'), open_reviews(self_assign=False)]
test('F11', 'assigned PC member can review when self-assignment is off',
     ASG_SETUP + [assign([{'pid': '${pid}', 'action': 'primary', 'email': P2}])], review(P2), ['review.status', 'review.rtype'])
test('F11', 'assignment creates an empty review the chair can see',
     ASG_SETUP + [assign([{'pid': '${pid}', 'action': 'primary', 'email': P2}, {'pid': '${pid}', 'action': 'secondary', 'email': P3}])],
     get(C, '/reviews', p='${pid}'), ['reviews[].reviewer_email', 'reviews[].status'])
test('F11', 'assign a conflict', ASG_SETUP + [assign([{'pid': '${pid}', 'action': 'conflict', 'email': P1}])],
     get(C, '/${pid}/paper'), ['paper.pc_conflicts'])
test('F11', 'assign a tag', ASG_SETUP + [assign([{'pid': '${pid}', 'action': 'tag', 'tag': 'discuss'}])],
     get(C, '/${pid}/tags'), ['tags'])
test('F11', 'cannot assign a review to a conflicted PC member', ASG_SETUP + [conflict(A1, P1)],
     assign([{'pid': '${pid}', 'action': 'primary', 'email': P1}]), [])
test('F11', 'PC member cannot make assignments', ASG_SETUP,
     assign([{'pid': '${pid}', 'action': 'primary', 'email': P2}], who=P1), [])
test('F11', 'clear one of two review assignments', ASG_SETUP + [assign([{'pid': '${pid}', 'action': 'primary', 'email': P2},
     {'pid': '${pid}', 'action': 'primary', 'email': P3}]),
     assign([{'pid': '${pid}', 'action': 'clearreview', 'email': P2}])], get(C, '/reviews', p='${pid}'), ['reviews[].reviewer_email'])

json.dump(T, open(Path(__file__).resolve().parent / 'pilot_tests.json', 'w', encoding='utf-8'), indent=1)
print(f'{len(T)} tests:', {f: sum(t["feature"] == f for t in T) for f in dict.fromkeys(t["feature"] for t in T)})
