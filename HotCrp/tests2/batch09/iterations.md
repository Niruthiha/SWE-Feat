# Batch 9 (N073–N080): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`openapi.json`, `apidoc/subadmin.md` for `GET/POST /{p}/decision`);
- the setting descriptions (`decision`, `decision_visibility_author(_condition)`, `decision_visibility_reviewer`, `review_visibility_author(_condition)`, `review_blind`, `rf` with its `visibility` and `condition` components, `accepted_author_visibility`, `final_open`, `final_soft`, `final_done`, `final_grace`);
- `assigners.json` (`decision`, `cleardecision`), `searchactions.json` (`decide`, `get/final`);
- the keyword help (`help_keywords.txt`: Decisions, "final version uploaded"; the keyword names themselves are missing from that file and were confirmed by probes: `dec:`, `has:final`);
- the reference's answers.

## Before the first run

- **Probes.** 13 short probe scripts through `runner2.call`, covering every feature. The surprises are in `NOTES.md`. Five shaped the tests most:
  - **`accepted_author_visibility` is on by default.** So every N079 set-up turns it *off*: turning it on would change nothing, and the paired check would fail. The authors of an accepted paper are shown to the PC only once the decision is visible to authors. A decision visible to reviewers only is not enough.
  - **A final version on a rejected paper is not refused. It is ignored.** The answer is `ok: true`, `change_list: []`, with a warning ("Ignoring unknown field final"). The same happens when final versions are not open, or the decision is not visible to the author. A check on that answer cannot be linked: it is the same without the feature's key or set-up. So the catalogue's "refused" case is tested through `has:final`, after uploads on both papers (N080-02).
  - **The final-version keyword is `has:final`,** not a `status:` value (`status:final` → "not found" warning). `has:` was not registered by any earlier feature. It is registered under N080, its first use.
  - **"Present for PC members" never changes from the default.** So a check of the PC's view alone cannot pass the paired check. N078 tests change two fields in one step instead (for example, one field becomes `pconly` and another `admin`). The answer then shows one field kept and one hidden.
  - **Conflicted chair:** `POST /{p}/decision` by a chair conflicted with the paper sets the decision (the other chair reads 1), but its own answer shows 0.
- **Construction check** (offline, before any reference run): 79 tests, no errors. The registry fragment does not change the construction result of any batch01–08 test (0 errors when re-checked offline; no batch01–08 test sends `decision`, `blind`, `final`, `rf[].visibility` or `rf[].condition`, or searches with `dec:` or `has:`).

## Run 1: 78 of 79 kept

- All recorded (no invariant tests: nothing in this batch has an arbitrary output).
- No construction errors, no set-up failures, all deterministic.
- **Dropped by the filters:** N078-07 (field condition `#x`). It had a control (paper 1, tagged x, shows Overall merit) that is the same with or without the condition, and runner2 runs the paired check on the control. **Fix:** the control was removed. The check (paper 2's review has no Overall merit) differs in the paired run.
- **Hand check of every answer against its purpose:** no wrong purpose found. One detail was added to the notes: the chair's review list in N077-06 includes Varghese's empty assigned review, which has no ordinal.
- **Trimmed to at most 9 per feature.** 9 tests that were kept in run 1 were left out (listed in `DROPPED` in `make_tests.py`, with reasons; the IDs of the others stay as they were): N073-03, N073-05, N073-09, N073-12, N075-07, N075-11, N080-03, N080-07, N080-12. Their observed behaviour is recorded in `NOTES.md`.

## Run 2 (final)

- 70 of 70 kept, all recorded (no invariant tests).
- No construction errors, no set-up failures, all deterministic.
- Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 18 (N073 ×7, N074 ×9, N080 ×2) |
| keys (each with a key-paired difference) | 10 (N073-11, N076-09, N077-09, N078-09, N079-05, N079-07, N080-01, N080-04, N080-05, N080-06) |
| setup (each with a paired difference) | 42 (N073 ×1, N075 ×9, N076 ×8, N077 ×8, N078 ×8, N079 ×5, N080 ×3) |

Direct and keys tests that also have set-up steps of their own feature (for example a final upload before ) had a paired difference too.

**Fixes after run 1:** one (N078-07: control removed), plus the trim to 9 per feature.

## Pending set

None. Every test could be linked with the current runner2 rules (the nested keys  /  use the nested-key rule already in runner2).

## Totals

- Written: 79; in  after the trim: 70.
- Kept: 70 (70 recorded, 0 invariant).

## Regression check

-  after the final run: **68 of 68** reproduced. batch01–08 were not run.
