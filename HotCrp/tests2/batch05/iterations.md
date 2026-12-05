# Batch 5 (N041–N048): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were the public API description (`openapi.json`, `apidoc/revpref.md`, `apidoc/assignments.md`, `apidoc/tasks.md`), the assigner, autoassigner and search-action lists, the setting descriptions, the help text, and the reference's answers.

## Before the first run

- **Probes.** I ran 15 short probe scripts through `runner2.call`, one or more per feature, plus a timing probe for automatic assignment. The surprises are listed in `NOTES.md`. Two shaped the tests most.
- **Automatic assignment runs as a background job.** `POST /autoassign` always answered 202 with a job id within about 8 ms. The job finished 20–60 ms later; every parameter I tried to make it wait was ignored. runner2 has no wait step, so every autoassignment is followed by **40 polls of `GET /job?job=${job}`** (each takes about 4 ms). In the probes the job was done by the 4th poll. These polls are ordinary requests a client following the job would make; the evidence files show them as one line "×40".
- **Which automatic assignments are arbitrary.** The reference's choice differed between two resets whenever several assignments were equally good. For example, count 1 over three members gave a different paper-to-member mapping each time. So:
  - recorded tests are used only where the result is forced: `u` names exactly as many members as `count`; one strong preference per paper; `review_ensure` with one paper already covered;
  - the other autoassignment tests are invariant tests (5).
- **One feature could not be linked under runner2 v5: N048** (autoassigners `clear` and `prefconflict`). Its 8 tests first went into a `pending/` set with a proposal. The coordinator later adopted the proposal in runner2 (see "Pending set, then merged" below).
- **Construction check (offline, before any reference run):** 63 tests. One error: N043-09 searched `pref:any:<=-100`, and runner2 read `any:` as an unregistered keyword. I changed it to `pref:pc<=-100` (a PC member searching the whole PC).

## Run 1: 61 of 63 kept

- No construction errors and no set-up failures.
- **Dropped: N042-08** ("a PC member cannot change the preference settings"). Its link is the keys mode. Without the N042 keys, the PC member's `POST /settings` is still refused (403). So the answer does not depend on N042.
- **Dropped: N047-05** (`max_load=1`, count 2, three members, compared exactly). `assignment_pids` and `incomplete_pids` differed between the two runs: `[1, 2]` / `[2, 3]` in one. With `max_load` the optimiser can put two reviews on one paper and none on another.

**Fixes after run 1:**
- N042-08 replaced by "`preference_max` must be a whole number" (keys mode; without the key, `POST /settings` succeeds).
- N047-05 turned into an invariant test: after the run, `re:estrin` finds exactly one paper (each of the three members gets exactly one review, because the cap is 1 and the demand is 6).
- N047 had 10 tests. I removed the invariant "`re:2` finds every paper", because N047-03 already checks the count on paper 1. N047 now has 9.

## Run 2: 62 of 62 kept (N041–N047)

- Recorded 57 of 57 and invariant 5 of 5.
- No construction errors and no set-up failures.
- **Every answer of a test that did not change is identical to run 1.** The N047 tests after the removed one were compared under their new numbers. So 60 tests gave the same answer in two separate runs, with two resets each.
- Hand check of every kept answer against its stated purpose (including the 8 N048 tests): no wrong purposes found.

## Pending set, then merged

**Pending set.** The 8 N048 tests were first recorded with a scratch copy of runner2 kept outside the repository. The copy added two rules:
1. a fragment key `autoassigners` credits the value of `autoassigner` sent to `/autoassign`, as `actions` does for `/assign` and `/searchaction`;
2. in the paired run, a set-up step that needs a variable that only a skipped step saved is skipped too. Without this, the 40 job polls need `${job}` from the skipped `POST /autoassign` step.

Results:
- with rule 1 only, 2 of 8 were kept. The 6 setup-linked tests ended as `paired = NA (missing variable 'job')`;
- with both rules, 8 of 8 were kept.

**Merged.** The coordinator adopted both rules in `runner2.py`, in its own wording. Grading never skips steps, so rule 2 does not affect grading. Then:
- the 8 tests were moved into `make_tests.py` / `tests.json` (ids `N048-01` … `N048-08`);
- `features_batch.json` registers `autoassigners`:
  - N048: `clear`, `prefconflict`;
  - N047: `review`, `review_ensure`, `review_per_pc`. N047's tests send these values, so without the registration they would be unknown values (a construction error). N047's links do not change: its tests already link through its own operations;
- `pending/` was removed.

## Run 3 (final, runner2 with the adopted rules): 70 of 70 kept

- Recorded 65 of 65 and invariant 5 of 5.
- No construction errors and no set-up failures.
- **All 68 answers that can be compared are identical to the earlier runs:**
  - N041–N047 against run 1, under the current numbers;
  - N048 against the scratch-runner recording.

  The other two tests (N042-08 and the invariant N047-04) were new in run 2; they were kept in runs 2 and 3.
- Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 35 |
| keys (each with a key-paired difference) | 10 (N042-07, N042-08, N046-01 … N046-08) |
| setup (each with a paired difference) | 25: 20 recorded (including 6 of N048), plus all 5 invariant tests (N047-03, -04, -05, -06, -08) |

## Regression check

- `runner2.py pilot` was run after run 2: **68 of 68** reproduced. That was with the earlier runner2 and with this fragment merged.
- It was not re-run after the runner2 change, because only batch05 was to be run at that point.
- batch01–04 were not run.

## Totals

- Written: 70 in `tests.json`.
- Kept: 70 (65 recorded, 5 invariant). Dropped: 0 in the final run.
- Nothing is pending.
