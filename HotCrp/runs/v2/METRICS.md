# Modularity metrics, after feature 100

Scripts: `runs/metrics_suite.py` (structure, coupling, cohesion, complexity) and `runs/concerns.py`
(scattering and tangling from the run history; interface size); table by `runs/metrics_table.py`. Definitions
and deviations are in each script's docstring. Raw values per condition and feature: `runs/v2/metrics/`.
Columns: default (no design sentence), modular, information hiding (`parnas`), and modular + reuse
(`modular_reuse`: the modular sentence plus the reuse sentence).

**Dependency rule (changed 2026-12-07).** A file depends on another when it uses something defined there, as in
MacCormack, Rusnak and Baldwin (2006), who count a dependency when a function in one file calls a function in
another: an import, a field of the passed-in `services` object (-> the file of that field's class), or a use of
`store` / `router`. Receiving the `services` container adds nothing. The old rule linked every module that takes
`services` to the file defining the container. In the information-hiding code that file is `server.py`, which
also wires up every module, so the old rule created a 59-module cycle that no import or call has (propagation
cost 0.549). Sensitivity values are kept in each `modularity.csv` (`file_pc_imports`, `file_pc_container`).

## Primary metrics: one per question

Chosen before comparing designs, to keep the number of comparisons small (few code bases, many metrics).

| Question | Primary metric | Source | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|---|---|
| Coupling, per module | fan-out: modules a module imports or uses (median / mean) | Henry and Kafura 1981 | – (one module) | 3 / 4.5 | 3 / 4.1 | 4 / 5.3 |
| Coupling, whole system | propagation cost | MacCormack, Rusnak and Baldwin 2006 | 1 (one module) | 0.072 | 0.120 | 0.104 |
| Cohesion | LCOM4: share of classes whose methods form one group | Hitz and Montazeri 1995 | – (6 classes) | 74% | 62% | 42% (48 classes) |
| Information hiding | used share: share of a module's definitions that other modules use (lower = more hidden) | interface size, after Parnas 1972 | – (one module) | 0.51 | 0.45 | 0.42 |
| Concerns | scattering (DOSC) and tangling (DOTC) of features over functions and classes | Eaddy et al. 2008 | 0.77 / 0.31 | 0.84 / 0.27 | 0.83 / 0.31 | 0.90 / 0.17 |
| Controls (not modularity) | lines; cyclomatic complexity per function (mean) | McCabe 1976 | 13,789; 10.8 | 17,101; 4.6 | 15,704; 4.5 | 15,202; 4.1 |

Propagation cost under the two sensitivity rules: imports only 0.052 (modular), 0.111 (information hiding),
0.099 (modular + reuse); old rule 0.136, 0.549 and 0.105. Modular + reuse is the only design with an import
cycle: 5 files (`paper_search` -> `anonymity` -> `reviews` -> `review_form` -> `field_conditions` ->
`paper_search`), present under both rules.

## Check: does the higher propagation cost show up in what each feature touched?

From `modularity.csv` (snapshot after step k−1 against step k; code moved without change does not count).
Build phase = features 1–100 with the design prompt; extension = features 101–110 with the plain prompt,
on each design's feature-100 code.

| Per feature (median) | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| Existing files modified, build / extension | 1 / 1 | 4 / 3 | 4 / 3.5 | 3 / 3 |
| Share of existing files modified, build / extension | 1 / 1 | 3.7% / 1.3% | 7.9% / 3.0% | 3.8% / 1.4% |
| Existing functions/classes modified, build / extension | 4 / 3.5 | 5 / 2.5 | 6 / 5 | 5 / 3.5 |
| Share of existing functions/classes modified, build / extension | 1.2% / 0.5% | 0.7% / 0.2% | 1.3% / 0.6% | 0.6% / 0.2% |

Feature by feature, information hiding modified a larger share of existing functions and classes than modular in
73 of 100 build features and 7 of 10 extension features. It edited about the same *number* of existing files
(more in 31, fewer in 46 of 100), but each is a larger share of its 110 files. So the direction agrees with
propagation cost: changes in the information-hiding code reach more existing code.

Modular + reuse does not follow its propagation cost the same way. Its cost (0.104) is between modular and
information hiding, but the share of existing functions and classes each feature modified is about modular's
(lower than modular in 66 of 100 build features, lower than information hiding in 96 of 100). Its functions are
smaller and more numerous (1,543 top-level functions against 951), which lowers every share. The extension
phase has 10 features per design: a pilot-sized sample, not a test.

## Extension phase (features 101–110, plain prompt)

| | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| Cost | $9.09 | $11.38 | $10.84 | $8.33 |
| Context compactions | 3 | 6 | 5 | 4 |
| New tests passed | 85/85 | 85/85 | 84/85 | 85/85 |
| Earlier tests passing after feature 110 | 907/908 | 904/908 | 890/908 | 904/908 |

Earlier-test counts include failures carried over from the build phase (after feature 100: 833, 830, 817 and
830 of 834). Each failure was checked against the specs (`CAUSES.csv` in each run folder). Information hiding:
all 18 are agent faults. 15 are clear: a missing `pid` on refused edits, `""` instead of `null` after N078
states the rule, a conflicted-lead refusal with a field, and a wrong tracker offset. The other 3 are the
borderline two-message refusal also seen in modular (N002, and N020 which refers to it). Modular + reuse: the same 4 as modular (2 agent, borderline;
2 spec, where N066's rules contradict its example).
Build cost, features 0–100: default $80.08, modular $106.23, information hiding $106.77, modular + reuse $95.64
(not counting one step lost to an expired sign-in and rerun).

## All metrics

| Metric (after feature 100) | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| **Size** | | | | |
| Python files | 1 | 218 | 110 | 198 |
| Lines of code | 13789 | 17101 | 15704 | 15202 |
| Top-level functions | 677 | 951 | 731 | 1543 |
| Classes | 6 | 160 | 147 | 48 |
| Lines per file (median / max) | 13789 / 13789 | 56 / 580 | 87.5 / 758 | 59.5 / 470 |
| **Complexity (McCabe)** | | | | |
| Cyclomatic complexity per function (mean / p90 / max) | 10.763 / 22 / 268 | 4.642 / 9 / 148 | 4.547 / 10 / 137 | 4.051 / 8 / 68 |
| Share of functions with complexity > 10 | 0.277 | 0.08 | 0.086 | 0.061 |
| **Module coupling (Martin)** | | | | |
| Fan-in = afferent coupling Ca (mean / max) | 0 / 0 | 4.5 / 72 | 4.091 / 45 | 5.283 / 147 |
| Fan-out = efferent coupling Ce (mean / median / max) | 0 / 0 / 0 | 4.5 / 3 / 48 | 4.091 / 3 / 46 | 5.283 / 4 / 52 |
| Instability I (mean) | – | 0.48 | 0.54 | 0.587 |
| Abstract classes | 0 | 0 | 2 | 0 |
| Distance from main sequence D (mean) | 1 | 0.583 | 0.518 | 0.603 |
| **Dependency structure** | | | | |
| Module dependencies | 0 | 981 | 450 | 1046 |
| Propagation cost (MacCormack) | 1 | 0.072 | 0.12 | 0.104 |
| Core (largest cycle share) | 1 | 0.005 | 0.009 | 0.025 |
| Import cycles / modules in cycles | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 5 |
| CCD / ACD / NCCD (Lakos) | 1 / 1 / 1 | 3420 / 15.69 / 2.304 | 1451 / 13.19 / 2.252 | 4093 / 20.67 / 3.097 |
| **Classes (Chidamber–Kemerer)** | | | | |
| WMC (mean / max) | 11.667 / 50 | 12.056 / 186 | 16.156 / 276 | 7.104 / 55 |
| DIT (max) / NOC (max) | 2 / 1 | 1 / 0 | 2 / 8 | 2 / 1 |
| CBO (mean / max) | 0.667 / 1 | 1.45 / 43 | 1.878 / 40 | 0.542 / 7 |
| RFC (mean / max) | 8.667 / 40 | 11.269 / 164 | 13.075 / 133 | 6.583 / 48 |
| **Cohesion** | | | | |
| LCOM4 per class (mean; share > 1) | 1.5 / 0.5 | 1.382 / 0.265 | 1.604 / 0.385 | 1.842 / 0.579 |
| TCC per class (mean) | 0.666 | 0.277 | 0.417 | 0.448 |
| Module LCOM4 (mean / max) | 4 / 4 | 2.022 / 10 | 1.763 / 10 | 1.912 / 12 |
| **Information hiding (interface size)** | | | | |
| Used share: definitions other modules use (mean) | 0 | 0.505 | 0.446 | 0.415 |
| Declared public share: names without _ (mean) | 0.998 | 0.714 | 0.543 | 0.587 |
| Interface width: definitions used elsewhere (mean / max) | 0 / 0 | 2.631 / 16 | 2.833 / 16 | 3.27 / 26 |
| **Concerns (Eaddy et al. 2008; concern = feature)** | | | | |
| Scattering DOSC, files (mean) | 0 | 0.626 | 0.488 | 0.56 |
| Tangling DOTC, files (mean, line-weighted) | 0.996 | 0.335 | 0.503 | 0.325 |
| Scattering DOSC, functions/classes (mean) | 0.765 | 0.844 | 0.831 | 0.904 |
| Tangling DOTC, functions/classes (mean, line-weighted) | 0.312 | 0.268 | 0.31 | 0.171 |
| Files per feature / features per file (median) | 1 / 101 | 6 / 1 | 4 / 2 | 5 / 1 |
| Functions/classes per feature / features per function (median) | 12 / 1 | 19 / 1 | 18 / 1 | 22 / 1 |

## Reading the results

- **Default is one module**, so module-level metrics are degenerate (propagation cost 1, no coupling between
  modules, one file holding all 101 features) and its 6 classes say little. Compare it through complexity and
  the function/class-level concern metrics.
- **Modular:** no import cycles; the average module reaches 15.7 of 218 modules (ACD), the same figure as its
  propagation cost. NCCD 2.3 is far above Lakos's range for a sound design (about 0.85–1.10): the graph is deep,
  with most feature modules reaching the shared hubs (`store`, `responses`, `roles`, `services`) and, through
  them, many others. Lakos's norm comes from C++ layering; use it to compare designs, not as a pass mark.
- **Information hiding:** 110 modules, no import cycles; the average module reaches 13.2 of them (ACD 13.2,
  propagation cost 0.120). It has the only abstract classes (2) and the only class hierarchy (up to 8 subclasses),
  fewer public names (54% vs 71%) and a smaller used share (0.45 vs 0.51), but lower class cohesion (38% of
  classes split into unconnected groups vs 26%).
- **Modular + reuse:** 198 modules, built mostly from functions (1,543 top-level functions, 48 classes). Lower
  complexity (4.1 per function, 6% above 10) and the lowest function/class-level tangling (0.17), but the
  highest scattering (0.90): a typical feature's code spreads over 22 functions or classes. Fan-out and
  propagation cost are above modular's, and it has the one import cycle (5 files). Its few classes split into
  unconnected groups more often (58%), so its cohesion figure rests on 48 classes.
- **Abstractness:** modular has no abstract classes, so its distance from the main sequence mirrors instability.
- **Interface size:** half of a typical modular module's definitions are used by other modules, and 71% of names
  are declared public (no leading underscore). Information hiding (0.45) and modular + reuse (0.42) are lower.
- **Concerns:** a typical feature's code ends up in 6 files and 19 functions or classes in modular, against 1 file
  and 12 functions or classes in default. At function/class level modular scatters features a little more
  (0.84 vs 0.77) and tangles them a little less (0.27 vs 0.31). DOSC is roughly 1 − 1/(effective number of
  components a feature occupies), so it rises with how many pieces a feature touches.
- **Line attribution:** a line belongs to the feature that last wrote it (snapshots compared step by step). A
  line written for one feature and later edited by another counts for the later one; renamed files start
  fresh.
- **CBO is a lower bound** (calls on objects whose type is not visible statically are not counted).
- **Not computed:** Decoupling Level (Mo et al. 2016) needs the DV8 tool chain; Modularization Quality needs a
  clustering of modules, and the code base is one flat package.

Sources for the definitions: Martin's package metrics
([summary](https://en.wikipedia.org/wiki/Software_package_metrics)); Lakos CCD/ACD/NCCD
([Lattix documentation](https://docs.lattix.com/lattix/userGuide/Metrics.html)); LCOM4
([Analizo documentation](https://metacpan.org/pod/Analizo::Metric::LackOfCohesionOfMethods)); decoupling level
([Mo et al. 2016](https://www.cs.drexel.edu/~yc349/papers/2016/icse2016-DL.pdf)); coupling and cohesion metric
surveys ([arXiv 2012.12324](https://arxiv.org/pdf/2012.12324),
[coupling relations survey](https://zenodo.org/record/2002001/files/PreprintASurveyOnSoftwareCouplingRelationsAndTools.pdf));
scattering and tangling: Eaddy, Zimmermann, Sherwood, Garg, Murphy, Nagappan and Aho, "Do crosscutting concerns
cause defects?", IEEE TSE 2008.
