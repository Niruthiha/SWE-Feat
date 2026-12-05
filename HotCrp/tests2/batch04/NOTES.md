# Batch 4 (N031–N040): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chairs = Jane Chair (id 1) and Christian Huitema (id 2);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3), Jon Crowcroft (8);
- author without a PC role = Eddie Kohler (5).

Papers are numbered 1, 2, … in creation order.

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name or search keyword.
- **Paired check:** for a test linked through a set-up step (here usually `POST /settings` with the feature's setting), runner2 runs the test again without that step. The answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) | Pending |
|---|---|---|---|---|
| N031 | 7 | 0 | 0 / 0 / 7 | 5 (`~~` tags) |
| N032 | 9 | 0 | 0 / 0 / 9 | – |
| N033 | 9 | 0 | 7 / 1 / 1 | – |
| N034 | 8 | 1 | 2 / 0 / 7 | – |
| N035 | 9 | 0 | 3 / 0 / 6 | – |
| N036 | 9 | 0 | 8 / 0 / 1 | – |
| N037 | 8 | 0 | 2 / 2 / 4 | – |
| N038 | 8 | 0 | 0 / 0 / 8 | – |
| N039 | 9 | 0 | 5 / 0 / 4 | 2 (non-empty vote reports) |
| N040 | 9 | 0 | 3 / 0 / 6 | – |
| **Total** | **85** | **1** | **30 / 3 / 53** | **7** |

The only invariant test is N034-08 (`random` order). Its assertions: exactly 4 ids, all of 1–4, and no repeats.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N031 | `in`: `tag_readonly`; `out`: `readonly_tagmap` |
| N032 | `in`: `tag_hidden`, `tag_visibility_conflict`; `out`: `tags_conflicted` |
| N033 | `in`: `tagassignment`, `reset_tags`; `out`: `papers[].tags`. `POST /assigntags` was already N033's |
| N034 | actions `nexttag`, `seqnexttag` (on `/assign`) and `tag/add_order`, `tag/define_order` (on `/searchaction`); `in`: `gapless`, `random` |
| N035 | actions `copytag`, `movetag`, `cleartag`, `checktag`; `in`: `new_tag`, `tag_value` |
| N036 | `in`: `anno`; `out`: `tag`, `editable`, `anno[].tag`, `anno[].tagval`, `anno[].legend`, `anno[].blank`, `groups[].tagval`, `groups[].legend`. `GET`/`POST /taganno` were already N036's |
| N037 | `in`: `tag_style`; `out`: `color_classes`; keyword `style:` |
| N038 | `in`: `tag_vote_allotment` |
| N039 | `in`: `tag_vote_approval`; `out`: `vote_report`. `GET /{p}/votereport` was already N039's |
| N040 | action `tag/calculate_rank`; `in`: `tag_rank`, `source_tag`, `rank_method` |

- No earlier key, action or keyword was registered again. `tag` stays F11's, `dry_run` N001's, `sort` N027's.
- `groups[].pos` is N027's; `message_list[].status` is N021's; `assignments[]…` are N029's.
- **`tag_value`:** it is also a parameter of F11's `tag` action, but nobody had registered it. It is registered here because `copytag` and `checktag` are the first actions tested with it.
- `tag_anno` (a `copytag`/`movetag` parameter) is not registered and not tested. Annotations belong to N036, which comes after N035.

## Cross-cutting surprises

- **PC members may use `POST /assign` for tag actions.** `nexttag`, `cleartag` and `copytag` sent by a PC member answered `valid: true`. F11's spec says only chairs may call `/assign`; its 403 example uses a review action. The N034/N035 specs must say which actions a PC member may use.
- **Assignment answers write a tag with value 0 without `#0`:** `{"action": "tag", "tag": "cool2"}`, but `"cool#2"` for value 2. A cleared tag appears as `{"action": "cleartag", "tag": "hot"}`.
- **A `#tag` search lists papers by tag value, not by number:**
  - increasing for ordinary tags: `#cool` → `[2, 1]` when paper 2 has value 0 and paper 1 has value 2;
  - decreasing for vote tags: `#vote` → `[2, 1]` for totals 7 and 5.

  This is F08/N023 behaviour; N035-01 records it.
- **Tag values written by order and rank actions have arbitrary gaps that change from one reset to the next.** This applies to `nexttag`, `tag/add_order` and `tag/define_order` without `gapless`, and to `tag/calculate_rank` with `schulze`, `irv` or `civsrp`:
  - `nexttag` on 3, 1, 2 gave `agenda#3, #4, #5` in one run and `#2, #3, #5` in another;
  - only the order is stable.

  So the tests check orders with `order:` searches, and compare exact values only for `gapless`, `seqnexttag`, and the `range` method.

## N031 Chair-only and read-only tags

- **Chair-only tags (`~~name`)** (pending; recorded under the proposed rule):
  - reported as `~~secret#0`, **without** an owner number;
  - seen by every chair, including a chair who did not add the tag;
  - a PC member does not get them in `GET /{p}/tags` or `/alltags`;
  - a PC member's `add_tags=~~mine` → 200, `ok: false`, one message without `field`;
  - a PC member's `#~~secret` search → `ids: []` plus a warning (`status` 1); chairs → `[1]`.
- **`tag_readonly`:**
  - **default `"accept pcpaper reject"`;**
  - **setting it replaces the whole list.** After `tag_readonly: "hot ro*"`, `accept` was no longer read-only, and setting `""` lets a PC member add `accept` (N031-06);
  - wildcards work (`ro*` covers `robust`).
- **A PC member changing a read-only tag:**
  - adding it, removing it (`remove_tags`), or changing its value → 200, `ok: false`, one message without `field`. Nothing changes;
  - replacing the whole list (`tags=foo`) succeeds, but **keeps** the read-only tag: `["foo#0", "hot#0"]`;
  - `tag/add` and `tag/remove` search actions on it → 403, `valid: false`;
  - `/assigntags` → `ok: false`;
  - a PC member's `/taganno` for the tag reads `editable: false`, and `POST` → 403 with field `tag` (N036-08).
- Chairs are unaffected.
- **`readonly_tagmap` in `/alltags`** (`{"hot": true}`):
  - present for a **PC member**, and lists only read-only tags that appear on some paper they can see;
  - absent when no such tag exists;
  - **absent for a chair** for `tag_readonly` tags, but **present for a chair** for a vote tag (`{"vote": true}`, see N038).
- **Not testable as recorded:** "the chair can still change a read-only tag". The answer is the same with or without the setting, so the paired check drops it. Seen in probes.

## N032 Hidden tags and tags on conflicted papers

- **`tag_hidden`** (a tag list, wildcards allowed). For a PC member, a hidden tag is absent from:
  - `GET /{p}/tags` and `paper.tags`;
  - `/alltags`;
  - search: `#hid` → `ids: []` plus a warning (`status` 1).

  A PC member cannot add it (`ok: false`).
- **Not even the paper's assigned primary reviewer sees a hidden tag.**
- **Chairs (both) still see hidden tags.** This cannot be tested as recorded, because the chair's answer is the same without the setting.
- **Conflicted PC members.** By default (`tag_visibility_conflict: false`):
  - `GET /{p}/tags` → **200, `ok: false`, `tags: []`** (no `message_list` entries);
  - `#cft` → `[]`;
  - `/alltags` leaves out tags that occur only on conflicted papers.

  With `tag_visibility_conflict: true` they get `ok: true` with the tags, find the paper by `#cft`, and `/alltags` includes `cft`. In both cases:
  - **they still cannot change the tags:** `ok: false`, "You have a conflict";
  - hidden tags stay hidden from them.
- **`tags_conflicted`:**
  - seen only for a **conflicted chair** with the setting off: `ok: false`, `tags` = the full list, `tags_conflicted: []`;
  - with the setting on: `ok: true` and **no** `tags_conflicted` (recorded in N032-09; the `[]` form appears only in that test's paired run).
  - It was never seen non-empty.

## N033 Bulk tagging

- **`POST /assigntags`** takes the form field `tagassignment`. The answer is `{ok, papers: [{pid, tags, tags_edit_text, tags_view_html, color_classes}]}`:
  - it lists only papers whose tags changed, in paper-number order;
  - an empty stream → `ok: true`, `papers: []`.
- **Stream syntax:**
  - numbers and tags are separated by spaces or commas;
  - `tag#4` sets a value;
  - **`tag#clear` and `-tag` both remove**;
  - `~priv` is the caller's private tag (`4~priv#0` for Estrin).
- **Errors** → 200, `ok: false`, one message without `field`, for:
  - a paper that does not exist;
  - a draft named by a PC member (also reported as "does not exist");
  - a read-only tag for a PC member;
  - an author;
  - an invalid tag (`bad!tag`).

  **Not checked:** that nothing else is applied when one item fails.
- **Search refresh:** `search` / `q` sent with `/assigntags` added no search result to the answer.
- **`POST /paper` (JSON):**
  - `tags` (replace), `add_tags` and `remove_tags` take arrays (a string also works for `tags`);
  - **`reset_tags: true`** removes all tags before `add_tags` (N033-09);
  - `tags: "-all"` clears all tags.

  Surprises:
  - `tags` (replace) **kept the chair's own private tag**; `reset_tags` removed it;
  - an author's tag change is ignored with a warning (`status` 1, field `tags`);
  - a PC member who is not a contact gets `ok: false`.

  Only `reset_tags` is linked. `tags`/`add_tags`/`remove_tags` are F08's keys, so tests of them would not be linked to N033.
- The catalogue example matches: `discuss#0` and `reject#0` on paper 2.

## N034 Ordered tags

- **`nexttag` / `seqnexttag`** (on `/assign`, with `pid`, `action`, `tag`) are reported as `{"action": "tag", "tag": "agenda#N"}`.
- **`nexttag`:**
  - the values increase in the order of the rows;
  - a later request continues after the largest existing value (`[3, 1]`, then 2 → order `[3, 1, 2]`);
  - **the gaps are arbitrary** (see above).
- **`seqnexttag`** gives the largest existing value + 1, + 2, … With `seq#10` on paper 4, papers 1 and 2 get `seq#11` and `seq#12`.
- **`tag/add_order` / `tag/define_order`** follow the **search's order**:
  - by default by paper number, so `q=4 2 1` still orders 1, 2, 4;
  - `sort=-id` and `THEN` parts change the order.
- **`gapless=1`** gives 1, 2, 3, ….
- **`tag/define_order`:**
  - clears the tag from papers outside the search (`cleartag` rows);
  - may leave a paper's existing value alone if it already fits;
  - rows are listed by paper number.
- **`random=1`** gives a different order on each run (hence the invariant test).
- `dry_run=1` reports the rows without changing anything.
- A PC member can order their private tag (`4~mine#N`) and can use `nexttag`.
- The catalogue example matches (`order:agenda` → `[3, 1]`).

## N035 Copy, rename and clear tags

- Rows take `pid` (a number or `"all"`), `action`, `tag`, and `new_tag` (`copytag`/`movetag`).
- **`copytag`:**
  - keeps the old tag and copies its value;
  - **`tag_value` is not a number here:** it is one of `old`, `new`, `min`, `max`, `sum` (a number → 403, `valid: false`). The default overwrote an existing value of the new tag with the old tag's value;
  - `sum` adds the two (2 + 5 → `b#7`); `max` left `b#7` unchanged.
- **`movetag`** = `cleartag` + `tag` rows. Values are kept. Moving onto an existing tag name merges; untouched papers keep their own values (`warm#7`).
  - Moving a tag nobody has → `valid: true` with 0 assignments.
  - (`assigners.json` lists `movetag`'s parameters with type `bool`, an oddity of the public list.)
- **`cleartag`** removes the tag from the named paper.
- **`checktag`** changes nothing. It passes (`valid: true`, `assignments: []`) when the paper's tag has value `tag_value`:
  - without `tag_value` it passed for `z#0`, and failed for `warm#2` and for a missing tag;
  - `tag_value: "none"` passed for a missing tag; `"any"` → error.
  - **Failure → 403, `valid: false`,** with two messages, one of them with `field: "checktag"`. The whole request is refused. **Not checked:** that the earlier rows are not applied.
- **PC members:**
  - `cleartag` works;
  - `copytag` onto the read-only `accept` → **403, `valid: false`** (N035-08);
  - copying their own private tag to a shared tag works (`shared#0`).
- The catalogue example matches (`movetag hot → warm`: `/alltags` lists `warm`, not `hot`).

## N036 Tag annotations

- **`GET /taganno?tag=agenda`** → `{tag, editable, anno: []}`.
  - Without `tag` → 400 (the message has no `field`).
  - An author → 403 with field `tag`.
- **`POST /taganno` needs form fields.** `anno` is **JSON text** inside a form field.
  - A JSON request body → 400, field `anno`.
  - `anno` that is not JSON → 400, field `anno`.
  - A single object is accepted in place of an array.
- **Annotation objects:** `{annoid, tag, tagval, legend}`.
  - An annotation without a legend has **`blank: true` and no `legend`**.
  - A missing `tagval` → 0.
  - The answer lists annotations by `tagval` (ties in creation order).
- **Annotation ids:**
  - new ids `n1`, `n2`, … become **integers 1, 2, 3, … per tag, in creation order** (another tag's first annotation was also 1);
  - N036-05 sends ids 1 and 2 to rename and delete. **The spec must state this numbering rule**; the ids themselves are never compared;
  - `{"annoid": 2, "delete": true}` deletes; giving only `legend` changes only the legend.
- **Who may edit:**
  - **PC members may edit the annotations of ordinary tags** (`editable: true`; a PC member's new annotation was saved);
  - for a read-only tag a PC member reads `editable: false` and `POST` → 403, field `tag`;
  - a private tag's annotations are reported with the owner number (`"tag": "4~mine"`).
- **Search groups:**
  - `order:agenda` and `#agenda` searches return `groups: [{pos, annoid, tag, tagval, legend}]`;
  - **`rorder:agenda` returns no groups**;
  - with a number range (`order:agenda 2-3`) both groups had `pos: 0`.
- Session fields (`session_title`, `time`, `location`, `session_chair`) were not tried.
- The catalogue example matches (`groups[0].legend` = `Morning`).

## N037 Tag colors

- **`color_classes`** is one space-separated string, for example `"tag-red tagbg"`:
  - `"tag-red tag-bold tagbg"` for two styles;
  - `"tag-red tag-rgb-ff3ac6 tagbg"` with an extended style;
  - `""` without styles.

  `tagbg` was always last. The order of the other classes is not alphabetical; with red, bold and blue the string was `"tag-red tag-bold tag-blue tagbg"`. The spec must state the order or the tests must be read as recording one.
- **A tag named after a style is styled by default:** a tag `red` → `tag-red tagbg` with no setting. N037-06 shows `style:red` finding it.
- **`tag_style` is a list of objects `{id, style, tags}` merged by `id`:**
  - entries a request does not mention are kept;
  - an entry without `id` is matched by `style`;
  - `tags` accepts wildcards;
  - **a private tag → `valid: false`, field `tag_style/1/tags`**; an unknown style → field `tag_style/1/style` (200, `ok: false`).
  - `GET /settings` also has a separate `badge` list.
- **Keyword not in the catalogue: `style:red`** finds papers whose tags imply that style. `color:red` is not a keyword (it found nothing).
- PC members get the same `color_classes`.
- The catalogue example matches (`color_classes` names red).

## N038 Allotment voting

- **`tag_vote_allotment: "vote#10"`.** A name without `#N` gets allotment 1 (the setting reads back `"v2#1 vote#10"`). `change_list` names `tag_vote_allotment` twice.
- **How votes are stored and shown:**
  - each member votes with `~vote#N`, reported to them as `4~vote#3`;
  - the public total `vote#5` is seen by PC members and chairs;
  - **chairs do not see members' votes.**
- **Changing votes:**
  - `~vote` (value 0) means no vote; `~vote#-1` and `remove_tags=~vote` withdraw it;
  - **setting `vote#4` directly is silently ignored** (`ok: true`, total unchanged), also for a chair.
- **A vote beyond the allotment** → 200, `ok: false`, with messages of status 2 and −5 (no `field`). Nothing changes.
- **Remaining-votes messages:**
  - `POST /{p}/tags` and **`GET /{p}/tags`** carry `message_list` with a status −4 message ("N votes remaining"). This is so for every PC member and chair once a vote tag exists, even non-voters ("10 votes remaining");
  - `GET /{p}/tagmessages` gives the same (N038-05: `[-4]`);
  - **when the allotment is fully used, there is no message** (`message_list: []`);
  - the count is only in the wording, so it is not compared.
- **`/alltags`:**
  - PC member: `["~vote", "vote"]` with `readonly_tagmap: {"vote": true}`;
  - chair: `["vote"]` with the same `readonly_tagmap`.
- **Search:** `order:vote` gives increasing totals, `rorder:vote` decreasing; `#vote` lists by decreasing total; `#~vote` finds one's own votes.
- The catalogue example matches (`vote#5`).

## N039 Approval voting and vote reports

- **`tag_vote_approval: "approve"`.** Every PC member who adds `~approve` counts once, **whatever the value, including 0**: `~approve#5` counts 1, and `4~approve#0` is a vote. This differs from allotment votes, where value 0 is no vote.
  - The total is `approve#N`.
  - Setting `approve#5` directly is ignored.
  - There are no tag messages.
  - A conflicted PC member cannot approve (`ok: false`).
- **`GET /{p}/votereport?tag=`** → `{ok, vote_report}`:
  - `vote_report` is HTML listing the voters' names (with `(N)` for allotment votes); the reader's own name gets an extra class;
  - **`""`** when there are no votes, or (for a chair) when the tag is not a voting tag.
- **Errors:**
  - a PC member asking about a non-voting private tag → **403**;
  - an author → 403;
  - **a conflicted PC member → 403** (another PC member → 200);
  - no `tag` → 400, field `tag`.
- **Pending:** the non-empty report (names, counts) needs a substring assertion; see `pending/PROPOSAL.md`.
- The catalogue example matches (`approve#2`; non-empty report in pending).

## N040 Ranking tags

- **`tag_rank: "rank"`:**
  - makes the global `rank` tag **read-only for PC members** (`ok: false`; `readonly_tagmap: {"rank": true}`);
  - members rank with `~rank#1`, `#2`, ….
- **`tag/calculate_rank`** (`POST /searchaction`, with `tag`, optional `source_tag`, `rank_method`, `gapless`):
  - **chair only:** a PC member gets 404 "Action not found";
  - the answer has the same form as other tag actions;
  - with `source_tag=rank` it reads the members' `~rank` tags;
  - **with `tag=rank` and no `source_tag` it also uses `~rank`** (N040-09).
- **Papers nobody ranked get value 999** and come last (`range`: 99). A `source_tag` nobody uses gives every paper 999.
- **Values:**
  - `gapless=1` → `1, 2, 2, 999`: **ties share a value** (papers 2 and 3);
  - without `gapless`, the values have arbitrary gaps that differ between sessions, **even with `tag_rank` set** (run 1 vs run 2 of N040-01);
  - `range` gave `35, 66, 52, 99` in every run.
- **Orders on the test data:** `schulze` (default) `[1, 2, 3, 4]`; `irv` `[1, 3, 2, 4]`; `range` `[1, 3, 2, 4]`; `civsrp` ties 2 and 3; **`randomwalk` `[1, 4, 3, 2]`**, which puts the unranked paper second. That order was stable over three runs.
- The catalogue example matches.

## Left out (summary)

- **Pending, needing a runner2 rule (`pending/PROPOSAL.md`):**
  - `~~` chair-only tags (5 tests);
  - non-empty vote reports (2 tests).
- **Dropped by design (the paired check cannot see them):**
  - the chair still sees hidden tags and changes read-only tags;
  - a conflicted PC member still cannot change tags with `tag_visibility_conflict` on.
- **Not linked:** `POST /paper` with `tags`/`add_tags`/`remove_tags`/`-all` (F08's keys).
- **Not tested:**
  - `tag_anno`;
  - annotation session fields;
  - `checkedittags`;
  - the `search` parameter of tag operations;
  - settings outside these catalogue rows (`tag_pc_open`, `tag_admin_open`, `tag_emoji`, `automatic_tag`).
