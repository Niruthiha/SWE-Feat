# Batch 9 (N073–N080): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1, also sysadmin) and Christian Huitema (id 2, not a sysadmin);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8), J. J. Garcia-Luna-Aceves (7);
- without a PC role = Eddie Kohler (5, the author of every paper unless stated), Van Jacobson (19, external reviewer) and Randy H. Katz (22, the author of a second paper in N076-07).

Papers are numbered 1, 2, … in creation order. Submissions are blind (the default `author_visibility`).

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword, scope or autoassigner name.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.
- **Decision ID:** the number `GET /{p}/decision` answers. `0` means no decision, or one the caller may not see.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N073 | 9 | 0 | 7 / 1 / 1 |
| N074 | 9 | 0 | 9 / 0 / 0 |
| N075 | 9 | 0 | 0 / 0 / 9 |
| N076 | 9 | 0 | 0 / 1 / 8 |
| N077 | 9 | 0 | 0 / 1 / 8 |
| N078 | 9 | 0 | 0 / 1 / 8 |
| N079 | 7 | 0 | 0 / 2 / 5 |
| N080 | 9 | 0 | 2 / 4 / 3 |
| **Total** | **70** | **0** | **18 / 10 / 42** |

- 79 written, 78 kept in run 1 (N078-07 fixed: its control did not depend on the condition). 9 kept tests were then left out to keep at most 9 per feature (see ). Run 2: 70 of 70 kept. No pending tests.
- N079 has 7: with the setting on by default, only "off" cases can be linked (see N079).

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N073 | `in`: `decision` (the form key of `POST /{p}/decision`, the key of `/assign` rows and of the `decide` search action, and the `decision` setting); `out`: `decision`, `paper.decision`, `assignments[].decision`, `settings.decision[].id/name/category`; actions `decision`, `cleardecision`, `decide`. Its operations `GET/POST /{p}/decision` were already registered |
| N074 | keyword `dec:`; scopes `acc`, `accepted` |
| N075 | `in`/`out`: `decision_visibility_author`, `decision_visibility_author_condition`, `decision_visibility_reviewer` (and `settings.`) |
| N076 | `in`: `review_visibility_author`, `review_visibility_author_condition`; `out`: those two under `settings.`, `reviews[].ordinal`, `review.ordinal`, `reviews[].PapSum`, `reviews[].ComAut`, `reviews[].ComPC` |
| N077 | `in`: `review_blind`, `blind` (per-review key of `POST /review`); `out`: `settings.review_blind`, `reviews[].blind`, `review.blind` |
| N078 | `in`: the nested keys `rf[].visibility`, `rf[].condition`; `out`: `settings.rf[].id`, `settings.rf[].visibility`, `settings.rf[].condition` |
| N079 | `in`/`out`: `accepted_author_visibility` (and `settings.`) |
| N080 | `in`: `final` (paper key), `final_open`, `final_soft`, `final_done`, `final_grace`; `out`: `paper.final.hash/mimetype/size`, `settings.final_open/soft/done/grace`; action `get/final`; keyword `has:` |

- **`has:` is a general keyword** (`has:final` is the only form used here). It is registered under N080 because this is its first use; later features that use other `has:` forms will be credited to N080 for the keyword too.
- **Not registered, because earlier features own them:** `editable` (N036), `change_list` (N001), `document_history[].*` and `_raw` (N011), `paper.status`, `paper.authors[].email` (F03), `paper.pc_conflicts` (F06), `review.ComAut/ComPC/reviewer_email`, `reviews[].reviewer_email/OveMer/RevExp/status` (F13), `rf` (N051), `manager` (N069).
- **Registered but not used by a kept test:** `settings.decision[].id` and `settings.final_grace`. `decision_html` is display text and is not registered.

## Cross-cutting surprises

- **`accepted_author_visibility` is on by default** in the reference (the setting description gives no default). With it on, the PC sees the authors (and `pc_conflicts`, and `au:`/`conflict:any` matches) of a blind paper with an accept-class decision **only when that decision is visible to authors** (`decision_visibility_author` `yes`, or `condition` matching). `decision_visibility_reviewer: yes` alone does not reveal authors. Rejected papers stay blind. External reviewers did not see the authors of the accepted paper either way (probe).
- **A decision visible to authors is visible to the whole PC,** even with `decision_visibility_reviewer: no` (N075-09; also through `dec:` searches).
- **Decision visibility gates more than the decision.** The author's `paper.status` stays `submitted` and `paper.decision` is absent until the decision is visible to her. Final-version uploads are ignored until then. A review field with visibility `audec` stays hidden until then.
- **Final-version uploads that are not allowed are ignored, not refused** (`ok: true`, `change_list: []`, warning on field `options`). This happens on a rejected paper, without `final_open`, or with the decision hidden from the author. Only an upload after the hard deadline is refused: `ok: false`, `valid: false`, field `status:submitted`, `change_list: ["final"]`.
- **Display text never compared:** `decision_html` ("Accepted", "Unspecified"), `reviewer` (a name, with HTML for PC viewers), `modified_at_text`. `version`, `rid`, `modified_at`, `timestamp`, `docid`, `created_at` are not compared.

## N073 Decisions

- `GET /{p}/decision` answers `decision` (ID), `decision_html` and, for users who may change it, `editable: true`. Built-in decisions: `1` Accepted (`accept`), `-1` Rejected (`reject`). Decision types added in settings get IDs 2, 3, … (accept class) or -2, -3, … (others). These IDs are not compared.
- `POST /{p}/decision` (form `decision`): a name (matched exactly; "Bogus" → 403 "No decisions match", no field) or an ID (`"-1"`, `"0"` clears). Chairs and the paper's manager (N069) may set it (dropped test N073-09: the manager → 200, `decision: 1`, `editable: true`; on another paper → 403). Other PC members and the author → 403, no field.
- **Conflicted chair:** the POST succeeds and the decision is set, but the answer shows `decision: 0` with no `editable`, and so does the conflicted chair's own `GET`.
- `GET /{p}/paper` (chair): `paper.decision` is the decision **name**, and `paper.status` follows the category: `accept`, `reject`, `desk_reject`. `maybe` keeps the status `submitted`.
- Assignment actions `decision` (row key `decision`, a name) and `cleardecision`. A clear row is answered as `{"action": "decision", "decision": "none"}`. An unknown name → 403, `valid: false`, no field. A PC member → 403.
- Search action `decide` (`POST /searchaction`, form `decision`, `q` or `p`) answers like `/assign`.
- Setting `decision` (oblist of `id`, `name`, `category`):
  - new entries are listed accept-class first, then the others: `Accepted`, `Short paper`, `Rejected`, …;
  - re-sending `Accepted` changes nothing;
  - an unknown category → field `decision/1/category`; an empty name → `decision/1/name` (twice) (dropped test N073-12, probe);
  - deleting a decision that a paper carries leaves the paper with decision 0 (probe).

## N074 Decision search

- `dec:yes` (accept class), `dec:no` (reject and desk_reject classes), `dec:any`, `dec:none`, `dec:NAME` (case-insensitive partial match on the name, e.g. `dec:acc`, `dec:REJ`, `dec:desk`; quoted names work). `-dec:yes` negates.
- A `maybe`-class decision matches `dec:any` and its name, but neither `dec:yes` nor `dec:no`.
- The accepted collection: `t=acc` (reported back as `t=accepted`; `t=accepted` works too) lists the accept-class papers.
- `dec:` matches only decisions the searcher may see (N075). With the defaults, a PC member's and the author's `dec:` searches find nothing.

## N075 Decision visibility

| Setting | Author | PC member (not chair) |
|---|---|---|
| defaults (`no` / `no`) | 0, no `paper.decision` | 0 |
| `decision_visibility_author: yes` | sees every decision of her papers | sees them too |
| `decision_visibility_author: condition` + condition | sees the decisions of papers matching the condition (`dec:yes`, `#x` tested) | sees those too |
| `decision_visibility_reviewer: yes` | 0 | sees all, even on papers she is conflicted with and does not review |
| `decision_visibility_reviewer: unconflicted` | 0 | sees decisions of papers she is not conflicted with |

- An unknown value → field with the setting's name (dropped test N075-11). `decision_visibility_author: condition` without a condition was accepted (probe).

## N076 Authors see their reviews

- `review_visibility_author: yes`: the author's `GET /reviews?p=N` lists the **complete** reviews only (drafts and unsubmitted reviews are left out). Each carries `ordinal`, `status`, `blind` (N077), and the fields authors may see. `ComPC` (visibility `re`) is absent. There is no `reviewer`/`reviewer_email` under the default `review_blind`, and no `rtype`, `editable` or `user_rating`.
- `GET /{p}/review?r=A` works for the author, by ordinal. An ordinal she cannot see → 404.
- **Ordinals** (`A`, `B`, …) follow the order in which reviews were *completed*, not assigned. The list is ordered by ordinal.
- `condition` with `review_visibility_author_condition` (a search, e.g. `dec:yes`). An invalid search in the condition is accepted, with a warning (field `review_visibility_author_condition`).
- Once reviews are visible, the author's score searches match (`ovemer:3` with `t=a`).
- The author of paper 1 reading paper 2 (someone else's) → 404, no field.

## N077 Review anonymity

| `review_blind` | per-review `blind` sent with `POST /review` | the author sees |
|---|---|---|
| `blind` (default) | ignored (`false` still blind) | `blind: true`, no identity |
| `open` | ignored (`true` still named) | no `blind` key, `reviewer` + `reviewer_email` |
| `optional` | `true` → anonymous; `false` **or absent** → named | per review |

- The chair's list also drops the `blind` key under `open`. How `review_blind` affects what PC members see of reviewer identity was not probed.
- Unknown value → field `review_blind`.

## N078 Review field visibility and conditions

Default form: `s01` Overall merit, `s02` Reviewer expertise, `t01` Paper summary, `t02` Comments for authors (all `au`), `t03` Comments for PC (`re`); conditions `all`.

| Visibility | Author | External reviewer (after own review) | PC member (other reviewer) | Chair |
|---|---|---|---|---|
| `au` | yes | yes | yes | yes |
| `audec` | only once the decision is visible to her | yes | yes | yes |
| `re` | no | yes | yes | yes |
| `pconly` | no | no | yes | yes |
| `admin` | no | no | no | yes |

- A reviewer still sees the hidden fields of her **own** review (Estrin saw her `admin` field; probe).
- Fields hidden from the viewer are *absent* from the review object. Visible fields that are empty are `null`.
- `condition` (a search): on papers that do not match, the field is left out of the form. A review there is complete without it (a required field included), and the field is absent from the answers.
- Unknown visibility → field `rf/1/visibility`. An unknown keyword in a condition is accepted with warnings (fields `rf/1/condition/condition`, `rf/1/condition/presence`).

## N079 Revealing authors of accepted papers

- See "Cross-cutting surprises". With `accepted_author_visibility: false`, the accepted blind paper's `authors`, `contacts` and `pc_conflicts` are hidden from PC members again, and their `au:` and `conflict:any` searches skip it.
- A non-boolean value → "Boolean required", field `accepted_author_visibility`.
- **Untestable as a recorded "on" case:** because the default is on, a test that turns it on is never linked (the paired run gives the same answer). The catalogue's own check (on: paper 1's authors shown, paper 2's not) holds on the reference (probe), with `decision_visibility_author: yes`.

## N080 Final versions

- The paper JSON key `final` (a document like `submission`) is accepted from the author only when `final_open` is on, the paper has an accept-class decision visible to her, and the hard deadline (`final_done` plus `final_grace`) has not passed. The answer then carries `change_list: ["final"]` and `paper.final` (`mimetype`, `hash`, `size`, `timestamp`).
- `final_soft` past but `final_done` in the future → accepted. Both past but a grace period long enough → accepted. Both past without grace → refused (field `status:submitted`).
- **A chair may upload after the hard deadline** (dropped test N080-07, kept in run 1). Without `final_open` the chair's upload is ignored too (probe).
- `final_done` earlier than `final_soft` was accepted by settings (probe). An invalid date → field `final_soft` (dropped test N080-12).
- `has:final` finds papers with a final version; `-has:final` the others (dropped test N080-03). A PC member's `has:final` found nothing before the submission deadline, and `GET /document` → 403 for her (document access before the deadline, N013).
- `GET /document?dt=final` (or `dt=-1`) returns the final version. `GET /documentlist` lists it with `dt: "final"`.
- Search action `get/final`: for one paper, the PDF itself. For several, a ZIP archive, which embeds file times and is not compared. For a paper without one → 400 ("The Final version field is not present"), no field.
- `final_edit_message` (default text) was not tested (display text).

## Untestable or not tested

- `accepted_author_visibility` turned on (default), see N079.
- An ignored final-version upload, checked on the upload answer itself (see surprises; tested through `has:final`).
- The PC's unchanged view of `au`/`pconly` fields on its own (tested with a second field changed in the same step).
- Display text: `decision_html`, `reviewer`, `final_edit_message`; the ZIP output of `get/final` for several papers.
- IDs of decision types created through settings.

## Regression check

-  after the final run: **68 of 68** reproduced. batch01–08 were not run.
