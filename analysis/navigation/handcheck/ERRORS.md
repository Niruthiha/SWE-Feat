# Hand-check of the event log and the "how found" labels

**What was checked.** 10 runs drawn at random (seed 20261214, `sample_handcheck.txt`): 4 FeatureBench, 5 SWE-bench Pro, 1 DeepSWE. The draw was not stratified, so DeepSWE, where most directory-listing labels occur, is under-represented. For each run, an independent Opus 5.5 session (no tools, same isolation as Part A) got the classification rules (`rules_for_checker.md`), that run's rows of `events.csv` and `needed_found.csv`, and the line-numbered transcript. It was asked to report every row it could show to be wrong, and any rule that gives a misleading result. The 10 runs cover 312 event rows and 91 needed-file rows. Raw outputs are in `round1/` and `round2/`; every reported item, with a rough category, is in `round1_findings.csv` and `round2_findings.csv`.

**Round 1** (the first version of the tables) reported **187 event-row errors and 16 needed-file errors**, plus 61 remarks on rules. Most were real. **Round 2** reran the same 10 checks on the corrected tables (rules text updated to match): **45 event-row errors and 5 needed-file errors**, plus 45 rule remarks.

## Round 1: errors found and what was done

| Error (number of rows reported) | Fixed? |
|---|---|
| Edits made by a Python script that writes through a variable (`p='x.py'; ... open(p,'w')`) were typed `run_code`/`run_tests` (about 54 type/flag rows, plus about 14 rows where the written file was missing from `targets`). Cause: a bug: the check "all literal paths in `open()` are outside the repo" was true for an empty list. In the two heaviest runs (sphinx gettext, pandas describe) nearly every edit was missed. | **Fixed.** Literal and variable `open(...,'w')` writes, and scratch scripts written earlier in the run and later run on repo files (`python /tmp/fill.py file.py`), now count as edits. After the fix, 126 of the 132 published first-edit calls carry my `edit` flag; the other 6 are the published definition counting the *writing of a scratch script* as the first edit (see DECISIONS.md item 30). |
| `targets` held sed/awk programs, `2>/dev/null`, unexpanded `$f`, brace fragments (about 55 rows). | **Fixed**: sed and awk arguments are parsed (script vs files), non-path tokens are dropped, `for f in a b c` loops and `F=path` assignments are expanded. |
| Writes after `cd /tmp/...` counted as repo edits; `sed -i` on a /tmp script or /dev/null counted as an edit (7 rows). | **Fixed**: the shell's `cd` into a scratch folder is tracked within a command, and the scratch-path pattern now matches `/tmp` without a trailing slash (this was a second bug). |
| `go env`, `go list -m`, `pip show` counted as running code, which then outranked the search in the same call (8 rows). | **Fixed**: toolchain look-ups are `other`. |
| Reading a background command's output file (`cat .../tasks/x.output`) counted as a code read (several rows). | **Fixed**: now `other`. |
| Reads through a helper (`/tmp/gap.sh file 10 40`, shell function `show() { sed -n ...; }`) were `other` with no target (5 rows). | **Fixed** for helpers written in the same run and for shell functions. |
| `target/debug/fd` (the project's own binary, the `fd` tool) was taken for the `fd` file finder. | **Fixed**: only a bare `fd` command counts as a file finder; running a built binary is `run_code`. |
| Labels credited a single-file grep for a path that another command in the same call printed (e.g. `ls astropy/io/fits; grep -n X header.py`: names came from the `ls`) (several files). | **Fixed**: a search is credited only if it could print file paths (recursive, `-l`, several files, a folder or a glob). |
| Symbol vs text boundary (15 rows): the checker read the rule literally (`concat(` and `models.Library{` as text; `type Library struct` as text). | **Rule clarified, partly changed**: a trailing `(`, `{`, `[` is ignored and Go `type X struct` counts as a symbol search (this was the intended rule; the checker's rules text had not said so). Plain words such as `members` still count as identifiers: a known limitation (`symbol_strict` gives the stricter reading). |
| Git: every `git log` counted as reading history (remark). | **Fixed** (DECISIONS.md item 28). |
| Needed files named only through a shell loop variable (`grep X pandas/core/$f.py`) or a glob are not counted as opened, so `first_open_seq` is late or missing (15 rows). | **Not changed**, on purpose: "opened" is the published definition, and `status`/`missed` must agree with `files_needed.csv`. Measured instead: `first_named_expanded_seq` gives the first call naming the file with variables expanded. It names 18 of the 752 files earlier than the published definition, and would turn 2 files from missed to found before the first edit (one FeatureBench, one SWE-bench Pro run). |
| `sphinx/versioning.py` labelled `directory_listing`: its path appeared in a traceback; the `ls` in that call never ran because an earlier `&&` step failed. | **Not fixed**: types come from the command text, not from which steps ran (limitation, stated in DECISIONS.md). |

## Round 2: errors that remained

| Error (rows) | Fixed? |
|---|---|
| A call that edits by a heredoc script and then runs a linter or build (`python - <<EOF ... EOF; python -m pyflakes x.py`) lacked the `run_code` flag, because every heredoc in the command was attributed to every Python step (12 rows). Primary type (`edit`) was right. | **Fixed after round 2** (each heredoc body is now matched to its own command). Not re-checked by a third round. |
| `ls-files` stored as a target from `for f in $(git ls-files ...)` (4 rows). | **Fixed after round 2** (loops over a command's output are not expanded). Not re-checked. |
| String literals inside an edit script that look like file names (`'conf.py'` in help text) added as targets (3 rows). | Not fixed (small: affects `targets` only). |
| Repo-wide search targets: `.` (repo root) and `$d/...` paths are not stored (6 rows). | Not fixed: convention (the root is implied); `$d` from `$(...)` cannot be known. |
| Symbol vs text (8 rows): patterns mixing identifiers with regex (`self\._[a-z_]*(`, `^\s*pass$`), or a loop variable inside a quoted pattern (`"def $n\b"`, 1 call, which also made `pandas/core/series.py` `other_output` instead of `symbol_search`). | Not fixed. The loop-in-quotes case affects one call. |
| `$(go env ...)` inside a call does not add the `other` flag; `python -m pip list` counts as `run_code` (5 rows). | Not fixed (flags only; primary type unaffected). |
| Labels attributed by the call's highest-ranked type when two commands in one call could have printed the path (5 files): `sphinx/transforms/i18n.py` (two recursive greps, one symbol, one text: labelled symbol, should be text); `compressed.py` and `groups.py` (printed by a Python scan, labelled text search because a grep in the same call was recursive); `versioning.py` (above); `series.py` (above). | Not fixed: the transcript gives one result per call, so the output cannot be split between commands. **This is the main residual limitation of the "how found" labels**: for compound calls, the label names the highest-ranked kind of command in the call. |

## What this means for the results

- The event types and the labels used in `SUMMARY.md` come from the corrected tables. The remaining errors found in round 2 touch mainly flags and `targets` of individual calls; primary types were wrong in 2 of 312 checked rows (round 1: 81), and 5 of 91 checked needed-file labels (5%) were wrong, all in compound calls.
- The check is on 10 runs and by one model; it finds errors the checker can show from the transcript, so it is a lower bound on the error rate.
