# Batch 8 audit (N067–N072)

Independent audit against the recorded answers (`tests2/batch08/evidence/`) and new probes on the reference (each probe from a fresh users-only state, reference lock held). Probe scripts were kept outside the repo.

## Reconciliation with the recorded answers

All 54 tests were checked against the specs (with SHARED.md, F*, batches 1–7). **No recorded answer disagreed with its spec**, and none was left unexplained. The invariant tests N070-06 (`len_eq 1`, `all_in [1, 2]`) and N070-07 (`eq [1, 2]`) follow from the N070 rules: exactly one eligible member per paper unless `max_load` stops it, no member above `max_load` in the run, and only eligible members are chosen. The fixes below are corrections to sentences the tests do not check.

## N067 · Discussion leads

- "A request without `lead` clears the lead": **corrected**. Without `lead` nothing changes (200, current lead). An empty `lead` gives 403 ("user required"), and so does an unknown email.
- `pid: "all"` rows: **confirmed** (one row per paper).
- "`clearlead` ignores `email`": **corrected**. With an email that is not the current lead, the row does nothing (`assignments: []`, lead kept). With the lead's email, the lead is removed.
- `name` on rows: **corrected**. `lead` rows carry `name`. `clearlead` rows have none. A `clearlead` that changes nothing gives no row.
- `lead:NAME` "contains the text": **corrected**. The search matches a whole word of the name, the full name, the email, or a word of the email domain (`estrin`, `deborah`, `usc`, `usc.edu`). A start of a word (`estri`, `deb`) matches nothing and gives a warning. `lead:me` works (added).
- The lead sees only complete reviews: **confirmed**. Through `GET /reviews` she sees the complete one plus her own draft, not another member's draft or empty review. `GET /{p}/review` gives 200 for the complete review and 403 for the draft or empty one. Score searches: `OveMer:3` (complete) finds the paper for the lead but not for another PC member; `OveMer:4` (a draft) does not find it. With the setting off: `[]`, 403, and no score match.
- Who may download `get/lead`: **corrected**. PC members also get 200, not only chairs. An author gets 405. For a conflicted PC member, conflicted papers are left out.
- `GET /{p}/lead` "users without a PC role get 403 (author, external reviewer)": **corrected**. The author gets 403, a user with no connection to the paper gets 404, and the external-reviewer claim was removed (not probed). Added: a **conflicted PC member** gets 403, and her `lead:` searches treat the paper as having no lead (`lead:none` matches it).
- An author's `lead:estrin` / `lead:any` (`t=a`): `[]`. **Added.**
- The lead herself cannot clear the lead (403): **confirmed, added**. A JSON body is not read (the lead stays unchanged). Not added.

## N068 · Shepherds

- A conflicted PC member cannot be shepherd: **confirmed** (403 by POST, and 403 with `valid: false` by `/assign`).
- The author's `shepherd:` searches find nothing: **confirmed and made precise**. With either `shepherd_visibility` value, `shepherd:diot` and `shepherd:any` give `[]`, `shepherd:none` gives all his papers, and `GET /{p}/shepherd` gives 403. `get/shepherd` gives 405 for the author.
- The paper's administrator may set the shepherd: **corrected** (the spec said chairs only). The administrator succeeds through `POST /{p}/shepherd` and through `/assign` on her paper, and gets 403 on other papers. Stated in N068 ("N069 adds…") and in N069.
- `get/shepherd` is open to PC members (200): **corrected**.
- Without `shepherd`: nothing changes. **Added.** `clearshepherd` with a non-matching email does nothing, and clear rows have no `name`: **corrected**, as for N067. `pid: "all"` works: **added**.
- `shepherd:NAME` "contains": **corrected** to the N067 rule (`shepherd:dio` gives nothing).
- A conflicted PC member gets 403 on `GET /{p}/shepherd`. **Added.**

## N069 · Submission administrators

- The administrator sees `paper.contacts`: **confirmed** (also `authors`, and `pc_conflicts`). On another blind paper, both are absent.
- A member without a PC role cannot be administrator: **confirmed** (van, and the author: 403 by POST and by `/assign`). A conflicted member: **confirmed** 403.
- The administrator reads every review "whatever the visibility settings": **confirmed**. She sees complete, draft and empty reviews, also under `review_visibility_pc: never`.
- The administrator sets lead and shepherd: **confirmed** (POST and `/assign`, including `clearlead`). She cannot set or clear the administrator: **confirmed** 403, by POST and by `/assign`.
- `/assign` mixing rows for her paper and another paper: the whole request gives 403 and nothing changes. **Added.**
- Without `manager`: nothing changes. `clearadministrator` row: `{"pid", "action": "administrator", "email": "none"}`, no `name`; nothing to clear gives no row. **Corrected** ("Rows also carry a name").
- `GET /{p}/manager`: a conflicted PC member gets 403 and an unrelated user gets 404. **Added.** `GET /papers?t=alladmin` gives `[1]` for the administrator; Huitema's `t=alladmin` gives all papers. **Confirmed.**

## N070 · Automatic lead/shepherd assignment (probed on new data)

- `max_load` counts only this run: **removed / "not specified"**. Runs disagree. With Varghese already lead of paper 3 and `q=1-2`, `max_load=1` assigned nothing (`incomplete_pids [1,2]`). The same data with `q=all` gave him paper 2 as well (2 leads in total). Kept: no member gets more than `max_load` papers in the run. New finding: `max_load=0` (and `-1`) does not limit (stated for 0).
- Papers that already have a shepherd keep it: **confirmed**. Such papers appear in neither `assignment_pids` nor `incomplete_pids` (added).
- Conflicted members are never chosen: **confirmed**. A member with a complete review who was later marked conflicted was not chosen, and the paper landed in `incomplete_pids`.
- `count` unused: **confirmed** (5 and 0 give the same result; the job warns on field `count`).
- `score` optional: **confirmed** (runs without it, though `GET /autoassigners` marks it required; added). `score=OveMer` and `score=RevExp` are accepted.
- `method`/`balance`/`max_load_tag`: **confirmed** accepted (`method` default/random/stupid, `balance` all/new, `max_load_tag=heavy`). Bad values give 400 with `status: failed` and field `method` / `balance`; so do `max_load=abc` (field `max_load`) and `allow_incomplete=maybe` (field `allow_incomplete`). **Added.**
- `dry_run`: **confirmed** (`dry_run: true`, the same `assignment_pids`/`incomplete_pids`, nothing changed).
- `assignment_pids`: **confirmed** (increasing). It is left out when nothing was assigned (added). The `output` CSV header is `pid,action,email,name` (added).
- Eligibility, **corrected**: a self-started complete review makes a member eligible. With `allow_incomplete`, a self-started **draft** also makes her eligible (the spec said "assigned" reviews only).
- Which member is chosen when several are eligible: kept unspecified.

## N071 · Conflict search and visibility

- "Nothing found" extended to `conflict:>=N` and to `conflict_visibility: "no"`: **confirmed for other members' conflicts, corrected overall**. A PC member always sees her **own** conflicts. Estrin's `conflict:estrin` and `conflict:any` give [1, 2] under the default and under `no`, while her `conflict:>=3` gives `[]` (only her own conflict counts). Crowcroft's `conflict:none` matches every paper. Under `no` on open papers, Crowcroft's positive searches give `[]`. Rewritten as "searches count only the conflicts the caller may see".
- Authors (`t=a`) see their own papers' conflicts in these searches, and an author's `conflict:me` gives all his papers. **Added.**
- `reconflict:` without visible reviewers: **confirmed** (`[]`, with a "No visible reviewers" warning for an author or a conflicted PC member). Added: `reconflict:` also follows conflict visibility. Varghese's `reconflict:3` gives `[]` on blind papers or under `no`, and `[1]` under `yes` or on open papers. The reviewer himself always finds his own conflict.
- `conflict:NAME` "contains": **corrected** to the word rule (`conflict:estri` gives nothing).
- A bare number (`conflict:1`, `conflict:2` give [1] for the chair, with no PC member conflicted 1 or 2 times there) stays "not specified".
- Under `no`, the author and chairs still see `pc_conflicts`: **confirmed**.

## N072 · Conflicted PC members' access

- Under `no-pdf`, the paper is still searchable and listed: **confirmed** (`q=all`, `ti:Alpha` and `Alpha` find it; `GET /papers` lists [1, 2]).
- Under `no`: `GET /document` and `GET /documentlist` give 403 (no field), and `ti:`/`Alpha` drop the paper: **confirmed**.
- Chairs unaffected: **confirmed** with a conflicted chair (Huitema). Under every value he sees the paper, its document, its document list and search results. Added a sentence.
- Default `yes`: the conflicted member reads the document (200) and finds the paper. A non-conflicted PC member is unaffected under every value. **Confirmed.**

## Tests recommended for dropping

None. Every test's answer is either determined by the specs or asserted as an invariant that holds whichever eligible member is chosen. The N070 tests compare only determined outcomes: there is a single eligible member per paper, or the test is an invariant.

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch08`: items checked 1102, **missing 0**.
- `python3 HotCrp/specs/check_leak.py batch08`: 6 specs, **hits 0**.
- Word counts: N067 1199, N068 ≈1000, N069 ≈990, N070 1021, N071 878, N072 ≈760.
