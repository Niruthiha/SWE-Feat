#!/usr/bin/env python3
"""Part B statistics for the HotCRP runs (events.csv, needed_found.csv, step_navigation.csv).

Adapted from analysis/navigation/stats_navigation.py. Needs pandas, numpy, scipy, statsmodels (~/navenv, see README).
Run in WSL from the repo root:  ~/navenv/bin/python HotCrp/runs/v2/navigation_full/stats_navigation.py
Writes stats/*.csv and stats/stats_out.txt.

Each section is done for the extension phase (primary: 40 steps 101-110; default, modular_plain, parnas_plain,
modular_reuse_plain) and, separately, the build phase (steps 0-100 of default, modular, parnas, modular_reuse).
One run per design: differences between designs describe four runs, they are not tests of design.

1. Call types per design (primary type, and share of calls containing each activity).
2. Per-step navigation measures per design (median, quartiles).
3. Where the tokens go: tool-result tokens by activity (estimated, chars/4), tool-input tokens, reported thinking.
4. How needed files were found (first sighting and last sighting before opening) per design.
5. Does location go with how files are found? Per needed file other than the first-edited file: mixed logistic
   models (step random intercept; design as a fixed factor when designs are pooled) of missed / found by search /
   found by listing or as a neighbour / found through an import, on folder steps, import hops (0 when no path) plus a
   no-import-path indicator, sym_cue, log10 file lines. Variational Bayes (BinomialBayesMixedGLM) and GEE (clustered by
   step) side by side. Fewer than 5 events or non-events: not fitted.
6. Compaction: steps with and without a compaction; re-reads after a compaction.
7. Effort: Spearman correlations of cost and tool calls with navigation measures, within phase; OLS of log10 cost on
   design and navigation measures (HC3).
8. Pass vs fail: extension has 1 failing step (described); build phase 15 (Mann-Whitney, Fisher; descriptive).
9. Check against runs/v2/navigation.csv (the earlier reading measures).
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
pd.set_option('display.width', 250)
pd.set_option('display.max_columns', 40)
D = 'HotCrp/runs/v2/navigation_full'
O = os.path.join(D, 'stats')
os.makedirs(O, exist_ok=True)
EXT = ['default', 'modular_plain', 'parnas_plain', 'modular_reuse_plain']
BUILD = ['default', 'modular', 'parnas', 'modular_reuse']
DES = {'extension': EXT, 'build': BUILD}
LOG = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)


E = pd.read_csv(os.path.join(D, 'events.csv'), low_memory=False)
N = pd.read_csv(os.path.join(D, 'needed_found.csv'))
S = pd.read_csv(os.path.join(D, 'step_navigation.csv'))
M = E[(E.agent == 'main') & (E.after_first_done == 0)].copy()


def q(s):
    s = s.dropna()
    return f'{s.median():.3g} [{s.quantile(.25):.3g}-{s.quantile(.75):.3g}]' if len(s) else '-'


for ph in ['extension', 'build']:
    des = DES[ph]
    m = M[M.phase == ph]
    s = S[S.phase == ph]
    n = N[(N.phase == ph)]
    say(f'\n\n################ {ph.upper()} PHASE: {len(s)} steps; designs {des}')
    # ---------------------------------------------------------- 1. call types
    T = pd.crosstab(m.type, m.design, normalize='columns')[des].round(3)
    T['calls_n'] = m.type.value_counts()
    T.to_csv(os.path.join(O, f'{ph}_call_types_by_design.csv'))
    say('\n== 1. share of calls by primary type\n', T.to_string())
    mp = m[m.before_first_edit == 1]
    Tp = pd.crosstab(mp.type, mp.design, normalize='columns')[des].round(3)
    Tp.to_csv(os.path.join(O, f'{ph}_call_types_before_first_edit_by_design.csv'))
    say('\n== share of calls by primary type, before the first edit\n', Tp.to_string())
    flags = [c for c in E.columns if c.startswith('f_')]
    F = m.groupby('design')[flags].mean().T[des].round(3)
    F.to_csv(os.path.join(O, f'{ph}_call_flags_by_design.csv'))
    say('\n== share of calls that CONTAIN each activity\n', F.to_string())
    say('share of calls combining 2+ activities:', m.assign(k=m[flags].sum(axis=1) >= 2).groupby('design').k.mean().round(2).to_dict())
    # ---------------------------------------------------------- 2. step measures
    meas = ['cost_usd', 'calls', 'calls_pre_edit', 'first_edited_is_new', 'files_changed', 'files_new', 'pre_calls_with_any_search',
            'pre_calls_with_any_read', 'files_read_pre', 'files_read_all', 'share_symbol_of_search', 'share_part_of_code_reads',
            'precision_own', 'needed_n', 'coverage_pre_edit', 'calls_to_first_needed_file', 'tokens_to_first_needed_file', 'rereads',
            'reread_share', 'doc_reads_pre', 'test_reads_pre', 'pre_calls_with_run_code', 'sym_searches', 'sym_search_then_open',
            'def_chains', 'compactions', 'rereads_after_compaction', 'reread_files_after_compaction', 'thinking_tokens_reported',
            'doc_read_attempts', 'self_log_reads']
    desc = []
    for mm in meas:
        r = {'measure': mm}
        for d in des:
            r[d] = q(s[s.design == d][mm])
            r[d + '_mean'] = round(s[s.design == d][mm].mean(), 3)
        desc.append(r)
    DS = pd.DataFrame(desc)
    DS.to_csv(os.path.join(O, f'{ph}_step_measures_by_design.csv'), index=False)
    say('\n== 2. per-step measures, median [quartiles]\n', DS[['measure'] + des].to_string(index=False))
    for mm in ['doc_reads_pre', 'doc_read_attempts', 'self_log_reads', 'test_reads_pre', 'def_chains', 'pre_calls_with_git_history', 'n_subagent', 'compactions']:
        say(f'steps with >=1 {mm}:', {d: f"{int((s[s.design == d][mm] > 0).sum())}/{(s.design == d).sum()}" for d in des})
    say('first edit creates a new file (steps):', {d: f"{int(s[s.design == d].first_edited_is_new.sum())}/{(s.design == d).sum()}" for d in des})
    # ---------------------------------------------------------- 3. tokens
    tok = ['tok_result_reading', 'tok_result_searching', 'tok_result_running', 'tok_result_editing', 'tok_result_git',
           'tok_result_other', 'tok_input_editing', 'tok_input_running', 'tok_input_other', 'tok_visible_text', 'thinking_tokens_reported']
    TK = s.groupby('design')[tok].sum().loc[des]
    TKs = TK.div(TK.sum(axis=1), axis=0).round(3)
    TKs.T.to_csv(os.path.join(O, f'{ph}_token_shares_by_design.csv'))
    say('\n== 3. where the tokens go (share of each kind, summed over steps)\n', TKs.T.to_string())
    say('per-step median tokens\n', s.groupby('design')[tok].median().loc[des].T.round(0).to_string())
    rd = s.tok_result_reading + s.tok_result_searching
    say('share of tool-result tokens from reading+searching, per design:',
        (rd.groupby(s.design).sum() / s[[c for c in tok if c.startswith('tok_result')]].sum(axis=1).groupby(s.design).sum()).round(2).to_dict())
    # ---------------------------------------------------------- 4. how found
    nn = n[n.is_first_edited == 0]
    say(f'\n== 4. needed files (existing files the step changed, other than the first-edited file): {len(nn)}; '
        f'first-edited file was itself a needed file in {int(n.is_first_edited.sum())} steps')
    say('needed files per step (median, other than first-edited):', s.groupby('design').needed_n.median().loc[des].to_dict())
    for col in ['found_label', 'found_label_last', 'status']:
        L = pd.crosstab(nn[col], nn.design, margins=True)
        L.to_csv(os.path.join(O, f'{ph}_{col}_by_design.csv'))
        say(f'\n{col} (counts)\n', L.to_string())
    say('never opened but shown by:', nn.never_opened_but_shown_by.value_counts().to_dict())
    say('READ (not just named) before the first edit:', nn.groupby('design').read_before_first_edit.agg(['sum', 'size']).to_dict('index'))
    say('calls between first naming and first read (median):', (nn.first_read_seq - nn.first_open_seq).groupby(nn.design).median().to_dict())
    say('opened after a compaction:', nn.opened_after_compaction.value_counts().to_dict())
    say('location of needed files (mean): \n', nn.groupby('design')[['same_dir', 'dir_dist', 'imp_hops', 'no_import_path', 'sym_cue', 'sym_cue_strict', 'file_lines', 'lines_changed']].mean().round(2).to_string())
    say('no import path within 6 hops:', nn.groupby('design').no_import_path.sum().to_dict(), ' import info missing:', int(nn.no_import_path.isna().sum()))
    say('sym_cue distribution (files with a cue / all):', nn.groupby('design').sym_cue.agg(['sum', 'size']).to_dict('index'))
    say('identifiers behind sym_cue (most common):', pd.Series(';'.join(nn.sym_cue_ids.dropna()).split(';')).value_counts().head(12).to_dict())
    # ---------------------------------------------------------- 5. location models
    X = nn[nn.no_import_path.notna()].copy()
    X['no_path'] = X.no_import_path.astype(int)
    X['hops0'] = X.imp_hops.fillna(0).where(X.no_path == 0, 0)
    X['log_lines'] = np.log10(X.file_lines.clip(lower=1))
    X['opened'] = (X.found_label != 'never_opened').astype(int)
    for lab, col in (('first', 'found_label'), ('last', 'found_label_last')):
        X[f'by_search_{lab}'] = X[col].isin(['symbol_search', 'text_search']).astype(int)
        X[f'by_neighbour_{lab}'] = X[col].isin(['directory_listing', 'same_folder_as_open_file']).astype(int)
        X[f'by_import_{lab}'] = (X[col] == 'import_from_read_file').astype(int)
    X['step_id'] = X.step.astype('category').cat.codes
    rows = []
    PRED = ['dir_dist', 'no_path', 'hops0', 'sym_cue', 'log_lines']

    def fit(df, y, label, pooled):
        use = [v for v in PRED if df[v].nunique() > 1 and (v not in ('no_path', 'sym_cue') or df[v].sum() >= 3)]
        f = f'{y} ~ ' + ' + '.join(use) + (' + C(design)' if pooled and df.design.nunique() > 1 else '')
        out = dict(phase=ph, model=label, outcome=y, n_files=len(df), n_steps=df.step.nunique(), n_events=int(df[y].sum()),
                   dropped=','.join(v for v in PRED if v not in use))
        if df[y].sum() < 5 or (len(df) - df[y].sum()) < 5 or not use:
            out['note'] = 'too few events to fit'
            rows.append(out); return
        try:
            md = BinomialBayesMixedGLM.from_formula(f, {'step': '0 + C(step_id)'}, df)
            r = md.fit_vb()
            for i, nm in enumerate(md.exog_names):
                if nm in use:
                    mu, sd = r.fe_mean[i], r.fe_sd[i]
                    out[f'{nm}_OR'] = round(float(np.exp(mu)), 3)
                    out[f'{nm}_95'] = f'{np.exp(mu - 1.96 * sd):.2f}-{np.exp(mu + 1.96 * sd):.2f}'
            out['vc_sd_step'] = round(float(np.exp(r.vcp_mean[0])), 3)
        except Exception as ex:  # noqa
            out['note'] = f'vb failed: {ex}'[:120]
        try:
            g = smf.gee(f, 'step_id', df, family=sm.families.Binomial(), cov_struct=sm.cov_struct.Independence()).fit()
            for nm in use:
                out[f'{nm}_GEE_OR'] = round(float(np.exp(g.params[nm])), 3)
                out[f'{nm}_GEE_p'] = round(float(g.pvalues[nm]), 4)
        except Exception as ex:  # noqa
            out['gee_note'] = f'failed: {ex}'[:120]
        rows.append(out)

    groups = [('pooled', X)] + [(d, X[X.design == d]) for d in des if (X.design == d).sum() >= 20]
    for g_label, df in groups:
        fit(df, 'missed', g_label, g_label == 'pooled')
        dfo = df[df.opened == 1]
        for lab in ('first', 'last'):
            for y in (f'by_search_{lab}', f'by_neighbour_{lab}', f'by_import_{lab}'):
                fit(dfo, y, g_label, g_label == 'pooled')
    LM = pd.DataFrame(rows)
    LM.to_csv(os.path.join(O, f'{ph}_location_models.csv'), index=False)
    say('\n== 5. location models (odds ratio per unit; variational-Bayes mixed logit, step random intercept [95%]; GEE by step)')
    for _, r0 in LM.iterrows():
        line = f"{r0.model:20s} {r0.outcome:20s} files={r0.n_files} steps={r0.n_steps} events={r0.n_events}"
        for nm in PRED:
            if f'{nm}_OR' in r0 and pd.notna(r0.get(f'{nm}_OR')):
                line += f" | {nm} {r0[f'{nm}_OR']} [{r0[f'{nm}_95']}] gee {r0.get(f'{nm}_GEE_OR')} p={r0.get(f'{nm}_GEE_p')}"
        if isinstance(r0.get('note'), str):
            line += ' | ' + r0['note']
        say(line)
    o = X[X.opened == 1]
    say('\nshares by same folder (opened files):\n', o.groupby(['same_dir'])[['by_search_first', 'by_neighbour_first', 'by_import_first', 'by_search_last', 'by_neighbour_last', 'by_import_last']].mean().round(2).assign(n=o.groupby('same_dir').size()).to_string())
    say('shares by import hops (opened files):\n', o.groupby(o.imp_hops.fillna(7).clip(upper=4))[['by_search_first', 'by_neighbour_first', 'by_import_first', 'by_search_last', 'by_neighbour_last', 'by_import_last']].mean().round(2).assign(n=o.groupby(o.imp_hops.fillna(7).clip(upper=4)).size()).to_string())
    say('missed by same folder:', X.groupby('same_dir').missed.agg(['mean', 'size']).round(3).to_dict('index'))
    say('missed by import hops:', X.groupby(X.imp_hops.fillna(7).clip(upper=4)).missed.agg(['mean', 'size']).round(3).to_dict('index'))
    # calls to open
    try:
        do = o.assign(lc=np.log10(o.calls_to_open))
        use = [v for v in PRED if do[v].nunique() > 1 and (v not in ('no_path', 'sym_cue') or do[v].sum() >= 3)]
        mm_ = smf.mixedlm('lc ~ ' + ' + '.join(use) + (' + C(design)' if do.design.nunique() > 1 else ''), do, groups=do['step_id']).fit(reml=True)
        say('calls before opening (ratio per unit, linear mixed model on log10 calls, step random intercept):',
            {nm: (round(10 ** mm_.params[nm], 3), round(mm_.pvalues[nm], 4)) for nm in use})
    except Exception as ex:  # noqa
        say('calls-to-open model failed:', ex)
    # ---------------------------------------------------------- 6. compaction
    say('\n== 6. compaction')
    say('steps with a compaction:', {d: f"{int((s[s.design == d].compactions > 0).sum())}/{(s.design == d).sum()}" for d in des},
        ' features compacted:', s[s.compactions > 0].groupby('design').k.apply(list).to_dict() if ph == 'extension' else '')
    c = s.assign(comp=(s.compactions > 0).astype(int))
    cm = ['cost_usd', 'calls', 'files_read_all', 'rereads', 'reread_share', 'calls_pre_edit', 'compaction_before_first_edit',
          'calls_after_compaction', 'reads_after_compaction', 'rereads_after_compaction', 'reread_files_after_compaction',
          'reread_tokens_after_compaction', 'repeat_searches_after_compaction']
    CT = c.groupby(['design', 'comp'])[cm].median().round(2)
    CT['n_steps'] = c.groupby(['design', 'comp']).size()
    CT.to_csv(os.path.join(O, f'{ph}_compaction.csv'))
    say('medians by design and compacted (1) or not (0)\n', CT.to_string())
    cc = c[c.comp == 1]
    if len(cc):
        say('compacted steps, totals: reads after compaction', int(cc.reads_after_compaction.sum()), '; of which re-reads of a file read before the compaction',
            int(cc.rereads_after_compaction.sum()), f'({cc.rereads_after_compaction.sum() / max(cc.reads_after_compaction.sum(), 1):.0%})',
            '; distinct files re-read', int(cc.reread_files_after_compaction.sum()), '; tokens returned by those re-reads', int(cc.reread_tokens_after_compaction.sum()),
            f'= {cc.reread_tokens_after_compaction.sum() / max((cc.tok_result_reading).sum(), 1):.0%} of all reading tokens in compacted steps')
        say('by design:', cc.groupby('design')[['reads_after_compaction', 'rereads_after_compaction', 'reread_files_after_compaction', 'reread_tokens_after_compaction', 'repeat_searches_after_compaction']].sum().to_dict('index'))
    # ---------------------------------------------------------- 7. effort
    say('\n== 7. effort')
    e = s.copy()
    e['l_cost'] = np.log10(e.cost_usd)
    navm = ['calls_pre_edit', 'files_read_pre', 'files_read_all', 'pre_calls_with_any_search', 'rereads', 'tok_result_reading',
            'tok_result_searching', 'compactions', 'reread_tokens_after_compaction', 'files_changed', 'files_new', 'precision_own']
    cr = []
    for d in des + ['all']:
        df = e if d == 'all' else e[e.design == d]
        for mm in navm:
            ok = df[[mm, 'cost_usd', 'tool_calls']].dropna()
            if ok[mm].nunique() > 1:
                cr.append(dict(design=d, measure=mm, n=len(ok), rho_cost=round(stats.spearmanr(ok[mm], ok.cost_usd)[0], 2),
                               p_cost=round(stats.spearmanr(ok[mm], ok.cost_usd)[1], 4), rho_calls=round(stats.spearmanr(ok[mm], ok.tool_calls)[0], 2)))
    CR = pd.DataFrame(cr)
    CR.to_csv(os.path.join(O, f'{ph}_effort_correlations.csv'), index=False)
    say('Spearman correlation with cost (rho, p) and with tool calls, all steps of the phase pooled:\n',
        CR[CR.design == 'all'].to_string(index=False))
    say('cost per step by design (median [IQR]):', {d: q(e[e.design == d].cost_usd) for d in des})
    e['l_files_read'] = np.log10(e.files_read_all + 1)
    e['l_rereads'] = np.log10(e.rereads + 1)
    e['l_tok_read'] = np.log10(e.tok_result_reading + e.tok_result_searching + 1)
    e['l_code'] = np.log10(e.code_lines_before.clip(lower=1))
    for fml in ['l_cost ~ C(design, Treatment("default"))', 'l_cost ~ C(design, Treatment("default")) + l_files_read + l_rereads + l_tok_read + compactions',
                'l_cost ~ C(design, Treatment("default")) + l_code + l_files_read + l_rereads + l_tok_read + compactions']:
        try:
            r = smf.ols(fml, e).fit(cov_type='HC3')
            say(f'OLS {fml}: R2={r.rsquared:.2f}', {k: (round(10 ** v, 2), round(r.pvalues[k], 4)) for k, v in r.params.items() if k != 'Intercept'})
        except Exception as ex:  # noqa
            say('OLS failed', ex)
    # ---------------------------------------------------------- 8. pass / fail
    say('\n== 8. pass vs fail (pass = new tests pass and no regression)')
    say('fails:', s[s.passed == 0][['step', 'new_failed', 'regressions']].to_dict('records'))
    pm = ['calls_pre_edit', 'files_read_pre', 'pre_calls_with_any_search', 'coverage_pre_edit', 'precision_own', 'share_symbol_of_search',
          'share_part_of_code_reads', 'rereads', 'reread_share', 'def_chains', 'compactions', 'cost_usd', 'tool_calls', 'thinking_tokens_reported']
    prow = []
    if (s.passed == 0).sum() >= 3:
        for mm in pm:
            a, b = s[s.passed == 1][mm].dropna(), s[s.passed == 0][mm].dropna()
            if len(a) and len(b):
                prow.append(dict(measure=mm, n_pass=len(a), n_fail=len(b), median_pass=round(a.median(), 3), median_fail=round(b.median(), 3),
                                 mw_p=round(stats.mannwhitneyu(a, b).pvalue, 4)))
        PF = pd.DataFrame(prow)
        PF.to_csv(os.path.join(O, f'{ph}_pass_fail.csv'), index=False)
        say(PF.to_string(index=False))
    else:
        f0 = s[s.passed == 0]
        for _, r0 in f0.iterrows():
            same = s[(s.design == r0.design)]
            say(f"failing step {r0.step}: ", {mm: (r0[mm], round(same[mm].median(), 3)) for mm in pm}, '(value, median of its design)')
    ff = nn.merge(s[['step', 'passed']], on='step', suffixes=('', '_s'))
    say('how found by pass/fail (counts):\n', pd.crosstab(ff.found_label_last, ff.passed_s).to_string())

# ---------------------------------------------------------------- 9. build vs extension and check against navigation.csv
say('\n\n################ BUILD vs EXTENSION, per design family (medians)')
fm = ['cost_usd', 'calls', 'calls_pre_edit', 'files_read_pre', 'files_read_all', 'precision_own', 'coverage_pre_edit', 'rereads',
      'share_symbol_of_search', 'share_part_of_code_reads', 'compactions']
BX = S.groupby(['family', 'phase'])[fm].median().round(3)
BX.to_csv(os.path.join(O, 'build_vs_extension.csv'))
say(BX.to_string())
late = S[(S.phase == 'build') & (S.k >= 81)].groupby('family')[fm].median().round(3)
say('build phase, steps 81-100 only (code closest in size to the extension phase):\n', late.to_string())
try:
    NV = pd.read_csv('HotCrp/runs/v2/navigation.csv')
    NV['step'] = NV.design + '__' + NV.k.astype(str)
    J = S.merge(NV, on='step', suffixes=('', '_nav'))
    say('\n== check against runs/v2/navigation.csv (40 extension steps)')
    say('calls: identical in', int((J.calls == J.calls_nav).sum()), 'of', len(J))
    say('calls before first edit: this table vs navigation.py: equal in', int((J.calls_pre_edit == J.before_edit).sum()), 'of', len(J),
        '; medians', J.groupby('design').calls_pre_edit.median().to_dict(), 'vs', J.groupby('design').before_edit.median().to_dict())
    say('files changed: equal in', int((J.files_changed == J.modified).sum()), 'of', len(J))
    say('files read (this: read-type calls naming the file; navigation.py: lines displayed incl. grep -n hits), medians:',
        J.groupby('design').files_read_all.median().to_dict(), 'vs', J.groupby('design').files_read.median().to_dict())
    say('files re-read after a compaction, totals (this: read calls after a compaction of a file read before it; navigation.py: files displayed in two phases):',
        J.groupby('design').reread_files_after_compaction.sum().to_dict(), 'vs', J.groupby('design').reread.sum().to_dict())
except Exception as ex:  # noqa
    say('navigation.csv check failed:', ex)

open(os.path.join(O, 'stats_out.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
