# Batch 2 (N011–N020): iteration log

The tests were written in-session by an LLM (Claude) after probing the running reference through its API. No HotCRP source was read. All of them are recorded tests. None is an invariant test, because no checked answer in this batch is arbitrary: document hashes are content hashes, and every list comes back in a stable order.

## Before the first run

- I probed each feature with `runner2.call` (about 11 short probe scripts) before writing tests. The surprises are listed in `NOTES.md`.
- **Uploading documents.** `POST /upload` answers **501** ("Upload API not available on this site"). Documents are therefore sent inline in the paper object, as `{"content": ..., "mimetype": ..., "filename": ...}`. The reference accepts this, and it is the same shape as the documented ZIP form (`{"content_file": ...}`).
- **Document bytes.** `GET /document` answers the raw document, not JSON. The runner records the body of a non-JSON answer as `_raw`, so `_raw` is registered as an N011 response field. The N011 spec must say that the answer body is the document itself.
- **How custom-field features link.** The runner sees only top-level request keys. Everything inside a `sf` entry (`type`, `visibility`, `condition`, `wordlimit`, `max_submissions`, …) is invisible to it, and `sf` itself belongs to F03. So the settings step that creates a custom field is credited to F03. In paper objects, the reference names custom fields by their **field name** (`"Pages"`, `"Artifact available"`), both in answers and in `message_list[].field`, and accepts that name as the request key. Each of N014–N019 therefore uses its own field names, and registers them as its request keys:

  | Feature | Field keys |
  |---|---|
  | N014 | `Pages`, `Artifact available`, `Track`, `Areas`, `Score`, `Code URL` |
  | N015 | `Has artifact`, `Artifact link`, `Reviewer notes`, `Admin notes`, `Funding`, `Locked note` |
  | N016 | `Slides`, `Supplement`, `Appendix`, `Artifact` |
  | N017 | `Summary`, `Motivation`, `Keywords` |
  | N019 | `Certification` |

  The values have to be sent anyway, so no key was added just to make a link. But the link proves that the field's value was set, not that the property under test (visibility, condition, limit) was set. The recorded answers are what check those properties.
- **Shared key `submission`.** The paper's main document key (`submission`, N011) has the same name as the submission-class setting (`submission`, N020). The key belongs to the first feature that introduces it, N011. So N020's class set-up steps are credited to N011, and N020 tests link only through `sclass` / `submission_class` and the `sclass:` keyword.
- **Refusals reported as `ok: true`.** Several limits refuse a value with a status-2 message but still answer `ok: true`, with an unchanged `change_list` (checkbox `max`, topic `max`, `max_submissions`). Message fields are compared only for failures. Removing the key also gives `change_list: []`, so a direct refusal test cannot pass the key-paired check. These tests are written as "two papers": a valid value on one paper (the **control**), the over-limit value on the other (the check). The paired check then sees the control change.
- **Keys of feature k are kept out of the paper-creation step wherever possible.** Otherwise skipping that step in the paired check would lose `${pid}`.

## Run 1: 83 tests written, 80 kept

No construction errors, no set-up failures, all deterministic.

| Test | Problem | Fix |
|---|---|---|
| N011-09 "after the document is removed, GET /document answers not found" | paired = 0. Both N011 steps (attach, remove) were skipped, and without them the answer is the same 404 | the PDF is now attached in the paper-creation step. The paired check is NA (it loses `${pid}`), which is allowed for a direct test. Kept |
| N020-07 "the chair moves a paper back to the default class with `unnamed`" | paired = 0. `sclass:short` is `[]` with or without the class steps | a second paper stays in the class, so the answer is `[2]` (without the class steps: `[]`). Kept |
| N020-08 "after a class's deadline its papers cannot be edited; papers of the default class still can" | paired = 0. The paired check compares only the control (an edit of a default-class paper), which is `valid: true` either way | the control was removed, so the paired check compares the check itself (`valid: false` vs `true`). The purpose was reworded to "… (the main deadline is still open)". Kept |

**Fixes counted after run 1:** 3 tests changed (N011-09, N020-07, N020-08), 0 dropped, 1 purpose reworded (N020-08).

## Run 2: 83 tests, 83 kept

No construction errors, no set-up failures, all deterministic. Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 17 |
| keys (each with a key-paired difference) | 32 |
| setup (each with a paired difference) | 34 |

With `features_batch.json` merged:
- `runner2.py pilot` still reproduces 68/68.
- `runner2.py batch01` still keeps 84/84. Its `results.csv` and `expected/` came out byte-identical.

## Totals

- Written: 83. Kept: 83 (recorded 83, invariant 0). Dropped: 0.
- Tests per feature: N011 9, N012 7, N013 7, N014 9, N015 9, N016 9, N017 8, N018 9, N019 7, N020 9.
- Behaviours probed but not written as tests are listed in `NOTES.md` ("Left out").
