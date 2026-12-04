# Audit of the batch 1 specifications (N001–N010)

Method: every test in `tests2/batch01/evidence/Nxxx.md` (set-up, request, recorded answer, control) was read against the spec plus `SHARED.md` and the base specs. Every claim not backed by the evidence, `tests2/batch01/NOTES.md` or the public API docs was probed on the reference (users-only state after a reset, reference lock held). Probe scripts were kept outside the repo.

**Result in one line:** no recorded answer contradicts its spec (0 disagreements in all ten specs). The probes led to 37 changes ("Corrected" below):
- 30 corrected or added from probe results;
- 7 removed, narrowed or marked "not specified":
  - N001 group tail;
  - N006 "other fields";
  - N007 created-withdrawn `status` and `placeholder` wording;
  - N008 "governs";
  - N009 other name forms;
  - N010 "every effect".

All other probed claims were confirmed.

## N001 Settings dry runs
- Disagreements with recorded answers: none.
- Confirmed:
  - `#identity` holds `conference_name` and `conference_abbreviation`; `#deadline` holds `submission_open`, `submission_done` and `review_open`; `review_self_assign` and `sf` are in neither group;
  - `change_list` is sorted: four keys sent out of order came back alphabetical;
  - two invalid values give one message each (`submission_open`, `submission_done`);
  - after a dry run the stored value is unchanged;
  - `POST` answers carry `settings`;
  - `exclude` works on `POST`;
  - an unknown key gives a status-1 warning naming that key;
  - PC members and users without a role get 403 for `GET` and for a dry-run `POST`;
  - an unchanged value gives `change_list: []`.
- Corrected: `#deadline` said "and deadline settings added by later features". Probe: `submission_grace` is not in `#deadline`. The vague tail was cut. Added: a `#` name that is not a group (`#deadlines`) matches nothing.

## N002 Deadlines, grace, freeze
- Disagreements: none.
- Confirmed:
  - grace extends an explicit registration deadline. With registration in 2020 and 10000 days of grace, an author created a paper; with 1 day of grace, the same request was refused (field `status:submitted`);
  - chairs are exempt. A chair created papers after the registration deadline and after `submission_done`, edited and submitted a draft after `submission_done`, and edited and unsubmitted a frozen paper;
  - with `submission_open: false`, creating is refused (field `status:submitted`).
- Corrected:
  - `submission_grace` is **absent** from `settings` while no grace is set (initially, or after `0`). Probe: the filtered read gave `settings: {}`;
  - the refusal examples showed `"status": 2`. The observed status is 3, so the status was dropped from those examples;
  - the grace example now shows the `submission_done` change explicitly.

## N003 Withdraw and revive
- Disagreements: none.
- Confirmed:
  - `withdraw_reason` is optional;
  - contacts who are not authors can withdraw and revive;
  - chairs can withdraw through `POST /paper`;
  - authors find their withdrawn papers with `t=a` and in their default scope;
  - the chair's `t=s` gives `[]`;
  - a PC member's `status:withdrawn` gives `[]`.
- Corrected:
  - reviving a withdrawn **draft** gives `"draft"`, not `"submitted"`;
  - "the only change accepted is reviving". Probe: `{"withdrawn": false, "title": ...}` revives and applies the title, with `change_list` `["title","status"]`;
  - a PC member who has a draft review **can** open the withdrawn paper (200), though search still hides it;
  - added: withdrawing works after `submission_done`, but reviving after it is refused (200, `ok: false`, field `status:withdrawn`);
  - `"status": 2` was dropped from the `status:withdrawn` example (observed status 3).

## N004 Chair status changes
- Disagreements: none.
- Confirmed:
  - `reason` alias: stored as `withdraw_reason`;
  - `status:submitted` = `status:ready` and `status:draft` = `status:incomplete`, for the chair, PC members and authors;
  - `GET /assigners` lists all four actions;
  - the chair can `submit` after `submission_done`;
  - all-or-nothing: a request with one refused row applies nothing.
- Corrected:
  - authors may use **all four** actions on their own paper, not only `withdraw` (each gave `valid: true`, `assignment_count: 1` and the change). Another author got 403;
  - `revive` of a withdrawn draft gives `"draft"`;
  - `unsubmit` on a withdrawn paper is refused like `submit` (403, `valid: false`). `unsubmit` on a draft is a no-op (`assignment_count: 0`).

## N005 Contacts
- Disagreements: none.
- Confirmed:
  - name splitting: `"Mary Ann Smith"` gives `Mary Ann` / `Smith`;
  - contacts are ordered by user id: Kohler (5), Varghese (6), Katz (22), then a new account;
  - non-author contacts and chairs may change `contacts`;
  - contacts are hidden from blind PC members;
  - fixture accounts have `placeholder: false`;
  - a contact sees the paper in `GET /papers` and in their default and `t=a` searches;
  - removing the last contact gives 403.
- Corrected:
  - "an author's `contact` assignment does nothing". Probe: authors' `contact` and `clearcontact` on their own paper are applied (`assignment_count: 1`, list changed);
  - the self-removal refusal applies to any contact who is the caller, not only authors (observed for Katz as a non-author contact);
  - "a placeholder author later named as a contact becomes a real account". Probe: they stay `placeholder: true` and are not listed in `paper.contacts`;
  - a chair-created paper whose only author is a placeholder has `contacts: []`.

## N006 Edit safeguards
- Disagreements: none.
- Confirmed:
  - `dry_run=1` and `true`;
  - `if_error` withholds the save on a field error (`dry_run: true`, `change_list` without the bad field) and saves a clean edit;
  - in the object-vs-query precedence, the object key wins in both directions;
  - a timestamp equal to `modified_at` passes, one second earlier conflicts;
  - an author's `p=20` gives `ok: false`, `valid: false`, no field;
  - JSON `pid` without `p` creates the chosen number;
  - the `change_list` order is fixed (`title`, `abstract`, `authors`, `contacts`, `status`) whatever order the keys are sent in.
- Corrected:
  - numbering: after deleting the highest paper (2), the next new paper got **2**. The rule is now "highest **existing** number + 1";
  - `if_warning`: an edit with any warning (here a missed-conflict warning) is not saved (`dry_run: true`). Added, with "`valid` stays `true`";
  - the `p`/`pid` mismatch now states `valid: false` and no `pid` in the answer;
  - "then any other fields" in the `change_list` order is now "not specified". Added: adding an author also lists `contacts`.

## N007 Bulk import
- Disagreements: none.
- Confirmed:
  - overall `ok`: false when every object is invalid (two invalid objects), true with at least one valid (N007-03);
  - the form-2 order is ascending (`q=3 1` gives 1, 3);
  - `q` plus `pid` gives 400;
  - `status_list[].conflict` is `true` on a guarded import;
  - `pid: 20` creates paper 20, and the next new paper is 21;
  - paper numbers as search terms work in `/search` and `/papers`, for the chair and PC members;
  - `disable_users` works on `POST /paper`, and also disables new contact accounts;
  - authors and PC members get 403.
- Corrected:
  - "an empty or missing title makes the object invalid". Probe: the invalidity comes from missing **authors** (field `authors`). A missing or empty title still creates the paper, with an error on `title`. A missing abstract is accepted;
  - the string `pid` format error is on field `pid`;
  - "`status` listed for a paper created withdrawn" was untested and removed;
  - `contacts` is listed when an author is an existing user;
  - the speculative wording of `placeholder` was removed.

## N008 Anonymity
- Disagreements: none.
- Confirmed:
  - plain-word author search follows visibility under all four modes;
  - `au:` works under `blind_until_review` after the member's review;
  - `GET /papers` follows the same rule;
  - the chair can set `nonblind`;
  - `conflict_visibility` exists with initial value `if_authors_visible`.
- Corrected:
  - `paper.nonblind` is omitted under `open`, `blind` and `blind_until_review`;
  - under those modes, sending `nonblind` is ignored with a warning on `options`;
  - **contacts become visible** to a PC member who may see the authors. The spec had said other hidden fields stay hidden;
  - "conflict_visibility governs this" was an inference. It now says only which value is covered.

## N009 Collaborators
- Disagreements: none.
- Confirmed:
  - collaborators sent while the field is off give a warning on `options`;
  - contacts see collaborators and match `co:`;
  - PC members see collaborators under `open`;
  - each member is suggested once, in uid order;
  - PC members get 403 on `/potentialconflicts`.
- Corrected:
  - matching is wider than "full name". `M. Baker`, `Baker, Mary`, `mary  baker` and `Mary Baker (MIT)` match; `Baker`, `Francis` and `Mary Bakerson` do not. The confirmed forms are listed, and the rest is "not specified" (for example, the bare line `Stanford University` also matched Mary Baker; this is left unspecified);
  - `co:` matches whole words, including affiliation words and quoted phrases. Part of a word (`co:lisk`) does not match;
  - "stored exactly as sent": spaces at the start and end of lines are trimmed, with a warning on `collaborators`.

## N010 Conflict types
- Disagreements: none.
- Confirmed:
  - with types off, `institutional`, `personal`, `other` and `advisor` are shown by name, and `collaborator` is shown as `true`;
  - `advisee` is stored as `advisor` (from authors and from chairs);
  - `clearconflict` and `conflict_type: "none"` remove a pinned conflict;
  - with `sf_pc_conflicts` off, `/potentialconflicts` still suggests (Van Jacobson's paper still suggests Floyd);
  - with `sf_pc_conflicts` off, a chair can still add conflicts (`POST /assign`, and `pc_conflicts` on `POST /paper`, shown as `"administrative"`).
- Corrected:
  - with types **on**, a new `true` conflict shows as `"collaborator"`. The display follows the current setting, also for chair-typed conflicts (a chair's `collaborator` shows as `true` while types are off);
  - an author's `"pinned"` acts like `true`: it keeps an existing type, or makes a plain conflict;
  - an author's `pc_conflicts` replaces **all unpinned** conflicts, including a chair's `administrative` and typed ones. `{}` left only the pinned one. The F06 base spec states the opposite; this is reported here, and F06 was not edited;
  - authors may use `conflict` and `clearconflict` on their own paper. These act as declarations: no type, or `pinned`, gives `true`, and `clearconflict` on a pinned conflict is a no-op;
  - "every effect of the conflict ends" was narrowed to the tested effect (may review).

## Final checks
- `check_coverage2.py batch01`: 1255 items checked, **0 missing**.
- `check_leak.py batch01`: 10 specs plus this file, **0 hits**.
- Spec lengths: 945–1196 words (all under 1200).

## For the maintainers (outside the batch-1 specs)
- `NOTES.md` (N005) says an author's `contact` assignment is silently ignored. The probe showed that it is applied.
- F06 says chair-recorded conflicts are not replaced by an author's `pc_conflicts`. The probe showed that only pinned conflicts survive.
