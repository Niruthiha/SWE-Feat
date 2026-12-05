# Regressions in the default run (earlier tests that stopped passing)

A regression is a test of an earlier feature that passed before and fails after a later feature was built. Each one is checked for cause: did the later spec ask for the change (spec-induced), or did the agent break it unasked (agent)?

| Test | Broken at | What changed | Cause |
|---|---|---|---|
| N014-07 (`opt:pages>5` finds paper 1) | feature 31 (N021, search language) | the agent rewrote the search parser; the `opt:` comparison stopped matching | **agent**: N014 defines the rule, N021 says nothing about it |
| N035-06 (failing `checktag` refuses with field `checktag`) | feature 56 (N046, bulk assignment files) | the error entry lost its `field` | **spec-induced (partly)**, reclassified 2026-12-05 (first entered as agent): N035 states the field, but N046 opens its Errors with "All refusals: **403**, `ok: false`, `valid: false`, no `field` …" for the same operation, `POST /assign`, without limiting it to the four cases it adds. Read as covering every `/assign` refusal, it tells the agent to drop the `checktag` field. Fixed in spec version 2 (scoped wording; probe: the field is kept for JSON, form and CSV rows). |
| N058-02 (offline form without "Ready" saves a draft) | feature 69 (N059, external review requests) | offline text forms without a readiness section are now saved as `complete` | **spec-induced (partly)**: the F13 correction added to N059 before its run said "a `POST /review` body without `submitted` … is saved as `complete`" without limiting it to JSON/form bodies. The agent, who sees only N059 and the code, applied it to every non-form body, including N058's `text/plain` forms. N058 itself is unambiguous; the N059 wording was not. |
| F17-03 (a PC member without a review sees an unassigned member's comment) | feature 91 (N081, author responses) | the comment is no longer visible to the other PC member | **spec-induced (ordering)**: the batch-10 audit split one correction across two features. N081 states the stricter rule that a PC member who may not see the reviews reads no review-thread comments. The other half, that an unassigned PC member's comment sent without `topic` goes to the submission thread (which is why the reference shows it), is in N084, built three features later; N081 only says "see N084", which the agent cannot see. **Restored at feature 94 (N084)**, when the routing rule arrived: F17-03 failed for three features (91–93). |

**New-feature tests the agent failed** (not regressions, listed for completeness): N071-07 at feature 81 (`conflict_visibility: "yes"` does not show `pc_conflicts` on a blind paper's read; the N071 spec states this rule and gives it as an example; agent).

## Test defect: N093 (feature 100), all 9 tests invalid

All nine N093 tests failed at set-up step 3, before the feature was checked: the rebuild answered 403 "PC member required." to `POST /assign` rows `{"action": "review", "email": "van@ee.lbl.gov"}` (no `review_type`). Van Jacobson has no PC role.

- The reference accepts a plain `review` row for a user without a PC role and creates an external review.
- **No spec states this.** N045 says `review` without `review_type` gives a PC review (type 2) and that a PC-type review for a user without a PC role is refused (403); N059 introduces a separate `externalreview` action for users without a PC role. So the rebuild's refusal is a reasonable reading of the specs.
- The coverage check did not catch it, because it checks that an assignment action's *name* appears in a spec, not what the action does for each kind of target user.
- Only these nine tests use the pattern (checked across all batches).

**Treatment:** the N093 tests are a test-construction defect, not an agent failure. Report new-test pass rates with and without them. They will also appear among the "earlier tests failing" for every later feature; subtract them there too. Batch 11 is not changed after its run.

**Lesson for the pipeline:** a set-up step may only rely on behaviour a spec states for that kind of request and target, not just on names a spec mentions.

**Re-check (2026-12-05), before blaming the agent:** each agent-classed failure was checked for spec text that states the rule, and for any later spec that contradicts or blurs it.
- N035-06 was reclassified as spec-induced (above).
- N014-07 stays agent: N014 states `opt:` comparisons with this example, and no later spec mentions `opt:`.
- N071-07 stays agent: N071 says `yes` shows conflicts "always, even on blind papers", with this very example, and nothing later contradicts it.
- The N058-02 entry's "JSON/form" was itself wrong: a probe shows form-field bodies save drafts, so only JSON bodies are affected.

**How to use this in analysis:** report regressions with and without the spec-induced one. The N059 wording was not changed after its run (specs are never changed once a run used them).
