"""Batch 1 tests (N001-N010), written in-session by an LLM as data, recorded from the HotCRP reference.

Same format as the pilot tests (../../tests/pilot_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json next to this file. Run: python3 HotCrp/tests2/batch01/make_tests.py
"""
import json
from pathlib import Path

C = 'chair@_.com'                                   # chair
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
A1, A2, A3 = 'kohler@seas.harvard.edu', 'van@ee.lbl.gov', 'randy@cs.berkeley.edu'               # no PC role
DEADLINE = '2030-01-01 00:00'
PAST = '2020-01-01 00:00'


# ---- set-up building blocks (as in the pilot) -------------------------------------------------
def settings(body, who=C, **query):
    s = dict(**{'as': who}, method='POST', path='/settings', json=body)
    if query:
        s['query'] = query
    return s

def open_submissions(**extra):
    body = {'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]}
    body.update(extra)
    return settings(body)

def open_reviews(self_assign=True):
    return settings({'review_open': True, 'review_self_assign': self_assign})

def paper(author, title, var='pid', submitted=True, extra=None):
    body = {'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': submitted}
    body.update(extra or {})
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'}, json=body, save={var: 'pid'})

def edit(who, body, var='pid', **query):
    return dict(**{'as': who}, method='POST', path='/paper', query={'p': '${%s}' % var, **query}, json=body)

def review(pc, var='pid', submitted=True):
    return dict(**{'as': pc}, method='POST', path='/review', query={'p': '${%s}' % var},
                json={'OveMer': 3, 'RevExp': 2, 'submitted': submitted})

def assign(rows, who=C):
    return dict(**{'as': who}, method='POST', path='/assign', json=rows)

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def bulk(objs, who=C, **query):
    s = dict(**{'as': who}, method='POST', path='/papers', json=objs)
    if query:
        s['query'] = query
    return s

def obj(title, author=A1, submitted=True, **kw):
    """a new submission object for POST /papers"""
    d = {'pid': 'new', 'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': submitted}
    d.update(kw)
    return d


T = []
def test(feature, purpose, steps, check, compare, control=None):
    """control = (request, fields): a request whose answer shows the feature's set-up took effect
    (for "cannot see / cannot do" tests: a user who IS allowed)."""
    t = dict(id=f'{feature}-{sum(t["feature"] == feature for t in T) + 1:02d}', feature=feature,
             purpose=purpose, steps=steps, check=check, compare=compare)
    if control:
        t['control'] = dict(request=control[0], compare=control[1])
    T.append(t)

STATUS = ['paper.status', 'paper.withdrawn', 'paper.withdraw_reason']

STATUS = ['paper.status', 'paper.withdrawn', 'paper.withdraw_reason']

# ---- N001 settings dry runs and change reports --------------------------------------------------
test('N001', 'a dry run reports what would change', [],
     settings({'conference_name': 'Dry Conference'}, dry_run=1), ['dry_run', 'valid', 'change_list'])
test('N001', 'change_list names only the settings whose value changed', [settings({'conference_name': 'Renamed 2030'})],
     settings({'conference_name': 'Renamed 2030', 'conference_abbreviation': 'R30', 'review_open': False}, dry_run=1),
     ['dry_run', 'valid', 'change_list'])
test('N001', 'a dry run reports an invalid value key by key', [],
     settings({'conference_name': 'Mixed', 'submission_open': 'banana'}, dry_run=1), ['dry_run', 'valid', 'change_list'])
test('N001', 'a request with one invalid value saves nothing (a later dry run still sees the name as a change)',
     [settings({'conference_name': 'Mixed', 'submission_done': 'not a date'}) | {'expect_fail': True}],
     settings({'conference_name': 'Mixed'}, dry_run=1), ['dry_run', 'valid', 'change_list'])
test('N001', 'filter limits the returned settings', [],
     get(C, '/settings', filter='conference_name'), ['settings.conference_name', 'settings.conference_abbreviation', 'settings.review_open'])
test('N001', 'filter accepts groups joined with OR', [],
     get(C, '/settings', filter='#identity OR #deadline'),
     ['settings.conference_name', 'settings.submission_done', 'settings.review_open', 'settings.review_self_assign'])
test('N001', 'exclude removes settings from the answer', [],
     get(C, '/settings', exclude='#identity'), ['settings.conference_name', 'settings.conference_abbreviation', 'settings.review_open'])
test('N001', 'filter on a change applies only the matching settings',
     [], settings({'conference_name': 'Ignored Name', 'submission_done': DEADLINE}, filter='#deadline'), ['valid', 'change_list'])

# ---- N002 registration deadline, grace period, update freeze ---------------------------------------
test('N002', 'after the registration deadline a new paper is refused',
     [open_submissions(), settings({'submission_registration': PAST})],
     dict(**{'as': A1}, method='POST', path='/paper', query={'p': 'new'},
          json={'title': 'Late', 'abstract': 'x', 'authors': [{'email': A1}], 'submitted': False}), ['pid'])
test('N002', 'after the registration deadline an existing draft can still be submitted',
     [open_submissions(), paper(A1, 'Early draft', submitted=False), settings({'submission_registration': PAST})],
     edit(A1, {'submitted': True}), ['paper.status'],
     control=(dict(**{'as': A3}, method='POST', path='/paper', query={'p': 'new'},
                   json={'title': 'Late', 'abstract': 'x', 'authors': [{'email': A3}], 'submitted': True}), ['pid']))
test('N002', 'within the grace period a draft can still be edited and submitted',
     [open_submissions(), paper(A1, 'Graced draft', submitted=False), settings({'submission_done': PAST}),
      settings({'submission_grace': '10000 days'})],
     edit(A1, {'title': 'Finished in grace', 'submitted': True}), ['paper.title', 'paper.status'])
test('N002', 'within the grace period a new paper can still be registered',
     [open_submissions(), paper(A1, 'First'), settings({'submission_done': PAST}), settings({'submission_grace': '10000 days'})],
     dict(**{'as': A3}, method='POST', path='/paper', query={'p': 'new'},
          json={'title': 'In grace', 'abstract': 'x', 'authors': [{'email': A3}], 'submitted': True}), ['pid'])
test('N002', 'the grace period is reported in seconds', [settings({'submission_grace': '1 day'})],
     get(C, '/settings', filter='submission_grace'), ['settings.submission_grace'])
test('N002', 'an invalid grace period is refused', [], settings({'submission_grace': 'bogus'}), ['valid', 'change_list'])
test('N002', 'with updates frozen an author cannot edit a submitted paper',
     [open_submissions(), settings({'submission_freeze': True}), paper(A1, 'Frozen paper')],
     edit(A1, {'title': 'Changed after submission'}), [])
test('N002', 'with updates frozen an author cannot unsubmit a paper',
     [open_submissions(), paper(A1, 'Frozen paper'), settings({'submission_freeze': True}), edit(A1, {'submitted': False}) | {'expect_fail': True}],
     get(A1, '/${pid}/paper'), ['paper.status'])
test('N002', 'with updates frozen a draft can still be edited until it is submitted',
     [open_submissions(), paper(A1, 'Frozen draft', submitted=False), paper(A1, 'Frozen submitted', var='p2'),
      settings({'submission_freeze': True})],
     edit(A1, {'title': 'Draft edited'}), ['paper.title', 'paper.status'],
     control=(edit(A1, {'title': 'Submitted edited'}, var='p2'), []))

# ---- N003 withdraw and revive -----------------------------------------------------------------------
W = {'withdrawn': True, 'withdraw_reason': 'Found a bug'}
test('N003', 'an author withdraws a paper with a reason', [open_submissions(), paper(A1, 'To withdraw'), edit(A1, W)],
     get(A1, '/${pid}/paper'), STATUS + ['paper.submitted'])
test('N003', 'a PC member cannot open a withdrawn paper', [open_submissions(), paper(A1, 'To withdraw'), edit(A1, W)],
     get(P1, '/${pid}/paper'), [], control=(get(C, '/${pid}/paper'), STATUS))
test('N003', 'withdrawn papers leave the PC member\'s search results',
     [open_submissions(), paper(A1, 'Withdrawn one'), paper(A3, 'Kept two', var='p2'), edit(A1, W)],
     get(P1, '/search', q='all'), ['ids'])
test('N003', 'the chair finds withdrawn papers with status:withdrawn',
     [open_submissions(), paper(A1, 'Withdrawn one'), paper(A3, 'Kept two', var='p2'), edit(A1, W)],
     get(C, '/search', q='status:withdrawn'), ['ids'])
test('N003', 'the chair still lists withdrawn papers',
     [open_submissions(), paper(A1, 'Withdrawn one'), paper(A3, 'Kept two', var='p2'), edit(A1, W)],
     get(C, '/papers', q='all'), ['papers[].pid', 'papers[].status'])
test('N003', 'a withdrawn paper cannot be edited', [open_submissions(), paper(A1, 'To withdraw'), edit(A1, W)],
     edit(A1, {'title': 'Edited while withdrawn'}), [])
test('N003', 'reviving a withdrawn paper makes it submitted again', [open_submissions(), paper(A1, 'To revive'), edit(A1, W)],
     edit(A1, {'withdrawn': False}), ['change_list', 'paper.status', 'paper.withdrawn', 'paper.withdraw_reason'])
test('N003', 'a PC member cannot start a review of a withdrawn paper',
     [open_submissions(), paper(A1, 'Withdrawn'), open_reviews(), edit(A1, W)], review(P3), [])
test('N003', 'a reviewer with a draft review can still submit it after withdrawal',
     [open_submissions(), paper(A1, 'Withdrawn'), open_reviews(), review(P2, submitted=False), edit(A1, W)],
     review(P2), ['review.status'], control=(review(P3), []))

# ---- N004 chair status changes and status search -----------------------------------------------------
def act(action, var='pid', **extra):
    return {'pid': '${%s}' % var, 'action': action, **extra}

test('N004', 'the chair withdraws a paper with a reason',
     [open_submissions(), paper(A1, 'Chair withdraws'), assign([act('withdraw', withdraw_reason='Duplicate')])],
     get(C, '/${pid}/paper'), STATUS)
test('N004', 'revive brings back one of two withdrawn papers',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Two', var='p2'), assign([act('withdraw'), act('withdraw', 'p2')]),
      assign([act('revive')])],
     get(C, '/search', q='status:withdrawn'), ['ids'])
test('N004', 'unsubmit makes a paper a draft; withdraw makes it withdrawn',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Two', var='p2'), assign([act('unsubmit')]), assign([act('withdraw', 'p2')])],
     get(C, '/papers', q='all'), ['papers[].pid', 'papers[].status'])
test('N004', 'status:incomplete finds drafts but not withdrawn papers',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Two', var='p2', submitted=False), paper(A1, 'Three', var='p3', submitted=False),
      assign([act('unsubmit')]), assign([act('withdraw', 'p3')])],
     get(C, '/search', q='status:incomplete'), ['ids'])
test('N004', 'status:ready finds submitted papers, including one the chair submitted, but not withdrawn ones',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Two', var='p2', submitted=False), paper(A1, 'Three', var='p3'),
      assign([act('submit', 'p2')]), assign([act('withdraw', 'p3')])],
     get(C, '/search', q='status:ready'), ['ids'])
test('N004', 'a withdrawn paper cannot be marked submitted', [open_submissions(), paper(A1, 'Withdrawn'), assign([act('withdraw')])],
     assign([act('submit')]), ['valid'])
test('N004', 'a PC member cannot withdraw a paper, but its author can',
     [open_submissions(), paper(A1, 'Not theirs')], assign([act('withdraw')], who=P1), ['valid'],
     control=(assign([act('withdraw')], who=A1), ['valid']))
test('N004', 'an author can withdraw their own paper through an assignment',
     [open_submissions(), paper(A1, 'Self withdrawn'), assign([act('withdraw', withdraw_reason='Not ready')], who=A1)],
     get(A1, '/${pid}/paper'), STATUS)

# ---- N005 paper contacts and co-author accounts ---------------------------------------------------------
CONTACTS = [{'email': A1}, {'email': A3}]
test('N005', 'an author adds a non-author contact', [open_submissions(), paper(A1, 'Contact paper'), edit(A1, {'contacts': CONTACTS})],
     get(A1, '/${pid}/paper'), ['paper.contacts[].email', 'paper.authors[].email'])
test('N005', 'a non-author contact can edit the paper', [open_submissions(), paper(A1, 'Contact paper'), edit(A1, {'contacts': CONTACTS})],
     edit(A3, {'title': 'Edited by contact'}), ['paper.title'])
test('N005', 'an author cannot remove themselves from the contacts',
     [open_submissions(), paper(A1, 'Contact paper'), edit(A1, {'contacts': CONTACTS}), edit(A1, {'contacts': [{'email': A3}]})],
     get(C, '/${pid}/paper'), ['paper.contacts[].email'])
test('N005', 'a contact with an unknown email gets an account',
     [open_submissions(), paper(A1, 'Contact paper'), edit(A1, {'contacts': [{'email': A1}, {'email': 'fresh.contact@example.org'}]})],
     get(C, '/account', email='fresh.contact@example.org'), ['email', 'disabled', 'placeholder'])
test('N005', 'the chair adds a contact, who can then read the paper',
     [open_submissions(), paper(A1, 'Contact paper'), assign([act('contact', email=A2)])],
     get(A2, '/${pid}/paper'), ['paper.title', 'paper.contacts[].email'])
test('N005', 'a contact assignment for a new email creates a named user',
     [open_submissions(), paper(A1, 'Contact paper'), assign([act('contact', email='nora.named@example.org', name='Nora Named')])],
     get(C, '/user', email='nora.named@example.org'), ['match', 'email', 'given_name', 'family_name'])
test('N005', 'clearcontact removes a non-author contact',
     [open_submissions(), paper(A1, 'Contact paper'), assign([act('contact', email=A3), act('contact', email=A2)]),
      assign([act('clearcontact', email=A3)])],
     get(C, '/${pid}/paper'), ['paper.contacts[].email'])
test('N005', 'clearcontact does not remove an author from the contacts',
     [open_submissions(), paper(A1, 'Contact paper'), assign([act('contact', email=A3)]), assign([act('clearcontact', email=A1)])],
     get(C, '/${pid}/paper'), ['paper.contacts[].email'])
test('N005', 'the last contact cannot be removed', [open_submissions(), paper(A1, 'Contact paper')],
     assign([act('clearcontact', email=A1)]), ['valid'])

# ---- N006 submission edit safeguards -----------------------------------------------------------------------
SAFE = ['valid', 'change_list', 'conflict', 'pid']
SEVEN = dict(**{'as': C}, method='POST', path='/paper', query={'p': '7', 'if_unmodified_since': '0'},
             json={'title': 'Seven', 'abstract': 'x', 'authors': [{'email': A1}], 'submitted': True})
test('N006', 'if_unmodified_since=0 refuses an edit of an existing paper', [open_submissions(), paper(A1, 'Guarded')],
     edit(A1, {'title': 'Overwrite'}, if_unmodified_since='0'), SAFE)
test('N006', 'if_unmodified_since in the paper object works the same way', [open_submissions(), paper(A1, 'Guarded')],
     edit(A1, {'title': 'Overwrite', 'if_unmodified_since': 0}), SAFE)
test('N006', 'an edit based on a timestamp before the last change is refused', [open_submissions(), paper(A1, 'Guarded')],
     edit(A1, {'title': 'Stale edit'}, if_unmodified_since='1000000000'), SAFE)
test('N006', 'after the chair creates paper 7 (guarded with if_unmodified_since=0), new papers continue from 8',
     [open_submissions(), SEVEN],
     dict(**{'as': A1}, method='POST', path='/paper', query={'p': 'new'},
          json={'title': 'Next', 'abstract': 'x', 'authors': [{'email': A1}], 'submitted': True}), ['pid'])
test('N006', 'a chosen number that is taken is not overwritten when if_unmodified_since=0',
     [open_submissions(), paper(A1, 'Existing one')],
     dict(**{'as': C}, method='POST', path='/paper', query={'p': '1', 'if_unmodified_since': '0'},
          json={'title': 'Replacement', 'abstract': 'x', 'authors': [{'email': A1}], 'submitted': True}), SAFE)
test('N006', 'a dry run of an edit conflict reports the conflict', [open_submissions(), paper(A1, 'Guarded')],
     edit(A1, {'title': 'Overwrite'}, if_unmodified_since='0', dry_run='1'), SAFE + ['dry_run'])
test('N006', 'a delete guarded by if_unmodified_since=0 is refused',
     [open_submissions(), paper(A1, 'Keep me')],
     dict(**{'as': C}, method='DELETE', path='/${pid}/paper', query={'if_unmodified_since': '0'}), ['valid', 'change_list', 'conflict'])

# ---- N007 bulk submission import and edit ----------------------------------------------------------------
BSTAT = ['status_list[].valid', 'status_list[].pid', 'status_list[].change_list']
test('N007', 'the chair imports two papers', [open_submissions()], bulk([obj('Bulk one'), obj('Bulk two', author=A3)]), BSTAT)
test('N007', 'imported papers are listed', [open_submissions(), bulk([obj('Bulk one'), obj('Bulk two', author=A3, submitted=False)])],
     get(C, '/papers', q='all'), ['papers[].pid', 'papers[].title', 'papers[].status'])
test('N007', 'each object is applied independently; an invalid one does not stop the others',
     [open_submissions(), paper(A1, 'Existing')],
     bulk([obj('New draft', submitted=False), {'pid': 1, 'title': 'Renamed'}, {'title': ''}]), BSTAT)
test('N007', 'one modification applied to every paper a search matches',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Two', var='p2'), paper(A1, 'Three', var='p3')],
     bulk({'abstract': 'Bulk abstract'}, q='1 2'), BSTAT)
test('N007', 'after a search-wide modification only the matched papers changed',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Two', var='p2'), paper(A1, 'Three', var='p3'),
      bulk({'abstract': 'Bulk abstract'}, q='1 2')],
     get(C, '/papers', q='all'), ['papers[].pid', 'papers[].abstract'])
test('N007', 'an object of the wrong type is refused', [open_submissions(), paper(A1, 'One')],
     bulk([{'object': 'review', 'pid': 1, 'title': 'x'}]), ['status_list[].valid'])
test('N007', 'an import can withdraw one paper and submit another',
     [open_submissions(), paper(A1, 'One'), paper(A1, 'Draft', var='p2', submitted=False),
      bulk([{'pid': 1, 'withdrawn': True}, {'pid': 2, 'submitted': True}])],
     get(C, '/papers', q='all'), ['papers[].pid', 'papers[].status'])
test('N007', 'a dry-run import reports what it would create, with pid new', [open_submissions()],
     bulk([obj('Dry import')], dry_run='1'), ['dry_run'] + BSTAT)
test('N007', 'disable_users creates new authors as disabled accounts',
     [open_submissions(), bulk([obj('Imported', author='new.author@example.org')], disable_users='1')],
     get(C, '/account', email='new.author@example.org'), ['email', 'disabled', 'placeholder'])

# ---- N008 submission anonymity -----------------------------------------------------------------------------
def visibility(v):
    return settings({'author_visibility': v})
AUS = ['paper.authors[].email']
test('N008', 'with open anonymity a PC member sees the authors', [open_submissions(), visibility('open'), paper(A1, 'Open paper')],
     get(P1, '/${pid}/paper'), AUS)
test('N008', 'with open anonymity author search works for PC members',
     [open_submissions(), visibility('open'), paper(A1, 'Open paper'), paper(A3, 'Other paper', var='p2')],
     get(P1, '/search', q='au:kohler'), ['ids'])
test('N008', 'with optional anonymity a PC member sees the authors of a paper that opted out of blindness',
     [open_submissions(), visibility('optional'), paper(A1, 'Opted out'), edit(A1, {'nonblind': True})],
     get(P1, '/${pid}/paper'), AUS + ['paper.nonblind'])
test('N008', 'with optional anonymity a paper stays blind unless it opts out',
     [open_submissions(), visibility('optional'), paper(A1, 'Blind paper')],
     get(P1, '/${pid}/paper'), AUS + ['paper.nonblind'])
test('N008', 'with optional anonymity author search finds only the papers that opted out',
     [open_submissions(), visibility('optional'), paper(A1, 'Blind paper'), paper(A1, 'Opted out', var='p2'),
      edit(A1, {'nonblind': True}, var='p2')],
     get(P1, '/search', q='au:kohler'), ['ids'])
test('N008', 'blind until review: authors become visible after the PC member submits a review',
     [open_submissions(), visibility('blind_until_review'), paper(A1, 'Reviewed'), open_reviews(), review(P1)],
     get(P1, '/${pid}/paper'), AUS)
test('N008', 'blind until review: a draft review is not enough',
     [open_submissions(), visibility('blind_until_review'), paper(A1, 'Reviewed'), open_reviews(), review(P1), review(P2, submitted=False)],
     get(P2, '/${pid}/paper'), AUS, control=(get(P1, '/${pid}/paper'), AUS))
test('N008', 'with open anonymity PC members also see declared conflicts',
     [open_submissions(), visibility('open'), paper(A1, 'Open paper'), edit(A1, {'pc_conflicts': {P2: True}})],
     get(P1, '/${pid}/paper'), ['paper.pc_conflicts'])
test('N008', 'an unknown anonymity mode is refused', [], visibility('sometimes'), ['valid', 'change_list'])

# ---- N009 collaborators and conflict suggestions ------------------------------------------------------------
COLLAB = 'Mary Baker (Stanford University)\nBarbara Liskov (MIT)'
COLLAB_ON = settings({'sf_collaborators': True})
CO_SETUP = [open_submissions(), COLLAB_ON, paper(A1, 'Collaborative paper'), edit(A1, {'collaborators': COLLAB})]
PCF = ['potential_conflicts[].uid', 'potential_conflicts[].email', 'potential_conflicts[].type']
test('N009', 'an author records collaborators', CO_SETUP, get(A1, '/${pid}/paper'), ['paper.collaborators'])
test('N009', 'PC members do not see collaborators of a blind paper', CO_SETUP, get(P1, '/${pid}/paper'), ['paper.collaborators'],
     control=(get(C, '/${pid}/paper'), ['paper.collaborators']))
test('N009', 'a PC member named as a collaborator is suggested as a potential conflict', CO_SETUP,
     get(A1, '/potentialconflicts', p='${pid}'), PCF)
test('N009', 'suggestions can be previewed for unsaved collaborators',
     [open_submissions(), COLLAB_ON, paper(A1, 'Collaborative paper')],
     get(A1, '/potentialconflicts', p='${pid}', collaborators='Paul Francis'), PCF)
test('N009', 'co: searches collaborators (chair)', CO_SETUP + [paper(A3, 'Other paper', var='p2')], get(C, '/search', q='co:liskov'), ['ids'])
test('N009', 'co: does not match for a PC member who cannot see collaborators', CO_SETUP, get(P1, '/search', q='co:liskov'), ['ids'],
     control=(get(C, '/search', q='co:liskov'), ['ids']))
test('N009', 'an author finds their own paper with co:', CO_SETUP, get(A1, '/search', q='co:baker', t='a'), ['ids'])
test('N009', 'with open anonymity co: also matches for PC members', CO_SETUP + [settings({'author_visibility': 'open'})],
     get(P1, '/search', q='co:liskov'), ['ids'])

# ---- N010 conflict types and chair conflict control ------------------------------------------------------------
TYPES_ON = settings({'sf_pc_conflict_types': True})
CF_SETUP = [open_submissions(), paper(A1, 'Conflict paper')]
test('N010', 'with conflict types an author declares a collaborator conflict',
     CF_SETUP + [TYPES_ON, edit(A1, {'pc_conflicts': {P1: 'collaborator'}})], get(A1, '/${pid}/paper'), ['paper.pc_conflicts'])
test('N010', 'the chair records a conflict with a type',
     CF_SETUP + [assign([act('conflict', email=P2, conflict_type='advisor')])], get(C, '/${pid}/paper'), ['paper.pc_conflicts'])
test('N010', 'a pinned chair conflict survives the author replacing the conflicts',
     CF_SETUP + [assign([act('conflict', email=P3, conflict_type='pinned')]), edit(A1, {'pc_conflicts': {}})],
     get(A1, '/${pid}/paper'), ['paper.pc_conflicts'])
test('N010', 'conflict type none removes a conflict',
     CF_SETUP + [assign([act('conflict', email=P1), act('conflict', email=P2)]), assign([act('conflict', email=P1, conflict_type='none')])],
     get(C, '/${pid}/paper'), ['paper.pc_conflicts'])
test('N010', 'clearconflict removes an author-declared conflict',
     CF_SETUP + [edit(A1, {'pc_conflicts': {P1: True, P2: True}}), assign([act('clearconflict', email=P1)])],
     get(C, '/${pid}/paper'), ['paper.pc_conflicts'])
test('N010', 'after clearconflict the PC member can review the paper',
     CF_SETUP + [open_reviews(), edit(A1, {'pc_conflicts': {P1: True}}), assign([act('clearconflict', email=P1)])],
     review(P1), ['review.status'])
test('N010', 'with PC conflicts not collected an author cannot declare conflicts',
     CF_SETUP + [settings({'sf_pc_conflicts': False})], edit(A1, {'pc_conflicts': {P1: True}}), [])
test('N010', 'an unknown chair conflict type is refused', CF_SETUP,
     assign([act('conflict', email=P2, conflict_type='bogus')]), ['valid'])

json.dump(T, open(Path(__file__).resolve().parent / 'tests.json', 'w', encoding='utf-8'), indent=1)
print(f'{len(T)} tests:', {f: sum(t["feature"] == f for t in T) for f in dict.fromkeys(t["feature"] for t in T)})
