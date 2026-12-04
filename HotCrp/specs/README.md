# Specifications for the 10 pilot features (frozen 2026-12-04)

These files are what the rebuilding agent sees: `SHARED.md` plus the spec of the feature being added (never the earlier ones). Tests are in `../tests/`.

## How they were written

- **`SHARED.md` and `F00.md`:** written by hand. They fix the format, the answer and error rules, the roles, and the fixture and server contract.
- **`F01`–`F17`:** written by three LLM specification agents (Claude subagents). Each agent got:
  - HotCRP's **public** API description (`devel/openapi.json`) and API documentation (`devel/apidoc/*.md`). It got no source code;
  - an evidence pack per feature: every pilot test's set-up, request and the reference's recorded answer;
  - the field registry, listing the response fields and request keys each spec must name;
  - a fixed template: Goal, Interface, Changes to earlier features, Who may use it, Errors, Examples.

  Rule: describe only what is visible from outside; two completely different internal designs must both be able to satisfy the spec. Where the docs and the reference disagree, the reference wins.
- **Check against the reference:** every claim an agent had to *fill in*, rather than observe, was then checked against the running reference (33 probes). Wrong claims were corrected:
  - self-assignment is on by default;
  - any user may look up PC members; only chairs can match non-PC users;
  - non-PC users get 200 with `ok: false` on tags;
  - `paper.tags` is omitted when empty;
  - `/alltags` lists your own private tags;
  - declaring conflicts replaces the earlier list.

  Missing error answers were added:
  - a chair disabling their own account: 400;
  - editing after submissions close: 200, `ok: false`, `status:submitted`;
  - an empty comment: 400;
  - a comment by a conflicted PC member: 400.
- **Display text:** the conflict suggestions' HTML tooltip is display text. It is no longer specified or compared; only `uid`, `email` and `type` are.

## Checks (both must pass before freezing)

| Check | Script | Result |
|---|---|---|
| **Leak** | `check_leak.py`: 7,560 code-shaped internal names (classes, functions, PHP files, tables, columns) harvested from HotCRP's source, minus every name in the public API description and docs. Also forbids the words HotCRP and PHP | **0 hits** in 11 files (`leak_report.txt`) |
| **Coverage** | `check_coverage.py`: for each feature k, every field a test of k compares, every request key it sends, every error `field` in a recorded error answer, and every operation it calls must appear in `SHARED.md` + specs F00..k | **214 of 214 items covered** (`coverage_report.txt`) |

## Frozen

`../FROZEN.json` holds the SHA-256 of:
- every spec;
- the tests, recorded answers, registry and runner;
- the users fixture.

All three design conditions must use exactly these files. Check with `python3 HotCrp/freeze.py --verify`.
