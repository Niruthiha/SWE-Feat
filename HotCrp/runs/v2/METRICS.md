# Standard modularity metrics, after feature 100

Computed by `runs/metrics_suite.py` (definitions and deviations in its docstring); table by `runs/metrics_table.py`.
Raw values per condition and feature in `runs/v2/metrics/`. Information hiding (`parnas`) will be added at
feature 100 with the same scripts: `python3 metrics_suite.py v2/parnas 100`, then
`python3 metrics_table.py 100 v2/default v2/modular v2/parnas`.

## Which metrics, and why

| Family | Metrics | Source |
|---|---|---|
| Size | files, lines, functions, classes | – |
| Complexity | cyclomatic complexity per function | McCabe 1976 |
| Module coupling | afferent Ca, efferent Ce, instability I, abstractness A, distance from the main sequence D | Martin 2002 (*Agile Software Development*), applied per module |
| Dependency structure | propagation cost, core | MacCormack, Rusnak and Baldwin 2006 |
| | cycles; CCD, ACD, NCCD | Lakos 1996 (*Large-Scale C++ Software Design*) |
| Class design | WMC, DIT, NOC, CBO, RFC | Chidamber and Kemerer 1994 |
| Cohesion | LCOM4; TCC | Hitz and Montazeri 1995; Bieman and Kang 1995 |

Not computed: Decoupling Level (Mo et al., ICSE 2016) needs the DV8 design-rule-hierarchy tool chain;
Modularization Quality (Mancoridis et al.) needs a clustering of modules, and this code base is one flat package.

## Results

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
| Afferent coupling Ca (mean / max) | 0 / 0 | 4.817 / 77 |
| Efferent coupling Ce (mean / max) | 0 / 0 | 4.817 / 48 |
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

## Reading the table

- **Default is one module.** Its module-level metrics are degenerate (one node: propagation cost 1, no
  coupling between modules) and it has only 6 classes, so the class metrics describe almost nothing. Its
  comparable signals are complexity (functions are about twice as complex: mean 10.8 vs 4.6; 28% above 10 vs
  8%) and module cohesion (its single file falls into 4 unrelated groups of functions).
- **Modular has no import cycles at all**, and the average module reaches 29.6 of 218 modules (ACD); that is
  the same as its propagation cost, 0.136.
- **NCCD 4.3 is far above Lakos's range for a sound design (about 0.85–1.10).** The dependency graph is deep
  rather than flat: most feature modules reach the shared hub modules (`store`, `responses`, `roles`,
  `services`) and, through them, many others. Lakos's norm comes from C++ component layering, so read it as
  a relative measure between designs, not as a pass mark.
- **No abstract classes** (nothing derives from ABC or Protocol, no abstract methods), so abstractness is 0 and
  D only mirrors instability (D = 1 − I). It will matter if the information-hiding design introduces
  interfaces.
- **Cohesion:** 74% of modular's classes with two or more methods are cohesive (LCOM4 = 1), but TCC is low
  (0.28): methods of a class seldom share attributes directly; many classes are thin wrappers over the shared
  store.
- **CBO is a lower bound** (strict: calls on objects whose type is not visible statically are not counted).

Sources consulted for definitions: Martin's package metrics
([summary](https://en.wikipedia.org/wiki/Software_package_metrics)); Lakos CCD/ACD/NCCD
([Lattix documentation](https://docs.lattix.com/lattix/userGuide/Metrics.html)); LCOM4
([Analizo documentation](https://metacpan.org/pod/Analizo::Metric::LackOfCohesionOfMethods)); decoupling level
([Mo et al. 2016](https://www.cs.drexel.edu/~yc349/papers/2016/icse2016-DL.pdf)); coupling/cohesion metric
surveys ([arXiv 2012.12324](https://arxiv.org/pdf/2012.12324),
[coupling relations survey](https://zenodo.org/record/2002001/files/PreprintASurveyOnSoftwareCouplingRelationsAndTools.pdf)).
