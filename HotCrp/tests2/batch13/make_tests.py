"""Batch 13 tests (N100-N104: meeting tracker, tracker configuration, following and activity, mail template preview,
share links), written in-session by an LLM as data, recorded from the HotCRP reference.

Same format as batches 1-12 (../batch10/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links (registered in features_batch.json):
  N100 through its operations POST /track and GET /trackerstatus (keys track, hotlist-info, and hotlist on GET /search);
  N101 through its operation POST /trackerconfig (form keys tr/<n>/<field>, has_tr/<n>/hideconflicts, stopall) and the
       key default_tracker_visibility on GET /search; a tracker configured by N101 and then moved by POST /track links
       through the set-up (paired check);
  N102 through its operations POST /{p}/follow and GET /events (keys following, from) and the assignment actions
       follow, unfollow, clearfollow;
  N103 through its operation GET /mailtext (keys template, subject, body, width) and the setting mailbody_requestreview;
  N104 through its operations GET/POST/DELETE /{p}/share (keys share, expires_in), the assignment actions share and
       unshare, and the key cap (a share token) on GET /{p}/paper.

Never compared: tracker IDs (random numbers; used only through saved variables ${tid}), tracker_status while a
tracker runs ("<trackerid>@<time>"), tracker_eventid and all times (now, start_at, position_at, from/to of events
except an echoed fixed `from`), the hotlist string from GET /search (an encoded list; passed back only through ${hl}),
the HTML rows of GET /events (only counted, in invariant tests), share tokens and URLs (only compared with each other,
in invariant tests), expires_at values, and template wording (only the text supplied by the test is compared).
GET /events is always called with from=2000000000 (a fixed time after every event): with the default `from` (now),
events of the current second are not listed.

Run: python3 HotCrp/tests2/batch13/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs (C2 is not a sysadmin)
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4 = 'jj@cse.ucsc.edu'                              # PC member with no relation to the papers
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper)
X2 = 'randy@cs.berkeley.edu'                        # no PC role, no relation to the papers
DEADLINE = '2030-01-01 00:00'
LATER = '2000000000'                                # a fixed `from` for GET /events, after every event


# ---- set-up building blocks (as in batches 1-12) --------------------------------------------------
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

def post(who, path, form, **kw):
    return dict(**{'as': who}, method='POST', path=path, form=form, **kw)

def review(who, p, ove, exp):
    return dict(**{'as': who}, method='POST', path='/review', query={'p': str(p)},
                json={'OveMer': ove, 'RevExp': exp, 'submitted': True})

def comment(who, p, text, vis='rev'):
    return dict(**{'as': who}, method='POST', path=f'/{p}/comment', json={'text': text, 'visibility': vis})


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

A = lambda field, op, value=None: dict(field=field, op=op, value=value)

# ---- N100 meeting tracker ----------------------------------------------------------------------------------------------
def hotlist(q, who=C):
    """GET /search with hotlist=1, saving the encoded list the tracker walks"""
    return dict(get(who, '/search', q=q, hotlist='1'), save={'hl': 'hotlist'})

def track(cmd, who=C, save=False, **extra):
    s = post(who, '/track', dict({'track': cmd, 'hotlist-info': '${hl}'}, **extra))
    if save:
        s['save'] = {'tid': 'new_trackerid'}
    return s

TR = ['tracker.position', 'tracker.paper_offset', 'tracker.papers[].pid']
L4 = papers(4) + [hotlist('1-4')]
test('N100', 'track=new 2 over papers 1-4 starts a tracker at paper 2: position 1 (list index), paper_offset 1, papers '
     '1-4 in view (one before, the current one, two after), listid of the search', L4, track('new 2'),
     TR + ['tracker.listid'])
test('N100', 'the number after new is a paper number, not an index: over the list "4 2", new 2 gives position 1 and '
     'papers [4, 2]', papers(4) + [hotlist('4 2')], track('new 2'), TR)
test('N100', 'a paper that is not in the list: the tracker starts with position false and no papers in view',
     L4[:-1] + [hotlist('1 2')], track('new 3'), TR)
test('N100', '"<trackerid> 3" moves a running tracker to paper 3: position 2, papers 2-4 in view',
     L4 + [track('new 1', save=True)], track('${tid} 3'), TR)
test('N100', 'a second new tracker runs beside the first: the answer lists both in tracker.ts (positions 0 and 2)',
     L4 + [track('new 1')], track('new 3'), ['tracker.ts[].position', 'tracker.ts[].papers[].pid'])
test('N100', '"<trackerid> stop" stops one of two trackers: tracker.ts lists only the other one (at paper 3)',
     L4 + [track('new 1', save=True), track('new 3')], track('${tid} stop'),
     ['tracker.ts[].position', 'tracker.ts[].papers[].pid'])
test('N100', 'papers in view list the conflicted PC members by user id (pc_conflicts); a conflicted chair sees '
     'is_conflict on that paper', papers(3) + [assign([{'pid': 2, 'action': 'conflict', 'email': P1},
                                                       {'pid': 2, 'action': 'conflict', 'email': C2}]), hotlist('1-3')],
     track('new 2', who=C2), ['tracker.papers[].pid', 'tracker.papers[].pc_conflicts', 'tracker.papers[].is_conflict'])
test('N100', 'a PC member may not control the tracker (403); the chair may', L4, track('new 2', who=P1), [],
     control=(track('new 2'), TR))
test('N100', 'GET /trackerstatus needs no sign-in and answers "off" when no tracker runs', papers(1),
     get(None, '/trackerstatus'), ['tracker_status'])

# ---- N101 tracker configuration ----------------------------------------------------------------------------------------
def tr(who=C, save=False, **f):
    """POST /trackerconfig with form keys; tr1_name -> tr/1/name, has1_hideconflicts -> has_tr/1/hideconflicts"""
    form = {}
    for k, v in f.items():
        if k.startswith('tr') and k[2].isdigit():
            form[f'tr/{k[2]}/{k[4:]}'] = v
        elif k.startswith('has') and k[3].isdigit():
            form[f'has_tr/{k[3]}/{k[5:]}'] = v
        else:
            form[k] = v
    s = post(who, '/trackerconfig', form)
    if save:
        s['save'] = {'tid': 'new_trackerid'}
    return s

L3 = papers(3) + [hotlist('1-3')]
CF = ['tracker.name', 'tracker.visibility', 'tracker.hide_conflicts', 'tracker.position', 'tracker.papers[].pid']
test('N101', 'a new tracker configured with name, visibility none and paper 2: name, visibility +none, hide_conflicts '
     '(on by default), position 1', L3, tr(tr1_id='new', tr1_name='Room A', tr1_visibility='none', tr1_listinfo='${hl}',
                                          tr1_p='2'), CF)
test('N101', 'the hideconflicts presence marker without a value turns conflict hiding off (no hide_conflicts); '
     'visibility all is not reported', L3,
     tr(tr1_id='new', tr1_name='Room A', tr1_visibility='all', tr1_listinfo='${hl}', tr1_p='2', has1_hideconflicts='1'), CF)
test('N101', 'visibility +TAG with a tag no PC member has is refused (200, ok false, field tr/1/visibility)', L3,
     tr(tr1_id='new', tr1_visibility='+tagx', tr1_listinfo='${hl}', tr1_p='1'), [])
test('N101', 'a tracker started by POST /track is renamed and hidden (visibility none); moving it afterwards keeps the '
     'name and visibility', L3 + [track('new 2', save=True), tr(tr1_id='${tid}', tr1_name='Main', tr1_visibility='none')],
     track('${tid} 3'), ['tracker.name', 'tracker.visibility', 'tracker.position'])
test('N101', 'two new trackers in one request (tr/1 and tr/2): ok true, but no tracker is left running (no tracker '
     'object in the answer; observed)',
     L3, tr(tr1_id='new', tr1_name='Room A', tr1_listinfo='${hl}', tr1_p='1',
            tr2_id='new', tr2_name='Room B', tr2_listinfo='${hl}', tr2_p='3'),
     ['tracker', 'tracker.name', 'tracker.ts[].name'])
test('N101', 'tr/1/stop stops one of two trackers: tracker.ts lists only the other (Room B)',
     L3 + [tr(tr1_id='new', tr1_name='Room A', tr1_listinfo='${hl}', tr1_p='1', save=True),
           tr(tr1_id='new', tr1_name='Room B', tr1_listinfo='${hl}', tr1_p='3')],
     tr(tr1_id='${tid}', tr1_stop='1'), ['tracker.ts[].name', 'tracker.ts[].position'])
test('N101', 'stopall=1 is accepted (ok) but leaves the running tracker in place (observed; POST /track stop does stop it)',
     L3 + [track('new 2')], tr(stopall='1'), ['tracker.position', 'tracker.papers[].pid'])
test('N101', 'a PC member may not configure trackers (403); the chair may', L3,
     tr(who=P1, tr1_id='new', tr1_name='Room A', tr1_listinfo='${hl}', tr1_p='2'), [],
     control=(tr(tr1_id='new', tr1_name='Room A', tr1_listinfo='${hl}', tr1_p='2'), ['tracker.name', 'tracker.position']))
test('N101', 'GET /search with default_tracker_visibility=1 reports the default visibility of a tracker over the '
     'result: all', papers(2), get(C, '/search', q='1 2', default_tracker_visibility='1'), ['default_tracker_visibility'])

# ---- N102 following and activity -------------------------------------------------------------------------------------
# paper 1: Estrin and Varghese primary, Diot conflicted; paper 2: Diot primary
EB = papers(2) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2},
                          {'pid': 1, 'action': 'conflict', 'email': P3}, {'pid': 2, 'action': 'primary', 'email': P3}])]
ACT = EB + [review(P1, 1, 4, 2), review(P2, 1, 2, 3), comment(C, 1, 'A comment')]
def events(who, **q):
    return get(who, '/events', **dict({'from': LATER}, **q))
test('N102', 'after two reviews and a comment on paper 1, the chair\'s activity has 3 rows and no more', ACT,
     events(C), ['from', 'more'], group='invariant', asserts=[A('rows', 'len_eq', 3), A('more', 'eq', False)])
test('N102', 'Diot is conflicted with paper 1: he sees none of its activity, only his own review of paper 2 (1 row)',
     ACT + [review(P3, 2, 3, 2)], events(P3), [], group='invariant',
     asserts=[A('rows', 'len_eq', 1), A('more', 'eq', False)])
test('N102', 'a PC member with no review and no assignment sees no activity (default review visibility)', ACT,
     events(P4), [], group='invariant', asserts=[A('rows', 'len_eq', 0), A('more', 'eq', False)])
test('N102', 'activity comes in pages of 10: with 12 events the first page has 10 rows and more is true',
     ACT + [review(P3, 2, 3, 2)] + [comment(C, 2, f'Comment {i}') for i in range(8)], events(C), [], group='invariant',
     asserts=[A('rows', 'len_eq', 10), A('more', 'eq', True)])
test('N102', 'a user without a PC role (the author) may not read activity (403); a PC reviewer may', ACT, events(A1), [],
     control=(events(P1), ['from', 'more']))
test('N102', 'a PC member follows paper 1 (following=1): the answer is following true', EB,
     post(P1, '/1/follow', {'following': '1'}), ['following'])
test('N102', 'following must be a boolean: "maybe" is refused (400, field following)', EB,
     post(P1, '/1/follow', {'following': 'maybe'}), [])
test('N102', 'only administrators may change another user\'s setting with u: a PC member gets 403, the chair succeeds',
     EB, post(P1, '/1/follow', {'following': '1', 'u': P2}), [],
     control=(post(C, '/1/follow', {'following': '1', 'u': P2}), ['following']))
test('N102', 'after Estrin follows paper 1 herself, the assignment "follow ... yes" for her changes nothing (count 0)',
     EB + [post(P1, '/1/follow', {'following': '1'})],
     assign([{'pid': 1, 'action': 'follow', 'user': P1, 'following': 'yes'}]),
     ['assignment_count', 'assignments[].following'])
test('N102', 'unfollow after follow: one change, shown as action follow with following no', EB + [post(P1, '/1/follow', {'following': '1'})],
     assign([{'pid': 1, 'action': 'unfollow', 'user': P1}]),
     ['assignment_count', 'assignments[].action', 'assignments[].email', 'assignments[].following'])
test('N102', 'clearfollow after follow: one change, following default', EB + [post(P1, '/1/follow', {'following': '1'})],
     assign([{'pid': 1, 'action': 'clearfollow', 'user': P1}]),
     ['assignment_count', 'assignments[].action', 'assignments[].following'])

# ---- N103 mail template preview --------------------------------------------------------------------------------------
MB = papers(2)
def mt(who=C, **q):
    return get(who, '/mailtext', **q)
test('N103', 'template=all lists the templates a PC member may use, with their default recipients and search collection',
     MB, mt(P1, template='all'), ['templates[].name', 'templates[].recipients', 'templates[].t'])
test('N103', 'literal text with paper keywords for paper 1 and a recipient email: %TITLE% and %NUMBER% expand', MB,
     mt(text='%TITLE% / %NUMBER% / %TITLEHINT%', p='1', email=A1), ['text', 'subject', 'body'])
test('N103', 'without a recipient email the paper keywords are left as written (observed)', MB,
     mt(text='%TITLE% / %NUMBER%', p='1'), ['text'])
test('N103', 'recipient keywords come from the given identity: %NAME%, %FIRST%, %LAST%, %EMAIL%; %REASON% from reason',
     MB, mt(text='Hi %NAME% (%FIRST%/%LAST%) <%EMAIL%> %REASON%', email=X2, given_name='Ann', family_name='Lee',
            reason='Because.'), ['text'])
test('N103', 'literal subject and body for paper 2: %CONFSHORTNAME% and %NUMBER% in the subject, %TITLE% in the body '
     '(the body ends with a newline)', MB,
     mt(subject='[%CONFSHORTNAME%] #%NUMBER%', body='Paper %TITLE%', p='2', email=A1), ['text', 'subject', 'body'])
test('N103', 'width=10 wraps the body at 10 characters', MB,
     mt(body='aaaa bbbb cccc dddd eeee ffff', width='10', email=A1), ['body'])
test('N103', 'the setting mailbody_requestreview replaces the review-request body; template=requestreview expands it',
     MB + [settings({'mailbody_requestreview': 'Dear %NAME%, please review #%NUMBER% %TITLE%. %REASON%'})],
     mt(P1, template='requestreview', p='1', email=X2, given_name='Ann', family_name='Lee', reason='Thanks.'), ['body'])
test('N103', 'an unknown template name is refused (404, field template)', MB, mt(template='nosuch'), [])
test('N103', 'a user without a PC role may not use the mail preview (403); a PC member may', MB,
     mt(A1, text='%TITLE%', p='1', email=A1), [], control=(mt(P1, text='%TITLE%', p='1', email=A1), ['text']))

# ---- N104 share links -------------------------------------------------------------------------------------------------
SB = papers(2) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}])]
def share(who, p=1, method='GET', save=None, **form):
    s = dict(**{'as': who}, method=method, path=f'/{p}/share')
    if method == 'POST':
        s['form'] = form
    if save:
        s['save'] = {save: 'token'}
    return s
test('N104', 'the author\'s share=new with expires_in=3600 answers a token of type author_view and an expiry time', SB,
     share(A1, method='POST', share='new', expires_in='3600'), [], group='invariant',
     asserts=[A('token_type', 'eq', 'author_view'), A('token', 'ne', None), A('expires_at', 'ne', '<absent>')])
test('N104', 'the author\'s first GET creates a share link when none exists (token of type author_view)', SB,
     share(A1), ['token_type'])
test('N104', 'share=yes keeps the existing token: the token saved from share=new still opens the paper without signing in',
     SB + [share(A1, method='POST', share='new', save='tok'), share(A1, method='POST', share='yes')],
     get(None, '/1/paper', cap='${tok}'), ['paper.pid', 'paper.title'])
test('N104', 'share=no removes the link: a later GET answers token null', SB + [share(A1, method='POST', share='new'),
                                                                               share(A1, method='POST', share='no')],
     share(A1), ['token', 'token_type'])
test('N104', 'DELETE removes the link: a later GET answers token null', SB + [share(A1, method='POST', share='new'),
                                                                             share(A1, method='DELETE')],
     share(A1), ['token', 'token_type'])
test('N104', 'a PC member (reviewer of paper 1, not an author) may not fetch the share link (403); the author may', SB,
     share(P1), [], control=(share(A1), ['token_type']))
test('N104', 'the share token opens the paper without signing in (cap=TOKEN on GET /1/paper)',
     SB + [share(A1, method='POST', share='new', save='tok')], get(None, '/1/paper', cap='${tok}'),
     ['paper.pid', 'paper.title', 'paper.authors[].email'])
test('N104', 'after share=no the old token no longer opens paper 1 (401); paper 2\'s token still opens paper 2',
     SB + [share(A1, method='POST', share='new', save='tok'), share(A1, p=2, method='POST', share='new', save='tok2'),
           share(A1, method='POST', share='no')], get(None, '/1/paper', cap='${tok}'), [],
     control=(get(None, '/2/paper', cap='${tok2}'), ['paper.pid', 'paper.title']))
test('N104', 'the chair\'s assignment unshare removes the author\'s link: a later GET answers token null',
     SB + [share(A1, method='POST', share='new'), assign([{'pid': 1, 'action': 'unshare'}])], share(A1),
     ['token', 'token_type'])

# Kept in run 1 but left out to keep at most 9 tests per feature, or not linkable (behaviour in NOTES.md):
DROPPED = {'N102-10': 'unfollow after follow: the paired run (unfollow from the default state) gives the same answer',
           'N102-03': 'an unrelated PC member sees no activity; N102-02 covers who sees which activity'}
T = [t for t in T if t['id'] not in DROPPED]

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
