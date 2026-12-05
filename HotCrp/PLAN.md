# HotCRP rebuild experiment: plan (draft, 2026-12-04)

## Goal

Mini-CRP is the controlled experiment:
- the **same system**, with the **same features** and the **same tests**;
- built in **different designs**: the agent's own choice, modular, and information hiding (Parnas), using prompts like the SlopCodeBench pilot's;
- each design gets the **same new features, one at a time**;
- we compare **cost, effort and correctness** per feature.

**Why HotCRP.** Mini-CRP (4 core features plus a few more) was too small:
- every run solved everything;
- the program fit in the agent's context, so modularity could not pay off.

The system has to grow past what the agent can hold in context, which means hundreds of features.

**The bottleneck is testing, not building.** Shyam started the larger rebuild but could not check by hand that each test matches its feature in all three designs. HotCRP's own tests are PHP, the rebuild is Python, and not every commit has tests.

**The fix (agreed direction):**
- Real HotCRP is the reference.
- End-to-end tests run against both HotCRP and each rebuild, at the API level first, then the UI.
- That fixes the interface (same API, same names). This is fine: the interface is part of the specification, and the implementation is not.

## Pipeline as built

This section describes how the pipeline actually works now. The diagram and stage notes further down are the first plan, kept for the record.

**Terms used below:**
- **The reference:** real HotCRP, pinned at commit `0e62c2e` and running locally in Docker (`reference/`). It defines what a right answer is.
- **The rebuild:** the program the coding agent writes, one feature at a time.
- **Black box:** we learn HotCRP's behaviour only from its public documents and from the answers it gives to HTTP requests. Nobody who writes a spec or a test reads HotCRP's code, and neither does the coding agent.
- **Feature k:** the k-th feature in the build order. The features before it are "earlier features".

### 1. Working out what HotCRP does (reverse engineering, black box)

There were three sources, all outside HotCRP's code:
1. **Public documents** shipped with HotCRP:
   - the API description (`devel/openapi.json`: 98 operations on 73 paths);
   - the per-area API guides (`devel/apidoc/*.md`);
   - the settings descriptions;
   - the lists of assignment actions, search actions and automatic-assignment methods (saved in `features/public_api/`);
   - the search-keyword help page.
2. **Questions to the running reference.** An agent sends a request and reads the answer, for example "what does a PC member get for paper 1 when `conflict_visibility` is `no`?". This is how we found behaviour the documents leave out or get wrong. Examples:
   - the API guide calls a review's `version` a counter, but HotCRP returns large non-consecutive numbers;
   - `override` works only when the request is sent as a form;
   - automatic assignment always runs as a background job.
3. **Repeat checks.** Every claim that goes into a spec is either seen in a recorded answer or checked by a fresh request on new data. A claim that cannot be checked cheaply is removed or marked "not specified".

HotCRP's code is used for one thing only: the leak check (step 5) reads it to list internal names that must not appear in a spec. The checker reads the code; no person or agent writing specs or tests does.

### 2. Extracting the features

1. **Operations.** `features/build_ops.py` reads `openapi.json` and lists every operation: method, path, area, parameters, body fields, read or write (`features/operations.csv`).
2. **Base features.** `features/group_features.py` groups the operations into user-level features: 26 features, 81 operations, and 17 browser-only operations excluded with a reason (`features/features.csv`). Ten of these were built first (F00–F17, the pilot).
3. **New features.** The catalogue (`features/catalogue.csv` and `catalogue.md`) lists 101 more features, N001–N104 with N090–N092 dropped. A feature is something a HotCRP user would name as one capability, such as "final versions after acceptance". Each row records:
   - the operations, settings, actions and search keywords it introduces;
   - what it changes in earlier features;
   - which features it depends on;
   - its kind (local or cross-cutting) and size (S, M, L);
   - one API answer that shows the feature exists (`testable_by`);
   - the public file it comes from.

   A feature is split only where HotCRP itself separates things: separate settings, operations, assignment actions or keyword families.
4. **Build order.** Features are ordered by dependency (a feature comes after every feature it needs) and built in 13 batches of about 8 to 10 features. The registry `tests2/features.json` holds the order, plus what each feature owns, filled in batch by batch (`tests2/batchNN/features_batch.json`):
   - its operations;
   - the request keys it introduces (`in`) and the answer fields it introduces (`out`);
   - its assignment actions, search keywords, search scopes and automatic-assignment methods;
   - parameter values and body content types.

### 3. Writing the tests (per batch)

A test is a list of HTTP requests:
- **set-up steps** that put the system into a state, for example "the chair opens reviewing; a PC member submits a review";
- one **checked request**;
- for "cannot see" tests, a **control request**: the same question asked by someone who can see, so that a broken rebuild can't pass by returning nothing.

**Expected answers are recorded from the reference, never written by hand.** For each test, a fresh copy of the reference is started (reset in 0.6 s), the steps are sent, and the answer is saved. Each test is recorded twice from a fresh start and kept only if both answers agree.

**What is compared:**
- the HTTP status and `ok`;
- the answer fields named in the specs up to feature k;
- for errors, the names of the fields in error (`message_list[].field`).

Message wording, display text (HTML, colour classes, names in display fields) and the ids of created objects are never compared. Paper numbers are the one exception, because the spec states how they are numbered.

**Invariant tests.** Where HotCRP's answer is arbitrary, the test checks properties instead of exact answers. For example, automatic assignment may pick either of two equally good reviewers, so the test checks things like "every paper got exactly 2 reviewers, and no conflicted member was assigned". Such a test is kept only if every property holds on the reference in both recordings. Invariant tests are reported with and without, in separate columns.

### 4. Testing a feature that needs other features

Most features only make sense on top of earlier ones. Reviewer anonymity, for example, needs papers, assignments and reviews. Three rules make sure a test of feature k really tests feature k:

1. **Set-up uses only features 1 to k.** Every set-up step may use only operations, keys, actions and keywords owned by features up to k. The runner (`tests2/runner2.py`) checks this from the registry before recording; a test that uses a later feature is a construction error.
2. **The test must depend on feature k.** It is linked to feature k in one of three ways:
   - **direct:** the checked request uses something feature k owns (an operation, an assignment action, a search keyword, a request key);
   - **keys:** feature k only adds request keys to an earlier operation. The test is recorded again with feature k's keys removed, and the answer must change. This is the *key-paired check*;
   - **set-up:** the checked request belongs to an earlier feature, and feature k changes its answer (typical for cross-cutting features such as visibility settings). The test is recorded again without the set-up steps that use feature k, and the answer must change. This is the *paired check*.

   A test whose answer does not change is dropped: it does not depend on feature k.
3. **Earlier tests keep running.** After feature k is built, the rebuild is graded on the new tests and on every test of features 1 to k−1. An earlier test that now fails is a regression.

**"Fails before"** is checked as well: before the agent builds feature k, its new tests are run on the rebuild as it stands. A new test that already passes is reported, because it means an earlier feature already did part of feature k's work.

### 5. Writing and checking the specs (per batch)

1. **Spec writers** (agents) write one spec per feature from three inputs: the public documents, the recorded tests, and the builder's notes on what the reference did. Each spec has a goal in plain words, an interface contract (operations, keys, fields, values, ordering rules), changes to earlier features, who may use it, errors, and examples. Writers list every claim they filled in without evidence.
2. **An independent auditor** (another agent) then:
   - checks that every recorded answer follows from the spec;
   - probes every filled-in claim on new data, keeping confirmed claims, correcting wrong ones and removing unverifiable ones;
   - recommends dropping any test whose exact answer no spec can honestly define. Example: N040-03/04/05 compared exact ranking results; a formula fitted to one data set failed on another, so the tests were dropped rather than putting the recorded answers into the spec.
3. **Automatic checks:**
   - *leak check* (`specs/check_leak.py`): no internal HotCRP name (from its code) may appear in a spec. Public API names, and names the API itself returns in recorded answers, are allowed;
   - *coverage check* (`tests2/check_coverage2.py`): everything a test sends, checks or relies on must be named in the specs up to feature k (fields, request keys, error fields, operations, search keywords, assignment actions, setting values).
4. **When a later batch finds an earlier spec wrong:** if that batch has not been run yet, the spec is corrected and re-frozen. Otherwise the later feature states the correction under "Changes to earlier features". *(Version 1 rule; from version 2 on, see "Spec versions" below.)*
5. **Rules added after the version-1 default run (2026-12-05).** Each comes from a failure that the checks above missed:
   - **A correction is complete and scoped.** It states the whole rule in one feature: the kinds of request it covers, and the ones it does not. It is never split across features with "see N0xx" (F17-03: split between N081 and N084). It never widens a rule beyond what the evidence shows (N058-02: the N059 correction covered every body type, not just JSON/form).
   - **A set-up step relies only on stated behaviour.** It must be backed by a rule that a spec states for that kind of request, that user and that target. A name that appears somewhere in a spec is not enough, and neither is an example's scene-setting (N093: a plain `review` row for a user with no PC role).
   - **Spec-only prediction check** (`predict/`), a stronger check for the second rule:
     - A separate agent in a sealed container sees only `SHARED.md`, the specs up to feature k, the users, and feature k's tests. The tests have no recorded answers and no `purpose` text.
     - It predicts every answer: each set-up step's success, the check's status, `ok` and compared fields, the control, and invariant assertions. Wherever the specs don't determine a value it must write `UNSPECIFIED` and name the gap.
     - `predict/compare.py` flags every test with a mismatch, an `UNSPECIFIED` value or a noted gap. A noted gap is flagged even when the prediction is right, because a right guess can hide a gap.
     - Each flag is reviewed and classed: spec gap (fix the spec), test defect (fix the test) or predictor error (no change).
     - Validated on N093 before the full run: all 9 tests were flagged at the failing set-up step.

### 7. Spec versions

- **Specs and tests are versioned, never edited silently.** Version 1 is the set frozen before the default run; it is kept as the git tag `specs-v1` and its freeze records live in `versions/v1/`. Version 2 adds the fixes from the prediction check and the rules above. Every change is listed with its reason in `versions/CHANGES_v2.md`.
- **All three designs (default, modular, Parnas) run on the same version.** Modular and Parnas run only on version 2.
- **A run on an older version is rerun from the first affected feature**, because later code builds on earlier code. The code snapshot after step k−1 of the old run is the starting point, so steps before the first changed feature are shared.
- Tests that check a quirk of the reference rather than a stated behaviour are dropped (`runs/DROPPED.txt`: N101-05, N101-07, two tracker quirks). Dropped tests are left out of every report, version-1 results included.

### 8. Reporting: failures by cause

Every run report (`runs/report.py <run>` → `REPORT.md`, `report.csv`, `cost_chart.svg`) gives, per feature:
- cost, tool calls and compactions;
- new tests passed, and pass or fail (fail = any graded test fails after the step);
- failures by cause: **agent** (the spec states it; the code doesn't do it), **spec** (the spec is missing, wrong or misleading), **test** (the test relies on unstated behaviour or is otherwise invalid);
- code size, and the share of the existing code the agent read.

Causes are reviewed by hand (`runs/<run>/CAUSES.csv`); any failure without a cause is shown as "unreviewed". The spec and test counts measure how much human work the pipeline still needs. The prediction-check flags, and how each was classed, are reported alongside them (`predict/v<N>/`).

### 6. Freezing and running

- **Freeze.** Each batch's specs, tests and expected answers are hashed (`freeze2.py`, `FROZEN_batchNN.json`). The runner, grader and run scripts are hashed separately (`freeze_machinery.py`). Every run step verifies these hashes first.
- **One feature step:**
  1. restore the code from step k−1;
  2. delete notes files and `.git`;
  3. check "fails before";
  4. start a fresh container with Claude Code. The agent gets only `SHARED.md` and the new spec, never earlier specs, tests or HotCRP code;
  5. save and redact the session;
  6. grade every test up to k in a separate container;
  7. record the measures (`runs/default/summary_v2.tsv`: cost, tool calls, peak context, compactions, code lines and tokens, pass counts, regressions).

---

### First plan (2026-12-04, before the pilot)

```
pin HotCRP ──> run it in Docker with a fixed seed dataset (the reference)
    │
feature list ──> one feature = a user-level group of API operations (some deliberately cross-cutting)
    │
spec writer ──> for each feature: what the user/API sees, no implementation details
    │
test generator ──> per feature k: set-up uses only features < k; the checked request calls feature k;
    │               send to the reference and record its answers
    │
filters ──> keep a test only if the reference gives the same answer twice from a fresh start
    │        (after normalising dates, IDs, tokens). Fixed before any agent runs.
    │
agent runs ──> 3 designs × same feature order; after each feature run the new tests + all earlier ones
    │
measures ──> cost, tokens, tool calls, pass rate, regressions, code size (vs the context limit), change scatter
    │
spot check ──> a person checks a random 10% of tests; report how often the automatic filters were right
```

### Stage notes

1. **Reference.**
   - Pin one HotCRP commit and run it with its database in Docker.
   - Load the same seed data every time: users with roles, a conference, papers, reviews.
   - Reset to that snapshot before every test sequence.
   - If the clock or random tokens can be fixed (a fake clock, a seeded random), do it. Otherwise strip those fields before comparing.
2. **Feature list.**
   - Skip HotCRP's history for now. Its commits mix bug fixes and features, and separating them is the hardest open problem.
   - Take the current API surface instead, from HotCRP's API documentation (`devel/openapi.json`).
   - **A feature is a user-level group of operations, not one operation.** A single operation is usually small and sits in one place, so design cannot matter for it. Examples: "submit and update a paper", "assign reviewers", "write and edit a review".
   - **Include cross-cutting features on purpose:** permissions and roles, tags, search, and conflicts of interest. They touch many earlier features, which is where design should make a difference. Tag each feature as *local* or *cross-cutting*, and compare the designs on both kinds.
   - Order the features by dependency: accounts → conference settings → submission → assignment → review → decisions → ….
   - Change logs and commit messages can come later, to group and order features, or to build "old snapshot" checkpoints.
3. **Specs: one file per feature, plus one shared file.**
   - **The rule:** a spec may say what is visible from outside the program (address, inputs, outputs, errors, who may do what), and never where or how it is coded. Quick test: could two completely different internal designs both satisfy it?
     - In the meeting, Christian agreed that the interface is fair to include: "the buttons need to have the same name … that's not giving the back end implementation."
   - **Sources**, merged by a specification agent:
     1. *Interface:* the matching part of `devel/openapi.json`: address, parameters, response fields, errors.
     2. *Behaviour in words:* HotCRP's API documentation for that area (`devel/apidoc/*.md`).
     3. *Examples:* two or three real request-and-response pairs recorded from the running reference.
   - **Two layers per spec:**
     - *Goal:* what the feature does for the user, in plain words, like the goal-only FeatureBench prompts. An LLM writes it from the API docs and the recorded examples.
     - *Interface contract:* the exact inputs and outputs the tests check, copied from the API description.
   - **Fixed template:**
     - what the feature does for the user;
     - the interface;
     - who is allowed to use it;
     - the errors;
     - the examples.
   - **Shared file** for the first step: login (bearer tokens), the error format (`{"ok": false, "message_list": [...]}`), and the roles (chair, PC, reviewer, author).
   - **Automatic checks:**
     - *Leak check:* no HotCRP file, function, class or table names. Match against a list harvested from the HotCRP source, which the checker may read but the agent may not.
     - *Coverage check:* every field a test checks must appear in the spec.
   - The **agent never sees HotCRP source**, only the specs.
4. **Tests.**
   - Generated as request sequences: set up, act, check the response.
   - Expected answers are **recorded from the reference**, not written by hand. This removes the "is the test right?" problem: the reference defines right.
   - Comparison:
     - JSON: same keys and values after normalisation;
     - pages: labels and visible text only, not layout.
5. **Linking a test to a feature: by construction.**
   - A test for feature *k* is built so that:
     - **the checked request** calls an operation of feature *k*;
     - **every set-up step** uses only operations of features 1 … *k*−1.
   - So the link holds before any agent runs, and **the test set does not depend on what the agents built**. All three designs face exactly the same tests.
   - **"Fails before the feature" becomes a check, not a filter.** Run afterwards: the feature-*k* tests should fail on each design's rebuild at *k*−1. A test that passes there is reported, not silently dropped, because it means an earlier feature already did part of feature *k*'s work.
6. **Agent runs.** Reuse the SlopCodeBench harness pattern:
   - a fresh container per checkpoint;
   - hidden tests outside the agent's container;
   - isolation checks;
   - the design prompt repeated at every checkpoint (`*_every`).
7. **Outgrowing context.**
   - Track code size (lines of code, and tokens) after each feature, and report the checkpoint where it passes the context limit.
   - Optionally cap the agent's context at 100k, as in the SlopCodeBench context experiment, so the limit is reached after tens of features rather than hundreds.

## Pilot (first)

**Goal:** 10 features at the API level, run fully automatically.

**Count:**
- how many generated tests survive each filter;
- how many need a human fix;
- how many the 10% spot check flags.

**Order:**
1. Reference and tests only, with no agent runs and no API spend beyond spec and test generation. Check that the filters work.
2. Then one design on the 10 features.
3. Then all three.

**Success criteria:**
- at least 80% of generated tests are kept automatically, after the filters;
- at least 90% of spot-checked tests are judged correct and on-feature;
- runs are reproducible from a fresh start.

## Risks

- **Much of HotCRP is form-and-page based, not JSON API.** API-level coverage may be thin, and page tests are more brittle.
- **Login, CSRF tokens, emails and file uploads** need handling in the test runner.
- **Determinism:** times, IDs, random tokens, and ordering of lists.
- **Spec leakage:** a spec that describes HotCRP's implementation would bias the designs.
- **Cost:** hundreds of features × 3 designs × seeds. Estimate it from the pilot before committing.

## Decisions (2026-12-04)

| Question | Decision |
|---|---|
| Reuse Shyam's mini-CRP rebuild? | **No. Start fresh.** Reuse only the SlopCodeBench harness pattern (`../../SlopCodeBench`). |
| Designs | **Three:** default (the agent's own choice), generic modular, Parnas (information hiding). Use the SlopCodeBench `c1` / `c2_modular_every` / `c3_parnas_every` wording, repeated at every feature. |
| Can the agent see HotCRP source? | **Never.** It gets behaviour specs and the API contract only. HotCRP code stays outside its container. |
| Context window | **Full context** (no cap). So the code must grow large before modularity can matter: track size per feature and plan for many features. |

## What HotCRP provides (checked 2026-12-04 on github.com/kohler/hotcrp, master)

- **A documented JSON API.**
  - `devel/openapi.json`: a full OpenAPI spec, about 13,500 lines.
  - `devel/apidoc/*.md`: per-area docs (account, assignments, comments, documents, events, reviews, revpref, search, session, settings, subadmin, submissions, tags, tasks, tracker, users), with endpoints such as `/paper`, `/papers`, `/reviews` and `/assign`.
  - This gives the **feature list** (one operation = one candidate feature) and the **interface contract** for free. Specs can be written from these public docs, so no source code is needed.
- **Authentication:** external apps use **bearer tokens**, made under Account settings → Developer. That suits a test runner.
- **Install:** PHP ≥ 8.1, MariaDB/MySQL, nginx or Apache with php-fpm. The database is created with `lib/createdb.sh` (or `src/schema.sql`), and options live in `conf/options.php`. There is **no Docker setup**, so we build one.
- **Its own tests:** `test/check.sh` runs `test/run.php`. There are API test files (`t_paperapi.php`, `t_reviewapi.php`, `t_userapi.php`, `t_uploadapi.php`, …), a seed `test/db.json`, and setup scripts. These could serve as:
  - a starting seed dataset;
  - a check that our recorded answers agree with HotCRP's own expectations.
- **Changelog:** `NEWS.md`, for grouping and ordering features later.

Not yet verified (needs the repo checked out):
- the number of API operations;
- which operations only work with a session cookie;
- how deterministic the responses are.

## Revised first steps (no agent runs, no API spend)

1. **Pin and run HotCRP.** ✅ Done 2026-12-04; see `reference/`. The setup:
   - HotCRP pinned at `0e62c2e` (master, 2 Dec 2026), running on PHP 8.3 with php-fpm, nginx and MariaDB 10.11 in Docker.
   - Seeded with **HotCRP's own test database** (`test/db.json`), loaded the way its test suite does: 22 users with roles, 30 papers, 55 review assignments, plus a chair account.
   - Bearer tokens for a chair, a PC member and an author.

   Checks:
   - `/api/whoami` returns the user and roles.
   - `/api/papers` returns all papers for the chair and the PC member, none for an author with no papers, and "Unauthorized" with no token.
   - A write (`/api/tags`) changes state.
   - `reset.sh` restores the snapshot in 0.6 s, and responses are byte-identical after a reset.
   - The OpenAPI spec lists **98 operations on 73 paths**.
2. **List the API.** From `openapi.json`, make a table: operation, method, parameters, auth needed, read or write, area. Group the operations into user-level features (marking local vs cross-cutting) and order them by dependency.
3. **Determinism check.** Call every read operation twice from a fresh reset, and list the fields that change (time, IDs, tokens). This produces the normalisation rules.
4. **Pick the 10 pilot features** from the table: user-level features in one dependency chain (for example account → submission → review), including at least 2–3 cross-cutting ones (permissions, tags, search).
5. **Test generator.** It produces request sequences per feature, records the reference's answers, and applies the filters. Measure how many tests survive and how many need a human fix.

Only after step 5 works do we write the specs and start agent runs.

## Decisions, round 2 (2026-12-04)

- **Cross-cutting tests.** The checked request may call any operation of a feature ≤ k, if set-up uses feature k. This is verified with a **paired test**: the same checked request, with and without the feature-k set-up, must give different answers on the reference. Drop the test where it doesn't. Implemented in `tests/runner.py`.
- **Step k sees only step-k things.** A test at step k compares only fields named in specs up to k. Its starting data contains only state that features up to k can create.
  - Implementation: a **users-only fixture**, with no papers, conflicts, tags, reviews or decisions. Everything else is created by API set-up steps.
  - Users need a fixture because the API has no account-creation operation.
  - The original HotCRP test seed held 30 papers, 4 PC conflicts and 54 review assignments, and no tags or decisions. It is not used for tests.
- **Size.** After the pilot, report code size per feature and estimate the feature count at which the program passes the context limit.
- **Pilot order.**
  - Checked on the reference: a PC member can submit a review without an assignment, when the chair opens reviewing and allows self-assignment. With self-assignment off it is refused, so assignments did not move earlier.
  - Comments replace review preferences.
  - Order: F00 → F01 → F02 → F03 → F07 → F08 → F13 → F17 → F06 → F11.
- **Leak check.** Names that are part of the public API are excluded from the forbidden list.
- **Status:** determinism check and test generation done; see `tests/README.md` (59 of 68 tests kept). No agent runs yet.

## Agent runs: orchestrator rules (decided 2026-12-04; not started)

**Cleared before every feature.** This is the same reset as the SlopCodeBench harness (`SlopCodeBench/harness_reset.patch.md`), reused as is:
- the agent's conversation history and saved memory: `~/.claude` is emptied except `settings.json`, after its traces are saved;
- notes files in the code folder: `DESIGN.md`, `CLAUDE.md`, `AGENTS.md` and `.claude/`. Notes act as documentation, which is a separate factor from the design of the code;
- the container: a fresh one each time.

**Kept:** the code from all earlier features. This is the point of the experiment: a new agent arrives at an existing codebase and has to find its way around.

**What the agent receives:**
- the specification of the **new feature only**, plus the shared file (login, error format, roles, and how to start the server and load the users fixture);
- **not** the specs of earlier features: it has to learn the existing system from the code.
  - Checked: SlopCodeBench did the same. Each checkpoint prompt holds only that checkpoint's spec; for example, `eve_industry` checkpoint 2 begins "You're extending the CLI…" and does not repeat part 1.
- **The prompt:** the SlopCodeBench template. "Implement a program that 100% solves the specification. That is all you need to do." Then the first-feature or continuation line, then the spec.
- **No design instruction** in the default condition.

**Default first, the other two later.** To keep them comparable:
1. **Freeze** the specifications and tests before the default run, and reuse exactly those files (record their hashes).
2. **Keep everything else identical:** feature order, starting data (users fixture), model, Claude Code version and harness.
3. **Change only the instruction:** the same prompt plus the one design sentence, at every feature, as in SlopCodeBench's `c2_modular_every` and `c3_parnas_every`.

**To settle when building the orchestrator:**
- How the rebuild is started and graded. The shared file must fix:
  - the start command and port;
  - the API prefix (`/api`);
  - that bearer tokens and user IDs come from the users fixture.

  Grading runs `tests/runner.py` against the rebuild's server, outside the agent's container.
- **No separate orchestrator program (decided 2026-12-04).** Claude (this session) runs each feature step by hand, following the rules above: fresh container, reset, new spec plus shared file, agent run, grading with `tests/runner.py`, recording. Each step is logged so it can be repeated exactly. Paid agent runs still need a go-ahead first.

## Round 3 (2026-12-04): specs written, checked and frozen

- **Defaults adopted:**
  - "cannot see" tests carry a control request;
  - fixed user ids in the fixture;
  - only the status, `ok`, the spec-named fields and the error `field` names are compared, never message wording.
- **Fixture:** users, roles and basic conference set-up only; tests create everything else through the API. The format and loader are in `specs/F00.md`. IDs of created objects are compared only where a spec states the numbering rule, which is papers only.
- **Specs:** `SHARED.md` and F00 were written by hand. F01–F17 were written by three spec agents from the public API description and docs, plus the recorded examples. Every filled-in claim was probed on the reference, and 10 wrong or missing claims were corrected.
- **Checks:** leak check 0 hits; coverage check 214 of 214 items covered.
- **Tests:** 68 of 68 kept.
- **Frozen:** `FROZEN.json`, 85 files, combined SHA-256 `7cc22370da63d43ef909d0c8aa37789804126750a9dd34a2778a9b1ba822aced`.
- **Next:** default-condition agent runs, only after the user confirms. Every run first checks `python3 HotCrp/freeze.py --verify`.

## Default condition run (2026-12-04)

- **Result:** all 10 features passed (68/68 tests, no regressions, "fails before" held everywhere). It cost $3.63 and took about 9 minutes of agent time.
- **Final program:** one 1,849-line file, about 15,000 tokens.
- **The problem:** this is the mini-CRP problem again. The program sits far inside the 1M-token context. At about 1,500 tokens per feature it would need about 650 features to fill the window, and about 65–130 to reach 100–200k.
- **Decision needed before the other two conditions:**
  - how to make the system outgrow the context: many more, finer features, or a context cap after all;
  - or whether to run modular and Parnas at this size anyway, as a pilot of the pipeline.
- Details: `runs/README.md`.

## Catalogue features: rules (2026-12-04)

- **Scope:** 101 new features (`features/catalogue.*`), built on top of the base app in 13 batches, one batch at a time. The modular and Parnas conditions are not run for now.
- **Tracks dropped (N090–N092).** No API operation sets user tags: `POST /account` only disables, enables or emails an account; `GET /user`, `/pc` and `/whoami` only read; no assignment action targets users. Listed under "Candidates excluded".
- **Context window: 100k tokens** (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`, the CLI minimum) from feature 11 on. This replaces the full-context decision. The base features peaked at 56k per request, so they would have run the same.
- **Spec gaps (user point 1).** Recorded tests fix the answers but not the spec: a wrong keyword spelling in a spec makes the agent fail through no fault of its own. So after recording, every spec is reconciled with the recorded answers, and an independent audit agent lists disagreements, which are corrected. `tests2/check_coverage2.py` also flags any search keyword, operator, assignment action, settings value, invariant field, compared field, request key, error field or operation that a test uses but the specs up to that feature don't name.
- **Invariant tests (user point 2)** are a separate group (`"group": "invariant"`, with assertions). They are kept only if every assertion holds on real HotCRP in both runs, and are reported with and without (`summary_v2.tsv` has separate columns).
- **Feature size (user point 3).** The S/M/L labels from the catalogue are kept in the registry (`tests2/features.json`) and in every run's summary row, so analyses can control for size.
- **Machinery:**
  - `tests2/runner2.py` covers all features and reproduces all 68 pilot answers;
  - `tests2/batchNN/` holds per-batch tests and registry fragments;
  - `freeze2.py` freezes each batch (the pilot freeze is unchanged);
  - `runs/grade2.py` grades with every test up to feature k.
- **Notes between features (user, 2026-12-04):** besides the top-level `DESIGN.md`, `CLAUDE.md`, `AGENTS.md` and `.claude/` (the SlopCodeBench list), the run script also deletes these files **at any depth**, and any **`.git`** folder, since commit messages act as notes. Virtual environments are left alone. Every removal is logged in the step's `steps.log`. Machinery version 2: `d9d49802…`.

## Default condition: all 111 features built (2026-12-05)

- **Features:** 10 base (F00–F17, full context) + 101 catalogue features (N001–N104 without N090–N092), one agent run each, 100k context from feature 11.
- **Final grading (all 938 kept tests up to feature 111):** 925 pass. The 13 failures:
  - 9 are the N093 tests, a test-construction defect (set-up relies on unspecified behaviour; see `runs/REGRESSIONS.md`);
  - 2 regressions caused by the agent (N014-07, N035-06);
  - 1 regression partly caused by a spec correction's wording (N058-02);
  - 1 new test the agent never passed (N071-07).
  - F17-03 broke at feature 91 (a correction split between N081 and N084) and came back at feature 94.
- **Code:** one file, 16,326 lines, about 153k tokens (passed 100k at feature 70 and 150k at feature 110).
- **Cost:** $81.50 for features 11–111 plus $3.63 for the base, $85.13 in total; 32 compactions over features 11–111.
- Per-feature measures: `runs/default/summary_v2.tsv`. Causes of every failure: `runs/REGRESSIONS.md`.
