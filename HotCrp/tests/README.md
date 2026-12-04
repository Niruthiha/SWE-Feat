# Pilot tests: 10 features, recorded from the HotCRP reference (2026-12-04)

No agent runs and no API spend. The tests were written in-session by an LLM (Claude), as data, and checked automatically against real HotCRP.

## Current state (frozen 2026-12-04): 68 of 68 tests kept

Changes since the first run (round-3 decisions):
- **Fixture.** The fixture holds users (with fixed ids, roles and tokens) and the basic conference set-up (name and abbreviation) only. Tests create everything else through the API. The fixture format and loader are specified in `specs/F00.md`.
- **IDs of created objects.** They are not compared unless a spec states the numbering rule. Review IDs and comment IDs were dropped. Paper numbers stay, because F03 states the rule (1, 2, 3, … in creation order), and search results are lists of paper numbers.
- **Error answers.** For any failure, the `field` names in `message_list` are compared too. Message wording never is.
- **"Cannot see" tests.** They carry a **control** request from a user who *is* allowed to see the object, and the paired check runs on the control. 6 tests use one.
- **Redesigned tests.**
  - The two conflict tests that never exercised conflicts: the PC member now reviews first, then is declared conflicted.
  - "Clear an assignment": now two assignments, one of them cleared.
- **Display text dropped.** The potential-conflicts check compares only `uid`, `email` and `type`, not the HTML tooltip.

Kept per feature:

| F00 | F01 | F02 | F03 | F07 | F08 | F13 | F17 | F06 | F11 |
|---|---|---|---|---|---|---|---|---|---|
| 4 | 5 | 7 | 9 | 7 | 8 | 8 | 6 | 7 | 7 |

All 68 are deterministic (two runs from a reset), and all pass construction and the paired check (or are NA). The specs pass the leak and coverage checks (`../specs/README.md`). Frozen in `../FROZEN.json`.

The sections below describe the **first run** (59 of 68 kept), kept for the record.

## Files

| File | What it is |
|---|---|
| `registry.py` | The 10 pilot features in order. For each: the response fields its spec names (`OUT`) and the request keys it introduces (`IN`) |
| `pilot_tests.py` → `pilot_tests.json` | 68 tests. Each is a list of set-up steps, one checked request, and the fields to compare |
| `runner.py` | Applies the construction rules, runs every test twice from a reset (determinism), runs the paired check, and records answers |
| `results.csv` | One row per test: construction, set-up, deterministic, paired, kept, and the recorded answer |
| `expected/<test>.json` | The recorded reference answer of every kept test |

**Pilot order:**

F00 sign-in → F01 settings → F02 people → F03 papers → F07 search → F08 tags → F13 reviews → F17 comments → F06 conflicts → F11 assignments

- Comments replace review preferences.
- Reviews come before conflicts and assignments, so both of those change how reviews behave.

## Rules the runner enforces

- **Starting state:** users only. That is a chair plus the 22 named users from HotCRP's test data, each with an API token (`reference/setup_users.sh`). Everything else (papers, tags, reviews, comments, conflicts, assignments) is created through the API by set-up steps.
- **Crediting set-up steps:** each set-up step is credited to the latest feature among its operation and the request keys it sends. Declaring a conflict through `POST /paper`, for example, counts as the conflicts feature. Every step must be credited to a feature ≤ k.
- **The checked request:**
  - *local or base test:* it calls an operation of feature k;
  - *cross-cutting test:* it calls an operation of a feature ≤ k, and at least one set-up step is credited to feature k.
- **Compared fields:** the HTTP status, `ok`, and the listed fields. Each listed field must be named by the spec of a feature ≤ k.
- **Determinism:** two runs, each from a fresh reset, must give the same compared answer.
- **Paired check:** for tests with feature-k set-up steps, run again without those steps. The compared answer must differ, or the test is dropped. The check is "NA" when removing the steps removes a value a later step needs, such as the paper ID.

## Results

| | Count |
|---|---|
| Tests generated | 68 (4–9 per feature) |
| Needed a fix before they could run | 7: one generator bug (review scores passed as the paper variable) |
| Construction-rule violations | 0 |
| Set-up failures (after the fix) | 0 |
| Non-deterministic | **0** (with a reset before every run, IDs and the compared fields are stable) |
| Dropped by the paired check | 9 |
| **Kept** | **59** |
| Kept tests with a wrong stated purpose (all 59 checked by hand) | 3 (relabelled; the recorded answers were right) |

**Kept per feature:**

| F00 | F01 | F02 | F03 | F07 | F08 | F13 | F17 | F06 | F11 |
|---|---|---|---|---|---|---|---|---|---|
| 4/4 | 5/5 | 7/7 | 9/9 | 7/7 | 6/8 | 5/8 | 5/6 | 5/7 | 6/7 |

### What the paired check dropped

All 9 are "someone cannot see / cannot do X" tests:
- a private tag is hidden from others;
- authors don't see tags;
- a PC member without their own review doesn't see reviews;
- authors don't see reviews;
- self-review is refused when self-assignment is off;
- authors don't see PC comments;
- a conflicted PC member doesn't see reviews;
- a conflicted PC member doesn't see comments;
- a cleared assignment.

There are two different cases:
1. **The test never exercised the feature.**
   - "A conflicted PC member can't see reviews or comments": without the conflict, that member *still* can't see them, because PC members see reviews only after submitting their own.
   - So these tests didn't test conflicts at all. The paired check caught a real test-design error. Fix: give the member access some other way, then add the conflict.
2. **Hidden looks the same as absent.**
   - For example, "a private tag is hidden from another PC member": without the tag, that member also sees no tags.
   - These are useful leak tests (a rebuild that leaked private tags would fail them), but the pair cannot show they depend on the feature.

### What the hand check found (all 59 kept tests)

The answers were correct, as HotCRP defines them, but **3 stated purposes were wrong**. HotCRP behaves differently from what the generator assumed:
- an empty conference abbreviation is accepted;
- authors can list the PC, without email addresses;
- a PC member without a review still sees a reviewer-visibility comment.

The filters cannot catch this, because the reference defines the answer whatever the label says. It matters because purposes will feed the specs' goal layer. **Rate: 3 of 59 (5%).**

## Open issues for the next step

1. **"Cannot see" tests.** Proposal: let such a test carry a *control* request, the same request by a user who is allowed to see the object. Run the paired check on the control: it must differ with and without the feature-k set-up. The denial request itself is still recorded and compared. This keeps leak tests without weakening the link to the feature.
2. **Internal user IDs are visible in the API.** The `potential_conflicts` entries carry `uid`. Either the users fixture gives every rebuild the same user IDs, or `uid` is never compared. Recommendation: put IDs in the fixture, since they are part of the visible interface.
3. **Display text.** Some fields embed HTML or HotCRP's message format (`reviewer`, `description` starting `<0>`). The pilot compares only plain fields (`reviewer_email`) and never message text. The specs need a rule for whether message wording counts as interface.
4. **Next:**
   - write the 10 specs (goal and interface layers) from `openapi.json`, the API docs and these recorded examples;
   - run the leak check and the coverage check: every compared field above must appear in the spec of its feature or an earlier one.
