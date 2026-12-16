# What the agent does end to end

Built by `workflow_patterns.py` from `turns.csv` (main thread only; 132 benchmark runs and 444 HotCRP steps). Each turn gets one class for what it did: **explore** (search, list or read files), **edit**, **run** (tests or code) or **text** (a message with no tool call). Search and read are merged because one shell command often does both. A second agent checked the first draft against the raw transcripts. Its corrections are included, and the claims it refuted were dropped.

## The common path

1. **Orient.**
   - Benchmark runs usually start with a search: 58–93% of runs, depending on the benchmark.
   - HotCRP steps start with one command that lists the folder and reads files such as the requirements.
   - In FeatureBench, 29% of runs start by running the tests (52% run something before the first edit). This is consistent with checking the starting state first.
   - The first edit comes after a median of 3–7 turns, which is 19–36% of the run.
2. **Explore loop.**
   - After exploring, the next turn explores again 53–75% of the time and edits 11–43% of the time.
   - The highest edit rate is SWE-bench Pro, whose runs are short (median 9 turns).
3. **Edit.**
   - Edits come in bursts: an edit is followed by another edit 33–53% of the time.
   - Otherwise the agent goes back to exploring (18–44%) or runs something (9–28%).
   - Many edit commands also run a check in the same command, so the 9–28% understates checking. This applies to 52–62% of benchmark edit commands but only 12% in HotCRP; these figures come from the second agent's check of the raw commands and are not in `turns.csv`.
   - After the first edit, 59–98% of runs go back to exploring at some point.
4. **Run and read the output.**
   - A run is followed by another run 36–58% of the time, then by exploring (17–28%) or an edit (3–19%).
   - `turns.csv` cannot tell a passing test from a failing one. Its error flag is only a non-zero exit code, and piping output through `tail` or `grep` hides that code: 95 of 100 pytest outputs that showed failures had no error flag.
5. **End.** Every run ends with a text message. Turns that follow a text message end the run 62–99% of the time.

## Where runs split

- **Iterative vs single pass:**
  - FeatureBench and DeepSWE: median 2 edit → run → edit cycles, and only 6–14% of runs have none.
  - SWE-bench Pro: 56% of runs have no cycle.
  - HotCRP: 73–76% of steps have no cycle.
- **How the work is checked:**
  - The benchmark runs use the repository's own tests.
  - HotCRP has no test suite. Its "run" calls are curl requests (37%), starting or stopping the server (16%), inline Python (12%) and syntax checks (4%).
- **Reviewing the diff at the end:** DeepSWE runs `git diff` in 60% of runs, FeatureBench in 29%, SWE-bench Pro in 5% and HotCRP in none.
- **Compaction (HotCRP only):**
  - It happens in 40% of build steps and 33% of extension steps.
  - Afterwards, 76% of build steps and all extension steps that compacted re-read a file they had already read.
  - 84% of reads after a compaction are re-reads.

## Not supported, so left out

- **Failed runs are longer.** In the pooled data they are, but the 17 failures are 13 DeepSWE and 4 FeatureBench runs. Within DeepSWE, failed and passed runs have the same length (28 vs 29 turns). In FeatureBench, failed runs are shorter.
- **Runs often end on an unchecked edit.** In SWE-bench Pro the final edit command itself runs the tests. Only about 20% of DeepSWE runs (10 of 50) have no run after the last edit.
- **Subagents.** There are only 3 runs with subagents, so they are not drawn.

## Files

`workflow_patterns.py` writes:
- `workflow_transitions.csv` (detailed classes);
- `workflow_transitions_merged.csv` (the diagram's numbers);
- `workflow_runs.csv` (one row per run);
- `workflow_summary.csv`;
- `workflow_tables.txt`.
