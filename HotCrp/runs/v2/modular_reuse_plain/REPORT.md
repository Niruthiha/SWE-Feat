# Per-feature report: v2/modular_reuse_plain

10 feature steps; agent cost $8.33; tool calls 212; compactions 4.
Code passed 100k tokens at k=101 (N095) and 150k at k=101 (N095).
Final grading (after the last step): 4 failing tests: agent 2, spec 2, test 0, unreviewed 0.
Share of the existing code the agent read per step: median 0.06.
Dropped tests (not graded): N101-05, N101-07.

A step "fails" if any graded test (new or earlier) fails after it. Causes come from CAUSES.csv (reviewed by hand): **agent** (the spec states the behaviour; the code does not do it), **spec** (the spec is missing, wrong or misleading), **test** (the test relies on behaviour no spec states, or is otherwise invalid).

![cost per feature](cost_chart.svg)

| k | feature | cost $ | tool calls | compactions | new tests | result | fails: agent / spec / test / unrev. | code lines | code tokens | share of code read |
|---|---|---|---|---|---|---|---|---|---|---|
| 101 | N095 | 0.75 | 17 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 19588 | 181455 | 0.07 |
| 102 | N096 | 0.56 | 16 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 19772 | 183286 | 0.044 |
| 103 | N097 | 0.61 | 15 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 19967 | 185381 | 0.058 |
| 104 | N098 | 1.83 | 43 | 2 | 9/9 | fail | 2 / 2 / 0 / 0 | 20255 | 187698 | 0.134 |
| 105 | N099 | 0.59 | 18 | 0 | 6/6 | fail | 2 / 2 / 0 / 0 | 20318 | 188422 | 0.057 |
| 106 | N100 | 0.63 | 17 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 20504 | 190098 | 0.038 |
| 107 | N101 | 0.55 | 15 | 0 | 7/7 | fail | 2 / 2 / 0 / 0 | 20648 | 191447 | 0.02 |
| 108 | N102 | 1.18 | 34 | 1 | 9/9 | fail | 2 / 2 / 0 / 0 | 20911 | 194158 | 0.075 |
| 109 | N103 | 0.52 | 12 | 0 | 9/9 | fail | 2 / 2 / 0 / 0 | 21153 | 196668 | 0.034 |
| 110 | N104 | 1.12 | 25 | 1 | 9/9 | fail | 2 / 2 / 0 / 0 | 21449 | 199229 | 0.084 |
