---
description: Retry the last task with the scope instruction (fix what the feature needs in any file, run it end to end, build and static-check, keep existing names)
argument-hint: [what went wrong, optional]
---
The previous attempt did not succeed. $ARGUMENTS

The description names the behaviour, not every place that has to change. Anything this behaviour needs in order to work, in any file, is part of the task, even if the description does not mention it or it was already broken before you started. Before you finish: (1) call each function or class the description mentions, end to end, on a small realistic example that you write and run; passing the existing tests of the files you edited is not evidence, because the feature may have no tests of its own; (2) build the whole project and run a static check over it (its compiler, type checker or linter) and resolve every error on the code paths this feature uses; (3) keep existing imports, module-level names and public behaviour in place: add what is missing rather than moving or removing what is there. Do not stop while any of these checks fail.
