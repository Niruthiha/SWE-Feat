# Spec and test version 2: changes from version 1

Version 1 = git tag `specs-v1` (freeze records in `versions/v1/`). Version 2 is version 1 plus the changes below, every one with its reason. All three designs run on version 2. The default condition, built on version 1, is rerun from the first feature whose spec or tests changed (the version-1 code snapshot after the step before it is the starting point).

Status: **in progress**. The spec-only prediction check (`predict/v1/`) is running on all 111 features. Its flags will be reviewed and added here before version 2 is frozen.

## Tests dropped

| Test | Reason |
|---|---|
| N101-05 | checks a reference quirk (two `new` trackers in one request leave none running), not a stated behaviour |
| N101-07 | checks a reference quirk (`stopall` stops nothing) |

## Spec changes already known (from the version-1 default run)

| Feature | Change | Reason |
|---|---|---|
| N045 (or where the prediction review places it) | state what a `review` row without `review_type` does for a user with no PC role | N093's set-up relied on it and no spec stated it (9 invalid tests) |
| N059 | scope the F13 correction ("a body without `submitted` is saved as complete") to the body types it covers | N058-02 broke: the agent applied it to `text/plain` offline forms |
| N081 | state the routing rule for an unassigned PC member's comment sent without `topic` in N081 itself, not only in N084 | F17-03 failed for features 91–93: the correction was split |

## Changes from the prediction check

(to be filled in)
