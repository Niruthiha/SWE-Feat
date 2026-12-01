# Coder A findings (recorded from coder A's final report; written blind to outcomes, outcomes checked after)

Pairs (localized units vs scattered units): P01 FB sphinx(3)/seaborn(16); P02 FB astropy(4)/mlflow(32); P03 FB pandas formats(33)/pandas describe(66); P04 SWE-Pro protonmail 32ff(1)/protonmail bf2e(7); P05 SWE-Pro qutebrowser(1)/protonmail f080(10); P06 SWE-Pro element-web(1)/protonmail 8be4(65); P07 DS mobly(4)/python-statemachine(23); P08 DS dateutil(5)/helm(28); P09 DS csstree(4)/dynamodb-toolbox(92); P10 DS dasel(4)/valibot(40). Tertiles as equal as possible, extra run to lower tertiles.

Strategy types: A pinpoint patch; B single-module deep dive; C contained construction (design-first, new file, <=1 hookup); D hub-and-spoke (survey, core, then layer-by-layer wiring); E usage-driven sweep (usage grep = worklist, type-checker confirms); F inventory-driven restoration (whole-package scans list what is missing); G sibling replication (secondary only here).
Localized: A1, B5, C3, F1. Scattered: D4, E3, F3. No scattered run is A/B/C; no localized run is D/E.

1. A separate wiring step is the clearest marker of scatter: all 10 scattered runs vs 2/10 localized. Scatter adds an activity; it is not the localized approach repeated.
2. Where the worklist of change sites comes from depends on the benchmark: FB discovered (ImportError/surprise -> linter/gap scans); SWE-Pro derived from grep-able prompt identifiers, completeness by tsc; DS planned (explicit layer plan vs one-file design).
3. Scatter: more tool calls in 9/10 pairs; verification interleaved per layer 7/10 vs 5/10; course changes 21 vs 16 (scattered after cross-module failures; localized after self-review/probes); sibling replication secondary in 5 of 6 cases on the scattered side.
4. Constant: scripted exact-string edits; git stash baseline to separate pre-existing failures; FB reference-copy search then recall + tests; final reports list what was left undone instead of doing it.
5. Scatter is partly the agent's choice: P06-L built a central module and declined to wire it into components; P05-S changed Mail only though its survey found four more apps with the same pattern.
6. Caveats: P03-L has 33 units; P07-L a0_lines 54 vs +622 in its own diffstat (a0 may undercount committed DS work); P05-L edited existing test expectations.
Post hoc: round-0 pass 8/10 in each role; no strategy type predicts failure; scattered run cost more in all 10 pairs ($27.48 vs $15.47, ~1.8x); P10-S passed in working tree but committed state fails; P08-S regression from wiring into shared coalescing, agent attributed failures to network/flakiness.
