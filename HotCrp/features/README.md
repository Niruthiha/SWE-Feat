# HotCRP features: proposed grouping (draft for review, 2026-12-04)

**Sources and outputs:**
- **Source:** HotCRP's published API description (`devel/openapi.json`, pinned commit `0e62c2e`), and nothing from its code.
- `build_ops.py` → `operations.csv`: 98 operations, each with method, path, area, summary, scope, read/write, parameters and body fields.
- `group_features.py` → `features.csv` and `operation_to_feature.csv`.
  - The grouping is written out in the script, so it can be reviewed and edited there.
  - The script checks that every operation is assigned exactly once, or excluded with a reason.

**Result:**
- **26 features:** 2 base, 15 local and 9 cross-cutting.
- **81 operations** assigned to features.
- **17 operations excluded.** They are browser plumbing, not conference features:
  - OAuth endpoints, session and CSRF handling, re-authentication;
  - error and security-policy reports, banners;
  - search-box autocomplete and display options;
  - PDF format checking, which needs an external tool.

## The features, in dependency order

| ID | Feature | Kind | Ops | Depends on |
|---|---|---|---|---|
| F00 | Sign-in and identity | base | 1 | – |
| F01 | Site settings | base | 3 | F00 |
| F02 | People and the program committee | local | 4 | F00 |
| F03 | Submit and edit papers | local | 5 | F01 F02 |
| F04 | Documents | local | 3 | F03 |
| F05 | Custom submission and review fields | **cross-cutting** | 2 | F01 F03 |
| F06 | Conflicts of interest | **cross-cutting** | 1 | F02 F03 |
| F07 | Search | **cross-cutting** | 4 | F03 |
| F08 | Tags | **cross-cutting** | 4 | F03 F07 |
| F09 | Bulk tagging and tag annotations | local | 3 | F08 |
| F10 | Review preferences | local | 2 | F02 F03 |
| F11 | Assignments | **cross-cutting** | 2 | F06 F08 F10 |
| F12 | Automatic assignment | local | 3 | F10 F11 |
| F13 | Write and read reviews | local | 5 | F11 |
| F14 | Review requests and responses | local | 6 | F13 |
| F15 | Review history and ratings | local | 3 | F13 |
| F16 | Review rounds | **cross-cutting** | 1 | F01 F13 |
| F17 | Comments and discussion | local | 6 | F03 F06 |
| F18 | Decisions | **cross-cutting** | 2 | F01 F03 |
| F19 | Paper roles: lead, shepherd, administrator | **cross-cutting** | 6 | F02 F03 |
| F20 | Share links | **cross-cutting** | 3 | F03 |
| F21 | Voting | local | 1 | F08 |
| F22 | Following and activity | local | 2 | F03 F13 F17 |
| F23 | Saved searches and formulas | local | 5 | F07 F13 |
| F24 | Mail templates | local | 1 | F01 F03 |
| F25 | Meeting tracker | local | 3 | F07 F08 |

**A feature is cross-cutting** when adding it changes how earlier features behave, not just when it adds new operations. Examples:
- **Conflicts:** a conflicted PC member can no longer see that paper's reviews, tags or comments.
- **Paper administrator:** gives one person chair rights on one paper, everywhere.
- **Custom fields:** new fields show up in submissions, reviews and search.
- **Decisions:** what authors can see now depends on the decision and the settings.
- **Search and tags:** they range over everything else.

## Things to decide

1. **Tests for cross-cutting features need a small change to "linking by construction."**
   - Most of a cross-cutting feature's behaviour appears in *earlier* features' operations. Conflicts, for example, has only one operation of its own (`/potentialconflicts`). Its real test is: "a conflicted PC member asks for a review of that paper (F13) and is refused."
   - **Proposed rule:** a test belongs to feature *k* if
     - its set-up uses feature *k* to create a state that no earlier feature can create, and
     - the checked request calls any operation of features ≤ *k*.
   - Local features keep the strict rule: the checked request calls feature *k*'s own operation.
   - "Fails before the feature" stays a check run afterwards.
2. **Some features are mostly behaviour inside other operations, not their own endpoints.**
   - Conflicts and tags can be set through the paper JSON (`POST /paper`).
   - Custom fields and deadlines are set through `POST /settings`.
   - So each spec has to list which fields of shared operations it adds. The coverage check will enforce that.
3. **26 features is not hundreds.** To grow the program past the agent's context, we would split features by behaviour rather than by operation. Examples:
   - **Settings:** deadlines, anonymity, review visibility, review form.
   - **Search:** the query-language keywords.
   - **Assignments:** each assignment action.

   We would also add page-level behaviour later. The pilot can stay at this grain.

## Proposed pilot (10 features, one dependency chain)

| | Features |
|---|---|
| **Chain** | F00 sign-in → F01 settings (minimal) → F02 people → F03 papers → F10 preferences → F13 reviews |
| **Cross-cutting** | F06 conflicts, F07 search, F08 tags, F11 assignments |

This covers account → submission → review, with 4 cross-cutting features.
