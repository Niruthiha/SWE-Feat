# Batch 3 spec audit (N021–N030)

An independent audit of the batch-3 specs against the recorded tests (`tests2/batch03/evidence`) and against the reference system, probed through the API only. No HotCRP source was read. Probes ran under `R.lock_reference()` after `R.reset()`, in eight reset sessions; the probe scripts are outside the repo.

**Reading guide:**
- "Disagreements" lists places where a recorded answer did not follow from the spec, or where the spec said nothing about it.
- "Probed claims" lists each claim filled in without evidence, marked **confirmed**, **corrected** or **removed**, with the answer observed.

## Summary

- **Recorded answers:** all 89 follow from the specs as written before the audit. No test disagreed, and no test relied on something the specs left out.
- **Probes found these claims wrong; each is now corrected:**
  - N021: `warn_missing` on `/papers` carries `field: "q"`; authors also get warnings; ranges never warn;
  - N023: `#NAME` AND-ed with other terms keeps tag order; a `sort:` keyword only breaks ties under `order:`; `tag:any` gives authors no warning;
  - N025/N026: for authors and conflicted PC members, hidden reviews count as **absent** (`re:0`, `re:none`, `ovemer:none` match), not "never match";
  - N027: bare `HIGHLIGHT:` is an unknown keyword; `groups` is always present;
  - N028: field order is not by `order`; `authors` and `tags` value formats; the 400-`f` case is "`format` without `f`"; `/displayfields` depends on the caller;
  - N029: `tag/add` without a value keeps an existing value;
  - N030: POST for downloads → 405; `get/pcconf` is chair-only (403 for PC and authors); authors get 405 on `get/json`; `get/csv` columns; CSV quoting; `iscontact` meaning.
- **Removed:** the `iscontact` meaning (N030), and the claim that `sort=authors` compares names (left unspecified).
- **Final checks:** `check_coverage2.py batch03`: 1650 items, 0 missing. `check_leak.py batch03`: 0 hits.

## N021 Search operators

**Disagreements:** none (N021-01…09 follow).

**Probed claims:**
- **Precedence NOT > AND > XOR > OR: confirmed.** `multicast OR scalable timers` (qt=ti) → [1, 2, 4]; `timers XOR wheels OR multicast` → [1, 2, 3, 4]; `timers XOR multicast kernel` → [1]; `NOT timers multicast` → [2]. Examples added.
- **XOR = "exactly one": confirmed for two terms** (`timers XOR multicast` → [1, 2]). **Added:** a chain is pair by pair: `timers XOR multicast XOR kernel` → [1, 2, 4] (paper 4 matches all three).
- **Lower-case operators: corrected/extended.** `and`, `xor`, `not` work too (`timers not multicast` → [1]), not only `or`. `|` → [] (not an operator): confirmed.
- **`qt`: confirmed.** `qt=title`, `abstract`, `bogus` → same as no `qt` ([1, 3, 4] for `kohler`); `qt=ti` → []. Keyword terms ignore `qt` (`ti:multicast&qt=ab` → [2, 4]).
- **Paper numbers: confirmed** (`1 2`, `#1-#2`, `802` → [], `"802"` → [2]).
- **`warn_missing`: corrected.** PC: "Submission #3 is a draft" and "#9 does not exist" (status 1, no field). **Added:** an author gets a warning for another author's paper; `1-9` gives no warning; with early draft visibility a PC member finds the draft without a warning.
- **`GET /papers` takes `q`/`qt`/`warn_missing`: confirmed**, but the warning there has `field: "q"` (corrected).

## N022 Title, abstract and author-list keywords

**Disagreements:** none.

**Probed claims:**
- **`au:` comparisons: corrected.** Besides `>`, `<`, `=`: `au:>=5` → [4], `au:<=1` → [1, 2, 3], `≥`/`≤` also work. (`au:2-5` → []; not specified.)
- **PC default scope with early draft visibility: confirmed.** With `draft_submission_early_visibility` on, Estrin's `ab:ideas` → [3].
- **Authors matched normally: confirmed** (`au:5&t=a` as Kohler → [4]). `ti:"timer wheels"` → [3], `ab:` phrase/wildcard/case: confirmed.

## N023 Tag search extensions

**Disagreements:** none.

**Probed claims:**
- **Ties by increasing number: confirmed** for `order:`, `rorder:` and `#rank` (ranks 1:2, 2:1, 3:5, 5:2 → `order:rank` [2, 1, 5, 3], `rorder:rank` [3, 1, 5, 2]).
- **`#NAME` in larger expressions: corrected.** `#rank 1-3` → [2, 1, 3], `#rank ti:paper` → tag order; `#rank OR #other` → [1, 2, 3, 4, 5] (number order).
- **`order:` vs `sort:` keyword: corrected.** `order:rank sort:-id` → [2, 5, 1, 3] (keyword breaks ties only). `#rank sort:-id` → [5, 3, 2, 1]. `sort=id` beats both: confirmed.
- **`tag:any`/`#any`, `tag:none`/`#none`: confirmed** (all tagged / []).
- **`order:none`: confirmed** warning "Tag 'none' reserved", **added** `ids: []`, and `order:any` behaves the same.
- **Comparisons, wildcards, `#rank:2` → []: confirmed.**
- **Authors: corrected.** `tag:rank`, `-#rank`, `order:rank` warn; `tag:any` → [] with no warning.

## N024 Search collections

**Disagreements:** none.

**Probed claims:**
- **`reviewer` has no effect: confirmed** (email and id; chair → [], Estrin → her own [1, 3]).
- **`t=r`/`t=rout` by review status: confirmed** (evidence plus Varghese `all&t=rout` → [2]).
- **Added:** an author gets [] for `r`, `rout`, `alladmin`; a second chair's `alladmin` → [1, 2, 3, 4]; `GET /papers?q=&t=rout` (empty `q`) → 200 with paper 2; no `q` → 400 `q`: confirmed.

## N025 Review assignment search

**Disagreements:** none.

**Probed claims:**
- **`KEYWORD:<N`: confirmed** (`re:<2` → [2, 3, 4, 5], `cre:<1` → [2, 3, 5]).
- **Bare numbers exact for every keyword: confirmed.** After a second primary on 1 and two secondaries on 2: `pri:1` → [2, 3], `sec:1` → [1], `sec:2` → [2], `ire:2` → [], `ire:3` → [2], `cre:1` → [4].
- **Name forms for `ire:`/`pre:`/`cre:`: confirmed** (`ire:varghese` → [2], `pre:estrin` → [3], `pre:varghese` → [], `cre:varghese` → [1]); name, first name or email part (`re:usc.edu`, `re:Deborah`).
- **`re:0`/`re:none` → [5], `re:any` → [1–4]: confirmed.** `cre:none`, `ire:none`, `pri:none`/`pri:any` also work (added).
- **Authors / conflicted PC, counts included: corrected.** Kohler: `re:>0`, `cre:>=1` → [], but `re:0`, `re:none` → all four papers. Diot conflicted with 2: `re:1` → [3, 4], `re:>0` → [1, 3, 4], `re:0` → [2], `-re:varghese` → [2, 3, 4].
- **PC sees reviewers of unreviewed papers: confirmed** (Jon `re:varghese` → [1, 2], `re:1` → [2, 3, 4]).

## N026 Review score search

**Disagreements:** none.

**Probed claims:**
- **`comaut:`: confirmed** (`comaut:nice` → [1]).
- **`<=`/`≤`/`≥`: confirmed** (`ovemer:<=2`, `ovemer:≤2` → [1]); ranges `2-4`, `2..4` → [1, 4]; `any` → [1, 4], `none` → [2, 3].
- **Text terms like plain words: confirmed** (`papsum:kern*` → [1], `"kernel work"` → [1], `"work kernel"` → [], `kernels` → [], `KERNEL` → [1]).
- **Own draft not searched: confirmed** (Estrin `ovemer:5` → [], `papsum:draftword` → []).
- **`all>`/`any>`/`0:`: confirmed**; `ovemer:avg>3` → [] with a warning (added).
- **Authors "never match": corrected.** Kohler `ovemer:none&t=a` → all papers; Jon `ovemer:none` → every paper.

## N027 Sorting and grouping

**Disagreements:** none.

**Probed claims:**
- **`authors`/`au` sort: partly removed.** `sort=authors` → [1, 4, 3, 2] ([randy] before [randy, kohler]); `-authors` is its reverse; `au` = `authors`. Whether names or emails are compared is now "not specified".
- **No `groups` without `THEN`: corrected** to `groups: []` (always present).
- **`HIGHLIGHT:`: corrected.** `A HIGHLIGHT:pink|green|blue B` → ids of A, `groups` unchanged; bare `HIGHLIGHT: ` → warning "Unknown search keyword" and `ids: []`.
- **Confirmed:** `-status` ties by increasing number ([4, 1, 2, 3]); `sort:` inside one THEN part ([1, 2, 4, 3]); `LEGEND:hello` → `{pos: 0, legend: "hello"}`. **Added:** lower-case `then`; `sort:bogus` warns too.

## N028 Search display fields

**Disagreements:** none.

**Probed claims:**
- **`OveMer` lowest first: confirmed** (Estrin 4, Varghese 2 → `"2 4"`; `RevExp` `"1 3"`).
- **Joining authors: corrected.** `"kohler@seas.harvard.edu, V. Jacobson, fourth@example.org"` (", "; a named author as initial + family name).
- **Joining tags: corrected.** `"#apple#4 #hot #zeta"`; with a private tag `"#~priv #apple#4 #hot #zeta"`.
- **Field order: corrected.** `title, status, OveMer, RevExp, abstract, authors, tags`, although `abstract` has `order` 140.
- **400 field `f`: corrected.** It comes from `format` without `f`; `show:abstract` without `f` or `format` is an ordinary 200 search.
- **Unknown field: confirmed**, plus `ids` present and `f=title bogus` returns `title` with the warning (added).
- **Who may use `/displayfields`: corrected.** All users, list per caller: chair 37 names, PC 29, author 17 (lists added).
- **No `statistics`: confirmed** (answer keys `fields, groups, ids, ok, papers, search_params`).

## N029 Tag search actions

**Disagreements:** none.

**Probed claims:**
- **`/searchactions` description: confirmed** (`{name, title, get|post, parameters}`; `tag/add` parameters `tag` required, `dry_run` bool; author list exactly the six `get/*`).
- **`tag/add` overwriting a value: confirmed** with a value (`hot` → `hot#7`). **Corrected:** without a value, an existing `hot#7` is kept; no entry, `assignment_count: 0`, `assignment_header: []`.
- **`assignments` order: confirmed** increasing pid for `2 1`, `sort:-id` and `sort=-id`.
- **`dry_run` absent in a real answer: confirmed.**
- **Confirmed:** GET → 405 for `tag/add`, `tag/remove`, `tag/define`, nothing changed; private tag `1~priv2`; query-string parameters; empty `q` = all; a PC member's `q=3` (draft) → no assignments. **Added:** empty `tag` → 403 `tag`.

## N030 Paper information downloads

**Disagreements:** none.

**Probed claims:**
- **CSV quoting: corrected.** Values with `,` `"` `#` `<` `>` `;` `'` are quoted, inner quotes doubled (`"Zeta, ""quoted"" timers"`, `"LBL, Berkeley"`, `"semi;colon"`, `"it's here"`); `Plain`, emails bare.
- **"# Reviews": corrected.** Complete count, or `complete/total` when some are not complete (`1`, `0/1`, `1/2`); empty on the caller's conflicted paper. A `Review` column (`Primary`, `Secondary`, `Conflict`) appears for a PC member with a review or conflict; the chair gets an extra `OveMer` column once complete reviews exist (left unspecified).
- **Author's CSV row: confirmed** (`ID,Title,Status,Review`, `Conflict`).
- **`iscontact`: removed.** It read `yes` for every author, including one without an account who was not among the paper's contacts.
- **`conflicttype`: confirmed** `Conflict`; **added** `Author` for a PC member in the author list.
- **POST for downloads: corrected** → 405 "Method not supported".
- **`get/pcconf` access: corrected.** PC member (with or without conflicts) and author → 403; chairs → 200. **`get/abstract`: confirmed** for PC and author (200 text).
- **Author `get/json`: corrected** → 405 (also `get/jsontags`).
- **Confirmed:** single-paper `get/json` → object; several topics → one row each; `get/csv` follows the search order (`sort:-id`).
