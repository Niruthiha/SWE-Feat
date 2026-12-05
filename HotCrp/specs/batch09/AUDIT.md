# Batch 9 audit (N073–N080)

This is an independent audit. Each spec was checked against the recorded answers (`tests2/batch09/evidence/`) and then probed on the reference. Every probe started from a fresh users-only state, with the reference lock held. Probe scripts were kept outside the repo.

## Reconciliation with the recorded answers

All 70 tests were checked against the specs, read with SHARED.md, the F* base specs and batches 1–8. **No recorded answer disagreed with its spec, and none was left unexplained.** One sentence came close: N073's new rule that a row changing nothing gets no entry. N073-07 shows a `cleardecision` row on a paper with no decision still getting an entry (`"none"`), and the spec now says so explicitly. All other fixes below correct sentences that no test checks.

## N073 · Decisions

- Positive IDs for accept-class types, negative for the others: **confirmed** (added types got `2`, `-2`, `-3`).
- "A decision name, matched exactly": **corrected**. Letter case is ignored, and the start of any word of a name is enough (`accepted`, `Acc`, `REJECTED`, `desk`, `pap`, `paper`). Text from inside a word (`cept`) gives 403 "No decisions match". Ambiguous prefixes: left unspecified.
- **New: `desk_reject` decisions are visible to everyone who may view the paper**, whatever the visibility settings. With the defaults, the author, a PC member, a conflicted PC member and a conflicted chair all read `-2`, `paper.decision` "Desk reject" and status `desk_reject`. `maybe` and accept/reject decisions stay hidden (0). Added to N073, N074 and N075.
- The paper's administrator may set and see the decision: **confirmed**. Her `GET` gives `editable: true`, and `paper.decision`/status are shown to her. Setting it on another paper gives 403. Added: `/assign` decision rows work for her on her paper, and so does `decide` on a search containing only her papers. If the search includes another paper, the whole request is refused (403, `valid: false`).
- Setting errors: **confirmed**, and the position is the entry's place in the list (`decision/2/category` for the second entry). An empty name gives **two** messages on `decision/N/name`.
- Order of the list: **confirmed**, and extended: `Accepted, Short paper, Rejected, Desk reject, Discuss more` (non-accept types are listed after `Rejected` in the order added).
- Deleting a type: **confirmed and specified**. `{"id": 2, "delete": true}` works (200). The paper that carried it reads `0`, has no `paper.decision`, and its status is `submitted`.
- `paper.decision` absent when the paper has no decision (as seen by the chair): **confirmed** (status `submitted`).
- Who may call `GET /{p}/decision`: **corrected/added**. The author and a PC member read `0`. A user with no link to the paper (Van, Katz) gets **404**, and so does his `POST`. A chair who is not a sysadmin sets and reads it normally (`editable: true`).
- `decide` chair-only, accepting `p`: **corrected**. `p` works (`p=2 3`, `p=3`). A PC member or author gets **404** ("Action not found"), not 403. The administrator may use it (see above).
- New, observed: in `/assign` rows an ID (`"-1"`) is **not** accepted (403). A `decision` row that gives a paper the decision it already has produces no entry, and the same holds for `decide`. An unknown name in `decide` gives 403 with `valid: false`.
- A PC member's `/assign` decision row: 403 with `valid: false` (**confirmed**, `valid` added).
- The redundant "Added types" example was removed to keep the length down (its content is in the settings section).

## N074 · Decision search

- `dec:NAME` "contains": **corrected** to the word-start rule. `dec:pap`, `dec:more` and `dec:discuss` match. `dec:cept` and `dec:hort` match nothing, with a warning ("Decision not found", no `field`), and so does an unknown name. Observed: `dec:rej` and `dec:reject` match `Rejected` but not `Desk reject`.
- Quoted names `dec:"Discuss more"`: **confirmed** (case also ignored). `dec:Accepted` (and `dec:accepted`): **confirmed**.
- `t=acc` for non-chairs: **confirmed**. Empty with the defaults, for a PC member, the author and an unrelated user. Lists the accepted paper once decisions are visible to them (`decision_visibility_reviewer: yes` for the PC member, `decision_visibility_author: yes` for the author).
- Keyword and scope in `/searchaction`: **confirmed** (`decide` with `q=dec:no`, and with `q=&t=acc`).
- Added: `dec:maybe` matches `maybe`-category decisions (observed). The author's `dec:no` finds desk-rejected papers (see N073).

## N075 · Decision visibility

- Conditions judged on the paper's real state: **confirmed** (N075-03, `dec:yes`). Reworded to drop "as a chair would see it", which was not probed.
- An unknown `decision_visibility_reviewer` value is refused with that field: **confirmed** (200, `ok: false`, `valid: false`). Defaults `no` / `""` / `no`: **confirmed**.
- Reviewer setting for external reviewers: **specified from probes**. An external reviewer who has submitted his review sees the decision under `yes`, under `unconflicted`, and when it is visible to authors. Before submitting, he reads `0`, even under `yes` or authors `yes`.
- Added: `condition` with an empty condition showed the author the decision (as under `yes`). An invalid condition (`dec:bogus OR`) is saved with warnings on `decision_visibility_author_condition` and `decision_visibility_author`. A decision visible to authors is visible to conflicted PC members and conflicted chairs too (the chair still gets no `editable`). `yes` reaches a PC member conflicted with the paper: **confirmed**.

## N076 · Authors see their reviews

- `ordinal` in views other than the author's: **confirmed**. The chair's list carries `ordinal` on complete reviews and none on drafts, and the reviewer's own `r=A` read shows `ordinal`.
- 404 for an ordinal the author cannot see: **corrected**. `r=B` (only `A` exists) and `r=Z` give 404. While reviews are **not visible** to her, `r=A` gives **403** ("Authors can't currently view reviews"), not 404.
- Warning for an invalid condition: **confirmed and completed**. Saved (`ok: true`), with warnings on `review_visibility_author_condition` **and** `review_visibility_author`.
- Also confirmed: absence of `reviewer`, `reviewer_email`, `rtype`, `editable` and `user_rating` from the author's view. Before visibility, her `ovemer:3` gives `[]` and `GET /reviews` gives `reviews: []`.

## N077 · Review anonymity

- `blind: true` on anonymous reviews for every viewer: **confirmed**. Under `blind`, the chair, a PC reviewer and the external reviewer all see `blind: true` together with every `reviewer_email`. Under `open`, nobody sees a `blind` key.
- The author gets `reviewer` with `reviewer_email`: **confirmed** (under `open`, list and `r=B`).
- "How `review_blind` changes what PC members and external reviewers see is not specified": **replaced by observations**. The reviewers (each after submitting) saw every `reviewer_email` under `blind` and `open` alike.
- New: reviews saved under `blind` (one with `blind: false`, others without the key) stayed `blind: true` for the author after a switch to `optional`.

## N078 · Review field visibility and conditions

- Unknown-keyword condition: **confirmed** (200, `ok: true`, warnings on `rf/N/condition/condition` and `.../presence`). Added: the condition is saved as written, and it then matched no paper, so the field vanished for every caller. An empty condition is reported as `all`.
- The own review shows all fields, including `admin` ones: **confirmed** (Estrin sees her `PapSum`/`ComPC` set to `admin`, in the list and by `r=A`). The chair sees `admin` fields: **confirmed**.
- A condition hides a field from every caller: **confirmed** (chair, the review's own author, the other reviewer, the paper's author).
- A new field's default `visibility` is `re`: **confirmed** (condition `all`).
- The visibility table rows `audec` (PC and external reviewer: yes) and `admin` (PC and external reviewer: no): **confirmed** by probe.

## N079 · Revealing authors of accepted papers

- The "on" behaviour: **confirmed**. Estrin sees paper 1's `authors`, `contacts` and `pc_conflicts`, and `au:kohler`, the plain word `kohler` and `conflict:any` find `[1]`. Paper 2 (rejected) stays blind. `decision_visibility_reviewer: yes` alone reveals nothing.
- The `pc_conflicts` example format: **corrected**. A conflict entered by the chair through `/assign` shows as `"administrative"`, not `true` (F06).
- `condition` form: **confirmed** (`#y`: hidden until paper 1 is tagged `y`, then revealed).
- `GET /papers` follows the rule: **confirmed** (only paper 1's entry carries `authors`).
- Modes other than `blind`: **confirmed** under `blind_until_review` (no review by the member) and `optional` (no `nonblind`). On reveals, off hides.
- "External reviewers are not affected": **wrong, corrected**. Van, after submitting his review, saw paper 1's authors (`au:kohler` gives `[1]`) with the setting on, and not with it off. On a paper where his review was not submitted, he saw neither the decision nor the authors.
- A non-boolean `1` is also refused (field `accepted_author_visibility`). Not added.

## N080 · Final versions

- The ignored-upload answer: **confirmed** (200, `ok: true`, `change_list: []`, a warning on `options`, no `paper.final`). Observed for a decision hidden from the author, a rejected paper, a paper with no decision, and `final_open` off.
- A chair's upload after the hard deadline: **confirmed** (`ok: true`, `change_list: ["final"]`). A chair's upload without `final_open` is ignored: **confirmed**.
- `-has:final` gives `[2, 3]`: **confirmed**. `dt=-1`: **confirmed** (raw content). `final_done` before `final_soft` is accepted: **confirmed**. An invalid `final_soft` gives field `final_soft`: **confirmed**. Added: field `final_done` for `final_done`, and `final_grace` for an invalid `final_grace`.
- `get/final` without a final version: **corrected**. 400 with `ok: false` and no field happens only when the paper cannot have one (`final_open` off, or a rejected paper). For an accepted paper with `final_open` on and nothing uploaded, the answer is **200, `ok: true`**, with messages without `field` ("Nothing to download").
- PC 403 on `GET /document` and an empty `has:final` before the deadline: **confirmed**. Added: after `submission_done` passes, the PC member reads the final version and her `has:final` gives `[1]`.
- Hard deadline = `final_done` + `final_grace`: **confirmed** (N080-04/06). `final_grace` input `"2 days"` is reported as `172800` (seconds), now stated. Added: without `final_done` there is no hard deadline. Uploads were accepted with a past `final_soft` and an unset `final_done` (reported `""`), and with no dates at all. This replaces "not specified".
- `get/final` for non-chairs: **specified in part**. The author gets the raw PDF of her own paper. For PC members the answers varied (400 before the submission deadline, 405 in another state), so this is kept "not specified".
- `paper.final.timestamp`: **confirmed** (Unix seconds, also in the chair's `GET /{p}/paper`).
- Contacts can upload: **confirmed** (a contact added by `/assign` gets `ok: true` and `change_list: ["final"]`). Added: a non-author PC member's upload is refused (200, `ok: false`, `valid: false`, an error without field, `change_list: []`).

## Tests recommended for dropping

None. Every recorded answer follows from its spec, and none copies an arbitrary result: IDs of added decision types, timestamps and display text are not compared. Coverage gap, not a defect: N079 has no recorded "on" case, because the default is on and a test that turns it on cannot be linked. The spec states the on behaviour from probes.

## Earlier specs

No earlier spec (batches 1–8, F*) was found wrong by these probes. The `desk_reject` visibility exception and the external-reviewer cases are new behaviour. They are stated in N073/N075/N079, whose specs introduce decisions.

## Length

N073 (~1350 words) and N080 (~1300 words) are slightly over the ~1200 target, because of the added error rows and rules. The other six specs are under it.

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch09`: 1678 items checked, **missing 0**.
- `python3 HotCrp/specs/check_leak.py batch09`: 8 specs checked, **hits 0**.
