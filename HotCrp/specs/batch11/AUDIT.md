# Batch 11 audit (N093)

This is an independent audit. The spec was checked against the recorded answers (`tests2/batch11/evidence/`), read with SHARED.md, the F* base specs, and batches 1–10. Then its claims were probed on the reference. Every probe started from a fresh users-only state, with the reference lock held. Probe scripts were kept outside the repo.

## Reconciliation with the recorded answers

All 9 tests were checked (N093-01 to -05, -07 to -10). **No recorded answer disagrees with the spec, and none is left unexplained.** N093-08's purpose ("a draft review") is only partly accurate, because a body without `submitted` is not a draft when every required field is set (see the F13 problem below). The test still holds: the refusal applies whether or not the body submits.

## N093 · Clickthrough terms

| Claim | Result | Observed |
|---|---|---|
| A refused review saves nothing | **confirmed** | after a refused `POST /review` (OveMer 2, PapSum set), the chair's `GET /review?p=1&r=2` showed `status: "empty"` with all scores null; still empty after `review_terms` was cleared |
| `clickthrough_type` makes no difference | **confirmed**, extended | review terms' id sent with `clickthrough_type=submission` let the review through; an acceptance with no type and no time counted too |
| `clickthrough_time` makes no difference | **confirmed** | `clickthrough_time=12345` → ok, review allowed |
| `review_terms: ""` needs no acceptance | **confirmed** | after the terms were set and then set to `""`, a reviewer who had not accepted saved a complete review |
| Hex case | **corrected** | the spec said lower case only. The upper-case form of the current id answered `ok: true` **and** let the review through. `ABCDEF0…` (40 digits) also answered `ok: true` |
| Any 40-hex id accepted, or only the current text's SHA-1? | **specified** | any 40-hex id answers `{"ok": true}`. A wrong one (forty `a`s) **does not** let the reviewer proceed: `POST /review` stays 400. The spec now says this outright |
| Malformed ids | **confirmed**, extended | 41 digits, a leading space, `g`×40 → `{"ok": false}` |
| `accept` must be `1`/`true` | **corrected** | `accept=yes`, `off`, `2`, `false` and `no` all answered `ok: true`. `accept=false` and `accept=no` then let the review through. Only a missing or empty `accept`, or `0`, records nothing |
| Example `"status": 2` | **confirmed** | the refusal message has `status: 2`, no `field` |
| JSON body records nothing | **confirmed** | `ok: false`, review still refused |
| No token → 401 | **confirmed** | |
| `GET /settings` echo | **confirmed** | `review_terms` as set, `submission_terms` `""` by default |
| Drafts refused too | **confirmed**, reworded | `submitted: false` is refused the same way. The wording now says "with `submitted: false` or without `submitted`" instead of calling a body without `submitted` a draft |

## Tests recommended for dropping

None. N093-08's purpose text could say "without `submitted`" instead of "draft", but its recorded answer is right under the spec.

## Earlier-spec problems found

- **F13 (Reviews):** F13 says "`false` or absent saves it as a draft". On the reference, a `POST /review` body **without** `submitted` and with every required field set (`{"OveMer": 3, "RevExp": 2}`) is saved as `status: "complete"`. Seen 3 times, including on a fresh state. Only `submitted: false` kept such a review a draft. This is recorded under N093's "Changes to earlier features"; F13 was not edited.

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch11`: items checked 249, **missing 0**.
- `python3 HotCrp/specs/check_leak.py batch11`: 1 spec checked, **hits 0**.
