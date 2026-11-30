# F5 build decisions (wp/F5; ADR 0064; LINE07-slice SL-04, SL-10, SL-13, SL-14)

Append-only. Each entry: the question, the choice, the rejected alternative, the evidence, and how to revert.

## F5-S2a (SL-04): contract value, `phase_set`, dispatch

**S2a-1 DECISION: where the dispatch lives.** `orchestrator/contract_dispatch.py` (new): `CONTRACT_V3`,
`T05B_RULES = {v2, v3}`, `t05b_rules(contract)`, `v2_compiled_refusal(policy)` and `DISCRETE_COORDINATES`. The two
v1-path reads of the literal (`region.py:341`, `executor.py:811`) call `t05b_rules` instead of `== CONTRACT_V2`; nothing
else in `region.py` or the T05b controller (`orchestrator/phase_contract.py`, untouched) changes (I3). Rejected: adding
the constant to `phase_contract.py` (an edit of T05b's controller beyond reading the value, a brief stop); putting it in
`phase/` (SL-10's package, not yet built, and `region.py` importing it would invert the dependency SL-13 needs).
Revert: the commit `F5-S2a: F5-phase-contract-v3 and its dispatch`.

**S2a-2 DECISION: the corpus and the baseline of E-F5-1.** "The corpus" (ADR 0064 Migration proof) is read as F0's
run set (`corpus_identity.run_corpus()`: 5 K05, 47 g8, 9 basis cases = 61), each solved through F0's own route
(`corpus_identity.solve`). The baseline is each case's registered policy (45 under `T05b-phase-contract-v2`, 16 under
`T03-phase-contract-v1`: the 5 K05 tear-path runs and the 11 `legacy_eo` A02 revisions under T04-W12); the v3 run
replaces `phase_contract` only. So the v1-registered cases are held to "v3 decides as v1 did" as well, which is stronger
than "v3 decides as v2" and holds today (it would fail only for a v1-policy case whose region has a PH-type split or a
staged unit). Rejected: comparing v3 with a v2 rerun (proves the dispatch but not the released behaviour).

**S2a-3 DECISION: `phase_set` goes into a new built-in table `phase.json`** (ADR 0064's; F5-WO1's `F5-trials-v1` joins
it), generated from `contract_dispatch.DISCRETE_COORDINATES` by `scripts/registry_builtin.py` (`phase()`,
`PHASE_TABLE`). Rejected: `material.json` (ADR 0062's table, read from `material.*`). Payload `{}`, `requires`
`[]`, `provides` `[]` (ADR 0060's table gives `discrete_coordinate` no token space and no payload schema: "per ADR-F5";
its descriptors are `preview`), modules `[]`.

**S2a-4 DECISION: `phase_set`'s status is `declared`** until F5-S2b (SL-13) builds `phase/contract.py`, which reads it;
the v1 path never does. Changing it at SL-13 moves `registry_sha256` again, registered there. Rejected: `implemented`
(nothing implements the coordinate yet).

**S2a-5 DECISION (flagged for review): `test_t05b_literal.test_b06_no_registered_policy_names_v2` exempts
`tests/f5/test_dispatch.py` by path,** with its `phase_contract` keywords counted (3: `_under`'s rewrite to v3 and the
two refusal tests' constructions). The guard holds registered policies to v1 except the spec §6.6 roots; E-F5-1 must run
a policy under v3 and registers none, the same reason the guard exempts its own file. Rejected: building the policies
through `**{"phase_contract": ...}` (passes the AST scan by hiding the keyword). Also re-taken there: the type's
literals are now three (`test_b06_the_type_has_exactly_its_literals_and_defaults_to_v1`, renamed from "the two").
Revert: drop the exemption with the dispatch test.

**S2a-6 Surface moves registered (I8).**
- R4-G3 (`tests/test_t07_w5e_application_results.py`): `get_solve_policy` `528b6090c542…` (X06) ->
  `1e1414d2c24ed2d00961b5444536e7d2bc2c87d6300bdaf47636bc908618f144` (`SNAPSHOT_F5`); `without_f5`
  (`tests/f5_schema_support.py`) takes the value and its sentence out and gives X06's value back; no other row moves
  (`test_f5_without_its_additions_every_response_is_its_pre_f5_snapshot`). F8's decomposition test composes it first.
- E-F1-5 `registry_sha256` (`tests/fixtures/registry/builtin-sha256.txt`):
  `1b7db34e39229654a2155069f505267d4d42f687b67de18aaec8f6c2422362e5` ->
  `b83b5833104926b61b835fa259e3cfd57e19a89db457ffbb97c3204d3277f8a0`. `tables.sha256` gains the row
  `674469276240bf1af8e8cc8ef1877ce258318be1cc21445c07c00defe9e0ff46  phase`; the four existing rows are unchanged.
  `test_f1_builtin_identity` lists the fifth table; `scripts/w5_identity.py` holds `phase.json` beside `material.json`.
- **Served MCP list (NOT yet registered; where S2a stopped).** The served digest moves
  `de241b22b43681d81d4afc02a2250ddef684b83fb258e9ae491bc8fee2c7fd94` (D_13, F8) ->
  `845c352eda2e5e5b0e56bc55e53f03ac33d8b084c016a77140d45110229cfbae`; the tools moved are `register_solve_policy`
  (input schema) and `get_solve_policy` (output schema), both embedding `solve-policy.schema.json`. Measured:
  `without_f5(served)` digests to D_13 exactly, so the move decomposes onto F8's link with the strip that already
  exists. Surface suites at 05ea769f: 2385 passed, 22 failed, all of them this move (`test_t08_w2_surface_digest`
  2, `test_m07a_surface_chain` 20: the chain's item 1 now fails at c_13).

## Where F5-S2a stopped (context cap) and what is left

Done: commits ff36ac36 (value, dispatch, E-F5-1, R4-G3 move), 05ea769f (`phase_set`, registry move). E-F5-1: 61 cases
(45 registered v2, 16 v1), 1159 events, 84 attempts compared, 0 differ; falsifier (v3 dropped from `T05B_RULES`): 17
cases differ. F0 PASS 9/9 at 05ea769f (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42).

Left (one small work order, mechanical once the register question is answered):
1. `scripts/m07a_rc.py`: `strip_f5` (as `strip_f8`, over `f5_schema_support.without_f5`) and link
   `Link("c_14", "R-<n>", strip_f5, "845c352e…")`; docstring item c_14 (decomposes onto c_13).
2. `tests/test_t08_w2_surface_digest.py`: `F5_SERVED_SHA256 = "845c352e…"` and
   `test_f5s_surface_move_decomposes_onto_f8s` (F8's test pattern); the served-digest test and F8's test take the
   F5 strip first.
3. `tests/test_m07a_surface_chain.py`: link count 13 -> 14 (`L13`), `test_f5_link_c_14_is_f5s_strip_and_digest`,
   `test_f5_control_c_14_left_in_place`; the controls' expected first failures stay as they are once c_14 strips.
4. **Question (orchestrator):** the chain test reads a decision-register entry `## R-<n>` carrying D_14 and D_13.
   The register's last entry is R-1076; is R-1077 F5-S2a's (ADR 0064 D3's surface move), or does the register number
   wait for ADR 0064's acceptance? Default if unanswered: R-1077, entry text naming ADR 0064 D3, F5-S2a, both digests.

## S2a-fin: the served-list move registered as chain link c_14 (2026-11-30)

R-1077 (orchestrator's answer to item 4) is F5-S2a's register entry for ADR 0064 D3's surface move, written in
R-1076's form with D_14 `845c352e...` and D_13 `de241b22...`. `scripts/m07a_rc.py`: `strip_f5` and
`Link("c_14", "R-1077", strip_f5, D_14)`, docstring item c_14. `tests/test_t08_w2_surface_digest.py`: `F5_SERVED_SHA256`,
`_before_f5` (F8's and every earlier decomposition strip F5 first), `test_f5s_surface_move_decomposes_onto_f8s`.
`tests/test_m07a_surface_chain.py`: `L13`, `test_f5_link_c_14_is_f5s_strip_and_digest`, `test_f5_control_c_14_left_in_place`;
chain order and row counts moved by one link; control i (a member added to `get_project`) now first fails at c_14.
`tests/test_x06_mcp_http.py`: the served-digest pin is `F5_SERVED_SHA256`, with F5 then F8 stripped. No digest value,
strip semantics or control's failing link changed otherwise.


## F5-merge: wp/F4 merged into wp/F5 (2026-11-30)

Merge of wp/F4 (F4-WO1..WO4a): registry = F4's and F5's tables (`legacy`, `core`, `records`, `material`, `phase`,
`methods`). Five conflicts, all the union of the two tables: `scripts/registry_builtin.py`, `tables.sha256`,
`builtin-sha256.txt`, `tests/test_f1_builtin_identity.py`, `tests/test_f1_legacy_builtins.py`. `tables.sha256` and the
registry fixture were regenerated with `scripts/registry_builtin.py --write`, not edited. `--check`: clean, 62
descriptors in 6 tables; combined `registry_sha256`
`2437c9540350d2762879625129708426c897fbf1ebd3cd262f9a888db9e576f1`. The served digest stays D_14 `845c352e...`
(`test_t08_w2_surface_digest` and `test_m07a_surface_chain` pass at the merge).

## F5-merge-2: F4-WO4a's schema step, chain link c_15 (R-1078, 2026-11-30)

`schemas/solve-policy.schema.json` gains, as ADR 0063 D6 states: the optional top-level `energy_check`
(`{capacity_ref, delta_T_ref}`, both required inside it, `exclusiveMinimum` 0, `additionalProperties: false`; not in the
policy's `required`, so every v1 policy and its `policy_sha256` is untouched; "required in a v2-compiled run" is held by
`material/scales.py`, `PolicyScalesError`), and a named `scales.properties.specific_enthalpy` (positive number; `scales`
stays an open map, so no document changes validity).
**Interpretation (the brief says "two members"; F4-WO4a said `scales` needs no schema edit):** the `scales` entry is
documentary and is what makes the strip's two members visible; it accepts exactly what the open map accepted.
Served digest D_15 `59eba35fdaa86017c7092308168ab2ed9e2ce2bd464ec9ec055ba71b981f1a45`; `strip_f4` (`without_f4`,
`tests/f4_schema_support.py`) takes it back to D_14 `845c352e...` exactly; moved tools `register_solve_policy` and
`get_solve_policy`. R4-G3 `get_solve_policy` `1e1414d2...` -> `SNAPSHOT_F4` `3b6f1cec...`. Also moved:
`tests/test_t07_q26.py`'s pinned policy-scalar inventory (+`energy_check/capacity_ref`, `energy_check/delta_T_ref`,
`scales/specific_enthalpy`). Registered as c_15 in `scripts/m07a_rc.py`, `tests/test_t08_w2_surface_digest.py`,
`tests/test_m07a_surface_chain.py`, `tests/test_x06_mcp_http.py`, `tests/test_t07_w5e_application_results.py`.

## Merge of wp/F4 after F4-FR1 (orchestrator, 2026-11-30)

- `git merge --no-ff wp/F4` (9a112f6a): one conflict, `tests/fixtures/registry/builtin-sha256.txt`, regenerated by
  `scripts/registry_builtin.py --write`; `--check` clean, 62 descriptors in 6 tables; combined `registry_sha256`
  b0a1c9c62a7aa673a698f77d42e8c6429670186dfc8b7f3ab14add910b3aa4da. F0 PASS 9/9; tests/f4, tests/f5, F1, the
  surface-digest and chain tests: 481 passed. Served digest unchanged (D_15).
