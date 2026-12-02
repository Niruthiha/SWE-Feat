# Was the answer hidden behind an interface? (2026-12-01)

The question links information hiding (RQ3) to the failures (RQ2). In the failures where the expected behaviour was already in the repository, did it sit inside a dependency the agent never opened? If so, trusting interfaces cost the agent that failure.

## Method

- **Cases.** The 9 runs where the adjudicated code says the repository already encoded the expected behaviour (`convention = yes` in `final_codes.csv`). Blind coder A found 4 such runs and blind coder B found 6; both sets are subsets of these 9.
- **Where the answer sat.** Its location comes from the adjudicated evidence.
- **How it relates to the agent's change.** Checked against the edited files and the dependency classification in `../interfaces/` (import graph at the base commit; whether the agent touched the file, and how).
- **IPython import.** For the IPython case the import was verified at the base commit. `IPython/core/magics/__init__.py`, which the agent edited, contains `from .osm import OSMagics`.

## Result

| Where the expected behaviour sat | Runs | Seen by the agent? |
|---|---|---|
| In a file the agent itself edited | 4: sphinx command_line (`sphinx/cmd/make_mode.py`), sphinx build_gettext (`sphinx/util/nodes.py`, plus a test-root data file), seaborn line (`seaborn/_marks/line.py`), bandit cache (`bandit/formatters/*.py`) | 3 seen, 1 not seen (gettext) |
| Elsewhere, and the agent had seen it | 3: csstree (the `mdn-data` package's property data), boa (engine module), scc (an existing test) | seen |
| Documentation it never opened | 1: oxvg (`packages/correctness/README.md`) | not seen |
| **Inside a dependency it never opened** | **1: ipython (`IPython/core/magics/osm.py`, imported directly by an edited file)** | not seen |

## Reading

- The cost of trusting interfaces is small: 1 of 17 failed first attempts. It was 0 in both blind coders' sets, since neither coded the IPython run as "answer in the repository".
- When the answer was in the repository, it was usually in code the agent had already opened, often a file it was editing. The agent saw it and chose otherwise, or did not connect it to the failing behaviour.
- So information hiding rarely fails in the sense that the needed knowledge was hidden behind an interface. The failures come from specification gaps and from evidence the agent saw but did not act on.
- Caveat: with 17 failures these are counts. Where the evidence sits comes from one adjudicated location per run.
