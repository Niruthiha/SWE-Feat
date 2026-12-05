"""Batch 12 tests (N094-N099: named searches, formulas in search, named formulas, graph data, automatic tags,
discussion order), written in-session by an LLM as data, recorded from the HotCRP reference.

Same format as batches 1-11 (../batch10/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links (registered in features_batch.json):
  N094 through its operations GET/POST /namedsearch, their structured form keys named_search/<n>/<field>, the setting
       named_search and the keyword ss:;
  N095 through the keyword formula: and formula values of f and sort on GET /search (a value containing a parenthesis
       or an operator; plain display-field names stay N028's and plain sort names N027's);
  N096 through its operations GET/POST /namedformula and their form keys formula/<n>/<field>; searches that use a
       named formula link through the set-up (paired check: without the formula the name is unknown);
  N097 through its operation GET /graphdata (and its keys x, y, gtype, q1, q2);
  N098 through the setting automatic_tag (set-up, paired check; key-paired for the refused setting);
  N099 through the autoassigner name discussion_order (set-up, paired check; direct for refusals).

Formula values are exact arithmetic of the recorded review scores and are compared. The tag values chosen by the
discussion_order autoassigner and the order of points in graph data are arbitrary: those tests are invariant tests.
Formula IDs (formulas[].id), review ids in graph data ("1A") and display text (titles, labels, *_html) are never
compared. Named formulas are not edited or deleted by ID (an ID can only be used through a saved variable, and a
saved list cannot be indexed).

Run: python3 HotCrp/tests2/batch12/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs (C2 is not a sysadmin)
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper)
X1 = 'van@ee.lbl.gov'                               # no PC role, external reviewer (not used here)
X2 = 'randy@cs.berkeley.edu'                        # no PC role, no relation to the papers
DEADLINE = '2030-01-01 00:00'
POLLS = 30


# ---- set-up building blocks (as in batches 1-11) --------------------------------------------------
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

def search(who, q, **kw):
    return get(who, '/search', q=q, **kw)

def review(who, p, ove, exp, submitted=True):
    j = {'OveMer': ove, 'RevExp': exp}
    if submitted:
        j['submitted'] = True
    return dict(**{'as': who}, method='POST', path='/review', query={'p': str(p)}, json=j)

def structured(who, path, prefix, *rows, **kw):
    """POST /namedsearch | /namedformula with structured form keys <prefix>/<n>/<field>"""
    f = {}
    for i, r in enumerate(rows, 1):
        for k, v in r.items():
            f[f'{prefix}/{i}/{k}'] = v
    return dict(**{'as': who}, method='POST', path=path, form=f, **kw)

def ns(who, *rows, **kw):
    return structured(who, '/namedsearch', 'named_search', *rows, **kw)

def nf(who, *rows, **kw):
    return structured(who, '/namedformula', 'formula', *rows, **kw)

def graph(who, **q):
    return get(who, '/graphdata', **q)

def tags(who, p, **form):
    if form:
        return dict(**{'as': who}, method='POST', path=f'/{p}/tags', form=form)
    return get(who, f'/{p}/tags')

def autoassign(form, who=C, wait=True):
    """POST /autoassign, saving the job id, then POLLS polls of GET /job (the job is done long before the last one)"""
    s = dict(**{'as': who}, method='POST', path='/autoassign', form=form)
    if wait:
        s['save'] = {'job': 'job'}
    return [s] + ([get(C, '/job', job='${job}') for _ in range(POLLS)] if wait else [])

def disc(tag='disc', q='all', who=C, wait=True):
    return autoassign({'autoassigner': 'discussion_order', 'param': json.dumps([f'tag={tag}']), 'q': q}, who=who, wait=wait)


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

# ---- N094 named searches ---------------------------------------------------------------------------------------------------
# papers 1-3 by Kohler; papers 1 and 3 tagged #hot
NB = papers(3) + [assign([{'pid': 1, 'action': 'tag', 'tag': 'hot'}, {'pid': 3, 'action': 'tag', 'tag': 'hot'}])]
HOT = ns(C, {'id': 'new', 'name': 'hotones', 'search': '#hot', 'description': 'Hot papers'})
SF = ['searches[].name', 'searches[].q', 'searches[].description', 'searches[].editable']
test('N094', 'the chair saves a named search; the answer lists it with its search, description and editable', NB, HOT, SF)
test('N094', 'ss:NAME runs the saved search: the same papers as #hot (1 and 3)', NB + [HOT], search(C, 'ss:hotones'), ['ids'])
test('N094', 'a PC member lists the chair\'s search, without editable', NB + [HOT], get(P1, '/namedsearch'), SF)
test('N094', 'a PC member saves her own search; another PC member lists it and runs it with ss:',
     NB + [HOT, ns(P1, {'id': 'new', 'name': 'mine', 'search': '2'})], search(P2, 'ss:mine'), ['ids'],
     control=(get(P2, '/namedsearch'), SF))
test('N094', 'a PC member may not change the chair\'s search (200, ok false, field named_search/1/name); the search '
     'is unchanged', NB + [HOT], ns(P1, {'id': 'hotones', 'name': 'hotones', 'search': '2'}), [],
     control=(get(C, '/namedsearch'), ['searches[].name', 'searches[].q']))
test('N094', 'a second search with the same name is refused (field named_search/1/name)', NB + [HOT],
     ns(C, {'id': 'new', 'name': 'hotones', 'search': '3'}), [])
test('N094', 'a user without a PC role may not list named searches (403); a PC member may', NB + [HOT],
     get(A1, '/namedsearch'), [], control=(get(P1, '/namedsearch'), ['searches[].name']))
test('N094', 'the chair deletes one of two searches: only the other is listed',
     NB + [HOT, ns(C, {'id': 'new', 'name': 'keep', 'search': '2'}), ns(C, {'id': 'hotones', 'delete': '1'})],
     get(C, '/namedsearch'), ['searches[].name', 'searches[].q'])
test('N094', 'the chair retargets the search (name and new search string); ss: follows the new search',
     NB + [HOT, ns(C, {'id': 'hotones', 'name': 'hotones', 'search': '#hot or 2'})], search(C, 'ss:hotones'), ['ids'])
test('N094', 'a search saved through the named_search setting is listed by GET /namedsearch',
     NB + [settings({'named_search': [{'id': 'new', 'name': 'second', 'search': '2'}]})], get(P1, '/namedsearch'),
     ['searches[].name', 'searches[].q'])

# ---- N095 formulas in search -------------------------------------------------------------------------------------------------
# paper 1: OveMer 4 (Estrin, RevExp 2) and 2 (Varghese, RevExp 3); paper 2: OveMer 5 (Estrin, RevExp 4); paper 3: no review
FB = papers(3) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 1, 'action': 'primary', 'email': P2},
                          {'pid': 2, 'action': 'primary', 'email': P1}]),
                  review(P1, 1, 4, 2), review(P2, 1, 2, 3), review(P1, 2, 5, 4)]
def fsearch(who, f, q='1-3', **kw):
    return search(who, q, f=f, format='csv', **kw)
AV = 'papers[].formula:avg(OveMer)'
test('N095', 'f=avg(OveMer): a field named formula:avg(OveMer); 3.00 for paper 1, 5.00 for paper 2, no value for paper 3',
     FB, fsearch(C, 'avg(OveMer)'), ['fields[].name', AV])
test('N095', 'max, min, count and sum of OveMer', FB, fsearch(C, 'max(OveMer) min(OveMer) count(OveMer) sum(OveMer)'),
     ['fields[].name', 'papers[].formula:max(OveMer)', 'papers[].formula:min(OveMer)', 'papers[].formula:count(OveMer)',
      'papers[].formula:sum(OveMer)'])
test('N095', 'arithmetic on an aggregate: (avg(OveMer)*2+1) gives 7 and 11', FB, fsearch(C, '(avg(OveMer)*2+1)'),
     ['fields[].name', 'papers[].formula:(avg(OveMer)*2+1)'])
test('N095', 'an aggregate of a per-review product: sum(OveMer*RevExp) gives 14 and 20', FB, fsearch(C, 'sum(OveMer*RevExp)'),
     ['papers[].formula:sum(OveMer*RevExp)'])
test('N095', 'formula:avg(OveMer)>3 selects paper 2; >=3 selects papers 1 and 2', FB, search(C, 'formula:avg(OveMer)>3'),
     ['ids'], control=(search(C, 'formula:avg(OveMer)>=3'), ['ids']))
test('N095', 'sort=-avg(OveMer) puts paper 2 (5.00) before paper 1 (3.00)', FB, search(C, '1 2', sort='-avg(OveMer)'),
     ['ids'], control=(search(C, '1 2', sort='avg(OveMer)'), ['ids']))
test('N095', 'a PC member who may not read the reviews gets the field without values; the chair gets values', FB,
     fsearch(P3, 'avg(OveMer)'), ['fields[].name', AV], control=(fsearch(C, 'avg(OveMer)'), [AV]))
test('N095', 'Varghese (reviewed paper 1 only) gets the value for paper 1 only', FB, fsearch(P2, 'avg(OveMer)'), [AV])
test('N095', 'a formula with a syntax error gives no fields and an error message (status 2), with ok true', FB,
     fsearch(C, 'avg(OveMer'), ['fields', 'papers', 'message_list[].status'])

# ---- N096 named formulas -------------------------------------------------------------------------------------------------------
MEAN = nf(C, {'id': 'new', 'name': 'meanov', 'expression': 'avg(OveMer)'})
FF = ['formulas[].name', 'formulas[].expression', 'formulas[].editable']
test('N096', 'the chair saves a named formula; the answer lists name, expression and editable', FB, MEAN, FF)
test('N096', 'a PC member lists the chair\'s formula, without editable', FB + [MEAN], get(P1, '/namedformula'), FF)
test('N096', 'formula:meanov>3 uses the named formula: paper 2', FB + [MEAN], search(C, 'formula:meanov>3'), ['ids'])
test('N096', 'sort=-meanov sorts by the named formula: paper 2 before paper 1', FB + [MEAN], search(C, '1 2', sort='-meanov'),
     ['ids'])
test('N096', 'a named formula inside a formula expression: meanov*2 gives 6 and 10', FB + [MEAN], fsearch(C, 'meanov*2'),
     ['papers[].formula:meanov*2'])
test('N096', 'a second formula with the same name is refused (200, ok false, field formula/1/name)', FB + [MEAN],
     nf(C, {'id': 'new', 'name': 'meanov', 'expression': 'max(OveMer)'}), [])
test('N096', 'an expression with a syntax error is refused (field formula/1/expression)', FB,
     nf(C, {'id': 'new', 'name': 'broken', 'expression': 'avg(OveMer'}), [])
test('N096', 'a user without a PC role may not create named formulas (field formula/1); a PC member may', FB,
     nf(A1, {'id': 'new', 'name': 'authorf', 'expression': '1'}), [],
     control=(nf(P1, {'id': 'new', 'name': 'pcf', 'expression': 'max(OveMer)'}), FF))
test('N096', 'a user without a PC role can still list the named formulas', FB + [MEAN], get(X2, '/namedformula'),
     ['formulas[].name', 'formulas[].expression'])

# ---- N097 graph data -------------------------------------------------------------------------------------------------------------
test('N097', 'gtype=cdf of OveMer over all papers: gtype cdf, data_format cdf', FB, graph(C, x='OveMer', gtype='cdf', q='all'),
     ['gtype', 'data_format'])
test('N097', 'the CDF data holds one series with the three OveMer scores (4, 2, 5 in some order)', FB,
     graph(C, x='OveMer', gtype='cdf', q='all'), [], group='invariant',
     asserts=[A('data', 'len_eq', 1), A('data[].d', 'sum_eq', 11), A('data[].d', 'all_in', [2, 4, 5]),
              A('data[].d', 'contains', 2)])
test('N097', 'x and y without gtype: a scatter plot of reviews (data_format style_xyi, id_format rid)', FB,
     graph(C, x='OveMer', y='RevExp', q='all'), ['gtype', 'data_format', 'id_format'])
test('N097', 'the graph type can lead y (y=count): a bar chart (data_format xyis)', FB,
     graph(C, x='OveMer', y='count', q='all'), ['gtype', 'data_format', 'id_format'])
test('N097', 'gtype and an inferred y type disagree: gtype wins (bar) and the answer warns on gtype and y', FB,
     graph(C, x='OveMer', y='cdf', gtype='bar', q='all'), ['gtype', 'message_list[].field'])
test('N097', 'without x the request is refused (400, field x)', FB, graph(C, gtype='cdf', q='all'), [])
test('N097', 'a user without a PC role is refused (403); the chair gets the graph', FB,
     graph(A1, x='OveMer', gtype='cdf', q='all'), [], control=(graph(C, x='OveMer', gtype='cdf', q='all'), ['gtype']))
test('N097', 'a PC member who may not read any review gets an empty CDF', FB, graph(P3, x='OveMer', gtype='cdf', q='all'),
     [], group='invariant', asserts=[A('gtype', 'eq', 'cdf'), A('data', 'len_eq', 0)])
test('N097', 'two numbered searches q1, q2 give two series, labelled by their searches', FB,
     graph(C, x='OveMer', gtype='cdf', q1='1', q2='2'), [], group='invariant',
     asserts=[A('data', 'len_eq', 2), A('data[].label', 'eq', ['1', '2']), A('data[].d', 'sum_eq', 11)])
test('N097', 'a per-paper scatter of pid against pid*2: three points per paper, id_format pid', FB,
     graph(C, x='pid', y='pid*2', q='all'), [], group='invariant',
     asserts=[A('id_format', 'eq', 'pid'), A('data.none', 'len_eq', 3), A('data.none', 'sum_eq', 24)])
test('N097', 'an unknown graph type is refused (200, ok false, fields gtype and y)', FB,
     graph(C, x='OveMer', gtype='nonsense', q='all'), [])

# ---- N098 automatic tags -------------------------------------------------------------------------------------------------------------
# papers 1-3; Estrin primary on 1 and 2, Varghese primary on 1
TB = papers(3) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'primary', 'email': P1},
                          {'pid': 1, 'action': 'primary', 'email': P2}])]
AT = settings({'automatic_tag': [{'id': 'new', 'tag': 'reviewed', 'search': 'cre:>=1'}]})
test('N098', 'automatic tag reviewed for cre:>=1: after a complete review paper 1 has reviewed#0', TB + [AT, review(P1, 1, 4, 2)],
     tags(C, 1), ['tags'])
test('N098', 'a paper without a complete review does not get the tag', TB + [AT, review(P1, 1, 4, 2)], tags(C, 2), ['tags'],
     control=(tags(C, 1), ['tags']))
test('N098', 'defining the automatic tag after the review tags the matching paper at once', TB + [review(P1, 1, 4, 2), AT],
     search(C, '#reviewed'), ['ids'])
test('N098', 'removing the automatic tag by hand does nothing: the tag stays', TB + [AT, review(P1, 1, 4, 2)],
     tags(C, 1, remove_tags='reviewed'), ['tags'])
test('N098', 'adding the automatic tag by hand to a non-matching paper does nothing', TB + [AT, review(P1, 1, 4, 2)],
     tags(C, 2, add_tags='reviewed'), ['tags'])
test('N098', 'replacing the whole tag list keeps the automatic tag', TB + [AT, review(P1, 1, 4, 2)],
     tags(C, 1, tags='other'), ['tags'])
test('N098', 'a value formula: avg(OveMer) of 4 and 2 sets avgov#3',
     TB + [settings({'automatic_tag': [{'id': 'new', 'tag': 'avgov', 'search': 'cre:>=1', 'value': 'avg(OveMer)'}]}),
           review(P1, 1, 4, 2), review(P2, 1, 2, 2)], tags(C, 1), ['tags'])
test('N098', 'a paper that stops matching loses the tag: hc copies #hot; paper 1 loses #hot and hc, paper 3 keeps both',
     TB + [assign([{'pid': 1, 'action': 'tag', 'tag': 'hot'}, {'pid': 3, 'action': 'tag', 'tag': 'hot'}]),
           settings({'automatic_tag': [{'id': 'new', 'tag': 'hc', 'search': '#hot'}]}), tags(C, 1, remove_tags='hot')],
     tags(C, 1), ['tags'], control=(tags(C, 3), ['tags']))
test('N098', 'an automatic tag without a search is refused (200, ok false, field automatic_tag/1/search)', TB,
     settings({'automatic_tag': [{'id': 'new', 'tag': 'x2', 'search': ''}]}), [])
test('N098', 'GET /settings reports the automatic tag with its search and value', TB + [AT], get(C, '/settings'),
     ['settings.automatic_tag[].tag', 'settings.automatic_tag[].search', 'settings.automatic_tag[].value'])

# ---- N099 discussion order -----------------------------------------------------------------------------------------------------------
# papers 1-4; Estrin primary on 1 and 2, Varghese on 3, Estrin conflicted with 4
DB = papers(4) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'primary', 'email': P1},
                          {'pid': 3, 'action': 'primary', 'email': P2}, {'pid': 4, 'action': 'conflict', 'email': P1}])]
test('N099', 'discussion_order tag=disc q=all gives every paper a disc value: order:disc returns each paper once',
     DB + disc(), search(C, 'order:disc'), [], group='invariant',
     asserts=[A('ids', 'len_eq', 4), A('ids', 'all_in', [1, 2, 3, 4]), A('ids', 'unique')])
test('N099', 'only the searched papers (q=1 3) are ordered', DB + disc(q='1 3'), search(C, 'order:disc'), [], group='invariant',
     asserts=[A('ids', 'len_eq', 2), A('ids', 'all_in', [1, 3])])
test('N099', 'a paper outside the search loses the tag: paper 4 had disc#100; after ordering papers 1-3, order:disc '
     'returns papers 1-3 only', DB + [assign([{'pid': 4, 'action': 'tag', 'tag': 'disc#100'}])] + disc(q='1 2 3'),
     search(C, 'order:disc'), [], group='invariant',
     asserts=[A('ids', 'len_eq', 3), A('ids', 'all_in', [1, 2, 3]), A('ids', 'unique')])
test('N099', 'a PC member sees the discussion order of the papers', DB + disc(), search(P2, 'order:disc'), [],
     group='invariant', asserts=[A('ids', 'len_eq', 4), A('ids', 'all_in', [1, 2, 3, 4])])
test('N099', 'without a tag parameter the autoassigner is refused at once (400, field tag, status failed)', DB,
     dict(**{'as': C}, method='POST', path='/autoassign', form={'autoassigner': 'discussion_order', 'q': 'all'}), ['status'])
test('N099', 'a PC member may not run it (403)', DB,
     dict(**{'as': P1}, method='POST', path='/autoassign',
          form={'autoassigner': 'discussion_order', 'param': json.dumps(['tag=disc']), 'q': 'all'}), [])

# Kept in run 1/2 but left out to keep at most 9 tests per feature (IDs of the others stay stable; behaviour in NOTES.md):
DROPPED = {'N094-03': "a PC member lists the chair's search without editable; N094-04's control shows the same",
           'N097-01': 'gtype/data_format of a CDF; N097-02, N097-07 (control) and N097-08 cover CDF graphs',
           'N097-03': 'scatter of two review fields (style_xyi, id_format rid); N097-10 covers scatter plots',
           'N098-10': 'GET /settings echoes the automatic tag (tag, search, value "")'}
T = [t for t in T if t['id'] not in DROPPED]

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
