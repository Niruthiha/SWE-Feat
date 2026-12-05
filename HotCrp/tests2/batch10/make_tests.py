"""Batch 10 tests (N081-N089: author responses, multiple response rounds and limits, author discussion comments,
comment threads, comment timing and reviewer access, comment attachments, comment editing tools, mention completion,
comment search), written in-session by an LLM as data, recorded from the HotCRP reference.

Same format as batches 1-9 (../batch09/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form" | "raw", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json. Links (registered in features_batch.json):
  N081 through the settings response_active / response and the comment selector value c=response
       (POST/GET/DELETE /{p}/comment);
  N082 through the nested round keys response[].name / condition / wordlimit / hard_wordlimit / instructions, the
       named selectors c=<name>response and the parameter response=<name> on POST /{p}/comment;
  N083 through the settings comment_author, comment_author_initiate (set-up, paired check);
  N084 through the thread parameter topic=... of POST /{p}/comment (sent as a form parameter: the JSON key `topic`
       belongs to N018, the topics of submissions);
  N085 through the settings comment_allow_always, comment_visibility_reviewer (set-up, paired check);
  N086 through the attachment key docs (and docs[].content / content_base64 / mimetype / filename), and the
       document type value dt=comment-... of GET /document;
  N087 through the POST /comments parameters dry_run / if_unmodified_since, the POST /{p}/comment parameters
       if_unmodified_since / dry_run / tags, q on GET /comments, and the key content (content=false);
  N088 through GET /mentioncompletion with a paper (p=...);
  N089 through the keywords cmt:, aucmt:, anycmt:.

Comment IDs (cid), docids, modified_at and every display field (author, *_text, siteurl) are never compared.
Comment IDs are used in requests only through saved variables.

Run: python3 HotCrp/tests2/batch10/make_tests.py
"""
import json
from pathlib import Path

C, C2 = 'chair@_.com', 'huitema@bellcore.com'       # chairs (C2 is not a sysadmin)
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
P4, P5 = 'jon@cs.ucl.ac.uk', 'jj@cse.ucsc.edu'      # PC members
A1 = 'kohler@seas.harvard.edu'                      # no PC role (author of every paper unless stated)
X1 = 'van@ee.lbl.gov'                               # no PC role, external reviewer
X2 = 'randy@cs.berkeley.edu'                        # no PC role, no relation to the papers
DEADLINE = '2030-01-01 00:00'
PAST1, PAST2 = '2020-01-01 00:00', '2020-01-02 00:00'


# ---- set-up building blocks (as in batches 1-9) --------------------------------------------------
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

def review(who, p, body=None, **kw):
    return dict(**{'as': who}, method='POST', path='/review', query={'p': str(p)},
                json=body if body is not None else {'OveMer': 3, 'RevExp': 2, 'submitted': True}, **kw)

def cmt(who, p, text=None, body=None, query=None, **kw):
    """POST /{p}/comment with a JSON body (text plus the keys in body)"""
    j = dict(body or {})
    if text is not None:
        j['text'] = text
    s = dict(**{'as': who}, method='POST', path=f'/{p}/comment', json=j)
    if query:
        s['query'] = query
    s.update(kw)
    return s

def fcmt(who, p, text, form=None, query=None, **kw):
    """POST /{p}/comment with form parameters (the web-application conventions: text, visibility, topic, tags)"""
    f = dict(form or {})
    if text is not None:
        f['text'] = text
    s = dict(**{'as': who}, method='POST', path=f'/{p}/comment', form=f)
    if query:
        s['query'] = query
    s.update(kw)
    return s

def resp(p, text, who=A1, sel='response', body=None, **kw):
    """an author response: POST /{p}/comment?c=<sel>"""
    return cmt(who, p, text, body=body, query={'c': sel}, **kw)

def comments(who, p):
    return get(who, '/comments', p=str(p))

def batch(who, rows, query=None, **kw):
    """POST /comments with a JSON array body (rows is the JSON text, so saved IDs can be inserted as numbers)"""
    s = dict(**{'as': who}, method='POST', path='/comments', raw=rows, content_type='application/json')
    if query:
        s['query'] = query
    s.update(kw)
    return s

def docs(*files):
    return {'docs': [{'content': t, 'mimetype': 'text/plain', 'filename': n} for n, t in files]}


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


# Base: papers 1 and 2 by Kohler, Estrin primary reviewer of both, her review of paper 1 complete.
# Estrin (P1) is the PC reader: a PC member who has not completed a review of the paper sees no review-thread comments.
BASE = papers(2) + [assign([{'pid': 1, 'action': 'primary', 'email': P1}, {'pid': 2, 'action': 'primary', 'email': P1}]),
                    review(P1, 1)]
RVA = settings({'review_visibility_author': 'yes'})
RESP = settings({'response_active': True, 'response': [{'id': 1, 'open': PAST1, 'done': DEADLINE}]})
CF = ['comments[].text', 'comments[].visibility', 'comments[].author_email']

# ---- N081 author responses ---------------------------------------------------------------------------------------------
RC = ['comment.text', 'comment.visibility', 'comment.response', 'comment.draft', 'comment.author_email']
RCS = ['comments[].text', 'comments[].response', 'comments[].draft', 'comments[].author_email']
test('N081', 'with responses open, the author submits a response (c=response): visibility au, round "1" (the unnamed '
     'round), not a draft', BASE + [RVA, RESP], resp(1, 'We thank the reviewers.'), ['valid', 'change_list'] + RC)
test('N081', 'a draft response is hidden from the reviewer; the chair sees it, marked draft', BASE + [RVA, RESP,
     resp(1, 'Draft text.', body={'draft': True})], comments(P1, 1), RCS, control=(comments(C, 1), RCS))
test('N081', 'a submitted response is shown to the reviewer, without the author\'s identity (blind submission)',
     BASE + [RVA, RESP, resp(1, 'Submitted text.')], comments(P1, 1), RCS)
test('N081', 'a draft submitted later (second POST without draft) replaces the draft: the reviewer sees one response',
     BASE + [RVA, RESP, resp(1, 'First draft.', body={'draft': True}), resp(1, 'Final text.')], comments(P1, 1), RCS)
test('N081', 'the author reads her own draft back with GET /1/comment?c=response', BASE + [RVA, RESP,
     resp(1, 'My draft.', body={'draft': True})], get(A1, '/1/comment', c='response'), RC)
SUB1 = [RVA, RESP, resp(1, 'Initial response.')]          # a response submitted while the round was open
test('N081', 'once the round\'s start is moved into the future, the author\'s edit is refused (400, no field); the '
     'reviewer still reads the submitted response',
     BASE + SUB1 + [settings({'response': [{'id': 1, 'open': DEADLINE, 'done': ''}]})],
     resp(1, 'Too early.'), ['valid', 'change_list'], control=(comments(P1, 1), ['comments[].text', 'comments[].response']))
test('N081', 'after the hard deadline the author\'s edit is refused; the reviewer still reads the submitted response',
     BASE + SUB1 + [settings({'response': [{'id': 1, 'open': PAST1, 'done': PAST2}]})],
     resp(1, 'Too late.'), ['valid'], control=(comments(P1, 1), ['comments[].text', 'comments[].response']))
test('N081', 'a grace period extends the response deadline',
     BASE + [RVA, settings({'response_active': True, 'response': [{'id': 1, 'open': PAST1, 'done': PAST2, 'grace': '100000 days'}]})],
     resp(1, 'In grace.'), ['valid', 'comment.text', 'comment.response'])
test('N081', 'a PC member may not write the response (400, no field); the author may', BASE + [RVA, RESP],
     resp(1, 'PC tries.', who=P1), ['valid'], control=(resp(1, 'Author writes.'), ['valid', 'comment.response']))
test('N081', 'has:response finds the paper with a submitted response, not the one with a draft', BASE + [RVA, RESP,
     resp(1, 'Only a draft.', body={'draft': True}), resp(2, 'Submitted.')], search(C, 'has:response'), ['ids'])
test('N081', 'GET /settings reports response_active and the round\'s dates', BASE + [RESP], get(C, '/settings'),
     ['settings.response_active', 'settings.response[].id', 'settings.response[].open', 'settings.response[].done',
      'settings.response[].grace'])
test('N081', 'with response_active turned off, the open round takes no more edits; the reviewer still reads the response',
     BASE + SUB1 + [settings({'response_active': False})],
     resp(1, 'Inactive.'), ['valid'], control=(comments(P1, 1), ['comments[].text', 'comments[].response']))

# ---- N082 multiple response rounds and limits -------------------------------------------------------------------------------
def rounds(r1=None, r2=None):
    return settings({'response_active': True, 'response': [dict({'id': 1, 'open': PAST1, 'done': DEADLINE}, **(r1 or {})),
                                                           dict({'id': 'new', 'name': 'R2', 'open': PAST1, 'done': DEADLINE}, **(r2 or {}))]})
W11 = 'one two three four five six seven eight nine ten eleven'
W8 = 'one two three four five six seven eight'
WL = ['comment.text', 'comment.word_count', 'comment.overlong.text', 'comment.truncated.text']
test('N082', 'a second round named R2: the author\'s POST c=R2response answers response "R2"', BASE + [RVA, rounds()],
     resp(1, 'Second round answer.', sel='R2response'), ['valid', 'comment.text', 'comment.response', 'comment.visibility'])
test('N082', 'with hard_wordlimit 10, an 11-word response is saved but cut at 10 words (overlong, truncated "hard")',
     BASE + [RVA, rounds(r2={'hard_wordlimit': 10})], resp(1, W11, sel='R2response'), ['valid'] + WL)
test('N082', 'with wordlimit 5, reading an 8-word response gives the text cut at 5 words (truncated "soft")',
     BASE + [RVA, rounds(r2={'wordlimit': 5}), resp(1, W8, sel='R2response')], get(A1, '/1/comment', c='R2response'), WL)
test('N082', 'word_limit=hard returns the whole 8-word response (still marked overlong)',
     BASE + [RVA, rounds(r2={'wordlimit': 5}), resp(1, W8, sel='R2response')],
     get(A1, '/1/comment', c='R2response', word_limit='hard'), WL)
test('N082', 'a round with condition #x takes no response on untagged paper 2; tagged paper 1 takes one',
     BASE + [RVA, rounds(r2={'condition': '#x'}), dict(**{'as': C}, method='POST', path='/1/tags', form={'tags': 'x'})],
     resp(2, 'Not allowed here.', sel='R2response'), ['valid'],
     control=(resp(1, 'Allowed here.', sel='R2response'), ['valid', 'comment.response']))
test('N082', 'each round has its own deadline: R2 closed while the unnamed round is open',
     BASE + [RVA, rounds(r2={'done': PAST2})], resp(1, 'R2 too late.', sel='R2response'), ['valid'],
     control=(resp(1, 'Round one fine.'), ['valid', 'comment.response']))
test('N082', 'the reviewer reads both responses, each with its round name', BASE + [RVA, rounds(),
     resp(1, 'Answer one.'), resp(1, 'Answer two.', sel='R2response')], comments(P1, 1),
     ['comments[].text', 'comments[].response', 'comments[].word_count'])
test('N082', 'the round can be named by the parameter response=R2 (no c)', BASE + [RVA, rounds()],
     dict(**{'as': A1}, method='POST', path='/1/comment', query={'response': 'R2'}, json={'text': 'By parameter.'}),
     ['valid', 'comment.response'])
test('N082', 'GET /settings reports each round\'s name, condition and word limits',
     BASE + [rounds(r1={'wordlimit': 300}, r2={'condition': '#x', 'hard_wordlimit': 50})], get(C, '/settings'),
     ['settings.response[].name', 'settings.response[].condition', 'settings.response[].wordlimit',
      'settings.response[].hard_wordlimit'])
test('N082', 'two rounds with the same name are refused (fields response/N/name)', BASE + [rounds()],
     settings({'response': [{'id': 'new', 'name': 'R2'}]}), ['valid'])
test('N082', 'an unknown round (c=R9response) answers 404 with field response', BASE + [RVA, rounds()],
     resp(1, 'No such round.', sel='R9response'), ['valid'],
     control=(resp(1, 'Known round.', sel='R2response'), ['valid', 'comment.response']))

# ---- N083 author discussion comments --------------------------------------------------------------------------------------------
AUC = [cmt(P1, 1, 'Reviewers only.'), cmt(P1, 1, 'For the authors.', {'visibility': 'au'})]
CA = settings({'comment_author': True})
AC = ['valid', 'comment.text', 'comment.visibility', 'comment.by_author', 'comment.author_email']
test('N083', 'with comment_author on and reviews visible to authors, the author replies: an au comment marked by_author',
     BASE + AUC + [RVA, CA], cmt(A1, 1, 'Thank you for the question.'), AC)
test('N083', 'the reviewer reads the author\'s reply marked by_author, without the author\'s identity',
     BASE + AUC + [RVA, CA, cmt(A1, 1, 'Author reply.')], comments(P1, 1),
     ['comments[].text', 'comments[].visibility', 'comments[].by_author', 'comments[].author_email'])
test('N083', 'the author\'s list holds the au comment and her reply, not the reviewers-only comment',
     BASE + AUC + [RVA, CA, cmt(A1, 1, 'Author reply.')], comments(A1, 1),
     ['comments[].text', 'comments[].visibility', 'comments[].by_author'])
test('N083', 'with comment_author_initiate, the author starts an exchange on paper 2, which has no comment yet',
     BASE + [RVA, settings({'comment_author': True, 'comment_author_initiate': True})], cmt(A1, 2, 'Starting a thread.'), AC)
test('N083', 'an author comment asking for visibility rev is still saved as au',
     BASE + AUC + [RVA, CA], cmt(A1, 1, 'Asking for rev.', {'visibility': 'rev'}), AC)
test('N083', 'a user who is not an author of paper 1 may not comment on it; its author may',
     BASE + AUC + [RVA, CA], cmt(X2, 1, 'Not my paper.'), ['valid'], control=(cmt(A1, 1, 'My paper.'), ['valid', 'comment.by_author']))
test('N083', 'with comment_author on but reviews hidden from authors, the author\'s comment is refused or accepted',
     BASE + AUC + [CA], cmt(A1, 1, 'Reviews hidden.'), AC)
test('N083', 'the author edits her own comment (c=<cid>)', BASE + AUC + [RVA, CA, cmt(A1, 1, 'First wording.', save={'cid': 'cid'})],
     cmt(A1, 1, 'Second wording.', query={'c': '${cid}'}), ['valid', 'change_list', 'comment.text', 'comment.by_author'])
test('N083', 'GET /settings reports comment_author and comment_author_initiate',
     BASE + [settings({'comment_author': True, 'comment_author_initiate': True})], get(C, '/settings'),
     ['settings.comment_author', 'settings.comment_author_initiate'])

# ---- N084 comment threads ---------------------------------------------------------------------------------------------------------
TF = ['comments[].text', 'comments[].topic', 'comments[].visibility']
test('N084', 'a comment posted on the submission thread (topic=paper) answers topic paper', BASE,
     fcmt(P1, 1, 'On the paper thread.', {'topic': 'paper'}), ['valid', 'change_list', 'comment.topic', 'comment.visibility'])
test('N084', 'a decision-thread comment is hidden from the reviewer while decisions are hidden from reviewers; the chair sees it',
     BASE + [fcmt(C, 1, 'Decision talk.', {'topic': 'dec'})], comments(P1, 1), TF, control=(comments(C, 1), TF))
test('N084', 'with decision_visibility_reviewer yes, a PC member who has no review reads the decision thread but not '
     'the review thread', BASE + [cmt(P1, 1, 'Review talk.'), fcmt(C, 1, 'Decision talk.', {'topic': 'dec'}),
                                 settings({'decision_visibility_reviewer': 'yes'})], comments(P3, 1), TF)
test('N084', 'a PC member who cannot see the reviews reads the submission thread but not the review thread',
     BASE + [cmt(P1, 1, 'Review talk.'), fcmt(P1, 1, 'Paper talk.', {'topic': 'paper'})], comments(P3, 1), TF,
     control=(comments(C, 1), TF))
test('N084', 'an au comment on the submission thread reaches the author although reviews are hidden from her',
     BASE + [cmt(P1, 1, 'Review thread for authors.', {'visibility': 'au'}),
             fcmt(P1, 1, 'Paper thread for authors.', {'topic': 'paper', 'visibility': 'au'})], comments(A1, 1), TF)
test('N084', 'a PC member who cannot see the decision may not post on the decision thread (400, no field); the chair may',
     BASE, fcmt(P1, 1, 'Decision talk.', {'topic': 'dec'}), ['valid'],
     control=(fcmt(C, 1, 'Decision talk.', {'topic': 'dec'}), ['valid', 'comment.topic']))
test('N084', 'an unknown topic is ignored: the comment goes to the review thread', BASE,
     fcmt(P1, 1, 'Odd topic.', {'topic': 'bogus'}), ['valid', 'change_list', 'comment.topic'])
test('N084', 'an assigned PC member who has not reviewed yet may post on the review thread (topic=rev)',
     BASE + [assign([{'pid': 1, 'action': 'primary', 'email': P2}])], fcmt(P2, 1, 'Assigned asks rev.', {'topic': 'rev'}),
     ['valid', 'change_list', 'comment.topic'])
test('N084', 'an au decision-thread comment reaches the author once the decision is visible to her',
     BASE + [RVA, fcmt(C, 1, 'Decision for authors.', {'topic': 'dec', 'visibility': 'au'}),
             dict(**{'as': C}, method='POST', path='/1/decision', form={'decision': 'Accepted'}),
             settings({'decision_visibility_author': 'yes'})], comments(A1, 1), TF)
test('N084', 'moving a comment to another thread reports change_list topic',
     BASE + [cmt(P1, 1, 'Moving.', save={'cid': 'cid'})], fcmt(P1, 1, 'Moving.', {'topic': 'paper'}, query={'c': '${cid}'}),
     ['valid', 'change_list', 'comment.topic'])

# ---- N085 comment timing and reviewer access ----------------------------------------------------------------------------------------
CLOSED = settings({'review_open': False})
ALWAYS = settings({'comment_allow_always': True})
test('N085', 'with reviewing closed and comment_allow_always on, the reviewer may still comment', BASE + [CLOSED, ALWAYS],
     cmt(P1, 1, 'After closing.'), ['valid', 'comment.text'])
test('N085', 'with reviewing closed and comment_allow_always on, the reviewer edits her earlier comment',
     BASE + [cmt(P1, 1, 'Before closing.', save={'cid': 'cid'}), CLOSED, ALWAYS],
     cmt(P1, 1, 'Edited after closing.', query={'c': '${cid}'}), ['valid', 'change_list', 'comment.text'])
test('N085', 'comment_allow_always does not let the author comment; the reviewer may', BASE + [RVA, CLOSED, ALWAYS],
     cmt(A1, 1, 'Author after closing.'), ['valid'], control=(cmt(P1, 1, 'Reviewer after closing.'), ['valid']))
IDH = settings({'review_identity_visibility_external': 'never', 'review_identity_visibility_pc': 'never'})
VIS = BASE + [assign([{'pid': 1, 'action': 'primary', 'email': P2}, {'pid': 1, 'action': 'externalreview', 'email': X1}]),
              cmt(P1, 1, 'Reviewers see this.'), cmt(P1, 1, 'PC sees this.', {'visibility': 'pc'}), IDH,
              review(X1, 1), review(P2, 1)]
CVY = settings({'comment_visibility_reviewer': 'yes'})
test('N085', 'with reviewer identities hidden and comment_visibility_reviewer yes, the external reviewer reads the rev '
     'comment (no pc comment, no author identity)', VIS + [CVY], comments(X1, 1), CF)
test('N085', 'with reviewer identities hidden and comment_visibility_reviewer yes, a PC reviewer reads both comments',
     VIS + [CVY], comments(P2, 1), CF)
test('N085', 'switching comment_visibility_reviewer back to if_reviewers_visible hides them again from the PC reviewer; '
     'the chair still reads both', VIS + [CVY, settings({'comment_visibility_reviewer': 'if_reviewers_visible'})],
     comments(P2, 1), CF, control=(comments(C, 1), CF))
test('N085', 'with reviewing closed and comment_allow_always on, an external reviewer who has reviewed may comment',
     BASE + [assign([{'pid': 1, 'action': 'externalreview', 'email': X1}]), review(X1, 1), CLOSED, ALWAYS],
     cmt(X1, 1, 'External after closing.'), ['valid', 'comment.text', 'comment.author_email'])
test('N085', 'GET /settings reports comment_allow_always and comment_visibility_reviewer', BASE + [ALWAYS, CVY],
     get(C, '/settings'), ['settings.comment_allow_always', 'settings.comment_visibility_reviewer'])
test('N085', 'an unknown comment_visibility_reviewer value is refused (field comment_visibility_reviewer)', BASE,
     settings({'comment_visibility_reviewer': 'always'}), ['valid'])

# ---- N086 comment attachments --------------------------------------------------------------------------------------------------------
DF = ['comment.docs[].filename', 'comment.docs[].mimetype', 'comment.docs[].size', 'comment.docs[].hash']
DFS = ['comments[].text', 'comments[].docs[].filename', 'comments[].docs[].mimetype', 'comments[].docs[].size',
       'comments[].docs[].hash']
ATT = BASE + [RVA, cmt(P1, 1, 'Reviewers file.', docs(('a.txt', 'for reviewers\n'))),
              cmt(P1, 1, 'Authors file.', dict(docs(('b.txt', 'for authors\n')), visibility='au'))]
test('N086', 'a comment posted with one attachment answers it in comment.docs (name, type, size, hash)', BASE,
     cmt(P1, 1, 'With a file.', docs(('note.txt', 'hello attachment\n'))), ['valid', 'change_list'] + DF)
test('N086', 'two attachments in one comment, the second given as content_base64', BASE,
     cmt(P1, 1, 'Two files.', {'docs': [{'content': 'x1\n', 'mimetype': 'text/plain', 'filename': 'x1.txt'},
                                        {'content_base64': 'aGVsbG8K', 'mimetype': 'text/plain', 'filename': 'x2.txt'}]}),
     ['valid'] + DF)
test('N086', 'a reviewer fetches the attachment of comment 1 with GET /document (dt=comment-c1, file=a.txt)', ATT,
     get(P1, '/document', p='1', dt='comment-c1', file='a.txt'), ['_raw'])
test('N086', 'the author fetches the attachment of the au comment A1 (dt=comment-cA1)', ATT,
     get(A1, '/document', p='1', dt='comment-cA1', file='b.txt'), ['_raw'])
test('N086', 'the author may not fetch the attachment of a reviewers-only comment (404); the chair may', ATT,
     get(A1, '/document', p='1', dt='comment-c1', file='a.txt'), ['_raw'],
     control=(get(C, '/document', p='1', dt='comment-c1', file='a.txt'), ['_raw']))
test('N086', 'the author\'s comment list shows the attachment of the au comment only', ATT, comments(A1, 1), DFS)
test('N086', 'sending docs [] removes the attachments (change_list attachments; no docs left)',
     BASE + [cmt(P1, 1, 'With a file.', docs(('a.txt', 'gone soon\n')), save={'cid': 'cid'})],
     cmt(P1, 1, None, {'docs': []}, query={'c': '${cid}'}), ['valid', 'change_list', 'comment.text'] + DF)
test('N086', 'an edit that leaves out docs keeps the attachment added earlier',
     BASE + [cmt(P1, 1, 'Plain first.', save={'cid': 'cid'}), cmt(P1, 1, None, docs(('k.txt', 'kept\n')), query={'c': '${cid}'})],
     cmt(P1, 1, 'Text changed only.', query={'c': '${cid}'}), ['valid', 'change_list', 'comment.text'] + DF)
test('N086', 'a PC member who cannot see the review thread may not fetch its attachment (404); the reviewer may', ATT,
     get(P3, '/document', p='1', dt='comment-c1', file='a.txt'), ['_raw'],
     control=(get(P1, '/document', p='1', dt='comment-c1', file='a.txt'), ['_raw']))

# ---- N087 comment editing tools ------------------------------------------------------------------------------------------------------
SL = ['status_list[].valid', 'status_list[].change_list', 'status_list[].pid']
B2 = BASE + [review(P1, 2)]
test('N087', 'POST /comments with dry_run=if_error saves the valid comments on two papers; the empty one is refused on '
     'its own (field text)',
     B2, batch(P1, json.dumps([{'pid': 1, 'text': 'Batch one.'}, {'pid': 2, 'text': 'Batch two.', 'visibility': 'pc'},
                                 {'pid': 1, 'text': ''}]), query={'dry_run': 'if_error'}),
     SL + ['dry_run', 'comments[].text', 'comments[].visibility', 'comments[].pid'])
test('N087', 'POST /comments with a batch-wide outdated if_unmodified_since: the edit selected by cid is refused with '
     'conflict; an item with its own current if_unmodified_since is saved',
     B2 + [cmt(P1, 1, 'Old text.', save={'cid': 'cid'}), cmt(P1, 2, 'Other old.', save={'cid2': 'cid', 'mod2': 'comment.modified_at'})],
     batch(P1, '[{"pid": 1, "cid": ${cid}, "text": "New text."}, '
               '{"pid": 2, "cid": ${cid2}, "text": "Other new.", "if_unmodified_since": ${mod2}}]',
           query={'if_unmodified_since': '1000'}),
     SL + ['status_list[].conflict', 'comments[].text'])
test('N087', 'POST /comments with dry_run=if_warning: an edit of someone else\'s comment is refused for that item only; '
     'the new comment is saved',
     B2 + [cmt(P1, 1, 'Estrin wrote this.', save={'cid': 'cid'}),
           assign([{'pid': 1, 'action': 'primary', 'email': P2}]), review(P2, 1)],
     batch(P2, '[{"pid": 1, "cid": ${cid}, "text": "Varghese edits."}, {"pid": 1, "text": "Varghese new."}]',
           query={'dry_run': 'if_warning'}),
     SL + ['dry_run', 'comments[].text'])
test('N087', 'an edit with an outdated if_unmodified_since is refused with conflict true and the current comment',
     BASE + [cmt(P1, 1, 'Current text.', save={'cid': 'cid'})],
     cmt(P1, 1, 'Stale edit.', query={'c': '${cid}', 'if_unmodified_since': '1000'}),
     ['valid', 'conflict', 'change_list', 'comment.text'])
test('N087', 'an edit with if_unmodified_since equal to the comment\'s modified_at is saved',
     BASE + [cmt(P1, 1, 'Current text.', save={'cid': 'cid', 'mod': 'comment.modified_at'})],
     cmt(P1, 1, 'Fresh edit.', query={'c': '${cid}', 'if_unmodified_since': '${mod}'}),
     ['valid', 'conflict', 'change_list', 'comment.text'])
test('N087', 'dry_run=1 checks a new comment without saving it: dry_run true, no comment', BASE,
     cmt(P1, 1, 'Only a test.', query={'dry_run': '1'}), ['valid', 'change_list', 'dry_run', 'comment.text'])
test('N087', 'comment tags given as tags=... are saved with their values', BASE,
     fcmt(P1, 1, 'Tagged comment.', {'tags': 'foo bar#3'}), ['valid', 'change_list', 'comment.tags'])
test('N087', 'GET /comments with content=false leaves out the text', BASE + [cmt(P1, 1, 'Hidden content.')],
     get(P1, '/comments', p='1', content='false'), ['comments[].text', 'comments[].visibility', 'comments[].author_email'])
test('N087', 'GET /comments with q covers several papers, oldest first', B2 + [cmt(P1, 2, 'On two.'), cmt(P1, 1, 'On one.')],
     get(P1, '/comments', q='1 2'), ['comments[].pid', 'comments[].text'])
test('N087', 'POST /comments with dry_run=1 saves nothing and omits comments', B2,
     batch(P1, json.dumps([{'pid': 1, 'text': 'Dry one.'}, {'pid': 2, 'text': 'Dry two.'}]), query={'dry_run': '1'}),
     SL + ['comments[].text'])

# ---- N088 mention completion ---------------------------------------------------------------------------------------------------------
MC = ['mentioncompletion[].s', 'mentioncompletion[].sm1', 'mentioncompletion[].au', 'mentioncompletion[].pri',
      'mentioncompletion[].admin']
MB = BASE + [assign([{'pid': 1, 'action': 'externalreview', 'email': X1}])]
test('N088', 'a PC member\'s list for blind paper 1: its reviewers first (s, pri 1), then the whole PC (sm1, chairs '
     'admin); no author', MB, get(P2, '/mentioncompletion', p='1'), MC)
test('N088', 'the reviewer\'s own entry is left out of the participants (she stays in the PC part)', MB,
     get(P1, '/mentioncompletion', p='1'), MC)
test('N088', 'with open submissions (author_visibility open) the author is listed first with au true', MB +
     [settings({'author_visibility': 'open'})], get(P2, '/mentioncompletion', p='1'), MC)
test('N088', 'the author (no PC role) gets an empty list', MB, get(A1, '/mentioncompletion', p='1'), MC)
test('N088', 'an external reviewer gets the PC only, without the other reviewers', MB, get(X1, '/mentioncompletion', p='1'), MC)
test('N088', 'paper 2 has a different reviewer set: only Estrin is a participant', MB, get(P2, '/mentioncompletion', p='2'), MC)

# ---- N089 comment search ---------------------------------------------------------------------------------------------------------------
CS = papers(3) + [assign([{'pid': p, 'action': 'primary', 'email': P1} for p in (1, 2, 3)]), review(P1, 1), review(P1, 2),
                  review(P1, 3), RVA, RESP,
                  cmt(P1, 1, 'One.'), fcmt(P2, 1, 'Two.', {'topic': 'paper'}), cmt(P1, 2, 'For authors.', {'visibility': 'au'}),
                  resp(3, 'A response.')]
test('N089', 'cmt:any finds the papers with a reviewer comment (paper 3 has only a response)', CS, search(C, 'cmt:any'), ['ids'])
test('N089', 'cmt:>=2 finds the paper with two comments', CS, search(C, 'cmt:>=2'), ['ids'])
test('N089', 'cmt:NAME finds papers commented on by that person (varghese)', CS, search(C, 'cmt:varghese'), ['ids'],
     control=(search(C, 'cmt:estrin'), ['ids']))
test('N089', 'aucmt:any finds the paper with a comment visible to authors', CS, search(C, 'aucmt:any'), ['ids'])
test('N089', 'anycmt:any counts the response too; cmt:any does not', CS, search(C, 'anycmt:any'), ['ids'],
     control=(search(C, 'cmt:any'), ['ids']))
test('N089', 'anycmt:>=2 counts comments and responses together', CS + [cmt(P1, 3, 'Three.')], search(C, 'anycmt:>=2'), ['ids'])
test('N089', 'a PC member without reviews finds only the paper whose comment is on the submission thread', CS,
     search(P3, 'cmt:any'), ['ids'], control=(search(P1, 'cmt:any'), ['ids']))
test('N089', 'the author\'s cmt:any finds only the paper with a comment visible to her', CS,
     search(A1, 'cmt:any', t='a'), ['ids'])
test('N089', '-cmt:any finds the paper without reviewer comments', CS, search(C, '-cmt:any'), ['ids'])

DROPPED = {'N083-07': 'refused with reviews hidden from authors, but refused without comment_author too (paired 0)',
           'N083-08': 'the edited comment exists only with comment_author on (paired NA: missing cid)',
           'N085-06': 'switching back to the default: the paired run gives the same answer'}
# Kept in run 2 but left out to keep at most 9 tests per feature (IDs of the others stay stable; behaviour in NOTES.md):
DROPPED.update({'N081-04': 'a draft replaced by a submitted response; N081-02/03 cover drafts and submission',
                'N081-06': 'start moved into the future; N081-07 covers a closed round',
                'N081-11': 'GET /settings report of the round dates',
                'N082-04': 'word_limit=hard returns the whole text',
                'N082-11': 'unknown round (404, field response)',
                'N084-07': 'unknown topic ignored (saved on the review thread)',
                'N087-05': 'if_unmodified_since equal to modified_at saves; N087-04 covers the conflict'})
T = [t for t in T if t['id'] not in DROPPED]

HERE = Path(__file__).resolve().parent
json.dump(T, open(HERE / 'tests.json', 'w', encoding='utf-8'), indent=1)
count = lambda L: {f: sum(t["feature"] == f for t in L) for f in dict.fromkeys(t["feature"] for t in L)}
print(f'{len(T)} tests:', count(T))
