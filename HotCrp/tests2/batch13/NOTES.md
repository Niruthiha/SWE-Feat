# Batch 13 (N100–N104): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1, also sysadmin) and Christian Huitema (id 2, not a sysadmin);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), J. J. Garcia-Luna-Aceves (7, no relation to the papers);
- without a PC role = Eddie Kohler (5, the author of every paper) and Randy H. Katz (22, no relation to the papers).

Papers are numbered 1, 2, … in creation order. Submissions are blind (the default `author_visibility`).

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword or parameter value.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change. For a test with a control, the control's answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.
- **Invariant test:** the exact answer is not recorded. The test lists conditions (counts, equalities) that must hold.
- **Tracker:** a running pointer into a list of papers, used during a PC meeting. **Hotlist:** the encoded paper list that `GET /search?hotlist=1` returns and the tracker walks.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N100 | 9 | 0 | 9 / 0 / 0 |
| N101 | 9 | 0 | 7 / 1 / 1 |
| N102 | 6 | 3 | 9 / 0 / 0 |
| N103 | 9 | 0 | 9 / 0 / 0 |
| N104 | 8 | 1 | 6 / 3 / 0 |
| **Total** | **41** | **4** | **40 / 4 / 1** |

- 47 written. Final run: 45 of 45 kept. Two were left out: N102-10 could not be linked, and N102-03 was trimmed to keep 9 per feature. See `iterations.md`. No pending tests.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N100 | `in`: `track`, `hotlist-info`, `tracker_start_at`, and `hotlist` (the `GET /search` parameter that returns the list); `out`: `tracker`, `tracker.position`, `tracker.paper_offset`, `tracker.papers[].pid/title/pc_conflicts/is_conflict`, `tracker.listid`, `tracker.ts`, `tracker.ts[].position/paper_offset/listid`, `tracker.ts[].papers[].pid`, `tracker_status`, `tracker_eventid`, `tracker_recent`, `new_trackerid`, `now`, `hotlist` |
| N101 | `in`: `stopall`, `tr/1/…` and `tr/2/…` (`id`, `name`, `logo`, `visibility`, `visibility_type`, `hideconflicts`, `listinfo`, `p`, `stop`), `has_tr/1/hideconflicts`, `has_tr/2/hideconflicts`, `default_tracker_visibility` (on `GET /search`); `out`: `tracker.name/visibility/hide_conflicts`, the same under `tracker.ts[]`, `default_tracker_visibility` |
| N102 | `in`: `following`, `from`; actions `follow`, `unfollow`, `clearfollow`; `out`: `following`, `rows`, `more`, `from`, `to`, `assignments[].following` |
| N103 | `in`: `template`, `subject`, `body`, `width`, setting `mailbody_requestreview`; `out`: `text`, `subject`, `body`, `recipients`, `recipient_description`, `t`, `templates[].name/title/subject/body/recipients/recipient_description/t`, `settings.mailbody_requestreview` |
| N104 | `in`: `share`, `expires_in`, `cap` (a share token sent to `GET /{p}/paper`); actions `share`, `unshare`; `out`: `token`, `token_type`, `expires_at`, `url`, `assignments[].share`, `assignments[].expires_in` |

- The operations were already registered in `features.json`.
- Keys reused from earlier features, so they give N103 no credit: `text` (F17), `reason`, `given_name`, `family_name`, `affiliation` (N059). The tests are linked through N103's own operation anyway. `p`, `email`, `r`, `u` are neutral.
- With this fragment, batch01–12 and the pilot still have 0 construction errors (offline check).

## N100 Meeting tracker

- `POST /track` takes form fields `track` and `hotlist-info` (the `hotlist` string from `GET /search?q=…&hotlist=1`).
- **Commands:**
  - `new <pid>` starts a tracker at paper `<pid>` (N100-01). The number is a **paper number**: over the list "4 2", `new 2` gives `position: 1` (N100-02).
  - `position` is the 0-based index in the list. A paper not in the list gives `position: false` and no `papers` (N100-03).
  - `<trackerid> <pid>` moves a running tracker (N100-04). An unknown tracker id started a new tracker (probe).
  - `<trackerid> stop` stops one tracker (N100-06). It needs `hotlist-info` too: without it → 400 "Parameter error". `stop <trackerid>` → 400.
  - `stop` stops all trackers (also for the non-sysadmin chair).
  - Any command without `hotlist-info` → 400 (probe). The parameter `p` did not change the position (probe).
- **The tracker object** (only in `/track` and `/trackerconfig` answers):
  - `trackerid` (random), `listid` (e.g. `p/all/1-4`), `position`, times, `url`, `listinfo`, `allow_administer`;
  - when positioned: `paper_offset` and `papers`, a window of up to one paper before and two after the current one (N100-01: `new 2` over 1–4 shows `[1,2,3,4]` with offset 1; `new 3` shows `[2,3,4]`);
  - each paper: `pid`, `title`, `pc_conflicts` (user ids of conflicted PC members), and `is_conflict: true` when the caller is conflicted (N100-07).
  - With two or more trackers, `tracker` holds `trackerid`, `position_at` and a `ts` list of tracker objects in creation order (N100-05). The `ts` list stays after one of two trackers stops, with one entry (N100-06).
- **Answer fields:** `tracker_status` (`<trackerid>@<time>`), `tracker_eventid`, `tracker_recent`, `now`, and `new_trackerid` for a new tracker. `POST /track` answers also carry `email`, `is_admin`, `sub`, `rev`, `revs`; with `p`, also `p` and `perm` objects. After `stop`, `tracker` and `tracker_status` are absent.
- **Who:** chairs only. A PC member, an author, a paper administrator (`manager` assignment) and a caller with no token all got 403 (N100-08).
- **`GET /trackerstatus`** needs no sign-in. It answers `off` when no tracker runs (N100-09). Otherwise it answers `<trackerid>@<time>`, the same for every caller, signed in or not. `tracker_eventid` is not reset by the reference reset.

## N101 Tracker configuration

- `POST /trackerconfig` takes form keys `tr/<n>/<field>`. The answer has `new_trackerid` for a new tracker and the tracker fields as for `/track` (without `email`/`sub`/…).
- **New tracker:** `id=new` plus `listinfo` (the hotlist) and `p` (a paper number; the position is its index). The answer adds `name`, `visibility` and `hide_conflicts` to the tracker object (N101-01).
  - Without `listinfo` → 200, `ok: false`, field `tr/1/name` ("Internal error"; probe).
  - Without `p` → `position: false`.
- **visibility:**
  - `none` is reported as `+none` (N101-01);
  - `all` and `+pc` are accepted and not reported (no `visibility` field; N101-02);
  - a tag no PC member has → 200, `ok: false`, field `tr/1/visibility` "Unknown PC tag" (N101-03). `+chair` and `-chair` gave the same;
  - `-pc` → field `tr/1/visibility`, "PC tag required".
- **hide_conflicts:** on (`true`) by default. `has_tr/1/hideconflicts=1` without `tr/1/hideconflicts` turns it off, and the field is absent (N101-02).
- **Existing tracker:** `id=<trackerid>` changes `name` and `visibility`. A later `/track` move keeps them (N101-04). `p` on an existing tracker did not move it (probe). An unknown id was ignored (`ok: true`).
- `tr/1/stop=1` stops that tracker (N101-06).
- **`stopall` did nothing** with `1`, `true`, `on`, `yes`, or a JSON `true`. The answer was `ok: true` and the trackers kept running (N101-07). `POST /track` with `track=stop` does stop them.
- **Two `new` trackers in one request:** `ok: true` and a `new_trackerid`, but no tracker object in the answer, and `GET /trackerstatus` then said `off` (N101-05).
- **Who:** chairs only; a PC member → 403 (N101-08).
- `GET /search` with `default_tracker_visibility=1` adds `default_tracker_visibility: "all"` (N101-09).

## N102 Following and activity

- **`POST /{p}/follow`** takes the form field `following` (`1`/`0`). It answers `following: true/false` (N102-06).
  - A JSON boolean body, a missing value or `maybe` → 400, field `following` (N102-07).
  - Authors and PC members may set their own setting. A user who may not see the paper → 404; no token → 401; an unknown paper → 404.
  - `u` (another user) is for administrators: the chair succeeds; a PC member → 403 (N102-08); an unknown user → 404.
- **There is no read operation for the follow state.** `/assign` shows it: an assignment that changes nothing answers `assignment_count: 0` (N102-09).
- **Assignment actions:**
  - `follow` (with `following: yes|no`), `unfollow`, `clearfollow`;
  - they are reported as action `follow` with `following` `yes`, `no` or `default` (N102-11).
  - Unfollow from the default state counts as a change, like unfollow after following. So that test could not be linked (dropped N102-10).
  - A PC member may set her own follow by `/assign`; for another user → 403 "can't administer".
  - A user with no relation to the paper → 403 "cannot be assigned".
- **`GET /events`** answers `from`, `to`, `rows` (HTML, newest first), `more`.
  - With the default `from` (now), events of the current second were missing. With a later `from` they appear. So the tests pass `from=2000000000`, and `from` is then echoed.
  - Submitted reviews and comments are listed. After two reviews and a comment on paper 1, the chair gets 3 rows (N102-01). A PC-only comment by a reviewer was listed too (probe).
  - Visibility follows the reviews and comments:
    - Diot, conflicted with paper 1, sees none of its rows, only his own review of paper 2 (N102-02);
    - a PC member with no review saw 0 rows (trimmed N102-03);
    - reviewers of paper 1 saw all 4 rows of paper 1 (probe).
  - Pages hold 10 rows: with 12 events, the first page has 10 and `more: true` (N102-04).
  - **Paging is not usable when many events share one second.** Passing `to` back as `from` gave 0 rows: events are strictly before `from`, and `to` was the second of the remaining events. Not tested.
  - A user without a PC role → 403 (N102-05); no token → 401.

## N103 Mail template preview

- **`template=all`** lists eight templates for chairs and PC members alike, each with `name`, `title`, `subject`, `body`, `recipients`, `recipient_description`, optional `t` (N103-01):
  - authors (`s`), pc, reviewers (`rev`), newpcrev, reviewremind (`uncrev`), myreviewremind (`uncmyextrev`, `t: req`), acceptnotify (`dec:yes`), rejectnotify (`dec:no`).
  - A single template (`template=pc`) answers `subject`, `body`, `recipients`, `recipient_description`. Unlisted `requestreview` also works.
  - An unknown name → 404, field `template` (N103-08). `template=accept` → 404 too.
- **Keywords:**
  - Paper keywords (`%TITLE%`, `%NUMBER%`, `%TITLEHINT%` = the title in quotes) expand only when `email` is given (N103-02). Without `email` they stay as written (N103-03).
  - `%AUTHORS%` gave a "hidden for anonymous review" text even for the author as recipient. It did so even after `author_visibility: open` was sent (the outcome of that settings call was not checked). Not tested.
  - Recipient keywords use only the identity given in the request. `%NAME%` = given + family name, or the email if no name is given. `%FIRST%`, `%LAST%`, `%EMAIL%`, and `%REASON%` from `reason` (N103-04). The user database is not used (Varghese's name was not filled in from his account).
  - `%AFFILIATION%`, `%REVIEWS%` (empty with a recipient), `%REVIEWNUMBER%` and unknown keywords were left as written. `r` was not tested (review ids are created objects).
- **Literal fields:** each of `text`, `subject`, `body` comes back. Absent ones come back as `""`. `body` gets a final newline (N103-05).
- `width` wraps `body` (N103-06), not `text`.
- **Setting `mailbody_requestreview`:** the stored value gets a final newline. `template=requestreview` then uses it as its body (N103-07).
- **Who:** PC members and chairs. A user without a PC role → 403 (N103-09); no token → 401. A conflicted PC member may still expand paper keywords (title, number). No parameters → 400; an unknown paper → 404.

## N104 Share links

- **`POST /{p}/share`** takes `share` as a form field or query parameter (a JSON body → 400 "Parameter missing"). The answer is `token` (starting `hcav`), `token_type: "author_view"`, `url`, and `expires_at` when the link expires.
  - `new` replaces the token. With `expires_in=3600` it sets `expires_at` (N104-01); `0` or no `expires_in` → no expiry; `-5` → no expiry.
  - `yes` keeps the token (N104-03). A larger `expires_in` extends the expiry (by 3600 for 7200 against 3600); a smaller one keeps it.
  - `reset` keeps the token and removes the expiry. With no link it created one.
  - `no` removes the link: `token: null` (N104-04).
  - A bad value → 400, field `share`; missing → 400, field `share`.
- **`GET /{p}/share` creates a link when none exists** (N104-02). Two GETs give the same token, and the chair's and the author's GETs give the same token. After `no` or `DELETE`, GET answers `token: null` (N104-04, -05).
- **`DELETE /{p}/share`** → `token: null`.
- **Who:** authors and administrators (the chair). A PC reviewer of the paper → 403 "not a contact" (N104-06). A user who may not see the paper → 404; no token → 401.
- **Using the token:** `GET /{p}/paper?cap=<token>` with no sign-in shows the paper, including the author list, though submissions are blind (N104-07).
  - After `share=no`, the old token → 401 (N104-08). A wrong token → 401.
  - Paper 2's token on paper 1 → 404.
  - The token also worked when sent alongside another user's bearer token: Katz (no relation) saw the paper with authors (probe).
- **Assignment actions:**
  - `unshare` (and `share` with `share: no`) removes the link (N104-09);
  - `share` alone when a link exists → `assignment_count: 0`;
  - `share` with `share: new, expires_in: 1d` → assignment `{action: share, share: new, expires_in: 86400}`;
  - the author may run `share` by `/assign`; a PC member → 403.

## Behaviour that differs from the catalogue

- **N101:** the catalogue's check ("visibility `+tagX`: a PC member without tagX gets no tracker object") cannot be run:
  - `+tagX` is refused for a tag no PC member has, and user tags cannot be set through the API (the reason tracks N090–N092 were dropped);
  - no PC member can call `/track` or `/trackerconfig` (403), and `GET /trackerstatus` is the same for everyone.
  - Visibility is tested only as stored and reported (`+none`, refusals).
- **N101:** `stopall` is accepted but stops nothing. Two `new` trackers in one request leave no tracker running.
- **N102:** the catalogue's check holds (3 rows for the chair, none of paper 1 for a conflicted member), but only with an explicit later `from`.
- **N103:** the catalogue's check (`text=%TITLE%&p=1` gives the title) needs a recipient `email` as well. Without one, the text comes back unchanged.
- **N104:** the catalogue's check holds (`share=new` gives a token; `expires_at` only with `expires_in`; a PC member's GET → 403). Also: GET creates a link, and the token works through the API as `cap`.

## Untestable or not tested

- **Tracker visibility and conflict hiding as seen by PC members** (above). Chairs always see every tracker and every paper in it, conflicted or not (`hide_conflicts` did not hide paper 2 from a conflicted chair).
- **`tracker_status` while a tracker runs**, and "`off` after stop". The running value contains a random id and a time. runner2 has no pattern-match assertion. And "`off` after stop" is the same answer as never starting, so the paired check fails. A pattern op (e.g. `matches` with `^\d+@[\d.]+$`) would allow both. This is a runner change, not a linking problem, so no pending test was written.
- **Invariant assertions using saved variables** (e.g. "share=yes keeps `${tok}`"): in the paired run the variable is missing and runner2's `check_assert` raises an error instead of skipping. Rewritten as `cap` checks instead (N104-03).
- `tracker_start_at`, `logo`, `visibility_type`; paging of `/events` beyond the first page (timing); emails sent to followers (excluded from the catalogue); share-link expiry in time; `r` in `/mailtext`.

## Regression check

- `runner2.py pilot` after the final run: **68 of 68** reproduced. batch01–12 were not run.
