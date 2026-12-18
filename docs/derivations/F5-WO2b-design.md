# F5-WO2b design: the C > 1 flash on delegating composed methods, and F5-WO2a's row ids

Design lane (`architect`), 2026-12-09. Brief `docs/briefs/LINE07-F5-WO2b-design.md` (questions 1-4) plus the
coordinator's question 5 (F5-WO2a STOP, `wp/X08` 8ef29c1c, `docs/F5_DECISIONS.md` `## F5-WO2a`). Read at `wp/X08`
8ef29c1c. Authority: ADR 0064 (Accepted), ADR 0065 (Proposed), `docs/roadmap/foundation-rulings.md` Q4.R8, Q5.R5.
Measurements: `~/.cache/line07/f5-wo2b-design-scratch/measure.py` and `measure.log` (read-only, delegate calls only).

## 1. Problem and scope

Native route only (`run_v2_compiled` -> `phase/contract.py` -> `MaterialModel` -> `phase/flash.py`). Today
`phase/flash.py:133-134` refuses a non-native provider with more than one component at z > 0. Build the C > 1 flash for
the two delegating methods with C >= 2, `composed.wilson-ig-v2` (3 components) and `composed.pr-c1-v1` (5), so that
the 19 composed `flash:multicomponent` coverage triples end VERIFIED or refused with a justified typed reason; and rule
on F5-WO2a's row-id source (Q5). Out of scope: the legacy region route; TV, PBETA, TBETA on delegating methods (no std
unit uses them; refused typed); delegating methods that are not `split` VAPOR/LIQUID; the pr-c1 `liquid` grid itself
(part c, section 6); any change to a delegate's own code or registered descriptor.

## 2. Measured facts (240 K, 5e5 Pa unless stated; pr-c1 components H2, N2, NH3, Ar, CH4)

| Quantity | Value |
| --- | --- |
| pr-c1 TP flash, z_light = 1e-5 each | TWO_PHASE, beta_V = 5.0731639844824394e-05, liquid n = (0, 0, 0.9999492683601552, 0, 0): lights exactly 0.0 |
| pr-c1 y*_NH3 = K_NH3 | 0.21153741289754954 (identical at z_light = 1e-8) |
| ln phi^V at the flash's vapour | H2 0.010290574657736445, N2 -0.005533982569491674, NH3 -0.05665479990067278, Ar -0.009254868866330685, CH4 -0.021376087493937056 |
| ln phi^L_NH3 (pure NH3 liquid) | -1.6100082029076006; d/dn_j = 0.0 for every j (composition-free); d/dT 0.049704256721791976 |
| NH3 equilibrium ln y* + ln phi^V - ln phi^L | 0.0 (z_light 1e-5), -2.2e-16 (1e-8) |
| **ln phi^L of a light (excluded) component** | **refused**: `unsupported`, `light_gas_in_liquid: ['lnphi_H2', 'lnphi_N2', 'lnphi_Ar', 'lnphi_CH4'] of a liquid that holds NH3 only (R-143)`, even at pure-NH3 amounts; any LIQUID request at amounts with a light > 0 is refused `light_gas_in_liquid: ... light-gas flow 4e-05 mol/s` |
| pr-c1 VAPOR at near-pure NH3 (others 1e-10) | refused `vapour_root_metastable` (the guard): a trial composition the method does not answer |
| pr-c1 `s` | refused `unknown_property: ['s']` |
| wilson-ig-v2 TP flash, 350 K, 1e5 Pa, z (0.3, 0.3, 0.4) | TWO_PHASE, beta_V = 0.44646124851453095, its own report STABLE_WITHIN_TESTED_SCOPE, fugacity residual 8.2e-14 |
| wilson derivatives | analytic: vapour ln phi = 0.0 with every derivative 0.0; liquid d ln phi/dn symmetric (e.g. 0.2177, -0.8279, 0.3404); `v` refused `unknown_property`; ds/dn_c at n_c = 0 refused `derivative_singular` |

## 3. Constraints and invariants

- **Bitwise:** every case VERIFIED before this work (native cubic.pr-v1, C = 1 delegating, iapws95, coolprop) keeps
  its floats bitwise (matrix table numeric fields, X08 and F5 suites). The C = 1 delegating route (`flash()` :135-174,
  `phase/fixed_set.py`) is untouched and still taken at a one-component support.
- **Identity:** F0 holds (it covers the v1 path; `units_v2/`, `phase/`, `std/`, `methods/compose.py`, `std.json`,
  `methods.json` are not in the v0.6.0 tag: `git ls-tree v0.6.0` lists only core, legacy, material, records tables).
  `compiler_sha256`, `registry_sha256`, FB-04's `structural_sha256`/`model_version` and served digests may move and are
  registered old -> new in the work order that moves them (`without_<pkg>` for served digests). No file in a
  registered descriptor's `implementation.modules` is edited (delegating methods' `self_sha256` stay).
- **Same function** (CLAUDE.md): residuals, Newton Jacobian and implicit rows all read the delegate's own values and
  analytic derivatives at the same state. No finite differences on the exact path.
- **ADR 0064 D3/Q5.R5:** at two-candidate points of a `split` delegating method the set and the opening come from the
  provider's own TP flash; a candidate or trial the method refuses is its admissibility decision, never a witness.
- **Q4.R8** (adopted verbatim by ADR 0064): a phase model declares its support; outside it amounts are structurally
  +0.0, never unknowns or trial variables; a one-component support takes the scalar pure-phase test.

## 4. Decisions

**Q1. Route: a phase-model face over the frozen protocol, on the native machinery.** A new method-side module
`methods/delegated_face.py` wraps a `ComposedProvider` as a `PhaseModelEvaluator` (`DelegatedFace`) and as the
`NativeProvider` surface `MaterialModel` reads (`DelegatedProvider`). A delegating point whose inputs have more than one
component with z > 0 takes the native route (`flash_face`, `solve_set`, `implicit_rows`, `tangent_plane`, the
opened-point paths of `MaterialModel`), with one hook: its TP set and starting amounts are the provider's own TP flash
(section 5.3). Newton and the implicit rows need ln phi_i (value, d_t, d_p, d_n), h (value, d_t, d_p, d_n) for PH and
s for PS. Both delegates declare order 1 in T, P, n and return analytic derivatives with the face's meaning (d/dn_j at
fixed T, P and the other amounts, projected so homogeneity holds); none is missing, so no finite difference is used.
Rejected: (a) a separate frozen-protocol path in `flash()`: a second implementation of D1's equations, implicit rows,
test and verifier rows for two methods, which would drift; (b) wrapping every delegating composition as native at
compose time: moves the C = 1 floats (Tsat, lever rule) and the methods' identity; (c) finite differences: not needed,
and they break "same function"; (d) the face's own Michelsen opening: contradicts D3, and pr-c1's VAPOR refuses
near-pure NH3 trials, so the stage-wise scheme would not reproduce the legacy decision.

**Q2. Excluded components: Q4.R8 supports, declared on the face; inside ADR 0064 as written.** The delegate refuses
ln phi of a light in its liquid (section 2). The face declares `supports = {"LIQUID": ("NH3",)}` for
`composed.pr-c1-v1` (table `SUPPORTS` in `methods/delegated_face.py`, keyed by method id, source R-143 and the
provider's `numerical_limitations`); wilson-ig-v2 has full supports. Consequences, all already Q4.R8's and built for
confined chains (`multiphase` docstring "Confined chains"): unknowns of the LIQUID slot are ln n_{L,NH3} only; the
equality rows pair NH3 alone (6 unknowns, 1 + 5 rows at TP); the substitution reads 1/phi = 0 outside the support;
the stability reference is the first slot that holds every component (VAPOR). The liquid takes the scalar test
tm = ln phi_NH3^L(pure) - d_NH3, because its support within the point's is one component. For the certificate (D7) a
component i present at the point and absent from phase p is judged by p's support: outside it, n_{p,i} must be exactly
+0.0 (`amounts`) and there is no equilibrium row; inside it, n_{p,i} = 0.0 at z_i > 0 fails `equilibrium`
(ln f = -inf). This is ADR 0064 D1 ("each component i of its support"), D2 and D7 with Q4.R8: no amendment. One
DECISION: for a delegating method whose descriptor declares no support, the face's `SUPPORTS` table is the
declaration; `MethodDescription` (and so `candidates_of`, heads `LIQUID`, `VAPOR`) is unchanged. A clarifying sentence
for ADR 0064 D1 is offered in section 8 (R8), not required. Rejected: ln phi = +inf from the face (inf/NaN in Newton
and implicit rows); probing supports at run time (state-dependent); declaring the support in `methods.json` (moves the
method's identity for no numeric gain).

**Q3. Missing items: refused typed, at admission for the machines.** No convention supplies `s`
(`methods/convention.py:22`: "A method without `s` gets no S shift at all"). A PS point or an `s` output on a method
whose properties lack `s` is already refused at point registration, at every C, before any flash:
`material/model.py:388-391`, `construct_unavailable(property:s:composed.pr-c1-v1, F4-WO4)`. That refusal is typed but
leaves an admitted triple that can never be VERIFIED, which `coverage_matrix --check` counts as a miss. So
`std.compressor` and `std.turbine` gain the `requires` clause `vocab:s:1` (ADR 0060 D5 step 2,
`registry/capability.py:66`): pr-c1 is then refused at admission `capability_missing(std.compressor,
composed.pr-c1-v1, vocab:s:1)` (same for the turbine), a catalogued code. Every other method admitted to them provides
`vocab:s:1` (coolprop-heos, iapws95, wilson-ig-v2, cubic.pr-v1), so no VERIFIED row moves; admitted 55 -> 53. `std.pump`
is unchanged (its `work_model` is structural; an incompressible pump on pr-c1 is legitimate): see part c. Wilson's
missing `v` reaches no coverage triple (no incompressible pump case); the face's `v`, `rho` are NaN and the outlet's
v-hat is NaN, never serialized (gate G9).

**Q5 (a). Row-id source: option A, the carried index on `BoundConnection`.** `declare(binding)` stays pure; the binding
carries what the rows are named by. B (hidden state) breaks ADR 0065 D1; C (positional ids) still needs C from the
binding and loses D4's index rendering. ADR 0065 D1, bullet 1, amended to read: "`UnitBinding` (frozen): instance path
(D13), validated parameter values, per port the ordered connections, each with its id, its `definition_sha256` and its
**carried index** (the index of each carried amount slot as the connection's `n` renders it, in the layout's carried
order, ADR 0062 D8; `()` for an energy or signal connection and where no layout exists, as in owned-id discovery), per
side the method set (ADR 0063 D5; default one method set), mode. `declare` may name rows by the carried index (D4's
index rendering); owned variable and parameter ids never read it." D3's declaration document is unchanged (the ids
land in `rows`). This joins the ADR 0065 acceptance card.

**Q5 (b). Splitter: `spl_n[<j>,<component>]` at every C.** Ruling 6's reason (D4's index rendering, one grammar at
every C) holds for the splitter as for `mole`; an id grammar that depends on C would make every reader of row ids
know C. This reverses the splitter clause of DECISION LINE07-F5-WO2-rows (its premise, one row per branch, fails at
C > 1); record the reversal the same way. No released byte moves (std/ not in v0.6.0).

**Q5 identity.** Step 1 below moves `compiler_sha256` (`units_v2/types.py`, `application` construction sites if
listed in `COMPILER_MODULES`) and FB-04's `model_version` (via the compiler source) only. Step 2 moves FB-04's
`structural_sha256` and `model_version` (declaration rows), the slice's G17 strings (`docs/F8_DECISIONS.md` FR2),
`registry_sha256` (std unit self-hashes) and served digests. F0 holds. No float moves.

## 5. Design

**5.1 `DelegatedFace(provider: ComposedProvider)`** (`methods/delegated_face.py`; imports `methods.*`, `thermo`,
`material.state` only, never `phase/`, so the verifier may use it). `components` = `describe().components`;
`fluid_model = "split"`; `phase_models` = the description's models in order (LIQUID, VAPOR); `supports` = `SUPPORTS.get(
method id, {})`. `evaluate(phase, T, P, n)`: per point k one `evaluate_phase(PropertyRequest(EvaluationState(n_k, T_k,
P_k), phase, items, ("T", "P", *n_<c> for every c)))` with items = `h`, then `s` and `v` if in `describe().properties`,
then `lnphi_<c>` for c in the model's support. R = 1. `present[0, k]` = status `ok`; a refusal leaves NaN fields and
stores its message in `refusals[(phase, k)]`. ln phi of components outside the support: NaN (never read: Q4.R8). Field
values and derivatives are the result's floats unchanged. `character`, and `v`, `rho`, `s` when not provided: NaN. If
the call is refused with a message beginning `derivative_singular:`, repeat it once with the n-derivatives of
zero-amount components omitted and fill those columns +0.0 (a zero amount is never an unknown). No
`composition_free_k`, `saturation_pressures` or `critical_constants`: D2's Wilson generators are skipped and recorded
(`WILSON_SKIPPED`); `near_pure` trials run. `delegated_face(method)` returns a face for a `ComposedProvider` with
C >= 2, fluid model `split` and phase models exactly {LIQUID, VAPOR}, else `None`.
**`DelegatedProvider`** wraps it with `face`, `keys = tuple(range(C))` (one model per family: ordinals never tie on
composition, Q4.R3), `describe()`, `describe_method()` (the composition's), and `evaluate_root(model, T, P, n, items,
root=0)` = one `evaluate_phase` with T, P, n derivatives, or its refusal message.

**5.2 The opening (D3, Q5.R5)** in `phase/flash.py`: `provider_opening(method, context)(z, t, p) -> list[Slot]` calls
the provider's TP flash at (z, t, p): VAPOR or LIQUID -> one slot holding z bitwise; TWO_PHASE -> slots (LIQUID,
liquid.n), (VAPOR, vapor.n), labels `label(family)`, root 0; any other status raises `FlashError(<its message>)` (this
state, as `_tp_label` at C = 1).

**5.3 `phase/` changes** (all inert without the hook or a narrower support, hence native bitwise):
- `flash_face(..., opening=None)`. With `opening`: `warm` must be `None`; TV, PBETA, TBETA are refused
  `construct_unavailable(flash_face:<form>:delegated, design-lane)`. `_tp` (cold) takes `slots = opening(z, t, p)`, one
  `solve_set(..., "TP", successive=0)` (the D1 fixed-set Newton; it polishes and applies tau_beta removal), then the
  test; no stage-wise loop: a witness adds no slot, and the report (with its witness) is returned for the contract to
  judge. `_bracketed` accepts an in-set solve whatever its test reports, and never calls `_closure_within_tau_beta`.
- `stability.tangent_plane`: a fluid model whose declared support (`_carries`) meets the point's support in exactly
  one component k takes the `pure_phase` scalar test for k exactly as a qualified `<FAMILY>(<k>)` does today.
  `_check_heads`: a family's first model with a several-component proper support is refused
  `construct_unavailable(confined_support:<family>:several, design-lane)` (chain_head's code).
- `trials.run_trials` and `evaluate_point`: a model with no present root at a trial iterate ends that trial as
  unanswered: tm = +inf, excluded from witnesses and minima, recorded `trial_unanswered(<model>, <trial>, <T>, <P>)`.
  `indicators`: an absent root while continuing W gives `indicator_untracked` (D5).
- An absent root at a `solve_set` iterate: if the line search already rejects a non-finite merit (check), keep it;
  else `_at` raises `FlashError("<model> refused at T, P: <message>")`.
- `flash()` :133: a `ComposedProvider` with support > 1 returns `delegated_flash(...)[0]` when `delegated_face` exists,
  else refuses `construct_unavailable(flash:multicomponent, design-lane)`. `delegated_flash` = `native_flash` on
  `DelegatedProvider` with `opening=provider_opening(...)`; `native_flash`'s parameter becomes a protocol with `face`,
  `keys`, `describe`, `describe_method`.

**5.4 `MaterialModel`** (`material/model.py`): `_flash` (:582) takes the delegated route for a `ComposedProvider` when
the inputs' support exceeds one, else today's route. One helper `_face_provider(point)` (the `NativeProvider`, or one
cached `DelegatedProvider` per composition) replaces the `isinstance(provider, NativeProvider)` tests that concern
opened points: :536, :629, :798, :919, and :955 (`_evaluate` dispatches on `point_id in self._faces`). The
declared-phase batch paths (:1014, :1049, :1213) and `entries_read` (:1162) are unchanged. `methods/delegated_face.py`
joins `COMPILER_MODULES` (`compile/structure_v2.py:84`).

**5.5 Verifier** (`verify/phase_check.py`, C > 1 branch only; the C = 1 branch unchanged): face =
`getattr(method, "face", None) or delegated_face(method)`; supports = `getattr(face, "supports", {})` (default full).
`amounts`: also max |n_{p,i}| over i outside p's support, tolerance exactly 0.0. `equilibrium`: pairs only within
supports; a component of p's support with z_i > 0 and n_{p,i} = 0.0 fails (value inf). Reference for `stability`: the
first active phase whose support holds the point's support (none: `unsupported`); each active phase is a trial on its
own model over its support; an absent root at a trial or a stated witness is unanswered, not a witness (Q5.R5).

**5.6 Admission:** `std.compressor`, `std.turbine` `requires` += `[["vocab:s:1"]]` in their manifests (std.json
regenerated by its generator, `--check`).

## 6. Work orders (each about 150k context, Opus unless marked; branch `wp/X08`, in order)

**F5-WO2a (rewritten; base 8ef29c1c)**, step 0 done. 1. `BoundConnection.carried: tuple[str, ...]` (required, no
default) in `units_v2/types.py`; fill it in `_topology` (`v2_compiled_run.py:380`) from `_carried(layout)` in that
order, each entry the slot's index as `VariableId` renders it inside the brackets; `()` at `units_v2/binding.py:316`;
the 9 test construction sites (`tests/f6/sheet_method.py:334`, `test_std_turbine.py:102`, `probe_routed_units.py:184`,
`probe_forms.py:259`, `probe_units.py:206-207`, `test_types_v2.py:63`, `test_no_read_multicomponent.py:140`).
Duplicate entries on one connection: `_topology` refuses that unit `construct_unavailable(carried_index:<connection>,
design-lane)`. No unit reads it yet. *Accept:* matrix table byte-identical; no row id moved; only `compiler_sha256` and
strings derived from it moved, registered. 2. (one commit, F-8 coupling) rows `mole[<c>]` for mixer, heater, valve and
`Machine` from the unit's material outlet port's first connection's `carried`; splitter `spl_n[<j>,<c>]` from its
inlet's; `contribute` builds one row per carried amount in that order; the length checks and `_topology`'s
`except ValueError` branch go; the routing check stays. 3. tests as the old brief's step 3. 4. identity as section 4
Q5. 5. matrix: cubic.pr-v1's seven VERIFIED, 33/55; C2's refusal now from `flash.py:134`. *Accept:* old C1-C4.

**F5-WO2b-1 Face.** `methods/delegated_face.py` (5.1), `tests/f5/test_delegated_face.py`. *Accept:* G1, G2, G3.
**F5-WO2b-2 Phase service.** `phase/{multiphase,stability,trials,indicators}.py` (5.3 bullets 1-4), driven directly
on `DelegatedFace` with a test opening. *Accept:* G4, G6.
**F5-WO2b-3 Route.** `phase/flash.py` (5.2, 5.3 last bullet), `material/model.py` (5.4), `compile/structure_v2.py`.
*Accept:* G5, G6; the 17 cases (wilson 11; pr-c1 feed, heater, mixer, sink, splitter, valve) run and logged.
**F5-WO2b-4 Verifier.** `verify/phase_check.py` (5.5). *Accept:* G7.
**F5-WO2b-5 Close-out** (Sonnet). 5.6; `coverage_matrix.py` write; `tests/f6/test_coverage_ci.py` FINDINGS; identity
registration; surface suites. *Accept:* G8, G9, F0.

**Part c (F5-WO2c) needs from part b** the delegated route of WO2b-3: the grid (z_light 1e-5..1e-8, P {5e5, 1e6,
1.5e6} Pa, T {240, 260} K) measured through `flash()` (24 points). Prediction, from Q2: VAPOR is active at every
z_light > 0 (the liquid's support is {NH3}, so each light's balance needs a vapour slot), beta_V close to
Sum z_light / (1 - y_NH3); no liquid state exists. Falsifier: any point whose signature lacks VAPOR. If it holds, the
card ofs-line07-prc1-liquid returns with options 2 and 3, adding: std.pump on pr-c1, run with `work_model: isentropic`
as the matrix runs it, is refused at registration `construct_unavailable(property:s:composed.pr-c1-v1, F4-WO4)` at any
liquid state, so option 3 makes only the flash and decanter VERIFIED-able.

## 7. Verification gates

- **G1** Face = delegate, bitwise: at 20 states (both methods; both phases; the provider splits of section 2 and the
  coverage states), every face value and derivative equals the `evaluate_phase` float (`==`).
- **G2** Derivatives: central differences of the delegate's values (T, P steps 1e-6 relative; n step 1e-7 n_tot)
  agree with d_t, d_p, d_n within 1e-6 relative + 1e-9 absolute; homogeneity |Sum_j n_j d_n[i, j]| <= 1e-12 max|d_n|
  n_tot. (Test-only FD; never on the exact path.)
- **G3** pr-c1 support pin: LIQUID at pure NH3, 240 K, 5e5 Pa: `lnphi_H2` refused `light_gas_in_liquid`, `lnphi_NH3`
  = -1.6100082029076006 bitwise; `SUPPORTS` equals {LIQUID: (NH3,)}; `delegated_face` is `None` for iapws95,
  coolprop-heos, cubic.pr-v1.
- **G4** Delegated TP via `flash_face(..., opening=...)`: pr-c1 240 K, 5e5 Pa, z_light 1e-5: signature (LIQUID,
  VAPOR), liquid lights exactly +0.0, |ln f_V,NH3 - ln f_L,NH3| <= 1e-10, beta_V within 1e-12 relative of
  5.0731639844824394e-05, stability pass, LIQUID's trial `pure_phase` tm >= 0. wilson 350 K, 1e5 Pa, z (0.3, 0.3, 0.4):
  beta_V within 1e-10 of 0.44646124851453095, residual <= 1e-10, pass (claim `local`), no witness.
- **G5** Implicit rows: dT/d(inputs) and dn_p/d(inputs) of a delegated PH point (wilson two_phase; pr-c1 two_phase)
  agree with central differences of re-flashed points within 1e-6 relative.
- **G6** Native and C = 1 bitwise: matrix numeric fields of every row VERIFIED before WO2b byte-identical; `tests/f5`,
  `tests/f6` X08 suites, E-F5 tests and `tests/test_f8_*` pass unchanged.
- **G7** Verifier, adversarial (each must fail its row): a pr-c1 liquid light set to 1e-30 (`amounts`); vapour NH3 x
  (1 + 1e-6) (`equilibrium`); a wilson VAPOR component zeroed at z > 0 (`equilibrium`); beta shifted 1e-6 at a PH point
  (`spec`). Unmutated, all six rows pass on the 17 cases.
- **G8** `coverage_matrix --check`: admitted 53, VERIFIED 50; misses exactly pr-c1 {pump, flash, decanter} (`liquid`,
  part c); pr-c1 compressor and turbine refused `capability_missing(..., vocab:s:1)`; table regeneration
  byte-identical on a second run.
- **G9** No NaN in any certificate, replay bundle or served document of the 17 cases (grep the JSON for `NaN`).
- **F0** `corpus_identity.py --check` PASS on the branch before merge and on `main` after.

## 8. Risks and open questions (each with a default)

- **R1 (fact)** A face-test witness at a pr-c1 coverage state (a VAPOR-model split the legacy flash ignores). Default:
  no slot is added (D3); the point fails stability honestly; STOP with tm and W to the design lane.
- **R2 (user preference)** De-admitting std.compressor and std.turbine on pr-c1 (55 -> 53 admitted). Default: do it
  (otherwise two permanent misses). Alternative: keep admitted and refused at registration. Goes on the ADR 0065 card.
- **R3 (fact)** `solve_set` on an absent root. Default: `FlashError` at `_at` unless the line search already backtracks.
- **R4 (fact)** +0.0 columns for wilson's singular ds/dn at a dormant component. Default as 5.1; WO2b-3 adds a test
  that a wilson PS point with one z_c = 0 flashes with finite implicit rows.
- **R5 (preference)** Exposing pr-c1's T_c, P_c, omega for D2's Wilson generators. Default: skip (D2 allows it).
- **R6 (fact)** std.decanter on wilson-ig-v2 (one liquid model) VERIFIED? Default: measure in WO2b-3; a miss STOPs.
- **R7 (preference)** Splitter ids at every C (Q5 (b)) versus C > 1 only. Default: every C.
- **R8 (fact)** Supports for a delegating method live in the face table, not in its description. Default: DECISION
  now; offer ADR 0064 D1 the sentence "(for a delegating method whose descriptor declares no support, its face states
  the delegate's phase rule: `composed.pr-c1-v1` LIQUID = {NH3}, R-143)" at the next card; not blocking.
- **R9 (fact)** Cost: the face loops delegate calls in Python. Default: log per-case wall time; accept up to 10x the
  cubic.pr-v1 case, else a per-point memo in the face (no numeric change).
