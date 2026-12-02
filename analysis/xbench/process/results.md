# How the agent's working process changes with scatter: round 0 of 132 runs (FB 21, SWE-Pro 61, DS 50)

Scope: round 0 (first unaided attempt), main thread only. Benchmarks are analysed separately and never pooled.
Scatter is continuous:
- **places** = log a0_units (distinct functions/classes changed in the round-0 diff);
- **distance** = mean pairwise directory distance between changed files;
- **reference places** = log g_units.

Size control is always log lines changed on the same side.
Statistic: Spearman partial r with a 2000-resample bootstrap CI. BH correction is applied within benchmark × family (phase, order, search, reading, planning, verification).
Full tables are in `tables.md`. Minimal detectable |r| at 80% power: FB .59, SWE-Pro .36, DS .40. FB nulls therefore say little.

## Why the unit of analysis is the "action", not the tool call

- Almost every call in these runs is Bash (DS 1775 Bash calls vs 91 calls of all other tools). There is not a single TodoWrite, Grep or Glob call.
- One Bash call typically chains about 3 operations, for example `grep …; sed -n 1,80p f; python - <<EOF (edit) EOF; go test ./x`.
- `build_proc.py` therefore cuts out heredoc bodies and splits each call into actions on unquoted `; && || & newline`. Each action is classified as search / read / list / edit / test-write / test / build-check / probe / end-to-end / git, with its target files.
- Paths are resolved against the shell cwd. Claude Code's reset to the repo root after a `cd` outside the repo is applied. Heredoc and `$VAR` command aliases are resolved.
- Probes and program runs *before* the first production edit are counted as exploration, not verification.
- The median run has 26 (SWE-Pro), 86 (DS) and 139 (FB) actions.

## Plain-language findings

**1. With more places, the agent's edits get more fragmented and it returns to exploring more often. Most of this is just more activity.**
- Controlling lines, more places go with:
  - more exploration episodes after the first edit: DS +.59 (q<.05), SWE-Pro +.35 (q<.10), FB +.49 (ns);
  - a shorter longest uninterrupted edit run, relative to all edits: DS −.52, SWE-Pro −.39 (both q<.05), FB −.48 (ns);
  - more edit→verify cycles: DS +.42 (q<.05); FB +.15 and SWE-Pro +.23 (ns).
- The direction is the same in all three benchmarks. It is significant in two for exploration episodes and for edit-run length.
- **Size check:** add log(number of actions) as a further control and most of this disappears. Exploration episodes keep +.41 in DS only, and the edit-run measure keeps −.37 in DS only.
- So "scattered" mostly means "a longer session with the same rhythm". There is no qualitatively different phase structure.
- The share of actions spent before the first edit does not rise with places. In DS it falls: −.35 (places) and −.45 (distance). The agent starts editing *relatively* earlier on scattered tasks and keeps exploring between edits.

**2. Per file, scattered changes are edited in one pass. Localized changes are revisited. This replicates in all three benchmarks.**
- Edit actions per edited file fall with places:
  - controlling lines: FB −.70 (q<.05), SWE-Pro −.27, DS −.20;
  - controlling lines + activity: FB −.64, SWE-Pro −.30, DS −.51. All three CIs exclude 0.
- Tertiles at matched lines: about 2.1 edit actions per file in the low-places tertile vs 0.8–1.3 in the high tertile.
- The share of files edited in more than one pass falls from .48 to .05 (FB) and from .35 to .25 (DS).
- Reading: on a localized change the agent iterates on the same function. On a scattered change it makes one pass per site.
- Caveat: one heredoc that edits several files counts as one action. Batching therefore contributes mechanically. "Passes" are partly protected against this, because a pass is broken only by an edit elsewhere or by a verification step.

**3. Edit order: definitions first, area by area, more so when scattered. Order does not track reading order.**
- **Bottom-up order (direct import pairs among changed files):** the definition is edited before its user in a median of 94% of pairs in DS and 73% in FB.
  - Counting only pre-existing definitions, so that "create a new module, then wire it in" is excluded: DS 86%, FB 73%.
  - This is the agent's default style. It does not change with places or distance (all |r| ≤ .24, ns).
- **Edit-order locality** = mean directory distance between consecutive newly edited files ÷ mean pairwise distance (<1 means one area at a time). It is below 1 in all benchmarks (median .73–.82).
  - It falls further with places: FB −.49, SWE-Pro −.44, DS −.23. None of these is significant after BH.
  - Controlling activity: FB −.58 (CI excludes 0), DS −.49 (p<.10).
  - So on scattered tasks the agent works through the tree more area by area, not in a zig-zag. This is a consistent direction but statistically weak.
- **Read order vs edit order:** the concordance of first-read order and first-edit order is about 0.6–0.8 and unrelated to places in DS and FB. The edit order is not simply the order in which files were discovered.

**4. Search style is stable. Scatter changes how much the agent searches (prior result), not how it searches.**
- **Pattern types.** About half to three quarters of searches are alternations or regexes (`a\|b\|c`). About 20% are exact identifiers and under 10% are concept words.
  - None of these shares moves with places in any benchmark (all q > .10).
- **Search scope.** Most searches are single-file greps used as in-file navigation: 47–70% of searches.
  - Repo-wide searches are rare (0–13%).
  - With distance, DS shifts away from single-file greps (−.45, q<.05). SWE-Pro shifts toward directory-scoped searches (+.36, q<.10; +.36 also for reference places).
  - Interpretation: far-apart changes are searched with directory-scoped queries rather than inside one file. This shows up in 2 benchmarks, through different measures.
- **Search→read conversion** (a search hit is read in the next 3 calls) drops with places in all three: SWE-Pro −.39 (q<.10), DS −.17, FB −.08. In tertiles: .84→.67 (SWE-Pro) and .62→.40 (DS).
  - On scattered tasks more searches are confirm/enumerate searches whose hits are not opened.
- Refinement rate, repeats and the share of search terms taken from the prompt are null everywhere.

**5. Reading: sublinear in places and more focused on the files that will change.**
- Files read per place fall steeply with places in all three. Controlling activity: −.58, −.64, −.66, all CIs exclude 0.
  - The agent does not read proportionally more per extra place. This is partly mechanical, because places is the denominator.
- The share of read files that end up changed *rises* with places, controlling activity: FB +.39 (p<.10), SWE-Pro +.42, DS +.33 (both CIs exclude 0).
  - On scattered tasks reading is more targeted at the edit sites. On localized tasks it covers more context: tests and neighbours.
  - The test-file share of reads falls in SWE-Pro (−.29, controlling activity).
- **Distance (not places)** goes with reading more unchanged production files (DS +.33, FB +.49, SWE-Pro +.18; ns after BH).
  - Beyond places this holds in all three: dist|+units +.31, +.48, +.19; DS and FB p<.05.
  - Far-apart changes make the agent read more of the code *between* the sites. This is the clearest distance-specific reading effect.
- Partial reads (sed -n ranges) are the norm (~85%). Neither partial reads nor re-reads depend on places.

**6. Planning is absent, so nothing can be said about plan quality.**
- There is no TodoWrite call in any of the 132 runs, and no list-style plan in assistant text before the first edit.
- Changed files are named in pre-edit text in only 17 runs.
- Plan precision and recall are therefore degenerate. The run-level "planning" signal is just more pre-edit narration on scattered tasks: r +.26 to +.46, ns.

**7. Verification: more of it, but it covers a smaller share of what changed.**

In plain terms: after editing, the agent checks its work by running a test, importing a changed module or running a small script. Each check usually aims at one file. When a change is spread over many files, the agent does somewhat more checks, but not enough to keep up, so more of the changed files are never checked directly.

- The number of verification actions rises with places: SWE-Pro +.37, DS +.37 (q<.10), FB +.43 (ns). This does not survive the activity control.
- **Coverage** = the share of changed production files that some targeted test run, probe import or program run points at. It falls with places:
  - SWE-Pro −.49 (q<.05), FB −.41, DS −.05;
  - controlling activity: SWE-Pro −.38 (CI excludes 0);
  - SWE-Pro tertiles: .98 → .72.
- With distance, SWE-Pro coverage falls −.67 (q<.05), and −.54 beyond places.
- FB "verified modules per changed module" falls −.70 (q<.05).
- So verification grows less than the change does. Scattered and far-apart changes are left partly unverified by targeted checks. This holds clearly in SWE-Pro and FB, and not in DS. In DS the agent runs the whole suite or package more often: only 81–84% of test runs are targeted there, vs 92–100% elsewhere.
- **Self-review** (`git diff`/`status`) rises with places: SWE-Pro +.45 (q<.05), DS +.38 (q<.10). It does not survive the activity control.
- **Timing in DS, where distance matters:** larger distance goes with:
  - earlier first verification: −.44 (q<.05);
  - more interleaved verification between edits: +.36 (q<.05);
  - more edit→verify cycles: +.49 (q<.05).
  - Beyond places these keep r ≈ .3–.4, p<.05.
  - So DS far-apart changes are built incrementally and checked as they go. This does not replicate in FB or SWE-Pro (SWE-Pro rarely interleaves at all: 19–40% of runs).
- **Writing new tests** rises with places only in DS, controlling activity: +.50, CI excludes 0. FB agents almost never write tests (0–14%).

## What replicates (same sign, significant or CI excluding 0 in at least 2 benchmarks)
- Fewer edit actions and passes per file as places grow. This holds in all 3 with the activity control.
- Reading concentrates on to-be-changed files and grows sublinearly in places. All 3, activity control.
- More exploration episodes after the first edit and shorter edit runs. DS and SWE-Pro at q<.05/.10, FB same sign. Mostly explained by overall activity.
- Verification coverage of the changed files falls with places or distance: SWE-Pro and FB. DS null.
- More `git diff` self-review: SWE-Pro and DS. Explained by activity.
- Distance → more unchanged code read: DS and FB beyond places, SWE-Pro same sign.

## What does not replicate, and nulls
- Bottom-up edit order (strong default of 73–94%; FB and DS only) and read→edit order concordance do not vary with scatter.
- Search pattern types, refinement and prompt-term use are null everywhere.
- Partial reads and re-reads are null, as is test targeting.
- The early, interleaved verification on far-apart changes appears only in DS.
- FB's large effects on passes and modules (r ≈ −.65 to −.70) rest on 21 tasks from 6 repositories.

## Surprises
- Scattered tasks get *relatively less* up-front exploration in DS (share before the first edit falls). The agent explores in episodes between edits instead.
- Searches are mostly single-file greps and alternation regexes, not repo-wide symbol hunts. Repo-wide searches are at most 13%.
- Search→read conversion drops on scattered tasks. More searching there is enumeration, not discovery.
- The reference solution's places (g_units) mostly mirror the agent-side results in DS and SWE-Pro:
  - edit fragmentation, exploration episodes and cycles in DS at q<.05;
  - directory-scoped search in SWE-Pro, q<.10.
  - So these are task properties, not just a result of the agent choosing a scattered diff.

## Caveats
- **Heuristic parsing.**
  - Segment classification is by leading command.
  - Heredoc edit targets are the code-file paths quoted in the body, so a script that reads one file and writes another tags both.
  - Program runs hidden behind shell functions are missed.
  - "Coverage" maps test paths, package args and python imports to changed files by directory or stem. It is approximate and undercounts whole-suite runs, which are reported separately.
  - `actions.jsonl` holds the parsed sequence for audit.
- **Positions and shares.** Many measures are shares, with mechanical links to counts:
  - longest-run share has a smaller ceiling when there are more edits;
  - files read per place has places as its denominator;
  - edits per file are affected by multi-file heredoc batching.
  - The activity-controlled robustness rows (`units|+acts`) are the guard against "more of everything". Results that vanish there are stated as such.
- **Import graphs** exist only for FB (python) and DS (python/go/ts/js, not rust). There is no bottom-up measure for SWE-Pro.
  - Python package `__init__` imports make transitive reachability cyclic, so only direct edges are used.
  - Go files of the same package have no direction.
- **Tertiles.** The FB tertile "at matched lines" is imperfect (median lines 428 vs 777). DS is well matched (594 vs 567). SWE-Pro's low tertile is almost entirely single-place runs.
- Everything is observational and uses round 0 only.

## Files (all in this folder)
- `process_runs.csv`: 132 rows, about 110 process measures plus the location columns used.
- `process_runs_raw.csv`: the same without the merged location columns.
- `actions.jsonl`: per-run parsed action sequence.
- `graph_dir.json`: directed import edges among the changed files.
- `stats_main.csv`, `stats_robust.csv`, `tertiles.csv`, `tables.md`: statistics and tables.
- Scripts:
  - `graph_dir.py`: directed import graph. Reuses `../ana_dist/build_locdist.py` loaders: git cat-file for FB, `docker run --rm --network none` for DS.
  - `build_proc.py`: action parser and measures.
  - `stats_proc.py`: statistics.
  - `audit.py`: inspection helper.
  - `run.sh`: WSL wrapper.
