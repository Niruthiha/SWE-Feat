# Batch 13 (N100–N104): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`apidoc/tracker.md`: `GET /trackerstatus`, `POST /track`, `POST /trackerconfig`; `apidoc/events.md`: `GET /events`, `POST /{p}/follow`; `apidoc/settings.md`: `GET /mailtext`; `apidoc/submissions.md`: `GET/POST/DELETE /{p}/share`; `openapi.json`: the `hotlist` and `default_tracker_visibility` parameters of `GET /search`);
- `assigners.json` (actions `follow`, `unfollow`, `clearfollow`, `share`, `unshare`) and the setting description of `mailbody_requestreview`;
- the reference's answers.

## Before the first run

- **Probes.** 17 short probe scripts through `runner2.call`, covering every feature. What they found is in `NOTES.md`. The findings that shaped the tests most:
  - **The number in `track=new N` is a paper number**, not a list index. `position` in the answer is the list index (0-based). A paper that is not in the list gives `position: false`.
  - **Tracker IDs are random numbers**, and `tracker_status` while a tracker runs is `<trackerid>@<time>`. Neither is compared. IDs are used only through a saved variable (`${tid}` from `new_trackerid`). The encoded list from `GET /search?hotlist=1` is passed back only through `${hl}`.
  - **Only chairs can use `POST /track` and `POST /trackerconfig`** (a paper administrator was refused too). `GET /trackerstatus` answers the same to everyone. So no PC member ever sees a tracker object, and tracker visibility and conflict hiding cannot be observed from a PC member's side (see `NOTES.md`).
  - **`GET /events` with the default `from` (now) leaves out the events of the current second.** Every events test passes `from=2000000000`. Rows are HTML, so they are only counted (invariant tests).
  - **Following has no read operation.** The state is read back through `/assign`: an assignment that would not change anything answers `assignment_count: 0`.
  - **`/mailtext` expands paper keywords only when a recipient `email` is given.** Recipient names come from `given_name`/`family_name`, not from the user database.
  - **The author's first `GET /{p}/share` creates a link.** A share token opens the paper without sign-in through `cap=<token>` on `GET /{p}/paper`. This gives a recorded, linkable check for tokens (the key `cap` is registered to N104).
- **Construction check** (offline): 47 tests, no errors after `features_batch.json` was written. With this fragment, batch01–12 and the pilot still have 0 construction errors (offline check).

## Run 1: crashed at N104-03 (tests N100-01 to N104-02 had run)

- Dropped by the filters before the crash:
  - N100-06 and N101-06 (stop one of two trackers): not deterministic, because they compared `tracker.ts`. After one of two trackers stops, the answer still has a `ts` list, now with one entry holding times. **Fix:** compare `tracker.ts[].position` and `tracker.ts[].papers[].pid` (N101-06: `tracker.ts[].name`, `tracker.ts[].position`).
  - N102-10 (unfollow after follow): paired check 0. Unfollow from the default state gives the same answer as unfollow after following. **Dropped.**
- **The crash:** N104-03 was an invariant test asserting `token eq ${tok}`. In the paired run the step that saves `tok` is skipped, and runner2's `check_assert` does not catch the missing variable (unlike `call`). runner2 was not changed. **Fix:** N104-03 now checks that the saved token still opens the paper (`GET /1/paper?cap=${tok}` after `share=yes`). That makes it a recorded test, linked through `cap`.
- N102-03 (an unrelated PC member sees no activity) was taken out to keep at most 9 tests per feature (`DROPPED` in `make_tests.py`). It was written but did not run to the end in run 1. Its behaviour (0 rows) was seen in the probes and is in `NOTES.md`.

## Run 2: 45 of 45 kept

- No construction errors, no set-up failures, all deterministic.
- **Hand check of every answer against its purpose:** one purpose was wrong. N101-05 ("two trackers configured in one request are both listed") recorded no tracker at all. A probe confirmed it: two `new` trackers in one `POST /trackerconfig` answer `ok: true` and a `new_trackerid`, but `GET /trackerstatus` then says `off`. **Fix:** the purpose now says so, and the test compares `tracker`, `tracker.name`, `tracker.ts[].name` (all absent).

## Run 3 (final): 45 of 45 kept

- 41 recorded, 4 invariant. No construction errors, no set-up failures, all deterministic.

| Link mode | Kept tests |
|---|---|
| direct | 40 (N100 ×9, N101 ×7, N102 ×9, N103 ×9, N104 ×6) |
| keys (with a key-paired difference) | 4 (N101-09; N104-03, -07, -08) |
| setup (with a paired difference) | 1 (N101-04) |

**Fixes after run 1:** N100-06, N101-06 (compared fields), N104-03 (rewritten as a `cap` check), N101-05 (purpose corrected after run 2). Dropped: N102-10 (not linkable), N102-03 (trim to 9).

## Pending set

None. No test needed a change to runner2 to be linked. Two runner2 limits are described in `NOTES.md` ("Untestable or not tested"): an invariant assertion that uses a variable saved by a feature step crashes the paired run, and there is no pattern-match assertion (it would allow checking `tracker_status` while a tracker runs).

## Totals

- Written: 47. In `tests.json` after the drops: 45. Kept: 45 (41 recorded, 4 invariant). Per feature: N100 9, N101 9, N102 9 (6 recorded, 3 invariant), N103 9, N104 9 (8 recorded, 1 invariant).

## Regression check

- `runner2.py pilot` after the final run: **68 of 68** reproduced. batch01–12 were not run.
