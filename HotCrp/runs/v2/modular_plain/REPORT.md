# Per-feature report: v2/modular_plain

10 feature steps; agent cost $11.38; tool calls 311; compactions 6.
Code passed 100k tokens at k=101 (N095) and 150k at k=101 (N095).
Final grading (after the last step): 4 failing tests: agent 2, spec 2, test 0, unreviewed 0.
Share of the existing code the agent read per step: median 0.06.
Dropped tests (not graded): N101-05, N101-07.

A step "fails" if any graded test (new or earlier) fails after it. Causes come from CAUSES.csv (reviewed by hand): **agent** (the spec states the behaviour; the code does not do it), **spec** (the spec is missing, wrong or misleading), **test** (the test relies on behaviour no spec states, or is otherwise invalid).

![cost per feature](cost_chart.svg)

| k | feature | cost $ | tool calls | compactions | new tests | result | fails: agent / spec / test / unrev. | code lines | code tokens | share of code read |
|---|---|---|---|---|---|---|---|---|---|---|
| 101 | N095 | 1.71 | 43 | 1 | 9/9 | fail | 2 / 2 / 0 / 0 | 21102 | 204863 | 0.098 |
| 102 | N096 | 0.72 | 16 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 21308 | 206847 | 0.063 |
| 103 | N097 | 0.65 | 17 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 21518 | 208934 | 0.054 |
| 104 | N098 | 2.10 | 53 | 2 | 9/9 | fail | 2 / 2 / 0 / 0 | 21838 | 212035 | 0.129 |
| 105 | N099 | 0.55 | 22 | 0 | 6/6 | fail | 2 / 2 / 0 / 0 | 21932 | 213072 | 0.042 |
| 106 | N100 | 0.74 | 21 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 22160 | 215223 | 0.05 |
| 107 | N101 | 0.55 | 18 | 0 | 7/7 | fail | 2 / 2 / 0 / 0 | 22289 | 216612 | 0.017 |
| 108 | N102 | 2.31 | 66 | 2 | 9/9 | fail | 2 / 2 / 0 / 0 | 22616 | 219955 | 0.119 |
| 109 | N103 | 0.59 | 17 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 22804 | 222024 | 0.032 |
| 110 | N104 | 1.48 | 38 | 1 | 9/9 | fail | 2 / 2 / 0 / 0 | 23070 | 224621 | 0.084 |
