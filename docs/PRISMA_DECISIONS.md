# PrISMa decisions

Purpose: the DECISIONs of the PrISMa line item (0.7) on `wp/PRISMA`, design lane and build lane, each isolated and
reversible. Append-only. Authority: `docs/derivations/PrISMa-registration.md` (the section named in each entry governs).

## PrISMa-spec (specifier, 2026-12-17; base ba4a7ed5)

- **DECISION PRISMA-S-1** 0.7 scope -> `langmuir-iast-v1` phase model, TP and PH flash with an adsorbed slot, records
  and rights; dual-site and tabulated isotherms, the cycle, KPIs, kinetics to 0.8; TEA CAPEX and LCA refused.
  Alternative: B (dual-site now) or C (TSA-dry cycle now). Reason: the roadmap line promises the phase; IAST is
  consistent, PrISMa's own rule, exact in its isosteric heat, one scalar root. Reversible by: the user's Q1 answer.
  Registration 1.1; R-1111.
- **DECISION PRISMA-S-2** Sorbent ln f = v̂ (P − P°)/(RT) − M ψ; adsorbate ln f by inverse IAST; absent root outside
  Σθ < 1. Alternative: a constant sorbent fugacity. Reason: Gibbs-Duhem over the support (claim C4; N2 shows the
  alternative off by order one). Reversible by: an ADR 0064 amendment. Registration 1.2; R-1112.
- **DECISION PRISMA-S-3** Sorbent `mol` basis with the formula unit's molar mass; `kg` refused in 0.7. Alternative:
  `kg` basis. Reason: one amount kind per slot; results invariant at fixed mass (C6). Reversible by: Q4. R-1112.
- **DECISION PRISMA-S-4** h̄ by Gibbs-Helmholtz (h_ig − Q_i; sorbent c_p and v̂ ΔP); PH admitted; PS, TV, PBETA, TBETA
  stay refused. Alternative: PrISMa's accounting formula. Reason: a state function; F5 reproduces PrISMa's S9-S11 up to
  the gas sensible heat. Reversible by: a later amendment admitting more specs. Registration 1.3; R-1113.
- **DECISION PRISMA-S-5** Isotherm entries `isotherm_q_sat`, `isotherm_b_ref`, `isotherm_q`, `isotherm_t_ref`; code
  `isotherm_parameter_invalid`; rights row `zenodo.11244258`. Alternative: a new record type. Reason: ADR 0061:10.
  Reversible by: renaming in WO3 before release. Registration 1.4; R-1114.
- **DECISION PRISMA-S-6** T outside validity -> `out_of_domain`; tolerances of registration 6. Alternative:
  extrapolate with a notice. Reason: the property-method rule. Reversible by: an amendment. R-1115.
- **DECISION PRISMA-S-7** The Zenodo extract -> WO4 on the workstation; A21 blocked until then. Alternative: none
  without download approval. Reason: the session's permission layer refused the download. R-1116.

## PRISMA-WO1 (build lane, opus-engineer, 2026-12-17; base 8fca10ed)

- **DECISION PRISMA-WO1-1** (premise Q2, registration 8) Can a `SOLID` phase model of a composed method read the
  method's `h_ig`, `s_ig` of the adsorbates without a new interface? -> **Yes.** Grep: `methods/cubic_pr.py:279`
  `CubicPR.ideal_gas(temperature) -> (h_ig, c_p, s_ig at P°)`, each (N, C), native datum 0 at (T°, P°). Call:
  `CubicPR(params).ideal_gas([298.15, 310.15])` with c_p 37.1, 29.1 J/(mol K) gives h = (0, 0), (445.2000000000005,
  349.2000000000004) and s = (0, 0), (1.4639413600354314, 1.1482666732353384) = c_p (T − T°), c_p ln(T/T°) to an
  ulp. The model takes that callable (`isotherm.IdealGas`, the same signature); no protocol changes. Limit: only a
  native method has it at any T (a delegating method exposes its `ig` anchor at T° only). Reversible by: 9.3's
  amendment carrying an interface if a delegating method must host an isotherm.
- **DECISION PRISMA-WO1-2** "Registration in the method composition" -> `isotherm.AdsorbedMethod` (a method's fluid
  face plus its isotherm models as one `PhaseModelEvaluator` with the `supports` mapping F5 reads) and
  `isotherm.check_kind` (`construct_unavailable(isotherm:<kind>)`). **Not done here:** `native.compose_native`
  reading an isotherm `parameter_set` from the lock. It needs (a) the sorbent record's property names for c_p and
  density (WO3's mapping DECISION), (b) a route for the sorbent's anchor into `convention.shifts` (registration 1.2
  gives the value, formation of `s:<form>` else 0, but `CubicAnchors` evaluates `ig` only and bridges `s:` anchors),
  (c) `_temperature_box` and `_kij` to pass a sorbent record and `isotherm_*` entries, which they refuse today.
  Alternative: wire it now, guessing (a) and (b). Reason: (a) is WO3's, (b) is a convention question for the design
  lane. Consequence: no `COMPILER_MODULES` file and no descriptor's implementation set changed, so no digest moves
  (identity below). Reversible by: WO2 or WO3 adds the wiring and registers the digest move.
- **DECISION PRISMA-WO1-3** A5's scale for S and s̄ -> abs(value) + R (entropy's unit), not + RT read literally.
  Alternative: + RT (looser by T). Reason: dimensionally consistent and stricter; it passes. Reversible by: one
  constant in `tests/prisma/test_isotherm_model.py`.
- **DECISION PRISMA-WO1-4** ψ root (registration 2.2, "any safeguarded method") -> Newton from the lower bound
  −q_min ln(1 − Σθ), which rises monotonically because Φ is convex and decreasing, clipped to the upper bound
  −q_max ln(1 − Σθ), stopped when an iterate no longer rises (at most 100 steps). At equal capacities both bounds are
  the root (claim C1's closed form). Alternative: bisection to adjacent doubles (the generator's replica). Reason:
  about six vectorised steps instead of about sixty. Reversible by: `isotherm.spreading_pressure`.
- **DECISION PRISMA-WO1-5** A temperature outside the set's validity -> `IsothermRefusedError("out_of_domain",
  {what, value, low, high, unit, detail})`, detail in the catalogue's `detail_pattern` form. It carries code and
  params, not a `Coded`: codehealth's `repo-layers` contract flags a new `methods -> registry.tokens` edge, and
  `methods` does not import `phase`, so WO2 builds the `Coded` and maps it to the flash's refusal. A component outside the support (a gas without isotherm
  entries) and the sorbent in the fluid's fields are NaN, as the test faces do; WO2's PH rows must not multiply such
  a NaN by a zero amount. Reversible by: WO2.
- **FINDING PRISMA-WO1-F1** (for the design lane; not a stop, A3 passes) A3's margin at M2, column S, is 2 (5.0e-11
  against 1e-10; every other column ≤ 3.5e-15). Cause: A2's identity recovers ∂ln f_S/∂n_S = 3.9e-8 by adding 1/n_S −
  1/n_tot (0.0625 each) to ln φ's ∂/∂n, so the absolute rounding ulp(0.0625) = 1.4e-17 bounds the relative error near
  3.6e-10. The registration's floor for A3 ("a few ε times the largest term") does not count the ln φ face. The
  number is deterministic. Suggested reading: judge A3 against the larger of the column's largest term and 1 (the
  size of n_k/n_k, the term A2's identity adds back), or state the M2 floor; the build lane changes nothing until
  ruled.
- **DECISION PRISMA-WO1-6** Whole-tree `ruff check .` failed at base 8fca10ed on the specifier's generator
  `docs/derivations/scripts/prisma_reference.py` (113 findings; `ruff format --check` also failed on it) -> formatted
  it with `ruff format` (one unused import removed by `--fix`) and waived B023, E501, E731, N802, N803, N806 for that
  one file in `pyproject.toml`, as for `x08_reference.py`. Alternative: rewrite its lambdas, closures and string
  literals. Reason: the closures are called within their own loop iteration and the long lines are literals written
  into `reference.json`; `--check` after the change: "PASS: reference.json reproduced; 61 claims hold". Reversible
  by: reverting that one commit.

### PRISMA-WO1 measured worst errors (tests/prisma/test_isotherm_model.py, M1-M8; tolerance in brackets)

A1 ln f abs 2.49e-14 [1e-11]; A2 ∂ln f/∂n row-relative 2.34e-14, T ∂ln f/∂T 4.30e-15, P ∂ln f/∂P 6.57e-17 [1e-9];
A3 Gibbs-Duhem 5.00e-11 (M2 column S; finding F1; every other column ≤ 3.5e-15), symmetry 2.08e-16 [1e-10];
A4 H 1.53e-16, h̄ 1.22e-16 [1e-11], Cp 0 [1e-9]; A5 S 1.77e-14, s̄ 3.13e-15 [1e-11, scale WO1-3]; A6 V 1.63e-16,
ρ 0 [1e-14]; A8 q 7.33e-16 [1e-12]; ψ against the reference 3.29e-15 (not gated). A7 (X1, X2 absent, all NaN), A18
model side (393.15 K evaluates; 500 K `out_of_domain`, temperature, 500.0, [273.15, 473.15], detail matches the
catalogue pattern), the kind refusal and parameter refusals pass. 51 tests.

### PRISMA-WO1 identity

No digest moved: `isotherm.py` is in no descriptor's implementation set and not in `COMPILER_MODULES`, and no file of
either changed (DECISION PRISMA-WO1-2). Measured at the WO1 tree: F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61,
M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin.py --check` clean (95 descriptors);
`tests/test_f1_builtin_identity.py` 6 passed. No re-take was needed, so the bitwise comparison of F5 cold/c1/c2, PERF
fresh and FB-04 against 8fca10ed was not run (no pinned value can move without a moved digest or a changed solver
file). Suites: `tests/f5` 666 passed, 1 skipped, 13 xfailed; surface suites 2545 passed, 28 skipped.

Code health: `codehealth diff --base main --head 740847ef` "DIFF PASS ... 1 touched files, debt 0.00 -> 0.00, 0
failure(s)" (the first run flagged the new `methods -> registry.tokens` edge; fixed by WO1-5). The `tests/f5` and
surface-suite counts above ran at the tree before that fix, which changed only `isotherm.py` (imported by no other
module) and its test; whole-tree ruff, ruff format, mypy on `isotherm.py` and `tests/prisma` (51 passed) re-ran
after it. **Not done in WO1:** `compose_native` wiring (WO1-2); finding F1 awaits the design lane.

## PRISMA-WO3 (build lane, sonnet-implementer, 2026-12-17/18; base f801185b, rulings registration section 14)

Scope: record validation (A19, A24, A25), the three quantity kinds (A26), `confined` from the isotherm sets and the
refusals A16, A17 (A27 without its equality clause). The catalogue code and its sha re-pin are a73ce0b2 and f394974c
(first attempt). Rule 0 (composition wiring) is WO2's.

- **DECISION PRISMA-WO3-1** (WO1-2 (a), the property-name mapping; section 14.4 fixes the names, so this is the
  table): sorbent record `solid_cp` (J/(mol K) per formula unit, `s:<form>` class) -> `IsothermParameters.sorbent_cp`;
  `solid_density` (kg/m3, same phase) -> `sorbent_density`; `molar_mass` -> `sorbent_molar_mass`; set entries
  `isotherm_q_sat` (mol/kg) -> `q_sat`, `isotherm_b_ref` (1/Pa) -> `b_ref`, `isotherm_q` (J/mol) -> `heat`,
  `isotherm_t_ref` (K, one index) -> `t_ref`, each adsorbate tuple in the order of the set's first appearance of the
  adsorbate in the normalised entries; the set's `validity.T` -> `validity`. Alternative: namespaced `isotherm.*`
  (rejected in 14.4). Reversible by: renaming in WO2's wiring (nothing reads the names yet).
- **DECISION PRISMA-WO3-2** Edge readings of 14.4 where its text does not say, in `records/isotherm_rules.py`
  (one module, reversible there): (i) with no `isotherm_t_ref` and an indexless first isotherm entry the key is the
  empty string; a `isotherm_t_ref` with other than one index names its last index; two or more name each further one
  by its own index and leave the sorbent undetermined, so (ii) does not report every adsorbate entry a second time.
  (ii) with the sorbent known an entry must be `[sorbent, adsorbate]`; unknown, only `a != s`. (iii) counts the
  adsorbates of the entries that pass (ii). (iv) a non-finite `isotherm_q` is flagged (JSON cannot carry one, so only
  a Python-built record reaches it). Duplicate (key, property) pairs are reported once. Alternative: report every
  breach of every rule. Reason: one finding per fault, as the generic set rules.
- **DECISION PRISMA-WO3-3** The served move is chain link `c_18`, register label `PRISMA-A2` (no R-number: the
  register entry belongs with the ADR 0062 / 0061 amendment text on card `ofs-line07-prisma-r1`; R-1117 to R-1121 are
  taken on other branches). The kind enum's description gains one sentence (`PRISMA_KIND_NOTE`, as X17 did for its
  four kinds, DECISION X17-WO1-8). The three kinds append to the enum, so X17's four will follow them or precede them
  at the second merge: the second to merge rebases `without_*` order and the two digests. D_17 `46ab5311` -> D_18
  `68933ab5`; `list_models` resolved snapshot -> `7e52d1e4` (`SNAPSHOT_PRISMA`); `without_prisma` restores both
  exactly (`test_prisma_surface_move_decomposes_onto_sl18ds`, `test_prisma_without_its_additions_...`).
- **DECISION PRISMA-WO3-4** A27 is run on the X08 decanter case (`tests/f6/test_record_admission.py`'s project, W and H
  as the set's adsorbates, matched by record SHA) with S1 added to `component_set` only, not on a three-component
  `std.flash` revision over CO2 and N2: the compiled branch and the record stack are what the rule reads, and the case
  exists. Alternative: a new flash fixture. Reversible by: swapping the fixture.
- **DECISION PRISMA-WO3-5** F2's frozen context fixture (`tests/fixtures/schemas/v2/context.yaml`) gives its confined
  `sorbent` the `kg` basis (Q8.A7's design), which A16 now refuses beside the role conflict that
  `solid_role_conflict_confined` and WO1's A8 test expect alone. The fixture's sorbent becomes `mol`, molar mass 0.125
  kg/mol (the registered S1's); only that fixture uses it. Alternative: expect both codes in the fixture. Reversible
  by: restoring the line and listing the `construct_unavailable` in the three expectations.
- **DECISION PRISMA-WO3-6** `tests/fixtures/schemas/quantity/invalid/unknown-kind.yaml` and
  `test_unknown_kind_is_not_defaulted` named `mass_density` as the unregistered kind; it is registered now, so both
  name `magnetic_flux_density` (an SI quantity no model needs).
- **DECISION PRISMA-WO3-8** Where the code lives, from the codehealth layer rules: `with_confined` is
  `application/confinement.py` (a `units_v2.binding -> records` edge to `records.lock` and `records.isotherm_rules` is a
  new `repo-layers` violation; `application` may import `records`), and A16, A17 are `revision_v2/confined.py` (two
  small functions called from `_Checker.ids` and `.reactions`; inlining raised `validate.py`'s debt 144 -> 154).
- **DECISION PRISMA-WO3-7** `records.lock.matches(match, sha, inchikey)` is D5's matching as one function;
  `_matched` (the lock's check) and `application.confinement.with_confined` both call it. Behaviour of `_matched` unchanged.

### PRISMA-WO3 identity (registered move)

`units/__init__.py` is a `COMPILER_MODULES` file, so the kinds move `compiler_sha256` **b85bace6 -> 5bff6cc6**
(`tests/f6/test_structure_v2.py` `COMPILER_SHA256_PIN`). Proof against a detached worktree of b2467c1e (scripts in the
session scratchpad, not committed): F5 cold, c1, c2 (public route, in process): CONVERGED VERIFIED each; 8082 equal
leaves (x, 19 state values in hex, every check's value, result and reason, the registry snapshot, data lock), 24
differing: `model_version` (`FSR2-d9d65463f660@dc2d2783... -> @8079d900...`, 6), `structural_sha256` (6), the manifest
and certificate hashes that carry them, `started_at`, `elapsed_seconds`. FB-04 (`run_v2_compiled_session`): 2206 equal
leaves, 7 differing: `model_version` `@8bf7f33e -> @b5541a30`, `structural_sha256` `0197e7e1 -> 6f8baae1`, the
certificate and manifest hashes, timing. PERF fresh (`benchmarks.perf.run --mode count --pilot`, F1 cold and replay,
F4 cold, F5D cold): `x_sha256`, outcome and `checks_sha256` equal in 4 of 4; F1 and F5D `certificate_sha256` moved
(F1 `ad0e2180 -> 2fc83c8f`, F5D `5ee0b9cf -> a85d7e16`, via `model_version`; `PRISMA_MOVED` in
`tests/test_perf2_reconstruct.py`), F4 (legacy_eo) unmoved. Cause of every move: `compiler_sha256` through
`model_version`. No numeric field, reason or outcome differs.

## PRISMA-WO2 (build lane, opus-engineer, 2026-12-18; base a705632b, registration §2, §3.4, §7, §11, §14)

Part 1 (§11's WO2 row): PH with an active adsorbed slot, assertions A9-A15, A20, on the test face
`tests/prisma/prisma_face.py` (registration 3.2's ideal gas beside the production `LangmuirIast`).

- **DECISION PRISMA-WO2-1** (a premise of the TP flash the code did not meet; no existing byte moves)
  `_check_heads` refused every face whose gas holds more than one component beside a sorbent
  (`confined_support:VAPOR:several`): it counted the fluid family's support against all components,
  the sorbent included. Q8.R7 puts the sorbent in no fluid model, and registration A23 expects `FLUID`
  over {CO2, N2} beside the adsorbed model, so the support now counts against the components no
  adsorbed model confines (`_confinement`, split out of `_adsorbed`, which still refuses a solid
  solution). Without an adsorbed model the count is `len(components)`, as before; Q8.A7's one-gas face
  is unchanged. Alternative: a test face that declares the gas over every component (false: the gas
  would hold the sorbent). Reversible by: `_check_heads`'s count line.
- **DECISION PRISMA-WO2-2** PH joins TP in `_ADSORBED_FORMS` (the admitted specs) at both refusal sites,
  `flash_face` and `implicit_rows` (A14 needs the rows); PS, TV, PBETA, TBETA keep their bytes (A15,
  `tests/f5/test_adsorbed.py`'s refusal test without PH). `_newton`'s PH row multiplies a NaN partial
  of a component outside a slot's support by its zero amount and then drops it by `carry` before the
  sum, so WO1-5's caution holds without a change.
- **DECISION PRISMA-WO2-3** (QUESTION for the design lane) When the sorbent takes the whole gas (TP of
  the registered feed at 150 K: Newton drives the gas to amount fraction 1.05e-13 and removes it), no
  fluid slot is left to reference the stability test, which raised `IndexError`. Now
  `construct_unavailable(flash_face:adsorbed_alone, design-lane)` in `tested`. PH's bracket evaluates
  TP at the box ends, so at the default box (150, 1500) K F4 is refused; the tests take
  `BOX = (200, 1500)` K (production passes the method's `domain["T"]`, the fluid records' `ideal_gas_cp`
  box). Question: is an adsorbed-only state a TP outcome (gas absent, its formation tested against the
  slot's fugacities, for an ideal gas Σ_i f_i < P) and should the PH bracket accept it? Default: the
  typed refusal (no number for an unruled state). Reversible by: the `tested` guard.
- **DECISION PRISMA-WO2-4** A13 runs as two TP flashes (`std.heater` on this face needs the compiled
  route, which needs part 2's wiring). Reversible by: re-running A13 through `std.heater` after part 2.
- **DECISION PRISMA-WO2-5** Re-pin per part: part 1 moves `compiler_sha256` (multiphase.py is a
  `COMPILER_MODULES` file) and its commit carries the pin so the commit's own tests pass; part 2 moves
  it again with its own proof. Alternative: one re-pin at the end (a part-1 commit with a red pin).
- **FINDING PRISMA-WO2-F1** (for part 2) `IsothermParameters.sorbent_cp` is documented "J/(mol K) per
  formula unit" (`isotherm.py:116`) but `_fields` multiplies it by M_s (`isotherm.py:295`), so it acts as
  J/(kg K); the tests pass `cp_mass` 900 J/(kg K). WO3-1 maps `solid_cp` (per formula unit) onto it:
  wired as is, the sorbent heat capacity would be M_s times too large. Part 2 must make the field and
  the arithmetic agree (reading that moves no reference value: per formula unit, `cp_s = sorbent_cp`,
  tests pass M_s · cp_mass, exact for 0.125 · 900 and 1.25 · 900).

### PRISMA-WO2 part 1 measured (tests/prisma/test_prisma_flash.py; tolerance in brackets)

A9 amounts 5.78e-16, A10 1.50e-15 [1e-9]; A11 amounts 8.23e-16 (against F2's references), 8.78e-16 (own
F2), H 2.09e-15 [1e-9]; A12 T 5.68e-14 K [1e-6 K], amounts 9.56e-16 [1e-9], H 1.30e-15 (the spec met);
A13 duty 2.81e-16 [1e-9], outlet amounts 3.75e-15 [1e-9]; A14 rows against Richardson differences in z,
H, P 2.52e-08 [`DERIVATIVE_TOL` 1e-6], 0 vanishing; A15 four specs refused with unchanged bytes; A20 at
TP (gas holds the feed bitwise) and PH (2.21e-16), no SOLID record. F1, F2's H (not gated) 4.68e-15,
1.97e-15. Wall time (best of five after a warm-up, one core, no gate): PH F4 32.3 ms, TP F2 10.3 ms,
ratio 3.15 (the bracket's two box-end TP flashes and one fixed-set PH solve, "bracket [200.0, 1500.0] K,
one set").

### PRISMA-WO2 identity (part 1)

`compiler_sha256` 5bff6cc6 -> **5c333187** (`tests/f6/test_structure_v2.py`). PERF count pilot
(`benchmarks.perf.run --mode count --pilot`, thread pins 1) at a705632b (detached worktree) and at the
part-1 tree: F1 cold and replay, F4 cold, F5 cold, F5D cold: `x_sha256`, `checks_sha256` (values and
reasons), outcome, verification status, Newton counters, boundary calls and every flash count equal
(112 equal fields, wall times aside); differing only `structural_sha256` and the certificate digests
that carry `model_version`: F1 `certificate_sha256` 2fc83c8f -> a6608b8d, F5D a85d7e16 -> 9b971b01
(`PRISMA_MOVED` in `tests/test_perf2_reconstruct.py`), F5 cold 7a07dc72 -> 7d0777f4 (not pinned), F4
(legacy_eo) unmoved. The count runner emits F5 cold only (no c1, c2 in count mode); FB-04 was not
re-run. Cause of every move: `compiler_sha256` through `model_version`.

### PRISMA-WO2 where it stopped (context cap; a fresh agent continues)

Part 1 committed at 017ee94a: tests/prisma, tests/f5, tests/f6 1339 passed, 1 skipped, 14 xfailed (the one
failure, the compiler pin, re-pinned in that commit and re-run green); surface suites plus test_doc_pages,
test_m02_schemas, test_m04_study_job, test_perf2_reconstruct, test_f1_builtin_identity, f6 structure and
tests/prisma: 2717 passed, 36 skipped; prisma_reference --check PASS (61 claims); F0 PASS; registry_builtin
--check clean (95); doc_pages --check up to date; whole-tree ruff and ruff format clean; codehealth "DIFF PASS
... 11 touched files, debt 685.30 -> 685.30". **Not done: part 2** (§14.1 R1-0: `native.compose_native`
binding of an isotherm set, A22, A23, A27's equality clause; then FINDING WO2-F1's `sorbent_cp` fix, the
removal of `sorbent_h_ref`/`sorbent_s_ref`, `isotherm:<kind>` foundation `design-lane` per §14.9, a second
`compiler_sha256` re-pin with its own PERF proof as above, and A13 optionally through `std.heater`).

## PRISMA-WO2 part 2 (build lane, opus-engineer, 2026-12-18; base 9430faae, registration §14.1, §14.7, §14.9)

R1-0's binding in `native.compose_native`, A22, A23, A27's equality clause, FINDING WO2-F1.

- **DECISION PRISMA-WO2-6** (where §14.1 is silent) An isotherm set whose `isotherm_t_ref` key matches no
  component of the substream is not that substream's: it is passed over (no slot; `_kij` skips every isotherm
  set), and "at most one set" counts the sets whose sorbent the substream holds. An adsorbate key no substream
  component matches is passed over likewise (its entries are not this substream's), as `_kij` passes over a pair
  off the substream. Alternative: refuse `records_not_delegable` (what any isotherm set reaching `_kij` got
  before). Reason: a gas-only substream beside the adsorber's would be refused for a set that is not its.
  Reversible by: `_isotherm_set`'s `in ids` filter and `isotherm_parameters`' adsorbate filter.
- **DECISION PRISMA-WO2-7** A22's M1-M8 compose the set each state names (A8, EQ, NE, built as records from
  `reference.json`'s `parameter_sets`; CO2 and N2 are l01's records, D5-matched by their InChIKeys), since
  NE's support needs N2 > 0, absent at M1-M3. The shifted H goes through `material.point_eval.evaluate_state`
  and `extensive` (the production `shift_flow` route). Alternative: NE at every state (M1-M5 absent or out of
  Σθ < 1). Reversible by: the test's set choice.
- **DECISION PRISMA-WO2-8** A27's equality clause runs on WO3's X08 case (DECISION PRISMA-WO3-4) with S1 added to
  the decanter's substream, the lock built as `v2_compiled_run._material` builds it; the revision is admitted
  (`compiled`) without A16 or A17 and `confined == set(confined_components(...)) == {S1}`. Alternative: a new
  `std.flash` revision over {CO2, N2, S1}. Reversible by: swapping the fixture.
- **DECISION PRISMA-WO2-9** Where the code lives. `methods/isotherm.py` reads the set and the sorbent record
  (`isotherm_parameters`, `has_isotherm`) and answers the convention for the sorbent (`AdsorbedAnchors`,
  `LangmuirIast.sorbent_anchor`, which evaluates `_fields`' pure-framework formulas at (T°, P°): (0.0, 0.0)); its
  four property names are restated from `records/isotherm_rules.py` (importing `records` would put
  `records/__init__.py` and its imports into `COMPILER_MODULES`). `NativeMethod` gains `adsorbed`
  (`cubic_pr.adsorbed_face`), so `isotherm.py` (and `description.py`, which it imports) join `cubic.pr-v1`'s
  implementation modules by its import closure, as §14.1's Identity orders; `isotherm.py` joins
  `COMPILER_MODULES`. `compose_native` builds the face once (it built the pure `CubicPR` twice).
- **DECISION PRISMA-WO2-10** §14.9 (registration line 664): `check_kind`'s foundation `F5` -> `design-lane`;
  §14.1 (line 489): `IsothermParameters.sorbent_h_ref`, `sorbent_s_ref` removed with their two test arguments
  (both 0.0 in `reference.json`; the test now asserts that). FINDING WO2-F1 resolved as its reading:
  `sorbent_cp` is J/(mol K) per formula unit (the record's `solid_cp`), `_fields` takes `cp_s = sorbent_cp`, and
  the tests pass M_s · cp_mass (0.125 · 900 = 112.5, 1.25 · 900 = 1125, exact), the same product `_fields`
  formed before, so every slot value is bitwise unchanged (tests/prisma as before).
- **DECISION PRISMA-WO2-11** `tests/test_perf2_reconstruct.py::test_without_perf2_reproduces_the_prior_registry_pin`
  failed (restored 305729f5 against the prior pin 1b705c14): PERF-2's reconstruction restores only `cubic.pr-v1`'s
  `self_sha256`, and part 2 also changed its declared module set, so its `descriptor_sha256`. `reconstruct.py`
  (`Sources.method_modules`, `_at_p0`) now restores P0's module set and the digest of that document when a later
  package changed it, as `moved` restores another package's `self_sha256`; with no module change the entry is
  as before. The test passes unchanged (32 passed, 8 skipped: the pack-bound tests, skipped before too; `prove`'s
  `descriptor_sha256` STOP at `reconstruct.py:511` is not exercised here). Alternative: re-pin the prior
  registry pin (it is a historical fact, so no). Reversible by: the two functions.
- **DECISION PRISMA-WO2-4** stands: A13 through `std.heater` is not attempted in part 2 (context budget). Not
  established here: whether the compiled route (`MaterialModel` over a `NativeProvider` whose face is the
  `AdsorbedMethod`) runs the heater; the face lacks `CubicPR`'s `critical_constants` (Wilson K, read by
  `getattr` with a skip) and its FLUID rows carry NaN in the sorbent's n-column.

### PRISMA-WO2 part 2 measured (tests/prisma/test_prisma_composition.py, test_isotherm_admission.py)

A22: anchors `("s:crystal", AnchorValue(0.0, 0.0))` exact; shifts 0.0 / 0.0 with `entropy_datum(S1)`; with
formation −1.0e6 J/mol, 200 J/(mol K): shifts exactly those; M1-M8 H(formation) − H(none) against n_S·Δf h°:
worst 1.16e-16 relative [1e-12] (the replica floor of §14.7 is 1.2e-16; this is the implementation's worst, the
generator's claim C12 at its next change, §14.9). A23: partition, confinement {S1}, T box (200, 1000) K with the
set's validity (273.15, 473.15) on the model, the CO2-N2 k_ij set read (FLUID ln φ bitwise the {CO2, N2}
composition's), the four refusals. A27: `confined == set(confined_components(...)) == {S1}`, admission
`compiled` without A16/A17. A9-A15, A20 unchanged (tests/prisma).

### PRISMA-WO2 identity (part 2)

`compiler_sha256` 5c333187 -> **530eb2dd** (`native.py` edited, `isotherm.py` joins `COMPILER_MODULES`).
`cubic.pr-v1`'s implementation modules gain `methods/description.py` and `methods/isotherm.py` (import closure of
`cubic_pr.py`); `registry_sha256` 84ab0c02 -> 72564565 (`tests/fixtures/registry/builtin-sha256.txt`,
`tables.sha256`); `cubic.pr-v1` is in no released registry (§14.1). PERF count pilot (thread pins 1) at
9430faae (detached worktree) and at the part-2 tree, 43 samples each: 1928 equal leaves; x_sha256, checks_sha256,
outcomes, Newton and boundary counters equal everywhere, and `--compare-counts`: "PASS count identity files=15
differing=-". Differing apart from timings, load and paths: `structural_sha256` (20) and the certificate digests
that carry `model_version` (22): F1 cold/replay a6608b8d -> 99735123, F5D 9b971b01 -> 82aa6775 (both in
`PRISMA_MOVED`), F5 cold 7d0777f4 -> 66f54057 (not pinned), F1 c1, c2 likewise; F4 (legacy_eo) unmoved.
F0 PASS (M1 50/50 ... M9 42/42), unmoved.

### PRISMA-WO2 part 2 gates (head b2b92d15)

tests/prisma, tests/f5, tests/f6, test_perf2_reconstruct, test_f1_builtin_identity: 1390 passed, 9 skipped,
14 xfailed, 1 failed (WO2-11's reconstruction, fixed and re-run: 32 passed, 8 skipped; tests/prisma and the
structure pin re-run 107 passed). Surface suites (t07, t08_w2, m07a surface chain) with test_doc_pages,
test_m02_schemas, test_m04_study_job, test_f1_builtin_identity: 2591 passed, 28 skipped. prisma_reference --check
PASS (61 claims); F0 PASS; registry_builtin --check clean (95); doc_pages --check up to date; whole-tree ruff and
ruff format clean; codehealth "DIFF PASS ... 14 touched files, debt 728.30 -> 727.60" (native.py 17.3 -> 16.6,
no rise). **Left:** A13 through `std.heater` (DECISION WO2-4); DECISION WO2-3's question; WO1-F1 (A3 margin);
WO4, WO5; the generator's claim C12 for A22's floor (§14.9).

## PRISMA-FIX (build lane, opus-engineer, 2026-12-18; base 84230a4c, review `docs/reviews/PRISMA-review.md`)

The review's fix round: M1, M2 (ruled DECISION LINE07-PRISMA-REV-1), S1-S3, rulings Q2, Q3, Q5, note N1.

- **DECISION PRISMA-FIX-1** Pins re-taken once, in the identity commit at the end (as the brief says): the code
  commits fe82451a to 1f4e0609 carry the stale compiler pin (530eb2dd) and registry pin (72564565), so
  `test_the_compiler_digest_is_pinned`, `registry_builtin --check` and `test_f1_builtin_identity` are red between
  them. Alternative: a pin and a PERF proof per commit (WO2-5's form), five proofs for one round. Reversible by:
  re-pinning per commit on a rebase.
- **DECISION PRISMA-FIX-2** M1's mapping sits on `flash_face` (decorator `_typed`), not in `_at`: every evaluation
  inside one flash (TP, the bracket's box ends, a PH Newton iterate, the test, the closure) leaves as
  `FlashRefusedError(Coded(code, params))`. A PH Newton iterate outside the validity refuses the point, as the raise
  did before (the line search backtracks on `FlashError` only; no new numerics). Not covered (left, WO5): the compiled
  route's direct calls in `material/model.py` (`solve_set`, `test_set`, `implicit_rows`, `face.evaluate`) and
  `material.point_eval` still raise `IsothermRefusedError`. QUESTION for the design lane: should a PH iterate that
  leaves the validity backtrack (as `root_absent` does) instead of refusing the point? Default: refuse (A18, no
  extrapolation).
- **DECISION PRISMA-FIX-3** M2's empty intersection: refused only when the box and the range are disjoint, `out_of_domain`
  with the set's range and the box end nearest it (`isotherm.out_of_domain`, A18's params and detail); a box that
  touches the range at one point goes to the bracket (its `FlashError`). A face without `validity` takes `t_box`
  unchanged with no extra call, so every non-isotherm path is byte-for-byte the old one.
- **DECISION PRISMA-FIX-4** M2's test reads "the production box" as l01's `ideal_gas_cp` box (200, 1000) K, the box
  `native_flash` passes for {CO2, N2}; `BOX` (200, 1500) and `flash_face`'s default (150, 1500) run too.
- **DECISION PRISMA-FIX-5** S2 at M4-M8 as the review says (M1-M3 hold one adsorbate, so a permutation is invisible
  there); ρ (A6's form, l01's M_i) added to the heat-capacity test so a misaligned adsorbate-mass tuple fails.
- **DECISION PRISMA-FIX-6** S3's argument is `modules_moved_by: str | None` (the package's name, "PRISMA-WO2"); given,
  `_at_p0` asserts that the module set moved; the CLI's printed line passes it too.
- **DECISION PRISMA-FIX-7** Q5's text is placed at the end of 14.1's "Binding." paragraph (it uses that paragraph's
  definitions). N1 is one line and fixed in its own commit; N2-N5 are left (below).

### PRISMA-FIX tests that failed before their fix

M1: `test_a18_tp_outside_the_validity_is_refused` and `test_a18_a_ph_newton_iterate_outside_the_validity_is_refused`
raised `IsothermRefusedError` (500.0 K; 346.65609232995985 K, the second interior T). M2: the three
`test_a12_ph_box_within_the_validity` boxes raised `IsothermRefusedError` at 200 K, 200 K, 150 K;
`test_ph_box_outside_the_validity_is_refused` likewise. S1: `test_s1_a_mixed_isotherm_set_is_refused_where_it_does_not_bind`
"DID NOT RAISE". S2 (a test of existing code): mutations fail it, q_sat permuted (M6-M8; EQ's equal capacities hide
it at M4, M5), b_ref permuted (M4-M8), Q permuted (M4-M8), `solid_cp` per kg (Cp), adsorbate masses reversed (ρ);
unmutated it passes. S3: at 84230a4c `without_perf2(old, trials, e0)` gave `PRIOR_REGISTRY_PIN` with no name (the
move absorbed); the new control asserts `!=`. N1: `test_ln_f_finite_near_saturation_at_unequal_capacities` (ln f_1 =
inf). A28 and A3 (rulings) passed before.

### PRISMA-FIX measured (tolerance in brackets)

A12 with validity on (200, 1000), (200, 1500), (150, 1500) K: bracket [273.15, 473.15] K, T 5.68e-14 K [1e-6 K],
amounts 8.03e-16 [1e-9]. S2 through `project.compose`: A1 ln f 5.33e-15 [1e-11]; A2 ∂/∂n row-relative 4.07e-15,
T ∂/∂T 4.30e-15, P ∂/∂P 6.57e-17 [1e-9]; Cp 0 [1e-9]; ρ 0 [1e-14]. A3 on Q2's scale: Gibbs-Duhem 2.22e-16 (was
5.00e-11 on the old scale, M2 column S), symmetry 2.08e-16 [1e-10]. N1 moved no worst error of tests/prisma except
A12 (validity) amounts 9.64e-16 -> 8.03e-16.

### PRISMA-FIX identity

`compiler_sha256` 530eb2dd -> **d1a99170** (`phase/multiphase.py`, `methods/isotherm.py`, `methods/native.py`, all
`COMPILER_MODULES`); `registry_sha256` 72564565 -> **f3a479da** (`tests/fixtures/registry/builtin-sha256.txt`; the
same three files are in `cubic.pr-v1`'s import closure, so its `self_sha256` moves; tables unchanged; `cubic.pr-v1` is
in no released registry). PERF count pilot (thread pins 1, `--mode count --pilot`) at 84230a4c (detached worktree
`.claude/worktrees/prisma-base`) and at 1f4e0609 (pins aside, the tree committed next), 43 samples each, 15/16
fixtures (S2 absent as before): 1872 leaves equal; x_sha256, checks_sha256, outcomes, Newton and boundary counters
equal everywhere. Differing apart from timings, load, host, core, paths and git fields: `structural_sha256` (20) and
the certificate digests that carry `model_version` (22): F1 cold/replay 99735123 -> aea92107, F5D 82aa6775 -> 611db16b
(`PRISMA_MOVED`), F5 cold 66f54057 -> 71ba82ca (not pinned), F1 c1, c2 and F5 c1, c2 likewise; F4 (legacy_eo) unmoved.
`--compare-counts`: F6.json differed on the first base run only, and not by this change: its WilsonIdealGasProvider
calls split over provider instances #6/#7 (60532 + 1396 calls) where every other run splits them over #6/#7/#8 (1421
+ 59111 + 1396; equal totals, equal distinct counts, equal flash counts). A second F6 run at 84230a4c equals both head
runs, and with it "PASS count identity files=15 differing=-". FINDING PRISMA-FIX-F1 (left): F6's per-instance call
split is not run-to-run stable at 84230a4c. F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7
52/52, M8 105/105, M9 42/42), unmoved.

### PRISMA-FIX gates (head e66c1f0a)

tests/prisma, tests/f5, tests/f6: 1367 passed, 1 skipped, 14 xfailed. Surface suites (t07, t08_w2, m07a surface
chain): 2549 passed, 28 skipped. test_doc_pages, test_m02_schemas, test_m04_study_job, test_perf2_reconstruct (the
fresh certificate pin included), test_f1_builtin_identity, test_msg_*, test_m07a_harvest: 265 passed, 8 skipped, 3
xfailed. prisma_reference --check PASS (61 claims); F0 PASS; registry_builtin --check clean (95, f3a479da);
doc_pages --check up to date; whole-tree ruff and ruff format clean (1641 files); codehealth "DIFF PASS ... 14 touched
files, debt 728.30 -> 725.60" (native.py 17.3 -> 14.6; S1's rise to 22.6 paid in the package by `_fluid_sets`).

**Left (handoff):** WO5's manifest names the case A27's equality clause ran: WO3's X08 decanter case with S1 added to
the decanter's substream (DECISION PRISMA-WO2-8), not the registered {CO2, N2} `std.flash` (review Q5). WO5's compiled
example asserts A13 through `std.heater` (review N5, DECISION WO2-4). The compiled route's direct calls
(`material/model.py`, `material.point_eval`) still raise `IsothermRefusedError` untyped (DECISION PRISMA-FIX-2, with
its QUESTION on backtracking). Notes N2 (`spreading_pressure`'s unflagged 100th iterate), N3 (`records_not_delegable`
wording for a bound set with no adsorbate), N4 (13 drifted doc anchors) are not one-line fixes and stay open. FINDING
PRISMA-FIX-F1 (F6 count split). WO4 (A21), the generator's claim C12 (§14.9).

## PRISMA-FIX2 (build lane, opus-engineer, 2026-12-18; base e3fa7781, brief `docs/briefs/LINE07-PRISMA-FIX2.md`)

M1 on the compiled route, A13 through `std.heater` (review N5), notes N2 and N3.

- **DECISION PRISMA-FIX2-1** M1's compiled-route mapping: `material/model.py`'s `_typed` re-raises
  `IsothermRefusedError` as the route's existing typed refusal `StatePointRefusedError(Coded(code, params))` (what
  `_flash` raises for `FlashRefusedError`; `revision_run._refused_typed` renders it). It wraps the methods that reach
  the face outside a flash (`_evaluate_face`, `_native_test`, `_claim_tm_min`, `_evaluate`, `_evaluate_two_phase`,
  `_evaluate_native`, `_at_solved_state`, `phase_outputs`), never a caller of `_flash`: on the public
  `open`/`settle`/`discover` it put a `typed` frame under PERF's recorded flash caller (1547 `caller` fields of the
  count files read `model.py:typed:217`, nothing else differed), corrected in 36de91ff. FIX-2's QUESTION
  (backtrack instead of refuse) stays a refusal. Alternative: a try/except at each direct call. Reversible by: the
  decorator lines.
- **DECISION PRISMA-FIX2-2** A13 through `std.heater` needed one change on the compiled route: `_evaluate_face`
  chained every component's partial into an output row, and an adsorbed method's fluid fields are NaN in the
  sorbent's column (`isotherm._widen`), so the outlet's enthalpy row was NaN ("non-finite Jacobian entry"). A
  component outside the slot's support (`multiphase.carries`, now public) whose partial is NaN is no term
  (`_held_terms`): the slot holds none of it and its amount row is zero, as the flash drops it. Faces without NaN
  partials sum the same terms in the same order. Alternative: zero the NaN columns in `AdsorbedMethod` (moves the
  face's documented fields). Reversible by: `_held_terms`.
- **DECISION PRISMA-FIX2-3** N2 as a typed failure, not a proof (the Q1 bound gives monotone convergence from
  ψ_L but no step count): an iterate still moving after `_NEWTON_STEPS` is refused
  `construct_unavailable(isotherm:langmuir-iast-v1:psi_newton_cap, design-lane)`, which leaves `flash_face` as
  `FlashRefusedError` and the compiled route as `StatePointRefusedError`. A converged call returns the same ψ (the
  `break` became a `return`). Alternative: a bisection fallback (new numerics) or `present` False (a silent absent
  slot). Reversible by: the raise.
- **N3** `isotherm_parameters` raises "parameter set <id>: the substream holds none of its adsorbates" before an
  empty `IsothermParameters`; the refusal stays `records_not_delegable` (14.1 "Binding.").
- The compiled test assembly (`tests/prisma/prisma_sheet.py`): `sheet_method`'s route over X08's lock with the
  PrISMa face as the `NativeProvider`'s face, W, H, HO standing for CO2, N2, S, registration 3.2's molar masses;
  `std.heater` in T mode (`{derived: T, stream: O}`) into a sink. No certificate is formed (`sheet_method.evidence`
  is bound to the sheet method's components and masses); left for WO5's compiled example.

### PRISMA-FIX2 tests that failed before their fix

`test_a13_through_std_heater`: "non-finite Jacobian entry" (DomainError at the solve's pattern). M1
`test_m1_the_compiled_route_refuses_outside_the_validity_typed`: with FIX2-2 and without `_typed`,
`IsothermRefusedError: temperature 500.0 K outside [273.15, 473.15] K` from `solve_set` under
`_evaluate_face` (the XP point opened at 393.15 K, evaluated at the specified 500 K). N2
`test_n2_the_psi_newton_cap_is_a_typed_refusal`: "DID NOT RAISE" (cap 1). N3
`test_n3_a_bound_set_with_no_adsorbate_in_the_substream_says_so`: cause "SOLID(model=ne): one q_sat, b_ref, Q and M
per adsorbate".

### PRISMA-FIX2 measured (tolerance in brackets)

A13 through `std.heater` (F5's feed, 310.15 -> 393.15 K, T mode): CONVERGED; duty 206966.9926986425 J, relative
error 4.22e-16 [1e-9]; outlet gas and adsorbed amounts: CO2 0 (both bitwise), N2 3.75e-15 [1e-9]; the outlet point
at 393.15 K holds VAPOR+SOLID(model=ne). The control with NE's validity on gives the same duty bitwise. The two-TP
A13 (`test_prisma_flash`) is kept.

### PRISMA-FIX2 identity

`compiler_sha256` d1a99170 -> **bf5e58a7** (`material/model.py`, `phase/multiphase.py`, `methods/isotherm.py`, all
`COMPILER_MODULES`); `registry_sha256` f3a479da -> **8c580e4a** (`cubic.pr-v1`'s import closure holds the three
files, so its `self_sha256` moves; tables unchanged). PERF count pilot (thread pins 1, `--mode count --pilot`) at
e3fa7781 (detached worktree `.claude/worktrees/prisma-fix2-base`) and at 5adba110 (pins aside, re-pinned next),
43 samples each, 15/16 fixtures (S2 absent as before): `--compare-counts` "PASS count identity files=15
differing=-" (F6's per-instance split, FINDING PRISMA-FIX-F1, did not recur); x_sha256, checks_sha256 (values and
reasons), outcomes, verification status, Newton, residual, Jacobian and property counters equal in every sample
(555 identity fields). Differing apart from timings, host, paths and git fields: `structural_sha256` (20) and the
certificate digests that carry `model_version` (22): F1 cold/replay aea92107 -> f1387559, F5D 611db16b -> ad142c84
(`PRISMA_MOVED`), F5 cold 71ba82ca -> 290ca818 (not pinned), F1 and F5 c1, c2, S1-U*, X2 likewise; F4 (legacy_eo)
unmoved. A first head run at 98a67159 differed in 1547 count-file `caller` fields (the `typed` frame, DECISION
PRISMA-FIX2-1), nothing else; 36de91ff moved the decorator and the rerun above is clean.

### PRISMA-FIX2 gates (code head 5adba110, pins re-taken in the identity commit)

tests/prisma, tests/f5, tests/f6: 1372 passed, 1 skipped, 14 xfailed (1367 before, + 5 new). Surface suites (t07,
t08_w2, m07a surface chain): 2549 passed, 28 skipped. test_doc_pages, test_m02_schemas, test_m04_study_job,
test_perf2_reconstruct (the re-taken certificate pins included), test_f1_builtin_identity, test_msg_*,
test_m07a_harvest: 265 passed, 8 skipped, 3 xfailed. prisma_reference --check PASS (61 claims); F0 PASS (M1 50/50, M2
61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42), unmoved; registry_builtin --check
clean (95, 8c580e4a); doc_pages --check up to date; whole-tree ruff and ruff format clean (1643 files); codehealth
`--base main`: "DIFF PASS ... 15 touched files, debt 905.00 -> 898.90", `--base e3fa7781`: "3 touched files, debt
694.50 -> 691.10" (model.py 176.7 -> 173.3 after `_chained`; no file rose).

**Left (handoff), replacing PRISMA-FIX's list:** WO5: the user page, the manifest naming the case A27's equality
clause ran (WO3's X08 decanter case with S1 in the decanter's substream, DECISION PRISMA-WO2-8), N4's drifted doc
anchors (now also F5-WO2b-design, PERF-plan and PERF-P2-design anchors into `material/model.py` and
`phase/multiphase.py`), the harvest; WO5's compiled example may certify A13's heater (no certificate here, DECISION
PRISMA-FIX2-2's note). FIX-2's QUESTION (backtrack instead of refuse) stays open for the design lane. WO4 (A21), the
generator's claim C12 (§14.9).

## PRISMA-WO5 (build lane, sonnet-implementer, 2026-12-18; base 0d7017a8, brief `docs/briefs/LINE07-PRISMA-WO5.md`)

User page, anchors, manifest, harvest, changelog. No `src/` file changed.

- **DECISION PRISMA-WO5-1** The package's directory is `evidence/PrISMa/<commit>/` and `work_package` is `PrISMa`, not
  `PRISMA`: `schemas/evidence-manifest.schema.json`'s `work_package` pattern admits `PrISMa` only, and
  `tests/test_evidence_manifests.py` requires the directory to equal it. The brief and the branch say `PRISMA`.
  Alternative: add `PRISMA` to the schema's pattern (a schema edit for a name). Reversible by: `git mv` of the
  directory, the field, and the harvest rows' manifest paths.
- **DECISION PRISMA-WO5-2** A21 is a check with `result: not_applicable`, its description opening "BLOCKED": the schema's
  `result` enum has no `blocked` (F8-CO-2's precedent). It is a non-pass check, so it is harvested (class P).
  Alternative: omit it (hides the open assertion). Reversible by: the check's `result` once WO4 runs.
- **DECISION PRISMA-WO5-3** The user page's example is F2 as the TP flash on the adsorbed-phase face (A10, the only F2
  test), not as a `std.flash`: no test runs the adsorbed phase through a `std.flash` unit, and the page shows only
  what a test asserts. The compiled route is shown through A13's `std.heater`. Alternative: write a `std.flash` test
  (new test code, outside WO5's scope). Reversible by: a later compiled example replacing the paragraph.
- **N4** 20 doc anchors re-pointed to their current lines (codehealth `diff --base main` reports none after):
  NEW_HOST_SETUP.md:21, :29 and roadmap/00-core-inventory.md:836 (`pyproject.toml`, +6, from the generator's per-file
  ruff ignores); PERF-plan.md:90 and VR-verification-repairs.md:46 (`COMPILER_MODULES` is now structure_v2.py:84-141;
  PERF-plan's :85-130 was already stale at the base); F5-WO2b-design.md:86, PERF-plan.md:253, :259, :261
  (`material/model.py`, +27); PERF-plan.md:102, :287, :288 (`cubic_pr.py`, +6); FL1-ph-flash-set-change.md:149,
  PERF-P2-design.md:73, :189, :195, :627 (`multiphase.py`, +22 to +64); F6-S1-rulings.md:158 (`validate.py`, +1);
  E01-design.md:1412 (`test_m02_schemas.py`, +1); X07a-a36-ruling.md:159 (`test_m04_study_job.py`, +1).
- **DECISION PRISMA-WO5-4** The harvest step: `evidence/PrISMa/` joins `tests/test_t08_w2_support_envelope.py`'s
  exclusion from the v0.1 quote (the test selects P, K, T-initial packages; PrISMa is P-initial, as PERF and POL, which
  are already excluded). `HARVEST_SIZE` (132, 1346, 193) -> (133, 1355, 194): one manifest, 9 limitations, 1 non-pass
  check (A21). Rows are class P (process or provenance notes), none an envelope claim. Reversible by: the manifest's
  rows and the three edits.

## PRISMA-mergemain (build lane, opus-engineer, 2026-12-18; wp/PRISMA 43548594 + main ccaee322, base 1698d8b9)

Brief `docs/briefs/LINE07-PRISMA-mergemain.md`. 17 conflicted paths; generated and pinned values regenerated, never
hand-merged.

- **DECISION PRISMA-MM-1** Text conflicts are unions in append-only order, main's side first (it reached `main`
  first), then PrISMa's: CHANGELOG (X11's restrictions, then PrISMa's section), ADR 0061 (Amendment 1, X11, then
  Amendment 2, PrISMa), the decision register (R-1105..R-1110 and R-1096..R-1099, then R-1111..R-1116; no heading
  number twice), `support_envelope.yaml` rows (X11's and X10G's, then PrISMa's). Alternative: PrISMa first (breaks
  the amendment numbering). Reversible by: reordering text only.
- **DECISION PRISMA-MM-2** Surface chain: X11 keeps `c_18` exactly as on main (`D_18` eff1f10a, register R-1109);
  PrISMa's link becomes `c_19` (label `PRISMA-A2` kept) and decomposes onto X11's: `D_19` = 9724cb2a (68933ab5 before,
  onto SL-18d). Measured on the merged tree: served 9724cb2a; minus `without_prisma` eff1f10a (= main's `D_18`); minus
  both 46ab5311 (= `D_17`); minus `without_x11` alone 68933ab5 (PrISMa's old `D_18`), so the two strips commute.
  Every `_before_*` helper and strip chain takes PrISMa's kinds out first (`test_t08_w2_surface_digest.py`,
  `test_m07a_surface_chain.py`, `test_x06_mcp_http.py`, `scripts/m07a_rc.py`). The chain test's "rows before the
  failing link" counts are each one more than main's (one more link; PrISMa's side had left four of them at the
  pre-c_18 value, which still passed as a prefix). `SNAPSHOT_PRISMA` (`list_models` 7e52d1e4) is unmoved: X11 does
  not touch `list_models`.
- **DECISION PRISMA-MM-3** Identity re-pin, once: `COMPILER_SHA256_PIN` bf5e58a7 (wp/PRISMA) and 23b7d596 (main) ->
  **65cca388**; the hashed-module sets each parent edited are disjoint (main: `registry/__init__.py`,
  `registry/capability.py`, `units_v2/manifest.py`; PrISMa: `compile/structure_v2.py`, `material/model.py`,
  `methods/cubic_pr.py`, `methods/isotherm.py`, `methods/native.py`, `phase/multiphase.py`, `units/__init__.py`).
  `PRISMA_MOVED` holds the merged tree's values and is looked up first, before `X10GF_MOVED` and `X10G_MOVED`
  (main's, kept with their history): F1 cold/replay -> fbcc545b, F5D -> a49b3065. Registry regenerated
  (`scripts/registry_builtin.py --write`): `methods` table 323e4f3e, `registry_sha256` **41226551** (8c580e4a on
  wp/PRISMA, eec7b884 on main); `methods.json` itself came out of git's merge exactly as the generator writes it.
  Message-fixture catalogue sha256 recomputed from the merged catalogue: `CATALOGUE.sha256()` = efbf4d1e.
  Support matrix re-emitted (`t08_support_matrix.py --emit`, `--check` 0 problems).

### PRISMA-MM identity

PERF count pilot (`benchmarks.perf.run --mode count --pilot`, thread pins 1), 43 samples each, at main ccaee322
(detached worktree `.claude/worktrees/prisma-mm-main`), at wp/PRISMA 43548594 (`prisma-mm-head`) and on the merged
tree. Merged vs main: 1887 equal leaves, 915 timing/host/path leaves, 102 differing: `certificate_sha256` (22),
`certificate_canonical_sha256` (22), `bundle_certificate_sha256` (21), `structural_sha256` (20), the legacy runner's
wall times and record directory (16), and `boundary_calls.store` on F1 warm-discard (1, FINDING PRISMA-MM-F1).
x_sha256, checks_sha256 (values and reasons), outcomes, verification status and every Newton counter equal in all 43;
`--compare-counts` "PASS count identity files=15 differing=-". Merged vs 43548594: the same digest fields, plus host
`load` flags on F3 (the head run saw load; merged equals main there); counts "PASS ... files=15 differing=-". Cause of
every digest move: `compiler_sha256` through `model_version` (and the bundle certificate that carries it). F4
(legacy_eo) unmoved: de76bd51 in all three runs.

- **FINDING PRISMA-MM-F1** (not from the merge; no numeric field) F1's warm-discard sample has a `store` boundary call
  at the base 1698d8b9 and at main, none at 43548594 and on the merged tree (reproduced with an F1-only pilot at each).
  PrISMa's admission (`application/confinement.py` `with_confined`, registration 14.6) reads the records stack first,
  so the legacy store's one fill moves into an enclosing boundary (`compile`/`topology` rise, `material` falls by
  about the store's time; cause inferred from the moved times, not traced). Attribution only; introduced on
  wp/PRISMA between 1698d8b9 and 43548594 and carried by the merge unchanged. For PERF's next timing protocol, not a
  gate.
- **DECISION PRISMA-MM-4** `test_prisma_without_its_additions_every_response_is_its_pre_prisma_snapshot` gains
  `SNAPSHOT_X11` in its "before" union (after `SNAPSHOT_F3`, as main's SL-18d test has it): without it the merged
  tree's `fit_record` has no pre-PrISMa snapshot (the one t07 failure of the first run). No snapshot value moves.

### PRISMA-mergemain gates (merged tree, before the merge commit)

tests/prisma 119 passed (119 at 43548594); tests/f5 665 passed, 1 skipped, 13 xfailed; tests/f6 633 passed, 1 xfailed
(14 xfailed as before). Surface: tests/test_t07_*.py 2357 passed, 28 skipped (after MM-4; w5e 52 passed);
tests/test_t08_w2_*.py 147 passed; test_m07a_surface_chain + test_x06_mcp_http 79 passed. test_m07a_harvest,
test_doc_pages, test_m02_schemas, test_m04_study_job, test_f1_builtin_identity, tests/x11, test_msg_*: 319 passed,
3 xfailed; `HARVEST_SIZE` measured (135, 1365, 194) = base (132, 1346, 193) + main (2, 10, 0) + PrISMa (1, 9, 1).
test_perf2_reconstruct 32 passed, 8 skipped ("pack absent", as before; the fresh-sample certificate pins ran and
passed). F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42).
registry_builtin --check clean (95, 41226551); doc_pages --check up to date; support matrix --check 0 problems;
mkdocs build --strict rc 0 (scratch venv from requirements.lock + requirements-docs.txt); whole-tree ruff check and
ruff format --check clean (1652 files).
- **N-MM** 10 doc anchors re-pointed after the merge (codehealth `diff --base main`): nine `CHANGELOG.md:N` in
  `docs/roadmap/1.0-contract-draft.md` (+16, PrISMa's section above main's text; each target line checked equal to
  ccaee322's) and `docs/derivations/S05-IAPWS95-spec.md:471` -> `test_t08_w2_support_envelope.py:331` (+2, WO5's
  exclusion). Codehealth after: see the report line in the orchestrator's log.

## PRISMA-mergemain2 (build lane, opus-engineer, 2026-12-18; wp/PRISMA e61e4f4b + main 19626c66, base ccaee322)

Brief `docs/briefs/LINE07-PRISMA-mergemain2.md`. 11 conflicted paths, one of them code (`phase/multiphase.py`);
generated and pinned values regenerated, never hand-merged.

- **DECISION PRISMA-MM2-1** `phase/multiphase.py`: both sides kept exactly; no hunk changes a branch the other
  depends on. Hunk by hunk: (a) imports (the one textual conflict): PrISMa's `methods.isotherm` import and X09's
  `PhaseModelValues` both taken; (b) module docstring: X09's "One component: the saturation route" paragraph and
  PrISMa's "Adsorbed phases" text sit in different paragraphs, both kept; (c) constants: PrISMa's `_ADSORBED_FORMS`
  and X09's `_PURE_SATURATION`, `_SAT_*`, `_EDMISTER`, `_CHARACTERS` both kept; (d) `flash_face` (both touch it):
  PrISMa's `@_typed` wrapper, `_ADSORBED_FORMS` refusal and `_adsorbed_box` in the bracket branch, X09's `_pure`
  branch between the TP and bracket branches. They hold together because `_pure` admits only a face whose one model
  is `FLUID` (no adsorbed model, so `_adsorbed_box` would return `t_box` unchanged and the refusal never fires), and
  the saturation route raises no `IsothermRefusedError` (`_typed` passes its errors through untouched); (e) X09's
  new `_pure` called `_carries`, which PrISMa made public as `carries` (PRISMA-FIX2): the call reads `carries`, the
  same function; (f) X09's `_spec_flash`, `_saturation` .. `_edmister_t` and PrISMa's `_check_heads`,
  `_confinement`, `tested`, `_adsorbed_box` are each touched by one side only. `_check_heads`'s new `fluid` count
  equals `len(face.components)` on X09's one-`FLUID` faces (no confinement). Ruff and format clean without edits.
- **DECISION PRISMA-MM2-2** Text conflicts are unions, main first (PRISMA-MM-1): CHANGELOG (X09's section, then
  PrISMa's), ADR 0064 (Amendment 7 X09, then Amendment 8 PrISMa), the register (R-1092..R-1095, R-1121, then
  R-1111..R-1116; no heading twice), `support_envelope.yaml` (PrISMa's two rows after X09's two). Derived values
  regenerated: message-fixture catalogue sha256 `CATALOGUE.sha256()` = 2b0a3dfc (efbf4d1e wp/PRISMA, a900a7ff main);
  support matrix re-emitted (1574 items, 90 manifests; `--check` 0 problems); registry unmoved (`--check` clean, 95,
  41226551); generated doc pages up to date. `HARVEST_SIZE` (137, 1380, 194) = ccaee322's (134, 1356, 193) + main's
  (2, 15, 0) + PrISMa's (1, 9, 1), as the brief predicted; confirmed by `test_m07a_harvest.py`.
- **DECISION PRISMA-MM2-3** Identity re-pin, once: `COMPILER_SHA256_PIN` 65cca388 (wp/PRISMA) and 6fb51d62 (main)
  -> **c7f787fd** (against wp/PRISMA only `phase/multiphase.py` differs among `COMPILER_MODULES`, the hashed module edited on both
  sides; against main the seven PrISMa modules of PRISMA-MM-3).
  `PRISMA_MM2_MOVED` (new, looked up first) holds the merged values, F1 cold/replay -> e0b1c2b9, F5D -> 20a05f38;
  `PRISMA_MOVED`, `MERGE_X09_MOVED` and `X09_MOVED` stay with their history, the chain folded so each key resolves to
  the merged value. Both parents' compiler-pin history kept in `tests/f6/test_structure_v2.py`.
- **N-MM2-1** (not a merge choice) `src/openflowsheet.egg-info` (ignored, made 07:19 today, a build artefact) made
  `pip freeze` in the reactor env list `openflowsheet`, so `pymrm.env verify` failed and the first merged PERF pilot
  skipped F7 (`environment_unavailable(reactor)`). Moved aside to `~/.cache/line07/mm2/stray-openflowsheet.egg-info`
  (not deleted); the pilot was rerun.

### PRISMA-MM2 identity

PERF count pilot (`benchmarks.perf.run --mode count --pilot`, thread pins 1), 43 samples each (15 of 16 rows, S2
absent as before), at main 19626c66 (detached worktree `.claude/worktrees/prisma-mm2-main`) and on the merged tree
(after N-MM2-1). Leaf comparison: 1956 equal, 881 timing, host, provenance and path leaves, 86 differing:
`certificate_sha256` (22), `certificate_canonical_sha256` (22), `bundle_certificate_sha256` (21),
`structural_sha256` (20), and `boundary_calls.store` on F1 warm-discard (1, FINDING PRISMA-MM-F1, carried unchanged:
1 at main, none merged). `x_sha256`, `checks_sha256` (values and reasons), outcomes, verification status and the
Newton counters equal in 42 of 42 samples that carry them; `--compare-counts` "PASS count identity files=15
differing=-" (F7 included). Cause of every digest move: `compiler_sha256` through `model_version` and the bundle
certificate that carries it. F4 (legacy_eo) unmoved, de76bd51.

### PRISMA-mergemain2 gates (merged tree, before the merge commit)

tests/prisma 119 passed (119 at e61e4f4b); tests/x09 115 passed (115 at main 19626c66, run there first); tests/f5
666 passed, 1 skipped, 13 xfailed; tests/f6 633 passed, 1 xfailed. Surface (tests/test_t07_*.py,
tests/test_t08_w2_*.py, test_m07a_surface_chain, test_x06_mcp_http; serial, since xdist collects
`test_t07_w2d_noncanonical`'s object-repr ids differently per worker): 2583 passed, 28 skipped. test_m07a_harvest,
test_doc_pages, test_m02_schemas, test_m04_study_job, test_f1_*, tests/x11, test_msg_*: 608 passed, 3 xfailed.
test_perf2_reconstruct 32 passed, 8 skipped ("pack absent", as before). F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4
61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). registry_builtin --check clean (95, 41226551);
doc_pages --check up to date; support matrix --check 0 problems; whole-tree ruff check and ruff format --check clean
(1665 files). Codehealth `phase/multiphase.py` debt 517.8 (e61e4f4b) and 542.8 (main) -> 542.8 merged.
- **N-MM2-2** 10 doc anchors re-pointed after the merge (docs only): nine `CHANGELOG.md:N` in
  `docs/roadmap/1.0-contract-draft.md` (+15, X09's section above PrISMa's; each target line checked equal to
  e61e4f4b's; main's own copies were 16 stale, X09 did not move them) and `docs/derivations/X09-registration.md:45`
  `multiphase.py:1627` -> `:1691` (codehealth drift; same line text). Codehealth `diff --base main --head HEAD`
  at the merge: "DIFF PASS ... 15 touched files, debt 930.00 -> 923.90, 0 failure(s)"; no file's debt rose.

### PRISMA-CI-3 identity

FINDING PRISMA-CI-3 (`docs/LINE07_DECISIONS.md`): CI 50299518602 at 35c5a203 failed on
`test_the_compiler_digest_is_pinned` on ubuntu, arm, macOS and default-install (1 failed each). PRISMA-CI-2's
annotation-only edit to `material/model.py` (`NDArray[np.bool_]` on `_chained`, `_held_terms`, one import) moves
`compiler_sha256` c7f787fd -> **1a46d3ae** (CI's value equals the local one) and, through `model_version`, the
certificate digests; `test_perf2_reconstruct` (skipped on CI) F1 cold/replay e0b1c2b9 -> **a3b4ff61**, F5D
20a05f38 -> **f649dfb7** (`PRISMA_CI3_MOVED`). `registry_builtin --check` clean (registry 41226551, unmoved). PERF
count pilot (thread pins 1, `--mode count --pilot`), 43 samples each, at 07146909 (detached worktree
`.claude/worktrees/prisma-ci2-base`) and at 35c5a203: `--compare-counts` "PASS count identity files=15
differing=-"; x_sha256 and checks_sha256 equal in all 43; 1011 non-timing fields equal. Differing apart from
timings, logs, RSS and record paths: `certificate_sha256` (22), `certificate_canonical_sha256` (22),
`bundle_certificate_sha256` (21), `structural_sha256` (20), one host `load` flag (F1 cold, base run). F4
(legacy_eo) unmoved, de76bd51 in all three samples. Pins re-taken by the orchestrator in one commit; touched tests
45 passed, 8 skipped; whole-tree ruff check and format clean.

## PRISMA-WO4 (build lane, sonnet-implementer, 2026-12-22; base 8a6c03a7, brief `docs/briefs/LINE07-PRISMA-WO4.md`)

The extract is `benchmarks/prisma/zenodo/`: 6 isotherm rows, 3 Zeo++ rows, 3 Cement UK TSA-dry KPI rows, each with its
header, and `SOURCE.json`; 19027 bytes in all. `scripts/prisma_extract.py --check` passes with and without the archives.

- **DECISION PRISMA-WO4-1** (sources entry). §1.4 keys the rights row by "the sources entry the extract's records
  carry", and no records exist yet. The entry is fixed here as ADR 0061 D3's four fields: `version` `v2`, `citation` the
  §1.4 attribution, `licence_stated` `CC-BY-4.0`, `url` `https://doi.org/10.5281/zenodo.11244258`. It is stored as
  `SOURCE.json`'s `sources_entry`; `source_sha256` 538b9b4b…7cc5e9. 0.8's records must carry exactly this entry, else
  the row does not match them. Reversible by editing the entry and the row together.
- **DECISION PRISMA-WO4-2** (bytes and layout). The two `Material_Properties` files have CRLF line ends, which
  `*.csv eol=lf` would rewrite; `.gitattributes` marks `benchmarks/prisma/zenodo/**/*.csv -text`, so every kept line is
  the source's bytes. Files keep their member paths.
- **Digests moved:** none. The register gains one row (15 -> 16), and `tests/test_f3_lock_rights.py`'s row count and
  x17 slice move with it (cause: the row above).

### PRISMA-WO4 Q3 (units cross-check, Cement UK TSA-dry)

| material | spec_heat | spec_heat_tot | spec_heat x 1000 / 44.0095 | relative excess |
|---|---|---|---|---|
| CALF20 | 0.11294191874928498 | 2.566290206937659 | 2.5663077005938484 | 6.8167e-6 |
| MgMOF74 | 0.05765661661122556 | 1.3100858584048451 | 1.3100947888802543 | 6.8167e-6 |
| Zeolite_13X | 0.07167637052352645 | 1.62864567717932 | 1.6286567791846405 | 6.8167e-6 |

The equality does not hold exactly with 44.0095. The ratio that holds at all three rows is
`spec_heat_tot = spec_heat x 1000 / 44.0098` (1000 x spec_heat / spec_heat_tot = 44.0098): the deposit's molar mass of
CO2 differs from the registered one in the fourth decimal. MJ/mol and GJ/t stay inferred, reported, not gated.
`working_capacity` (mol/kg) has no cross-check in these columns.
