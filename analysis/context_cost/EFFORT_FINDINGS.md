# What the thinking and edit dollars are spent on, and what drives them

Run `effort_drivers.py` (after `build_context_cost.py`, which now also writes `turns.csv`) to rebuild these tables; they are all in `effort_tables.txt`. The benchmarks have one run per task (132 in all) and HotCRP one rebuild per design. The results are associations in these runs, not causes.

**Words used:**
- **Turn:** one model request. It can think, write text, and make one or more tool calls.
- **What a turn followed:** the kind of tool results it had just received. These are grouped as *find* (search or list files), *read*, *run* (run tests or code), *edit*, or the start of the run.
- **What a turn did:** the kind of call it made.
- **Rework edit:** an edit made right after running tests or code.
- **Location measures:** these come from the reference change in the navigation analysis.
  - The number of folders it touches.
  - The number of existing files it needs.
  - The import hops from the first edited file to each needed file.
  - The folder distance between them.

## Thinking: what it is about

1. **Most thinking comes right after reading or searching code, not after test results.** Turns that follow a search, a file listing or a read hold most of the thinking tokens:

   | Group | Share of thinking after finding or reading code | Share after running tests or code |
   |---|---|---|
   | DeepSWE | 68% | 10% |
   | FeatureBench | 75% | 12% |
   | SWE-bench Pro | 68% | 6% |
   | HotCRP build | 75% | 9% |

   The longest thinking is right after reading a file: about 860 tokens per turn in DeepSWE and FeatureBench. After a test or code run it is about 150–180 tokens.

2. **Most thinking happens just before another search, not before an edit.** The turn's own call is a search or a file listing for 57–63% of thinking in FeatureBench and DeepSWE, and 55% in HotCRP. Only 16–18% of thinking comes just before an edit, but 25–32% in SWE-bench Pro and HotCRP.

3. **Thinking is bunched into a few turns.** The top 10% of turns hold 65–78% of all thinking tokens. A third to a half of turns have no thinking at all.

4. **FeatureBench thinks mostly after it starts editing.** In FeatureBench, 71% of thinking comes after the first edit. In DeepSWE, 57% comes before it. In SWE-bench Pro and HotCRP the two are about even.

## Edits: what they are

5. **Little of the edit spending is fixing after a failed run.** Edits made right after running tests or code are 7–10% of edit output in the benchmarks and 2% in HotCRP. The median run has 0–13% of its edit turns of this kind. The edit dollars come from writing the change itself: edit cost grows with the size of the reference change (rank correlation 0.73).

6. **Runs edit each file only about once or twice.** The median number of edits per file is 1.0–1.5. A median DeepSWE run edits 11 files in 10 edit turns, and a median FeatureBench run edits 14 files in 9. There is no sign of the agent editing the same file over and over.

## Does the location of the change matter?

7. **The size of the change matters most.** Within each benchmark, total cost rank-correlates 0.63 with the reference change's lines. Edit dollars correlate 0.73 and thinking dollars 0.57. Each doubling of the change's lines goes with about 30% more cost.

8. **At the same size, a more spread-out change costs more, mostly in finding code.** Models hold the benchmark and the change size fixed and add one location measure at a time. Each row below is the change in cost for one standard deviation more of that measure:

   | One SD more of | Total cost | Finding code | Edits | Thinking |
   |---|---|---|---|---|
   | Needed files | +34% | +54% | +24% | +31% |
   | Folders touched | +23% | +41% | +18% | +19% (p = 0.06) |
   | Folder distance (max) | +21% | +35% | +15% | +13% |
   | Import hops (mean) | +13% | +22% | +9% | n.s. |

   - Import hops matter least, and do nothing for thinking. That is consistent with the earlier finding that the agent finds files by grep and rarely follows imports.
   - The location measures overlap with each other, and this is many tests, so read single p values with care.

9. **"Localized" alone shows little once size is held fixed.** Whether the change sits in one folder makes no clear difference to total cost after size is held fixed (p = 0.21). It does cut finding-code dollars by 13%. Without holding size fixed, the gap is large in FeatureBench: median $0.91 for localized tasks against $2.49. But the localized FeatureBench changes are also smaller.

## HotCRP: does modularity change the effort?

10. **The same steps cost more in the modular designs, and thinking rises most.** These are paired comparisons on the same 101 build steps. The single-file default design is the baseline:

    | Design | Total cost | Thinking | Edits | Finding code |
    |---|---|---|---|---|
    | Modular | +33% | +41% | +39% | +25% |
    | Information hiding | +33% | +39% | +33% | +28% |
    | Modular + reuse | +19% | +42% | +26% | +12% |

    All differences have p < 0.001. A modular step changes 3–4 files where default changes 1, so there are more files to find, edit and reason about. In the 10 extension steps per design, most differences are not significant. Information hiding's edits cost +31% in total (median step +24%, p = 0.02).

11. **Within a design, a bigger codebase raises finding costs, not edit costs.** As the build goes on and the codebase grows, a step's finding-code dollars rise with the number of code files (rank correlation 0.49). Edit dollars do not (0.05). Edit and thinking dollars instead rise with the number of files the step changes and needs (0.41–0.42). Import hops matter little here as well (about 0.2).

**In short:** Thinking is spent mostly while working out the code, between searches and reads. Edit dollars mostly pay for writing the change, not for rework. Both grow with the size of the change. A change spread over more files and folders costs more on top of its size, mostly in finding code. Splitting HotCRP into modules made the same work cost 19–33% more.
