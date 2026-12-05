# Batch 6 (N049–N058): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`openapi.json`, `apidoc/reviews.md`, `apidoc/settings.md`, `apidoc/subadmin.md`);
- the setting descriptions;
- the keyword help;
- the reference's answers.

## Before the first run

- **Probes.** 17 short probe scripts through `runner2.call`, covering every feature. The surprises are in `NOTES.md`. Four shaped the tests most:
  - **`version` is not a counter**, and review ids are created-object ids. So neither is compared. Both are only saved and reused (`${rid}`, `${v1}`).
  - **`override` is honoured only in a form-encoded `POST /review`.** So the N050 tests send form fields.
  - **Several features have no operation or key of their own that runner2 can credit:**
    - N054's `u` and `email` are neutral, and `DELETE /{p}/review` is F13's. N054 is linked through `create_users`;
    - N057's `POST /reviews` is F13's. It is linked through `rq` and the review objects' `rid`;
    - N050's deadlines are nested inside N049's `review` setting;
    - N058's text forms carry no key at all.

    The last two (plus N057's display ordinals) went into `pending/` with a proposal.
  - **Ids of new review fields and rounds are not predictable** (a checkbox field got `s99`; new rounds got ids 2 and 3). So `rf[].id` and `review[].id` are never compared, and new review fields are sent with an explicit `order`.
- **Construction check** (offline, before any reference run): 71 tests, no errors. Two `out` names that earlier features already register (`pid`, F03; `conflict`, N006) were removed from the fragment.

## Run 1: 68 of 71 kept

- No construction errors and no set-up failures. All three drops were for the link.
- **N049-03** (reviewround to an unknown round): paired 0. Without the round settings, the round is just as unknown.
- **N052-06** (`all_assignments_complete`: a complete review of paper 1 is not enough while the member's assignment on paper 2 is unfinished): paired 0. **The purpose was wrong.** The member saw paper 1's reviews in both runs, because his own review of paper 1 was complete.
- **N055-07** (per-item `if_vtag_match` in `POST /reviews`, sent as the saved tag): key-paired 0. **The item-level tag sent as a string was ignored**, and the edit was saved.
- **Hand check of every kept answer against its purpose:** one purpose sharpened (N050-04: the chair's own new review is a draft). No wrong answers.

**Fixes after run 1:**
- N049-03: the round settings removed from its set-up. It is direct (the check is N049's operation), so it no longer needs a paired difference.
- N052-06 replaced by: a member who has completed his only assignment (paper 2) sees paper 1's reviews without reviewing paper 1.
- N055-07 replaced by a per-item `if_vtag_match: 0` (a number), after a probe showed that numbers are honoured. Added N055-08: the batch-wide `if_vtag_match` parameter of `POST /reviews`.

## Run 2 (final): 72 of 72 kept

- 72 recorded, no invariant tests.
- No construction errors and no set-up failures.
- **All 68 answers kept in run 1 are identical in run 2.** So those tests gave the same answer in two separate runs, with two resets each.
- Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 13 (N049-03, -04, -06; N051-01, -02; N056-01 … -08) |
| keys (each with a key-paired difference) | 26 |
| setup (each with a paired difference) | 33 |

## Pending set (not part of `tests.json`)

- 14 tests in `pending/tests.json` (`pending/make_pending.py`): N050 ×6, N057 ×2, N058 ×6. The proposal is `pending/PROPOSAL.md`, with three rules: nested request keys, parameter values, body content types.
- They were recorded with a scratch copy of runner2 kept outside the repository.
  - **First recording: 13 of 14.** N050-03P was paired 0: the deadline was set on round id 1, which was not R1.
  - **After the fix: 14 of 14.** The 13 unchanged answers were identical in both recordings.
- runner2 was not changed.

## Regression check

- `runner2.py pilot` after run 2 and the pending recording: **68 of 68** reproduced.
- batch01–05 were not run.

## Totals

- Written: 72 in `tests.json`.
- Kept: 72 (72 recorded, 0 invariant). Dropped in the final run: 0.
- Pending: 14 (N058 has no kept tests; all 6 of its tests are pending).
