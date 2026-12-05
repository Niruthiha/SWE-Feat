# Batch 8 (N067–N072): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1, also sysadmin) and Christian Huitema (id 2, not a sysadmin);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8), J. J. Garcia-Luna-Aceves (7);
- without a PC role = Eddie Kohler (5, the author of every paper) and Van Jacobson (19).

Papers are numbered 1, 2, … in creation order. Submissions are blind (the default `author_visibility`).

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword, scope or autoassigner name.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N067 | 9 | 0 | 7 / 0 / 2 |
| N068 | 9 | 0 | 8 / 0 / 1 |
| N069 | 9 | 0 | 3 / 0 / 6 |
| N070 | 7 | 2 | 2 / 0 / 7 |
| N071 | 9 | 0 | 6 / 1 / 2 |
| N072 | 9 | 0 | 0 / 1 / 8 |
| **Total** | **52** | **2** | **26 / 2 / 26** |

- 54 written, 54 kept in the first run; no fixes were needed. No pending tests.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N067 | `in`: `lead`, `review_visibility_lead`; `out`: `lead`, `settings.review_visibility_lead`; actions `lead`, `clearlead`, `get/lead`; keyword `lead:`. Its operations `GET/POST /{p}/lead` were already registered |
| N068 | `in`: `shepherd`, `shepherd_visibility`; `out`: `shepherd`, `settings.shepherd_visibility`; actions `shepherd`, `clearshepherd`, `get/shepherd`; keyword `shepherd:` |
| N069 | `in`/`out`: `manager`; actions `administrator`, `clearadministrator` |
| N070 | autoassigners `lead`, `shepherd` |
| N071 | `in`/`out`: `conflict_visibility` (and `settings.`); keywords `conflict:`, `reconflict:` |
| N072 | `in`/`out`: `submission_visibility_conflict` (and `settings.`) |

**Not registered, because earlier features own them:** the scope `alladmin` (N024; the catalogue lists it under N069, and N069's tests use it with a paired check); `author_visibility` (N008); `assignments[].*` (N029/N044); `status`, `job`, `param`, `u`, `incomplete_pids` (N047); `paper.submission.hash`, `document_history[].hash`, `_raw` (N011); `dry_run` (N001).

**Registered but not used by a kept test:** `review_visibility_lead` in `GET /settings` (`settings.review_visibility_lead`).

## Cross-cutting surprises

- **Authors never see the shepherd through the API** (see N068). The catalogue's check for N068 could not be written.
- **`review_visibility_lead` and `shepherd_visibility` are both on by default** in the reference.
- **The `name` of a lead, shepherd or manager is display text.** `lead_html`, `shepherd_html`, `manager_html`, `color_classes` (Estrin has the style classes `tag-red tagbg` from a user tag in the fixture), the `name` in assignment rows and the `lead`/`shepherd`/`administrator` display fields of `GET /search?f=…` are never compared. The CSV downloads `get/lead` and `get/shepherd` are compared whole; their columns are `paper,title,given_name,family_name,leademail` (or `shepherdemail`).
- **A conflicted PC member cannot be lead, shepherd or manager** (403, no field: "cannot lead #1 because they are conflicted"). A user without a PC role, or the author, cannot either (403).

## N067 Discussion leads

- `GET /{p}/lead` answers `lead` (email or `"none"`), `lead_html`, `color_classes`. Any PC member may read it; the author (no PC role) and an external reviewer get 403, no field.
- `POST /{p}/lead` (form `lead`): chairs and the paper's administrator (N069). Other PC members → 403. `lead=none` clears; an empty body also answered `lead: "none"` (probe).
- Assignment actions: `lead` (with `email`) and `clearlead`. A `clearlead` row is answered as `{"action": "lead", "email": "none"}`. `clearlead` with someone else's email still cleared the lead (probe). `pid: "all"` assigns every paper.
- `lead:NAME`, `lead:none`, `lead:any` work for chairs and PC members.
- `get/lead` (GET search action): CSV, papers without a lead are left out.
- **`review_visibility_lead`** (default `true`): the lead reads the paper's submitted reviews (and score searches find them) without having reviewed. With `false` she sees none before writing her own.

## N068 Shepherds

- Same shape as leads: `GET/POST /{p}/shepherd`, field `shepherd`; actions `shepherd`, `clearshepherd` (answered as `shepherd` / `none`); `shepherd:NAME|none|any`; `get/shepherd` CSV.
- **No paper decision is needed** to set a shepherd.
- **`shepherd_visibility`** (default `true`): no effect was found through the API. The author's `GET /1/shepherd` was 403 with the setting on or off, before and after an "Accepted" decision made visible to authors (set in a probe with N073/N075 parts, which this batch cannot use). The author's `shepherd:` searches and `f=shepherd` display field were empty in every case. Only the setting's report in `GET /settings` is tested. **Untestable here:** whatever page shows authors their shepherd.

## N069 Submission administrators

- `GET /{p}/manager` answers `manager` (email or `"none"`); PC members may read it, the author gets 403.
- `POST /{p}/manager`: chairs, including a chair who is not a sysadmin (Huitema). A PC member, even the paper's own manager → 403 ("Only chairs and sysadmins can change paper administrators").
- Actions `administrator` / `clearadministrator` (answered as `administrator` / `none`).
- **The manager has chair rights on that paper only:**
  - `GET /1/paper` shows `authors` and `contacts` of the blind paper (not of paper 2);
  - `POST /assign` on paper 1 succeeds; on paper 2 → 403 (`valid: false`), no field;
  - reads every review of paper 1 without having reviewed (also `editable: true` on them); sees none on paper 2;
  - may set the lead of paper 1, not of paper 2 (shepherd not probed);
  - `t=alladmin` lists paper 1 only. A chair's `t=alladmin` still lists every submitted paper.

## N070 Automatic lead and shepherd assignment

- `POST /autoassign` with `autoassigner=lead` or `shepherd` answers 202 with a job (as in batch 5); a PC member → 403.
- **Eligible:** the paper's reviewers with a complete review. With `param` `allow_incomplete=1`, also its assigned reviewers whose review is unfinished. PC members who do not review the paper were never chosen. A paper with no eligible reviewer gets nothing and is listed in the job's `incomplete_pids`.
- **Papers that already have a lead keep it** (they are not in `assignment_pids`).
- `u` restricts the candidates; `q` restricts the papers; `max_load` caps the leads per member (the papers left over go to `incomplete_pids`).
- **`score` did not decide the choice in probes:** with two complete reviewers scoring 4 and 2, swapping the scores gave the same leads, and `score=RevExp` gave the same as `score=OveMer`. The choice spreads leads across members. `score` is checked against the review form: `score=xyz` → 400 at once, field `score`, `status: "failed"`. Without `score` the job gave the same output as with `score=OveMer`. Because the choice among several eligible reviewers looks arbitrary, the two tests where it matters are invariant tests (`lead:estrin OR lead:varghese` covers both papers; `max_load=1` gives one paper).
- `dry_run=1`: the job reports `dry_run: true` and the output, and nothing changes (probe). Not tested: a later read cannot show a paired difference, and the job read cannot be linked (the paired run has no job id).

## N071 Conflict search and conflict visibility

- `conflict:me` (the caller's conflicts), `conflict:NAME`, `conflict:any`, `conflict:none`, `conflict:>=N`. `conflict:2` matched the paper with three conflicts (not the one with one); its meaning (a count or a user) is unclear and it is not tested.
- `conflict:NAME` and `conflict:any` find nothing for a PC member on blind papers (default `conflict_visibility: "if_authors_visible"`), as the help says. With `conflict_visibility: "yes"` they work for the PC.
- `reconflict:3` finds papers that a reviewer of paper 3 is conflicted with. `reconflict:1` on a paper without reviewers answers a warning "No visible reviewers" (not compared).
- **`conflict_visibility`:**
  - `if_authors_visible` (default): PC members see `paper.pc_conflicts` only when they can see the authors (blind → omitted; `author_visibility: "open"` → shown);
  - `yes`: shown to PC members even on blind papers;
  - `no`: omitted for PC members even on open papers. Chairs and authors still see it.
  - An unknown value → `valid: false`, field `conflict_visibility`.
- A conflicted PC member is still listed in her own `GET /search?q=all` by default (see N072).

## N072 Conflicted PC members' access to papers

| `submission_visibility_conflict` | A conflicted PC member |
|---|---|
| `yes` (default) | sees the paper and its document |
| `no-pdf` | sees the paper without `submission`; `GET /document` → 403; `documentlist` empty |
| `no` | `GET /{p}/paper` → 404; left out of `search`, `papers`, `conflict:me`, `ti:` searches; `GET /document` and `documentlist` → 403 |

- Unconflicted PC members are not affected. An unknown value → field `submission_visibility_conflict`.
- The tests set `document_early_visibility` (N013) so that PC members may read documents before the deadline.

## Untestable or not tested

- Authors seeing their shepherd (`shepherd_visibility`), see N068.
- The meaning of `score`, `method`, `balance` and `max_load_tag` in the lead/shepherd autoassigners; `dry_run` of those autoassigners (see N070).
- Display text: `*_html`, `color_classes`, the names in assignment rows and in `f=lead shepherd administrator`.
- `conflict:N` with a bare number.

## Regression check

- `runner2.py pilot` after the final run: **68 of 68** reproduced. batch01–07 were not run.
