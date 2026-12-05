# Batch 11 (N093): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:** chairs = Jane Chair (id 1, also sysadmin) and Christian Huitema (id 2, not a sysadmin). PC members = Deborah Estrin (4), George Varghese (6). Without a PC role = Eddie Kohler (5, the author of the paper) and Van Jacobson (19, external reviewer). In every test Estrin, Varghese and Huitema are primary reviewers of paper 1, and Jacobson is its external reviewer.

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword or parameter value.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change. For a test with a control, the control's answer must change.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N093 | 9 | 0 | 1 / 0 / 8 |

- 12 written. Run 1 kept 10. After 2 fixes, run 2 kept 12, and 3 were trimmed to keep at most 9 (see `iterations.md`). No pending tests.

## Registry notes (`features_batch.json`)

- `POST /clickthrough` was already N093's in `features.json`.
- `in`: `submission_terms`, `review_terms` (settings), `clickthrough_id`, `clickthrough_type`, `clickthrough_time`, `accept` (parameters of `POST /clickthrough`). No earlier test sends any of them.
- `out`: `settings.submission_terms`, `settings.review_terms`. They are not used by a kept test (the `GET /settings` test was trimmed): both are reported as the HTML text that was set, default `""`.
- Earlier keys reused: `valid` (F01), `review.status`, `review.OveMer` (F13).

## How the clickthrough works (observed)

- **`clickthrough_id` = SHA-1 (hex, 40 lowercase digits) of the terms HTML text**, e.g. the text `<p>Reviewers must keep submissions confidential.</p>` has identifier `sha1("<p>Reviewers must keep submissions confidential.</p>")`. The public description only says "identifier of the agreement". The rebuild needs this rule, because the tests send identifiers computed this way.
- `POST /clickthrough` answers 200 `{"ok": true}` for **any** 40-digit hex identifier, even one that matches no configured terms, and even with no terms set (N093-10's control). Anything else (`not-a-terms-id`, an MD5, `""`, a missing identifier) gives 200 `{"ok": false}` with no `message_list`.
- `accept` must be true (`1`, `true`). Without it: 200 `{"ok": false}`, nothing recorded (N093-09). `accept=0` behaves the same way.
- `clickthrough_type` and `clickthrough_time` are optional: an acceptance without them counted.
- **Only form parameters work.** A JSON body `{"accept": true, "clickthrough_id": <right id>}` answered `ok: false`, and the review stayed refused (probe; not tested).
- No token → 401 (trimmed test N093-11).
- Acceptance is per user and per text. Another reviewer stays refused (N093-02, -07 controls). Changing `review_terms` to a new text asks for acceptance again (N093-04).

## Review terms (`review_terms`)

- While a reviewer has not accepted the current review terms, `POST /review` → **400**, `ok: false`, `valid: false`, one message without `field` ("You can't do that until you agree to the terms"). This applies to:
  - PC reviewers (N093-01);
  - external reviewers (N093-07 before acceptance; trimmed N093-06);
  - **drafts too**: a review without `submitted` is refused the same way (N093-08);
  - an edit of a review saved before the terms changed (N093-04).
- **Chairs are not asked.** Huitema (chair, not sysadmin) saves his review with no clickthrough (N093-05).
- Accepting the submission terms' identifier does not count for the review terms (N093-03).
- After accepting, the review is saved as usual: `valid: true`, `review.status: "complete"` (N093-02, -07).

## Behaviour that differs from the catalogue

- **Submission terms are not enforced through the API.** The catalogue says that "with submission_terms set, POST /paper submitted:true is refused until the user POSTs /clickthrough accept=1". On the reference, `POST /paper` with `submitted: true` **succeeded** with `submission_terms` set and no clickthrough. This held both for a new paper (`p=new`) and for a draft submitted later (`p=2`). No API answer depends on `submission_terms`, so no test could link it (the paired check would give the same answer). Submission terms are probably enforced only by the web submission form. The only observable part is the `GET /settings` echo (trimmed test).
- The catalogue lists `clickthrough_id` without saying how it is formed. See above.

## Untestable or not tested

- Enforcing submission terms through the API: none observed (above).
- Seeing whether a user has accepted: no read operation reports it (`GET /whoami` has no such field). Acceptance shows only through review submission being allowed.
- `p` on `POST /clickthrough` (review tokens): review tokens are excluded from the catalogue.
- Display text and message wording.
