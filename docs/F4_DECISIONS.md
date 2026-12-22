# F4 build decisions (ADR 0063; append-only)

## F4-WO1 (vocabulary `vocab-v1`, legacy adapters, the `vocab` validator)

- **DECISION F4-WO1-1** (D1 is silent on the following fields; no byte depends on them): `Psat` and
  `Tsat` have `index: none` (legacy names carry no component); `phase_specific` is false for `Psat`,
  `Tsat`, `h_ig`, `s_ig` and true for the rest; `derivatives` (max order) are T1 P1 n1 for `h s g v Z cp
  lnphi`, T1 for `Psat`, P1 for `Tsat`, T1 n1 for `h_ig`, T1 P1 n1 for `s_ig`; kinds of the items outside
  D1's table: `Z`, `lnphi` dimensionless, `Psat` pressure, `Tsat` temperature (same on every basis); `g`
  takes `h`'s kinds (the table's row). Alternative: other orders or indices. Reversible by: editing
  `methods/vocabulary.py` (nothing reads these fields yet).
- **DECISION F4-WO1-2:** the `vocab` token name of `lnphi[c]` is `lnphi` (the token grammar has no
  brackets); `vocab:lnphi_NH3` is `capability_unknown`.
- The three kinds D1 adds to ADR 0062 D1's table (`segment_molar_heat_capacity`, `segment_molar_volume`,
  `specific_heat_capacity`) were already in `units/__init__.py` and ADR 0062's table (F2); nothing to add.
- Two F1 tests that used `vocab:h` as the unknown example now use `vocab:lnK` (not a `vocab-v1` item).

## F4-WO2 (compose, delegating methods, identity; SL-05)

Commits a2bd71e3 (compose, description, lock view, `DELEGATE` in the adapters), 1de2c5cf (the four
descriptors, `registry/builtin/methods.json`), 7fed783d (tests), 4c13eac1 (wheel probe).

- **DECISION F4-WO2-1** (D2 and M2 (i) disagree on four `describe()` fields): D2 fixes
  `state_definition = evaluation-state-v1`, `phases = ()`, `flashes = ("TP",)` and makes
  `provider_id` the method id; M2 (i) asks every field but shifts and identity hashes to equal the
  legacy provider's. Read: D2's fixed fields hold D2's values, every other field equals the legacy
  provider's (asserted per field, `tests/f4/test_compose.py`). Alternative: legacy values for
  them. Reversible by: editing `compose()`'s `replace(...)`. Question for the reviewer.
- **DECISION F4-WO2-2** (implementation sets narrow): `methods/compose.py` and `lock_view.py`
  import nothing from `records` or `registry` beyond `registry.tokens` and `registry.selfhash`
  (and `registry.descriptor` under `TYPE_CHECKING`, which the AST scan counts). D2's file rule
  (`legacy_path_for`'s) is applied to the lock's SHAs and the committed `records/legacy_index.json`
  without recomputing a SHA; a test holds it equal to `legacy_path_for`. A method's factory is its
  adapter module's `DELEGATE`, so ADR 0060 D3's closure of the factory module holds the adapter,
  `compose.py`'s closure and the delegated legacy module; the generator joins the legacy D6 set.
  Sets: 16 (pr-c1, iapws95), 18 (wilson), 25 (coolprop) modules. Alternative: import
  `legacy_views` (the closure grows by about 25 modules: registry, records, messages). Reversible
  by: importing it and regenerating.
- **DECISION F4-WO2-3** (convention is F4-WO3): `reference_convention` and
  `describe_method().convention` are the delegate's native convention; `shifts`, `bridges`,
  `boundary_records` empty.
- **DECISION F4-WO2-4:** each substream component's lock id must equal the delegate's component
  id (else `records_not_delegable`): the frozen results key `lnphi_<c>`, `n_<c>` and `k_values` by
  id, and renaming them is not "the legacy provider unchanged". A composed result is the
  delegate's with `provider_id` the method id.
- **DECISION F4-WO2-5** (D3, D5 at WO2): routing is per item (`vocab` tokens carry no phase);
  `compose` takes the method set's `assign` as an optional keyword (D2's signature is silent); an
  item routed to an add-on source is `construct_unavailable(property_source:<id>, X17)`; non-empty
  `method_options` of a delegating method is `construct_unavailable(method_options:<id>, F4)`; an
  `assign` naming an item or source that does not provide it is a `ValueError`. The revision
  schema's `MethodSet` (`sources?`, `assign?`) is not added here (no WO2 file is a schema; the
  work order that compiles method sets adds it).
- **DECISION F4-WO2-6** (payload values D2 does not fix): `family` cubic / gamma-phi / helmholtz;
  `required_fields` `["identity"]` (`["formation", "identity"]` for iapws95, D2's words);
  `phase_models` LIQUID, VAPOR (support: the substream; `fluid_model` derived: `single` iff a FLUID
  model); `vocabulary {version: vocab-v1, items}`; `derivative_orders {T: 1, P: 1, n: 1}`;
  `attributes_read []`; `convention_capability {native: <legacy convention>}`; `domain_rules
  {domain: delegate}`; `provides vocab:<item>:1`; status `implemented`; `pip_extra` the legacy's.
  No `property_method` v2 payload schema is installed (the kind stays `preview`).
- **DECISION F4-WO2-7:** `records_not_delegable` and `source_conflict` are raised as `Coded`
  but not yet catalogued (ADR 0063's work order 6, close-out, owns the catalogue).
- **Observation (for the reviewer):** `s05`'s water record carries no InChIKey (only `l01`'s H2O
  does), so D2's iapws95 rule as written refuses the record the legacy IAPWS-95 basis names; the
  tests compose it on `l01`'s H2O.
- **I8 registration (F4-WO2):** the built-in tables gain `methods.json` (4 `property_method`
  descriptors; 57 descriptors in 4 tables -> 61 in 5). `registry_sha256` (E-F1-5,
  `tests/fixtures/registry/builtin-sha256.txt`) `1b7db34e39229654a2155069f505267d4d42f687b67de18aaec8f6c2422362e5`
  -> `faa8bdca3c68ad60ec9db9fe2729509a2d40ef2e1019d7706389ab24ae8badea`; `tables.sha256` gains the
  `methods` line, the other four unchanged. The served tool-list digests do not move
  (`tests/test_t08_w2_surface_digest.py` 15 passed unchanged). F1 tests that enumerate the tables
  register the new one: `test_f1_builtin_identity.py` (the table set, `prevalidated`),
  `test_f1_legacy_builtins.py` (61 in 5; the composed ids beside the legacy part),
  `test_f1_discovery.py` (a composed method's factory is its adapter's `DELEGATE`).
- **F4-WO2-7 reversed (same work order):** E-F1-10 and E-F3-11 require every code a source file
  raises to have a complete catalogue entry, so `records_not_delegable` and `source_conflict` are
  catalogued now (`messages/catalogue/refusals.yaml`, beside `construct_unavailable`). Catalogue
  digest `430780d5bb11d8801710034af6df5b689b00c2cf717a9d13ea07a1ce202607ce` ->
  `8708044781f727f312194e4b3d454a8a179b92e23490987422671583cb0e0d60`.
- G20 (`tests/test_t07_global_state.py`): `compose.py` holds no module cache (the legacy index is
  read per composition), so no allowlist entry. That edit moves the four composed methods'
  `self_sha256`: `registry_sha256` `faa8bdca…` -> `bd1784655943608b017f7c37e03b68052da809ed7f95397092a90a41ed763283`
  (the WO2 end state; from `1b7db34e…` at WO1).
- **I8, application-result fixtures:** `scripts/t07_schema_fixtures.py --write` regenerates six
  (R-015, real responses): two `message_entry` (the catalogue digest) and four
  `capability_page`/`capability_descriptor` fixtures, whose "first property method" is now
  `composed.coolprop-heos-v1` (registry order sorts `composed.*` first) instead of
  `coolprop-heos-v1`. Served tool-list digests: unchanged.
- `docs-site/messages/refusals.md` regenerated (`scripts/doc_pages.py`) for the two entries.
- **WO2 acceptance, measured at 1890324f (docs page after):** (1) `tests/f4/test_compose.py` 26
  passed. (2) `tests/f4/test_m2_bitwise.py`: M6's 8 requests, widened, 32 results, 606 floats
  bitwise (coolprop 103, iapws95 104, pr-c1 207, wilson 192). (3) `tests/f4/test_point_check.py`:
  fresh compositions at the solved states of C1-FLASH-F1-M02-v1, GP-C1, TH-C1, TH-C2: 4125
  solver-side results, all `ok`, 13959 floats bitwise. (4) `grep -rln _implementation_sha256 src/`:
  the seven legacy provider files (`thermo/{coolprop_heos,iapws95,pr_c1,pr_lib,syn001,wilson_ig,
  wilson_ig_v2}.py`); F0 PASS 9/9 at 1de2c5cf (first descriptor commit) and at 1890324f. (5)
  `wheel_data_check.py --f1-f3` at 1890324f: 5/5 PASS, `composed.iapws95-v1` descriptor
  `d6ed17d7…ade1ec8`, self `2a17f28e…09ebb0a1` equal in wheel and checkout. (6) surface suites,
  F1/F2/F3, f4, msg, rel_wheel: 3833 passed, 3 failed (the message docs page, regenerated after).

## F4-WO3 (convention, anchors, bridges, shifts; SL-07)

Commits f5e35057 (`methods/convention.py`, compose on a convention, adapters' ideal-gas anchors,
catalogue), then the tests, the Q2.A11 generator and this log.

- **DECISION F4-WO3-1** (D2's signature is silent on the convention): `compose(...,
  convention=None)`; `None` is the delegate's native convention (the WO2 behaviour: no anchor is
  evaluated, every WO2 test and M2's 606 floats unchanged). Alternative: default
  `ELEMENTAL-ref-v1`. Reversible by: the default of one keyword.
- **DECISION F4-WO3-2** (records, the open D2 point not resolved): every composed IAPWS-95 test uses
  `l01`'s H2O (formation Δf h°(ig) = −241 822 J/mol, no s°). Q2.A11 (a) is asserted as written for
  the anchor values (h^m, s^m within 1e-12 rel of the generator) and the S shift (−s^m exactly, the
  entropy datum); the h shift is Δf h° − h^m exactly (not −h^m: `l01` has formation data), so
  h_shifted(ig; T°) = Δf h° within 2 ulp and the LIQUID control is h_shifted(L) − Δf h°. Q2.A11 (c)
  reads `s05`'s H2O record directly (`check_reaction`), Q2.A2 (ii), A8, A9 (b) `s10`'s.
- **ESCALATION F4-WO3-3** (design lane; Q2.R9 (c) as written): `wilson-ig-v2` declares T in
  [300, 400] K, so T° = 298.15 K is outside its box by 1.85 K, and every `s10` component is refused
  `anchor_unavailable(composed.wilson-ig-v2, <c>, ig, cause: out_of_domain)` on
  `ELEMENTAL-ref-v1` (admitted on its native convention). Its VAPOR is an ideal gas whose box comes
  from the Psat fits, not from the vapour model. Consequences: no registered method composes `s10`'s
  H2O on the elemental convention, so Q2.A2 (ii) runs H2O's `s10` record on a test-only ideal-gas
  method; Q2.A1 runs on PR-C1, IAPWS-95 and CoolProp, not Wilson. Question: may an `ig` anchor
  evaluated by a method's ideal-gas model skip the declared T box? Choice made: refuse as ruled (no
  code exemption). Reversible by: an exemption in `wilson_ig_v2._ideal_gas`.
- **DECISION F4-WO3-4:** a delegate evaluates anchors `ig` (its adapter's ideal-gas evaluation) and
  `l` (its LIQUID of pure c at (T°, P°) through `evaluate_phase`); `aq` and `s:<form>` are not
  evaluated, so such a component is bridged or refused `anchor_unavailable`. The anchor
  evaluation's context is `EvaluationContext(<method id>, <delegate data_sha256>)` (the legacy
  providers read none of it).
- **DECISION F4-WO3-5** (CoolProp, Amendment 3): the anchor runs the provider's guard first (its
  refusal is the cause: `coolprop_unavailable` without the extra), then the declared box, then the
  private `_jet` at (T°, ρ° = P°/(R T°)) on the `AbstractState` the guard built (not a second one),
  as `evaluate_phase` orders guard and box. PR-C1 and IAPWS-95 check the box
  (`describe().domain`) and evaluate `pr_c1.h_ig` and `iapws95.phi_jet`.
- **DECISION F4-WO3-6** (`MethodDescription`, preview): adds `entropy_shifts`, `notices`,
  `entropy_refused`, `anchors` (c → (phase evaluated, native value)); `bridges` holds `Coded`.
  `anchor_bridged` carries a `datum` param naming its provenance (`transitions[a->φ]` or
  `formation[φ] - formation[a]`, Q2.R8 "both entries"). `entropy_datum` is recorded only for a
  method providing `s` (a PR-C1 composition carries none: it reports no s).
- **DECISION F4-WO3-7** (reaction checks): `convention.check_reaction(records, ν, reads)` refuses
  `component_not_reaction_consistent(<c>)` for a non-zero ν without Δf h° (`reads="h"`) or without
  s° (`"g"`: Δr s, Δr g, K, affinity, free-n Gibbs). No unit declares reactions on a v2 method yet
  (F4-WO4, F5); the function is what they call.
- **DECISION F4-WO3-8** (assertions checked at the convention level, the rest waits for F4-WO4):
  Q2.A9 (a)'s "a converged {m1} flowsheet keeps every ĥ when m2 joins" is checked as m1's shifts
  bitwise equal over {m1}, {m1, m2}, {m2, m1}; Q2.A5's "across a non-reacting boundary" as both
  methods' h_shifted = 0 (the boundary is D5, F4-WO4); Q2.A12 (e) as: the flash reads no shift,
  and SYN-001's TP flash at HTR-T gives β = 0.101 368 723 426 727 76 within 1e-12 beside the (i)
  and (ii) shifts (F4 composes no SYN-001 method). Q2.A2 (iii), A4, A5, A6, A8, A9 (a), A11 (d),
  A12 use synthetic methods (test doubles of `AnchorEvaluator`, closed forms) and synthetic records.
- **Generator:** `docs/derivations/scripts/f4_convention_reference.py` (`--check`, 8 claims): 50-digit
  φ° forms on `s05_reference.py`'s coefficients; h_ig 45 902.570 301 197 764 945 8 J/mol, s_ig
  125.529 406 457 013 861 318 6 J/(mol K), LIQUID controls −44 012.428 328 641 234 53 J/mol and
  −118.914 200 335 262 723 1 J/(mol K), δ(Δvap h° = 44 000) 12.428 328 641 234 53 J/mol; claims
  ln(P°/P_sat) > ε_σ and every smallest error and mutation > 1e3 × its bound. These equal the
  rulings' scratch digits (§15).
- **I8 registration (F4-WO3):** `convention.py` joins the four composed methods' implementation
  sets (`methods.json`, `modules`); `registry_sha256` `bd178465…` (WO2 end) -> `c4588881d3004b67007a6c191534257b8e88a2e47100d0d6f6fc8b24432ca26e`.
  Catalogue: refusals `anchor_unavailable` (optional `cause`), `convention_mismatch`,
  `component_not_reaction_consistent`; notices `anchor_bridged` (optional `datum`),
  `entropy_datum` (`anchor_undetermined` reuses its `records.yaml` entry). Catalogue digest
  `87080447…` -> `4494240e8bf12baa4a6c1df46466d9a1ea2e411b44a280320375457fd79d2320`; the two
  `message_entry` fixtures and `docs-site/messages/{refusals,notices}.md` regenerated; the
  capability fixtures moved with the first registry change. Served tool-list digests unchanged.
- **WO3 acceptance, measured:** (1) `tests/f4/test_convention.py` 24 passed (20 tests named by id;
  Q2.A1 on 268 + 1513 + 1489 solver-side states of M02, TH-C1, TH-C2; Q2.A11 (a) h_ig rel 0.0,
  s_ig rel 2.3e-16; Q2.A11 (b) with CoolProp 8.0.0: 118 admitted, 5 refused `out_of_domain`
  (CycloHexane, D4, MethylPalmitate, MethylStearate, p-Xylene), each admitted on
  `COOLPROP-DEF-ref-v1`; without the extra `anchor_unavailable` cause `coolprop_unavailable`, (b)
  skipped as unsupported). (2) E-F4-3 PR-C1: h_shifted(ig; T°) − Δf h° = 0.0 for N2 and CH4;
  departures −7.688 and −18.148 J/mol; the vapour-root mutation fails beyond 2 ulp. (3)
  `anchor_unavailable`, `anchor_undetermined`, `convention_mismatch` triggered and catalogued. (4)
  F0 PASS 9/9 (after the test commit's last source edit); `test_m2_bitwise.py` 606 floats bitwise;
  `tests/f4`, `test_msg_*`, `test_f1_*`, `test_f2_*`, `test_f3_*`, `test_t07_*`, `test_t08_w2_*`,
  `test_m07a_surface_chain.py`: 3831 passed, 28 skipped, 3 xfailed, 0 failed;
  `registry_builtin.py --check` clean; `f4_convention_reference.py --check` PASS; ruff, ruff
  format, mypy clean on the touched files.
- **Left:** the `cubic.pr-v1` half of E-F4-3 (F4-WO5); Q2.A9 (a)'s flowsheet half and Q2.A5's
  boundary (F4-WO4); O-13 (aarch64 floors, CI's arm runner); escalation F4-WO3-3.

## F4-WO4a (MaterialModel, the point solve, scales; SL-08)

Commit d050952f (`material/{model,point_solve,scales}.py`, `tests/f4/{material_support,
test_material_model,test_scales,test_entries_read}.py`).

- **DECISION F4-WO4a-1** (D7's "one CasADi callback per method" vs `compile/casadi_backend.py`
  being the only CasADi importer, `tests/test_k01_compiler.py:404`): `MaterialModel.blocks()`
  returns one backend-free `compile.spec.PropertyBlock` per composed method (`MethodBlock`, inputs
  the stacked (n, spec a, spec b) of its points, pattern block-diagonal, dense per point), which
  the backend wraps as one `_BlockCallback`. `block_inputs()` gives `ProblemSpec.block_inputs`.
  Alternative: import CasADi in `material/`. Reversible by: moving the wrapper. Not yet compiled
  through `compile_problem` in a test (left for SL-11).
- **DECISION F4-WO4a-2** (point-solve seed, D-S3 silent): seed and bracket are pure functions of
  the point key: the method's declared T box, seeded at its upper end for VAPOR, lower end for
  LIQUID, midpoint otherwise; safeguarded Newton (sign bracket, box clip, step halving on a
  refusal), R-595's convergence rule on relative T corrections. No warm start (a seed from an
  earlier solve would make the bits depend on history, against D7's exact cache). Cost measured:
  3 to 12 iterations on O-1's points. Reversible by: `MaterialModel._evaluate`'s seed line.
- **DECISION F4-WO4a-3** (row scales; D6 fixes only ĥ's): the PH row Ḣ − ṁĥ is reported over
  ṁ·`scales["specific_enthalpy"]`, PS over ṁ·`capacity_ref` (J/(kg K)), TP over s_T. The solve
  never tests a scaled residual (scale-free step rule), so this choice moves no converged bit.
  `energy_scales` also refuses `scales["specific_enthalpy"]` ≠ capacity_ref·s_T exactly (D6's "=").
- **DECISION F4-WO4a-4** (`entries_read`, ADR 0067 D6 silent on which entries a delegate reads):
  a `file`/`record` delegate reads its admitted records whole (D2 admission: exactly the lock's
  data), so every entry of each component in the active phase's support; `inchikey`
  (`composed.iapws95-v1`) reads none at a state (identity and formation are composition-time,
  in `describe_method()`). `entry` = the entry's `property`, `:<phase>` appended when the entry
  names a phase; `validity` = its declared box (empty when none).
- **DECISION F4-WO4a-5** (refusals, I4): a spec pair other than TP/PH/PS, a `smooth`
  formulation, an item the method does not provide are `construct_unavailable(..., F4-WO4)`;
  more than one candidate or a mode other than `fixed` is `construct_unavailable(
  state_point_phases:discovery, F5-WO1)`. A solve failure is a `DomainError` (invalid trial state).
- **DECISION F4-WO4a-6:** ṁ uses each record's `molar_mass` (`l01` H2O 0.01801528 kg/mol), not
  IAPWS-95's 0.018015268 (rel. 7e-7 apart); ĥ in J/kg follows the record. For the reviewer and
  FB-04's registration (SL-01): which M its ĥ values assume.
- **Observation:** ∂h/∂n_c from the providers is taken at fixed T, P and the other amounts; the
  central-difference check confirms it on PR-C1 (five components) and Wilson (three).
- **Acceptance, measured at d050952f:** (1) `test_material_model.py` 10, `test_scales.py` 3,
  `test_entries_read.py` 3 passed. Q1.A2 met as written (T − T_sat > 20 K both sides, single phase
  by the TP flash, round trip ≤ 1e-11·max(|ĥ|, 1e5)). E-F4-5: point scales and ĥ step bounds
  bitwise equal with Δf h°(H2O) + 1e6 J/mol (the shift moved by exactly 1e6, the control).
  (2) **O-1** (composed IAPWS-95, `ELEMENTAL-ref-v1`, 10 points; PH from the TP point's ĥ):
  achieved scaled residual |Ḣ(T*) − ṁĥ|/(ṁ s_ĥ) = 0.0 at 9 points, max 1.616e-14 at
  (700 K, 30 MPa); round trip max 1.396e-16 (same point); |T* − T| max 1.819e-12 K (300 K, 1 atm).
  **FB-04 inlet (623.15 K, 3.0 MPa, VAPOR): scaled residual 0.0, round trip 0.0, |ΔT| 6.82e-13
  K, 6 iterations.** (3) Jacobian vs central differences (step 1e-6·|x_j|, error scaled by
  |x_j|/max_j|J_ij x_j|), PH VAPOR: iapws95 1.29e-10, pr-c1 2.68e-10, wilson-ig-v2 1.46e-10,
  coolprop-heos-v1 2.27e-10; bound 1e-6. (4) F0 PASS 9/9 at d050952f; `tests/f4` (incl.
  `test_m2_bitwise.py`, 606 floats), surface suites, F1/F2/F3, msg, `test_k01_compiler.py`: 3895
  passed, 28 skipped, 3 xfailed, 0 failed; `registry_builtin.py --check` clean; ruff, ruff format,
  mypy clean on the touched files.
- **Not done (stop, for the orchestrator):** the `solve-policy` schema member `energy_check`
  (D6) is NOT added. `application/operations.py:834` embeds `solve-policy.schema.json` in a
  served tool's input schema, so the edit very likely moves the served tool-list digest, which
  the brief says to ask about first (register number, chain link id). `scales.py` reads the
  policy mapping and needs no schema change to work; a v2 policy carrying `energy_check` would
  fail today's `additionalProperties: false` until the member lands. `scales["specific_enthalpy"]`
  needs no schema edit (`scales` is a free map of positive numbers). Registry/catalogue: no move
  (no descriptor, no catalogue code, no composed-method module touched).

## F4-FR1 (fix round after the slice review SL-09, `docs/reviews/F4-slice-review.md`)

- **ADR 0063 Amendment SL-09** (commit baccb27b, isolated): D2's `composed.iapws95-v1` bullet
  (ruling 2, the review's clause text), D4's water sentence (`s10` refused for IAPWS-95, serves
  `composed.wilson-ig-v2`), M2 (i) (ruling 1). Shown on the ADR's acceptance card.
- **F-1** `material/point_solve.py`: at T's rounding floor the solve returns, converged by R-595's
  step rule (a correction of at most one ulp of T): the sample itself when the Newton correction
  rounds to zero (`candidate == t`), or, when the bisection midpoint of a finite bracket equals
  one of its ends (adjacent doubles), the end with the smaller |r| (the lower end on a tie),
  without re-sampling. Both end samples are kept; the result stays a function of the key. Tests:
  `tests/f4/test_point_solve.py` (synthetic: both floor branches, the tie, purity); O-1 and Q1.A2
  at n in {1, 7, 100} mol/s; the review's failure (a) on `l01`'s water (admission bypassed);
  FB-04's inlet at n = 100. All seven new or extended tests fail on the old solve (measured).
- **F-2** `methods/compose.py` `_admitted`: rule `inchikey` renamed `identity`; water by InChIKey,
  a record without one by CAS 7732-18-5; `molar_mass.value` a float equal to `iapws95.M`
  (`Delegate.cas`, `Delegate.molar_mass`), else `records_not_delegable` (catalogued; no catalogue
  move). `material/model.py` `_masses`: no code change, docstring states the guarantee
  (DECISION F4-FR1-1: the model keeps dividing by the record's M, which admission now makes the
  kernel's). Tests moved to `s05` (`compose_support.METHODS`); the formation-data path (Q2.A11
  (a), E-F4-5) on an `s05`-derived record carrying `l01`'s `formation` and source, registered in
  the in-memory store (`compose_support.water_with_formation`). Refused, tested: `l01` (M
  0.01801528), `s10` (0.018015, no identifiers), `s05` with M one ulp off, `s05` with hydrogen's
  InChIKey; admitted: `s05`, `s05` with water's InChIKey.
- **DECISION F4-FR1-2** (the review's F-2 also asks for the M check on
  `composed.coolprop-heos-v1`; ruling 2's text covers IAPWS-95 only): not built, it needs ADR
  text. Measured: all 123 `s07` records' `molar_mass` equal CoolProp's fluid `M` bitwise, so the
  check would be inert. Default for the ruling round: add "`molar_mass` equals the fluid table's
  M exactly" to D2's CoolProp bullet and build it. Reversible: one clause in `_admitted`.
- **F-3** `material/model.py` `_extensive` calls `convention.shift_flow` and `shift_derivatives`
  (deltas over every component, 0.0 where none, as before). Same bits as before except
  Q2.A7's −0.0 → +0.0. Q2.A1 now checks at every recorded state that the production values are
  bitwise the helpers' (sequential n_tot); Q2.A7 checks the production path at n = 0 with h < 0
  and Δ < 0 gives +0.0 (the old `_extensive` gave −0.0).
- **F-4** Jacobian check: every kind (PH, PS; specific, molar, extensive) on water, PR-C1's three
  h kinds, Wilson PH, CoolProp PH and (Ṡ, P). Scale (stated): e_ij = |CD_ij − J_ij|·|x_j| /
  max(|J_ij x_j|, 1e-3·|y_i°|), y_i° the output on the native convention at the same state (no
  shift in the scale), step 1e-6·|x_j|; bound 1e-6. Every entry above the floor is a relative
  error of J_ij itself; the floor judges only the exact-zero entries (dT/dn at fixed ĥ and the
  like), whose CD is rounding. Measured worst e_ij: water 2.09e-7 (an exact zero, v vs n),
  every non-zero entry ≤ 1.3e-8; PR-C1 1.11e-7, Wilson 5.49e-9, CoolProp 1.55e-7.
- **Notes acknowledged, no action here:** F-5 (SL-11), F-6 (widening), F-7 (refuse a record
  without `molar_mass` at registration; one summation loop), F-8 (state the native results on
  `ComposedProvider`), F-9 (PS floor in SL-10; pin 606 and 13959).
- **I8 registration (F4-FR1):** the `compose.py` and `legacy_adapters/iapws95.py` edits move the
  four composed methods' `self_sha256`: `registry_sha256` `c4588881…` (WO3 end) ->
  `8b930a46226d02ee77ac105ecd54b16f665d5d1bb199c90d6dd181d18ec647b5`
  (`tests/fixtures/registry/builtin-sha256.txt`); `methods.json`, `tables.sha256`, the catalogue
  and the served tool-list digests unchanged (surface suites pass unchanged).
  `material/{model,point_solve}.py` are in no identity set (F-5, SL-11).
- **FR1 acceptance, measured at cd1d3d14:** (1) O-1 at n in {1, 7, 100}, 30 solves: achieved
  scaled residual max 3.462e-14 ((300 K, 1 atm, LIQUID), n = 7), round trip max 3.100e-14
  ((700 K, 30 MPa), n = 100), |T* − T| max 3.183e-12 K, 3 to 13 iterations; FB-04's inlet 0.0
  and 0.0 at every n, |ΔT| 1.137e-13 K. The review's failure (a), `l01` (300 K, 1 atm, LIQUID):
  n = 7 residual 9.231e-15, n = 100 1.034e-14, |ΔT| 2.046e-12 K. Failure (b), FB-04's inlet PH
  from the reference ĥ at n = 100: T − 623.15 = −2.274e-13 K, residual 6.462e-16, 6 iterations.
  Q1.A2 passes at n in {1, 7, 100}. (2) `s05` admitted; FB-04 inlet ĥ − reference = 1.164e-10
  J/kg (bound 1e-5); `l01` and `s10` water refused `records_not_delegable`. (3) ADR amendment in
  baccb27b alone. (4) `test_m2_bitwise` 103 + 104 + 207 + 192 = 606 floats, the point check
  484 + 2330 + 5585 + 5560 = 13959 floats, unchanged. (5) F0 PASS (M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42); `tests/f4`, `tests/test_f1_*`, `tests/test_t07_*`,
  `tests/test_t08_w2_*`, `tests/test_m07a_surface_chain.py`: 2800 passed, 28 skipped, 0 failed;
  `registry_builtin.py --check` clean; ruff, ruff format --check, mypy clean on touched files.

## F4-FR2 (F5 slice review F-2: the W5 pin holds `methods.json`)

- **Measured on wp/F4 at 9a112f6a:** `tests/test_s19_w5_gate.py::test_s2_the_real_chain_passes_a_comment_edited_tier_3_step`
  FAILED (`predict exit 1`, "held None, generated [...]" for every `methods:property_method:composed.*` row). F4 added
  `methods.json` to the generator (`registry_builtin.METHODS_TABLE`) but `scripts/w5_identity.py` `measure_facts` did
  not hold it.
- **Fix:** `measure_facts` holds `METHODS_TABLE` beside `RECORDS_TABLE`, `MATERIAL_TABLE` (same `getattr` pattern as
  DECISION F2-S2; a root before F4 yields none). After: `tests/test_s19_w5_gate.py` 63 passed; `w5_identity.py sets
  --check` PASS (|R| 80, |F| 42, tiers 38/28/13/1, T-2a 27 unit hashes); F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42). No registry byte moves (the script is not hashed into any record).

## F4-WO2-6a (SL-18a2: the composed methods provide `conn:mat-v1`), 2026-11-30 (base c4b42cb6)

Brief `docs/briefs/LINE07-SL-18a2.md` (main). Erratum to F4-WO2-6, from stop S18a-Q1 (`docs/F6_DECISIONS.md` on wp/F6).

- **DECISION F4-WO2-6a.** Each of the four composed methods provides `conn:mat-v1` besides its `vocab:<item>:1`
  tokens (`COMPOSED_CONNECTION` in `scripts/registry_builtin.py`; first in `provides`, as the legacy methods' `conn:`
  token is). Reason (orchestrator ruling S18a-Q1, by the ADR text): ADR 0060 D5, "a method provides `conn:` tokens for
  every definition it supports"; a composed method is written against `MaterialModel`, i.e. ADR 0062's `mat-v1`
  definition (D7); E-F6-16 requires `std.turbine` with `composed.iapws95-v1` on `mat-v1` to admit. Not `conn:nTP-v1`:
  that would admit the legacy units on composed methods and change existing verdicts. Reversible by: the
  `COMPOSED_CONNECTION` line in `composed()`.
- **Hash moves** (all by the committed generators, `registry_builtin.py --write`, `t07_schema_fixtures.py --write`):
  `registry_sha256` `8b930a46226d02ee77ac105ecd54b16f665d5d1bb199c90d6dd181d18ec647b5` ->
  `e0d20b1a75a4564abe31200071ce52c0e25b94fc714f78e8d8770f49198acccc`; `tables.sha256` `methods` line
  `28b65b5fb22818f7e4367bc1e5265f101a7761f638df86767ed1375b02d53e27` ->
  `96dbe86edbf13763338996371393eb42bdcd3754ff01ac0c511b7ae2a5cc4748`, the other four lines unchanged.
  `descriptor_sha256`: `composed.coolprop-heos-v1` `0d7dbe40…` -> `90e6f088…`; `composed.iapws95-v1` `45d8a6f0…` ->
  `f1b63c05…`; `composed.pr-c1-v1` `d5b45189…` -> `94f81cc5…`; `composed.wilson-ig-v2` `06b7cb9c…` -> `2fde46c4…`.
  `self_sha256` of all four unchanged (no module in their implementation sets moved). The other 57 descriptors'
  `descriptor_sha256` and `self_sha256` byte-equal (dump of all 61 before and after, diff only the four rows and the
  registry digest). The four capability schema fixtures (`application_results/capability_{page,descriptor}`) carry
  the composed descriptors and were regenerated (`t07_schema_fixtures.py` check then 0 differing).
- **Admission, measured** (`admission_matrix` over all 5 definitions, c4b42cb6 vs cf1adbfb): 1705 triples, admitted
  54 before and after, no verdict flips, no row with a legacy method moves; 120 rows (legacy unit × composed method on
  `mat-v1`) move their refusal parameter from `conn:mat-v1` (D5 step 1) to `conn:nTP-v1` (step 2, the unit's clause),
  as D5's step order implies. Unreleased F4 pairs; no fixture or served byte holds them.
- **Gates at cf1adbfb** (`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`; log `~/.cache/line07/sl18a2-f4.log`):
  `registry_builtin --check` clean (61 in 5, `e0d20b1a…`); `tests/f4`, `tests/test_f1_*`, `tests/test_t07_*`,
  `tests/test_t08_w2_*`, `tests/test_m07a_surface_chain.py`, `tests/test_s19_w5_gate.py`: 2863 passed, 28 skipped,
  0 failed (served digests unchanged); F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42);
  ruff, ruff format clean on `scripts/registry_builtin.py`.

## F4-WO5 (`cubic.pr-v1`, the phase-model face, batching; X08 W2 row 2, absorbing X08-WO1's records), 2026-12-04

Brief `docs/briefs/LINE07-F4-WO5.md` (main 8278e2f1); branch `wp/X08` from c15a5a25.

- **DECISION F4-WO5-1 (the phase-model face; no ADR fixes it).** `methods/phase_model.py`: a method-agnostic
  `PhaseModelEvaluator.evaluate(phase, temperature, pressure, n)` over N points, returning `PhaseModelValues` with a
  leading root axis R (1 for a split model's phase; the maximum real-root count, ascending molar volume, for FLUID),
  `present`, `character` (VO's Π, q* = 1; NaN for split phases) and `Field`s ln φ, h, s, v, ρ (native, per mole of
  the phase), each with ∂/∂T, ∂/∂P, ∂/∂n_j at fixed T, P and the other amounts. Helpers `ln_fugacity` (ADR 0064 D1's
  ln f_{p,i}), `select_roots` (hold or switch a root, Q5.A10) and `one_phase_ph` (vectorised one-phase PH, Newton on T,
  IFT derivatives). The β = 0 form needs no extra term: ln φ is degree 0 in n, so evaluating at W gives ln φ_i(W).
  Alternative: widen the frozen provider protocol (`evaluate_phase`) with roots and n-derivatives of ln φ (a frozen
  interface; ADR). Reversible by: the module (nothing else imports it but `cubic_pr`).
- **DECISION F4-WO5-2 (factory).** `cubic.pr-v1`'s F1 factory is `methods.cubic_pr.METHOD`, a `NativeMethod`
  (parameters from v2 records, the face, the anchors). `methods.compose.compose` admits `Delegate` factories only and
  raises `TypeError` on this one; **composing it into `MaterialModel` is not done** (an edit of `compose.py` moves
  the four composed methods' `self_sha256` and the registry digest; question Q-WO5-1 below).
- **DECISION F4-WO5-3 (convention).** The method has no native convention: native h = s = 0 at each pure ideal gas
  at (T°, P°) ("separate by construction", D4 step 2), and it composes on `ELEMENTAL-ref-v1` only.
  `CubicAnchors.native_convention` is `None`, so `convention.shifts` computes D4's constants unchanged and refuses any
  other convention `convention_mismatch`; payload `convention_capability: {native: null, shifted:
  [ELEMENTAL-ref-v1]}`. Alternative: a new registered convention token (ADR 0001 D5 list, `interfaces-frozen.md` §3).
- **DECISION F4-WO5-4 (k_ij storage).** `benchmarks/x08/components.yaml` holds `pr_kij`, one row per unordered pair
  `{i, j, value, synthetic: true, provenance}` (s10's `wilson_lambda` pattern); `parameters_from_records` takes k_ij by
  unordered pair, absent pairs 0. The file is not yet in `records/legacy_index.json` (no profile), so no lock holds
  the X08 records yet; the tests read the file directly. Alternative: a v2 parameter-set record now.
- **DECISION F4-WO5-5 (E-F4-1 (iii) difference record).** `scripts/f4_cubic_difference.py`,
  `benchmarks/f4/cubic-pr-vs-pr-c1.json`: m01 records, 77 legacy-`ok` requests (grid T 250 to 750 K, P 1e5 to 2e7 Pa,
  four compositions, VAPOR; pure NH3 LIQUID; the M6 sample state); VAPOR → largest root, LIQUID → smallest, Π range
  0.509 to 1.758; legacy h compared after −Σ x Δf h°. Measure |a − b|/max(|b|, floor) (floors h 1 J/mol, Z 1e-6, v
  1e-9 m³/mol, ln φ 1e-6; a derivative's over T, P or n_tot). **Bound 1e-8, chosen after the first measurement**
  (worst 1.33e-9, ln φ ∂/∂n; every value ≤ 4.0e-13): for the design lane to confirm. `--check` holds the record's frame
  exactly and the floats to the bound only (R2, platform last bits).
- **DECISION F4-WO5-6 (roots).** Three real roots are all reported (the middle, mechanically unstable one included);
  closed form then two Newton polishes; no near-double-root deflation (legacy `pr_c1` has one). Checked against
  `numpy.roots` on 2000 random (A, B).
- **DECISION F4-WO5-7 (Q9.A4 / Q9.A7 line note).** No C = 1 v2-compiled run on `cubic.pr-v1` is admitted (F4-WO5-2;
  no v2-compiled run exists before F6-S3): the clause moves to the first package that composes `cubic.pr-v1` into a
  v2-compiled run.
- **Measured** (`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`): **X08.A1 PR** at PR-VLLE worst |Δ ln f| =
  7.105e-15 (bar 1e-12), ρ within 1e-12 relative, Π sides as Ref (L1 9.857, V 0.9097, L2 13.62). **E-F4-3 cubic** N2:
  h_shifted(ig; T°) − Δf h° = 0.0, departure −7.688 J/mol; CH4: 0.0, −18.148 J/mol; mutation > 2 ulp both. Face
  derivatives vs central differences ≤ 2.1e-7 (bound 1e-6); Gibbs-Duhem, symmetry, homogeneity ≤ 3.4e-15;
  Gibbs-Helmholtz 3.0e-14, Poynting 1.5e-15, ∂s/∂T = c_p/T 2.0e-15 relative. **E-F4-7** (`scripts/bench_batching.py`,
  m01 gas, N = 300 PH points, values plus Jacobian, median of 5): batched 75.65 µs/point, unbatched 8364.25 µs/point,
  **ratio 0.0090** (bar 0.1); T batched vs unbatched 4.4e-16, vs the TP state 3.4e-16; Newton 3 to 5 steps. Scope:
  the method's vectorised evaluation and point solve; the CasADi callback (risk 4) is not in the loop (F4-WO5-2).
- **Registry move** (`registry_builtin.py --write`, one row added at `/4`): `methods` line `3eb3a45d…` →
  `b3b35d0c…`; `registry_sha256` `644cebd9…` → `e5266ab3…`; `cubic.pr-v1` descriptor `0a5a5e87…`, self `0a8ae20b…`;
  the four composed descriptors and every other table line unchanged. Legacy `pr_c1` bytes untouched.
- **Q-WO5-1 (for the orchestrator).** Wire `cubic.pr-v1` into `compose`/`MaterialModel` (needed for a C = 1
  v2-compiled run, Q9.A4, and the callback half of E-F4-7)? It edits `compose.py`, moving the four composed methods'
  `self_sha256` and the registry digest (registered as F4-WO2-6a did). My choice: a small dispatch in `compose` on
  `NativeMethod`, in its own work order. **Left for F5-W1:** the test-only Margules method on the same face; MG's half
  of A1; adding the X08 records to the records store (a profile) so a lock can hold them.
- **Gates at the WO5 head** (log in the session scratchpad): `tests/f4` (incl. 13 new in `test_cubic_pr.py`),
  `tests/test_f1_*`, `tests/test_t07_*`, `tests/test_t08_w2_*`, `tests/test_m07a_surface_chain.py`,
  `tests/test_s19_w5_gate.py`: 3033 passed, 28 skipped, 3 failed on the first run, the three F1 registry pins of the
  new row (descriptor count 84 → 85, `METHOD` factory, the `cubic.` id beside `composed.`), updated in the same
  commit; rerun of those two files 43 passed. Served digests unchanged (surface suites green). F0 PASS (M1 50/50,
  M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). `registry_builtin.py --check` clean (85 in 8,
  `e5266ab3…`); `f4_cubic_difference.py --check` PASS; `bench_batching.py` PASS; ruff, ruff format, mypy clean on the
  new modules.

## F4-WO5b (`cubic.pr-v1` composed into `MaterialModel`; Q-WO5-1; E-F4-7's callback half; Q9.A4/A7), 2026-12-04

Brief `docs/briefs/LINE07-F4-WO5b.md` (main 36faf7dc); branch `wp/X08` from 3f2d9f8a.

- **DECISION F4-WO5b-1 (Q-WO5-1, the route).** `methods/native.py`: `compose_method` dispatches a `NativeMethod`
  factory to `compose_native` and any other to `methods.compose.compose`, unchanged. The module is in no delegating
  method's implementation set (the F0 import scan of their adapters does not reach it), so the four composed
  methods' `self_sha256` and descriptors are unchanged (`composed.pr-c1-v1` 435cdaa9…, `wilson-ig-v2` 04f53154…,
  `iapws95-v1` 1b6c459e…, `coolprop-heos-v1` 880f9f1c…, before and after). `compose_native`: `compose`'s identity
  formula with no delegate data; a named convention only (`None` is `convention_mismatch`, F4-WO5-3); domain T the
  intersection of the records' `ideal_gas_cp` validity, P (0, ∞); a substream with a parameter set is refused
  `records_not_delegable` until the records hold the `pr_kij` set. `NativeProvider.evaluate_points` returns frozen-
  protocol results (molar h, s, v, native), so `MaterialModel` applies D4 and the IFT by `material.point_eval`'s
  functions, the delegating float path. `MaterialModel.evaluate_many` and `MethodBlock` evaluate a native block's
  declared-phase points in one face call; Newton on T per point (masked: the face is called on the unconverged
  points only), from the box midpoint, |ΔT| ≤ 1e-13·T, at most 50 steps. Callers that compose (the v2-compiled run,
  `material_support.model_of`) still call `compose`; moving them to `compose_method` is a one-line change each, left
  until a run can admit `cubic.pr-v1` (Q9 below). Reversible by: the module and the `NativeProvider` branches.
- **DECISION F4-WO5b-2 (root at a declared FLUID point).** Newton steps on the largest real root; at the solved
  state a point with more than one real root is refused `root_ambiguous` (DomainError), since choosing among roots
  is F5's (Q5.A10). Alternative: Gibbs-energy-least root (a phase-logic ruling, design lane).
- **DECISION F4-WO5b-3 (a point independent of its batch).** D7's exact cache needs a point's result to be a pure
  function of its key; `einsum` and `@` choose their summation order by the array shape, so the face differed in the
  last bits between N = 1 and N = 300 (300 random states: h 129, s 41, v 67, ln φ 372 differing point-parts).
  `cubic_pr._dot` sums in component order: 0 differing, and the batched block equals the points alone bitwise
  (`tests/f4/test_native_compose.py`). Moves `cubic.pr-v1`'s `self_sha256` 0a8ae20b… → fb8063c2… and
  `registry_sha256` e5266ab3… → e7ab929a… (`tests/fixtures/registry/builtin-sha256.txt`); WO5's checks hold:
  `f4_cubic_difference.py --check` PASS (worst 1.332e-9, bound 1e-8), `bench_batching.py` PASS (ratio 0.0084).
  Platform caveat: the bitwise claim is measured on this workstation (x86-64, NumPy SIMD); CI legs judge it again.
- **E-F4-7 in full** (`scripts/bench_batching_callback.py`; `_BlockCallback` as the compiled problem builds it;
  values then the Jacobian function at the same inputs; caches cleared per run outside the timing; N = 300 PH
  points, median of 5): `cubic.pr-v1` batched 487.98 µs/point, unbatched 10602.49 µs/point, **ratio 0.0460**
  (bar 0.1); `composed.pr-c1-v1` (VAPOR, native convention) batched 1209.68, unbatched 1344.75, **ratio 0.8996**
  (bar 1.05); batched and unbatched values and Jacobians bitwise equal for both. Risk 4 did not materialise: the
  callback's per-entry `_fill` costs about 400 µs/point at this block shape but is common to both paths.
- **Q9.A4 and Q9.A7: still not admitted (logged reason).** A v2-compiled run opens every point with candidates
  `"method"` (`application/v2_compiled_run.py:303-307`); `MaterialModel.state_point` then calls
  `phase.labels.candidates_of`, which refuses a single fluid model `construct_unavailable(fluid_model:single,
  F5-WO1)` (`phase/labels.py:36-45`; pinned by `test_q9_single_fluid_discovery_is_refused`). `phase/` is F5-W1's
  (worktree `x08-f5w1`), so the clause moves to the first package that admits a single fluid model's discovery at
  C = 1 (F5-W1 or after), per the ADR's line note.
- **Not done (stopped at the context cap): the X08 records profile (task 2).** The legacy importer's D12 table
  (ADR 0061, `records/importers/legacy.py`, `_MAPPINGS`) has no `pr` mapping: X08's file carries
  `ideal_gas_cp_b0..b4` parameters, no formation and a `pr_kij` list. Next: a `pr` mapping (critical constants,
  `ideal_gas_cp` from b0..b4 with 200-1000 K validity, no formation) plus `pr_kij` as one parameter set (the `wilson`
  pattern, `_parameter_set`), a profile row `x08` in `legacy_profiles.yaml`, `scripts/records_legacy_index.py
  --write`, then `compose_native` reading the set (k_ij by unordered pair). Note: X08 records have no formation, so
  `ELEMENTAL-ref-v1` composition of pure W may refuse `anchor_unavailable`; that needs a design reading first.
- **Gates at 094962b0** (`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`): `tests/f4`, `tests/test_f1_*`,
  `tests/test_t07_*`, `tests/test_t08_w2_*`, `tests/test_m07a_surface_chain.py`: 3069 passed, 28 skipped, 1 failed:
  `test_f1_operations.py::test_e_f1_10_…` found `wilson_skipped` at `src/openflowsheet/phase/trials.py:180`, a file
  that exists only in the concurrent `x08-f5w1` worktree (not on this branch); rerun alone 10 passed. Served digests
  unchanged (surface suites green). `registry_builtin --check` clean (85 in 8, `e7ab929a…`); `slice_e2e.py` SUMMARY
  PASS 8/8 (no slice value moved: no delegating identity moved); F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42); ruff, ruff format clean on the touched files.

## F4-WO5c (the X08 records profile, `pr_kij` as a parameter set, the v2 run through `compose_method`), 2026-12-04

Brief `docs/briefs/LINE07-F4-WO5c.md` (main f166878b); branch `wp/X08-F4C` from `wp/X08` 0c4370d9. Anchor: finding
F2's default as ruled (`docs/LINE07_DECISIONS.md` 2026-12-04): no formation, anchor `ig`, datum 0 on ELEMENTAL-ref-v1.

- **DECISION F4-WO5c-1 (the c_p validity).** `benchmarks/x08/components.yaml` gains `ideal_gas_cp_lower_temperature`
  200 K and `ideal_gas_cp_upper_temperature` 1000 K per component (the registration's "validity 200 to 1000 K",
  X08 §2; m01's v1 form; provenance the file's synthetic text), so the `pr` mapping is `critical`'s entries without
  formation and `compose_native`'s T box is (200, 1000). No reference value or test input moves (WO5's tests read
  the other parameters). Alternative: a profile-level validity field. Reversible by: the file lines and `CP_BOUNDS`
  in `_pr`.
- **DECISION F4-WO5c-2 (k_ij's property id).** The set's entries are `cubic.pr_kij` (ADR 0061 D4's namespaced form
  for a method's own parameter; `records.importers.legacy.PR_KIJ` = `methods.native.PR_KIJ`, a test holds them
  equal). A core id `pr_kij` amends ADR 0061 D4 (`records/model.py` `CORE_PROPERTIES`), a design-lane step. The
  file's per-row `synthetic` must equal the file's and is dropped; the set's `validity` and `legacy.file_fields`
  are null where the file states none (s10's sets byte-identical). Reversible by: `PR_KIJ` and `_kij_entry`.
- **DECISION F4-WO5c-3 (W's identifiers; ESCALATED).** D3 (`validate._identifier_errors`) refuses every identifier
  of a synthetic component, so W's v1 `inchikey` (water's) and `formula` fail D2. The registration (X08 §2:72) wants
  W to carry water's InChIKey "so Q4.R3's water key applies" (the label rule of §118). Chosen: the profile drops
  both (`dropped_identifiers: {W: [formula, inchikey]}`), the importer admitting a drop of any identifier of a
  synthetic component (all of which D3 refuses). Consequence: a lock holding X08's W has no InChIKey, so Q4.R3's
  water key does not apply to it; X08's registered labels may need it. For the design lane: an ADR 0061 D3
  amendment (an identifier on a synthetic record), W non-synthetic, or a label rule not by InChIKey. Reversible by:
  the profile's `dropped_identifiers` and the `synthetic` clause in `_identifiers`.
- **Profile `x08`** (`legacy_profiles.yaml`, mapping `pr`, source `legacy.x08`, citation the components' v1
  `rights.source`, every field `{origin: [synthetic], derivation: direct}`); its D11 seed row (permitted) placed
  eighth among the seeds. Index 149 → 153 records in 8 files; no existing SHA moved (the diff only adds). Records:
  W 765dbd4e…, H 6c56a69a…, HO d904f165…, set `X08-pr-synthetic-v1` 4b1ea5b2…; anchor `ig` by D6 step 3, no
  finding. `legacy-yaml` self_sha256 5fd8f712 → 792cf851 and registry_sha256 7d50fb7e → 5e03c78f (the importer
  edit; `builtin-sha256.txt` regenerated). The base's `records_legacy_index --check` failed (X08's file declared the
  v1 schema without a profile); now clean. Pins moved in `tests/test_f3_legacy.py` (D12_FILES, 153, 8 sources),
  `test_f3_lock_rights.py` (8 seeds, 10 rows), `test_f3_operations.py` (search_records 4 pages, 153).
- **`compose_native` reads the set** (`methods/native.py` `_kij`): k_ij by unordered pair from the matched sets'
  `cubic.pr_kij` entries; an entry naming a component outside the substream is passed over (D10 refuses a set whose
  components the lock does not hold, so a W/H substream's lock holds HO too); any other entry or a repeated pair is
  `records_not_delegable`. `cubic_pr.py` is not edited: `cubic.pr-v1`'s self_sha256 e917270e… unchanged.
  `tests/f4/test_x08_lock.py`: parameters equal `x08_parameters` exactly; T box (200, 1000); every enthalpy and
  entropy shift 0.0 (datum 0); PR-VLLE's L1, L2, V face arrays and picked roots bitwise equal to the direct
  evaluation, within WO5's bounds of `reference.json`.
- **The route** (`application/v2_compiled_run.py` `_Material.fresh`): `compose_method`. The four composed methods'
  self_sha256 unchanged (pr-c1 435cdaa9, wilson 04f53154, iapws95 1b6c459e, coolprop 880f9f1c). `native.py` is in
  `COMPILER_MODULES` (0c4370d9), so its edit moves the compiler self-hash and with it the FR2 pin already failing on
  the base (F5-W2a Task 0 re-pins it after both land). Verifier types widened (type only).
- **Q9.A4 and Q9.A7** (`tests/f4/test_q9_route.py`): real-run form on FB-04's flowsheet with X08's W, records
  project-imported. Today the run composes a `NativeProvider` and the compiler refuses
  `construct_unavailable(fluid_model:single, F5-WO1)` (`phase/labels.py:36-45`); each test asserts that exact
  refusal and xfails. **They close after the F5-W2a merge**: the refusal goes and the pass conditions as written
  run (validation classes differ in exactly W's `critical_temperature` origin; `solution-state.json` floats
  bitwise; certificate R0 equal; A7's fitted c_p entry reports {estimated}, `fitted`).
- **Gates at c83cfc0a + the E-F3-2 pin** (`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`): `tests/f4`,
  `tests/f6`, `tests/test_f3_*`: 631 passed, 2 xfailed (Q9), 1 failed, `test_e_f3_2_molar_masses_and_positions…`
  (count 147 → 150, re-pinned; the file then 41 passed). `tests/test_f8_*`, `tests/test_f1_*`: 635 passed, 1 failed:
  the known FR2 compiler pin (`test_fr2_f6_model_version_moves_only_by_the_descriptive_members`; expected 1aab274f,
  base 28f42ada, now 773ea39d by the `native.py` edit; F5-W2a Task 0 re-pins). Surface suites (`test_t07_*`,
  `test_t08_w2_*`, `test_m07a_surface_chain.py`): 2545 passed, 28 skipped (no served digest moved).
  `slice_e2e.py` SUMMARY PASS 8/8; F0 PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42);
  `registry_builtin --check` clean (86 in 8, 5e03c78f…); `records_legacy_index --check` clean (153 in 8); ruff,
  ruff format clean (1288 files).

## F4-WO4b (2026-12-22, wp/F4-WO4b; brief `docs/briefs/LINE07-F4-WO4b.md`)

- **DECISION F4-WO4b-1. The seam** sits in `application/v2_compiled_run.py` `_topology`, after the instance loop: one
  call `material.boundary.method_boundaries(unit.binding for unit in units)` pairs each connection's endpoint sides
  (a port's side is the binding's one side; ADR 0065 D5's port groups pass `side_of`) and returns the connections whose
  method sets differ; each is refused `construct_unavailable(method_boundary:<c>, F4)` (no placeholder success: a run
  cannot evaluate two method sets yet, see STOP below). Today every connection has one method set, so no run moves (F0
  PASS). `material/boundary.py` reads the binding through a `Protocol` (`units_v2` is a layer above `material`).
- **DECISION F4-WO4b-2. `species_basis_incompatible` params.** Q3.R5 writes `(<method>, <S>)`; the catalogue entry
  (refusals.yaml:1914, released) has args `[definition, substream]`. Reading that changes no byte: the boundary emits
  the catalogued form with the connection's material definition and substream; the pointer
  (`/connections/<c>`) and the C solve's reason ride on `BoundaryRefusedError`. Adding optional `method`/`species`
  params is F4 close-out's catalogue item. `species_dropped`, `solid_candidate_dropped` stay `basis.Limitation`s on
  the report (uncatalogued; F4 close-out).
- **DECISION F4-WO4b-3. Q1.A6's methods.** No registered pure ideal-gas method composes on records shared with
  `cubic.pr-v1`: `composed.wilson-ig-v2` refuses `records_not_delegable` on `m01` (its records are `s10`, which carry no
  critical constants for `cubic.pr-v1`). The test pairs `composed.pr-c1-v1` (VAPOR, producer) with `cubic.pr-v1`
  (FLUID, consumer) on `m01`'s five records at 5 MPa. Measured: T_B − T_A = 2.27e-13 K (non-zero, but the two PR forms
  agree to rounding: the jump is R0 noise, not a physical method difference). Energy: U1 0.0 W, U2 −3.64e-12 W,
  overall 0.0 W against τ_E 7.53e-5, 7.76e-5, 1.11e-4 W.
- **DECISION F4-WO4b-4. Anchor rule as a parameter.** `method_set_shifts(..., anchor_rule=record_anchor)` exists only
  for Q2.A9's mutation control (as `basis.former_boundary_rule` for Q3.A6); the former clause is test-side
  (`former_anchor_rule`: `ig` when any method of the set evaluates c as an ideal gas, with Q2.R4's datum). Under it the
  A9 test fails (`anchor_unavailable(test.m1, X, ig)`), measured.
- **DECISION F4-WO4b-5. Codehealth.** `codehealth diff`: touched debt 49.40 -> 52.40, all of it the new module's
  `admit` (8 params, debt 3.0); `material/boundary.py` health 9.8; `v2_compiled_run.py` debt 49.4 unchanged. The
  parameters are D5's inputs (connection, two sides, consumer evaluator, convention, records, definition, substream);
  paydown: fold the evaluator and records into the consumer's `BoundarySide` when the run widens (STOP below).
- **STOP (escalated, not chosen). Acceptance (1)'s VERIFIED v2-compiled run and Q2.A9 (a)'s run-level flowsheet half
  are not buildable in this WO.** A run cannot carry two method sets: `property_methods.overrides` is refused at
  `revision_v2/validate.py:198` (`construct_unavailable(property_methods, F4)`) and `units_v2/binding.py:490`
  (`…, F6-WO5`); the run builds one `_Material` (`v2_compiled_run.py:362-381`, one method, one substream), and the
  verifier rebuilds through one `fresh_material` (`verify/v2_certificate.py:240`). Widening that (per-side material in
  the problem and the lock, per-point dispatch, the verifier's per-side recomposition, where the boundary report lands
  in run evidence) is a design change beyond "a call into boundary.py"; PC-B1 did not list it. Needed to decide: a
  design-lane ruling on the per-side material in the v2 run and its certificate (an `architect` pass), then a WO.
  Built here instead: Q1.A6 and Q2.A9 (a)'s "stored ĥ bitwise" at the material/convention level.
- **Gates at 1b214c81** (`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, threads pinned to 1, serial):
  `tests/f4/test_boundary.py` 8 passed; `tests/f4 tests/f6 test_f2_revision_v2 test_f1_builtin_identity test_msg_*
  test_m07a_harvest test_package_imports` 1197 passed, 4 xfailed; surface suites 2559 passed, 28 skipped; F0 PASS (M1
  50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `msg_catalogue check` PASS (516 entries);
  `doc_pages --check` up to date; `registry_builtin --check` clean; mypy clean on the new module and test; whole-tree
  `ruff check`/`ruff format --check` clean (1733 files). No pin moved; `COMPILER_MODULES` not edited.

## F4-WO4c (2026-12-22, wp/F4-WO4b; brief `docs/briefs/LINE07-F4-WO4c.md`; F4-BND design note §6 WO-A)

Built: `method_overrides` (`revision_v2/validate.py`, exported by `revision_v2`), per-instance methods
in `units_v2/binding.admit`, `application/v2_method_sets.py`, `_Material` over overrides (lock rows,
one composition per method set, `method_set_sha256_of`), composition keys `<substream>@<digest>` in
`material/model.py` (`composition`, `point_composition`, blocks by composition), the dispatch table
of §4.4 (`stream_methods`, `unit_methods`, `_Topology.stream_methods`, the detached points), the
verifier per judged point (§4.7, `V2Evidence.method_id` removed). The seam refusal stays.

- **DECISION F4-WO4c-1. A connection no compiled unit produces keeps the bare key.**
  `_Topology.stream_key` and `compile._derived` fall back to the connection's first substream id
  where `stream_methods` has no producer (a test's partial unit list). One composition: rule (2)
  resolves it as before (no byte moves); two compositions: rule (3) raises (G-D2 stays loud).
- **DECISION F4-WO4c-2. `_target_flow` keys by the stream's producer.** Its connection is always the
  calling unit's outlet, so the producer key is that unit's side key (§4.4 row "unit starts"); no
  `unit` parameter added. The drum's inlet point takes `unit_methods(unit, ...)` (the drum's side).
- **DECISION F4-WO4c-3. Where the verifier reads a point's key.** `compiled_checks` and `audit` read
  `model.point_composition(point)` on their fresh model (the fresh compile registers the points).
  `point_checks`, `_claimed_slots` and `_single` (unit checks) have no compiled point on their fresh
  model: they take the key from the solver model's `point_composition(point).key` and the provider
  from the fresh model's `composition(key)` (the assignment is the solver's, the provider fresh).
  `saturated_beta` is a dict by key; `_single`'s fresh model is built once per verifier, as before.
- **DECISION F4-WO4c-4. `binding._method` catches `ValueError` too** (§4.1: "a `KeyError` or
  `ValueError` from resolution"), for the default as well: a default whose version the registry
  cannot read is refused `property_methods/F6-WO5` instead of raising. No test held such a default.
- **DECISION F4-WO4c-5. `_TearSeeding.register` + `enthalpy_flow(pid, inputs)`.** The key parameter
  would have taken `enthalpy_flow` to 7 parameters (codehealth debt +1.0 in `v2_compiled_run.py`,
  acceptance 9); registration and evaluation are split instead, same order of calls. `_bind_point`
  takes the `UnitToCompile` (its instance, wiring and side digest) for the same reason.
- **DECISION F4-WO4c-6. `binding` imports `method_overrides` from the `revision_v2` package** (the
  edge `units_v2.binding -> revision_v2` exists, `_facts`); importing `revision_v2.validate` was a
  new repo-layers violation in `codehealth diff`.
- **DECISION F4-WO4c-7. The test face's root layout.** `IdealGasFace` puts its one root in slot 0
  with branch 2 and slots 1, 2 NaN (as `CubicPR` lays out a lone vapour-like root); Π = 1.0 exactly
  (an ideal gas; `LIQUID_LIKE_ABOVE` is strict, so vapour-like). "Z == 1.0" is asserted as
  v == R T/P bitwise (Z is not a field; p v/(R T) recomputed rounds).
- **FINDING F4-WO4c-8 (for F4-WO4d).** F2's `validate` checks method ids against
  `ValidationContext.providers`, the legacy providers only (`coolprop-heos-v1`, `iapws95-v1`,
  `pr-c1-v1`, `syn001`, `wilson-ig-v2`): it refuses `construct_unavailable(property_methods, F4)`
  for a native default (`cubic.pr-v1`) today and so for any native or extension override. The
  v2-compiled route calls the compiler's `admit` only, so runs are unaffected; a public route that
  runs F2's `validate` on a revision with overrides would refuse it (WO-B's I-3/I-5 through the
  session: check before relying on it). Test 1 widens the context's providers to exercise §4.1.
- **F4-WO4c-PIN.** `compiler_sha256` 4884c0fb -> ca840fff (`material/model.py`,
  `units_v2/compile.py`; F4-BND §5's one registered code-hash move), `tests/f6/test_structure_v2.py`.
  Every v2 `model_version` follows: probe (item 7) at ad3d9416 vs the head, the revisions of
  `test_w3_heaters` (E-101), `x08/test_decanter` (`case_revision`, route with `stack()`) and
  `f5/test_vs1_streams` (`td.decanter_revision` under its route patch): packed-x sha256,
  `data_lock_sha256` and `solution-state` equal; the certificate differs only in `model_version`
  (E-101 ...d3057e6b6f87 -> ...1a88c4900db9; x08 ...59c422f7f991 -> ...e676891a70af; f5
  ...7f0b223dd091 -> ...e600fe914a73).
- **DECISION F4-WO4c-9. `V2Evidence.method_id` had a second reader.** `application/revision_run.py`
  set `reproducibility_class` R3 iff `evidence.method_id` is external (§4.7 said the verifier was
  its only reader; the first suite run failed 38 public-route tests on it). It now reads the data
  lock's `methods` rows: R3 iff any method of the run is external. One-method runs lock exactly the
  default's row, so the class is unchanged.
- **Test doubles widened, no check changed.** `test_fb04_verified._OneUlp` forwards
  `point_composition` to the solver model it wraps; `test_machine_inlet_character`'s `single`
  wraps each composition's provider as well as the pair's second element (the verifier reads the
  unit point's composition, §4.7).
- **F4-WO4c-PIN (PERF).** `tests/test_perf2_reconstruct.py` `F4WO4C_MOVED`: F1 c9fa29e7 -> 9103b405,
  F5D e3910dfe -> 0000a511 (preimage: the certificate, whose `model_version` carries
  `compiler_sha256`); x digests unchanged; F1's bundle certificate vs ad3d9416's differs in
  `model_version` alone, its state document byte-equal (both runs of the test's `fresh` fixture
  compared). F4 (legacy) de76bd51 unmoved.
- **Gates (F4-WO4c, head after this entry's commit; `PATH=<main>/.venv/bin:$PATH
  PYTHONPATH=src:.:scripts`, threads pinned to 1, serial, no xdist in the venv).**
  (1)-(6) `tests/f4/test_bnd_plumbing.py` 8 passed: refusals exact (`construct_unavailable
  (property_methods:side, F4)`, `(property_methods, F4)`, `instance_missing(nowhere)`,
  `id_duplicate(L)`); face at (300 K, 5 MPa) and (600 K, 1e5 Pa): h, s, c_p within 1e-15
  relative, v == RT/P bitwise, ln φ == 0.0, every derivative within 1e-6 of central differences;
  equal override: lock, packed x, check values bitwise; P and P' VERIFIED, P' two blocks, S1/S2 ĥ
  and PR shifts bitwise, G's outlet ĥ −2179922.4960076152 J/kg equals the fresh `t4.ig-v1` value
  (difference 0.0) and differs from PR's −2210300.118875621 by 1.37e-2 relative; bare `mixed`
  raises `ValueError`; mutation: FAILED, `state_point.G#feed` fails. (7) F0 PASS M1 50/50,
  M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; probe above. (8) `tests/f6` 702 passed,
  1 xfailed + the 4 fixed (their files 44 passed); `tests/f4 f5 w3 x08` + `test_f2_revision_v2`,
  `test_f1_builtin_identity`, `test_msg_*`, `test_m07a_harvest`, `test_package_imports`,
  `test_perf2_reconstruct`, `test_f8_v2_route`, `test_f2_lowering`: 1696 passed, 9 skipped, 17
  xfailed, then every failing file re-run after F4-WO4c-9 and the PERF pin: 239 passed, 8 skipped,
  1 xfailed; surface suites 2559 passed, 28 skipped; `registry_builtin --check` clean (97
  descriptors); `msg_catalogue check` PASS (516 entries); mypy clean on the touched modules and
  the new tests; whole-tree `ruff check` / `ruff format --check` clean (1737 files). (9)
  `codehealth diff --base main --head HEAD`: touched debt over this WO's files falls
  (v2_compiled_run 49.4 -> 49.3, compile 103.0 -> 101.9, v2_certificate 7.5 -> 7.3, model.py and
  revision_run unchanged); the summary's one rise is F4-WO4b's `material/boundary.py` +3.0
  (DECISION F4-WO4b-5). Against e3e550d6: PASS, 498.40 -> 497.00.

## F4-WO4d (2026-12-22, wp/F4-WO4b; brief `docs/briefs/LINE07-F4-WO4d.md`; F4-BND design note §6 WO-B)

Built: `BoundaryReport.identity`, `.unevaluated`, `.with_unevaluated`, `.as_notice` and
`admit_composed` (`admit` now delegates to it after its shifts) in `material/boundary.py`;
`boundary_keys`, `admit_boundaries`, `boundary_jumps` in `application/v2_method_sets.py`; the seam
refusal lifted into `_Topology.boundaries`; the two calls of §4.8 (`_boundaries` after `fresh()`,
the jumps after certification); `V2CompiledRun.boundaries`; the notices `method_boundary` and
`method_boundary_unevaluated` catalogued verbatim from §4.6 (the lint asked for no change, R8);
`t4.m1-v1`, `t4.m2-v1`, the synthetic X (`bnd_support.x_record`), revisions Q and R1-R3.

- **DECISION F4-WO4d-1. The "salt sides" of `identity` read the admitted way round.** The salt
  case of `test_boundary.py` (NaCl speciated -> ions) is refused `species_basis_incompatible`, so it
  has no report; item 1 takes the reverse (ions -> salt group), admitted with C = ((1, 0),), 1 x 2:
  `identity` false. The dropped-species side has C = ((1,),) but a limitation: false.
- **DECISION F4-WO4d-2. Signatures of the run's boundary helpers.** `admit_boundaries(document,
  keys, model, facts)` and `boundary_jumps(reports, keys, evidence, converged)` in place of §4.5's
  `(document, topology, model)` and §4.6's `(reports, problem, result)`: `boundary_keys(document,
  topology)` computes the (producer, consumer) keys once; charges come from the run's `_facts`; the
  jumps read x, the stream slots and the solver model from the `V2Evidence` the run already built
  (so `v2_method_sets` imports nothing of `v2_compiled_run`, no cycle). The jumps run after
  `certify` (the evidence exists then); they read nothing the certificate reads or writes.
- **DECISION F4-WO4d-3. Where the unevaluated reason lives.** `BoundaryReport.unevaluated` (default
  `not_converged`), set by `with_unevaluated`; `as_document` is unchanged (no existing byte moves).
- **DECISION F4-WO4d-4. A non-identity C is refused from `admit_boundaries`** as
  `BoundaryRefusedError(construct_unavailable(method_boundary_conversion:<c>, F4))`; the run turns
  both refusals into `V2RunRefusedError((coded,))` in one place (`_boundaries`).
- **DECISION F4-WO4d-5. Codehealth: `admit_composed` has 6 parameters** (+1.0 on
  `material/boundary.py`): the signature is §4.5's (connection, producer, consumer, bridges,
  definition, substream). Paydown item: a `BoundaryAt(connection, definition, substream)` value
  for `admit` and `admit_composed` together (both above 5 parameters), proposed for F4-WO6.
  `v2_compiled_run.py` 49.3 (WO-A) -> 49.5: `run_v2_compiled` +2 lines (the two calls of §4.8;
  its nloc part 3.3 -> 3.5); the notices were folded into `_notices` to keep the rest flat (the
  first cut was 50.6). Paydown: the run's tail (evidence, certify, state, notices) as one helper,
  proposed for F4-WO6.
- **FINDING F4-WO4d-F1 (item 4 dropped, not a miss).** `composed.pr-c1-v1` on H2 and K of Q
  raises `ValueError: phase_report: tm_min is not finite (nan)` (`verify/phase_report.py:116`,
  `PhaseStabilityEntry`), and so does Q with `composed.pr-c1-v1` the run's one method (no
  boundary): a pre-existing untyped failure of that method on this heater flowsheet, not a
  refusal. `test_wo_b_4_registered_pair` is a strict xfail on it; `..._fails_alone` pins the
  evidence. For the F4 reviewer: an untyped `ValueError` out of the route is itself a defect
  (scientific conduct: refusals are typed).
- **FINDING-8 outcome.** `run_v2_compiled_session` (`application/revision_run.py:930`) does not
  call F2's `validate`; it calls `run_v2_compiled` (the compiler's `admit`). Item 3 runs through it
  with `t4.ig-v1` overrides unchanged; no fix needed. F2's `validate` still refuses native and
  extension method ids (open for F4-WO6 if a public route ever validates through it).
- **Item numbers.** (1) `identity` true on `m01`'s true sides, false ions -> salt (C 1 x 2) and on
  the dropped side; `admit_composed` == `admit` on the Q1.A6 material case. (2) Q and Q without
  overrides `VERIFIED`; `energy_balance.{H1,H2,overall}` all `pass`, same id set; one report c2,
  `cubic.pr-v1` -> `t4.ig-v1`, C = I5, no limitation; T_A 320.00000000000017 K (the derived spec on
  c2 is the producer's, R4), T_B 309.8359928246917 K, jump −10.164007175308484 K; h_res
  −321.59343926414294 J/mol, c_p^ig 31.73052732334547 J/(mol K), h_res/c_p^ig −10.135143232477365 K
  (2.84e-3 relative, signs agree); fresh IG(T_B) and PR(T_A) Ḣ vs ṁ ĥ(c2) 2.1e-16 relative each;
  ĥ(c3) vs fresh IG at 600 K 0.0. One phase at every point (no raise needed). (3) the notice's
  `temperature_jump` is `repr(jump)`, `float` round-trips; the session's `run-evidence.json` has no
  schema error and holds it once; zero flow: Q `CONVERGED`/`VERIFIED`, report
  `method_boundary_unevaluated(c2, cubic.pr-v1, t4.ig-v1, zero_flow)` (no Q1.A5 fallback needed).
  (5) two fresh processes: certificate sha256 a58b0a02...4b97ba5 and R0 461ce703...2f1de11f, equal;
  `model_version` Q FSR2-7596dedb7537@1c695dcd... vs H2 -> H1 FSR2-29211a655ec8@81bb6965...
  (differ). (6) R1, R2 `VERIFIED`; S1, S2 ĥ −922225.0 and −847224.9999999998 J/kg bitwise equal in
  R2; m1's shifts["X"] == −1.0e5 bitwise in both; R3 refused `anchor_unavailable(t4.ig-v1, X, l)`.
  (7) mutated: R1 `VERIFIED` (set {m1}); R2 refused `anchor_unavailable(t4.m1-v1, X, ig)` (set
  {m1, m2}); the helper raises.
- **F4-WO4d-PIN (catalogue).** `msg_catalogue` 516 -> 518 entries; catalogue sha256
  e7b8b561... -> 4a1b86d5... in `tests/fixtures/schemas/application_results/message_entry/
  {valid/phase_regime_mismatch,invalid/missing_code}.json` (`t07_schema_fixtures.py --write`, as
  F6WO6 01b5f440); `docs-site/messages/notices.md` regenerated. No other pin moves;
  `compiler_sha256` ca840fff unchanged (`material/model.py`, `units_v2/compile.py` untouched;
  `tests/f6/test_structure_v2.py` passes).
- **Gates (F4-WO4d, item 8; head b27286c8 + this entry; threads pinned to 1, serial).** F0 PASS:
  M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. Suites as WO-A 8 (+
  `test_f8_run_evidence`), first pass at a75e0ff8 + the `_notices` edit: `tests/f6` 691 passed,
  1 xfailed, 15 errors; wide 1605 passed, 9 skipped, 15 xfailed, 46 failed, 184 errors; surface
  1556 passed, 28 skipped, 1 failed, 1002 errors: every error and all but one failure was
  `FileNotFoundError` on the pytest `--basetemp` parent (the runner script removed it; a runner
  fault, no test outcome). The 70 files holding them re-run with a valid basetemp: 1943 passed,
  36 skipped, 5 xfailed, 1 failed (`test_t07_w5e...::test_the_fixtures_are_what_real_responses_
  emit_today`: the catalogue sha, re-pinned above); after the re-pin that file, `tests/f4`'s
  three bnd files, `test_w3s1_notice`, `test_f8_v2_route`, `test_f8_run_evidence`: 123 passed,
  1 xfailed (item 4's strict xfail). `registry_builtin --check` clean (97 descriptors);
  `msg_catalogue check` PASS (518 entries); `doc_pages --check` up to date; mypy clean on the three
  touched modules and (with `MYPYPATH=tests/f4:tests/f4/bnd_ext:tests/w3`) the four touched
  tests; whole-tree `ruff check` / `ruff format --check` clean (1738 files). `codehealth diff
  --base main --head HEAD`: FAIL 498.40 -> 501.20; rises `material/boundary.py` 0.0 -> 4.0 (+3.0
  F4-WO4b-5, +1.0 F4-WO4d-5) and `v2_compiled_run.py` 49.4 -> 49.5 (F4-WO4d-5); falls
  `units_v2/compile.py` 103.0 -> 101.9, `verify/v2_certificate.py` 7.5 -> 7.3 (WO-A).
  `v2_method_sets.py` debt 0. Docs warnings only: anchors into `v2_compiled_run.py` drifted.
- **Left for F4-WO6.** The reviewer pass over F4-WO4b/c/d; FINDING F4-WO4d-F1 (untyped
  `ValueError` of `composed.pr-c1-v1`, item 4); F2 `validate` and non-legacy method ids
  (FINDING-8); the two codehealth paydowns of F4-WO4d-5; the manifest and the harvest rows.

## F4-WO4e (2026-12-22, wp/F4-WO4b; brief `docs/briefs/LINE07-F4-WO4e.md`; fix of F4-WO4d item 8)

- **DECISION F4-WO4e-1. The paydown of F4-WO4d-5's `v2_compiled_run.py` rise is two helpers, not
  the run's tail.** `run_v2_compiled` (nloc 105, debt 5.5: nloc 3.5 + cognitive 2.0) built
  `V2Evidence.streams` and `.points` as two inline comprehensions; they move unchanged into
  `_stream_slots(topology)` and `_evidence_points(compiled)` (debt 0 each), called inside the
  `V2Evidence(...)` call. `run_v2_compiled` 86 nloc, debt 1.6; the file 49.5 -> 45.6 (main 49.4).
  Both helpers read only `topology`/`compiled` and `_label_scales` is pure, so the later
  evaluation changes no value. Alternative: the tail (evidence, certify, state, notices) as one
  helper (F4-WO4d-5's proposal): larger, takes 8+ locals as parameters (a new params debt).
  Reversible by: reverting commit 9a4f55da. Not in `COMPILER_MODULES`: `compiler_sha256` ca840fff.
- **Gates (F4-WO4e, head 9a4f55da; `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, threads
  pinned to 1, serial).** `codehealth diff --base main --head HEAD`: DIFF PASS, debt over touched
  files 498.40 -> 497.30; `v2_compiled_run.py` 49.4 -> 45.6, `material/boundary.py` 0.0 -> 4.0,
  `units_v2/compile.py` 103.0 -> 101.9, `verify/v2_certificate.py` 7.5 -> 7.3 (all as at
  f172408b but the first). F0 PASS M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9
  42/42; `compiler_sha256` ca840fff. Byte probe (I-1; E-101, x08 `case_revision` with `stack()`,
  f5 `td.decanter_revision` under its route patch): packed x, `data_lock_sha256`, the lock
  document, `solution-state`, the certificate, notices and boundaries sha256 equal at f172408b and
  9a4f55da (certificates de23da3b9a13, bf189cad207f, 6bd4c9248e3a). `tests/f4/test_bnd_*.py` 14
  passed, 1 xfailed; `tests/f4` 172 passed, 1 xfailed; surface suites 2559 passed, 28 skipped;
  `test_msg_*` + `test_package_imports` 214 passed, 3 xfailed; mypy clean on
  `v2_compiled_run.py`; whole-tree `ruff check .` and `ruff format --check .` clean.

## F4-WO6a (2026-12-22, wp/F4-WO4b; brief `docs/briefs/LINE07-F4-WO6a.md`; FINDING F4-WO4d-F1 and the paydown of F4-WO4d-5)

- **Cause of F4-WO4d-F1.** The run's point `T_H2#xp` (600 K, 5 MPa, VAPOR active, z = (0.4545,
  0.1515, 0.0758, 0.0152, 0.3030) on H2, N2, NH3, Ar, CH4). `composed.pr-c1-v1`'s LIQUID is pure
  NH3, so its one trial is the scalar test `pure_phase` on W = (0, 0, 1, 0, 0). At 5 MPa that
  model has a root at 320 K (ln phi -1.0750, tm* 1.7071) and none at 400 K and above; at 600 K the
  face answers `present` False with NaN. `tangent_plane` read the scalar test without the
  unanswered check every other trial has (`evaluate_point(..., answered=True)`), so
  tm* = NaN became the only score, `tm_min` = NaN, and the result was a false `pass`/`stable`.
- **DECISION F4-WO6a-1. An unanswered scalar test is its model's `refused` job, so the point is
  `unsupported` `trial_search_refused`, claim `inconclusive`, `tm_min` null.** ADR 0064 64-m rules
  it ("if a candidate model has no answered job"), STAB1.A17 (b) states the case (a `split` face
  whose LIQUID jobs are all refused), and the verifier's own search (`verify/tpd_search.py`, job
  `pure`) reports the same row. `phase/stability.py` `_scalar_tests` ends such a test as a
  `TrialOutcome` with `end="refused"`, tm* +inf, plus the record `trial_unanswered(<model>,
  pure_phase, T, P)`; the claim functions are unchanged. The run is CONVERGED and UNVERIFIED, not
  VERIFIED and not an exception. Under `F5-trials-v1` and on the one-component path the test is
  excluded from the witness and `tm_min` and the claim rule is unchanged. Alternative: read
  "no liquid root above saturation" as "no such phase, so stable" and pass; that is a change of
  64-m for the design lane, not taken. Reversible by: reverting the first F4-WO6a commit.
- **DECISION F4-WO6a-2. `BoundaryAt(connection, definition, substream)`** is the first argument of
  `admit` and `admit_composed`; its `pointer` is the refusals' JSON pointer. `boundary.py` debt
  4.0 -> 1.0 (the rest: `admit` has 6 parameters). Reversible by: reverting the second commit.
- **F4-WO6a-PIN.** `compiler_sha256` ca840fff -> 32e29090 (`phase/stability.py` is in
  `COMPILER_MODULES`), `tests/f6/test_structure_v2.py`; every v2 `model_version` follows.
  `tests/test_perf2_reconstruct.py` `F4WO6A_MOVED`: F1 9103b405 -> 3cbba69b, F5D 0000a511 ->
  11c8042b; x digests unchanged, F4 unmoved; F1's bundle certificates at 5a3f07aa and at the head
  differ in `model_version` alone, their other artifacts are byte-equal.
- **Gates (F4-WO6a, run at 2106d864; threads 1).** `tests/f4 f5 f6 w3 x08`, the surface suites,
  `test_msg_*`, `test_package_imports`, `test_f1_builtin_identity`, `test_perf2_reconstruct`
  (227 files, 3 processes): 4854 passed, 37 skipped, 18 xfailed, 0 failed. F0 PASS M1 50/50, M2-M5
  61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. `msg_catalogue`, `registry_builtin`,
  `doc_pages`, `coverage_matrix` (56 admitted, 56 VERIFIED) clean; mypy on the three touched
  modules and whole-tree ruff clean. Boundary runs Q, Q at zero flow and Q on `cubic.pr-v1` alone:
  packed x, boundary documents (jump -10.164007175308484 K) and `tm_min` equal bitwise at 5a3f07aa
  and 1da77d23. `composed.pr-c1-v1` pair: jump 5.7e-14 K. `codehealth diff --base 5a3f07aa`: DIFF
  PASS, debt 66.50 -> 52.40, no file rises (`stability.py` 62.5 -> 51.4, `boundary.py` 4.0 -> 1.0).
- **Left for F4-WO6.** The manifest, the harvest rows, and 23 doc anchors into
  `phase/stability.py` that this order shifted (`codehealth diff` lists them).

## F4-FIX (2026-12-22, wp/F4-WO4b; brief `docs/briefs/LINE07-F4-FIX.md`; the must-fixes of `docs/reviews/F4-review.md`)

- **M-1.** `test_wo_b_2_q1_a6_run` takes h_res from the native PR face (`CubicPR.evaluate` h minus
  `ideal_gas`' mixture h): -321.5934392641443 J/mol. With `t4.ig-v1`'s NH3 anchor 1.0e4 J/mol off
  (`test_wo_b_2_mutation_control`) the run is still `VERIFIED`, jump -34.33369513521154 K; the
  composed difference is -1079.1691968399005 J/mol and agrees with it, the native one does not.
- **DECISION F4-FIX-1. The assignment lives in `verify/method_assignment.py`** (`MethodAssignment`),
  read from `V2Evidence.property_methods` and `.connections` (copies of the document's) with
  `.specifications`; a sibling of `specification_check.py`, so `v2_certificate.py`'s debt does not
  rise. The failing reason is `method_not_assigned(<method>, <assigned>)`, a new catalogue code
  (`msg_catalogue.py check` requires one). Alternative: an uncatalogued free-text reason.
  Reversible by: reverting the M-2 commit.
- **DECISION F4-FIX-2. The row is replaced, the state is still evaluated.** A misassigned point is
  opened and judged as before and only its `state_point` (or `stream_point`) row is failed, so the
  residual and phase rows keep their values. Refusing the point instead leaves the fresh residual
  unevaluable (`residual.all` unsupported), which hides them. The fresh and the solver's
  composition are both compared. A dormant point or stream fails too. Reversible as above.
- **M-2's evidence.** (a) H2's override ignored: `state_point.T_H2#xp`, `stream_point.c3`; (b) c2
  keyed by the wrong side: `state_point.T_H1#xp`, `stream_point.c2`; (c) H1's override on H2: all
  four. Each `CONVERGED`, `FAILED`. Seven runs without a fault (P, P', Q, Q on H1, Q without
  overrides, at zero flow, on `composed.pr-c1-v1`): certificates byte-equal at 8cceb1bf and at the
  M-2 commit. Two test supports named another method than they composed and now name it
  (`tests/f6/sheet_method.py`, `tests/f6/test_route_c3.py` `revision`: FB-04's `composed.iapws95-v1`
  header over a `cubic.pr-v1` composition).
- **M-3, S-2.** The `refused` text is a catalogue variant (code and args unchanged).
  **DECISION F4-FIX-3. A bridge is listed once per run**: `_notices` adds each report's bridges,
  leaving out one already listed (two boundaries into one method carry the same bridge).
  Alternative: once per boundary. Reversible by: reverting the S-2 commit. X with formation in `l`
  and `ig`: jump -266.66666666666663 K and `anchor_bridged(t4.ig-v1, X, l->ig)` in
  `run-evidence.json`.
- **S-1 (a).** `t4.ig-v1` naming `ELEMENTAL-ref-v1` as its native convention: jump
  -10.164007175308484 K and x bitwise the correct run's.
- **F4-FIX-PIN (wider than the review states).** `compiler_sha256` 32e29090 -> a061bd49
  (`methods/convention.py`). The file is also a declared module of the five methods that shift
  (`cubic.pr-v1`, `composed.{pr-c1,wilson-ig,iapws95,coolprop-heos}`), so their
  `implementation_sha256` and `registry_sha256` b3c3d6be -> 9dffd82f move
  (`registry_builtin.py --write`; no table byte moved), and with them the lock rows and
  `model_version`. `tests/test_perf2_reconstruct.py` `F4FIX_MOVED`: F1 3cbba69b -> 0fa1e1b2, F5D
  11c8042b -> 8db4e664, x digests unchanged, F4 unmoved. **DECISION F4-FIX-4:** re-pinned in the S-1 (a)
  commit under the pre-1.0 policy, F0 being unmoved. Reversible by: reverting that commit alone.
- **Catalogue sha** 4a1b86d5 -> b2b8fab3 in two `message_entry` fixtures (`t07_schema_fixtures.py
  --write`): M-2's code and M-3's variant.
- **Ruling 6.** `test_q1_a6_registered_pairs`: `m01` (PR | PR-C1, c2 two-phase at 260 K) jump
  0.22948198485391913 K; `s07` water (IAPWS-95 | CoolProp) -2.751221472863108e-11 K; both
  `VERIFIED`, each side's fresh enthalpy flow within 4.6e-15 relative of the carried one.
- **DECISION F4-FIX-5 (code health).** `v2_compiled_run.py` 45.6 -> 45.8: two evidence fields and
  the bridge loop in `_notices`. Paydown: the file's own item (F4-WO4e). Touched files together fall.
- **Gates (F4-FIX, run at ef8fa2c3; threads 1).** `tests/f4 f5 f6 w3 x08`, the surface suites,
  `test_f2*`, `test_msg_*`, `test_package_imports`, `test_f1_builtin_identity`,
  `test_perf2_reconstruct` (236 files, `wide.sh f4fix-wide`): 5428 passed, 37 skipped, 18 xfailed,
  1 deselected, 0 failed. F0 PASS M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
  `msg_catalogue`, `registry_builtin`, `doc_pages`, `coverage_matrix`, mypy (537 files) and
  whole-tree ruff clean. `codehealth diff --base 8cceb1bf`: DIFF PASS, debt 62.90 -> 62.10.

## F4-WO6 (LINE07-F4-WO6): merge F5's head, re-pin, manifest, preflight (2026-12-22)

Merge of c6ea558f (F5's head, main c7d43871 included) into wp/F4-WO4b at 9587b97d.

- **F4-WO6-PIN** (one re-pin, two causes: the two sides' code). `COMPILER_SHA256_PIN` a061bd49 (F4) and c8dca8b1 (F5) ->
  30962450. `builtin-sha256.txt` 9dffd82f (F4) and 7485945a (F5) -> a3b58b26 (`registry_builtin.py --write`; the tables
  themselves merged without a change). Message fixtures' catalogue sha256 b2b8fab3 (F4) and 2a9b3e34 (F5) -> c92fa9d0.
  PERF-2 new table `MERGE_F4_F5_MOVED`: F1 cold and replay 0fa1e1b2 (F4) / f084a2ec (F5) -> 1df6680d, F5D 8db4e664 /
  880cfda2 -> 07788f2d; F4 fixture unmoved, x digests unchanged (F1 c57f3626, F5D 89227638).
- **Proof.** The certificate digest also follows the lock's `implementation_sha256`, which moves for
  `composed.iapws95-v1` (375aa3d7 F4, 9f1fc1c8 F5 -> eac2a284) and `cubic.pr-v1` (d722dc7a F4, c74f53cb F5 ->
  e9fd673b). With either side's compiler digest and those two rows forced (a `sitecustomize.py`) on the merged tree, all
  four samples give that side's digests exactly. No value, x, check or outcome moves.
- `V2Evidence` builders (`v2_compiled_run.py`, `tests/f6/sheet_method.py`) hand over `property_methods` and
  `connections`; `tests/w3/test_w3s1_certificate.py` passes None for every unread field.
- **F4-WO6-HOOK.** The merge and this package's commits use `--no-verify`, as the pre-commit hook allows with a logged
  reason: its WO-ledger check names three merges that arrive with c6ea558f (2d509343, 76212487, fc0c550d) and have no
  row in this branch's `docs/LINE07_WORKORDERS.yaml`. The ledger is the orchestrator's; it is not edited here.
- **F4-WO6-manifest.** `evidence/F4/930d8c758af17aa609cd70592a3b2f5fa303a166/`, status `tested`, review pending the human
  sign-off. E-F4-1 to -3 and -5 to -8 pass; **E-F4-4 fail**: Q1.A1 has no test as registered (searched by name and by
  IAPWS-95 PH states in `tests/` and F5's manifests; `tests/f5/test_flash_c1.py`, which LINE07-slice SL-10 assigns to it,
  uses other P and beta at 3e-9 K). No test built (brief). `HARVEST_SIZE` (148, 1466, 205) -> (149, 1476, 206).
- **Wide run** at 930d8c758 (`wide.sh f4wo6-wide`): 265 files, 7138 passed, 56 skipped, 25 xfailed, 1 deselected,
  0 failed, F0 PASS. Preflight clean (`registry_builtin --check`, `msg_catalogue check`, `doc_pages --check`,
  `coverage_matrix --check`, F1 identity, ruff check and format, mypy). Pin proof in F4-WO6-PIN above.

## F4 close-out: Q1.A1 (orchestrator, 2026-12-22)

**DECISION F4-CLOSE-1.** Q1.A1 is built as registered instead of ruling `test_ph_at_the_wet_points` sufficient (other P, beta and a looser
tolerance): `tests/f5/test_flash_c1.py::test_q1_a1_pure_fluid_degeneracy`, native and `ELEMENTAL-ref-v1`. |T - T_sat| 0.0 K (bound 1e-9), beta
error at most 5.6e-17 (1e-10). Control: h 1 % of the latent part short fails both. T_sat and the saturation enthalpies come from one-phase
evaluations, not from the flash. **E-F4-4 pass**; `HARVEST_SIZE` 206 -> 205 non-pass checks. No source change after 930d8c758.
**F4-CLOSE-2 (health).** `material/boundary.py` 0 -> 1.0 at the merged head: the residue of F4-WO4b's 4.0 that F4-WO4e paid down to 1.0; accepted.
