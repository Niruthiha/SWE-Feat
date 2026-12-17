# Are the modular designs dearer because their modules are shallow?

**Short answer: no.** The data are not consistent with module depth explaining the cost gap. What tracks cost is how many existing files a step has to change.

## What "deep" and "shallow" mean here

- **Visible information** (Baldwin and Clark, *Design Rules*, ch. 3) is what other parts of the code must know to use a module: its interface. Changing it means changing everything that "sees" it.
- **Hidden information** is everything inside a module that nothing else depends on.
- A **deep module** (Ousterhout, *A Philosophy of Software Design*, ch. 4) hides a lot behind a small interface. A **shallow module** exposes almost as much as it contains.

## How it was measured

`measure_depth.py` reads the agent's code after every step of every design. For each Python file it counts:

| Measure | What it is |
|---|---|
| **Visible names** | Names in the file that some *other* file actually uses: imported functions, classes and constants, `module.name` uses, classes reached through the shared `services`/`store`/`router` objects, and methods that a file depending on this one calls. |
| **Depth** | Code lines ÷ visible names. Higher means deeper. A file that nothing else uses has no interface and is left out of depth medians. |
| **Reach** | How many other files depend on this one, directly or through a chain. This is how far a change to its interface could spread. |
| **Pass-through functions** | Functions whose whole body just calls another function with the same arguments. Ousterhout's main sign of a shallow module. |

Then, for each build step, it takes the **pre-existing files the step changed** (from `navigation_full/needed_found.csv`) as they were *before* the step. It compares their depth, visible names and reach with what the step cost (`analysis/context_cost/effort_hotcrp_steps.csv`).

I checked one file by hand: `paper_status.py` in modular + reuse. The script found exactly the 11 names other files use, and flagged its one pass-through function (`revive`).

## Finding 1: the deepest design is not the cheapest

At the end of the build (step 100):

| Design | Cost vs default (same 101 steps) | Files | Code lines | Lines per visible name | Median file depth | Median depth of files steps changed | Pass-through functions |
|---|---|---|---|---|---|---|---|
| Default (one file) | — | 1 | 13,789 | — | — | — | 1 of 725 |
| Modular | +33% | 218 | 17,101 | 17.2 | 12.6 | 14.6 | 22 of 1,820 |
| Information hiding | +33% | 110 | 15,704 | **25.9** | **20.2** | **31.1** | 11 of 1,528 |
| Modular + reuse | **+19%** | 198 | 15,202 | 19.4 | 14.5 | 15.5 | **43 of 1,852** |

- **Information hiding produced clearly deeper modules.** It has half as many files as modular, and the files steps changed were about twice as deep (31 against 15 lines per visible name). Yet it cost exactly as much as modular: +33%.
- **Modular + reuse is barely deeper than modular**: 19.4 against 17.2 lines per visible name. It also has the *most* pass-through functions. Yet it was the cheapest modular design.
- So, across the designs, depth and cost do not line up.

## Finding 2: within a design, depth does not predict a step's cost

Inside each design, I compared steps with each other while holding the size of the codebase fixed. The numbers are partial rank correlations: 0 means no link, and +1 or −1 means a perfect link.

| Measure of the files a step changed | Modular | Information hiding | Modular + reuse |
|---|---|---|---|
| Depth (median) vs total cost | +0.05 (p = 0.63) | +0.05 (p = 0.62) | −0.04 (p = 0.72) |
| Number of visible names vs total cost | +0.28 (p = 0.008) | +0.42 (p < 0.001) | +0.37 (p < 0.001) |
| **Number of files changed vs total cost** | **+0.56** (p < 0.001) | **+0.45** (p < 0.001) | **+0.58** (p < 0.001) |

- **Depth shows no link to cost** in any design, for any part of the bill: finding code, editing, thinking or turns.
- **The number of visible names is linked**, but mostly because more files bring more names. Hold the number of files changed fixed too, and the link mostly disappears: −0.08, +0.22 and −0.12 for total cost. Only information hiding keeps a weak link (p = 0.035).
- **Reach behaves the same way.** It is weakly linked at first, and nothing is left once the file count is held fixed.

The full tables, including finding, edit and thinking dollars and turns, are in `depth_tables.txt`.

## What this means for modular vs modular + reuse

Modular + reuse's lower cost is not consistent with deeper modules. It is consistent with **changing fewer files per step** (3 against 4), and with that pulling in fewer turns, fewer code runs and less finding code. The number of files a step has to touch is the strongest single link to cost in every modular design.

## Limits

- **One rebuild per design**, and the agent wrote the code it later works in. These results describe these four rebuilds only.
- **The default design can't be measured this way.** With almost all its code in one file, there is no other file to hide anything from. It has only 6 classes, too few to compare at class level.
- **Static analysis only.** Uses through `getattr` or dispatch tables keyed by strings are missed. A method name called on an unrelated object in a depending file counts as visible, so depth is, if anything, slightly understated.
- **The extension phase is measured** (`*_plain/depth.csv`) **but not analysed**: it has only 10 steps per design.

## Files

| File | What it holds |
|---|---|
| `../measure_depth.py` | The measure. Run `python3 measure_depth.py v2/<design> ...`, then `python3 measure_depth.py --steps` (WSL, from `HotCrp/runs`; standard library only). |
| `<design>/depth.csv` | One row per step: codebase-wide depth summaries. |
| `<design>/depth_files.csv` | One row per file per step: lines, visible names, depth, reach, pass-through functions. |
| `<design>/depth_classes.csv` | One row per class per step. |
| `depth_steps.csv` | One row per step: depth, visible names and reach of the files it changed, with its cost. |
| `depth_tables.txt` | The correlation tables and the design summary. |
