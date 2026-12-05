# Batch 5 (N041–N048) specification audit

Independent audit. Every claim was probed on the reference through its API, with the reference lock held. Probe scripts live outside the repository. No HotCRP source was read; no test, evidence or earlier spec was edited.

Method:
1. Each recorded answer (or invariant assertion) in `tests2/batch05/evidence/` was checked against the batch-5 specs plus SHARED, F*, and batches 1–4.
2. The filled-in claims were then probed on new data (other paper counts, members, preferences, existing reviews, conflicts). Automatic-assignment cases were repeated across resets.

## Summary

- **Disagreements with recorded answers:** none in any spec. All 65 recorded answers and the 5 invariant tests follow from the specs, both as they were and as they are now.
- **N047 rule claims:** several were wrong on new data and have been corrected:
  - "prefers higher total preference";
  - `max_load` counting only this run;
  - `review_ensure` counting any review type;
  - output line order following `GET /pc` order;
  - the `"wait"` status.
- **Tests recommended for dropping:** none. Every recorded test now follows from a verified rule (details under N047).
- **Final checks:**
  - `check_coverage2.py batch05`: 1373 items checked, **missing 0**;
  - `check_leak.py batch05`: 8 specs, **hits 0**.

## N041 Review preferences

No disagreements (N041-01…09).

| Claim | Result | Observed |
|---|---|---|
| `GET /revpref` without a paper → 400, field `p` | confirmed | 400, field `p` |
| `?p=` form | confirmed, **added** | `GET /revpref?p=2` and `POST /revpref?p=2` act like `/2/revpref` |
| `X` → `0X`, `+5` → `5` | confirmed | also `x` → `0X`, `5x` → `5X` |
| `2.5` → `3` | confirmed, made precise | `2.4` → `2`, `3.5` → `4`, `-2.5` → `-3` (halves away from zero) |
| `-100` accepted | confirmed | |
| draft paper / conflicted paper allowed | confirmed | `ok: true`, and the value is stored |
| chair `u` = user number; chair `u` = non-PC user → 403 | confirmed | 403 for both GET and POST |
| 404 for a missing paper, 403 for an author | confirmed | |

## N042 Preference range and locking

No disagreements (N042-01…08).

| Claim | Result | Observed |
|---|---|---|
| `preference_min` > 0 refused | confirmed | `0` is accepted |
| non-whole values refused | confirmed, **extended** | `preference_min: -2.5`, `preference_max: 2.5` and `"abc"` are refused with the matching field |
| `preference_max` < 0 refused | **added** | `-5` → field `preference_max` (also `-20` with min `-10`) |
| `preference_editable` not boolean | **added** | `"maybe"` → field `preference_editable` |
| −100 accepted outside the range | confirmed | `-101` is refused with min −20; `20` is accepted at the edge |
| locked refusal carries `value`/`pref` | confirmed | with no earlier preference it carries `value ""`, `pref 0` |
| chairs unaffected by locking | confirmed | own preference, `u`, and `/assign` rows |
| range and locking apply to `pref` rows / `setpref` | confirmed, **added to N044**: N044 is the later feature | out of range: 200, `ok:false`, `valid:false`, no field, for `/assign` (chair and PC), `setpref` and `uploadpref`. Locked: a PC member's own `pref` row → 403, `setpref` → 403 |
| PC `POST /settings` → 403 | confirmed | |

## N043 Preference search

No disagreements (N043-01…09).

| Claim | Result | Observed |
|---|---|---|
| comparison forms | confirmed, **added `!=`** | `pref:=3` = `pref:3`; `pref:!=3` works |
| `prefexp:` comparisons, ranking X>Y>Z | confirmed | as Estrin with 3X/5Y/1Z: `>=Y` → [2,4]; `>Y` → [2]; `<Y` → [5]; `<=Y` → [4,5]; `!=X` → [4,5] (papers without a letter match none); bare `prefexp:Y` → [] |
| `pref:COUNT:` for non-chairs | confirmed, **added** | Estrin `pref:2:>0` → [1,4], the same as the chair |
| `pref:NAME` for a PC member → [] | confirmed, **refined** | naming themselves (`pref:estrin>0` as Estrin) works; `prefexp:NAME…` by a PC member → [] |
| `pref:NAME` by email / capitalised | confirmed | |
| author `pref:pc>0` | consistent with F07 scopes | [] |

## N044 Bulk preferences

No disagreements (N044-01…09).

| Claim | Result | Observed |
|---|---|---|
| `get/allrevpref` member order = `GET /pc` order | confirmed | Dottie Francis, George Varghese, Jon Crowcroft, Mary Baker. These members' user numbers and family names give different orders, so the test tells the three orders apart |
| `conflict` column values | **corrected/added** | `conflict` for author-declared and for chair-set conflicts; empty otherwise |
| `email` column position in `get/revpref` with `reviewer` | **added** | header `paper,title,email,preference` |
| PC member `get/revpref` with another `reviewer` | **added** | 200, header only, no rows |
| PC use of `get/allrevpref` ("not specified") | **corrected** | 405 |
| author `get/revpref` | **added** | 405 |
| row order of `setpref`/`uploadpref` | confirmed | file lines 3,1,2 → rows 1,2,3 |
| `name` column, header | confirmed, added | `["pid","action","email","name","preference"]` |
| non-PC caller | **corrected** | `pref` rows → 403; `setpref`/`uploadpref` → **404** ("Action not found"), not 403 |
| PC `uploadpref` with another `reviewer` → 403 | **corrected** | 200, `valid:true`, `assignment_count 0`; nothing set. (`setpref` with another `reviewer` is 403, as the spec said) |
| invalid values | **added** | `pref` row or `setpref` → 200, `valid:false`; bad `preffile` line (`1,abc`) → **403**, `valid:false` |
| `pid:"all"` order unspecified | kept | this probe gave 1,2,3; NOTES saw 2,3,1 |

## N045 More review assignment actions

No disagreements (N045-01…09).

| Claim | Result | Observed |
|---|---|---|
| rows carry `name` | confirmed | |
| first `unsubmitreview` row is the review's kind | confirmed | `secondaryreview` (with `round ""`) for a secondary review, then `unsubmitreview`; `assignment_count 1`; `format=summary` gives `["review"]` |
| PC refusal `valid:false` | confirmed | `pcreview`, `review` and `unsubmitreview` by a PC member → 403, `valid:false` |
| `round` column "when review changes a type" | **narrowed** | also on `clearprimaryreview` rows and the first `unsubmitreview` row; for other kinds it is now "not specified" |
| `review` without type → `pcreview`; same type again → 0 rows | confirmed | |
| unknown type, non-PC `pc` review | confirmed | 403 |
| "reviews are listed in creation order" | **corrected** | `GET /reviews` lists written reviews (draft/complete) before `"empty"` ones; each group is in creation order. A re-assigned review comes last among the empty ones. **This contradicts F13's "creation order"**; F13 was not edited (out of scope) and should be reviewed |

## N046 Assignment options and formats

No disagreements (N046-01…09).

| Claim | Result | Observed |
|---|---|---|
| `assignment_actions` "in order of first appearance" | **corrected** | alphabetical: request review, conflict, tag → `["conflict","review","tag"]`. Preference rows count as `"pref"` |
| header column order (`email,name` before `tag`) | **corrected** | columns follow first use by the rows: a tag row first gives `["pid","action","tag","email","name"]` |
| rows follow request order | **corrected** | true when the rows are sent in increasing paper order. Otherwise not request order: `[3 primary, 2 tag, 1 primary]` → 1,2,3, while `[2 tag, 1 primary]` keeps 2 first. Now "not specified" |
| `papers` lists papers whose tags changed | confirmed | reviews only → no `papers`. A dry run gives no `ids`/`groups`/`papers` (added) |
| `search` in the query string gives no `ids` (NOTES) | **removed** | the query string gave `ids` |
| bare `#hot` → `papers`, no `ids`; JSON `{"q":…}` works | confirmed | |
| `get/pcassignments` chair-only | confirmed, **added 405** | PC member → 405 |
| `get/pcassignments`: papers without PC reviews have no rows (spec followed evidence over NOTES) | confirmed | external reviews are not listed |
| `get/pcassignments` replay | confirmed | replaying restores the assignments |
| trailing commas | confirmed | `2,tag,hot` with nothing after the last value; an empty `round` gives a trailing comma in `/assign` `format=csv` too |
| CSV body, unknown member, one message per paper for a PC member | confirmed | |

## N047 Automatic review assignment

No disagreements with the recorded answers. Writer's rules, probed on new data:

| Claim | Result | Observed |
|---|---|---|
| never a member who already reviews the paper | confirmed | primary and optional PC review |
| as many requested reviews as possible | confirmed | max_load=1 with a conflict: E→1, V→2 even though V gave 50 to paper 1 (3/3 runs). Completeness also beats evenness |
| "prefers higher total preference" | **removed (false)** | E 100/99, V 2/0: the split varied between runs. E 10/5, V 8/0: varied (1 of 7). E 100 on all 3, V −50: V got 2 papers in one run |
| (new) even spread | **added** | new reviews per member differ by ≤ 1 (5,5,4; 2,2; 2,1,2). Only this run's reviews count (E with 2 existing still got 1 of 2). Evenness beats preferences |
| (new) highest-preference property | **added** | when every review can go to a member for whom the paper is among their highest preferences, it does (N047-02 setup and 2 variants, 3 runs each of other designs, all held) |
| `max_load` counts only this run | **corrected (false)** | existing reviews of any type (primary, secondary, PC), inside or outside `q`, count. E with 2 existing and `max_load=1` got none; with 1 existing and `max_load=2` got one |
| `review_ensure` counts existing reviews of any type | **corrected (false)** | it counts only reviews of the assigned `rtype` by members of `u`. An existing optional PC review or metareview did not count; nor did a primary by Jon when Jon was not in `u`. Jon in `u` (or default `u`) → it counted; a secondary counted with `rtype=secondary` |
| output order: paper, then `GET /pc` order | **corrected** | the second key is the order of `u` ([Jon, Baker] and [Baker, Jon] give opposite orders). Default `u` → `GET /pc` order (3 runs). With a conflicted member, papers were not in order (`2,1`; `3,1,2`), so that case is now "not specified" |
| 202 / `wait` while running | **corrected** | `POST` → 202. Polls gave 202 `"run"` then 200 `"done"`; `"wait"` was never seen, so it was removed. No token is needed (confirmed) |
| `rtype` `pc`/`meta` | confirmed | review types 2 and 5. `rtype=bogus` → 400, field `rtype`, `status failed` (added) |
| `u` as user numbers | confirmed | as an array of numbers or as the string `"[4, 6]"` |
| `assignment_pids` omitted when nothing changed | confirmed | "No changes" message. `incomplete_pids` still appears |
| `count` missing → 1; default `u` includes chairs; top-level `rtype` ignored; dry run | confirmed | Scott Shenker (chair) was assigned. A dry run reports `assignment_pids` and changes nothing |
| `review_per_pc` | confirmed, extended | count 2 → 2 each; count 3 with 2 papers → 2 each, no `incomplete_pids` |
| error answers | **corrected** | unknown autoassigner: 404 with **no** `status`. Count 0 / −1: 400, `status failed`. `count=abc`: 400, field `count`, no `status` |
| `autoassign_review_max_load_tag` | **removed** | not probed; no feature sets user tags |

**Recorded tests (N047-01, -02, -07) and invariants (-03…-06, -08):**
- **N047-01** follows from `u` holding exactly `count` members and the u-order rule (no conflicts).
- **N047-02** follows from the even spread plus the highest-preference property.
- **N047-07** follows from the corrected `review_ensure` rule: Estrin, who is in `u`, has a primary review.
- **N047-04:** max 3 reviews, and each member gets exactly 1.
- **N047-06:** each paper needs Diot.

None needs dropping. The one residual risk is N047-02: it rests on the highest-preference property, which was observed in every probe but is not a documented algorithm.

## N048 Autoassign clean-up methods

No disagreements (N048-01…08).

| Claim | Result | Observed |
|---|---|---|
| `lead`/`shepherd` as `clear` types | confirmed | both clear a lead/shepherd set by the chair. Effects are only observable through actions that no spec defines |
| `type=conflict` and author-declared conflicts | confirmed, **made explicit** | it removes both the author-declared (`true`) and the chair-set (`administrative`) conflicts |
| `type=review` / missing → 400 field `type` | confirmed, extended | `type=bogus` gives the same |
| nothing to clear → "No changes", no `assignment_pids` | confirmed | the same for `prefconflict` with nothing to do |
| `clear` `meta`; `u` limits | confirmed | |
| `prefconflict` shows `administrative` | confirmed | a reviewer with −100 gets the conflict, and the review stays |

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch05` → items checked 1373, missing 0.
- `python3 HotCrp/specs/check_leak.py batch05` → specs checked 8, hits 0.
- Word counts: N047 ≈ 1260 (`wc`, which counts code tokens); all others ≤ 1105.

## Post-freeze correction (2026-12-04, before any run used batch 5)

The batch-6 audit found, on two new arrangements, that `GET /reviews` lists reviews complete at least once first (in order of first completion; unsubmitted reviews keep their place), then all others in creation order. The earlier wording here ("written before empty") was a wrong generalisation that happened to fit the batch-5 tests. N045 was corrected and batch 5 re-frozen; every batch-5 answer still follows from it: the only frozen answer mixing review states, N045-07 (Estrin completes first, is unsubmitted, keeps her place before Varghese's complete review), fits the corrected rule, and the rule itself was confirmed by probes on two new arrangements.
