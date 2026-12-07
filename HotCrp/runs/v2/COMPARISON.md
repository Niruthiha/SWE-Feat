# Default vs modular, spec version 2, features 0–100

Both designs built the same features in the same order with the same specs (v2), tests, model (claude-opus-5-5), CLI (2.1.310) and 100k context window; only the design sentence in the prompt differs. The default run went on to feature 110; the modular run was stopped after feature 100 (user decision), so every number here covers features 0–100 for both.

**Run notes.** Steps set aside and rerun from the previous step's snapshot (kept in the run folders): default 47–54 and modular 76 (sign-in expired; the agent never ran), modular 98 (stopped by hand during grading). Default steps 0–46 ran under machinery freeze a45c9070, all later steps under d01d3a45 (only the run driver changed: a stop on sign-in failure).

## 1. Cost and effort

| | default | modular | modular vs default |
|---|---|---|---|
| agent cost ($) | 80.08 | 106.23 | +33% |
| tool calls | 2023 | 2669 | +32% |
| compactions | 32 | 59 | +84% |
| code lines after the last feature | 15443 | 20666 | +34% |
| code tokens after the last feature | 146900 | 201376 | +37% |
| Python files after the last feature | 1 | 218 | |
| share of the existing code read per feature (median) | 0.15 | 0.10 | |

## 2. Failures by cause

Every failing test was checked against the specs (and later specs) before a cause was given; notes in `v2/<cond>/CAUSES.csv`.

| | default | modular |
|---|---|---|
| failing tests after the last feature | 1 | 4 |
| … agent | 1 | 2 |
| … spec | 0 | 2 |
| … test | 0 | 0 |
| tests that failed at any step | 3 | 6 |
| … agent / spec | 3 / 0 | 4 / 2 |
| features with a failing new test | 2 | 3 |

## 3. After the code passed 100k tokens

Code passed 100k tokens at feature 66 (default) and 49 (modular); 150k at – (feature 102, after this range) and 71.

| features | design | cost per feature ($) | tool calls per feature | compactions per feature | share of code read (median) | lines read (median) |
|---|---|---|---|---|---|---|
| before 100k (< 66) | default | 0.67 | 15.5 | 0.18 | 0.222 | 873 |
| after 100k (≥ 66) | default | 1.03 | 28.6 | 0.57 | 0.096 | 1221 |
| before 100k (< 49) | modular | 0.81 | 18.5 | 0.31 | 0.159 | 1123 |
| after 100k (≥ 49) | modular | 1.28 | 33.9 | 0.85 | 0.077 | 1208 |
| 66–100: both above 100k | default | 1.03 | 28.6 | 0.57 | 0.096 | 1221 |
| 66–100: both above 100k | modular | 1.37 | 37.0 | 1.00 | 0.068 | 1249 |

Features 66–100 are the same features with both code bases above 100k tokens. Later features are also larger, so a before/after split mixes code size with feature difficulty; the same-features rows do not.

## 4. Is the modular code more modular?

Static measures from `measure_modularity.py` (method and limits in its docstring). **Propagation cost**: the share of pairs of parts (u, v) where a change to v can reach u through dependencies (MacCormack, Rusnak and Baldwin 2006); lower means a change reaches fewer parts. **Core**: the largest group of mutually dependent parts, as a share of all parts. The default design keeps its code in one file, so its file graph has one node; the comparable graph is the one between top-level functions and classes ("definitions"). Strict ignores calls on other objects (`obj.m()`); lenient links them when only one class defines the method.

| after feature | design | files | definitions | file propagation cost | definition propagation cost (strict / lenient) | definition core (strict) |
|---|---|---|---|---|---|---|
| 25 | default | 1 | 194 | 1.000 | 0.072 / 0.072 | 0.031 |
| 25 | modular | 65 | 342 | 0.154 | 0.020 / 0.024 | 0.003 |
| 50 | default | 1 | 359 | 1.000 | 0.046 / 0.046 | 0.017 |
| 50 | modular | 115 | 607 | 0.098 | 0.014 / 0.022 | 0.005 |
| 75 | default | 1 | 532 | 1.000 | 0.039 / 0.039 | 0.011 |
| 75 | modular | 167 | 887 | 0.084 | 0.010 / 0.017 | 0.003 |
| 100 | default | 1 | 683 | 1.000 | 0.072 / 0.072 | 0.057 |
| 100 | modular | 218 | 1111 | 0.072 | 0.009 / 0.020 | 0.003 |

**At matched code size** (propagation cost tends to fall as a graph grows, and the modular code is larger; here steps are grouped by code size in tokens, and the mean over the steps of each design in the band is shown):

| code size (tokens) | default: steps, definition PC strict / lenient | modular: steps, definition PC strict / lenient |
|---|---|---|
| 25k–50k | 19, 0.065 / 0.065 | 14, 0.023 / 0.026 |
| 50k–75k | 17, 0.053 / 0.053 | 13, 0.017 / 0.026 |
| 75k–100k | 13, 0.043 / 0.043 | 11, 0.016 / 0.025 |
| 100k–125k | 16, 0.040 / 0.040 | 10, 0.013 / 0.020 |
| 125k–150k | 19, 0.066 / 0.066 | 12, 0.011 / 0.017 |
| 150k–175k | – | 16, 0.010 / 0.020 |

**What each feature changed** (from the code before to the code after the step; features 1–100):

| | default | modular |
|---|---|---|
| existing definitions modified, share (median) | 0.012 | 0.007 |
| existing definitions modified, share (mean) | 0.020 | 0.016 |
| existing definitions modified, count (median) | 4.0 | 5.0 |
| definitions added (median) | 5.0 | 11.0 |
| existing files modified, share (median) | 1.000 | 0.037 |
| existing files modified, count (median) | 1.0 | 4.0 |
| files added (median) | 0.0 | 2.0 |

Limits: static analysis of Python only; dynamic dispatch, `getattr` and registries are not seen. A file depends on another when it uses something defined there (MacCormack, Rusnak and Baldwin 2006): an import, a field of the passed-in `services` object (-> the file of that field's class), or a use of `store` / `router`. Receiving the `services` container itself adds no dependency (rule changed 2026-12-07; the imports-only and old-rule values are in modularity.csv as file_pc_imports and file_pc_container).

