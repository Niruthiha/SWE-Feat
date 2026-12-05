# Batch 4 spec audit (N031–N040)

An independent audit of the batch-4 specs against the recorded tests (`tests2/batch04/evidence`) and against the reference system, probed through the API only. No HotCRP source was read. Probes ran under `R.lock_reference()` after `R.reset()`, in 14 reset sessions. The probe scripts are outside the repo.

**Reading guide:**
- "Disagreements" lists places where a recorded answer did not follow from the spec, or where the spec said nothing about it.
- "Probed claims" lists each claim filled in without evidence, marked **confirmed**, **corrected** or **removed**, with the answer observed.
- "Data set A/B/C" are the ranking data used for N040 (see the N040 section).

## Summary

- **Recorded answers:** 83 of the 86 tests follow from the audited specs. Three N040 tests compare exact results that no longer have a rule behind them: **N040-03, N040-04, N040-05** (recommended for dropping, see the end).
- **Corrected after probing (the old text was wrong):**
  - N032: `tags_conflicted` is not "omitted whenever the setting is on". It is present whenever the conflicted chair's view differs from the full list, which includes the case where the setting is on and the paper has a hidden tag.
  - N033: `POST /paper`'s `tags` key **does not replace** the tag list. It lists changes (`name` adds, `-name` removes, `-all` clears).
  - N035: `movetag` gives no `tag` row when the value does not change.
  - N036: a JSON body for `POST /taganno` is refused with no `field` (the request lacks `tag`), not with field `anno`. Groups get a leading extra entry when the first paper's value is below the first annotation.
  - N037: private tags named after a style **are** styled. `grey` and `violet` are aliases. `tag_style` is stored as one entry per style, with the style name as its `id`. The order of one tag's several classes holds only for entries sent in one request.
  - N038: private tags sort **before all** shared tags. They do not sort as their plain name, so F08's sort rule is corrected. In a `POST /{p}/tags` answer the −4 message appears only for voting tags the request changed.
  - N040: the `range` formula fails on new data. `irv` does not give 999 to unranked papers. Gapless `schulze` values are 1 + the number of papers ahead (`1, 1, 3`), not 1, 2, 3.
- **Removed:** N040's table of recorded `irv` / `civsrp` / `randomwalk` / `range` orders, and the exact `range` formula. Also N037's claim that only ordinary tags are styled (it was wrong).
- **Final checks:** `check_coverage2.py batch04`: 1566 items, 0 missing. `check_leak.py batch04`: 0 hits.

## N031 Chair-only and read-only tags

**Disagreements:** none (N031-01…07 follow).

**Probed claims:**
- **`tag_readonly` applies only to shared tags: confirmed.** With `tag_readonly: "Hot"`, a PC member's `~hot` is accepted (`4~hot#0`). `HOT` is refused, so names are compared ignoring case. A mixed `add_tags=foo hot` is refused as a whole (`foo` is not added).
- **PC re-value / remove of a read-only tag: confirmed** (200, `ok: false`, no `tags`). **Replace keeps it: confirmed** (`tags=foo` → `["foo#0", "Hot#2"]`).
- **`readonly_tagmap`: confirmed.** It is absent when no read-only tag is on any paper, absent for chairs, and its keys are lower case (`{"hot": true}` for `Hot`).
- **Search actions: confirmed and extended.** A PC member's `tag/remove`, `tag/define`, and `tag/add` with `dry_run=1` on a read-only tag → 403, `valid: false` (added).
- **F11 tag assignment by a PC member onto a read-only tag: confirmed** (403, `valid: false`, no `field`). **Added:** PC members may send `tag` rows for ordinary tags (`plain` → 200) and for their own private tags (`4~own`). They may not send `cleartag` on a read-only tag (403).
- **`~~` chair-only rules (from unadopted pending tests): confirmed.** Every chair sees `~~secret#0` (both chairs). A PC member sees nothing in tags, `paper.tags` or `/alltags`. Their `add_tags=~~mine` → `ok: false` with no `field`. Their `#~~secret` → `ids: []` plus a status-1 warning; chairs get [1]. **Added:** `~~` tags come first in lists, and a PC member's replace keeps them.

## N032 Hidden tags and tags on conflicted papers

**Disagreements:** none (N032-01…09 follow).

**Probed claims:**
- **Wildcards and case in `tag_hidden`: confirmed** (`hid*` hides `HidX` and `hidx`).
- **Hidden from assigned reviewers: confirmed** (a primary reviewer gets `[]` and a warning for `#hidx`).
- **PC member replacing the list keeps hidden tags: confirmed** (`tags=newone` → the chair sees `["HidX#0", "newone#0"]`).
- **Conflicted PC member, setting off: confirmed.** `GET /{p}/tags` → `ok: false`, `tags: []`, `message_list: []`. `#cft` → []. `/alltags` leaves the tag out. A change is refused with "You have a conflict" and no `field`.
- **Conflicted chair, setting off: confirmed** (`ok: false`, full `tags`, `tags_conflicted: []`).
- **`tags_conflicted` omitted when the setting is on: corrected.** With a hidden tag on the paper, the chair gets `tags: ["cft#0", "hidy#0", "other#0"]` and `tags_conflicted: ["cft#0", "other#0"]`. Rule now: present only when it differs from `tags`.
- **Added:** a conflicted chair cannot change the paper's tags (setting off: `ok: false`). With the setting on, a conflicted PC member still cannot change tags and does not see hidden tags (confirmed).

## N033 Bulk tagging

**Disagreements:** none (N033-01…09 follow).

**Probed claims:**
- **`/assigntags` all-or-nothing: confirmed.** `1 good 3 accept` from a PC member → `ok: false`, and paper 1 stays untagged. The same holds for `1 good 99 x` and for `1 bad!tag`.
- **Stream details: confirmed.** An empty stream → `papers: []`. `1,x,2,y` works. A chair may tag a draft. An unchanged paper is not listed. Sending `q`/`search` adds no field. **Added:** tag items before the first paper number are ignored (`lead 2 q`).
- **`POST /paper` `tags`: corrected.** It does not replace the list. `["t1", "t2#3"]` added to the existing `x#4 y#0`. `["-x"]` removes `x`. `["-all", "n1"]` → only `n1`, and `-all` also removed the caller's own private tag. `[]` and `""` change nothing.
- **`reset_tags`: confirmed.** It removes all tags the caller may change, including their own private tags, while other users' private tags stay. `false` has no effect.
- **`add_tags` / `remove_tags`: confirmed**, as arrays or strings, and combinable with `tags`.
- **Author warning: confirmed** (`ok: true`, status 1, field `tags`, the title edit applied). **PC member who is not a contact: confirmed** (`ok: false`, one message with no `field`).

## N034 Ordered tags

**Disagreements:** none (N034-01…09 follow).

**Probed claims:**
- **`seqnexttag` starts at 1: confirmed** (`sq#1`, `sq#2` in row order). With an existing value −3, the next is −2.
- **Order of `assignments` rows: not specified (corrected).** `nexttag` rows came back by paper number, `seqnexttag` rows in row order.
- **PC members use all four actions on shared tags: confirmed** (`pcn`, `pcs`, `~pm`, `pco`). On `accept` all four are refused (403, `valid: false`, no `field`). A PC member's row naming a draft → 403. Review rows → 403.
- **Authors: confirmed.** `/assign` → 403 with `valid: false`. The search actions → 404.
- **`tag` missing: confirmed** (403, field `tag`).
- **Search order: confirmed.** `q=4 2 1` orders 1, 2, 4. `rorder:so`, `order:so`, `sort:-id` and `THEN` all change it.
- **`define_order` rows: confirmed.** `cleartag` rows come first (papers 1, 2), then `tag` rows (3, 4). **Added:** only changed papers get rows (gapless `pco#1`, `pco#2` already in place → no row). Without `gapless`, existing values that fit → `assignments: []`.
- **`random` only for `define_order`: removed.** `tag/add_order` with `random=1` is accepted, and its effect is not specified.

## N035 Copy, rename and clear tags

**Disagreements:** none (N035-01…09 follow).

**Probed claims** (dry runs on `a`/`b`: paper 1 `a#2 b#5`, paper 2 `a#7 b#3`, paper 3 `a b#4`, paper 4 `b#6`, draft paper 5 `a#1`):
- **`tag_value` meanings: confirmed.** `old` → b 2/7/0/1. `new` → only paper 5 gets `b#1`. `min` → 2, (3 unchanged), 0, 1. `max` → (5), 7, (4), 1. `sum` → 7, 10, (4), 1.
- **Number or unknown word → 403, `valid: false`, one message with no `field`: confirmed**, for both `copytag` and `movetag`.
- **`movetag` with `tag_value`: confirmed.** **`movetag` rows: corrected.** Every paper gets a `cleartag` row, and a `tag` row only when its value changes (with `max`: no `tag` row for paper 1).
- **`movetag` of a tag nobody has: confirmed** (`valid: true`, `[]`).
- **`checktag`: confirmed.** No `tag_value` means 0: `z#0` passes, `a#2` fails, a missing tag fails. `"none"` passes when the tag is absent and fails when present. `"any"` → 403 "bad tag value". The string `"2"` works.
- **`pid: "all"`: confirmed.** It includes the draft for the chair and excludes it for a PC member.
- **PC members use `movetag` / `checktag` / `cleartag`: confirmed.** **Added:** a PC member may copy **from** `accept` (allowed), but moving `accept` off a paper → 403.

## N036 Tag annotations

**Disagreements:** none (N036-01…09 follow).

**Probed claims:**
- **Ids per tag: confirmed.** Tag `other`'s first annotation is id 1. Equal `tagval`s are listed in creation order. Id reuse stays "not specified" (after deleting id 2, the next new id was 4).
- **`groups[].pos`: confirmed and extended.** An annotation beyond every value gets `pos` = the length of `ids`. A tag matching no paper still lists its groups with `pos: 0`.
- **`groups[].annoid` / `groups[].tag`: confirmed.** A blank annotation's group has `blank: true` and no `legend` (added).
- **Added (new behaviour):** a **leading group** `{"pos": 0, "tag": …, "blank": true, "legend": "none"}` with no `annoid` or `tagval` appears when the first listed paper's value is below the first annotation's `tagval`. This was seen twice: annotations at 2 or 4 with paper values from 1. It is absent when the first annotation is at or below the first value.
- **`#NAME` groups: confirmed.** **`rorder:` → []: confirmed.**
- **400 errors: corrected.** `GET` without `tag` → 400 with no `field` (confirmed). A **JSON body** → 400 with **no `field`** ("Tag required"). It gets field `anno` only when `tag` is in the query. A form without `anno` → 400 field `anno` (added). Invalid JSON → 400 field `anno` (confirmed). Another user's private tag (`4~mine`, chairs included) → 400 with no `field` (added). No token → 401.
- **Other rows: confirmed.** A PC member may change an ordinary tag's annotations. A single object is accepted.

## N037 Tag colours

**Disagreements:** none (N037-01…08 follow from the corrected rules; N037-03 relies on "entries in one request keep their order", which holds in its set-up).

**Probed claims:**
- **Built-in style names: corrected.** All 15 listed names give `tag-NAME`. `grey` → `tag-gray` and `violet` → `tag-purple` (aliases, added). `black` and `pink` give no class and are refused in `tag_style`.
- **`tagbg` only with a background colour: confirmed** (`bold` → `"tag-bold"`; `italic`+`aaa`(bold) → no `tagbg`).
- **Class order: corrected / narrowed.** Across tags, the classes follow tag order (`aaa` red, `zzz` bold → `tag-red tag-bold tagbg`). A tag's own-name style comes first (`red` also bold → `tag-red tag-bold`). Several entries for one tag sent in one request keep their order: [bold, red] → bold red, [italic, green] → italic green. Entries sent across several requests gave unstable orders, so the order is "not specified" there.
- **Error index from 1: confirmed** (a bad second entry → `tag_style/2/style`, `tag_style/2/tags`).
- **Merge by `id`: corrected.** `GET /settings` returns one entry per style, `id` = the style name, always including the 15 built-ins. An entry whose `id` is the style name, or that has no `id`, replaces that style's tags. Another `id` added its tags to the existing ones (`"w v u"`), so this is left unspecified.
- **Extended styles: confirmed** (`text-rgb-112233`, `font-serif`, `weight-700`, `rgb-abcdef`). `rgb-12345` is refused.
- **"Only ordinary tags are styled": removed / corrected** (a PC member's `~red` → `tag-red tagbg`).
- **Others: confirmed.** `color:red` → []. PC members and chairs get the same classes. An author gets `color_classes: ""`.

## N038 Allotment voting

**Disagreements:** none (N038-01…08 follow; N038-06 also follows from the corrected sort rule).

**Probed claims:**
- **`/alltags` sorting (contradicts F08): corrected.** Private names come before **all** shared tags, not just before their own name: `["~Aaa", "~zzz", "aaa", "bbb", "Zed"]` and `["~v2", "~vote", "v2", "vote"]`. The same holds in `GET /{p}/tags`. Stated as a correction to F08.
- **Setting sorted by name: confirmed**, ignoring case (`"alpha#2 Mid#1 zed#3"`). `change_list` names the key twice.
- **Total absent at zero: confirmed** (after a removal, and after `#0` / negative values).
- **`#vote` order: confirmed** (decreasing; ties by number: totals 4, 4, 7 → `[4, 1, 2]`). `order:` gives `[1, 2, 4]`.
- **One −4 message per voting tag: corrected.** `GET /{p}/tags` and `/tagmessages` give one per voting tag with votes left, for every PC member and chair. A `POST /{p}/tags` answer gives one only for voting tags the request changed (`add_tags=foo` → `[]`). A used-up tag gives none.
- **Others: confirmed.** Value 0 and negative values withdraw a vote. A chair's `vote#4` is ignored. A chair can vote and does not see others' votes. Over the allotment → statuses 2 and −5. Chairs also get `readonly_tagmap`.

## N039 Approval voting and vote reports

**Disagreements:** none. The spec's example "a private `foo` of someone else" did not match N039-06, where `~foo` is the caller's own. The rule gave the right answer, but the wording is corrected.

**Probed claims:**
- **Approver sees their own value: confirmed** (`4~approve#5`). A negative value also approves (added).
- **Approval tags in `order:` / `rorder:`: confirmed** (`[2, 1]` / `[1, 2]`). **Added:** `#approve` lists by decreasing count.
- **Conflicted PC member approving: confirmed** (200, `ok: false`, "You have a conflict").
- **No −4 messages for approval tags: confirmed.** **Vote report: confirmed.** It lists names, adds `(3)` for allotment tags, marks the reader's own name, and is `""` when nobody voted or when the tag is not a voting tag (chair). A PC member gets 403 for `nonesuch` and for `~approve`.

## N040 Ranking tags

**Data sets.** C is the recorded data set (Estrin 1, 2, 3; Varghese 1, 3, 2; Diot 3, 1; paper 4 unranked). Both new data sets were probed with all five methods, each with and without `gapless`:
- **A:** 6 papers and 4 rankers with no ties. Estrin ranks 1, 2, 4, 5; Varghese 5, 4; Diot 2, 5, 1, 3, 4; Jon 3; paper 6 is unranked.
- **B:** 5 papers and 3 rankers, with ties and non-consecutive values. Estrin gives `p1#2 p2#2 p3#5`; Varghese `p3#10 p1#20`; Diot `p2#-1 p3#0 p4#7`; paper 5 is unranked.

**Decision on `range`: exact-value claim removed.** The writer's formula, ⌊99 × mean of (r − ½)/n⌋, predicted every value on A (30, 23, 59, 75, 47, 99) and on C. It **failed on B**: it predicted 45/33/52/82 for papers 1–4 (with any tie reading), and the system gave **53, 8, 35, 93** (99 for the unranked paper). The spec now says only that a paper nobody ranked gets 99 (confirmed on A, B, C) and that the exact scores are not specified. Test **N040-04** compares exact `range` values.
- *For the orchestrator, not in the spec:* a value-based variant fits all three data sets. For each member, the score is (v − min + ½)/(max − min + 1), where min and max are that member's smallest and largest values; the paper's value is ⌊99 × the mean⌋. It was fitted on B and not verified on a further data set.

**Decision on `irv`, `civsrp`, `randomwalk`: table removed.** The spec keeps only properties seen on A, B and C:
- every paper of the search gets exactly one value, for every method;
- `irv` places unranked papers after all ranked ones and does not give them 999 (A: 8, B: 8, C: 10; corrected);
- `civsrp` gives unranked papers 999;
- `randomwalk` places unranked papers among the ranked ones (A: 3rd, B: 3rd, C: 2nd).

Gapless values for these methods are left unspecified: `civsrp` gapless gave 2, 2, 4, 5, 6 on A, which is not consecutive. Tests comparing exact orders: **N040-03** (`irv`) and **N040-05** (`randomwalk`).

**`schulze`: rule added, verified on A, B and C.**
- A member counts in a pairwise comparison only if they ranked both papers. With this rule a Schulze computation reproduces the observed orders and ties on all three data sets. The alternative "unranked counts as worse" contradicts C and A.
- Ties share a value with and without `gapless`. Gapless values are 1 + the number of papers placed ahead: A gives 1, 1, 3, 4, 5 and B gives 1, 1, 3, 4. This corrects the old "1, 2, 3, …".
- N040-01, -02 and -09 follow from this rule.

**Other probed claims:** these are confirmed.
- `tag` missing → 403 with field `tag`.
- `GET /searchactions` lists `tag/calculate_rank` (`post: true`) for chairs only.
- A source tag nobody uses → 999 for every paper.
- A chair may still set `rank#4` with `tag_rank` set (chairs get no `readonly_tagmap` for it).
- **Added:** an unknown `rank_method` → 200, with the `schulze` order.
- The examples now use data set A instead of the recorded answers.

## Tests recommended for dropping

| Test | Why |
|---|---|
| **N040-03** | compares the exact `order:` result of `rank_method=irv`. No rule determines it; the spec now says only that unranked papers come last |
| **N040-04** | compares exact `range` values. The fitted formula fails on new data (data set B), so the exact values are no longer specified |
| **N040-05** | compares the exact `order:` result of `rank_method=randomwalk`. No rule determines it |

They could be converted to invariant checks: each paper exactly once; for `irv`, the unranked paper 4 last; for `range`, paper 4's value 99.

## Final check results

- `python3 HotCrp/tests2/check_coverage2.py batch04`: items checked 1566, **missing 0**.
- `python3 HotCrp/specs/check_leak.py batch04`: forbidden names 7556, specs checked 10, **hits 0**.
- Word counts after the audit: 788–1214 per spec (N036 is the longest, at about the limit).
