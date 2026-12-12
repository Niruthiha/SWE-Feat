# How the agent finds and uses code: navigation analysis of the 132 runs

This folder describes how the agent (Claude Code, Opus 5.5) found its way around the code in the first attempt (round 0) of the 132 study runs: searching by name, opening whole files or parts of them, following imports, reading documentation and tests. It also asks whether where the needed code sits (same folder, folders apart, import hops apart) goes with how the agent found it.

Read `SUMMARY.md` first. Every choice and its reason is in `DECISIONS.md`.

It has two parts:
- **Part A, open exploration (blind).** Separate Claude sessions, each seeing one transcript and nothing about the study's questions, described 20 runs; a codebook of behaviours was drafted from those notes, applied to all 132 runs, and checked by a second independent coder on 27 runs.
- **Part B, measured navigation (scripted).** Every tool call is classified (search by symbol name, search by text, read a whole file, ...), and for each needed file the script finds the event that first showed it to the agent.

## Words used

- **Round 0**: the agent's first attempt at a task. **First "done"**: the first time the agent reported it had finished; the published measures stop there.
- **First edit**: the first call that changes a code file, by the published definition (`categorize()` in `analysis/xbench/xb_extract.py`).
- **Needed file**: a file that already exists and that the benchmark's reference change edits, other than the first file the agent edited (752 files, from `analysis/regression/files_needed.csv`; new files are excluded).
- **Opened**: the agent's command names the file (Read/Edit/Write path, or the path in a shell command). This is the published "touch".
- **Missed**: not opened before the first edit.
- **Scattered / localized**: the agent's round-0 change spans more than one folder / one folder (`a0_dirs`, the published definition).

## Files

| File | What it is |
|---|---|
| `events.csv` | One row per tool call in round 0 (3,658 rows: all calls, including the 2 runs' subagent calls and calls after the first "done", flagged). |
| `needed_found.csv` | One row per needed file (752): how the agent first came across it, and how many calls it took. |
| `run_navigation.csv` | One row per run (132): navigation measures. |
| `stats/` | Output of `stats_navigation.py`: call types, token shares, how-found tables, location models, effort and pass/fail comparisons; `stats_out.txt` is the full printed log. |
| `codebook.md` | The Part A codebook (final version), with counts per benchmark and by pass/fail, and the kappa table. |
| `partA/` | Part A: sample, prompts, the 20 blind notes (`notes/`), the drafted codebook (`codebook_draft_raw.md`), coder-facing codebooks, per-run codes (`coding_*.csv`), the identical-prompt second coder's codes (`coding_v1_second.csv`) and the variant coder's (`coding_v1_second_code3.csv`), kappa tables (`kappa_v1.csv`, `kappa_v1_code3.csv`), code counts (`code_counts_v1.csv`), raw session outputs (`raw_v1/code1`, `code2`, `code3`), cost of every session (`session_costs.csv`); `make_codebook_md.py` writes `codebook.md`. |
| `handcheck/` | The hand-check of the event log and the how-found labels on 10 random runs: rules given to the checker (`rules_for_checker.md`), the sample, raw outputs of round 1 (first tables) and round 2 (corrected tables), every reported item (`round1_findings.csv`, `round2_findings.csv`), and the error report `ERRORS.md`. |
| `SUMMARY.md`, `DECISIONS.md` | Findings; decisions. |
| `render_transcript.py` | Renders one round-0 transcript as line-numbered text for the blind sessions (results cut at 3,000 characters). |
| `build_navigation.py` | Builds the three tables (standard library only). |
| `stats_navigation.py` | Statistics (pandas, scipy, statsmodels). |

## How to rebuild

From the repo root, in WSL (there is no Python on the Windows side):

```
python3 analysis/navigation/build_navigation.py            # events.csv, needed_found.csv, run_navigation.csv (seconds)
~/.local/bin/uv venv ~/navenv && ~/.local/bin/uv pip install --python ~/navenv/bin/python pandas scipy numpy statsmodels
~/navenv/bin/python analysis/navigation/stats_navigation.py # stats/
```

`build_navigation.py` checks that it reproduces the published `calls_pre_edit` (all 132 runs), the published `tool_calls` and the `status` of all 752 needed files; it stops if any of these disagree.

Part A needs the Claude Code CLI (`claude`) and costs money; it is not needed to rebuild Part B. Steps: `partA/sample_partA.py` (samples); render each run with `render_transcript.py`; run `partA/run_session.sh <empty folder outside the repo> <input file> [schema]` per run (input = prompt file + rendered transcript; see DECISIONS.md items 6-12); `partA/collect_sessions.py` (promote valid outputs, cost log); `partA/make_coding_codebook.py` (coder-facing codebook and JSON schema); `partA/collect_coding.py` (codes and kappa); `partA/code_tables.py` (counts by benchmark and pass/fail).

## `events.csv` columns

| Column | Meaning |
|---|---|
| `bench`, `run` | Benchmark and run id. |
| `order` | Position of the call in the round-0 transcript, counting main-thread and subagent calls together. Equals the call number `#n` in the rendered transcripts. |
| `main_seq` | Position among main-thread calls up to the first "done" (1, 2, ...); blank for subagent calls and for calls after the first "done". Equals `seq` in `analysis/traces/tool_calls.csv` except in the 2 runs with subagents, where `seq` also counts subagent calls. |
| `agent` | `main` or `subagent`. |
| `after_first_done` | 1 if the call came after the agent's first "done" message. |
| `t_call` | Timestamp of the call (UTC) from the saved session, via `analysis/traces/tool_calls.csv`; blank where missing. |
| `tool` | Claude Code's tool name (mostly `Bash`). |
| `type` | The call's primary type (one of the types below), by the precedence in DECISIONS.md item 13. |
| `f_<type>` | 1 if the call contains that type at all (a call can contain several). |
| `before_first_edit` | 1 if the call came before the first edit (published definition); blank for subagent and post-"done" calls. |
| `targets` | Files or folders the call reads, lists, searches in or writes (semicolon-separated, as written in the call). |
| `pattern` | Search pattern(s) of grep/rg/Grep/Glob calls. |
| `symbol_strict` | For symbol searches: 1 if at least one alternative has an identifier cue (DECISIONS.md item 15). |
| `command` | The shell command, cut at 300 characters, newlines as `\n`. |
| `result_chars`, `result_tokens_est` | Length of what the tool returned; tokens estimated as characters / 4. |
| `input_chars` | Length of the call's input (JSON). |
| `is_error` | 1 if the tool reported an error. |
| `needed_files_named` | Needed files this call names (opens), semicolon-separated. |

Types: `search_symbol` (grep for an identifier or a definition), `search_text` (grep for anything else), `find_files` (find by name pattern, Glob), `list_dir` (ls, tree, find without a name test, wc over a glob), `read_whole`, `read_part`, `read_doc` (documentation files), `read_test` (test files), `git_history` (git log/show/blame), `review_changes` (git diff/status), `run_tests`, `run_code` (running code or a scratch script, builds, type checks, linters), `edit`, `create_file`, `subagent`, `plan` (TodoWrite), `other`.

## `needed_found.csv` columns

| Column | Meaning |
|---|---|
| `bench`, `run`, `file`, `repo`, `lang` | Which needed file in which run. |
| `status`, `missed` | From `files_needed.csv` (reproduced): opened before the first edit (`pre_edit`), after it (`late`) or never; `missed` = not opened before the first edit. |
| `found_label` | How the agent first came across the file before opening it: `named_in_prompt`, `symbol_search`, `text_search`, `filename_search`, `directory_listing`, `import_from_read_file`, `named_in_read_file`, `test_or_error_output`, `git_output`, `subagent_report`, `other_output`, `same_folder_as_open_file` (no earlier output showed it, but a file in the same folder had been opened), `named_without_prior_sighting` (no earlier output showed it and no same-folder file was open), `never_opened`. Rules: DECISIONS.md item 22. |
| `never_opened_but_shown_by` | For never-opened files: the type of the first output that showed the file anyway (blank if none did). |
| `found_event_seq`, `found_event_type` | `main_seq` and primary type of the call that first showed the file. |
| `first_open_seq`, `calls_to_open` | `main_seq` of the call that opened the file (the same number: the calls made up to and including it). |
| `first_named_expanded_seq` | Check column: first call naming the file once shell variables and loops are expanded by this folder's parser. Differs from `first_open_seq` for 18 files (DECISIONS.md item 34); not used in the results. |
| `result_tokens_to_open` | Estimated tokens returned by all calls before the file was opened. |
| `calls_sighting_to_open` | Calls between the first sighting and the opening. |
| `same_dir_open_before` | 1 if a file in the same folder had been opened before this file. |
| `no_import_path`, `imp_hops`, `dir_dist`, `same_dir`, `lines`, `sym_cue` | Copied from `files_needed.csv`: no import path from the first-edited file within 6 hops; import hops when there is a path; folder steps; same folder; changed lines; the prompt names a symbol defined in the file. |

## `run_navigation.csv` columns

All measures use main-thread calls up to the first "done" (the published span), unless the name says otherwise.

| Column | Meaning |
|---|---|
| `bench`, `run`, `repo`, `lang`, `r0_pass`, `localized`, `a0_dos_dir`, `a0_dirs`, `a0_units`, `a0_lines`, `cost_r0`, `tool_calls`, `prompt_chars` | Copied from `analysis/regression/runs_132.csv`. |
| `calls`, `calls_pre_edit`, `made_edit` | Calls; calls before the first edit; 1 if round 0 has an edit. `calls` equals the published `tool_calls`. |
| `n_<type>`, `pre_<type>` | Calls with that primary type: all, and before the first edit. |
| `calls_with_<type>`, `pre_calls_with_<type>` | Calls that contain that type (flags): all, and before the first edit. **Use these for "how often did it read / search".** |
| `pre_calls_with_any_read`, `pre_calls_with_any_search` | Calls before the first edit containing any read (whole, part, doc, test) / any search (symbol, text, file name). |
| `n_search_pre`, `n_read_pre` | The same by primary type only. |
| `share_symbol_of_search` | Calls containing a symbol search / calls containing a symbol or a text search. |
| `share_part_of_code_reads` | Calls containing a partial code read / calls containing a partial or whole code read. |
| `files_read_pre` | Distinct files read before the first edit. |
| `precision_gold`, `precision_own` | Share of `files_read_pre` that the reference change edits / that the agent's own round-0 change edits (DECISIONS.md item 26). |
| `needed_n`, `coverage_pre_edit` | Needed files; share of them opened before the first edit (= 1 − published `missed_share`). |
| `calls_to_first_ref_file`, `tokens_to_first_ref_file` | Calls (and estimated tokens returned) until the first file of the reference change was opened, counting the first-edited file when it is in the reference change. |
| `rereads`, `reread_share` | Reads of a file already read in the round (any part of it), and their share of all file reads. Differs from the published `rereads`, which counts read calls, not files. |
| `doc_reads_pre`, `test_reads_pre` | Calls whose primary type is a documentation / test read, before the first edit (see also `pre_calls_with_read_doc`, `pre_calls_with_read_test`). |
| `sym_searches`, `sym_search_then_open`, `def_chains` | Symbol searches; those followed within 3 calls by opening a file the search returned; those followed further by a search for the same name's uses (DECISIONS.md item 27). |
| `found_<label>` | Number of the run's needed files with each `found_label`. |
| `tok_result_<activity>` | Estimated tokens returned by tools, by the primary type's activity group: reading, searching (incl. listing and finding files), running (tests and code), editing, git, other. |
| `tok_input_editing`, `tok_input_running`, `tok_input_other` | Estimated tokens the agent wrote into tool inputs (edits, scripts, commands). |
| `tok_visible_text` | Estimated tokens of the agent's visible messages. |
| `thinking_tokens_reported`, `output_tokens_reported` | Reasoning and output tokens as reported by the transcript's `result` event(s), summed over round 0. |
| `thinking_est_by_subtraction` | Output tokens minus estimated visible text and tool input, for comparison (DECISIONS.md item 21). |
| `r0_input_tokens_total` | Round-0 input + cache read + cache write tokens, from `analysis/traces/rounds.csv`. |
