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

## F5-S1 (SL-10): the phase service at C = 1 (2026-11-30)

**S1-1 DECISION (structure, inert): `material/point_eval.py`.** `MaterialModel`'s one-phase helpers (`_state`,
`_extensive`, `_output`, `_target`, the π = 1 residual, seed and box, `_sensitivities`) moved unchanged into
`material/point_eval.py` (`evaluate_state`, `extensive`, `output_partials`, `spec_target`, `one_phase_temperature`,
`one_phase_sensitivities`), so `phase/fixed_set.py` solves π = 1 by the same float path (D-S3) without an import
cycle (`material.model` imports `phase` to open points). Proof: 416 floats (values, Jacobians, T, iterations,
residuals of declared TP and PH points of `composed.pr-c1-v1`, `iapws95-v1`, `coolprop-heos-v1` at three states)
SHA-256 `34247467…` at 670b2cfd and at the change; tests/f4 120 passed. Rejected: `phase/` importing
`material.model`'s private names (a cycle and a second owner). Revert: the S1 commit's `point_eval` hunk.

**S1-2 DECISION: D1's bracketed search at C = 1.** The bracket is the method's T box at P, its ends labelled by the
TP flash. One label: π = 1. Two labels with `Tsat`(P) answered: the only set change is at T_σ; r_p = F_p(T_σ) − t at
both sides (both answered inside the guard) decides: r_low ≥ 0 low phase, r_high ≤ 0 high phase, else the union
(the fixed-set C = 1 reduction finishes). Two labels without `Tsat` (above p_σ(647 K)): the label change is bisected
to adjacent doubles over the TP flash; a sign change there is refused. Rejected: bisecting T over the TP flash in
every case (its midpoints fall in the ε_σ band where the TP flash refuses `tp_flash_degenerate`, and it collapses
onto the same T_σ after ~50 property evaluations per opening).

**S1-3 DECISION: the API's argument types.** `flash(inputs, spec, candidates, method, basis, context=None)`: inputs
and spec as `MaterialModel`'s (amounts, then the spec values in spec order); `candidates` a phase set or `"method"`;
`method` the `ComposedProvider`; `basis` = `FlashBasis(molar_masses)` (component amounts, the slice's one basis).
`EquilibriumResult` adds to D1's fields the solved T, `temperature_row` and `amount_rows` (IFT over the inputs), the
spec row's residual, the π = 1 iterations and the route. Refusals: C > 1 `flash:multicomponent`/F5-WO2 (the brief);
zero amounts `flash:zero_flow`/F6-WO4; `fluid_model: single` `fluid_model:single`/F5-WO1; other spec pairs
`flash_spec:<a>/<b>`/F5-WO1.

**S1-4 DECISION: `MaterialModel` points with `PhasePolicy("method", "equilibrium")`.** Outputs are requested per
candidate (`VAPOR.<item>`, `LIQUID.<item>`); `open(point_id, inputs)` runs `phase.flash` and fixes the signature
until the next opening (SL-13's contract drives it); `evaluate` before an opening is a `DomainError`. π = 1 evaluates
the declared-phase path at the active phase (bitwise equal to a declared point: `test_a_discovered_one_phase_point_
is_the_declared_one_bitwise`, TP/PH/PS); π = 2 is `fixed_set`'s reduction; an inactive candidate's outputs are +0.0
with +0.0 rows (Q5.R7). New per-phase output `n` (the phase's amount, mol/s; ∂/∂n_c = 1 at π = 1). Declared points'
cache key and outputs are unchanged.

**S1-5 DECISION: stability at C = 1.** tm* = ln φ_trial − ln φ_ref (`lnphi_<c>`), reference the first active phase;
trial set label `scalar-c1` (not a registered `stability_trial_set`); a candidate the method refuses at (T, P)
(`phase_not_stable` outside the band) is recorded `unanswered`, not a witness (Q5.R5); `near_threshold` at
|tm_min| ≤ τ_tm = 1e-8; `active_tm_max` is O-2's quantity.

**S1-6 (flagged for review): the derivative check's reading.** Central differences of the fixed-set solve with
Richardson on h = 1e-3 relative and 2h (at 1e-6 without Richardson the subcooled dT/dP moves T by 4e-8 K against
~1e-12 K of solve noise: 2.7e-5 relative, a property of the check, not of the IFT). Entries that vanish analytically
(dT/dn at an intensive spec) are held absolutely: |IFT|·h and |CD|·h ≤ 1e-12 of the value. Measured max relative
error: superheated 3.4e-12, wet 3.6e-12, subcooled 1.1e-7 (CD noise).

**Measured (acceptance 3).**
- Risk 2: |ln f_V − ln f_L| at the method's T_σ(P), 20 pressures log-spaced 7.5e4 to 3.0e6 Pa: max **1.40e-14**
  (at 9.11e4 Pa; min 8.3e-17); below O-2's 1e-10, so no design-lane fact. Table: `pytest -s tests/f5/test_flash_c1.py
  -k risk_2`.
- O-2 at E-F5-6's states (feed, in, isen): max |tm*| = **5.66e-15**.
- E-F5-6 at `isen` against the 50-digit reference: β_V +2.7e-16, β_L −2.7e-16, ĥ −2.45e-10 J/kg, T −1.24e-13 K;
  `in`: T −1.14e-13 K; feed ĥ +8.9e-11 J/kg.
- Residual floors at FB-04's states (FB04 O4, review F-9): π = 1 PH at `in` r = 0.0 W (6 iterations), π = 1 PS at the
  inlet state r = 0.0 W/K (10 iterations, T −1.14e-13 K); π = 2 PS at `isen` r = 2.3e-13 W/K (scaled 6.3e-17); π = 2
  PH at the outlet r = −2.0e-10 W (scaled −5.7e-16). All far below FB04 §4's 1e-5 J/kg (O4's default stands).
- Derivative floor at FB-04's states (FB04 O3): against the reference, ∂ĥ/∂P at fixed Ṡ −2.0e-16, ∂ĥ/∂ŝ at fixed P
  −1.8e-16, dT/dĥ at `in` −4.0e-16 relative; IFT against Richardson differences 3.6e-12 (wet), 3.4e-12
  (superheated). Below 1e-8, so A8's 1e-6 stands (O3's default).

## F5-S2b (SL-13): the attempt loop of `phase/contract.py` and the C = 1 indicators (2026-11-30)

**S2b-1 DECISION (structure, inert): `MaterialModel.discover`, `.indicators`, `.stability`, and
`PointEvaluation.amounts`.** `open` is `discover` (the flash) plus fixing the signature; the contract asks the kernel
with `discover` without moving an opening. `indicators`/`stability` run `phase.indicators`/`phase.stability` at the
opened point's solved (T, P). `amounts` (an opened point's active phases' totals, signature order; `()` for a declared
point) feeds the screen's π = 2 disappearance test. No float path changes: tests/f4 and tests/f5 (incl. the bitwise
`test_a_discovered_one_phase_point_is_the_declared_one_bitwise`) pass unchanged. Rejected: the contract reaching into
the model's private points (a second owner of the point's method, spec and basis). Revert: the commit's model hunks.

**S2b-2 DECISION: the generic T03/T05b helpers are reused, not re-implemented.** `decide` (precedence, restart gate,
messages), `WallObserver` (walls, patience, candidates), `check_opening`, `jacobian_pattern`, `Conversion` come from
`orchestrator/phase_contract.py` unedited. Only the restart selection differs: `WallObserver.choose` reads T05b's
regime lattice, so `phase/contract.py` subclasses it (`_Wall.choose` -> `select_restart`, v3 adjacency; T03 §4.5's
rule unchanged: largest-α adjacent candidate, else largest-α). `_Run` is the `PathOps` (lifted = True: closure,
kernel-disagreement conversions; `blocked` returns None, a phase leaves through the screen's amount test).

**S2b-3 DECISION (flagged for review): the K03 core's view of a v3 signature.** `solve_newton` and `SolveEvent` take
`AttemptSignature` = `((key, PhaseSignature), ...)` and serialize `[[key, value], ...]`; the contract passes
`(f"{coordinate}:{subject}", rendering)` per entry (`core_signature`, a `cast`: the rendering is not a
`PhaseSignature` literal). Injective because coordinate ids hold no `:`. The contract's own records keep ADR 0064 D3's
3-tuples (`AttemptRecord.signature`). Rejected: 3-tuples in the core (breaks `SolveEvent`'s serialization); widening
`PhaseSignature` (a frozen record type, SL-14's certificate is where the v3 rendering gets its schema).

**S2b-4 DECISION: the plan order and `zero_flow_form`.** The compiled problem gives the signature's
(coordinate, subject) list in plan order (`CompiledProblem.coordinates`) and `zero_flow_form(instance, x)` (F6-S1's
dormancy test, not on wp/F5); the contract evaluates it at the initializer's opening and refuses `present`
`construct_unavailable(zero_flow_form:present, F6-WO4)`. Adjacency: phase_set's step is the L1 distance of its count
chains per (family, qualifier) (target architecture §2.2.3's product lattice; {V}-{L} is 2, ADR 0005 D2), zero_flow_form's
absent<->present is 1.

**S2b-5 DECISION: the screen at C = 1.** A trial (not the opening state, ADR 0005 D3) is flagged per point when the
method refuses the frozen set's evaluation (Q5.R5's admissibility decision: outside the legacy band a metastable
phase is `phase_not_stable`), when some ι < 0 (`phase/indicators.py`: ι = ln φ_absent − ln φ_active, the closure's
tm* by the same evaluation and subtraction, so screen and closure agree to the bit), or at π = 2 when a phase amount
is negative. A flagged point asks `discover`; a changed set rejects the trial `phase_update_required` (its values
are NaN, never read by `newton._rejection`). Closure: `stability` witness or a negative amount -> restart in the
kernel's set (`closure_projection`). Opening checks (ADR 0005 D6) at a restart: the kernel at the restart state must
reproduce each changed point's set (`active_set`); identity/step/segment are one compiled problem's.

**S2b-6 Mutation reading (flagged for review).** "Adjacency disabled" as `adjacent` -> False is **inert** on this toy
(measured: identical attempt records), because T03 §4.5 falls back to the largest-α candidate and, along one isentrope
of a pure fluid, a rejected trial of a {VAPOR} attempt never reports {LIQUID}: every candidate is one step away. The
acceptance's mutation is therefore taken as the adjacent reopen removed (`select_restart` -> None): the toy ends
`PHASE_UPDATE_REQUIRED` after one attempt (not converged). Both are tests. A falsifier where adjacency decides needs a
non-adjacent largest-α candidate (two points, or C > 1); none is constructible with one PS point at C = 1.

**S2b-7 Registry (I8).** `phase_set` `declared` -> `implemented` (`PHASE_STATUS`). Measured: `registry_sha256` does
**not** move (`b0a1c9c62a7aa673a698f77d42e8c6429670186dfc8b7f3ab14add910b3aa4da` before and after; status is an
unhashed evidence field), contrary to the brief's expectation. `tables.sha256` row `phase` moves
`674469276240bf1af8e8cc8ef1877ce258318be1cc21445c07c00defe9e0ff46` ->
`c06d442b05e5984284d36560f92e99a7e6d2835b5d34a8aa82ea51cb7fabf4e2`; regenerated by `scripts/registry_builtin.py
--write`, `--check` clean (62 descriptors, 6 tables).

**S2b acceptance (measured at e4f3db5d..053d4952).** Toy (FB-04 isentrope, P_in -> P_out): attempt 0 {VAPOR} 2
iterations, `PHASE_UPDATE_REQUIRED`, restart `phase_update(phase_wall(patience, phase_set:isen:VAPOR->VAPOR+LIQUID))`;
attempt 1 {VAPOR+LIQUID} from the α = 1 trial, 1 iteration, CONVERGED; T and β within 3e-9 K and 1e-10 of the 50-digit
reference; pattern nnz 7 -> 10 (sha a85ee1f8... -> 6e0e23e6...), no Jacobian entry outside its attempt's pattern;
flags {refused: 2}. Band run (P* − 0.004 Pa): flags {indicator: 2}, same two attempts. Indicator vs (Δh − TΔs)/RT
at 4 pressures x 4 offsets: |diff| ≤ 1e-13 (max ~5e-15), equal bitwise to the closure's tm*. F0 PASS 9/9; tests/f4, f5,
F1, surface digest, chain, x06: 286 passed; surface suites 2395 passed, 28 skipped; ruff, format, mypy (468 files) clean.

## F5-S3 (SL-14): the certificate's `phase_report` and the C = 1 phase check (2026-11-30)

**S3-1 DECISION: `PhaseReport`'s shape (`verify/phase_report.py`).** `PhaseReport(points)`, per point
`PointPhaseReport(point_id, signature, labels, relabels, phase_stability)`; `signature` is the active set's renderings
joined by `+` (ADR 0062 D6's set rendering) and must equal `labels` so joined; `phase_stability` is D7's object
verbatim, `result` in {`stable`, `witness`, `unsupported`} (witness given iff `witness`; `unsupported` only with D7's
four reasons), `witness` = `{W, tm, trial}`. Non-finite floats refused. Rejected: the v3 3-tuple rendering per entry
(S2b-3's `(coordinate, subject, rendering)`): the report is per point, so the coordinate is the point. Revert: db24f4bd.

**S3-2 DECISION: R0 of a present report.** `run/identity.py` `_certificate_r0` adds `phase_report` only when the
document has one: per point its id, signature, labels, relabels and the stability words and flag (`result`,
`claim_level`, `trial_set`, `reason`, `near_threshold`, the witness's `trial`); no float (`tm_min`, `W`, `tm` are
adaptive values, blueprint §8.3). Written on the document in `identity.py` (no import of `verify/`, as the module's
other projections). Rejected: hashing the whole report (floats into R0). Revert: db24f4bd's identity hunk.

**S3-3 DECISION: the schema.** `solution-certificate.schema.json` gains an optional `phase_report` (not in
`required`, type object: absent, never null), file written `json.dumps(indent=2, ensure_ascii=True)` as before. No
served digest moved (surface suites below); the certificate schema is not served (study.schema.json refs only
`#/properties/root_fingerprint`).

**S3-4 DECISION (flagged for review): what `phase_check` judges, and its inputs.** `phase_check(method, PhasePoint,
PointPhaseReport, context)` on a fresh composition, imports nothing of `phase/`, `material.point_eval` or
`material.model` (AST and transitive `sys.modules` test). Six results, category `phase_admissibility`: `signature`,
`amounts` (≥ 0), `balance` (Σ n_p − n within `KIND_TOLERANCE["molar_flow"]`, D-S6 (3)'s), `equilibrium` (π = 2:
|ln φ_V − ln φ_L| ≤ 1e-10, O-2), `spec`, `stability` (claim must be `exact`; tm* of every answered inactive
candidate ≥ 0; a stated or found witness fails; `unsupported` passes through and caps UNVERIFIED). The `spec` row
(D1's equilibrium residuals include it) is added because at C = 1 a β shift with Σ n_p kept leaves ln f, the balance
and the signs unchanged: without it "a mutated β fails" is not true. Its tolerance is the caller's (`PhasePoint.
spec_tolerance`, no default; missing -> `unsupported`): SL-17 must state the run's (proposal: τ_E of D-S6 (4) on Ḣ,
and τ_E/T on Ṡ). The test uses FB04 §4's 1e-5 J/kg as a flow (ṁ·1e-5 W; /T for PS). Alternative: drop `spec` and
leave a balance-preserving β shift to D-S6 (2)'s bitwise re-evaluation. Revert: 6801c3b8's spec branch.

**S3 acceptance (measured at 6801c3b8).**
- E-F5-6 on a fresh composition: `isen` {VAPOR+LIQUID} all six pass, equilibrium −5.66e-15, spec residual 0.0 W/K,
  balance 0.0; `in` (PH) and `feed` (TP) {VAPOR} pass (LIQUID refused at (T, P): no tm*). Band: at Tsat(P_out)(1 ± 1e-9)
  LIQUID's tm* = +1.3526e-8 (pass) and −1.3526e-8 (fail, witness LIQUID). Mutations: amount ×(1 + 1e-6) fails balance
  and spec; a negative amount with the balance kept fails amounts; β + 1e-6 with Σ n_p kept fails spec only (residual
  −1.12e-2 W/K against 4.94e-8 W/K); swapped labels fail signature; claim `local` and a stated witness fail stability.
- Byte identity: F0 cases `g8/SYN-001-A02-355` and `k05/SYN-001-nominal` solved at 0f9b20ec and with the change:
  `solution-certificate.json` SHA-256 `be24dc4e5160030b…` and `3cb9083f67870254…` both times; R0 `91fa1413…`,
  `68e18bd1…` = F0's registered M3. `test_an_f0_certificate_and_its_r0_are_unchanged` asserts M3 and M5 against
  `benchmarks/f0/corpus.json`.
- N4: no `asdict`/`astuple` call in `src/` touches a certificate (the two in `adapters/experiments/` do not); a planted
  call is caught.
- Gates at 6801c3b8: F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105,
  M9 42/42); tests/f4, tests/f5, `tests/test_t07_*.py`, `tests/test_t08_w2_*.py` (surface digest included),
  `tests/test_m07a_surface_chain.py` and the certificate-schema tests (k04, t04 schemas, rrc_continuation,
  t07_w1f_followup): 2639 passed, 28 skipped; ruff, ruff format --check, mypy (470 files) clean. No registry,
  catalogue or served-digest move (I8: nothing to register).

## F5-FR1 (fix round after the slice review SL-16, `docs/reviews/F5-slice-review.md`; 2026-11-30)

F5's per-work-order test set from here on: `tests/f5`, `tests/test_t05b_literal.py`, `tests/test_s19_w5_gate.py`,
the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and F0.

- **F-2** (on wp/F4 as F4-FR2, c4b42cb6, merged here 769bfbd9): wp/F4's head 9a112f6a failed
  `test_s2_the_real_chain_passes_a_comment_edited_tier_3_step` too ("held None" for every `methods:` row).
  `w5_identity.measure_facts` now holds `METHODS_TABLE`; the merge conflict with F5-S2a's `PHASE_TABLE` hold was
  resolved by keeping both (methods, then phase). `tests/test_s19_w5_gate.py` 63 passed on both branches;
  `registry_builtin.py --check` clean on both without a write (wp/F5: 62 descriptors, registry_sha256 b0a1c9c6...).
- **F-1 (Ruling 1):** `test_b06_no_registered_policy_names_v2`'s exemption is the table `F5_EXEMPT_TESTS`
  (path, pinned keyword count, reason): `tests/f5/test_dispatch.py` 3, `tests/f5/test_contract_v2.py` 2.
  `tests/test_t05b_literal.py` 13 passed (was 1 failed).
- **F-3 (Ruling 3; ADR 0064 Amendment 1, D3 clause, 9c7efd50):** `numerics/solve_record.AttemptSignature` is
  `tuple[tuple[str, str], ...]` (was `PhaseSignature` values; `PhaseSignature` itself unchanged); `core_signature`
  drops its `cast`. `solve-event.schema.json`'s signature item is `anyOf` the legacy pair `[string, regime enum]` and
  the v3 pair `[^[a-z][a-z0-9_]*:.+$, non-empty string]`. **DECISION F5-FR1-1:** the v3 rendering is any non-empty
  string (the renderings are `render_phase_set`'s and `absent`/`present`; a closed list would need every coordinate's
  vocabulary in the schema). Alternative: enumerate. Reversible by: the schema item alone. Measured: the toy's 13
  events, 13 invalid under the old schema, 0 under the new (`test_the_toys_solve_events_validate_against_the_schema`,
  with two negative controls). **No served-digest move:** `tests/test_t08_w2_surface_digest.py` and the chain suite
  62 passed unchanged; `msg_catalogue.py check` PASS (476 entries); schema consumers (k03, t04, m06, t06-f4, t02, msg
  suites) 494 passed, 3 xfailed; F0 PASS (nine checks); `registry_builtin --check` clean.
- **F-4:** `test_restart_selection_by_adjacency_decides_the_candidate`: candidates {L} at α 1, {V+L} at α 0.5, frozen
  {V}; {V+L} chosen. With `contract.adjacent` patched to `False` it picks {L} and fails (measured).
- **F-5:** `verify.phase_report.REASONS` is `phase_stability.reason`'s closed vocabulary per result (`stable`:
  `stable`, `no_inactive_candidate_answered`; `witness`: `witness`; `unsupported`: D7's four), checked in
  `PhaseStabilityEntry.__post_init__`, so R0 (which carries `reason`) holds no number. `phase/stability.py` writes
  those words (was "no inactive candidate answered" and "witness <rendering>"; the trial phase stays in `witness`).
  The verifier's own check reasons (`verify/phase_check.py`) are not phase-report fields and are unchanged.
  `test_a_mutated_report_fails`'s witnessed mutation now also sets `reason="witness"` (else it is refused at
  construction). Test: `test_the_reason_is_a_closed_word_so_r0_holds_no_number` (a float-carrying reason refused).
- **F-6:** `verify/phase_check.py`: an active phase refused with the phase rule's `phase_not_stable`
  (`PHASE_RULE_REFUSAL`, the message prefix `thermo/iapws95.py` and `thermo/coolprop_heos.py` write) fails
  `stability`; `equilibrium` and `spec` stay `unsupported` (they need that phase's answer); any other refusal leaves
  all three `unsupported`. Test `test_an_active_phase_the_phase_rule_refuses_fails_stability`: {VAPOR} at
  Tsat(P_out) − 10 K grades FAILED; the same point under a `not_converged` refusal grades UNVERIFIED; the test fails
  on the old code (measured).
- **Ruling 5:** the review's D7 clause for the spec row is in ADR 0064 Amendment 1 (dc46926d).
- **Notes, acknowledged (no change in this round):** F-7 (Q4.R3 slot order not checked by `phase_check`), F-8
  (`fixed_set.py` reads `Tsat` from `active[0]`; pass `discover`'s T_σ), F-9 (π = 2 rows for absent components;
  F5-WO2), F-10 (`StatePointRefusedError` propagates from an opening; SL-17's route maps both), F-11 (c_14, c_15
  consistent; F4's manifest to say its schema member ships with `wp/F5`).
- **Acceptance (F5-FR1, after the last change fa260bae + dc46926d):** F0 PASS on wp/F5 (M1 50/50, M2 to M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42) and on wp/F4 at c4b42cb6 (same counts); `registry_builtin --check` clean
  (62 descriptors, 6 tables; no write needed, no registry move); `msg_catalogue.py check` PASS (476 entries); E-F5-1
  61 cases (45 v2, 16 v1), 1159 events, 84 attempts, 0 differ; `tests/f4`, `tests/f5`, `tests/test_t05b_literal.py`,
  `tests/test_s19_w5_gate.py`, `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`:
  2665 passed, 28 skipped, 0 failed (31 min); ruff (1424 files), ruff format --check, mypy (470 files) clean. No
  served-digest move, no legacy byte changed.

## Carry for F5-WO2 from the F6/F8 slice review (SL-20 F-8 and ruling 6; registered by LINE07-F6F8-FR1, 2026-11-30)

- **Coupling (F-8).** `application/v2_compiled_run.py` `_topology` refuses a layout carrying more than one amount as
  `construct_unavailable(flash:multicomponent, F5-WO2)` (DECISION F8-SL18e-7). That code is true by §12.1 only if
  `std/machines.py` `Turbine.contribute`'s `ValueError` on `len(into.amounts) != 1` (F6 decision S2-4) is lifted in
  the same work order as the guard. F5-WO2 lifts both together or neither; lifting the guard alone turns the typed
  refusal into `internal_error`. Pinned by `tests/test_f8_fr1.py::test_f8_the_c_gt_1_guard_stays_while_the_turbine_refuses_more_amounts`
  (fails if the guard goes while the turbine still raises; its first assertion fails once the turbine builds C > 1,
  telling F5-WO2 to replace it).
- **Row id (ruling 6, S2-4).** In the same work order, and before 0.7.0 so that released v2 identity never moves for
  it, `std.turbine`'s amount row takes D4's index rendering, `mole[<component>]`, for C = 1 too (today `mole`). This
  moves FB-04's `structural_sha256` and `model_version` once; register the move then.

## F5-W1 (LINE07-F5-W1): stability and trial sets at C > 1; the test-only MG and SL methods (2026-12-04)

Branch `wp/X08-F5W1` (from `wp/X08` 3f2d9f8a). Files: `phase/trials.py` (new), `phase/stability.py` (`tangent_plane`
appended; the C = 1 `stability` untouched), `verify/tangent_plane.py` (new), `methods/cubic_pr.py`
(`critical_constants`), `tests/f5/x08_methods.py`, `tests/f5/test_stability_cgt1.py` (23 tests), the
`F5-trials-v1` descriptor in `phase.json`.

**Decisions** (each reversible by reverting its commit; batched for the package's reviewer pass):

- **F5-W1-1** The C > 1 test is a new function `tangent_plane` on the phase-model face with its own report
  `TangentPlaneReport` (D7's fields plus the trial records), beside the C = 1 `stability` and `StabilityReport`, which
  keep every byte. Alternative: widen `StabilityReport` (moves the C = 1 path).
- **F5-W1-2** What D2 reads beside the face is declared by optional attributes of the evaluator, not a widened
  `PhaseModelEvaluator` protocol: `saturation_pressures(T)` (K = Psat/P; MG), `composition_free_k` (K = φ^L/φ^V from
  the face, claim `exact`; SYN-001, SL), `critical_constants` (Wilson; `cubic.pr-v1`); a pure solid is the phase
  model `SOLID(<component>)`. Precedence Psat, composition-free K, records, else the plain-text record `WILSON_SKIPPED` (F5-W1-9; D2's
  "instead"). Alternative: protocol members (an F4 face change).
- **F5-W1-3** Every generator runs on every fluid phase model of the candidates, generator-major (ties by generator
  order); the trial id is the generator name, the model recorded beside it. Under `split` an outcome is trivial when
  it is on an active phase's model within τ_comp = 1e-6 in composition; the ln v root rule applies to `single` only.
- **F5-W1-4** A one-component point enumerates the face's roots (W = x on each present root, tm* = ln φ_k(root) − d_k,
  trial id `root[<r>]`, set id `scalar-c1`, claim `exact`; Q5.R4's "phase roots enumerable": the face gives every
  real root by contract). Reason: the unnormalised minimisation's C = 1 stationary point is W = exp(d − ln φ_V),
  tm* = −0.193832 at PR-WSAT + 5 K, while Q5.A10 (a) registers W = x, tm* = (g_V − g_L)/RT = −0.177168. The middle
  cubic root is enumerated too (tm* = +2.72 there), never a witness at a vdW loop.
- **F5-W1-5** The verifier's independent recheck (Q5.A3) is `verify/tangent_plane.py` (`recheck_witness`, no import
  of `phase/`, AST-pinned). Wiring it into `verify/phase_check.py` for C > 1 is F5-WO4's W4.
- **F5-W1-6** The descriptor's modules are empty, as `phase_set`'s; its payload is `trials.DESCRIPTOR_PAYLOAD`
  (numbers as strings), status `implemented`; the kind has no payload schema, so it is `preview`.
- **F5-W1-7** Q5.A10 (b)'s state: PR-LL300's feed (W/H, z_W = 0.5, 300 K, 5e5 Pa) as one FLUID. The trials reach two
  distinct non-trivial minima: W_W = 0.0555747610 (tm* = −0.325959849808, `wilson_vapour`) and W_W = 1 − O(1e-10)
  (tm* = −157.799984566, `wilson_liquid`); ι = −157.80; λ_min = −2.01. Not **[gen]**: the generator does not hold
  these values. Open for the design lane: register them in `reference.json` or accept this record.
- **F5-W1-9** D2's "skipped and recorded" is the plain text "wilson generators skipped: no K source"
  (`trials.WILSON_SKIPPED`), not a code: ADR 0064 catalogues none, and a code-shaped `wilson_skipped(...)` fails
  E-F1-10's catalogue scan. Alternative: a catalogue entry (a design-lane addition to the ADR's code list).
- **F5-W1-8** C > 1 flags `near_threshold` on Q5.R3's band 1e-9 ≤ |tm*_min| ≤ 1e-7; C = 1 keeps its rule.
- **Q-F5-W1-1 (finding, design lane)** Under Q5.R3's minimum-Gibbs root rule, PR-LL300's registered "vapour
  stationary point tm* = 0.93295444536891319" is not a stationary point of tm* (at its composition the liquid root
  has the lower Gibbs energy), so no trial reports it: all four trials reach the active phases, verdict `pass`
  (local). The claim "no vapour-like witness" holds; the number is not reproducible by the test as specified. MG-LL's
  vapour value (split, its own model) is reproduced (within 1e-8). Default: no change; registration wording to the
  specifier.

**Measured** (all at the registered doubles): MG feeds F1 to F5 classified as registered (5/5; F1, F5 pass `local`
with every liquid trial trivial), worst |tm*_min − Ref| = 1.33e-15 (F4), witness W_A within 4.6e-14, verifier recheck
error ≤ 2.8e-17, max final gradient 4.1e-13, ≤ 6 Newton steps; |tm*_min| ≥ 0.0358, outside the band. Q5.A1 SYN-001
equimolar at P_r, T = 330, 340, 355, 365, 380, 390 K: tm*_V = 0.387, 0.184, −0.219, −0.566, −1.23, −1.78 and tm*_L =
−3.19, −1.93, −0.781, −0.310, 0.148, 0.348; worst error against the closed forms 8.9e-16; classification = RR end signs,
passes `exact`. Q5.A2: T_f within 1e-9 K of 267.955774920 K, claim `exact`, Wilson skipped and recorded. SL_DILUTION
tm_S within 1e-13. Q5.A6: λ_min error ≤ 1.7e-16, c3 error ≤ 7.4e-9 (closed form (z1 − z2)/√(z1 z2)); NC
`unsupported(near_critical)`, NS `fail` (tm* = −0.0751) and `unsupported(near_spinodal)` with trials forced trivial,
control `pass`. Q5.A10 (a) service half: witness on the vapour-like root, tm* − (ln φ_V − ln φ_L) = 5.6e-17, recheck
passes; the composition-only rule passes. Registry: 86 descriptors (85 + `F5-trials-v1`); `registry_sha256`
e5266ab3… → b923dc1d… (the new descriptor and `cubic_pr.py`'s added property), registered with the count in
`tests/test_f1_legacy_builtins.py`.

**For F5-W2:** Q5.A10 (a)'s attempt-level half (an attempt held on the liquid-like root, the closure's witness,
`root_switch`, the opening on the vapour-like root, count 1) needs a v2 run on `cubic.pr-v1` once it composes into
`MaterialModel`; the flash's C > 1 refusal (`phase/flash.py:5`) stays until then; `tangent_plane` takes the active
phases as `ActivePhase(model, x, root)` and the candidates' models.

## F5-W2a (LINE07-F5-W2a): the N-phase flash at C > 1, order and labels (TP, PH, PS) (2026-12-04)

Branch `wp/X08` from 0c4370d9. Files: `phase/multiphase.py` (new: `flash_face`, `solve_set`), `phase/order.py`
(Q4.R3 `order`, Q4.R5 flags, `canonical` checks the prefix instead of refusing two slots), `phase/labels.py`
(`candidates_of` admits `single`: the FLUID chain), `tests/f5/test_flash_cgt1.py` (13 tests),
`tests/f4/test_native_compose.py` (the F4-WO5b refusal pin becomes `test_q9_single_fluid_discovery_is_declared`).
Task 0 is in `docs/F8_DECISIONS.md` (F8-FR2-PIN).

**Decisions** (each reversible by reverting its commit; batched for the package's reviewer pass):

- **F5-W2a-1** The C > 1 flash is a face-level function `flash_face(face, z, form, P, value, M, ...)` beside the C = 1
  `flash(inputs, spec, candidates, method, basis)`, which keeps every byte (FB-04, slice_e2e). Its spec value is the
  extensive H or S on the face's native datum. `flash()` is **not yet wired** to it: a ComposedProvider at C > 1 still
  refuses `flash:multicomponent`; the wiring (convention shift, IFT rows, `EquilibriumResult`) is left (below).
- **F5-W2a-2** Unknowns ln n_{p,i} for every slot (D1) with the balances as rows; at TP each Newton trial point is
  scaled onto the balances in ln n and accepted on Gibbs descent (D1). Where the Newton direction gives no descent
  (indefinite Hessian; MG at z_A = 0.5 stalled 200 steps at |r| = 0.094 without it) one Rachford-Rice substitution
  is taken instead (it never raises G). This goes past D1's "SS ≤ 5 steps, then Newton". Alternative: modified
  Cholesky on the reduced Hessian (new numerics).
- **F5-W2a-3** A witness at TP's slot limit C (PR decanter feed between 324.47 K and T3: the opening took the vapour
  root, the stage added water, the set {V, W} failed with a hexane-liquid witness) replaces the slot whose removal
  gives the least G after a re-solve. D1 is silent on a witness at the limit. Alternative: C + 1 slots and
  substitution until one vanishes (measured: no slot vanished in 200 steps; RR is singular at π > C).
- **F5-W2a-4** Q4.R4 across a warm start: each carried slot continues as the final slot of its model nearest its warm
  composition (greedy, one-to-one); the relabel record lists carried slots only. This gives X08.A7's two records.
- **F5-W2a-5 (miss, X08.A6)** Trials reversed give identical labels and bitwise-equal states at MG-LL, PR-LL and
  PR-VLLE; at MG-VLLE's PH point (1/3) they differ by 2 ulp (x_A 0.14835589556232934 against ...942, 5.4e-16
  relative): the reversed trials reach the bracket's union through other TP closures and Newton ends elsewhere in
  the last bit. The test is `xfail(strict=True)`; not relaxed. A fix needs a ruling (a canonical restart of the
  final solve is a reproducibility device, not D1's).
- **F5-W2a-6** The face carries no InChIKey, so Q4.R3's water key is the caller's: `key_components(components,
  declared, water)`; the tests name PR's `W`. The mass key decides but never flags.
- **F5-W2a-7** Discovery for a confined or solid phase model is refused `construct_unavailable(phase_model:<name>,
  F5-W2b)` by `candidates_of`.

**Measurements** (`tests/f5/test_flash_cgt1.py`; worst |found − Ref|, Ref = `benchmarks/x08/reference.json`):
MG-LL x_A 2.8e-16, β 1e-16 (7 Newton steps); MG-VLLE (both PH points) T exact to the double, β ≤ 2e-16, y_A 1e-16;
PR-LL x_W 4.6e-19 (|Δ ln x| 1.2e-15), ln x_H 5e-15, β 1e-16, ρ 6e-16 rel; PR-VLLE T 2.7e-16 rel, x_W 7.4e-18
(|Δ ln x| 3.9e-15), y_W 8.3e-16, ln x_H 8e-15. Final ln-fugacity residuals ≤ 1.1e-14. Run time: PR-VLLE PH 14 s on
the default box (150, 1500) K; the 13 tests (box (250, 450) K) run in 41 s.

**Not done (left for F5-W2b or a W2a continuation):** wiring `flash()`/`MaterialModel` to `flash_face` (convention
constants, IFT derivative rows, `EquilibriumResult` at C > 1, the v2 run route); Q4.A7 (legacy decision equivalence
with two-candidate rendering: C = 1 path untouched, not re-run as a Q4 test), Q4.A8 (pure-water PR FLUID/FLUID.2 at
C = 1: needs the C = 1 `single` path through `flash_face`), Q4.A9 (near-critical paths), Q4.A10 (confined
`FLUID(water)`: needs a confined phase model), Q4.A11 (R0 family scan: needs v2 records from a run); Q5.A10 (a)'s
attempt half is recorded (`root_switch(<point>, <slot>)` in `_tp`) but has no test of its own; TV, PBETA, TBETA,
π = C + 1 PH sweep, near-pure, Q8 as the brief lists.

## F5-W2a2 (LINE07-F5-W2a2): the C > 1 flash wired into `flash()` and `MaterialModel`; Q9.A4/A7 (2026-12-04)

Branch `wp/X08` from 75dd6206. Commits: 721b5e0e (catalogue `root_switch`, notice), 0a92e566 (wiring),
706a2fca (union fix), this log. Files: `phase/flash.py` (`native_flash`, `native_target`, `native_report`),
`phase/multiphase.py` (`implicit_rows`, `FaceRows`, `test_set`, `next_slot`), `methods/native.py` (`flash`,
`evaluate_root`, `keys`, `ENTRIES_READ`), `material/model.py` (native opened points), `phase/labels.py` (`label`
parses `<family>.<k>`), `verify/v2_certificate.py` (amounts in signature order), `tests/f5/test_flash_wiring.py`
(4 tests), `tests/f4/test_q9_route.py` (pass conditions run).

**Decisions** (each reversible by reverting its commit; batched for the package's reviewer pass):

- **F5-W2a2-1** `NativeProvider.flash` answers `unsupported` naming the phase service: the frozen two-phase
  `FlashResult` (VAPOR/LIQUID) cannot carry a FLUID chain and the capabilities declare `flashes = ()`. The native
  flash is `phase.flash.flash`/`native_flash` (any C, TP/PH/PS); `flash()` dispatches a `NativeProvider` there before
  any frozen-protocol call. Alternative: a FlashResult rendering of the chain (a frozen-interface change).
- **F5-W2a2-2** `flash:multicomponent` is lifted for native methods only; a delegating method keeps it (no phase-model
  face). A native flash takes the method's candidates whole; a narrower list is
  `construct_unavailable(flash_candidates:subset, F5-W2b)`. TV, PBETA, TBETA stay `flash_spec:<names>` (F5-WO1).
  `EquilibriumResult.route` gains `fixed_set` (PH/PS with 1 < π ≤ C); its `stability` is the tangent-plane report as
  a `StabilityReport` (witness = the next slot of its model, `active_tm_max` = the set's ln-f residual, claim =
  `claim_level or result`).
- **F5-W2a2-3** An opened point's signature holds the slots' renderings (`FLUID`, `FLUID.2`): for a chain's first
  slot that is its family, so every C = 1 split signature is byte-identical. Per-phase outputs `<family>.<item>` are the
  head slot's; a further slot has no output name (the verifier reads `PointEvaluation.amounts`, bitwise each
  `<label>.n` on the existing paths). Alternative: per-slot output names (a compiled-interface change; ruling needed).
- **F5-W2a2-4 (bug fix in F5-W2a code)** `_bracketed`'s union matched slots by model and composition only, so at a
  pure fluid's set change (two roots, x = (1)) it kept one slot and the PS solve stalled (PR water at 75 kPa: |r| =
  0.83 after 200 steps). It now also requires the same root. X08's C > 1 slots differ in composition: no change there
  (`tests/f5` pass).
- **F5-W2a2-5** A native composition's `entries_read` lists the record entries `parameters_from_records` reads at a
  state (`ENTRIES_READ`: critical T, P, acentric factor, `ideal_gas_cp`); `molar_mass`, identity and formation are
  composition-time reads (F4-WO4a-4).
- **F5-W2a2-6 (test reading, Q9.A4)** "validation classes differ in exactly that entry's origin": a record whose
  provenance changed is another record, so every row of W carries a different `record_sha256`. The test now asserts
  that (strictly: W's rows differ in it, others not) and compares every other member, which differ in exactly
  `critical_temperature`'s `origin`. Reviewer to confirm the reading.

**Moved pins (registered here):** the compiler closure (`compile/structure_v2.COMPILER_MODULES`) gains
`phase/multiphase.py` (the material face now reaches the N-phase flash), so `compiler_sha256` moves; no served
digest moves (surface suites pass). The message catalogue's sha moves with `root_switch`
(9fa7d4dd... -> 916efd85...), restated in the two `message_entry` fixtures (as cd428d0c did for L40).

**Gates** (battery at 706a2fca: tests/f4, f5, f6, test_f1_*, test_f3_*, test_f8_*, surface suites): 3926 passed, 28
skipped, 1 xfailed (X08.A6, F5-W2a-5), 2 failed (the two pins above, fixed in the next commit: 71/71 rerun pass);
slice_e2e PASS 8/8; registry_builtin, coverage_matrix, records_legacy_index --check clean; F0 PASS; MSG check
PASS (480 entries); ruff clean.

**Measurements.** PR-VLLE drum through `MaterialModel` (PH, specific ĥ, 101325 Pa): T bitwise `flash_face`'s
(335.1677757530086 K), signature (FLUID, FLUID.2, FLUID.3), head amount bitwise; rows against central differences
(step 1e-6 relative, floor 1e3 ulp of the output over the step): worst excess 0 (≤ 1e-6 asserted); dT/dĥ =
-9.4e-20 K/(J/kg) (π = C + 1), dT/dP = 2.77e-4 K/Pa. PR water PS at 75 kPa (Q9 turbine outlet): two FLUID slots,
T = 366.4587281305628 K, β = 0.845, 4.3 s. Q9 route (FB-04, X08's W): 3/3 pass, 77 s.

**Open (escalated; the next work order):**
- **Certificate on a native run is FAILED**: `state_point.turbine#in` (1 output) and `turbine#isen` (2 outputs) differ
  in the last bit between the solver's evaluation (fixed-set solve from the opening's slots at an earlier iterate)
  and the verifier's fresh opening at x* (flash_face's answer). A native opened point is a pure function of (opening,
  inputs), not of (signature, inputs). This is F5-W2a-5's canonical-restart question (X08.A6 / Q4.A1): it needs the
  design-lane ruling before F5-W2a3 builds it. Q9.A4/A7 do not read the certificate's verdict and pass.
- `phase_check` reports `unsupported` for C = 1 `single` labels (verifier side, ADR 0064 D7 at FLUID): F5-W2b.
- C = 1 TP on one FLUID slot gives n = 100.00000000000004 for z = 100 (ln n round trip in `_newton`'s `feasible`);
  balance checks pass at 3.1e-8; a canonical restart would also fix it.
- Left for F5-W2a3: the canonical restart (X08.A6 / Q4.A1), Q4.A7-A11, Q5.A10 (a)'s test; F5-W2b: TV, PBETA, TBETA,
  confined/solid chains, per-slot output names, `phase_check` at FLUID.

## F5-W2a3 ruling (restart)

(2026-12-04, on 06ba07ce.) **No restart of the fixed-set solve.** A history-free seed needs the flash itself: x_p = z
solves every same-model set, and a rounded seed is canonical only inside its grid cell. Each defect is fixed at
source.

**R1, X08.A6.** Forward `run_trials` takes k and the starts from the reference normalised two and three times.
`_starts_of` takes them from `_x(slots[0])` normalised once, so the reversed list need not be a bitwise permutation.
"First least wins" also breaks tm ties (tm is flat at a minimum) by position. Change: the `reverse_trials` flag passes
through `_test` and `tangent_plane` to `run_trials`, which evaluates its job list (built as now) reversed under the
flag and returns outcomes and per-trial records in job-list order. Delete `_starts_of`. Forward is unchanged: a byte
no-op.

**R2, certificate (settle).** `MaterialModel.settle(point, inputs)` acts on native opened points only (else None). It
runs `_flash` exactly as `open` does (cold, forward trials, the point's T box). If the rendering equals
`_signatures[point]`, it sets `_faces[point] = (_bits(inputs), face)` and pops `_cache` and `_solved`; otherwise it
changes nothing. `_Run.converged` settles every PHASE_SET point at `point_inputs(point, result.x)` before today's
loop. Reported values become the flash at x*, seeded by D1's opening (least-G single phase at the feed): a function of
the inputs alone. Check (2) recomputes exactly that: **no check changes**. Cost: one flash per native point per
converged state (4.3 s at Q9 PS). No re-test: check (1) already judges these values.

**Rejected.** (a) per `evaluate` needs that seed and drops the frozen set. (b) costs nothing, but it puts the openings
into the certificate's input (a schema addition) and makes check (2) compare the solver with itself. It leaves A6
open; it is the fallback if R2's cost is refused. (c) cannot tell a path's last bit from a changed record's: a relaxed
check.

**C = 1:** legacy untouched; native values at x* move by ulps.

**Acceptance.**
- A1: drop `_A6_MISS`. MG-LL, both MG-VLLE PH points, PR-LL and PR-VLLE give identical labels and bitwise-permuted
  states, and Q4.A2's scan holds. On a miss: record the first differing `tangent_plane` outcomes, keep the xfail,
  stop.
- A2: on `test_q9_route`'s run, every `state_point.*` is 0.0 with equal signatures, via the opening branch. No check
  FAILED. The unsupported set equals 706a2fca's (listed). Model test (PR-VLLE drum, Q9 PS): open at A then settle at B
  equals a fresh open at B bitwise; one flash per point (counted).
- A3: F0 PASS, slice_e2e 8/8, legacy fixtures, surface suites (no digest move) and the battery pass. Only native x*
  values move, each registered.
- A4: `verify/` unchanged.

**Not established.** Mid-attempt values still depend on the opening (fix D7's "pure function" docstring). Order
independence holds for the registered trials only. The verdict stays UNVERIFIED until F5-W2b.

**Open, with defaults.** (preference) A disagreeing settle is ignored; check (2) reports it. (preference) TP at π = 1
sets n = z bitwise, in its own DECISION commit. (preference) R2 enters ADR 0064 D4 at acceptance.

## F5-W2a3 (LINE07-F5-W2a3): the ruling's R1, R2 and TP n = z (2026-12-04)

- **F5-W2a3-1 (R1, X08.A6).** `run_trials(..., reverse=)` builds its job list as before (start-major, then model),
  evaluates it last job first under the flag and returns the outcomes in job-list order; `tangent_plane` takes
  `reverse_trials` and passes it on; `_test` passes its flag; `_starts_of` is deleted. A reversed report now carries
  the registered trial set (`F5-trials-v1`), not `test-double`. The one-component branch (`enumerate_roots`) has no
  trial list and is not reversed. Evidence: the five X08 fixtures (MG-LL, MG-VLLE third and two-thirds, PR-LL,
  PR-VLLE) dumped as `repr(FaceFlash)` before and after: forward byte-identical; reversed byte-identical to forward
  (signature, slots, T, the whole stability report). X08.A6 now runs all five without the xfail (0 ulp; the miss was
  2 ulp in x_A at MG-VLLE third). `compiler_sha256` moves (phase modules are in the closure); no served digest.
- **F5-W2a3-2 (R2, settle).** `MaterialModel.settle(point, inputs)`: `None` unless the point is a native opened one
  (`_faces`); runs `_flash` as `open` does; on an equal rendering sets `_faces[point] = (_bits(inputs), face)` and
  pops `_cache`, `_solved`; returns the flash's result. `_Run.converged` settles every PHASE_SET point at
  `point_inputs(point, result.x)` in a loop before the closure loop. DECISION (the ruling is silent): a flash that
  raises `DomainError` at x* is treated as a disagreeing settle (changes nothing, `None`; check (2) reports it).
  Evidence: Q9 route run, `state_point.turbine#in` 1 -> 0 and `turbine#isen` 2 -> 0 differing floats, every
  `state_point.*` pass at 0, no check fails, verdict FAILED -> UNVERIFIED; the 18 unsupported checks unchanged
  (phase_check at C = 1 `single`, listed in `test_q9_route`). Model test `tests/f5/test_settle.py` (PR-VLLE drum PH,
  Q9 outlet PS): open at A, evaluate at B = A with ĥ or Ṡ times (1 + 1e-7), settle at B equals a fresh open at B
  bitwise (values, rows, amounts, T, signature), one `native_flash` per settle. Without the settle, 3 (drum) and 4
  (PS) of the values at B differ from the fresh open (max |d| 4.7e-9 and 4.7e-10 on the flows). Settle cost: 14.8 s
  (drum PH), 4.4 s (Q9 PS); the Q9 session 19.1 s -> 24.0 s.
- **F5-W2a3-3 (DECISION, the ruling's default: TP at π = 1 sets n = z bitwise).** `_newton` at TP with one slot
  returns the feed's amounts as the slot's (the iteration is unchanged; only the ln n round trip's last bit goes).
  Q9 inlet (X08 water, FB-04 T_in, P_in): n 100.00000000000004 -> 100.0 for z = 100 (`test_settle`). The five X08
  fixtures are byte-identical (forward, and reversed equal to forward). Only native methods reach `_newton`; the C = 1
  legacy path does not import `phase/multiphase.py`. Reversible by reverting this one commit.
- **F5-W2a3-4 (docstring).** `material/model.py`'s exact-cache paragraph (D7) no longer says every point's result is
  a pure function of the key: a native opened point's mid-attempt values depend on the opening (the ruling's "Not
  established"); `settle` makes the converged state's values a function of the inputs alone.

**Gates (F5-W2a3, at 7eb721a8; log `~/.cache/line07/x08-w2a3.log`):** tests/f4, f5, f6, test_f1_*, test_f3_*,
test_f8_*, surface suites: 3935 passed, 28 skipped, 0 xfailed, 0 failed (06ba07ce: 3928 + 1 xfailed; +7 = A6's
xfail now passing, A6 two-thirds, `test_settle` 4, Q9 R2 1); slice_e2e PASS 8/8; registry_builtin, coverage_matrix,
records_legacy_index --check clean; F0 PASS (M1-M9); ruff check and format clean; `git diff 9bd65d5c --
src/openflowsheet/verify/` empty. No served digest moved (surface suites pass); `compiler_sha256` moves (phase and
material modules are in the closure). Not done here: R2 into ADR 0064 D4 (at acceptance); Q4.A7-A11, Q5.A10 (a)
(F5-W2a4); the verdict stays UNVERIFIED until F5-W2b (`phase_check` at FLUID).

## F5-W2a4 (LINE07-F5-W2a4): Q4.A7, A8, A9, A11 and Q5.A10 (a)'s attempt level (2026-12-05)

Branch `wp/X08` from aa86aa48. No `src/` change.

- **F5-W2a4-1 (FINDING, Q5.A10 (a) attempt level; the assertion and the code disagree; controller unchanged).**
  `tests/f5/test_fluid_roots.py`: `cubic.pr-v1` on record W, a TP point opened at T_sat − 5 K (root 0,
  liquid_like) and moved to T_sat + 5 K = 379.52605110843489 K, 101 325 Pa. What runs and passes: the held root is
  kept at the iterate (`_solved` root 0); the closure's test there (`MaterialModel.stability`, `test_set`) fails with
  W = (1.0,) on root 2 (vapour_like), witness id FLUID.2, tm* = −0.17716817335703428; (g_V − g_L)/(RT) from the
  method's roots (g = h − T s) = −0.17716817335702992, |d| = 4.4e-15 ≤ 1e-12 (ln φ_V − ln φ_L: |d| = 5.6e-17); the
  composition-only rule (`root_rule=False`) passes with no witness. `flash_face` warm-started from the held slot
  records `root_switch(pt, FLUID)` and closes on root 2, count 1, no witness; the cold opening (`MaterialModel.open`)
  at the same state opens on root 2 directly and records nothing. What disagrees (strict xfail in the same file):
  `phase.contract.solve` on a one-point compiled block (unknowns T, n_F; rows T − T_spec, n_F − FLUID.n; start
  T_sat − 5 K) gives `attempt 0 [(phase_set, pt, FLUID)] opened initializer; newton CONVERGED after 1 iterations;
  converged`, outcome CONVERGED, closure tm_min = +0.17716817335703428, witness None, face roots [2], records ():
  the closure's settle (F5-W2a3 R2, `contract.py:383-385`) re-flashes cold at x*, the rendering {FLUID} equals the
  signature, so the face becomes the vapour-like root before `stability` runs. No attempt fails, no `root_switch` is
  recorded. With the settle made a no-op (probe, not committed): `attempt 0 ... terminal: active_set_cycling(
  phase_set:pt:FLUID; inadmissible(pt, FLUID))`, outcome ACTIVE_SET_CYCLING, closure witness FLUID.2, tm_min
  −0.17716817335703428: the witness fails the attempt, but the kernel's signature is the frozen one ({FLUID}: a root
  is not a coordinate of the signature), `decide` sees a repeated signature, and `_reopen` would not reopen an
  unchanged point. So the attempt loop has no route for Q4.R6's "the next opening records `root_switch`": the root
  switch happens either silently in the settle (today) or not at all. Line 635 (`_tp`) switches inside the flash,
  before its test, but only on a warm start, which no caller passes (`native_flash` opens cold). For the design
  lane: either the settle refuses a root change (the rendering compares equal but the held roots differ) and the
  restart rule treats a root switch at an unchanged rendering as a reopen of that point, or Q5.A10 (a) is restated
  to the settle's behaviour. Default if unruled: the xfail stays (strict), nothing in `src/` changes.
- **F5-W2a4-2 (DECISION, Q4.A8: the flash's T box).** `tests/f5/test_fluid_labels.py` calls `flash_face` with the
  method's T box (`describe().domain["T"]` = (200, 1000) K), as `native_flash` does, not `flash_face`'s default
  (150, 1500) K. The PH bisection's path depends on the box: with the default box the β = 0.5 flash gives n =
  0.49999999999999994 and 0.5000000000000001 (masses 0.009007633999999999 and 0.009007634000000002, not bitwise);
  with the method's box n = 0.5 and 0.5, masses 0.009007634 bitwise equal. Q4.A8 names the method, so its box is
  the reading. Q4.A8 numbers (H = h_L + β(h_V − h_L) from PR-WSAT's registered h_L, h_V): β = 0.25: n_L, n_V =
  0.7500000000000001, 0.24999999999999994; β = 0.5: 0.5, 0.5; β = 0.75: 0.25000000000000006, 0.75; x = 1.0 bitwise
  in every phase; FLUID liquid_like, FLUID.2 vapour_like at all three, the pair's deciding key `v_hat` (no flag);
  T − T_sat = 1.1e-13 K. Mutation (mass, v̂ dropped): the liquid-like phase is FLUID.2 at β = 0.25 and FLUID at
  0.75; at β = 0.5 x and mass tie. Each PH flash takes 7 to 9 s (the bisection to 1e-12 T over the box).
- **F5-W2a4-3 (DECISION, Q4.A9's step counts and the split double).** T_c = 647.096 K, P_c = 22 064 000 Pa (W's
  PR inputs). Path 1: 1.13 P_c, T = (0.93 + 0.005 k) T_c, k = 0..30, 31 TP flashes each warm-started from the
  previous closure's slots: {FLUID} at all 31, one root (index 0) throughout, no `root_switch` or `relabel` record,
  character liquid_like for k ≤ 17 and vapour_like from k = 18 (T = 1.02 T_c). Path 2: 0.9 P_c, H from h(0.9 T_c)
  to h(1.05 T_c) on root 0 (compressed liquid to superheated vapour) in 8 equal steps, 9 PH flashes (the slots of
  the previous closure passed as `warm`; PH's bracket opens cold, so warm only carries the labels): counts
  [1, 1, 1, 1, 2, 2, 2, 1, 1], every consecutive pair equal or adjacent (`phase.contract.adjacent`), first
  liquid_like, last vapour_like (a 41-point probe gave 1 → 2 at step 17, 2 → 1 at step 32, 239 s; 9 points keep the
  test at 40 s). Mutation: `SplitDouble` declares the same face `split`, VAPOR and LIQUID being the roots with
  Π ≤ and > `LIQUID_LIKE_ABOVE` (the method's rule). On path 1 the warm flash raises `FlashError` at k = 18 (the
  held LIQUID root is absent from LIQUID there), the cold flash gives {VAPOR}: {LIQUID} x18 then {VAPOR} x13, and
  {LIQUID} → {VAPOR} is not adjacent (two count steps): a non-adjacent restart. A warm `FlashError` read as "the
  attempt restarts" is the double's reading, not a controller run.
- **F5-W2a4-4 (DECISION, Q4.A11's records; Q4.A7's pointer).** `tests/f5/test_family_scan.py`. The records: every
  JSON file of two real v2-compiled bundles (Q9's FB-04 on record W, `cubic.pr-v1`, `single`; the slice's FB-04
  revision `benchmarks/f5/fb04/revision.json` on `composed.iapws95-v1`, `split`, run in-process under
  `F6-compiled-v1`) and the attempt records of the Q5.A10 (a) one-point run. Not scanned: `registry-snapshot.json`
  (the registry's vocabulary names every family; it is no run's record). Each method's fluid model is read from
  `describe_method()`. Rules: a `single` record names no VAPOR or LIQUID phase, a `split` record no FLUID; no
  `liquid_like`, `vapour_like` or `character` in a string naming a phase or under a signature, label, fingerprint or
  phase_set key (a character elsewhere in a record is not an id; none occurs). Result: q9 10 records, 46 phase
  strings; fb04 10 records, 10 phase strings; attempts 1 record, 2 phase strings; 21 records, 0 problems. Mutation
  controls: each rule rejects a record built to break it. The slice's own bundles are scanned by the same function
  from the command line (`python tests/f5/test_family_scan.py <bundle> <fluid model>`) at the gate below. Q4.A7 is
  E-F5-1's test `tests/f5/test_dispatch.py::test_e_f5_1_the_corpus_decides_identically_under_v3` (F0's corpus of
  two-candidate legacy points under v3 decides bit for bit as under its registered policy); no copy is added.

**Gates (F5-W2a4, at 6846afb6; log `~/.cache/line07/x08-w2a4.log`):** tests/f4, f5, f6, test_f1_*, test_f3_*,
test_f8_*, surface suites: 3946 passed, 28 skipped, 1 xfailed (F5-W2a4-1, strict), 0 failed (aa86aa48: 3935; +11 =
`test_fluid_roots` 2, `test_fluid_labels` 7, `test_family_scan` 2); slice_e2e PASS 8/8; the slice's 3 v2 bundles
scanned by `tests/f5/test_family_scan.py` with 0 problems (27 v1 bundles under its work tree skipped, no
revision.json); registry_builtin, records_legacy_index (153 records), coverage_matrix --check clean; F0 PASS
(M1-M9); ruff check and format clean; `git diff aa86aa48 -- src/` empty (so no served digest or compiler hash moves).
Open for the design lane: F5-W2a4-1 (the attempt loop has no route for a root switch at an unchanged rendering).
Next work orders (not this one): F5-W2a5 (Q4.A10), then F5-W2b.

## F5-W2a5 (LINE07-F5-W2a5): Q4.A10, the confined `FLUID(water)` slot chain (2026-12-05)

- **F5-W2a5-1 (DECISION, how a face declares a confined model).** A face may declare `supports` (model -> the
  components it holds; default every component). A model's name is its chain head's rendering, as `SOLID(<k>)`'s
  already is: `labels.label` now parses `<FAMILY>(<qualifier>)[.k]`, and `labels.chain_head(family, support,
  unconfined)` gives Q4.R8's head (equal supports: unqualified; one-component proper subset: `<FAMILY>(<cid>)`; a
  several-component one is refused `construct_unavailable(confined_support:<family>:several, F5-W2b)`, its own local
  trial is not built). `flash_face` checks every fluid model's name against that head and refuses a second
  unconfined model of a family (`ValueError`, Q4.R8); `candidates_of` takes a family's first `PhaseModel` as its
  unconfined model and a further one as a confined chain (same refusal). Solid models keep their refusal.
  **Label order:** `PhaseId.sort_key` (ADR 0062 D6): within a family no qualifier first, so `FLUID` < `FLUID(water)`;
  Q4.R3 orders slots within one family and qualifier only, so across chains D6's order is the one that applies.
  Alternative: a `support` field on the evaluator protocol (frozen interface) or names free of the head. Reversible
  by: reverting the F5-W2a5 slot-chain commit.
- **F5-W2a5-2 (DECISION, the flash over per-slot supports).** `multiphase._newton`: the unknowns of slot p are
  ln n_{p,i} over the feed's support within the model's; each equality row pairs (p, i) with the first slot holding
  i; the TP balance scaling and the amounts run on a (pi, cs) grid with -inf (amount +0.0, `exp(-inf)`) where a slot
  holds nothing. `_substitution` sets ln φ = +inf outside a confined slot's support (1/φ = 0 in Rachford-Rice). The
  opening takes only models holding the whole feed; `_test`'s reference is the first unconfined slot. With every
  support full the arithmetic is the old one operation for operation. `implicit_rows` refuses a confined slot
  (`construct_unavailable(implicit_rows:confined, F5-W2b)`): Q4.A10 is TP on the face; the native `flash()` path
  needs those rows only when a composed method declares a confined model, which none does.
  Evidence (C3): the five X08 fixtures (MG-LL, MG-VLLE third and two-thirds, PR-LL, PR-VLLE), forward and
  reversed, dumped as `repr(FaceFlash)` at f247c45d (stash) and after: `cmp` identical, sha256 15ca22d7...b2fa,
  36 104 bytes both.
- **F5-W2a5-3 (DECISION, the confined scalar test).** `stability.tangent_plane` gives a one-component confined fluid
  model `<FAMILY>(<k>)` Q5.R2's scalar test tm = ln φ_k(pure, least-Gibbs root) − d_k (Q4.R8: its own μ), in the
  report's `solids` tuple (now "the scalar tests"), witness trial `pure_phase` (a pure solid keeps `pure_solid`),
  counted exhaustive for the claim. The trials skip confined models. Alternative: a separate report field (moves
  the report's shape for every method). Reversible by: reverting the slot-chain commit.
- **F5-W2a5-4 (DECISION, Q4.A10's method and its T_d search).** `tests/f5/x08_methods.ConfinedWaterMethod`
  (test-only): FLUID the ideal gas (ln φ = 0, Π = 1), `FLUID(water)` with ln φ_w = ln P_sat − ln P and NaN outside
  its support, R = 8.314 462 618 (the ruling's), a nominal v = 1.8e-5 m³/mol (Π = 10) read only by the order key and
  ρ, h and s unregistered (NaN); `composition_free_k` declared (the ideal gas's ln φ is composition-free).
  `tests/f5/test_confined.py`: T_d's closed form − 317.103 397 758 = −2.9e-10 K; at T_d − 0.01 K the signature is
  `FLUID+FLUID(water)` (record `stage: FLUID(water) from pure_phase`), the water slot's N2 amount `+0.0` bitwise,
  characters vapour_like, liquid_like; at T_d + 0.01 K `FLUID`. tm_w against the feed (the opening's slot,
  `test_set`): −4.862261025020409e-4 and +4.8619543674321974e-4, each 4.4e-16 from the closed form (bound 1e-12);
  `fail` with witness `pure_phase` W = (1.0, 0.0) below, `pass`/`exact` above. T_d by bisection on the phase count
  to adjacent doubles, each flash warm-started from the last two-phase closure (a path's continuation; Q4.A10 does
  not say warm or cold): −1.851e-10 K from T_d (bound 1e-9; the τ_β = 1e-12 removal of the vanishing slot,
  n_w ≈ 0.0054 mol/K × δT). Reversible by: reverting the test commit.
- **F5-W2a5-5 (FINDING, for the design lane; Q4.A10's boundary on a cold flash).** A cold flash (no warm slots)
  adds the water slot only at tm_w < −τ_tm, so its phase count changes at T_d − τ_tm/(dtm_w/dT) = T_d − 2.0567e-7 K
  (measured −2.0567205e-7 K; dtm_w/dT = L/(R T_d²) = 0.0486 /K), 200 times Q4.A10's 1e-9 K. Between there and T_d
  the cold point is {FLUID} with `pass` and tm_w in (−1e-8, 0) (`near_threshold` in the band). Q4.A10's "floor
  ~1e-13 K" reads the boundary as tm_w's sign; the warm-continued count meets it, the cold count cannot by τ_tm's
  construction. Pinned by `test_q4_a10_cold_boundary_finding`. Question: is Q4.A10's boundary the continued count
  (as built), or should the ruling state that a cold flash's boundary sits τ_tm/|dtm/dT| inside?
- **F5-W2a5-6 (DECISION, Q4.A10's mutation control).** The water model declared unconfined (support {water, N2})
  is a second unconfined model of FLUID, which Q4.R8 does not allow ("one unconfined phase model per method"), so it
  is refused rather than run: `flash_face` raises `ValueError` naming the head its support gives (`FLUID`), and
  `candidates_of` on a stand-in description refuses the same pair while giving `FLUID+FLUID(water)` for the confined
  declaration (`test_q4_a10_mutation_unconfined`). A label derived from the model's name instead of its declared
  support would render `FLUID(water)` and fail the test. Alternative: let the unconfined water model run as a
  further FLUID slot (outside Q4.R8). Reversible by: reverting the mutation commit.

**Gates (F5-W2a5, at d87e5972; log `~/.cache/line07/x08-w2a5.log`):** tests/f4, f5, f6, test_f1_*, test_f3_*,
test_f8_*, surface suites: 3954 passed, 28 skipped, 1 xfailed (F5-W2a4-1, strict), 0 failed (f247c45d: 3946; +8 =
`test_confined`); slice_e2e PASS 8/8; family scan 3 v2 bundles, 0 problems; registry_builtin, records_legacy_index
(153 records), coverage_matrix --check clean; F0 PASS (M1-M9); ruff check and format clean; `git diff f247c45d --
src/openflowsheet/verify/` empty. C3: the five X08 fixtures byte-identical (F5-W2a5-2). `compiler_sha256` moves (the
phase modules are in the compiler closure); no served digest moves (`test_t08_w2_surface_digest` passes unchanged).
Open for the design lane: F5-W2a5-5 (Q4.A10's boundary on a cold flash), F5-W2a4-1. Next work order: F5-W2b.

## F5-W2b (LINE07-F5-W2b): TV, PBETA, TBETA; binary PH at π = C + 1; the sweep; near-pure (solver half) (2026-12-05)

- **F5-W2b-1 (DECISION, how `flash_face` takes the new specs).** `form` widens to `Form` = TP, PH, PS, TV, PBETA,
  TBETA. PBETA takes `pressure` and `value` = β; TV and TBETA take `pressure=None`, the new keyword `temperature` and
  `value` = V (extensive, m³, for the amounts z) or β. β is the amount fraction of the slots of the phase model named
  by the new keyword `phase` (`"VAPOR"`; under `split` a model is a chain, so PBETA(LIQUID) sums LIQUID, LIQUID.2).
  The free P is bracketed in the new keyword `p_box` (default 1e3 to 1e8 Pa); the free T in `t_box`. Every existing
  call is unchanged (positional order, defaults), and the TP, PH, PS paths run operation for operation as before.
  Spec-row scales (ADR 0063 D6 names none for V and β): (Σ n_p v_p − V)/V and (n_phase − β n)/n, constants, so the
  Jacobian stays exact. `_newton`'s free variable is T (PH, PS, PBETA) or P (TV, TBETA), its column d_t or d_p, the
  step clamp 5 % of it as for T; `_At` gains ln φ's d_p and v's d_t, d_p, d_n.
- **F5-W2b-2 (DECISION, where the β = 0 incipient phase goes).** `FaceFlash.incipient: Slot | None` (default None,
  `repr=False`), its `n` the composition W (Σ W = 1), its label the next of its chain after the closure; it is not in
  `slots` or the signature (amount +0.0, no ordering key). `repr=False` keeps the five fixtures' `repr` bytes. Solved
  in ADR 0064 D1's form: unknowns ln W_i, rows ln W_i + ln φ_i(W) − ln f_{r,i} (r the first bulk slot holding i, no
  normalisation in the row) and Σ W_i − 1 in the spec row's place, no balance contribution. β = 1 is the same with the
  other phase incipient. The bracket at β* = 0 (1) counts the phase absent (alone) as below (above), collapses onto
  the boundary (1e-12 relative, as PH), and takes the other side's one extra slot as the seed; anything but one extra
  slot is a `FlashError`.
- **F5-W2b-3 (DECISION, `SPECS` stays).** No spec names or quantity kinds exist for V and β(<phase>)
  (`material/model.py` `SPEC_KINDS` holds T, P, h, s; ADR 0062 D2's kinds are the design lane's), so `SPECS` and
  `spec_form` are unchanged and `flash()`/`MaterialModel` keep refusing these pairs (`flash_spec:<names>`, typed).
  `implicit_rows` refuses the three forms: `construct_unavailable(implicit_rows:<form>, F5-W2c)`. Finding F5-W2b-F1:
  the `flash_spec` refusal still names foundation F5-WO1; F5-W2c, which wires the forms, should name the spec
  vocabulary and retarget it.
- **F5-W2b-4 (DECISION, what the new forms refuse).** A bracket at an interior spec (TV, or 0 < β < 1) that
  collapses onto a set change (π = C + 1 on the free variable; for C = 1 TV at P = Psat(T)) is refused
  `construct_unavailable(flash_face:<form>:set_change, F5-W2c)`: the union-and-lever start of PH has no V or β form
  yet. A warm start for the new forms is refused `flash_face:warm:<form>` (F5-W2c). Neither occurs in X08.A10.
- **F5-W2b-5 (DECISION, X08.A10's mutation switch).** `x08_methods.ActivityMethod(poynting=True)` and
  `mg(poynting=...)`: the liquid's Poynting volume `_vp` is `_vl` itself (the same array, so every default evaluation
  is the old arithmetic) or zeros; ln φ^L, its d_t, d_p and h^L lose v_c(P − P_r) together (Gibbs-Helmholtz); v^L stays
  Σ x_c v_c. Test-only.
- **Evidence (tests/f5/test_flash_specs_w2b.py, all on MG, worst relative error vs Ref).** X08.A10: PBETA T 0.0,
  y_A 1.9e-16; mutation T = 347.66421698080626 K (0.0 off the generator's; 1.88e-4 off the registered T, 1.9e4
  tolerances); TBETA P 2.0e-16, x_A 4.2e-16; TV P 2.0e-16, x_A 2.1e-16, y_A 2.5e-16, β_V 4.2e-16 (one set from the
  P bracket). PBETA and TBETA converge in 1 Newton step from the collapsed boundary. X08.A11 (Q1.A3): |ΔT| = 0.0 K,
  Δβ_V = 0.22607414174480808 (Ref 0.22607414174480812), Σ_p n_p h_p closure 3.9e-16 and 3.0e-16 relative.
  X08.A12 (Q1.A4): 200 cold PH flashes (none failed, no warm continuation used): min step −5.7e-14 K, max step
  1.584 K, 105 points within 1e-9 K of T3 (104 consecutive equal pairs; Ref 104.8). X08.A13 solver half: T 0.0, β_V
  1.1e-16, x_A 8.3e-16, y_A 1.3e-15. `implicit_rows` refuses TV, PBETA, TBETA typed. C3: the five fixtures forward
  and reversed, `repr(FaceFlash)` at de5a01f4 and after each commit: `cmp` identical, sha256
  dc6291a92344db8c9061f3c8df68b07de6eadf657526dbd58c3853802f2e1962, 35 894 bytes.
- **F5-W2b-F2 (FINDING, cost).** X08.A12 takes 342 s serial (200 PH flashes × about 39 bracket TP flashes); tests/f5
  was 326 s before it. Default: keep the 200 cold points (the assertion's own count). Options for the design lane: a
  per-sweep TP cache in the bracket (a solver change, own work order) or a marker that CI runs on one leg.
- **Gates (b5c536eb, `run.sh x08-w2b`, log `~/.cache/line07/x08-w2b.log`).** pytest (tests/f4, f5, f6, test_f1/f3/f8,
  the surface suites) 3962 passed, 28 skipped, 1 xfailed (F5-W2a4-1, strict), 0 failed (de5a01f4: 3954; +8 new);
  slice_e2e PASS 8/8; registry_builtin, records_legacy_index (153 records), coverage_matrix --check clean; F0 PASS
  (M1-M9); ruff check and format clean; `git diff de5a01f4 -- src/openflowsheet/verify/` empty; C3 identical (above).
  No served digest moves (`test_t08_w2_surface_digest` passes unchanged); `compiler_sha256` is expected to move
  (`phase/multiphase.py` is in the compiler closure), not measured on its own. `SPECS` unchanged (F5-W2b-3). Open for
  the design lane: F5-W2b-F1 (spec vocabulary for V and β), F5-W2b-F2 (A12's cost), F5-W2b-4's refusals. Next work
  order: F5-W2c.

## F5-W2c (LINE07-F5-W2c): the verifier at FLUID (C = 1 `single`); X08.A13's verifier half (2026-12-05)

- **DECISION F5-W2c-1 (the verifier's root identity at a `single` method).** A FLUID label does not name a root, and
  `evaluate_phase` refuses a state with more than one real root (`root_ambiguous`), so the verifier needs the state's
  root per slot and its own enumeration of the others. Chosen: `PointEvaluation.roots` (new, default `()`; a native
  opened point's slots' held roots, `material/model.py` `_evaluate_face`) is handed to `PhasePoint.roots` by
  `verify/v2_certificate.py`; `phase_check` evaluates the method's face (`face.evaluate`, the `methods.phase_model`
  protocol that `verify/tangent_plane.py` already reads; no import of `phase/`) once at (T, P), takes each active
  slot on its root, and runs the C = 1 test over every other present root (`root[<k>]`), skipping a root within
  `TAU_SAME_ROOT` = 1e-6 in ln v of an active one (the solver's `TAU_COMP` same-root rule, restated). `equilibrium` at
  π = 2: ln φ(FLUID.2's root) − ln φ(FLUID's). `split` is operation for operation the same: its gate has the same
  truth value, `answer` is called in the same order (now through a generator `_stability` drains). Rejected: picking
  the least-Gibbs root as the active one (stability would then pass by construction, and a TP point's held metastable
  root would go uncaught); matching the root by the state's Ḣ (the spec row would pass by construction). A `single`
  method without a face, or a state without roots, is `unsupported` (none exists today). Reversible by reverting the
  commit.
- **C1 (Q9 route, `tests/f4/test_q9_route.py` R2).** The 18 rows evaluated, none `unsupported`, verdict VERIFIED.
  `feed#feed` (TP, one root): signature, amounts 0, balance 0 (tol 3.1e-8) pass; equilibrium, spec n/a; stability pass
  (no other root). `turbine#in` (PH, one root): pass, pass, 4.26e-14, n/a, spec −5.82e-10 W (tol 1.97e-2), stability
  pass (no other root). `turbine#isen` (PS, π = 2, roots 0 and 2): pass, pass, 0, equilibrium −3.31e-15 (tol 1e-10),
  spec 3.98e-13 W/K (tol 5.37e-5), stability pass, tm* 3.098 (the middle root). New `tests/f5/test_phase_check_fluid.py`
  (X08 W on `cubic.pr-v1`, 101 325 Pa, T_sat ∓ 5 K and the wet midpoint): one slot passes (tm* 0.183 at T_sat − 5 K);
  two slots pass (equilibrium −8.99e-15, spec −1.46e-11 W, tm* 2.862); the point opened on the liquid-like root and
  evaluated at T_sat + 5 K (held root, claim `exact`) fails `stability`, witness root[2], tm* −0.1772; mutations: the
  vapour root's ln φ lowered by 1 fails `stability` (control at 0 passes), the middle root's by 10 at the wet point
  fails `stability` alone; 1e-3 mol/s moved between the slots fails `spec` alone.
- **DECISION F5-W2c-2 (X08.A13's verifier half moves to F5-W4).** What the verifier runs on a native C = 2 MG-NP point
  today: (a) `verify/v2_certificate.py`, the native run's certificate, imports neither `verify/split_checks.py` nor
  `verify/table_kit.py`; the legacy `temperature_degenerate` rows (`degenerate_split_rows`, `is_temperature_degenerate`)
  are reached only by the v1 route (`verify/certificate.py` → `verify.table`), which needs the provider's two-phase
  `flash` (a `NativeProvider`'s answers `unsupported`, F5-W2a2-1); (b) MG is a test-only face (`x08_methods.mg`), no
  composition and no run, so no certificate exists; (c) the narrowest route, `phase_check` on the solver's answer
  (`flash_face` at MG-NP, the face seen through the provider shape `phase_check` reads), returns six `unsupported`
  rows, reason `phase_check: C = 2, split, labels ('VAPOR', 'LIQUID')`, none `temperature_degenerate`. The independent
  PH split at C = 2 is therefore F5-W4's `phase_check` at C > 1 (X08 §12 row 5): not built here.
  `tests/f5/test_flash_specs_w2b.py::test_x08_a13_near_pure_verifier_half` is a strict xfail `not_yet_built(F5-W4)`:
  it asserts no `temperature_degenerate` (holds today) and all six rows `pass` on the solver's split (fails today on
  the C = 2 gate, checked with `--runxfail`). For F5-W4: Q1.A7 on MG-NP needs either a composed MG method or
  `phase_check` reading a face; the test's `SimpleNamespace` provider shape is the stand-in.
- **F5-W2c-F1 (FINDING, pre-existing).** `ruff check .` and `ruff format --check .` flag one file,
  `docs/derivations/scripts/x08_reference.py` (c15a5a25, the X08 registration's generator: UP035, N802, N818, format);
  `src tests scripts` are clean. Not touched here (a specifier's file); the W2b gate's ruff scope did not include it.
- **Gates (3a1d1113, `run.sh x08-w2c`, script `~/.cache/line07/x08-w2c.sh`, log `~/.cache/line07/x08-w2c.log`).**
  pytest (tests/f4, f5, f6, test_f1/f3/f8, the surface suites) 3968 passed, 28 skipped, 2 xfailed (F5-W2a4-1 and the
  new A13 verifier half, both strict), 0 failed (ca2408bd: 3962 passed, 1 xfailed; +6 new passing, +1 xfail);
  slice_e2e PASS 8/8 (S-2 VERIFIED, 39 checks, none failing); registry_builtin, records_legacy_index (153),
  coverage_matrix --check clean; F0 PASS (M1-M9); ruff check and format clean on src, tests, scripts (F5-W2c-F1).
  C3: `git diff ca2408bd -- src/openflowsheet/phase/` empty; `tests/f5/test_phase_check_c1.py` unchanged and passing;
  `test_t08_w2_surface_digest` passes unchanged (no served digest moves). `compiler_sha256` moves as expected
  (`material/model.py` is in `COMPILER_MODULES`): 8a7dffd7…a7c4 → 6b099b1f…0a7. Next work order: F5-W2c2.

## F5-W2c2 (LINE07-F5-W2c2): `implicit_rows` for confined slots and for TV, PBETA, TBETA; refusal owners (2026-12-05)

- **F5-W2c2-1 (DECISION, the rows over per-slot supports).** `multiphase.implicit_rows` takes `_newton`'s layout
  (F5-W2a5-2): the unknowns of slot p are ln n_{p,i} over the feed's support within the model's; each equality row
  pairs (p, i) with the first slot holding i; the balance row of i has a column for each slot holding i; the spec row
  restricts each slot's columns to its support; `FaceRows.amounts` is +0.0 outside a slot's support. With every
  support full the assembly is the old one entry for entry (row order, values, accumulation order), so J_u and J_θ and
  the solve are the old ones. The refusal `implicit_rows:confined` (foundation F5-W2b) is gone. Reversible by
  reverting the commit.
  **Does `MaterialModel` reach it?** No, not today: `_carries` reads the face's `supports`, and no face in `src/`
  declares one (`grep supports src/openflowsheet` finds only `multiphase._carries`; `methods/description.py`'s
  `PhaseModel.support` is not wired to a face). Only the test-only `x08_methods.ConfinedWaterMethod` declares a
  confined model, and it is reached through `flash_face` alone. A composed method declaring a confined model (X21's
  free water) would reach the rows through both callers (`phase/flash.py`, `material/model.py`) unchanged.
  Evidence (C1, `tests/f5/test_implicit_rows_w2c2.py::test_confined_rows_against_central_differences`): Q4.A10's
  {FLUID, FLUID(water)} at T_d − 0.01 K, 1e5 Pa, z = (0.1, 0.9); the rows against Richardson central differences of
  `flash_face` in z_w, z_N2, T and P (step 1e-6 relative): max relative error 3.06e-10, no vanishing entry; the water
  slot's N2 row is +0.0 bitwise.
  C3: `repr(FaceFlash)` of the five fixtures (forward, then reversed) sha256 dc6291a9…1e2962, 35 894 bytes, `cmp`
  identical to 7e5b4f8c. `FaceRows` bytes (`temperature`, `amounts`, `residual`, 672 bytes, sha256 0ca1d674…82f8)
  `cmp` identical to 7e5b4f8c at six states: `test_flash_c1.py:206`'s three C = 1 water states reach only the legacy
  `solve_fixed_set`, never `implicit_rows`, so their three regions on the native PR water face (`cubic.pr-v1` over
  `x08_lock(("W",))`): superheated PH at 623.15 K, 3 MPa; wet PH and wet PS at 75 kPa (π = C + 1 at C = 1);
  subcooled PH at 300 K, 1e5 Pa; plus TP at MG-LL and PH at MG-VLLE third (π = C + 1 at C = 2). Dump script:
  `c3_dump.py` (kept in the work order's scratchpad; recorded in the report).
- **F5-W2c2-2 (DECISION, the rows for TV, PBETA, TBETA and the incipient slot).** `implicit_rows` gains two keywords,
  `phase` (PBETA's and TBETA's phase model) and `incipient` (`FaceFlash.incipient`); positional use is unchanged.
  `FaceRows` gains `pressure` (dP/dθ) and `incipient` (dW/dθ of the incipient composition, W being
  `FaceFlash.incipient.n`), both after `residual` with default None, so the one constructor call and the existing
  fields are unchanged; `implicit_rows` fills `pressure` at every form. Columns θ = (z, value, fixed): value is T at TP,
  the spec value otherwise (Y, V, β); fixed is P, or T for TV and TBETA (`pressure` is then the converged P,
  `temperature` the fixed T). Rows: `_newton`'s, unscaled: the equality rows' free column is ln φ's d_t (PH, PS,
  PBETA) or d_p (TV, TBETA) and the other partial goes to the fixed column; TV's spec row Σ_p n_p v_p − V with v's
  d_n, free d_p and fixed d_t, ∂/∂V = −1; PBETA, TBETA's n_<phase> − β n with ∂/∂z_i = −β (feed support), ∂/∂β = −n.
  **The incipient slot** (β* = 0 or 1): unknowns ln W_i, rows ln W_i + ln φ_i(W) − ln f_{r,i} and Σ W − 1 in the spec
  row's place, as `_newton` solves them (F5-W2b-2). D1's ln W form has no β in it, so its β column would be zero,
  which is wrong (the bubble T moves with β). Chosen: the incipient slot enters the balance as ±(β − β_b) n W (+ when
  it is the phase's model, at β_b = 0; − at β_b = 1), which is +0.0 at the boundary (D1's "no balance contribution"
  holds there) and is the flash itself for β on the physical side (the phase's amount is β n and Σ W = 1 makes the spec
  row n_<phase> − β n vanish). Its only nonzero J_θ entry at the boundary is the β column of the balance, ±n W_i; the
  incipient amounts' derivative is then ±n W_i in β and +0.0 in z and the fixed variable (the test states it; it is
  not a `FaceRows` field). Alternative: a NaN or refused β column at the boundary. Reversible by: reverting the commit.
- **Evidence (C2, `tests/f5/test_implicit_rows_w2c2.py`; Richardson central differences of `flash_face`, step 1e-6
  relative, columns z_A, z_B, the spec value V for TV, the fixed T for TV and TBETA, the fixed P for PBETA).** MG-TV
  max relative error 2.58e-8 (0 vanishing); MG-PBETA (β = 0, incipient VAPOR) 2.81e-9 (1 vanishing); MG-TBETA
  (β = 1, incipient LIQUID) 6.75e-9 (2 vanishing); tolerance 1e-6 (`test_flash_c1.py`'s). Residual of the spec row
  ≤ 1e-12. **Mutation** (component A's entry of ln φ's free-variable partial zeroed in every model; zeroing the whole
  column makes PBETA's and TBETA's J_u singular, not wrong): max relative error 0.414 (TV, d_p), 0.944 (PBETA, d_t),
  1.14 (TBETA, d_p); the test requires > 1e-3. **β column** at the boundary against the one-sided second-order
  difference (−3 f(0) + 4 f(h) − f(2h))/2h into the two-phase side (T or P, bulk amounts, the incipient phase's
  amounts and composition): PBETA 5.01e-7, 1.25e-7, 3.13e-8 and TBETA 9.05e-8, 2.27e-8, 6.23e-9 at |h| = 2e-4, 1e-4,
  5e-5 (O(h²) to the rows; the test runs 1e-4, tolerance 1e-5). The refusal `implicit_rows:<form>` (F5-W2c) is gone;
  `test_flash_specs_w2b.py::test_x08_a10_implicit_rows_refused` is removed with it. C3 after the commit: the five
  fixtures and the six `FaceRows` dumps `cmp` identical to 7e5b4f8c (hashes as F5-W2c2-1). `mypy` (CI's `files`):
  20 errors in 3 files before and after, none in `phase/multiphase.py` (pre-existing, not touched).
- **F5-W2c2-3 (DECISION, owners of the open refusals).** None of the five is in a served digest, a catalogue or a test
  (`grep` over the repository finds them only in `src/openflowsheet/phase/` and this file), so each moves without a
  registration; `compiler_sha256` moves with `phase/*.py` as before.
  - `phase/labels.py` `confined_support:<family>:several` (F5-W2b) -> **design-lane** (finding F5-W2c2-F1).
  - `phase/labels.py` `phase_model:<model>`, a solid phase model (F5-W2b) -> **F5-W2d** (Q8: solid and sorbent chains;
    X08.A14, A15), which builds those chains.
  - `phase/flash.py` `flash_candidates:subset` (F5-W2b) -> **design-lane** (finding F5-W2c2-F2).
  - `phase/multiphase.py` `flash_face:warm:<form>` and `flash_face:<form>:set_change` (F5-W2c) -> **design-lane**
    (finding F5-W2c2-F3).
  Alternative: keep F5-W2b/F5-W2c (both closed work orders, so the owner would be stale). Reversible by: reverting the
  commit.
- **F5-W2c2-F1 (FINDING).** Q4.R8 names a confined chain `<FAMILY>(<cid>)` for a one-component support only; a fluid
  model confined to several components has no rendering, no local trial and no scalar test in the rulings, and no work
  order builds one (Q8.R7's sorbent is a `SOLID.<isotherm>` chain, F5-W2d's, not a fluid support). A ruling is needed
  before any method declares one (X21's free water is one component).
- **F5-W2c2-F2 (FINDING).** A candidate list narrower than the method's reaches `flash()` only from a caller that
  asserts phases; ADR 0065 lists "phase assertions in `candidates`" as a preview item (to the end of 0.6, R-929), and no
  0.7 work order declares one. What a subset does to the trial set and to the stability claim (a witness outside the
  subset) is unruled.
- **F5-W2c2-F3 (FINDING).** TV, PBETA, TBETA reach `flash_face` only directly: `SPECS` has no V or β names
  (F5-W2b-3, F5-W2b-F1 parked), so no caller can hold a warm start for them, and the interior set change has no V or β
  form of PH's union-and-lever start (F5-W2b-4). Both wait on F5-W2b-F1's ruling and the work order that wires the
  names; X08.A10 to A13 need neither.
- **Gates (68d3752a, `run.sh x08-w2c2`, script `~/.cache/line07/x08-w2c2.sh`, log `~/.cache/line07/x08-w2c2.log`).**
  pytest (tests/f4, f5, f6, test_f1/f3/f8, the surface suites) 3973 passed, 28 skipped, 2 xfailed (F5-W2a4-1,
  F5-W2c-2, both strict), 0 failed, 49 min (7e5b4f8c: 3968; +6 new, −1 removed refusal test); slice_e2e PASS 8/8;
  registry_builtin, records_legacy_index, coverage_matrix --check clean; F0 PASS (M1-M9); ruff check and format clean
  (whole tree). C3: `git diff 7e5b4f8c -- src/openflowsheet/verify/` empty; the five fixtures' `repr(FaceFlash)`
  sha256 dc6291a9…1e2962 (35 894 bytes) and the six `FaceRows` dumps (sha256 0ca1d674…82f8, 672 bytes) `cmp` identical
  to 7e5b4f8c; dump script `~/.cache/line07/x08-w2c2-c3_dump.py` (run from the worktree root, argument an output
  prefix). `test_t08_w2_surface_digest` passes unchanged (no served digest moves); `compiler_sha256` moves as
  expected (`phase/*.py` are in the compiler closure), not measured on its own. Next work order: F5-W2d.

## F5-W2d (LINE07-F5-W2d): the pure-solid chain; Q8.A3 (ice-water) and Q8.A5 (X08.A15) (2026-12-05)

- **F5-W2d-1 (premise check, item 0).** At 5bdfa971 `flash_face` on SL's face (300 K, 1e5 Pa, z = (n_SW, 1)) raised
  at n_SW = 1.5 and 3.0 alike: `ValueError: no label for the provider phase 'SOLID(S)'` from `labels.label` inside
  `_opening`. The face declares no `supports`, so `_carries` gave `SOLID(S)` every component and the opening scored it
  as a single phase holding the feed; `label` knew only the fluid families. Nothing past the opening was reached. The
  stability side was already built (F5-W1: `tangent_plane`'s scalar tm_S, trial `pure_solid`, claim `exact`).
- **F5-W2d-2 (DECISION, the pure-solid chain).** A pure solid is `SOLID(<k>)` (`labels.pure_solid`: family `SOLID`,
  a component qualifier with no form and no `model=`). `label` admits it; `_carries` gives it {k} whatever the face
  declares; with that the confined-chain arithmetic (F5-W2a5, W2c2: unknowns over the slot's support, equality rows
  paired with the first slot holding i, `implicit_rows`' layout) carries the slot at TP and PH unchanged, and the
  stability reference is the first slot holding every component. In a method description a pure solid is
  `PhaseModel("SOLID", (k,))` (the family as `phase`, as the fluid models are described; the support names k), and
  `candidates_of` heads it `SOLID(<k>)`, sorted after the fluid chains by `PhaseId.sort_key` (family registration
  order, Q4.R3 across chains as for confined chains). A repeated pure solid is a `ValueError`. No fluid path changes:
  `pure_solid` is `None` for every fluid model, so `_carries` and `label` take their old branches. Alternative: a
  description phase `SOLID(<k>)`. Reversible by: reverting the commit.
  Evidence (`tests/f5/test_pure_solid.py`): SL at n_SW = 1.5: {LIQUID, SOLID(S)}, solid amount 0.3003270938951503
  (relative 2.0e-15 to 0.300327093895149693), x_S 0.3180804310327306 (5.2e-16 to x_sat), the solid's SW amount +0.0,
  `pass`/`exact`; n_SW = 3.0: LIQUID, tm_S 0.24084336071297519 (2.9e-15 to +0.24084336071297587); `implicit_rows` with
  the solid slot against Richardson central differences of `flash_face` in n_SW, n_S, T, P (step 1e-6 relative): max
  relative error 1.07e-10, one vanishing entry (dP), the solid's SW row +0.0 bitwise.
- **F5-W2d-3 (DECISION, Q8.A3's synthetic fusion model).** Q8.A3 registers no constants (X08 §6 "no number added
  here"). `x08_methods.ice_water()`: SL's `PureSolidMethod` at one component W with T_m = 273.15 K, Δh_fus =
  6010 J/mol, M = 0.018015 kg/mol, h_L = c_p (T − 298.15 K) with c_p = 75.3 J/(mol K), h_ice = h_L − Δh_fus at every
  T (Δc_p = 0, so h and ln φ_ice = −(Δh_fus/R)(1/T − 1/T_m) are one model: −RT² ∂ ln φ_ice/∂T = −Δh_fus); s, v, ρ
  NaN (PH reads h only). Alternative: an ice c_p of its own (Δc_p ≠ 0), which changes nothing at T_m. Reversible by:
  reverting the commit. Evidence (`test_pure_solid.py::test_q8_a3_ice_water`, n = 1 mol, 1e5 Pa, PH at H =
  h_L(T_m) − f Δh_fus): the bisection collapses onto [273.14999999996985, 273.1500000001233] K, the union
  {LIQUID, SOLID(W)} is started by `_lever` and solved with T free; f = 0.25: |T − T_m| = 0.0 K, |f̂ − f| = 1.4e-16;
  f = 0.75: |T − T_m| = 0.0 K, |f̂ − f| = 1.1e-16 (bounds 1e-9 K, 1e-10). No code change was needed beyond F5-W2d-2.
- **F5-W2d-4 (DECISION, item 4: the refusal's owner).** `labels.candidates_of` refuses every phase model that is
  neither a fluid model of the method's families nor a one-component `SOLID` model with
  `construct_unavailable(phase_model:<phase>, F5-W2d2)` (was F5-W2d): a `SOLID` model of several components
  (`SOLID.<model>`: Q8.A7's isotherm, a solid solution) or any other family. `test_pure_solid.py::
  test_other_models_refused` pins both. No other file names the old owner (`git grep F5-W2d`). Reversible by: reverting
  the commit.
- **F5-W2d-5 (DECISION, item 3's path).** `tests/f5/test_salt_disappearance.py`: a test-only compiled block
  `DilutionPath` (RootToy's pattern) with unknowns (n_SW, s), rows n_SW − 3.0 and s − SOLID(S).n_S (the point's solid
  amount at the frozen set, 0 without the slot), lower bound s ≥ 0 (the watched variable), started at (1.5, Ref's
  solid amount); its point is a stand-in `_SLPoint` for the six `MaterialModel` calls `contract.solve` makes, over
  `flash_face`/`solve_set` on SL's face (evaluate is refused, `DomainError`, when the frozen set loses a slot;
  indicators flag tm_S < 0 at one liquid). No `MaterialModel` serves a test-only face (it reads `NativeProvider`s
  composed from registered methods). Reversible by: deleting the file.
- **F5-W2d-F1 (FINDING, Q8.A5 = X08.A15 not met as ruled; test strict-xfail `test_x08_a15_salt_disappearance`).**
  Measured on the path (`test_x08_a15_measured`, passing): the first Newton step lands s on +0.0 at n_SW =
  2.1438589188062918 (4.1e-16 relative above n_SW*), where the frozen {LIQUID, SOLID(S)} solve drops the solid below
  τ_β; the screen flags the trial `refused` (twice), the kernel reports LIQUID, the line search accepts 1.8219294594031459
  and 1.982894189104719, and attempt 0 ends `PHASE_UPDATE_REQUIRED` after 2 iterations with cause
  `phase_wall(patience, phase_set:pt:LIQUID+SOLID(S)->LIQUID)`; attempt 1 opens at the phase-rejected trial (it 1,
  halving 0, α 0.2732684065251683), LIQUID, and converges at n_SW = 3.0, s = +0.0. tm_S (one liquid): −0.2291602685327604
  at 1.5, −0.05255696680589983 at 1.982894189104719, −4.44e-16 at the trial, +0.24084336071297519 at 3.0. So the salt
  leaves through the screen, never through `BOUND_BLOCKED`. Two questions the build lane does not settle:
  (a) **The cause.** Reading 1 (Q8's argument, T03 §4.6 literally): the compiled problem declares the solid amount
  watched and an attempt ending `BOUND_BLOCKED` with it in `blocked_by` closes `phase_disappeared(pt, SOLID(S), s)`;
  this needs a watched-variable declaration on `CompiledProblem` and a `_Run.blocked` that reads it, which ADR 0064 D3
  does not state (`contract._Run.blocked` returns `None` by design: "no watched variable: a phase leaves through the
  screen's amount test (procedural)"). Reading 2 (v3 as built): a procedural point's phase amounts are not compiled
  unknowns, the salt leaves at the screen's phase wall (above), and Q8.A5's "cause `BOUND_BLOCKED`" is re-ruled to the
  screen's cause. (b) **The bracket.** Neither the ADR nor X08 defines it (X08.A9 uses the same words, unbuilt). Reading
  1: the line search's last accepted iterate and the phase-rejected trial, [1.982894189104719, 2.1438589188062918]:
  contains n_SW*, but tm_S is negative at both ends and the width is 7.5e-2 relative. Reading 2: the phase-rejected
  trial (the restart's opening) and the converged end, [2.1438589188062918, 3.0]: the restart end is 4.1e-16 relative
  from n_SW*, tm_S changes sign only if −4.4e-16 counts as negative. Reading 3: a bisection of the path's end over
  contract solves (the `_bisect` pattern of Q4.A10). F6's default fixes the unit (relative in n_SW) only. Needed: a
  design-lane ruling on (a) and (b). My choice if asked: Reading 2 for both (no contract change; the screen is v3's
  disappearance path), with the bracket's ends taken from the attempt records. Not taken, per the brief's stop rule.
- **Gates (e5a111f7, `run.sh x08-w2d`, script `~/.cache/line07/x08-w2d.sh`, log `~/.cache/line07/x08-w2d.log`).**
  pytest (tests/f4, f5, f6, test_f1/f3/f8, the surface suites) 3982 passed, 28 skipped, 3 xfailed (F5-W2a4-1,
  F5-W2c-2, F5-W2d-F1, all strict), 0 failed, 49.5 min (5bdfa971: 3973; +9 new); slice_e2e PASS 8/8; registry_builtin,
  records_legacy_index, coverage_matrix --check clean; F0 PASS (M1-M9); ruff check and format clean (whole tree). C4:
  `git diff 5bdfa971 -- src/openflowsheet/verify/` empty; the five fixtures' `repr(FaceFlash)` sha256 dc6291a9…1e2962
  (35 894 bytes) and the six `FaceRows` dumps (sha256 0ca1d674…82f8, 672 bytes) `cmp` identical to 5bdfa971.
  `test_t08_w2_surface_digest` passes unchanged (no served digest moves); `compiler_sha256` moves as expected
  (`phase/labels.py`, `phase/multiphase.py` are in the compiler closure), not measured on its own. Next work order:
  F5-W2d2 (Q8.A7, adsorption; the rest of X08.A14); F5-W2d-F1 waits on a design-lane ruling.

## F5-W2d2 (LINE07-F5-W2d2): the adsorbed phase `SOLID(model=<id>)`; Q8.A7 (the rest of X08.A14) (2026-12-05)

- **F5-W2d2-1 (premise check, item 0).** (a) At 28e02927 a several-component `SOLID` model is refused in two places:
  `labels.candidates_of` (`construct_unavailable(phase_model:SOLID, F5-W2d2)`, the only refusal naming F5-W2d2), and
  inside the flash, where `labels.label` raises `ValueError` for `SOLID(model=<id>)` (`pure_solid` returns `None` on a
  `=` qualifier, and `SOLID` is no fluid family), so `_opening`/`_closure` cannot name the slot; `_check_heads` skips
  non-fluid models. A component held by one slot only (the sorbent) costs nothing in `_newton`/`implicit_rows`: the
  `carry` layout of F5-W2a5-2 makes it an unknown of that slot with no equality row, and TP's `feasible` puts its whole
  amount there exactly. The cost is in `_tp`: `_opening` takes the one model holding the whole feed (the adsorbed one,
  alone), and `_test` passes every phase model to `tangent_plane`, which treats `SOLID(model=..)` as a fluid trial
  model (`stability._pure_component` is `None` for it) and picks the first slot holding every component (the adsorbed
  one) as the reference. So the slot needs: its own label, exclusion from the opening and from the trials and the
  reference, and its activity from the feed (Q8.R7). (b) No v2 unit carries a `solid` substream through a solve:
  `std/machines.py` has the `Turbine` only (no heater), `units_v2.manifest` lists `heater` as a kind but no v2 heater
  exists, and `units_v2.compile._point_inputs` refuses a state point whose port carries more than one substream
  (`construct_unavailable(state_point_substreams)`, owner F6-WO5). Item 4 is therefore a finding and a strict xfail.
- **F5-W2d2-2 (DECISION, item 1: the adsorbed slot).** (a) *Naming.* Q4.R1 qualifies an adsorbed phase by its isotherm
  model id; F2's spelling (`material/phase_id.py`, ADR 0062 D6) renders it `SOLID(model=<id>)`, so the face names the
  model by that head and the description's `PhaseModel.phase` carries the head for an adsorbed model (the family
  alone, `SOLID`, cannot carry a model id; no field is added to `PhaseModel`). Alternative: a `model` field on
  `PhaseModel` (an ADR 0063 D2 shape change, design lane). Reversible by: that field and a one-line change in
  `labels.candidates_of`. (b) *Criterion.* `labels.confined_components` (pure, on the description) gives the
  components an adsorbed model holds and no other model holds; `candidates_of` admits `SOLID(model=<id>)` iff its
  support meets that set, and the flash's `multiphase._adsorbed` applies the same test on the face (`supports`),
  refusing a `SOLID(model=<id>)` with no confined component (a solid solution) as
  `construct_unavailable(phase_model:<model>, design-lane)`. (c) *Activity.* Active iff any confined component's feed
  amount is `!= 0.0` (Q8.R7, Q1.R4). At TP the opening skips adsorbed models and opens on the feed with the sorbents
  set to 0.0 (bit-for-bit the old opening when the face has none); the active slot is added with the whole sorbent and
  1e-3 of each adsorbate's feed (cut by 1e-3 while the root is absent, `_adsorbed_start`). The stability test
  (`_test`, so `test_set` too) sees the other slots and models only: no trial, no tm, no reference. A set with an
  adsorbed slot takes no successive substitution (the Rachford-Rice step needs a composition-free φ; Newton's Gibbs
  descent is convex here). `_newton` and `implicit_rows` are unchanged: the sorbent is one slot's unknown with no
  equality row (F5-W2a5-2's layout). The sorbent amount lands 15.999999999999998 of 16 (TP's `feasible` scaling in
  ln n), not bitwise: setting a lone holder's amount to z would also move the Q4.A10 fixtures (N2 is held by `FLUID`
  alone), so it is not done.
- **F5-W2d2-3 (DECISION, Q8.A7's synthetic face; the ruling registers q_max, K, the amounts and the closed form only).**
  `tests/f5/x08_methods.LangmuirMethod`, labelled synthetic: `split`, `VAPOR` ideal gas with support {CO2} and
  `SOLID(model=langmuir-co2)` with support {CO2, sorbent}. M_s = 0.125 kg/mol (2 kg is 16 mol exactly), M_CO2 =
  0.0440095 kg/mol (only the order key reads it), T = 298.15 K. The isotherm enters as the brief's default: with
  Q = M_s q_max and θ = n_CO2/(Q n_s), ln f_CO2 = ln(θ/(1 − θ)) − ln K (Pa), so the existing equal-fugacity row closes
  q = q_max K p/(1 + K p); the sorbent's ln f_s = Q ln(1 − θ) is the Gibbs-Duhem partner from the lattice-gas
  G/RT = n_CO2 ln(1/K) + Q n_s[θ ln θ + (1 − θ) ln(1 − θ)], which TP's Gibbs-descent line search needs (an arbitrary
  sorbent ln φ would make the objective inconsistent with the rows). It fits `PhaseModelValues` unchanged (ln φ_i =
  ln f_i − ln x_i − ln P, analytic d_n, d_p = −1/P, d_t = 0; root absent at θ ≥ 1; h, s, v, ρ NaN).
- **C1 (Q8.A7, `tests/f5/test_adsorbed.py::test_q8_a7_langmuir`).** P = 1e5 Pa: q 2.5000000000000013 mol/kg (rel
  5.3e-16), adsorbed 5.000000000000003 mol (rel 5.3e-16); P = 1e4 Pa: q 0.4545454545454542 (rel 6.1e-16), adsorbed
  0.9090909090909084 mol (rel 6.1e-16). Newton steps 2 and 1 from the 1e-3 start; gas sorbent +0.0 bitwise.
- **C2 (item 2, `test_q8_a7_dormant_sorbent`).** z = (10, +0.0) at 1e5 Pa: signature `VAPOR`; the gas slot's amounts
  pack bitwise to (10.0, 0.0); the report's witness `None`, `solids` empty, `trials` only `VAPOR` (one `root[0]`
  outcome), `minima` `VAPOR` only, and no flash or test record names `SOLID`: no stability decision for the slot.
- **F5-W2d2-4 (DECISION, item 3: where the helper lives).** `phase/labels.confined_components(description)`, beside
  `candidates_of`, which reads the same set (one definition of "confined", Q4.R8's "outside the support of every
  phase but one", restricted to adsorbed models as Q8.R2 says "a component confined to one", that is to a solid
  candidate). Alternative: beside `revision_v2.validate.mixed_solid_candidates` (the validator would then import the
  phase layer). Reversible by: moving the function. **C3** (`test_q8_a7_role_conflict_from_the_method`): with
  `confined` = `confined_components(LangmuirMethod().describe_method())` = {sorbent} the existing patch
  `solid_role_conflict_confined.yaml` validates to exactly `[solid_role_conflict(sorbent)]`; with `confined` empty the
  same document has no error (the derived set is what refuses it).
- **F5-W2d2-F1 (FINDING, production wiring; not this work order).** `application/validation.py:600-621` builds the
  production `ValidationContext` without `confined` (and `solid_candidates`); no method in `src/` declares an adsorbed
  model, so nothing is lost today. Wiring: the composed method's `describe_method()` through
  `labels.confined_components` into `confined`, once a registered method declares one.
- **F5-W2d2-F2 (FINDING, item 4: Q8.A7's kinetic heater not built; strict xfail
  `test_q8_a7_kinetic_heater_keeps_solid_amounts`).** Premise F5-W2d2-1 (b): no v2 unit carries a `solid` substream
  through a solve (`std/machines.py` has only `Turbine`; `units_v2.compile._point_inputs` refuses a state point whose
  port carries several substreams, `state_point_substreams`, owner F6-WO5). Per the brief no unit is built. The test
  imports `openflowsheet.std.machines.Heater` and xfails on the `ImportError` (`raises=ImportError`); once a heater
  exists the body's `pytest.fail` makes it a failure, so the check gets written then. Needed: F6's v2 heater with a
  `mixed` + `solid` port (F6-WO5's multi-substream point), then the bitwise check of the solid substream's amounts.
- **C5 (item 5, `test_q8_a7_rows_against_central_differences`).** `implicit_rows` at TP, 1e4 Pa, z = (10, 16), columns
  (z_CO2, z_sorbent, T, P) against Richardson central differences of `flash_face` (step 1e-6 relative,
  `test_implicit_rows_w2c2` helpers): worst relative error 3.70e-09 (tolerance 1e-6), 1 vanishing entry; the gas's
  sorbent row is +0.0 bitwise. (dn_ads,CO2/dz_sorbent = 0.0568181818181818 analytic, 0.0568181818307 differenced; the
  T column is exactly 0 on both sides: the face has no T dependence.)
- **F5-W2d2-5 (DECISION, item 6: the refusals and their owner; the catalogue of F5-W2c2-3 continued).** No refusal
  names F5-W2d2 (`grep -rn F5-W2d2 src` empty, docstrings included). Each is in no served digest, catalogue or other
  test, so each moves without a registration:
  - `phase/labels.py` `phase_model:<phase>` (was F5-W2d2) -> **design-lane**: a `SOLID` model of several components
    with no confined component (a solid solution, plain `SOLID` or `SOLID(model=<id>)`) or any other family
    (`test_pure_solid.py::test_other_models_refused`, three cases).
  - `phase/multiphase.py` `phase_model:<model>` (new, `_adsorbed`): the same solid solution on the face
    (`test_solid_solution_refused`).
  - `phase/multiphase.py` `flash_face:<form>:adsorbed` (new) for PH, PS, TV, PBETA, TBETA with an active adsorbed slot,
    and `implicit_rows:<form>:adsorbed` for their rows -> **design-lane**: no adsorbed-phase h, s or v is ruled
    (`test_other_specs_with_an_adsorbed_slot_refused`, five forms). A dormant sorbent is not refused at these specs:
    its model takes no part in the attempt (F5-W2d2-2 (c)). Alternative: refuse any face that declares an adsorbed
    model at those specs. Reversible by: the `_active_adsorbed` test in `flash_face`.
- **F5-W2d2-F3 (FINDING, for the design lane).** The adsorbed phase needs h, s (and v) of the isotherm model to enter
  PH, PS, TV (the isosteric heat; Q8.R7 says nothing about them), and a solid solution needs its own local trial
  (Q4.R8's several-component confined case). Both refusals above wait on those rulings.
- **Gates (84431fcd, `run.sh x08-w2d2`, script `~/.cache/line07/x08-w2d2.sh` = W2d's plus `tests/test_f2_*.py` and the
  `grep`, log `~/.cache/line07/x08-w2d2.log`).** pytest (tests/f4, f5, f6, test_f1/f2/f3/f8, the surface suites) 4559
  passed, 28 skipped, 1 deselected, 4 xfailed (strict: F5-W2a4-1, F5-W2c-2, F5-W2d-F1 and the new F5-W2d2-F2), 0
  failed, 50.7 min (the count is not comparable with W2d's 3982: `tests/test_f2_*.py` joins the selection; +11 tests in
  `test_adsorbed.py`, +1 case in `test_pure_solid.py`); slice_e2e SUMMARY PASS 8/8; registry_builtin, records_legacy_index,
  coverage_matrix --check clean; F0 PASS (M1-M9); ruff check and format clean (whole tree). C6: `git diff 28e02927 --
  src/openflowsheet/verify/` empty; the five fixtures' `repr(FaceFlash)` sha256 dc6291a9…1e2962 (35 894 bytes) and the
  six `FaceRows` dumps (0ca1d674…82f8, 672 bytes) `cmp` identical to 28e02927; `grep -rn F5-W2d2 src` empty;
  `test_t08_w2_surface_digest` passes unchanged (no served digest moves); `compiler_sha256` moves as expected
  (`phase/labels.py`, `phase/multiphase.py` are in the compiler closure), not measured on its own. Next work order:
  F5-W4 (with X08.A13's verifier half); F5-W2d2-F1 to F3 and F5-W2d-F1 wait on the design lane.

## F5-W4a (LINE07-F5-W4a): the verifier's `phase_check` at C > 1; X08.A13's verifier half (2026-12-05)

- **DECISION F5-W4a-1 (premise check).** (a) `PointEvaluation` (`material/model.py:203`) carries the active phases'
  totals (`amounts`) and held roots (`roots`), **not** their component amounts, so `verify/v2_certificate.py:391`
  cannot hand per-phase compositions to `PhasePoint`. Not wired here: a native C > 1 point's six rows stay
  `unsupported`, now with a reason naming the missing compositions. **Finding F5-W4a-F1 (for X08-WO3):** carry each
  active slot's component amounts on `PointEvaluation` (signature order) and pass them as `PhasePoint.compositions`.
  (b) The MG face's `h` is the face's native molar h, and `flash_face`'s PH target is native too
  (`phase/multiphase.py` `_spec_flash`: "`target` is Y (native)"); the stand-in's `shifts = {}` is therefore the
  convention the test's spec flow uses, and the `spec` row is built as at C = 1 (Σ_p n_p h_p(x_p) + Σ_c n_c Δ_c), no
  conversion invented.
- **DECISION F5-W4a-2 (the C > 1 rows, defaults i to iv; commit "C > 1 rows").** `PhasePoint.compositions` (default
  `()`): each active phase's component amounts, method order, signature order. At C > 1 `phase_check` reads the
  method's `face` (`methods.phase_model`, no import of `phase/`), each active phase evaluated at its own composition
  (face order; a `split` family's one root, a `single` slot's held root `PhasePoint.roots`). `balance`: the worst of
  Σ_p n_p,i − n_i per component and of each phase's total (`PhasePoint.phases`) minus Σ_i n_p,i, flow tolerance;
  `amounts` over every n_p,i; `equilibrium` at π ≥ 2: ln x_i + ln φ_i of each phase holding i against the first phase
  holding it (the solver's per-slot-support pairing), worst within 1e-10; `spec`: Σ_p n_p h_p(x_p) + Σ_c n_c Δ_c as at
  C = 1. Unsupported (six rows, reason naming it): a slot other than an unconfined fluid (confined, pure solid,
  adsorbed: finding F5-W4a-F2 below), no face, no compositions, no roots at a `single` method. Alternative: balance
  without the totals' consistency (the totals would then be unread at C > 1). Reversible by reverting that commit.
- **DECISION F5-W4a-3 (stability at C > 1, default v; FLAGGED for the reviewer).** A `witness` claim:
  `verify.tangent_plane.recheck_witness` against the first active phase (its family, composition, root; the witness
  on the minimum-Gibbs root, `StabilityWitness` carries no root), the row fails either way (Q5.R4: a fail at the
  certified state is FAILED; at C = 1 a stated witness fails too), its value the recomputed tm*, its reason
  "reproduced" or "not reproduced". A `stable` claim at `local`: the verifier runs **no search of its own**; every
  active phase's composition is a trial against the first on the minimum-Gibbs root (Q5.R3's FLUID root rule: a held
  metastable root shows as tm* < 0), a witness iff tm* < −τ_tm (1e-8); pass with reason "local search; global
  stability not established". `exact` only where the face declares `composition_free_k` (Q5.R4), judged also by each
  inactive model's closed-form stationary point W_i = exp(d_i − ln φ_i^trial) (tm* = 1 − Σ W_i); `exact` elsewhere
  fails the row. Alternative (for the reviewer): an independent trial search in `verify/`, a second minimiser.
  Reversible by reverting the commit "stability at C > 1".
- **DECISION F5-W4a-4 (the mutation point and two readings).** Mutations at MG-NP (the X08.A13 point, PH, C = 2,
  `tests/f5/test_phase_check_cgt1.py`); the witness recheck at MG's feed F2 (an unstable liquid; MG-NP is stable and
  has no witness). "× (1 + 1e-6) on one phase amount" is read as the phase's total (`PhasePoint.phases`) with its
  component amounts kept: `balance` alone fails; scaling the component amounts too fails `balance` and `spec`, as at
  C = 1 (asserted beside it). "A negative amount with the balance kept" cannot keep `equilibrium` at a point without a
  trace below 1e-10 (the lever rule: moving the liquid's A, 4.97e-9 mol/s, to the vapour moves x_B in both phases by
  ~1e-8): it fails `amounts` and `equilibrium` (1.99e-8), and the test asserts exactly that pair.
- **Finding F5-W4a-F2 (design lane, W4b or later).** Confined, pure-solid and adsorbed slots at C > 1 in
  `phase_check`: the six rows are `unsupported`, reason "a slot other than an unconfined fluid is not checked at C > 1".
- **Gates (F5-W4a).** C1: `test_x08_a13_near_pure_verifier_half` passes (no xfail): six rows `pass`, none
  `temperature_degenerate`; balance 1.46e-22, equilibrium −1.78e-15 (tol 1e-10), spec 9.09e-13 W (tol 8.34e-5),
  stability tm* −3.3e-16, reason "local search; global stability not established". C2 (MG-NP, control six `pass`): A
  moved 1e-10 V→L fails `equilibrium` alone (0.0210; spec 2.8e-6); vapour total ×(1 + 1e-6) fails `balance` alone
  (−5.0e-7, tol 3.1e-8); negative liquid A (−1e-15) fails `amounts` and `equilibrium` (1.99e-8; DECISION F5-W4a-4);
  F2 witness reproduced, tm* −0.054747584305570890 against −0.054747584305570920, W_A ×10 not reproduced (tm* 12.26).
  Claim level: MG `exact` fails; SYN-001 `exact` at 330 K passes, at 380 K fails (closed-form VAPOR tm* −1.226). C4:
  MG-VLLE third and two_thirds (π = 3), six `pass` each: equilibrium 6.7e-16 / 7.2e-16, spec −7.3e-12 / −3.6e-12.
  C3/C5 (`~/.cache/line07/x08-w4a.log`, 50.8 min): 4569 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1,
  F5-W2d-F1, F5-W2d2-F2; F5-W2c-2's gone), 0 failed; slice_e2e SUMMARY PASS 8/8; registry, records index, coverage
  matrix clean; F0 PASS (M1-M9); `git diff 3a3af463 -- src/openflowsheet/phase/` empty; `grep -rn F5-W4a src` empty;
  surface digest test passes unchanged; ruff found one unused `pytest` import (the removed xfail), fixed after the run
  and rechecked (ruff check and format clean, the A13 tests pass). `compiler_sha256` moves if `verify/` is in its
  closure, not measured. Next work order: F5-W4b (indicators at C > 1, Q5.A8, Q5.A9, E-F5-7).

## F5-W4b (LINE07-F5-W4b): D5's tracked indicators at C > 1; Q5.A9 (a) to (d) = E-F5-7; Q5.A8 at C > 1 (2026-12-05)

- **DECISION F5-W4b-1 (premise check; all four hold, one with a narrowed reading).** (a) `run_trials`' outcomes
  (`phase/trials.py` `TrialOutcome`) carry W (unnormalised), tm*, the root, ln v, `converged` and `reached`, which is
  all default (i) needs; `_minimise` always runs `SS_STEPS` substitutions before Newton, so a "one local Newton solve"
  needs that stage skippable: `_minimise` gains `successive=SS_STEPS` (default unchanged, so every existing caller is
  the same code path); the continuation calls it with `successive=0`. (b) `stability_matrix` normalises its `z` and
  evaluates at any composition and root, so it evaluates at a trial W; since ln φ is degree 0, B at W/ΣW equals
  Michelsen's α-Hessian I + √(W_i W_j) ∂ln φ_i/∂W_j at a stationary W, so its λ_min > 0 is "a local minimum". (c) A
  native opened point sees: `open` (the flash at the opening state; `FaceFlash.stability` is the final
  `F5-trials-v1` test of the converged set), then, at every trial x except the opening state, the screen's
  `evaluate` and `indicators` at the same inputs (accepted iterates and line-search trials, in solve order), and at a
  converged state the closure's `stability`; a restart re-opens. `settle` and `discover` do not open. So the
  continuation's "previous evaluation" is the last `indicators`/`stability` call since the opening, deterministic
  given the solve's sequence of x. (d) The seam `units_v2.points.INACTIVE_LABEL` lives in the row builder's
  `PointHandle`, independent of the component count (see item 5 for whether a C > 1 point reaches it).
- **DECISION F5-W4b-2 (default i, where W_p lives; flag for the reviewer).** `MaterialModel._tracked` (beside
  `_solved`, keyed by point id) holds `phase.types.Incipient` entries (slot id, phase model, kind, W, root, ι,
  reason), filled by `open` from the opening's `FaceFlash.stability` (`phase.indicators.open_tracking`) and continued
  at each later `indicators` (the screen) and `stability` (the closure) call by `track`: one `_minimise(...,
  successive=0)` from the previous W against the new reference plane (`stability.reference_plane`, extracted from
  `tangent_plane` unchanged; the active phases and tested models by `multiphase.tested`, extracted from `_test`
  unchanged). `settle` and `discover` keep the record; a re-opening replaces it. `Indicators` gains `tracked`,
  `untracked`, `closure`; `StabilityReport` gains `incipient` (all defaulted; the phase report copies
  `StabilityReport` field by field, so no served output moves). **Replay:** ι depends on the evaluation history (the
  previous W is the last screen or closure since the opening, including line-search trials). The record is a pure
  function of the opening state and the ordered sequence of evaluated inputs, with no clock, cache or hash order in it,
  so a replay that re-runs the same solve re-derives it identically; a replay that evaluates one point alone at a
  stored x (without the sequence) does not, and may then see a different W for a path with two local minima.
  One-component native points keep the full trial search per screen (W is x itself; nothing to track).
- **DECISION F5-W4b-3 (defaults ii and iii).** An entry is defined iff the solve converged (max|∇_α tm*| ≤ 1e-12),
  W is non-trivial by Q5.R3's rule as `run_trials` applies it (composition within τ_comp of an active phase of the
  same model and, under `single`, |Δ ln v| ≤ τ_comp), and λ_min of `stability_matrix` at W > 0; otherwise
  `indicator_untracked(<point>, <p>)` with the reason (`no non-trivial minimum` when the opening's trials reached
  none, `trivial`, `not converged`, `not a local minimum`, `the support changed`). Split methods: per model the
  lowest-tm* converged non-trivial outcome (ties: the first in the trials' generator-major order). `single`: one W
  per `TangentPlaneReport.minima` entry (distinct, generator order) that converged; ι of the next FLUID slot is the
  least defined one, `indicator_untracked` only when none is defined. Closed forms: `SOLID(<k>)` and a one-component
  confined slot `<FAMILY>(<k>)`: ι = the scalar tm* ln φ_k(pure) − d_k (the confined slot is read as "pure", the same
  closed form `tangent_plane` uses; flag for the reviewer: the brief names pure solids only); composition-free K with
  VAPOR and LIQUID models: ι_V = 1 − Σ z_i K_i, ι_L = 1 − Σ z_i/K_i for the family not active, and **no** entry for
  a second slot of an active ideal model (tm* against its own model is Σ W ln(W/z) − ΣW + 1 ≥ 0 by Gibbs'
  inequality, zero only at the trivial W = z, so it never appears; an `indicator_untracked` there would send every
  SYN-001 screen to the closure). Adsorbed slots and models take no part (as in `_test`).
- **DECISION F5-W4b-4 (default iv).** One entry per tested phase model's next slot (`next_slot`, Q4.R2's next
  ordinal of its chain) and none for a pure or composition-free model already active; no indicator at π = C + 1 (C =
  the components present): `open_tracking` returns none, and `MaterialModel.indicators` returns an empty
  `Indicators` before any evaluation there (so C = 1 at π = 2 evaluates nothing new).
- **DECISION F5-W4b-5 (default v; flag for the reviewer).** The screen (`contract.py` `_Run.screen`) reads
  `indicators` at every `phase_set` slot, π ≥ 1, then the amount rule at π ≥ 2. An `indicator_untracked` entry is not
  read as a sign: `_native_test` then runs the closure's full trial search (`test_set`, the old screen) and returns it
  as `Indicators.closure`; `flagged` is "a defined ι < 0, or the closure found a witness", which asks the kernel as
  before. Where every entry is untracked this is exactly the pre-W4b screen. The closure is run inside the material
  model, not in the contract, so the contract's model protocol is unchanged (the SL test double keeps passing).
  **Finding F5-W4b-F1 (design lane):** Q5.R8's "undefined → negative is an unbracketed event (the step is refined)"
  has no mechanism: no controller refines a step (`grep -rn 'unbracketed\|refine' src/openflowsheet/phase/` empty).
  Here such a step falls to the closure and, with a witness, to the kernel (phase_update_required).
- **DECISION F5-W4b-6 (default vi; flag for the reviewer).** Q5.A9 (c) / X08.A9's "bracket the controller refines"
  is read on ι itself: opened at one path end, ι continued along a 41-point T grid (0.1 K step) to the other end,
  then the sign-change interval bisected on the same continuation (each evaluation continues from the previous one)
  to |b − a| ≤ 1e-12 b; the midpoint is compared to Ref's T within 1e-8 relative.
- **Finding F5-W4b-F2 (Q5.A8 at C > 1 waits for F6-W4b).** The seam `units_v2.points.INACTIVE_LABEL` is component-count
  agnostic, but no X08 procedural point reaches it at C > 1: a native C > 1 point with an inactive candidate compiles
  only as `PointOpening(mode="equilibrium")`, which holds every candidate slot active (`units_v2/compile.py:135`), so
  the handle reads the material model's own `+0.0` outputs and never the label; a `fixed` opening needs a declared
  phase of a composed C > 1 method, and the one registered (`cubic.pr-v1`, X08's PR) is `single` (one model, no
  inactive candidate) while MG and SL are test faces no units_v2 compile binds. Q5.A8 at C > 1 is left to F6-W4b.
- **Gates (F5-W4b).** C1: Q5.A9 (a) SYN-001 z = (1/3)³, P = 1e5, 41 T from T_bub ± 5 K: worst |ι_V − (1 − Σ zK)|
  0.0; sign change 347.44118198027604 K against the 50-digit bubble 347.4411819814402 K (rel −3.4e-12). (b) SL at
  T_f ∓ 0.01 K: ι_S = tm_S bitwise (−1.0066862e-4, +1.0066111e-4). (d) NC: λ_min 4.000000e-6,
  `indicator_untracked(nc, LIQUID.2)` "no non-trivial minimum", not flagged. F1: ι_V 0.70482155636196 (|Δ| < 1e-10).
  C2: MG-VB ι(T_from) +0.029189164062964235, ι(T_to) −0.029895704073629403, sign change 347.5988642967775 K (rel
  2.7e-13); PR-LB (opened at T_to, FLUID.2) ι +0.08329349063768221 / −0.09210605840600761, 319.9901109503646 K (rel
  −2.9e-13). C3: native PR point: tracked ι flags at T_from only; with every entry untracked (test double) ι is not
  read and the closure flags iff it finds a witness; `_Run.screen` at π = 2 calls `indicators` and goes to the kernel
  only on a closure witness. C4: not built (F5-W4b-F2). C5/C6 (`~/.cache/line07/x08-w4b.log`, 50.9 min): 4578
  passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), 0 failed; slice_e2e PASS
  8/8; registry, records index, coverage matrix clean; ruff check and format clean; F0 PASS (M1-M9); `git diff
  fe5006be -- src/openflowsheet/verify/` empty; the W4b grep in `src` empty; C = 1 indicator tests,
  `tests/f6/test_no_read.py` and the surface digest test pass unchanged. `compiler_sha256` moves if `phase/` or
  `material/model.py` is in its closure (not measured).

## F5-WO2a (LINE07-F5-WO2a): std units at C > 1, the F-8 guard, the S2-4 row id (2026-12-09)

Branch `wp/X08` at 75908f5d. **STOPPED after step 0**: steps 1 to 5 wait on Q1 below (and its sibling Q2). No
source, test or benchmark is edited; nothing to gate. Scratch `~/.cache/line07/f5-wo2a-scratch/` (`step0.py`,
`proto7.py` and their logs).

- **Step 0 (premise): holds.** cubic.pr-v1, std.mixer's coverage case (`coverage_matrix.run_case`), with
  `Mixer._moles` patched in scratch to three ids (so `declare` and `contribute` agree and the length check passes):
  each inlet's `into.amounts` has length 3 (`F1@mixed~n[W]`, `~n[H]`, `~n[HO]`; F2 the same; outlet
  `O1@mixed~n[...]`), the case reaches the solve: VERIFIED, CONVERGED, 1 attempt.
- **Prototype (scratch, evidence for Q1).** The seven cubic.pr-v1 triples with every `_moles` patched to
  `mole[W]`, `mole[H]`, `mole[HO]` (splitter `spl_n[<j>,<c>]`), `_topology` untouched: compressor, heater, mixer,
  pump, splitter, turbine, valve all VERIFIED, CONVERGED, 1 attempt (routing check passes for each; worst residual
  `mch_energy` -1.46e-11 at tol 1e-6, splitter `spl_n[1,HO]` -2.8e-17 at tol 1e-9). Once the ids have a source the
  rest of the order is mechanical.
- **STOP Q1 (ADR premise the code contradicts).** DECISION LINE07-F5-WO2-rows and ruling 6 name the rows
  `mole[<component>]` from the carried amounts of the connection layout (`_carried`). But row ids are fixed by
  `declare(binding)` (ADR 0065 D1: "pure; no state, no property call"), and `UnitBinding` carries per port only the
  connection ids and their `definition_sha256` (D1 bullet 1; `units_v2/types.py:70-95`). The layout reaches the unit
  only in `contribute` (`WiringV2`), and `units_v2/compile.py:639` (`_checked`) requires the contribution's row ids to
  equal the declaration's, re-declared from the binding at `compile.py:680` and `binding.py:323`. So neither the
  component ids nor even C is known where the rows are named, at C = 1 too (the turbine rename is blocked as well).
  Options: (A) `BoundConnection` gains the connection's carried index (component ids in carried order), filled by
  `_topology` from the layout; a D1 amendment to ADR 0065 (Proposed; edits `units_v2/types.py`, outside this
  order's file list; 10 construction sites in `src`/`tests`). (B) Hidden per-instance state set on the unit by
  `_topology`: breaks D1's "no state"; rejected. (C) Positional `mole[1..C]`: still needs C from the binding, so it
  is (A) in a weaker form. **I would take (A)**: it is the only option inside D1's purity, it keeps the declaration
  document's shape (the ids land in `rows`), and it is one revertible commit.
- **Q2 (splitter id at C > 1).** The brief keeps `spl_n[{j}]`; at C > 1 one id per branch cannot name C rows. The
  reading I would take: `spl_n[<j>,<component>]` at C > 1 only (C = 1 bytes unmoved), or at every C if the design
  lane wants ruling 6's uniformity there too. The prototype used the first.
- **Not done:** steps 1 to 5, C1 to C4 (no battery run: nothing changed).

### F5-WO2a, second attempt (rewritten brief; spec F5-WO2b design note §4 Q5 (a), (b), identity, §6; base 8ef29c1c)

Commits 64fca69e (step 1), 26d9874a (step 2 with the C = 3 sheet tests' fallout), 3f61364d (DECISION F5-WO2a-2),
8f469d82 (step 3), 0fc16c88 (identity), 7b6aa398 (matrix), 4a9398c4 (test_route_c3), 9b35d4b0 (slice S-8 pin).
Scratch `~/.cache/line07/f5-wo2a-scratch/` (detached base worktree `base/`, dumps `fb04-base/`, `fb04-new/`,
`matrix-base-run.log`, `sites.py`/`sites.log`, slice work dirs). Battery `~/.cache/line07/f5-wo2a.sh`.

- **C0 (step 1 alone, 64fca69e): holds.** `BoundConnection.carried: tuple[str, ...]` (required); `_topology` fills it
  by `carried_index(layout)` (`application/v2_compiled_run.py`, next to `_carried`); `binding.py`'s owned-id
  discovery passes `()`; the 9 test sites pass `carried_index(c)` (`test_types_v2.py` `()`). Duplicate entries on one
  connection refuse its units `construct_unavailable(carried_index:<connection>, design-lane)` (no catalogue stub
  needed: MSG check PASS, 486 entries; the guard has no test, no registered case carries one component in two
  substreams). `coverage_matrix --write` left the table byte-identical (`git diff` empty); zero_flow_coverage PASS;
  `compiler_sha256` 276e03ae -> 3b056009 (`units_v2/types.py`); `registry_sha256` unmoved at step 1.
- **DECISION F5-WO2a-1 (index rendering).** An entry is the slot's index parts joined by `][` (`"][".join`): what
  `VariableId.render` writes between the outer brackets, so `mole[<entry>]` renders a multi-part index as the
  connection's `n` does. Every registered carried slot has a one-part index, so no byte depends on it. Alternative:
  `,`-joined. Reversible by: `carried_index`'s one line.
- **DECISION F5-WO2a-3 (where `contribute` gets the names).** `declare` names the rows from the binding (outlet's
  first connection; splitter inlet's); `contribute` takes them back from `decl.rows` by prefix (`mole[`,
  `spl_n[<j>,`), one row per name in that order, `k` its carried position. No length check remains.
- **Q5 (b) reversal recorded:** the splitter clause of DECISION LINE07-F5-WO2-rows (one `spl_n[<j>]` per branch) is
  reversed by the design note's Q5 (b): `spl_n[<j>,<c>]` at every C (26d9874a).
- **DECISION F5-WO2a-2 (3f61364d; a STOP candidate, judged by the caller).** With the guard gone, FB-04 made
  multicomponent (`_multicomponent`, N2 from s07) passes `_topology` and reaches `material.fresh()`, whose
  `CompositionRefusedError(records_not_delegable)` was untyped (`internal_error` on the public route).
  `run_v2_compiled` now raises it as `V2RunRefusedError`: public route `unsupported`,
  `records_not_delegable(composed.iapws95-v1, mixed)`. Pins moved for that reason only: `test_f8_fr1.py` (F-8 test
  replaced by `test_f8_fb04_made_multicomponent_is_refused_by_its_method_not_by_topology`),
  `test_f8_v2_public.py` S8_PATHS, `scripts/slice_e2e.py` S8_ROWS. Alternative: catch it in `revision_run.py`'s
  `_refused_typed` (outside this order's files). Reversible by reverting 3f61364d (the three pins go back to
  `internal_error`, i.e. fail).
- **Tests whose premise changed:** the C = 3 sheet classes' test-only `_moles` overrides went (the production rows
  are theirs; `test_std_{valve,heater,mixer,splitter,machines}.py`), and the two "production refuses C = 3" tests
  became tests of the declared ids; `test_std_turbine.py` pins `turbine.mole[H2O]`; `test_route_c3.py`'s
  production-valve refusal became `test_the_production_valve_at_c3_runs_the_route` (VERIFIED, ĥ/T/signature bitwise
  `SheetValve`'s). `tests/f5/test_flash_c1.py:317-318` unchanged: `flash()` still refuses C > 1 there.
- **C3 identity.** FB-04: `artifact_r0_sha256` 71b6cdde -> 91b5236f, `model_version`
  FSR2-4dc08514026c@a3256463 -> @5a8e91b5, `structural_sha256` 7e2415a0 -> 9ef09791 (base values are 8ef29c1c's live
  ones, already past FR2's by the compiler row, F8-FR2-PIN). Proof of a pure rename (0fc16c88,
  `_rows_before_f5wo2a`): with `turbine.mole[H2O]` -> `turbine.mole`, R0 is FR2's 71b6cdde and the structure and
  structural chains give FR2's strings; state hex and `solution-state.json` bitwise; certificate identical after the
  rename. `registry_sha256` 04e2648c -> 90b72525 (the 8 std units' `self_sha256`; fixture re-pinned);
  `compiler_sha256` 276e03ae -> 3b056009. Surface suites (`test_t07_*`, `test_t08_w2_*`, m07a) pass: no served digest
  moved. **No float moved:** (a) the matrix: every case VERIFIED at the base has its table row and its log detail line
  (worst residual, repr) identical to the base run's (26 of 26; base log `matrix-base-run.log`); (b) the slice: S-1..S-7
  lines identical base vs new (S-2 beta, h, T, W, energy); only S-2/S-4 artifact SHAs moved, by the rename; (c) FB-04
  dumps as above. F0 PASS 9/9.
- **C1 (7b6aa398): 33/55 VERIFIED, 22 misses, but the breakdown differs from the brief.** cubic.pr-v1's seven
  VERIFIED; every base-VERIFIED case still VERIFIED. Misses: 17 `flash:multicomponent` (wilson-ig-v2 11, pr-c1 6), 3
  pr-c1 `liquid`, and **2 `construct_unavailable(property:s:composed.pr-c1-v1, F4-WO4)`** (pr-c1 compressor, turbine),
  where the brief expected 19 `flash:multicomponent`.
- **C2: sites (`sites.py`):** the 17 from `phase/flash.py:134`; the 2 machines from `material/model.py:392` (point
  registration, before any flash, at every C), which the design note's §4 Q3 already describes and assigns to a later
  order (`requires vocab:s:1`). **STOP Q (caller):** accept C1/C2 with 17 + 2 + 3, or hold the order for Q3's
  `requires` clause? I would accept: the refusal is typed, predicted by the note, outside this order's files.
- **C4 battery** (`run.sh f5-wo2a`, at 7b6aa398): registry 0, records 0, matrix 1 (standing), zeroflow 0, ruff 0,
  format 0, docpages 0, pytest 1 (1 failed `test_route_c3[production]`, fixed in 4a9398c4: 4 passed; 4995 passed,
  28 skipped, 7 xfailed; base 4996 passed, 7 xfailed), slice 1 (S-8, fixed in 9b35d4b0), F0 0; src diff outside the
  allowed files 0 lines. Slice after 9b35d4b0: see the next line.
- **Slice after 9b35d4b0:** `SUMMARY slice_e2e PASS 8/8` (S-8's two-component row now
  `records_not_delegable(composed.iapws95-v1, mixed)`); S-1..S-7 lines identical to the base run's.
- **Not done:** the pytest battery was not rerun whole after 4a9398c4/9b35d4b0 (those touch one test file and one
  slice pin; both rerun targeted: test_route_c3 4 passed, slice 8/8). No push.

## F5-WO2b-1 (LINE07-F5-WO2b-1): the delegated face (2026-12-09)

Brief `docs/briefs/LINE07-F5-WO2b-1.md` (main 2284c008); spec: design note `F5-WO2b-design.md` 5.1, Q2, gates G1-G3.
Base 652164de. Commits: 40db847a (module), 3bbaff11 (tests at the note's steps), 00f10ae0 (G2 step DECISION), this log.

**Built.** `methods/delegated_face.py`: `SUPPORTS` ({composed.pr-c1-v1: {LIQUID: (NH3,)}}, R-143), `WILSON_SKIPPED`,
`DelegatedFace`, `DelegatedProvider`, `delegated_face(method)`. Imports `methods.*`, `thermo`, `material.state`,
`compiled`; never `phase/`. Not in `COMPILER_MODULES`; no descriptor module edited. Fields are the delegate's floats
placed unchanged (G1 checks bitwise); the only written number is the +0.0 of the retry's zero columns.

**DECISIONs** (none changes what Newton reads; each revertible in the module or the test alone):
- **F5-WO2b-1-1** Context: `DelegatedFace(provider, context=None)`; `None` builds
  `EvaluationContext(provider_id, data_sha256)`, the one `phase/flash.py:135` and `material/model.py:579` build. The
  note's signature `DelegatedFace(provider)` holds. `compiled` is imported for it: it is already in `thermo`'s and
  `methods.compose`'s closure, so the module's closure is unchanged.
- **F5-WO2b-1-2** `refusals` is the face's attribute, `{(phase, k): message}`, rewritten for `phase` at each `evaluate`
  (the entries of other phases kept): the last evaluation of each phase. `PhaseModelValues` is frozen in
  `phase_model.py` (not this order's file), so the message cannot ride on the values.
- **F5-WO2b-1-3** `delegated_face(method)` returns the `DelegatedFace` (5.1: "returns a face"); `DelegatedProvider(face)`
  is built by its caller (WO2b-3). `DelegatedProvider.evaluate_root` uses the face's own call, retry included, so the
  face and the provider give the same floats at a state; `root != 0` answers `root_absent` (R = 1). `WILSON_SKIPPED` is
  the tuple of the K-source attribute names the face does not define (`phase.trials.k_values` reads them by name and
  records its own `WILSON_SKIPPED` text); tested absent.
- **F5-WO2b-1-4** G2's n step 1e-5 n_tot, not the note's 1e-7 (own commit). At 1e-7 the difference is roundoff-bound:
  worst |fd - analytic| / (1e-6 |analytic| + 1e-9) = 3.48 (wilson h, d/dn_C2H5OH 32.4 at 395 K, 1.9e5 Pa vapour; |h| ~
  2e5 J/mol, so eps |h| / step ~ 2e-4 against a tolerance of 3.2e-5) and 2.13 (pr-c1 ln phi_NH3, d/dn_NH3 7.9e-4, vapour
  300 K). The error falls as the step grows (0.78 at 1e-6, 0.025 at 1e-5), so the instrument, not the derivative, misses.
  T, P steps and both tolerances as the note states. **Needs a design-lane nod** (gate text names 1e-7); revert = one line.
- Test-only: G2 skips an n-column at a zero amount (no two-sided difference; never an unknown) and a T or P stencil that
  leaves the method's domain (pr-c1's supercritical coverage state sits on P = 3e7, its upper bound). G1's 20 states:
  pr-c1 vapour/supercritical/two-phase feed (VAPOR), its 260 K 1e7 Pa coverage split, section 2's splits at z_light 1e-5
  and 1e-8 (both phases), pure NH3 liquid; wilson coverage liquid/vapour/two-phase states in both phases, the 350 K split,
  and (305 K, 4e4 Pa) LIQUID, (395 K, 1.9e5 Pa) VAPOR at z (0.1, 0.6, 0.3).

**STOP (finding, design lane): 5.1's `derivative_singular` retry never succeeds on wilson-ig-v2** (R4's default
fails). `thermo/wilson_ig_v2.py:156-166` refuses `s` whenever **any** n-derivative is asked while **any** amount is zero,
so the retry with the zero amounts' n-derivatives omitted is refused with the same message. Measured at 350 K, 1e5 Pa,
LIQUID, n (0.5, 0, 0.5): full derivatives, and (T, P, n_CH3OH, n_H2O), both `derivative_singular: ds/dn_C2H5OH at
n_C2H5OH = 0`; (T, P) only answers; without `s` everything answers. Because the face always asks `s` on wilson, a wilson
point with a zero amount is **absent in every phase at every spec** (h, ln phi lost too), not only at PS. No other delegate
emits `derivative_singular`. Built: the rule as written (one retry, then the refusal); `test_retry_mechanics_fill_the_zero_column`
proves the mechanics on a stub delegate; `test_wilson_retry_is_refused_again` pins the measured wilson behaviour.
Question: what does the face give at a wilson state with a zero amount? Option I would take: on the second refusal,
split the call (every item but `s` with the full derivatives; `s` with T, P only) and leave `s`'s n-columns NaN, so TP
and PH points flash and a PS point at a dormant wilson component is refused typed. Alternatives: (b) request `s` only
when the spec needs it (a face API change); (c) refuse (today's literal build). The delegate itself is not editable
(`implementation.modules`). WO2b-3's R4 test depends on the answer; WO2b-1's G1-G3 do not.

**Acceptance.**
- **C1** `tests/f5/test_delegated_face.py` 11 passed. G1: 20 states, every value and derivative bitwise. G2 (n step
  1e-5 n_tot, F5-WO2b-1-4), worst |fd - analytic| / tolerance and worst relative error: pr-c1 h 0.0142 / 1.16e-7, v
  0.00174 / 9.93e-8, ln phi 0.0249 / 1.16e-7; wilson h 0.0181 / 1.81e-8, s 0.00631 / 6.33e-9, ln phi 0.0175 / 2.13e-8.
  Homogeneity worst |Sum_j n_j d_n| / (max|d_n| n_tot): pr-c1 1.93e-16, wilson 2.16e-15 (gate 1e-12). G3: support pin,
  `lnphi_NH3` -1.6100082029076006 and d/dT 0.049704256721791976 bitwise, d/dn 0.0, `lnphi_H2` refused
  `light_gas_in_liquid`; `delegated_face` None for iapws95, coolprop-heos (C = 1) and cubic.pr-v1.
- **C2** `git diff 652164de -- src/openflowsheet`: only `methods/delegated_face.py` (262 lines); outside it 0 lines.
  `compiler_sha256` 3b056009... and `registry_sha256` 90b72525... unmoved (WO2a's values).
- **C3** `~/.cache/line07/f5-wo2b1.sh`: GATE registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0
  pytest=0 slice=0 f0=0. Matrix 55 admitted, 33 VERIFIED, the same 22 misses as WO2a (sorted lists identical). pytest
  5007 passed, 28 skipped, 7 xfailed, 0 failed (1:36:33). slice 8/8. F0 PASS. MSG check PASS.

**Where it stopped.** Order complete except the retry STOP above (design-lane question; WO2b-3's R4 test waits on it).

## F5-WO2b-2 (LINE07-F5-WO2b-2): the phase service on a delegated face (2026-12-09)

Brief `docs/briefs/LINE07-F5-WO2b-2.md` (main bd62a6e5); spec: design note `F5-WO2b-design.md` 5.3 bullets 1-4, Q1,
Q2, section 3; gates G4, G6; R1, R3; ruling LINE07-F5-WO2b1-R4. Base 6ab05011. Commits: 4d603f71 (step 0, R4 split),
3cd36703 (opening), 29e25a80 (scalar test, `_check_heads`), 3a0d2dff (unanswered trials, indicator), 79c8e190 (absent
root message), 5953e5e5 (tests), 8f29afd8 (scalar rule at several components only), this log.

**Built.** `methods/delegated_face.py`: `call` splits a twice-refused `derivative_singular` call (R4). `phase/multiphase.py`:
`flash_face(..., opening=)`, `_tp` (opening: its slots, one `solve_set(TP, successive=0)`, the test), `_bracketed`
(opening: in-set solve accepted whatever the test, no tau_beta closure), refusals of warm/TV/PBETA/TBETA with an opening,
`_check_heads`' several-component refusal, `_at`'s message. `phase/stability.py`: `scalar_component`, used by
`tangent_plane`; unanswered outcomes excluded. `phase/trials.py`: `TrialUnansweredError`, `UNANSWERED`,
`evaluate_point(..., answered=)`, `run_trials` ends a refused trial unanswered. `phase/indicators.py`: `track` gives
`indicator_untracked` on an absent root. New `tests/f5/test_delegated_phase_service.py` (11 tests).

**DECISIONs** (each isolated in its commit, none changes what Newton reads at a native or C = 1 point):
- **F5-WO2b-2-1** (4d603f71) The split fires only when the retry is refused `derivative_singular:` again, `s` is asked,
  and another item remains; any other refusal of the retry, or of either split call, is returned. h and ln phi take the
  retry's (T, P, kept-n) derivatives with +0.0 zero columns, as R4 rules, although wilson answers them with every
  n-derivative when `s` is not asked.
- **F5-WO2b-2-2** (3cd36703) `warm` with an opening (note: "must be None", no code) is refused
  `construct_unavailable(flash_face:warm:delegated, design-lane)`, mirroring `_spec_flash`'s warm refusal.
- **F5-WO2b-2-3** (3cd36703) `_bracketed` with an opening keeps the in-set test `len(slots) == len(start)`: a solve
  that removed a slot is no in-set solve and the bisection goes on, as natively.
- **F5-WO2b-2-4** (29e25a80, 8f29afd8) "Support meets the point's in one component": the model's declared support
  must be proper, the point's support is the reference plane's `on`, and the rule applies at several-component points
  only (at one component every model already takes `enumerate_roots`' scalar outcomes). The first battery found the
  unrestricted reading not inert: an adsorbed face's VAPOR (support without the sorbent) at a one-component point moved
  from `enumerate_roots` to the `pure_phase` test (`test_q8_a7_dormant_sorbent`: solids () -> (('VAPOR', 0.0),)); fixed
  in 8f29afd8. A narrow model meeting the point in no component stays with the trials (then unanswered).
- **F5-WO2b-2-5** (3a0d2dff) An unanswered outcome: `w` the refused iterate, root 0, ln_v NaN, `converged` False,
  0 iterations, gradient +inf, `reached` None; marker tm == +inf (`!=` so a NaN tm stays as today). Records follow
  `WILSON_SKIPPED` in job-list order (reverse-invariant). Excluded from the witness, `tm_min`, minima and the
  "all trivial" branch (`unsupported`). Only `_minimise` passes `answered=True`.
- **F5-WO2b-2-6** (79c8e190) `_at` names the refusal only for a face with `refusals` (the delegated face); the native
  message is unchanged.

**Findings.**
- **R3 check:** the fixed-set Newton's line search already backtracks from an absent root (it catches the `FlashError`
  `_at` raises at a trial point and halves the step, 12 tries at TP, 40 with a free variable); a NaN merit also compares
  False and backtracks. Kept. An absent root at the start point or in a substitution raises `FlashError` at `_at`
  (`test_absent_root_at_solve_set`: VAPOR at near-pure NH3, `vapour_root_metastable`).
- **Unanswered trial measured:** pr-c1 at G4's state: `trial_unanswered(VAPOR, near_pure[NH3], 240.0, 500000.0)`, the
  other four near-pure VAPOR trials trivial (tm -2.2e-16); no Wilson generators (`WILSON_SKIPPED`).
- `indicators.open_tracking` still reads `pure_component`, so a narrow-support model (pr-c1 LIQUID) would be tracked as
  a trial model there, not as the scalar closed form. Not this order's (5.3 names only the absent root for
  indicators); it matters where the screens run on the delegated route (WO2b-4/5).
- The polishing solve rescales the vapour's light amounts onto the balances in ln n: 1e-05 -> 9.999999999999997e-06.
- `compiler_sha256` moves: `phase/{multiphase,stability,trials,indicators}.py` are in `COMPILER_MODULES`. Registered
  **3b056009... -> da69bdef9aad5d55a96c10ae4de4ac51aa63bb11c8db7e9817bc36cfb88dc3b3** (HEAD 8f29afd8; the first battery
  at 5953e5e5 read 7cd51007...). `registry_sha256` 90b72525... unmoved. No test pins the compiler hash; the surface
  suites pass, so no served digest moved.

**STOP (gate text, design lane): G4's "LIQUID's trial `pure_phase` tm >= 0" misses by roundoff.** Measured
tm = -4.440892098500626e-16 after the polishing solve (one Newton step; 0.0 exactly at the unpolished opening). The same
state has |ln f_V,NH3 - ln f_L,NH3| = 2.2e-16 and residual 8.9e-16, so the sign of tm is the sign of a roundoff
residual. The test asserts what the decision reads (tm >= -TAU_TM = -1e-8, no witness) and |tm| <= 1e-14, with this
STOP named in its comment; the literal gate is reported missed. Question: is the gate meant as "not a witness"
(tm >= -tau_tm), or must the polish keep the opening's bits when it already satisfies the rows? No option is taken.

**Acceptance.**
- **C0** `test_wilson_retry_refused_splits_the_call` passes (350 K, 1e5 Pa, n (0.5, 0, 0.5)): h, ln phi bitwise the
  delegate's retry floats with the C2H5OH column +0.0; s value, d_t, d_p bitwise the (T, P) call; s d_n all NaN.
- **C1** G4 pr-c1: families {LIQUID, VAPOR} (canonical signature order VAPOR, LIQUID), liquid lights +0.0 bitwise,
  |ln f gap NH3| 2.2e-16, beta_V 5.073163984482439e-05 (relative error 1.3e-16), residual 8.9e-16, stability pass
  (claim local, no witness), LIQUID `pure_phase` tm -4.44e-16 (**literal >= 0 missed, STOP above**). Wilson: beta_V
  0.4464612485144313 (|error| 9.96e-14), residual 8.9e-16, pass, claim local, no witness, tm_min None. R1: no witness at
  either state, the closure's slots are the opening's, no `stage:` record.
- **C2** Matrix: the 33 VERIFIED rows' log lines (case JSON plus residual, tolerance and energy margin) byte-identical
  between a base run at 6ab05011 (detached worktree, `coverage_matrix.py --check --log`) and HEAD, compared as exact
  lines: 33/33; the 22 miss rows identical too. tests/f5, tests/f6, E-F5, tests/test_f8_* pass (battery).
- **C3** `~/.cache/line07/f5-wo2b2.sh` at 8f29afd8: GATE registry=0 records=0 matrix=1 zeroflow=0 verified_rows=0 ruff=0
  format=0 docpages=0 pytest=0 slice=0 f0=0. 55 admitted, 33 VERIFIED, the same 22 misses. pytest 5018 passed, 28
  skipped, 1 deselected (pyproject opt-in), 7 xfailed, 0 failed (1:37:33). slice 8/8. F0 PASS. MSG check PASS. src diff
  outside the five allowed files: 0 lines. The first battery (at 5953e5e5) failed `test_q8_a7_dormant_sorbent`; fixed
  by 8f29afd8 (DECISION F5-WO2b-2-4).

**Where it stopped.** Order complete; the G4 tm sign is a STOP for the design lane (above).

## F5-WO2b-3a (LINE07-F5-WO2b-3a): the delegated route (2026-12-09)

Brief `docs/briefs/LINE07-F5-WO2b-3a.md` (main 38c2c778); spec: design note `F5-WO2b-design.md` 5.2, 5.3 last
bullet, 5.4; gates G5, G6; ruling LINE07-F5-WO2b1-R4 (its R4 test). Base 577b7944. Commits: 8cdc9a2b (flash.py,
`COMPILER_MODULES`), 1998dbc8 (model.py), the two DECISION commits (F5-WO2b-3a-1 `open`, -2 PS refusal), 5a9cd011
(tests), this log.

**Built.** `phase/flash.py`: `FaceProvider` (the protocol `native_flash` and `native_target` read: `face`, `keys`,
`describe`, `describe_method`), `native_flash(..., opening=)` passed to `flash_face`, `provider_opening(method,
context)` (5.2: the provider's TP flash; VAPOR/LIQUID one slot holding z bitwise, TWO_PHASE (LIQUID, liquid.n),
(VAPOR, vapor.n), root 0, labels `label(family)`; any other answer `FlashError` with its message),
`delegated_flash(inputs, spec, candidates, DelegatedProvider, basis, point=)` and `flash()`'s branch: a
`ComposedProvider` at support > 1 with a delegated face returns `delegated_flash(...)[0]` (the face on the caller's
context when one is passed), else today's `construct_unavailable(flash:multicomponent, F5-WO2)` (note 5.3 writes
`design-lane`; the brief says keep today's, so no byte of the refusal moved). `material/model.py`:
`_face_provider(point)` (a `NativeProvider` itself, else one cached `DelegatedProvider` per substream on the
context the point's evaluations use, `None` without a face) at `open` (:536), `_at_solved_state` (:629),
`_evaluate_face` (:798), `_native_test` (:919); `_flash` takes `delegated_flash` when `_face_provider` gives a
`DelegatedProvider` and the inputs hold more than one amount > 0.0 (the same test as `flash()`'s support), else
today's route. `compile/structure_v2.py`: `methods/delegated_face.py` in `COMPILER_MODULES` (sorted; the closure
test holds). Note: `phase/flash.py` was already in `COMPILER_MODULES` (the brief's fact list said not).

**DECISIONs** (each isolated in its commit; none changes what Newton reads at a native or C = 1 point):
- **F5-WO2b-3a-0** (1998dbc8) `_evaluate`'s dispatch (:955) keeps `isinstance(provider, NativeProvider)`: its native
  branch is the declared-phase batch path (`_evaluate_native`, :1049), which 5.4 leaves unchanged and which asserts
  a native method. The note's parenthetical ("`_evaluate` dispatches on `point_id in self._faces`") is what
  `_evaluate_open` (:674) already does, before `_evaluate` is reached; a delegated opened point goes there to
  `_evaluate_face`. Replacing :955 with `_face_provider` would send a declared-phase wilson/pr-c1 point to the native
  batch path. `_flash` also keeps its native `isinstance` first (type narrowing for `flash()`'s argument) and asks
  `_face_provider` for the delegated branch: same function.
- **F5-WO2b-3a-1** (DECISION commit) `open` pops the point's face before setting it. A delegating point opened at
  several components and reopened at one takes `flash()`'s C = 1 route (no face); its stale face would keep
  `_evaluate_open` on `_evaluate_face`. Natively a `None` face is the dormant opening, which already popped it: inert.
- **F5-WO2b-3a-2** (DECISION commit) `delegated_flash` refuses a PS point with a zero feed amount
  `construct_unavailable(flash:PS:zero_amount, design-lane)` before the flash. The face's R4 split gives ds/dn NaN at
  a zero amount (wilson); unguarded, the PS twin ended in numpy `LinAlgError: Singular matrix` (untyped, not even a
  `FlashError`). Generic over delegating methods (pr-c1 has no `s` and is refused at registration anyway).
- **F5-WO2b-3a-3** (tests) G5's instrument: central differences of points re-flashed through `flash()`, step 1e-5 of
  the input, 1e-2 of an amount below 1e-3 of the total (the gate names no step). Measured on pr-c1 (beta_V 5e-5): at
  1e-4 the vapour's d n_NH3 / d n_NH3 and / dH miss by 6.9e-6 and 7.5e-6 and fall as the step squared (truncation);
  at 1e-5 of a light's own size T's difference is roundoff-bound (8e-7 to 3e-4, rising as the step falls). An entry
  whose re-flashed amounts are bitwise equal on both sides (difference exactly 0.0: pr-c1's vapour lights equal
  their feed, so their derivatives other than d/dn_own are analytically 0) is checked as an analytic zero, |entry| <=
  1e-9 of the largest entry of its phase block's column, instead of a relative error (undefined at 0). Needs a
  design-lane nod with G5's wording.
- **F5-WO2b-3a-4** (tests) The bitwise pins are sha256 digests of `repr(flash(...))` recorded at base 577b7944 on
  x86_64 Linux (equal at head): iapws95 and coolprop-heos TP (300 K, 1e5 Pa) and PH two-phase (saturation route),
  cubic.pr-v1 TP (300 K, 5e5 Pa, z (0.5, 0.5)). They carry no X07a platform row; if macOS or Windows CI disagrees
  on these floats, the test needs a `bitwise_baseline(row=...)` row in `docs/X07a_DECISIONS.md` (not this order's
  file).

**Findings.**
- R4 PH: the dormant component's columns of the implicit rows are the face's +0.0 (dT/dn_C2H5OH = -0.0 at 355 K,
  1e5 Pa, z (0.5, 0, 0.5)): finite as ruled, but not the physical sensitivity (adding ethanol moves T). Newton at a
  zero-flow wilson stream sees no coupling to that amount. For the design batch with R4.
- Not run, inferred from the code: anything else reading ds/dn at a dormant wilson point is not yet refused typed:
  an `entropy_flow` output at a delegated PH point reads NaN partials into its row; a PS point opened at full support
  and evaluated by `_evaluate_face` at inputs with a zero amount reaches `solve_set`/`implicit_rows` with NaN and can
  raise numpy's `LinAlgError` (`_evaluate_face` catches `FlashError` only). Both outside this order's flash-level
  refusal.
- `open` now runs `open_tracking` on the delegated face at C > 1 (5.4 replaces :536's test); WO2b-2's finding (it
  tracks pr-c1's narrow LIQUID as a trial model) applies from here; no failure seen in the matrix run.
- `compiler_sha256` **da69bdef9aad5d55... -> cfbfa5a5187f630ce45ad8e3cfb8625266278231d88c609c87dbd27fe8b5a7bb**
  (head of this order's code); `registry_sha256` 90b72525... unmoved. Surface suites pass, so no served digest moved.

**Acceptance.**
- **C1** G5 (`tests/f5/test_delegated_route.py`, steps per F5-WO2b-3a-3), worst relative error per block: wilson
  (350 K, 1e5 Pa, z (0.3, 0.3, 0.4), PH two-phase) dT 2.35e-9, dn_V 4.29e-9, dn_L 4.29e-9; pr-c1 (240 K, 5e5 Pa,
  z_light 1e-5, PH two-phase) dT 1.03e-7, dn_V 7.50e-8, dn_L 9.19e-8, analytic zeros at most 4.72e-11 of their
  column. The result's `temperature_row` and `amount_rows` equal the implicit rows bitwise.
- **C2** R4: wilson PH at 355 K, 1e5 Pa, z (0.5, 0, 0.5) flashes (VAPOR, LIQUID), C2H5OH +0.0 in both phases, every
  row finite; the PS twin raises `construct_unavailable(flash:PS:zero_amount, design-lane)`.
- **C3** Matrix: the 33 base VERIFIED rows' log lines byte-identical, 33/33, compared as exact lines (WO2b-2's
  `compare_matrix.py`) against WO2b-2's matrix log at 8f29afd8 (src identical to 577b7944). Pins: `flash()` on
  iapws95, coolprop-heos (TP and PH) and cubic.pr-v1 (TP) bitwise base = head (repr digests). compiler and registry
  hashes above. **Missed: two tests that pin the pre-route behaviour fail** (STOP below).
- **C4** `~/.cache/line07/f5-wo2b3a.sh` at 5a9cd011: GATE registry=0 records=0 matrix=1 zeroflow=0 verified_rows=0
  ruff=0 format=0 docpages=0 **pytest=1** slice=0 f0=0. pytest 5024 passed, 2 failed, 28 skipped, 1 deselected, 7
  xfailed (1:37:32). slice 8/8. F0 PASS. MSG check PASS. src diff outside the three allowed files: 0 lines. Matrix
  55 admitted, 33 VERIFIED, the same 22 misses by name.
- The 17 composed rows at head (matrix run of the battery): wilson compressor FAILED (EVALUATION_ERROR,
  `state_point.unit#isen`); wilson decanter UNVERIFIED; wilson feed UNVERIFIED; wilson flash UNVERIFIED; wilson
  heater FAILED (`stream_point.O1`); wilson mixer UNVERIFIED; wilson pump UNVERIFIED; wilson sink UNVERIFIED; wilson
  splitter UNVERIFIED; wilson turbine UNVERIFIED; wilson valve UNVERIFIED; pr-c1 feed UNVERIFIED; pr-c1 heater
  UNVERIFIED; pr-c1 mixer UNVERIFIED; pr-c1 sink UNVERIFIED; pr-c1 splitter UNVERIFIED; pr-c1 valve UNVERIFIED.
  Counts: 15 UNVERIFIED, 2 FAILED, 0 refused, 0 VERIFIED.

**STOP (C3/C4, tests outside this order's files).** Both failures are the order's intended change meeting a test
that pins the old behaviour; neither file may be edited here.
- `tests/f5/test_flash_c1.py::test_more_than_one_component_is_refused` builds wilson-ig-v2 at (1, 1, 1), 300 K, 1e5
  Pa and expects `construct_unavailable(flash:multicomponent, F5-WO2)`; the point now flashes (DID NOT RAISE).
  Proposed: keep the refusal test on a C > 1 delegating method without a delegated face, or assert the delegated
  route there.
- `tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry` expects "1 problems: 22 admitted cases not
  VERIFIED"; the check now reports 2 problems: the same 22 misses and "benchmarks/f6/coverage-matrix.json differs
  from the regenerated table" (the composed rows' statuses moved from refused to UNVERIFIED/FAILED). The brief allows
  `matrix=1` because the table is rewritten in WO2b-5, but this test pins the problem count. Proposed: fold into
  WO2b-5 (table rewrite), or relax nothing and let the test move with the table.

**Where it stopped.** Code, tests and log committed; C1, C2 met; C3/C4 missed only by the two tests above.

## F5-WO2b-3b (LINE07-F5-WO2b-3b): the 17 cases, R6, R9, the part-c grid (2026-12-10)

Brief `docs/briefs/LINE07-F5-WO2b-3b.md` (main bab277cc). Base 0482a069. Commits: 93479d57 (step 6, tests), a9a777e0
(`scripts/f5_prc1_grid.py`), this log. No `src/` edit. Scratch `~/.cache/line07/f5-wo2b3b-scratch/` (`cases.py`,
`cases.log`, `heater_diag.py`, `heater_t.py`, `comp_t.py`, `grid.log`).

**C1. The 17 cases** (`cases.py`: `coverage_matrix.case_revision` through `run_v2_compiled` under F6_COMPILED_V1, as
`run_case`; each case three times in one process, wall = the fastest of three, x86_64, OMP/MKL/OpenBLAS 1 thread).
Iterations = Newton iterations per attempt; worst |r| = the largest |value| of the residual checks; signatures as
`solution-state` lists them (a point whose opening failed has none).

| case | status / outcome | attempts, iterations | worst residual | signatures at opened points | wall s |
|---|---|---|---|---|---|
| wilson compressor | FAILED / EVALUATION_ERROR | 0, [] | 0.0 (feed1 feed) | feed1#feed VAPOR; unit#in VAPOR; unit#isen refused | 1.448 |
| wilson decanter | UNVERIFIED / CONVERGED | 1, [0] | 2.91e-11 (unit.dec_energy) | feed1#feed LIQUID; unit#drum VAPOR+LIQUID | 3.221 |
| wilson feed | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (unit.feed_p) | unit#feed VAPOR | 1.039 |
| wilson flash | UNVERIFIED / CONVERGED | 1, [0] | 2.91e-11 (unit.fls_energy) | feed1#feed LIQUID; unit#drum VAPOR+LIQUID | 3.233 |
| wilson heater | FAILED / CONVERGED | 1, [0] | 0.0 (feed1.feed_p) | feed1#feed VAPOR (O1 is a stream, no solve point) | 1.085 |
| wilson mixer | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (feed1.feed_p) | feed1#feed VAPOR; feed2#feed VAPOR | 1.281 |
| wilson pump | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (feed1.feed_p) | feed1#feed, unit#in, unit#isen LIQUID | 1.698 |
| wilson sink | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (feed1.feed_p) | feed1#feed VAPOR | 1.032 |
| wilson splitter | UNVERIFIED / CONVERGED | 1, [1] | 2.78e-17 (unit.spl_n[1,H2O]) | feed1#feed VAPOR | 1.205 |
| wilson turbine | UNVERIFIED / CONVERGED | 1, [1] | 4.55e-13 (unit.mch_work) | feed1#feed, unit#in, unit#isen VAPOR | 1.866 |
| wilson valve | UNVERIFIED / CONVERGED | 1, [1] | 0.0 (feed1.feed_p) | feed1#feed VAPOR | 1.111 |
| pr-c1 feed | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (unit.feed_p) | unit#feed VAPOR | 0.964 |
| pr-c1 heater | UNVERIFIED / CONVERGED | 1, [0] | 3.64e-12 (unit.htr_energy) | feed1#feed VAPOR | 1.067 |
| pr-c1 mixer | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (feed1.feed_p) | feed1#feed VAPOR; feed2#feed VAPOR | 1.252 |
| pr-c1 sink | UNVERIFIED / CONVERGED | 1, [0] | 0.0 (feed1.feed_p) | feed1#feed VAPOR | 0.962 |
| pr-c1 splitter | UNVERIFIED / CONVERGED | 1, [1] | 1.39e-17 (unit.spl_n[1,H2]) | feed1#feed VAPOR | 1.183 |
| pr-c1 valve | UNVERIFIED / CONVERGED | 1, [1] | 0.0 (feed1.feed_p) | feed1#feed VAPOR | 1.112 |

Counts: 15 UNVERIFIED, 2 FAILED, 0 refused, 0 VERIFIED (as 3a's matrix run).

**C2. The two FAILED rows: one cause, the case leaves the method's T domain. STOP (design: the coverage case), no fix.**
wilson-ig-v2's capabilities declare `domain` T (300.0, 400.0) K, P (3e4, 2e5) Pa; `native_flash` passes it as the
bracket `t_box` (`phase/flash.py:255`), and `_bracketed` raises `FlashError("the spec is outside the T box ...")`
when the residual has one sign at both ends (`phase/multiphase.py:1521`); `MaterialModel._flash` wraps it as
`DomainError` (`material/model.py:612`). The coverage basis `vapour` of `composed.wilson-ig-v2` is 390 K, 1e5 Pa
(`benchmarks/f6/coverage-bases.yaml:66`), 10 K under the box's top.
- **compressor** (`p_spec` 1.5 x feed.P, eta 0.75): the isentropic point `unit#isen` is PS at s = 22.38601385688514,
  P = 1.5e5 Pa; r = s(T) - s_spec is -132.83 at 300 K and -2.0293 at 400 K (J/(mol K)): T_isen above 400 K. With
  T ds/dT = 53.3 J/(mol K) at 400 K (a 1 K difference of the method's entropy flow), T_isen = 400 exp(2.0293/53.3) =
  415.5 K (ideal gas, 390 x 1.5^(R/cp) = 416 K). The opening fails, so the run is EVALUATION_ERROR at attempt 0, and
  the verifier's fresh `verify:unit#isen` fails the same way.
- **heater** (Q = 1000 W, dp 0): the solve converges (the heater has no state point; O1's h comes from the energy
  balance, h_O1 = -7244304.0702043185 J/kg against the feed's -7276941.891564467), and the verifier's
  `stream_point.O1` opens O1 at (n, h, P) (`verify/stream_point.py`, its `model.open`): r = h(T) - h_spec is
  -47329.09 at 300 K and -469.97 at 400 K (J/mol); with cp 53.3 J/(mol K) at 400 K, T_O1 = 408.8 K. Refused
  `stream_point_refused(O1)`, so FAILED.
Neither is a flash or model defect: the box is the method's declared domain, and a flash that answered at 408.8 K or
415.5 K would extrapolate wilson-ig-v2 past it (a relaxed check). The fix lives in the case data (not this order's
files): a lower `vapour` basis T, or a smaller duty and ratio. Measured for the choice: the TP flash at z (0.3, 0.3,
0.4), 1e5 Pa is VAPOR at 355, 360, 365, 370, 375 K; at 370 K the estimates give heater out about 389 K and
T_isen about 395 K, both inside the box (estimates from the same cp, not run as cases). Moving the basis would move
the other wilson vapour cases' numbers (none VERIFIED yet). For the orchestrator.

**C3. R6:** std.decanter on wilson-ig-v2 solves: UNVERIFIED (verifier WO2b-4), CONVERGED, 1 attempt, 0 iterations,
worst residual 2.91e-11 (unit.dec_energy, tolerance 1e-6), feed LIQUID, drum (VAPOR, LIQUID). No refusal, no STOP.

**C3. R9** (same process, same run, wall = fastest of three; the cubic.pr-v1 twin is the same unit on its own bases):
ratio composed / cubic.pr-v1: wilson compressor 1.448/8.195 = 0.18, decanter 3.221/19.978 = 0.16, feed 1.039/2.019 =
0.51, flash 3.233/20.168 = 0.16, heater 1.085/2.605 = 0.42, mixer 1.281/3.838 = 0.33, pump 1.698/22.076 = 0.08, sink
1.032/2.027 = 0.51, splitter 1.205/3.195 = 0.38, turbine 1.866/8.249 = 0.23, valve 1.111/2.671 = 0.42; pr-c1 feed
0.48, heater 0.41, mixer 0.33, sink 0.47, splitter 0.37, valve 0.42. Worst ratio 0.515 (wilson feed): every composed
case is faster than its cubic.pr-v1 twin; no memo.

**C3. Part c grid** (`scripts/f5_prc1_grid.py`, the matrix's own pr-c1 material, `flash()` TP; log `grid.log`): 24/24
points flash, every signature (VAPOR, LIQUID), stability claim `local`, every liquid light amount exactly +0.0.
beta_V equals the prediction Sum z_light / (1 - y_NH3) to at most 1.9e-15 relative (it is the light balance with
zero liquid lights, so the agreement is an identity of the result, not an independent check). beta_V / (4 z_light)
and y_NH3 do not depend on z_light: y_NH3 0.211537 (240 K, 5e5), 0.520426 (260 K, 5e5), 0.111684 (240 K, 1e6),
0.273010 (260 K, 1e6), 0.078596 (240 K, 1.5e6), 0.190588 (260 K, 1.5e6); beta_V at z_light 1e-5 runs 4.34e-5
(240 K, 1.5e6) to 8.34e-5 (260 K, 5e5) and scales linearly with z_light; 240 K, 5e5, 1e-5 gives
5.073163984482439e-05 (G4's 5.0731639844824394e-05). **Falsifier: no** (no point lacks VAPOR).

**Step 6** (93479d57): `test_more_than_one_component_is_refused` now builds wilson-ig-v2 with its description cut to
the VAPOR model (a test-local stub: every registered ComposedProvider with C > 1, wilson and pr-c1, has a face; the
others are C = 1), asserts `delegated_face(...) is None` and the exact refusal `construct_unavailable
(flash:multicomponent, F5-WO2)`; the twin `test_more_than_one_component_with_a_face_flashes` asserts wilson at
(1, 1, 1), 300 K, 1e5 Pa flashes (LIQUID,), T 300.0, finite rows. `tests/f5/test_flash_c1.py` 18 passed.

**C4. Battery** (`~/.cache/line07/f5-wo2b3b.sh` at e65ae5d6, log `~/.cache/line07/f5-wo2b3b.log`): GATE registry=0
records=0 matrix=1 zeroflow=0 verified_rows=0 ruff=0 format=0 docpages=0 pytest=1 slice=0 f0=0. pytest 5026 passed,
1 failed (`tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry`, WO2b-5's), 28 skipped, 1 deselected,
7 xfailed (1:37:39). Matrix 55 admitted, 33 VERIFIED, the 33 base rows byte-identical 33/33. slice 8/8. F0 PASS.
src diff vs 0482a069: 0 lines. compiler_sha256 cfbfa5a5... unmoved; registry_sha256 90b72525... unmoved. MSG PASS.

**Where it stopped.** C1, C3, C4 met. C2: both FAILED rows diagnosed (one cause, the case outside wilson-ig-v2's T
box); STOP, no fix (the cause is in the case data, outside this order's files). Open for the orchestrator: move the
wilson `vapour` basis (or the heater duty / compressor ratio) inside the box.

## F5-WO2b-4 (LINE07-F5-WO2b-4): the verifier on a delegated face (2026-12-10)

Brief `docs/briefs/LINE07-F5-WO2b-4.md` (main c5a49b53). Base c8c15719. Commits: 2040bb35 (step 0, basis),
928c9701 (verifier, 5.5), 773b4116 (DECISION F5-WO2b4-1), b2ddf4a8 (tests), this log. Edited: `verify/phase_check.py`,
`benchmarks/f6/coverage-bases.yaml`, `tests/f5/test_delegated_verifier.py`, this log. Scratch
`~/.cache/line07/f5-wo2b4-scratch/` (`temps.py`, `temps2.py`, `o1.py`, `probe2.py`, `cases17.py`, `cases17.log`).

**C0. Step 0 (ruling LINE07-F5-WO2b3b-basis): wilson-ig-v2 `vapour` 390.0 -> 370.0 K.** Measured at 370 K (the
matrix's own material, `flash()`; the two cases through `run_v2_compiled`):
- TP at 1e5 Pa, z (0.3, 0.3, 0.4): VAPOR only at 365, 370, 375 K (`tp_flash`).
- compressor isentropic point `unit#isen`: PS at Ṡ = x[isen_s] = 19.6533376525347 W/K (1 mol/s), 1.5e5 Pa:
  VAPOR, T = 394.744173645075 K; margin 5.256 K under 400 K. Inside.
- heater outlet `stream_point.O1`: PH at h = -7278192.050839987 J/kg, 1e5 Pa: VAPOR, T = 389.28552633143136 K;
  margin 10.714 K. Inside.
- Generators: `zero_flow_coverage --check` PASS (68 judged, unchanged); `coverage_matrix --check` exit 1 as at the
  base (the table is WO2b-5's); no registered hash reads the bases file (grep: none in the matrix JSON, the
  scripts or the tests), so none moved.

**Finding LINE07-F5-WO2b4-F1 (compressor outlet outside the domain; same class as WO2b3b-F1).** The brief measures
the isentropic point; the compressor's actual outlet (eta 0.75) is hotter: O1 at h = -7254742.815268127 J/kg,
1.5e5 Pa is refused by the T box (r = -150.847 J/mol at 400 K); two in-box PH points (h - 200 and h - 300 J/mol:
399.0784, 397.1998 K) give cp 53.23 J/(mol K), so T_O1 = 402.83 K, 2.83 K above 400 K. The run converges, the
verifier's `stream_point.O1` is refused: **wilson compressor FAILED (`stream_point.O1`)**, every phase row of its
three points passes. Not chosen here (the brief forbids another T): a basis at or below about 367 K (estimate:
T_O1 - 370 = 32.8 K at 370 K), or a smaller pressure ratio, is for the orchestrator.

**Step 1. The verifier (5.5), C > 1 branch only.** `_many`: face = `getattr(method, "face", None) or
delegated_face(method)`; supports `getattr(face, "supports", {})`, each active phase's support the component indices
of `supports.get(family, face.components)`.
- `amounts`: value = the worst by |.| of (the old min(0.0, all n_p,i), every |n_p,i| outside p's support),
  tolerance 0.0. With full supports the list is the old value alone (bitwise the old row).
- `equilibrium` (pi >= 2): components outside p's support skipped; inside it, z_i > 0 and n_p,i == 0.0 sets the row's
  value to inf (fail); else as before.
- `stability`: trial compositions are zero outside each phase's support; the reference is the first active phase
  whose support holds the point's (moved first; none: the row `unsupported`); a trial whose tm* is NaN (the face's
  fields of an absent root are NaN by the `phase_model` protocol; with the support restriction, nothing else is NaN)
  is skipped, unanswered (Q5.R5). Native faces: full supports, reference index 0, so the rows are as before.
- **DECISION F5-WO2b4-1** (773b4116, isolated): a stated witness whose recheck is NaN (absent root) still fails the
  row (the existing rule: a stated witness fails it, reproduced or not), with reason "unanswered: no root at (T, P)
  (Q5.R5)" and no value, so no NaN enters a certificate (G9). Alternative: `unsupported`. Reversible by reverting
  773b4116. For the reviewer.
- `open_tracking`: no delegated row's verdict depends on it in what ran (every wilson stability row passes; the
  pr-c1 test points' stability rows pass with the solver's claim); no STOP.

**C1. G7** (`tests/f5/test_delegated_verifier.py`, 8 passed; points from `delegated_flash` at G4's states):
| point | mutation | failed rows | the row's value |
|---|---|---|---|
| pr-c1 TP 240 K, 5e5 Pa, (VAPOR, LIQUID) | none | none (six pass, amounts 0.0, `local`) | |
| wilson TP 350 K, 1e5 Pa, (VAPOR, LIQUID) | none | none | |
| wilson PH at that point's H | none | none (spec passes) | |
| pr-c1 TP | LIQUID H2 = 1e-30 | amounts; equilibrium, spec, stability `unsupported` (the delegate refuses a liquid with a light: root_absent) | amounts 1e-30, tol 0.0 |
| pr-c1 TP | VAPOR NH3 x (1 + 1e-6) | equilibrium, stability (the liquid trial becomes a witness) | eq -7.807978137375216e-07 |
| wilson TP | VAPOR CH3OH moved to the liquid (z 0.3) | equilibrium, stability; balance passes | eq inf |
| wilson PH | beta + 1e-6 (compositions kept, n following) | spec only | spec -0.04717476826044731 W |
- **DECISION F5-WO2b4-2** (b2ddf4a8): at C > 1 a beta shift with each phase's composition kept moves the component
  balance (y != x), so the mutation lets the point's amounts follow the phases; then only the H target sees it
  (as at C = 1). Alternative: keep n and accept `balance` failing too. Reversible: the test alone.
- The 17 cases' rows unmutated (`cases17.py`, the matrix's runner, after step 0 and step 1): wilson decanter, feed,
  flash, heater, mixer, pump, sink, splitter, turbine, valve **VERIFIED** (every phase row pass or not_applicable;
  worst equilibrium 4.44e-15, worst spec 2.91e-11); wilson compressor FAILED on `stream_point.O1` only (F1), its
  phase rows all pass. **pr-c1 (6 rows) UNVERIFIED: STOP F2 below**; no NaN or inf in any of the 17 certificates.

**STOP LINE07-F5-WO2b4-F2: every pr-c1 point is refused before `phase_check` runs.** `v2_certificate.py:115`
`_PHASE_OUTPUTS` asks every verifier point for mixture `entropy_flow`; composed.pr-c1-v1 provides no `s`, so
`MaterialModel.state_point` refuses the registration `construct_unavailable` `property:s:composed.pr-c1-v1` (F4-WO4)
(spy on `material.model._refusal`), the row is `phase_admissibility.<point>` unsupported "verifier point refused",
and the case UNVERIFIED. `entropy_flow` is never read there (`out["T"]` only, :828). The fix is outside this
order's files (any other src edit is a STOP): request `entropy_flow` only where the method provides `s` (or only at
PS points). Choice I would make: drop it where `"s" not in provider.describe().properties`, which leaves every native
and wilson request unchanged (bitwise). Needs: the orchestrator's go for a `v2_certificate.py` edit.

**C2. Matrix (battery): 55 admitted, 43 VERIFIED; expected 50: a miss of 7.** Not VERIFIED, 12: the 5 expected
(pr-c1 compressor, turbine: WO2b-5; pr-c1 pump, flash, decanter: `liquid`, card prc1-liquid); wilson compressor
(`stream_point.O1` refused, F1); pr-c1 feed, heater, mixer, sink, splitter, valve (`phase_admissibility.<point>`
unsupported, verifier point refused `property:s`, F2). The 10 other wilson rows VERIFIED.

**C3.** G6: the 33 base VERIFIED rows' matrix lines byte-identical 33/33. `tests/f5`, `tests/f6`, `tests/test_f8_*`,
the surface suites in the battery's pytest: 5034 passed, 1 failed (`test_check_on_the_builtin_registry`, WO2b-5's).
`verify/phase_check.py` is not in `COMPILER_MODULES`: compiler_sha256 cfbfa5a5... unmoved; registry_sha256
90b72525... unmoved. `test_the_check_does_not_import_phase` passes with the `methods.delegated_face` import.

**C4. Battery** (`~/.cache/line07/f5-wo2b4.sh` at b2ddf4a8, log `~/.cache/line07/f5-wo2b4.log`): GATE registry=0
records=0 matrix=1 zeroflow=0 verified_rows=0 ruff=0 format=0 docpages=0 pytest=1 slice=0 f0=0; pytest 5034 passed,
1 failed, 28 skipped, 1 deselected, 7 xfailed (1:38:39); slice 8/8; F0 PASS; src diff vs c8c15719 outside
`verify/phase_check.py`: 0 lines; MSG PASS.

**Where it stopped.** C0, C1 (on the test points and the 11 wilson cases), C3, C4 met. C2 missed (43 of 50): F1 (the
compressor's outlet at 402.83 K, a case-data choice) and F2 (a `v2_certificate.py` edit) are for the orchestrator;
both fixes are outside this order's files.

## F5-WO2b-4b (LINE07-F5-WO2b-4b): the two STOPs of WO2b-4 closed (2026-12-10)

Brief `docs/briefs/LINE07-F5-WO2b-4b.md`. Base 78c6ebe7. Commits: f54fa2fe (basis 370 -> 360 K, ruling
LINE07-F5-WO2b4-F1), 5838a79a (point request, ruling LINE07-F5-WO2b4-F2), 6267ac39 (tests), this log. Edited:
`benchmarks/f6/coverage-bases.yaml`, `verify/v2_certificate.py`, `tests/f5/test_delegated_verifier.py`, this log.

**C1. Measured at 360 K** (wilson-ig-v2, z (0.3, 0.3, 0.4), the matrix's material; T box (300, 400) K):
- TP at 360 K, 1e5 Pa: VAPOR only.
- compressor isentropic point `unit#isen` (molar_entropy PS, x[isen_s] = 18.260532414351697, 1.5e5 Pa): VAPOR,
  T = 384.430 K (margin 15.57 K).
- compressor real outlet O1 (PH, h = -7272824.8166111475 J/kg, 1.5e5 Pa): VAPOR, T = 392.406 K (margin 7.59 K).
- heater outlet O1 (PH, h = -7294783.76293646 J/kg, 1e5 Pa): VAPOR, T = 379.553 K (margin 20.45 K).
- `zero_flow_coverage --check` PASS (68 judged, unchanged).

**Step 2.** `_PHASE_OUTPUTS` kept (full request); `_PHASE_OUTPUTS_NO_S` (T, enthalpy_flow) is used when
`"s" not in provider.describe().properties` (`provider` is already in hand in `point_checks`, no new import). Tests: pr-c1
heater certificate has no `unsupported` phase row and its points ask the short request; an iapws95 heater's points ask the full
one (the spy filters on the verifier's own `verify:` point ids). The pr-c1 test fails on the old code (checked).

**C2/C3. Battery** (`~/.cache/line07/f5-wo2b4b.log`): matrix=1 allowed (table is WO2b-5's), verified_rows=0, pytest 1 failed
(`test_check_on_the_builtin_registry`), 5036 passed, ruff/format/doc pages 0, slice 8/8, F0 PASS, src diff outside
`verify/v2_certificate.py` 0 lines. `compiler_sha256` cfbfa5a5187f630ce45ad8e3cfb8625266278231d88c609c87dbd27fe8b5a7bb unmoved
(`verify/v2_certificate.py` is not in `COMPILER_MODULES`). **Matrix 50/55 VERIFIED**; the 5 misses are exactly pr-c1
compressor, decanter, flash, pump, turbine (brief names "turbine, pump, flash, decanter, compressor": same set).

## F5-WO2b-5 (LINE07-F5-WO2b-5): close-out (2026-12-10)

Brief `docs/briefs/LINE07-F5-WO2b-5.md`. Base 6844eaa3. Commits: admission (std.json), matrix, tests, std-registered test, this log.

**Step 1 (5.6).** The `requires` of a `std.*` descriptor is set in `descriptor()` (`std/__init__.py:171`, fixed `[["conn:mat-v1"]]`);
the machines' manifest source is `std/machines.py`. `TURBINE_DESCRIPTOR` and `COMPRESSOR_DESCRIPTOR` are now
`descriptor(...) | {"requires": [["conn:mat-v1"], ["vocab:s:1"]]}` (the only `src/` Python edit; `descriptor()` untouched, pump
unchanged). `registry_builtin --write`, `--check` clean. pr-c1 compressor and turbine refused at admission:
`capability_missing {capability: vocab:s:1, method: composed.pr-c1-v1, unit: std.compressor | std.turbine}`.
**Hash move:** `registry_sha256` 90b7252566f4a94f73a8a5a24bd837b290b09acacea9b5cac53f5719c565ccc6 -> 26ea37e9e672d2c5f30e496bd22f9173d5373682b51430045e1c51c2c559d714
(`tests/fixtures/registry/builtin-sha256.txt`, `tables.sha256`, regenerated). `compiler_sha256` cfbfa5a5... unmoved.

**Step 2.** `coverage_matrix --write` twice: byte-identical (`cmp`). 132 triples, **53 admitted, 50 VERIFIED, 79 refused**; misses exactly
std.pump, std.flash, std.decanter on composed.pr-c1-v1 (`bases entry lacks state liquid`). Changed assertions:
`test_coverage_cases.py:58` `len(ADMITTED)` 55 -> 53 (pr-c1 compressor, turbine refused, 5.6); `tests/f6/test_std_registered.py`
`requires` expected `[["conn:mat-v1"]]` -> plus `["vocab:s:1"]` for std.turbine and std.compressor (found by the battery, the one pytest failure).
`--check` exits 1, not 0: with the three admitted misses it prints FAIL (`1 problems: 3 admitted cases not VERIFIED`), as
`test_check_on_the_builtin_registry` asserts. Brief's "exit 0" cannot hold while the three liquid triples stay admitted (card prc1-liquid-2 unsigned).

**Step 3. FINDINGS** "F5-WO2, F6-W5b6a-Q1, X08-R5-F1" -> "F5-WO2, F6-W5b6a-Q1". X08-R5-F1 (coolprop p_spec domain) owns no row (all coolprop
VERIFIED since X08-R11b): dropped. F6-W5b6a-Q1 kept: the three misses' reason `bases entry lacks state liquid` is exactly Q1's chosen
outcome (F6_DECISIONS.md:2127). DECISION: Q1 kept beside F5-WO2 (brief expected F5-WO2 alone). Reversible by: one-line edit of `FINDINGS`.

**Step 4. G9.** 17 cases (wilson-ig-v2 x 11; pr-c1 feed, heater, mixer, sink, splitter, valve), all VERIFIED; certificate, solution state, data lock,
R0 artifacts (script `~/.cache/line07/f5-wo2b5-scratch/g9.py`, out `g9.out`): `NaN` 0 hits, `Infinity` 0 hits.

**Step 5 / battery** (`~/.cache/line07/f5-wo2b5.log`): GATE registry=0 records=0 matrix=1 (expected, above) zeroflow=0 verified_rows=0 (33/33 identical)
ruff=0 format=0 docpages=0 pytest=1 (test_std_registered[std.turbine], fixed after) slice 8/8, F0 PASS (M1-M9). pytest 5036 passed, 1 failed.
Surface suites (t07, t08_w2, m07a) in the battery pass: no served digest moved.

## STAB1 (LINE07-STAB1): the stability trial set misses a vapour basin; ADR 0064 Amendment 5 proposed (2026-12-16)

Design lane (`specifier`), brief `docs/briefs/LINE07-STAB1.md`. No production code. Outputs: ADR 0064 "## Amendment 5
(proposed, 2026-12-16, LINE07-STAB1)" (64-l to 64-n, exit test E-F5-12 with STAB1.A0 to A15, work orders STAB1-WO1/2,
findings STAB1-F1 to F5); derivation `docs/derivations/STAB1-trial-coverage.md`; references
`docs/derivations/scripts/stab1_reference.{py,json}` (`--check` PASS, 100 claims, about 80 s, independent 50-digit PR of
`x08_reference.py`); measurement harness `docs/derivations/scripts/stab1_f5_count.py`. Register entry: the orchestrator's
(R-1091).

**Result.** Stability under the least-Gibbs root rule is equivalent to tpd ≥ 0 on both outer root branches (the middle
root is never least-Gibbs; at a fold the survivor is). The envelope's switching points are concave kinks, so a local
search never crosses them; at WH-340 the vapour basin is x_W ∈ (0.013287, 0.956367) and all four v1 starts lie outside
it (Wilson's K_W = 0.3196 against the true 104.9). F5-trials-v2 adds `ideal_vapour` (exp(d), held on the largest root)
for `single` models with R ≥ 2, a skip rule, end classes and witness retention; `unconverged` gives `unsupported`
(`trial_search_incomplete`), claim `inconclusive`.

**Measured at wp/RR f7952f53** (harness above, the decanter A22 route, solve and certify): 560 tests, v1 trial
evaluations 14 634; job 2 +3 885 without the skip rule, **+1 043 (+7.1 %) with it** (407 skips; skipped and run ends agree
to 3.1e-13 in x, 8.9e-16 in tm*); liquid-held twins +662 jobs, +4 616 (+31.5 %), no decisive witness; 0 unconverged ends;
**12 tests where only job 2 finds a witness**, all single L1 at x_W = 0.0018967 (L1 at T₃) and 335.1677775 to 337.5 K (the
L outlet's PH re-flash), tm* −4.8e-8 to −0.064. Panel floors, production against the reference: |Δtm*| ≤ 2.9e-15,
|Δx| ≤ 9.4e-14; v1's expected and measured verdicts agree at all nine states (wrong at WH-339, -340, -341).

- DECISION STAB1-1: job 2 is held on the largest present root, not run on the envelope. Alternative: exp(d) on the
  envelope (reaches the aqueous minimum at WO-340). Reversible by: 64-l item 2's root clause.
- DECISION STAB1-2: skip rule (S) included. Alternative: always run job 2 (+26.5 % on F5). Reversible by: 64-l item 3.
- DECISION STAB1-3: no liquid-held twins (STAB1-Q2). Alternative: twins (+31.5 %, nothing decisive on F5). Reversible by:
  a 64-l item 4.
- DECISION STAB1-4: a job's witness is its final point when that is one, else its least retained evaluation, so v1's
  witnesses (and the slots they seed) do not move. Alternative: the least evaluation always. Reversible by: 64-l's
  retention sentence.
- DECISION STAB1-5: `inconclusive` is `unsupported` with reason `trial_search_incomplete` (UNVERIFIED), and the
  `near_critical` rule reads the v1 jobs only. Alternative: a `stable` result with claim `inconclusive` (the verifier would
  fail it as an unknown claim). Reversible by: 64-m (STAB1-Q5).
- DECISION STAB1-6: panel faces W/HO and H/HO, the other two binary faces of the X08 ternary (same vertex, two branches;
  near-ideal control). Alternative: MG (`split`, its jobs are v1's; covered by STAB1.A13 (a)).

Open questions with defaults: STAB1-Q1 to Q6 (derivation §12).

## STAB1-FIX (LINE07-STAB1-FIX): fix round of ADR 0064 Amendment 5 (2026-12-16)

Brief `docs/briefs/LINE07-STAB1-FIX.md`; checks `docs/reviews/STAB1-derivation-check.md` (derivation-checker) and
`docs/derivations/STAB1-CHK-codex.md` (codex), judged in `docs/LINE07_DECISIONS.md` ("STAB1-CHK judged"). Amended in
place: ADR 0064 Amendment 5 (its "Fix round" note lists every item and where it landed) and
`docs/derivations/STAB1-trial-coverage.md`; `stab1_reference.py --check` PASS, 111 claims (was 100; the nine X08
states' values unchanged, SB-300 added). Theorem 1, Corollary 1 and exp(d) not reopened; WH-340 not re-measured.

**Measured at wp/RR f7952f53** (`stab1_f5_count.py` with the new counters, the decanter A22 route, 52.6 s; a detached
worktree at f7952f53): 560 tests, v1 trial evaluations 14 634. Job 2: no skip +3 885 (+26.5 %); draft S0 +1 043
(+7.1 %, 407 skips, 290 on trivial ends only); S0 without trivial triggers +3 066 (+21.0 %); **S (skip once a witness is
retained) +1 490 (+10.2 %)**, 344 skips = every test with a v1 witness, job 2 runs in 216. Retention: 344 tests with a
retained witness, all of them v1 final-point witnesses (`retention_only` 0, `retention_deeper` 0). On S's skipped tests
job 2 would retain a lower score in 0 and add a minimum to `minima` in 14. Refused 0, all-refused 0, non-finite 0,
unconverged 0. `stab1_panel_probe.py` (ten states): SB-300 reproduces codex (Wilson ends trivial at z on root 2,
gradient 0; near_pure[S1] −0.14678898052322253; job 2 x1 0.8770473025430295, tm* −1.9227065024951528e-4, one root, 10
evaluations); λ_min at SB-300's z −0.4756 (production `stability_matrix`); least retained score among v1 jobs without a
final witness +1.03e-10 (none retains one); WO-340's superseded job 2 rescored on its least-Gibbs root +0.75716.

- DECISION STAB1-FIX-1: S is read per test (a witness retained by any earlier job), not per model. Alternative: per
  model. Reversible by: 64-l item 3's wording (no difference on a `single` method, which has one FLUID model).
- DECISION STAB1-FIX-2: usable coverage is per candidate model (a candidate with every job refused makes the test
  `inconclusive`), which contains "all-refused is not a pass". Alternative: only a test whose every job is refused.
  Reversible by: 64-m's coverage clause (STAB1-Q4).
- DECISION STAB1-FIX-3: end-class priority `refused` > `nonfinite` > `trivial` > `superseded` > `stationary` > `capped`;
  `unconverged` split into `capped` and `nonfinite`, both under `trial_search_incomplete`. Alternative: trivial before
  non-finite (what v1's NaN comparisons do). Reversible by: 64-l's class sentence.
- DECISION STAB1-FIX-4: a new reason `trial_search_refused` rather than reusing `trial_search_incomplete`, so a refusal
  (admissibility) is not read as non-convergence (numerics). Alternative: one reason. Reversible by: 64-m.
- DECISION STAB1-FIX-5: A12's band 15 % (prediction 10.2 % on v1's flow; v2's own flow differs at the 12 re-routed
  re-flash tests). Alternative: keep 12 % (1.8 points of margin). Reversible by: STAB1-Q8.
- DECISION STAB1-FIX-6: SB-300's three-root windows (0.2 wide in u) scanned at step 0.002 (`scan_windows`), not a finer
  global grid. Alternative: the global inner step at 0.002 (about 50 times the scan). Reversible by: the state's input.
- DECISION STAB1-FIX-7: codex's printed SB-300 tm* (−0.00019227065027) is 2.0e-14 from the reference; the generator
  compares it at 3e-14 and the fix round's probe at 3e-15. The expectation is the reference's value. Alternative: none
  (the reference is the authority; the discrepancy is recorded, not absorbed).
- DECISION STAB1-FIX-8: the panel probe is committed (`stab1_panel_probe.py`) and its values are copied verbatim into
  `INPUTS.measured.fix_round_probe`, so the cross-checks are reproducible. Alternative: a scratch probe, as before.

Open questions with defaults: STAB1-Q1 to Q8 (derivation §12; Q4's default changed to "not a pass", Q7 and Q8 new).

## FL1-FIX (LINE07-FL1-FIX): fix round of ADR 0064 Amendment 4 (2026-12-16)

Brief `docs/briefs/LINE07-FL1-FIX.md`; checks `docs/reviews/FL1-derivation-check.md` (derivation-checker) and
`docs/derivations/FL1-CHK-codex.md` (codex); STAB1's consequences (Amendment 5 STAB1-F1, STAB1 §10, codex STAB1-CHK
item 4). Amended in place: ADR 0064 Amendment 4 (its "Fix round" note lists every item and where it landed) and
`docs/derivations/FL1-ph-flash-set-change.md` (§7). `fl1_reference.py --check` PASS, 49 claims (was 41: θ spacing 2,
misfire 4, pure-W G2 1, probe cross-check 1). The early-union design, the bit-identical fallback and the box are not
reopened.

**Measured at wp/RR f7952f53** (`fl1_fix_probe.py`, new; 4 min 40 s single-threaded; it wraps `_tp` and
`stability.run_trials` and changes no production file). Early union emulated on today's bisection trace, v1 and an
emulation of F5-trials-v2 (job 2 held on the largest root, entered only as a witness, rescored on its reporting root;
no retention):
- drum (X08 point and θ = 1/4, 1/2, 3/4): N_TP 44 EU off, **6 EU on** (k = 4, [300, 350] K, 5 Newton steps), v1 and
  v2 equal; 143 tests, job 2 skipped 98 and run 45, no witness added. Prediction 6 stands.
- hexane side θ = 1/4, 1/2, 3/4: 44 off, 8 on (k = 6, [325, 337.5] K, 4 to 5 steps); 140 tests.
- pure W θ = 1/2: 43 off, **4 on** (k = 2, [200, 400] K, 8 steps). G2 fails at k = 0 and 1 because the single PR root
  at 1000 K and 600 K has index 0, the liquid's key. The draft's 3 was wrong; FL1 §2.7 and the generator corrected.
- WH-340 `[stab1: ph]`: v1 7 TP, single L1 at 341.00000000000006 K (in-set attempt at k = 5, the shared defect); v2
  emulation 11 TP, L1 + V at 339.99806094966465 K (reference 339.99806094966475 K); no early attempt on either (one G2
  failure under v2, both ends L1 + V). Before the reporting-root rescoring, the emulation still returned single L1:
  staging job 2's witness on its held root does not reproduce STAB1.A9, staging it on the least-Gibbs root does.
- misfire, z_W = 0.001, bracket [300, 342] K, target n h_L1(341 K): the gate opens (lever L1 87.29, aq 0.0360, V 12.67
  mol, σ_min/σ_max 0.160); the solve reaches L1 + V at 339.998 K after removing aq (fraction 9.2e-14): `vanished`.
- Accepted unions: |Δ ln f| ≤ 5.2e-14, balance ≤ 2.7e-14, spec ≤ 6.1e-13 (A1's bounds 1e-10, 1e-11, 1e-11); T within
  6e-14 K of T₃ (T_sat); `_lever` σ_min/σ_max 0.128 to 0.341; stability pass (`local`; `exact` for pure W).

- DECISION FL1-FIX-1: A1's recomputed bounds are the solve's own stall bounds (`multiphase.py:887`: ln f 1e-10, the
  scaled rows 1e-11), applied row by row, not a new constant. Alternative: a tighter bound from the measured floor.
  Reversible by: 64-i A1's numbers.
- DECISION FL1-FIX-2: a residual failure after return is `no_convergence` (not settling; a later start may converge),
  and a slot at or below τ_β n after the final update is `vanished` (settling). Alternative: a new code. Reversible by:
  64-i's code list.
- DECISION FL1-FIX-3: `unassessed (<reason>)` carries the test's `unsupported` reason or `uncovered <model>`; it settles
  the pair, as STAB1 §10 says. Alternative: not settling (retry at the next bracket). Reversible by: 64-i's settling
  sentence.
- DECISION FL1-FIX-4: no conditioning bound in G4 (codex's point answered by scope: accuracy is the fixed-set solve's
  at the invariant point, shared with the end path, claimed at the registered states only); near-degenerate levers
  are unit cases (FL1.A8 (j)). Alternative: σ_min/σ_max ≥ 1e-8. Reversible by: one clause in G4 and an A8 case.
- DECISION FL1-FIX-5: FL1.A17 (b) to (d) run on either base (doubles); only (a) waits for STAB1-WO1. This narrows
  STAB1-F1's "A16 and A17 blocked". Alternative: all of A17 blocked. Reversible by: the work order's acceptance.
- DECISION FL1-FIX-6: the misfire is registered (generator `states.misfire_lo/hi`, FL1.A18) on the checker's
  constructed bracket, since the natural bisection does not reach it. Alternative: a prose finding only (rule 4
  rejects it).
- DECISION FL1-FIX-7: the cross-generator target check (FL1's PR against STAB1's) is held at 1e-18 relative; the two
  independent codes agree to 1.1e-21, not to 1e-30. Alternative: find the input-precision source. Left as recorded;
  1e-21 is far below every tolerance.

- DECISION FL1-FIX-8: `fl1_reference.py` (61 ruff findings as committed, never linted; CI runs `ruff check .` and
  `ruff format --check .`) gets a file-level `# ruff: noqa: N802, N803, N806, N818`, as `stab1_reference.py`, and
  wrapped lines; the JSON is byte-identical (`--check`). Alternative: a per-file ignore in `pyproject.toml` (a
  build-lane file). `vs1_reference.py:729` has one E501 of its own; not touched (ADR 0081's specifier).

Open questions with defaults: FL1 OQ-1 (partly measured), OQ-2 to OQ-4 unchanged, OQ-5 (the user's preference)
unchanged, OQ-6 and OQ-7 new (derivation §6).

## F5-W3 (LINE07-F5-W3): E-F5-2, the generalised controller forced on the corpus (2026-12-22)

Branch `wp/F5-W3` from `main` 9dd7cbc5. `git diff main -- src/` is empty: the seam is test-only
(`tests/f5/test_dispatch.py` `_forced`, monkeypatches), so no production behaviour changes and F0 cannot move.

- **DECISION F5-W3-1** (what "forced" means on a v1-path run). The generalised controller (`phase/contract.py`) runs on
  a compiled v2 problem; a v1-path run has none, so the seam forces its *decisions* at every two-candidate point and
  keeps T05b's cores, screen and closure (D3: at two-candidate points the legacy admissibility decision is kept).
  (a) Restart selection, the one T05b decision that reads its lattice (`WallObserver.choose`), is replaced by
  `phase.contract.select_restart` over translated signatures and its candidate is the one taken. Translation:
  LIQUID/VAPOR/TWO_PHASE to the phase sets {LIQUID}, {VAPOR}, {VAPOR, LIQUID}; T05b's unit `ZERO_FLOW` to the empty set
  (the dormant point's opening, `MaterialModel.open`); a dormancy-form item to `zero_flow_form` present/absent.
  (b) Openings: each point an attempt opens (all at attempt 0, the changed ones at a restart, D4) is opened again by
  the bare provider (no meter, budget or exact cache: with them, cache_hits and property_calls moved in 50, then 45
  cases) and compared. Alternative: wrap the v1 path as a `CompiledProblem` and run `phase.contract.solve`; that is
  new architecture, which ADR 0064 "Alternatives rejected" declines. Reversible by: replacing `_forced`.
- **DECISION F5-W3-2** (PH-type openings). A PH-type split (T05b `ph_units`) opens by the PH closure over the
  provider's TP flashes (`region_phase._ph_closure`; ADR 0064 D1: providers answer TP flashes, the service solves PH),
  the TP flash at its own `T` only when the closure gives none (as `_contract_kernel`). Evidence: a TP flash at the
  split's `T` column read 5 false differences (T05b:SC-1/2/3, U-VLV and U-PHF at 360 K, V = 0 against the traversal's
  TWO_PHASE): that column is not the PH solution at the initializer. Alternative: the TP flash at the column
  (literal "TP flash"). Reversible by: dropping the `ph_units` branch in `forced_of`.
- **DECISION F5-W3-3** (openings checked, not substituted). A differing forced opening is recorded and the attempt
  runs T05b's: substituting it needs T05b's opening layout rebuilt (pinned columns per regime) inside a test. The
  first differing decision is still exact (case, attempt, point, both values), and every agreeing decision is the
  run's own, so "bundles bitwise and no differing decision" is the forced run. Restart selections are substituted.
- **DECISION F5-W3-4** (runtime). E-F5-2 takes 38.7 s (E-F5-1 41.2 s); under 60 s, so not marked. No `slow` marker
  is registered in `pyproject.toml` and E-F5-1 carries none.

**Result.** 61 cases, 82 two-candidate points in 50 cases (DZ-7's `U-HX.hot_outlet` is a dormancy item, not a
point), 112 forced openings, 8 forced restart selections. Bundles differ in 0 cases (attempt and event sequences,
signatures, state hashes and every float bitwise; only the policy). Restart selections: 8 of 8 T05b's. Points: 75
identical, 7 differ, recorded in `benchmarks/f5/e-f5-2-differing.json`, each a strict xfail
(`test_e_f5_2_at_a_point_where_t05b_s_opening_is_not_the_flash_s`); the corpus test asserts the differing list
equals the file.

**Finding for the reviewer (ADR 0064 Risk 1).** All seven are T03 §4.6 restarts, `phase_disappeared(<heater>, vapor,
S3.vap.<i>)`: one component's vapour flow reached its bound and T05b opens the heater LIQUID at the pinned last
accepted iterate, where the provider's TP flash reports TWO_PHASE (vapour 6.08e-05 of 3.896 mol in SYN-001-nominal;
0.453, 1.149, 2.252 of 4.639 mol in A02-340, A02-352-410, A02-355-dew). Points: SYN-001-nominal, T06-STA03-degC,
T06-STA03-kgs (`heater`, attempt 1); A02-340-two-phase-guess, A02-355-dew-guess, A02-355-dew-guess-377 (`U-HEAT`,
attempt 1); A02-352-vapor-guess-410 (`U-HEAT`, attempt 2). The generalised controller opens a changed point by the
flash at the restart state (D4) and requires it to report the new set (ADR 0005 D6 `active_set`; W3 rulings R1-4's
`vanishing_slot` asks the kernel at the full step). Not a count-lattice difference: a T05b restart rule whose
opening is not the flash's. Default (Risk 1): dispatch keeps E-F5-1; no production phase logic changed.

**Mutations (the test bites).** Restart selection without the lattice (always the largest-α candidate) on
g8/SYN-001-A02-355-liquid-guess: 13 bundle differences, first `artifacts/failure-bundle.json:<file>`. Every
TWO_PHASE forced opening read LIQUID: same case 3 differences, first `attempt_opened:U-FLASH: TWO_PHASE -> LIQUID`;
k05/SYN-001-nominal (tear path) 1 difference. Committed as `test_the_forced_path_bites`.

## F5-W5 (LINE07-F5-W5): D6 `confined_exclusive` both ways (E-F5-8) and E-F5-9 in full (2026-12-22)

Branch `wp/F5-W3` from b178b735. D6 lives in `src/openflowsheet/phase/exclusion.py` (declaration, validation,
omission, exclusion, limitation), read by `phase/trials.py` `run_trial_set` (the omitted `near_pure[<k>]` jobs),
`phase/stability.py` `tangent_plane` (`_admitted`, `_pass_claim`) and `phase/multiphase.py` (`_opening`, the flash
entry's validation). No existing method declares it, so no existing job, witness or claim changes.

- **DECISION F5-W5-1** (where the declaration lives). D6's `confined_exclusive: [<component>]` is a face attribute
  beside `supports` and `composition_free_k` (a sequence of component names), validated at the flash entry and at each
  read: a name outside the face's components is refused `component_unknown(<component>)` (the catalogued input
  refusal). A registered `property_method` payload has no payload schema (`registry/descriptor.py` `PAYLOAD_DEFS`;
  adding one would move every method descriptor's `stability` and so F0), so the payload field and its schema wait
  for X21, which decides its method's declaration. Alternative: a payload field read by `compose_native`. Reversible
  by: moving the validation into the descriptor schema when X21 adds the field.
- **DECISION F5-W5-2** (the limitation when both apply). Under the declaration every pass is `local` (also at a point
  where nothing was excluded: D6 says "every pass"); the limitation is `confined_exclusion(<k>)` (one per declared
  component, `; `-joined, definition order), after `LOCAL_LIMITATION` and `; ` when the test is not exhaustive. An
  excluded end stays in `trials` (the record) and is out of the witness, the minima and `tm_min`; its retained point is
  `None`. `within_tau_beta` keeps its own limitation (it never sees the face). New notice `confined_exclusion`
  (component) in `messages/catalogue/notices.yaml`.
- **DECISION F5-W5-3** (an opening D6 forbids). "No unconfined slot ... is opened" applies to D1's opening too: an
  unconfined model whose feed's largest mole fraction is a declared component is no opening candidate. A feed with
  no candidate left (water-led and holding a component the confined model does not, e.g. water 0.6, N2 0.4) is refused
  `construct_unavailable(flash_face:confined_exclusive_opening, design-lane)`: what such a feed should open is a design
  question for X21 (escalated). Without a declaration the old `assert` path is unchanged. Not covered: a warm-start
  slot or a Newton iterate that becomes water-led (neither is opened by the test); the verifier
  (`verify/phase_check.py`, `verify/tpd_search.py`) does not read the declaration, so a declaring method's certificate
  would still search the excluded representation: left to X21 / F5-WO6.

**E-F5-8 result** (`tests/f5/test_confined_exclusive.py`, 9 tests). (a) Default, {FLUID(water)} at pure water,
380 K, 1e5 Pa: `fail`, witness FLUID w = (1, 0), tm = -0.24934667125269883 (closed form ln P - ln P_sat(380 K) within
1e-12); pure water flashes to {FLUID}, `exact`; Q4.A10 at T_d -/+ 0.01 K unchanged (`exact`, `near_pure[water]` on
FLUID run). (b) `confined_exclusive: [water]`: the same state `pass`, claim `local`, limitation
`confined_exclusion(water)`; pure water flashes to {FLUID(water)}; Q4.A10 keeps {FLUID, FLUID(water)} / {FLUID}, each
`local` with the limitation, `near_pure[water]` absent from FLUID's jobs. Mutations: the exclusion forced on the
default face passes the failing state; the witness filter removed fails (b)'s state with the FLUID witness; the
omission removed brings `near_pure[water]` back.
- **DECISION F5-W5-4** (O-2's "registered converged states of F5's exit tests"). `tests/f5/test_e_f5_9.py` reads
  E-F5-4's five registered states (X08.A2-A5: MG-LL, MG-VLLE third and two_thirds, PR-LL, PR-VLLE), E-F5-5's Q8.A3
  ice-water at f = 0.25, 0.75 and E-F5-8's Q4.A10 two-phase state at T_d - 0.01 K. E-F5-6's C = 1 states keep their
  own test (`test_fb04_probe.test_o2_at_the_probe_states`); Q8.A7's adsorbed slot takes no part in a stability test
  (Q8.R7). A fluid phase takes tm*(x) on its held root against `reference_plane`; a pure solid or a one-component
  confined fluid the scalar ln phi_k - d_k. Alternative: every E-F5-3 assertion's state. Reversible by: adding states.

**E-F5-9 result.** O-2: max |tm*| = 1.776e-15 at E-F5-4 PR-VLLE (8 states; MG-VLLE 8.9e-16 and 1.0e-15, the rest
0.0); E-F5-6's states 5.659e-15 (`test_fb04_probe`). Bound 1e-10 met with five decades: tau_tm = 1e-8 stands. Mutation:
each state read 0.01 K off and its last slot's first amount scaled by 1 + 1e-3 exceeds 1e-10 (the T shift alone
leaves MG-LL in equilibrium: its ln gamma has no T). O-8: a synthetic 50-pseudo-component `cubic.pr-v1` assay
(T_c 190-700 K, P_c 4.6-1.5 MPa, omega 0.01-0.9, k_ij = 0), equimolar, 1e5 Pa, stability test of the converged state,
F5-trials-v2: 53 jobs (50 near_pure, 2 Wilson, job 2), all components (no reduced set; claim `local` as tested).
Median of 3: **1.510 s at 800 K (1 slot, 28.5 ms/job), 1.721 s at 450 K (2 slots, 32.5 ms/job)**; host SMM-TR09,
AMD Ryzen Threadripper 2950X, one thread (OMP/MKL/OPENBLAS = 1). Probe: N = 10 at 800 K 0.190 s (13 jobs).

**Gates (head after this entry).** F0 PASS (M1 50/50 ... M9 42/42). Suites (tests/f5, x08, w3, the surface suites,
test_msg_*, test_package_imports, test_f1_builtin_identity; three parallel shards, no xdist in the venv): 3958 passed,
41 skipped, 24 xfailed, 1 failed -> re-pinned (below) and that file 52 passed. msg_catalogue check PASS (517
entries); doc_pages --check clean after regenerating `docs-site/messages/notices.md`; coverage_matrix --check clean;
registry_builtin --check clean; mypy on the four touched modules clean; whole-tree ruff check and format clean.
Codehealth `diff --base main`: PASS, 5 touched files, debt 232.60 -> 225.30 (stability.py 62.5 -> 57.4, trials.py
67.1 -> 64.9; multiphase.py and types.py unchanged; no rise). Doc anchors into multiphase/stability/trials/x08_methods
drifted by a line or so (warnings only; not rewritten).
**Pin moved:** the messages catalogue sha256 e7b8b561... -> e1ce58db2fcddeddf88265f3512cb461ca82e6396f23fa7e3665179e723847c4,
cause: the new notice `confined_exclusion`; re-pinned in the two `message_entry` fixtures
(`tests/fixtures/schemas/application_results/message_entry/{valid/phase_regime_mismatch,invalid/missing_code}.json`).

## F5-W5b (LINE07-F5-W5b): the verifier reads `confined_exclusive`; warm and converged slots guarded (2026-12-22)

From 2b63a50c. The verifier's own reading of D6 is `src/openflowsheet/verify/confined_exclusive.py` (`omitted`,
`barred`, `confined`, `breach`, `limited`), used by `tpd_search` (jobs, retention, end class, scan) and `phase_check`
(the `stability` row at either C, the audit's two rows). It imports nothing of `openflowsheet.phase`
(`test_phase_check_c1.test_the_check_does_not_import_phase`, extended to it).

- **DECISION F5-W5b-1** (confined slots become checkable). Contrary to the brief's premise, `phase_check` did not fail
  the fixture's states at 2b63a50c: it returned every row `unsupported` (a `FLUID(<c>)` slot was not checked at C = 1
  or at C > 1). Acceptance 1 and 2 need the row judged, so a `single` face's `FLUID(<c>)` slot whose support the face
  declares (Q4.R8) is now read on its own model, and at C = 1 such an inactive model is a candidate beside FLUID's
  roots. No registered method has one. Still `unsupported`: a `split` method's confined slot at C > 1, a confined slot
  at a βP point of C = 1, an ordinal (`FLUID(<c>).2`). Alternative: judge declaring faces only (the default face's
  failure is then not shown). Reversible by: `_single_family` returning `_fluid(label)`.
- **DECISION F5-W5b-2** (C = 1 and the claim). D6 says "every pass", so under a declaration the scalar test's claim is
  `local` too: `exact` fails at every C; `local` without a declaration still fails at C = 1. A pass's reason at C = 1
  is `confined_exclusion(water)`, then the barred candidates with their tm* (the record); at C > 1 the limitation
  follows `LOCAL_LIMITATION`. A breach (an `exact` claim, an active unconfined slot led by k, a declared name that is
  no component) fails the row before anything else, also for a claim that says `unsupported`.
- **DECISION F5-W5b-3** (the confined model is tested). Under a declaration the search adds `pure_phase[<k>]` on k's
  confined fluid models. Without it the declaration opened a hole: {FLUID} at (0.1, 0.9), T_d - 5 K failed by default
  (the `exact` claim's closed forms) and passed declared (a `local` claim runs none); now it fails, tm*
  -0.24700001350273615. Without a declaration the jobs are unchanged.
- **DECISION F5-W5b-4** (warm slots). `flash_face` drops the warm slots D6 forbids before any use (start and relabel
  record). None left, or a fed component no kept slot carries: the ordinary cold opening.
- **DECISION F5-W5b-5** (a converged forbidden slot). F5-W5-3's code fits: `construct_unavailable(
  flash_face:confined_exclusive_slot, design-lane)`, raised in `_closure`, the one place a flash result is made. A
  claimed state (`claimed_face`, ADR 0081 D2) is exempt: it opens as given and the verifier fails it.
- **DECISION F5-W5b-6** (the compiler digest, one re-take for F5-W5 and F5-W5b). F5-W5 put `phase/exclusion.py` in
  the v2 compiler's import closure but not in `COMPILER_MODULES`: at 2b63a50c
  `tests/f6/test_structure_v2.py::test_f5_the_compiler_closure_holds_the_material_face`,
  `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` and
  `tests/test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes` already failed. The
  module is added; `COMPILER_SHA256_PIN` 4884c0fb -> c4276c09 and, through `model_version` alone, the PERF-2 samples
  F1 c9fa29e7 -> e060e2d0 and F5D e3910dfe -> f0574da1 (with 4884c0fb forced, that test passes on the old digests).

**Results** (`tests/f5/test_confined_exclusive_verifier.py`, `tests/f5/test_confined_exclusive.py`). Declared, pure
water, 380 K, 1e5 Pa: pass, "confined_exclusion(water); excluded root[0] (tm* = -0.24934667125269883)"; default: fail,
"witness root[0] (tm* = -0.24934667125269883)". Q4.A10 at T_d -/+ 0.01 K declared: pass, "local search; global
stability not established; confined_exclusion(water)"; default: pass, "stable". Controls: the exclusion removed fails
the declaring state (row and search). The omission removed brings `near_pure[water]` back but does **not** fail the
state by itself: that job's end is water-led, so the exclusion still bars it. MG with MA declared at (0.45, 0.55),
300 K fails on the MB-rich LIQUID, tm* -0.01257750208757169, the MA-rich end `excluded`. A water-led warm slot, alone
or beside FLUID(water), gives the cold slots and records: FLUID+FLUID(water) at T_d - 0.01 K, FLUID at T_d + 0.01 K.
The same MG feed flashed with MA declared converges to an MA-led slot and ends in `confined_exclusive_slot`.

**Open, for F5-WO6 and the reviewer.** (a) Without a declaration the verifier's C > 1 search still tests no inactive
confined fluid model for a `local` claim (older than this work order; no registered method has one). (b) What a flash
refused by F5-W5b-5 should return instead is F5-W5-3's design question (X21).

**Gates (at 45577e68; only this file changed after).** F0 PASS (M1 50/50 ... M9 42/42). tests/f5, x08, w3, f6, the
surface suites, test_msg_*, test_package_imports, test_f1_builtin_identity, test_perf2_reconstruct, test_f8_v2_route:
4732 passed, 37 skipped, 25 xfailed, 0 failed. The first run, at 2aefb3fb, failed the two `test_structure_v2` tests
of F5-W5b-6. msg_catalogue, registry_builtin, doc_pages, coverage_matrix, mypy, ruff check and format clean.
Codehealth `diff --base 2b63a50c`: PASS, 7 touched files, debt 208.60 -> 194.00, no file rose; the new
`verify/confined_exclusive.py` at 10.0.

## F5-FIX (LINE07-F5-FIX): the review's must-fixes M-1 to M-3 (2026-12-22)

From be290bea; `docs/reviews/F5-review.md`. Tests in `tests/f5/test_f5_review_fixes.py`, on wrappers of Q4.A10's
fixture: no registered method has such a face.

- **M-1** (`verify/phase_check.py` `_one_equality_row`). ln f of every further active slot minus the first's, the
  worst signed value in the row. Pure water, 380 K, 1e5 Pa: {FLUID 0.4, FLUID.2 0.3, FLUID(water) 0.3}, and three
  FLUID slots with the third on another root, fail `equilibrium` at 0.24934667125269883, the two-slot control's value.
- **M-2** (`verify/confined_exclusive.py` `confined`). Every one-component confined fluid model gets its scalar test
  `pure_phase[<k>]`, declared or not; FLUID(N2) against {FLUID} at (0.1, 0.9), T_d + 5 K, claim `local`, fails at tm*
  -0.5877866649021191 with water declared and by default. This replaces F5-W5b-3's "without a declaration the jobs
  are unchanged" and closes F5-W5b's open point (a).
- **M-3** (`phase/exclusion.py` `unconfined`, `verify/confined_exclusive.py` `_unconfined`, written separately). An
  unconfined model holds every component some fluid model of the face holds. On (water, N2, sorbent), water declared:
  {FLUID} at (0.6, 0.4, 0), 400 K is refused (`flash_face:confined_exclusive_opening`) and fails; {FLUID(water)} at
  pure water, 380 K passes both.
- **DECISION F5-FIX-1** (a NaN worst value). A NaN difference is the row's value before any finite one, so the row
  fails, as it did at two slots. Alternative: skip it (the row could then pass an unanswered slot). Reversible by: the
  `key` in `_one_equality_row`.
- **DECISION F5-FIX-2** (no job twice). A model `_narrow` already tests (a `split` family's first model with a
  one-component support, such as a delegated `LIQUID: (NH3)`) is not added again by `confined`; its jobs are
  unchanged. Alternative: both, a duplicate `pure_phase` job in registered certificates. Reversible by: the filter in
  `tpd_search._pure_jobs`.
- **NaN trials** (review note; `_least_trial`). A NaN tm* is no answer: skipped, it hides no later trial and is not
  recorded as excluded. With no other trial the value is `None` ("no inactive candidate answered"), before NaN.
- **DECISION F5-FIX-3** (the compiler digest, one re-take). M-3 edits `phase/exclusion.py`: `COMPILER_SHA256_PIN`
  c4276c09 -> 86e9df42 and, through `model_version` alone, the PERF-2 samples F1 e060e2d0 -> 17d9685b and F5D f0574da1
  -> 6b449e9b (with c4276c09 forced, that test passes on the old digests). M-1 and M-2 touch no compiler module.

**Each test fails with its fix removed** (the `src` diff of each fix reversed, the tests run, the diff restored). M-1:
the three three-slot claims and the three-in-equilibrium pass fail, the two-slot control passes. M-2: both rows, the
NaN test and `test_the_search_omits_and_records` fail. M-3: both tests fail with either module alone reversed.

**Open, for X21.** M-3's rule makes a confined model unconfined where the face's fluid models hold one component between
them (FLUID and FLUID(water) on (water) or (water, sorbent)): a declaration there bars FLUID(water) too, in solver and
verifier alike. On (water) this is older than M-3. No registered method declares.

## F5-MM (LINE07-F5-MM): merge main, X11-T1 and PRISMA-WO4; manifest re-taken (2026-12-22)

Merges: main c7d43871 (79207fb4), wp/X11-T1 b54fc919 (fc0c550d), wp/PRISMA-WO4 6e23415e (76212487).

- **DECISION F5-MM-1** (one re-pin, unions with main's side first). `COMPILER_SHA256_PIN` 86e9df42 (F5) and 76f2c644
  (main) -> c8dca8b1 (F5's `phase/` changes over main's modules). Message fixtures' catalogue sha256 e1ce58db (F5) and
  57a2a97d (main) -> 2a9b3e34. PERF-2 new table `MERGE_F5_MAIN_MOVED`: F1 cold and replay ab7e9675 (main) / 17d9685b (F5)
  -> f084a2ec, F5D b74a4bc7 / 6b449e9b -> 880cfda2. Proof: with 76f2c644 forced (a `sitecustomize.py`, so the sample
  subprocess sees it) and main's F1 and F5D digests in that table, `tests/test_perf2_reconstruct.py` passes (32 passed,
  8 skipped): digest and x unmoved. `HARVEST_SIZE` (143, 1424, 199) (F5) and (146, 1445, 199) (main) -> (147, 1456, 202).
  `docs/support-matrix.md` re-emitted; registry unmoved (7485945a, main's). F0 PASS at 76212487.
- **DECISION F5-MM-2** (manifest). `evidence/F5/7621248755a530c33daea6b367f0ba2023e1085e/`, from 1e44280c's (which
  stays). `HARVEST_SIZE` -> (148, 1466, 205). Status `tested`; review pending the human sign-off.
- **The wide run at the final head** (`f5mm-wide`, c6ea558f, 255 files): 5968 passed, 1 failed, 37 skipped, 25 xfailed, F0 PASS. The
  failure, `tests/x11/test_x11_fit.py::test_x11_a_10000_point_fit_within_two_seconds`, measured 2.071 s against 2.0 s under host load; alone at the same
  head 0.958, 0.975 and 0.972 s. CI run 51084207181 (complete suite, same head): `success` on all four legs. Merged into main 2d509343.
