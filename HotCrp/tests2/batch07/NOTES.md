# Batch 7 (N059–N066): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1) and Christian Huitema (id 2);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8), J. J. Garcia-Luna-Aceves (7);
- without a PC role = Eddie Kohler (5, the author of every paper), Van Jacobson (19, Lawrence Berkeley National Laboratory) and Randy H. Katz (22, University of California, Berkeley). Van and Randy are the external reviewers.

Papers are numbered 1, 2, … in creation order. Most tests use two submitted papers by Kohler, with `review_open` true, and Estrin and Varghese as primary reviewers of paper 1.

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword or scope.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N059 | 9 | 0 | 5 / 0 / 4 |
| N060 | 9 | 0 | 4 / 0 / 5 |
| N061 | 8 | 0 | 0 / 1 / 7 |
| N062 | 9 | 0 | 0 / 2 / 7 |
| N063 | 9 | 0 | 0 / 2 / 7 |
| N064 | 9 | 0 | 4 / 0 / 5 |
| N065 | 9 | 0 | 9 / 0 / 0 |
| N066 | 9 | 0 | 9 / 0 / 0 |
| **Total** | **71** | **0** | **31 / 5 / 35** |

- Every keys-mode test had a key-paired difference, and every setup-mode test a paired difference. Direct tests that also have set-up steps of their own feature (for example ratings before a rating check) had a paired difference too.
- No invariant tests: no output in this batch is arbitrary. Review numbers are saved and reused, never compared.
- No pending tests.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N059 | `in`: `given_name`, `family_name`, `affiliation` (a new reviewer's account), `reason` (the request's explanation; also used by N060's decline), `review_default_external_round`; action `externalreview`; keyword `ext:`; scope `req`; `out`: `action`, `settings.review_default_external_round`. `POST /{p}/requestreview` was already N059's |
| N060 | `out`: `reason`. Its operations `POST /{p}/acceptreview` and `POST /{p}/declinereview` were already registered |
| N061 | `in`/`out`: `review_proposal` / `settings.review_proposal` |
| N062 | `in`: `review_proposal_editable`, `approvesubreview`; `out`: `settings.review_proposal_editable` |
| N063 | `in`/`out`: `review_visibility_external`, `review_identity_visibility_external` (and their `settings.` fields) |
| N064 | `in`/`out`: `review_identity_visibility_meta`; actions `metareview`, `clearmetareview`; keyword `meta:` |
| N065 | `in`: `user_rating`, `review_rating`, `review_rating_visibility`; keyword `rate:`; `out`: `ratings`, `user_rating`, `settings.review_rating`, `settings.review_rating_visibility`. Its operations were already registered |
| N066 | search actions `get/rev`, `get/revt`, `get/revcsv`, `get/revaucsv`, `get/revdraft`, `get/scores`, `get/revform`, `get/allrevform` |

**Not registered, because earlier features own them:**
- `u`, `p`, `q`, `r`, `email`, `t` are neutral;
- `override` is N050's, `round` and `review_round` N049's, `create_users` N054's, `review_type` and `reviews[].rtype` N045's, `_raw` N011's, `assignments[].action` N029's, `assignments[].email` N044's.

**Registered but not used by a kept test:** `reason` in a request (it only goes into the email); `get/revt`, `get/revform`, `get/allrevform` (text renderings, never compared).

**`approvesubreview` is a web-form parameter, not a documented API key.** It is the only way found to approve a subreview (see N062). It works only in a form-encoded `POST /review`, like N050's `override`.

**Learning a requested review's number.** `requestreview` answers no review number, but `acceptreview` and `declinereview` need one. The tests use a chair's `POST /review?p=1&u=<reviewer>&create_users=0` with the body `{}`. It answers the existing review (`review.rid`) and does not change its status. The same empty request by the reviewer himself turns the review "acknowledged".

## Cross-cutting surprises

- **A PC member may request external reviews only on papers where she has a review assignment.** Primary and optional PC assignments both work. An unassigned PC member gets 403 with no field.
- **`review_proposal: "no"` means PC members may not request at all** (403). My first reading was "requests take effect without approval"; that is `"yes"`.
- **Requested reviewers gain access:** the requested user can read the paper, and it is the only paper his default search returns. After a decline, or while only proposed, he cannot (404).
- **Requesting a PC member makes a PC review (rtype 2).** Likewise, the assignment action `externalreview` for a PC member is answered as `pcreview`.
- **The order of `GET /reviews` is neither by review number nor by reviewer.** It is stable over runs, and it changes as reviews are completed. Recorded as given.
- **Review objects gain `subreview: true`, `my_request: true`, `ratings` and `user_rating`.** These are not compared.
- **`review_site_relative`** in the accept and decline answers sometimes carries a capability token (`&cap=…`). It is never compared.

## N059 External review requests

- `POST /{p}/requestreview` (form `email`, optional `given_name`, `family_name`, `affiliation`, `reason`, `round`, `override`) answers `action`. It gives no review number.
  - `"request"`: the review exists at once: rtype 1, status `empty`, `subreview: true`.
  - `"propose"`: see N061.
  - `"token"`: a chair's `email=newanonymous` creates an anonymous review with a token. Seen in a probe; not tested, because the token is random.
- **Errors:**
  - missing email → 400, field `email`; an invalid email → 400, field `email`;
  - someone already reviewing the paper → 400, field `email`;
  - the paper's author, asked by a PC member → 400, two messages with field `email` ("cannot be asked …"). Asked by a chair → 400, field `email` ("has a conflict"). `override=1` does not help. Probe only: the test was dropped to keep 9 per feature;
  - a user without a PC role, or the author, asking → 403 or 404, no field.
- **New people:** a request for an unknown email creates the account; the name and affiliation are taken from the request. The review is external.
- **Keywords and scopes:**
  - `ext:any`, `ext:>0`, `ext:1`, `has:ext` and `ext:van` find papers with external reviews; `ext:none` finds the others;
  - `re:van` finds the requested reviewer;
  - **`t=req` lists the papers on which the caller requested a review**, not those where she is merely assigned. A chair's `t=req` lists her own requests only.
- **Rounds:** `review_default_external_round` (a round name in use; otherwise field `review_default_external_round`) puts requested reviews in that round. PC reviews stay in the default round. The `round` parameter of a request overrides it (probe).
- **The assignment action `externalreview`:**
  - a user without a PC role gets an external review;
  - a PC member gets a `pcreview`;
  - the author is refused (403: "conflicted").

  `clearexternalreview` exists too (answered as `clearreview`); it is not registered or tested.

## N060 Accepting and declining

- **`POST /{p}/acceptreview?r=<numeric id>`** answers `action: "accept"` and `review_site_relative`.
  - By the reviewer: the status becomes `acknowledged`. Accepting twice is fine.
  - **By a chair:** `ok: true`, `action: "accept"`, but the status stays `empty` (probe).
  - By anyone else (another external reviewer, the requester) → 403, field `r`.
  - A missing or non-numeric `r` (an ordinal such as `A`) → 400, field `r`. An unknown review → 404, field `r`.
- **`POST /{p}/declinereview?r=…&reason=…`** answers `action: "decline"`, `reason` and `review_site_relative`.
  - The review disappears from `GET /reviews`, and the reviewer loses access to the paper.
  - Declining again without a reason echoes the first reason.
  - A primary (or secondary) review → 403, two messages with field `r`. A submitted review → 403, field `r`. The requester declining for the reviewer → 403, field `r`.
- **Accepting a declined request reinstates it** (`acknowledged`, the same review number).
- **Re-requesting a declined reviewer:**
  - a PC member → 400, two messages with field `email` ("has declined", plus the reason);
  - a chair without override → 400, fields `email`, `email`, `override`;
  - a chair with `override=1` → `action: "request"`. The new review has a new number.

## N061 PC proposals

| `review_proposal` | A PC member's request |
|---|---|
| `no` | 403, no field |
| `yes` | `request`, even for a person with a potential conflict |
| `approval_required` | `propose` |
| `approval_required_potential_conflict` (default) | `request`, but `propose` for a person with a potential conflict |

- **Potential conflict:** a paper whose author was given the affiliation "UC Berkeley" made Randy Katz ("University of California, Berkeley") a potential conflict. The proposal message says so.
- **A proposal creates no review.** It is not shown in the chair's `GET /reviews`, and the proposed person cannot read the paper.
- The chair's own request for the proposed person takes effect (`request`). Chairs never propose.
- An unknown value → field `review_proposal`.
- **Not tested:** where a chair sees pending proposals. No API listing was found. (In a probe, the proposer's `t=req` included the paper, but the chair had also requested a review there.)

## N062 Requester-approved subreviews

| `review_proposal_editable` | An external review requested by a PC member, once submitted |
|---|---|
| `no` (default) | `complete`. The requester cannot edit it (403) and sees it only under the usual rules |
| `yes` | `complete`. The requester may edit it, and sees it even before her own review is complete |
| `approval_required` | `delivered`, with no ordinal. The requester sees and may edit it |
| `approval_private` | as `approval_required` in every probe |

- **Approval:** `approvesubreview=1` in a form-encoded `POST /review?p=…&r=…`, by the requester or a chair → status `approved`.
  - Another PC reviewer → 403, field `r` ("not yet ready for others to see").
  - JSON `approved`/`approve` are ignored with a warning; `status: "approved"`, `ready` and `submitted` change nothing.
- **A delivered review is hidden from other PC reviewers**, even ones whose own review is complete. In probes it stayed hidden after approval too, and after the requester completed her own review, under both `approval_required` and `approval_private`. The difference between the two values was not found.
- An edit by the external reviewer keeps an approved review approved (probe).
- An unknown value → field `review_proposal_editable`.

## N063 External reviewers' view of other reviews

- **`review_visibility_external`:**
  - `after_review` (default): after completing his review, the external reviewer sees the other complete reviews;
  - `never`: he sees only his own. `GET /{p}/review` of another review → 403, no field. A score search (`ovemer:4`) finds nothing.
  - **With `never`, `re:varghese` still found the paper** (identity visibility left at its default). Probe only; not tested.
- **`review_identity_visibility_external`:**
  - `after_review` (default): `re:varghese` finds nothing before he completes his review;
  - `never`: the other reviews appear without `reviewer_email`, and `re:` finds nothing;
  - `always`: `re:varghese` finds the paper even before he completes his review.
- The choices are only `never`, `after_review`, `always`. `if_assigned` is refused, and so is any unknown value.

## N064 Metareviews

- **The action `metareview`** gives a PC member a review with rtype 5. A user without a PC role → 403. A chair can also create one with `review_type: "metareview"` in `POST /review` (N045's key; probe).
- **A metareviewer reads the paper's other reviews before writing her own**, including empty assignments. An unassigned PC member sees none.
- A submitted metareview is `complete`, rtype 5, and gets an ordinal like other reviews.
- **`clearmetareview`:** removes an untouched metareview; the answer row says `clearreview`. After the metareviewer has written → 403, no field.
- **`meta:any`** (and `meta:>0`, `has:meta`, `meta:<name>`) finds papers with a metareview.
- **`review_identity_visibility_meta`**, with `review_visibility_pc: always`:

  | Value | An unassigned PC member | A PC member with an unfinished assignment on the paper |
  |---|---|---|
  | `never` | no `reviewer_email` | no `reviewer_email` |
  | `after_review` | no | no |
  | `if_assigned` | no | sees it |
  | `always`, `default` | sees it | sees it |

  An unknown value → field `review_identity_visibility_meta`.

## N065 Review ratings

- **`POST /{p}/reviewrating?r=…`** with form `user_rating` answers `ratings` (aggregate) and `user_rating` (the caller's).
  - Each is `"none"`, one flag (a string) or a list of flags.
  - Several flags are space-separated. A bitmask works too (`2` → `needswork`). `none` clears the caller's rating.
  - An unknown flag or a missing `user_rating` → 400, field `user_rating`.
  - The review's author → 403, no field.
  - `clearall`: a chair → everything `none`; a PC member → 403.
- **`GET /{p}/reviewrating`:**
  - a rater gets both fields;
  - a chair who has not rated gets `user_rating: "none"`;
  - a PC member who cannot see the review → 403, field `r`; the paper's author → 404, field `r`;
  - the review's author, under the default `review_rating_visibility: "limited"`, got neither field with one rater, and the aggregate with two raters (probe);
  - with `"yes"` she gets the aggregate of a single rating, without `user_rating`;
  - with `"no"` she gets nothing; a rater still gets the aggregate (probe).
- **`review_rating: "no"`:** rating → 403. `GET` answers `ok: true` with no rating fields.
- **`review_rating: "pc"` (default) vs `"all"`:** an external reviewer who completed his review could rate under both. The difference was not found, and the run-1 test was dropped.
- **`rate:`:**
  - `rate:good`, `rate:+`, `rate:short`, `rate:vague`, `rate:bad`, `rate:-` and `rate:any` match. **`rate:none` also matched** a paper whose other review had no rating;
  - a PC member who cannot see the reviews finds nothing.
- Review objects in `GET /reviews` carry `ratings`/`user_rating` (not compared).

## N066 Review downloads

- The downloads are GET search actions (`GET /searchaction?action=…&q=…`). A `POST` → 405.
- **`get/scores`:** CSV with columns `paper,title,review,reviewername,email,<score fields by JSON key>`, one row per complete review the caller may see. `review` is the ordinal label (`1A`).
  - Drafts are left out. A search whose only review is a draft → JSON `ok: true` with the message "Nothing to download".
  - With identities hidden (`review_identity_visibility_pc: never`), a PC member's CSV has no `reviewername`/`email` columns.
- **`get/revcsv`:** CSV with every field, headed by the field names ("Overall merit", …), text fields included. **`get/revaucsv`:** the author view, without reviewer columns or PC-only fields.
- **Who may download:**
  - a PC member who can see none of the reviews → 400, one message per paper, no field. A reviewer who can see some gets those (the text download then begins "Some reviews are missing");
  - users without a PC role (the author, an external reviewer) → 405;
  - `get/revdraft` is for chairs: a PC member → 405.
- **Text downloads** (`get/rev`, `get/revt`, `get/revdraft`, `get/revau`, `get/revform`, `get/allrevform`) are `text/plain` renderings, and `get/revz` is a ZIP. They contain the conference name, score descriptions and, in forms, the site URL. They are never compared; only the status is checked.
  - `get/revform` gives the caller's own forms (blank ones for papers without a review);
  - `get/allrevform` gives every review's form.

## Untestable or not tested

- Anonymous review tokens (`newanonymous`, `review_token`): the token is random. `GET`/`POST /reviewtoken` and `POST /{p}/claimreview` need a session cookie; the reference is used with bearer tokens.
- The request's `reason` and the email texts (no email is visible through the API).
- Where proposals are listed for the chair, and how a chair denies one.
- The difference between `review_proposal_editable` `approval_required` and `approval_private`, and between `review_rating` `pc` and `all`.
- The exact rule of `review_rating_visibility: "limited"` (one probe: hidden with one rater, shown with two).
- External review deadlines (`review[].external_soft`/`external_done`): nested keys of N049's setting (pending rule 1 of batch 6). Not tried.
- Text renderings of downloads (display text).
