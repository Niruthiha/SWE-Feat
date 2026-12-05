# Batch 12 (N094–N099): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`apidoc/settings.md`: `GET/POST /namedsearch`, `GET/POST /namedformula`; `apidoc/search.md`: `GET /search`, `GET /graphdata`; `apidoc/assignments.md`: `POST /autoassign`);
- the setting descriptions (`named_search`, `automatic_tag`) and `autoassigners.json` (`discussion_order`, parameter `tag`);
- the app's help text, the "Formulas" help page of the reference (`/help?t=formulas`: the `formula:` and `show:` keywords, the expression language, aggregate functions);
- the reference's answers.

## Before the first run

- **Probes.** 9 short probe scripts through `runner2.call`, covering every feature. What they found is in `NOTES.md`. The findings that shaped the tests most:
  - **Named searches and named formulas use structured form keys** (`named_search/1/name`, `formula/1/expression`, …). A JSON body was ignored (`ok: true`, nothing changed). The form keys are registered as N094/N096 request keys.
  - **Refusals from `POST /namedsearch` and `POST /namedformula` are 200 with `ok: false`** and a `field` such as `named_search/1/name`. Only the non-PC `GET /namedsearch` is 403.
  - **A formula display field is named `formula:<expression>`** (`papers[].formula:avg(OveMer)`). A named formula alone (`f=meanov`) gives a field named with an abbreviation (`formula:Mea`). That name looked arbitrary, so it is not used; `meanov*2` keeps the expression as the name.
  - **Formula IDs can only be used through a saved variable, and a saved list cannot be indexed.** So named formulas are not edited or deleted in the tests (edits need the numeric `id`; the name does not work).
  - **`discussion_order` needs its `tag` inside `param`** (`param=["tag=disc"]`). A top-level `tag` gave 400 "Tag required". It runs as a job (202 plus polls of `GET /job`), and the tag values it picks (e.g. 1, 2, 4, 5) are arbitrary, so those checks are invariant tests.
  - **Graph data:** the order of points and the review labels (`"1A"`) are not specified, so the data is checked with invariant tests (counts and sums). The graph type, data format and id format are recorded.
  - **Automatic tags:** manual removal and manual addition are silently ignored (200, `ok: true`, tags unchanged).
- **Construction check** (offline): 55 tests. The first check, before `features_batch.json` was written, reported the expected unknown keys. After it was written: no errors. With this fragment and batch 11's, batch01–10 and the pilot still have 0 construction errors (offline check).
- **Link modes planned:** N094, N095, N097 direct (own operations or keywords; N095 through the keyword `formula:` and formula values of `f`/`sort`). N096 direct, or set-up for searches that use a named formula. N098 set-up (the setting `automatic_tag`). N099 set-up (the autoassigner name), and direct for refusals.

## Run 1: 51 of 55 kept

- No construction errors, no set-up failures, all deterministic.
- **Dropped by the filters (4) and what was done:**
  - N094-02 (`ss:hotones` gives the same ids as `#hot`): direct, but the saved search is an N094 set-up step, so runner2 ran the paired check. That check compares the control, and the control (`#hot`) was the same with or without the search. **Fix:** control removed. Without the search, `ss:hotones` finds nothing and warns, so the answer differs.
  - N094-05 (a PC member may not change the chair's search): the paired run's refusal had the same field ("You can't change" vs. a search that does not exist). **Fix:** control added: the chair's `GET /namedsearch` still shows the search unchanged (empty in the paired run).
  - N094-08 (`ss:` after deletion finds nothing): the same answer as a search that never existed. **Fix:** two searches are saved and one is deleted; the check is the list, which keeps only the other.
  - N099-03: an invariant did not hold. The test assumed a paper outside the search (`q=1 2 3`) keeps its old `disc#100`. In fact **it loses the tag**: `order:disc` returned only papers 1–3. **Fix:** the assertions and the purpose now state that (`len_eq 3`, `all_in [1,2,3]`).
- **Hand check of every answer against its purpose:** no wrong purposes.

## Run 2 (final): 51 of 51 kept

- 55 tests after the fixes, of which 4 kept tests were left out to keep at most 9 per feature (`DROPPED` in `make_tests.py`; the other IDs stay stable): N094-03 (a PC member lists the chair's search without `editable`; N094-04's control shows the same), N097-01 (CDF type and format; covered by N097-02, -07 control, -08), N097-03 (scatter of two review fields: `style_xyi`, `id_format` `rid`), N098-10 (`GET /settings` echoes the automatic tag). Their behaviour is in `NOTES.md`.
- The fixed tests were verified in this run only (the run used the trimmed set; the trimmed tests had been kept in run 1).
- 51 of 51 kept: 43 recorded, 8 invariant. No construction errors, no set-up failures, all deterministic.

| Link mode | Kept tests |
|---|---|
| direct | 35 (N094 ×9, N095 ×9, N096 ×6, N097 ×9, N099 ×2) |
| keys (with a key-paired difference) | 1 (N098-09) |
| setup (each with a paired difference) | 15 (N096 ×3, N098 ×8, N099 ×4) |

**Fixes after run 1:** 4 tests reworked (N094-02, N094-05, N094-08, N099-03), then the trim to 9.

## Pending set

None. Every test could be linked with the current runner2 rules. Not done for lack of a runner feature: editing or deleting a named formula by its ID (it would need saving one element of a list, e.g. `formulas[0].id`). See `NOTES.md`.

## Totals

- Written: 55. In `tests.json` after the trim: 51. Kept: 51 (43 recorded, 8 invariant). Per feature: N094 9, N095 9, N096 9, N097 9 (5 recorded, 4 invariant), N098 9, N099 6 (2 recorded, 4 invariant).

## Regression check

- `runner2.py pilot` after the final runs of batches 11 and 12: **68 of 68** reproduced. batch01–10 were not run.
