#!/usr/bin/env python3
"""Write analysis/navigation/codebook.md: the final codebook (v1; no code fell below kappa 0.6, so none was revised
or dropped), its counts per benchmark and pass/fail, and both kappa tables. Run from the repo root."""
import csv, re
P = 'analysis/navigation/partA/'
cb = open(P + 'codebook_v1_coder.md', encoding='utf-8').read()
raw = open(P + 'codebook_draft_raw.md', encoding='utf-8').read()
left = raw[raw.index('## Recurring behaviours left out'):]
cnt = {r['code']: r for r in csv.DictReader(open(P + 'code_counts_v1.csv'))}
k2 = {r['code']: r for r in csv.DictReader(open(P + 'kappa_v1.csv'))}
k3 = {r['code']: r for r in csv.DictReader(open(P + 'kappa_v1_code3.csv'))}
codes = re.findall(r'`(\w+)`\*\*', cb)
out = ['# Part A codebook: behaviours of the agent, coded blind in all 132 runs', '',
       'How it was made (details in `DECISIONS.md`, items 5-12 and 29-31): 20 runs were described by blind sessions that saw one transcript each '
       'and nothing about the study\'s questions (`partA/notes/`). One blind session drafted this codebook from those 20 notes. '
       'Each of the 132 runs was then coded by its own blind session (present / absent, with transcript line numbers). '
       'A second session coded a random 27 runs (20%) with the identical prompt, and a third, variant session (reworded instruction, codes in '
       'shuffled order, different system prompt) coded the same 27. No code had a kappa below 0.6 against either, so **no code was revised or dropped**; '
       'this is version 1 as drafted.', '',
       '**Read the kappas with care.** All coders are the same model (Opus 5.5) reading the same transcript. High agreement shows that the codes are '
       'applied consistently by this model; it is not the same as agreement between independent human coders. 38% of the evidence quotes of the two '
       'identical-prompt coders are word-for-word the same. A spot check of 8 random coded instances found the cited lines did show the behaviour.', '',
       '**Codes that do not discriminate.** `line_range_reading` (96% of runs), `filtered_check_output` (99%) and `choice_or_limit_disclosed` (97%) are present '
       'in almost every run; their kappa is undefined or unstable for that reason. They describe the agent in general but cannot separate runs.', '',
       '## Codes', '', cb.strip(), '',
       '## How often each code appears', '',
       'Share of runs in which the code is present (first coder, all 132 runs). Pass/fail columns are within the benchmark; p is Fisher\'s exact test of pass vs fail '
       '(FeatureBench 17 pass / 4 fail, DeepSWE 37 / 13; SWE-bench Pro has no failures). With so few failures, none of these tests has much power, and with 30 codes '
       'some p-values below .05 are expected by chance alone.', '',
       '| Code | All (n=132) | FeatureBench (21) | SWE-bench Pro (61) | DeepSWE (50) | FB pass / fail | p | DeepSWE pass / fail | p |',
       '|---|---|---|---|---|---|---|---|---|']
for c in codes:
    r = cnt[c]
    out.append(f"| `{c}` | {r['all_share']} | {r['featurebench_share']} | {r['swebench_pro_share']} | {r['deepswe_share']} | "
               f"{r['featurebench_pass_share']} / {r['featurebench_fail_share']} | {r['featurebench_fisher_p']} | "
               f"{r['deepswe_pass_share']} / {r['deepswe_fail_share']} | {r['deepswe_fisher_p']} |")
out += ['', '## Agreement (Cohen\'s kappa, 27 runs)', '',
        'Kappa is agreement on present/absent corrected for the agreement expected by chance (1 = perfect, 0 = chance). Blank: undefined, because both coders marked the code present in every run.', '',
        '| Code | Coder 1 vs identical-prompt coder: kappa (agreement) | Coder 1 vs variant coder: kappa (agreement) | Present, coder 1 / 2 / variant |', '|---|---|---|---|']
for c in codes:
    a, b = k2[c], k3[c]
    out.append(f"| `{c}` | {a['kappa']} ({a['agreement']}) | {b['kappa']} ({b['agreement']}) | {a['coder1_present']} / {a['coder2_present']} / {b['coder2_present']} |")
out += ['', 'Lowest: `precedent_lookup` (0.89 and 0.63), `line_range_reading` (0.65 and 1.0, near-universal), `unsourced_specifics` (0.78 and 0.78), `report_claim_not_matched_by_log` (1.0 and 0.77).', '',
        '## Behaviours the drafter saw but did not keep', '', 'The drafting session listed these itself; they were not coded.', '', left.replace('# One-off oddities', '### One-off oddities (one note each)').strip(), '',
        'Note ids N01-N20 map to runs in `partA/note_ids.csv`; line numbers refer to the rendered transcripts.', '']
open('analysis/navigation/codebook.md', 'w', encoding='utf-8').write('\n'.join(out))
print('ok', len(codes))
