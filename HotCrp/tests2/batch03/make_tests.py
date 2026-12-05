"""Batch 3 tests (N021-N030: search language and search actions), written in-session by an LLM as data, recorded
from the HotCRP reference.

Same format as batches 1 and 2 (../batch02/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. N024 tests link through scope values of `t` (fragment key `scopes`), N029/N030 tests through the
search-action names sent to /searchaction (fragment key `actions`), as credited by runner2 machinery v5.
Multi-paper get/json answers are JSON arrays, which runner2 wraps as {"_list": [...]}.
Run: python3 HotCrp/tests2/batch03/make_tests.py
"""
import json
from pathlib import Path

C = 'chair@_.com'                                   # chair
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4 = 'jon@cs.ucl.ac.uk'                             # PC member
A1, A2, A3 = 'kohler@seas.harvard.edu', 'van@ee.lbl.gov', 'randy@cs.berkeley.edu'               # no PC role
DEADLINE = '2030-01-01 00:00'


# ---- set-up building blocks (as in batches 1 and 2) ----------------------------------------------
def settings(body, who=C):
    return dict(**{'as': who}, method='POST', path='/settings', json=body)

def open_submissions(**extra):
    body = {'submission_open': True, 'submission_done': DEADLINE, 'sf': [{'id': 'submission', 'required': 'no'}]}
    body.update(extra)
    return settings(body)

def open_reviews():
    return settings({'review_open': True, 'review_self_assign': True})

def paper(author, title, abstract='An abstract.', var=None, submitted=True, authors=None, extra=None):
    body = {'title': title, 'abstract': abstract, 'authors': [{'email': a} for a in (authors or [author])],
            'submitted': submitted}
    body.update(extra or {})
    s = dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'}, json=body)
    if var:
        s['save'] = {var: 'pid'}
    return s

def review(pc, p, ove, rexp=2, submitted=True, **text):
    return dict(**{'as': pc}, method='POST', path='/review', query={'p': str(p)},
                json=dict(OveMer=ove, RevExp=rexp, submitted=submitted, **text))

def tag(who, p, add):
    return dict(**{'as': who}, method='POST', path=f'/{p}/tags', form={'add_tags': add})

def assign(rows):
    return dict(**{'as': C}, method='POST', path='/assign', json=rows)

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def search(who, q, **extra):
    return get(who, '/search', q=q, **extra)

def action(who, act, q, method='POST', **extra):
    """a search action; POST sends form fields, GET a query string"""
    params = dict(action=act, q=q, **extra)
    if method == 'POST':
        return dict(**{'as': who}, method='POST', path='/searchaction', form=params)
    return get(who, '/searchaction', **params)


T = []
def test(feature, purpose, steps, check, compare, control=None):
    """control = (request, fields): the same question asked by a user who IS allowed (for "cannot see" tests)."""
    allt = T
    t = dict(id=f'{feature}-{sum(t["feature"] == feature for t in allt) + 1:02d}', feature=feature,
             purpose=purpose, steps=steps, check=check, compare=compare)
    if control:
        t['control'] = dict(request=control[0], compare=control[1])
    T.append(t)


IDS = ['ids']

# ---- shared paper set for N021 / N022 ------------------------------------------------------------------
# 1 "Scalable timers" (Kohler), 2 "Reliable multicast" (Jacobson), 3 "Timer wheels draft" (Kohler, a draft),
# 4 "Kernel timers and multicast" (Katz, Kohler, Jacobson and two more: five authors)
WORDS = [open_submissions(),
         paper(A1, 'Scalable timers', 'We study very new timer wheels for kernels.'),
         paper(A2, 'Reliable multicast', 'A new protocol for timers. Mentions 802 networks.'),
         paper(A1, 'Timer wheels draft', 'Very old ideas.', submitted=False),
         paper(A3, 'Kernel timers and multicast', 'Something novel.',
               authors=[A3, A1, A2, 'fourth@example.org', 'fifth@example.org'])]

# ---- N021 search operators ---------------------------------------------------------------------------------
# The operators themselves carry no `word:` prefix, so these tests name the fields plain words are matched in
# (`qt`, introduced here) or ask for warnings about paper numbers (`warn_missing`).
test('N021', 'OR: either word in the title (qt=ti)', WORDS, search(C, 'timers OR wheels', qt='ti'), IDS)
test('N021', 'a leading - excludes papers with the word (qt=ti)', WORDS, search(C, 'timers -wheels', qt='ti'), IDS)
test('N021', 'parentheses group an OR; NOT excludes (qt=ab: abstracts only)', WORDS,
     search(C, '(timers OR protocol) NOT multicast', qt='ab'), IDS)
test('N021', 'a quoted phrase matches the words together and in order (qt=ti)', WORDS,
     search(C, '"timer wheels"', qt='ti'), IDS)
test('N021', 'a trailing * matches words that start with the text (qt=ti)', WORDS, search(C, 'tim*', qt='ti'), IDS)
test('N021', '*text* matches words that contain the text (qt=ab)', WORDS, search(C, '*erne*', qt='ab'), IDS)
test('N021', 'a paper-number range combined with a word keeps only numbered papers with the word (qt=ti)', WORDS,
     search(C, '1-3 timers', qt='ti'), IDS)
test('N021', 'with qt=au a PC member\'s OR search over author names matches nothing; the chair finds the papers', WORDS,
     search(P1, 'kohler OR wheels', qt='au'), IDS, control=(search(C, 'kohler OR wheels', qt='au'), IDS))
test('N021', 'warn_missing: a paper number that does not exist gives a warning; the existing one is found', WORDS,
     search(C, '#1 #9', warn_missing='1'), IDS + ['message_list[].status'])

# ---- N022 title, abstract and author-list keywords ---------------------------------------------------------
test('N022', 'ab: with a quoted phrase matches only abstracts containing the phrase', WORDS,
     search(C, 'ab:"timer wheels"'), IDS)
test('N022', 'ab: matches a whole word of the abstract', WORDS, search(C, 'ab:new'), IDS)
test('N022', 'ab: and ti: combine: both must match', WORDS, search(C, 'ab:timers ti:multicast'), IDS)
test('N022', 'abstract: is a synonym of ab:', WORDS, search(C, 'abstract:novel'), IDS)
test('N022', 'ab: accepts a trailing wildcard', WORDS, search(C, 'ab:kern*'), IDS)
test('N022', 'a negated ab: excludes papers whose abstract has the word', WORDS, search(C, '-ab:new'), IDS)
test('N022', 'a PC member does not find a draft by its abstract; the chair does', WORDS, search(P1, 'ab:ideas'), IDS,
     control=(search(C, 'ab:ideas'), IDS))
test('N022', 'an author-count term (au:>2) matches nothing for a PC member, who cannot see authors; the chair finds '
     'the five-author paper', WORDS, search(P1, 'au:>2 OR ab:"timer wheels"'), IDS,
     control=(search(C, 'au:>2 OR ab:"timer wheels"'), IDS))
test('N022', 'an author searching their own papers with ab: finds only their own', WORDS,
     search(A1, 'ab:new', t='a'), IDS)

# ---- N023 tag search extensions ----------------------------------------------------------------------------
TAGS = [open_submissions(), paper(A1, 'Alpha paper'), paper(A1, 'Beta paper'), paper(A1, 'Gamma paper'),
        paper(A1, 'Delta paper'), tag(C, 1, 'rank#2 discuss'), tag(C, 2, 'rank#1 discussion'), tag(C, 3, 'rank#5 disc'),
        tag(C, 4, 'other'), tag(P1, 4, '~mine')]
test('N023', 'order: lists the tagged papers by increasing tag value', TAGS, search(C, 'order:rank'), IDS)
test('N023', 'rorder: lists the tagged papers by decreasing tag value', TAGS, search(C, 'rorder:rank'), IDS)
test('N023', 'tag: with a trailing * matches every tag that starts with the text', TAGS, search(C, 'tag:disc*'), IDS)
test('N023', 'a negated tag: term finds the papers without the tag', TAGS, search(C, '-tag:discuss'), IDS)
test('N023', 'tag:NAME>V compares the tag value', TAGS, search(C, 'tag:rank>1'), IDS)
test('N023', 'tag:NAME=V matches one tag value', TAGS, search(C, 'tag:rank=2'), IDS)
test('N023', 'order: within a paper-number range', TAGS, search(C, 'order:rank 1-2'), IDS)
test('N023', 'another PC member\'s private tag is not found; its owner finds it', TAGS, search(P2, 'tag:~mine'), IDS,
     control=(search(P1, 'tag:~mine'), IDS))
test('N023', 'an author cannot search by tag on their own papers; the chair can', TAGS, search(A1, 'tag:rank', t='a'), IDS,
     control=(search(C, 'tag:rank'), IDS))

# ---- shared review set for N024 / N025 ----------------------------------------------------------------------
# papers 1-4 submitted by Kohler, 5 a draft by Jacobson.
# assignments: 1 primary Varghese + secondary Estrin, 2 primary Varghese, 3 primary Estrin.
# reviews: Varghese on 1 complete; Estrin on 1 complete, on 3 a draft; Diot on 4 complete (self-assigned).
REVS = [open_submissions(), open_reviews(), paper(A1, 'Alpha paper'), paper(A1, 'Beta paper'), paper(A1, 'Gamma paper'),
        paper(A1, 'Delta paper'), paper(A2, 'Epsilon draft', submitted=False),
        assign([{'pid': 1, 'action': 'primary', 'email': P2}, {'pid': 2, 'action': 'primary', 'email': P2},
                {'pid': 1, 'action': 'secondary', 'email': P1}, {'pid': 3, 'action': 'primary', 'email': P1}]),
        review(P2, 1, 4), review(P1, 1, 2), review(P1, 3, 5, submitted=False), review(P3, 4, 3)]

# ---- N024 search collections ----------------------------------
test('N024', 't=r: a PC member\'s papers with a review assigned to or written by them', REVS, search(P2, '', t='r'), IDS)
test('N024', 't=rout: only the papers whose review by the caller is not complete', REVS, search(P2, '', t='rout'), IDS)
test('N024', 't=rout counts a draft review as outstanding', REVS, search(P1, '', t='rout'), IDS)
test('N024', 't=r includes a self-assigned complete review; t=rout is then empty', REVS, search(P3, '', t='rout'), IDS,
     control=(search(P3, '', t='r'), IDS))
test('N024', 't=alladmin: the chair gets the submitted papers they administer, without drafts', REVS,
     search(C, '', t='alladmin'), IDS)
test('N024', 't=alladmin is empty for a PC member who administers nothing; the chair gets the papers', REVS,
     search(P1, '', t='alladmin'), IDS, control=(search(C, '', t='alladmin'), IDS))
test('N024', 'the chair, who reviews nothing, gets an empty t=r', REVS, search(C, '', t='r'), IDS)
test('N024', 'GET /papers takes the same scope: t=rout lists the outstanding paper objects', REVS,
     get(P2, '/papers', q='all', t='rout'), ['papers[].pid'])

# ---- N025 review assignment search ------------------------------------------------------------------------
test('N025', 'pri:NAME finds the papers where that PC member has a primary review', REVS, search(C, 'pri:varghese'), IDS)
test('N025', 're:N finds papers with exactly N reviews (assigned or written)', REVS, search(C, 're:2'), IDS)
test('N025', 'cre:>=N counts completed reviews', REVS, search(C, 'cre:>=1'), IDS)
test('N025', 'ire:>0 finds papers with an incomplete review (assigned and empty, or draft)', REVS, search(C, 'ire:>0'), IDS)
test('N025', 'pre:>0 finds papers with a review in progress (started, not complete)', REVS, search(C, 'pre:>0'), IDS)
test('N025', 'sec:NAME finds the papers where that PC member has a secondary review', REVS, search(C, 'sec:estrin'), IDS)
test('N025', 're:me finds the caller\'s own reviews', REVS, search(P1, 're:me'), IDS)
test('N025', 'an author cannot find their papers by reviewer; the chair can', REVS, search(A1, 're:varghese', t='a'), IDS,
     control=(search(C, 're:varghese'), IDS))
test('N025', 'a PC member conflicted with a paper does not find it by its reviewer; the chair does',
     REVS + [assign([{'pid': 2, 'action': 'conflict', 'email': P3}])], search(P3, 'pri:varghese'), IDS,
     control=(search(C, 'pri:varghese'), IDS))

# ---- N026 review score search -----------------------------------------------------------------------------
# reviews: Varghese on 1 (OveMer 4, RevExp 2, summary "Great kernel work"); Estrin on 1 (OveMer 2, RevExp 3);
# Estrin on 3 a draft (OveMer 5); Diot on 4 (OveMer 3, RevExp 2, PC comment "weak evaluation")
SCORES = [open_submissions(), open_reviews(), paper(A1, 'Alpha paper'), paper(A1, 'Beta paper'),
          paper(A1, 'Gamma paper'), paper(A1, 'Delta paper'),
          review(P2, 1, 4, PapSum='Great kernel work'), review(P1, 1, 2, 3), review(P1, 3, 5, submitted=False),
          review(P3, 4, 3, ComPC='weak evaluation')]
test('N026', 'ovemer:>V finds papers with a complete review scoring above V', SCORES, search(C, 'ovemer:>3'), IDS)
test('N026', 'ovemer:N:V counts reviews: at least N reviews with the score', SCORES, search(C, 'ovemer:2:>=2'), IDS)
test('N026', 'with N=1, papers with one or more matching reviews match', SCORES, search(C, 'ovemer:1:>=2'), IDS)
test('N026', 'a draft review\'s score is not searched', SCORES, search(C, 'ovemer:5'), IDS)
test('N026', 'revexp: searches another score field', SCORES, search(C, 'revexp:3'), IDS)
test('N026', 'a text field of the review is searched by its name', SCORES, search(C, 'papsum:kernel'), IDS)
test('N026', 'a PC member without a review on the paper does not find it by score; the chair does', SCORES,
     search(P4, 'ovemer:>3'), IDS, control=(search(C, 'ovemer:>3'), IDS))
test('N026', 'a PC member finds only the scores they may see (their own reviewed paper)', SCORES,
     search(P3, 'ovemer:>=3'), IDS, control=(search(C, 'ovemer:>=3'), IDS))
test('N026', 'a PC-only comment is not searchable by a PC member who has not reviewed that paper; its reviewer finds it',
     SCORES, search(P2, 'compc:weak'), IDS, control=(search(P3, 'compc:weak'), IDS))

# ---- N027 sorting and grouping ---------------------------------------------------------------------------
# 1 "Zeta timers", 2 "Alpha multicast", 3 "Beta wheels", 4 "Gamma kernels" (a draft)
SORT = [open_submissions(), paper(A1, 'Zeta timers'), paper(A2, 'Alpha multicast'), paper(A1, 'Beta wheels'),
        paper(A3, 'Gamma kernels', submitted=False)]
GROUPS = IDS + ['groups[].pos', 'groups[].search']
test('N027', 'sort=title orders the results by title', SORT, search(C, 'all', sort='title'), IDS)
test('N027', 'sort=-title reverses the order', SORT, search(C, 'all', sort='-title'), IDS)
test('N027', 'the sort: keyword in the search string sorts too', SORT, search(C, 'sort:-id'), IDS)
test('N027', 'sort: combines with the rest of the search', SORT, search(C, '1-3 sort:title'), IDS)
test('N027', 'the sort parameter wins over a sort: keyword', SORT, search(C, 'sort:-title', sort='id'), IDS)
test('N027', 'THEN puts each part\'s papers after the previous part\'s, sorted within each part, and reports the groups',
     SORT, search(C, '1-2 THEN 3-4', sort='-id'), GROUPS)
test('N027', 'a paper matching two THEN parts is listed once, in the first part', SORT, search(C, '3 THEN 1-3', sort='-id'),
     GROUPS)
test('N027', 'sort=-status lists drafts before submitted papers', SORT, search(C, 'all', sort='-status'), IDS)
test('N027', 'an unknown sort key is ignored with a warning (the order stays by number)', SORT,
     search(C, 'all', sort='bogus'), IDS + ['message_list[].status'])

# ---- N028 search display fields --------------------------------------------------------------------------
# 1 "Zeta timers" (Kohler, tag hot, scores 4 and 2), 2 "Alpha multicast" (Jacobson), 3 "Beta wheels" (Kohler, draft)
DISP = [open_submissions(), open_reviews(), paper(A1, 'Zeta timers', 'Abs one.'), paper(A2, 'Alpha multicast', 'Abs two.'),
        paper(A1, 'Beta wheels', submitted=False), tag(C, 1, 'hot'), review(P2, 1, 4), review(P1, 1, 2)]
F = lambda who, f, q='1-3', **x: search(who, q, f=f, format='csv', **x)
test('N028', 'f=title returns the field definitions and each paper\'s title', DISP, F(C, 'title'),
     IDS + ['fields[].name', 'papers[].pid', 'papers[].title'])
test('N028', 'fields come in their fixed order, not the order requested', DISP, F(C, 'abstract title'),
     ['fields[].name', 'papers[].title', 'papers[].abstract'])
test('N028', 'f=status gives each paper\'s status as displayed', DISP, F(C, 'status'), ['fields[].name', 'papers[].status'])
test('N028', 'a PC member asking for authors of blind papers gets no authors field; the chair does', DISP,
     F(P3, 'title authors'), ['fields[].name', 'papers[].authors'],
     control=(F(C, 'title authors'), ['fields[].name', 'papers[].authors']))
test('N028', 'a PC member who has not reviewed gets no score values; the chair does', DISP, F(P3, 'OveMer'),
     ['papers[].OveMer'], control=(F(C, 'OveMer'), ['papers[].OveMer']))
test('N028', 'an author asking for tags gets no tags field; the chair does', DISP, F(A1, 'title tags', q='all', t='a'),
     ['fields[].name', 'papers[].tags'], control=(F(C, 'title tags'), ['fields[].name', 'papers[].tags']))
test('N028', 'f without format is refused', DISP, search(C, '1-3', f='title'), [])
test('N028', 'an unknown field gives no field definitions and a warning', DISP, F(C, 'bogus'),
     ['fields[].name', 'papers[].pid', 'message_list[].status'])
test('N028', 'GET /displayfields lists the display fields', [], get(C, '/displayfields'), ['fields[].name'])

# ---- N029 tag search actions ----------------
SA = [open_submissions(), paper(A1, 'Zeta timers'), paper(A2, 'Alpha multicast'), paper(A1, 'Beta wheels', submitted=False)]
ASSIGNED = ['valid', 'assignments[].pid', 'assignments[].action', 'assignments[].tag']
test('N029', 'tag/add tags every paper of the search', SA + [action(C, 'tag/add', '1-2', tag='hot')],
     search(C, '#hot'), IDS)
test('N029', 'tag/add reports the assignments it made', SA, action(C, 'tag/add', '1-2', tag='hot'), ASSIGNED)
test('N029', 'dry_run reports the assignments without making them', SA, action(C, 'tag/add', '1-2', tag='hot#3', dry_run='1'),
     ['dry_run'] + ASSIGNED)
test('N029', 'tag/add with a value sets that value', SA + [action(C, 'tag/add', '1', tag='hot#3')], get(C, '/1/tags'),
     ['tags'])
test('N029', 'tag/remove removes the tag from the papers of the search only',
     SA + [tag(C, 1, 'hot'), tag(C, 2, 'hot'), action(C, 'tag/remove', '1', tag='hot')], search(C, '#hot'), IDS)
test('N029', 'tag/define leaves the tag on exactly the papers of the search',
     SA + [tag(C, 1, 'def'), tag(C, 2, 'def'), action(C, 'tag/define', '2', tag='def')], search(C, '#def'), IDS)
test('N029', 'a PC member\'s tag/add covers only papers they can see (no drafts)',
     SA + [action(P1, 'tag/add', '1-3', tag='pctag')], search(C, '#pctag'), IDS)
test('N029', 'an author cannot use tag/add', SA, action(A1, 'tag/add', '1', tag='mine'), [])
test('N029', 'tag/add without a tag is refused', SA, action(C, 'tag/add', '1'), ['valid'])

# ---- N030 paper information downloads ---------------------------------------------------
DL = [open_submissions(), settings({'topic': ['Networking', 'Security']}),
      paper(A1, 'Zeta timers', 'Abs one.', extra={'topics': ['Security']}), paper(A2, 'Alpha multicast', 'Abs two.'),
      paper(A1, 'Beta wheels', submitted=False)]
RAW = ['_raw']
test('N030', 'get/csv lists the papers of the search as CSV', DL, action(C, 'get/csv', '1-3', 'GET'), RAW)
test('N030', 'a PC member\'s get/csv leaves out drafts', DL, action(P1, 'get/csv', '1-3', 'GET'), RAW)
test('N030', 'a PC member cannot download the authors of blind papers; the chair can', DL,
     action(P1, 'get/authors', '1-2', 'GET'), [], control=(action(C, 'get/authors', '1-2', 'GET'), RAW))
test('N030', 'get/topics lists the topics of each paper', DL, action(C, 'get/topics', '1-3', 'GET'), RAW)
test('N030', 'get/pcconf lists the PC conflicts', DL + [assign([{'pid': 2, 'action': 'conflict', 'email': P1}])],
     action(C, 'get/pcconf', '1-3', 'GET'), RAW)
JSONL = ['_list[].pid', '_list[].title', '_list[].status', '_list[].authors[].email', '_list[].topics']
test('N030', 'get/json returns a list of paper objects (with authors and topics, for the chair)', DL,
     action(C, 'get/json', '1-3', 'GET'), JSONL)
test('N030', 'get/jsontags adds the tags of each paper', DL + [tag(C, 1, 'hot')], action(C, 'get/jsontags', '1-2', 'GET'),
     ['_list[].pid', '_list[].tags'])
test('N030', 'PC members may not use get/json', DL, action(P1, 'get/json', '1', 'GET'), [])
test('N030', 'an author\'s get/authors covers their own papers', DL, action(A1, 'get/authors', 'all', 'GET', t='a'), RAW)

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
