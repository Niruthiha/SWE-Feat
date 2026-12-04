# Catalogue of new features (draft, 2026-12-04)

## What this is

The experiment has a coding agent rebuild a conference review system, modelled on HotCRP, one feature at a time. The agent works only through the system's HTTP API and never sees HotCRP's code. Ten features are already built: F00, F01, F02, F03, F07, F08, F13, F17, F06, F11 (see `specs/`). This catalogue lists the **new** features to add on top of them, in build order. They are N001 to N104, one row each in `catalogue.csv`.

**What counts as a feature here:**
- **User-level:** a behaviour a HotCRP user or chair would name as one capability, such as "final versions after acceptance".
- **Testable through the API:** at least one API answer (a status, `ok`, or a named field) differs once the feature exists. Each row's `testable_by` column gives one such check.
- **Grouped the way HotCRP groups it.** A feature is split only where HotCRP itself separates the parts: separate settings, separate API operations, separate assignment actions, or separate families of search keywords. Each feature should give about 4 to 10 distinct behaviours to check.

**Kinds:**
- `local`: the feature mostly adds new operations or fields.
- `cross-cutting`: the feature changes how earlier features answer. For example, a visibility setting changes what paper, review and comment reads return.

**Sources:** public material only:
- `openapi.json` and the `apidoc/*.md` files;
- the settings descriptions (`settingdescriptions.json`);
- the lists of assignment actions (`assigners.json`), search actions (`searchactions.json`) and automatic assignment methods (`autoassigners.json`);
- the search-keyword help page (`help_keywords.txt`).

The `source` column names the file or files each row comes from.

## Counts

| | Count |
|---|---|
| **Total new features** | **101** (104 drafted; tracks N090–N092 dropped, see the end of this file) |
| Local | 56 |
| Cross-cutting | 45 (45%) |
| Size S | 27 |
| Size M | 62 |
| Size L | 12 |

Size is relative effort: S is about one setting or operation with a few rules; L reaches across several earlier features or has many rules.

**About the count.** Grouping the features the way HotCRP does gave 104; three track features were then dropped (2026-12-04), leaving 101. I did not pad the list to reach a number. Several candidates were folded into related features or excluded instead (see the end of this file).

## Build order, in batches

Batches run from 4 to 10 features. Each batch follows one HotCRP area, and areas differ in size. Cross-cutting features appear in 11 of the 13 batches; the search batch (3) and the last batch (13) have none.

### Batch 1 — Settings and the submission lifecycle (N001–N010; 5 cross-cutting)
N001 settings dry runs · N002 registration deadline, grace, update freeze · N003 withdraw and revive · N004 chair status changes and status search · N005 contacts and co-author accounts · N006 submission edit safeguards · N007 bulk submission import · N008 submission anonymity · N009 collaborators and conflict suggestions · N010 conflict types and chair conflict control

*Why this split:* HotCRP has separate settings for deadlines (`submission_*`), anonymity (`author_visibility`) and conflict collection (`sf_pc_conflicts`, `sf_collaborators`). Withdraw/revive and contacts are their own assignment actions, and `/papers` is its own operation.

### Batch 2 — Submission form: documents, fields, topics (N011–N020; 5 cross-cutting)
N011 documents · N012 document versions · N013 PC early access to drafts and documents · N014 custom submission fields · N015 field visibility and conditions · N016 extra document fields · N017 word and count limits · N018 topics · N019 author certification · N020 submission classes

*Why this split:* Documents have their own operations (`/upload`, `/document`, `/documentlist`). Within the submission form (`sf`), HotCRP keeps separate component groups: value types, visibility and conditions, limits, and document types. Topics (`topic`) and classes (`submission`) are separate settings.

### Batch 3 — Search language and search actions (N021–N030)
N021 operators · N022 title, abstract and author keywords · N023 tag search extensions · N024 search collections · N025 review assignment search · N026 review score search · N027 sorting and grouping · N028 display fields · N029 tag search actions · N030 paper information downloads

*Why this split:* each feature is one section of HotCRP's own keyword help (Basics, Title/Abstract/Authors, Tags, Reviews, Display) or one menu of search actions (Tag, Download › Paper information).

### Batch 4 — Tag administration and voting (N031–N040; 3 cross-cutting)
N031 chair-only and read-only tags · N032 hidden tags and tags on conflicted papers · N033 bulk tagging · N034 ordered tags · N035 copy, rename, clear tags · N036 tag annotations · N037 tag colors · N038 allotment voting · N039 approval voting and vote reports · N040 ranking tags

*Why this split:* these follow HotCRP's tag settings (read-only, hidden, conflict visibility, styles, allotment votes, approval votes, ranks). They also follow its separate tag operations (`/assigntags`, `/taganno`, `/votereport`) and its groups of tag assignment actions.

### Batch 5 — Preferences and assignment tools (N041–N048; 2 cross-cutting)
N041 review preferences · N042 preference range and locking · N043 preference search · N044 bulk preferences · N045 more review assignment actions · N046 assignment options and formats · N047 automatic review assignment · N048 autoassign clean-up methods

*Why this split:* HotCRP keeps these apart. Preferences have their own operation (`/revpref`), their own settings (`preference_*`) and a keyword family (`pref:`). The other parts are separate assignment actions, `/assign` options, and separate autoassign methods.

### Batch 6 — Review rounds, form and visibility (N049–N058; 5 cross-cutting)
N049 review rounds · N050 review deadlines · N051 custom review form · N052 PC review visibility policy · N053 reviewer identity visibility to PC · N054 chair review administration · N055 review versions and edit conflicts · N056 review history · N057 bulk reviews and review selection · N058 offline review forms

*Why this split:* in the settings, rounds/deadlines (`review`), the review form (`rf`), and the PC visibility settings (`review_visibility_pc`, `review_identity_visibility_pc`) are separate. `/reviewhistory`, `/reviews` and the text form format are separate API parts.

### Batch 7 — External reviews, metareviews, ratings (N059–N066; 6 cross-cutting)
N059 external review requests · N060 accepting and declining · N061 PC proposals · N062 requester-approved subreviews · N063 external reviewers' view of other reviews · N064 metareviews · N065 review ratings · N066 review downloads

*Why this split:* request, accept and decline are separate operations. Proposals (`review_proposal`), subreview approval (`review_proposal_editable`), external visibility, metareview identity and ratings (`review_rating*`) are separate settings. Review downloads form one search-action menu.

### Batch 8 — Paper roles and conflict visibility (N067–N072; 5 cross-cutting)
N067 discussion leads · N068 shepherds · N069 submission administrators · N070 automatic lead and shepherd assignment · N071 conflict search and visibility · N072 conflicted PC members' access to papers

*Why this split:* lead, shepherd and manager each have their own GET/POST operations and assignment actions. Automatic lead and shepherd assignment are separate autoassign methods. `conflict_visibility` and `submission_visibility_conflict` are separate settings.

### Batch 9 — Decisions and what authors see (N073–N080; 7 cross-cutting)
N073 decisions · N074 decision search · N075 decision visibility · N076 authors see their reviews · N077 review anonymity · N078 review field visibility and conditions · N079 revealing authors of accepted papers · N080 final versions

*Why this split:* decisions have their own operations, actions and `dec:` keywords. Each visibility rule is its own setting in HotCRP (`decision_visibility_*`, `review_visibility_author`, `review_blind`, `rf` visibility, `accepted_author_visibility`). Final versions have their own `final_*` settings.

### Batch 10 — Author responses and discussion rules (N081–N089; 5 cross-cutting)
N081 author responses · N082 multiple response rounds and limits · N083 author discussion comments · N084 comment threads · N085 comment timing and reviewer access · N086 comment attachments · N087 comment editing tools · N088 mention completion · N089 comment search

*Why this split:* responses have their own settings (`response_active`, `response`). Author comments (`comment_author*`) and the other comment settings are separate. Threads, attachments and `/comments` batching are separate parts of the comment API. `/mentioncompletion` is its own operation, and `cmt:` is its own keyword family.

### Batch 11 — Submission and review terms (N093; 1 cross-cutting)
N093 clickthrough terms

*Why this split:* clickthrough terms have their own settings and operation (`/clickthrough`). The track features first planned for this batch (N090–N092) were dropped; see "Candidates excluded".

### Batch 12 — Saved searches, formulas, automation (N094–N099; 1 cross-cutting)
N094 named searches · N095 formulas in search · N096 named formulas · N097 graph data · N098 automatic tags · N099 discussion order

*Why this split:* `/namedsearch`, `/namedformula` and `/graphdata` are separate operations. Automatic tags (`automatic_tag`, search plus value formula) is one setting. Discussion order is its own autoassign method.

### Batch 13 — Meetings, notifications, mail, sharing (N100–N104)
N100 meeting tracker · N101 tracker configuration · N102 following and activity · N103 mail template preview · N104 share links

*Why this split:* each feature is one HotCRP API area: tracker (`/track`, `/trackerconfig`), notifications (`/follow`, `/events`), `/mailtext`, and `/share`.

## Candidates excluded

| Candidate | Reason |
|---|---|
| **Tracks (N090–N092: who sees which papers, review permissions, track administrators)** | Dropped 2026-12-04. Tracks match PC members by their *user tags*, and no API operation sets user tags (checked: `POST /account` only disables, enables or emails an account; `GET /user`, `/pc` and `/whoami` only read; none of the 46 assignment actions targets users; the docs mention user tags only as something read, as `color_classes` on lead, shepherd and administrator names). Supporting them would need user tags in the frozen users fixture, which three features don't justify |
| OAuth (`/oauthregister`, `/oauthtoken`, `/oauthrevoke`), `/session`, `/reauth`, `/stashmessages` | sign-in and session plumbing, not conference behaviour |
| `/jserror`, `/cspreport`, `/dismissalert` | browser error reports and UI banners |
| `/viewoptions`, `/searchcompletion`, search `FACET`/`edit:` display | web-page display state and autocomplete |
| `/formatcheck`, setting `format`, search action `get/checkformat` | needs an external PDF tool; checks PDF layout, not conference logic |
| `/archivecontents` | only lists files inside uploaded archives; little logic of its own |
| `/reviewtoken` GET/POST, `requestreview email=newanonymous` | the docs say review tokens live in a session cookie; bearer-token callers cannot use them |
| `/claimreview` | needs several accounts signed in to one browser session |
| Settings `home_message`, `conflict_description`, `submission_edit_message`, `final_edit_message`, `preference_instructions` | text shown on web pages; storing and echoing it adds no logic |
| Settings `site_contact_name`, `site_contact_email`, `conference_url`, `site_url`, `email_default_cc`, `email_default_reply_to` | stored values with no API-visible effect beyond echo (or effects only in sent email) |
| Settings `list_default_view`, `pc_warn_bulk_download`, `preference_shuffle`, `preference_fuzz` | page layout or presentation only |
| Settings `badge`, `tag_emoji` | effect appears only in returned HTML (`tag_decoration_html`), not in a checkable field |
| Setting `sf_author_orcid` | requires a verified ORCID iD, which comes from an outside OAuth service |
| Settings `tag_pc_open`, `tag_admin_open` | their exact effect is not described in the public material; revisit if a definition is found |
| Setting `submission_resubmission` | effect is not described in the public material |
| Autoassign `review_adjust`, cost parameters, `autoassign_review_preference_gadget` | outcomes depend on optimisation details; hard to check without reproducing the algorithm |
| Search actions `get/paper`, `get/final` ZIPs, `get/jsonattach`, `get/jsonrqc`, review ZIP formats | binary bundles or external-format exports; the JSON/CSV/text forms are kept instead |
| Email sending (`notify`, mention and follower emails, mail tool sending) | outcome is an email, not an API answer; only `/mailtext` preview is kept |
| HTTP conditional and range requests on `/document` | HTTP plumbing |
