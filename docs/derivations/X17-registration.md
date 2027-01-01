# X17-registration: transport properties (viscosity, thermal conductivity, gas diffusivity)

Design lane, `specifier`, 2026-12-17. Branch `wp/X17` (base 624beb49). Brief `docs/briefs/LINE07-X17-spec.md`.
Reference values: `benchmarks/x17/reference.json` from `docs/derivations/scripts/x17_reference.py` (`--check`, 27
claims); oracle rows `benchmarks/x17/oracle-chemicals.json` from `docs/derivations/scripts/x17_oracle.py` (`--check`,
needs `chemicals==1.5.2`, never a runtime or CI dependency) at the inputs `benchmarks/x17/oracle-inputs.json`.
Assertion ids `X17.A<n>` (values), `X17.R<n>` (refusals), `X17.E<n>` (exposure and identity).

## 0. Authority and scope

This registration is the authority for X17 (ADR 0056 row "X17 transport properties"; roadmap "### 0.7"; card
`ofs-line07-scope` B): which transport quantities 0.7.0 serves, from which sources, with which semantics, records,
exposure, expectations, tolerances and work orders. It is written **before** any code. It is consistent with ADR 0063
(D1 "X17 adds transport items by an additive version", D3 source stack, D7), ADR 0062 D1 (kinds), ADR 0061 D4/D5
(entries, namespaced ids, `parameter_set`), ADR 0060 D1 (`property_source` is a kind, payload per ADR-F4), ADR 0068
and ADR 0019 Amendment 13 (stream table computed on read, stored nowhere), F4-WO2-5, and the LINE07 rules (fast lane,
pre-1.0 policy, the user on speed). Where they are silent it decides (section 1); the text the ADRs need is in section
11, Status: Proposed; nothing in an ADR file is changed here.

**Sources.** Lucas, Chem. Ing. Tech. 53 (1981) 959 (low-pressure gas viscosity with polar and quantum factors, as
Poling, Prausnitz and O'Connell, *The Properties of Gases and Liquids*, 5th ed. (2001), eqs. 9-4.14 to 9-4.19);
Chung, Lee and Starling, Ind. Eng. Chem. Fundam. 23 (1984) 8, and Chung, Ajlan, Lee and Starling, Ind. Eng. Chem.
Res. 27 (1988) 671 (dilute-gas conductivity, Poling eq. 10-3.14); Wilke, J. Chem. Phys. 18 (1950) 517 (Poling eq.
9-5.13/14); Wassiljewa (1904) with Mason and Saxena, Phys. Fluids 1 (1958) 361, ε = 1 (Poling eq. 10-6.1); the
first-order Chapman-Enskog binary diffusivity (Hirschfelder, Curtiss and Bird (1954) eq. 8.2-44; Poling eq.
11-3.1/11-3.2); Neufeld, Janzen and Aziz, J. Chem. Phys. 57 (1972) 1100 (Ω^(1,1)*); Tee, Gotoh and Stewart, Ind. Eng.
Chem. Fundam. 5 (1966) 356 (Lennard-Jones σ, ε from T_c, P_c, ω). CoolProp 8.0.0 (pure-fluid reference transport
correlations; water: IAPWS R12-08 and R15-11). Oracle: `chemicals` 1.5.2 (MIT), results only.

## 1. Decisions (items 1 to 4 and 6 of the brief), each with its argument

1. **Scope for 0.7.0: dynamic viscosity μ and thermal conductivity λ of gas and liquid phases, and binary
   (Maxwell-Stefan) diffusivities Đ_ij of a gas phase, from two `property_source`s.**
   - **S-CP `transport.coolprop-v1`**: μ, λ of a **one-component** phase (VAPOR, LIQUID or FLUID) at any (T, P)
     CoolProp's transport model covers, for a component whose record CAS matches a CoolProp fluid (all ten registry
     components do). Evaluated on CoolProp's own HEOS at (T, P) with the phase imposed (VAPOR → `iphase_gas`, LIQUID →
     `iphase_liquid`, FLUID → none), never at the thermo method's density (PR's liquid NH3 is 11.7 % dense-off, X09
     F4). Argument: reference-quality correlations (water: IAPWS) for the pure streams a 0.7 user has (steam, product
     NH3, N2, CO2), with no new data.
   - **S-KG `transport.kinetic-gas-v1`**: μ, λ, Đ_ij of a VAPOR or FLUID phase of any composition at low density:
     Lucas μ_i, Chung λ_i, Wilke μ, Wassiljewa-Mason-Saxena λ, Chapman-Enskog Đ_ij with Tee-Gotoh-Stewart LJ
     parameters (section 4). Domain: ρ_r ≡ P Σ y_i V_c,i /(R T) ≤ 0.05 and 0.3 ≤ T*_ij ≤ 100 for every pair. Argument:
     closed forms, per-state independent (batchable, 0.8's interface), every piece but Đ backed by an independent
     open-source oracle at 1e-12; the domain keeps the measured dense excess below 2.4 % (μ) and 6.4 % (λ) (C18, C19).
   - **Refused with a typed reason** (section 7): a multi-component phase at S-CP; a LIQUID or SOLID phase at S-KG; a
     state outside S-KG's domain (the NH3 loop at 15 MPa: ρ_r = 0.184); a missing parameter.
   - **To 0.8**: dense-gas and liquid mixtures (Chung 1988 dense or TRAPP; Teja-Rice, Li), liquid diffusivity
     (Wilke-Chang, infinite dilution), Fick matrices with the thermodynamic factor, a polar-gas conductivity method
     (S-KG's λ is 9-31 % off for H2O and NH3, section 6 (b)), derivatives of transport items, the batched interface,
     core record ids on component records (X11).
     *(Note, card `ofs-08-x11-rest` A, 2026-12-30: not in 0.8. The record ids are in 0.9 with X11, the rest has no line yet, roadmap "Later, no line yet"; "0.8" for them below reads so.)*
2. **Semantics.** (a) Three kinds (ADR 0062 D1, additive): `dynamic_viscosity` `Pa s` (−1,1,−1,0,0,0,0);
   `thermal_conductivity` `W/(m K)` (1,1,−3,−1,0,0,0); `diffusivity` `m2/s` (2,0,−1,0,0,0,0); and for the records
   `electric_dipole_moment` `C m` (1,0,1,0,0,1,0). (b) `vocab-v2` = `vocab-v1`'s eleven items unchanged plus `mu`
   (index none), `lambda` (none), `D_ms` (component_pair, i < j in component order), each `phase_specific`, not
   `reference_dependent`, the same kind on every basis, derivatives {T: 0, P: 0, n: 0} (tokens `vocab:<item>:0`).
   (c) **Add-on sources, not phase properties of a method**: ADR 0063 D3 already routes items to `property_source`
   descriptors and F4-WO2-5 refuses them today as `construct_unavailable(property_source:<id>, X17)`; X17 lifts that
   refusal for the two sources. (d) Routing is per **(item, phase family)**, D3's own words: a source descriptor
   declares `phases`; `assign` keys are `<item>` or `<item>@<FAMILY>`; the more specific key wins; two sources serving
   one (item, family) unassigned is `source_conflict(<item>@<FAMILY>, a, b)`. (e) **Output only, computed on read**:
   no residual, Jacobian, certificate or stored state reads a transport item; values are evaluated from the converged
   state when requested (as the stream table is, ADR 0068), so no job, replay or F0 identity moves. (f) A phase with
   no routed source yields the cell `property_not_provided(<item>, <FAMILY>)`, never a blank.
3. **Records.** New values ship as one `parameter_set` record `x17-transport-v1` (ADR 0061 D5; components matched by
   InChIKey; entries with one index) with namespaced ids `x17.critical_volume` (`molar_volume`), `x17.dipole_moment`
   (`electric_dipole_moment`), `x17.lucas_quantum_parameter` (`dimensionless`). No component record changes, so no
   record SHA, data lock or legacy digest moves. Provenance: V_c = 1/ρ_c of the CoolProp 8.0.0 reference EOS (the
   same EOSs the records' T_c, P_c cite), origin {measured}, derivation direct; dipole moments NSRDS-NBS 10 (Nelson,
   Lide and Maryott 1967), {measured}, direct, zeros by molecular symmetry {computed}; Q (H2 0.76) Lucas (1981),
   {estimated}. Core ids on component records and fetchers are X11's (0.8); X01 selectability lists the two sources.
4. **Exposure.** `Inspection.get_stream_table` gains the keyword `transport: bool = False` (all four transports; MCP
   `get_stream_table` input schema; CLI `streams --transport`); when true each stream phase gains an optional
   `transport` object `{mu, lambda, D_ms}` whose cells are `{value, unit, kind, source}` or `{refused: <code>, params}`.
   False: the document is byte-identical to today's. The served MCP tool list moves, with no tool added or removed and
   no tool description changed: `get_stream_table`'s input schema gains the optional boolean `transport`, and the
   quantity-kind enum in `list_models`' output schema gains decision 2a's four kinds and its description one sentence;
   registered by a `without_x17` chain link as X04 did (c_20, R-1101). No new tool, no stored field. (Corrected at
   X17-MM as ruling 5 corrected ADR 0019 Amendment 20; the text read "moves (one input schema)".)
5. **References and tolerances**: section 6. **6. ADR text**: section 11.

## 2. The registered states (values in the JSON)

| Group | States | Why |
| --- | --- | --- |
| G (S-KG pure) | 10 components × T ∈ {300, 600} K, P = 1e3 Pa (`pure`) | every component; NH3, H2O exercise the polar F_P (μ_r ≥ 0.075), H2 the quantum F_Q, Ar the monatomic λ limit; 1e3 Pa is dilute for the (b) comparison (H2O at 300 K is vapour below 3.5 kPa) |
| M (S-KG mixtures) | MX1 air (300 K, 101 325 Pa), MX2 natural gas (300 K, 1e5 Pa), MX3 flue gas with 15 % H2O (500 K, 101 325 Pa), MX4 NH3-loop gas at 1 MPa, 700 K (`mixtures`) | 4, 4, 4, 5 components; MX1 carries a 3e-4 minor component; MX4 the H2/heavy-component M ratio where a permuted index moves μ by 32 % |
| D (S-KG pairs) | the 6, 6, 6, 10 pairs of MX1-MX4 (`mixtures.*.D`) | T* from 1.10 to 13.95 (C6: inside Neufeld's range by 10 %); symmetric, ∝ 1/P |
| X (refused) | MX4 at 15 MPa (ρ_r = 0.18438, `refused_dense`); MX1 as a LIQUID phase; MX1 at S-CP | the domain and phase refusals |
| P (S-CP) | CP1 H2O liquid 298.15 K; CP2 H2O vapour 433.15 K, 1e5 Pa; CP3/CP4 NH3 liquid/vapour at the same 239.0 K, 101 325 Pa; CP5 N2 300 K, 10 MPa VAPOR; CP6 CO2 300 K, 10 MPa LIQUID; CP7 = CP5 as FLUID (`coolprop_states`) | CP3/CP4 differ ×32.09 in μ (branch); CP5/CP6 dense; CP7 the unimposed branch |

## 3. Record values (`components` in the JSON; 17 digits there)

| Component | V_c (m³/mol) | Z_c | μ (D) | Q |
| --- | --- | --- | --- | --- |
| H2 | 6.45082908e-5 | 0.30346 | 0 | 0.76 |
| N2, Ar, CH4, CO2, O2, C2H6 | 1/ρ_c (CoolProp) | JSON | 0 | — |
| H2O | 5.59480374e-5 | 0.22944 | 1.85 | — |
| C3H8 | 1.99999975e-4 | 0.27646 | 0.084 | — |
| NH3 | 7.30140205e-5 | 0.24605 | 1.47 | — |

1 D = 10⁻²¹/c C m exactly. T_c, P_c, ω, M and the c_p^ig polynomial are the existing m01 (NH3) and l01 (the other
nine) records.

## 4. The forms (constants as printed; the generator and every implementation use exactly these)

**L (Lucas μ_i, Pa s).** T_r = T/T_c; M in g/mol; P_c in bar; ξ = 0.176 (T_c/(M³ P_c⁴))^(1/6);
μ_r = 52.46 μ_D² P_c/T_c²; F_P = 1 if μ_r < 0.022; 1 + 30.55 (0.292 − Z_c)^1.72 if 0.022 ≤ μ_r < 0.075;
1 + 30.55 (0.292 − Z_c)^1.72 |0.96 + 0.1 (T_r − 0.7)| otherwise; Z_c = P_c V_c/(R T_c) (SI);
F_Q = 1.22 Q^0.15 {1 + 0.00385 [(T_r − 12)²]^(1/M) sign(T_r − 12)} with Q from the parameter set, else 1;
μ_i = 10⁻⁷ [0.807 T_r^0.618 − 0.357 e^(−0.449 T_r) + 0.340 e^(−4.058 T_r) + 0.018] F_P F_Q / ξ.
**C (Chung λ_i, W/(m K)).** C_v = c_p^ig(T) − R from the record's `cp_ig_poly4_theta`; α = C_v/R − 3/2;
β = 0.7862 − 0.7109 ω + 1.3168 ω²; Z = 2 + 10.5 T_r²; Ψ = 1 + α (0.215 + 0.28288 α − 1.061 β + 0.26665 Z)/(0.6366 +
β Z + 1.061 α β); λ_i = 3.75 Ψ R μ_i / M (M in kg/mol). No special β for H2.
**W (mixing).** φ_ij = [1 + (μ_i/μ_j)^½ (M_j/M_i)^¼]² / [8 (1 + M_i/M_j)]^½; d_i = Σ_j y_j φ_ij;
μ = Σ_i y_i μ_i/d_i; λ = Σ_i y_i λ_i/d_i. The second is Mason-Saxena with ε = 1 and the kinetic-theory translational
ratio λ_tr,i/λ_tr,j = (μ_i/μ_j)(M_j/M_i): then (λ_tr,i/λ_tr,j)^½ (M_i/M_j)^¼ = (μ_i/μ_j)^½ (M_j/M_i)^¼, Wilke's φ_ij.
**D (Chapman-Enskog Đ_ij, m²/s).** σ_i = (2.3551 − 0.0874 ω) (T_c/P_c,atm)^(1/3) Å; ε_i/k = (0.7915 + 0.1693 ω) T_c;
σ_ij = (σ_i + σ_j)/2; ε_ij = (ε_i ε_j)^½; T* = k T/ε_ij; Ω_D = 1.06036/T*^0.15610 + 0.19300/e^(0.47635 T*) +
1.03587/e^(1.52996 T*) + 1.76474/e^(3.89411 T*); m_ij = M_i M_j/((M_i + M_j) N_A);
Đ_ij = (3/16) [2π (k T)³/m_ij]^½ / (P π σ_ij² Ω_D), k and N_A exact SI. Poling's printed 0.00266 form agrees to
2e-3 (C8). In an ideal-gas mixture at first order Đ_ij is the binary D_ij, independent of composition.

## 5. Floors (measured)

Binary64 against the 50-digit forms: Lucas 4.0e-16 (C2), Chapman-Enskog Đ 6.8e-16 (C25); `chemicals` 1.5.2 (an
independent float64 implementation) against the 50-digit L, C, W, TGS and Ω^(1,1) forms: worst 3.83e-16 (C24).
CoolProp: two entry points (`AbstractState` with imposed phase; `PropsSI` with `P|liquid`/`P|gas`) agree bitwise at
CP1-CP7 (C20); CoolProp's water reproduces the IAPWS R12-08 and R15-11 check values to 3.3e-8 (C23, the rounding of
the printed nine digits).

## 6. Tolerances

| Quantity | Tolerance | Over the floor | Smallest error worth catching (measured, `sensitivities`, `sens_*`) |
| --- | --- | --- | --- |
| (a) S-KG μ_i, λ_i, μ, λ, Đ_ij vs JSON | 1e-10 relative | ×1.5e5 | a constant off in its last printed digit (≥ 1e-4); F_P dropped for NH3 12.8 %; F_Q dropped for H2 13.6 %; c_p for C_v 20.2 %; Ω^(2,2) for Ω^(1,1) 8.6 %; permuted M 2.1e-4 (MX2) to 0.32 (MX4); Herning-Zipperer for Mason-Saxena 7.1e-4 to 0.24 |
| (a) S-CP μ, λ vs JSON | 1e-9 relative | floor 0; covers a (T, ρ) re-entry | wrong branch ×32 (CP3/CP4); wrong fluid ≥ 10 %; μPa s for Pa s ×1e6 |
| Identities | bitwise where stated, else 1e-15 relative | φ_ii = 1 exactly in binary64 | any leak of a zero-fraction term |
| Codes | exact | n/a | any other code or a number beside a refusal |
| (b) S-KG pure vs CoolProp at 1e3 Pa | μ 8 %; λ nonpolar 10 %; λ polar (H2O, NH3) 35 % | measured worst 7.39 %, 8.25 %, 30.98 % (C26) | reported, **not gated**: a miss is `mismatch` |

(b) is validation of the method against reference correlations fitted to experiment; it does not judge an
implementation (that is (a)). The bands are the measured worst plus margin, not literature accuracy statements.

## 7. Refusal codes (new catalogue entries)

`transport_phase_unsupported(<source>, <FAMILY>)`; `transport_mixture_unsupported(<source>, <FAMILY>)`;
`transport_out_of_domain(<source>, <variable>, <value>, <bound>)` with variable `reduced_density` or `Tstar`;
`transport_component_unsupported(<source>, <component>)` (no CoolProp CAS match, or CoolProp has no transport model);
`record_parameter_missing(<source>, <component>, <id>)`: S-KG needs `x17.dipole_moment` for every component,
`x17.critical_volume` for every component (ρ_r), `x17.lucas_quantum_parameter` for a component whose formula is H2,
D2 or He, and `ideal_gas_cp` for λ only (μ and Đ are still served); `property_not_provided(<item>, <FAMILY>)`.
Refusal is per item and phase: a missing c_p^ig refuses λ, not μ.

## 8. Assertions

| Id | Assertion | Expectation | Tolerance | Miss → |
| --- | --- | --- | --- | --- |
| X17.A1 | G: S-KG μ, λ of each one-component VAPOR phase (20 states) | `pure.*` | 1e-10 rel | failure |
| X17.A2 | M: μ_i, λ_i, μ, λ at MX1-MX4 | `mixtures.*` | 1e-10 rel | failure |
| X17.A3 | D: every pair of MX1-MX4, Đ_ij = Đ_ji bitwise; Đ(2P) = Đ(P)/2 | `mixtures.*.D` | 1e-10 rel; bitwise; 1e-15 | failure |
| X17.A4 | Identities: MX1-MX4 with y = e_1 (others exactly 0) return μ_1, λ_1 bitwise; a zero-fraction extra component leaves μ, λ, Đ bitwise unchanged; N2 split 0.3/0.7 into two identical components equals pure N2 | G, M | bitwise; 1e-15 | failure |
| X17.A5 | Ar at 300 and 600 K: λ = 3.75 R μ/M (C_v/R = 1.5 to 1e-6, C16; holds at G to 1e-6, C27) | analytic | 1e-6 rel | failure |
| X17.A6 | P: S-CP μ, λ at CP1-CP7; CP3 ≠ CP4 by ×32.09 | `coolprop_states` | 1e-9 rel | failure |
| X17.R1 | MX4 at 15 MPa: `transport_out_of_domain(transport.kinetic-gas-v1, reduced_density, 0.18437870623, 0.05)` for μ, λ, Đ; no number | `refused_dense` | code exact, value 1e-10 | failure |
| X17.R2 | MX1 as LIQUID at S-KG: `transport_phase_unsupported`; MX1 at S-CP: `transport_mixture_unsupported` | codes | exact | failure |
| X17.R3 | Records: NH3 without `x17.dipole_moment`, H2 without Q, CH4 without `ideal_gas_cp` (λ refused, μ and Đ served) | codes | exact | failure |
| X17.R4 | Routing: both sources in `sources` without `assign` → `source_conflict(mu@VAPOR, …)`; with `{mu@VAPOR: kinetic, lambda@VAPOR: kinetic}` LIQUID routes to S-CP; a LIQUID phase with only S-KG listed → `property_not_provided(mu, LIQUID)` | codes | exact | failure |
| X17.R5 | The F4-WO2-5 refusal `construct_unavailable(property_source:<id>, X17)` still fires for an unregistered source id | code | exact | failure |
| X17.E1 | A registered job (X09-WO3's NH3 let-down if merged, else a two-phase water flash) with `transport=True`: each phase cell equals the core's evaluation at the stored state bitwise; kinds and units as section 1.2 | core | bitwise | failure |
| X17.E2 | `transport=False`: the stream-table document and every R4-G3 snapshot byte-identical to main's; the served MCP tool list moves only by the new input property, and `without_x17` restores it exactly | digests | exact | failure |
| X17.E3 | Thermodynamics unchanged: adding the sources to a method set leaves the converged state's numbers and the VERIFIED certificate bitwise equal; F0 `--check` passes; a moved working pin (registry snapshot, `vocab` space) is a registered re-pin with equal discrete results | F0 | exact | failure |
| X17.E4 | Negative control: an S-KG build with Herning-Zipperer for λ is graded failure of A2 at every mixture (C12) | outcome | exact | failure of the harness |
| X17.B1 | (b): G against `pure.*.coolprop_*` | CoolProp | section 6 (b) | **mismatch** |

## 9. Outcomes, budgets and unsupported paths

**refused** (a typed refusal before evaluation), **failed** (any A, R or E missed), **mismatch** (all pass, a B1 cell
outside its band), **verified** (all pass). An assertion whose WO is not merged is `not_yet_built(<WO>)`, never a pass.
Speed (reported, not gated, the user 2026-12-13): S-KG wall time per state for MX4 over 10⁴ states evaluated as one
NumPy batch, and S-CP per call, in the ledger `evidence/X17/<commit>/ledger.jsonl`.

## 10. Findings and open questions (each with a default)

- **F1** `thermo` and `chemicals` are not in main's venv; the oracle ran in a scratch venv (`pip install
  chemicals==1.5.2`) and its rows are committed. *Default:* as done; the main `--check` compares, never imports it.
- **F2** chemicals has no Chapman-Enskog diffusivity: Đ is backed by Ω^(1,1) and TGS (oracle) and by C5, C7, C8 (exact
  symmetry, 1/P, Poling's constant), not by an end-to-end oracle row.
- **F3** S-KG's λ is 23-31 % off for H2O and 9-15 % for NH3 (Chung has no polar term in λ). *Default:* reported
  limitation in the manifest; a polar method is 0.8.
- **F4** ADR 0063 D3 says (item, phase); F4-WO2-5 reads it per item. *Default:* section 1.2 (d), amendment text A2.
- **Q1** (*needs a fact*) Do the NSRDS-NBS 10 dipole values (NH3 1.47 D, H2O 1.85 D, C3H8 0.084 D) match the cited
  table to the digits given? They were transcribed without the table at hand. *Settled by* X17-WO1 reading the table
  (or CRC "Dipole moments in the gas phase"); a different value amends section 3 and the generator, not the tests.
- **Q2** (*needs a fact*) Validation of Đ against Marrero and Mason, J. Phys. Chem. Ref. Data 1 (1972) 3. *Default:*
  not registered; Đ's validation is not established in 0.7.
- **Q3** (*the user's preference*) ρ_r bound 0.05 (excess ≤ 2.4 % μ, 6.4 % λ) or 0.1 (5.2 %, 12.9 %)? *Default:* 0.05.
- **Q4** (*needs a fact*) Does `vocab:<item>:0` validate in `registry/tokens.py`, and does `VERSION` enter any pinned
  digest? *Settled by* WO1's premise test; a moved pin is registered (E3); a grammar refusal is a STOP.

## 11. Proposed ADR text (Status: Proposed, for one card)

- **A1, ADR 0062 D1 (additive):** add `dynamic_viscosity` `Pa s` (−1,1,−1,0,0,0,0), `thermal_conductivity` `W/(m K)`
  (1,1,−3,−1,0,0,0), `diffusivity` `m2/s` (2,0,−1,0,0,0,0), `electric_dipole_moment` `C m` (1,0,1,0,0,1,0).
- **A2, ADR 0063 D1/D3 (additive):** "`vocab-v2` adds `mu`, `lambda` (index none) and `D_ms` (component_pair, i < j),
  phase-specific, not reference-dependent, one kind on every basis, derivative order 0. A `property_source` descriptor
  is `{id, version, provides: [vocab tokens], phases: [families], requires: [record ids with their condition],
  options}`. Routing is per (item, family): `assign` keys `<item>` or `<item>@<FAMILY>`, the specific key first;
  conflict `source_conflict(<item>@<FAMILY>, a, b)`. Transport items are output-only: no residual, Jacobian,
  certificate or stored state reads them. `transport.coolprop-v1` and `transport.kinetic-gas-v1` are the first
  sources (X17-registration); every other source id keeps `construct_unavailable(property_source:<id>, X17)`."
- **A3, ADR 0068 (additive; ADR 0019 Amendment n, n assigned at the WO):** `get_stream_table(..., transport: bool =
  False)` and the phase `transport` object of section 1.4; computed on read, stored nowhere; F0 unchanged.

## 12. What this does not establish

Not the accuracy of any transport value against experiment (B1 compares to reference correlations, at 1e3 Pa only;
mixtures and Đ have no validation reference here); not dense gases, liquid mixtures or liquid diffusion; not the
quantum H2 correction beyond Lucas's Q; not Fick or thermodynamic-factor diffusion; not derivatives; not that CoolProp's
correlations hold outside their published ranges (S-CP serves what CoolProp returns there); not the speed of the
batched 0.8 interface.

## 13. Work orders (X17)

| # | WO | Files | Assertions | Acceptance number | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **X17-WO1** kinds, vocab-v2, parameter set, premise | `schemas/units.json`, `methods/vocabulary.py`, the `x17-transport-v1` parameter-set record (path beside the Wilson set), `tests/x17/conftest.py` (reads both JSONs) | Q1, Q4 premise; A1 inputs bind | tokens validate; record SHA of every m01/l01 component unchanged | Sonnet |
| 2 | **X17-WO2** S-KG | `methods/transport/kinetic_gas.py` (NumPy, batched over states), descriptor, `messages/catalogue/refusals.yaml`; `tests/x17/test_x17_kinetic.py` | A1-A5, R1-R3, E4, B1 | all pass; B1 reported | Opus, `reviewer` |
| 3 | **X17-WO3** S-CP and routing | `methods/transport/coolprop.py`, `methods/compose.py` (per-family routing, lift of the X17 refusal), descriptor; `tests/x17/test_x17_coolprop.py` | A6, R2, R4, R5 | all pass | Opus, `reviewer` (routing) |
| 4 | **X17-WO4** exposure | `application/stream_table_format.py`, `application/cli_streams.py`, `schemas/stream-table.schema.json`, `application/bindings/mcp.py`, `without_x17` chain link | E1-E3 | F0 PASS; served digest moved and registered | Opus |
| 5 | **X17 close-out** | `evidence/X17/<commit>/manifest.json`, support-envelope rows, `HARVEST_SIZE`, `docs/support-matrix.md`, decisions file | all | manifest `tested` | Sonnet |

Each acceptance includes the LINE07 surface suites and F0. WO1 first; WO2 and WO3 in parallel; WO4 after both; WO5 last.
The branch merges after the A1-A3 card is signed.

## 14. Register entries proposed

R-1100 (decision 1, scope and sources), R-1101 (decision 2, kinds, vocab-v2, per-family routing, output-only),
R-1102 (decision 3, records as a namespaced parameter set), R-1103 (decision 4, exposure), R-1104 (sections 5-6,
oracle and tolerances); text in `docs/decision-register.md`, status proposed.

## 15. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/x17_reference.py --check   # about 10 s; CoolProp 8.0.0, mpmath 1.3.0
    <venv with chemicals==1.5.2>/bin/python docs/derivations/scripts/x17_oracle.py --check
