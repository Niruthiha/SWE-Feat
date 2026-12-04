# Batch 1 (N001–N010): iteration log

The tests were written in-session by an LLM (Claude) after probing the running reference through its API (no HotCRP source was read). All of them are recorded tests. None is an invariant test, because no checked answer in this batch is arbitrary.

## Before the first run

- I probed each feature's behaviour interactively with `runner2.call` before writing tests. The surprises are listed in `NOTES.md`.
- **Linking keys.** Assignment `action` values and search `q` strings are neutral keys, so the runner cannot credit a step to a feature through them. `POST /papers` is owned by F03 in `features.json`. Features whose behaviour lives in assignment actions (N004, N005, N010) or in `POST /papers` (N007) can therefore link a test only through a request key they introduce. The keys used:

  | Feature | Linking key | Source |
  |---|---|---|
  | N004 | `reason` on `withdraw` rows | the reference accepts it and stores it as `withdraw_reason` |
  | N005 | `name` on `contact`/`clearcontact` rows | HotCRP's own assignment output for contact rows has the header `pid, action, email, name` |
  | N007 | `object` and `status` in submission objects | the documented import/export form, e.g. `{"object":"paper","pid":"new",...,"status":"submitted"}` |
  | N010 | `conflict_type` on `conflict` rows | listed by `GET /assigners` |

  So a few tests send a key that is legitimate but not strictly needed. Example: `name` on a `clearcontact` row.
  *(Superseded in round 2: runner2 now credits actions and keywords, and these workaround keys were removed.)*
- To keep the paired check runnable, keys of feature k are never sent in the step that creates a paper. Otherwise skipping that step would lose `${pid}`. Example: `nonblind` and `collaborators` are set in a separate edit after the paper is created.

## Run 1: 97 tests written, 90 kept

| Test (run-1 id) | Problem | Fix |
|---|---|---|
| N001-02 "after a dry run the setting keeps its old value" | paired = 0. A dry run changes nothing, so the answer is the same with or without it. "Did not save" can never pass the paired rule | **dropped** |
| N001-04 "an invalid value is refused key by key" | construction: it sent only F01/F03 keys, so it was not linked to N001 | changed to a dry run (`dry_run=1`). Kept |
| N007-08 "an import can set a paper's status" | set-up failed ("Format error"). `${pid}` is substituted as the string `"1"`, and `POST /papers` refuses string pids | integer pids. Kept |
| N007-03, N007-07 | kept, but the string pid made the edit entry invalid. N007-07 reported field `pid` instead of `object` | integer pids. Answers now as intended |
| N010-01 "author declares an advisor conflict", N010-06 "clearconflict removes an author-declared conflict" | paired = 0. `"advisor"` is stored and shown as `"advisor"` even with `sf_pc_conflict_types` off, so the types setting made no difference | used `"collaborator"`, which shows as `true` when types are off. Kept |
| N010-02 "an unknown conflict type is refused" | paired = 0. `"bogus"` is refused whether or not types are on: this is F06 behaviour, not N010 | **dropped** |
| N010-09 "with PC conflicts not collected no conflicts are suggested" | paired = 0. `sf_pc_conflicts: false` does **not** empty `GET /potentialconflicts` | **dropped** (recorded as a surprise) |

Trimmed to at most 9 tests per feature (all of these were kept in run 1; I dropped the most redundant):
- N003 "a user who is not a contact cannot withdraw" (plain F03 permission);
- N005 "a contact finds the paper with t=a" (overlaps "contact can read/edit");
- N005 "a PC member cannot add contacts" (generic F11 permission);
- N006 "an edit based on an old timestamp" (same answer as `if_unmodified_since=0`);
- N006 "dry run of an edit conflict" (dry-run behaviour is covered by the `if_error`/`if_warning` tests);
- N007 "one modification applied to every match: status_list" (its effect is checked by the following test);
- N007 "a search-wide modification may not name a pid";
- N007 "PC members cannot use the bulk operation" (duplicate of the author refusal).

Relabelled 2 purposes that claimed more than the check shows:
- "a dry run reports the change but does not save it" → "a dry run reports what would change";
- "a dry-run import saves nothing" → "… reports what it would create, with pid new".

**Fixes counted as "human/LLM fixes" after run 1:**
- 6 tests changed: N001-04, N007-03, N007-07, N007-08, N010-01, N010-06;
- 3 dropped as unfixable: N001-02, N010-02, N010-09;
- 8 dropped as redundant, to stay within 9 per feature;
- 2 purposes relabelled.

## Run 2: 86 tests, 86 kept

No construction errors, no set-up failures, all deterministic, every paired check differs or is NA with the check credited to the feature. `runner2.py pilot` still reproduces 68/68 with the batch registry merged.

## Totals

- Written: 97. Final: 86. All 86 kept (recorded 86, invariant 0).
- Dropped: 3 that cannot pass the filters, plus 8 trimmed for redundancy (all 8 had passed).

## Round 2: revision for the stricter runner2

**What changed in runner2:**
- Assignment actions and search keywords are now credited to features.
- `POST /papers` now belongs to N007.
- A new key-paired check: a test linked only through feature k's request keys must answer differently without those keys.

**Registry fragment (`features_batch.json`):**
- **Actions:**
  - N004: `withdraw`, `revive`, `submit`, `unsubmit`;
  - N005: `contact`, `clearcontact`;
  - N010: `clearconflict`.
- **Keywords:**
  - N003: `status:`;
  - N009: `co:`.

  `status:ready` and `status:incomplete` (N004) share the `status:` prefix, so they are credited to N003. N004's status-search tests link through their action set-up steps (paired check).
- **Request keys removed from the fragment:**
  - `reason` (N004): the one test that sets a reason now sends `withdraw_reason`, the field name HotCRP's own assignment output uses.
  - `status` (N007).

**Workaround keys removed from tests:**
- `reason` on all withdraw rows except N004-01, which keeps a reason as `withdraw_reason` because it checks that the reason is stored.
- `name` on contact and clearcontact rows (6 tests). `name` stays only where a new user is created and its name is checked.
- `object` and `status` from all `/papers` objects except "an object of the wrong type is refused". Imports now use `submitted` and `withdrawn`.
- `conflict_type` from the N010 tests where it was not needed:
  - "none removes a conflict": plain conflicts first;
  - "clearconflict removes …": no types setting;
  - "after clearconflict …": no typed conflict and no control.
- `if_unmodified_since` from tests where it only served as a link.
- **Set-up restructured (N002, N009):** the settings step of feature k is now separate from the step that opens submissions, so the paired check no longer has to skip the opening of submissions.

**Tests dropped or replaced because of the key-paired check or the reviewer's list (9 tests: 4 replaced, 5 dropped; 3 N006 tests added):**

| Run-2 test | Why it failed the new rules | Now |
|---|---|---|
| N001-04 "invalid request saves nothing" (GET with `filter`) | `filter` did not change the compared field | replaced: a later **dry run** still lists `conference_name` in `change_list`, so the name was not saved. Key-paired: without `dry_run` the answer loses `dry_run: true` |
| N001-08 "PC member cannot dry-run settings" | the base app also answers 403 | replaced by "filter accepts groups joined with OR" |
| N004-07 "PC member cannot withdraw" | base-app 403 | kept as a direct test (`withdraw` action), with a **control**: the paper's author can withdraw (`valid: true`) |
| N005-09 "last contact cannot be removed" | — | now direct (`clearcontact` action); `name` removed |
| N006-03 "timestamp after last change is saved" | key-paired 0: the same success without the key | **dropped** |
| N006-04 "chair creates paper 7" | key-paired 0: `p=7` creates paper 7 without the key | **dropped**. The numbering is still checked by "new papers continue from 8", whose set-up creates paper 7 with `if_unmodified_since=0`, as the API docs recommend |
| N006-07 "an author cannot choose a paper number" | key-paired 0: refused either way | **dropped** |
| N006-08 `dry_run=if_error`, N006-09 `dry_run=if_warning` | key-paired 0: `if_unmodified_since` was only a link; `dry_run` is N001's key | **both dropped**. These modes cannot be linked to N006 (see NOTES) |
| — | — | added N006 "an edit based on a timestamp before the last change is refused" (re-added) |
| — | — | added N006 "a dry run of an edit conflict reports the conflict" (re-added) |
| — | — | added N006 "a delete guarded by `if_unmodified_since=0` is refused" (new; probed first) |
| N007-09 "authors cannot use the bulk operation" | base-app style permission test | replaced by "one modification applied to every paper a search matches" (`status_list`; re-added) |
| N009-03 "without the collaborators field the input is ignored" | key-paired 0: `change_list` is `[]` with or without the key | replaced by "with open anonymity `co:` also matches for PC members" |
| N010-06 "after clearconflict …" | control relied on `conflict_type` | the control was removed; the test now links through the `clearconflict` set-up step |

**Fixes counted for this round:** 40 tests touched, measured by diffing the old and new `tests.json` by purpose.
- **31 edited** (sent keys, steps or control changed):
  - **N004:** 8 tests. The `reason` key was removed, or became `withdraw_reason` in 2 tests; N004-07 gained a control.
  - **N005:** 4 tests, `name` removed from contact rows.
  - **N007:** 7 tests, `object`/`status` replaced by `submitted`/`withdrawn`.
  - **N009:** 7 tests, the `sf_collaborators` set-up split into its own step.
  - **N010:** 3 tests, `conflict_type`, the types setting and the control removed.
  - **N002-07:** freeze set-up split into its own step.
  - **N006:** 1 test, "new papers continue from 8", relabelled.
- **4 replaced** by a different test: N001-04, N001-08, N007-09, N009-03.
- **5 dropped:** the run-2 tests N006-03, N006-04, N006-07, N006-08 and N006-09.
- **3 added** for N006: 2 re-added from run 1, 1 new.
- First run under the new runner: 84 tests, 84 kept, no construction errors.

**Link modes of the 84 kept tests:**
- 13 direct (the check uses the feature's own operation, action or keyword);
- 19 by keys, all with a key-paired difference;
- 52 by set-up, all with a paired difference.

`runner2.py pilot` still reproduces 68/68 with this fragment merged.
