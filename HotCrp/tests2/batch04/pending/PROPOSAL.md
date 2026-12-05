# Batch 4 pending tests: two proposed runner2 rules

These tests are in `pending/tests.json`. They are not part of `batch04/tests.json`, because runner2 (machinery v5) cannot link them. runner2 was **not** changed. The tests were recorded with a scratch copy of runner2 kept outside the repository that adds the two rules below; the results are in `pending/results.csv` and `pending/expected/`.

## 1. Chair-only tags (`~~name`, N031): credit a tag-name form

**Problem.** A chair-only tag is an ordinary tag whose name starts with `~~`. It is sent in the same fields as any tag (`add_tags`, `tags`, `#~~name` in `q`). None of these carries anything that belongs to N031:
- the fields `add_tags`, `tags` and `remove_tags` belong to F08;
- `#` in a search belongs to F08;
- N031's only request key, `tag_readonly`, has nothing to do with `~~` tags.

So every `~~` test is credited to F08 and is "not linked" to N031.

**Proposed rule.** A new fragment key `tagprefixes` (N031 registers `["~~"]`). A step is credited to the feature that registered a prefix when a tag it sends starts with that prefix. Tags are read from:
- the form or query fields `tags`, `add_tags`, `remove_tags`, `tag`, `tagassignment`;
- the same keys in a JSON body or in the rows of a JSON array (`/assign`);
- `#…`, `tag:…` and `order:…` terms of `q`.

A leading `-` (removal) is ignored. The rule works like the existing `keywords`: when the check itself carries the prefix, the link mode is `direct`; when only a set-up step does, the paired check applies.

**Pending tests (5):** N031-01P … N031-05P (a PC member does not see a `~~` tag; every chair sees it; a PC member cannot add one; `#~~name` search; `/alltags`). Each "cannot see" test has a chair control.

## 2. Non-empty vote reports (N039): a substring assertion

**Problem.** `GET /{p}/votereport` returns `vote_report`, an HTML fragment. HTML is never compared. The empty case (`""`) is recorded in batch 4, but the main behaviour (the report names the voters and, for allotment votes, their counts) cannot be checked:
- a recorded test would compare HTML;
- an invariant test needs one assertion that cannot pass on an empty answer (`eq`, `len_eq`, `len_ge`, `contains`, `sum_eq`), and all of these apply to lists or exact values, not to substrings of a string.

**Proposed rule.** A new assertion op `str_contains`: the field is a string and contains the given text. It counts as an assertion that cannot pass on an empty answer.

**Pending tests (2, invariant):**
- N039-01P: the approval report names both approvers (`Deborah Estrin`, `George Varghese`);
- N039-02P: the allotment report names a voter and contains each voter's count (`(3)`, `(2)`).

The asserted texts are the voters' names as given in the users fixture and the vote counts, not message wording.
