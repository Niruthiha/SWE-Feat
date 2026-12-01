# Brief: blind recode of 17 failed first attempts (reliability check)

You are one of two independent coders. Code each of the 17 runs in `runs.csv` (bench, task, run) on the fields below, using ONLY `codebook_blind.md` (in this folder) as the coding rules. The purpose is to measure agreement between coders, so work alone and do not look for anyone else's codes.

## Hard rules
- READ-ONLY on everything except your own output folder (given in your task prompt).
- Do NOT open, list or grep: any scratchpad folder other than `recode/` (in particular tax_A, tax_B, tax_adj, ana_fail, ana_help, ana_hurt, ana_policy, beh_A, beh_B, trials), the other coder's folder under recode/, anything under C:\Users\$USER\SWE-Feat\analysis, any *.md report in the repo, and FULL_REPORT.md. Those contain earlier codes.
- Do not run harness/driver scripts, regrade scripts, run_cell.sh, docker commands that start agents, or anything calling an API. Never read .env or credential files.

## Access
WSL Ubuntu. Write bash/python scripts with the Write tool into your output folder, then run via PowerShell:
  wsl.exe -d Ubuntu -- bash -c "sed -i 's/\r$//' /mnt/c/.../x.sh; bash /mnt/c/.../x.sh"
(inline bash through PowerShell breaks on $ and quotes). Windows has no python; use python3 in WSL.

DeepSWE: ~/features/SWE-Feat/deepswe/harness
- runs/<run>/rounds.tsv; runs/<run>/rounds/r00/{prompt.txt, diff.patch, transcript.jsonl, accept/ (test output, VERDICT)}; runs/<run>/traces_readable/r00.txt (readable trace; use first)
- tasks/<task>/prompt.txt, gold.patch (reference solution), verifier/test_patch.patch (hidden tests)
FeatureBench: ~/features/fbrun/featurebench/runs/<run>/rounds/r00/{prompt.txt, diff.patch, transcript.jsonl, accept/ (test_output.txt, test_output_p2p_*.txt)} and tasks/<instance>/ (gold.patch, mask.patch = code the benchmark removed before the agent started, test.patch = hidden tests). The instance id is in runs/<run>/metrics.json or task_meta.json.
Transcripts are large: grep or script them; do not read whole.

## Method per run
1. Find which hidden tests failed in r00 and pick the failure point (codebook section 0).
2. Read the failing test, the prompt, the r00 diff and the gold around that behaviour.
3. Search the r00 trace for what the agent saw and said (quote it).
4. Code the fields, with the citation each positive code requires.

## Output
Write `codes.csv` in your output folder with exactly these columns:
run,primary,sibling,sibling_followed,sibling_would_have_prevented,convention,convention_seen,scattered,coupling,agent_lens,evidence
- primary: S1|S2|L1|L2|B|R|E|T (meanings in the codebook intro: S1 spec gap resolvable from visible information; S2 not resolvable; L1 missed location; L2 depended-on code already missing/broken before the start, incl. code the benchmark removed; B bug catchable by running own code; R regression; E environment; T test artefact)
- sibling: file::symbol or none; sibling_followed: yes|partial|no|na; sibling_would_have_prevented: yes|no|uncertain|na
- convention: yes|no; convention_seen: seen|not seen|na
- scattered: yes (causal)|yes (not causal)|no
- coupling: inheritance/override|protocol/async-ordering|registration/dispatch|configuration|data-contract|none
- agent_lens: n|d|m
- evidence: short citations/quotes (quote the CSV field properly)
Your final message: a one-paragraph summary and any runs where you were unsure (which field, why).
