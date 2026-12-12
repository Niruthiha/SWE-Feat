#!/usr/bin/env python3
"""Part B statistics on events.csv, needed_found.csv and run_navigation.csv.

Needs pandas, numpy, scipy, statsmodels (a venv: see README.md). Run from the repo root:
  ~/navenv/bin/python analysis/navigation/stats_navigation.py
Writes analysis/navigation/stats/*.csv and stats/stats_out.txt.

1. What the agent does: share of calls of each type, per benchmark (main thread, up to first "done").
2. Where the tokens go: tool-result tokens by activity (estimated, characters / 4) and reported thinking tokens.
3. How needed files were found: label counts per benchmark.
4. Does location matter? Per needed file, mixed logistic models (run and repository random intercepts,
   statsmodels BinomialBayesMixedGLM, variational Bayes) of
     (a) missed (not opened before the first edit),
     (b) found by a search (symbol or text search) -- among files the agent opened,
     (c) found by a listing or as a neighbour (directory listing / same folder) -- among files opened,
   on folder steps (dir_dist), import hops (0 when there is no path) + a no-path indicator, sym_cue and log10 lines.
   Per benchmark and pooled with benchmark as a factor. As a frequentist check: GEE logit clustered by run.
   Calls taken to open a file: linear mixed model (run random intercept) of log10(calls to open).
5. Effort: log10 cost gap between scattered (a0_dirs > 1) and localized runs, with and without navigation measures,
   per benchmark (OLS, HC3 standard errors; and the same on ranks).
6. Pass vs fail (FeatureBench, DeepSWE only): medians and exact Mann-Whitney / Fisher tests.
"""
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

warnings.filterwarnings('ignore')
D = 'analysis/navigation'
O = os.path.join(D, 'stats')
os.makedirs(O, exist_ok=True)
BENCH = ['featurebench', 'swebench_pro', 'deepswe']
LOG = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)


E = pd.read_csv(os.path.join(D, 'events.csv'))
N = pd.read_csv(os.path.join(D, 'needed_found.csv'))
R = pd.read_csv(os.path.join(D, 'run_navigation.csv'))
M = E[(E.agent == 'main') & (E.after_first_done == 0)].copy()

# ---------------------------------------------------------------- 1. call types
T = pd.crosstab(M.type, M.bench, normalize='columns').round(3)
T['all_runs_n'] = M.type.value_counts()
T.to_csv(os.path.join(O, 'call_types_by_bench.csv'))
Tp = pd.crosstab(M[M.before_first_edit == 1].type, M[M.before_first_edit == 1].bench, normalize='columns').round(3)
Tp.to_csv(os.path.join(O, 'call_types_before_first_edit_by_bench.csv'))
say('== 1. share of calls by primary type (all calls up to first done)\n', T.to_string())
say('\n== share of calls by primary type, before the first edit\n', Tp.to_string())

flags = [c for c in E.columns if c.startswith('f_')]
F = M.groupby('bench')[flags].mean().T.round(3)
F.to_csv(os.path.join(O, 'call_flags_by_bench.csv'))
say('\n== share of calls that CONTAIN each activity (a call can contain several)\n', F.to_string())

meas = ['calls', 'calls_pre_edit', 'pre_calls_with_any_search', 'pre_calls_with_any_read', 'files_read_pre',
        'share_symbol_of_search', 'share_part_of_code_reads', 'precision_gold', 'precision_own', 'coverage_pre_edit',
        'calls_to_first_ref_file', 'tokens_to_first_ref_file', 'rereads', 'reread_share', 'pre_calls_with_read_doc',
        'pre_calls_with_read_test', 'pre_calls_with_git_history', 'pre_calls_with_run_code', 'pre_calls_with_run_tests',
        'sym_searches', 'sym_search_then_open', 'def_chains']
desc = R.groupby('bench')[meas].agg(['median', lambda s: s.quantile(.25), lambda s: s.quantile(.75), 'mean']).T
desc.index = [f'{a}|{"q25" if b == "<lambda_0>" else "q75" if b == "<lambda_1>" else b}' for a, b in desc.index]
desc.round(3).to_csv(os.path.join(O, 'run_measures_by_bench.csv'))
say('\n== per-run navigation measures (median [IQR])')
for m in meas:
    say(f'{m:30s}', '  '.join(f'{b[:5]} {R[R.bench == b][m].median():.3g} [{R[R.bench == b][m].quantile(.25):.3g}-{R[R.bench == b][m].quantile(.75):.3g}]' for b in BENCH))
say('runs with >=1 doc read before first edit:', {b: int((R[R.bench == b].pre_calls_with_read_doc > 0).sum()) for b in BENCH})
say('runs with >=1 test read before first edit:', {b: int((R[R.bench == b].pre_calls_with_read_test > 0).sum()) for b in BENCH})
say('runs with >=1 git history call before first edit:', {b: int((R[R.bench == b].pre_calls_with_git_history > 0).sum()) for b in BENCH})
say('runs with >=1 definition chain:', {b: int((R[R.bench == b].def_chains > 0).sum()) for b in BENCH})

# ---------------------------------------------------------------- 2. tokens
tok = ['tok_result_reading', 'tok_result_searching', 'tok_result_running', 'tok_result_editing', 'tok_result_git',
       'tok_result_other', 'tok_input_editing', 'tok_input_running', 'tok_input_other', 'tok_visible_text', 'thinking_tokens_reported']
TK = R.groupby('bench')[tok].sum()
TKs = TK.div(TK.sum(axis=1), axis=0).round(3)
TKs.T.to_csv(os.path.join(O, 'token_shares_by_bench.csv'))
say('\n== where the tokens go: share of each kind, summed over runs (results = what tools returned, est. chars/4;'
    ' inputs = what the agent wrote into tool calls, est.; thinking = reported)\n', TKs.T.to_string())
say('per-run median tokens:\n', R.groupby('bench')[tok].median().T.round(0).to_string())
say('reported thinking vs estimate by subtraction (median):',
    R.groupby('bench')[['thinking_tokens_reported', 'thinking_est_by_subtraction', 'output_tokens_reported']].median().to_string())

# ---------------------------------------------------------------- 3. how found
L = pd.crosstab(N.found_label, N.bench, margins=True)
Ls = pd.crosstab(N.found_label, N.bench, normalize='columns').round(3)
L.to_csv(os.path.join(O, 'found_labels_by_bench.csv'))
Ls.to_csv(os.path.join(O, 'found_labels_share_by_bench.csv'))
say('\n== how each needed file was first come across (counts, then shares)\n', L.to_string(), '\n', Ls.to_string())
opened = N[N.found_label != 'never_opened']
Lo = pd.crosstab(opened.found_label, opened.bench, normalize='columns').round(3)
Lo.to_csv(os.path.join(O, 'found_labels_share_opened_by_bench.csv'))
say('\n== same, among files the agent opened in round 0\n', Lo.to_string())
Lpre = pd.crosstab(N.found_label, [N.bench, N.status]).to_string()
say('\n== labels by status (pre_edit / late / never)\n', Lpre)
say('never opened but shown by:', N.never_opened_but_shown_by.value_counts().to_dict())
# runs contributing
say('needed files per run (median):', N.groupby(['bench', 'run']).size().groupby('bench').median().to_dict())
say('share of needed files found by search, per run, median:',
    opened.assign(s=opened.found_label.isin(['symbol_search', 'text_search'])).groupby(['bench', 'run']).s.mean().groupby('bench').median().round(2).to_dict())

# ---------------------------------------------------------------- 4. location models
X = N.copy()
X['no_path'] = X.no_import_path
X['hops0'] = X.imp_hops.fillna(0).where(X.no_import_path == 0, 0)
X['log_lines'] = np.log10(X.lines.clip(lower=1))
X['by_search'] = X.found_label.isin(['symbol_search', 'text_search']).astype(int)
X['by_neighbour'] = X.found_label.isin(['directory_listing', 'same_folder_as_open_file']).astype(int)
X['by_import'] = (X.found_label == 'import_from_read_file').astype(int)
X['opened'] = (X.found_label != 'never_opened').astype(int)
X = X[X.no_import_path.notna()].copy()
X['run_id'] = X.run.astype('category').cat.codes
X['repo_id'] = X.repo.astype('category').cat.codes
preds = 'dir_dist + no_path + hops0 + sym_cue + log_lines'
rows = []


def fit_bayes(df, y, label, with_bench=False):
    use = [v for v in ['dir_dist', 'no_path', 'hops0', 'sym_cue', 'log_lines'] if df[v].nunique() > 1 and
           (v not in ('no_path', 'sym_cue') or df[v].sum() >= 3)]          # drop predictors (nearly) constant in this subset
    f = f'{y} ~ ' + ' + '.join(use) + (' + C(bench)' if with_bench else '')
    vc = {'run': '0 + C(run_id)', 'repo': '0 + C(repo_id)'}
    out = dict(model=label, outcome=y, n_files=len(df), n_runs=df.run.nunique(), n_events=int(df[y].sum()),
               dropped=','.join(v for v in ['dir_dist', 'no_path', 'hops0', 'sym_cue', 'log_lines'] if v not in use))
    if df[y].sum() < 5 or (len(df) - df[y].sum()) < 5:
        out['note'] = 'too few events to fit'
        rows.append(out); return
    try:
        md = BinomialBayesMixedGLM.from_formula(f, vc, df)
        r = md.fit_vb()
        names = md.exog_names
        for i, nm in enumerate(names):
            if nm == 'Intercept':
                continue
            m, s = r.fe_mean[i], r.fe_sd[i]
            out[f'{nm}_OR'] = round(float(np.exp(m)), 3)
            out[f'{nm}_95'] = f'{np.exp(m - 1.96 * s):.2f}-{np.exp(m + 1.96 * s):.2f}'
        out['vc_sd_run'], out['vc_sd_repo'] = [round(float(np.exp(v)), 3) for v in r.vcp_mean]
    except Exception as ex:      # noqa
        out['note'] = f'failed: {ex}'[:120]
    # GEE check, clustered by run
    try:
        g = smf.gee(f, 'run_id', df, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Independence()).fit()
        for nm in ['dir_dist', 'no_path', 'hops0', 'sym_cue', 'log_lines']:
            if nm in g.params:
                out[f'{nm}_GEE_OR'] = round(float(np.exp(g.params[nm])), 3)
                out[f'{nm}_GEE_p'] = round(float(g.pvalues[nm]), 4)
    except Exception as ex:      # noqa
        out['gee_note'] = f'failed: {ex}'[:120]
    # conditional logit grouped by run (the published miss model's approach): uses only runs with both outcomes
    try:
        from statsmodels.discrete.conditional_models import ConditionalLogit
        keep = df.groupby('run_id')[y].transform(lambda v: 0 < v.sum() < len(v)).astype(bool)
        dd = df[keep]
        u2 = [v for v in use if dd[v].nunique() > 1]
        cl = ConditionalLogit(dd[y].values, dd[u2].astype(float).values, groups=dd.run_id.values).fit(disp=0)
        out['clogit_runs'] = dd.run.nunique()
        for i, nm in enumerate(u2):
            out[f'{nm}_CL_OR'] = round(float(np.exp(cl.params[i])), 3)
            out[f'{nm}_CL_p'] = round(float(cl.pvalues[i]), 4)
    except Exception as ex:      # noqa
        out['clogit_note'] = f'failed: {ex}'[:120]
    rows.append(out)


for b in BENCH + ['pooled']:
    df = X if b == 'pooled' else X[X.bench == b]
    fit_bayes(df, 'missed', b, b == 'pooled')
    dfo = df[df.opened == 1]
    fit_bayes(dfo, 'by_search', b, b == 'pooled')
    fit_bayes(dfo, 'by_neighbour', b, b == 'pooled')
    fit_bayes(dfo, 'by_import', b, b == 'pooled')
LM = pd.DataFrame(rows)
LM.to_csv(os.path.join(O, 'location_models.csv'), index=False)
say('\n== location models (odds ratios; Bayesian mixed logit with run and repository random intercepts; GEE check)')
for _, r0 in LM.iterrows():
    s = f"{r0.model:12s} {r0.outcome:12s} files={r0.n_files} runs={r0.n_runs} events={r0.n_events}"
    for nm in ['dir_dist', 'no_path', 'hops0', 'sym_cue', 'log_lines']:
        if f'{nm}_OR' in r0 and pd.notna(r0.get(f'{nm}_OR')):
            s += f" | {nm} {r0[f'{nm}_OR']} [{r0[f'{nm}_95']}] gee {r0.get(f'{nm}_GEE_OR')} p={r0.get(f'{nm}_GEE_p')} cl {r0.get(f'{nm}_CL_OR')} p={r0.get(f'{nm}_CL_p')}"
    if isinstance(r0.get('note'), str):
        s += ' | ' + r0['note']
    say(s)

# calls to open, among opened files
crow = []
for b in BENCH + ['pooled']:
    df = X[(X.opened == 1)] if b == 'pooled' else X[(X.opened == 1) & (X.bench == b)]
    df = df.assign(lc=np.log10(df.calls_to_open))
    use = [v for v in ['dir_dist', 'no_path', 'hops0', 'sym_cue', 'log_lines'] if df[v].nunique() > 1 and (v not in ('no_path', 'sym_cue') or df[v].sum() >= 3)]
    f = 'lc ~ ' + ' + '.join(use) + (' + C(bench)' if b == 'pooled' else '')
    try:
        m = smf.mixedlm(f, df, groups=df['run_id']).fit(reml=True)
        d = dict(model=b, n_files=len(df), n_runs=df.run.nunique(), converged=bool(m.converged))
        for nm in use:
            d[f'{nm}_ratio'] = round(10 ** m.params[nm], 3)
            d[f'{nm}_p'] = round(m.pvalues[nm], 4)
        crow.append(d)
    except Exception as ex:      # noqa
        crow.append(dict(model=b, note=str(ex)[:120]))
CM = pd.DataFrame(crow)
CM.to_csv(os.path.join(O, 'calls_to_open_models.csv'), index=False)
say('\n== calls before the file was opened (ratio per unit of predictor; linear mixed model on log10 calls, run random intercept)\n', CM.to_string())

# simple descriptive: labels by same folder / import path
say('\n== share found by search / by neighbour / by import, by same folder and by import path (opened files)')
o = X[X.opened == 1]
say(o.groupby(['bench', 'same_dir'])[['by_search', 'by_neighbour', 'by_import']].mean().round(2).assign(n=o.groupby(['bench', 'same_dir']).size()).to_string())
say(o.groupby(['bench', 'no_path'])[['by_search', 'by_neighbour', 'by_import']].mean().round(2).assign(n=o.groupby(['bench', 'no_path']).size()).to_string())
say(X.groupby(['bench', 'same_dir']).missed.agg(['mean', 'size']).round(2).to_string())

# ---------------------------------------------------------------- 5. effort
say('\n== effort: log10 cost gap, scattered vs localized (coefficient of scattered), with and without navigation measures')
R['scattered'] = 1 - R.localized
R['l_cost'] = np.log10(R.cost_r0)
R['l_calls'] = np.log10(R.tool_calls.clip(lower=1))
R['l_lines'] = np.log10(R.a0_lines.clip(lower=1))
R['l_files_read'] = np.log10(R.files_read_pre + 1)
R['l_search_pre'] = np.log10(R.pre_calls_with_any_search + 1)
R['l_rereads'] = np.log10(R.rereads + 1)
R['l_tok_read'] = np.log10(R.tok_result_reading + R.tok_result_searching + 1)
NAV = 'l_files_read + l_search_pre + l_rereads + l_tok_read'
erows = []
for b in BENCH:
    df = R[R.bench == b].copy()
    for y in ['l_cost', 'l_calls']:
        for ctrl in ['', ' + l_lines']:
            m0 = smf.ols(f'{y} ~ scattered{ctrl}', df).fit(cov_type='HC3')
            m1 = smf.ols(f'{y} ~ scattered{ctrl} + {NAV}', df).fit(cov_type='HC3')
            # ranks
            rk = df[[y, 'scattered', 'l_lines', 'l_files_read', 'l_search_pre', 'l_rereads', 'l_tok_read']].rank()
            rk['scattered'] = df.scattered
            r0 = smf.ols(f'{y} ~ scattered{ctrl}', rk).fit(cov_type='HC3')
            r1 = smf.ols(f'{y} ~ scattered{ctrl} + {NAV}', rk).fit(cov_type='HC3')
            erows.append(dict(bench=b, outcome=y, control=ctrl.strip(' +') or 'none', n=len(df), n_scattered=int(df.scattered.sum()),
                              gap_without_nav=round(m0.params.scattered, 3), p_without=round(m0.pvalues.scattered, 4),
                              gap_with_nav=round(m1.params.scattered, 3), p_with=round(m1.pvalues.scattered, 4),
                              ratio_without=round(10 ** m0.params.scattered, 2), ratio_with=round(10 ** m1.params.scattered, 2),
                              share_of_gap_left=round(m1.params.scattered / m0.params.scattered, 2) if m0.params.scattered else None,
                              r2_without=round(m0.rsquared, 2), r2_with=round(m1.rsquared, 2),
                              rank_gap_without=round(r0.params.scattered, 1), rank_gap_with=round(r1.params.scattered, 1)))
EM = pd.DataFrame(erows)
EM.to_csv(os.path.join(O, 'effort_gap_models.csv'), index=False)
say(EM.to_string())
say('navigation measures, scattered vs localized (medians):')
say(R.groupby(['bench', 'scattered'])[['files_read_pre', 'pre_calls_with_any_search', 'rereads', 'tok_result_reading', 'tok_result_searching', 'coverage_pre_edit', 'precision_own', 'calls_pre_edit']].median().to_string())
for b in BENCH:
    df = R[R.bench == b]
    ps = {m: round(stats.mannwhitneyu(df[df.scattered == 1][m].dropna(), df[df.scattered == 0][m].dropna()).pvalue, 4)
          for m in ['files_read_pre', 'pre_calls_with_any_search', 'rereads', 'tok_result_reading', 'precision_own']}
    say(b, 'Mann-Whitney p scattered vs localized:', ps)

# ---------------------------------------------------------------- 6. pass / fail
say('\n== first-attempt pass vs fail (FeatureBench 4 fails, DeepSWE 13 fails; SWE-bench Pro has none)')
pm = ['calls_pre_edit', 'files_read_pre', 'pre_calls_with_any_search', 'coverage_pre_edit', 'precision_own', 'precision_gold',
      'share_symbol_of_search', 'share_part_of_code_reads', 'rereads', 'reread_share', 'def_chains', 'pre_calls_with_read_test',
      'pre_calls_with_read_doc', 'thinking_tokens_reported', 'tok_result_reading', 'tok_result_running']
prow = []
for b in ['featurebench', 'deepswe']:
    df = R[R.bench == b]
    for m in pm:
        a, c = df[df.r0_pass == 1][m].dropna(), df[df.r0_pass == 0][m].dropna()
        if len(a) and len(c):
            meth = 'exact' if len(a) + len(c) <= 60 and not (pd.concat([a, c]).duplicated().any()) else 'auto'
            p = stats.mannwhitneyu(a, c, method=meth).pvalue
            prow.append(dict(bench=b, measure=m, n_pass=len(a), n_fail=len(c), median_pass=round(a.median(), 3),
                             median_fail=round(c.median(), 3), mw_p=round(p, 4), method=meth))
    for m in ['def_chains', 'pre_calls_with_read_test', 'pre_calls_with_read_doc']:
        tab = pd.crosstab(df[m] > 0, df.r0_pass)
        if tab.shape == (2, 2):
            prow.append(dict(bench=b, measure=f'any_{m}', n_pass=int((df.r0_pass == 1).sum()), n_fail=int((df.r0_pass == 0).sum()),
                             median_pass=round((df[df.r0_pass == 1][m] > 0).mean(), 3), median_fail=round((df[df.r0_pass == 0][m] > 0).mean(), 3),
                             mw_p=round(stats.fisher_exact(tab.values)[1], 4), method='fisher (share of runs)'))
PF = pd.DataFrame(prow)
PF.to_csv(os.path.join(O, 'pass_fail.csv'), index=False)
say(PF.to_string())
nf = N.merge(R[['run', 'r0_pass']], on='run')
say('how found, by pass/fail (shares):\n', pd.crosstab(nf.found_label, [nf.bench, nf.r0_pass], normalize='columns').round(2).to_string())

open(os.path.join(O, 'stats_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
