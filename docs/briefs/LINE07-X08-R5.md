# LINE07-X08-R5 (W2): a choice parameter as a JSON string; `std.pump` coverage `work_model` (ruling 6, F6-W5b6b-Q1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R5` where you
stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (base: the X08-R4 result,
**BASE_SHA**; `git log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. Edits allowed: `schemas/process-revision-v2.schema.json`,
`src/openflowsheet/revision_v2/` (parse and validation), `src/openflowsheet/application/v2_compiled_run.py` (`_si`,
`_builder` call path, manifest validation of parameters), `src/openflowsheet/std/machines.py` (the pump's `coverage`
and, if no longer needed, the builder's comment), registry/served-digest re-pins with their cause, tests under
`tests/`. Any other `src/` edit is a STOP (report it). Do not edit ADRs or `docs/derivations/`. Scratch under
`~/.cache/line07/x08-r5-scratch/` (not `/tmp`).

## What is binding (read these lines only)

- `docs/derivations/F6-X08-batch-rulings.md` on main (`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/`)
  §6, lines 224-262. Texts 7-6 and 7-7 are the orchestrator's (they ride on the ADR card; the branch merges only after
  they are accepted).
- `docs/F6_DECISIONS.md` on wp/X08: ESCALATION F6-W5b6b-Q1 near line 2209; the matrix rows near 2162 and 2231
  (`std.pump`: WM in 4 cells).

## Facts established

- Schema: `schemas/process-revision-v2.schema.json:132-137`, `parameters.additionalProperties` is the quantity `$ref`.
  Ruling: becomes `oneOf: [quantity $ref, {type: string, minLength: 1}]`. Additive: every v2 document valid before is
  valid after and parses to the same objects; v1 untouched.
- `revision_v2/parse.py:100` `parse(...)`. Today a string `value` is refused `schema_invalid(/instances/1/parameters/
  work_model/value)` (F6-W5b6b-Q1).
- `application/v2_compiled_run.py:236` `_si(name, entry)` converts a quantity; it must leave a string unconverted.
  `_builder` at :252 resolves the D7 factory; `std/machines.py:470-474` `BUILDERS[PUMP_ID]` reads
  `p["work_model"]` as given.
- `std/machines.py:200-236`: the `coverage` blocks (D16 generated case, DECISION F6-W5b6a-2); the pump's names no
  `work_model`, so the 4 WM triples raise `KeyError: 'work_model'`. Ruling: `work_model: "isentropic"`.
  `std/machines.py:447-458`: `Pump(p_spec, eta, work_model)`, `WORK_MODELS`.
- Validation rule (ruling 6): a string only on a choice parameter (`structural: true`, `manipulable: false`,
  `domain.values` all strings, `quantity_kind` dimensionless) and only a member of `values`. A quantity on a choice
  parameter, a string on any other parameter, or a string outside `values`: `parameter_quantity_invalid` (existing
  code, `messages/catalogue/refusals.yaml:1008`; no new code).
- `tests/f6/test_std_pump_water.py:75-83` patches `route._builder` for the pump (finding F6-W5b3-F1); F6S.A8 PMP-W at
  :105 and the wrong-work-model mutation at :124.
- `compiler_sha256` and served digests may move: register each move in its own commit with the cause (the
  `without_<pkg>` pattern for a surface digest). F0 must not move (v1 untouched).

## Rejected (do not reopen)

(b) an index into `values` (order not identity-bearing); (c) one unit id per choice (reverses F6-W5b3-3, contradicts
D16). Both rejected in ruling 6.

## Task (one commit per step, `X08-R5: ...`)

0. Before any edit: sha256 of the canonical bytes of every committed v2 revision fixture under `tests/` and
   `benchmarks/` after `parse` (list to `~/.cache/line07/x08-r5-scratch/before.txt`; say how you found the set and
   its count).
1. Schema `oneOf`, parse passes strings through, `_si` leaves them; manifest validation with the three refusals.
2. `std.pump` coverage `work_model: "isentropic"`; remove the `_builder` patch from `test_std_pump_water.py` (PMP-W
   built from a revision document with `"work_model": "incompressible"` and with `"isentropic"`).
3. Run the coverage matrix (`scripts/coverage_matrix.py`; its check as the battery runs it): the 4 WM triples
   `VERIFIED` or a named miss.
4. Digest re-pins (own commit, cause stated); after-list of step 0 identical.
5. Log `## X08-R5` in `docs/F6_DECISIONS.md`: numbers, DECISIONs, the matrix count.

## Acceptance (judged on these alone)

- C1 step 0's before and after sha256 lists identical (count quoted).
- C2 PMP-W from a revision document, no `_builder` patch: F6S.A8's numbers bitwise (both work models; the mutation
  test still fails the wrong model).
- C3 three refusal tests (string outside `values`, string on `p_spec`, quantity on `work_model`) each give
  `parameter_quantity_invalid`.
- C4 the 4 WM triples `VERIFIED` or a named miss; matrix count reported (from R4's count, up to +4).
- C5 F0 PASS (`python scripts/corpus_identity.py --check`); every digest move registered with its cause; ruff check
  and format clean; the battery once at the end: copy `~/.cache/line07/x08-r4.sh` to `~/.cache/line07/x08-r5.sh`
  (GATE tag `x08-r5`, diff base BASE_SHA), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r5 <cmd>` in the background, wait for its
  notice; report the GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count. Start it with at least
  40k context left.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs, escalations and findings; tokens used.
