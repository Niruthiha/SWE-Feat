# Modularity metrics, after feature 100

Scripts: `runs/metrics_suite.py` (structure, coupling, cohesion, complexity) and `runs/concerns.py`
(scattering and tangling from the run history; interface size); table by `runs/metrics_table.py`. Definitions
and deviations are in each script's docstring. Raw values per condition and feature: `runs/v2/metrics/`.
Information hiding (`parnas`) gets the same three commands at feature 100:
`metrics_suite.py v2/parnas 100`, `concerns.py v2/parnas 100`, `metrics_table.py 100 v2/default v2/modular v2/parnas`.

## Primary metrics: one per question

Chosen before comparing designs, to keep the number of comparisons small (few code bases, many metrics).

| Question | Primary metric | Source | default | modular |
|---|---|---|---|---|
| Coupling, per module | fan-out: modules a module imports or uses (median / mean) | Henry and Kafura 1981 (counted on imports) | – (one module) | 3 / 4.8 |
| Coupling, whole system | propagation cost | MacCormack, Rusnak and Baldwin 2006 | 1 (one module) | 0.136 |
| Cohesion | LCOM4: share of classes whose methods form one group | Hitz and Montazeri 1995 | – (6 classes) | 74% |
| Information hiding | used share: share of a module's definitions that other modules use (lower = more hidden) | interface size, after Parnas 1972 | – (one module) | 0.51 |
| Concerns | scattering (DOSC) and tangling (DOTC) of features over functions and classes | Eaddy et al. 2008 | 0.77 / 0.31 | 0.84 / 0.27 |
| Controls (not modularity) | lines; cyclomatic complexity per function (mean) | McCabe 1976 | 13,789; 10.8 | 17,101; 4.6 |

The function/class level is the only level at which all designs can be compared for concerns: default is a
single file, so its file-level scattering is 0 and its tangling is total by construction.

## All metrics

| Metric (after feature 100) | default | modular |
|---|---|---|
| **Size** | | |
| Python files | 1 | 218 |
| Lines of code | 13789 | 17101 |
| Top-level functions | 677 | 951 |
| Classes | 6 | 160 |
| Lines per file (median / max) | 13789 / 13789 | 56 / 580 |
| **Complexity (McCabe)** | | |
| Cyclomatic complexity per function (mean / p90 / max) | 10.763 / 22 / 268 | 4.642 / 9 / 148 |
| Share of functions with complexity > 10 | 0.277 | 0.08 |
| **Module coupling (Martin)** | | |
| Fan-in = afferent coupling Ca (mean / max) | 0 / 0 | 4.817 / 77 |
| Fan-out = efferent coupling Ce (mean / median / max) | 0 / 0 / 0 | 4.817 / 3 / 48 |
| Instability I (mean) | – | 0.485 |
| Abstract classes | 0 | 0 |
| Distance from main sequence D (mean) | 1 | 0.587 |
| **Dependency structure** | | |
| Module dependencies | 0 | 1050 |
| Propagation cost (MacCormack) | 1 | 0.136 |
| Core (largest cycle share) | 1 | 0.005 |
| Import cycles / modules in cycles | 0 / 0 | 0 / 0 |
| CCD / ACD / NCCD (Lakos) | 1 / 1 / 1 | 6447 / 29.57 / 4.342 |
| **Classes (Chidamber–Kemerer)** | | |
| WMC (mean / max) | 11.667 / 50 | 12.056 / 186 |
| DIT (max) / NOC (max) | 2 / 1 | 1 / 0 |
| CBO (mean / max) | 0.667 / 1 | 1.45 / 43 |
| RFC (mean / max) | 8.667 / 40 | 11.269 / 164 |
| **Cohesion** | | |
| LCOM4 per class (mean; share > 1) | 1.5 / 0.5 | 1.382 / 0.265 |
| TCC per class (mean) | 0.666 | 0.277 |
| Module LCOM4 (mean / max) | 4 / 4 | 2.022 / 10 |
| **Information hiding (interface size)** | | |
| Used share: definitions other modules use (mean) | 0 | 0.505 |
| Declared public share: names without _ (mean) | 0.998 | 0.714 |
| Interface width: definitions used elsewhere (mean / max) | 0 / 0 | 2.631 / 16 |
| **Concerns (Eaddy et al. 2008; concern = feature)** | | |
| Scattering DOSC, files (mean) | 0 | 0.626 |
| Tangling DOTC, files (mean, line-weighted) | 0.996 | 0.335 |
| Scattering DOSC, functions/classes (mean) | 0.765 | 0.844 |
| Tangling DOTC, functions/classes (mean, line-weighted) | 0.312 | 0.268 |
| Files per feature / features per file (median) | 1 / 101 | 6 / 1 |
| Functions/classes per feature / features per function (median) | 12 / 1 | 19 / 1 |

## Reading the results

- **Default is one module**, so module-level metrics are degenerate (propagation cost 1, no coupling between
  modules, one file holding all 101 features) and its 6 classes say little. Compare it through complexity and
  the function/class-level concern metrics.
- **Modular:** no import cycles; the average module reaches 29.6 of 218 modules (ACD), the same figure as its
  propagation cost. NCCD 4.3 is far above Lakos's range for a sound design (about 0.85–1.10): the graph is deep,
  with most feature modules reaching the shared hubs (`store`, `responses`, `roles`, `services`) and, through
  them, many others. Lakos's norm comes from C++ layering; use it to compare designs, not as a pass mark.
- **No abstract classes** in either design, so abstractness is 0 and distance from the main sequence mirrors
  instability; it becomes informative only if information hiding introduces interfaces.
- **Interface size:** half of a typical modular module's definitions are used by other modules, and 71% of names
  are declared public (no leading underscore). For information hiding we expect a smaller used share.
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
