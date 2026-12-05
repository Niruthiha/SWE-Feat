# Batch 7 (N059–N066) specification audit

This is an independent audit. Every claim below was probed on the reference through its API, with the reference lock held. The probe scripts live outside the repository. No HotCRP source was read, and no test, evidence, expected answer or earlier spec was edited. Only `specs/batch07/N0*.md` were changed.

**Method:**
1. Each of the 71 recorded answers in `tests2/batch07/evidence/` was checked against the batch-7 specs, plus SHARED, F*, and batches 1–6.
2. The filled-in claims were then probed on new data: other requesters, request order, chairs with and without their own review, delivered/approved/accepted/declined/draft external reviews, other affiliations, other papers and searches.
3. N066-05 was also replayed step by step from `tests.json` (calls only; runner2 was not run).

## Summary

- **Disagreements with recorded answers:** two.
  - **N066-05**: the spec said "one entry per paper, plus one closing entry", and that the test has two papers. In fact the N066 tests create **three** papers, and the answer has one entry per paper with no closing entry. The answer now follows from the spec.
  - **N065-02 / N065-07** (flag order): these followed from the spec only by luck. The spec said "list order", but the real order is alphabetical (see N065).
- **`GET /reviews` order:** the writer's special rule was **confirmed and made exact** on the new arrangements listed below. Every recorded list follows from it (see the next section).
- **Claims corrected, removed or limited:** see the per-spec tables.
- **Tests recommended for dropping:** none.
- **Final checks:**
  - `check_coverage2.py batch07`: 1635 items checked, **missing 0**;
  - `check_leak.py batch07`: 8 specs, **hits 0**.

## Cross-cutting finding: `GET /reviews` order (stated in N059; N060 and N062 point to it)

The current rule (N045 as corrected, N057) holds for every review **except external reviews (`rtype` 1) that have no display ordinal**. "No display ordinal" means the review was never complete: `empty`, `acknowledged`, `draft`, `delivered` or `approved`. These reviews are placed by their **requester**. Within a paper:

1. All other reviews are ordered by N057's rule: first the ones with an ordinal, in ordinal order, then the rest in creation order. "All other reviews" means every non-external review, including a requested PC member's `rtype` 2 review, plus external reviews that have an ordinal.
2. Suppose a user who has a review of the paper requests an external review there. That external review comes directly after the requester's review, wherever that review stands, even after a complete one. Several such reviews follow in request order.
3. External reviews whose requester has no review of the paper come last, in creation order. Example: a chair who is not a reviewer of the paper, via `requestreview` or `externalreview`.

Observed. Each line gives the arrangement, then the listed order; E = Estrin, V = Varghese, J = Crowcroft, Van = Jacobson, Randy = Katz.

| Arrangement | Listed order |
|---|---|
| V assigned before E (no requests) | V, E (creation order) |
| E, V primary; V requests Van; E requests Randy | E, Randy, V, Van |
| E requests Van; then J assigned; then E requests Randy | E, Van, Randy, V, J |
| E requests Randy, then Van (rule out name or id order) | E, Randy, Van, V |
| chair (no review) requests Van; then E, V assigned | E, V, Van |
| chair requests Van; E assigned; chair requests Randy; V assigned | E, V, Van, Randy |
| chair has her own primary review; chair requests Van; E requests Randy | E, Randy, chair, Van, V |
| E complete (A); Van (E's request) empty; V complete later (B) | E, Van, V |
| V (A), Van complete (B, E's request), E empty, J | V, Van, E, J |
| J's draft, J's request Van | E, V, J, Van |
| E's review removed after her request | V, Van (moves to the end) |
| E requests PC member J (rtype 2), then Van; V assigned after | E, Van, J, V |
| delivered (approval_required): E's Van, V's Randy | E, Van, V, Randy; still so after approval |
| accepted (Randy), declined and re-accepted (Van, J's request) | stays in place; a declined review disappears and returns to the same place |
| Van's draft (E's request) | E, Van, V |
| chair `unsubmitreview` of E after her request | V, E (draft), Van |

Every recorded list follows from this rule:
- N059-02 and N059-09: E, Van, V.
- N060-02 and N060-09: E, Van, Randy, V.
- N060-05: E, Van, V.
- N061-02: E, V.
- N062-02: E, Van (approved), V.
- N062-06: Van (A), E.
- N062-07, as Estrin (V hidden): E, Van.
- N063-04: V (A), Van (B).
- N064-01 and N064-02: creation order, or ordinal first.

The batch-7 writer's wording was close but incomplete. It was missing three things:
- ordinal-bearing externals take their ordinal place;
- unattached externals go last;
- requested PC reviews are not attached.

N060's "accepting does not move a review" and N062's "delivered/approved stay out of the complete group" were both confirmed.

## N059 External review requests

No disagreements (N059-01…09).

| Claim | Result | Observed |
|---|---|---|
| non-PC refusal "403 or 404" | **corrected (pinned)** | 403 when the caller may read the paper (the author on his paper; Van on the paper he reviews); 404 when he may not (Van, Randy on paper 2) |
| `email` missing → 400 `email` | confirmed, **extended** | key absent → 400 `email` (PC member and chair). Empty value from a PC member → **403, no field** (anonymous requests are for administrators) |
| secondary / optional PC assignment lets a member request | confirmed | both `action: "request"` |
| requested PC member → rtype 2, default round | confirmed | `round` absent while `review_default_external_round` is R2 |
| `review_default_external_round` default `""`; `""` unsets | confirmed | `''` before and after; with it unset, new external reviews follow `review_default_round` (R1) |
| `round` overrides the external round | confirmed | `round=R1` gives R1 while the setting is R2 |
| invalid round → field | confirmed | "not currently in use" |
| new account uses the names | confirmed | reviewer "Nova Comer"; `re:comer` and `re:nova` find it |
| `ext:` forms, `re:` finds requested reviewers | confirmed | `ext:1` [] and `ext:2` [1] with two externals; `ext:none` [2]; `ext:katz` [1]; `ext:jon` (a requested PC member) [] |
| `t=req` = papers where the caller requested | **corrected (narrowed)** | Estrin's only request was for a PC member: `t=req` []. A pending proposal is not counted either. A chair's `t=req` lists her own requests only (confirmed) |
| requested user's default search contains the paper | confirmed | `ids: [1]` |
| author asked by a chair, also with `override=1` → 400 `email` | confirmed | |
| `reason` "not shown in any answer" | **limited** | now "not returned in the answer" (no answer was checked exhaustively) |
| `override` bypasses refusals | **extended** | also a potential conflict (N061); not an author's conflict |
| order rule | **made exact** | see above |

## N060 Accepting and declining

No disagreements (N060-01…09).

| Claim | Result | Observed |
|---|---|---|
| chair's accept leaves `empty` | confirmed | |
| requester's accept → 403 `r`; missing `r`, `r=A` → 400 `r`; unknown → 404 `r` | confirmed | the same holds for `declinereview` |
| decline without reason: `reason` omitted | **corrected** | `"reason": null` is present |
| decline again without reason echoes the first | confirmed, **extended** | a later decline with a new reason replaces it |
| only the reviewer may decline | **corrected** | a chair's decline succeeds (200, review removed, access lost); the requester's decline → 403 `r` (confirmed) |
| secondary → 403 `r`,`r`; submitted → 403 `r` | confirmed | |
| own empty save acknowledges | confirmed | Randy's `{}` gives `acknowledged`, which can still be declined |
| re-request after decline: PC `email`,`email`; chair `email`,`email`,`override`; override gives a new number | confirmed, **extended** | the old number then answers 404 `r` (accepting it also gives 404) |
| accepting a declined request reinstates it in place | confirmed | |

## N061 PC proposals

No disagreements (N061-01…08).

| Claim | Result | Observed |
|---|---|---|
| potential conflict = same institution, abbreviations | **removed** (now "rule not specified" plus the observed example) | With author affiliation "UC Berkeley", Van (LBNL) was flagged too. "Berkeley" and "Lawrence Berkeley National Laboratory" flagged both; "UCB" and "University of California" flagged neither. A new account "Harvard University" was flagged against "UC Berkeley" |
| "Chairs never propose / always take effect" | **corrected** | a chair's request for a potential-conflict person → `propose` under the default, `yes` and `approval_required`; with `override=1` → `request`. Without a potential conflict: `request`, even under `no` |
| `approval_required` also for PC members as reviewees | **added** | requesting Lixia Zhang (PC) → `propose` |
| proposing the same person again | **added** | 400, `email` |
| default value | confirmed | `approval_required_potential_conflict` |

## N062 Requester-approved subreviews

No disagreements (N062-01…09).

| Claim | Result | Observed |
|---|---|---|
| under `no` the requester's edit → 403, no field | **corrected** | 403 with field **`r`**, while her own review is not complete ("own review not complete"). The case after completion is not specified |
| delivered has no ordinal | confirmed | `r=A` gives 404 |
| chair approves; JSON `approved`/`status` ignored; external edit keeps `approved` | confirmed | |
| delivered/approved hidden from other PC members, also after approval and after the requester completes | confirmed | under `approval_required` and `approval_private` |
| requester edits under `approval_required` | confirmed | |
| requester edits under `approval_private` | **removed** (not checked) | |
| non-chair PC members do not see others' `empty` reviews | confirmed | Varghese (complete) and Jon (`review_visibility_pc: always`) see neither Estrin's empty review nor the delivered one |
| order of delivered/approved | **reworded** to N059's exact rule | approved Van stays after Estrin even when Estrin is complete (A) and Varghese is B |

## N063 External reviewers' view

No disagreements (N063-01…09). Confirmed:
- before completing his review, Van sees only his own review, `GET` of another review → 403 with no field, and `re:varghese` and `ovemer:4` find nothing;
- after completing, he sees the complete reviews only, not the empty ones.

Added: with visibility `never` and the default identity setting, a complete external reviewer's `re:varghese` still finds the paper (`re:` follows the identity setting only).

## N064 Metareviews

No disagreements (N064-01…09).

| Claim | Result | Observed |
|---|---|---|
| `review_type: "meta"` gives a metareview | confirmed | `"meta"` and `"metareview"` both give rtype 5 |
| `clearmetareview` on a draft → 403 | **corrected** | `ok: true`, row `clearreview`; the draft stays as a PC review (rtype 2). Complete → 403 (confirmed). A member without a metareview → no change |
| identity table incl. `default` (the default) | confirmed, **extended** | new column for a PC member whose review is complete: `never` hidden, `after_review`/`if_assigned`/`always`/`default` shown |
| metareviewer sees empty assignments; unassigned PC member sees none (default visibility) | confirmed | |
| `meta:` forms | confirmed | `meta:diot` [1], `meta:estrin` [], `meta:none` [2] |

## N065 Review ratings

No disagreements in the end. N065-02 and N065-07 now follow from the corrected order rule, not by luck.

| Claim | Result | Observed |
|---|---|---|
| several flags "in list order" | **corrected** | alphabetical: 127 gives `["disrespectful","good","narrow","needswork","short","vague","wrong"]` |
| aggregate = every flag given | **corrected (precise)** | one entry per rater and flag: two raters choosing `short` give `["short","short"]` |
| bitmask values | confirmed, **extended** | 1 good, 2 needswork, 4 short, 8 vague, 16 narrow, 32 disrespectful, 64 wrong; 3 combines; 128 → 400 `user_rating` |
| `rate:+` = good; `rate:-`, `rate:bad` = a flag other than good | confirmed | with only good: `+` [1], `-` []; with only needswork or only short: `+` [], `-` and `bad` [1] |
| `rate:none` | **limited** | matches when at least one review is unrated; whether unwritten reviews count is now "not specified" |
| `review_rating: all` = `pc` | confirmed (no difference found) | the external reviewer may rate under both |
| PC member who cannot see the review rates | **added** | 403, `r` |
| author `GET` → 404 `r`; `limited` one rater hidden, two shown; `no` gives no fields; `clearall` by a chair | confirmed | |

## N066 Review downloads

Disagreement N066-05 fixed (see Summary).

| Claim | Result | Observed |
|---|---|---|
| 400 messages: one per paper plus a closing entry | **corrected** | one per paper of the search, also a paper without reviews: `q=1` gives 1, `q=1-2` gives 2, three papers give 3 |
| row order, trailing `\n` | confirmed | papers in increasing order whatever `q` says (`3 1`), then ordinal order (1A = the first completed); every row ends in `\n`; empty `q` = all |
| text values written without trailing newline | **replaced** | quoting as in N030: a value with a line break, comma and quotes was quoted, with quotes doubled |
| users without a PC role → 405 | **corrected** | the author, or a user without a review: 405. An external reviewer: 400 before his review is complete; after it, `get/scores`, `get/rev` and `get/revform` answer 200 |
| PC members and text downloads | **added** | a reviewer who sees some reviews gets 200 for `get/rev`, `get/revt`, `get/revcsv`, `get/revform` and `get/revz`; 405 for `get/revaucsv`, `get/allrevform`, `get/revdraft` and `get/revau` |
| example "papers 1 and 2" | **corrected** | the tests create papers 1–3 |

## Tests recommended for dropping

None. Every recorded answer now follows from a stated rule that held on all new arrangements.

## Post-freeze correction (2026-12-04, before any run used batch 7)

The batch 11 audit found that F13's "absent `submitted` saves a draft" is wrong: a body without `submitted` and with every required field set is saved as complete. The correction was added to N059's "Changes to earlier features" (the first unrun spec that writes reviews) and batch 7 re-frozen. No batch-7 test changes.
