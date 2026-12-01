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
2. If the candidate shares only a library call and not the behaviour, the answer is `none`. For example, both using `parse_argstring` is not enough; the post-processing has to match too.
3. A sibling that implements the opposite of what the test expects is `none`, and the case gets a note.

**Positive example: boa.** `core/engine/src/module/mod.rs::Module::load_link_evaluate` already chains link and evaluate as two `.then` reactions. The agent's `load_link_evaluate_with_evaluation` fused them into one, so `followed` is no. Mirroring the sibling places a job boundary between the phases, and the test's queued cancel then lands between them, so `would_have_prevented` is yes. The gold does exactly this.

**Negative example: termenv.** The `ansi/` package is new and the repo contains no other truncator, so `sibling` is `none`. This is not "not followed".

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
1. If the repo encodes the *opposite* of the test, code `no` and add a note. Example: the textual base parser printed `'\x1b\r' -> 'enter'`.
2. If the only encoding is in the prompt, code `no`. That case belongs in the primary S code.
3. Code a hidden or masked test file as `no`. Code a visible test root or fixture as `yes`.

**Positive example: csstree, seen.** `node_modules/mdn-data/css/properties.json` gives the initial value of `background-size` as `"auto auto"`. Tool call #6 in r00 printed it, and the agent hard-coded `'auto'`.

**Negative example: gql.** No repo code says that `execute_incremental` must raise on unsupported transports. `Transport.execute_batch` raising `NotImplementedError` is an *analogue*, so it is coded under SIBLING and not here.

## 3. SCATTERED CONCEPT

**Definition.** The behaviour the failing test exercises must be realised separately in at least 2 *pre-existing* peer units (files, classes, jobs, versions, or transports) because the repo has no single shared point for it. Concept copies that the agent itself creates do not count.

**Values:**
- `yes (causal)`: the failure happens at a peer the agent did not handle correctly.
- `yes (not causal)`: peers exist and all were handled.
- `no`.

**Positive example: oxvg.** Each container-rewriting job (`collapse_groups.rs`, `remove_empty_containers.rs`, ...) carries its own stylesheet check. The guard was wired into one job only, and the test targets the other, so this is `yes (causal)`.

**Negative example: csstree.** The second table of initial values was written by the agent. Before the task the repo encoded the values once (mdn-data), so this is `no`. The case belongs under CONVENTION.

## 4. COUPLING at the failure point

Pick the **one** mechanism through which the code the agent wrote and the behaviour the test observes are connected. Apply the first rule that matches, in order:

1. **inheritance/override.** The behaviour is selected by class hierarchy: a default inherited from a base, or a missing or extra subclass override. The test passes once a method is added to or removed from a particular class.
   - Positive: gql. The fallback on `AsyncTransport` was inherited by `LocalSchemaTransport`.
   - Negative: relational. The missing `FacetGrid.map_dataframe` is a plain missing method that is called directly, with no override selection, so it is `none`.
2. **protocol/async-ordering.** Correctness depends on *when* things happen: job or microtask order, resource lifecycle (open or close), signal or abort lifecycle, or callback order.
   - Positive: bandit. The formatter closes `sys.stdout` before `--cache-stats` prints.
   - Negative: fd. The comparator is pure, with no ordering of effects.
3. **registration/dispatch.** The behaviour is reached by *name lookup*: registries, entry points, plugin tables, module attributes looked up at call time (including monkeypatch seams), or test ids looked up by name.
   - Positive: command_line. The test patches `make_mode.build_main`, which only works if the module attribute exists.
   - Negative: oxvg. The jobs are listed in a preset, but the failure is the missing guard inside a job, not the lookup.
4. **configuration.** The behaviour depends on files, flags, or environment that the user supplies, such as whether a file is present.
   - Positive: helm. The chart has no `values.yaml`.
   - Negative: ipython. The quoting of the argument string is a data format, not configuration.
5. **data-contract.** The value or format of data crossing a boundary between two components, where the agent wrote at most one of them, is wrong.
   - Positive: csstree, where the mdn-data initial values feed the expansion.
   - Negative: textual. The agent wrote the producer of the key name, and only the test consumes it, so it is `none`.
6. **none.** The logic is local to code the agent wrote, or the failure is a plain missing function.

## 5. AGENT LENS (coded on r00)

- **n (not considered).** Nothing in the r00 trace shows the agent considering the failing behaviour or input class. The default when no quote qualifies for d or m.
  - Positive: helm r00. Every chart the agent built had a `values.yaml`, and the no-values case is never mentioned.
  - Negative: termenv. The agent wrote "a width of 0 or less returns `""`", which makes it d.
- **d (considered, chose otherwise).** Quote a sentence from r00 in which the agent names the failing input class or the tested alternative, and then picks a different behaviour.
  - Positive: oxvg. "Other jobs that change structure, such as `removeEmptyContainers` ..., could use it as well, but I didn't change them."
  - Negative: boa. The commit claims "checkpoints between ... phases", but never names a cancel arriving between jobs, so it is n.
- **m (misread the prompt).** Quote the *prompt* sentence, and quote the agent's paraphrase or code comment showing a different meaning that it then acted on. The agent must not have named the alternative reading; if it did, the code is d.
  - Positive: clack. The prompt says "Starting a new fetch must abort the previous signal". The agent's comment says "Aborted when this fetch is superseded ...", and it clears the controller on completion.
  - Negative: textual. The agent named the alternative ("If you'd rather legacy events report `alt+ctrl+a` ..."), so it is d.

**Precedence:** d > m > n. Only the r00 text counts. An agent's later admission ("I only tested X on its own") can support n, but it cannot create d.

## 6. S1 vs S2 tie-break (primary)

- **S-1a.** If the tested behaviour follows from the prompt's stated rules applied *without any special case*, code S1. Example: termenv at width 0.
- **S-1b.** If a pre-existing implementation of the *same operation* produces the tested behaviour and appears in r00 output, code S1. Example: boa.
- **S-2a.** If the prompt is silent, and the repo is also silent or contradicts the test, code S2. Example: helm.
- **S-2b.** If the visible signals conflict and the prompt sides *against* the test, code S2 and add R or T as secondary where it applies. Example: command_line, where the prompt and docstring favour lazy import and only the old import favoured the seam.
