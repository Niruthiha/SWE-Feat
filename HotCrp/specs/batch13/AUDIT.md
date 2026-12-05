# Batch 13 audit (N100–N104)

This is an independent audit. Each spec was checked against the recorded answers (`tests2/batch13/evidence/`), read with SHARED.md, the F* base specs and batches 1–12. Then its claims were probed on the reference. Every probe started from a fresh users-only state, with the reference lock held. Probe scripts were kept outside the repo. No test, evidence, expected answer or earlier spec was changed.

## Reconciliation with the recorded answers

All 45 tests were checked (41 recorded, 4 invariant; for the invariant tests, each assertion was checked to follow from the spec). **No recorded answer or assertion disagrees with its spec, and none is left unexplained.** Several claims the tests do not reach were wrong. The biggest is N102's rule for which events a caller sees. The batch-13 answers fit both the old wording and the corrected one, because in every test the observer follows the paper through her own review or comment.

## N100 · Meeting tracker

| Claim | Result | Observed |
|---|---|---|
| `hotlist-info` required with every command, `stop` included | **corrected** | `track=stop` without `hotlist-info` → 200, `ok: true`, all trackers stopped (with a tracker running and without one). `new N`, `<id> N`, `<id> stop` without it → 400. Missing `track` → 400 |
| Missing `hotlist-info`: error field | **specified** (was "not specified") | 400, one message with no `field` |
| `stop <id>` → 400 | **corrected** | 200, `ok: true`. Nothing stops; a new tracker with id `"stop"` starts at paper `<id>` (`position: false` when that number is not in the list; `stop 2` over 1–4 → position 1). The spec now says the first word is taken as a tracker id |
| Unknown tracker id starts a new tracker | **confirmed**, extended | the new tracker takes that id: `555 2` → `new_trackerid: 555`, `trackerid: 555` |
| `listid` = `p/all/` + query | **confirmed**, extended | `q=4 2` → `p/all/4+2`; `q=ti:paper` → `p/all/ti%3Apaper`; empty q → `p/all/`; `t=s` → `p/s/1-4`; `t=all` → `p/all/1-4`. Also seen (left unspecified): `t=act` → `p/active/1-4`; `sort=title` → `p/all/1-4/sort=title`; a PC member's hotlist → `p/s/1-4` |
| `pc_conflicts` increasing | **confirmed** | conflicts added in the order 6, 3, 4 → `[3, 4, 6]` |
| `is_conflict` only for the caller | **confirmed** | Jane conflicted with paper 3: she got `is_conflict: true`; in Huitema's answer the same paper had `pc_conflicts: [1]` and no `is_conflict` |
| Window (one before, up to two after) | **confirmed**, extended | `new 4` → `[3, 4]`, offset 1 |
| `ts` form in later answers | **extended** | once two trackers have run, every later answer uses `ts`, including moves of the remaining tracker and N101 changes (one entry). After all trackers stop, a new single tracker uses the plain form again |
| `p` does not change the position | **confirmed** | `<id> 2` with `p=4` → position 1 |
| `tracker_eventid` increases on change | **confirmed** | it increased after a move; a repeated move to the same paper left it unchanged (the spec only says it increases on changes) |
| Who: chairs only; PC, author, paper administrator, no token → 403 | **confirmed** | all four 403. The non-sysadmin chair ran `stop` (tracker and `tracker_status` absent after) |
| `GET /trackerstatus` same for everyone, no sign-in | **confirmed** | no token and Katz got the same `<id>@<time>`; `off` after stop |

## N101 · Tracker configuration

| Claim | Result | Observed |
|---|---|---|
| Default visibility "with no tracks configured" is `all` | **narrowed** | chair: `all` for `q=1 2`, `q=1 2&t=s`, empty q. **PC member: the field is omitted.** Track settings are not part of any spec and were not probed; the "tracks" wording was removed. The value under other settings is now "not specified" |
| Absent visibility: new vs existing | **confirmed** | new: no `visibility`; existing (set to `none` first) without `visibility` kept `+none`. Empty `visibility` acts like absent; `pc` accepted like `all`; `bogus` refused (`tr/1/visibility`) |
| `none (administrators only)` | **removed** gloss | who can see a `+none` tracker cannot be observed (only chairs can call the operations). Kept: stored and reported as `+none` |
| `-pc`, `+chair`, `-chair`, `+tagx` refused | **confirmed** | 200, `ok: false`, field `tr/1/visibility`, no tracker started |
| `p` on an existing tracker ignored; unknown id ignored | **confirmed** | |
| `new` without `listinfo` → field `tr/1/name` | **confirmed** | |
| `new` without `p` → `position: false` | **confirmed** | |
| Conflict hiding | **confirmed**, extended | default on. On an existing tracker: marker without value → off; marker with `hideconflicts=1` → on; no marker → kept. A conflicted chair (Huitema) still got paper 2 in `papers` with `is_conflict: true` |
| Who | **extended** | non-sysadmin chair OK; author 403; no token 401 |
| Groups | **added** | a request with only `tr/2/…` → `ok: true`, nothing started |
| **Two `new` in one request leave no tracker running** | **reproducible, narrowed** | 5 of 5 fresh runs plus the recorded run: `ok: true`, `new_trackerid`, no `tracker`, `GET /trackerstatus` `off`. **But only when no tracker runs before.** With one tracker already running (started by `/track` or `/trackerconfig`), both new trackers started (3 of 3 runs, `ts` with three entries). The spec now says so. Also seen: after the failed request, later `new` requests (both operations) started no visible tracker until reset. The spec says "not specified" for that state |
| **`stopall` stops nothing** | **reproducible** | 5 of 5 fresh runs plus the recorded run: `ok: true`, the tracker still in the answer, `GET /trackerstatus` not `off`. JSON `{"stopall": true}` the same |

## N102 · Following and activity

| Claim | Result | Observed |
|---|---|---|
| Which events a caller sees ("a chair sees every event"; "a PC member with no review saw no rows") | **corrected (main finding)** | **the feed covers only papers the caller follows.** Huitema (chair) with no part in paper 1 → 0 rows; after commenting on paper 1 → its rows. Jane (chair) did not see Diot's review of paper 2 until she followed paper 2 (`following=1` or a follow assignment). Jane's `following=0` on paper 3, which she had commented on → its rows gone. Estrin (reviewer of paper 1) after `unfollow` → 0 rows; after `clearfollow` → back. Being assigned without a review did not make Huitema follow paper 2. Within followed papers, readability still applies (Garcia-Luna-Aceves following paper 1, which he may not read: 0 rows; after his own comment on paper 1: of paper 1, only that row). "No review → no rows" is now explained by the rule, not stated as an observation |
| Drafts | **added** | saving a draft added no row for a following chair. Whether a draft makes its writer follow was not settled; left unspecified |
| Order | **confirmed**, narrowed | with events a second apart: newest first. Within one second the order differed (reviews before comments, oldest first); now "not specified" |
| `more` | **confirmed** | 10 visible events → 10 rows, `more: false`; 11 → 10 rows, `more: true` |
| `to` | **kept unspecified** | integer; `from − 1` with no rows, otherwise an older time |
| `following` values | **corrected** | `yes`, `true`, `on` follow; `no`, `false`, `off` and empty do not; `maybe`, `2`, missing, JSON → 400 `following`. A query parameter works like a form field |
| Who may be named in a follow assignment | **confirmed**, extended | any PC member (also one with no part in the paper, or conflicted), the author, a chair: OK. Katz (no PC role, not an author) → 403. The author may set her own state by `/assign` (spec said only chairs and PC members). `email` works in place of `user` |
| Three states and default | **confirmed**, extended | fresh user: `follow yes` → 1 change; `clearfollow` → no change; `unfollow` → 1 (`"no"`); `follow no` again → 0; `following: "default"` → 1 change to `"default"`. An unknown value → 403 |
| `POST /{p}/follow` access | **confirmed** | author, unrelated PC member and conflicted PC member OK; Katz → 404 with no field; no token 401; unknown paper 404; unknown `u` 404; non-sysadmin chair may use `u` |

## N103 · Mail template preview

| Claim | Result | Observed |
|---|---|---|
| `%CONFSHORTNAME%` without `email` | **specified** | expands always: `[%CONFSHORTNAME%] %TITLE%` with `p=1` and no email → `[Testconf I] %TITLE%`; without `p` too |
| Wrapping between words | **confirmed**, extended | `width=12` gives the same as 10. A word longer than `width` stays whole: `aaaaaaaaaaaaaaa bb cc`, `width=10` → `"aaaaaaaaaaaaaaa\nbb cc\n"`. `width` wraps neither `text` nor `subject`. Wrapping works without `email` |
| Wrapping without `width` | **kept unspecified**, one observation added | a 209-character line of words came back unwrapped |
| Paper keywords need `p` and `email` | **confirmed** | `email` without `p` → left as written |
| `%NAME%`, `%FIRST%`, `%LAST%` | **confirmed**, extended | only `email` → `%NAME%` = the email, `%FIRST%`/`%LAST%` empty; only `given_name=Ann` → `Ann` |
| `%REVIEWS%` | **extended** | empty with `email`; left as written without a recipient |
| `template=all` same for chairs | **confirmed** | Jane and Huitema got the same 8 names, recipients and `t` as Estrin |
| `template=NAME` fields | **corrected** | `pc`: `subject`, `body`, `recipients`, `recipient_description`; `myreviewremind` also `t: "req"`; **`requestreview` only `subject` and `body`** |
| Errors | **confirmed** | no parameters, or only `p` → 400, no field; unknown paper 404; no token 401; Katz 403; `accept` and `all ` 404 |
| Setting | **confirmed** | stored with a final newline; a PC member's `POST /settings` → 403 |

## N104 · Share links

| Claim | Result | Observed |
|---|---|---|
| `url` omitted when `token` is null | **confirmed** | keys `ok`, `token` only (after `no`, after `DELETE`) |
| First GET's link has no expiry | **confirmed** | keys `ok`, `token`, `token_type`, `url`; the chair's GET and a second GET → same token |
| `share` assignment default and `reset` value | **confirmed**, extended | `share` alone with no link → `{share: "yes", expires_in: "none"}`; `reset` → `{share: "reset", expires_in: "none"}`. **`expires_in` is the string `"none"` for no expiry** (spec said seconds only). `unshare` → `{share: "no"}`, no `expires_in`; `unshare` with no link → no entry; unknown `share` value → 403 |
| JSON body on `POST /share` | **confirmed** | 400, field `share` |
| User who may not see the paper | **confirmed** | Katz GET and POST → 404, message with no field |
| `reset` removes the expiry | **corrected** | `reset` with `expires_in=3600` set a new expiry of now + 3600 (after a later expiry of 7200). Without `expires_in` it removes the expiry |
| `yes`: larger extends, smaller keeps | **confirmed**, extended | `yes` without `expires_in`, or with `0`, **removed** the expiry (seen in two separate sequences) |
| `expires_in` | **extended** | `1d` also works on `POST /share` (86400) |
| `cap` with another user's bearer token: "works the same" | **narrowed** | Katz (no PC role) + cap → authors shown. **A PC member + cap → 200 with `paper.authors: []`.** |
| `new` replaces the token | **confirmed** | old token → 401, new token 200; after `reset` the token still worked |
| Paper 2's token on paper 1 → 404; bogus token → 401 | **confirmed** | |

## Tests recommended for dropping

**None.** Both bug-like behaviours were reproduced on every run (N101-05: 6 of 6 from a fresh state; N101-07: 6 of 6). Every other probed claim behind a recorded answer was confirmed.

## Earlier-spec problems found

- None new. The F17 rule "a PC member reads `rev` comments even without having reviewed" did not hold in the probes (a PC member read 0 comments on a paper she had not reviewed). N084 (batch 10) already corrects this, and the batch-13 text points to N084.

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch13`: items checked 985, **missing 0** (exit 0).
- `python3 HotCrp/specs/check_leak.py batch13`: 5 specs, **hits 0** (exit 0).
