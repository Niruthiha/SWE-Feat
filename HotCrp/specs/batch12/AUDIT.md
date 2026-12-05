# Batch 12 audit (N094–N099)

This is an independent audit. Each spec was checked against the recorded answers (`tests2/batch12/evidence/`), read with SHARED.md, the F* base specs, and batches 1–10. Then its claims were probed on the reference. Every probe started from a fresh users-only state, with the reference lock held. Probe scripts were kept outside the repo.

## Reconciliation with the recorded answers

All 51 tests were checked (43 recorded, 8 invariant; for invariant tests, each assertion was checked to follow from the spec). **No recorded answer or assertion disagrees with its spec, and none is left unexplained.** One thing the spec got wrong did not show in any test: N094's list-order rule. N094-04's control (`["hotones", "mine"]`) fits both the old rule and the corrected one.

## N094 · Named searches

| Claim | Result | Observed |
|---|---|---|
| List order: chairs' searches first, then members' | **corrected** | the order is: highlighted searches first, then the rest, each part by name ignoring case, whoever saved them. Seen: `delta`(hl, member), `gamma`(hl, chair), `Alpha`(member), `beta`, `Epsilon`; and `aa`(member), `Ab`, `bb`(member), `cc`, `zz`. The order of names differing only in punctuation (`a_b`, `a-b`) is left unspecified |
| Renaming with a different name | **confirmed**, extended | `id=hotones&name=warm` → listed as `warm`; `ss:warm` → [1, 3]; `ss:hotones` → `[]` plus a "not found" warning |
| `ss:` in operations other than `GET /search` | **narrowed** | works in `GET /papers` and `GET /graphdata` `q`. "Every operation that takes a search" is replaced by the operations checked |
| `ss:` name case | **added** | `ss:WARM` ran `warm` |
| Names with `_`, `-` | **added** | `a_b`, `a-b`, `Warm2` accepted. `123` refused (`named_search/1/name`) |
| Duplicate names and case | **added** | `WARM` with `warm` existing → refused, field `named_search/1/name`. The same for a member's `ZZ` against a chair's `zz` |
| Setting with only an `"id": "new"` entry | **confirmed** | the existing entries were kept |
| `display: "none"` stored as `"default"` | **corrected** | stored and reported as `"none"` (setting and `GET /namedsearch`), both on a fresh state and on an update |
| Members' searches not in the setting | **confirmed**, extended | once a chair changes a member's search, it appears in the setting, and the member loses `editable` |
| Member edits or deletes their own; another member refused | **confirmed** | rename `aa`→`aa2` and delete by the creator were OK. Another member → `ok: false`, field `named_search/1/name`. The chair deleted a member's search |
| Non-PC `POST /namedsearch` → 403 | **confirmed** | |
| JSON body ignored | **confirmed** | `ok: true`, nothing saved |
| Unknown or deleted id; missing search on a change | **confirmed** | fields `named_search/1/name` and `named_search/1/search` |
| Empty description omitted; `display: "highlight"` | **confirmed** | |

## N095 · Formulas in search

| Claim | Result | Observed |
|---|---|---|
| `-`, `/`, precedence | **confirmed**, extended | `1+2*3`=7, `(1+2)*3`=9, `10-2-3`=5, `12/2/3`=2 (left to right) |
| Only complete readable reviews count | **confirmed** | draft reviews (`submitted: false`) did not change the chair's `avg`/`count`. Diot and the author (`t=a`) got no values |
| Arithmetic on missing values | **confirmed** | `max(OveMer)+1` has no key for paper 3. `count(OveMer)+1` → `"1"` |
| `count(E)` = reviews with a value of E | **corrected** | `count(OveMer>3)` over scores 4 and 2 → `"1"`, so a comparison counts the reviews where it is true |
| Formulas in `f` without spaces | **removed** as a rule | `f=avg( OveMer )` gave **one** field, `formula:avg( OveMer )`. How spaces split a formula is now "not specified" |
| CSV: "any other whole number is a plain integer" | **corrected** | `max(OveMer)/2` with maximum 4 gave `"2.00"`. The rule is now limited to formulas without `/`. `avg(OveMer)-1` → `"2"`. Values of formulas using `/` are not specified |
| Ties broken by paper number | **confirmed** | `sort=count(OveMer)` (2, 1, 0, 0) → `[3, 4, 2, 1]`; `-count` → `[1, 2, 3, 4]` |
| Where papers without a value sort | **specified** | after all others when increasing (`[1, 2, 3, 4]`), before all others when decreasing (`[3, 4, 2, 1]`). Matches the writers' earlier probe `[3, 2, 1]` |
| Comparisons | **extended** | `<`, `=`, `!=` work. A paper without a value matches none of them. `formula:avg(OveMer)` with no comparison → [1, 2]; left as not specified |
| `formula:bogus(1)` | **confirmed** | `ids: []`; first message status 2 |
| Field order alphabetical | **confirmed** | `avg min` → avg, min. With `title`, the named field came first; the spec still leaves that case unspecified |

## N096 · Named formulas

| Claim | Result | Observed |
|---|---|---|
| `formula/1/id` (numeric) and `/delete` | **specified** (was "not specified") | an edit by numeric id replaced the expression (`formula:meanov>4` → [2] after changing to `max`) and could rename (`pcf`→`pcf2`). `delete=1` removed it; then `formula:meanov>3` → `[]` with "Term not found" (status 2). The name used as `id` → `ok: false`, field `formula/1` |
| Group without `id` ignored | **confirmed** | `ok: true`, nothing saved |
| JSON body ignored | **confirmed** | |
| `sort=meanov` increasing | **confirmed** | `[1, 2]`; with paper 3 (no value) `[1, 2, 3]` |
| Other members see a member's formula without `editable` | **confirmed** | Varghese and the author: no `editable`; Estrin and the chair: `editable: true`. Still true after the chair changed it |
| Changing someone else's formula | **added** | another member (or a member on a chair's formula) → `ok: false`, field `formula/1` |
| Names | **extended** | `MEANOV` refused (duplicate, ignoring case); `a_b` accepted; empty expression → `formula/1/expression` |
| No token → 401 | **confirmed** | GET and POST |

## N097 · Graph data

| Claim | Result | Observed |
|---|---|---|
| Labels with `s1`/`s2` | **corrected** | `sN` becomes the series' `className`. `label` stays the search string (`"1"`, `"2"`) |
| Empty series omitted | **confirmed** | `q1=3&q2=2` → one series, label `"2"` |
| Other graph types accepted | **corrected** | with only `x`: `dot`, `ldot`, `multicdf`, `box` and `gtype=scatter` → 200, `ok: false`, field `y`. `cumfreq` and `ogive` → `gtype: "cumfreq"`, `data_format: "cdf"`. `fraction` → `data_format: "xyis"` |
| `count` synonym of `bar` | **confirmed** | `gtype=count` → `gtype: "bar"` |
| Bar shape | **confirmed**, extended | `[[2,1,["1B"]],[4,1,["1A"]],[5,1,["2A"]]]`, increasing x. `id_format` is `pid` for `x=pid` (the spec said always `rid`) |
| `y=count OveMer` | **corrected** (removed as an example) | 200, `ok: false`, field `y` |
| Fields for a bad `x` | **narrowed** | `x, x, y` without `gtype`; `x, x` with `gtype=cdf`. A bad `y` → `y, y` |
| Review visibility (N052) | **confirmed** | Varghese (reviewed paper 1 only) got 4 and 2. Estrin got all three |
| No token → 401 | **confirmed** | |
| `xorder` | **extended** | `xorder=-OveMer` → `ok: true`, warning status 1, field `xorder`, data unchanged |
| Example `"d": [4, 2]` | **removed** | the order inside a series is arbitrary; the example now names the values and says "in some order" |

## N098 · Automatic tags

| Claim | Result | Observed |
|---|---|---|
| Search evaluated "as a chair would see" | **corrected** | evaluated over all papers **including drafts** (draft paper 4 got `ti` for `ti:paper`) |
| Formula sees every review | **corrected** | only complete reviews: `avg(OveMer)` over a complete 4 and a draft 2 → `allp#4`; `count(OveMer)` → 1 |
| No value → no tag | **confirmed** | `search: paper` with value `avg(OveMer)`: papers without reviews had no `allp` |
| `automatic_tag/N/...` position | **confirmed** | a second entry with an empty search → `automatic_tag/2/search`; the valid first entry was not saved |
| `delete: true` | **confirmed** | entry gone from the setting; `#ti` → `[]` |
| `/assign` tag row changes nothing | **confirmed**, extended | the row was ignored; another row (`zz`) in the same request was applied; `assignment_count` 1. A row alone → `assignment_count: 0` |
| Other changes in the same request applied | **confirmed** | `add_tags=ti other` added `other` only |
| `GET /settings` entry shape | **confirmed** | `{id, tag, search, value}`, `value` `""` when not given; `id` = tag name; an update by `id` worked |
| Empty `tag`; bad `value` | **confirmed** | `automatic_tag/1/tag`; `automatic_tag/1/value` |

## N099 · Discussion order

| Claim | Result | Observed |
|---|---|---|
| Recorded order `[2, 3, 1, 4]` in the example | **removed** | the next run on the same data gave `[4, 1, 2, 3]`. The example now shows `[...]` |
| "e.g. 1, 2, 4, 5" values | **removed** | arbitrary (runs gave 4,2,3,5; 3,4,5,2; 1,8,4,10) |
| Values distinct whole numbers | **confirmed** | in all 6 runs; an earlier value (`disc#7`) was replaced |
| `assignment_pids` | **corrected** | "papers that changed" → the papers given a value plus those that lost the tag: `q=1` with `disc#100` on paper 4 → `[1, 4]` |
| `dry_run` | **confirmed** | `dry_run: true`, `assignment_actions: ["tag"]`, `assignment_pids: [1,2,3,4]`, no tags set |
| `u`/`count`/`disjoint` play no part | **corrected** | `u` had no visible effect; `count=1` → job warning (status 1, field `count`); `disjoint=1` → 400 `status: "failed"`. A well-formed `disjoint` ran normally (its effect is left unspecified) |
| `GET /autoassigners` listing | **confirmed** | `discussion_order`, one parameter `{name: "tag", type: "tag", required: true}` |
| Top-level `tag` not read; no token 401 | **confirmed** | 400 field `tag`; 401 |
| "may take PC conflicts into account" | **removed** | not checked; replaced by "can differ between two runs" (observed) |

## Tests recommended for dropping

None. Every test's recorded answer or assertion follows from a property the spec states and the reference confirmed in probes. The invariant tests (N097-02, -08, -09, -10; N099-01 to -04) assert only verified properties (value sets, counts, membership, uniqueness).

## Earlier-spec problems found

- **F13 (Reviews):** a body without `submitted` and with all required fields set is saved `complete`, not as a draft. This is recorded under N093's "Changes to earlier features" (batch 11). It matters here only because draft reviews do not count in formulas or automatic-tag values: a probe that sends no `submitted` creates a complete review.
- **N028:** "entries of `f` are separated by spaces" does not hold inside a formula's parentheses (`f=avg( OveMer )` is one field). N095 now leaves this case unspecified. N028's "no `statistics` field" is already set aside for formula fields in N095.

## Final checks

- `python3 HotCrp/tests2/check_coverage2.py batch12`: items checked 1325, **missing 0**.
- `python3 HotCrp/specs/check_leak.py batch12`: 6 specs checked, **hits 0**.
