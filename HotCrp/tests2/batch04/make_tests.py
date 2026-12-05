"""Batch 4 tests (N031-N040: tag administration and voting), written in-session by an LLM as data, recorded from the
HotCRP reference.

Same format as batches 1-3 (../batch03/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Most features link through a setting key sent to POST /settings (setup mode, with the paired check),
through assignment / search-action names (N034, N035, N040), through their own operations (N033, N036, N039), or
through the search keyword `style:` (N037).
Tests that runner2 (machinery v5) cannot link are written to pending/tests.json (see pending/PROPOSAL.md).
Run: python3 HotCrp/tests2/batch04/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4 = 'jon@cs.ucl.ac.uk'                             # PC member
A1 = 'kohler@seas.harvard.edu'                      # no PC role
DEADLINE = '2030-01-01 00:00'


# ---- set-up building blocks (as in batches 1-3) --------------------------------------------------
def settings(body, who=C):
    return dict(**{'as': who}, method='POST', path='/settings', json=body)

def open_submissions():
    return settings({'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]})

def paper(author, title, submitted=True):
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'},
                json={'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': submitted})

TITLES = ['Alpha paper', 'Beta paper', 'Gamma paper', 'Delta paper', 'Epsilon paper']
def papers(n, drafts=()):
    """open submissions, then n papers by Kohler (numbers 1..n); numbers in `drafts` stay drafts"""
    return [open_submissions()] + [paper(A1, TITLES[i], submitted=(i + 1) not in drafts) for i in range(n)]

def tag(who, p, add, **kw):
    return dict(**{'as': who}, method='POST', path=f'/{p}/tags', form={'add_tags': add}, **kw)

def settags(who, p, form, **kw):
    return dict(**{'as': who}, method='POST', path=f'/{p}/tags', form=form, **kw)

def assign(rows, who=C, **kw):
    return dict(**{'as': who}, method='POST', path='/assign', json=rows, **kw)

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def search(who, q, **extra):
    return get(who, '/search', q=q, **extra)

def action(who, act, q, **extra):
    return dict(**{'as': who}, method='POST', path='/searchaction', form=dict(action=act, q=q, **extra))

def assigntags(who, stream):
    return dict(**{'as': who}, method='POST', path='/assigntags', form={'tagassignment': stream})

def taganno(who, tg, anno):
    return dict(**{'as': who}, method='POST', path='/taganno', form={'tag': tg, 'anno': json.dumps(anno)})


T, PENDING = [], []
def test(feature, purpose, steps, check, compare, control=None, group=None, asserts=None, into=None):
    """control = (request, fields): the same question asked by a user who IS allowed (for "cannot see" tests)."""
    L = T if into is None else into
    t = dict(id=f'{feature}-{sum(t["feature"] == feature for t in L) + 1:02d}' + ('' if into is None else 'P'),
             feature=feature, purpose=purpose, steps=steps, check=check, compare=compare)
    if control:
        t['control'] = dict(request=control[0], compare=control[1])
    if group:
        t['group'] = group
        t['assert'] = asserts
    L.append(t)


IDS = ['ids']
TAGS = ['tags']
ASSIGNED = ['valid', 'assignments[].pid', 'assignments[].action', 'assignments[].tag']

# ---- N031 chair-only and read-only tags ------------------------------------------------------------------------
RO = papers(3)
RO_HOT = RO + [settings({'tag_readonly': 'hot'})]
test('N031', 'with tag_readonly "hot", a PC member cannot add hot', RO_HOT, tag(P1, 1, 'hot'), TAGS)
test('N031', 'tag_readonly accepts wildcards: with "ro*", a PC member cannot add robust', RO + [settings({'tag_readonly': 'ro*'})],
     tag(P1, 1, 'robust'), TAGS)
test('N031', 'a PC member cannot remove a read-only tag the chair added; it stays on the paper',
     RO_HOT + [tag(C, 1, 'hot'), settags(P1, 1, {'remove_tags': 'hot'}, expect_fail=True)], get(P1, '/1/tags'), TAGS)
test('N031', 'replacing the tag list as a PC member keeps the read-only tag', RO_HOT + [tag(C, 1, 'hot')],
     settags(P1, 1, {'tags': 'foo'}), TAGS)
test('N031', 'GET /alltags reports the read-only tags in readonly_tagmap to a PC member', RO_HOT + [tag(C, 1, 'hot other')],
     get(P1, '/alltags'), ['tags', 'readonly_tagmap'])
test('N031', 'setting tag_readonly to empty removes the default read-only tags: a PC member can add accept',
     RO + [settings({'tag_readonly': ''})], tag(P1, 1, 'accept'), TAGS)
test('N031', 'a PC member\'s tag/add search action on a read-only tag is refused', RO_HOT,
     action(P1, 'tag/add', '1-2', tag='hot'), ['valid'])

# chair-only (~~) tags: no N031 key, action or keyword in the request, so runner2 v5 cannot link them -> pending
CH = RO + [tag(C, 1, 'hot'), tag(C, 1, '~~secret')]
test('N031', 'a chair-only ~~ tag is not shown to a PC member; the chair sees it', CH, get(P1, '/1/tags'), TAGS,
     control=(get(C, '/1/tags'), TAGS), into=PENDING)
test('N031', 'every chair sees a ~~ tag added by another chair (no owner number)', CH, get(C2, '/1/tags'), TAGS, into=PENDING)
test('N031', 'a PC member cannot add a ~~ tag; the chair can', RO, tag(P1, 2, '~~mine'), TAGS,
     control=(tag(C, 2, '~~mine'), TAGS), into=PENDING)
test('N031', 'a PC member searching #~~secret finds nothing; the chair finds the paper', CH, search(P1, '#~~secret'), IDS,
     control=(search(C, '#~~secret'), IDS), into=PENDING)
test('N031', 'GET /alltags leaves ~~ tags out for a PC member; the chair gets them', CH, get(P1, '/alltags'), TAGS,
     control=(get(C, '/alltags'), TAGS), into=PENDING)

# ---- N032 hidden tags and tags on conflicted papers -------------------------------------------------------------
HID = papers(3) + [tag(C, 1, 'hid vis'), tag(C, 2, 'hid'), settings({'tag_hidden': 'hid'})]
test('N032', 'a hidden tag is left out of a PC member\'s GET /{p}/tags; the other tag is shown', HID, get(P1, '/1/tags'), TAGS)
test('N032', 'a PC member\'s search does not match a hidden tag (only the visible one)', HID, search(P1, '#hid OR #vis'), IDS)
test('N032', 'GET /alltags leaves hidden tags out for a PC member', HID, get(P1, '/alltags'), TAGS)
test('N032', 'paper.tags leaves hidden tags out for a PC member', HID, get(P1, '/1/paper'), ['paper.tags'])
test('N032', 'a PC member cannot add a hidden tag', HID, tag(P1, 3, 'hid'), TAGS)
CF = papers(3) + [tag(C, 1, 'vis'), tag(C, 2, 'cft'), assign([{'pid': 2, 'action': 'conflict', 'email': P3}]),
                  settings({'tag_visibility_conflict': True})]
test('N032', 'with tag_visibility_conflict on, a conflicted PC member reads the paper\'s tags', CF, get(P3, '/2/tags'), TAGS)
test('N032', 'with tag_visibility_conflict on, a conflicted PC member finds the paper by its tag', CF, search(P3, '#cft'), IDS)
test('N032', 'with tag_visibility_conflict on, GET /alltags includes tags of conflicted papers', CF, get(P3, '/alltags'), TAGS)
test('N032', 'a conflicted chair: with tag_visibility_conflict on the answer is ok and has no tags_conflicted',
     papers(3) + [tag(C, 2, 'cft other'), assign([{'pid': 2, 'action': 'conflict', 'email': C2}]),
                  settings({'tag_visibility_conflict': True})], get(C2, '/2/tags'), ['tags', 'tags_conflicted'])

# ---- N033 bulk tagging -----------------------------------------------------------------------------------------
BULK = papers(4, drafts=(4,))
PAPERS = ['papers[].pid', 'papers[].tags']
test('N033', 'POST /assigntags applies a stream of paper numbers and tags and returns the changed papers\' tags', BULK,
     assigntags(C, '1 discuss 2 discuss reject'), PAPERS)
test('N033', 'tags from /assigntags appear in GET /{p}/tags', BULK + [assigntags(C, '1 discuss 2 discuss reject')],
     get(P3, '/2/tags'), TAGS)
test('N033', 'tag#clear removes a tag; values and commas are accepted', BULK + [tag(C, 1, 'discuss')],
     assigntags(C, '1 discuss#clear 2 x#4,y'), PAPERS)
test('N033', 'a leading - removes a tag; a paper that does not change is not listed', BULK + [tag(C, 2, 'x y')],
     assigntags(C, '1 -x 2 -x'), PAPERS)
test('N033', 'a PC member naming a draft (which they cannot see) is refused', BULK, assigntags(P1, '1 pc1 4 pc4'), PAPERS)
test('N033', 'a PC member cannot set a read-only tag through /assigntags', BULK, assigntags(P1, '3 accept'), PAPERS)
test('N033', 'an author cannot use /assigntags', BULK, assigntags(A1, '1 auth'), PAPERS)
test('N033', 'a private tag from /assigntags belongs to the caller', BULK, assigntags(P1, '1 ~priv'), PAPERS)
test('N033', 'POST /paper with reset_tags removes the existing tags before adding', BULK + [tag(C, 1, 'old1 old2')],
     dict(**{'as': C}, method='POST', path='/paper', query={'p': '1'}, json={'reset_tags': True, 'add_tags': ['new']}),
     ['paper.tags'])

# ---- N034 ordered tags ----------------------------------------------------------------------------------------
ORD = papers(4)
def nt(pids, tg, act='nexttag'):
    return assign([{'pid': p, 'action': act, 'tag': tg} for p in pids])
test('N034', 'nexttag puts papers into a tag order in the order given', ORD + [nt([3, 1], 'agenda')],
     search(C, 'order:agenda'), IDS)
test('N034', 'a later nexttag continues after the existing order', ORD + [nt([3, 1], 'agenda'), nt([2], 'agenda')],
     search(C, 'order:agenda'), IDS)
test('N034', 'seqnexttag gives the next consecutive values after the largest existing one',
     ORD + [tag(C, 4, 'seq#10'), nt([1, 2], 'seq', 'seqnexttag')], get(C, '/2/tags'), TAGS)
test('N034', 'tag/add_order follows the search order (here sorted by decreasing number)',
     ORD + [action(C, 'tag/add_order', '1-3', tag='ord', sort='-id')], search(C, 'order:ord'), IDS)
test('N034', 'tag/add_order with gapless gives values 1, 2, 3, ...', ORD, action(C, 'tag/add_order', '1-4', tag='ord', gapless='1'),
     ASSIGNED)
test('N034', 'tag/define_order removes the tag from papers outside the search',
     ORD + [tag(C, 2, 'ord'), tag(C, 4, 'ord'), action(C, 'tag/define_order', '1 3', tag='ord', sort='-id')],
     search(C, 'order:ord'), IDS)
test('N034', 'tag/define_order with gapless reports the clearing and the new values', ORD + [tag(C, 4, 'g#7')],
     action(C, 'tag/define_order', '1-2', tag='g', gapless='1'), ASSIGNED)
test('N034', 'tag/define_order with random puts every paper of the search in the order exactly once',
     ORD + [action(C, 'tag/define_order', '1-4', tag='rnd', random='1')], search(C, 'order:rnd'), [],
     group='invariant', asserts=[{'field': 'ids', 'op': 'len_eq', 'value': 4}, {'field': 'ids', 'op': 'all_in', 'value': [1, 2, 3, 4]},
                                 {'field': 'ids', 'op': 'unique'}])
test('N034', 'a PC member can build a private order with tag/add_order',
     ORD + [action(P1, 'tag/add_order', '1 2', tag='~mine', sort='-id')], search(P1, 'order:~mine'), IDS)

# ---- N035 copy, rename and clear tags -------------------------------------------------------------------------
CP = papers(4, drafts=(4,)) + [tag(C, 1, 'hot#2'), tag(C, 2, 'hot'), tag(C, 3, 'warm#7')]
test('N035', 'copytag on all papers adds the new tag wherever the old one is',
     CP + [assign([{'pid': 'all', 'action': 'copytag', 'tag': 'hot', 'new_tag': 'cool'}])], search(C, '#cool'), IDS)
test('N035', 'copytag keeps the old tag and copies its value',
     CP + [assign([{'pid': 'all', 'action': 'copytag', 'tag': 'hot', 'new_tag': 'cool'}])], get(C, '/1/tags'), TAGS)
test('N035', 'movetag renames: GET /alltags lists the new name and no longer the old one',
     CP + [assign([{'pid': 'all', 'action': 'movetag', 'tag': 'hot', 'new_tag': 'warm'}])], get(C, '/alltags'), TAGS)
test('N035', 'cleartag removes the tag from the named paper only',
     CP + [assign([{'pid': 2, 'action': 'cleartag', 'tag': 'hot'}])], search(C, '#hot'), IDS)
test('N035', 'checktag passes when the tag has the given value', CP,
     assign([{'pid': 1, 'action': 'checktag', 'tag': 'hot', 'tag_value': 2}]), ASSIGNED)
test('N035', 'a failing checktag refuses the whole request', CP,
     assign([{'pid': 'all', 'action': 'cleartag', 'tag': 'hot'}, {'pid': 1, 'action': 'checktag', 'tag': 'hot', 'tag_value': 5}]),
     ASSIGNED)
test('N035', 'copytag with tag_value "sum" adds the old value to an existing value of the new tag',
     CP + [tag(C, 1, 'b#5'), assign([{'pid': 'all', 'action': 'copytag', 'tag': 'hot', 'new_tag': 'b', 'tag_value': 'sum'}])],
     get(C, '/1/tags'), TAGS)
test('N035', 'a PC member\'s copytag onto a read-only tag is refused', CP,
     assign([{'pid': 1, 'action': 'copytag', 'tag': 'hot', 'new_tag': 'accept'}], who=P1), ASSIGNED)
test('N035', 'a PC member can copy their private tag to a shared tag',
     CP + [tag(P1, 1, '~mine'), assign([{'pid': 1, 'action': 'copytag', 'tag': '~mine', 'new_tag': 'shared'}], who=P1)],
     get(C, '/1/tags'), TAGS)

# ---- N036 tag annotations -------------------------------------------------------------------------------------
AN = papers(4) + [tag(C, 1, 'agenda#1'), tag(C, 2, 'agenda#5'), tag(C, 3, 'agenda#10')]
TWO = [{'annoid': 'n1', 'tagval': 0, 'legend': 'Morning'}, {'annoid': 'n2', 'tagval': 5, 'legend': 'Afternoon'}]
ANNO = ['tag', 'editable', 'anno[].tag', 'anno[].tagval', 'anno[].legend', 'anno[].blank']
test('N036', 'a tag without annotations has an empty list; the chair may edit it', AN, get(C, '/taganno', tag='agenda'), ANNO)
test('N036', 'POST /taganno creates annotations from new ids and returns them in tag-value order', AN, taganno(C, 'agenda', TWO), ANNO)
test('N036', 'an order: search reports the annotations as groups with their legends', AN + [taganno(C, 'agenda', TWO)],
     search(C, 'order:agenda'), IDS + ['groups[].pos', 'groups[].tagval', 'groups[].legend'])
test('N036', 'a PC member reads the annotations the chair made', AN + [taganno(C, 'agenda', TWO)],
     get(P1, '/taganno', tag='agenda'), ANNO)
test('N036', 'an existing annotation can be renamed and another deleted (annotation ids count 1, 2, ... per tag)',
     AN + [taganno(C, 'agenda', TWO)], taganno(C, 'agenda', [{'annoid': 1, 'legend': 'Early'}, {'annoid': 2, 'delete': True}]), ANNO)
test('N036', 'an annotation without a legend is a blank divider', AN, taganno(C, 'agenda', [{'annoid': 'n1', 'tagval': 8}]), ANNO)
test('N036', 'an author cannot read tag annotations', AN, get(A1, '/taganno', tag='agenda'), ANNO)
test('N036', 'a PC member cannot change the annotations of a read-only tag; they read it as not editable',
     AN + [settings({'tag_readonly': 'agenda'})], taganno(P1, 'agenda', TWO), ANNO,
     control=(get(P1, '/taganno', tag='agenda'), ['editable']))
test('N036', 'annotations of a private tag belong to its owner (tag reported with the owner number)', AN,
     taganno(P1, '~mine', [{'annoid': 'n1', 'tagval': 3, 'legend': 'Mine'}]), ANNO)

# ---- N037 tag colors ----------------------------------------------------------------------------------------
ST = papers(3) + [tag(C, 1, 'red'), tag(C, 2, 'hot')]
COL = ['tags', 'color_classes']
RED_HOT = settings({'tag_style': [{'id': 'red', 'style': 'red', 'tags': 'hot'}]})
test('N037', 'with tag_style red for hot, a PC member\'s GET /{p}/tags reports the red style classes', ST + [RED_HOT],
     get(P1, '/2/tags'), COL)
test('N037', 'tag_style tags accept wildcards (cool* colours coolness)',
     ST + [settings({'tag_style': [{'id': 'blue', 'style': 'blue', 'tags': 'cool*'}]}), tag(C, 3, 'coolness')], get(C, '/3/tags'), COL)
test('N037', 'a tag in two style lists gets both styles',
     ST + [settings({'tag_style': [{'id': 'red', 'style': 'red', 'tags': 'hot'}, {'id': 'bold', 'style': 'bold', 'tags': 'hot'}]})],
     get(C, '/2/tags'), COL)
test('N037', 'an extended rgb- style is accepted and combined with the colour of the tag named red',
     ST + [settings({'tag_style': [{'id': 'pink', 'style': 'rgb-ff3ac6', 'tags': 'shock'}]}), tag(C, 1, 'shock')],
     get(C, '/1/tags'), COL)
test('N037', 'style:red finds papers whose tags imply red (the tag named red and a tag styled red)', ST + [RED_HOT],
     search(C, 'style:red'), IDS)
test('N037', 'without tag_style, style:red finds only the paper tagged red', ST, search(C, 'style:red'), IDS)
test('N037', 'a private tag is not allowed in tag_style', ST,
     settings({'tag_style': [{'id': 'green', 'style': 'green', 'tags': '~priv'}]}), ['valid'])
test('N037', 'an unknown style is refused', ST, settings({'tag_style': [{'id': 'x', 'style': 'nonsuch', 'tags': 'zz'}]}), ['valid'])

# ---- N038 allotment voting ----------------------------------------------------------------------------------
V = papers(3) + [settings({'tag_vote_allotment': 'vote#10'})]
V2 = V + [tag(P1, 1, '~vote#3'), tag(P2, 1, '~vote#2')]
test('N038', 'the public vote tag is the sum of the members\' votes (seen by another PC member)', V2, get(P3, '/1/tags'), TAGS)
test('N038', 'a voter sees their own vote and the total', V2, get(P1, '/1/tags'), TAGS)
test('N038', 'a vote beyond the allotment is refused', V + [tag(P1, 1, '~vote#3')], tag(P1, 2, '~vote#8'), TAGS)
test('N038', 'a PC member cannot set the total directly; the request leaves it unchanged', V + [tag(P1, 1, '~vote#3')],
     tag(P1, 1, 'vote#4'), TAGS)
test('N038', 'GET /{p}/tagmessages reports the voter\'s remaining allotment as a message', V + [tag(P1, 1, '~vote#3')],
     get(P1, '/1/tagmessages'), ['pid', 'message_list[].status'])
test('N038', 'GET /alltags lists the vote tag as read-only to a PC member', V + [tag(P1, 1, '~vote#3')],
     get(P1, '/alltags'), ['tags', 'readonly_tagmap'])
test('N038', 'removing one\'s vote lowers the total', V2 + [settags(P1, 1, {'remove_tags': '~vote'})], get(P3, '/1/tags'), TAGS)
test('N038', 'rorder: lists papers by decreasing vote total',
     V + [tag(P1, 1, '~vote#2'), tag(P1, 2, '~vote#5'), tag(P2, 3, '~vote#1')], search(C, 'rorder:vote'), IDS)

# ---- N039 approval voting and vote reports -------------------------------------------------------------------
AP = papers(3) + [settings({'tag_vote_approval': 'approve'})]
AP2 = AP + [tag(P1, 1, '~approve'), tag(P2, 1, '~approve#5')]
test('N039', 'the approval tag counts the approvers, whatever value each gives', AP2, get(P3, '/1/tags'), TAGS)
test('N039', 'an approver sees their own approval and the count', AP2, get(P1, '/1/tags'), TAGS)
test('N039', 'a PC member cannot set the approval count directly', AP + [tag(P1, 1, '~approve')], tag(P1, 1, 'approve#5'), TAGS)
test('N039', 'rorder: lists papers by decreasing approval count', AP2 + [tag(P3, 2, '~approve')], search(C, 'rorder:approve'), IDS)
test('N039', 'the vote report of a tag that is not a voting tag is empty', papers(3) + [tag(P1, 1, '~foo')],
     get(C, '/1/votereport', tag='foo'), ['vote_report'])
test('N039', 'a PC member may not read the report of a tag that is not a voting tag', papers(3) + [tag(P1, 1, '~foo')],
     get(P1, '/1/votereport', tag='foo'), ['vote_report'])
test('N039', 'an author may not read a vote report', papers(3), get(A1, '/1/votereport', tag='approve'), ['vote_report'])
test('N039', 'GET /{p}/votereport without a tag is refused', papers(3), get(C, '/1/votereport'), ['vote_report'])
test('N039', 'a conflicted PC member may not read the vote report; another PC member may',
     AP2 + [assign([{'pid': 1, 'action': 'conflict', 'email': P3}])], get(P3, '/1/votereport', tag='approve'), ['vote_report'],
     control=(get(P4, '/1/votereport', tag='approve'), []))
# a non-empty report is HTML: only a substring test of the voters' names could check it -> pending
test('N039', 'the approval vote report names both approvers (PC member reading)', AP2, get(P4, '/1/votereport', tag='approve'), [],
     group='invariant', asserts=[{'field': 'vote_report', 'op': 'str_contains', 'value': 'Deborah Estrin'},
                                 {'field': 'vote_report', 'op': 'str_contains', 'value': 'George Varghese'}], into=PENDING)
test('N039', 'an allotment vote report gives each voter\'s count',
     papers(3) + [settings({'tag_vote_allotment': 'vote#10'}), tag(P1, 1, '~vote#3'), tag(P2, 1, '~vote#2')],
     get(C, '/1/votereport', tag='vote'), [], group='invariant',
     asserts=[{'field': 'vote_report', 'op': 'str_contains', 'value': 'Deborah Estrin'},
              {'field': 'vote_report', 'op': 'str_contains', 'value': '(3)'},
              {'field': 'vote_report', 'op': 'str_contains', 'value': '(2)'}], into=PENDING)

# ---- N040 ranking tags ----------------------------------------------------------------------------------
RK = papers(4) + [settings({'tag_rank': 'rank'}),
                  tag(P1, 1, '~rank#1'), tag(P1, 2, '~rank#2'), tag(P1, 3, '~rank#3'),
                  tag(P2, 1, '~rank#1'), tag(P2, 3, '~rank#2'), tag(P2, 2, '~rank#3'),
                  tag(P3, 3, '~rank#1'), tag(P3, 1, '~rank#2')]
RK0 = RK[:5] + RK[6:]                               # the same rankings without the tag_rank setting
def crank(**kw):
    return action(C, 'tag/calculate_rank', 'all', **kw)
test('N040', 'tag/calculate_rank (Schulze, gapless) turns members\' ~rank rankings into global values 1, 2, ...; ties share a '
     'value; unranked papers get 999', RK0, crank(tag='grank', source_tag='rank', gapless='1'), ASSIGNED)
test('N040', 'the calculated tag orders the papers by the combined preference', RK + [crank(tag='grank', source_tag='rank')],
     search(C, 'order:grank'), IDS)
test('N040', 'rank_method irv gives its own order', RK + [crank(tag='girv', source_tag='rank', rank_method='irv')],
     search(C, 'order:girv'), IDS)
test('N040', 'rank_method range gives score-like values', RK0, crank(tag='grange', source_tag='rank', rank_method='range'), ASSIGNED)
test('N040', 'rank_method randomwalk gives its own order', RK + [crank(tag='gwalk', source_tag='rank', rank_method='randomwalk')],
     search(C, 'order:gwalk'), IDS)
test('N040', 'a PC member cannot use tag/calculate_rank', RK0, action(P1, 'tag/calculate_rank', 'all', tag='pcr', source_tag='rank'),
     ['valid'])
test('N040', 'with tag_rank "rank", a PC member cannot set the global rank tag', RK, tag(P1, 1, 'rank#4'), TAGS)
test('N040', 'with tag_rank "rank", GET /alltags marks rank read-only for a PC member', RK + [crank(tag='rank', source_tag='rank')],
     get(P1, '/alltags'), ['tags', 'readonly_tagmap'])
test('N040', 'calculating the rank tag itself without source_tag uses the members\' ~rank', RK + [crank(tag='rank')],
     search(C, 'order:rank'), IDS)

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
(HERE / 'pending').mkdir(exist_ok=True)
json.dump(PENDING, open(HERE / 'pending' / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
print(f'{len(PENDING)} pending:', count(PENDING))
