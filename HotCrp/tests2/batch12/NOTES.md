# Batch 12 (N094–N099): notes for the specification writers

Everything here was observed on the reference through its API. No HotCRP source was read.

**Users:**
- chair = Jane Chair (id 1, also sysadmin);
- PC members = Deborah Estrin (4), George Varghese (6), Christophe Diot (3);
- without a PC role = Eddie Kohler (5, the author of every paper) and Randy H. Katz (22, no relation to the papers).

Papers are numbered 1, 2, … in creation order.

**Score set-up used by N095–N097 (`FB`):**

| Paper | Reviews (OveMer, RevExp) |
|---|---|
| 1 | Estrin (4, 2) and Varghese (2, 3) |
| 2 | Estrin (5, 4) |
| 3 | none |

Diot has no review, so he may read none of them (default PC review visibility).

**Terms used below:**
- **Linked:** runner2 counts a test towards a feature only if it can tie the test to that feature. It does this through the feature's own operation, request key, action name, search keyword or parameter value.
- **Paired check:** for a test with a set-up step credited to the feature, runner2 runs the test again without that step. The answer must change. For a test with a control, the control's answer must change.
- **Key-paired check:** for a test linked through a request key, runner2 runs the same request without the key. The answer must change.
- **Invariant test:** the exact answer is not recorded. The test lists conditions (counts, sums, membership) that must hold.

## Kept tests

| Feature | Recorded | Invariant | Link modes (direct / keys / setup) |
|---|---|---|---|
| N094 | 9 | 0 | 9 / 0 / 0 |
| N095 | 9 | 0 | 9 / 0 / 0 |
| N096 | 9 | 0 | 6 / 0 / 3 |
| N097 | 5 | 4 | 9 / 0 / 0 |
| N098 | 9 | 0 | 0 / 1 / 8 |
| N099 | 2 | 4 | 2 / 0 / 4 |
| **Total** | **43** | **8** | **35 / 1 / 15** |

- 55 written. Run 1 kept 51. Four tests were reworked, and four kept tests were trimmed to keep at most 9 per feature (see `iterations.md`). Final run: 51 of 51 kept. No pending tests.
- N099 has 6 tests. Its behaviour is small: one autoassigner with one parameter, and its exact output is arbitrary.

## Registry notes (`features_batch.json`)

| Feature | Registers |
|---|---|
| N094 | `in`: setting `named_search`; form keys `named_search/1/id`, `/name`, `/search`, `/description`, `/highlight`, `/delete`; keyword `ss:`; `out`: `searches[].name/q/description/editable/display`, `settings.named_search[].name/search/description/display` |
| N095 | keyword `formula:`; values `GET /search f=[()*/+<>=!?%]` and `GET /search sort=[()*/+<>=!?%]` (a formula: a value containing a parenthesis or an operator); `out`: `fields`, `papers`, and the formula fields compared (`papers[].formula:avg(OveMer)`, `…max/min/count/sum(OveMer)`, `…(avg(OveMer)*2+1)`, `…sum(OveMer*RevExp)`) |
| N096 | form keys `formula/1/id`, `/name`, `/expression`, `/delete`; `out`: `formulas[].name/expression/editable`, `papers[].formula:meanov*2` |
| N097 | `in`: `x`, `y`, `gtype`, `q1`, `q2`, `s1`, `s2`, `xorder`; `out`: `gtype`, `data_format`, `id_format`, `data`, `data[].d`, `data[].label`, `data.none`, `message_list[].field` (for warnings in `ok: true` answers) |
| N098 | `in`: setting `automatic_tag`; `out`: `settings.automatic_tag[].tag/search/value` |
| N099 | autoassigner `discussion_order` |

- The operations `GET/POST /namedsearch`, `GET/POST /namedformula` and `GET /graphdata` were already registered in `features.json`.
- **Why value patterns for N095.** `f` and `format` belong to N028, and `sort` to N027. A formula is a new kind of value of those parameters. A plain field name (`title`, `OveMer`) or sort name (`id`, `-title`, `meanov`) does not match the patterns, so earlier tests are credited as before (offline check: batch01–10 and the pilot have 0 construction errors with both new fragments).
- `sort=-meanov` (a named formula without operators) is credited to N027. The N096 test using it links through its set-up.
- Earlier names reused: `ids` (F07), `tags` (F08), `fields[].name` (N028), `message_list[].status` (N021), `status` (N047), and the `param`, `q` keys of `/autoassign` (N047).

## N094 Named searches

- `POST /namedsearch` takes **form** keys `named_search/<n>/<field>`. Fields: `id` (`new`, or the existing search's **name**), `name`, `search`, `description`, `highlight`, `delete`. A JSON body (`{"named_search": [...]}`) was ignored (ok, nothing saved). The answer lists the searches as `GET /namedsearch` does.
- `GET /namedsearch` → `searches[]` with `name`, `q`, and `description` when not empty. `display: "highlight"` appears when saved with `highlight=1`. `editable: true` marks searches the caller may change; it is absent otherwise.
- **Who:**
  - PC members may list and create searches. A non-PC user → 403 for GET and POST (N094-07).
  - A search saved by the chair goes into the conference setting `named_search`. It is listed for every PC member, editable only for chairs (trimmed N094-03).
  - A search saved by a PC member is listed for every PC member (N094-04) and runs for them with `ss:`. It is editable by its creator and by the chair. It is **not** part of the `named_search` setting (`GET /settings` showed only the chair's searches). In the list, the chair's searches come first and the members' searches last.
- **`ss:NAME`** runs the saved search (N094-02). An unknown name gives `ids: []` and a warning (`status` 1, "Search not found"). Deleting a search gives the same answer.
- **Changing a search:** send `id` and `name` (and `search`). An update without `name` → "Name required" (field `named_search/1/name`). One without `search` → field `named_search/1/search`. A retarget changes what `ss:` finds (N094-09).
- **Refusals** are 200 with `ok: false` and a field:
  - another user's search → `named_search/1/name` (N094-05);
  - a duplicate name → `named_search/1/name` (N094-06);
  - an empty name → `named_search/1/name`;
  - a name with spaces or punctuation ("bad name!", "Name reserved") → `named_search/1/name`;
  - an empty search → `named_search/1/search`;
  - updating a deleted or unknown search → `named_search/1/name` ("has been deleted").
- `delete=1` removes the search (N094-08).
- The `named_search` setting (`POST /settings`) also creates searches. They are listed by `GET /namedsearch` (N094-10). Setting entries have `id`, `name`, `search`, `description`, `display` (`default` or `highlight`; `display: none` was stored as `default`).
- The order of three or more chair searches did not follow creation order in one probe. The tests never compare a list with more than one chair search.

## N095 Formulas in search

- **Display:** `GET /search?f=<formula>&format=csv` adds a field named `formula:<expression as written>`. `papers[].formula:<expr>` holds its value. With several formulas in one `f`, `fields` was listed alphabetically by name (count, max, min, sum; N095-02).
- **Values (csv):**
  - `avg` is written with two decimals (`"3.00"`, `"5.00"`);
  - integers plainly (`"4"`, `"14"`), and arithmetic on an average gives integers when exact (`(avg(OveMer)*2+1)` → `"7"`, `"11"`);
  - `count` of a paper with no review is `"0"`;
  - other aggregates of a paper without reviews have **no key** (N095-01, -02).
- `sum(OveMer*RevExp)`: the expression is evaluated per review, then summed (14 = 4·2 + 2·3; N095-04).
- **Search:** `formula:<expr><op><number>` selects papers (`formula:avg(OveMer)>3` → `[2]`, `>=3` → `[1, 2]`; N095-05). A formula error (`formula:bogus(1)`) gives `ids: []` and an error message (status 2), with `ok: true`.
- **Sort:** `sort=avg(OveMer)` ascending, `sort=-avg(OveMer)` descending (`[2, 1]` for papers 1–2; N095-06). In a probe over papers 1–3, the descending order put the paper without a value first (`[3, 2, 1]`). The test avoids papers without values.
- **Visibility:** a formula only uses the reviews the caller may read.
  - Diot (no review) gets the field but no values (N095-07).
  - Varghese (reviewed paper 1) gets the value for paper 1 only (N095-08).
  - The author (`t=a`) got no values either (probe).
- **Syntax error in `f`:** `fields: []`, `papers: []`, a status-2 message, `ok: true` (N095-09).
- **Not compared:** `fields[].title`, `className`, `order`, `has_statistics`, and **`statistics`**. With `format=csv`, `statistics` looked wrong (`mean "0.00"`, `count "0"` while values exist). With `format=html` it was plausible (`mean` 4.00, `count` 2). `show:avg(OveMer)` in `q` alone does not add fields (consistent with N028's `show:` rule).

## N096 Named formulas

- `POST /namedformula` takes **form** keys `formula/<n>/<field>`: `id` (`new` or the formula's **numeric** id), `name`, `expression`, `delete`. A JSON body was ignored (ok, nothing saved). An entry without `id` was ignored too (ok).
- The answer and `GET /namedformula` give `formulas[]` with `name`, `expression`, `id` (numeric, not compared), and `editable: true` for formulas the caller may change (absent otherwise).
- **Who:**
  - PC members may create formulas. The chair's are editable only by chairs (N096-02). A member's formula is editable by her and the chair; another member is refused (field `formula/1`).
  - **A user without a PC role may read the list** (N096-09; the docs say "available to PC members"). Creating is refused: 200, `ok: false`, field `formula/1` (N096-08).
  - No token → 401.
- **Use:**
  - `formula:meanov>3` → `[2]` (N096-03);
  - `sort=-meanov` → `[2, 1]` (N096-04);
  - inside an expression: `f=meanov*2` → field `formula:meanov*2` with `"6"`, `"10"` (N096-05);
  - `f=meanov` alone gives a field named `formula:Mea` (an abbreviation; not compared) with the values of `avg(OveMer)`.
- **Refusals** are 200, `ok: false`:
  - duplicate name → `formula/1/name` (N096-06);
  - syntax error → `formula/1/expression` (N096-07);
  - empty name → `formula/1/name`;
  - name with a space → `formula/1/name` ("Name reserved").
- **Edit and delete** use the numeric id (`formula/1/id=1`). Using the name as `id` answered "This formula has been deleted". After a delete, `formula:meanov>3` → `ids: []`, error "Term 'meanov' not found". These were probes, not tests: an ID can only be sent through a saved variable, and runner2 cannot save one element of a list (`formulas[].id`).

## N097 Graph data

- PC only. A user without a PC role (author, external reviewer) → 403 (N097-07). A PC member who may read no review gets `ok: true` with empty data (N097-08).
- `x` is required (400, field `x`; N097-06).
- **Graph types:**

| Request | `gtype` | `data_format` | `id_format` |
|---|---|---|---|
| `x` and `y`, no `gtype` | `scatter` | `style_xyi` | `rid` for review fields, `pid` for per-paper formulas |
| `gtype=cdf`, or `y=cdf` | `cdf` | `cdf` | — |
| `gtype=bar`, or `y=count` | `bar` | `xyis` | `rid` |

- **CDF data:** a list of series `{"d": [values], "label"?, "className"?}`. One series for `q`. For `q1`, `q2`, one series each, labelled by their search strings (`"1"`, `"2"`; N097-09). The values are the review scores; their order is not specified (N097-02).
- **Scatter data:** an object keyed by style (`"none"`), holding `[x, y, id]` points. For `x=pid&y=pid*2`: `[[1,2,1],[2,4,2],[3,6,3]]` in some order (N097-10). For review fields the id is a review label like `"1A"`.
- **Bar data** (probe): `[[x, count, [ids]], …]` sorted by x.
- **`gtype` disagreeing with a graph type in `y`:** `gtype` wins, `ok: true`, warnings (status 1) with fields `gtype` and `y` (N097-05).
- **Unknown `gtype`:** 200, `ok: false`, fields `gtype` and `y` (N097-11). A bad `x` expression: 200, `ok: false`, fields `x`, `x`, `y`.
- `x` and `y` objects (axis descriptions, labels, `review_field`) were not compared (display).

## N098 Automatic tags

- The setting `automatic_tag` is an oblist of `{id, tag, search, value}`. `{"id": "new", …}` adds an entry, and other entries are kept. The `id` becomes the tag name. `value` defaults to `""`.
- **Tagging:**
  - The tag is set on every paper matching `search` and kept up to date. After a complete review, `cre:>=1` papers get `reviewed#0` (N098-01). Papers without a match have none (N098-02).
  - A tag defined after the reviews exist applies at once (N098-03).
  - A paper that stops matching loses the tag (N098-08: `hc` copies `#hot`; removing `#hot` from paper 1 removes `hc`, paper 3 keeps both).
- **`value` formula:** the tag value is the formula's value (`avg(OveMer)` of 4 and 2 → `avgov#3`; N098-07). An empty value gives 0.
- **Manual changes are silently ignored.** `remove_tags=reviewed` → 200, `ok: true`, tag still there (N098-04). `add_tags=reviewed` on a non-matching paper → `ok: true`, no tag (N098-05). `tags=other` (replacing the list) keeps the automatic tag (N098-06). An `/assign` `tag` row for it → `assignment_count: 0` (probe). The catalogue said "removing it by hand is refused". It is not refused; it has no effect.
- **Refusals** (`POST /settings`, 200, `ok: false`):
  - empty `search` → `automatic_tag/1/search` (N098-09);
  - empty `tag` → `automatic_tag/1/tag`;
  - a bad `value` formula → `automatic_tag/1/value`.
- `{"id": "reviewed", "delete": true}` removes the definition and the tag from the papers (probe).
- `GET /settings` reports `automatic_tag` entries with `id`, `tag`, `search`, `value` (trimmed N098-10).

## N099 Discussion order

- `POST /autoassign` with `autoassigner=discussion_order`, `param=["tag=disc"]`, `q`. It answers 202 with a job; `GET /job` reports `assignment_actions: ["tag"]` and `assignment_pids` (the searched papers).
- Every searched paper gets a `disc` value, so `order:disc` lists each once (N099-01). Only the searched papers are ordered (N099-02).
- **A paper outside the search loses an existing tag of that name** (N099-03: paper 4's `disc#100` disappeared after ordering papers 1–3). This was not expected before run 1.
- The values are not consecutive (e.g. 1, 2, 4, 5 for four papers, ordered 2, 3, 1, 4 when Estrin is conflicted with paper 4). The order seems to group papers by PC conflicts, but this was not checked. The tests only assert counts and membership.
- PC members see the order (N099-04).
- **Refusals:**
  - no `tag` in `param` → 400 at once, `status: "failed"`, field `tag` (N099-05). A top-level `tag` parameter is not read.
  - a PC member → 403 (N099-06).
- `dry_run=1`: the job reports `dry_run: true`, and no tag is set (probe). A test would answer the same with or without the autoassign, so it could not be linked.

## Behaviour that differs from the catalogue

- N098: removing an automatic tag by hand is **ignored** (200, `ok: true`), not refused.
- N096: users without a PC role may **read** named formulas.
- N099: the autoassigner also **removes** the tag from papers outside the search.
- N097: the catalogue's "a no-role user is refused" holds (403). A PC member who cannot read reviews gets empty data rather than a refusal.

## Untestable or not tested

- Editing and deleting named formulas by ID (above). It would need runner2 to save one element of a list. Not put in `pending/`, since create, use and refusals are covered.
- Exact graph data and discussion-order values (arbitrary order and choice): covered only by invariant tests.
- `statistics` in formula searches (csv values looked wrong; html values are display).
- Graph types `dot`, `ldot`, `multicdf`, `cumfreq`, `fraction`, `box` (only `box` was probed: `style_xyi`), and `xorder`, `s1`/`s2` labels.
- The `ss:` completion list (`/searchcompletion` is excluded from the catalogue).

## Regression check

- `runner2.py pilot` after the final runs: **68 of 68** reproduced. batch01–10 were not run.
