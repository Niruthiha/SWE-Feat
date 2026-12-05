# Batch 3 (N021–N030): what HotCRP actually does

This file compares the reference with the catalogue rows. Everything here was observed through the API on the local reference. No HotCRP source was read. The only documents used were the public API description and the help-page text (`help_keywords.txt`). The help text lost its example searches when it was scraped, so **every keyword spelling below was found by probing**.

**Users mentioned below:**
- Chair = Jane Chair.
- PC = Deborah Estrin, George Varghese, Christophe Diot, Jon Crowcroft.
- Authors without a PC role = Eddie Kohler, Van Jacobson, Randy Katz.

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name or search keyword.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without that key. The answer must change.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N021 | 9 | 0 | 0 / 9 / 0 |
| N022 | 9 | 0 | 9 / 0 / 0 |
| N023 | 9 | 0 | 9 / 0 / 0 |
| N024 | 8 | 0 | 8 / 0 / 0 |
| N025 | 9 | 0 | 9 / 0 / 0 |
| N026 | 9 | 0 | 9 / 0 / 0 |
| N027 | 9 | 0 | 3 / 6 / 0 |
| N028 | 9 | 0 | 1 / 8 / 0 |
| N029 | 9 | 0 | 4 / 0 / 5 |
| N030 | 9 | 0 | 9 / 0 / 0 |
| **Total** | **89** | **0** | **61 / 23 / 5** |

## Linking (runner2 machinery v5)

Under the earlier machinery (v4), runner2 linked a test to a feature only through the feature's operation, its request keys, its `/assign` action names, or its `word:` search keywords. Three features of this batch had none of these:
- **N024:** its search collections are values of `t`, which v4 treated as a neutral parameter;
- **N029/N030:** their search actions are values of the `action` parameter of `/searchaction`, which v4 also treated as neutral.

The other parameters these features take did not help:
- `tag` belongs to F11 and `dry_run` to N001;
- the operations `/searchaction` and `/searchactions` belong to F07;
- **N024's `reviewer` parameter had no visible effect.** I tried it from the chair, a second chair and a PC member, with `t=r`, `t=rout` and `re:me`, giving the reviewer as an email, a user id, a name and a last name. The answer was the same as without the parameter every time. The email form is echoed back in `search_params`; the id form is dropped from it.

The coordinator added the crediting I proposed to runner2 (machinery v5):
- the fragment key `scopes` credits values of `t` other than `s` and `a`;
- the `action` sent to `/searchaction` is credited like an `/assign` action;
- an answer that is a JSON array is wrapped as `{"_list": [...]}`, so multi-paper `get/json` / `get/jsontags` answers can be compared as `_list[]...`.

All N024, N029 and N030 tests are linked under v5. Nothing in this batch is still unlinkable.

**N021 has no keyword either.** N021 therefore owns two search parameters, `qt` and `warn_missing`, and every N021 test sends one of them. The operators are only checked in combination with those keys (see N021 below).

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N021 | `in`: `qt`, `warn_missing`; `out`: `message_list[].status` (the status of warnings, compared without wording) |
| N022 | keywords `ab:`, `abstract:` |
| N023 | keywords `tag:`, `order:`, `rorder:` |
| N024 | `scopes`: `r`, `rout`, `alladmin` |
| N025 | keywords `re:`, `cre:`, `ire:`, `pre:`, `pri:`, `sec:` |
| N026 | keywords `ovemer:`, `revexp:`, `papsum:`, `compc:`. These are test-specific instances of the rule "a review field's short name is a search keyword" |
| N027 | `in`: `sort`; keyword `sort:`; `out`: `groups[].pos`, `groups[].search` |
| N028 | `in`: `f`, `format`; `out`: `fields[].name`, `papers[].authors`, `papers[].tags`, `papers[].OveMer`. `papers[].pid`, `papers[].title` and `papers[].status` are F03's; `papers[].abstract` is N007's. `GET /displayfields` was already N028's in the registry |
| N029 | actions `tag/add`, `tag/remove`, `tag/define`; `out`: `assignments[].pid`, `assignments[].action`, `assignments[].tag` |
| N030 | actions `get/csv`, `get/authors`, `get/topics`, `get/pcconf`, `get/json`, `get/jsontags`; `out`: `_list[].pid`, `_list[].title`, `_list[].status`, `_list[].authors[].email`, `_list[].topics`, `_list[].tags` (fields of the JSON-array answers, wrapped by runner2 as `_list`) |

- No earlier key, action or keyword was registered again.
- `show:`, `hide:`, `HIGHLIGHT:`, `THEN` and the upper-case operators are not registered:
  - runner2's keyword pattern sees only lower-case `word:` prefixes;
  - `show:`/`hide:` had no visible effect (see N028).

## N021 Search operators

- `OR`, `AND`, `NOT`, a leading `-`, parentheses and `"quoted phrases"` work as the catalogue says. Two catalogue examples, checked on the paper set used in the tests:
  - `timers OR multicast` → `[1, 2, 4]`;
  - `timers -wheels` → `[4]`. Paper 1's abstract contains "wheels", so it is excluded.
- **Lower-case `or` works too** (`timers or multicast` = `timers OR multicast`). `XOR` is accepted. `|` is not an operator.
- **Wildcards:**
  - a trailing `*` matches word prefixes (`tim*`);
  - `*me*` matches words that contain the text;
  - plain words match whole words only (`time` does not match "timers").
- **Paper numbers:**
  - `#1`, `1`, `1-3`, `#1-#2` and `1 2` select papers by number;
  - **numbers in a list are OR-ed** (`1 2` → `[1, 2]`), but a number and a word are AND-ed (`1-3 timers` → only the numbered papers with the word);
  - a bare number is a paper number, never a word: `802` → `[]`, while `"802"` (quoted) searches the text;
  - `pid:` is an unknown keyword (warning); `paper:` is a format-checking keyword.
- **`qt`** sets the fields that unprefixed words are matched in. Only the short names work: `ti`, `ab`, `au`.
  - `qt=title`, `qt=abstract` and unknown values are silently ignored (the default fields are used).
  - With `qt=au`, a PC member matches nothing, because authors are hidden.
- **`warn_missing=1`** adds a warning (`status` 1, no `field`) for:
  - a paper number that does not exist;
  - for a PC member, a number that is a draft ("is a draft").

  The answer stays `ok: true`.
- **Untestable as such:** the operators without `qt`/`warn_missing`. runner2 cannot see them, so they are only checked combined with one of the two keys.

## N022 Title, abstract and author-list keywords

- `ab:` and its synonym **`abstract:`** search the abstract. They take whole words, `"phrases"` and wildcards (`ab:kern*`), and can be negated (`-ab:new`).
  - `ti:"phrase"` works as well, under F07's keyword.
  - A PC member does not find a draft by its abstract.
- **Author count is written with F07's `au:` keyword:**
  - `au:>4` = "more than four authors";
  - `au:5` and `au:=5` = exactly five;
  - `au:<2` = fewer than two.

  These terms match nothing for a PC member, who cannot see authors. An author's own papers do match.
  - A test using only `au:>N` would be credited to F07. So the one N022 author-count test combines it with `ab:` (`au:>2 OR ab:"timer wheels"`): the PC member gets `[1]`, the chair `[1, 4]`.
- An author searching with `t=a` finds only their own papers.

## N023 Tag search extensions

- **`tag:NAME` = `#NAME`** for matching. **But the order differs:**
  - `#rank` (and `#rank<5`) lists papers **by tag value**;
  - `tag:rank` lists them **by paper number**.

  Seen in probes (`#rank` → `[2, 1, 4, 3]`, `tag:rank` → `[1, 2, 3, 4]`). The `#` case is F08's keyword and is not tested here.
- **Sorting by tag value:**
  - `order:rank` lists only the tagged papers, by increasing value; `rorder:rank` by decreasing value;
  - `order:#rank` also works;
  - `order:` beats a `sort:` keyword, but the `sort` **parameter** beats `order:` (`order:rank&sort=id` → paper order);
  - `order:none` → warning "Tag 'none' reserved".
- **Value comparisons:**
  - `tag:rank>1`, `tag:rank=2`, `tag:rank<4`;
  - `#rank#2` and `#rank>=2`.

  `#rank:2` matches nothing.
- **Wildcards:**
  - `tag:disc*` and `#disc*` match every tag starting with "disc";
  - `#disc` matches only the tag `disc`;
  - `#*cuss*` matches tags that contain "cuss".
- **Special values:**
  - `tag:any` / `#any` = any tag;
  - `tag:none` / `#none` → `[]` (no paper matched, even untagged ones).
- **Negation:** `-tag:discuss` and `NOT #discuss` work.
- **Who sees which tags:**
  - private tags (`tag:~mine`) are found only by their owner;
  - an author gets `[]` with a warning ("don't have permission to access tag"). For that author, `-#rank` matches all their papers.

## N024 Search collections and reviewer perspective

- **`t=r`:** papers where the caller has a review, assigned (even empty) or self-started.
- **`t=rout`:** the caller's reviews that are not complete: assigned-but-empty and drafts.
  - A PC member whose only review is complete gets `t=rout` → `[]`.
  - The chair, with no reviews, gets `[]` for `t=r`.
- **`t=alladmin`:**
  - for the chair: **submitted papers only** (`[1, 2, 3, 4]`; the draft 5 is left out, unlike `t=all`);
  - for a PC member who administers nothing: `[]`.
- **Other scopes accepted (seen, not tested):** `req`, `act` (shown as `active`), `acc` (`accepted`), `lead`, `manager` (`admin`), `rable` (`reviewable`), `vis` (`viewable`). `search_params` shows the canonical name.
- **`GET /papers` takes the same scopes** (`q=all&t=rout` → paper objects).
  - **`GET /papers` without `q` → 400, field `q`.** `t` alone is not enough.
- **`reviewer`:** no visible effect (see "Linking"). Not tested.

## N025 Review assignment search

- **`re:`:**
  - `re:NAME` matches a name or email part (`re:varghese`);
  - **`re:N` is an exact count** of reviews, assigned and written (`re:2` → only the paper with two reviews). It takes comparisons (`re:>1`);
  - `re:0` / `re:none` = no reviews; `re:any`; `re:me` = the caller's own reviews.
- **`cre:`** counts completed reviews and takes names (`cre:varghese`).
- **`ire:`** counts incomplete reviews: an assigned, empty review counts, and so does a draft.
- **`pre:`** counts reviews in progress: **only started-but-incomplete ones (drafts)**. An assigned, untouched review is not "in progress".
- **`pri:` / `sec:`** take names and counts (`pri:varghese`, `pri:>=1`, `sec:1`).
- Also seen, not tested: `cpri:` (completed primary) and `ext:` (external reviews).
- **Who sees reviewers:**
  - a PC member who has not reviewed a paper still sees who reviews it (`re:varghese` for Diot → `[1, 2]`);
  - a PC member **conflicted** with a paper does not find it by its reviewers;
  - an author finds nothing with reviewer terms on their own papers.

## N026 Review score search

- **The keyword is the field's short name, in any letter case** (`OveMer:`, `ovemer:`), or its long name in lower case with hyphens (`overall-merit:4`). The tests use the lower-case form, because runner2 sees only lower-case prefixes (see `iterations.md`).
- **Values:**
  - `ovemer:4` (exact), `ovemer:>3`, `ovemer:<3`, `ovemer:>=2`, `ovemer:≥4`;
  - ranges `ovemer:2-4` and `ovemer:2..4`;
  - `ovemer:any` / `ovemer:none`.
- **Counts: `ovemer:N:V` means "at least N reviews with that score".**
  - Evidence: `ovemer:1:>=2` matches a paper with two such reviews, and `ovemer:0:…` matches every paper.
  - **This differs from `re:N`, which is an exact count.**
  - `ovemer:all>3` = every review is above 3. `ovemer:any>3` = at least one.
  - `ovemer:avg>3` is not supported (it is read as a user name).
- **Draft reviews are never searched,** not even by the chair. A draft score of 5 → `ovemer:5` = `[]`.
- **Text fields are searched by name:** `papsum:kernel` (also `summary:kernel`), `compc:weak`.
- **Visibility (as for reading reviews, F13):**
  - a PC member without a review on a paper does not find it by score (Jon → `[]`; chair → `[1]`);
  - a PC member who reviewed only paper 4 finds only paper 4 (`ovemer:>=3` → `[4]`; chair → `[1, 4]`);
  - PC-only comments are searchable only by those who may read them;
  - authors find nothing.

## N027 Sorting and grouping results

- **The `sort` parameter:**
  - takes `id`, `title`, `status`, `authors` (also `au`), with a leading `-` for reverse;
  - `search_params` writes the reverse as `title desc`;
  - `-status` lists drafts first;
  - an unknown key → warning (`status` 1, no `field`), and the sort falls back to `id`.
- **The `sort:` keyword** inside `q` does the same (`sort:-id`, `1-3 sort:title`). **The `sort` parameter wins over a `sort:` keyword.**
- **`THEN`:**
  - each part's papers come after the earlier parts' papers;
  - a paper is listed once, in the first part it matches;
  - each part is ordered by the `sort` parameter;
  - `groups` has one entry per part: `{pos, legend, search}`, where `legend` = `search` = that part's text.
  - Seen, not tested: a `sort:` **keyword** inside a THEN search sorts only one part (`1-2 THEN 3-4 sort:-id` → `[1, 2, 4, 3]`), and a leading `sort:title THEN 3` produced a group with an empty `search`.
- **Untestable:** `HIGHLIGHT:` (with or without a colour) changes nothing in `ids` or `groups`. The highlight exists only in the web page.
- **Not in the catalogue:** `LEGEND:text` adds a `groups` entry `{pos: 0, legend: "text"}`. Not tested.

## N028 Search display fields

- **`f` needs `format`.** `f` without `format` → 400, field `format`.
  - `format=csv` gives plain values. `format=html` gives HTML (not tested: HTML is never compared).
  - `show:abstract` without `f` → 400, field `f`.
- **`fields`** lists the field definitions `{name, title, order, …}` **in a fixed order** (by `order`), whatever order `f` asks for.
- **`papers`** has `{pid, <field>: value}` per paper, in the order of `ids`. A paper with no value for a field has no key for it.
- **Values seen:**
  - `title` and `abstract` as text;
  - `status` as **display labels** `"Submitted"` / `"Draft"`. These differ from `/papers`, which has `"submitted"`. The spec must say which form `/search` gives;
  - `tags` as `"#hot"`;
  - `OveMer` as `"2 4"` (the visible scores, space-separated);
  - `authors` as the authors' emails (the field reports view option `anon`).
  - Oddity: `authors[full]` returned no values.
- **Hidden fields:**
  - a PC member asking for `authors` on blind papers gets **no `authors` entry in `fields`** at all;
  - an author asking for `tags` gets no `tags` entry;
  - a PC member who may not see scores gets the `OveMer` field definition but no values.
- **An unknown field** → `fields: []`, `papers: []`, and a warning (`status` 1) whose `field` is the unknown name.
- **`GET /displayfields`** lists names such as `title`, `abstract`, `authors`, `tags`, `status`, `OveMer`, `RevExp`, `#{tag}`, `({formula})`.
- **Untestable:**
  - **`show:`/`hide:` had no effect on the API answer** (`f=title` with `show:abstract` still returns only `title`; `hide:title` does not remove it). They are not registered;
  - `statistics` never appeared (it was tried with score fields).
- `f=topics` with no topics configured returned `fields: []`.

## N029 Tag search actions

- **`POST /searchaction`** with `action`, `q`, `tag`. The parameters can be sent as form fields or in the query string. **`GET /searchaction` → 405** for tag actions.
- **The answer** is `{valid: true, assignment_count, assignment_header, assignments: [{pid, action, tag}]}`:
  - `action` is `"tag"` for an add and `"cleartag"` for a removal;
  - a private tag is reported as `1~priv` (the owner's id first).
- **`dry_run=1`** → `dry_run: true`, the same `assignments`, and nothing changes.
- **`tag/define`** sets the tag on exactly the papers of the search. It removes the tag from other papers (reported as `cleartag`).
- **`tag/remove`** affects only the papers of the search.
- **Who may use them:**
  - a PC member may use tag actions, and they cover only the papers that member can see (drafts are excluded);
  - **an author gets 404 "Action not found"** (tag actions are not in their `/searchactions` list).
- **Missing `tag`** → 403, `valid: false`, field `tag`.
- **`/searchactions` lists different actions for each role:**
  - PC: `get/*` downloads, `tag/*`, preferences;
  - author: `get/paper`, `get/abstract`, `get/authors`, `get/topics`, `get/pcconf`, `get/csv`.
- Not tested: `tag/add_order`, `tag/define_order` and `tag/calculate_rank`. These belong to ordered tags and ranking (N034, N040).

## N030 Paper information downloads

- The download actions answer **raw text**, recorded as `_raw` (CSV with a header row).
- **`get/csv`:**
  - the columns depend on the caller. The chair gets `ID,Title,Status,"# Reviews"`. An author of every paper gets `ID,Title,Status,Review`, with "Conflict" in the last column;
  - a PC member's CSV leaves out drafts.
- **`get/authors`:**
  - the chair gets `paper,title,given_name,family_name,email,affiliation,iscontact`;
  - an author gets the same columns without `iscontact`, for their own papers;
  - **a PC member gets 403** on blind papers.
- **`get/topics`:** one row per topic. A paper without topics gets `"<none>"`.
- **`get/pcconf`:** `paper,title,given_name,family_name,email,conflicttype` (the type reads "Conflict").
- **`get/json`:**
  - for **several papers** it answers a JSON **array** of paper objects. runner2 records it as `_list`. The chair's objects carry `pid`, `title`, `status` (`submitted`/`draft`), `authors`, `contacts`, `topics`, `pc_conflicts` and timestamps;
  - for **one paper** it answers the single paper object, with authors and contacts for the chair;
  - **catalogue mismatch:** PC members **cannot use `get/json` (or `get/jsontags`) at all** (405 "Method not supported"; the actions are not in their list). The catalogue expected objects without authors.
  - `get/jsontags` adds `tags` (absent on a paper without tags).
- Not tested: `get/abstract` (a formatted text report; seen working) and `get/jsonattach`. The chair's `get/authors` is recorded only as the control of N030-03.

## Left out (summary)

- The `reviewer` parameter (no visible effect), `HIGHLIGHT:`, `show:`/`hide:`, and `statistics` (never seen).
- Operators on their own: only checked combined with `qt` or `warn_missing`, for linking.
- `LEGEND:`, `cpri:`, `ext:`, and scopes other than `r`, `rout`, `alladmin` (seen working, not in the catalogue row or not needed).
