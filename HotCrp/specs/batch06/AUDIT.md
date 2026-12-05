# Batch 6 (N049–N058) specification audit

This is an independent audit. Every claim was probed on the reference through its API, with the reference lock held. The probe scripts live outside the repository. No HotCRP source was read, and no test, evidence, expected answer or earlier spec was edited.

**Method:**
1. Each recorded answer in `tests2/batch06/evidence/` was checked against the batch-6 specs, plus SHARED, F*, and batches 1–5. So was each of the 14 pending answers in `tests2/batch06/pending/expected/`, including its sent keys, values and error fields.
2. The filled-in claims were then probed on new data. This included names, ids and positions that differ from the tests, existing reviews, mixed bulk requests, and drafts versus assignments.

**Test ids.** The 14 pending tests are referred to below by their pending ids (`…P`). They are being merged into `batch06/tests.json` under new ids, and the builder writes the old→new mapping into `batch06/NOTES.md`. That mapping was not yet there when this audit was written. If the tests are numbered in order after each feature's last id, the new ids are:
- N050-01P…06P → N050-07…12;
- N057-01P/02P → N057-09/10;
- N058-01P…06P → N058-01…06.

The mapping in NOTES.md is authoritative. The specs themselves cite no test ids.

## Summary

- **Disagreements with recorded answers:** none. All 72 recorded answers and all 14 pending answers follow from the specs, both before and after the corrections. The pending tests' keys (`review[].soft`, `review[].done`, ordinal `r`, `text/plain` forms) and error fields (`review/1/soft`, `review/1/done`, `<absent>` for the 404 ordinal) are all named.
- **Claims corrected** (wrong on new data):
  - N049 round order;
  - `round:unnamed`;
  - N051 checkbox `false`;
  - N053 `if_assigned`;
  - N054 `review_type: external`, and the new account's name;
  - N055 body `if_vtag_match`, and the string per-item rule;
  - N056 403 field;
  - `POST /reviews` `ok` (N055, N057, N058);
  - **`GET /reviews` order** (N057; this corrects F13 and N045);
  - ordinals after unsubmit;
  - N058 `format=text`.
- **Tests recommended for dropping:** none.
- **Final checks:**
  - `check_coverage2.py batch06`: 1449 items checked, **missing 0**;
  - `check_leak.py batch06`: 10 specs, **hits 0**.

## Cross-cutting finding: `GET /reviews` order (stated in N057; N052 now points to it)

Within a paper, the order is:
1. first, reviews that have a display ordinal, in ordinal order;
2. then all other reviews (drafts and `empty` ones together), in creation order.

Observed on two different arrangements:
- Estrin's draft was created first and completed after Varghese's, so the order was Varghese (A), then Estrin (B).
- An `empty` review created before two drafts was listed before them.

This contradicts F13 ("creation order") and N045 ("written before `empty`"). N045's rule held in its own tests only because no draft was created after an `empty` review there. F13 and N045 were not edited (out of scope); N057 states the correction. Every recorded batch-6 order agrees with both readings.

## N049 Review rounds

No disagreements (N049-01…09).

| Claim | Result | Observed |
|---|---|---|
| order "named rounds in the order added, then unnamed" | **corrected** | adding `Zeta`, `Alpha` gave `["Alpha","Zeta",""]`. Rounds with soft deadlines came first, by deadline (C 2029, B 2030, A 2031), then D, which has no deadline. An unnamed round given a 2028 soft deadline moved to first place. Ties and hard-deadline-only cases are now "not specified" |
| rounds not mentioned keep their settings | confirmed | `Mid` kept its soft deadline after a later post that did not mention it |
| renaming round 1 moves its reviews | confirmed, **extended** | Estrin's review moved to `R1`. The renamed round got a new `id` (6), and no unnamed round remained |
| self-started reviews go to the default round | confirmed | `round: "Alpha"` |
| `assignments[].round` / header | confirmed, **made precise** | the row without `review_round` has no `round`. With no row naming a round, the header has no `round` |
| default of `review_default_round` | **added** | `"unnamed"`. Posting `""` or `"unnamed"` gives `"unnamed"` |
| existing reviews keep their round when the default changes | confirmed | |
| `round:unnamed` matches nothing | **corrected** | it matches papers with a review in the unnamed round (`[1]`). It gives `[]` only when no review is in that round |
| `review/N/name` = position | confirmed | `review/2/name` (twice) for the second object |

## N050 Review deadlines

No disagreements (N050-01…06, N050-01P…06P).

| Claim | Result | Observed |
|---|---|---|
| US Eastern time with daylight saving; input read in that zone | confirmed, **extended** | `2029-06-01 00:00` is reported as `00:00:00 -0400`. A value with its own zone (`… UTC`) is reported as `2029-05-31 20:00:00 -0400` |
| `review/N/…` = position in the list, not round id | confirmed | `[{"name":"X"},{"id":1,"soft":"garbage"}]` gives `review/2/soft` |
| chair without override, for actions other than edits | confirmed, **extended** | her own new review, and a review for a member via `u`: both 400, `valid:false`, an error without `field` plus a status −5 entry with field `override` |
| JSON `override` warning | confirmed | status 1, no field, "Ignoring unknown field" |
| soft deadline passed only: still writable | confirmed | |
| default round closed, member assigned into an open round | confirmed | her write is saved |
| `dry_run` answer | confirmed, **extended** | no `review` and no top-level `rid`, also with a JSON body |
| top-level `rid` string vs `review.rid` | confirmed | `"1A"` vs `1` |

## N051 Custom review form

No disagreements (N051-01…09).

| Claim | Result | Observed |
|---|---|---|
| abbreviation rule | confirmed, **extended** | `OveSigWor`, `StrWea`, `QueAut`, `ComCha`, `Fit` |
| collisions | **now "not specified"** | `Claims` and `Clarity` became `Claims` and `Clarity`; `Topic coverage` and `Topics covered` became `TopCov.1` and `TopCov.2` |
| full name accepted on input | confirmed | `"Novelty"`, `"Clarity"`, `"Topics covered"` |
| invalid value leaves the previous value (existing review) | confirmed | `Cla:"C"`, `OveMer:9` and `TopCov:["Z"]` each kept the old value, with `ok:true` |
| default of `required` | **added** | `false` |
| unset `checkboxes` | **added** | `null`; `[]` is reported as `[]` |
| checkbox "`false` leaves it unset" | **corrected** | an optional checkbox reports `false`. For a required one, `false` is refused ("Entry required") and not stored |
| new field visibility `re` | confirmed | |

## N052 PC review visibility policy

No disagreements (N052-01…08).

| Claim | Result | Observed |
|---|---|---|
| drafts unfinished under `assignment_not_incomplete` | confirmed | a self-started draft and an assigned draft both see only their own review |
| drafts under `all_assignments_complete` | confirmed, **made precise** | a self-started draft on paper 2 (no assignment) hides paper 1's reviews. "Unfinished" now includes self-started drafts |
| order parenthetical (from N045) | **replaced** | it now points to N057's order |

## N053 Reviewer identity visibility to the PC

No disagreements (N053-01…08).

| Claim | Result | Observed |
|---|---|---|
| `reviewer` display name omitted | confirmed | absent together with `reviewer_email` |
| `if_assigned` = "a review of P of any status" | **corrected** | an assigned `empty` review (primary, or a PC review via `/assign`) sees identities, and so does a self-started complete review. A self-started **draft** does not |
| `after_review` | confirmed | a draft does not see identities; a complete review does |
| N025's rule only under `always` | confirmed, **made precise** | under `never` and `after_review`, `re:estrin` gives `[]`, but `re:2`, `re:>0` and `re:any` still match |

## N054 Chair review administration

No disagreements (N054-01…08).

| Claim | Result | Observed |
|---|---|---|
| `review_type` values | **corrected** | `primary`→4, `secondary`→3, `pc`→2, `metareview`→5. `external` for a PC member gives **2**. `primary` for a non-PC user gives 400 `reviewType`, while `pc`/`external` for that user give 1 |
| PC member asking for `review_type` | confirmed, **extended** | `primary`/`secondary` give 400 `reviewType`; `pc` is accepted |
| PC member naming someone else's review with `r` | **specified** | 400, no field, if she may read the review; 403, field `r`, if not |
| PC member `u` / body `email` for another user | confirmed | 400, no field |
| account created without `create_users=0` | **corrected** | `GET /account` shows `placeholder:false`, `disabled:false`. The account is not in `GET /pc`. `GET /user` gives empty given and family names, so "name = email" was removed. "Cannot sign in" was removed as not checkable. The review is external |
| real delete answer | confirmed | `valid:true`, `change_list:["delete"]`, no `dry_run`. An unknown `r` gives 404, field `r` |
| body `email` = `u` | confirmed | |

## N055 Review versions and edit conflicts

No disagreements (N055-01…08).

| Claim | Result | Observed |
|---|---|---|
| `version` never 0; changes on every save | confirmed, **made precise** | positive. A save that changes nothing keeps it |
| valid dry-run answer | confirmed | `valid:true`, `dry_run:true`, no `review` |
| body `if_vtag_match` in `POST /review` | **corrected** | as a **number** it is honoured (`0` or an old tag gives a conflict). As a string it is ignored |
| per-item precedence over the query parameter | confirmed | an old query tag with the correct item number is saved; a current query tag with item `0` is a conflict |
| per-item string "saved without a check" | **corrected** | the string is ignored and the query parameter applies (an old query tag gives a conflict) |
| `if_unmodified_since=0` | confirmed, **extended** | 400, `valid:false`, `conflict:true`, two entries with that field |
| `POST /reviews` `ok` "true only if every item succeeded" | **corrected** | `ok:true` when at least one item is saved; `false` only when all fail |
| conditional `DELETE` with the current tag | confirmed | deleted |

## N056 Review history

No disagreements (N056-01…08).

| Claim | Result | Observed |
|---|---|---|
| one version per save from creation | confirmed, **made precise** | a no-op save adds none; a chair's edit adds one |
| delta rule; `version` in deltas; `reviewer_email` absent | confirmed, **extended** | the oldest delta held `status:"draft"`, `RevExp:null`, `PapSum:null`. Values unset in that version appear as `null` |
| a PC member who may read the review is refused | confirmed, **field corrected** | 403 with field **`r`**. A member who may not read it gets 403 with no field (N056-03) |

## N057 Bulk reviews and review selection

No disagreements (N057-01…08, N057-01P/02P).

| Claim | Result | Observed |
|---|---|---|
| `"1r3"` = paper + `r` + review number | confirmed | `"1r5"` for review 5, `"2r6"` for review 6 |
| `u=me`, `u=EMAIL` | confirmed | |
| "one of `q`/`p`" | **made precise** | with neither: 400, field `q`. With both, `q` wins |
| `OveMer: 9` | confirmed | the item has `valid:true`, the score is `null`, and there is a message |
| papers in increasing number | confirmed | `q=3 1 2` gives 1, 2, 3 |
| ordinals in completion order | confirmed | |
| ordinal after unsubmit | **added** | `unsubmitreview` keeps `A` (`r=A` still reads it), and resubmitting keeps `A` |
| `ok` for mixed items | **corrected** | see N055 |
| `status_list[].pid` absent | **broadened** | also absent for a paper that does not exist, and for a paper the caller may not review |
| `rq=complete` gives `[]` | confirmed | |
| order within a paper | **corrected** | see the cross-cutting finding above |

## N058 Offline review forms

No disagreements (N058-01P…06P).

| Claim | Result | Observed |
|---|---|---|
| other field names in the form | confirmed | `Clarity` (`B`) and `Novelty` (`yes`) are stored; the key `Cla` also works as a field marker |
| `Begin/End Review` lines change nothing | confirmed, **made precise** | `Begin Review #2` without a `Paper #` line gives `valid:false` with field `paperId`. The paper line decides |
| an existing review keeps its status without the readiness section | confirmed | (N058-06P) |
| a section for a paper the caller may not review | **specified** | `POST /reviews`: the entry has `valid:false`, no `pid`, a message without field, and the other sections are saved (`ok:true`). `POST /review`: 400, no field |
| warning for other papers | confirmed | status 1, no field |
| `format=form` without `r` is "blank" | **corrected** | blank only if the caller has no review; otherwise it is her own review's form |
| `format=text` | **made precise** | without `r`: 400 (JSON). With `r`: 200 `text/plain` |

## Tests recommended for dropping

None. Every recorded and pending answer follows from a confirmed rule. No answer copies an arbitrary result: review ids and version tags are never compared.

## Final checks

| Check | Result |
|---|---|
| `python3 HotCrp/tests2/check_coverage2.py batch06` | items checked 1449, missing 0 |
| `python3 HotCrp/specs/check_leak.py batch06` | specs checked 10, hits 0 |
| spec length | 688–1280 words. N057 is about 1280, slightly above the target, because of the order correction |

## Pending tests after the merge (ids)

The 14 pending tests were merged under runner2 machinery v7: N050-01P…06P → N050-07…12, N057-01P/02P → N057-09/10, N058-01P…06P → N058-01…06. Their answers are unchanged. The four override tests N050-01/-02/-04/-05 gained a control (the same request without `override`: 400, fields `[<absent>, override]`), which follows from N050 as audited. After the merge: coverage 1700 items, 0 missing; leak 0 hits.
