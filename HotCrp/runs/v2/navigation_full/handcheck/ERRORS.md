# Hand-check of the event log and the how-found labels

## What was checked

The event log (`events.csv`) and the needed-files table (`needed_found.csv`) are made by script. To see how often the script is wrong, 10 steps were checked by hand:

- 8 extension steps (2 per design);
- 2 build steps (modular__66 and default__26).

The list is in `sample_handcheck.csv` (seed 20261217).

Each step was checked by a fresh `claude -p` session (model claude-opus-5-5). The session saw three things:

- the rendered transcript;
- the script's rows for that step;
- the written rules (`rules_for_checker.md`).

It checked every event row against the transcript and every needed-file row against the rules. For each error it gave the line numbers. It also listed places where the rules themselves seemed unclear or misleading.

There were two rounds:

1. Round 1 checked the first version of the script.
2. The script was fixed. Round 2 then checked the same 10 steps again.

Each round checked 216 event rows and 22 needed-file rows. The raw answers are in `round1/`, `round2/`, `round1_findings.csv` and `round2_findings.csv`.

## Results

| | Round 1 | Round 2 |
|---|---|---|
| Event rows with an error | 38 of 216 (18%) | 10 of 216 (5%) |
| ... of which real classification errors | about 25 | 1 |
| Needed-file rows with an error | 4 of 22 | 5 of 22 |
| Cost of the check sessions | $3.72 | $3.67 |

"Real classification errors" are those that change a call's type, flags or a how-found label. The rest of the round-1 errors, and 9 of the 10 round-2 event errors, are about the `targets` column only. They are mostly scratch files under `/tmp` that the script does not list (see "Conventions kept" below).

### Errors found in round 1 and fixed

1. **Scratch writes counted as edits of the project.** After `cd /tmp/x` in one call, files written by relative path in a later call were counted as project edits. This also happened for Python `open(..., 'w')` inside a heredoc. Seen in default__106 #11 and #14. Fix: the shell's current folder is now carried from call to call, and Python writes in a scratch folder count as running code.
2. **Requests sent through shell functions typed `other`.** Examples are `g(){ curl ...; }` and functions in a script that was written earlier and then sourced (`source /tmp/n57/c.sh; j POST ...`). Seen in modular_plain__101 #34 and modular__66 #28–#36. These calls were the agents' main end-to-end checks. Fix: function bodies are now parsed with matching braces and remembered for the rest of the step. A function that calls a curl function is itself typed as running code. Function bodies are now parsed before `${VAR:-x}` expansion, which had cut them short.
3. **Server logs without an extension typed as reads.** Examples are `cat /tmp/t/log` and pid files (`kill $(cat pid)`). Seen in modular_plain__101 #38–#39, parnas_plain__105, modular__66 #38 and default__26 #9–#10. Fix: these are now `other` in three cases: the name is `log`, `out` or `pid`; the name ends in `.pid`; or the file received the output of a background command earlier in the step.
4. **Loop syntax flagged as `other`.** `for x in ...; do curl ...; done` got an `other` flag (parnas_plain__105 #23–#31). Fix: loop syntax is now housekeeping. Full-line shell comments are ignored too (round 2, modular__66 #28).
5. **`cat > new.py` inside a compound edit call was not flagged create_file** (modular_reuse_plain__101 #11). Fix: the new-file check now resolves the path against the current folder.
6. **Wrong listing sightings.**
   - The `__init__.py` shown under `hotcrp/` was credited to `hotcrp/features/__init__.py` (modular_reuse_plain__103).
   - A `.pyc` name under `__pycache__` was credited as a sighting of a source file (modular_reuse_plain__101).

   Fix:
   - When `ls` prints several folders under `folder:` headings, a name now counts only under its own folder's heading.
   - Folder globs such as `ls hotcrp/*/` match by folder.
   - In round 2, `grep -r` no longer makes the `ls` in the same call count as a recursive listing, because grep prints full paths.
7. **Imports seen through the Read tool were missed.** Read output has line-number prefixes, so the import parser missed `from .. import x`. Fix: the prefixes are stripped first. In these 10 steps the change affected one label (modular__66, `confapp/review_labels.py`, last sighting now `import_from_read_file`); the extension totals did not change.
8. **Agent reading its own session log or memory folder** (`/agent-home/.claude/...`) was typed as a document or code read. It now counts as `other`, and the new column `self_log_read` marks it. This happened in 38 steps, almost all of them in the build phase.
9. **`cat *.md` with no .md file in the repository typed `read_doc`.** At the start of every step there was no .md file in the repository. This is now `other`, and the new column `doc_read_attempt` marks it.

### Errors found in round 2 and fixed

- **"First read" was really "first named".** `first_read_seq` counted a call if it had any read type and named the file. For example, `cat start.sh; grep x server.py` counted as reading server.py. Seen in default__102, default__106 and default__26. Fix: the file must now be the argument of a read command (cat, sed -n, head, tail, ... or the Read tool).
- **`features/__init__.py` credited to a search** (modular_reuse_plain__103). This was the grep -r issue in item 6 above.
- **A comment line gave an `other` flag** (modular__66 #28). Fixed as in item 4.

These fixes were checked by rerunning the script and reading the flagged rows. There was no third round. The error rate after the fixes is therefore not measured. Round 2's real-error rate (1 in 216 event rows; 5 in 22 needed-file rows, all now fixed) is the best estimate available.

## Conventions kept (not errors, but worth knowing)

The checkers raised these as rule problems in both rounds. They were kept so the tables stay comparable with the benchmark analysis in `analysis/navigation/`.

- **One primary type per call, by precedence.** A call that reads 200 lines with `sed -n` and also runs a small grep is typed `search_symbol`. The `f_` flag columns show every activity in the call. Use them, not `type`, to count reads.
- **Running the server and sending curl requests is `run_code`, never `run_tests`.** In HotCRP these calls are usually the agent's only check of its work. A count of `run_tests` (almost always 0) does not mean the agent did not test.
- **Scratch files outside `/work` are not stored in `targets`.** This covers files written under `/tmp`, logs and fixtures. `targets` is about project files.
- **`targets` are written as typed, not resolved against the current folder.** `repo_targets` and the needed-files table use resolved paths.
- **"Opened" (`first_open_seq`) is the benchmark's published touch: any call that names the file**, including `wc -l` or a grep. `first_read_seq` (added after round 1) is the first call that reads the file's content. In all designs the median gap between the two is 0 calls.
- **The how-found label belongs to a whole call.** When one call lists folders and greps, "search beats listing" decides the label. This happens often because the agent combines commands. The first sighting is usually the opening `ls`/`find` of the whole repository. That is why `found_label_last` (the last sighting before opening) was added; it is closer to what led to the file.
- **`first_edited` is 0 for every needed file when the step's first edit creates a new file.** This happened in 19 of 30 multi-file extension steps. The column `first_existing_file_edited` names the first pre-existing file that was edited.
- **Output cut off in the log.** A whole-file read whose output the log shortened still counts as a whole-file read, from the command text.
