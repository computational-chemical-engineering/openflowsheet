# W3-seider-vcm-registration: Seider's vinyl-chloride process against its Table 2.7 (W3.1a, LINE07 step 3)

Design lane, `specifier`, 2026-12-11. Branch `wp/W3` (base 158c1dc6). Reference values:
`benchmarks/w3/reference.json` from `docs/derivations/scripts/w3_vcm_reference.py` (`--check`). Assertion ids `VCM.A<n>`.

**Amended 2026-12-17 by W3-S1** (design lane, `specifier`; DECISIONs W3-S1-1 to W3-S1-7 in `docs/W3_DECISIONS.md`; ADR
0065 Amendment 9, Proposed): section 2's table (how the reactors and separators are specified), sections 2.1, 2.2,
VCM.A14, sections 10, 11 (F1, F2) and 14. No reference value, tolerance or other assertion changes; `reference.json` is
byte-identical (its generator gains one claim, A14's). Zero-flow evidence: `docs/derivations/scripts/w3_s1_zero_flow.py`
(`--check`, 9 claims) writing `benchmarks/w3/zero_flow_forms.json`.

## 0. Authority and scope

This registration is the authority for the W3 case: the flowsheet OpenFlowsheet runs, its inputs, the property method
and its data, the two expectations it is judged against, the start and budgets, and the four outcomes. It is written
**before** any run (Codex review item 2, LINE07_DECISIONS 2026-11-29 row 5). It is consistent with ADR 0063 (methods,
conventions), ADR 0064 (specs), ADR 0065 (units, D6 to D9, D16, D17) and the LINE07 slice D-S2 as they stand; where
they are silent or would need a change it says so in section 11 and amends nothing. It does not cover the row-5 panel
(one hard recycle, one phase-boundary case): that is W3.1b (section 13).

**Source.** Seider, Lewin, Seader, Widagdo, Gani, Ng, *Product and Process Design Principles*, 4th ed., Wiley 2017:
Example 2.2; Figure 2.16 (block flow, p. 42); Figure 2.17 (PFD, p. 42); **Table 2.7 (p. 43)**; the text of p. 43
("conversion in the direct chlorination reactor is assumed to be 100%, ... pyrolysis reactor ... 60%. ... both towers
are assumed to carry out perfect separations, with the overhead and bottoms temperatures computed based on dew- and
bubble-point temperatures"). Only page and table citations and the individual numbers the registration needs are in
the repository (the generator's `BOOK` block); no book text or page image is committed.

**The book states no property method for Table 2.7.** Chapter 2 says only "Stream tables are often completed using a
process simulator" (p. 43); chapter 7 lists model families without naming one for this table; Example 16.6 (ch. 16)
quotes, for stream 4, "a process simulation program" giving EDC at 90 C, 1.5 atm a vapour pressure of 1.212 atm and a
density of 1.14 g/cm3. Every book temperature and vapour fraction that is computed (not specified) is therefore a
comparison against an unknown model, and section 6 sets its tolerance on that basis.

## 1. Why these choices (the argument)

1. **The flowsheet is run as the book specifies it, nothing tuned to the table.** Inputs are the numbers the book
   states as design decisions (feeds, conversions, perfect splits, pressures, heater outlet temperatures); everything
   the book says was computed (dew/bubble points, valve, pump and mixer outlets, vapour fractions) is an output.
2. **One property method, already in the code: `cubic.pr-v1`** (F4-WO5), with k_ij = 0. It covers the whole box
   (6 to 500 C, 1.5 to 26 atm, VLE at the towers, valves and quench, ideal-gas-like vapour in the furnace), gives the
   liquid molar volume the pump needs (`wilson-ig-v2` has none, by design) and an enthalpy that depends on P (the book's
   valve outlet 10 is 0.5 K warmer than 9: liquid heating on throttling, which a P-independent liquid enthalpy cannot
   show). The only new piece is **data**: T_c, P_c, omega and c_p^ig for five components. `coolprop-heos-v1` is
   pure-fluid only and its vinyl-chloride and ethylene equations end at 430 K and 450 K, below the furnace.
3. **The data are derived, not estimated, from a source the repository already vets**: CoolProp 8.0.0 (MIT) and the
   reference equations of state it cites (S07 records, R-715). The generator re-derives them and refuses to emit if
   they stop rounding to the registered decimals.
4. **Two expectations, never mixed.** (a) Our independent 50-digit reference under the registered method is the
   correctness bar, at solver tolerances. (b) Table 2.7 is the published-flowsheet comparison, at empirical
   tolerances. A miss on (b) is a **mismatch**, never a failure of (a).
5. **The recycle closes by stoichiometry**, so the case is square without a purge and its converged flows are closed
   forms: a wrong conversion, an unclosed recycle or a permuted split each move a flow by tens to hundreds of mol/s.

## 2. The case as OpenFlowsheet runs it

Components, in Table 2.7's order: `C2H4` ethylene, `Cl2` chlorine, `EDC` 1,2-dichloroethane, `VC` vinyl chloride,
`HCl` hydrogen chloride. Conversions are exact: 1 atm = 101325 Pa, T/K = T/C + 273.15, 1 lbmol/h = 0.45359237e3/3600
mol/s, 1 lb/h = 0.45359237/3600 kg/s. Feed flow n_F = 1600 lbmol/h = 201.59660888888889 mol/s.

| PFD (Fig. 2.17) | OpenFlowsheet unit | Specification (book units) | Out |
| --- | --- | --- | --- |
| Feed 1, Feed 2 | `std.feed` ×2 | pure C2H4, pure Cl2; n_F each; 25 C; 1.5 atm | 1, 2 |
| R-100 + E-100 | **`std.conversion_reactor`** (new, X10 gaps) | C2H4 + Cl2 -> EDC (a referenced reaction set); key C2H4; X = 1; P_out 1.5 atm; T_out 90 C (a `{derived: T}` specification on 3) | 3 |
| junction 3 + 16 | `std.mixer` | inlets in the order **3, 16** (outlet P = first inlet's, 1.5 atm); adiabatic | 4 |
| P-100 | `std.pump` | `work_model: isentropic`; p_spec 26 atm; eta = 1 (section 12, Q1) | 5 |
| E-101 | `std.heater`, **T mode** (F6-W5b2b) | T_out 242 C; ΔP = 0 | 6 |
| F-100 | **`std.conversion_reactor`** | EDC -> VC + HCl (a referenced reaction set); key EDC; X = 0.6; P_out 26 atm; T_out 500 C (`{derived: T}` on 7) | 7 |
| V-100 + E-102 + P-101 | `std.heater`, T mode | T_out 170 C; ΔP = 0 (the quench as a cooler; its loop has no stream number) | 8 |
| E-103 | `std.heater`, T mode | T_out 6 C; ΔP = 0 | 9 |
| valve 9-10 | `std.valve` | p_spec 12 atm (isenthalpic) | 10 |
| T-100 + E-104, E-105, V-101, P-102 | **`std.component_separator`** (new, X10 gaps) | to top: HCl, C2H4, Cl2 (ξ = 1); to bottom: VC, EDC (ξ = 0); top at its dew point, bottom at its bubble point (`{derived: vapor_fraction}` 1 on 11, 0 on 12), both at 12 atm | 11, 12 |
| valve 12-13 | `std.valve` | p_spec 4.8 atm | 13 |
| T-101 + E-106, E-107, V-102, P-103 | **`std.component_separator`** | to top: VC, HCl, C2H4, Cl2; to bottom: EDC; dew/bubble at 4.8 atm (`vapor_fraction` 1 on 14, 0 on 15) | 14, 15 |
| P-104 + E-108 | `std.heater`, T mode | T_out 90 C; ΔP = 0 (Table 2.7 shows 4.8 atm on both sides of P-104: no pressure change, so no pump) | 16 |
| products 11, 14 | `std.sink` ×2 | none | |

**Recycle.** Stream 16 closes into the mixer. With X_R100 = 1 and X_F100 = 0.6 the EDC balance at the furnace inlet is
n_4 = ξ_1 + r, r = (1 - 0.6) n_4, so r = ξ_1 (1 - X)/X = 1066.667 lbmol/h, n_4 = 2666.667 lbmol/h: no purge, no free
recycle amount, the system is square (every unit row count equals its unknowns; the recycle adds no degree of freedom
because the furnace's conversion row fixes its outlet in terms of its inlet). Reactor and separator duties, heater
duties and the pump work are outputs.

### 2.1 `std.conversion_reactor` (new; std-seed style, F6-std-seed §4; amended by W3-S1)

Ports `inlet` (material, multiplicity `many`: R-100 takes streams 1 and 2), `outlet` (material), `duty` (energy,
inlet; the unit-owned `Q[duty]`). Manifest `reactions: {multiplicity: 1}` (ADR 0065 Amendment 9, 9-1). **The
reaction** is the revision's: the instance's `references` names one reaction set holding one reaction `{id,
stoichiometry: {<c>: [p, q]}, scope}` (ADR 0062 D11), and ν_c is the double nearest p/q (R-100: C2H4 −1, Cl2 −1, EDC +1;
F-100: EDC −1, VC +1, HCl +1; every other ν_c is 0 and absent). Parameters: `key` (a component parameter,
`values_from: reactants`, 9-2: a component with ν_key < 0), `conversion` X in [0, 1] (dimensionless), `p_spec` (Pa);
none structural except `key`, none manipulable. Owned: the extent ξ = `xi[<reaction id>]` (`molar_flow`) and Q. Inlet
sums run over the port's connections in the revision's `connections` order, from +0.0: n_I,c = Σ_k n_k,c and
ṁ_I ĥ_I = Σ_k ṁ_k ĥ_k. **Rows** (C + 3, C the carried amounts):
- `rx_extent`: (−ν_key)·ξ − X·n_I,key;
- `mole[<c>]`: n_O,c − n_I,c − ν_c·ξ (the last term absent where ν_c = 0), one per carried amount, in the binding's
  order;
- `rx_p`: P_O − p_spec;
- `rx_energy`: Q + ṁ_I ĥ_I − ṁ_O ĥ_O.

**The thermal mode is a specification** (sheet C3, as `std.heater`'s T mode; DECISION W3-S1-2). The case gives the
outlet T as `{derived: T, version: 1.0.0, stream: <outlet>}` (R-100: 363.15 K on 3; F-100: 773.15 K on 7), compiled to
the variable `<S>~x[T]`, the row `<S>#spec` and the X-form row `<S>#xform`: ṁ_O ĥ_O − Ḣ^TP(n_O, x[T], P_O). An
adiabatic or fixed-duty reactor specifies `{variable: <U>~Q[duty]}` instead. The unit has no state point and no owned
T. With the T specification the reactor's block is square with C + 5 rows and columns; with the duty, C + 4. Without
either it is one row short and refused before the compile (`specification_missing`, SL-17).

**Zero-flow form** (ADR 0065 D7, Amendment 7-1): `reactor_dormant`, trigger `{port: outlet}`, swap `[rx_energy]`,
labels `[{row: h_label, field: h, label: first_inlet}]`. With the T specification, C5 takes `<S>#xform` instead
(reported `not_applicable(zero_flow)`) and `rx_energy` stays, so Q = 0 at a dormant root. With the duty specified,
`rx_energy` leaves and must hold at closure: a dormant inlet with Q_spec ≠ 0 closes `zero_flow_conflict(rx_energy)`.

**Column argument** (generator `docs/derivations/scripts/w3_s1_zero_flow.py`, claims R1 to R5, table
`benchmarks/w3/zero_flow_forms.json`). The block is the reactor's rows and its outlet specification's rows against the
columns they determine: ξ, n_O (C), P_O, x[T], ĥ_O, Q. Inlet variables are their producers' columns, so no inlet pattern
changes an entry of the block, and the 2^(k+1) dormancy patterns reduce to the outlet's two. In the order (ξ, n_O,
P_O, x[T], ĥ_O, Q) against (rx_extent, mole, rx_p, `<S>#spec`, `<S>#xform`, rx_energy) no row has an entry right of
its diagonal: the block is lower triangular with diagonal (−ν_key, 1, ..., 1, 1, 1, ṁ_O, 1) and determinant −ν_key·ṁ_O,
non-zero where the outlet flows. At a dormant outlet ṁ_O = 0 empties ĥ_O's column (its entries in `<S>#xform` and
`rx_energy`); the label row replaces `<S>#xform` with the entry 1 on ĥ_O, Q keeps `rx_energy`'s entry 1, and the
determinant is −ν_key. In duty mode the tail (ĥ_O, Q) against (rx_energy, the duty row) is [[−ṁ_O, 1], [0, 1]] where
the outlet flows; at a dormant outlet the label replaces `rx_energy` and the duty row keeps Q (determinant ±ν_key).
**Before W3-S1** this section listed `rx_t`: T_O − t_spec on an outlet PT point. On `h_mass` T_O is then an owned
variable and the section had C + 4 rows against C + 5 columns (claim R3). With the missing link row ṁ_O ĥ_O − Ḣ^TP and
`rx_energy` swapped, as the text said, Q's column is structurally empty at every dormant outlet (claim R4: W3-WO2-S3).
Swapping the link row instead is regular (R5); it is rejected only as the larger of two regular forms (DECISION
W3-S1-2).

**Dormancy at a root.** The outlet is dormant iff every inlet is: with every inlet dormant, `rx_extent` gives ξ = 0
and the mole rows n_O = 0; with one flowing, ξ ≥ 0, and either ξ > 0 and a product (one exists:
`references_invalid(<instance>, one_sided)` otherwise) has n_O,c ≥ ν_c ξ > 0, or ξ = 0 and n_O = n_I ≠ 0.
**Reactivation** (D8): `unit_code`, as `std.heater`'s: with the X-form specification Ḣ^TP(n_O, T_spec, P_O)/ṁ_O, else
(ṁ_I ĥ_I + Q)/ṁ_O; `t_seed {specification}`. **Seeds** (§8): ξ from `rx_extent`, n_O from the mole rows in their float
order, P_O = p_spec, ĥ_O by the reactivation rule, Q from `rx_energy`.
**Admissibility** (the certificate's check (7), Amendment 9-5): n_O,c ≥ 0 for every c, as
`bounds_and_domain.<unit>.outlet_amounts` at K04's flow tolerance. X = 1 with a stoichiometric co-reactant gives exact
zeros at the registered doubles (R-100's C2H4 and Cl2: n_F − 1·n_F = 0.0). **Material balance** (check (3), 9-5):
Σ_out n_c − Σ_in n_c − ν_c ξ, ν read by the verifier from the revision.
**Energy basis** (VCM.A14, finding F2): `rx_energy` is a total-enthalpy balance on the run's convention, and its Q is a
reaction heat only where every component with ν_c ≠ 0 carries a formation datum (9-6). Otherwise the run's evidence
(`run-evidence.json` `notices`, ADR 0067 D6) carries `reaction_heat_datum(<instance>, <c>)` for each such c; the
certificate is unchanged. "Basis-independent" (ADR 0056 :89): the rows are written in amounts only; a mass-basis key or
conversion is out of scope here.

### 2.2 `std.component_separator` (new; amended by W3-S1)

Ports `inlet` (material, multiplicity 1), `top`, `bottom` (material outlets), `duty` (energy, inlet; `Q[duty]`).
Parameters: `split_top` ξ_c in [0, 1], a carried-indexed parameter (Amendment 9-3) with a member for **every** carried
component (no default: a missing ξ_c is refused `parameter_missing(<instance>, split_top[<c>])`), `p_top`, `p_bottom`
(Pa); none structural, none manipulable. **Rows** (2C + 3):
- `sep_top[<c>]`: n_T,c − ξ_c n_I,c; `sep_bot[<c>]`: n_B,c − (1 − ξ_c) n_I,c (1 − ξ_c is arithmetic on the one double,
  exact at ξ_c in {0, 1});
- `sep_p_top`: P_T − p_top; `sep_p_bot`: P_B − p_bottom;
- `sep_energy`: Q + ṁ_I ĥ_I − ṁ_T ĥ_T − ṁ_B ĥ_B (Q is the net of condenser and reboiler; the split between them is not
  modelled and not asserted).

**Outlet states are specifications** (sheet C3; DECISION W3-S1-2): each outlet's state is `{derived: vapor_fraction}`
(dew 1, bubble 0) or `{derived: T}` on its connection; the X-form row of `vapor_fraction` reads a βP point (PBETA,
ADR 0064; built into the material layer by W3-WO3a, closing finding F6-W5b2b-F1). Seider: 1 on 11 and 14, 0 on 12 and
15. Square configurations: both outlets specified with Q free (2C + 7 rows and columns), or Q specified with one outlet
specified (2C + 6). With Q alone, one outlet alone, or nothing, the block is one, one or two rows short (claim S2) and
the run is refused before the compile (`specification_missing`).

**Zero-flow forms**: `top_dormant`, trigger `{port: top}`, swap `[sep_energy]`, labels `[{row: h_label_top, field: h,
label: first_inlet}]`; `bottom_dormant` likewise on `bottom`. Under C5 a dormant outlet's specification row leaves if
it has one, else `sep_energy`; in every square configuration at most one form leaves `sep_energy` (claim S3). A dormant
outlet's specification point is not evaluated (C4).
**Column argument** (claims S1 to S4): columns (n_T, n_B, P_T, P_B, x_top, x_bottom, ĥ_T, ĥ_B, Q) against (sep_top,
sep_bot, the pressure rows, the two `#spec` rows, the two `#xform` rows, `sep_energy`) form a lower-triangular block
with diagonal (1, ..., 1, ṁ_T, ṁ_B, 1); a dormant outlet's ṁ is replaced by its label row's 1. In the duty-plus-one
configurations the unspecified outlet's ĥ is matched to `sep_energy` (entry −ṁ) and Q to the duty row, and at its
dormancy the label replaces `sep_energy`. **Before W3-S1** the outlets' PBETA points had no row on ĥ_T or ĥ_B: 2C + 3
rows against 2C + 5 columns (claim S4).
A βP point on a single component (streams 11, 14, 15) is that component's saturation temperature (X09-WO2's route at
C_active = 1; W3 finding F5). **Reactivation** `unit_code` per outlet: with its X-form specification Ḣ^XP(n, X_spec,
P)/ṁ; the outlet without one (duty mode) from `sep_energy`: (Q + ṁ_I ĥ_I − ṁ_other ĥ_other)/ṁ; `t_seed
{specification}`.

## 3. Property method and data

Method `cubic.pr-v1` as written (`methods/cubic_pr.py` docstring): R = 8.31446261815324, Ω_a = 0.45724,
Ω_b = 0.07780, κ(ω) of 1976, van der Waals one-fluid, **k_ij = 0 for every pair** (no vetted PR k_ij exists in the
repository for these pairs; section 12, Q2), ideal-gas c_p^ig/R = Σ_k b_k (T/1000 K)^k, datum h = s = 0 per pure ideal
gas at (298.15 K, 1e5 Pa), **no formation data** (X08 F2's default; finding F2 for the reactors).

| c | M kg/mol | T_c K | P_c Pa | ω | b_0 … b_4 | fit max rel. residual, 240-800 K |
| --- | --- | --- | --- | --- | --- | --- |
| C2H4 | 0.02805376 | 282.350 | 5041700 | 0.0866 | 3.781088, −7.703250, 63.428583, −85.130455, 37.758185 | 4.27e-3 |
| Cl2 | 0.070906 | 416.865 | 7642400 | 0.0700 | 2.667442, 8.501385, −16.892690, 16.150081, −6.003375 | 2.64e-4 |
| EDC | 0.098959 | 561.580 | 5226100 | 0.2686 | 13.187508, −42.705040, 151.872170, −174.407706, 69.608137 | 7.05e-4 |
| VC | 0.06249822 | 425.000 | 5600300 | 0.1601 | 1.463623, 17.875243, 0.894533, −19.211839, 11.611304 | 1.74e-3 |
| HCl | 0.0364609 | 324.680 | 8313500 | 0.1293 | 3.435371, 0.759163, −3.022544, 4.827475, −2.227201 | 6.93e-5 |

**Sources and rights.** M: the S07 records (`benchmarks/s07/components.yaml`, CoolProp 8.0.0). T_c, P_c: the critical
point of each fluid's reference EOS in CoolProp 8.0.0 (MIT; cite CoolProp and the EOS, R-715), rounded to 0.001 K and
100 Pa. ω: **by its definition**, −log10(P_sat(0.7 T_c)/P_c) − 1 on that EOS, rounded to 4 decimals (CoolProp's own
`acentric` entries are rounded placeholders for VC, 0.16, and C2H4, 0.0866; they are recorded beside, not used).
b_k: linear least squares of the EOS's ideal-gas part (its `IdealGasHelmholtzLogTau` and `PlanckEinstein` terms,
c_p^0/R = 1 + a + Σ n_k (t_k τ)² e^{t_k τ}/(e^{t_k τ} − 1)², τ = T_r/T) at T = 240, 250, ..., 800 K, rounded to 6
decimals. Every value is **derived** (record flag `derived`, provenance naming the formula), **none estimated**: the X11
"estimated" flag does not apply. The records file is `benchmarks/w3/components.yaml` (X08-WO1's format, WO1 below).

**Where each piece belongs** (roadmap "### 0.7"): the records, X11 rest (the data path, flagged `derived`); the
method selectable from a revision, X01 selectability; PR's liquid regime at the towers and pump (no volume
translation; liquid densities about 10 % off, which moves T5 and T10 but not the (a) bar), X09; the conversion reactor,
the component separator and the heater T mode, X10 gaps (F6-W5b2b for the T mode).

## 4. The reference values (50 digits; the JSON key `streams`)

The generator solves every computed state with mpmath at 50 digits (pure saturation and binary bubble/dew points by
successive substitution inside a secant on T, seeded by Wilson K-values; isenthalpic flash by Rachford-Rice inside a
secant on T; single-phase T from h or s by secant), claims each residual below 1e-40, and claims that no multicomponent
saturation point is the trivial solution w = z. Selected values (T to 11 digits; the JSON has 17):

| Stream | T_C reference | book | book − ref, K | β ref | book vf |
| --- | --- | --- | --- | --- | --- |
| 4 mixer | 90.044032408 | 90 | −0.044 | 0 | 0.0 |
| 5 pump | 90.852778371 | 91.3 | +0.447 | 0 | 0.0 |
| 10 valve | 6.4517527028 | 6.5 | +0.048 | 0 | 0.0 |
| 11 HCl dew | −26.436937740 | −26.4 | +0.037 | 1 | 1.0 |
| 12 bubble | 93.572426975 | 94.6 | +1.028 | 0 | 0.0 |
| 13 PH flash | 57.623263197 | 57.7 | +0.077 | 0.21054089403 | 0.23 |
| 14 VC dew | 32.235215281 | 32.2 | −0.035 | 1 | 1.0 |
| 15 EDC bubble | 143.24543335 | 145.6 | +2.355 | 0 | 0.0 |

**Phase margins** (why each single-phase stream is single-phase under the method; JSON `margins`): stream 3 and 4 are
7.20 and 7.15 K below EDC's bubble point at 1.5 atm (370.346 K); 16 is 53.2 K subcooled; 6 is 4.60 K above EDC's dew
point at 26 atm (510.551 K); 7 and 8 are 344.3 and 14.31 K above the dew point of their mixture at 26 atm
(428.839 K); 9's bubble pressure at 6 C is 10.68 atm (P = 26); **10's bubble pressure at its liquid outlet T is
10.80 atm against P = 12 atm** (the book's HCl-column feed sits 1.2 atm from flashing: the closest phase boundary in
the case, and the reason stream 10 is in W3.1b's reuse list); feed 2 is 50.4 K above Cl2's saturation, feed 1 above
C2H4's T_c. Duties (W, JSON `duties_W`): E-101 1.4167154e7, V-100 −1.3101133e7, E-103 −1.5745322e7, T-100 net
5.5817434e6, T-101 net 3.6971452e6, E-108 −9.8868873e5, P-100 work 7.2740270e4.

## 5. Matching rules

Per quantity class, for each of the 16 streams (16 × {T, P, vf, molar total, mass, five component flows} = 160 cells;
every cell is under an assertion in section 7; none is excluded):

| Class | (a) independent reference | (b) Table 2.7 |
| --- | --- | --- |
| Component molar flows | closed forms by stoichiometry and perfect splits (exact zeros included) | book integers in lbmol/h, rounded to the unit |
| Molar total | Σ_c n_c | book integer, rounded |
| Mass flow | Σ_c n_c M_c, registered M | book value printed to 100 lb/h (4 significant figures, truncation or rounding not stated) |
| P | the specification (mixer: first inlet's) | as printed (inputs taken from the book: the comparison checks the unit conversion) |
| T, specified (1, 2, 3, 6, 7, 8, 9, 16) | the specification | as printed |
| T, computed (4, 5, 10 to 15) | 50-digit PR solve (section 4) | as printed, against an unknown model |
| Vapour fraction | β of the reference (0 or 1 exact for 15 streams; 0.2105 at 13) | as printed, to 1 or 2 decimals |

The book's vapour fraction is read as the molar vapour fraction β (its table's other flows are molar).

## 6. Tolerances, floors and margins

**Measured evaluation floor** (`floors_rel_T`: the defining residual evaluated in doubles at the 50-digit solution,
divided by its T-derivative): max 3.1e-16 relative over T4, T5, T10, T11, T12, T14, T15; T13 is not measured (its two
ingredients, an enthalpy balance and a bubble-type equality, are the T10 and T12 classes). **The binding floor is the
solve's**, as in X08 section 5: a fugacity target 1e-10 maps to |δT/T| ≲ 1e-10/(L/RT) ≈ 1e-11 at the saturation
points (L/RT between 7 and 11 here); an energy row at τ_E maps to δT = τ_E/(ṁ c_p), with ṁ c_p of order 4e4 W/K or more at every energy-defined
stream (estimate: 336 mol/s of liquid EDC at about 130 J/(mol K)); L/RT between 7 and 11 is an estimate.

| Quantity | Tolerance | Over the solve floor | Smallest error worth catching (measured or estimated) |
| --- | --- | --- | --- |
| Component flows (a) | \|n − n_ref\| ≤ 1e-9 · n_F = 2.016e-7 mol/s, every entry (zeros included) | ≥ ×100 (linear rows; exact zeros) | X_F100 = 0.5 (the negative control): recycle 201.6 instead of 134.4 mol/s; recycle opened: 134 mol/s; VC sent overhead in T-100: 202 mol/s |
| Molar total, mass (a) | 1e-9 relative | as above | M of EDC wrong by 1 %: 1 % on streams 3 to 10, 12, 13, 15, 16 (a VC/HCl swap of M is invisible where their flows are equal, so it is not the example) |
| P (a) | 1e-9 relative | exact rows | mixer inlets swapped: P4 = 4.8 atm, ×3.2 |
| T (a) | 1e-8 relative (E-F5-10's value; 2.5e-6 to 7.7e-6 K) | ×1000 over 1e-11 | ∂h/∂P dropped at the mixer: T4 − 90 C = 0.044 K; ω of EDC in the 4th decimal: ≈ 0.01 K (estimate) |
| β (a), stream 13 | 1e-8 absolute | ×100 | h of stream 12 on the wrong phase root: β changes by order 1 |
| β (a), the others | exact 0 or 1 and the single-phase label | n/a | stream 10 flashed (bubble margin lost): β > 0 |
| Duties, pump work (a) | 1e-8 relative + τ_E | ≥ ×100 | E-108 on stream 4's flow instead of 16's: ×2.5 |
| T (b), computed | 3.0 K | n/a | T-101 at 12 atm instead of 4.8: VC's dew point moves 36 K (CoolProp, measured in this pass); VC/EDC split permuted: tens of K |
| vf (b) | phase identity for book 0.0/1.0; 0.05 absolute at stream 13 | n/a | stream 13 not flashed (β = 0): 0.23 |
| Molar total, components (b) | 0.5 lbmol/h | book rounding: 0.333 at 2667, 1067, 4267 | any flow error above |
| Mass (b) | 100 lb/h (one unit of the last printed digit) | max measured 90.9 lb/h (streams 7 to 10) | M of EDC wrong by 1 %: 2600 lb/h |

**Why 3.0 K for (b) temperatures.** The book's model is unstated (section 0). Against an accurate, independent
reference (CoolProp 8.0.0's EOS saturation temperatures; JSON `data_derivation.book_vs_reference_eos`) the book differs by
−0.120 K (HCl, 12 atm), +0.045 K (VC, 4.8 atm) and **+2.375 K (EDC, 4.8 atm)**; the band is that spread plus
0.6 K (the generator claims spread + 0.5 ≤ 3.0 and spread > 2). It is not set from
PR: PR's predicted differences (section 4, max 2.355 K at stream 15) happen to fall inside it, which is recorded, not
used. 3 K is far below the case-level errors (b) exists to catch (above). The 0.05 at stream 13 is the book's printed
resolution (0.01) widened by the sensitivity of β to a 3 K shift of T12 (dβ/dT12 ≈ 0.01/K, estimate from the
reference's β and the latent heats).

## 7. Assertions

Each carries its id, the expectation, the tolerance (section 6), what it serves, and the outcome a miss produces.

| Id | Assertion | Expectation | Tolerance | Serves | Miss → |
| --- | --- | --- | --- | --- | --- |
| VCM.A1 | Every component molar flow of streams 1-16 (80 cells; 54 exact zeros and 26 non-zero, a generator claim) | `streams[i].n_mol_s` | 2.016e-7 mol/s | stoichiometry, X, ξ, recycle closure | failure |
| VCM.A2 | Recycle closed: n_EDC(15) = n_EDC(16) = n_EDC(7) = 134.39773925925926 mol/s; the tear residual (if a tear is used) below the solve tolerance | closed form | 2.016e-7 mol/s | one EO solve closes the loop (Q7) | failure |
| VCM.A3 | Molar total and mass flow of each stream (32 cells) | `n_tot_mol_s`, `mass_kg_s` | 1e-9 rel. | M records, sums | failure |
| VCM.A4 | P of each stream (16 cells), stream 4 = 1.5 atm | `P_Pa` | 1e-9 rel. | p_spec rows, mixer first-inlet rule | failure |
| VCM.A5 | T of the 8 specified streams | `T_K` | 1e-8 rel. | T-mode rows | failure |
| VCM.A6 | T11, T14, T15 (pure dew/bubble points) | `T_K` | 1e-8 rel. | PBETA on one component; PR | failure |
| VCM.A7 | T12 (VC/EDC bubble point at 12 atm) | 366.72242697504479 K | 1e-8 rel. | PBETA, mixture | failure |
| VCM.A8 | Stream 13: T, β, x_VC = 0.50673763545778176, y_VC = 0.94970319314581907 | `streams[13]`, `stream13` | T 1e-8 rel.; β, x, y 1e-8 abs. | valve PH flash, two-phase | failure |
| VCM.A9 | T4 = 363.19403240823154 K, T10 = 279.60175270277203 K (both differ from their inlet T: 0.044 K, 0.452 K) | `T_K` | 1e-8 rel. | P-dependent liquid h in mixer and valve | failure |
| VCM.A10 | T5 = 364.00277837068925 K; P-100 work 72740.270450258865 W | `T_K`, `duties_W` | 1e-8 rel. | isentropic pump on PR | failure |
| VCM.A11 | β of the 15 single-phase streams exact (0 or 1) with a single-phase label; streams 8 and 10 single-phase although within 14.3 K and 1.2 atm of a boundary | `beta`, `margins` | exact | phase logic near the boundary | failure |
| VCM.A12 | Duties of E-101, V-100, E-103, E-108, T-100, T-101 | `duties_W` | 1e-8 rel. + τ_E | energy rows, separator Q | failure |
| VCM.A13 | Table 2.7, every cell: T (computed 3.0 K; specified exact), P, vf, molar totals, component flows, mass (160 cells) | `book` | section 6 (b) | the published-flowsheet comparison | **mismatch** |
| VCM.A14 | (W3-S1) `run-evidence.json` `notices` holds exactly six `reaction_heat_datum` notices, (R-100, C2H4), (R-100, Cl2), (R-100, EDC), (F-100, EDC), (F-100, HCl), (F-100, VC) (instance ids as the case names them), and no other; the certificate carries none (ADR 0067 D6); no assertion compares an R-100 or F-100 duty (`duties_W` holds neither: a generator claim) | the notices; the claim | exact | no silent reaction heat on datum 0 | failure |
| VCM.A15 | `benchmarks/w3/components.yaml` equals `reference.json` `inputs` (float equality); its `derived` flags present | `inputs` | exact | records = registration | failure |
| VCM.A16 | The run starts from section 8's start and converges inside its budget; the ledger records iterations and wall time | section 8 | budget | Codex item 2 | failure |
| VCM.A17 | Negative control: the same change set with F-100's X = 0.5 is graded **failure** (A1 listed), never verified or mismatch | outcome | exact | the harness can say no | failure of the harness |
| VCM.A18 | Public route, v2 bundle written, replayed from the wheel (`scripts/slice_e2e.py --case w3-seider-vcm`, S-1 and S-5) bit-identical | replay | bitwise | replay identity | failure |

`predicted_b` in the JSON records the (b) outcome the registered method implies: all 16 streams within tolerance
(largest: T15 2.355 K, T12 1.028 K, vf13 0.0195, mass 90.9 lb/h). The generator refuses to emit if more than three
streams are predicted outside, if two computed temperatures coincide within 1e-3 K, if a measured floor exceeds
1e-10, or if the registered component flows are not 54 exact zeros and 26 non-zero entries.

## 8. Start, budgets and the four outcomes (fixed before the run)

**Start.** Tear at stream 16 (the mixer's second inlet). Seed: pure EDC at n = n_F = 201.59660888888889 mol/s (50 %
above the converged 134.398), 363.15 K, 4.8 atm, liquid. Every other unit is seeded in topological order from the
feeds and the tear by its own `initialize` (F6-WO5's per-unit seeds; the cycle initializer is WO4 below). The book's
values are never a seed. **Budget:** the registered v2 solve policy's iteration cap and phase-attempt limits unchanged
(no case override), and 300 s wall time for the solve on the workstation (import and bundle write excluded).

**Outcomes** (one per run, in the ledger):
- **refused**: a typed refusal (`unsupported`, `construct_unavailable`, `out_of_domain`, `missing_parameter`) before or
  during the solve; no comparison is made; the reason code is recorded. Not a pass, not a failure of (a).
- **failed**: no convergence within the budget, a stream point that cannot be evaluated, or any (a) assertion
  (A1 to A12, A14 to A16, A18) missed.
- **mismatch**: every (a) assertion passes and at least one VCM.A13 cell is outside its tolerance; the cells are listed.
- **verified**: every (a) assertion and every VCM.A13 cell passes, and A18's replay is bit-identical.

## 9. The route and the ledger row

Public route (change set -> revision -> v2-compiled run), v2 bundle, replay from the built wheel by
`scripts/slice_e2e.py --case w3-seider-vcm` (as `--case x08-decanter`). One ledger row per run, JSON lines in
`evidence/W3/<commit>/ledger.jsonl`:
`{"case": "w3-seider-vcm", "commit": <sha>, "outcome": "verified|mismatch|failed|refused", "reason": <code or null>,
"iterations": <int>, "wall_s": <float>, "a_failed": [<VCM.An>...], "b_mismatch": [{"stream": i, "quantity": q,
"book": v, "ours": v, "tol": t}...], "notices": [...], "bundle_sha256": <hex>, "replay": "identical|differs"}`.

## 10. What an implementation reports when it cannot run an assertion

A unit or construct not yet built is `refused` with its WO named (`construct_unavailable(<construct>, <WO>)`), and the
assertions that depend on it are listed `not_yet_built(<WO>)` in the test module docstring, never as passes. A refused
PBETA point (e.g., a delegated face, ADR 0064 :89) makes the run `refused`, not `failed`. A reacting instance whose
reaction cannot be bound is `refused` `references_invalid(<instance>, <reason>)` (ADR 0065 Amendment 9-1); a reactor or
separator without its outlet specifications is `refused` `specification_missing`. `cubic.pr-v1` refusing a
state as `out_of_domain` is `refused` with the state named. No path reports `verified` with an assertion skipped.

## 11. Findings (each with a default; no ADR is amended here)

- **F1** ADR 0065 D16's seed has no conversion reactor and no component separator, and `std.heater` has no T mode
  (F6-W5b2b, not built). *Default:* sections 2.1 and 2.2 are the equations; X10 gaps builds them (WO2, WO3).
  *W3-S1:* the heater's T mode is built (F6-W5b2b; on the route by W3-WO13); its quality mode and the separators'
  dew and bubble states need the βP point (W3-WO3a); the two units join the seed by ADR 0065 Amendment 9-7.
- **F2** ADR 0063 D4 refuses reaction uses of `s` without an entropy datum (`component_not_reaction_consistent`) but is
  silent on reaction uses of `h` on Q2.R4's datum 0: a conversion reactor would report a reaction heat that is an
  artefact of the per-component datum. *Default:* the reactor's duty carries `reaction_heat_datum(<c>)` and is never in
  a verified set (VCM.A14) until formation data are registered (Q3). *Ruled (W3-S1, ADR 0065 Amendment 9-6):* the
  notice is an evidence notice in `run-evidence.json`; "never in a verified set" reads "compared by no assertion",
  because ADR 0067 D6 keeps notices out of the certificate and no data origin may change a verification verdict
  (Q9.A4). The certificate verifies that the duty satisfies its energy row on the convention, which is true.
- **F3** ADR 0065 D16's mixer takes the first inlet's P (DECISION F6-W5b2-3); Seider's junction of 3 (1.5 atm) and 16
  (4.8 atm) relies on that order. *Default:* the case lists 3 first and VCM.A4 checks it; a mixer `p_out` mode is not
  needed here.
- **F4** The v2 route refuses cycles (`initializer:cycle`, F6-WO5, `v2_compiled_run.py:1058`), and ADR 0065's F6-WO5
  is the std seed, not a tear design. *Default:* WO4 below, **architect first**.
- **F5** ADR 0064's PBETA on an outlet where some components are exactly zero (streams 11, 14, 15) is not stated as
  admitted. *Default:* admitted; zero components carry no fugacity row and their incipient amounts are zero.
- **F6** CoolProp's `acentric` entries for VC (0.16) and C2H4 (0.0866) are rounded; the S07 records carry no ω.
  *Default:* ω by definition from the EOS (section 3), recorded with both values.
- **F7** The book's mass flows imply molar masses slightly different from ours (stream 4: 263,800 printed vs
  263,890.7 lb/h). *Default:* (b) mass tolerance 100 lb/h; a miss is a mismatch.

## 12. Open questions (each with a default)

- **Q1** P-100's efficiency: not in the book (*needs a fact*: none exists in ch. 2; Example 16.6 sizes the pump but is
  not Table 2.7's generator). *Default:* η = 1, isentropic. Revisit: one number in the change set and the generator.
- **Q2** PR k_ij for HCl-VC, HCl-EDC, VC-EDC (*needs a fact*: a vetted, redistributable source). *Default:* 0; the
  (b) band absorbs it. Measurement that settles it: rerun the generator with a sourced k_ij and compare T12, β13.
- **Q3** Formation enthalpies for the five components (*needs a fact*: a source with clear rights, e.g. CODATA key
  values for HCl; Cl2 is 0 by definition). *Default:* none in W3.1a; VCM.A14 holds the reactor duties out.
- **Q4** Should the case also run on a second method (F4-WO4b, slice step 3 item 3)? (*needs the user's
  preference*.) *Default:* no; one method set.

## 13. What this does not establish; what W3.1b should reuse

It does not establish that PR with k_ij = 0 is accurate for this system (only that OpenFlowsheet reproduces it); that
Table 2.7 is right; anything about reactor kinetics, column staging, condenser/reboiler split, utilities or costing;
the reactor duties (VCM.A14); stream 13's T floor at double (not measured); or that the case converges from any start
other than section 8's. A (b) pass is agreement with a published table within an empirical band, not validation of
the method. **W3.1b should reuse:** this generator's PR and saturation/flash routines (Wilson-seeded, trivial-solution
claim); the four-outcome and ledger definitions (sections 8, 9); the recycle (16 -> mixer) as its hard-recycle seed with
a purge or a non-stoichiometric conversion added to make the loop non-trivial; and **stream 10** (bubble pressure
10.80 atm at P = 12 atm) as its phase-boundary case, moved across the boundary by the valve's p_spec.

## 14. Work orders (W3; none may move F0)

| # | WO | Files | Assertions / exits | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **W3-WO1** Records | `benchmarks/w3/components.yaml` (five records, `derived` flags, rights per R-715); a test that it equals `reference.json` `inputs` | A15 | no | Sonnet |
| 2a | **W3-WO2a** reaction path and parameter grammar (ADR 0065 Amendment 9-1 to 9-4) | the manifest and revision schemas; `units_v2/{manifest,types,binding}.py`; `application/v2_compiled_run.py`; `compile/structure_v2.py`; catalogue; `tests/f2/vid_parse.py`; E-F6-2 fixtures; `tests/w3/test_w3s1_grammar.py` | Amendment 9 WO row 1: 4 fixtures, 12 typed refusals, E-F6-17's coefficient clause, F8-FR1 unchanged | no | Opus |
| 2c | **W3-WO2c** reacting units in the certificate and the evidence (9-5, 9-6) | `verify/v2_certificate.py`; `run/evidence.py`; `application/revision_run.py`; catalogue | Amendment 9 WO row 2: check (3) exact at R-100, ≤ 1e-12 mol/s at F-100, mutation misses by 201.6 mol/s; check (7); the notice rule on 6 cases; A14's mechanism | no | Opus; `reviewer` (certificates) |
| 3a | **W3-WO3a** the βP state point (F6-W5b2b-F1) | `material/model.py`; `units_v2/{compile,binding}.py`; `tests/f6/test_std_heater_modes.py` | Amendment 9 WO row 3: F6S.A4 quality passes; T12 and the stream-7 dew point within 1e-8 rel.; derivative rows ≤ 1e-6 rel. (floor quoted); mutation > 1e-3 | no | Opus; `reviewer` (phase logic) |
| 2b | **W3-WO2b** `std.conversion_reactor` (section 2.1) | `std/conversion_reactor.py`; `std.json`; bases `units` sub-entries (9-8); matrix; digest registration (`without_<pkg>`) | Amendment 9 WO row 4: A1 (streams 3, 7), A5 (3, 7), A14; zero flow in both modes; blocks 10/10 and 9/9; E-F6-4, -9 | no | Opus |
| 3b | **W3-WO3b** `std.component_separator` (section 2.2); the heaters' T mode at the case's states | `std/component_separator.py`; `std.json`; bases; matrix; `tests/w3/test_component_separator.py`, `tests/w3/test_w3_heaters.py` | Amendment 9 WO row 5: A6, A7, A12 (T-100, T-101, four heaters), A5 (6, 8, 9, 16); blocks 17/17 and 16/16; E-F6-4, -9 | no | Opus |
| 4 | **W3-WO4** Cycle start on the v2 route (`initializer:cycle`) | `application/v2_compiled_run.py` and its start rules | A2, A16 | no | **architect first**: tear selection (declared by the case or found), the seed's source and form, and whether the EO solve then runs on the whole cycle (D-S2) or iterates the tear |
| 5 | **W3-WO5** `cubic.pr-v1` selectable (X01) and its PR-liquid checks at the case's states (X09) | the selectability path; tests at streams 3, 4, 9, 10, 16 | A9, A10, A11 | no | Opus |
| 6 | **W3-WO6** The case | `benchmarks/w3/{changeset.json, revision.json}`; `tests/w3/test_seider_vcm.py` (A1 to A17, the four outcomes, the negative control) | A1 to A17 | no | Opus |
| 7 | **W3-WO7** Run and ledger | `scripts/slice_e2e.py --case w3-seider-vcm`; `evidence/W3/<commit>/ledger.jsonl` | A18; outcome recorded | no | Sonnet |
| 8 | **W3 close-out** | manifest, decisions file, catalogue | all VCM.A | no | Sonnet |

Each acceptance includes the LINE07 surface suites and F0. WO1 first; WO6 needs WO2 to WO5; WO7 needs WO6.
**W3-S1 order** (the full acceptance numbers are ADR 0065 Amendment 9's work-order table, the one place they are kept):
WO2a and WO3a first; WO2c after WO2a; WO2b after WO2a, WO2c and X10G-WO3 on `main`; WO3b after WO2a, WO3a, X09-WO2
and X10G-WO3 on `main`; WO6 after WO2b and WO3b. WO1, WO4 and WO5 are done (`docs/W3_DECISIONS.md`).

## 15. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/w3_vcm_reference.py --check   # about 10 s; CoolProp 8.0.0
