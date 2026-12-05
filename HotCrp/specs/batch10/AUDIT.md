# Batch 10 audit (N081–N089)

This is an independent audit. Each spec was checked against the recorded answers (`tests2/batch10/evidence/`), read with SHARED.md, the F* base specs and batches 1–9. Then the claims were probed on the reference. Every probe started from a fresh users-only state, with the reference lock held. Probe scripts were kept outside the repo.

## Reconciliation with the recorded answers

All 75 tests were checked. **No recorded answer disagrees with its spec, and none is left unexplained.** Two tests are explained by a different rule than the spec gave, and the specs now give the right rule:
- N086-01 (`["new", "text", "visibility", "attachments"]`) and N087-07 (`[..., "visibility", "tags"]`) contradicted N081's general rule that `change_list` is sorted alphabetically. The rule was replaced by the observed fixed order (see N081).
- N085-03 is correct only because `comment_author` is off. Its purpose line ("comment_allow_always does not let the author comment") is misleading; see N085.

## N081 · Author responses

- `DELETE /{p}/comment?c=response`: **confirmed**. Same permissions as writing. The author (round open) and a chair get 200, `valid: true`, `change_list: ["delete"]`. A PC member gets 400, and so does the author once the round is closed. The answer shape was added.
- General `change_list` rule ("new" then the changed parts alphabetically): **corrected**. The order is fixed: `new, text, topic, visibility, tags, attachments` (observed `["new","text","topic","visibility","tags"]`, `["new","text","visibility","tags","attachments"]`, edit `["text","topic","visibility","tags"]`). A new comment with a file and empty text omits `text`. An edit that changes nothing gives `[]`. A deletion gives `["delete"]`.
- A chair writing a response while `response_active` is false: **confirmed** (200; `author_email` is the chair's; a draft and a request for `visibility: pc` still give `au`). `author_email` **corrected**: it is the user who *created* the response. When the author later edited a response the chair had created, it stayed the chair's.
- Open-round rule with empty `open`: **specified**. Empty `open` with a future `done`: open. `open` in the past with no `done`: open. Both empty, with `response_active` true: closed. `open` in the future: 400.
- `has:response` for non-chairs: **confirmed** as "submitted responses the searcher may read". The completed reviewer (Estrin) found [1]. An assigned PC member without a review and an unassigned one found []. The author (`t=a`) found [1, 2] even with reviews hidden.
- Default `response_active` false: **confirmed** (`GET /settings`).
- Added from probes: a submitted response saved again with `draft: true` becomes a draft, and `change_list` does not list `draft`. `GET ?c=response` with no response gives 404, field `c`.
- The "corrects F17" sentence: **corrected**. "Once a paper has a review" is wrong. A PC member who may not see the reviews reads no review-thread comments even on a paper with no review (Diot and assigned-but-not-reviewed Estrin saw neither the chair's `rev` comment nor the response on paper 2, which had no review). See N084.

## N082 · Multiple response rounds and limits

- Settings order with more rounds: **corrected**. Ids are positions and are renumbered on every save of `response`. The unnamed round stays id 1. Next come the rounds the request named, in the order sent, then the others in their previous order. Observed: adding `Ab` after `R2`, `R3` gave `Ab`=2, `R2`=3, `R3`=4. Posting `{id: 3}` (then `R2`) moved `R2` to id 2.
- Positions in the duplicate-name error: **confirmed** with three more layouts. Posted objects come first, then the unmentioned rounds by id: `new R3` with four rounds gave `response/1/name` and `response/5/name`; `[{id:3},{new R2}]` gave `/2` and `/4`.
- Bad round name: **confirmed** field, but there are **two** messages on `response/N/name`. N is the position (`response/2/name` when the bad name was the second posted object).
- "0 means none" for both limits: **confirmed**. With both at 0, 600 words came back whole, with no `overlong`. **New:** `word_count` is then **absent**. It appears only for rounds with a limit (spec corrected). With soft 0 and hard 2: cut at 2.
- Whether the stored text is whole under the hard limit: **corrected**. It is not. Every later read (author, chair, reviewer; `word_limit` default, `soft` or `hard`) returns the hard cut. `word_count` stays the full count. This also applies to drafts.
- Soft limit, POST answer: **added**. Whole text, `overlong.text: true`, no `truncated`. With soft 3 and hard 5 and 7 words: the POST answer is cut at 5 (`hard`), GET at 3 (`soft`), `word_limit=hard` at 5.
- JSON `response: "R2"`: **confirmed** (when `c` is given, `c` wins). 404 for an unknown round: **confirmed**, also for `response=R9` and on GET (field `response`). `c=response` with `response=R2` gives 400, field `response`: **confirmed**. `c=R2response` with `response=R2` is fine. Names are matched without regard to case (`c=r2response` worked).
- "Condition judged on the paper as the chair sees it": not probed. **Removed.**

## N083 · Author discussion comments

- Default `comment_author_initiate` false: **confirmed**.
- Author editing own comments: **confirmed** (200, `["text"]`). Deleting them also works. Both are refused (400) once `comment_author` is turned off. Editing someone else's comment: 400.
- Refusals: **confirmed** (all 400, no field). Without `comment_author`; with reviews hidden; without initiate on a paper with no `au` comment (also on a paper that has only a `rev` comment); with `comment_author_initiate` but without `comment_author`.
- The author's copy has no `author_email` on reviewers' comments: **confirmed**. Her own comments carry her email.
- "Saved as `au` whatever visibility she sends": **corrected**. `rev`, `pc` → `au`, but `admin` was saved as `admin`.
- New, observed: on a paper whose only `au` comment is on the submission thread, her comment without `topic` was saved there (`topic` `paper`).

## N084 · Comment threads

- 400 for an unassigned PC member commenting: **corrected**. A PC member who is not assigned and cannot see the reviews gets 400 only when asking explicitly for `topic=rev`. A comment without `topic` is **saved on the submission thread** (`topic` `paper`, `change_list` `["new","text","topic","visibility"]`). This held with and without reviews on the paper. It is why F17's example (Diot reads Estrin's comment) worked: Estrin, unassigned, had her comment moved to the submission thread. A chair's comment on the same paper was not readable to Diot.
- Reading rule: **corrected** ("once the paper has a review" removed). It follows N052: under `review_visibility_pc: always`, Diot read the `rev` comment, and his own comment went to `rev`.
- Unknown topic → `rev`: **confirmed** (form and JSON). A query-string `topic` with a JSON body is ignored: **confirmed** (with a form body the query `topic` did apply; not added).
- Author reading decision-thread `au` comments while undecided: none even with `decision_visibility_author: yes`. Read once decided. Hidden again with `no`. Consistent with the spec.
- Moving: a chair may move a comment (`["topic"]`). A non-writer PC member may not (400): **confirmed**.

## N085 · Comment timing and reviewer access

- Default `comment_allow_always` false: **confirmed**.
- Refusals with reviewing closed, setting off: **confirmed** for the PC reviewer (add and edit), an assigned PC member without a review (add and edit), an unassigned member, and an external reviewer who has reviewed (add and edit). All 400, no field. Chairs (also the non-sysadmin Huitema): 200.
- With the setting on: PC and external reviewers add and edit: **confirmed**. **Added:** comments by PC members who cannot see the reviews (unassigned, or assigned without a completed review) go to the submission thread. An external reviewer who has not reviewed gets 404.
- Authors: **corrected**. With `comment_author` on (reviews visible, an `au` comment present), the author's comment and edit are refused while reviewing is closed, and `comment_allow_always` **lets them through** (200). The spec said the setting never helps authors. That is true only with `comment_author` off (N085-03). Responses are written with reviewing closed either way.
- "No effect for reviewers who cannot see reviews": **confirmed**. External reviewer before reviewing, or with `review_visibility_external: never`, with or without identities hidden: empty under both values.
- `rev` vs `pc` for external reviewers: **confirmed**. Under the defaults (identities visible after review), Van reads the `rev` comment with `author_email` and not the `pc` one. Varghese reads both.

## N086 · Comment attachments

- `docs` replaces the list and `docid` keeps a file: **confirmed**. `[{docid: a}, new c]` on a comment with a, b gave a, c (`["attachments"]`); b then 404.
- Empty text with a file: **confirmed** (also with `text` absent). Text `""`, `change_list` `["new","visibility","attachments"]` (added).
- Ordinals: **confirmed and refined**. `pc` and `rev` comments on every thread share `1, 2, …` (pc=c1, rev/paper=c2, rev/dec=c3, rev=c4). `au` on every thread is `A1, A2`. **`admin` comments are named differently** (`comment-cx2`). That scheme, and renumbering after a visibility change (a comment moved from `rev` to `au` became `cA3`), are left unspecified.
- `doc=paper1/comment-c1/a.txt`: **confirmed**. A missing `file`, or an unknown one: 404, **confirmed**. `docid` with `p`: 404, field `docid`, **confirmed**.
- `docs` in `POST /comments`: **confirmed**. A JSON edit without `text` keeps the text: **confirmed** (a visibility-only edit gives `["visibility"]`).
- Attachment reads 404 vs 403: **corrected**. 404 applies to users who may see the paper but not the comment. A user who cannot see the paper (Katz) gets **403**. A PC member reading the paper's own document before the deadline gets 403, as in N011.

## N087 · Comment editing tools

- `if_unmodified_since=0`: **confirmed**. On an existing comment: conflict (400, `conflict: true`, field `if_unmodified_since`). On a new comment: saved. A value equal to or later than `modified_at` is saved.
- `dry_run` on a single comment: **confirmed**. `1` gives `dry_run: true` with no comment (an empty comment: 400 with `dry_run: true`, field `text`). `if_error` and `if_warning` save and carry no `dry_run`.
- `message_list[].landmark`: **0-based** (added). `status_list[].cid`: present for saved, edited and conflicting items, absent for a refused new item (added). With `dry_run=1` the batch answer carries `dry_run: true` (added).
- `tags` vs `attachments` order: tags first (`["new","text","visibility","tags","attachments"]`). JSON form of `tags`: **added**. Accepted as a string or an array; gives `["a#0","b#2"]`.
- `content=false`: **confirmed** on both GETs; `text` and `docs` are left out.
- A form edit without text gives 400 field `text`: **confirmed** (also with only `tags`).
- Single-comment conflict 400 (vs N006's 200): **confirmed**.

## N088 · Mention completion

- Reviewer order: **corrected**. It is not assignment order. Reviewers who have completed a review come first, in completion order (Diot moved first after completing). The order of the others is **left unspecified**: observed PC assignments in assignment order, then the external reviewer, which matches neither assignment order nor review-type order.
- Order of several authors: **corrected**. Alphabetical by name, not the paper's order (Christophe Diot, Eddie Kohler, Randy H. Katz).
- PC sorted by full name: **confirmed**. `admin: true` for chairs: **confirmed** (Shenker is a chair in the fixture). Without `p`, PC only: **confirmed** for a PC member, Katz and the author.
- **New:** a caller who may see the reviews (chair; Van after reviewing) also gets a `{"s": "Reviewer A", "pri": 1}` pseudonym entry before each completed reviewer.
- "Author gets `[]`": **corrected**. An author (also one with a PC role, Diot) gets the paper's other authors (`au: true`) and no PC part. It is `[]` only for a sole author.

## N089 · Comment search

- `aucmt:` does not count responses: **confirmed** (a response-only paper is not found). `aucmt:` counts `au` comments on the submission thread too.
- Every visibility and thread counts for `cmt:`: **confirmed** for `pc`, `admin`, `dec`, `paper`, `au` (chair). **Added:** a draft response does not count for `anycmt:`, even for chairs.
- The "while the paper has a review" condition was replaced by N052's rule. A clause about decision-thread comments was not probed and was removed.

## Tests recommended for dropping

None. Every answer follows from the corrected specs. No answer copies an arbitrary result (the N088 lists are determined by the fixture, the N086 hashes by the content). Note: N085-03's purpose text overstates (see above); its answer stands.

## Earlier-spec problems (not edited; corrections stated in batch-10 specs)

- **F17, reading:** "a PC member reads `rev` and `pc` comments even without having reviewed" is wrong under N052's default. F17's own example works only because the unassigned writer's comment went to the submission thread. Stated in N084 (and N081).
- **F17, writing:** "PC members may comment on any submitted paper": an unassigned member who cannot see the reviews is moved to the submission thread, or refused with `topic=rev`. Stated in N084.
- **F17, errors:** "a new comment with empty text: 400, no field" is wrong. The field is `text` (JSON empty, JSON missing, form empty). Stated in N086.

## Checks

- `python3 HotCrp/tests2/check_coverage2.py batch10`: 2094 items checked, **missing 0**.
- `python3 HotCrp/specs/check_leak.py batch10`: 9 specs, **hits 0**.
- Spec lengths after edits: 648–1226 words.
