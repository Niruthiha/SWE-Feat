# Batch 6 (N049–N058): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1) and Christian Huitema (id 2);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8), J. J. Garcia-Luna-Aceves (7);
- without a PC role = Eddie Kohler (5, the author of every paper) and Van Jacobson (19, not an author).

Papers are numbered 1, 2, … in creation order. Most tests use two or three submitted papers by Kohler, with `review_open` true.

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name or search keyword.
- **Paired check:** for a test linked through a set-up step, runner2 runs the test again without that step. The answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N049 | 9 | 0 | 3 / 2 / 4 |
| N050 | 12 | 0 | 0 / 6 / 6 |
| N051 | 9 | 0 | 2 / 4 / 3 |
| N052 | 8 | 0 | 0 / 1 / 7 |
| N053 | 8 | 0 | 0 / 1 / 7 |
| N054 | 8 | 0 | 0 / 1 / 7 |
| N055 | 8 | 0 | 0 / 6 / 2 |
| N056 | 8 | 0 | 8 / 0 / 0 |
| N057 | 10 | 0 | 2 / 7 / 1 |
| N058 | 6 | 0 | 5 / 0 / 1 |
| **Total** | **86** | **0** | **20 / 28 / 38** |

- Every keys-mode test had a key-paired difference, and every setup-mode test a paired difference.
- No invariant tests: no output in this batch is arbitrary. Review IDs and version tags are kept out of the comparison instead.
- Nothing is pending; nothing tested in this batch is left unlinked.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N049 | `in`: `review` (the round list), `review_default_round`, `review_round` (assignment rows), `round` (`POST /{p}/reviewround`); keyword `round:`; `out`: `reviews[].round`, `review.round`, `assignments[].round`, `settings.review[].name`, `settings.review_default_round`. `POST /{p}/reviewround` was already N049's |
| N050 | `in`: `override` and the nested keys `review[].soft`, `review[].done`, `review[].external_soft`, `review[].external_done`; `out`: `settings.review[].soft`, `settings.review[].done` |
| N051 | `in`: `rf` and the JSON keys of the three fields the tests create: `Nov` (Novelty), `Cla` (Clarity), `TopCov` (Topics covered). This is the same approach N014 used for submission fields. `out`: `settings.rf[].name`, `.type`, `.required`, `.values[].symbol`, `review.Nov`, `review.Cla`, `reviews[].TopCov`, `samples[].type`, `samples[].name`, `types[].name`. `GET /reviewfieldlibrary` was already N051's |
| N052 | `in`/`out`: `review_visibility_pc` / `settings.review_visibility_pc` |
| N053 | `in`/`out`: `review_identity_visibility_pc` / `settings.review_identity_visibility_pc` |
| N054 | `in`: `create_users` |
| N055 | `in`: `if_vtag_match` (`conflict` was already registered by N006) |
| N056 | `in`: `expand`; `out`: `versions[].object`, `.status`, `.OveMer`, `.RevExp`, `.reviewer_email` (`pid` is F03's). `GET /{p}/reviewhistory` was already N056's |
| N057 | `in`: `rq` (`GET /reviews`) and `rid` (a review object's own review number, in `POST /reviews`); `out`: `status_list[].valid`, `.pid`, `.conflict`; `values`: `GET /{p}/review r=^[A-Z]+$` (display ordinals) |
| N058 | `content_types`: `POST /review text/plain`, `POST /reviews text/plain` (no keys or fields of its own) |

**Not registered, because earlier features own them:**
- `u`, `p`, `q`, `r`, `email` are neutral;
- `dry_run` is N001's, `format` N028's, `if_unmodified_since` N006's, `review_type` N045's, `reviews[].rtype` N045's.

**How the features without an operation of their own are linked:**
- **N054:** `u` is neutral and `DELETE /{p}/review` is F13's. So a chair's write for another reviewer is linked through `create_users=0`. A careful client writing for an existing reviewer sends it, so that a typing error in the email cannot create an account.
- **N057:** `POST /reviews` is F13's. So bulk tests name each review with `rid` (key-paired: without `rid` the chair would write her own review).

## Cross-cutting surprises

- **`version` is a version tag, not a counter.** For example, 188379 → 196425 → 203846 over three edits, and unrelated values for other reviews. The API description calls it "a counter that increases on every edit". The values differ between resets, so they are never compared.
- **The `rid` in a `POST /review` answer is a string with the ordinal**, for example `"1A"` or `"1r3"` for a draft. Inside `review` it is a number. Neither is compared.
- **`override` works only in a form-encoded `POST /review`.** It is ignored as a query parameter with a JSON body, as a JSON body key ("Ignoring unknown field override"), with the `json` form parameter, and in `POST /reviews`. With form fields (`override=1&OveMer=4`) the chair's change is saved. In a form, `submitted=1` does not submit: the review is saved as a draft. (`ready=1`, the web form's field, does submit; it is not used, because no spec names it.)
- **A per-item `if_vtag_match` in `POST /reviews` is honoured only as a number.** With `0` (a number) the item fails as a conflict. With the version tag sent as a string, it was ignored and the edit was saved. The same string key in a `POST /review` body was ignored too. The query parameter works in both operations.
- **Error `field` names are internal names**, for example `reviewerEmail`, `reviewType`, `review/1/name`, `rf/1/type`. A review field's own errors name its internal id (`s01`, `s02`, …). Those appear only in answers with `ok: true` and are not compared.

## N049 Review rounds

- **The `review` setting is a list of round objects** `{id, name, soft, done, external_soft, external_done}`. By default there is one unnamed round (`id` 1, `name` "").
  - Objects without an `id` are added as new rounds. The unnamed round stays in the list: `settings.review[].name` was `["R1", "R2", ""]`.
  - Round ids are not compared.
- **A review in the unnamed round has no `round` field.** Reviews created after `review_default_round: "R2"` are in R2.
- **`POST /{p}/reviewround`** (form `r`, `round`) answers just `{ok: true}`.
  - An unknown round → 400, field `round`;
  - a PC member → 403, even for her own review.
- **`review_round` in an assignment row** puts the assigned review in that round. The answer gains a `round` column.
- **`round:R1`** finds papers with a review in R1. `round:unnamed` found nothing.
- **Setting errors** (200, `ok: false`):
  - a name with a space → field `review/1/name`, reported twice;
  - `review_default_round` naming an unused round → field `review_default_round`;
  - **`name: "none"` was accepted** (seen in a probe, not tested).
- **Seen in a probe, not tested:** renaming the unnamed round (`{"id": 1, "name": "R1"}`) moved the existing reviews into R1, and R1 became the default round.

## N050 Review deadlines

- **After a round's hard deadline (`done`):**
  - a PC member's edit of her review → 400, no field;
  - a PC member's new review → 400 ("You aren't allowed to review");
  - a chair's edit without override → 400 with a status −5 message whose field is `override`.
- **Only the soft deadline passed:** reviews can still be written (probe).
- **A chair with `override=1` in a form-encoded request** can:
  - edit a member's review;
  - create a review for a member (`u`);
  - write her own review.
- With `dry_run=1`, the answer is `valid: true`, `dry_run: true`, and has no `review`.
- After a chair's overridden edit, the reviewer is still refused.
- **Deadlines are reported** with the site's time zone, including daylight saving: `"2020-01-01 00:00:00 -0500"` but `"2029-06-01 00:00:00 -0400"`.
- **Validation:**
  - a non-date → field `review/1/soft`;
  - soft after done → fields `review/1/soft` and `review/1/done`.
- **Linked through the nested keys `review[].soft` / `review[].done`** (N050-07 … -12): the PC-member refusals, per-round deadlines, the deadline settings and their validation. External deadlines need external reviewers (batch 7).

## N051 Custom review form

- **The `rf` setting** is a list of field objects `{id, name, order, type, description, required, visibility, condition, values, scheme}`.
  - The default fields are `s01` Overall merit, `s02` Reviewer expertise, `t01`–`t03` text fields.
  - **Objects without an `id` are added; `{"id": "s02", "delete": true}` removes a field.**
- **Ids of new fields are not predictable:**
  - a checkbox field got `s99`;
  - a dropdown created after `s02` was deleted reused `s02`.

  So `rf[].id` is never compared.
- **Without an explicit `order`, the new fields' order looked odd:** a checkbox sent first came after a checkboxes field sent second. The tests always send `order`.
- **The default visibility of a new field is `re`** (reviewers only).
- **A field's JSON key is an abbreviation of its name:**

  | Field name | JSON key |
  |---|---|
  | Novelty | `Nov` |
  | Clarity | `Cla` |
  | Topics covered | `TopCov` |

  The full name is accepted on input too, and so was the prefix `Top`.
- **Values:**
  - checkbox → `true` / `null`;
  - dropdown/radio → the symbol (`"B"`);
  - checkboxes → a list of symbols (`["A", "B"]`).
- **Invalid values** (for example `C` for a field with symbols A and B) are not stored. The answer is still `ok: true`, with an error message on the field. A required field left unset keeps the review a draft.
  - **An unchecked required checkbox (`false`) counts as missing.**
- **Removing Reviewer expertise:** a review with only Overall merit is complete, and its objects have no `RevExp` key (absent, not null).
- **`GET /reviewfieldlibrary`** gives `samples` (22 templates) and `types` (radio, dropdown, text, checkbox, checkboxes). A PC member → 403. `legend` and `title` are display text and are not compared.
- An unknown field type → field `rf/1/type`.

## N052 PC review visibility policy

Observed with Estrin and Varghese complete on paper 1:

| Value | Who sees the other reviews of paper 1 |
|---|---|
| `after_review` (default) | members whose own review of the paper is complete |
| `always` | every PC member, including those with no review (`GET /reviews` and `GET /{p}/review`) |
| `never` | nobody but chairs: a member sees only her own review, even when complete |
| `assignment_not_incomplete` | unassigned members, and members whose review is complete; **not** a member with an unfinished assignment on the paper |
| `all_assignments_complete` | members whose own review of the paper is complete (as `after_review`), plus members with **no unfinished assignment anywhere**. A member with no assignments sees everything. A member whose only assignment (paper 2) is complete sees paper 1. A member with an unfinished assignment on paper 2 and no review of paper 1 sees nothing of paper 1 |

**Differs from my first reading:** a complete review of paper 1 was enough to see paper 1 under `all_assignments_complete`, although the member's assignment on paper 2 was unfinished (run-1 test dropped and replaced).

- An unknown value → field `review_visibility_pc`.

## N053 Reviewer identity visibility to the PC

With `review_visibility_pc: always`, so that the reviews are visible:

| Value | Who sees `reviewer_email` (and `reviewer`) of others' reviews |
|---|---|
| `always` (default) | every PC member |
| `never` | chairs only. A reviewer still sees her own email |
| `after_review` | members whose own review is complete. Not an assigned member whose review is not started |
| `if_assigned` | members with a review or assignment on the paper. Not an unassigned member |

- When identities are hidden, `reviewer_email` and `reviewer` are absent, not null.
- **`re:estrin` by a member who may not see identities finds nothing.** The reviewer herself still finds her own paper.
- An unknown value → field `review_identity_visibility_pc`.

## N054 Chair review administration

- **A chair's `POST /review?u=EMAIL`** writes that reviewer's review:
  - a PC member → `rtype` 2;
  - a non-PC user → `rtype` 1 (external);
  - `review_type` sets another type on creation (primary → 4);
  - the reviewer's identity can also be given as `email` in the body (probe).
- **`create_users`:**
  - `create_users=0` with an unknown email → 400, field `reviewerEmail`;
  - without it, the account is created and the review is external (probe; the name is the email).
- **`review_type` on an existing review** → 400, field `reviewType`. A PC member asking for `review_type` → 400, same field (probe).
- A PC member using `u` for someone else → 400, no field (probe; not linkable: `u` is neutral).
- **`DELETE /{p}/review?r=`:**
  - removes the review;
  - `dry_run=1` answers `{valid: true, change_list: ["delete"], dry_run: true}` and keeps it;
  - a second delete → 404, field `r`;
  - a PC member → 403.

## N055 Review versions and edit conflicts

- **`if_vtag_match`:**
  - with the current version tag, the edit is saved;
  - with an older one → 400, `valid: false`, `conflict: true`, two messages with field `if_vtag_match`. The same with `dry_run=1`, which adds `dry_run: true`;
  - **`if_vtag_match=0` succeeds only for a review that does not exist yet.** `r=new` behaves the same: the same conflict answer, field `if_vtag_match`. `r=new` is not linkable (`r` is neutral), so the tests use `if_vtag_match=0`.
- **`if_unmodified_since=0`** on an existing review also gives a conflict, with field `if_unmodified_since`. It is N006's key, so it is not tested here.
- **`DELETE` with an older tag** → 400, `conflict: true`.
- **In `POST /reviews`:**
  - the parameter applies to every item;
  - a per-item `0` works;
  - a conflict gives `ok: false`, with `status_list[].conflict: true`.

## N056 Review history

- **`GET /{p}/reviewhistory?r=`** gives `pid`, `rid` and `versions`, newest first:
  - the current version is a full review object;
  - older versions are `review_delta` objects with `version`, `status` and the fields that differed;
  - **the first version is a delta too**, when there are later ones;
  - with `expand=1`, every version is a full object.
- A review never edited has one full version.
- **Who may read it:**
  - the reviewer and chairs may;
  - another PC member, or the paper's author → 403;
  - an unknown review → 404, field `r`.

## N057 Bulk reviews and review selection

- **`GET /reviews?q=…`** selects papers by search. `rq` filters reviews with review-search syntax:
  - `rq=OveMer:>3` and `rq=re:estrin` work;
  - **`rq=estrin`, `rq=estrin@usc.edu` and `rq=complete` returned nothing.**
- `u=EMAIL` and `u=me` filter by reviewer (probe; not linkable). `rq` with `u` → 400, field `rq`.
- **`rq` never reveals hidden reviews:** a member with no reviews gets `[]`.
- **`POST /reviews`** (JSON array) answers `status_list` (`valid`, `change_list`, `pid`, `rid` as `"1A"`, `conflict`) and `reviews` (`null` for failed items). `ok` is false if any item failed.
- **Items are independent:** the valid item is saved even if another fails.
- **Item errors:**
  - a `rid` of another paper → `valid: false`, field `rid`, no `pid` in the status entry;
  - `pid` 77 → field `paperId`;
  - an invalid score (`OveMer: 9`) is **not** an item failure: the item is `valid: true`, with the score unset (probe).
- **`rid: "new"`** for an existing review → conflict.
- **Display ordinals:** `GET /1/review?r=B` works. Ordinals are given in order of completion; drafts have none (`"rid": "1r3"`). Tested in N057-09 and -10 (linked through the parameter value).

## N058 Offline review forms

- `GET /{p}/review?format=form` (or `GET /reviews?q=…&format=form`) returns the text form as a raw body.
  - With no `r`, it is a blank form for the caller ("(Your choice here)").
  - `format=text` gives a plain rendering.
  - Both contain display text (instructions, the site URL), so they are not compared.
- **A text form posted as `text/plain`** to `POST /review?p=N` or `POST /reviews` is applied:
  - "Ready" in the Review Readiness section submits;
  - choices may be given as the number alone (`4`);
  - **`POST /review` ignores sections for other papers** (warning "Reviews for other submissions ignored");
  - `POST /reviews` applies all sections;
  - a choice outside the values is not stored, with an error message, and the answer is still `ok: true`.
- **N058's tests are linked through the body content type** (`text/plain` to `POST /review` / `POST /reviews`). The reading side (`format=form`/`text`) stays untested: `format` is N028's, and the renderings are display text.

## Formerly pending tests (merged)

runner2 now has three rules that this batch proposed:
- nested request keys `parent[].child`;
- the fragment key `values` (`METHOD /path param=REGEX`);
- the fragment key `content_types` (`METHOD /path content/type`).

The 14 tests first recorded as a pending set (ids with a `P` suffix) are now in `tests.json`, under the next free id of each feature. `pending/` was removed. The answers of all 14 are identical to their pending recordings.

| Old pending id | New id | Linked through |
|---|---|---|
| N050-01P … N050-06P | N050-07 … N050-12 | nested keys `review[].soft`, `review[].done` |
| N057-01P, N057-02P | N057-09, N057-10 | parameter value `GET /{p}/review r=^[A-Z]+$` |
| N058-01P … N058-06P | N058-01 … N058-06 | content type `POST /review text/plain`, `POST /reviews text/plain` |

**One fix while the tests were still pending:** N050-09 (then N050-03P) first set the deadline on round `id` 1. But after adding R1 and R2, those rounds had ids 2 and 3; id 1 was the unnamed round. So the R1 review stayed open (paired 0). The test now sets R1's deadlines in the same request that creates R1.

**Side effect on N050-01, -02, -04 and -05 (the override tests):** their set-up sets the deadline, which is now credited to N050 through the nested keys. Without the deadline, the overridden request gives the same answer, so they first failed the paired check (run 3). Each now carries a **control**: the same request without `override`. The control is refused while the deadline has passed (400, fields `[<absent>, override]`) and accepted without the deadline. The checked answers did not change.

## Untestable or not tested

- `review_default_external_round`, external deadlines, `review_identity_visibility_external`/`_meta`: these need external reviews or metareviews (batch 7).
- The `format=form`/`text` renderings and `formzip`/`textzip` (display text, ZIP).
- `download=1` (bare objects; no feature names `download`).
- `notify`, `disable_users`, `link_fields`, `upload` (`upload` needs N011's `/upload`; not tried).
- A field's `visibility` (`au`, `pconly`, …) and `condition`: authors cannot see reviews before `review_visibility_author` (a later feature).
