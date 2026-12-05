# Regressions in the default run (earlier tests that stopped passing)

A regression is a test of an earlier feature that passed before and fails after a later feature was built. Each one is checked for cause: did the later spec ask for the change (spec-induced), or did the agent break it unasked (agent)?

| Test | Broken at | What changed | Cause |
|---|---|---|---|
| N014-07 (`opt:pages>5` finds paper 1) | feature 31 (N021, search language) | the agent rewrote the search parser; the `opt:` comparison stopped matching | **agent**: N014 defines the rule, N021 says nothing about it |
| N035-06 (failing `checktag` refuses with field `checktag`) | feature 56 (N046, bulk assignment files) | the error entry lost its `field` | **agent**: N035 states the field; N046's only error example (an unknown action) correctly has no field |
| N058-02 (offline form without "Ready" saves a draft) | feature 69 (N059, external review requests) | offline text forms without a readiness section are now saved as `complete` | **spec-induced (partly)**: the F13 correction added to N059 before its run said "a `POST /review` body without `submitted` … is saved as `complete`" without limiting it to JSON/form bodies. The agent, who sees only N059 and the code, applied it to every non-form body, including N058's `text/plain` forms. N058 itself is unambiguous; the N059 wording was not. |

**How to use this in analysis:** report regressions with and without the spec-induced one. The N059 wording was not changed after its run (specs are never changed once a run used them).
