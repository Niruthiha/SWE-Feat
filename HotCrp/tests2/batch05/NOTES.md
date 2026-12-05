# Batch 5 (N041–N048): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1) and Christian Huitema (id 2);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8);
- author without a PC role = Eddie Kohler (5).

Papers are numbered 1, 2, … in creation order. Most tests use three submitted papers by Kohler.

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name or search keyword.
- **Paired check:** for a test linked through a set-up step, runner2 runs the test again without that step. The answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.
- **Invariant test:** the answer is not recorded. The test lists conditions that any correct answer meets (for example "paper 1 has exactly 2 reviewers"). They must hold on the reference in both runs, and a rebuild must meet them too.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N041 | 9 | 0 | 9 / 0 / 0 |
| N042 | 8 | 0 | 0 / 2 / 6 |
| N043 | 9 | 0 | 9 / 0 / 0 |
| N044 | 9 | 0 | 6 / 0 / 3 |
| N045 | 9 | 0 | 4 / 0 / 5 |
| N046 | 9 | 0 | 1 / 8 / 0 |
| N047 | 4 | 5 | 4 / 0 / 5 |
| N048 | 8 | 0 | 2 / 0 / 6 |
| **Total** | **65** | **5** | **35 / 10 / 25** |

Nothing is pending.

**N048 links through the `autoassigners` fragment key.** runner2 credits the value of `autoassigner` sent to `/autoassign`; this rule was added to runner2 during this batch.
- Its 6 setup-linked tests rely on the paired run also skipping the job polls. Those polls need the `${job}` that only the skipped autoassign step saved.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N041 | `in`: `pref`; `out`: `value`, `pref`, `prefexp`. `GET`/`POST /{p}/revpref` were already N041's |
| N042 | `in`: `preference_min`, `preference_max`, `preference_editable`; `out`: the same three under `settings.` |
| N043 | keywords `pref:`, `prefexp:` |
| N044 | actions `pref` (on `/assign`) and `setpref`, `uploadpref`, `get/revpref`, `get/allrevpref` (on `/searchaction`); `in`: `preference`, `expertise`, `reviewer`, `preffile`; `out`: `assignments[].email`, `assignments[].preference` |
| N045 | actions `review`, `pcreview`, `clearprimaryreview`, `clearsecondaryreview`, `clearpcreview`, `unsubmitreview`; `in`: `review_type`; `out`: `reviews[].rtype` |
| N046 | action `get/pcassignments`; `in`: `assignments`, `search`; `out`: `assignment_count`, `assignment_header`, `assignments`, `assignment_actions`, `assignment_pids`, `output`, `output_mimetype`, `output_size` |
| N047 | `in`: `autoassigner`, `count`, `disjoint`, `param`, `job`, `output` (the `/job` parameter); `out`: `status`, `exit_status`, `incomplete_pids`; `autoassigners`: `review`, `review_ensure`, `review_per_pc`. The three operations were already N047's |
| N048 | `autoassigners`: `clear`, `prefconflict` (no keys or fields of its own; `clear`'s `type` goes inside N047's `param`) |

- No earlier key, action or keyword was registered again:
  - `dry_run` stays N001's and `format` N028's. So a `format` or `dry_run` test of `/assign` links to N046 only through `assignments` or `search`. The N046 tests therefore send the assignment rows in the `assignments` form field;
  - `u`, `q`, `p`, `t`, `email`, `user` are neutral;
  - `assignments[].pid`/`.action`/`.tag` are N029's, `dry_run` (field) N001's, `_raw` N011's, `papers[]…` N033's/F03's.
- **`reviews[].rtype`** had not been registered by anyone (F13 names only `review.rtype`). N045 registers it, because it is the first feature whose tests need the type of each review in a list.
- **`review_round`** (a parameter of every review action) and the autoassign `round` parameter are not tested: rounds are N049's.
- **Not registered:** `minimal_dry_run`, `json5`, `upload` and the `autoassign_review_max_load_tag` setting. None is tested (see below).

## Cross-cutting surprises

- **PC members may use `POST /assign` and `setpref` for their own preferences.** A PC member's `pref` row for themselves answered `valid: true`. For another member it answered 403 ("You can't administer submission #1"). F11's spec says only chairs may call `/assign`; batch 4 already found the same for tag actions.
- **The `pref` action is reported as action `"preference"`.** The `preference` value is a string: `"5"`, `"4Y"`, and `"none"` when cleared.
- **Review actions are reported by their kind**, not as `review`: `primaryreview`, `secondaryreview`, `pcreview`, `metareview`. A removal is reported as `clearreview`. In `format=summary` they all count as one action, `"review"`.
- **`format=csv` and the job `output` use CSV with a header row.** Empty trailing fields are dropped on some rows: `2,tag,,,hot` but `1,primaryreview,estrin@usc.edu,Deborah Estrin` (no trailing comma for the missing `tag`).

## N041 Review preferences

- `GET /{p}/revpref` → `{ok, value, pref}` plus `prefexp` when an expertise letter is set. With no preference: `value: ""`, `pref: 0`, no `prefexp`.
- `POST /{p}/revpref` takes the form field `pref`. The answer has the same fields as `GET`.
  - `10X` → `value "10X"`, `pref 10`, `prefexp "X"`;
  - a lower-case letter is stored upper-case (`7z` → `7Z`);
  - **an empty value clears the preference** (`value ""`, `pref 0`). This could not be tested within N041: without the earlier step that set the preference, the answer is the same. N044-03 tests clearing through the `pref` action instead;
  - **seen in probes, not tested:** `X` alone → `0X`; `+5` → `5`; **`2.5` → `3`** (rounded); `-100` accepted.
- **Errors:**
  - not a number (`abc`) or an unknown letter (`3Q`) → **200**, `ok: false`, one message with field `pref`;
  - a user without a PC role, reading or writing → **403**, no field;
  - a PC member reading or writing another member's preference with `u` → **403**, no field;
  - a paper that does not exist → 404;
  - `GET /revpref` without a paper → 400, field `p`.
- **Chairs** read and set any PC member's preference with `u` (an email or a user id, for example `u=8`). A chair setting a preference for a non-PC user → 403.
- **Seen in probes, not tested** (the answers are the same without the preference, so the paired check would drop them): a PC member may set a preference on a **draft** paper and on a paper they are **conflicted** with. Both answer `ok: true`, as the API description says.
- `topic_score` was never seen (the tests use no topics). It is not registered.

## N042 Preference range and locking

- Defaults (`GET /settings`): `preference_min` −1000000, `preference_max` 1000000, `preference_editable` true.
- **Out of range** → 200, `ok: false`, field `pref`. This also applies to a chair setting another member's preference with `u` (N042-03).
- **`-100` is accepted even with `preference_min: -20`**, because −100 means "I have a conflict". Not testable as recorded: the answer is the same without the setting.
- **`preference_editable: false`:**
  - a PC member's `POST /{p}/revpref` → 200, `ok: false`, one message **without** field. **The answer still carries `value` and `pref` of the unchanged preference** (N042-04);
  - the preference stays as it was (N042-05);
  - **chairs are unaffected**, both for their own preference and with `u`. Not testable as recorded (same answer without the setting).
- **Setting validation** (`POST /settings`, 200, `ok: false`, `valid: false`):
  - `preference_min: 10` → field `preference_min`. **The minimum may not be greater than 0**, whatever the maximum;
  - `preference_max: "abc"` → field `preference_max` ("whole number").
- A PC member's `POST /settings` → 403, with or without these keys (the dropped run-1 test).

## N043 Preference search

The keywords follow the forms `pref:N`, `pref:<0`, `pref:NAME>0`, `pref:COUNT:>0`, `prefexp:…`. Observed with Estrin 3 / 3X / −2 on papers 1–3, Varghese 5Y / 3Z on papers 1 and 4, and Diot −100 on paper 4:

| Search | Caller | ids |
|---|---|---|
| `pref:3` | Estrin | [1, 2] (her own preferences) |
| `pref:3` | Varghese | [4] |
| `pref:3` | chair (no preferences of her own) | [] |
| `pref:<0` | Estrin | [3] |
| `pref:>=3` | Estrin | [1, 2] |
| `pref:varghese>0` | chair | [1, 4] |
| `pref:varghese>0` | Estrin | **[]** (no warning) |
| `pref:pc>0` | Estrin | [1, 2, 4] (the PC as a whole) |
| `pref:#pc>0` | chair | [1, 2, 4] |
| `pref:2:>0` | chair | [1] (at least two members with a positive preference) |
| `pref:pc<=-100` | Estrin | [4] |
| `prefexp:=X` | Estrin | [2] |
| `prefexp:varghese=Z` | chair | [4] |
| `prefexp:varghese:Y` | chair | [1] |

**Differs from the catalogue:**
- **`prefexp:X` (the catalogue's form) finds nothing**, even for a member who has `3X`. `prefexp:=X` works. The bare form seems to read `X` as a user name. Not tested as recorded.
- `pref:-100` is read as a user tag `-100`: a warning "User tag '-100' not found" and `[]`. `pref:<=-100` works.

**Seen in probes, not tested:**
- `prefexp:any` → [1, 2, 3, 4], including paper 3, whose preference has no expertise letter;
- `prefexp:>=Y` → [2] for Estrin;
- `pref:any` → all four papers.

## N044 Bulk preferences

- **`pref` action** (on `/assign`): rows take `pid`, `email`, `preference`, and optionally `expertise` (`X`/`Y`/`Z`).
  - `preference` may also carry the letter itself (`"7X"`);
  - an empty `preference` clears it;
  - `pid: "all"` sets every paper. **The rows were listed in the order 2, 3, 1**, so `"all"` answers are not compared;
  - errors: a non-PC user → 403 ("Only PC members can enter preferences"); an invalid value → **200**, `ok: false`, `valid: false`; another member's preference set by a PC member → 403. None has a field.
- **`setpref`** (POST `/searchaction`, `q`, `preference`, optional `expertise` and `reviewer`): the answer has the same shape as `/assign`. Without `reviewer` it sets the caller's own preference. A PC member naming another `reviewer` → 403.
- **`uploadpref`** (POST, `preffile` text): lines `paper,preference`. A header line `paper,preference` is accepted too. A chair may add `reviewer`.
- **`get/revpref`** and **`get/allrevpref`** are **GET only**; POST → 405. Both answer CSV text, not JSON:
  - `get/revpref`: `paper,title,preference`, one row per paper of the search, **including papers without a preference (`0`)**. With `reviewer` (chair), an `email` column is added;
  - `get/allrevpref`: `paper,title,given_name,family_name,email,conflict,preference,expertise`, one row per member with a preference. **The number and the letter are in separate columns here** (`-1,Y`).

## N045 More review assignment actions

- **`review`** with `review_type` `primary`, `secondary`, `pc`, `meta` gives review types 4, 3, 2, 5.
  - **`review_type: external` for a PC member gives an optional PC review (type 2)**, reported as `pcreview`;
  - **`review` without `review_type` → a PC review (`valid: true`)**, although `/assigners` marks `review_type` required;
  - `bogus`, `none`, or a number (`4`) → 403, `valid: false`;
  - a non-PC user with `review_type: pc` → 403.
- **`review` on an existing review changes its type** (primary → secondary keeps the reviewer). The answer then has an extra `round` column (`""`).
- **The `clear…review` actions only remove a review of their own kind:**
  - `clearprimaryreview` on a secondary review → `valid: true`, 0 assignments;
  - `clearsecondaryreview` removes it, reported as `clearreview`;
  - `clearpcreview` likewise.
- **A review removed and assigned again goes to the end** of `GET /reviews` (order of creation).
- **`unsubmitreview`:**
  - returns a complete review to `draft`, keeping its scores and type;
  - the reviewer then sees only her own review (catalogue example confirmed, N045-08);
  - the answer listed **two rows** (`primaryreview` and `unsubmitreview`) with `assignment_count: 1`;
  - on a member without a review, or a review that is not submitted → `valid: true`, 0 assignments;
  - a PC member using it → 403.
- **`ghost: true`** appeared on review objects after some assignments. It is not registered.

## N046 Assignment options and formats

- **`assignments`** (form field) holds JSON or CSV. A lone JSON object counts as one row. A `text/csv` request body works too (seen in probes; it sends no key, so it cannot be linked).
- **`format`:**
  - `json` (default): `assignment_count`, `assignment_header`, `assignments`;
  - `summary`: `assignment_count`, `assignment_actions`, `assignment_pids`;
  - `none`: `assignment_count` only;
  - `csv`: `output` (CSV), `output_mimetype` `text/csv`, `output_size`.
- **`dry_run=1`** adds `dry_run: true` and changes nothing. **Not testable as recorded:** "a dry run creates no review" (catalogue example). The check reads the reviews, and the answer is the same without the dry run, so the paired check drops it. N046-02 checks the dry-run answer itself.
- **`p`** restricts the request to one paper; rows for other papers are dropped silently.
- **`search`** must be a parameter string, for example **`q=#hot`** or `{"q":"#hot"}`. Then the answer adds `ids`, `groups` and `papers` (tags of the changed papers).
  - With a bare `#hot` (not `q=…`), the answer had `papers` but **no `ids`**;
  - `search` sent in the query string instead of the form gave `papers` but no `ids`.
- **Errors** → 403, `valid: false`, no field, nothing changed:
  - unknown action ("Action 'frobnicate' not found");
  - unknown member ("PC member … not found");
  - a PC member assigning reviews (one message per paper).
- **`get/pcassignments`** (GET only; POST → 405) answers CSV `paper,action,email,title`. **Every paper starts with a `clearreview,"#pc"` row carrying the title**, followed by one row per PC review assignment (`primaryreview`, `secondaryreview`, …). Replayed through `/assign`, it reproduces the assignment.

## N047 Automatic review assignment

- **`POST /autoassign` is always asynchronous on the reference.** It answers **202** `{ok: true, job, job_url}` in about 8 ms. The job finished 20–60 ms later. `wait`, `sync` and similar parameters were ignored. The tests poll `GET /job?job=…` 40 times; the job was done after at most 4 polls in the probes.
- **Errors found before the job starts** answer at once with 400 and `status: "failed"`, with the field:
  - `count=0` → field `count`;
  - `param=method=bogus` → field `method`;
  - an unknown autoassigner → **404**, field `autoassigner`;
  - a PC member → 403, no field (N047-09). `GET /autoassigners` is also 403 for PC members and authors.
- **`GET /job`** (no sign-in needed) gives `status` (`run` while running, then `done`), `valid`, `exit_status` 0, `assignment_pids`, `assignment_actions`, `assigned: true`, `output_mimetype`, `output_size`, and **`output` only with `output=string`**. `progress` is text and is not compared.
  - When `count` cannot be met, the job adds **`incomplete_pids`**;
  - a dry run adds `dry_run: true` and changes nothing.
- **Parameters:**
  - `u` and `disjoint` are JSON arrays in one field;
  - `param` is a JSON array of `NAME=VALUE` strings, or a single `NAME=VALUE` string;
  - **algorithm parameters sent as top-level keys (`rtype=pc`, `type=primary`) are ignored**.
- **Defaults:**
  - the review type is **primary**;
  - a missing `count` behaved as 1;
  - the default `u` is the whole PC, chairs included (Huitema was assigned).
- **Recorded (forced) results:**
  - `u` with exactly `count` members → each paper goes to both;
  - one preference of 20 per paper → each paper goes to its member;
  - `review_ensure` with paper 1 already reviewed → `assignment_pids [2, 3]`.
- **Invariant tests:**
  - count 2 over the whole PC with a conflicted member on paper 1: paper 1 gets exactly 2 distinct reviewers, not the conflicted one;
  - `max_load=1`: each member gets exactly one review;
  - `rtype=secondary`: the review on paper 2 has type 3;
  - `disjoint` Estrin/Varghese: Diot reviews every paper;
  - `review_per_pc` count 1: Estrin gets exactly one paper.
- **Arbitrary on the reference** (differed between two resets): which members get which papers whenever several choices are equally good. With `max_load=1` and count 2, even **which papers stay incomplete** changed (`[1, 2, 3]` in a probe, `[2, 3]` in run 1).
- **Not tested:**
  - `autoassign_review_max_load_tag` and `max_load_tag`: they need PC member tags, and no operation owned so far can set user tags;
  - `minimal_dry_run`;
  - the algorithm options `method`, `balance`, `load` and the costs.

## N048 Autoassign clean-up methods

- **`clear`** needs `param` `type=…`. The accepted values are a review type (`primary`, `secondary`, `pc`, …), `conflict`, `lead` or `shepherd`. **`type=review` is refused** (400, field `type`, `status: "failed"`); so is a missing type.
  - It removes the matching assignments on the papers of `q`, limited to `u` when given;
  - `type=conflict` also removed conflicts set by the chair's `conflict` action;
  - with nothing to clear, the job answers `valid: true` with a "No changes" message and no `assignment_pids`.
- **`prefconflict`** turns every preference of **−100 or less** into a conflict (shown as `"administrative"` in `paper.pc_conflicts`). It acts only on the papers of `q`; −99 is left alone. Catalogue example confirmed (N048-06).
- All 8 tests are kept: 6 setup-linked (paired 1) and 2 direct (N048-05 invalid type, N048-08 PC member refused).
