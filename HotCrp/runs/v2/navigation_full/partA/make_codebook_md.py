"""Assemble codebook.md: how the codebook was made, reliability (kappa) table, counts by design / phase / pass-fail,
the code definitions given to the coders, and the one-off behaviours from the draft.
Inputs: codebook_v1_coder.md, codebook_draft_raw.md, kappa_v1.csv, code_counts.csv (from code_tables.py).
Run from the repository root:  python3 HotCrp/runs/v2/navigation_full/partA/make_codebook_md.py"""
import csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'codebook.md')
kap = {r['code']: r for r in csv.DictReader(open(os.path.join(HERE, 'kappa_v1.csv')))}
cnt = list(csv.DictReader(open(os.path.join(HERE, 'code_counts.csv'))))
ncoded = cnt[0]; cnt = {r['code']: r for r in cnt[1:]}
defs = open(os.path.join(HERE, 'codebook_v1_coder.md')).read()
draft = open(os.path.join(HERE, 'codebook_draft_raw.md')).read()
oneoffs = draft[draft.index('## One-off oddities'):draft.index('## Coding notes')].strip()
left_out = draft[draft.index('- **Recurring but left out'):].strip()


def f(x):
    return '–' if x in ('', None) else (f'{float(x):.2f}' if re.match(r'^-?[\d.]+$', x) else x)


def near_universal(c):
    e, b = int(cnt[c]['extension_all']), int(cnt[c]['build_all'])
    return e >= 36 and b >= 36          # present in at least 90% of the coded steps of both phases


L = ['# Codebook: how the agent worked (Part A)', '',
     'This file lists the behaviours ("codes") used to describe how the coding agent worked in each step, how often each one was seen, '
     'and how well two independent coders agreed on them. A "step" is one feature-building session of the agent. '
     'The codes describe what the agent did; they do not judge whether it was good.', '',
     '## How the codes were made', '',
     '1. **Open notes.** 20 extension steps (features 101-110; 5 per design, both passing and failing steps where they existed) were each read by '
     'a fresh `claude -p` session (model claude-opus-5-5) that saw only the rendered transcript and a neutral prompt asking it to describe, step by step, '
     'how the agent worked, with line-number quotes. The prompt never mentioned designs, modularity, file location or any hypothesis. '
     'The notes are in `partA/notes/`.',
     '2. **Draft codebook.** One more session read the 20 notes (not the transcripts) and grouped behaviours seen in at least two notes into 30 codes; '
     'behaviours seen once are listed as one-offs at the end of this file. Draft: `partA/codebook_draft_raw.md`.',
     '3. **Coding.** Each of 80 steps was coded by its own session: the 40 extension steps and 40 build steps '
     '(10 per design, chosen to include 11 failing steps). For each code the coder said present or absent and quoted the line. '
     'Codes are in `partA/coding_v1.csv`.',
     '4. **Agreement check.** 16 of the 80 steps (8 extension, 8 build; 20%) were coded again by two more independent sessions: one with the identical '
     'prompt ("second") and one whose prompt was reworded and whose code order was shuffled ("variant"). Cohen\'s kappa compares each with the first coder. '
     'Kappa is 1 for perfect agreement and 0 for agreement no better than chance; the planned rule was to revise or drop codes below 0.6.', '',
     '## Agreement (Cohen\'s kappa, first coder vs each re-coder)', '',
     '"All 16" uses the 8 extension and 8 build steps together; "ext 8" only the extension steps. A dash means kappa cannot be computed because '
     'both coders marked the code present (or absent) in every step; the agreement column then shows the share of steps on which they agreed.', '',
     '| code | kappa vs second (all 16) | kappa vs variant (all 16) | agreement vs second | agreement vs variant | kappa vs variant (ext 8) |',
     '|---|---|---|---|---|---|']
for c, r in kap.items():
    L.append(f"| `{c}` | {f(r['second_all_kappa'])} | {f(r['variant_all_kappa'])} | {f(r['second_all_agree'])} | {f(r['variant_all_agree'])} | {f(r['variant_ext_kappa'])} |")
low = [c for c, r in kap.items() if any(r[k] and float(r[k]) < 0.6 for k in ('second_all_kappa', 'variant_all_kappa'))]
univ = [c for c in kap if near_universal(c)]
L += ['', f'**Result.** {"No code" if not low else ", ".join(low)} fell below 0.6, so no code was revised or dropped. '
      'The coders disagreed on 1 of 480 code-by-step judgements (second) and 4 of 480 (variant): `unexpected_result_left` (modular_reuse__48, both re-coders; '
      'parnas__29, variant) and `session_event_unreported` (parnas__29 and parnas__36, variant).', '',
      '**Limits of this check.** All coders are the same model given the same transcript, so their agreement is likely higher than two human coders\' would be: '
      'the identical-prompt coder quoted word-for-word the same evidence in 152 of the 315 cases where both marked a code present, the variant coder in 7. '
      'The 16 checked steps are a small sample, and kappa is unstable for codes that are almost always present or absent.', '',
      f'**Near-universal codes.** These codes were present in at least 90% of the coded steps in both phases, so they describe almost every step '
      f'and cannot separate designs or outcomes: {", ".join("`" + c + "`" for c in univ)}. They are kept as descriptions of the common pattern.', '',
      '## How often each code was seen', '',
      'Number of coded steps in which the code was present (first coder). Extension: 10 steps per design (39 passed, 1 failed). '
      f'Build: 10 steps per design ({ncoded["build_pass"]} passed, {ncoded["build_fail"]} failed; failing steps were over-sampled, so build counts are not '
      'representative of the whole build phase). With one run per design, differences between designs are descriptions, not tests.', '',
      '| code | ext default | ext modular_plain | ext parnas_plain | ext modular_reuse_plain | ext all (40) | build default | build modular | build parnas | build modular_reuse | build pass (%s) | build fail (%s) |' % (ncoded['build_pass'], ncoded['build_fail']),
      '|---|---|---|---|---|---|---|---|---|---|---|---|']
for c, r in cnt.items():
    L.append(f"| `{c}` | {r['extension_default']} | {r['extension_modular_plain']} | {r['extension_parnas_plain']} | {r['extension_modular_reuse_plain']} | "
             f"{r['extension_all']} | {r['build_default']} | {r['build_modular']} | {r['build_parnas']} | {r['build_modular_reuse']} | {r['build_pass']} | {r['build_fail']} |")
L += ['', '## Code definitions (as given to the coders)', '', defs.strip(), '', oneoffs, '', '## Recurring behaviours the drafter left out', '', left_out, '']
open(OUT, 'w').write('\n'.join(L))
print('wrote', OUT, 'low:', low, 'universal:', univ)
