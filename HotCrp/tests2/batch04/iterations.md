# Batch 4 (N031–N040): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were the public API description (`openapi.json`, `apidoc/tags.md`), the setting descriptions, the assigner and search-action lists, the help text, and the reference's answers.

## Before the first run

- **Probes.** I ran 12 short probe scripts through `runner2.call`, one or two per feature, plus a determinism probe: two resets running the same order and ranking actions. The surprises are listed in `NOTES.md`. The one that shaped the tests most: **tag values written by `nexttag`, `tag/add_order` and `tag/define_order` without `gapless`, and by several `tag/calculate_rank` methods, have arbitrary gaps that change from one reset to the next. Only the order they produce is stable.** So:
  - tests of those actions check the order with an `order:` search;
  - exact values are compared only with `gapless` / `seqnexttag`, or for the `range` method, whose values were stable.
- **Two kinds of test could not be linked under runner2 v5.** They went into `pending/` with a proposal (`pending/PROPOSAL.md`):
  - **chair-only `~~` tags (N031, 5 tests).** `~~` is only a form of tag name. It is sent in F08's fields (`add_tags`, `tags`) and in F08's `#` search term, so nothing in the request belongs to N031;
  - **non-empty vote reports (N039, 2 invariant tests).** `vote_report` is HTML. An invariant test needs an assertion that cannot pass on an empty answer, and no existing op can test a substring of a string.
- **Before the first run, I moved three direct tests off set-up that would fail the paired check.** runner2 drops a direct test whose feature-k set-up step does not change its answer. The tests were:
  - N039 "author" and "no tag": the approval setting does not change these answers;
  - N040 "Schulze values", "range" and "PC member refused": these now run without the `tag_rank` setting step.
- **Construction check (offline, before any reference run):** 86 tests, 0 errors.

## Run 1: 85 of 86 kept

- No construction errors and no set-up failures.
- **Dropped: N040-01** (Schulze values without `tag_rank`, compared exactly). Its `assignments[].tag` values differed between the test's two runs. The first run gave `grank#4/#8/#8/#999`.
- **Kept but with a wrong purpose: N035-08.** I expected a PC member's `copytag` onto the read-only tag `accept` to be silently skipped (`valid: true`, no assignments), as in an earlier probe. The reference answered **403, `valid: false`**. The recorded answer is right; I relabelled the purpose. (In the probe, the same PC member had just cleared the source tag from that paper. That is probably why there was nothing to refuse.)

**Fixes after run 1:**
- N040-01 now uses the `tag_rank` setting (as in the probes, where the values had been stable);
- N035-08 relabelled.

## Run 2: 86 of 86 kept, but N040-01 was not reproducible

- All 86 were kept.
- I compared every recorded answer with run 1. Only N040-01 differed, and that was expected because its set-up had changed.
- However, N040-01's values were `grank#2/#4/#4/#999`, where the probes had given `#1/#2/#2/#999`. The values are stable within one run's two resets but **not across sessions**, even with `tag_rank` set. A rebuild could not be held to them.

**Fix after run 2:** N040-01 sends `gapless=1` and runs without the `tag_rank` setting step (direct link, no paired check). With `gapless` the values were `1, 2, 2, 999` in two probe sessions.

## Run 3 (final): 86 of 86 kept

- Recorded 85 of 85 and invariant 1 of 1.
- N040-01 = `grank#1, #2, #2, #999`.
- **Every other answer is identical to runs 1 and 2.** So 85 tests gave the same answer in three separate runs (six resets each), and N040-01 matched the gapless probes.
- No construction errors and no set-up failures. Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 30 |
| keys (each with a key-paired difference) | 3 (N033-09, N037-07, N037-08) |
| setup (each with a paired difference) | 53 (incl. the invariant N034-08) |

## Pending set

The pending set was recorded with a scratch copy of runner2 kept outside the repository. The copy adds the `tagprefixes` fragment key and the `str_contains` assertion op. **All 7 were kept:**

| Test | Link mode under the proposal |
|---|---|
| N031-01P, -02P, -05P | setup, paired 1 |
| N031-03P, -04P | direct |
| N039-01P | direct, paired 1 |
| N039-02P | direct |

runner2 itself was not changed.

## Regression check

- `runner2.py pilot` with this fragment merged: **68 of 68** reproduced.
- batch01–03 were not run.

## Totals

- Written: 86 in `tests.json` and 7 in `pending/tests.json`.
- Kept: 86 (85 recorded, 1 invariant). Dropped: 0 in the final run.

## Dropped after the spec audit (2026-12-04)

N040-03 (irv exact order), N040-04 (range exact values) and N040-05 (randomwalk exact order) were removed: the audit found no verifiable rule for these exact results (a fitted range formula failed on a new data set), and a spec that lists recorded orders would only let a rebuild copy answers. The N040 spec keeps the verified properties. Batch 4 now has 83 tests.
