## Descriptives and collinearity (Spearman)

| bench | side | n | single-file share | rho(lines,files) | rho(lines,meandist) | rho(files,meandist) | n with import dist | rho(files,imphops) | rho(meandist,imphops) |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | 21 | 0.05 | 0.75 | 0.33 | 0.45 | 21 | 0.57 | 0.64 |
| featurebench | reference | 21 | 0.00 | 0.74 | 0.26 | 0.38 | 21 | 0.53 | 0.60 |
| swebench_pro | agent r0 | 61 | 0.52 | 0.34 | 0.31 | 0.85 | 0 |  |  |
| swebench_pro | reference | 61 | 0.23 | 0.30 | -0.04 | 0.69 | 0 |  |  |
| deepswe | agent r0 | 50 | 0.02 | 0.37 | 0.22 | 0.33 | 45 | 0.41 | 0.28 |
| deepswe | reference | 50 | 0.02 | 0.19 | -0.04 | 0.29 | 45 | 0.30 | 0.39 |

Medians per benchmark:

| index | deepswe | featurebench | swebench_pro |
|---|---|---|---|
| a0_files | 5.0 | 11.0 | 1.0 |
| a0_units | 11.0 | 19.0 | 3.0 |
| a0_dirs | 3.0 | 5.0 | 1.0 |
| a0_mods | 2.0 | 3.0 | 1.0 |
| a0_dist_mean | 1.59 | 1.88 | 0.0 |
| a0_dist_max | 3.0 | 3.0 | 0.0 |
| a0_imp_mean | 1.53 | 1.73 | nan |
| g_files | 6.0 | 11.0 | 3.0 |
| g_units | 12.5 | 23.0 | 6.0 |
| g_dirs | 3.0 | 5.0 | 3.0 |
| g_dist_mean | 1.37 | 1.88 | 2.0 |
| g_imp_mean | 1.47 | 1.73 | nan |
| tool_calls | 30.0 | 40.0 | 9.0 |
| n_search | 16.0 | 26.0 | 5.0 |
| files_read | 13.0 | 24.0 | 3.0 |
| cost_r0 | 1.53 | 1.55 | 0.32 |

Agent round-0 diff vs reference: share of runs with the same number of files AND the same mean directory distance (proxy for an identical file set): featurebench 0.90, swebench_pro 0.34, deepswe 0.22; Spearman(agent files, reference files): featurebench 0.95, swebench_pro 0.56, deepswe 0.82


### C1. Spearman partial correlation with tool_calls (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.77 [+0.46,+0.92] q=0.000* | +0.30 [+0.04,+0.54] q=0.043* | +0.38 [+0.08,+0.61] q=0.023* |
| units (hunk contexts) | number ctrl lines | +0.63 [+0.19,+0.89] q=0.008* | +0.52 [+0.28,+0.69] q=0.001* | +0.51 [+0.22,+0.72] q=0.002* |
| hunks | number ctrl lines | +0.54 [-0.03,+0.89] q=0.024* | +0.49 [+0.26,+0.66] q=0.001* | +0.49 [+0.20,+0.72] q=0.003* |
| directories | number ctrl lines | +0.83 [+0.59,+0.94] q=0.000* | +0.32 [+0.06,+0.55] q=0.036* | +0.32 [+0.04,+0.54] q=0.066 |
| level-2 modules | number ctrl lines | +0.63 [+0.27,+0.83] q=0.008* | +0.34 [+0.11,+0.54] q=0.033* | +0.05 [-0.27,+0.34] q=0.891 |
| new defs | number ctrl lines | -0.25 [-0.59,+0.42] q=0.310 | -0.26 [-0.48,-0.00] q=0.084 | +0.19 [-0.15,+0.49] q=0.325 |
| mean dir distance | distance ctrl lines | +0.60 [+0.11,+0.84] q=0.011* | +0.28 [+0.01,+0.51] q=0.068 | +0.31 [+0.04,+0.54] q=0.076 |
| max dir distance | distance ctrl lines | +0.83 [+0.59,+0.93] q=0.000* | +0.28 [+0.03,+0.51] q=0.060 | +0.35 [+0.08,+0.57] q=0.038* |
| dir subtree span (log) | distance ctrl lines | +0.82 [+0.48,+0.93] q=0.000* | +0.31 [+0.05,+0.53] q=0.042* | +0.41 [+0.17,+0.61] q=0.013* |
| cross-module pair share | distance ctrl lines | +0.49 [+0.00,+0.80] q=0.045* | +0.31 [+0.08,+0.51] q=0.042* | -0.03 [-0.31,+0.25] q=0.951 |
| mean import hops | distance ctrl lines | +0.72 [+0.46,+0.88] q=0.001* | n/a | +0.03 [-0.28,+0.33] q=0.951 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | +0.01 [-0.35,+0.38] q=0.985 |

### C1. Spearman partial correlation with searches (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.80 [+0.47,+0.95] q=0.000* | +0.31 [+0.03,+0.54] q=0.042* | +0.46 [+0.18,+0.68] q=0.005* |
| units (hunk contexts) | number ctrl lines | +0.61 [+0.13,+0.86] q=0.010* | +0.50 [+0.28,+0.67] q=0.001* | +0.54 [+0.27,+0.75] q=0.001* |
| hunks | number ctrl lines | +0.54 [-0.04,+0.87] q=0.023* | +0.49 [+0.28,+0.67] q=0.001* | +0.42 [+0.10,+0.67] q=0.011* |
| directories | number ctrl lines | +0.85 [+0.62,+0.93] q=0.000* | +0.33 [+0.05,+0.56] q=0.033* | +0.34 [+0.08,+0.58] q=0.044* |
| level-2 modules | number ctrl lines | +0.58 [+0.23,+0.82] q=0.013* | +0.33 [+0.09,+0.54] q=0.033* | +0.17 [-0.12,+0.43] q=0.393 |
| new defs | number ctrl lines | -0.23 [-0.58,+0.41] q=0.332 | -0.23 [-0.48,+0.03] q=0.142 | +0.02 [-0.30,+0.32] q=0.975 |
| mean dir distance | distance ctrl lines | +0.63 [+0.13,+0.85] q=0.008* | +0.30 [+0.05,+0.52] q=0.043* | +0.39 [+0.14,+0.58] q=0.021* |
| max dir distance | distance ctrl lines | +0.86 [+0.59,+0.94] q=0.000* | +0.30 [+0.06,+0.53] q=0.043* | +0.44 [+0.22,+0.63] q=0.007* |
| dir subtree span (log) | distance ctrl lines | +0.84 [+0.53,+0.95] q=0.000* | +0.33 [+0.08,+0.55] q=0.033* | +0.52 [+0.30,+0.70] q=0.001* |
| cross-module pair share | distance ctrl lines | +0.48 [-0.01,+0.79] q=0.049* | +0.31 [+0.06,+0.52] q=0.042* | +0.08 [-0.20,+0.35] q=0.778 |
| mean import hops | distance ctrl lines | +0.72 [+0.44,+0.88] q=0.001* | n/a | -0.01 [-0.31,+0.29] q=0.985 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | +0.10 [-0.24,+0.39] q=0.720 |

### C1. Spearman partial correlation with files_read (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.80 [+0.50,+0.93] q=0.000* | +0.45 [+0.19,+0.66] q=0.002* | +0.61 [+0.38,+0.80] q=0.000* |
| units (hunk contexts) | number ctrl lines | +0.65 [+0.23,+0.84] q=0.006* | +0.52 [+0.29,+0.70] q=0.001* | +0.59 [+0.34,+0.78] q=0.000* |
| hunks | number ctrl lines | +0.61 [+0.10,+0.84] q=0.010* | +0.49 [+0.27,+0.67] q=0.001* | +0.51 [+0.20,+0.75] q=0.002* |
| directories | number ctrl lines | +0.81 [+0.58,+0.93] q=0.000* | +0.38 [+0.11,+0.60] q=0.013* | +0.52 [+0.29,+0.70] q=0.001* |
| level-2 modules | number ctrl lines | +0.62 [+0.29,+0.84] q=0.009* | +0.29 [+0.02,+0.53] q=0.053 | +0.16 [-0.14,+0.45] q=0.409 |
| new defs | number ctrl lines | -0.30 [-0.63,+0.30] q=0.217 | -0.09 [-0.34,+0.18] q=0.538 | +0.01 [-0.33,+0.33] q=0.980 |
| mean dir distance | distance ctrl lines | +0.61 [+0.18,+0.86] q=0.010* | +0.33 [+0.06,+0.55] q=0.033* | +0.37 [+0.09,+0.59] q=0.030* |
| max dir distance | distance ctrl lines | +0.84 [+0.59,+0.95] q=0.000* | +0.33 [+0.07,+0.55] q=0.033* | +0.47 [+0.22,+0.67] q=0.003* |
| dir subtree span (log) | distance ctrl lines | +0.81 [+0.48,+0.94] q=0.000* | +0.38 [+0.12,+0.58] q=0.013* | +0.55 [+0.34,+0.71] q=0.001* |
| cross-module pair share | distance ctrl lines | +0.45 [-0.00,+0.74] q=0.067 | +0.22 [-0.05,+0.47] q=0.172 | +0.03 [-0.27,+0.33] q=0.951 |
| mean import hops | distance ctrl lines | +0.70 [+0.48,+0.85] q=0.002* | n/a | +0.24 [-0.07,+0.54] q=0.206 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | -0.10 [-0.48,+0.32] q=0.719 |

### C1. Spearman partial correlation with cost_r0 (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.59 [+0.17,+0.82] q=0.012* | +0.26 [-0.03,+0.51] q=0.085 | +0.33 [+0.02,+0.59] q=0.060 |
| units (hunk contexts) | number ctrl lines | +0.37 [-0.14,+0.82] q=0.124 | +0.46 [+0.23,+0.65] q=0.002* | +0.49 [+0.23,+0.71] q=0.002* |
| hunks | number ctrl lines | +0.34 [-0.19,+0.79] q=0.155 | +0.45 [+0.19,+0.66] q=0.002* | +0.49 [+0.19,+0.74] q=0.003* |
| directories | number ctrl lines | +0.65 [+0.26,+0.84] q=0.006* | +0.16 [-0.10,+0.44] q=0.320 | +0.29 [+0.01,+0.51] q=0.095 |
| level-2 modules | number ctrl lines | +0.37 [-0.01,+0.64] q=0.128 | +0.16 [-0.09,+0.41] q=0.338 | +0.02 [-0.29,+0.32] q=0.975 |
| new defs | number ctrl lines | -0.21 [-0.58,+0.55] q=0.394 | -0.20 [-0.42,+0.07] q=0.229 | +0.16 [-0.18,+0.46] q=0.409 |
| mean dir distance | distance ctrl lines | +0.53 [+0.01,+0.80] q=0.026* | +0.11 [-0.13,+0.36] q=0.476 | +0.27 [+0.01,+0.50] q=0.130 |
| max dir distance | distance ctrl lines | +0.77 [+0.35,+0.93] q=0.000* | +0.12 [-0.12,+0.37] q=0.439 | +0.31 [+0.06,+0.53] q=0.076 |
| dir subtree span (log) | distance ctrl lines | +0.69 [+0.27,+0.87] q=0.003* | +0.16 [-0.10,+0.40] q=0.340 | +0.36 [+0.10,+0.58] q=0.037* |
| cross-module pair share | distance ctrl lines | +0.26 [-0.25,+0.63] q=0.288 | +0.11 [-0.13,+0.39] q=0.494 | -0.03 [-0.32,+0.29] q=0.951 |
| mean import hops | distance ctrl lines | +0.63 [+0.21,+0.83] q=0.008* | n/a | -0.05 [-0.36,+0.29] q=0.884 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | -0.09 [-0.44,+0.29] q=0.778 |

### C1. Spearman partial correlation with tool_calls (side: agent r0; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.77 [+0.40,+0.92] q=0.001* | +0.14 [-0.14,+0.36] q=0.408 | +0.32 [+0.03,+0.59] q=0.066 |
| units (hunk contexts) | number ctrl lines+mean dist | +0.59 [+0.07,+0.88] q=0.015* | +0.46 [+0.22,+0.63] q=0.002* | +0.46 [+0.18,+0.67] q=0.005* |
| hunks | number ctrl lines+mean dist | +0.52 [-0.09,+0.88] q=0.035* | +0.43 [+0.23,+0.58] q=0.004* | +0.48 [+0.20,+0.69] q=0.003* |
| directories | number ctrl lines+mean dist | +0.74 [+0.36,+0.91] q=0.001* | +0.18 [-0.07,+0.41] q=0.278 | +0.17 [-0.13,+0.46] q=0.393 |
| level-2 modules | number ctrl lines+mean dist | +0.45 [-0.12,+0.78] q=0.075 | +0.21 [-0.02,+0.43] q=0.205 | -0.06 [-0.38,+0.26] q=0.884 |
| new defs | number ctrl lines+mean dist | -0.42 [-0.76,+0.30] q=0.086 | -0.18 [-0.42,+0.08] q=0.271 | +0.19 [-0.12,+0.46] q=0.333 |
| mean dir distance | distance ctrl lines+files | +0.59 [-0.05,+0.85] q=0.015* | +0.04 [-0.18,+0.28] q=0.748 | +0.23 [-0.07,+0.49] q=0.216 |
| max dir distance | distance ctrl lines+files | +0.69 [+0.16,+0.89] q=0.003* | +0.05 [-0.17,+0.28] q=0.738 | +0.23 [-0.05,+0.50] q=0.206 |
| dir subtree span (log) | distance ctrl lines+files | +0.57 [-0.09,+0.88] q=0.021* | +0.09 [-0.13,+0.35] q=0.538 | +0.25 [-0.02,+0.51] q=0.162 |
| cross-module pair share | distance ctrl lines+files | +0.44 [-0.04,+0.76] q=0.077 | +0.14 [-0.08,+0.36] q=0.380 | -0.06 [-0.34,+0.23] q=0.884 |
| mean import hops | distance ctrl lines+files | +0.49 [+0.05,+0.80] q=0.047* | n/a | -0.15 [-0.44,+0.18] q=0.497 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | -0.05 [-0.35,+0.28] q=0.891 |

### C1. Spearman partial correlation with cost_r0 (side: agent r0; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.52 [-0.01,+0.82] q=0.034* | +0.31 [-0.09,+0.61] q=0.042* | +0.27 [-0.05,+0.57] q=0.129 |
| units (hunk contexts) | number ctrl lines+mean dist | +0.27 [-0.31,+0.80] q=0.288 | +0.51 [+0.26,+0.69] q=0.001* | +0.45 [+0.17,+0.68] q=0.005* |
| hunks | number ctrl lines+mean dist | +0.27 [-0.33,+0.79] q=0.277 | +0.49 [+0.23,+0.68] q=0.001* | +0.48 [+0.15,+0.72] q=0.003* |
| directories | number ctrl lines+mean dist | +0.49 [+0.03,+0.80] q=0.050* | +0.16 [-0.07,+0.37] q=0.343 | +0.16 [-0.12,+0.45] q=0.409 |
| level-2 modules | number ctrl lines+mean dist | +0.10 [-0.46,+0.55] q=0.694 | +0.11 [-0.12,+0.34] q=0.476 | -0.07 [-0.38,+0.24] q=0.819 |
| new defs | number ctrl lines+mean dist | -0.34 [-0.60,+0.48] q=0.171 | -0.17 [-0.39,+0.11] q=0.315 | +0.16 [-0.18,+0.48] q=0.419 |
| mean dir distance | distance ctrl lines+files | +0.45 [-0.08,+0.77] q=0.070 | -0.20 [-0.52,+0.17] q=0.215 | +0.20 [-0.08,+0.45] q=0.310 |
| max dir distance | distance ctrl lines+files | +0.64 [+0.06,+0.90] q=0.008* | -0.21 [-0.52,+0.21] q=0.195 | +0.20 [-0.06,+0.45] q=0.291 |
| dir subtree span (log) | distance ctrl lines+files | +0.46 [-0.14,+0.81] q=0.067 | -0.18 [-0.51,+0.30] q=0.278 | +0.22 [-0.05,+0.46] q=0.244 |
| cross-module pair share | distance ctrl lines+files | +0.12 [-0.37,+0.55] q=0.640 | -0.10 [-0.38,+0.20] q=0.498 | -0.05 [-0.35,+0.24] q=0.884 |
| mean import hops | distance ctrl lines+files | +0.42 [-0.17,+0.75] q=0.086 | n/a | -0.21 [-0.52,+0.14] q=0.291 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | -0.14 [-0.43,+0.22] q=0.529 |

### C1. Spearman partial correlation with tool_calls (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.70 [+0.36,+0.89] q=0.002* | +0.03 [-0.24,+0.30] q=0.914 | +0.44 [+0.14,+0.69] q=0.009* |
| units (hunk contexts) | number ctrl lines | +0.57 [+0.06,+0.91] q=0.015* | +0.14 [-0.12,+0.40] q=0.621 | +0.48 [+0.19,+0.68] q=0.005* |
| hunks | number ctrl lines | +0.51 [+0.02,+0.90] q=0.030* | +0.20 [-0.07,+0.45] q=0.553 | +0.34 [+0.02,+0.58] q=0.046* |
| directories | number ctrl lines | +0.85 [+0.57,+0.95] q=0.000* | +0.12 [-0.16,+0.41] q=0.688 | +0.35 [+0.08,+0.57] q=0.036* |
| level-2 modules | number ctrl lines | +0.67 [+0.31,+0.84] q=0.004* | +0.22 [-0.05,+0.48] q=0.553 | +0.11 [-0.21,+0.39] q=0.585 |
| new defs | number ctrl lines | n/a | -0.16 [-0.42,+0.13] q=0.602 | +0.24 [-0.09,+0.53] q=0.166 |
| mean dir distance | distance ctrl lines | +0.64 [+0.16,+0.85] q=0.005* | +0.21 [-0.06,+0.46] q=0.553 | +0.38 [+0.15,+0.58] q=0.022* |
| max dir distance | distance ctrl lines | +0.84 [+0.62,+0.93] q=0.000* | +0.18 [-0.10,+0.44] q=0.553 | +0.33 [+0.08,+0.54] q=0.051 |
| dir subtree span (log) | distance ctrl lines | +0.84 [+0.52,+0.94] q=0.000* | +0.19 [-0.08,+0.46] q=0.553 | +0.44 [+0.18,+0.63] q=0.009* |
| cross-module pair share | distance ctrl lines | +0.55 [+0.12,+0.79] q=0.020* | +0.13 [-0.13,+0.38] q=0.670 | +0.02 [-0.27,+0.28] q=0.927 |
| mean import hops | distance ctrl lines | +0.69 [+0.38,+0.86] q=0.003* | n/a | +0.11 [-0.20,+0.42] q=0.585 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with searches (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.73 [+0.42,+0.91] q=0.001* | +0.06 [-0.21,+0.34] q=0.886 | +0.51 [+0.21,+0.75] q=0.002* |
| units (hunk contexts) | number ctrl lines | +0.59 [+0.13,+0.87] q=0.012* | +0.17 [-0.10,+0.44] q=0.575 | +0.54 [+0.28,+0.74] q=0.001* |
| hunks | number ctrl lines | +0.54 [+0.04,+0.87] q=0.022* | +0.21 [-0.05,+0.46] q=0.553 | +0.30 [-0.00,+0.57] q=0.080 |
| directories | number ctrl lines | +0.86 [+0.64,+0.93] q=0.000* | +0.17 [-0.10,+0.44] q=0.575 | +0.42 [+0.18,+0.63] q=0.011* |
| level-2 modules | number ctrl lines | +0.62 [+0.26,+0.82] q=0.007* | +0.25 [-0.02,+0.50] q=0.553 | +0.21 [-0.08,+0.49] q=0.227 |
| new defs | number ctrl lines | n/a | -0.09 [-0.36,+0.17] q=0.774 | +0.14 [-0.17,+0.42] q=0.449 |
| mean dir distance | distance ctrl lines | +0.67 [+0.11,+0.87] q=0.004* | +0.22 [-0.03,+0.46] q=0.553 | +0.42 [+0.19,+0.60] q=0.011* |
| max dir distance | distance ctrl lines | +0.87 [+0.63,+0.94] q=0.000* | +0.19 [-0.08,+0.44] q=0.553 | +0.39 [+0.16,+0.59] q=0.019* |
| dir subtree span (log) | distance ctrl lines | +0.86 [+0.53,+0.95] q=0.000* | +0.21 [-0.06,+0.46] q=0.553 | +0.50 [+0.28,+0.67] q=0.002* |
| cross-module pair share | distance ctrl lines | +0.53 [+0.07,+0.78] q=0.024* | +0.16 [-0.12,+0.41] q=0.602 | +0.11 [-0.17,+0.39] q=0.585 |
| mean import hops | distance ctrl lines | +0.68 [+0.37,+0.85] q=0.003* | n/a | +0.16 [-0.15,+0.44] q=0.417 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with files_read (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.77 [+0.44,+0.91] q=0.000* | +0.17 [-0.11,+0.45] q=0.575 | +0.56 [+0.29,+0.78] q=0.001* |
| units (hunk contexts) | number ctrl lines | +0.63 [+0.16,+0.90] q=0.007* | +0.15 [-0.12,+0.42] q=0.602 | +0.60 [+0.34,+0.77] q=0.000* |
| hunks | number ctrl lines | +0.62 [+0.09,+0.91] q=0.007* | +0.18 [-0.10,+0.44] q=0.553 | +0.44 [+0.13,+0.69] q=0.009* |
| directories | number ctrl lines | +0.83 [+0.57,+0.94] q=0.000* | +0.21 [-0.08,+0.47] q=0.553 | +0.57 [+0.36,+0.73] q=0.001* |
| level-2 modules | number ctrl lines | +0.64 [+0.31,+0.84] q=0.005* | +0.25 [-0.03,+0.50] q=0.553 | +0.22 [-0.09,+0.50] q=0.199 |
| new defs | number ctrl lines | n/a | -0.04 [-0.30,+0.27] q=0.914 | +0.09 [-0.22,+0.38] q=0.656 |
| mean dir distance | distance ctrl lines | +0.64 [+0.18,+0.87] q=0.006* | +0.21 [-0.09,+0.47] q=0.553 | +0.43 [+0.18,+0.63] q=0.009* |
| max dir distance | distance ctrl lines | +0.85 [+0.58,+0.96] q=0.000* | +0.20 [-0.09,+0.48] q=0.553 | +0.45 [+0.20,+0.65] q=0.009* |
| dir subtree span (log) | distance ctrl lines | +0.83 [+0.53,+0.95] q=0.000* | +0.23 [-0.05,+0.50] q=0.553 | +0.55 [+0.31,+0.73] q=0.001* |
| cross-module pair share | distance ctrl lines | +0.48 [+0.08,+0.75] q=0.043* | +0.14 [-0.12,+0.37] q=0.643 | +0.08 [-0.23,+0.38] q=0.677 |
| mean import hops | distance ctrl lines | +0.66 [+0.38,+0.82] q=0.004* | n/a | +0.39 [+0.09,+0.63] q=0.029* |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with cost_r0 (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.49 [+0.04,+0.79] q=0.038* | -0.06 [-0.32,+0.23] q=0.887 | +0.39 [+0.07,+0.64] q=0.019* |
| units (hunk contexts) | number ctrl lines | +0.43 [-0.03,+0.82] q=0.070 | -0.05 [-0.30,+0.23] q=0.914 | +0.44 [+0.15,+0.66] q=0.009* |
| hunks | number ctrl lines | +0.44 [-0.07,+0.81] q=0.061 | +0.01 [-0.24,+0.29] q=0.938 | +0.29 [-0.03,+0.58] q=0.088 |
| directories | number ctrl lines | +0.66 [+0.25,+0.86] q=0.004* | -0.01 [-0.30,+0.26] q=0.936 | +0.35 [+0.06,+0.56] q=0.041* |
| level-2 modules | number ctrl lines | +0.40 [+0.02,+0.69] q=0.086 | +0.06 [-0.24,+0.35] q=0.886 | +0.08 [-0.24,+0.34] q=0.681 |
| new defs | number ctrl lines | n/a | -0.04 [-0.31,+0.24] q=0.914 | +0.22 [-0.09,+0.50] q=0.199 |
| mean dir distance | distance ctrl lines | +0.55 [-0.09,+0.83] q=0.021* | +0.03 [-0.22,+0.29] q=0.914 | +0.29 [+0.05,+0.49] q=0.090 |
| max dir distance | distance ctrl lines | +0.73 [+0.22,+0.92] q=0.001* | +0.03 [-0.25,+0.30] q=0.914 | +0.27 [+0.03,+0.47] q=0.128 |
| dir subtree span (log) | distance ctrl lines | +0.68 [+0.22,+0.89] q=0.003* | +0.05 [-0.22,+0.31] q=0.914 | +0.37 [+0.12,+0.58] q=0.026* |
| cross-module pair share | distance ctrl lines | +0.32 [-0.25,+0.69] q=0.179 | -0.05 [-0.29,+0.21] q=0.894 | -0.02 [-0.31,+0.28] q=0.927 |
| mean import hops | distance ctrl lines | +0.50 [+0.10,+0.79] q=0.034* | n/a | +0.11 [-0.21,+0.40] q=0.585 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with tool_calls (side: reference; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.71 [+0.25,+0.90] q=0.003* | -0.19 [-0.42,+0.07] q=0.553 | +0.37 [+0.06,+0.62] q=0.030* |
| units (hunk contexts) | number ctrl lines+mean dist | +0.46 [-0.19,+0.88] q=0.056 | +0.02 [-0.23,+0.28] q=0.918 | +0.41 [+0.12,+0.63] q=0.016* |
| hunks | number ctrl lines+mean dist | +0.47 [-0.18,+0.90] q=0.054 | +0.09 [-0.16,+0.33] q=0.774 | +0.26 [-0.02,+0.54] q=0.135 |
| directories | number ctrl lines+mean dist | +0.74 [+0.36,+0.90] q=0.001* | -0.09 [-0.36,+0.20] q=0.774 | +0.17 [-0.15,+0.46] q=0.364 |
| level-2 modules | number ctrl lines+mean dist | +0.47 [-0.14,+0.77] q=0.053 | +0.12 [-0.18,+0.40] q=0.688 | -0.07 [-0.40,+0.25] q=0.700 |
| new defs | number ctrl lines+mean dist | n/a | -0.10 [-0.37,+0.19] q=0.769 | +0.24 [-0.07,+0.50] q=0.172 |
| mean dir distance | distance ctrl lines+files | +0.65 [+0.09,+0.86] q=0.006* | +0.27 [+0.03,+0.48] q=0.553 | +0.29 [-0.02,+0.53] q=0.090 |
| max dir distance | distance ctrl lines+files | +0.75 [+0.31,+0.91] q=0.001* | +0.27 [+0.02,+0.47] q=0.553 | +0.16 [-0.16,+0.43] q=0.393 |
| dir subtree span (log) | distance ctrl lines+files | +0.67 [+0.08,+0.91] q=0.004* | +0.34 [+0.14,+0.52] q=0.553 | +0.25 [-0.06,+0.52] q=0.166 |
| cross-module pair share | distance ctrl lines+files | +0.56 [+0.08,+0.81] q=0.021* | +0.13 [-0.13,+0.37] q=0.670 | -0.00 [-0.28,+0.26] q=0.996 |
| mean import hops | distance ctrl lines+files | +0.47 [+0.05,+0.80] q=0.054 | n/a | -0.06 [-0.47,+0.30] q=0.790 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | n/a |

### C1. Spearman partial correlation with cost_r0 (side: reference; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.42 [-0.08,+0.79] q=0.085 | -0.12 [-0.35,+0.16] q=0.691 | +0.33 [+0.01,+0.61] q=0.050* |
| units (hunk contexts) | number ctrl lines+mean dist | +0.28 [-0.21,+0.75] q=0.250 | -0.08 [-0.32,+0.19] q=0.821 | +0.39 [+0.09,+0.61] q=0.022* |
| hunks | number ctrl lines+mean dist | +0.37 [-0.12,+0.79] q=0.128 | -0.01 [-0.26,+0.26] q=0.960 | +0.23 [-0.06,+0.53] q=0.187 |
| directories | number ctrl lines+mean dist | +0.48 [+0.05,+0.76] q=0.051 | -0.07 [-0.34,+0.22] q=0.883 | +0.22 [-0.09,+0.48] q=0.199 |
| level-2 modules | number ctrl lines+mean dist | +0.13 [-0.40,+0.53] q=0.600 | +0.06 [-0.27,+0.39] q=0.887 | -0.06 [-0.38,+0.26] q=0.774 |
| new defs | number ctrl lines+mean dist | n/a | -0.03 [-0.32,+0.25] q=0.914 | +0.22 [-0.08,+0.47] q=0.218 |
| mean dir distance | distance ctrl lines+files | +0.48 [-0.10,+0.81] q=0.048* | +0.10 [-0.14,+0.33] q=0.734 | +0.20 [-0.10,+0.44] q=0.268 |
| max dir distance | distance ctrl lines+files | +0.62 [+0.06,+0.89] q=0.009* | +0.13 [-0.15,+0.36] q=0.670 | +0.11 [-0.20,+0.37] q=0.585 |
| dir subtree span (log) | distance ctrl lines+files | +0.54 [-0.04,+0.82] q=0.025* | +0.20 [-0.03,+0.39] q=0.553 | +0.19 [-0.08,+0.46] q=0.276 |
| cross-module pair share | distance ctrl lines+files | +0.24 [-0.32,+0.69] q=0.327 | -0.04 [-0.31,+0.21] q=0.914 | -0.03 [-0.33,+0.26] q=0.876 |
| mean import hops | distance ctrl lines+files | +0.30 [-0.13,+0.71] q=0.223 | n/a | -0.03 [-0.39,+0.30] q=0.887 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | n/a |

### C1 robustness: distance measures in multi-file runs only (>= 2 changed files), controls lines + files; raw p (not in the BH family)

| side | outcome | measure | featurebench: n, r [95% CI], p | swebench_pro: n, r [95% CI], p | deepswe: n, r [95% CI], p |
|---|---|---|---|---|---|
| agent r0 | tool_calls | mean dir distance | n=20, +0.60 [-0.06,+0.87], p=0.008 | n=29, +0.29 [-0.23,+0.62], p=0.146 | n=49, +0.25 [-0.03,+0.52], p=0.089 |
| agent r0 | tool_calls | max dir distance | n=20, +0.70 [+0.14,+0.91], p=0.001 | n=29, +0.24 [-0.29,+0.60], p=0.229 | n=49, +0.25 [-0.04,+0.51], p=0.089 |
| agent r0 | tool_calls | dir subtree span (log) | n=20, +0.57 [-0.13,+0.88], p=0.015 | n=29, +0.30 [-0.20,+0.65], p=0.134 | n=49, +0.27 [-0.01,+0.51], p=0.068 |
| agent r0 | tool_calls | cross-module pair share | n=20, +0.47 [-0.04,+0.81], p=0.051 | n=29, +0.22 [-0.12,+0.57], p=0.265 | n=49, -0.04 [-0.34,+0.26], p=0.801 |
| agent r0 | tool_calls | mean import hops | n=20, +0.52 [+0.04,+0.84], p=0.027 | n/a | n=44, -0.12 [-0.42,+0.23], p=0.436 |
| agent r0 | tool_calls | share pairs not import-connected | n/a | n/a | n=44, -0.05 [-0.35,+0.28], p=0.750 |
| agent r0 | cost_r0 | mean dir distance | n=20, +0.48 [-0.06,+0.80], p=0.042 | n=29, -0.04 [-0.45,+0.49], p=0.839 | n=49, +0.24 [-0.03,+0.48], p=0.107 |
| agent r0 | cost_r0 | max dir distance | n=20, +0.67 [+0.07,+0.93], p=0.002 | n=29, -0.09 [-0.48,+0.45], p=0.661 | n=49, +0.24 [-0.03,+0.49], p=0.105 |
| agent r0 | cost_r0 | dir subtree span (log) | n=20, +0.47 [-0.15,+0.82], p=0.047 | n=29, -0.07 [-0.51,+0.52], p=0.720 | n=49, +0.25 [-0.02,+0.49], p=0.096 |
| agent r0 | cost_r0 | cross-module pair share | n=20, +0.14 [-0.39,+0.66], p=0.575 | n=29, -0.13 [-0.51,+0.33], p=0.517 | n=49, -0.02 [-0.31,+0.27], p=0.915 |
| agent r0 | cost_r0 | mean import hops | n=20, +0.47 [-0.16,+0.81], p=0.047 | n/a | n=44, -0.18 [-0.50,+0.20], p=0.256 |
| agent r0 | cost_r0 | share pairs not import-connected | n/a | n/a | n=44, -0.15 [-0.43,+0.19], p=0.338 |
| reference | tool_calls | mean dir distance | n=21, +0.65 [+0.04,+0.87], p=0.003 | n=47, +0.40 [+0.13,+0.64], p=0.007 | n=49, +0.31 [-0.04,+0.55], p=0.033 |
| reference | tool_calls | max dir distance | n=21, +0.75 [+0.30,+0.91], p=0.000 | n=47, +0.37 [+0.07,+0.61], p=0.013 | n=49, +0.17 [-0.17,+0.45], p=0.254 |
| reference | tool_calls | dir subtree span (log) | n=21, +0.67 [+0.01,+0.91], p=0.002 | n=47, +0.44 [+0.20,+0.63], p=0.003 | n=49, +0.26 [-0.06,+0.53], p=0.079 |
| reference | tool_calls | cross-module pair share | n=21, +0.56 [+0.11,+0.80], p=0.013 | n=47, +0.21 [-0.13,+0.48], p=0.159 | n=49, +0.01 [-0.28,+0.27], p=0.923 |
| reference | tool_calls | mean import hops | n=21, +0.47 [+0.03,+0.81], p=0.044 | n/a | n=44, -0.03 [-0.45,+0.29], p=0.839 |
| reference | tool_calls | share pairs not import-connected | n/a | n/a | n/a |
| reference | cost_r0 | mean dir distance | n=21, +0.48 [-0.07,+0.82], p=0.035 | n=47, +0.23 [-0.07,+0.49], p=0.136 | n=49, +0.23 [-0.08,+0.46], p=0.126 |
| reference | cost_r0 | max dir distance | n=21, +0.62 [+0.09,+0.89], p=0.005 | n=47, +0.21 [-0.12,+0.50], p=0.164 | n=49, +0.13 [-0.18,+0.39], p=0.389 |
| reference | cost_r0 | dir subtree span (log) | n=21, +0.54 [-0.02,+0.83], p=0.016 | n=47, +0.27 [+0.00,+0.48], p=0.077 | n=49, +0.21 [-0.09,+0.46], p=0.157 |
| reference | cost_r0 | cross-module pair share | n=21, +0.24 [-0.34,+0.69], p=0.323 | n=47, +0.10 [-0.24,+0.38], p=0.532 | n=49, -0.01 [-0.30,+0.26], p=0.962 |
| reference | cost_r0 | mean import hops | n=21, +0.30 [-0.09,+0.71], p=0.214 | n/a | n=44, +0.01 [-0.36,+0.34], p=0.959 |
| reference | cost_r0 | share pairs not import-connected | n/a | n/a | n/a |

n per cell: FeatureBench 21, SWE-bench Pro 61, DeepSWE 50 (import hops: FeatureBench 21, DeepSWE 45). Minimal detectable |partial r| (80% power, alpha .05, 1 covariate): n=21: 0.59, n=61: 0.35, n=50: 0.39; BH q within benchmark x side.


## C2. Standardised OLS of log effort on log lines + log files + mean dir distance (bootstrap 95% CI, 2000)


### model lines+files+meandist

| bench | side | outcome | n | R2 | term1 | term2 | term3 | max VIF |
|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.90 | lines +0.23 [+0.03,+0.41]* | files +0.58 [+0.37,+0.78]* | distance +0.29 [+0.14,+0.45]* | 2.2 |
| featurebench | agent r0 | searches | 21 | 0.89 | lines +0.19 [-0.03,+0.39] | files +0.59 [+0.29,+0.81]* | distance +0.32 [+0.19,+0.51]* | 2.2 |
| featurebench | agent r0 | files_read | 21 | 0.90 | lines -0.04 [-0.28,+0.20] | files +0.70 [+0.49,+0.93]* | distance +0.39 [+0.17,+0.57]* | 2.2 |
| featurebench | agent r0 | cost_r0 | 21 | 0.92 | lines +0.63 [+0.45,+0.79]* | files +0.30 [+0.01,+0.49] | distance +0.18 [+0.05,+0.40]* | 2.2 |
| featurebench | reference | tool_calls | 21 | 0.89 | lines +0.23 [+0.07,+0.41]* | files +0.53 [+0.26,+0.73]* | distance +0.39 [+0.20,+0.60]* | 1.9 |
| featurebench | reference | searches | 21 | 0.90 | lines +0.21 [+0.03,+0.40]* | files +0.54 [+0.24,+0.75]* | distance +0.41 [+0.24,+0.63]* | 1.9 |
| featurebench | reference | files_read | 21 | 0.88 | lines -0.04 [-0.27,+0.19] | files +0.64 [+0.39,+0.88]* | distance +0.48 [+0.24,+0.69]* | 1.9 |
| featurebench | reference | cost_r0 | 21 | 0.90 | lines +0.60 [+0.43,+0.78]* | files +0.27 [-0.06,+0.46] | distance +0.27 [+0.08,+0.55]* | 1.9 |
| swebench_pro | agent r0 | tool_calls | 61 | 0.35 | lines +0.35 [+0.20,+0.52]* | files +0.32 [-0.02,+0.64] | distance +0.06 [-0.22,+0.31] | 2.6 |
| swebench_pro | agent r0 | searches | 61 | 0.29 | lines +0.25 [+0.06,+0.44]* | files +0.32 [-0.02,+0.62] | distance +0.09 [-0.17,+0.34] | 2.6 |
| swebench_pro | agent r0 | files_read | 61 | 0.39 | lines +0.27 [+0.08,+0.47]* | files +0.45 [+0.09,+0.79]* | distance +0.03 [-0.31,+0.31] | 2.6 |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.64 | lines +0.67 [+0.52,+0.82]* | files +0.33 [-0.01,+0.64] | distance -0.10 [-0.37,+0.17] | 2.6 |
| swebench_pro | reference | tool_calls | 61 | 0.08 | lines +0.19 [-0.03,+0.43] | files -0.14 [-0.56,+0.21] | distance +0.30 [-0.00,+0.66] | 2.1 |
| swebench_pro | reference | searches | 61 | 0.10 | lines +0.18 [-0.05,+0.37] | files -0.06 [-0.42,+0.28] | distance +0.30 [+0.04,+0.59] | 2.1 |
| swebench_pro | reference | files_read | 61 | 0.10 | lines +0.15 [-0.09,+0.35] | files +0.09 [-0.21,+0.43] | distance +0.20 [-0.19,+0.45] | 2.1 |
| swebench_pro | reference | cost_r0 | 61 | 0.21 | lines +0.47 [+0.25,+0.67]* | files -0.18 [-0.57,+0.17] | distance +0.23 [-0.05,+0.54] | 2.1 |
| deepswe | agent r0 | tool_calls | 50 | 0.28 | lines +0.09 [-0.21,+0.32] | files +0.39 [+0.09,+0.67]* | distance +0.14 [-0.12,+0.45] | 1.5 |
| deepswe | agent r0 | searches | 50 | 0.35 | lines +0.09 [-0.19,+0.33] | files +0.37 [+0.09,+0.67]* | distance +0.26 [+0.00,+0.51] | 1.5 |
| deepswe | agent r0 | files_read | 50 | 0.51 | lines -0.02 [-0.23,+0.17] | files +0.66 [+0.40,+0.90]* | distance +0.12 [-0.09,+0.35] | 1.5 |
| deepswe | agent r0 | cost_r0 | 50 | 0.33 | lines +0.30 [-0.01,+0.53] | files +0.32 [+0.01,+0.59] | distance +0.09 [-0.13,+0.36] | 1.5 |
| deepswe | reference | tool_calls | 50 | 0.26 | lines +0.18 [-0.12,+0.41] | files +0.34 [+0.02,+0.68] | distance +0.21 [-0.07,+0.47] | 1.1 |
| deepswe | reference | searches | 50 | 0.33 | lines +0.26 [+0.00,+0.45] | files +0.32 [+0.03,+0.69] | distance +0.28 [+0.02,+0.50] | 1.1 |
| deepswe | reference | files_read | 50 | 0.42 | lines +0.12 [-0.13,+0.33] | files +0.51 [+0.19,+0.83]* | distance +0.23 [-0.04,+0.46] | 1.1 |
| deepswe | reference | cost_r0 | 50 | 0.25 | lines +0.24 [-0.04,+0.47] | files +0.36 [+0.06,+0.65] | distance +0.11 [-0.13,+0.38] | 1.1 |

### model lines+units+meandist

| bench | side | outcome | n | R2 | term1 | term2 | term3 | max VIF |
|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.87 | lines +0.16 [-0.03,+0.35] | units +0.61 [+0.31,+0.82]* | distance +0.30 [+0.16,+0.52]* | 2.8 |
| featurebench | agent r0 | searches | 21 | 0.83 | lines +0.18 [-0.05,+0.40] | units +0.52 [+0.17,+0.79]* | distance +0.36 [+0.16,+0.62]* | 2.8 |
| featurebench | agent r0 | files_read | 21 | 0.83 | lines -0.08 [-0.33,+0.20] | units +0.67 [+0.30,+0.94]* | distance +0.42 [+0.20,+0.69]* | 2.8 |
| featurebench | agent r0 | cost_r0 | 21 | 0.91 | lines +0.59 [+0.34,+0.78]* | units +0.31 [+0.04,+0.57]* | distance +0.18 [+0.03,+0.41]* | 2.8 |
| featurebench | reference | tool_calls | 21 | 0.83 | lines +0.17 [-0.02,+0.48] | units +0.51 [+0.05,+0.79]* | distance +0.41 [+0.19,+0.68]* | 2.9 |
| featurebench | reference | searches | 21 | 0.81 | lines +0.19 [+0.00,+0.45] | units +0.45 [+0.02,+0.76] | distance +0.45 [+0.20,+0.73]* | 2.9 |
| featurebench | reference | files_read | 21 | 0.79 | lines -0.12 [-0.37,+0.25] | units +0.62 [+0.14,+0.98]* | distance +0.51 [+0.26,+0.80]* | 2.9 |
| featurebench | reference | cost_r0 | 21 | 0.88 | lines +0.59 [+0.39,+0.84]* | units +0.22 [-0.20,+0.47] | distance +0.29 [+0.08,+0.57]* | 2.9 |
| swebench_pro | agent r0 | tool_calls | 61 | 0.44 | lines +0.30 [+0.13,+0.44]* | units +0.50 [+0.31,+0.71]* | distance -0.02 [-0.21,+0.17] | 1.9 |
| swebench_pro | agent r0 | searches | 61 | 0.35 | lines +0.20 [+0.03,+0.39]* | units +0.44 [+0.18,+0.66]* | distance +0.06 [-0.13,+0.27] | 1.9 |
| swebench_pro | agent r0 | files_read | 61 | 0.42 | lines +0.25 [+0.04,+0.44]* | units +0.43 [+0.17,+0.71]* | distance +0.09 [-0.17,+0.33] | 1.9 |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.68 | lines +0.65 [+0.43,+0.80]* | units +0.38 [+0.13,+0.65]* | distance -0.09 [-0.27,+0.08] | 1.9 |
| swebench_pro | reference | tool_calls | 61 | 0.08 | lines +0.12 [-0.11,+0.34] | units +0.12 [-0.19,+0.42] | distance +0.14 [-0.11,+0.37] | 1.7 |
| swebench_pro | reference | searches | 61 | 0.11 | lines +0.11 [-0.14,+0.33] | units +0.17 [-0.16,+0.47] | distance +0.16 [-0.10,+0.40] | 1.7 |
| swebench_pro | reference | files_read | 61 | 0.11 | lines +0.12 [-0.12,+0.35] | units +0.16 [-0.15,+0.46] | distance +0.17 [-0.13,+0.41] | 1.7 |
| swebench_pro | reference | cost_r0 | 61 | 0.20 | lines +0.45 [+0.21,+0.66]* | units -0.10 [-0.37,+0.21] | distance +0.16 [-0.10,+0.39] | 1.7 |
| deepswe | agent r0 | tool_calls | 50 | 0.38 | lines +0.06 [-0.21,+0.28] | units +0.53 [+0.27,+0.76]* | distance +0.12 [-0.11,+0.40] | 1.3 |
| deepswe | agent r0 | searches | 50 | 0.42 | lines +0.07 [-0.18,+0.28] | units +0.48 [+0.21,+0.75]* | distance +0.25 [+0.01,+0.49] | 1.3 |
| deepswe | agent r0 | files_read | 50 | 0.53 | lines +0.00 [-0.25,+0.23] | units +0.65 [+0.41,+0.90]* | distance +0.16 [-0.07,+0.39] | 1.3 |
| deepswe | agent r0 | cost_r0 | 50 | 0.43 | lines +0.25 [-0.03,+0.45] | units +0.49 [+0.27,+0.70]* | distance +0.05 [-0.15,+0.30] | 1.3 |
| deepswe | reference | tool_calls | 50 | 0.32 | lines +0.18 [-0.08,+0.41] | units +0.44 [+0.15,+0.72]* | distance +0.17 [-0.09,+0.42] | 1.1 |
| deepswe | reference | searches | 50 | 0.40 | lines +0.25 [+0.03,+0.43] | units +0.42 [+0.16,+0.71]* | distance +0.25 [+0.03,+0.46] | 1.1 |
| deepswe | reference | files_read | 50 | 0.45 | lines +0.13 [-0.09,+0.34] | units +0.54 [+0.30,+0.77]* | distance +0.21 [-0.03,+0.43] | 1.1 |
| deepswe | reference | cost_r0 | 50 | 0.33 | lines +0.23 [-0.03,+0.45] | units +0.47 [+0.20,+0.70]* | distance +0.07 [-0.16,+0.30] | 1.1 |

### model lines+files+importhops

| bench | side | outcome | n | R2 | term1 | term2 | term3 | max VIF |
|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.84 | lines +0.26 [+0.03,+0.59]* | files +0.68 [+0.24,+0.99]* | importdist +0.06 [-0.25,+0.43] | 3.8 |
| featurebench | agent r0 | searches | 21 | 0.83 | lines +0.24 [-0.03,+0.60] | files +0.66 [+0.20,+1.03]* | importdist +0.10 [-0.26,+0.49] | 3.8 |
| featurebench | agent r0 | files_read | 21 | 0.79 | lines +0.01 [-0.25,+0.35] | files +0.83 [+0.46,+1.15]* | importdist +0.07 [-0.15,+0.33] | 3.8 |
| featurebench | agent r0 | cost_r0 | 21 | 0.90 | lines +0.64 [+0.46,+0.86]* | files +0.38 [+0.07,+0.66]* | importdist +0.02 [-0.24,+0.36] | 3.8 |
| featurebench | reference | tool_calls | 21 | 0.81 | lines +0.37 [+0.17,+0.64]* | files +0.46 [+0.02,+0.71] | importdist +0.25 [+0.05,+0.56]* | 3.1 |
| featurebench | reference | searches | 21 | 0.81 | lines +0.37 [+0.12,+0.64]* | files +0.43 [+0.05,+0.73] | importdist +0.30 [+0.02,+0.58] | 3.1 |
| featurebench | reference | files_read | 21 | 0.71 | lines +0.09 [-0.14,+0.37] | files +0.63 [+0.27,+0.90]* | importdist +0.22 [+0.01,+0.45] | 3.1 |
| featurebench | reference | cost_r0 | 21 | 0.86 | lines +0.70 [+0.51,+0.88]* | files +0.21 [-0.09,+0.41] | importdist +0.18 [+0.03,+0.41]* | 3.1 |
| deepswe | agent r0 | tool_calls | 45 | 0.31 | lines +0.09 [-0.27,+0.32] | files +0.60 [+0.29,+0.83]* | importdist -0.20 [-0.44,+0.18] | 1.6 |
| deepswe | agent r0 | searches | 45 | 0.37 | lines +0.09 [-0.23,+0.31] | files +0.63 [+0.38,+0.85]* | importdist -0.14 [-0.38,+0.17] | 1.6 |
| deepswe | agent r0 | files_read | 45 | 0.59 | lines -0.03 [-0.21,+0.15] | files +0.88 [+0.61,+1.07]* | importdist -0.21 [-0.50,+0.17] | 1.6 |
| deepswe | agent r0 | cost_r0 | 45 | 0.37 | lines +0.32 [-0.02,+0.54] | files +0.52 [+0.21,+0.76]* | importdist -0.29 [-0.55,+0.08] | 1.6 |
| deepswe | reference | tool_calls | 45 | 0.24 | lines +0.12 [-0.22,+0.40] | files +0.45 [+0.01,+0.90] | importdist +0.00 [-0.42,+0.38] | 1.5 |
| deepswe | reference | searches | 45 | 0.32 | lines +0.22 [-0.09,+0.46] | files +0.47 [+0.03,+0.93] | importdist +0.03 [-0.36,+0.36] | 1.5 |
| deepswe | reference | files_read | 45 | 0.47 | lines +0.10 [-0.21,+0.35] | files +0.50 [+0.10,+0.89] | importdist +0.26 [-0.15,+0.56] | 1.5 |
| deepswe | reference | cost_r0 | 45 | 0.25 | lines +0.18 [-0.17,+0.44] | files +0.47 [+0.08,+0.85] | importdist -0.09 [-0.43,+0.24] | 1.5 |

(* = BH q < .05 within benchmark x side, bootstrap p)


## C3. Commonality / dominance (R2 units; bootstrap 95% CI)


### model lines+files+meandist

| bench | side | outcome | n | R2 | unique lines | unique files | unique distance | shared (all overlap) | dominance lines | dominance files | dominance distance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.90 | 0.028 [0.001,0.090] | 0.155 [0.026,0.321] | 0.060 [0.008,0.157] | 0.657 | 0.237 [0.150,0.346] | 0.431 [0.344,0.529] | 0.231 [0.131,0.337] |
| featurebench | agent r0 | searches | 21 | 0.89 | 0.019 [0.000,0.074] | 0.158 [0.018,0.341] | 0.071 [0.015,0.171] | 0.646 | 0.218 [0.119,0.340] | 0.429 [0.325,0.546] | 0.248 [0.126,0.370] |
| featurebench | agent r0 | files_read | 21 | 0.90 | 0.001 [0.000,0.039] | 0.224 [0.047,0.422] | 0.104 [0.011,0.259] | 0.567 | 0.133 [0.060,0.270] | 0.465 [0.372,0.565] | 0.298 [0.157,0.417] |
| featurebench | agent r0 | cost_r0 | 21 | 0.92 | 0.213 [0.073,0.368] | 0.041 [0.000,0.126] | 0.022 [0.002,0.074] | 0.642 | 0.466 [0.350,0.583] | 0.310 [0.212,0.414] | 0.144 [0.055,0.264] |
| featurebench | reference | tool_calls | 21 | 0.89 | 0.032 [0.002,0.093] | 0.151 [0.020,0.307] | 0.120 [0.018,0.299] | 0.591 | 0.226 [0.128,0.351] | 0.400 [0.301,0.505] | 0.268 [0.134,0.414] |
| featurebench | reference | searches | 21 | 0.90 | 0.026 [0.001,0.079] | 0.153 [0.013,0.320] | 0.134 [0.027,0.308] | 0.585 | 0.213 [0.118,0.332] | 0.399 [0.302,0.512] | 0.286 [0.147,0.433] |
| featurebench | reference | files_read | 21 | 0.88 | 0.001 [0.000,0.040] | 0.218 [0.039,0.437] | 0.187 [0.027,0.406] | 0.470 | 0.111 [0.050,0.238] | 0.420 [0.316,0.553] | 0.345 [0.167,0.489] |
| featurebench | reference | cost_r0 | 21 | 0.90 | 0.213 [0.081,0.357] | 0.039 [0.000,0.122] | 0.058 [0.004,0.200] | 0.587 | 0.446 [0.303,0.575] | 0.283 [0.169,0.397] | 0.169 [0.060,0.330] |
| swebench_pro | agent r0 | tool_calls | 61 | 0.35 | 0.108 [0.034,0.223] | 0.038 [0.000,0.139] | 0.001 [0.000,0.040] | 0.202 | 0.158 [0.065,0.280] | 0.124 [0.033,0.250] | 0.067 [0.022,0.133] |
| swebench_pro | agent r0 | searches | 61 | 0.29 | 0.052 [0.003,0.166] | 0.039 [0.000,0.133] | 0.004 [0.000,0.048] | 0.193 | 0.091 [0.023,0.214] | 0.123 [0.026,0.252] | 0.074 [0.024,0.152] |
| swebench_pro | agent r0 | files_read | 61 | 0.39 | 0.065 [0.005,0.192] | 0.078 [0.004,0.222] | 0.000 [0.000,0.047] | 0.250 | 0.118 [0.032,0.251] | 0.188 [0.067,0.333] | 0.088 [0.033,0.166] |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.64 | 0.392 [0.201,0.616] | 0.041 [0.000,0.151] | 0.004 [0.000,0.051] | 0.208 | 0.472 [0.316,0.644] | 0.128 [0.026,0.257] | 0.046 [0.011,0.114] |
| swebench_pro | reference | tool_calls | 61 | 0.08 | 0.033 [0.000,0.158] | 0.009 [0.000,0.119] | 0.045 [0.001,0.177] | -0.009 | 0.027 [0.001,0.143] | 0.009 [0.002,0.089] | 0.041 [0.003,0.147] |
| swebench_pro | reference | searches | 61 | 0.10 | 0.028 [0.000,0.120] | 0.002 [0.000,0.080] | 0.044 [0.001,0.145] | 0.022 | 0.025 [0.001,0.121] | 0.017 [0.003,0.108] | 0.053 [0.005,0.150] |
| swebench_pro | reference | files_read | 61 | 0.10 | 0.019 [0.000,0.111] | 0.003 [0.000,0.070] | 0.020 [0.000,0.098] | 0.058 | 0.023 [0.001,0.122] | 0.035 [0.002,0.169] | 0.042 [0.002,0.158] |
| swebench_pro | reference | cost_r0 | 61 | 0.21 | 0.195 [0.046,0.390] | 0.015 [0.000,0.129] | 0.025 [0.000,0.114] | -0.028 | 0.184 [0.046,0.370] | 0.009 [0.003,0.092] | 0.015 [0.002,0.086] |
| deepswe | agent r0 | tool_calls | 50 | 0.28 | 0.007 [0.000,0.084] | 0.105 [0.007,0.280] | 0.016 [0.000,0.151] | 0.150 | 0.046 [0.005,0.160] | 0.171 [0.038,0.340] | 0.060 [0.009,0.208] |
| deepswe | agent r0 | searches | 50 | 0.35 | 0.007 [0.000,0.083] | 0.091 [0.006,0.267] | 0.054 [0.001,0.207] | 0.194 | 0.051 [0.007,0.164] | 0.174 [0.042,0.361] | 0.120 [0.038,0.268] |
| deepswe | agent r0 | files_read | 50 | 0.51 | 0.000 [0.000,0.043] | 0.295 [0.120,0.480] | 0.012 [0.000,0.101] | 0.206 | 0.042 [0.007,0.137] | 0.388 [0.185,0.566] | 0.083 [0.018,0.201] |
| deepswe | agent r0 | cost_r0 | 50 | 0.33 | 0.068 [0.001,0.218] | 0.068 [0.001,0.238] | 0.006 [0.000,0.096] | 0.183 | 0.134 [0.022,0.300] | 0.147 [0.031,0.325] | 0.044 [0.005,0.170] |
| deepswe | reference | tool_calls | 50 | 0.26 | 0.032 [0.000,0.151] | 0.101 [0.002,0.347] | 0.038 [0.000,0.194] | 0.084 | 0.043 [0.001,0.167] | 0.145 [0.011,0.397] | 0.068 [0.009,0.224] |
| deepswe | reference | searches | 50 | 0.33 | 0.064 [0.001,0.187] | 0.092 [0.002,0.375] | 0.072 [0.001,0.226] | 0.107 | 0.077 [0.006,0.200] | 0.149 [0.014,0.455] | 0.109 [0.025,0.256] |
| deepswe | reference | files_read | 50 | 0.42 | 0.014 [0.000,0.103] | 0.230 [0.033,0.508] | 0.046 [0.000,0.186] | 0.133 | 0.026 [0.001,0.137] | 0.298 [0.062,0.587] | 0.099 [0.019,0.250] |
| deepswe | reference | cost_r0 | 50 | 0.25 | 0.056 [0.000,0.205] | 0.113 [0.004,0.329] | 0.011 [0.000,0.129] | 0.071 | 0.071 [0.002,0.234] | 0.150 [0.016,0.376] | 0.030 [0.003,0.155] |

### model lines+units+meandist

| bench | side | outcome | n | R2 | unique lines | unique units | unique distance | shared (all overlap) | dominance lines | dominance units | dominance distance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.87 | 0.011 [0.000,0.050] | 0.130 [0.018,0.263] | 0.063 [0.013,0.178] | 0.671 | 0.228 [0.134,0.329] | 0.416 [0.303,0.517] | 0.231 [0.116,0.361] |
| featurebench | agent r0 | searches | 21 | 0.83 | 0.014 [0.000,0.052] | 0.095 [0.006,0.229] | 0.088 [0.015,0.240] | 0.635 | 0.214 [0.114,0.323] | 0.363 [0.248,0.488] | 0.255 [0.115,0.418] |
| featurebench | agent r0 | files_read | 21 | 0.83 | 0.003 [0.000,0.043] | 0.159 [0.017,0.364] | 0.119 [0.021,0.283] | 0.550 | 0.135 [0.061,0.262] | 0.391 [0.272,0.531] | 0.305 [0.146,0.470] |
| featurebench | agent r0 | cost_r0 | 21 | 0.91 | 0.151 [0.027,0.311] | 0.034 [0.001,0.092] | 0.023 [0.001,0.098] | 0.704 | 0.432 [0.324,0.536] | 0.338 [0.231,0.442] | 0.142 [0.052,0.262] |
| featurebench | reference | tool_calls | 21 | 0.83 | 0.011 [0.000,0.062] | 0.091 [0.001,0.239] | 0.132 [0.024,0.365] | 0.600 | 0.213 [0.120,0.325] | 0.349 [0.202,0.507] | 0.272 [0.110,0.471] |
| featurebench | reference | searches | 21 | 0.81 | 0.014 [0.000,0.052] | 0.069 [0.001,0.199] | 0.158 [0.027,0.388] | 0.573 | 0.205 [0.114,0.310] | 0.314 [0.179,0.471] | 0.295 [0.118,0.502] |
| featurebench | reference | files_read | 21 | 0.79 | 0.006 [0.000,0.056] | 0.132 [0.005,0.345] | 0.206 [0.044,0.440] | 0.447 | 0.114 [0.054,0.236] | 0.321 [0.177,0.506] | 0.355 [0.160,0.569] |
| featurebench | reference | cost_r0 | 21 | 0.88 | 0.137 [0.043,0.255] | 0.017 [0.000,0.078] | 0.066 [0.004,0.242] | 0.655 | 0.403 [0.287,0.517] | 0.304 [0.185,0.418] | 0.168 [0.055,0.340] |
| swebench_pro | agent r0 | tool_calls | 61 | 0.44 | 0.075 [0.012,0.175] | 0.133 [0.047,0.249] | 0.000 [0.000,0.026] | 0.235 | 0.141 [0.061,0.247] | 0.236 [0.127,0.348] | 0.066 [0.024,0.132] |
| swebench_pro | agent r0 | searches | 61 | 0.35 | 0.036 [0.001,0.130] | 0.101 [0.017,0.233] | 0.002 [0.000,0.037] | 0.212 | 0.083 [0.023,0.187] | 0.195 [0.073,0.339] | 0.074 [0.022,0.149] |
| swebench_pro | agent r0 | files_read | 61 | 0.42 | 0.055 [0.002,0.176] | 0.100 [0.015,0.241] | 0.005 [0.000,0.061] | 0.255 | 0.113 [0.031,0.242] | 0.211 [0.093,0.356] | 0.091 [0.032,0.184] |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.68 | 0.353 [0.121,0.602] | 0.078 [0.009,0.215] | 0.005 [0.000,0.040] | 0.246 | 0.452 [0.276,0.635] | 0.184 [0.053,0.357] | 0.046 [0.012,0.113] |
| swebench_pro | reference | tool_calls | 61 | 0.08 | 0.013 [0.000,0.103] | 0.008 [0.000,0.093] | 0.013 [0.000,0.087] | 0.042 | 0.019 [0.000,0.114] | 0.031 [0.002,0.154] | 0.027 [0.001,0.118] |
| swebench_pro | reference | searches | 61 | 0.11 | 0.011 [0.000,0.096] | 0.018 [0.000,0.117] | 0.018 [0.000,0.098] | 0.065 | 0.018 [0.001,0.110] | 0.051 [0.002,0.191] | 0.042 [0.002,0.129] |
| swebench_pro | reference | files_read | 61 | 0.11 | 0.013 [0.000,0.112] | 0.016 [0.000,0.112] | 0.019 [0.000,0.110] | 0.065 | 0.020 [0.001,0.121] | 0.050 [0.002,0.199] | 0.043 [0.002,0.159] |
| swebench_pro | reference | cost_r0 | 61 | 0.20 | 0.179 [0.031,0.385] | 0.006 [0.000,0.087] | 0.016 [0.000,0.088] | -0.003 | 0.178 [0.041,0.383] | 0.009 [0.003,0.105] | 0.011 [0.001,0.082] |
| deepswe | agent r0 | tool_calls | 50 | 0.38 | 0.003 [0.000,0.064] | 0.211 [0.055,0.388] | 0.012 [0.000,0.128] | 0.158 | 0.044 [0.005,0.152] | 0.281 [0.104,0.445] | 0.058 [0.009,0.196] |
| deepswe | agent r0 | searches | 50 | 0.42 | 0.004 [0.000,0.063] | 0.170 [0.035,0.368] | 0.050 [0.001,0.190] | 0.200 | 0.049 [0.007,0.160] | 0.257 [0.087,0.462] | 0.118 [0.036,0.260] |
| deepswe | agent r0 | files_read | 50 | 0.53 | 0.000 [0.000,0.059] | 0.315 [0.136,0.479] | 0.021 [0.000,0.125] | 0.197 | 0.042 [0.007,0.148] | 0.404 [0.194,0.568] | 0.088 [0.018,0.212] |
| deepswe | agent r0 | cost_r0 | 50 | 0.43 | 0.050 [0.000,0.150] | 0.176 [0.052,0.348] | 0.002 [0.000,0.076] | 0.205 | 0.125 [0.018,0.269] | 0.266 [0.128,0.430] | 0.042 [0.005,0.155] |
| deepswe | reference | tool_calls | 50 | 0.32 | 0.031 [0.000,0.150] | 0.169 [0.020,0.381] | 0.025 [0.000,0.157] | 0.098 | 0.042 [0.001,0.180] | 0.219 [0.046,0.437] | 0.062 [0.011,0.204] |
| deepswe | reference | searches | 50 | 0.40 | 0.063 [0.001,0.173] | 0.154 [0.021,0.412] | 0.053 [0.001,0.184] | 0.127 | 0.077 [0.009,0.185] | 0.220 [0.051,0.487] | 0.100 [0.028,0.237] |
| deepswe | reference | files_read | 50 | 0.45 | 0.017 [0.000,0.108] | 0.253 [0.080,0.465] | 0.039 [0.000,0.166] | 0.137 | 0.028 [0.001,0.129] | 0.322 [0.125,0.532] | 0.096 [0.016,0.244] |
| deepswe | reference | cost_r0 | 50 | 0.33 | 0.054 [0.001,0.188] | 0.194 [0.036,0.390] | 0.004 [0.000,0.080] | 0.080 | 0.070 [0.002,0.223] | 0.235 [0.057,0.422] | 0.027 [0.004,0.126] |

### model lines+files+importhops

| bench | side | outcome | n | R2 | unique lines | unique files | unique importdist | shared (all overlap) | dominance lines | dominance files | dominance importdist |
|---|---|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.84 | 0.034 [0.001,0.146] | 0.119 [0.011,0.245] | 0.002 [0.000,0.083] | 0.686 | 0.250 [0.150,0.372] | 0.422 [0.324,0.525] | 0.169 [0.094,0.279] |
| featurebench | agent r0 | searches | 21 | 0.83 | 0.028 [0.000,0.151] | 0.113 [0.008,0.241] | 0.004 [0.000,0.120] | 0.681 | 0.230 [0.129,0.370] | 0.415 [0.323,0.512] | 0.182 [0.108,0.309] |
| featurebench | agent r0 | files_read | 21 | 0.79 | 0.000 [0.000,0.054] | 0.181 [0.037,0.332] | 0.002 [0.000,0.054] | 0.611 | 0.141 [0.068,0.283] | 0.452 [0.328,0.583] | 0.201 [0.101,0.308] |
| featurebench | agent r0 | cost_r0 | 21 | 0.90 | 0.205 [0.070,0.391] | 0.037 [0.001,0.087] | 0.000 [0.000,0.052] | 0.654 | 0.476 [0.354,0.607] | 0.322 [0.237,0.405] | 0.098 [0.035,0.198] |
| featurebench | reference | tool_calls | 21 | 0.81 | 0.069 [0.014,0.170] | 0.068 [0.001,0.220] | 0.033 [0.001,0.129] | 0.637 | 0.261 [0.153,0.384] | 0.374 [0.251,0.511] | 0.172 [0.073,0.296] |
| featurebench | reference | searches | 21 | 0.81 | 0.068 [0.008,0.173] | 0.059 [0.001,0.212] | 0.048 [0.001,0.172] | 0.637 | 0.249 [0.138,0.381] | 0.367 [0.258,0.499] | 0.197 [0.099,0.310] |
| featurebench | reference | files_read | 21 | 0.71 | 0.004 [0.000,0.059] | 0.129 [0.015,0.344] | 0.025 [0.000,0.101] | 0.555 | 0.130 [0.055,0.262] | 0.392 [0.248,0.581] | 0.192 [0.079,0.318] |
| featurebench | reference | cost_r0 | 21 | 0.86 | 0.249 [0.103,0.401] | 0.015 [0.000,0.069] | 0.018 [0.001,0.071] | 0.575 | 0.483 [0.320,0.614] | 0.290 [0.183,0.399] | 0.084 [0.027,0.192] |
| deepswe | agent r0 | tool_calls | 45 | 0.31 | 0.006 [0.000,0.081] | 0.224 [0.041,0.402] | 0.026 [0.000,0.129] | 0.052 | 0.038 [0.004,0.154] | 0.247 [0.080,0.412] | 0.023 [0.007,0.109] |
| deepswe | agent r0 | searches | 45 | 0.37 | 0.006 [0.000,0.076] | 0.246 [0.077,0.425] | 0.014 [0.000,0.093] | 0.100 | 0.048 [0.005,0.168] | 0.290 [0.135,0.454] | 0.029 [0.006,0.114] |
| deepswe | agent r0 | files_read | 45 | 0.59 | 0.001 [0.000,0.031] | 0.483 [0.189,0.679] | 0.030 [0.000,0.180] | 0.078 | 0.035 [0.005,0.126] | 0.514 [0.314,0.661] | 0.043 [0.017,0.201] |
| deepswe | agent r0 | cost_r0 | 45 | 0.37 | 0.078 [0.001,0.227] | 0.172 [0.026,0.366] | 0.055 [0.000,0.186] | 0.069 | 0.132 [0.013,0.290] | 0.211 [0.049,0.401] | 0.030 [0.012,0.124] |
| deepswe | reference | tool_calls | 45 | 0.24 | 0.013 [0.000,0.145] | 0.137 [0.002,0.477] | 0.000 [0.000,0.126] | 0.085 | 0.029 [0.001,0.165] | 0.182 [0.021,0.469] | 0.025 [0.004,0.133] |
| deepswe | reference | searches | 45 | 0.32 | 0.045 [0.000,0.189] | 0.151 [0.002,0.540] | 0.001 [0.000,0.102] | 0.122 | 0.072 [0.005,0.214] | 0.215 [0.025,0.557] | 0.032 [0.004,0.119] |
| deepswe | reference | files_read | 45 | 0.47 | 0.010 [0.000,0.103] | 0.169 [0.008,0.519] | 0.047 [0.000,0.197] | 0.240 | 0.020 [0.001,0.123] | 0.295 [0.057,0.587] | 0.150 [0.012,0.337] |
| deepswe | reference | cost_r0 | 45 | 0.25 | 0.028 [0.000,0.168] | 0.152 [0.006,0.434] | 0.005 [0.000,0.117] | 0.067 | 0.054 [0.002,0.218] | 0.185 [0.023,0.430] | 0.014 [0.003,0.095] |

## D. Mediation (observational; standardised; covariates: log lines + the other location measure; bootstrap 5000)


### side agent r0, outcome cost_r0

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.30 [+0.01,+0.51] | 0.59 | 0.63 | +0.371 [+0.124,+0.576] | 0.036* | 1.24 [0.09,4.64] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.30 [+0.02,+0.51] | 0.43 | 0.06 | +0.026 [-0.017,+0.174] | 0.532 | 0.09 [-0.11,1.65] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.30 [+0.01,+0.51] | -0.22 | 0.05 | -0.012 [-0.079,+0.062] | 0.952 | -0.04 [-0.38,0.36] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.30 [+0.01,+0.51] | 0.63 | -0.05 | -0.034 [-0.201,+0.134] | 0.952 | -0.11 [-1.22,0.98] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.30 [+0.00,+0.50] | 1.06 | -0.26 | -0.277 [-0.652,+0.080] | 0.399 | -0.93 [-6.68,1.74] |
| featurebench | files (number) | re-read share | 21 | +0.30 [+0.01,+0.50] | 0.72 | -0.01 | -0.005 [-0.156,+0.146] | 0.952 | -0.02 [-1.02,0.75] |
| featurebench | files (number) | ALL six jointly | 21 | +0.30 [-0.01,+0.51] |  |  | +0.189 [-1.084,+1.149] | 0.952 | 0.63 [-7.71,6.64] |
| featurebench | mean dir distance | searches (log) | 21 | +0.18 [+0.05,+0.39] | 0.32 | 0.63 | +0.202 [+0.068,+0.372] | 0.017* | 1.13 [0.31,3.26] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.18 [+0.05,+0.39] | -0.07 | 0.06 | -0.004 [-0.113,+0.042] | 0.952 | -0.02 [-0.63,0.28] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.18 [+0.05,+0.39] | -0.27 | 0.05 | -0.014 [-0.098,+0.068] | 0.952 | -0.08 [-0.63,0.45] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.18 [+0.05,+0.39] | 0.35 | -0.05 | -0.019 [-0.138,+0.095] | 0.952 | -0.11 [-1.11,0.66] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.18 [+0.05,+0.39] | -0.39 | -0.26 | +0.103 [-0.046,+0.204] | 0.436 | 0.58 [-0.29,1.69] |
| featurebench | mean dir distance | re-read share | 21 | +0.18 [+0.06,+0.39] | -0.07 | -0.01 | +0.000 [-0.042,+0.084] | 0.952 | 0.00 [-0.22,0.58] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.18 [+0.05,+0.39] |  |  | +0.181 [-0.256,+0.588] | 0.532 | 1.01 [-1.42,3.89] |
| swebench_pro | files (number) | searches (log) | 61 | +0.33 [-0.04,+0.63] | 0.32 | 0.49 | +0.155 [-0.029,+0.302] | 0.444 | 0.48 [-0.17,1.30] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | +0.33 [-0.01,+0.63] | 0.39 | 0.39 | +0.150 [-0.002,+0.361] | 0.430 | 0.46 [-0.29,2.18] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | +0.33 [-0.03,+0.64] | -0.13 | -0.16 | +0.021 [-0.050,+0.100] | 0.759 | 0.06 [-0.41,0.73] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | +0.33 [-0.03,+0.64] | 0.32 | 0.25 | +0.080 [-0.028,+0.244] | 0.592 | 0.24 [-0.29,1.73] |
| swebench_pro | files (number) | edit file-switch rate | 61 | +0.33 [-0.02,+0.64] | 0.44 | 0.02 | +0.009 [-0.117,+0.119] | 0.889 | 0.03 [-0.49,1.01] |
| swebench_pro | files (number) | re-read share | 61 | +0.33 [-0.04,+0.64] | 0.17 | 0.19 | +0.032 [-0.064,+0.137] | 0.759 | 0.10 [-0.52,1.29] |
| swebench_pro | files (number) | ALL six jointly | 61 | +0.33 [-0.03,+0.64] |  |  | +0.191 [-0.020,+0.381] | 0.430 | 0.59 [-0.53,2.32] |
| swebench_pro | mean dir distance | searches (log) | 61 | -0.10 [-0.42,+0.16] | 0.09 | 0.49 | +0.046 [-0.079,+0.170] | 0.759 | -0.47 [-7.31,7.01] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | -0.10 [-0.41,+0.15] | 0.10 | 0.39 | +0.038 [-0.145,+0.169] | 0.787 | -0.38 [-6.33,7.26] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | -0.10 [-0.42,+0.15] | 0.17 | -0.16 | -0.028 [-0.109,+0.030] | 0.759 | 0.28 [-3.03,3.64] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | -0.10 [-0.42,+0.17] | 0.07 | 0.25 | +0.017 [-0.106,+0.126] | 0.884 | -0.17 [-3.61,4.48] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | -0.10 [-0.41,+0.15] | 0.19 | 0.02 | +0.004 [-0.053,+0.074] | 0.889 | -0.04 [-2.02,1.90] |
| swebench_pro | mean dir distance | re-read share | 61 | -0.10 [-0.41,+0.16] | -0.14 | 0.19 | -0.026 [-0.125,+0.062] | 0.759 | 0.26 [-2.99,3.60] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | -0.10 [-0.41,+0.15] |  |  | -0.003 [-0.213,+0.156] | 0.973 | 0.03 [-4.90,5.09] |
| deepswe | files (number) | searches (log) | 50 | +0.32 [+0.01,+0.71] | 0.37 | 0.77 | +0.283 [+0.065,+0.581] | 0.066 | 0.89 [0.16,2.76] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.32 [+0.00,+0.69] | 0.71 | 0.54 | +0.384 [+0.101,+0.664] | 0.066 | 1.20 [-0.15,7.57] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.32 [-0.00,+0.69] | -0.00 | -0.14 | +0.001 [-0.094,+0.089] | 0.998 | 0.00 [-0.35,0.37] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.32 [+0.00,+0.70] | 0.20 | 0.47 | +0.093 [-0.070,+0.257] | 0.531 | 0.29 [-0.61,1.15] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.32 [+0.00,+0.69] | 0.49 | -0.10 | -0.048 [-0.294,+0.100] | 0.877 | -0.15 [-2.47,0.63] |
| deepswe | files (number) | re-read share | 50 | +0.32 [+0.00,+0.68] | -0.05 | 0.08 | -0.004 [-0.050,+0.057] | 0.998 | -0.01 [-0.33,0.35] |
| deepswe | files (number) | ALL six jointly | 50 | +0.32 [-0.00,+0.70] |  |  | +0.456 [+0.150,+0.818] | 0.034* | 1.43 [-0.01,6.12] |
| deepswe | mean dir distance | searches (log) | 50 | +0.09 [-0.15,+0.35] | 0.26 | 0.77 | +0.202 [-0.005,+0.430] | 0.157 | 2.29 [-12.45,16.14] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.09 [-0.14,+0.33] | 0.14 | 0.54 | +0.075 [-0.038,+0.266] | 0.531 | 0.85 [-4.24,5.01] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.09 [-0.14,+0.34] | -0.31 | -0.14 | +0.044 [-0.070,+0.182] | 0.841 | 0.51 [-6.62,7.23] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.09 [-0.15,+0.34] | 0.07 | 0.47 | +0.034 [-0.135,+0.202] | 0.898 | 0.39 [-4.36,6.32] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.09 [-0.15,+0.34] | -0.01 | -0.10 | +0.001 [-0.046,+0.092] | 0.918 | 0.01 [-2.21,2.31] |
| deepswe | mean dir distance | re-read share | 50 | +0.09 [-0.15,+0.35] | -0.28 | 0.08 | -0.022 [-0.098,+0.069] | 0.877 | -0.25 [-3.48,2.84] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.09 [-0.15,+0.35] |  |  | +0.295 [+0.021,+0.579] | 0.120 | 3.36 [-17.17,23.24] |

### side agent r0, outcome tool_calls

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.58 [+0.35,+0.83] | 0.59 | 0.82 | +0.484 [+0.218,+0.771] | 0.022* | 0.83 [0.46,1.15] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.58 [+0.36,+0.83] | 0.43 | 0.10 | +0.041 [-0.029,+0.219] | 0.532 | 0.07 [-0.05,0.40] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.58 [+0.35,+0.83] | -0.22 | 0.04 | -0.008 [-0.099,+0.070] | 0.952 | -0.01 [-0.17,0.13] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.58 [+0.37,+0.83] | 0.63 | 0.01 | +0.004 [-0.190,+0.187] | 0.952 | 0.01 [-0.34,0.34] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.58 [+0.37,+0.84] | 1.06 | -0.33 | -0.346 [-0.639,-0.040] | 0.179 | -0.59 [-1.47,-0.06] |
| featurebench | files (number) | re-read share | 21 | +0.58 [+0.36,+0.83] | 0.72 | 0.04 | +0.032 [-0.115,+0.210] | 0.952 | 0.06 [-0.19,0.40] |
| featurebench | files (number) | ALL six jointly | 21 | +0.58 [+0.36,+0.82] |  |  | +0.407 [-0.526,+1.360] | 0.532 | 0.70 [-1.03,2.26] |
| featurebench | mean dir distance | searches (log) | 21 | +0.29 [+0.16,+0.46] | 0.32 | 0.82 | +0.264 [+0.129,+0.505] | 0.017* | 0.90 [0.48,1.61] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.29 [+0.16,+0.46] | -0.07 | 0.10 | -0.006 [-0.151,+0.054] | 0.952 | -0.02 [-0.58,0.20] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.29 [+0.16,+0.46] | -0.27 | 0.04 | -0.010 [-0.126,+0.080] | 0.952 | -0.03 [-0.44,0.30] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.29 [+0.17,+0.46] | 0.35 | 0.01 | +0.003 [-0.158,+0.116] | 0.952 | 0.01 [-0.56,0.38] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.29 [+0.16,+0.46] | -0.39 | -0.33 | +0.129 [-0.002,+0.256] | 0.246 | 0.44 [-0.01,0.84] |
| featurebench | mean dir distance | re-read share | 21 | +0.29 [+0.17,+0.46] | -0.07 | 0.04 | -0.003 [-0.054,+0.085] | 0.952 | -0.01 [-0.20,0.30] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.29 [+0.16,+0.47] |  |  | +0.266 [-0.057,+0.637] | 0.283 | 0.90 [-0.21,2.21] |
| swebench_pro | files (number) | searches (log) | 61 | +0.32 [-0.02,+0.64] | 0.32 | 0.78 | +0.248 [-0.024,+0.499] | 0.430 | 0.79 [-0.03,1.68] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | +0.32 [-0.02,+0.65] | 0.39 | 0.50 | +0.192 [-0.008,+0.463] | 0.430 | 0.61 [-0.64,3.25] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | +0.32 [-0.02,+0.63] | -0.13 | -0.29 | +0.037 [-0.094,+0.160] | 0.759 | 0.12 [-0.74,0.85] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | +0.32 [-0.04,+0.63] | 0.32 | 0.46 | +0.150 [-0.061,+0.434] | 0.592 | 0.48 [-0.78,2.44] |
| swebench_pro | files (number) | edit file-switch rate | 61 | +0.32 [-0.02,+0.64] | 0.44 | 0.12 | +0.054 [-0.069,+0.196] | 0.759 | 0.17 [-0.59,1.21] |
| swebench_pro | files (number) | re-read share | 61 | +0.32 [-0.03,+0.63] | 0.17 | 0.30 | +0.051 [-0.096,+0.206] | 0.759 | 0.16 [-0.68,1.75] |
| swebench_pro | files (number) | ALL six jointly | 61 | +0.32 [-0.02,+0.65] |  |  | +0.317 [+0.006,+0.627] | 0.430 | 1.01 [0.24,2.42] |
| swebench_pro | mean dir distance | searches (log) | 61 | +0.06 [-0.23,+0.29] | 0.09 | 0.78 | +0.073 [-0.139,+0.285] | 0.759 | 1.31 [-5.18,6.56] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | +0.06 [-0.22,+0.30] | 0.10 | 0.50 | +0.048 [-0.197,+0.238] | 0.787 | 0.86 [-7.19,8.31] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | +0.06 [-0.23,+0.30] | 0.17 | -0.29 | -0.049 [-0.176,+0.050] | 0.759 | -0.87 [-7.52,7.34] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | +0.06 [-0.24,+0.30] | 0.07 | 0.46 | +0.031 [-0.189,+0.220] | 0.884 | 0.56 [-6.94,6.19] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | +0.06 [-0.23,+0.29] | 0.19 | 0.12 | +0.024 [-0.043,+0.120] | 0.759 | 0.42 [-2.88,4.02] |
| swebench_pro | mean dir distance | re-read share | 61 | +0.06 [-0.23,+0.30] | -0.14 | 0.30 | -0.040 [-0.187,+0.090] | 0.759 | -0.72 [-6.41,6.21] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | +0.06 [-0.24,+0.31] |  |  | +0.023 [-0.257,+0.242] | 0.889 | 0.42 [-5.63,5.64] |
| deepswe | files (number) | searches (log) | 50 | +0.39 [+0.08,+0.75] | 0.37 | 0.91 | +0.332 [+0.082,+0.650] | 0.066 | 0.84 [0.50,1.49] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.39 [+0.07,+0.75] | 0.71 | 0.57 | +0.399 [+0.099,+0.676] | 0.066 | 1.01 [0.12,4.04] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.39 [+0.07,+0.77] | -0.00 | -0.16 | +0.001 [-0.095,+0.097] | 0.998 | 0.00 [-0.25,0.26] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.39 [+0.08,+0.77] | 0.20 | 0.47 | +0.093 [-0.074,+0.262] | 0.531 | 0.24 [-0.35,0.68] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.39 [+0.08,+0.77] | 0.49 | -0.08 | -0.039 [-0.296,+0.121] | 0.898 | -0.10 [-1.65,0.39] |
| deepswe | files (number) | re-read share | 50 | +0.39 [+0.07,+0.75] | -0.05 | 0.14 | -0.007 [-0.066,+0.066] | 0.971 | -0.02 [-0.27,0.19] |
| deepswe | files (number) | ALL six jointly | 50 | +0.39 [+0.08,+0.75] |  |  | +0.474 [+0.167,+0.833] | 0.034* | 1.20 [0.74,2.64] |
| deepswe | mean dir distance | searches (log) | 50 | +0.14 [-0.12,+0.44] | 0.26 | 0.91 | +0.237 [-0.001,+0.497] | 0.157 | 1.69 [-6.48,9.01] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.14 [-0.11,+0.44] | 0.14 | 0.57 | +0.078 [-0.037,+0.290] | 0.531 | 0.56 [-2.29,3.06] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.14 [-0.11,+0.44] | -0.31 | -0.16 | +0.050 [-0.066,+0.187] | 0.811 | 0.36 [-5.23,5.39] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.14 [-0.11,+0.43] | 0.07 | 0.47 | +0.034 [-0.129,+0.212] | 0.898 | 0.24 [-3.59,3.82] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.14 [-0.11,+0.44] | -0.01 | -0.08 | +0.000 [-0.047,+0.090] | 0.918 | 0.00 [-1.45,1.57] |
| deepswe | mean dir distance | re-read share | 50 | +0.14 [-0.11,+0.45] | -0.28 | 0.14 | -0.038 [-0.119,+0.038] | 0.596 | -0.27 [-2.24,1.80] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.14 [-0.12,+0.45] |  |  | +0.328 [+0.064,+0.609] | 0.066 | 2.33 [-12.87,14.24] |

### side reference, outcome cost_r0

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.27 [-0.05,+0.47] | 0.54 | 0.68 | +0.363 [+0.095,+0.662] | 0.042* | 1.34 [-3.16,6.94] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.27 [-0.05,+0.48] | 0.33 | 0.10 | +0.032 [-0.009,+0.184] | 0.707 | 0.12 [-0.57,2.12] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.27 [-0.06,+0.47] | -0.22 | 0.10 | -0.021 [-0.106,+0.047] | 0.837 | -0.08 [-1.07,0.60] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.27 [-0.06,+0.48] | 0.50 | 0.13 | +0.062 [-0.127,+0.263] | 0.839 | 0.23 [-0.91,2.18] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.27 [-0.04,+0.48] | 0.70 | 0.20 | +0.141 [-0.240,+0.307] | 0.934 | 0.52 [-1.65,2.18] |
| featurebench | files (number) | re-read share | 21 | +0.27 [-0.06,+0.47] | 0.62 | 0.00 | +0.002 [-0.118,+0.106] | 0.997 | 0.01 [-0.76,0.59] |
| featurebench | files (number) | ALL six jointly | 21 | +0.27 [-0.05,+0.47] |  |  | +0.356 [-0.834,+0.808] | 0.726 | 1.31 [-6.06,6.82] |
| featurebench | mean dir distance | searches (log) | 21 | +0.27 [+0.08,+0.53] | 0.41 | 0.68 | +0.278 [+0.061,+0.597] | 0.042* | 1.03 [0.28,2.68] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.27 [+0.08,+0.52] | 0.00 | 0.10 | +0.000 [-0.104,+0.060] | 0.997 | 0.00 [-0.42,0.23] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.27 [+0.08,+0.55] | -0.29 | 0.10 | -0.028 [-0.152,+0.038] | 0.837 | -0.10 [-0.91,0.13] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.27 [+0.08,+0.54] | 0.48 | 0.13 | +0.060 [-0.109,+0.303] | 0.837 | 0.22 [-0.56,1.14] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.27 [+0.08,+0.55] | -0.10 | 0.20 | -0.020 [-0.063,+0.220] | 0.837 | -0.07 [-0.34,1.12] |
| featurebench | mean dir distance | re-read share | 21 | +0.27 [+0.08,+0.54] | 0.01 | 0.00 | +0.000 [-0.068,+0.054] | 0.997 | 0.00 [-0.23,0.31] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.27 [+0.08,+0.54] |  |  | +0.194 [-0.287,+0.761] | 0.709 | 0.72 [-1.37,3.33] |
| swebench_pro | files (number) | searches (log) | 61 | -0.18 [-0.54,+0.17] | -0.06 | 0.69 | -0.040 [-0.286,+0.202] | 0.895 | 0.22 [-3.59,3.76] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | -0.18 [-0.54,+0.17] | 0.02 | 0.63 | +0.011 [-0.177,+0.278] | 0.895 | -0.06 [-5.92,5.78] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | -0.18 [-0.55,+0.16] | 0.10 | -0.39 | -0.038 [-0.221,+0.096] | 0.895 | 0.21 [-2.59,2.82] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | -0.18 [-0.55,+0.17] | 0.11 | 0.48 | +0.052 [-0.136,+0.254] | 0.895 | -0.29 [-5.94,5.85] |
| swebench_pro | files (number) | edit file-switch rate | 61 | -0.18 [-0.55,+0.18] | 0.17 | 0.48 | +0.080 [-0.063,+0.259] | 0.771 | -0.44 [-7.23,6.53] |
| swebench_pro | files (number) | re-read share | 61 | -0.18 [-0.54,+0.17] | 0.00 | 0.33 | +0.000 [-0.125,+0.220] | 0.895 | -0.00 [-3.42,3.76] |
| swebench_pro | files (number) | ALL six jointly | 61 | -0.18 [-0.55,+0.16] |  |  | -0.030 [-0.316,+0.280] | 0.895 | 0.16 [-5.48,6.78] |
| swebench_pro | mean dir distance | searches (log) | 61 | +0.23 [-0.05,+0.57] | 0.30 | 0.69 | +0.205 [+0.022,+0.433] | 0.437 | 0.91 [-0.90,3.34] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | +0.23 [-0.06,+0.57] | 0.29 | 0.63 | +0.183 [-0.091,+0.350] | 0.505 | 0.81 [-1.29,3.73] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | +0.23 [-0.06,+0.57] | -0.04 | -0.39 | +0.014 [-0.087,+0.207] | 0.895 | 0.06 [-1.37,1.58] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | +0.23 [-0.07,+0.56] | 0.05 | 0.48 | +0.026 [-0.124,+0.228] | 0.895 | 0.11 [-2.22,1.95] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | +0.23 [-0.07,+0.57] | 0.27 | 0.48 | +0.129 [-0.044,+0.327] | 0.505 | 0.57 [-1.31,3.40] |
| swebench_pro | mean dir distance | re-read share | 61 | +0.23 [-0.05,+0.57] | -0.12 | 0.33 | -0.040 [-0.305,+0.057] | 0.895 | -0.18 [-2.78,2.38] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | +0.23 [-0.06,+0.56] |  |  | +0.244 [-0.015,+0.501] | 0.448 | 1.08 [-0.88,3.84] |
| deepswe | files (number) | searches (log) | 50 | +0.36 [+0.05,+0.75] | 0.32 | 0.80 | +0.261 [+0.017,+0.593] | 0.125 | 0.73 [0.11,1.52] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.36 [+0.04,+0.76] | 0.53 | 0.48 | +0.252 [+0.008,+0.484] | 0.125 | 0.70 [-0.05,3.25] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.36 [+0.04,+0.74] | -0.20 | -0.13 | +0.025 [-0.057,+0.142] | 0.723 | 0.07 [-0.33,0.46] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.36 [+0.05,+0.75] | 0.14 | 0.49 | +0.070 [-0.069,+0.235] | 0.586 | 0.19 [-0.49,0.64] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.36 [+0.04,+0.75] | 0.18 | -0.01 | -0.003 [-0.190,+0.038] | 0.723 | -0.01 [-0.80,0.21] |
| deepswe | files (number) | re-read share | 50 | +0.36 [+0.05,+0.74] | -0.22 | 0.09 | -0.019 [-0.114,+0.039] | 0.723 | -0.05 [-0.74,0.15] |
| deepswe | files (number) | ALL six jointly | 50 | +0.36 [+0.05,+0.73] |  |  | +0.409 [+0.128,+0.765] | 0.078 | 1.14 [0.51,3.16] |
| deepswe | mean dir distance | searches (log) | 50 | +0.11 [-0.12,+0.37] | 0.28 | 0.80 | +0.228 [+0.008,+0.461] | 0.125 | 2.07 [-10.80,13.38] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.11 [-0.13,+0.37] | 0.20 | 0.48 | +0.094 [-0.019,+0.284] | 0.371 | 0.85 [-4.05,5.12] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.11 [-0.13,+0.36] | -0.19 | -0.13 | +0.024 [-0.054,+0.141] | 0.723 | 0.22 [-3.06,3.62] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.11 [-0.12,+0.37] | 0.17 | 0.49 | +0.084 [-0.083,+0.285] | 0.586 | 0.76 [-4.48,4.99] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.11 [-0.13,+0.36] | 0.09 | -0.01 | -0.001 [-0.053,+0.088] | 0.852 | -0.01 [-1.61,1.90] |
| deepswe | mean dir distance | re-read share | 50 | +0.11 [-0.13,+0.36] | -0.14 | 0.09 | -0.013 [-0.068,+0.046] | 0.786 | -0.11 [-1.64,1.54] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.11 [-0.13,+0.36] |  |  | +0.312 [+0.044,+0.622] | 0.125 | 2.84 [-15.28,19.86] |

### side reference, outcome tool_calls

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.53 [+0.30,+0.76] | 0.54 | 0.86 | +0.459 [+0.192,+0.778] | 0.034* | 0.86 [0.43,1.33] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.53 [+0.30,+0.77] | 0.33 | 0.13 | +0.044 [-0.022,+0.200] | 0.707 | 0.08 [-0.05,0.40] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.53 [+0.29,+0.77] | -0.22 | 0.08 | -0.017 [-0.134,+0.044] | 0.837 | -0.03 [-0.29,0.09] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.53 [+0.30,+0.76] | 0.50 | 0.17 | +0.082 [-0.125,+0.246] | 0.837 | 0.15 [-0.21,0.54] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.53 [+0.30,+0.77] | 0.70 | 0.14 | +0.096 [-0.347,+0.257] | 0.981 | 0.18 [-0.68,0.54] |
| featurebench | files (number) | re-read share | 21 | +0.53 [+0.30,+0.76] | 0.62 | 0.06 | +0.039 [-0.107,+0.178] | 0.837 | 0.07 [-0.21,0.36] |
| featurebench | files (number) | ALL six jointly | 21 | +0.53 [+0.30,+0.76] |  |  | +0.505 [-0.192,+0.997] | 0.455 | 0.95 [-0.39,1.87] |
| featurebench | mean dir distance | searches (log) | 21 | +0.39 [+0.20,+0.61] | 0.41 | 0.86 | +0.351 [+0.146,+0.670] | 0.011* | 0.91 [0.48,1.55] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.39 [+0.19,+0.60] | 0.00 | 0.13 | +0.000 [-0.128,+0.074] | 0.997 | 0.00 [-0.41,0.17] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.39 [+0.18,+0.61] | -0.29 | 0.08 | -0.022 [-0.177,+0.055] | 0.837 | -0.06 [-0.49,0.14] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.39 [+0.20,+0.62] | 0.48 | 0.17 | +0.079 [-0.100,+0.297] | 0.837 | 0.20 [-0.31,0.62] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.39 [+0.20,+0.61] | -0.10 | 0.14 | -0.014 [-0.046,+0.235] | 0.837 | -0.03 [-0.13,0.72] |
| featurebench | mean dir distance | re-read share | 21 | +0.39 [+0.19,+0.61] | 0.01 | 0.06 | +0.001 [-0.070,+0.063] | 0.997 | 0.00 [-0.19,0.17] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.39 [+0.20,+0.60] |  |  | +0.343 [-0.082,+0.777] | 0.419 | 0.88 [-0.23,2.05] |
| swebench_pro | files (number) | searches (log) | 61 | -0.14 [-0.52,+0.24] | -0.06 | 0.87 | -0.050 [-0.361,+0.253] | 0.895 | 0.37 [-4.23,5.36] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | -0.14 [-0.53,+0.22] | 0.02 | 0.66 | +0.012 [-0.191,+0.284] | 0.895 | -0.09 [-5.53,5.83] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | -0.14 [-0.52,+0.24] | 0.10 | -0.40 | -0.040 [-0.249,+0.096] | 0.895 | 0.29 [-2.86,3.21] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | -0.14 [-0.52,+0.26] | 0.11 | 0.61 | +0.066 [-0.179,+0.308] | 0.895 | -0.48 [-8.14,6.79] |
| swebench_pro | files (number) | edit file-switch rate | 61 | -0.14 [-0.53,+0.23] | 0.17 | 0.46 | +0.076 [-0.061,+0.240] | 0.771 | -0.56 [-6.47,7.72] |
| swebench_pro | files (number) | re-read share | 61 | -0.14 [-0.53,+0.23] | 0.00 | 0.43 | +0.000 [-0.164,+0.284] | 0.895 | -0.00 [-4.92,4.92] |
| swebench_pro | files (number) | ALL six jointly | 61 | -0.14 [-0.54,+0.24] |  |  | -0.044 [-0.383,+0.292] | 0.895 | 0.33 [-3.82,6.04] |
| swebench_pro | mean dir distance | searches (log) | 61 | +0.30 [+0.02,+0.67] | 0.30 | 0.87 | +0.258 [+0.033,+0.526] | 0.437 | 0.86 [0.31,1.91] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | +0.30 [+0.01,+0.65] | 0.29 | 0.66 | +0.189 [-0.096,+0.382] | 0.505 | 0.63 [-0.54,2.45] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | +0.30 [+0.01,+0.66] | -0.04 | -0.40 | +0.014 [-0.090,+0.235] | 0.895 | 0.05 [-0.82,0.83] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | +0.30 [+0.01,+0.67] | 0.05 | 0.61 | +0.033 [-0.159,+0.295] | 0.895 | 0.11 [-1.79,1.21] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | +0.30 [+0.00,+0.66] | 0.27 | 0.46 | +0.122 [-0.040,+0.341] | 0.505 | 0.41 [-0.40,1.81] |
| swebench_pro | mean dir distance | re-read share | 61 | +0.30 [+0.02,+0.67] | -0.12 | 0.43 | -0.052 [-0.386,+0.080] | 0.895 | -0.17 [-2.49,0.61] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | +0.30 [+0.01,+0.67] |  |  | +0.255 [-0.008,+0.547] | 0.448 | 0.85 [0.14,1.72] |
| deepswe | files (number) | searches (log) | 50 | +0.34 [+0.02,+0.70] | 0.32 | 0.91 | +0.297 [+0.017,+0.637] | 0.125 | 0.87 [0.30,1.92] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.34 [+0.03,+0.70] | 0.53 | 0.53 | +0.279 [+0.032,+0.509] | 0.125 | 0.82 [-0.03,3.74] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.34 [+0.03,+0.72] | -0.20 | -0.13 | +0.026 [-0.052,+0.143] | 0.723 | 0.08 [-0.31,0.52] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.34 [+0.03,+0.70] | 0.14 | 0.48 | +0.068 [-0.068,+0.230] | 0.586 | 0.20 [-0.51,0.83] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.34 [+0.03,+0.71] | 0.18 | 0.02 | +0.004 [-0.170,+0.055] | 0.786 | 0.01 [-0.79,0.35] |
| deepswe | files (number) | re-read share | 50 | +0.34 [+0.04,+0.71] | -0.22 | 0.16 | -0.034 [-0.134,+0.024] | 0.586 | -0.10 [-1.14,0.11] |
| deepswe | files (number) | ALL six jointly | 50 | +0.34 [+0.03,+0.70] |  |  | +0.443 [+0.144,+0.800] | 0.078 | 1.30 [0.68,3.46] |
| deepswe | mean dir distance | searches (log) | 50 | +0.21 [-0.07,+0.50] | 0.28 | 0.91 | +0.259 [+0.005,+0.514] | 0.125 | 1.25 [-1.73,5.21] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.21 [-0.05,+0.51] | 0.20 | 0.53 | +0.104 [-0.021,+0.308] | 0.371 | 0.50 [-0.77,2.01] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.21 [-0.05,+0.50] | -0.19 | -0.13 | +0.025 [-0.046,+0.140] | 0.723 | 0.12 [-1.12,1.81] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.21 [-0.06,+0.51] | 0.17 | 0.48 | +0.082 [-0.082,+0.274] | 0.586 | 0.39 [-1.39,1.98] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.21 [-0.06,+0.50] | 0.09 | 0.02 | +0.002 [-0.047,+0.117] | 0.786 | 0.01 [-0.76,1.07] |
| deepswe | mean dir distance | re-read share | 50 | +0.21 [-0.05,+0.50] | -0.14 | 0.16 | -0.022 [-0.091,+0.029] | 0.684 | -0.11 [-0.95,0.59] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.21 [-0.05,+0.49] |  |  | +0.336 [+0.075,+0.628] | 0.112 | 1.62 [-3.08,6.57] |

## E. Which reference files are missed? Conditional logit within run (strata = run), control log lines of the file's reference change

Outcomes: missed = not opened/edited before the agent's first edit (late or never); never = not touched in round 0; not_in_r0 = not in the round-0 diff. Seed = agent's first edited production file. Share of reference files that are NEW files (excluded from the primary subsets and from the descriptive tables): {'deepswe': 0.21, 'featurebench': 0.0, 'swebench_pro': 0.07}.

| bench | seeds | outcome | feature | files (informative / runs) | base rate | OR [95% CI] | p | q |
|---|---|---|---|---|---|---|---|---|
| featurebench | existing files, all seeds | missed | dir distance from seed (+1 hop) | 252 (208/13) | 0.62 | 1.48 [0.91,2.42] | 0.117 | 0.235 |
| featurebench | existing files, all seeds | missed | same directory as seed | 252 (208/13) | 0.62 | 0.45 [0.13,1.56] | 0.207 | 0.331 |
| featurebench | existing files, all seeds | missed | same level-2 module as seed | 252 (208/13) | 0.62 | 0.55 [0.17,1.85] | 0.338 | 0.451 |
| featurebench | existing files, all seeds | missed | import hops from seed (+1; 7 = unconnected) | 252 (208/13) | 0.62 | 3.44 [1.50,7.89] | 0.003 | 0.028* |
| featurebench | existing files, all seeds | never | dir distance from seed (+1 hop) | 252 (70/3) | 0.08 | 2.83 [1.21,6.57] | 0.016 | 0.042* |
| featurebench | existing files, all seeds | never | same directory as seed | 252 (70/3) | 0.08 | 0.74 [0.13,4.34] | 0.739 | 0.739 |
| featurebench | existing files, all seeds | never | same level-2 module as seed | 252 (70/3) | 0.08 | 0.07 [0.01,0.55] | 0.011 | 0.042* |
| featurebench | existing files, all seeds | never | import hops from seed (+1; 7 = unconnected) | 252 (70/3) | 0.08 | 1.38 [0.24,7.94] | 0.718 | 0.739 |
| featurebench | existing files, all seeds | not_in_r0 | dir distance from seed (+1 hop) | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, all seeds | not_in_r0 | same directory as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, all seeds | not_in_r0 | same level-2 module as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, all seeds | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | missed | dir distance from seed (+1 hop) | 230 (186/12) | 0.63 | 1.40 [0.84,2.33] | 0.198 | 0.395 |
| featurebench | existing files, seed is a reference file | missed | same directory as seed | 230 (186/12) | 0.63 | 0.60 [0.15,2.30] | 0.452 | 0.603 |
| featurebench | existing files, seed is a reference file | missed | same level-2 module as seed | 230 (186/12) | 0.63 | 0.75 [0.20,2.73] | 0.659 | 0.659 |
| featurebench | existing files, seed is a reference file | missed | import hops from seed (+1; 7 = unconnected) | 230 (186/12) | 0.63 | 3.54 [1.41,8.91] | 0.007 | 0.029* |
| featurebench | existing files, seed is a reference file | never | dir distance from seed (+1 hop) | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | never | same directory as seed | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | never | same level-2 module as seed | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | never | import hops from seed (+1; 7 = unconnected) | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | dir distance from seed (+1 hop) | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | same directory as seed | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | same level-2 module as seed | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | missed | dir distance from seed (+1 hop) | 252 (208/13) | 0.62 | 1.48 [0.91,2.42] | 0.117 | 0.235 |
| featurebench | all files (+new-file covariate) | missed | same directory as seed | 252 (208/13) | 0.62 | 0.45 [0.13,1.56] | 0.207 | 0.331 |
| featurebench | all files (+new-file covariate) | missed | same level-2 module as seed | 252 (208/13) | 0.62 | 0.55 [0.17,1.85] | 0.338 | 0.451 |
| featurebench | all files (+new-file covariate) | missed | import hops from seed (+1; 7 = unconnected) | 252 (208/13) | 0.62 | 3.44 [1.50,7.89] | 0.003 | 0.028* |
| featurebench | all files (+new-file covariate) | never | dir distance from seed (+1 hop) | 252 (70/3) | 0.08 | 2.83 [1.21,6.57] | 0.016 | 0.042* |
| featurebench | all files (+new-file covariate) | never | same directory as seed | 252 (70/3) | 0.08 | 0.74 [0.13,4.34] | 0.739 | 0.739 |
| featurebench | all files (+new-file covariate) | never | same level-2 module as seed | 252 (70/3) | 0.08 | 0.07 [0.01,0.55] | 0.011 | 0.042* |
| featurebench | all files (+new-file covariate) | never | import hops from seed (+1; 7 = unconnected) | 252 (70/3) | 0.08 | 1.38 [0.24,7.94] | 0.718 | 0.739 |
| featurebench | all files (+new-file covariate) | not_in_r0 | dir distance from seed (+1 hop) | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | not_in_r0 | same directory as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | not_in_r0 | same level-2 module as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 252 (22/1) | 0.03 |  [,] |  |  |
| swebench_pro | existing files, all seeds | missed | dir distance from seed (+1 hop) | 206 (118/17) | 0.69 | 1.29 [1.07,1.55] | 0.007 | 0.016* |
| swebench_pro | existing files, all seeds | missed | same directory as seed | 206 (118/17) | 0.69 | 0.16 [0.04,0.61] | 0.007 | 0.016* |
| swebench_pro | existing files, all seeds | missed | same level-2 module as seed | 206 (118/17) | 0.69 | 0.12 [0.03,0.49] | 0.003 | 0.016* |
| swebench_pro | existing files, all seeds | missed | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, all seeds | never | dir distance from seed (+1 hop) | 206 (101/14) | 0.51 | 1.18 [0.97,1.43] | 0.105 | 0.158 |
| swebench_pro | existing files, all seeds | never | same directory as seed | 206 (101/14) | 0.51 | 0.47 [0.10,2.12] | 0.323 | 0.415 |
| swebench_pro | existing files, all seeds | never | same level-2 module as seed | 206 (101/14) | 0.51 | 0.08 [0.02,0.45] | 0.004 | 0.016* |
| swebench_pro | existing files, all seeds | never | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, all seeds | not_in_r0 | dir distance from seed (+1 hop) | 206 (104/15) | 0.57 | 1.02 [0.87,1.18] | 0.842 | 0.897 |
| swebench_pro | existing files, all seeds | not_in_r0 | same directory as seed | 206 (104/15) | 0.57 | 0.91 [0.24,3.54] | 0.897 | 0.897 |
| swebench_pro | existing files, all seeds | not_in_r0 | same level-2 module as seed | 206 (104/15) | 0.57 | 0.25 [0.07,0.82] | 0.022 | 0.040* |
| swebench_pro | existing files, all seeds | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, seed is a reference file | missed | dir distance from seed (+1 hop) | 199 (113/16) | 0.70 | 1.29 [1.07,1.55] | 0.008 | 0.019* |
| swebench_pro | existing files, seed is a reference file | missed | same directory as seed | 199 (113/16) | 0.70 | 0.16 [0.04,0.61] | 0.007 | 0.019* |
| swebench_pro | existing files, seed is a reference file | missed | same level-2 module as seed | 199 (113/16) | 0.70 | 0.14 [0.03,0.55] | 0.005 | 0.019* |
| swebench_pro | existing files, seed is a reference file | missed | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, seed is a reference file | never | dir distance from seed (+1 hop) | 199 (96/13) | 0.52 | 1.17 [0.96,1.42] | 0.123 | 0.184 |
| swebench_pro | existing files, seed is a reference file | never | same directory as seed | 199 (96/13) | 0.52 | 0.47 [0.10,2.16] | 0.332 | 0.427 |
| swebench_pro | existing files, seed is a reference file | never | same level-2 module as seed | 199 (96/13) | 0.52 | 0.09 [0.02,0.52] | 0.007 | 0.019* |
| swebench_pro | existing files, seed is a reference file | never | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | dir distance from seed (+1 hop) | 199 (97/13) | 0.58 | 1.02 [0.87,1.20] | 0.773 | 0.773 |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | same directory as seed | 199 (97/13) | 0.58 | 0.78 [0.19,3.25] | 0.732 | 0.773 |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | same level-2 module as seed | 199 (97/13) | 0.58 | 0.28 [0.08,0.96] | 0.042 | 0.076 |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | all files (+new-file covariate) | missed | dir distance from seed (+1 hop) | 222 (136/19) | 0.71 | 1.29 [1.07,1.55] | 0.007 | 0.016* |
| swebench_pro | all files (+new-file covariate) | missed | same directory as seed | 222 (136/19) | 0.71 | 0.16 [0.04,0.61] | 0.007 | 0.016* |
| swebench_pro | all files (+new-file covariate) | missed | same level-2 module as seed | 222 (136/19) | 0.71 | 0.12 [0.03,0.49] | 0.003 | 0.016* |
| swebench_pro | all files (+new-file covariate) | missed | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | all files (+new-file covariate) | never | dir distance from seed (+1 hop) | 222 (118/16) | 0.54 | 1.11 [0.94,1.32] | 0.209 | 0.314 |
| swebench_pro | all files (+new-file covariate) | never | same directory as seed | 222 (118/16) | 0.54 | 0.63 [0.16,2.52] | 0.511 | 0.654 |
| swebench_pro | all files (+new-file covariate) | never | same level-2 module as seed | 222 (118/16) | 0.54 | 0.13 [0.03,0.54] | 0.005 | 0.016* |
| swebench_pro | all files (+new-file covariate) | never | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | dir distance from seed (+1 hop) | 222 (119/16) | 0.58 | 1.04 [0.90,1.21] | 0.582 | 0.654 |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | same directory as seed | 222 (119/16) | 0.58 | 0.79 [0.22,2.83] | 0.713 | 0.713 |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | same level-2 module as seed | 222 (119/16) | 0.58 | 0.22 [0.07,0.70] | 0.010 | 0.018* |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| deepswe | existing files, all seeds | missed | dir distance from seed (+1 hop) | 294 (163/18) | 0.18 | 0.87 [0.64,1.19] | 0.380 | 0.651 |
| deepswe | existing files, all seeds | missed | same directory as seed | 294 (163/18) | 0.18 | 0.44 [0.12,1.63] | 0.222 | 0.651 |
| deepswe | existing files, all seeds | missed | same level-2 module as seed | 294 (163/18) | 0.18 | 0.63 [0.18,2.21] | 0.469 | 0.704 |
| deepswe | existing files, all seeds | missed | import hops from seed (+1; 7 = unconnected) | 267 (159/17) | 0.20 | 0.63 [0.45,0.88] | 0.007 | 0.083 |
| deepswe | existing files, all seeds | never | dir distance from seed (+1 hop) | 294 (143/15) | 0.12 | 1.00 [0.67,1.50] | 0.983 | 0.983 |
| deepswe | existing files, all seeds | never | same directory as seed | 294 (143/15) | 0.12 | 0.48 [0.11,2.13] | 0.335 | 0.651 |
| deepswe | existing files, all seeds | never | same level-2 module as seed | 294 (143/15) | 0.12 | 0.85 [0.18,4.03] | 0.838 | 0.983 |
| deepswe | existing files, all seeds | never | import hops from seed (+1; 7 = unconnected) | 267 (139/14) | 0.13 | 0.83 [0.57,1.19] | 0.301 | 0.651 |
| deepswe | existing files, all seeds | not_in_r0 | dir distance from seed (+1 hop) | 294 (194/25) | 0.20 | 1.41 [0.96,2.07] | 0.082 | 0.327 |
| deepswe | existing files, all seeds | not_in_r0 | same directory as seed | 294 (194/25) | 0.20 | 0.88 [0.34,2.29] | 0.798 | 0.983 |
| deepswe | existing files, all seeds | not_in_r0 | same level-2 module as seed | 294 (194/25) | 0.20 | 0.93 [0.32,2.72] | 0.901 | 0.983 |
| deepswe | existing files, all seeds | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 267 (181/22) | 0.21 | 1.70 [0.96,3.00] | 0.068 | 0.327 |
| deepswe | existing files, seed is a reference file | missed | dir distance from seed (+1 hop) | 171 (114/12) | 0.24 | 0.63 [0.44,0.90] | 0.011 | 0.066 |
| deepswe | existing files, seed is a reference file | missed | same directory as seed | 171 (114/12) | 0.24 | 1.10 [0.23,5.19] | 0.905 | 0.980 |
| deepswe | existing files, seed is a reference file | missed | same level-2 module as seed | 171 (114/12) | 0.24 | 6.77 [0.68,67.56] | 0.103 | 0.276 |
| deepswe | existing files, seed is a reference file | missed | import hops from seed (+1; 7 = unconnected) | 157 (110/11) | 0.25 | 0.54 [0.37,0.79] | 0.002 | 0.020* |
| deepswe | existing files, seed is a reference file | never | dir distance from seed (+1 hop) | 171 (108/11) | 0.16 | 0.74 [0.50,1.12] | 0.153 | 0.276 |
| deepswe | existing files, seed is a reference file | never | same directory as seed | 171 (108/11) | 0.16 | 1.02 [0.18,5.72] | 0.980 | 0.980 |
| deepswe | existing files, seed is a reference file | never | same level-2 module as seed | 171 (108/11) | 0.16 | 5.70 [0.41,78.32] | 0.193 | 0.290 |
| deepswe | existing files, seed is a reference file | never | import hops from seed (+1; 7 = unconnected) | 157 (104/10) | 0.17 | 0.75 [0.51,1.11] | 0.149 | 0.276 |
| deepswe | existing files, seed is a reference file | not_in_r0 | dir distance from seed (+1 hop) | 171 (125/14) | 0.22 | 1.51 [0.85,2.70] | 0.161 | 0.276 |
| deepswe | existing files, seed is a reference file | not_in_r0 | same directory as seed | 171 (125/14) | 0.22 | 0.77 [0.17,3.42] | 0.734 | 0.881 |
| deepswe | existing files, seed is a reference file | not_in_r0 | same level-2 module as seed | 171 (125/14) | 0.22 | 0.68 [0.10,4.56] | 0.690 | 0.881 |
| deepswe | existing files, seed is a reference file | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 157 (115/12) | 0.22 | 1.66 [0.86,3.21] | 0.130 | 0.276 |
| deepswe | all files (+new-file covariate) | missed | dir distance from seed (+1 hop) | 374 (315/37) | 0.36 | 0.87 [0.64,1.19] | 0.379 | 0.682 |
| deepswe | all files (+new-file covariate) | missed | same directory as seed | 374 (315/37) | 0.36 | 0.44 [0.12,1.63] | 0.221 | 0.664 |
| deepswe | all files (+new-file covariate) | missed | same level-2 module as seed | 374 (315/37) | 0.36 | 0.63 [0.18,2.21] | 0.469 | 0.682 |
| deepswe | all files (+new-file covariate) | missed | import hops from seed (+1; 7 = unconnected) | 341 (292/34) | 0.37 | 0.63 [0.45,0.88] | 0.007 | 0.082 |
| deepswe | all files (+new-file covariate) | never | dir distance from seed (+1 hop) | 374 (276/31) | 0.27 | 1.12 [0.79,1.60] | 0.509 | 0.682 |
| deepswe | all files (+new-file covariate) | never | same directory as seed | 374 (276/31) | 0.27 | 0.65 [0.21,2.01] | 0.454 | 0.682 |
| deepswe | all files (+new-file covariate) | never | same level-2 module as seed | 374 (276/31) | 0.27 | 0.90 [0.30,2.70] | 0.847 | 0.924 |
| deepswe | all files (+new-file covariate) | never | import hops from seed (+1; 7 = unconnected) | 341 (259/29) | 0.28 | 0.89 [0.63,1.26] | 0.511 | 0.682 |
| deepswe | all files (+new-file covariate) | not_in_r0 | dir distance from seed (+1 hop) | 374 (304/37) | 0.31 | 1.39 [1.01,1.90] | 0.042 | 0.168 |
| deepswe | all files (+new-file covariate) | not_in_r0 | same directory as seed | 374 (304/37) | 0.31 | 0.88 [0.40,1.93] | 0.748 | 0.898 |
| deepswe | all files (+new-file covariate) | not_in_r0 | same level-2 module as seed | 374 (304/37) | 0.31 | 1.03 [0.43,2.44] | 0.950 | 0.950 |
| deepswe | all files (+new-file covariate) | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 341 (291/34) | 0.33 | 2.06 [1.16,3.65] | 0.014 | 0.082 |

Miss rates by directory distance from the seed:

| bench | band | files | missed | never | not_in_r0 |
|---|---|---|---|---|---|
| deepswe | same dir | 76 | 0.07 | 0.05 | 0.17 |
| deepswe | 1-2 hops | 128 | 0.18 | 0.12 | 0.13 |
| deepswe | 3-4 hops | 78 | 0.32 | 0.21 | 0.35 |
| deepswe | 5+ hops | 12 | 0.08 | 0.08 | 0.17 |
| featurebench | same dir | 43 | 0.63 | 0.21 | 0.16 |
| featurebench | 1-2 hops | 144 | 0.56 | 0.03 | 0.01 |
| featurebench | 3-4 hops | 65 | 0.75 | 0.08 | 0.0 |
| swebench_pro | same dir | 30 | 0.43 | 0.4 | 0.57 |
| swebench_pro | 1-2 hops | 63 | 0.71 | 0.59 | 0.65 |
| swebench_pro | 3-4 hops | 56 | 0.64 | 0.45 | 0.48 |
| swebench_pro | 5+ hops | 57 | 0.84 | 0.56 | 0.58 |

Miss rates by import hops from the seed (FeatureBench; DeepSWE python/go/ts/js):

| bench | iband | files | missed | never | not_in_r0 |
|---|---|---|---|---|---|
| deepswe | 1 hop | 117 | 0.1 | 0.04 | 0.17 |
| deepswe | 2 hops | 83 | 0.33 | 0.22 | 0.18 |
| deepswe | 3-6 hops | 32 | 0.22 | 0.22 | 0.34 |
| deepswe | unconnected | 35 | 0.2 | 0.14 | 0.26 |
| featurebench | 1 hop | 81 | 0.56 | 0.07 | 0.05 |
| featurebench | 2 hops | 155 | 0.65 | 0.08 | 0.02 |
| featurebench | 3-6 hops | 16 | 0.62 | 0.06 | 0.06 |
