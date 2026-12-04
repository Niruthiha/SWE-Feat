"""Batch 2 tests (N011-N020), written in-session by an LLM as data, recorded from the HotCRP reference.

Same format as batch 1 (../batch01/make_tests.py):
  step/check: {"as": email or None, "method", "path", "query", "json" | "form", "save": {var: field}, "expect_fail"}
  "${var}" is replaced by a value saved earlier. Every test starts from the users-only state.
Writes tests.json next to this file. Run: python3 HotCrp/tests2/batch02/make_tests.py

Documents are sent inline in the paper object ({"content": ..., "mimetype": ..., "filename": ...}); the reference
answers 501 to POST /upload ("Upload API not available on this site"). GET /document answers the raw document, which
the runner records as `_raw` (the response body of a non-JSON answer).
Custom submission fields are addressed in paper objects by their field name (e.g. "Pages"), which is how the reference
names them in its answers; each feature's tests use their own field names (see features_batch.json).
"""
import json
from pathlib import Path

C = 'chair@_.com'                                   # chair
P1, P2, P3 = 'estrin@usc.edu', 'varghese@ccrc.wustl.edu', 'christophe.diot@sophia.inria.fr'   # PC members
A1, A2, A3 = 'kohler@seas.harvard.edu', 'van@ee.lbl.gov', 'randy@cs.berkeley.edu'               # no PC role
DEADLINE = '2030-01-01 00:00'
PAST = '2020-01-01 00:00'


# ---- set-up building blocks (as in batch 1) -----------------------------------------------------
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

def paper(author, title, var='pid', submitted=True, extra=None, authors=None):
    body = {'title': title, 'abstract': 'An abstract.', 'authors': [{'email': a} for a in (authors or [author])],
            'submitted': submitted}
    body.update(extra or {})
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new'}, json=body, save={var: 'pid'})

def new_paper(author, title, extra=None, **query):
    """a POST /paper?p=new used as the checked request (no save)"""
    body = {'title': title, 'abstract': 'An abstract.', 'authors': [{'email': author}], 'submitted': True}
    body.update(extra or {})
    return dict(**{'as': author}, method='POST', path='/paper', query={'p': 'new', **query}, json=body)

def edit(who, body, var='pid', **query):
    return dict(**{'as': who}, method='POST', path='/paper', query={'p': '${%s}' % var, **query}, json=body)

def review(pc, var='pid', submitted=True):
    return dict(**{'as': pc}, method='POST', path='/review', query={'p': '${%s}' % var},
                json={'OveMer': 3, 'RevExp': 2, 'submitted': submitted})

def tag(who, add, var='pid'):
    return dict(**{'as': who}, method='POST', path='/${%s}/tags' % var, form={'add_tags': add})

def get(who, path, **q):
    s = dict(**{'as': who}, method='GET', path=path)
    if q:
        s['query'] = q
    return s

def doc(content, mimetype='application/pdf', filename=None):
    d = {'content': content, 'mimetype': mimetype}
    if filename:
        d['filename'] = filename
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


PDF1 = '%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
PDF2 = '%PDF-1.4\n% second version\ntrailer<<>>\n%%EOF\n'
H1 = 'sha2-5a838678058f6de375e8635b5f2fea47a4e5f07cb1a882a44b10f39abc6f34ff'      # content hash of PDF1
SIX = 'one two three four five six'

# ---- N011 submission documents ------------------------------------------------------------------------
D1 = {'submission': doc(PDF1)}
D2 = {'submission': doc(PDF2)}
DOC = lambda who, var='pid', **q: get(who, '/document', p='${%s}' % var, dt='0', **q)
WITH_PDF = [open_submissions(), paper(A1, 'Paper with a PDF'), edit(A1, D1)]
test('N011', 'the author retrieves the attached PDF', WITH_PDF, DOC(A1), ['_raw'])
test('N011', 'the paper object describes the attached document', WITH_PDF, get(A1, '/${pid}/paper'),
     ['paper.submission.hash', 'paper.submission.size', 'paper.submission.mimetype'])
test('N011', 'documentlist lists the current document', WITH_PDF, get(A1, '/documentlist', p='${pid}'),
     ['document_history[].dt', 'document_history[].hash', 'document_history[].mimetype', 'document_history[].size',
      'document_history[].active'])
test('N011', 'a PC member cannot retrieve a submitted paper\'s PDF before the deadline; the author can', WITH_PDF,
     DOC(P1), [], control=(DOC(A1), ['_raw']))
test('N011', 'a user who is not an author and has no role cannot retrieve the PDF', WITH_PDF, DOC(A3), [],
     control=(DOC(A1), ['_raw']))
test('N011', 'after the submission deadline a PC member can retrieve the PDF', WITH_PDF + [settings({'submission_done': PAST})],
     DOC(P1), ['_raw'])
test('N011', 'a file that is not a PDF is refused for the submission field', [open_submissions(), paper(A1, 'Paper')],
     edit(A1, {'submission': doc('hello world', 'text/plain')}), ['valid', 'change_list'])
test('N011', 'with the document required, a new paper with a PDF is submitted (without one it would stay a draft)',
     [open_submissions(), settings({'sf': [{'id': 'submission', 'required': 'submit'}]})],
     new_paper(A1, 'Required PDF', D1), ['paper.status', 'paper.submission.hash'])
test('N011', 'after the document is removed, GET /document answers not found',
     [open_submissions(), paper(A1, 'Paper with a PDF', extra=D1), edit(A1, {'submission': False})], DOC(A1), [])

# ---- N012 document version history --------------------------------------------------------------------
TWO_VERSIONS = [open_submissions(), paper(A1, 'Two versions'), edit(A1, D1), edit(A1, D2)]
HIST = ['document_history[].hash', 'document_history[].size', 'document_history[].active']
test('N012', 'after two uploads history=1 lists both versions, the current one first', TWO_VERSIONS,
     get(A1, '/documentlist', p='${pid}', history='1'), HIST)
test('N012', 'the author retrieves the replaced version by its hash', TWO_VERSIONS, DOC(A1, hash=H1), ['_raw'])
test('N012', 'the chair retrieves the replaced version by hash without naming the field', TWO_VERSIONS,
     get(C, '/document', p='${pid}', hash=H1), ['_raw'])
test('N012', 'a PC member who may read the PDF cannot retrieve an old version by hash; the author can',
     TWO_VERSIONS + [settings({'submission_done': PAST})], DOC(P1, hash=H1), [], control=(DOC(A1, hash=H1), ['_raw']))
test('N012', 'a PC member\'s history list shows only the current version; the author sees both',
     TWO_VERSIONS + [settings({'submission_done': PAST})], get(P1, '/documentlist', p='${pid}', history='1'),
     ['document_history[].hash'], control=(get(A1, '/documentlist', p='${pid}', history='1'), ['document_history[].hash']))
test('N012', 'a removed document stays in the history, no longer active',
     WITH_PDF + [edit(A1, {'submission': False})], get(A1, '/documentlist', p='${pid}', history='1'), HIST)
test('N012', 'an unknown hash is not found', WITH_PDF, DOC(A1, hash='sha2-' + '0' * 64), [])

# ---- N013 PC early access to drafts and documents -------------------------------------------------------
DRAFT_VIS = settings({'draft_submission_early_visibility': True})
DOC_VIS = settings({'document_early_visibility': True})
DRAFTS = [open_submissions(), paper(A1, 'A draft', submitted=False), paper(A3, 'Submitted one', var='p2')]
test('N013', 'with draft_submission_early_visibility a PC member opens a draft (authors stay hidden)', DRAFTS + [DRAFT_VIS],
     get(P1, '/${pid}/paper'), ['paper.title', 'paper.status', 'paper.authors[].email'])
test('N013', 'with draft_submission_early_visibility drafts appear in PC search results', DRAFTS + [DRAFT_VIS],
     get(P1, '/search', q='all'), ['ids'])
test('N013', 'with draft_submission_early_visibility drafts appear in the PC\'s paper list', DRAFTS + [DRAFT_VIS],
     get(P1, '/papers', q='all'), ['papers[].pid', 'papers[].status'])
test('N013', 'with document_early_visibility a PC member retrieves a submitted paper\'s PDF before the deadline',
     WITH_PDF + [DOC_VIS], DOC(P1), ['_raw'])
test('N013', 'with document_early_visibility a PC member\'s documentlist shows the PDF', WITH_PDF + [DOC_VIS],
     get(P1, '/documentlist', p='${pid}'), ['document_history[].hash'])
test('N013', 'even with both settings a PC member cannot retrieve a draft\'s PDF',
     [open_submissions(), paper(A1, 'Draft with PDF', submitted=False, extra=D1), DRAFT_VIS, DOC_VIS], DOC(P1), [])
test('N013', 'draft visibility is for the PC only: a user with no role cannot open the draft; a PC member can',
     DRAFTS + [DRAFT_VIS], get(A3, '/${pid}/paper'), [], control=(get(P1, '/${pid}/paper'), ['paper.title']))

# ---- N014 custom submission fields ----------------------------------------------------------------------
SF14 = settings({'sf': [
    {'id': 1, 'name': 'Pages', 'type': 'numeric', 'max_value': 12},
    {'id': 2, 'name': 'Artifact available', 'type': 'checkbox'},
    {'id': 3, 'name': 'Track', 'type': 'dropdown', 'values': [{'name': 'Research'}, {'name': 'Industry'}]},
    {'id': 4, 'name': 'Areas', 'type': 'checkboxes', 'values': [{'name': 'Systems'}, {'name': 'Theory'}, {'name': 'AI'}]},
    {'id': 5, 'name': 'Score', 'type': 'realnumber', 'precision': 1},
    {'id': 6, 'name': 'Code URL', 'type': 'text'}]})
VALUES = {'Pages': 10, 'Artifact available': True, 'Track': 'Industry', 'Areas': ['Systems', 'AI'], 'Score': 3.14159,
          'Code URL': 'https://example.org/code'}
F14 = ['paper.Pages', 'paper.Artifact available', 'paper.Track', 'paper.Areas', 'paper.Score', 'paper.Code URL']
CUSTOM = [open_submissions(), SF14, paper(A1, 'Custom fields')]
TWO_CUSTOM = CUSTOM + [paper(A3, 'Other paper', var='p2'), edit(A1, VALUES),
                       edit(A3, {'Pages': 3, 'Track': 'Research', 'Areas': ['Theory']}, var='p2')]
test('N014', 'values of each field type are stored and returned (real numbers rounded to the precision)',
     CUSTOM + [edit(A1, VALUES)], get(A1, '/${pid}/paper'), F14)
test('N014', 'a number above max_value is refused', CUSTOM, edit(A1, {'Pages': 13}), ['valid', 'change_list'])
test('N014', 'a dropdown value that is not one of the choices is refused', CUSTOM, edit(A1, {'Track': 'Bogus'}),
     ['valid', 'change_list'])
test('N014', 'a value that is not a number is refused for a real-number field', CUSTOM, edit(A1, {'Score': 'abc'}),
     ['valid', 'change_list'])
test('N014', 'PC members see fields with the default visibility', CUSTOM + [edit(A1, VALUES)], get(P1, '/${pid}/paper'),
     ['paper.Pages', 'paper.Track', 'paper.Areas'])
test('N014', 'a dropdown field is searched by its name', TWO_CUSTOM, get(C, '/search', q='track:industry'), ['ids'])
test('N014', 'opt: compares a numeric field', TWO_CUSTOM, get(C, '/search', q='opt:pages>5'), ['ids'])
test('N014', 'a checkboxes field is searched by its name', TWO_CUSTOM, get(C, '/search', q='areas:theory'), ['ids'])
test('N014', 'the chair gets the library of field types', [], get(C, '/submissionfieldlibrary'), ['samples[].type'])

# ---- N015 submission field visibility and conditions ------------------------------------------------------
SF15 = settings({'sf': [
    {'id': 1, 'name': 'Has artifact', 'type': 'checkbox'},
    {'id': 2, 'name': 'Artifact link', 'type': 'text', 'condition': 'has:has_artifact'},
    {'id': 3, 'name': 'Reviewer notes', 'type': 'text', 'visibility': 'review'},
    {'id': 4, 'name': 'Admin notes', 'type': 'text', 'visibility': 'admin'},
    {'id': 5, 'name': 'Funding', 'type': 'text', 'visibility': 'nonblind'},
    {'id': 6, 'name': 'Locked note', 'type': 'text', 'edit_condition': '#editable'}]})
VIS = [open_submissions(), SF15, paper(A1, 'Field visibility')]
NOTES = edit(A1, {'Reviewer notes': 'For reviewers', 'Admin notes': 'For chairs', 'Funding': 'NSF'})
ARTIFACT = edit(A1, {'Has artifact': True, 'Artifact link': 'https://example.org/artifact'})
test('N015', 'a conditional field cannot be set while its condition fails', VIS,
     edit(A1, {'Artifact link': 'https://example.org/artifact'}), ['valid', 'change_list'])
test('N015', 'once its condition holds the field is saved and shown', VIS + [ARTIFACT], get(P1, '/${pid}/paper'),
     ['paper.Has artifact', 'paper.Artifact link'])
test('N015', 'when the condition stops holding the field disappears from the paper', VIS + [ARTIFACT],
     edit(A1, {'Has artifact': False}), ['change_list', 'paper.Has artifact', 'paper.Artifact link'])
test('N015', 'review and admin fields are hidden from a PC member without a review; the chair sees them', VIS + [NOTES],
     get(P1, '/${pid}/paper'), ['paper.Reviewer notes', 'paper.Admin notes'],
     control=(get(C, '/${pid}/paper'), ['paper.Reviewer notes', 'paper.Admin notes']))
test('N015', 'after submitting a review the PC member sees the review field, but not the admin field',
     VIS + [open_reviews(), NOTES, review(P1)], get(P1, '/${pid}/paper'), ['paper.Reviewer notes', 'paper.Admin notes'])
test('N015', 'a nonblind field is hidden from PC members on a blind paper; the chair sees it', VIS + [NOTES],
     get(P1, '/${pid}/paper'), ['paper.Funding'], control=(get(C, '/${pid}/paper'), ['paper.Funding']))
test('N015', 'searching a field the PC member cannot see matches nothing; the chair finds the paper', VIS + [NOTES],
     get(P2, '/search', q='funding:NSF'), ['ids'], control=(get(C, '/search', q='funding:NSF'), ['ids']))
test('N015', 'a field whose edit condition fails is read-only', VIS, edit(A1, {'Locked note': 'Changed'}),
     ['valid', 'change_list'])
test('N015', 'once the paper matches the edit condition the field can be edited', VIS + [tag(C, 'editable')],
     edit(A1, {'Locked note': 'Changed'}), ['valid', 'change_list'])

# ---- N016 extra document fields ---------------------------------------------------------------------------
SF16 = settings({'sf': [
    {'id': 1, 'name': 'Slides', 'type': 'slides'},
    {'id': 2, 'name': 'Supplement', 'type': 'attachments'},
    {'id': 3, 'name': 'Appendix', 'type': 'pdf'},
    {'id': 4, 'name': 'Artifact', 'type': 'document'}]})
EXTRA = [open_submissions(), SF16, paper(A1, 'Extra documents')]
SLIDES = edit(A1, {'Slides': doc(PDF1)})
SUPP = edit(A1, {'Supplement': [doc('data one', 'text/plain', 'one.txt'), doc('data two', 'text/plain', 'two.txt')]})
test('N016', 'a slides field holds a PDF; GET /document with the field id returns it', EXTRA + [SLIDES],
     get(A1, '/document', p='${pid}', dt='1'), ['_raw'])
test('N016', 'the paper object describes the documents of extra fields', EXTRA + [SLIDES, SUPP], get(A1, '/${pid}/paper'),
     ['paper.Slides.hash', 'paper.Slides.mimetype', 'paper.Supplement[].filename', 'paper.Supplement[].hash'])
test('N016', 'documentlist for an attachments field lists both files', EXTRA + [SUPP],
     get(A1, '/documentlist', p='${pid}', dt='2'), ['dt', 'document_history[].filename', 'document_history[].hash'])
test('N016', 'file= selects one file of an attachments field', EXTRA + [SUPP],
     get(A1, '/document', p='${pid}', dt='2', file='two.txt'), ['_raw'])
test('N016', 'a pdf field refuses a file that is not a PDF', EXTRA, edit(A1, {'Appendix': doc('not a pdf', 'text/plain')}),
     ['valid', 'change_list'])
test('N016', 'a document field accepts any file type and keeps its name', EXTRA,
     edit(A1, {'Artifact': doc('zipzip', 'text/plain', 'artifact.txt')}),
     ['change_list', 'paper.Artifact.mimetype', 'paper.Artifact.filename'])
test('N016', 'a new list replaces the attachments', EXTRA + [SUPP, edit(A1, {'Supplement': [doc('data three', 'text/plain', 'three.txt')]})],
     get(A1, '/documentlist', p='${pid}', dt='2'), ['document_history[].filename'])
test('N016', 'false removes the document of a field', EXTRA + [SLIDES], edit(A1, {'Slides': False}),
     ['change_list', 'paper.Slides.hash'])
test('N016', 'documentlist without dt lists the documents of every field', EXTRA + [SLIDES, SUPP],
     get(A1, '/documentlist', p='${pid}'), ['document_history[].dt', 'document_history[].filename'])

# ---- N017 word and count limits ---------------------------------------------------------------------------
SF17 = settings({'sf': [
    {'id': 1, 'name': 'Summary', 'type': 'mtext', 'wordlimit': 5},
    {'id': 2, 'name': 'Motivation', 'type': 'mtext', 'hard_wordlimit': 5},
    {'id': 3, 'name': 'Keywords', 'type': 'checkboxes', 'values': [{'name': 'a'}, {'name': 'b'}, {'name': 'c'}], 'max': 2}]})
LIM = [open_submissions(), SF17, paper(A1, 'Limits')]
LIM_DRAFT = [open_submissions(), SF17, paper(A1, 'Limits draft', submitted=False)]
SUMMARY = edit(A1, {'Summary': SIX})
test('N017', 'over a soft limit the text is saved in full and marked overlong', LIM, edit(A1, {'Summary': SIX}),
     ['change_list', 'paper.Summary', 'paper.overlong'])
test('N017', 'reading a paper cuts soft-limited text at the limit', LIM + [SUMMARY], get(A1, '/${pid}/paper'),
     ['paper.Summary', 'paper.overlong', 'paper.truncated'])
test('N017', 'word_limit=hard returns the full text', LIM + [SUMMARY], get(A1, '/${pid}/paper', word_limit='hard'),
     ['paper.Summary', 'paper.truncated'])
test('N017', 'over a hard limit a draft edit is cut at the limit', LIM_DRAFT, edit(A1, {'Motivation': SIX}),
     ['change_list', 'paper.Motivation', 'paper.truncated'])
test('N017', 'over a hard limit the paper cannot be submitted', LIM_DRAFT, edit(A1, {'Motivation': SIX, 'submitted': True}),
     ['change_list', 'paper.status', 'paper.Motivation'])
test('N017', 'the abstract can have a word limit too: word_limit=hard returns the whole abstract',
     [open_submissions(), settings({'sf': [{'id': 'abstract', 'wordlimit': 3}]}), paper(A1, 'Long abstract'),
      edit(A1, {'abstract': SIX})], get(A1, '/${pid}/paper', word_limit='hard'), ['paper.abstract', 'paper.truncated'])
test('N017', 'more choices than max are not saved; a selection within max is', LIM + [paper(A1, 'Second', var='p2'),
     edit(A1, {'Keywords': ['a', 'b']}), edit(A1, {'Keywords': ['a', 'b', 'c']}, var='p2')],
     get(A1, '/${p2}/paper'), ['paper.Keywords'], control=(get(A1, '/${pid}/paper'), ['paper.Keywords']))
test('N017', 'with min 1 a new paper with one choice is submitted (without one it would stay a draft)',
     [open_submissions(), settings({'sf': [{'id': 3, 'name': 'Keywords', 'type': 'checkboxes',
                                            'values': [{'name': 'a'}, {'name': 'b'}], 'min': 1}]})],
     new_paper(A1, 'With a keyword', {'Keywords': ['a']}), ['paper.status', 'paper.Keywords'])

# ---- N018 topics ------------------------------------------------------------------------------------------
TOPICS = settings({'topic': ['Networking', 'Security', 'Databases']})
TOP = [open_submissions(), TOPICS, paper(A1, 'Secure paper'), paper(A3, 'Network paper', var='p2'),
       paper(A1, 'No topics', var='p3'), edit(A1, {'topics': ['Security']}),
       edit(A3, {'topics': ['Networking', 'Databases']}, var='p2')]
test('N018', 'topic: matches a selected topic by a prefix of its name', TOP, get(C, '/search', q='topic:secur'), ['ids'])
test('N018', 'topic:none finds papers without topics', TOP, get(C, '/search', q='topic:none'), ['ids'])
test('N018', 'PC members can search by topic', TOP, get(P1, '/search', q='topic:networking'), ['ids'])
test('N018', 'a PC member sees the paper\'s topics', TOP, get(P1, '/${p2}/paper'), ['paper.topics'])
test('N018', 'an unknown topic is dropped with a warning, leaving the selection empty', TOP,
     edit(A1, {'topics': ['Bogus']}), ['change_list', 'paper.topics'])
test('N018', 'topics can be given as an object of name: true', [open_submissions(), TOPICS, paper(A1, 'Paper')],
     edit(A1, {'topics': {'Networking': True, 'Databases': True}}), ['paper.topics'])
test('N018', 'the topic list is returned sorted by name', [TOPICS], get(C, '/settings', filter='topic'),
     ['settings.topic[].name'])
test('N018', 'with at most one topic allowed a second topic is not saved; a single one is',
     [open_submissions(), TOPICS, settings({'sf': [{'id': 'topics', 'max': 1}]}), paper(A1, 'One'), paper(A1, 'Two', var='p2'),
      edit(A1, {'topics': ['Networking']}), edit(A1, {'topics': ['Networking', 'Security']}, var='p2')],
     get(A1, '/${p2}/paper'), ['paper.topics'], control=(get(A1, '/${pid}/paper'), ['paper.topics']))
test('N018', 'with add_topics the chair adds a new topic together with a paper',
     [open_submissions(), TOPICS, dict(**{'as': C}, method='POST', path='/paper', query={'p': 'new', 'add_topics': '1'},
                                       json={'title': 'New topic', 'abstract': 'x', 'authors': [{'email': A1}],
                                             'topics': ['Wireless'], 'submitted': True})],
     get(C, '/settings', filter='topic'), ['settings.topic[].name'])

# ---- N019 author certification fields ----------------------------------------------------------------------
SF19 = settings({'sf': [{'id': 1, 'name': 'Certification', 'type': 'author_certification', 'max_submissions': 1}]})
CERT = ['paper.Certification.complete', 'paper.Certification.entries[].email']
test('N019', 'an author certifies; the paper records the certification', [open_submissions(), SF19, paper(A1, 'Certified'),
     edit(A1, {'Certification': [A1]})], get(A1, '/${pid}/paper'), CERT)
test('N019', 'each author certifies only for themselves; with one of two authors certified it is incomplete',
     [open_submissions(), SF19, paper(A1, 'Two authors', authors=[A1, A3]), edit(A1, {'Certification': [A1, A3]})],
     get(C, '/${pid}/paper'), CERT)
test('N019', 'when every author has certified the certification is complete',
     [open_submissions(), SF19, paper(A1, 'Two authors', authors=[A1, A3]), edit(A1, {'Certification': [A1]}),
      edit(A3, {'Certification': [A3]})], get(C, '/${pid}/paper'), CERT)
test('N019', 'certifying more papers than max_submissions is not saved',
     [open_submissions(), SF19, paper(A1, 'First'), paper(A1, 'Second', var='p2'), edit(A1, {'Certification': [A1]}),
      edit(A1, {'Certification': [A1]}, var='p2')], get(A1, '/${p2}/paper'), ['paper.Certification'],
     control=(get(A1, '/${pid}/paper'), CERT))
test('N019', 'withdrawing a certified paper frees the author\'s certification for another paper',
     [open_submissions(), SF19, paper(A1, 'First'), paper(A1, 'Second', var='p2'), edit(A1, {'Certification': [A1]}),
      edit(A1, {'withdrawn': True}), edit(A1, {'Certification': [A1]}, var='p2')], get(A1, '/${p2}/paper'), CERT)
test('N019', 'a certification value that is not a list of authors is refused',
     [open_submissions(), SF19, paper(A1, 'Certified')], edit(A1, {'Certification': True}), ['valid', 'change_list'])
test('N019', 'PC members do not see certifications of a blind paper; the chair does',
     [open_submissions(), SF19, paper(A1, 'Certified'), edit(A1, {'Certification': [A1]})], get(P1, '/${pid}/paper'),
     ['paper.Certification'], control=(get(C, '/${pid}/paper'), CERT))

# ---- N020 submission classes ---------------------------------------------------------------------------------
def sclass(done):
    return settings({'submission': [{'id': 'short', 'tag': 'short', 'label': 'Short papers', 'open': True, 'done': done}]})
CL = [open_submissions(), sclass(DEADLINE)]
test('N020', 'a paper cannot be registered in a class whose deadline has passed', [open_submissions(), sclass(PAST)],
     new_paper(A1, 'Late short paper', {'sclass': 'short'}), ['pid', 'valid'])
test('N020', 'an author registers a paper in an open class', CL, new_paper(A1, 'Short paper', {'submission_class': 'short'}),
     ['paper.submission_class', 'paper.status'])
test('N020', 'sclass: finds the papers of a class', CL + [paper(A1, 'Default paper'), paper(A1, 'Short paper', var='p2'),
     edit(C, {'sclass': 'short'}, var='p2')], get(C, '/search', q='sclass:short'), ['ids'])
test('N020', 'sclass:unnamed finds the papers of the default class', CL + [paper(A1, 'Default paper'),
     paper(A1, 'Short paper', var='p2'), edit(C, {'sclass': 'short'}, var='p2')], get(C, '/search', q='sclass:unnamed'), ['ids'])
test('N020', 'the class is a tag: the chair sees it among the paper\'s tags', CL + [paper(A1, 'Short paper'),
     edit(C, {'sclass': 'short'})], get(C, '/${pid}/paper'), ['paper.submission_class', 'paper.tags'])
test('N020', 'an author cannot change the class of an existing paper; the chair can', CL + [paper(A1, 'Default paper')],
     edit(A1, {'sclass': 'short'}), ['change_list', 'paper.submission_class'],
     control=(edit(C, {'sclass': 'short'}), ['change_list', 'paper.submission_class']))
test('N020', 'the chair moves a paper back to the default class with unnamed', CL + [paper(A1, 'Short paper'),
     paper(A1, 'Stays short', var='p2'), edit(C, {'sclass': 'short'}), edit(C, {'sclass': 'short'}, var='p2'),
     edit(C, {'sclass': 'unnamed'})], get(C, '/search', q='sclass:short'), ['ids'])
test('N020', 'after a class\'s deadline its papers cannot be edited (the main deadline is still open)',
     CL + [paper(A1, 'Short paper'), edit(C, {'sclass': 'short'}), sclass(PAST)],
     edit(A1, {'title': 'Edited short paper'}), ['valid'])
test('N020', 'PC members see each paper\'s class in paper lists', CL + [paper(A1, 'Short paper'), paper(A3, 'Default paper', var='p2'),
     edit(C, {'sclass': 'short'})], get(P1, '/papers', q='all'), ['papers[].pid', 'papers[].submission_class'])

json.dump(T, open(Path(__file__).resolve().parent / 'tests.json', 'w', encoding='utf-8'), indent=1)
print(f'{len(T)} tests:', {f: sum(t["feature"] == f for t in T) for f in dict.fromkeys(t["feature"] for t in T)})
