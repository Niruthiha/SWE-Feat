# Batch 2 (N011–N020): what HotCRP actually does

This file compares the reference with the catalogue rows. Everything here was observed through the API on the local reference, with no HotCRP source read.

**Users mentioned below:**
- Chair = Jane Chair.
- PC = Deborah Estrin, George Varghese.
- Authors without a PC role = Eddie Kohler, Randy Katz.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N011 | 9 | 0 | 6 / 2 / 1 |
| N012 | 7 | 0 | 0 / 7 / 0 |
| N013 | 7 | 0 | 0 / 0 / 7 |
| N014 | 9 | 0 | 4 / 3 / 2 |
| N015 | 9 | 0 | 1 / 4 / 4 |
| N016 | 9 | 0 | 0 / 4 / 5 |
| N017 | 8 | 0 | 0 / 6 / 2 |
| N018 | 9 | 0 | 3 / 2 / 4 |
| N019 | 7 | 0 | 0 / 1 / 6 |
| N020 | 9 | 0 | 3 / 3 / 3 |
| **Total** | **83** | **0** | **17 / 32 / 34** |

## Registry notes (`features_batch.json`)

- **N011** owns the request keys `submission` (the paper's main document) and `dt`. It also owns the response field `_raw`.
  - `GET /document` answers the document bytes, not JSON. The runner records the body of a non-JSON answer as `_raw`.
  - **The N011 spec must state that a successful `GET /document` answers the raw document** (with its MIME type as `Content-Type`). This breaks SHARED.md's "every answer is a JSON object", so SHARED.md or N011 needs that exception.
- **Custom-field features name their fields' keys.** N014–N019 register the field names their tests use (`Pages`, `Funding`, `Summary`, `Certification`, …) as request keys and as `paper.<Name>` response fields. That is because the reference uses the field **name** as the key in paper objects. The specs must state that rule: a custom field appears in the paper object under its name, and is set by sending that name.
  - The runner cannot see keys nested inside `sf` entries. So the links prove that the field's value was set, not that the property under test was set. The recorded answers check the property.
- **Search keywords:**
  - N014: `track:`, `areas:` (a field's name used as a keyword), and `opt:`;
  - N015: `funding:`;
  - N018: `topic:`;
  - N020: `sclass:`.

  `track:`, `areas:` and `funding:` are test-specific instances of the rule "a custom field's name, lower-cased with `_` for spaces, is a search keyword".
- **Shared key `submission`.** The `submission` setting (submission classes, N020) has the same name as N011's document key. It is credited to N011, so N020's class set-up steps link nothing. N020 links through `sclass` / `submission_class` and `sclass:`.
- **No batch-1 key, action or keyword was re-registered.** The pilot (68/68) and batch 1 (84/84) results are unchanged with this fragment.

## N011 Submission documents

- **`POST /upload` → 501** ("Upload API not available on this site"). The catalogue's "upload tokens" cannot be tested on this reference.
  - Documents are sent inline in the paper object: `"submission": {"content": "...", "mimetype": "application/pdf"}`.
  - The answer's paper object then has `submission: {mimetype, hash, size, timestamp}`. `hash` is `sha2-` plus the SHA-256 of the content.
  - **Left out:** the ZIP and multipart upload forms. The runner sends text bodies only.
- **`GET /document?p=P&dt=0`** returns the bytes.
  - `dt=submission` did not find the document (404, field `doc`).
  - `GET /documentlist?p=P` → `document_history: [{docid, dt: "submission", hash, mimetype, size, created_at, attached_at, active: true, link}]`. `docid`, the times and `link` are not compared (ids and URLs).
- **Who can read the document:**
  - **Before the submission deadline, a PC member gets 403** for a submitted paper's PDF, unless `document_early_visibility` (N013) is on. After the deadline the PC member can read it.
  - A no-role user who is not an author gets 403 ("does not exist, or you're not allowed").
  - A PC member's `documentlist` is `[]` while documents are hidden (not tested in N011; used in N013).
- **A non-PDF for the submission field** → 200, `ok: false`, `valid: false`, `change_list: []`, three messages on field `submission`.
- **Removing:** `"submission": false` removes the document, and `GET /document` then gives 404 with field `doc`. **`"submission": null` is ignored** (`change_list: []`).
- **Required document:**
  - The users-only state *requires* a submission PDF. This is why every `open_submissions()` step reports `sf_pdf_submission` as changed when it sets `required: "no"`.
  - With `required: "submit"`, a paper without a PDF is still created, but as a **draft**: `ok: true`, with a status-2 message on `submission`. **Catalogue mismatch:** "cannot be submitted" here means "is saved as a draft", not "refused".
- `GET /document` with `doc=<name>` was not tested. Names embed the site's database name (`hotcrp_testdb-paper1.pdf`), which a rebuild cannot be expected to reproduce.

## N012 Document version history

- **`history=1`** lists every version, current first. Older versions have no `active` key.
  - A **removed** document stays in the history, without `active`.
  - Without `history`, `documentlist` shows only current documents.
- **`hash=`** retrieves a version:
  - the author can retrieve any version, with or without `dt`;
  - the chair can too;
  - **a PC member who can read the current PDF gets 404 with field `hash`** for an old version. The documentation says "only administrators and authors". With `history=1`, a PC member sees only the current version.
  - An unknown hash → 404, field `hash`.
- **Left out:** retrieval by `docid`. A docid is an internal id of a created object, and the runner cannot save one element of the `document_history` list.

## N013 PC early access to drafts and documents

- `draft_submission_early_visibility: true`:
  - a PC member can open a draft (`GET /{p}/paper` 200, `status: "draft"`). Without it the answer is 403 ("is a draft").
  - Drafts appear in the PC member's `q=all` search and `/papers` list. Their search type becomes `active` instead of `s`.
  - Authors stay hidden on a blind paper.
- A no-role user still cannot open another author's draft (404).
- `document_early_visibility: true`: a PC member can read a **submitted** paper's PDF before the deadline, and `documentlist` shows it.
- **Even with both settings on, a PC member cannot read a draft's PDF** (403). The setting's title says "completed submission PDFs". Without draft visibility, the same request is a 404 ("is a draft"), so the paired check differs.
- Seen in probes, not tested: `status:draft` searched by a PC member with only the default search type answers `[]` with a warning that the search is limited to completed submissions.

## N014 Custom submission fields

- Fields are created with `sf: [{id: <number>, name, type, …}]`.
  - `GET /settings` echoes them with defaults: `required: "no"`, `visibility: "all"`, `display: "rest"`, `condition: true`. `min_value: "none"` when unset.
  - **Paper objects use the field name as the key** (`"Pages": 10`, `"Code URL": "..."`), and errors name the field the same way (`field: "Pages"`). Lower-case `pages` / `artifact_available` are accepted on input too (seen in probes).
  - A new paper shows unset checkbox fields as `false` and checkboxes fields as `[]`. Other unset fields are absent.
- **Types:**
  - `numeric` with `max_value` 12: 13 → `ok: false`, field `Pages`;
  - `realnumber` with `precision` 1: 3.14159 is stored as 3.1; `"abc"` → `ok: false`, field `Score`;
  - `dropdown` and `radio` take the choice's name; an unknown name → `ok: false`;
  - `checkboxes` takes a list of names;
  - `text` and `mtext` take strings.
- **Search:**
  - a field's keyword is its name, lower-cased with `_` for spaces: `track:industry`, `areas:theory`, `artifact_available:yes`;
  - `opt:pages>5` compares numbers;
  - `pages:10` matched nothing, so numeric fields need `opt:` or a comparison. Not tested.
- `GET /submissionfieldlibrary` (chair) → `samples[]` with a `type` and HTML. Only `type` is compared. An author gets 403 (not tested: a plain permission refusal).

## N015 Submission field visibility and conditions

- **`condition`** (a search expression, here `has:has_artifact`):
  - while it fails, setting the field → `ok: false`, field `Artifact link` ("You aren't allowed to edit");
  - once it holds, the field is saved and shown;
  - when it stops holding, the field **disappears** from the paper object, and the stored value is not shown.
- **`visibility`:**
  - `review`: hidden from a PC member until that member has submitted a review;
  - `admin`: shown only to chairs and the paper's authors;
  - `nonblind`: hidden from the PC on a blind paper.

  Authors always see their own fields.
- A field search by a PC member who cannot see the field matches nothing (`funding:NSF` → `[]`; the chair gets `[1]`).
- **`edit_condition`** (`#editable`):
  - before the chair adds the tag, the author's edit → `ok: false`, field `Locked note`;
  - afterwards it is accepted.
- **Catalogue mismatch:** an absent field is reported on edit as "not allowed to edit" (`ok: false`), not ignored.

## N016 Extra document fields

- Field types `slides`, `pdf`, `document` and `attachments` hold documents under the field's name.
  - `pdf` refuses non-PDF content (`ok: false`, three messages on the field). `slides` accepted a PDF (other formats not probed). `document` accepts any type and keeps `filename`.
  - `attachments` takes a **list**. Sending a new list **replaces** the previous files.
  - `false` removes a field's document.
- **`GET /document`:**
  - `GET /document?p=P&dt=<field id>` returns a single-document field;
  - for an attachments field it needs `file=<filename>`. Without `file` → 404, field `doc`. Not tested: that test could not be linked;
  - an unknown filename → 404, field `doc`.
- **`GET /documentlist`:**
  - with `dt=<id>` → `dt: <id>` (a number) and one entry per file, with `filename`;
  - without `dt`, each entry's `dt` is the **field name** (`"Slides"`, `"Supplement"`), while the main document's is `"submission"`.
- PC access follows the same rules as the main document (403 before the deadline). Seen in probes, not tested.

## N017 Word and count limits

- **Soft limit (`wordlimit`):**
  - the full text is saved (`ok: true`, status −2 message) and the paper object gets `overlong: {"Summary": true}`;
  - `GET /{p}/paper` by default **cuts the text at the limit** (`"one two three four five "`, with a trailing space) and adds `truncated: {"Summary": "soft"}`;
  - `word_limit=hard` returns the full text, without `truncated`.
- **Hard limit (`hard_wordlimit`):**
  - **Catalogue mismatch:** an ordinary edit is not refused. It is **saved cut at the hard limit**, with `ok: true`, a status −1 message and `truncated: {"Motivation": "hard"}`;
  - an edit that also submits the paper is refused: status-2 message, `ok: true`, `change_list: []`. The paper stays a draft and the field unsaved.
- The abstract takes `wordlimit` through its `sf` entry (`{id: "abstract", wordlimit: 3}`). It then behaves like a soft-limited field.
- **Checkboxes:**
  - `max` 2: three choices are not saved (status-2 message, `ok: true`, `change_list: []`);
  - `min` 1 makes the field **required at submission**: `GET /settings` shows `required: "submit"`, and a paper without a choice is saved as a draft.
- **Left out:**
  - authors `min`/`max`: the request key `authors` belongs to F03, so no N017 link exists;
  - a "refused with a warning" test for soft limits: message fields are compared only for failures.

## N018 Topics

- The `topic` setting takes a list of names. `GET /settings` returns `topic: [{id, name}]` **sorted by name**. Ids are not compared.
  - Sending `[{id, name}]` renames a topic (the papers follow), and does not delete the others. Not tested, because it relies on assigned ids.
- **`topics` on a paper:**
  - takes a list of names, or an object `{name: true}`;
  - is returned sorted by name, and is visible to PC members;
  - **an unknown name gives a warning (status 1) and empties the selection** (`change_list: ["topics"]`, `topics: []`).
- **Search:** `topic:` matches a prefix of a topic name (`topic:secur`). `topic:any` and `topic:none` work. PC members can search by topic.
- **`max`:** `sf` entry `{id: "topics", max: 1}` (reported as setting `topic_max`). A second topic is not saved (status-2 message, `ok: true`).
- **`add_topics=1`** (chair, on `POST /paper`) adds unknown topic names to the list.

## N019 Author certification fields

- An `author_certification` field defaults to `visibility: "nonblind"`, so the PC does not see it on a blind paper.
- **Values:**
  - the value sent is a list of emails;
  - **each author can certify only themselves**: other emails in the list are ignored;
  - the paper object shows `{"complete": <all authors certified>, "entries": [{"email", "at"}]}`, or `false` when nobody has certified;
  - a non-list value (`true`) → `ok: false`, field `Certification`.
- **`max_submissions` 1:**
  - certifying a second paper is not saved (status-2 message "has reached the certification limit", `ok: true`, `change_list: []`). **Catalogue mismatch:** it is not `ok: false`;
  - **withdrawing** the certified paper frees the slot, and the withdrawn paper then shows `Certification: false`.
- Seen in probes, not tested: sending `[]` did not remove an existing certification (`change_list: []`).

## N020 Submission classes

- The `submission` setting is a list of classes: `{id, tag, label, open, registration, done, resubmission}`.
- **Classes on new papers:**
  - authors choose a class **only when creating** a paper, with `sclass` or `submission_class`;
  - the class's own deadlines apply. After its `done`, a new paper in the class is refused (`ok: false`, field `status:submitted`, `pid: "new"`), while the default class stays open;
  - existing papers in the class can no longer be edited by their authors (`ok: false`, field `status:submitted`).
- **Changing a class:**
  - an author's later `sclass` change is **ignored with a warning** ("can't edit this submission's tags");
  - the chair can change it. `change_list` reports `tags`, and `unnamed` returns the paper to the default class.
- **The paper object:**
  - has `submission_class: "short"`, and none for the default class;
  - the class is the tag `short#0`, visible to the chair in `tags`;
  - PC members see `submission_class` in `/papers`.
- **Search:** `sclass:short` and `sclass:unnamed` (the chair and the PC); `#short` also works.
- An unknown class name gives a warning (status 1, field `submission_class`), and the paper is created in the default class. Not tested: the answer is the same without the key, so it cannot be linked.

## Left out (summary)

- `POST /upload` (501 on this reference); ZIP and multipart uploads.
- Retrieval by `docid` (an internal id); document names with `doc=`.
- Refusals that answer `ok: true` with only a message: checkbox/topic `max` and `max_submissions` are tested indirectly, through a second paper and a control. Soft-limit warnings and an unknown submission class are not tested.
- Authors `min`/`max` (no N017 key), topic renaming by id, and `GET /document` on an attachments field without `file`.
