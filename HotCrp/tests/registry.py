"""Pilot features, in the order they are added, with what each feature's specification names.

OUT: response fields the feature's spec names. A test at step k may compare only fields named by
     features 1..k (plus the HTTP status and "ok", which the shared spec covers).
     Notation: dotted path; "[]" maps over a list, e.g. "papers[].pid".
IN:  request keys the feature introduces (JSON body keys, form keys, settings keys). A set-up step is
     credited to the latest feature among its operation and the keys it sends, so "declare a conflict
     through POST /paper" counts as the conflicts feature, not the papers feature.
"""

# id, name, kind; order = position in this list
PILOT = [
    ('F00', 'Sign-in and identity', 'base'),
    ('F01', 'Site settings', 'base'),
    ('F02', 'People and the program committee', 'local'),
    ('F03', 'Submit and edit papers', 'local'),
    ('F07', 'Search', 'cross-cutting'),
    ('F08', 'Tags', 'cross-cutting'),
    ('F13', 'Write and read reviews', 'local'),
    ('F17', 'Comments and discussion', 'local'),
    ('F06', 'Conflicts of interest', 'cross-cutting'),
    ('F11', 'Assignments', 'cross-cutting'),
]
ORDER = {f: i for i, (f, _, _) in enumerate(PILOT)}
KIND = {f: k for f, _, k in PILOT}

OUT = {
    'F00': ['email', 'given_name', 'family_name', 'affiliation', 'roles'],
    'F01': ['valid', 'settings.conference_name', 'settings.conference_abbreviation'],
    'F02': ['match', 'pc[].email', 'pc[].name', 'pc[].affiliation', 'disabled'],
    'F03': ['pid', 'paper.pid', 'paper.title', 'paper.abstract', 'paper.authors[].email',
            'paper.authors[].given_name', 'paper.authors[].family_name', 'paper.contacts[].email',
            'paper.status', 'paper.submitted', 'paper.draft', 'papers[].pid', 'papers[].title',
            'papers[].status', 'settings.submission_open', 'settings.submission_done'],
    'F07': ['ids'],
    'F08': ['tags', 'paper.tags'],
    'F13': ['review.pid', 'review.rtype', 'review.status', 'review.OveMer', 'review.RevExp',
            'review.PapSum', 'review.ComAut', 'review.ComPC', 'review.reviewer_email',
            'reviews[].pid', 'reviews[].status', 'reviews[].OveMer', 'reviews[].RevExp',
            'reviews[].reviewer_email', 'settings.review_open', 'settings.review_self_assign'],
    'F17': ['comment.pid', 'comment.text', 'comment.visibility', 'comment.author_email',
            'comments[].text', 'comments[].visibility', 'comments[].author_email'],
    'F06': ['paper.pc_conflicts', 'potential_conflicts[].uid', 'potential_conflicts[].email', 'potential_conflicts[].type'],
    'F11': [],
}

IN = {
    'F01': ['conference_name', 'conference_abbreviation'],
    'F02': ['disable', 'enable'],
    'F03': ['submission_open', 'submission_done', 'sf', 'title', 'abstract', 'authors', 'submitted', 'draft'],
    'F08': ['tags', 'add_tags', 'remove_tags'],
    'F13': ['review_open', 'review_self_assign', 'OveMer', 'RevExp', 'PapSum', 'ComAut', 'ComPC'],
    'F17': ['text', 'visibility'],
    'F06': ['pc_conflicts'],
    'F11': [],
}
KEY_FEATURE = {k: f for f, ks in IN.items() for k in ks}
