# Codebook v2: why a first attempt failed

This revision replaces the codes that were unreliable in v1: agent lens (κ 0.45), scattered concept (0.41), convention (0.47), coupling (0.21), and sibling/extension point (~0). The primary codes (S1/S2/L1/L2/B/R/E/T) keep their v1 meanings. Section 6 adds a tie-break rule for S1 vs S2.

## 0. General rules

- **Failure point.** This is the behaviour that one failing hidden test checks. If several tests fail for different reasons, code the one that persisted longest. If they persisted equally long, code the f2p test.
- **Unit of evidence.** Use transcript text and the tool outputs printed in the transcript. Something the agent "may have read" counts as nothing. If it does not appear in the transcript output, it was not seen.
- **Round.** The lens and the "seen" status are coded on **r00**, the round that failed. Later rounds go in a separate `lens_later_rounds` field and never change the r00 code.
- **Cite.** Every positive code names a file and symbol, or quotes a line. A code with no citation reverts to the negative value.

## 1. SIBLING (existing same-kind feature)

**Definition.** A sibling is a feature that existed in the repo before the task and implements *the same kind of behaviour* for a different operation, subclass, job, transport, or command. Name it as `file::symbol`. A sibling is not the very code being changed (that is CONVENTION) and not code the agent wrote.

**Three fields:**
- `sibling`: the name, or `none`.
- `followed`:
  - `yes`: the agent's change mirrors the sibling's structure at the failure point.
  - `partial`: it mirrors the sibling's structure, but not at the failure point.
  - `no`: it does neither.
- `would_have_prevented`: `yes` only if mirroring the sibling at the failure point *mechanically* yields what the test asserts. Check this against the gold where possible. Otherwise answer `no` or `uncertain`.

**Decision rules:**
1. Search order: (a) the same file, (b) the same directory, (c) the same base class or interface. Stop at the first match.
2. If the candidate shares only a library call and not the behaviour, the answer is `none`.
3. A sibling that implements the opposite of what the test expects is `none`, and the case gets a note.



## 2. CONVENTION / ANSWER-IN-REPO

**Definition.** The *specific* expected behaviour for the tested case is already encoded in pre-existing repo code, data, docs, or tests that the agent could read. Cite the file. Being "encoded" means one of four things:
- (a) the value itself is present (a data file);
- (b) existing code for the same operation produces it;
- (c) a docstring or README states it;
- (d) an existing test asserts it.

Analogies to *other* operations do not count here; they go under SIBLING.

**Split:**
- `seen`: the encoding text (the value, line, or docstring) appears in an r00 tool output or agent message. A file name in a listing is not enough.
- `not seen`: the encoding exists but never appears in r00 output.

**Decision rules:**
2. If the only encoding is in the prompt, code `no`. That case belongs in the primary S code.
3. Code a hidden or masked test file as `no`. Code a visible test root or fixture as `yes`.



## 3. SCATTERED CONCEPT

**Definition.** The behaviour the failing test exercises must be realised separately in at least 2 *pre-existing* peer units (files, classes, jobs, versions, or transports) because the repo has no single shared point for it. Concept copies that the agent itself creates do not count.

**Values:**
- `yes (causal)`: the failure happens at a peer the agent did not handle correctly.
- `yes (not causal)`: peers exist and all were handled.
- `no`.



## 4. COUPLING at the failure point

Pick the **one** mechanism through which the code the agent wrote and the behaviour the test observes are connected. Apply the first rule that matches, in order:

1. **inheritance/override.** The behaviour is selected by class hierarchy: a default inherited from a base, or a missing or extra subclass override. The test passes once a method is added to or removed from a particular class.
2. **protocol/async-ordering.** Correctness depends on *when* things happen: job or microtask order, resource lifecycle (open or close), signal or abort lifecycle, or callback order.
3. **registration/dispatch.** The behaviour is reached by *name lookup*: registries, entry points, plugin tables, module attributes looked up at call time (including monkeypatch seams), or test ids looked up by name.
4. **configuration.** The behaviour depends on files, flags, or environment that the user supplies, such as whether a file is present.
5. **data-contract.** The value or format of data crossing a boundary between two components, where the agent wrote at most one of them, is wrong.
6. **none.** The logic is local to code the agent wrote, or the failure is a plain missing function.

## 5. AGENT LENS (coded on r00)

- **n (not considered).** Nothing in the r00 trace shows the agent considering the failing behaviour or input class. The default when no quote qualifies for d or m.
- **d (considered, chose otherwise).** Quote a sentence from r00 in which the agent names the failing input class or the tested alternative, and then picks a different behaviour.
- **m (misread the prompt).** Quote the *prompt* sentence, and quote the agent's paraphrase or code comment showing a different meaning that it then acted on. The agent must not have named the alternative reading; if it did, the code is d.

**Precedence:** d > m > n. Only the r00 text counts. An agent's later admission ("I only tested X on its own") can support n, but it cannot create d.

## 6. S1 vs S2 tie-break (primary)


## ADDENDUM (2026-12-01): rules that were accidentally missing from this copy

Section 1, decision rule 2 (restored): If the candidate shares only a library call and not the behaviour, the answer is `none`; the post-processing has to match too.

Section 2, decision rule 1 (restored): If the repo encodes the *opposite* of the test, code `no` and add a note.

Section 6. S1 vs S2 tie-break (primary), restored:
- **S-1a.** If the tested behaviour follows from the prompt's stated rules applied *without any special case*, code S1.
- **S-1b.** If a pre-existing implementation of the *same operation* produces the tested behaviour and appears in r00 output, code S1.
- **S-2a.** If the prompt is silent, and the repo is also silent or contradicts the test, code S2.
- **S-2b.** If the visible signals conflict and the prompt sides *against* the test, code S2 and add R or T as secondary where it applies.
