# Independent verification report

B (Spearman perms)=5000, B (rank-biserial perms)=5000, seed 12345 (numpy default_rng). Two-sided p=(hits+1)/(B+1). BH within each (test, bench, kind[, outcome]) family.

## Notes
swebench_pro: files_read has zeros -> log10(y+1) used (affects adj only; raw rho is rank-invariant)
swebench_pro: n_search has zeros -> log10(y+1) used (affects adj only; raw rho is rank-invariant)

## Data checks
deepswe: a_files==g_files in 10/50; spearman=0.767
featurebench: a_files==g_files in 21/21; spearman=1.000
swebench_pro: a_files==g_files in 22/61; spearman=0.561
deepswe: a_dirs==g_dirs in 22/50; spearman=0.846
featurebench: a_dirs==g_dirs in 21/21; spearman=1.000
swebench_pro: a_dirs==g_dirs in 25/61; spearman=0.561
deepswe: a_lines==g_lines in 0/50; spearman=0.476
featurebench: a_lines==g_lines in 2/21; spearman=0.983
swebench_pro: a_lines==g_lines in 1/61; spearman=0.466
deepswe: a_dos_dir==g_dos_dir in 4/50; spearman=0.819
featurebench: a_dos_dir==g_dos_dir in 7/21; spearman=0.997
swebench_pro: a_dos_dir==g_dos_dir in 16/61; spearman=0.605
deepswe: a_focus==g_focus in 1/50; spearman=0.755
featurebench: a_focus==g_focus in 3/21; spearman=0.996
swebench_pro: a_focus==g_focus in 15/61; spearman=0.556
deepswe: a_files != a_in_gold + a_extra in 0 rows; cost_r0>cost_usd in 0; a_dirs>a_files in 0; files_read>n_read+n_read_partial in 13
featurebench: a_files != a_in_gold + a_extra in 0 rows; cost_r0>cost_usd in 0; a_dirs>a_files in 0; files_read>n_read+n_read_partial in 3
swebench_pro: a_files != a_in_gold + a_extra in 0 rows; cost_r0>cost_usd in 0; a_dirs>a_files in 0; files_read>n_read+n_read_partial in 14
deepswe subagent_calls nonzero: [29] n_subagent nonzero: 1
deepswe nav_following_code nonzero: [0.471, 0.182]
deepswe phase counts: {'main': 40, 'pilot': 10} auth: {'subscription': 30, 'api_key': 20} lang: {'python': 18, 'go': 16, 'ts': 8, 'rust': 5, 'js': 3}
deepswe a_units>a_files rows: 0; g_units>g_files rows: 0

## V1 featurebench raw (n=21, 16 tests)
```
        x          y    stat      p      q
   a_dirs   n_search  0.9114 0.0002 0.0002
   a_dirs tool_calls  0.9027 0.0002 0.0002
   a_dirs files_read  0.8851 0.0002 0.0002
  a_files   n_search  0.8689 0.0002 0.0002
  a_files tool_calls  0.8615 0.0002 0.0002
  a_files files_read  0.8391 0.0002 0.0002
a_dos_dir tool_calls  0.8108 0.0002 0.0002
a_dos_dir   n_search  0.8022 0.0002 0.0002
  a_files    cost_r0  0.8004 0.0002 0.0002
  a_focus tool_calls -0.7936 0.0002 0.0002
   a_dirs    cost_r0  0.7875 0.0002 0.0002
a_dos_dir files_read  0.7691 0.0006 0.0006
  a_focus   n_search -0.7577 0.0002 0.0002
  a_focus    cost_r0 -0.7442 0.0002 0.0002
  a_focus files_read -0.7107 0.0002 0.0002
a_dos_dir    cost_r0  0.6510 0.0014 0.0014
```

## V1 featurebench adj (n=21, 16 tests)
```
        x          y    stat      p      q
   a_dirs   n_search  0.7940 0.0002 0.0006
   a_dirs    cost_r0  0.7816 0.0002 0.0006
   a_dirs tool_calls  0.7626 0.0002 0.0006
   a_dirs files_read  0.7586 0.0002 0.0006
a_dos_dir    cost_r0  0.7475 0.0002 0.0006
a_dos_dir   n_search  0.7416 0.0004 0.0008
a_dos_dir files_read  0.7266 0.0004 0.0008
a_dos_dir tool_calls  0.7188 0.0004 0.0008
  a_files files_read  0.6460 0.0016 0.0028
  a_files   n_search  0.6213 0.0042 0.0067
  a_files tool_calls  0.6037 0.0046 0.0067
  a_files    cost_r0  0.5933 0.0070 0.0093
  a_focus files_read -0.5234 0.0174 0.0199
  a_focus   n_search -0.5221 0.0130 0.0160
  a_focus tool_calls -0.5026 0.0244 0.0260
  a_focus    cost_r0 -0.4844 0.0282 0.0282
```

## V1 swebench_pro raw (n=61, 16 tests)
```
        x          y    stat      p      q
  a_files files_read  0.5314 0.0002 0.0016
  a_focus files_read -0.5026 0.0002 0.0016
   a_dirs files_read  0.4802 0.0008 0.0023
a_dos_dir files_read  0.4413 0.0006 0.0023
   a_dirs tool_calls  0.4340 0.0010 0.0023
   a_dirs   n_search  0.4232 0.0010 0.0023
  a_files    cost_r0  0.4196 0.0008 0.0023
  a_files tool_calls  0.4132 0.0016 0.0028
  a_files   n_search  0.4006 0.0014 0.0028
a_dos_dir tool_calls  0.3846 0.0042 0.0047
  a_focus tool_calls -0.3764 0.0026 0.0042
a_dos_dir   n_search  0.3721 0.0034 0.0045
  a_focus   n_search -0.3689 0.0034 0.0045
   a_dirs    cost_r0  0.3681 0.0044 0.0047
  a_focus    cost_r0 -0.3656 0.0038 0.0047
a_dos_dir    cost_r0  0.3113 0.0158 0.0158
```

## V1 swebench_pro adj (n=61, 16 tests)
```
        x          y    stat      p      q
  a_focus files_read -0.4268 0.0014 0.0112
  a_files files_read  0.4254 0.0010 0.0112
   a_dirs files_read  0.3718 0.0046 0.0245
a_dos_dir files_read  0.3474 0.0066 0.0264
   a_dirs   n_search  0.2909 0.0238 0.0611
   a_dirs tool_calls  0.2886 0.0228 0.0611
  a_focus tool_calls -0.2774 0.0304 0.0611
  a_focus   n_search -0.2708 0.0354 0.0611
  a_files tool_calls  0.2691 0.0382 0.0611
  a_files   n_search  0.2683 0.0370 0.0611
a_dos_dir tool_calls  0.2575 0.0460 0.0613
a_dos_dir   n_search  0.2543 0.0448 0.0613
  a_files    cost_r0  0.1667 0.2076 0.2555
  a_focus    cost_r0 -0.1567 0.2314 0.2644
   a_dirs    cost_r0  0.1289 0.3191 0.3404
a_dos_dir    cost_r0  0.0908 0.4815 0.4815
```

## V1 deepswe raw (n=50, 28 tests)
```
        x          y    stat      p      q
  a_files files_read  0.6579 0.0002 0.0014
  a_files   n_search  0.5940 0.0002 0.0014
  g_files files_read  0.5837 0.0002 0.0014
  g_files   n_search  0.5316 0.0006 0.0024
   a_dirs files_read  0.5182 0.0002 0.0014
a_dos_dir files_read  0.5058 0.0004 0.0022
  a_focus files_read -0.4963 0.0006 0.0024
  a_files tool_calls  0.4602 0.0008 0.0028
  g_files tool_calls  0.4602 0.0018 0.0050
  a_files    cost_r0  0.4583 0.0010 0.0031
  g_files    cost_r0  0.4188 0.0044 0.0103
   a_dirs   n_search  0.4082 0.0042 0.0103
  a_focus   n_search -0.3701 0.0088 0.0190
  a_focus tool_calls -0.3636 0.0108 0.0216
   a_dirs    cost_r0  0.3509 0.0134 0.0250
a_dos_dir    cost_r0  0.3465 0.0168 0.0290
a_dos_dir   n_search  0.3343 0.0176 0.0290
   a_dirs tool_calls  0.3299 0.0224 0.0348
a_dos_dir tool_calls  0.3165 0.0258 0.0380
  a_focus    cost_r0 -0.2831 0.0498 0.0697
  a_units files_read  0.1340 0.3455 0.4607
  a_units    cost_r0  0.1149 0.4175 0.5314
  a_units   n_search  0.1123 0.4373 0.5324
  a_units tool_calls  0.1080 0.4585 0.5349
  g_units   n_search  0.0866 0.5513 0.6174
  g_units files_read  0.0792 0.5919 0.6374
  g_units tool_calls  0.0661 0.6503 0.6744
  g_units    cost_r0  0.0420 0.7764 0.7764
```

## V1 deepswe adj (n=50, 28 tests)
```
        x          y    stat      p      q
  a_files files_read  0.5536 0.0006 0.0078
  g_files files_read  0.5194 0.0006 0.0078
   a_dirs files_read  0.4443 0.0012 0.0078
  g_files   n_search  0.4366 0.0020 0.0093
a_dos_dir files_read  0.4363 0.0014 0.0078
  a_files   n_search  0.4256 0.0014 0.0078
  a_focus files_read -0.4236 0.0028 0.0112
  g_files tool_calls  0.3840 0.0070 0.0245
  g_files    cost_r0  0.3501 0.0148 0.0460
  a_files tool_calls  0.3303 0.0186 0.0521
  a_focus tool_calls -0.2865 0.0454 0.1029
  a_files    cost_r0  0.2864 0.0402 0.1023
   a_dirs   n_search  0.2811 0.0478 0.1029
  a_focus   n_search -0.2504 0.0774 0.1530
a_dos_dir tool_calls  0.2487 0.0820 0.1530
   a_dirs tool_calls  0.2385 0.0966 0.1640
a_dos_dir    cost_r0  0.2334 0.0996 0.1640
a_dos_dir   n_search  0.2180 0.1344 0.2090
   a_dirs    cost_r0  0.2043 0.1534 0.2260
  a_focus    cost_r0 -0.1833 0.1974 0.2763
  a_units files_read  0.1398 0.3317 0.4423
  a_units    cost_r0  0.1228 0.3903 0.4968
  a_units tool_calls  0.1078 0.4711 0.5735
  g_units   n_search  0.0941 0.5205 0.6038
  g_units files_read  0.0904 0.5391 0.6038
  a_units   n_search  0.0802 0.5769 0.6213
  g_units tool_calls  0.0605 0.6725 0.6974
  g_units    cost_r0  0.0365 0.7934 0.7934
```

## V1sens
```
       bench      kind         x          y    stat      p   q  n
swebench_pro adj_drop0   a_files   n_search  0.2453 0.0594 NaN 60
swebench_pro adj_drop0    a_dirs   n_search  0.2694 0.0376 NaN 60
swebench_pro adj_drop0 a_dos_dir   n_search  0.2326 0.0750 NaN 60
swebench_pro adj_drop0   a_focus   n_search -0.2489 0.0510 NaN 60
swebench_pro adj_drop0   a_files files_read  0.4214 0.0014 NaN 59
swebench_pro adj_drop0    a_dirs files_read  0.3671 0.0050 NaN 59
swebench_pro adj_drop0 a_dos_dir files_read  0.3385 0.0076 NaN 59
swebench_pro adj_drop0   a_focus files_read -0.4183 0.0014 NaN 59
```

## V2
```
  bench kind         x          y    stat      p      q  n
deepswe  raw   a_files    r0_pass -0.0499 0.8040 0.9388 50
deepswe  raw    a_dirs    r0_pass -0.0146 0.9388 0.9388 50
deepswe  raw a_dos_dir    r0_pass -0.0146 0.9358 0.9388 50
deepswe  raw   a_focus    r0_pass -0.0166 0.9372 0.9388 50
deepswe  raw   a_units    r0_pass -0.0561 0.7552 0.9388 50
deepswe  raw   g_units    r0_pass -0.0832 0.6681 0.9388 50
deepswe  raw   g_files    r0_pass  0.1933 0.3007 0.9022 50
deepswe  raw   g_lines    r0_pass  0.2848 0.1358 0.6110 50
deepswe  raw   a_lines    r0_pass -0.4407 0.0164 0.1476 50
deepswe  adj   a_files    r0_pass  0.3825 0.0400 0.2799 50
deepswe  adj    a_dirs    r0_pass  0.3347 0.0800 0.2799 50
deepswe  adj a_dos_dir    r0_pass  0.1351 0.4831 0.5636 50
deepswe  adj   a_focus    r0_pass -0.1850 0.3231 0.5636 50
deepswe  adj   a_units    r0_pass  0.0728 0.7143 0.7143 50
deepswe  adj   g_units    r0_pass -0.1559 0.4117 0.5636 50
deepswe  adj   g_files    r0_pass  0.1642 0.3949 0.5636 50
deepswe  raw   a_files final_pass -0.1429 0.5517 0.7361 50
deepswe  raw    a_dirs final_pass -0.3223 0.1694 0.5081 50
deepswe  raw a_dos_dir final_pass -0.2890 0.2334 0.5250 50
deepswe  raw   a_focus final_pass  0.0166 0.9500 0.9500 50
deepswe  raw   a_units final_pass -0.1860 0.4403 0.7361 50
deepswe  raw   g_units final_pass -0.1429 0.5725 0.7361 50
deepswe  raw   g_files final_pass  0.0897 0.7275 0.8184 50
deepswe  raw   g_lines final_pass  0.5548 0.0180 0.1620 50
deepswe  raw   a_lines final_pass -0.4585 0.0566 0.2546 50
deepswe  adj   a_files final_pass  0.2126 0.3799 0.9242 50
deepswe  adj    a_dirs final_pass -0.0033 0.9970 0.9970 50
deepswe  adj a_dos_dir final_pass -0.1561 0.5199 0.9242 50
deepswe  adj   a_focus final_pass -0.1561 0.5281 0.9242 50
deepswe  adj   a_units final_pass -0.0565 0.8136 0.9970 50
deepswe  adj   g_units final_pass -0.2757 0.2569 0.9242 50
deepswe  adj   g_files final_pass -0.0166 0.9602 0.9970 50
```

## V3
```
  bench kind                   x                    y    stat      p      q  n
deepswe  raw  nav_unseen_touched           final_pass -0.4452 0.0580 0.2899 50
deepswe  raw  nav_following_code           final_pass  0.0465 1.0000 1.0000 50
deepswe  raw        search_share           final_pass -0.3123 0.1996 0.4989 50
deepswe  raw      subagent_calls           final_pass  0.0233 1.0000 1.0000 50
deepswe  raw gold_found_pre_edit           final_pass  0.1296 0.5899 0.9831 50
deepswe  adj  nav_unseen_touched           final_pass -0.4684 0.0512 0.0853 50
deepswe  adj  nav_following_code           final_pass  0.6013 0.0078 0.0390 50
deepswe  adj        search_share           final_pass -0.3953 0.0982 0.1227 50
deepswe  adj      subagent_calls           final_pass -0.5083 0.0302 0.0755 50
deepswe  adj gold_found_pre_edit           final_pass  0.1827 0.4723 0.4723 50
deepswe  raw  nav_unseen_touched final_pass_committed -0.3839 0.0864 0.2160 50
deepswe  raw  nav_following_code final_pass_committed  0.0476 1.0000 1.0000 50
deepswe  raw        search_share final_pass_committed -0.4256 0.0588 0.2160 50
deepswe  raw      subagent_calls final_pass_committed -0.1250 0.1624 0.2706 50
deepswe  raw gold_found_pre_edit final_pass_committed  0.2381 0.2849 0.3562 50
deepswe  adj  nav_unseen_touched final_pass_committed -0.4048 0.0770 0.0962 50
deepswe  adj  nav_following_code final_pass_committed  0.4405 0.0490 0.0817 50
deepswe  adj        search_share final_pass_committed -0.4940 0.0262 0.0655 50
deepswe  adj      subagent_calls final_pass_committed -0.6012 0.0048 0.0240 50
deepswe  adj gold_found_pre_edit final_pass_committed  0.2679 0.2486 0.2486 50
```

## V4
```
       bench      kind         x          y    stat      p   q  n
     deepswe  a_dirs>1  a_dirs>1 tool_calls -0.2508 0.5355 NaN 33
     deepswe  a_dirs>1  a_dirs>1   n_search -0.0947 0.8198 NaN 33
     deepswe  a_dirs>1  a_dirs>1 files_read  0.2967 0.4385 NaN 33
     deepswe g_units>1 g_units>1 tool_calls -0.1037 0.5547 NaN 50
     deepswe g_units>1 g_units>1   n_search -0.0372 0.8300 NaN 50
     deepswe g_units>1 g_units>1 files_read -0.1250 0.4939 NaN 50
featurebench  a_dirs>1  a_dirs>1 tool_calls  0.9000 0.0132 NaN 14
featurebench  a_dirs>1  a_dirs>1   n_search  0.9000 0.0128 NaN 14
featurebench  a_dirs>1  a_dirs>1 files_read  1.0000 0.0030 NaN 14
swebench_pro  a_dirs>1  a_dirs>1 tool_calls  0.2628 0.1192 NaN 61
swebench_pro  a_dirs>1  a_dirs>1   n_search  0.2945 0.0728 NaN 61
swebench_pro  a_dirs>1  a_dirs>1 files_read  0.3082 0.0590 NaN 61
```

## V5
```
       bench kind x                  y   stat   p   q  n
swebench_pro  mdr   min_detectable_rho 0.3521 NaN NaN 61
     deepswe  mdr   min_detectable_rho 0.3873 NaN NaN 50
featurebench  mdr   min_detectable_rho 0.5786 NaN NaN 21
```

## V6
```
  bench       kind             x          y    stat      p   q  n
deepswe logit_coef         const final_pass -3.7807 0.4642 NaN 50
deepswe   logit_se         const final_pass  5.1649    NaN NaN 50
deepswe logit_coef log10_g_lines final_pass  2.1999 0.2530 NaN 50
deepswe   logit_se log10_g_lines final_pass  1.9245    NaN NaN 50
deepswe logit_coef       g_units final_pass -0.1558 0.5130 NaN 50
deepswe   logit_se       g_units final_pass  0.2381    NaN NaN 50
```

## V4 stratum counts
```
deepswe a_dirs>1 tercile0: n=17 scattered=14 localized=3
deepswe a_dirs>1 tercile1: n=16 scattered=15 localized=1
deepswe a_dirs>1 tercile2: n=17 scattered=17 localized=0
deepswe g_units>1 tercile0: n=17 scattered=13 localized=4
deepswe g_units>1 tercile1: n=16 scattered=8 localized=8
deepswe g_units>1 tercile2: n=17 scattered=10 localized=7
featurebench a_dirs>1 tercile0: n=7 scattered=5 localized=2
featurebench a_dirs>1 tercile1: n=7 scattered=5 localized=2
featurebench a_dirs>1 tercile2: n=7 scattered=7 localized=0
swebench_pro a_dirs>1 tercile0: n=21 scattered=4 localized=17
swebench_pro a_dirs>1 tercile1: n=20 scattered=11 localized=9
swebench_pro a_dirs>1 tercile2: n=20 scattered=11 localized=9
```

## V6 detail
```
                           Logit Regression Results                           
==============================================================================
Dep. Variable:             final_pass   No. Observations:                   50
Model:                          Logit   Df Residuals:                       47
Method:                           MLE   Df Model:                            2
Date:                Mon, 23 Nov 2026   Pseudo R-squ.:                 0.03698
Time:                        22:15:16   Log-Likelihood:                -19.499
converged:                       True   LL-Null:                       -20.248
Covariance Type:            nonrobust   LLR p-value:                    0.4729
=================================================================================
                    coef    std err          z      P>|z|      [0.025      0.975]
---------------------------------------------------------------------------------
const            -3.7807      5.165     -0.732      0.464     -13.904       6.342
log10_g_lines     2.1999      1.925      1.143      0.253      -1.572       5.972
g_units          -0.1558      0.238     -0.654      0.513      -0.622       0.311
=================================================================================
converged=True llf=-19.4993 llnull=-20.2482 LLR p=0.4729 pseudoR2=0.0370
pred prob range: 0.5017..0.9334
corr(log10 g_lines, g_units) spearman = -0.1619
final_pass==0 runs:
                                        task  g_lines  g_units  a_lines  phase    lang          auth  rounds
1    csstree-shorthand-expansion-compression      448      1.0     1164  pilot      js  subscription      20
4           clack-async-autocomplete-options      505      2.0      593  pilot      ts  subscription      20
6            pest-character-class-coalescing      441      4.0      586  pilot    rust  subscription      20
9                helm-array-merge-strategies      514      6.0      917  pilot      go  subscription      19
16  boa-hierarchical-evaluation-cancellation      500      1.0     1506   main    rust       api_key      20
34              termenv-preserve-ansi-resets      472      2.0      658   main      go  subscription      20
42          gql-incremental-graphql-delivery      440      3.0     1226   main  python  subscription      20
g_units x final_pass:
final_pass  0   1
g_units          
1.0         2  17
2.0         2  11
3.0         1   9
4.0         1   0
5.0         0   2
6.0         1   3
7.0         0   1
g_lines: fail range 440..514, pass range 62..976
g_units: fail range 1.0..6.0, pass range 1.0..7.0
final_pass vs final_pass_committed:
final_pass_committed  0.0  1.0
final_pass                    
0                       7    0
1                       1   42
r0_pass vs final_pass:
final_pass  0   1
r0_pass          
0           7   6
1           0  37
```