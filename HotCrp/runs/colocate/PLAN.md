# Co-location study: plan (parked 2026-12-06, to resume later)

Status: **planning only.** No variant has been built and no agent has run. The dry run (`dryrun.py`, output in
`DRYRUN.md`, frozen-list candidate in `eligible.json`) only reads the feature-100 modular code and its history.

## Framing (draft, from the discussion)

SonarSource (Trivedi and Schmitt 2026, arXiv 2605.20049) compared cleaner and messier versions of six
repositories, changing several properties at once (duplication, naming, complexity, helper extraction, some
module merging). We change one decision: **where a single-use responsibility lives**. In layout A each helper
sits in its own module, so related helpers form findable families (e.g. the search-term modules); in layout B
each helper sits inside the one workflow file that uses it. The logic is unchanged (identical test results and
an identical dependency graph between functions and classes) and both layouts are common, defensible designs
(package by component vs package by feature / vertical slices). Following task–structure fit (Parnas 1972), we
predict A is cheaper for features that change a family of helpers across workflows, and B for features confined
to one workflow. The base is our own HotCRP rebuild: the code is new to the agent, though the HotCRP domain is
public.

## Design agreed so far

- **Base:** modular code after feature 100 (spec v2).
- **Operation:** whole-module merges only, each module into its single importing feature file. Logic unchanged.
- **Eligibility** (frozen at feature 100): a production domain module with exactly one direct production
  importer, that importer is a feature file, and no other known run-time consumer (incl. the injected
  `services` object). Shared infrastructure excluded; dynamic imports flagged (none found).
- **Variants:** shuffle the eligible list once with a recorded seed (20261206); A = none merged, B = first third,
  C = first two thirds, D = all. Nested.
- **Context:** 100k only (user decision). So the study cannot claim an effect of context size unless a larger
  window is added later.
- **Report as observed:** file count, file sizes, lines moved into feature files, fan-in, fan-out, file
  propagation cost, core. Not tuned toward any value.

## Dry-run results (seed 20261206)

34 eligible modules. Predicted structure:

| variant | merged | Python files | lines moved | mean feature file | file propagation cost | core |
|---|---|---|---|---|---|---|
| A | 0 | 218 | 0 | 102 | 0.136 | 0.005 |
| B | 11 | 207 | 818 | 118 | 0.148 | 0.005 |
| C | 22 | 196 | 1,844 | 139 | 0.161 | 0.005 |
| D | 34 | 184 | 3,084 | 163 | 0.178 | 0.005 |

Exposure (predicted from spec references and the run history): 6 of features 101–110 likely touch merged code
(N095, N096: search_display, search_groups; N099: assignment_model, autoassign_request, autoassigners,
job_registry; N102: assignment_model, comment_access; N103: settings_search; N104: assignment_model).
8 of the 34 modules are linked (B 4, C 7, D 8). Actual exposure to be measured from files read/edited.

## Open issues before building

1. **Name clashes (6 modules).** Five are tiny private helpers (`_email` ×4, `_always` ×1), probably identical to
   the owner's copy; one is a real clash (`content_terms.register` vs the search feature's `register`).
   Proposed rule: identical duplicates → keep one copy; different → drop the module before freezing (33 left).
   No renaming.
2. **Framing vs operation.** The "policy module split by workflow" example is a *split* of a shared module, not
   a single-user merge. With merges, rephrase the prediction around families of helpers (above), or run the
   policy split as a separate coupling study chosen from repository history.
3. **Task classes fixed in advance.** Label each of features 101–110 as cross-workflow or within-workflow by a
   written rule before any run. About 3–5 per class: report as a pilot test, not a confirmed effect.
4. **Context claim.** Drop "grows with less context", or add A and D at a larger window.
5. **"Never seen".** True for the code; the HotCRP domain is public, and the code was written by the same model
   family (threat to state).
6. **Prompt.** Same prompt for every variant; the agent may re-extract merged modules (an outcome to measure).
7. Real-HotCRP metrics as a realism anchor: needs a decision (HotCRP source stays away from agents and specs).

## Steps when resumed

1. Settle the open issues; freeze `eligible.json` with the seed.
2. Build D; check identical results on all graded tests and an identical function/class dependency graph; then
   B and C.
3. Realism evidence: audit log of merges, metrics against real open-source Python web apps, blinded developer
   review.
4. Pilot (features 101–103, A and D, one run each, about $10), then the full study (10 features x 4 variants x
   3–5 repetitions, about $280).
