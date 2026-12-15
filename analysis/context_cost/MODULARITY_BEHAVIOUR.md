# Why the same HotCRP steps cost more in the modular designs: what the agent does differently

**What was compared:**
- **The designs.** The agent rebuilt HotCRP four times, once per design:
  - **default:** the code ends up in one file;
  - **modular:** split into modules;
  - **information hiding:** modules that hide their internals;
  - **modular + reuse:** modular, and told to reuse existing code.
- **The pairing.** Each rebuild went through the same 101 build steps, so each step can be compared across designs. Figures are medians per step unless marked as totals. p values are paired Wilcoxon tests against default.
- **The limits.** There is one rebuild per design, and the agent wrote the code it later navigates. The results describe these four rebuilds only.

Numbers are in `modularity_behaviour.csv` (from `modularity_behaviour.py`), `effort_hotcrp_paired.csv` and `effort_hotcrp_steps.csv`.

## The cost gap

| Against default, same 101 steps (totals) | Total cost | Thinking | Edits | Finding code |
|---|---|---|---|---|
| Modular | +33% | +41% | +39% | +25% |
| Information hiding | +33% | +39% | +33% | +28% |
| Modular + reuse | +19% | +42% | +26% | +12% |

## What the agent did differently

**1. Each step is a longer session.**

| Per step (median) | Default | Modular | Information hiding | Modular + reuse |
|---|---|---|---|---|
| Turns | 19 | 24 | 26 | 20 |
| Tool calls | 17 | 23 | 24 | 19 |

The extra cost comes mainly from more turns, not from more expensive turns. Each turn is also slightly more expensive, because the context is larger (point 6).

**2. It reads many small files whole, instead of slices of one big file.**

| Per step (median) | Default | Modular designs |
|---|---|---|
| Whole-file reads | 1 | 3 |
| Partial reads | 4 | 1 |
| Distinct files opened | 2 | 16–21 |
| Files opened before the first edit | 2 | 12–17 |

- In the one-file design, 78% of reads go back to a file already read. That is the same big file, read in different places.
- In the modular designs, 19–32% of reads are re-reads.
- In the modular designs, the agent gathers context by opening many files one by one.

**3. It searches by name more, and by text less.**

| Per step (median) | Default | Modular designs |
|---|---|---|
| Searches for a function or class name | 3 | 6 |
| Searches for other text | 3 | 1 |
| Share of searches that look for a code name | 54% | 73–75% |

- When code is split, the agent locates it by searching for names across files.
- It almost never reaches the files it needs by following an import: at most 0.06 files per step, in any design. This is consistent with the benchmark finding that the agent navigates by grep and rarely follows imports.

**4. Each change touches more files, and some must be created.**

| Per step (median) | Default | Modular designs |
|---|---|---|
| Files changed | 1 | 3–4 |
| New files created | 0 | 1–2 |
| Edit calls | 2 | 3 |
| Existing files the change needed | 0 | 3–4 |

- Edit dollars rise 26–39%.
- Little of this is rework. Edits made right after a test or code run are about 2% of edit output in every design.

**5. It thinks more, mostly by thinking on more turns.**

| Per step (median) | Default | Modular designs |
|---|---|---|
| Thinking tokens | 2,457 | 3,300–3,560 |
| Turns with thinking | 10 | 12–14 |
| Longest single burst of thinking | 1,433 | 1,710–1,800 |

- Thinking per turn rises only a little, from 134 tokens to 143–164.
- Modular + reuse thinks the most per turn (164 tokens). It has fewer turns than the other modular designs but the same total thinking. That is consistent with spending effort deciding what existing code to reuse, but the transcripts were not coded for that.

**6. The context fills faster, so it compacts more often: up to about twice as often.**

| Per step | Default | Modular designs |
|---|---|---|
| Peak context (median) | 58k | 62–64k |
| Compactions (mean) | 0.32 | 0.44–0.61 |

Compaction is triggered at about 67k tokens. After a compaction, the agent re-reads files it had already read, which adds more turns.

**7. It runs the code more**, except with reuse: 5–6 runs per step in modular and information hiding, against 4 in default and 3 in modular + reuse.

## Why modular + reuse is the cheapest modular design

- It has fewer turns (20, close to default's 19) and fewer code runs (3).
- It changes slightly fewer files than modular (3 against 4).
- Its finding-code cost is only 12% above default.
- Its thinking is as high as the other modular designs (+42%). The saving comes from doing less: fewer turns, runs and file changes. It does not come from thinking less.

## Things to keep in mind

- **The modular codebases are bigger.** The agent wrote 24–38% more lines in them: a median of 9,700–10,800 lines at a step, against 7,800 for default. Part of the extra cost may come from there simply being more code, not from how it is split.
- **The gap is there from the start.** It is largest in the first third of the build: +31–48% in total cost, while the codebases are still small. It is +12–35% in the middle third and +20–32% in the last.
- **Correctness barely differs.** Steps passed in 98% of cases for default and 97% for modular and modular + reuse. Information hiding passed 93% (p = 0.03 against default).
- **The extension phase shows the same direction but is not conclusive.** It has only 10 steps per design, and most of its differences are not significant.

## For a reader in a hurry

- Splitting the code turned "read slices of one file" into "find and open many files". The agent searched for code by name, and almost never followed imports.
- Each change touched more files, so there were more turns and more thinking. The context also filled faster, causing more compactions and re-reads.
- The result was 19–33% more cost for the same work, at essentially the same pass rate.
