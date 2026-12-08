# Per-feature report: v2/parnas_plain

10 feature steps; agent cost $10.84; tool calls 299; compactions 5.
Code passed 100k tokens at k=101 (N095) and 150k at k=101 (N095).
Final grading (after the last step): 18 failing tests: agent 18, spec 0, test 0, unreviewed 0.
Share of the existing code the agent read per step: median 0.06.
Dropped tests (not graded): N101-05, N101-07.

A step "fails" if any graded test (new or earlier) fails after it. Causes come from CAUSES.csv (reviewed by hand): **agent** (the spec states the behaviour; the code does not do it), **spec** (the spec is missing, wrong or misleading), **test** (the test relies on behaviour no spec states, or is otherwise invalid).

![cost per feature](cost_chart.svg)

| k | feature | cost $ | tool calls | compactions | new tests | result | fails: agent / spec / test / unrev. | code lines | code tokens | share of code read |
|---|---|---|---|---|---|---|---|---|---|---|
| 101 | N095 | 0.91 | 16 | 0 | 9/9 | fail | 17 / 0 / 0 / 0 | 19267 | 187348 | 0.068 |
| 102 | N096 | 0.60 | 14 | 0 | 9/9 | fail | 17 / 0 / 0 / 0 | 19475 | 189200 | 0.062 |
| 103 | N097 | 0.99 | 33 | 0 | 9/9 | fail | 17 / 0 / 0 / 0 | 19743 | 191613 | 0.058 |
| 104 | N098 | 2.38 | 69 | 2 | 9/9 | fail | 17 / 0 / 0 / 0 | 20082 | 194713 | 0.164 |
| 105 | N099 | 0.98 | 35 | 0 | 6/6 | fail | 17 / 0 / 0 / 0 | 20211 | 196016 | 0.056 |
| 106 | N100 | 0.55 | 15 | 0 | 8/9 | fail | 18 / 0 / 0 / 0 | 20452 | 198192 | 0.049 |
| 107 | N101 | 0.46 | 14 | 0 | 7/7 | fail | 18 / 0 / 0 / 0 | 20580 | 199559 | 0.03 |
| 108 | N102 | 1.88 | 52 | 2 | 9/9 | fail | 18 / 0 / 0 / 0 | 20882 | 202363 | 0.144 |
| 109 | N103 | 0.54 | 13 | 0 | 9/9 | fail | 18 / 0 / 0 / 0 | 21106 | 204651 | 0.045 |
| 110 | N104 | 1.55 | 38 | 1 | 9/9 | fail | 18 / 0 / 0 / 0 | 21425 | 207550 | 0.106 |
