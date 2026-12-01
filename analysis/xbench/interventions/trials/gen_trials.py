"""Write the trial texts. Retry trials -> harness/trials/<task>/<arm>.txt ; first-attempt prompt arms -> tasks/<task>/prompt_<arm>.txt.
Every text is one fixed template; the only per-task parts are the task's own prompt and (A4) the failed attempt's own final message."""
import pathlib, json, sys
H = pathlib.Path('$HOME/features/SWE-Feat/deepswe/harness')
TASKS = sys.argv[1:]
BLIND = (H / 'blind_msg.txt').read_text().strip()
A5 = BLIND + """ Your code may already work as you designed it; the problem is more likely a decision the description leaves open, or a sentence you read differently from what was meant. Re-read the description sentence by sentence, literally. List every behaviour you had to decide yourself: defaults and initial values, output format, ordering and ties, what counts as equal, edge cases (empty, negative, boundary, repeated, quoted, already finished or cancelled), error handling, and whether a list in the description is complete. For each, write down the reading you implemented and the strongest alternative reading, and check which one the exact words, the examples and the closest existing feature in this repository support. Change the implementation wherever the alternative fits better, then test the changed behaviour end to end."""
A6 = BLIND + """ Before changing anything, start a subagent (Task tool) as an independent reviewer. Give it only the task description quoted below, not your own explanation of the design, and ask it to read the current changes (git diff) and the code they touch and to report every way the implementation could differ from what the description asks, including edge cases and behaviours the description implies that are not tested yet. Then fix every point you agree with, and test each fix end to end.

Task description:
<<<
{prompt}
>>>"""
A7 = """{prompt}

A previous attempt at this task left its changes in the working tree (see git status and git diff). That attempt was rejected: it does not do what the description asks. Treat it as a draft written by someone else. First review it critically against the description, sentence by sentence, including the edge cases the description implies; then fix or rewrite whatever is wrong. Do not assume any part of it is correct because it runs."""
A4 = """{prompt}

Note: an earlier attempt at this task was rejected. Its author summarised it like this:
<<<
{final}
>>>
Its choices on points the description leaves open are suspect. You start from the original code (none of the earlier changes are present). Read the description literally, and wherever you have to choose, do not repeat the earlier attempt's choice unless the description or the repository gives a reason for it."""
P = {
 'ledger': """Before writing code, turn the description into a numbered list of checkable requirements, one for each behaviour it states or implies, and mark every point where it is silent or ambiguous. Resolve each such point in this order: the literal wording of the description and its examples; how the most similar existing feature in this repository behaves; the usual convention of the language or library. Keep the list in a scratch file outside the repository. Before you finish, check every item against your implementation by running it, and fix any that fail.""",
 'literal': """Implement exactly the behaviour the description states, read literally. Where the description gives a list (of functions, options, values or cases), treat it as complete and do not add to it. Do not extend the feature beyond what is described, and keep the behaviour of existing code unchanged unless the description asks for a change. Where the description is silent, follow how the most similar existing feature in this repository behaves.""",
 'edges': """Before you finish, write and run small tests of the new behaviour on edge cases: empty and single inputs, negative and boundary values, ordering and ties, quoting and escaping, repeated calls, calls after an operation has already finished or been cancelled, and invalid input. For each, decide from the description (or, where it is silent, from the closest existing feature in this repository) what should happen, and fix the implementation where it differs.""",
 'specfirst': """Work in two phases. Phase 1, before any code: write a detailed specification of the feature to a scratch file outside the repository, as if for another engineer: every public name, signature and option; the exact output for normal inputs; defaults and initial values; ordering; edge cases; errors; how it interacts with existing features. Base each point on the description's exact wording first and on the closest existing feature in this repository second, and mark the points you had to guess. Phase 2: implement against that specification and verify every point by running it.""",
}
src = {}
for l in (H / 'runs/deep-arms.tsv').read_text().splitlines():
    f = l.split('\t')
    if len(f) >= 4 and f[1] == 'scoperetry' and f[2] == '1': src[f[0]] = f[3]
for t in TASKS:
    prompt = (H / 'tasks' / t / 'prompt.txt').read_text().rstrip('\n')
    d = H / 'trials' / t; d.mkdir(parents=True, exist_ok=True)
    rd = pathlib.Path(src[t]); final = ''
    for l in open(rd / 'rounds/r00/transcript.jsonl', errors='replace'):
        try: e = json.loads(l)
        except ValueError: continue
        if e.get('type') == 'result' and e.get('result'): final = e['result']
    final = final.strip()
    if len(final) > 2500: final = final[:2500] + ' [...]'
    (d / 'A1.txt').write_text(BLIND + '\n'); (d / 'A5.txt').write_text(A5 + '\n')
    (d / 'A6.txt').write_text(A6.format(prompt=prompt) + '\n'); (d / 'A7.txt').write_text(A7.format(prompt=prompt) + '\n')
    (d / 'A4.txt').write_text(A4.format(prompt=prompt, final=final) + '\n'); (d / 'source').write_text(src[t] + '\n')
    for k, v in P.items(): (H / 'tasks' / t / ('prompt_%s.txt' % k)).write_text(prompt + '\n\n' + v + '\n')
    print(t, 'final msg chars', len(final), 'src', rd.name)
