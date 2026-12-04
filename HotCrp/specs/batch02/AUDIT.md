# Batch 2 spec audit (N011–N020)

An independent audit of the batch-2 specs against the recorded tests (`tests2/batch02/evidence`) and against the reference system, probed through the API only. No HotCRP source was read. Probes ran under `R.lock_reference()` after `R.reset()`. Six reset sessions were used; the probe scripts are outside the repo.

**Reading guide:**
- "Disagreements" lists places where a recorded answer did not follow from the spec, or where the spec said nothing about it.
- "Probed claims" lists each claim that had been filled in without evidence. Each is marked **confirmed**, **corrected** or **removed**, with the answer observed.

## Summary

- **Recorded answers:** all 83 follow from the specs as written before the audit. No test disagreed, and no test relied on something the specs left out.
- **Probes:** they found these claims **wrong**, and each is now corrected (smaller additions are listed per spec below):
  - N011/N016: `dt` by name;
  - N011: the PDF check;
  - N016: `documentlist` order;
  - N016: `slides` formats;
  - N017: hard limit, an edit that submits;
  - N017: hard limit, a submitted paper;
  - N018: `topic:` matching;
  - N020: `sclass` as a query parameter;
  - N020: `open`.
- **Removed** where they could not be checked cheaply: grace/freeze (N020), `authors` min/max (N017), contacts' field visibility (N015), and "nothing saved" for condition refusals (N015).

## N011 Submission documents

**Disagreements with the evidence:** none (N011-01…09 all follow).

**Probed claims:**
- **"Not a PDF": corrected.** The content decides, not `mimetype`:
  - `%PDF-` content declared `text/plain`, or sent with no `mimetype`, is accepted and stored as `application/pdf`;
  - `"hello world"` or `"PDF-1.4 …"` declared `application/pdf` is refused (200, `ok: false`, three `submission` messages).
- **A refused document saves nothing else: confirmed.** `{"title": "New title", <text doc>}` left the title unchanged.
- **`change_list` names `submission`: confirmed.** `["submission"]`. Content identical to the current document gives `[]` (added).
- **`null` ignored: confirmed** (`change_list: []`).
- **`POST /upload`: confirmed.** 501, `ok: false`, one status-2 message without `field`, for both a JSON and a form body.
- **`Content-Type: application/pdf` on `GET /document`: confirmed.**
- **`dt=submission` gives 404: corrected.** It answered 200 with the PDF, twice. `dt=Submission` and no `dt` also give the main document. The 404 row was removed.
- **`documentlist` for non-PC users:**
  - **confirmed** for a PC member before the deadline: `[]`;
  - **added:** a no-role non-author gets 403.
- **Contacts read like authors: confirmed.** Randy created a paper with only Eddie as author. Randy could read the document, its history and an old version by hash.
- **Required document gives a draft with a status-2 `submission` message: confirmed.** The setting is initially `required: "submit"`: confirmed.

## N012 Document version history

**Disagreements with the evidence:** none.

**Probed claims:**
- **Order with three or more versions: confirmed** (current first, then most recent first).
  - **Added:** re-attaching an old content does not list it twice. Four attachments of three distinct contents gave three entries.
- **Contacts' history rights: confirmed.** A non-author contact sees all versions and fetches an old one by hash.
- **The chair's `history=1` shows all versions: confirmed.**
- **The current version by hash, for a PC member: confirmed (made explicit).** 200, both before the deadline (with early visibility on) and after it. An old version gives 404 `hash` (evidence).

## N013 PC early access

**Disagreements with the evidence:** none.

**Probed claims:**
- **Both settings are reported by `GET /settings`, initially `false`: confirmed.**
- **A PC member reading a draft while the setting is off gets 403: confirmed.**
- **The same member asking for the draft's PDF gets 404: confirmed.**
- **No-role users get 404 either way: confirmed.**
- **`/papers` lists drafts with `status`, and `q=all` includes them: confirmed.**
- **Added:** with both settings on, a PC member's `documentlist` for a draft is `[]`.
- **A no-role user with `document_early_visibility` on gets 403: confirmed.**

## N014 Custom submission fields

**Disagreements with the evidence:** none.

**Probed claims:**
- **`sf` update semantics: confirmed, and made precise.** `{"id": 1, "max_value": 20}` changed only the limit. Name, type and the other fields were kept.
- **`min_value` refusal: confirmed.** 1999 with `min_value` 2000 gives `ok: false`, field `Year`.
- **`radio` refusal: confirmed.** `"Bogus"` gives `ok: false`.
- **An invalid value saves nothing: confirmed.** `{"title": "T2", "Pages": 13}` left the title unchanged. This differs from N006's field errors, and the spec now says so.
- **`checkboxes` order: confirmed.** `["AI", "Systems"]` comes back as `["Systems", "AI"]`, the order of the choices.
- **`opt:` comparisons: confirmed.** `>=`, `<`, `<=` and `=` all compare correctly.
- **Text-field keyword: confirmed.** `code_url:example` matches by substring.
- **`artifact_available:no`: confirmed** (unchecked papers).
- **`track:` matching:**
  - case-insensitive: **confirmed**;
  - **added:** a prefix matches (`track:indus`).
- **`pages:`: claim now "not specified".** It matched with a "PDFs not analyzed" warning, so it is ambiguous with a built-in keyword.
- **`/submissionfieldlibrary` for non-chairs: confirmed.** 403 for a PC member and for an author.
- **Lower-case key `pages`: confirmed.**
- **Unset `checkbox` is `false`, `checkboxes` is `[]`, others omitted: confirmed.**
- **`/papers` shows fields to the PC: confirmed.**
- **`required: "register"` is accepted and echoed: confirmed.**

## N015 Field visibility and conditions

**Disagreements with the evidence:** none.

**Probed claims:**
- **`conflict` behaves like `nonblind`: confirmed.** Hidden from the PC on a blind paper, shown under `author_visibility: "open"`. `nonblind` was also shown under `"open"`.
- **Contacts see every field: removed** (not probed). The spec now says "authors and chairs".
- **Draft reviews: confirmed.** A draft review does not reveal `review` fields (added).
- **`GET /papers` omits hidden fields: confirmed.**
- **The phrase about the `POST /paper` answer was removed.** Only authors and chairs post, and they see everything.
- **Conditions are evaluated on the same request's values: confirmed** (evidence N015-02), even with the keys in reverse order (added).
- **`has:KEYWORD`: confirmed.** It works for a text field (`has:funding`) and a checkbox, also in `/search`.
- **`edit_condition` for chairs: corrected (added).** The chair's edit was accepted before the tag: `ok: true`, `change_list: ["Locked note"]`. The field stays readable to the PC: confirmed.
- **Added:** the stored value reappears when the condition holds again.
- **"Nothing saved" for condition refusals: softened to "not saved"** (other keys not probed).

## N016 Extra document fields

**Disagreements with the evidence:** none.

**Probed claims:**
- **`slides` formats: corrected.** A PowerPoint (`.pptx` MIME type) was accepted. `text/plain` was refused with three `Slides` messages (row added).
- **`pdf` field:**
  - **added:** the content decides (PDF content declared `text/plain` is accepted);
  - three messages: confirmed.
- **A removed document field is omitted: confirmed.** The key `Slides` is absent, not `false`.
- **`documentlist` order without `dt`: corrected.** Observed: `Slides, Supplement, Supplement, Appendix, Artifact, submission`. That is the custom fields by increasing id, then the main document **last**. The spec had the main document first.
- **`dt` given as a name (`dt=Slides`) on `/document` and `/documentlist`: added.** Both are accepted, and `dt` is reported as `1`.
- **An attachments field without `file` gives 404 `doc`: confirmed.** An unknown filename also gives 404 `doc`: confirmed.
- **Attachments without `filename`: corrected.** They are accepted and listed without a filename. The spec had said "each with a file name".
- **PC before the deadline: confirmed.** `GET /document` gives 403 and `documentlist` gives `[]` (row added).
- **`Content-Type` of a text attachment is `text/plain;charset=UTF-8`: added.**

## N017 Word and count limits

**Disagreements with the evidence:** none.

**Probed claims:**
- **Word counting: confirmed.** Whitespace runs count as separators; punctuation does not split words; exactly N words is not over the limit.
- **Cut rule: confirmed.** The original whitespace is kept: `"one  two\tthree\nfour five "`.
- **`truncated` is absent from the `POST /paper` answer under a soft limit: confirmed.**
- **`overlong` and `truncated` are omitted when empty: confirmed.**
- **The abstract under a soft limit: confirmed.** It is cut on `GET`, with `truncated: {"abstract": "soft"}` and `overlong: {"abstract": true}`.
- **`hard_wordlimit` on the abstract: confirmed** (enforced, with a status-2 message on a submitted paper).
- **Hard limit in an edit that submits: corrected.** Only the over-limit field is not saved. The other keys are saved: `title` was saved, with `change_list: ["title"]`.
- **Hard limit on an already submitted paper: corrected (added).** The field is not saved, with a status-2 message; it is not cut and saved. "Ordinary edit: saved cut" now says "edit of a draft".
- **Min/max on topics: confirmed** (max in N018-08; min gives a draft with a `topics` message).
- **Min/max on `authors`: removed** (not probed).
- **Message statuses: confirmed.** Soft limit −2, hard cut −1, refusal 2.

## N018 Topics

**Disagreements with the evidence:** none.

**Probed claims:**
- **Sorting of topic names: confirmed.** Sorting ignores case, and names keep their case: `Alpha, beta, Databases, …`.
- **Topic names on papers match case-insensitively: confirmed** (`["security"]`).
- **A second `topic` setting adds and does not replace: confirmed.**
- **A paper's `topics` replaces the previous selection: confirmed.**
- **Mixed known and unknown names: confirmed.** `["Security", "Bogus"]` gives `["Security"]` and a status-1 warning on `topics`.
- **`topic:` prefix match: corrected.** It matches the start of the name or of any word in it: `topic:vis` finds "Computer Vision". `topic:etwork` finds nothing and gives a "not found" warning. `topic:any` and `topic:SECUR`: confirmed.
- **`add_topics=1` from an author: added.** It has no effect: an unknown name is dropped with a warning.
- **`min` 1: corrected.** It gives a draft with a status-2 `topics` message. The vague "required to submit" was replaced.
- **`filter=topic` returns only `topic`: confirmed.**

## N019 Author certification

**Disagreements with the evidence:** none.

**Probed claims:**
- **Emails that are not the caller's: confirmed.** A non-author's or a co-author's email alone changes nothing (`change_list: []`).
- **Entry order: confirmed.** Entries follow the author list: Randy certified first, yet Eddie, the first author, is listed first.
- **`[]` does not remove a certification: confirmed** (`change_list: []`).
- **`false` when nobody has certified: confirmed** on a new paper.
- **Chairs certifying: corrected (added).** A chair certified both authors; the entries carry `admin: true`.
- **PC members see the field on non-blind papers: confirmed** under `author_visibility: "open"`.
- **Default `visibility` is `nonblind`: confirmed** (settings echo).

## N020 Submission classes

**Disagreements with the evidence:** none.

**Probed claims:**
- **The class registration deadline: confirmed.** After it, creating a paper in the class is refused, whether submitted or a draft: `ok: false`, `pid: "new"`, `status:submitted`.
- **`sclass` with `p=new`: corrected.** The query parameter is ignored and the paper goes to the default class.
- **The default class keeps grace and freeze: removed.** The default class follows the main `submission_registration`, which does not govern class papers: confirmed (added).
- **The unknown-class warning: confirmed** (status 1, `submission_class`, default class).
- **`open: false`: corrected.** It did not stop creating and submitting in the class. Its effect is now "not specified".
- **Tags shown to the PC and chairs, not authors: confirmed.**
- **The class is shown to authors: confirmed.**
- **`sclass:` searched by a PC member and by an author: confirmed.** `#short` searched by a PC member: confirmed.

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch02`: 1277 items checked, **missing: 0**.
- `python3 HotCrp/specs/check_leak.py batch02`: 10 specs checked, **hits: 0**.
- Spec lengths range from 687 to 1198 words.
