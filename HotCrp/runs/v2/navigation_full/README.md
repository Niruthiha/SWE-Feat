# How the agent finds and uses code in the HotCRP rebuild: full navigation analysis

This folder applies the navigation analysis of the 132 benchmark runs (`analysis/navigation/`) to the HotCRP rebuild runs. It describes how the agent (Claude Code, Opus 5.5) found its way around its own growing code base, one feature step at a time: listing files, searching by name, reading whole files or parts, following imports, re-reading after the conversation was compacted. It also asks whether where the changed code sits (same folder, folders apart, import hops apart) goes with how the agent found it, and how navigation relates to cost and to passing.

Read `SUMMARY.md` first (if it is missing, the tool environment blocked its creation; its full text is in the final report of the run that made this folder). Every choice and its reason is in `DECISIONS.md`.

- **Primary comparison: the extension phase**, steps 101–110 of four designs (default, modular_plain, parnas_plain, modular_reuse_plain), 40 steps. The code is 1.5–2.2 times the agent's context window and conversations get compacted.
- **Secondary: the build phase**, steps 0–100 of default, modular, parnas, modular_reuse (404 steps), reported separately.
- **One run per design.** Differences between designs describe four runs; they are not tests of what a design does.

It has two parts:
- **Part A, open exploration (blind).** Separate Claude sessions, each seeing one transcript and nothing about the study's questions, described 20 extension steps; one session drafted a codebook of behaviours from those notes; the codebook was applied to all 40 extension steps and to 40 sampled build steps, one session per step, and checked by two further coders on 16 steps.
- **Part B, measured navigation (scripted).** Every tool call of all 444 steps is classified, and for each file the step changed the script finds how the agent came across it.

## Words used

- **Step**: one feature added in one fresh Claude Code session (`runs/v2/<design>/<k>-<feature>/`). **First "done"**: the agent's first end-of-turn; all measures stop there.
- **Pass**: all of the step's new tests pass and no test that passed after the previous step fails after it (DECISIONS.md item 2).
- **First edit**: the first call that writes a file in the repository (`/work`), including creating a new file.
- **First-edited file (seed)**: the file that call writes.
- **Needed file**: a code file that existed before the step and that the step changed, other than the seed. Defined from the agent's own change (there is no reference solution), so "missed" means "edited later without having been opened before the first edit".
- **Opened**: a call's input names the file (the benchmark study's published "touch").
- **Compaction**: Claude Code replaced the conversation so far with a summary because the context filled up (`compact_boundary` event).
- **Re-read after a compaction**: a read, after a compaction, of a repository file that had been read before it.

## Files

| File | What it is |
|---|---|
| `steps.csv` | One row per step (444): design, phase, pass/fail, cost, tool calls, compactions, code size (`steps.py`). |
| `events.csv` | One row per tool call (10,762). |
| `needed_found.csv` | One row per changed pre-existing file (1,458 rows: 1,195 needed files plus 263 seeds that existed before), with how it was found and its location. |
| `step_navigation.csv` | One row per step (444): navigation, compaction, token, effort and pass/fail measures. |
| `stats/` | Output of `stats_navigation.py`, prefixed `extension_` or `build_`; `stats_out.txt` is the full printed log. |
| `codebook.md` | Part A codebook (final), counts by design and by pass/fail, kappa table. |
| `partA/` | Part A: samples, prompts, the 20 blind notes (`notes/`), the drafted codebook (`codebook_draft_raw.md`), coder-facing codebook and schemas, per-step codes (`coding_v1*.csv`), kappa (`kappa_v1.csv`), counts (`code_counts.csv`), raw structured outputs (`raw_v1/`), session id maps (`*_ids.csv`), costs (`session_costs.csv`), scripts. |
| `handcheck/` | Hand-check of the event log and how-found labels on 10 steps: rules given to the checker, sample, raw outputs, every reported item (`round1/`, `round2/`, `round*_findings.csv`, collected by `collect_handcheck.py`), and `ERRORS.md`. |
| `SUMMARY.md`, `DECISIONS.md` | Findings; decisions. |
| `render_transcript.py` | Renders one step's transcript as line-numbered text for the blind sessions (results cut at 3,000 characters; compaction summaries shown). |
| `navlib.py` | Call classifier and how-found helpers, copied from `analysis/navigation/build_navigation.py` with the HotCRP changes listed at its top. |
| `build_navigation.py` | Builds `events.csv`, `needed_found.csv`, `step_navigation.csv` (standard library only). |
| `stats_navigation.py` | Statistics (pandas, scipy, statsmodels). |

## How to rebuild

From the repo root, in WSL (there is no Python on the Windows side):

```
python3 HotCrp/runs/v2/navigation_full/steps.py               # steps.csv
python3 HotCrp/runs/v2/navigation_full/build_navigation.py    # events.csv, needed_found.csv, step_navigation.csv (about a minute)
~/navenv/bin/python HotCrp/runs/v2/navigation_full/stats_navigation.py   # stats/
~/navenv/bin/python HotCrp/runs/v2/navigation_full/partA/code_tables.py  # partA/code_counts.csv
python3 HotCrp/runs/v2/navigation_full/partA/make_codebook_md.py         # codebook.md
```

`build_navigation.py` prints any step whose call count differs from `measures.json` (none do). Part A needs the Claude Code CLI and costs money: `partA/sample_partA.py`, `partA/sample_build.py`; render each step with `render_transcript.py`; `partA/make_jobs.py` writes session inputs with neutral ids; `partA/run_batch.sh` runs them (`partA/run_session.sh` per session); `partA/collect_sessions.py` (valid outputs, cost log); `partA/make_coding_codebook.py`; `partA/collect_coding.py` (codes and kappa). The raw session folders are in the session scratch area (not in the repo).

## `steps.csv` columns

`design`, `family` (the build-phase design a run descends from), `phase`, `k`, `feature`, `step` (`<design>__<k>`), `dir`, `prev_dir` (the snapshot the step started from), `new_tests`, `new_failed`, `regressions`, `passed` (1/0, this study's rule), `report_result` (`runs/report.py`'s rule, for reference), `failing_new`, `regressed`, and from `measures.json`: `cost_usd`, `tool_calls`, `subagent_tool_calls`, `turns`, `output_tokens`, `compactions`, `peak_context`, `code_files`, `code_lines`, `code_tokens_est`, `context_window`, `size`, `stop`.

## `events.csv` columns

| Column | Meaning |
|---|---|
| `design`, `phase`, `k`, `step` | Which step. |
| `order` | Position of the call in the transcript; equals the call number `#n` in the rendered transcripts. |
| `main_seq` | Position among main-thread calls up to the first "done"; blank after it. |
| `agent` | `main` (no step used a subagent). |
| `after_first_done` | 1 if the call came after the agent's first "done". |
| `compactions_before` | Number of compactions before the call. |
| `tool` | Claude Code tool name (almost always `Bash`). |
| `type` | Primary type (precedence in DECISIONS.md and `navlib.py`). |
| `f_<type>` | 1 if the call contains that type (a call can contain several; use these for "how often did it read / search"). |
| `before_first_edit` | 1 if the call came before the first edit. |
| `targets` | Files or folders the call reads, lists, searches or writes, as written in the call. |
| `repo_targets` | The same, resolved against the shell's folder and made relative to `/work` (only paths inside the repository). |
| `pattern`, `symbol_strict` | Search pattern(s); 1 if a symbol search has an identifier cue (underscore, inner capital, dot, digit, definition keyword). |
| `command` | Shell command, cut at 300 characters. |
| `result_chars`, `result_tokens_est`, `input_chars`, `is_error` | Size of the tool result (tokens = characters / 4), size of the call's input, error flag. |
| `needed_files_named` | Needed files (or the seed) this call names. |
| `self_log_read` | 1 if the call reads the agent's own session transcript or memory folder (`/agent-home/.claude/...`); typed `other`. |
| `doc_read_attempt` | 1 if a documentation read targeted a glob or a file that did not exist (e.g. `cat *.md` with no .md file); typed `other`. |

Types: `search_symbol`, `search_text`, `find_files` (find a specific name), `list_dir` (ls, tree, find over all files of a kind), `read_whole`, `read_part`, `read_doc`, `read_test`, `git_history`, `review_changes`, `run_tests`, `run_code` (scripts, starting the server, `curl` requests), `edit`, `create_file`, `subagent`, `plan`, `other`.

## `needed_found.csv` columns

| Column | Meaning |
|---|---|
| `design`, `phase`, `k`, `step`, `file` | Which changed pre-existing file in which step. |
| `is_first_edited`, `first_edited_file` | 1 if this file is the seed; the seed's path. Analyses use rows with `is_first_edited = 0`. |
| `status`, `missed` | Opened before the first edit (`pre_edit`), after it (`late`) or not before the first "done" (`never`); `missed` = not `pre_edit`. |
| `found_label` | Type of the FIRST call whose output showed the file before it was opened (benchmark rule): `named_in_prompt`, `symbol_search`, `text_search`, `filename_search`, `directory_listing`, `import_from_read_file`, `named_in_read_file`, `test_or_error_output`, `git_output`, `subagent_report`, `other_output`, `same_folder_as_open_file`, `named_without_prior_sighting`, `never_opened`. |
| `found_label_last` | Same labels, for the LAST call before the opening that showed the file (DECISIONS.md item 19). |
| `never_opened_but_shown_by` | For never-opened files: the label of the first output that showed it. |
| `found_event_seq`, `found_event_type`, `last_sighting_seq` | `main_seq` and type of the first showing call; `main_seq` of the last. |
| `first_open_seq`, `calls_to_open` | `main_seq` of the opening call (= calls up to and including it). |
| `first_named_expanded_seq` | Check: first call naming the file with shell variables expanded. |
| `first_read_seq`, `read_before_first_edit` | `main_seq` of the first call in which the file is the argument of a read command (cat, sed -n, head, tail, the Read tool...), as opposed to merely named; 1 if that came before the first edit. |
| `result_tokens_to_open`, `calls_sighting_to_open` | Tokens returned before the opening; calls between first sighting and opening. |
| `opened_after_compaction` | 1 if the file was first opened after a compaction. |
| `same_dir_open_before` | 1 if a file in the same folder had been opened before. |
| `same_dir`, `dir_dist`, `imp_hops`, `no_import_path` | Location relative to the seed: same folder; folder steps; import hops (blank if none within 6, or not Python); 1 if no import path within 6 hops. |
| `sym_cue`, `sym_cue_strict`, `sym_cue_ids` | The prompt names a specific identifier defined in the file (benchmark rule); the same restricted to code-like identifiers; which identifiers. |
| `file_lines`, `lines_changed` | Size of the file before the step; lines added + removed by the step. |
| `passed`, `cost_usd` | Of the step. |

## `step_navigation.csv` columns

All measures use main-thread calls up to the first "done".

| Column | Meaning |
|---|---|
| `design`, `family`, `phase`, `k`, `feature`, `step`, `passed`, `new_failed`, `regressions`, `cost_usd`, `tool_calls`, `output_tokens`, `compactions`, `peak_context`, `code_tokens_est` | From `steps.csv`. |
| `compactions_in_transcript` | Compactions counted in the transcript before the first "done" (equals `compactions`). |
| `code_files_before`, `code_lines_before` | Code files and lines when the step started. |
| `calls`, `calls_pre_edit`, `made_edit` | Calls; calls before the first edit; 1 if the step edited anything. |
| `first_edit_type`, `first_edited_file`, `first_edited_is_new` | Type of the first-edit call; the seed; 1 if the seed is a new file. |
| `first_existing_file_edited` | First pre-existing needed file the step edited (useful when the first edit created a new file). |
| `self_log_reads`, `doc_read_attempts` | Calls with `self_log_read` / `doc_read_attempt` = 1. |
| `files_changed`, `files_new`, `files_deleted` | Pre-existing code files changed (incl. the seed), new, deleted. |
| `n_<type>`, `pre_<type>` | Calls with that primary type: all, and before the first edit. |
| `calls_with_<type>`, `pre_calls_with_<type>` | Calls containing that type (flags). |
| `pre_calls_with_any_read`, `pre_calls_with_any_search` | Calls before the first edit containing any read / any search (symbol, text, file name). |
| `share_symbol_of_search` | Calls with a symbol search / calls with a symbol or text search. |
| `share_part_of_code_reads` | Calls with a partial code read / calls with a partial or whole code read. |
| `files_read_pre`, `files_read_all` | Distinct pre-existing repository files read before the first edit / in the whole step. |
| `precision_own` | Share of `files_read_pre` that the step changed. |
| `needed_n`, `coverage_pre_edit` | Needed files (not the seed); share opened before the first edit. |
| `calls_to_first_needed_file`, `tokens_to_first_needed_file` | Calls and tokens returned until the first changed pre-existing file (incl. the seed) was opened. |
| `rereads`, `reread_share` | Reads of a file already read in the step, and their share of all file reads. |
| `doc_reads_pre`, `test_reads_pre` | Calls before the first edit containing a documentation / test read. |
| `sym_searches`, `sym_search_then_open`, `def_chains` | Symbol searches; those followed within 3 calls by opening a file the search showed; those followed further by a search for the same name's uses (benchmark rule). |
| `first_compaction_at_call`, `compaction_before_first_edit` | Main calls made before the first compaction; 1 if it came before the first edit. |
| `calls_after_compaction`, `reads_after_compaction`, `rereads_after_compaction`, `reread_files_after_compaction`, `reread_tokens_after_compaction`, `repeat_searches_after_compaction` | Calls after the first compaction; read calls after a compaction; those re-reading a file read before it; distinct such files; tokens they returned; searches repeating a pattern used before it. |
| `found_<label>`, `last_<label>` | Needed files with each first / last how-found label. |
| `tok_result_<activity>` | Estimated tokens returned by tools, by activity: reading, searching (incl. listing, finding files), running, editing, git, other. |
| `tok_input_editing`, `tok_input_running`, `tok_input_other`, `tok_visible_text` | Estimated tokens the agent wrote into tool inputs and visible messages. |
| `thinking_tokens_reported`, `output_tokens_reported` | Reported by the transcript's `result` event. |
