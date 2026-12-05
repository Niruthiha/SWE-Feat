# Version-2 prediction flags (to review)

Spec version 2, per-feature pass: 111 features, 936 tests, **14 flagged**, $45.98. All 24 version-1 flags are gone, apart from the N086-06 predictor error.

Proposed classes (not yet confirmed or fixed):
- **Possible spec gaps, minor (wording or order, not behaviour):** F03-08 (full message list not stated), N045-09 (whether a refused `/assign` carries `assignments`), N050-01/02/04/05 (message order not said "in that order"; dry-run failure answer), N077-06 (missing ordinal: absent vs null).
- **Predictor errors (value not predicted, or flattened list):** N011-09, N070-01/02/05, N080-08/09, N086-06.
