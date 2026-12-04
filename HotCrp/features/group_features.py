"""Proposed grouping of HotCRP's 98 API operations into user-level features (draft for review).

Each feature: id (in dependency order), name, kind (base / local / cross-cutting), what it adds for the
user, depends-on, and the operations (METHOD path). Operations that are browser plumbing rather than
user features are listed under EXCLUDED with a reason.

Writes HotCrp/features/features.csv (one row per feature) and operation_to_feature.csv, and checks that
every operation in operations.csv is assigned exactly once.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent

F = [
    # id, name, kind, user goal, depends on, operations
    ('F00', 'Sign-in and identity', 'base',
     'Callers identify themselves with a token; the system says who they are and what roles they have.',
     '', ['GET /whoami']),
    ('F01', 'Site settings', 'base',
     'The chair reads and changes conference settings (name, deadlines, submission and review options).',
     'F00', ['GET /settings', 'POST /settings', 'GET /settingdescriptions']),
    ('F02', 'People and the program committee', 'local',
     'Look up users by email, list the PC, and let an administrator view or change an account (roles, disabled).',
     'F00', ['GET /user', 'GET /pc', 'GET /account', 'POST /account']),
    ('F03', 'Submit and edit papers', 'local',
     'Authors create, update, view and withdraw/delete submissions; chairs can do it in bulk.',
     'F01 F02', ['POST /paper', 'GET /{p}/paper', 'DELETE /{p}/paper', 'GET /papers', 'POST /papers']),
    ('F04', 'Documents', 'local',
     'Upload files and attach them to submissions; download them and list document versions.',
     'F03', ['POST /upload', 'GET /document', 'GET /documentlist']),
    ('F05', 'Custom submission and review fields', 'cross-cutting',
     'The chair adds extra fields (e.g. topics, a numeric score) that then appear in submissions, reviews and search.',
     'F01 F03', ['GET /submissionfieldlibrary', 'GET /reviewfieldlibrary']),
    ('F06', 'Conflicts of interest', 'cross-cutting',
     'Authors declare PC conflicts; the system suggests likely ones; conflicted PC members lose access to the paper\'s reviews, tags and discussion.',
     'F02 F03', ['GET /potentialconflicts']),
    ('F07', 'Search', 'cross-cutting',
     'Find submissions with a query language over titles, authors, tags, reviews, decisions; run actions on the results.',
     'F03', ['GET /search', 'GET /searchactions', 'GET /searchaction', 'POST /searchaction']),
    ('F08', 'Tags', 'cross-cutting',
     'Label submissions with tags (private, shared, chair-only); tags are visible and searchable according to role.',
     'F03 F07', ['GET /{p}/tags', 'POST /{p}/tags', 'GET /alltags', 'GET /{p}/tagmessages']),
    ('F09', 'Bulk tagging and tag annotations', 'local',
     'Change tags on many submissions at once; annotate tags (e.g. a discussion order with headings).',
     'F08', ['POST /assigntags', 'GET /taganno', 'POST /taganno']),
    ('F10', 'Review preferences', 'local',
     'PC members say how much they want to review each submission.',
     'F02 F03', ['GET /{p}/revpref', 'POST /{p}/revpref']),
    ('F11', 'Assignments', 'cross-cutting',
     'The chair assigns reviewers, conflicts, tags, leads and more through one assignment language.',
     'F06 F08 F10', ['POST /assign', 'GET /assigners']),
    ('F12', 'Automatic assignment', 'local',
     'The chair asks the system to assign reviews automatically (e.g. by preference) and monitors the job.',
     'F10 F11', ['POST /autoassign', 'GET /autoassigners', 'GET /job']),
    ('F13', 'Write and read reviews', 'local',
     'Assigned reviewers submit and edit reviews; others see them according to role and conflicts.',
     'F11', ['POST /review', 'GET /{p}/review', 'DELETE /{p}/review', 'GET /reviews', 'POST /reviews']),
    ('F14', 'Review requests and responses', 'local',
     'Request an external reviewer; reviewers accept, decline or move a review; review tokens give access.',
     'F13', ['POST /{p}/requestreview', 'POST /{p}/acceptreview', 'POST /{p}/declinereview',
             'POST /{p}/claimreview', 'GET /reviewtoken', 'POST /reviewtoken']),
    ('F15', 'Review history and ratings', 'local',
     'See how a review changed over time; rate the helpfulness of reviews.',
     'F13', ['GET /{p}/reviewhistory', 'GET /{p}/reviewrating', 'POST /{p}/reviewrating']),
    ('F16', 'Review rounds', 'cross-cutting',
     'The chair groups reviews into rounds with their own deadlines and moves reviews between rounds.',
     'F01 F13', ['POST /{p}/reviewround']),
    ('F17', 'Comments and discussion', 'local',
     'PC members and authors comment on submissions, with visibility rules and @-mentions.',
     'F03 F06', ['GET /{p}/comment', 'POST /{p}/comment', 'DELETE /{p}/comment', 'GET /comments',
                 'POST /comments', 'GET /mentioncompletion']),
    ('F18', 'Decisions', 'cross-cutting',
     'The chair records accept/reject decisions; whether authors and PC can see them depends on settings.',
     'F01 F03', ['GET /{p}/decision', 'POST /{p}/decision']),
    ('F19', 'Paper roles: lead, shepherd, administrator', 'cross-cutting',
     'Give a submission a discussion lead, a shepherd, or its own administrator (who then has chair rights for it).',
     'F02 F03', ['GET /{p}/lead', 'POST /{p}/lead', 'GET /{p}/shepherd', 'POST /{p}/shepherd',
                 'GET /{p}/manager', 'POST /{p}/manager']),
    ('F20', 'Share links', 'cross-cutting',
     'Authors create links that let someone without an account view their submission.',
     'F03', ['GET /{p}/share', 'POST /{p}/share', 'DELETE /{p}/share']),
    ('F21', 'Voting', 'local',
     'PC members vote on submissions with tag-based votes; see the vote report.',
     'F08', ['GET /{p}/votereport']),
    ('F22', 'Following and activity', 'local',
     'Follow a submission and see recent activity.',
     'F03 F13 F17', ['POST /{p}/follow', 'GET /events']),
    ('F23', 'Saved searches and formulas', 'local',
     'Save named searches and score formulas; graph formula values.',
     'F07 F13', ['GET /namedsearch', 'POST /namedsearch', 'GET /namedformula', 'POST /namedformula',
                 'GET /graphdata']),
    ('F24', 'Mail templates', 'local',
     'Preview the text of a mail template filled in for a submission or user.',
     'F01 F03', ['GET /mailtext']),
    ('F25', 'Meeting tracker', 'local',
     'Run the PC meeting: track which submission is being discussed; others poll the status.',
     'F07 F08', ['POST /track', 'POST /trackerconfig', 'GET /trackerstatus']),
]

EXCLUDED = {
    'POST /oauthregister': 'OAuth client registration: sign-in plumbing, not a conference feature',
    'POST /oauthtoken': 'OAuth token endpoint: sign-in plumbing',
    'POST /oauthrevoke': 'OAuth revocation: sign-in plumbing',
    'GET /session': 'browser session and CSRF token',
    'POST /session': 'browser UI preferences',
    'POST /reauth': 'browser re-authentication',
    'POST /stashmessages': 'browser message stash between page loads',
    'POST /jserror': 'browser error reporting',
    'POST /cspreport': 'browser security-policy reporting',
    'POST /clickthrough': 'browser agreement banner',
    'POST /dismissalert': 'browser alert banner',
    'GET /searchcompletion': 'autocomplete for the search box (UI helper)',
    'GET /displayfields': 'which columns a search page shows (UI helper)',
    'GET /viewoptions': 'search page display options (UI helper)',
    'POST /viewoptions': 'search page display options (UI helper)',
    'GET /formatcheck': 'PDF format checking: needs an external PDF tool',
    'GET /archivecontents': 'listing inside uploaded archives: file handling detail',
}

ops = list(csv.DictReader(open(HERE / 'operations.csv', encoding='utf-8')))
keys = {f"{o['method']} {o['path']}": o for o in ops}
seen = {}
for fid, *_rest, opl in F:
    for k in opl:
        assert k in keys, f'unknown operation {k}'
        assert k not in seen, f'{k} in {seen[k]} and {fid}'
        seen[k] = fid
for k in EXCLUDED:
    assert k in keys and k not in seen, k
missing = sorted(set(keys) - set(seen) - set(EXCLUDED))
assert not missing, f'unassigned: {missing}'

with open(HERE / 'features.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['feature', 'name', 'kind', 'goal', 'depends_on', 'n_ops', 'n_write_ops', 'operations'])
    for fid, name, kind, goal, dep, opl in F:
        w.writerow([fid, name, kind, goal, dep, len(opl), sum(keys[k]['read_write'] == 'write' for k in opl), '; '.join(opl)])
with open(HERE / 'operation_to_feature.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['method', 'path', 'operation', 'area', 'feature', 'excluded_reason'])
    for k, o in keys.items():
        w.writerow([o['method'], o['path'], o['operation'], o['area'], seen.get(k, ''), EXCLUDED.get(k, '')])
kinds = {}
for _, _, kind, *_ in F:
    kinds[kind] = kinds.get(kind, 0) + 1
print(f'{len(F)} features ({kinds}), {len(seen)} operations assigned, {len(EXCLUDED)} excluded, total {len(keys)}')
