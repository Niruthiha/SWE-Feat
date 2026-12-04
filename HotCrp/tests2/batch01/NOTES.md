# Batch 1 (N001–N010): what HotCRP actually does

This file compares the reference with the catalogue rows. Everything here was observed through the API on the local reference, with no HotCRP source read.

**Users mentioned below:**
- Chair = Jane Chair.
- PC = Deborah Estrin, George Varghese, Christophe Diot.
- Authors without a PC role = Eddie Kohler, Randy Katz.
- Van Jacobson is used only where no error answer is recorded. His papers trigger a `pc_conflicts` warning, because he shares an affiliation with the PC member Sally Floyd.

## Kept tests

| Feature | Recorded | Invariant |
|---|---|---|
| N001 | 8 | 0 |
| N002 | 9 | 0 |
| N003 | 9 | 0 |
| N004 | 8 | 0 |
| N005 | 9 | 0 |
| N006 | 7 | 0 |
| N007 | 9 | 0 |
| N008 | 9 | 0 |
| N009 | 8 | 0 |
| N010 | 8 | 0 |
| **Total** | **84** | **0** |

## Registry note (after the round-2 revision)

- `POST /papers` now belongs to N007.
- `features_batch.json` registers:
  - **Actions:** N004 `withdraw`, `revive`, `submit`, `unsubmit`; N005 `contact`, `clearcontact`; N010 `clearconflict`.
  - **Keywords:** N003 `status:`; N009 `co:`.
- **Keyword prefixes are shared.** Keywords are registered by prefix, so N004's `status:ready` and `status:incomplete` are credited to N003, the first owner of `status:`. N004's spec must still describe those two values. Its status-search tests link through N004 action set-up steps (paired check).
- **Link modes of the 84 kept tests:**
  - 13 direct;
  - 19 by request keys, each with a key-paired difference;
  - 52 by set-up, each with a paired difference.
- **Keys linked only through their own presence.** Some N001 tests link only because the answer gains `dry_run: true`: "change_list names only changed settings", and "a request with one invalid value saves nothing". The latter checks "nothing saved" through a later dry run whose `change_list` still names `conference_name`.

## N001 Settings dry runs and change reports

- `POST /settings?dry_run=1` answers `dry_run: true`, `valid`, `change_list` and the would-be `settings`.
- `change_list` lists only settings whose value actually changes. It comes back sorted: `["conference_abbreviation", "conference_name"]`.
- An invalid value gives HTTP **200** with `ok: false`, `valid: false` and one message whose `field` is the setting name. `change_list` still names the valid keys that were tried (`["conference_name"]`), but **nothing** is saved.
- An unknown setting name is only a warning: `ok: true`, with a status-1 message whose `field` is that name. Not tested, because the runner compares message fields only for failures.
- `filter`/`exclude` take a search expression:
  - a setting name (`conference_name`);
  - a group (`#identity`, `#deadline`);
  - `OR` between them.
- On `POST`, `filter` silently drops keys outside the filter. Example: `filter=#deadline` with a name and a deadline gives `change_list: ["submission_done"]`.
- A PC member is refused with **403** (no field).
- **Untestable under the paired rule:** "after a dry run the stored value is unchanged". The dry-run step changes nothing, so the answer is the same without it. That behaviour is covered only indirectly, by "a request with one invalid value saves nothing".
- Dates are returned with seconds and a time zone: `"2030-01-01 00:00:00 -0500"`. They are not compared.

## N002 Registration deadline, grace period, update freeze

- **Registration deadline passed** (`submission_registration` in the past, `submission_done` in the future):
  - `POST /paper?p=new` by an author → **200**, `ok: false`, field `status:submitted`, `pid: "new"`. This is the same whether the paper is a draft or submitted.
  - An existing draft can still be edited and submitted.
  - The chair can still create papers. Not tested.
- **Grace:** `submission_grace` accepts durations such as `"1 day"` or `"10000 days"`; `GET /settings` reports it in seconds (`86400`). `"bogus"` → `ok: false`, field `submission_grace`.
  - While `submission_done` has passed but is within the grace period, authors can still edit and submit drafts, and can still register **new** papers. With no grace, all of these are refused (field `status:submitted`).
  - The tests use a fixed past deadline (2020-01-01) plus a 10000-day grace, so they stay stable until about 2047.
- **Freeze:**
  - `submission_freeze: true` means "frozen": the setting title reads "Submitters can update until the deadline", but `true` is the frozen state. An author cannot edit or unsubmit a submitted paper (200, `ok: false`, field `status:submitted`).
  - Drafts stay editable until they are submitted.
  - Chairs can still edit. Not tested.
- **Catalogue mismatch:** the catalogue's wording "edits accepted during the grace period" is right. In addition, the registration deadline defaults to `submission_done`: without grace, a new paper after `submission_done` is refused with the *registration* message.

## N003 Withdraw and revive

- **Withdrawing:**
  - Authors withdraw with `{"withdrawn": true, "withdraw_reason": "..."}`.
  - The paper then shows `status: "withdrawn"`, `withdrawn: true` and `withdraw_reason`, plus `withdrawn_at` (not compared). The `submitted` field disappears.
  - The `change_list` of the edit is `["status"]`.
  - The key `status` (`"withdrawn"`, `"submitted"`, `"draft"`) also works on `POST /paper`. It is used in the N007 tests only.
- **Who sees it:**
  - **PC members cannot open a withdrawn paper:** `GET /{p}/paper` → **403**.
  - Withdrawn papers drop out of PC searches, both `q=all` and `status:withdrawn` (the PC member gets `[]`).
  - The chair sees them in `q=all` and in `status:withdrawn`.
  - Authors still see their own withdrawn papers with `t=a`. Not tested.
- **Editing:**
  - Editing a withdrawn paper → 200, `ok: false`, field `status:withdrawn`.
  - Reviving (`withdrawn: false`) returns the paper to `submitted` and removes `withdraw_reason`.
- **Reviews:**
  - A PC member **without** a review cannot start one on a withdrawn paper (403, no field).
  - **Surprise:** a PC member who already had a draft review **can still save and submit it** after withdrawal (`review.status` becomes `complete`). The catalogue says "reviews of a withdrawn paper cannot be saved"; that holds only for new reviews.
- A user who is not a contact gets 200, `ok: false`, no field. That test was trimmed.

## N004 Chair status changes and status search

- The `withdraw` action accepts `withdraw_reason` (and `reason`, as an alias) and stores it as the paper's `withdraw_reason`. The assignment output header is `pid, action, withdraw_reason`. The tests send `withdraw_reason` once (N004-01), to show that the reason is stored.
- `submit` makes a draft submitted, and `unsubmit` makes it a draft.
- `revive` returns a withdrawn paper to `submitted`. On a paper that is not withdrawn it is a valid no-op (`assignment_count: 0`).
- `submit` on a withdrawn paper → **403**, `valid: false`, no field.
- PC members → 403. The test's control shows that the paper's author may withdraw it (`valid: true`). **Surprise:** an author (no PC role) **may** call `POST /assign` with `withdraw` on their own paper, and it works. This contradicts F11's spec, which says only chairs may call `POST /assign`.
  - Seen in probes, not tested: when the author withdraws a paper that a chair had withdrawn and revived earlier, the old reason comes back.
- **Keywords:**
  - `status:ready` = submitted, not withdrawn. Also `status:submitted`.
  - `status:incomplete` = draft, not withdrawn. Also `status:draft`.
  - `status:withdrawn`.
  - PC members can use `status:ready`.

## N005 Paper contacts and co-author accounts

- `contacts` (array of `{email}`) **replaces** the non-author contacts.
  - Contacts are returned in user-id order, with `given_name`, `family_name` and `affiliation`.
  - A non-author contact can read, edit and find the paper (`t=a`).
- An author cannot remove themselves: the edit answers **`ok: true`**, with a status-2 message on field `contacts`, and `change_list: []`. Nothing changes.
- **Catalogue mismatch:** unknown **author** emails do *not* create normal accounts. They create **placeholder** accounts: `GET /user` gives `match: false`, while `GET /account` gives `placeholder: true, disabled: false`. Unknown **contact** emails (through `contacts`, or a `contact` assignment) create real accounts (`placeholder: false`).
  - The author-placeholder behaviour is not tested in N005: no N005 key is involved, so the test cannot link. It is tested in N007 together with `disable_users`.
- **Assignments:**
  - `contact` accepts `name` (split into given and family name) for a new user. `GET /user` then matches.
  - `clearcontact` removes a non-author contact. On an **author** it is accepted but has no effect: authors remain contacts.
  - Removing the last contact → 403, `valid: false`.
  - PC member → 403.
  - An author calling `contact` gets `valid: true` but `assignment_count: 0`, so it is silently ignored. Not tested.

## N006 Submission edit safeguards

- `if_unmodified_since` can be sent as a query parameter or as a key of the paper object. `0`, or any time before the last change, gives 200 with:
  - `ok: false`, `valid: false`, `conflict: true`;
  - `change_list` = the fields it tried to change;
  - `pid`;
  - message fields `["if_unmodified_since", "status:if_unmodified_since"]`.

  A timestamp after the last change is accepted.
- **Chair-chosen numbers:**
  - The chair can create paper 7 with `p=7` (or JSON `pid`). The next `p=new` gets **8** (highest number + 1), which refines F03's numbering rule.
  - With `if_unmodified_since=0`, an existing number is not overwritten (conflict).
  - An author asking for `p=20` → `ok: false`, `valid: false`, no field.
  - A `p`/`pid` mismatch gives field `pid`. Not tested.
- **Dry-run modes:**
  - `dry_run=1` → `dry_run: true`, nothing saved.
  - `if_error` withholds the save when a field has an error. Example: an empty title gives `dry_run: true`, and `change_list` lists only the valid changes.
  - `if_warning` saves a clean edit (`dry_run` absent).
- **Surprise:** a normal edit with an error, such as an empty title, still **saves the other fields**, with `ok: true` and a status-2 message.
- **Also tested:** `DELETE /{p}/paper?if_unmodified_since=0` → 200, `ok: false`, `valid: false`, `conflict: true`, `change_list: ["delete"]`, field `if_unmodified_since`. The paper stays.
- **Cannot be linked to N006** (dropped in round 2):
  - `dry_run=if_error` / `if_warning`: `dry_run` is N001's key, and the modes are values;
  - creating paper 7 with a chosen number: `p` is neutral. That test passes without `if_unmodified_since`, so it fails the key-paired check;
  - "an author cannot choose a number": refused with or without the key;
  - "a fresh timestamp is accepted": the same answer without the key.

  The chosen-number rule is still checked indirectly. In "new papers continue from 8", the set-up creates paper 7 with `if_unmodified_since=0`, the documented way to avoid overwriting.

## N007 Bulk submission import and edit

- `POST /papers` takes an array of submission objects and answers `status_list`. That has one entry per input, each with `valid`, `change_list` and `pid` (`"new"` for a dry run or a failed creation).
- Entries are independent. An invalid entry does not stop the others, and the overall answer is `ok: true`.
- A `pid` in an object must be a **number**: the string `"1"` gives "Format error".
- `object` other than `"paper"` → `ok: false`, field `object`.
- `status` in an object can set `submitted`, `draft` or `withdrawn`.
- With `q`, a single object (without `pid`) is applied to every match.
  - A `pid` in that object → 400 ("Unexpected `pid`"). Trimmed.
  - An array with `q` is treated as an import. Not tested.
- **Authors and new accounts:**
  - New author emails become placeholder accounts.
  - With `disable_users=1` they are also disabled (`GET /account`: `disabled: true, placeholder: true`). `disable_users` works on `POST /paper` too.
- Authors and PC members → 403. No longer tested: it is a plain permission refusal.
- The tests send `object` only in the wrong-type test. Imports use the F03 keys `submitted`, plus `withdrawn` (N003); HotCRP's own `status` key works too.

## N008 Submission anonymity

- `author_visibility` takes `open`, `optional`, `blind` (the default) or `blind_until_review`. Any other value → `ok: false`, field `author_visibility`.
- `open`:
  - PC members see `authors`, and `au:` / plain-word searches match authors.
  - **PC members also see `pc_conflicts`**, because `conflict_visibility` defaults to `if_authors_visible`. This is cross-cutting with F06.
- `optional`:
  - The paper object carries `nonblind` (`false` by default), visible to authors and the PC.
  - Papers with `nonblind: true` show their authors to the PC, and `au:` finds only those.
- `blind_until_review`: authors become visible to a PC member once **that member has submitted** a review. A draft review is not enough.
- `blind`: no change from F03.

## N009 Collaborators and conflict suggestions

- With `sf_collaborators` off, a `collaborators` key is ignored. The answer is `ok: true` with a warning on field `options`, and `change_list` does not include it. That test was dropped in round 2: `change_list` is `[]` with or without the key.
- With `author_visibility: open` (N008), PC members see `collaborators`, and `co:` matches for them (tested).
- With it on:
  - `collaborators` (free text, one per line) is stored and shown to authors and the chair. It is **omitted for PC members** of a blind paper.
  - `co:` matches it for the chair and the authors, but **not** for blind PC members.
- `GET /potentialconflicts`:
  - lists a PC member whose name (and affiliation) matches a collaborator line, as `type: "potentialconflict"`;
  - `collaborators` as a query parameter previews unsaved text for an existing paper.
- **Left out:**
  - `GET /potentialconflicts?p=new&json=...` makes the reference crash with a fatal error, so the answer is not JSON.
  - `p=new` with a `collaborators` query parameter returns `[]`.

## N010 Conflict types and chair conflict control

- `sf_pc_conflict_types` defaults to `false`. With it on, an author's `pc_conflicts` values can be:
  - `"collaborator"`, `"advisor"`, `"institutional"`, `"personal"`, `"other"`;
  - `"advisee"`, which is stored as `"advisor"`;
  - `"none"`, which removes the conflict;
  - `true`, which keeps the existing type.

  `"pinned"` from an author is ignored. An unknown type → `ok: false`, field `pc_conflicts`, whether types are on or off.
- **Surprise:** with types off, `"collaborator"` is shown as `true`, but `"advisor"` is still stored and shown as `"advisor"`.
- **Chair `conflict` rows with `conflict_type`:**
  - `"advisor"` and the other types are stored as given.
  - `"pinned"` shows as `"pinned administrative"`. A pinned conflict survives the author replacing `pc_conflicts`.
  - `"none"` removes the conflict.
  - An unknown type → 403, `valid: false`.
  - Conflicts may also be recorded for non-PC users. Not tested.
- `clearconflict` removes **any** conflict, author-declared or administrative. Afterwards the PC member can review.
- `sf_pc_conflicts: false`: authors cannot set `pc_conflicts` (200, `ok: false`, field `pc_conflicts`), but chairs can still assign conflicts.
- **Catalogue mismatch:** turning `sf_pc_conflicts` off does **not** stop `GET /potentialconflicts` from suggesting conflicts.

## Untestable or left out (summary)

- N006 `dry_run=if_error` / `if_warning`, and chair-chosen paper numbers as a direct check (see N006).
- Plain permission refusals (PC member dry-running settings, authors calling `/papers`): the base app gives the same answer, so they were dropped or given a control.

- "A dry run leaves the stored settings unchanged" (N001): fails the paired rule by construction.
- Placeholder accounts for unknown authors in N005: no N005 key is involved. Tested in N007 instead.
- `p=new` previews of potential conflicts (N009): the reference crashes, or answers `[]`.
- Chair edits during freeze or after the registration deadline (N002): the paired check would show no difference.
- "Unknown conflict type refused" (N010): F06 behaviour, so the paired check shows no difference.
