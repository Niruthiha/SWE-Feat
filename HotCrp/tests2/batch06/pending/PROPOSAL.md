# Batch 6 pending tests: three proposed runner2 rules

These 14 tests are in `pending/tests.json` (written by `pending/make_pending.py`). They are not part of `batch06/tests.json`, because runner2 (machinery v6) cannot link them. runner2 was **not** changed. The tests were recorded with a scratch copy of runner2, kept outside the repository, that adds the three rules below. The fragment the rules read is `pending/features_pending.json`. The results are in `pending/results.csv` and `pending/expected/`.

## 1. Nested request keys (N050: deadlines inside the `review` setting)

**Problem.** A review round's deadlines are components of the round objects in N049's `review` setting: `{"review": [{"id": 1, "soft": "…", "done": "…"}]}`. runner2 credits only top-level keys, so every deadline step is credited to N049 (`review`). N050's only top-level key is `override`, which is honoured only for chairs. So none of these can be linked to N050:
- a PC member is refused after the hard deadline;
- the deadlines are per round;
- the deadline settings are reported or validated.

**Proposed rule.** An `in` entry of the form `parent[].child` names a key inside the objects of a list sent under the top-level key `parent`. N050 registers `review[].soft`, `review[].done`, `review[].external_soft`, `review[].external_done`. A step whose JSON body has `review` as a list of objects, and one of them contains `done`, is credited to N050, in addition to N049 for `review` itself. In the key-paired run, those child keys are removed from the list's objects; the parent key stays.

**Pending tests (6):** N050-01P … N050-06P:
- a PC member's edit after the hard deadline is refused (400, no field);
- a PC member cannot start a new review after it (400);
- with R1 closed and R2 open, the R1 reviewer is refused;
- `GET /settings` reports the deadlines;
- a soft deadline after the hard deadline is refused;
- a deadline that is not a date is refused.

## 2. Parameter values (N057: display ordinals as `r`)

**Problem.** `GET /{p}/review` accepts a display ordinal (`r=B`) as well as a review number. The operation belongs to F13, and `r` is a neutral parameter, so an ordinal test is credited to F13.

**Proposed rule.** A fragment key `values` lists entries `"METHOD /path param=REGEX"`. A step of that operation whose query or form parameter `param` matches `REGEX` is credited to the feature, like `actions` and `keywords`. N057 registers `"GET /{p}/review r=^[A-Z]+$"`.

**Pending tests (2):**
- N057-01P: `r=B` is the second complete review;
- N057-02P: a draft has no ordinal, so `r=C` is 404 with field `r`.

## 3. Body content types (N058: offline review forms)

**Problem.** An offline review form is sent as a `text/plain` body to `POST /review` or `POST /reviews`, both F13 operations. The body carries no request key. So no N058 test can be linked. The reading side (`format=form` / `format=text`) is not proposed: the `format` key is N028's, and the rendering is display text, which is never compared.

**Proposed rule.** A fragment key `content_types` lists entries `"METHOD /path content/type"`. A step of that operation with a raw body of that content type is credited to the feature. N058 registers `"POST /review text/plain"` and `"POST /reviews text/plain"`.

**Pending tests (6):** N058-01P … N058-06P:
- a form with "Ready" creates a complete review;
- without the readiness section, the review is a draft;
- `POST /review?p=2` applies only paper 2's section;
- `POST /reviews` applies every section;
- a choice outside the values is not stored;
- a form changes one score of an existing review and leaves the other fields.

## Effect on existing tests

All three rules only add credit for things that no earlier feature registers: nested keys, parameter values and body content types. The batch01–05 and pilot tests send no `text/plain` body to `/review` or `/reviews`, no ordinal `r`, and no nested `review[]` deadline keys. So their construction and links do not change. This was checked by searching their `tests.json` files, which contain no raw bodies at all; it was not checked by running them.
