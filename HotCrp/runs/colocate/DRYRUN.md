# Co-location variants: dry run (no code changed)

Base: modular code after feature 100: 218 Python files, 20658 lines. Seed 20261206.

## Eligibility

Eligible modules: **34**. Not eligible (domain modules only): importers != 1: 87, single importer is not a feature file: 39.
Files with dynamic imports (to review): none.
Name clashes with the owner (need review before merging): 6.

| order | module | merged into | lines | defs | in B | in C | in D | created/edited at features |
|---|---|---|---|---|---|---|---|---|
| 1 | review_history | features/review_history | 36 | 2 | x | x | x | N056 |
| 2 | bulk_entries | features/bulk_papers | 50 | 4 | x | x | x | N007 |
| 3 | review_deadlines | features/reviews | 18 | 1 | x | x | x | N050 |
| 4 | autoassign_cleanup | features/autoassign | 116 | 6 | x | x | x | N048 |
| 5 | search_groups | features/search | 103 | 7 | x | x | x | N027 |
| 6 | review_request | features/reviews | 159 | 8 | x | x | x | N050, N054, N055, N057, N058, N062 |
| 7 | rating_values | features/review_ratings | 64 | 7 | x | x | x | N065 |
| 8 | autoassign_request | features/autoassign | 113 | 8 | x | x | x | N047 |
| 9 | job_registry | features/autoassign | 41 | 2 | x | x | x | N047 |
| 10 | settings_search | features/settings | 46 | 3 | x | x | x | N001 |
| 11 | paper_tag_edit | features/papers | 72 | 3 | x | x | x | N033 |
| 12 | comment_terms | features/comment_search | 54 | 8 |  | x | x | N089 |
| 13 | rating_policy | features/review_ratings | 65 | 4 |  | x | x | N065 |
| 14 | comment_access | features/comments | 123 | 10 |  | x | x | F06, F17, N081, N082, N083, N084, N085, N088 |
| 15 | search_display | features/search | 103 | 3 |  | x | x | N028, N031, N032, N051, N052 |
| 16 | tag_bulk | features/search_actions | 62 | 5 |  | x | x | N029, N031 |
| 17 | content_terms | features/search | 46 | 3 |  | x | x | N022 |
| 18 | paper_downloads | features/download_actions | 185 | 3 |  | x | x | N030 |
| 19 | review_downloads | features/review_download_actions | 86 | 10 |  | x | x | N066 |
| 20 | assignment_model | features/assign | 219 | 16 |  | x | x | F11, N004, N005, N010, N034, N035, N044, N045, N046, N049, N067, N068, N069, N073 |
| 21 | comment_writer | features/comments | 50 | 3 |  | x | x | N087 |
| 22 | submission_field_library | features/custom_fields | 33 | 1 |  | x | x | N014, N016 |
| 23 | named_searches | features/named_searches | 226 | 11 |  |  | x | N094 |
| 24 | assignment_input | features/assign | 109 | 9 |  |  | x | N046 |
| 25 | comment_ordinals | features/comments | 52 | 7 |  |  | x | N086 |
| 26 | review_field_library | features/review_form | 67 | 3 |  |  | x | N051 |
| 27 | final_uploads | features/papers | 56 | 2 |  |  | x | N080 |
| 28 | decision_terms | features/decision_search | 59 | 4 |  |  | x | N074 |
| 29 | role_autoassigners | features/autoassign | 125 | 8 |  |  | x | N070 |
| 30 | review_query | features/reviews | 99 | 8 |  |  | x | N057 |
| 31 | tag_anno_model | features/tag_annotations | 125 | 10 |  |  | x | N036 |
| 32 | response_model | features/comments | 74 | 8 |  |  | x | N081, N082 |
| 33 | preference_terms | features/preference_search | 106 | 7 |  |  | x | N043 |
| 34 | autoassigners | features/autoassign | 142 | 6 |  |  | x | N047 |

## Predicted structure of each variant

| variant | modules merged | Python files | lines moved into feature files | largest file | mean feature-file lines | file propagation cost | file core | fan-out mean | fan-in max |
|---|---|---|---|---|---|---|---|---|---|
| A | 0 | 218 | 0 | 637 | 102 | 0.136 | 0.005 | 4.82 | 77 |
| B | 11 | 207 | 818 | 646 | 118 | 0.148 | 0.005 | 4.97 | 76 |
| C | 22 | 196 | 1844 | 856 | 139 | 0.161 | 0.005 | 5.09 | 73 |
| D | 34 | 184 | 3084 | 965 | 163 | 0.178 | 0.005 | 5.26 | 70 |

The dependency graph between functions and classes is the same in every variant (only placement changes).

## Exposure: do features 101–110 touch the eligible code?

A module is linked to the features whose steps created or edited it; an upcoming feature to the earlier features its spec names under "Changes to earlier features" (narrow) or anywhere (broad).

| k | feature | title | names (changes section) | eligible modules linked (narrow) | broad |
|---|---|---|---|---|---|
| 101 | N095 | Formulas in search (local, L) | F07, N021, N027, N028 | search_display, search_groups | 2 |
| 102 | N096 | Named formulas (local, M) | N027, N028, N095 | search_display, search_groups | 2 |
| 103 | N097 | Graph data (local, M) | N095 | – | 1 |
| 104 | N098 | Automatic tags (cross-cutting, M) | F01, F08 | – | 1 |
| 105 | N099 | Discussion order (local, S) | N034, N047 | assignment_model, autoassign_request, autoassigners, job_registry | 4 |
| 106 | N100 | Meeting tracker (local, M) | F07 | – | 1 |
| 107 | N101 | Tracker configuration (local, M) | F07, N100 | – | 0 |
| 108 | N102 | Following and activity (local, M) | F11, F13, F17 | assignment_model, comment_access | 2 |
| 109 | N103 | Mail template preview (local, M) | N001 | settings_search | 1 |
| 110 | N104 | Share links (local, M) | F03, F11 | assignment_model | 1 |

Eligible modules linked to at least one upcoming feature (narrow): 8 of 34; in B: 4, C: 7, D: 8.
This is a prediction from names; actual exposure is measured in the pilot from the files the agent reads and edits.

