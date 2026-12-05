# Batch 10 (N081–N089): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1, also sysadmin) and Christian Huitema (id 2, not a sysadmin); Scott Shenker is also listed with `admin` in mention completion;
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8), J. J. Garcia-Luna-Aceves (7);
- without a PC role = Eddie Kohler (5, the author of every paper), Van Jacobson (19, external reviewer) and Randy H. Katz (22, no relation to the papers).

Papers are numbered 1, 2, … in creation order. Submissions are blind (the default `author_visibility`). In most tests Estrin is the primary reviewer of papers 1 and 2 and has completed her review of paper 1. She is the "PC reader".

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword or parameter value.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change (for a test with a control, the control's answer must change).
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.
- **Thread** (`topic`): `rev` (review thread, the default), `paper` (submission thread), `dec` (decision thread).

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N081 | 9 | 0 | 6 / 0 / 3 |
| N082 | 9 | 0 | 6 / 1 / 2 |
| N083 | 7 | 0 | 0 / 0 / 7 |
| N084 | 9 | 0 | 4 / 0 / 5 |
| N085 | 8 | 0 | 0 / 1 / 7 |
| N086 | 9 | 0 | 4 / 3 / 2 |
| N087 | 9 | 0 | 8 / 1 / 0 |
| N088 | 6 | 0 | 6 / 0 / 0 |
| N089 | 9 | 0 | 9 / 0 / 0 |
| **Total** | **75** | **0** | **43 / 6 / 26** |

- 84 written; run 1 kept 77. Fixes and drops are in `iterations.md`. 7 tests kept in run 2 were left out to keep at most 9 per feature (`DROPPED` in `make_tests.py`; their behaviour is recorded below). Final run: 75 of 75 kept. No pending tests.
- No invariant tests: every answer in this batch is deterministic and none comes from an arbitrary algorithm.

## Registry notes (`features_batch.json`)

All comment operations (`GET/POST/DELETE /{p}/comment`, `GET/POST /comments`, `GET /mentioncompletion`) belong to F17. So no feature of this batch owns an operation. They are linked through keys, parameter values and keywords:

| Feature | Registers |
|---|---|
| N081 | `in`: `response_active`, `response` (the setting, and also the comment key naming a round); values `c=^response$` on `POST`/`GET`/`DELETE /{p}/comment`; `out`: `comment(s[]).response`, `comment(s[]).draft`, `settings.response_active`, `settings.response[].id/open/done/grace` |
| N082 | `in`: nested `response[].name/condition/wordlimit/hard_wordlimit/instructions`; values `c=^[A-Za-z0-9]+response$` (named rounds, e.g. `R2response`) on `POST`/`GET /{p}/comment`, `response=…` on `POST /{p}/comment`; `out`: `comment.word_count`, `comment.overlong.text`, `comment.truncated.text`, `comments[].word_count`, `settings.response[].name/condition/wordlimit/hard_wordlimit/instructions` |
| N083 | `in`/`out`: `comment_author`, `comment_author_initiate` (and `settings.`); `out`: `comment(s[]).by_author` |
| N084 | value `topic=…` on `POST /{p}/comment` (form parameter); `out`: `comment(s[]).topic` |
| N085 | `in`/`out`: `comment_allow_always`, `comment_visibility_reviewer` (and `settings.`) |
| N086 | `in`: `docs`, nested `docs[].content/content_base64/mimetype/filename`; value `dt=^comment-` on `GET /document`; `out`: `comment(s[]).docs[].filename/mimetype/size/hash` |
| N087 | `in`: `content` (`content=false`); values `if_unmodified_since`, `dry_run`, `tags` on `POST /{p}/comment`, `dry_run` and `if_unmodified_since` on `POST /comments`, `q` on `GET /comments`; `out`: `status_list[].valid/change_list/pid/conflict`, `comments[].pid`, `comment(s[]).tags` |
| N088 | value `p=…` on `GET /mentioncompletion`; `out`: `mentioncompletion[].s/sm1/au/pri/admin` |
| N089 | keywords `cmt:`, `aucmt:`, `anycmt:` |

- **Why `topic` is a form parameter.** The JSON key `topic` already belongs to N018 (submission topics). A JSON body with `topic` works on the reference too, but it would be credited to N018. So N084 tests send the comment as form parameters (`text`, `visibility`, `topic`), which the API also accepts. A query-string `topic` next to a JSON body is ignored (probe).
- **Why `POST /comments` uses a raw JSON body.** A JSON array of comment objects is the operation's normal body. The tests send it with `raw` and content type `application/json` because runner2 replaces `${cid}` by a string, and HotCRP refuses a string `cid` ("Parameter error", field `cid`). In a raw body the saved number can be inserted unquoted. The request on the wire is the same as a `json` step. The body type is **not** registered (a JSON array is F17's normal body). Each `POST /comments` test links to N087 through a batch parameter it introduces: `dry_run` (`1`, `if_error`, `if_warning`) or `if_unmodified_since`.
- **`GET /mentioncompletion` with a paper** is registered to N088 as the value `p=…`. Without `p` the call is credited to F17 (the list is then the PC only).
- **`has:` belongs to N080**, so `has:response` (N081-10) is credited to N080 and linked to N081 through its set-up. `response:any` also works on the reference but was not used.
- **Keys from earlier features:** `draft` (F03), `blind` (N077), `tags` (F08), `dry_run` (N001), `if_unmodified_since` (N006), `word_limit` (N017), `topic` (N018). `conflict` (N006), `dry_run` and `change_list` (N001), `_raw` (N011), `valid` (F01) are compared without being registered again.
- **Registered but not used by a kept test:** `response[].instructions` and `settings.response[].instructions` (display text), `settings.response[].id/open/done/grace` (their test N081-11 was trimmed), `comments[].tags`. The construction rules of batch01–09 and the pilot are unchanged with this fragment (0 errors, offline check).

## Cross-cutting surprises

- **A PC member who has not completed a review of the paper sees no review-thread comments** once the paper has a review (Varghese, Diot: empty `GET /comments`). This follows the PC's review visibility (N052, default `after_review`). Submission-thread (`paper`) comments are visible to them, and decision-thread comments once decisions are visible to reviewers. The F17 spec's example (a PC member without a review reads `rev` comments) holds only while the paper has no review.
- **An unassigned PC member (Diot) may not comment** on a paper whose reviews he cannot see (400). An assigned member who has not reviewed yet may (N084-08). In one probe with reviewing closed and `comment_allow_always` on, such a member's comment was saved on the `paper` thread without asking.
- **Authors read `au` comments once reviews are visible to them** (`review_visibility_author`), whether `comment_author` is on or not. `comment_author` only lets them *write*. So the catalogue's N083 example ("with comment_author on … the author lists au comments") is true but does not depend on the setting.
- **An `au` comment on the submission thread reaches the author even while reviews are hidden from her** (N084-05).
- **Identity:** on a blind paper the PC sees responses and author comments without `author_email`; the author sees reviewers' comments without `author_email` (`author_pseudonym` like "Reviewer A" is display text, not compared).

## N081 Author responses

- Settings: `response_active` (default false) and `response`, an oblist. The unnamed round always exists (`id` 1, `name` ""), defaults: `open`/`done` empty, `grace` 0, `condition` "all", `wordlimit` 500, `hard_wordlimit` 0, default instructions. Dates are reported as `"2020-01-01 00:00:00 -0500"`.
- `POST /{p}/comment?c=response` by the author: creates or updates the paper's single response of that round. Visibility is always `au`, topic `rev`. `comment.response` is `"1"` for the unnamed round (the round's id, as a string). The first save answers `change_list` `["new","text","visibility"]`, later ones `["text"]`.
- **Drafts:** `draft: true` (JSON key; F03 owns the key name) saves a draft. Drafts are hidden from reviewers. The chair sees them with `draft: true`. A later save without `draft` submits it. The author reads her draft with `GET /{p}/comment?c=response`.
- **Who may respond:** the paper's authors and chairs. A PC member → 400, no field. **A chair may write the response even without any open round** (paired run of an early test), and the comment keeps the author as `author_email` when the chair edits an existing response (probe). When the chair creates it, `author_email` is the chair's.
- **Timing:** before `open` → 400 ("currently closed"); after `done` → 400; `grace` extends `done` (`"100000 days"` accepted). With `response_active` false → 400 (message about the deadline). A round with `open` and no `done` stays open. In all closed cases a response already submitted stays visible to reviewers.
- Responses can be written whether or not reviews are visible to the author, and on a paper with no review at all (probe).
- `has:response` (N080's `has:`) finds papers with a submitted response; a draft does not count.
- The chair's and reviewers' copy of a response carries `tags` like `response#0`, `unnamedresponse#0` / `R2response#0` (internal; not compared).
- Dropped after run 2 (kept, behaviour as described): N081-04 (draft then submit), N081-06 (start moved into the future → edit refused), N081-11 (GET /settings report).

## N082 Multiple response rounds and limits

- New rounds: `{"id": "new", "name": "R2", ...}` (ids 2, 3, … are assigned). Selectors `c=R2response`, or `response: "R2"` in the JSON body, or `response=R2` as a parameter without `c`. `c=response` together with `response=R2` → 400 "Parameter conflict with `c`", field `response`. An unknown round (`c=R9response`) → 404, field `response` (dropped test N082-11).
- **`hard_wordlimit`: an over-long response is saved (`ok: true`), cut at the limit.** The answer's text is the first 10 words (followed by a space), `word_count` is the full count (11), `overlong.text: true`, `truncated.text: "hard"`. **This differs from the catalogue**, which expected `ok: false`.
- **`wordlimit` (soft):** the response is saved whole. Reading it (`GET`, default `word_limit=soft`) gives the text cut at the limit, `truncated.text: "soft"`, `overlong.text: true`; reviewers' `GET /comments` is cut the same way. `word_limit=hard` returns the whole text, still `overlong` (dropped test N082-04).
- `condition` (a search): a paper that does not match takes no response in that round (400, no field).
- Each round has its own `open`/`done`.
- Settings: duplicate names → fields `response/1/name` and `response/3/name`; a name that is not a single tag ("bad name!") → field `response/1/name` (probe).

## N083 Author discussion comments

- `comment_author` on (and reviews visible to the author): the author may post ordinary comments. They are saved with visibility `au` whatever she asks for (`rev` → `au`), `by_author: true`. Ordinals of `au` comments are `A1`, `A2`, … (ordinary ones `1`, `2`, …; not compared).
- With `comment_author` on but reviews hidden from the author, her comment → 400 (dropped run-1 test N083-07: refused without the setting too, so not linked).
- `comment_author_initiate`: the author may start an exchange on a paper with no `au` comment. Without it (probe) the author's comment on such a paper → 400.
- Another user (not an author) → 404 on the paper.
- The author may edit her own comment (dropped run-1 test N083-08: the comment can only exist with `comment_author` on, so the paired run had no comment ID).

## N084 Comment threads

| Thread | Readers (observed) |
|---|---|
| `rev` | those who can see the reviews (reviewers after completing their review, chairs; authors for `au` comments once reviews are visible to them) |
| `paper` | anyone who can see the paper and the comment's visibility: a PC member without a review; the author for `au` comments even with reviews hidden |
| `dec` | those who can see the decision: chairs; the PC once `decision_visibility_reviewer` is `yes` (even without reviewing); the author for `au` comments once the paper has a decision visible to her |

- A PC member who cannot see the decision may not post on the decision thread: 400 ("Action not available"), no field. A chair may.
- An unknown `topic` is ignored; the comment goes to `rev` (dropped test N084-07).
- Editing only the thread reports `change_list: ["topic"]`.

## N085 Comment timing and reviewer access

- With `review_open` false: chairs may still comment; PC reviewers, unassigned members and external reviewers may not (400, also for editing their own comment). `comment_allow_always: true` lets reviewers (PC and external) comment and edit again. It does not let the author comment.
- `comment_visibility_reviewer`:
  - `if_reviewers_visible` (default): a reviewer sees other reviewers' comments only if reviewer identities are visible to her. With `review_identity_visibility_pc`/`_external` set to `never`, a PC reviewer and an external reviewer who have completed their reviews see no comments.
  - `yes`: they see them, without the author's identity. External reviewers still do not see `pc` comments.
  - It did **not** change anything for a reviewer who cannot see the reviews at all (an external reviewer before reviewing, or with `review_visibility_external: never`; probes).
- Unknown value → field `comment_visibility_reviewer`. Dropped run-1 test N085-06 (switching back to the default) could not be linked.

## N086 Comment attachments

- JSON `docs`: a list of `{content | content_base64, mimetype, filename}`. The answer's `comment.docs[]` has `filename`, `mimetype`, `size`, `hash` (`sha2-` + SHA-256 of the content), `siteurl` and `docid` (not compared). `change_list` includes `attachments`.
- An edit without `docs` keeps the attachments; `docs: []` removes them (`change_list: ["attachments"]`, no `docs` key left, the file is then 404).
- **Fetching:** `GET /document?p=1&dt=comment-c<ordinal>&file=<filename>` (or `doc=paper1/comment-c<ordinal>/<filename>`, the `siteurl` without `doc/`). The name uses the comment's **ordinal**, not its cid: `comment-c1` for the first review-thread comment, `comment-cA1` for the first `au` comment. `docid` with `p` → 404 field `docid`. A missing `file` → 404.
- Attachments follow the comment's visibility: the author fetches `au` comment attachments; a reviewers-only attachment is 404 for her and for a PC member who cannot see the review thread; chairs and the reviewer fetch it.
- A `docs` entry without `filename` made the reference fail with an internal error (not tested; probe only).
- A new comment with empty text and `docs: []` → 400, field `text`.

## N087 Comment editing tools

- `POST /comments` (JSON array): best effort. `status_list[]` per item (`valid`, `change_list`, `pid`, `cid`, `conflict`), `comments[]` the saved comments (`null` for refused items), `message_list[].landmark` = item index. An empty item → field `text`. An edit of someone else's comment → refused for that item only (`valid: false`). With `dry_run=1` → `comments` omitted, `status_list` still reported. With `dry_run=if_error` or `if_warning` the valid items are saved as usual and the answer carries no `dry_run` key.
- Batch-wide `if_unmodified_since` (query) applies to every item; an item's own `if_unmodified_since` overrides it. A conflicting item: `valid: false`, `conflict: true`, `change_list: ["text"]`, and its `comments[]` entry is the **current** comment (not `null`).
- `if_unmodified_since` older than the comment's `modified_at` → 400, `ok: false`, `valid: false`, `conflict: true`, field `if_unmodified_since`, `change_list: ["text"]`, and `comment` holds the current version. Equal to `modified_at` → saved (dropped test N087-05).
- `dry_run=1` on `POST /{p}/comment` → `dry_run: true`, `valid`, `change_list`, no `comment`, and for a new comment no `cid`.
- Comment tags (`tags=foo bar#3`) → `comment.tags` `["bar#3", "foo#0"]` (sorted, with values); `change_list` includes `tags`. A form edit without `text` → 400 field `text`.
- `content=false` leaves out `text` (and `docs`).
- `GET /comments?q=1 2`: comments of all matching papers, by paper, oldest first within a paper.

## N088 Mention completion

- `GET /mentioncompletion?p=1`: first the paper's participants the caller may name (`s`, `pri: 1`): authors (`au: true`) when the paper is not blind, then the reviewers whose identity the caller may see (the caller herself left out). Then the whole PC (`sm1`), alphabetical by first name, with `admin: true` for Jane Chair, Christian Huitema and Scott Shenker.
- Blind paper: no author entry. The author (no PC role) gets an empty list. The external reviewer gets the PC only. Randy Katz (no role, no relation) also got the PC list (probe).
- The chair's list started with an extra `{"s": "Reviewer A", "pri": 1}` entry before Estrin's (probe; not tested).
- Names are the users' fixture names.

## N089 Comment search

- `cmt:any` — at least one visible comment, not counting responses; `cmt:>=N`; `cmt:NAME` (name/email of the comment's writer; `cmt:estrin>=2` combined form found nothing with one comment); `aucmt:any` / `aucmt:>=1` — comments visible to authors; `anycmt:` counts responses too. `-cmt:any` negates.
- Only comments the searcher can see count: a PC member without reviews finds papers with submission-thread comments; the author (with reviews visible) finds papers with `au` comments.
- Odd values (probes, not tested): `cmt:none` found nothing and `cmt:0` found every paper on a set where every paper had a comment; `has:cmt`, `has:aucmt`, `has:anycmt` behave like `…:any`.

## Untestable or not tested

- The default refusals that no setting turns on: an author's comment without `comment_author`, a PC comment with reviewing closed without `comment_allow_always`, the external reviewer's view under the default `comment_visibility_reviewer`. Each is the same with and without the feature's set-up, so the paired check cannot link it. They are observed as the paired-run answers of kept tests and described above.
- Multipart uploads (`attachment:N`, `attachment:N:file`); runner2 sends no multipart bodies. `attachment:N:upload` with `POST /upload` was not tried.
- `review_token`, `notify`, `blind` on comments, `DELETE /{p}/comment?c=response`.
- Display text: `author`, `author_pseudonym`, `modified_at_text`, `instructions`, message wording.

## Regression check

- `runner2.py pilot` after the final run: **68 of 68** reproduced. batch01–09 were not run.
