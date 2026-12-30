# PrISMa-registration: adsorption isotherms as an equilibrium phase (0.7)

Design lane, `specifier`, LINE07-PrISMa-spec (2026-12-17; base ba4a7ed5, branch `wp/PRISMA`). Decisions
`PRISMA-S-<n>` in `docs/PRISMA_DECISIONS.md`; register entries R-1111 to R-1116. Reference values
`benchmarks/prisma/reference.json`, generator `docs/derivations/scripts/prisma_reference.py` (`--check`, 61 claims).

## 0. Authority and scope

This registration is the authority for the 0.7 content of the roadmap line "PrISMa: adsorption isotherms as an
equilibrium phase · F5 · specifier" (`docs/roadmap/roadmap.md:97`, card `ofs-line07-scope` B). It builds on, and does
not reopen: foundation ruling Q8.R7 (`docs/roadmap/foundation-rulings.md:1144-1149`: equilibrium role as
`SOLID(model=<id>)` with a confined sorbent; activity iff the sorbent is not dormant; no trial, no tm), Q8.A7 (:1179),
Q4.R1, Q7.R1-R5, ADR 0064 D1 (the flash: unknowns ln n_{p,i}, rows ln f_{p,i} − ln f_{1,i}), ADR 0062 D6 (rendering
`SOLID(model=langmuir-co2)`), ADR 0061 D5 (`parameter_set`) and D11 (rights register), ADR 0063 (method composition,
`h_ig`/`s_ig` at :20). What exists in code is the adsorbed slot of the flash at TP (`phase/multiphase.py:22-31`,
`_adsorbed_start` :358) and a test-only Langmuir face (`tests/f5/x08_methods.py:395`, `LangmuirMethod`); every other
spec with an active adsorbed slot is refused `construct_unavailable` (`multiphase.py:957, :1424`) because "no
adsorbed-phase enthalpy is ruled". This document rules it.

The scientific source is Charalambous et al., Nature 632 (2024), its SI and the Zenodo deposit 10.5281/zenodo.11244258
(CC-BY-4.0), digested in `docs/briefs/PrISMa-scoping.md` (cited "scoping §n").

## 1. Decisions, each with its argument

### 1.1 Scope for 0.7.0 (PRISMA-S-1)

**In 0.7.** (a) One isotherm phase model kind, `langmuir-iast-v1`: per adsorbate a single-site Langmuir isotherm with
a van 't Hoff temperature dependence and a constant saturation capacity; the mixture by IAST, which equals the extended
Langmuir closed form when all capacities are equal (section 2). (b) The flash with an active adsorbed slot at TP (as
now) and **PH** (new: the energy balance through the isosteric heat, section 2.4), so `std.flash` and `std.heater` carry
a sorbent. (c) The sorbent as a `mol`-basis component record, the isotherm as an ordinary `parameter_set`, the Zenodo
deposit's rights row and attribution (section 1.4).

**Argument.** The roadmap line promises the phase, not the cycle. Q8.R7 settles the phase's place; what is missing is
its thermodynamics (fugacities of every component of the slot including the sorbent, enthalpy, validity) and one model
a user can fill from the literature. Single-site Langmuir with IAST is the smallest model that is (i) thermodynamically
consistent for unequal capacities (extended Langmuir is not: its ∂ln f_i/∂n_j ≠ ∂ln f_j/∂n_i when q_sat,i ≠ q_sat,j,
so it has no Gibbs energy and breaks the TP Gibbs descent of ADR 0064 D1), (ii) PrISMa's own mixture rule (scoping §1:
IAST was chosen over extended dual-site Langmuir), (iii) exact in its isosteric heat (q_st,i = Q_i at every loading,
claim C3), which makes PH closed-form, and (iv) cheap in the direction the flash needs (amounts → fugacities): one
scalar monotone root for the spreading pressure, none when the capacities are equal. Every registered expectation is a
closed form or a 50-digit root of a monotone scalar function.

**To 0.8** (each needs a design pass of its own): dual-site Langmuir and PrISMa's tabulated GCMC isotherms with the
loading-dependent heat (Clausius-Clapeyron), both of which make q_st loading-dependent and the IAST inverse nested;
the cycle (below); the PrISMa KPI reproduction (Cement UK TSA-dry first, then TVSA, wet, compression train);
kinetics (Q8.R7's second role: LDF rate rows on a `solid` substream); a `kg`-basis sorbent; PS, TV, PBETA, TBETA with
an adsorbed slot. *(Note, card `ofs-08-x11-rest` A, 2026-12-30: not in 0.8 and without a line yet, roadmap "Later, no line yet"; "0.8" for them below reads so.)* **Refused, not deferred:** PrISMa's TEA CAPEX (Aspen ACCE data commercial, correlations not printed)
and LCA (ecoinvent 3.8 licensed): no work order will be written for them; nCAC is reported from Zenodo only.

**Typed refusals in 0.7** (section 7): PS, TV, PBETA, TBETA with an active adsorbed slot keep today's
`construct_unavailable` bytes; a `kg`-basis sorbent and a reaction naming a confined sorbent are
`construct_unavailable`; an isotherm temperature outside the set's validity is `out_of_domain`; an invalid isotherm
parameter is `isotherm_parameter_invalid` (the one new catalogue code).

**The cycle question.** PrISMa's cycle model (scoping §1) is algebraic per sub-step: adsorption to incipient
breakthrough with an ideal shock front, heating in ten sub-steps at constant pressure with the product collected,
cooling and repressurisation with feed in ten sub-steps, evaluated at cyclic steady state (CSS). Time enters only the
cycle time and productivity, which are blocked anyway (A, T_HEX, υ_out not given, scoping §8). A steady-state
representation is therefore **faithful**: the bed inventory (sorbent, adsorbed amounts, void gas) is a stream whose
flow is an amount per cycle; each sub-step is a unit that flashes the inventory at the new (T, P) and lets the gas in
excess of the void volume leave; the CSS is a recycle tear from the last cooling sub-step back to the adsorption step,
and a converged steady recycle is exactly a CSS. The core lacks two unit kinds for it, and both are 0.8: a **bed
sub-step** (flash at (T_k, P) with void gas retained, ε_bed V_bed P/(RT) moles, the rest as product), and an
**adsorption-to-breakthrough step** (the inventory equilibrated with gas of the feed composition at (T_feed, P_feed),
the feed consumed solved from the balance, N2-rich raffinate out). ADR 0066's event sequences are not needed, and no
transient construct is. PrISMa's energy accounting (SI S9-S11: m c_p ΔT plus Σ Q_i n_i, gas sensible heat neglected)
is reproduced by 0.7's heater up to that neglected term, as case F5 shows.

### 1.2 Semantics: quantities, units, the adsorbed phase's chemical potential (PRISMA-S-2)

- **Loading** q_i [mol/kg] is the absolute amount of adsorbate i per kg of activated (guest-free) framework. No
  excess-to-absolute correction is made; a user with excess data states so in the parameter set's provenance.
- **Sorbent amount.** The sorbent is a `mol`-basis component whose molar mass M_s [kg/mol] is the mass of its declared
  formula unit (the CIF's formula unit or unit cell, the record author's choice; PRISMA-S-3). In a stream it is stated
  as that component's amount, or as a mass converted at validation (Q7.R5); m_s = n_s M_s. Every physical result is
  invariant under the choice of formula unit at fixed mass (claim C6, assertion A11); only the slot's internal mole
  fractions change. Q7's rejection of "a nominal M for NC components" does not apply: a crystalline framework has a
  stoichiometric formula unit, and with it the slot's amounts, mole fractions, h and v̂ stay of one kind.
- **Fugacities** (the quantities ADR 0064 D1's equality rows compare). For an adsorbate, ln f_i of the adsorbed phase
  is the gas fugacity in equilibrium with the slot's loadings (section 2.2); it does not depend on P at fixed (T, n).
  For the sorbent, ln f_s = v̂_s (P − P°)/(RT) − M_s ψ, with ψ the reduced spreading pressure [mol/kg] and
  v̂_s = M_s/ρ_s. The ψ term is what makes Σ_k n_k ln f_k the slot's Gibbs energy over RT (up to terms that cancel
  because n_s is fixed): the Gibbs-Duhem relation Σ_k n_k ∂ln f_k/∂n_j = 0 holds over all k including the sorbent
  (claim C4), so the TP Gibbs descent sees the true Gibbs energy. Dropping it breaks the relation by order one
  (negative control N2: 1.0 to 1e3). The test face's choice (`x08_methods.py:443`: ln f_s = M_s q_max ln(1 − θ)) is
  this rule with v̂_s = 0.
- **Reference state.** Adsorbates: μ_i = μ_i^{ig,0}(T) + RT ln(f_i/P°), the method's own ideal-gas state (ADR 0063
  `ig`, Q2.R9 (b)), so the equality rows compare like with like. Sorbent: μ_s = μ_s^0(T) + RT ln f_s with μ_s^0 the
  clean framework at (T, P°), h_s^0(T) = h_s(T°) + M_s c_{p,s}(T − T°), s_s^0(T) = s_s(T°) + M_s c_{p,s} ln(T/T°),
  where h_s(T°) and s_s(T°) are the record's `formation` values for its `s:<form>` phase when present, else 0. No
  result depends on that level, because no unit changes the sorbent amount (a reaction naming it is refused).
- **Domain.** The isotherm defines fugacities only for Σ_i q_i/q_sat,i < 1 (finite ψ). Outside, the model reports the
  root absent (`present = False`, values NaN), never a number (assertion A7); the flash's line search then rejects
  the trial as it rejects any absent root.

### 1.3 Enthalpy, entropy, volume; PH admitted (PRISMA-S-4)

From μ above and Gibbs-Helmholtz (section 2.4): h̄_i = h_i^{ig}(T) − Q_i for an adsorbate, h̄_s = h_s^0(T) + v̂_s (P −
P°) for the sorbent; s̄_i = s_i^{ig,0}(T) − R ln(f_i/P°) − Q_i/T, s̄_s = s_s^0(T) + R M_s ψ; the slot's volume is the
framework's, V = n_s v̂_s (adsorbates have zero partial volume, consistent with ∂ln f_i/∂P = 0). The isosteric heat
is exactly Q_i at every loading for this model (ψ at fixed loadings does not depend on T when q_sat is constant;
claim C3). With h ruled, PH with an active adsorbed slot is admitted (ADR 0064 D1's PH rows unchanged). PS, TV, PBETA
and TBETA stay refused: s and v are delivered and asserted at the phase-model level, but no flash-level case is
registered for them in 0.7 and no 0.7 unit needs them with a sorbent.

### 1.4 Records and rights (PRISMA-S-5)

- **Isotherm parameters** are an ordinary `parameter_set` (ADR 0061:10, D5), one set per isotherm phase model. Its
  `components` hold the sorbent key and the adsorbate keys. Entries (property, phase, indices), phase =
  `SOLID(model=<id>)`: `isotherm_q_sat` [mol/kg] and `isotherm_b_ref` [1/Pa], each > 0, and `isotherm_q` [J/mol, any
  sign], each with indices [sorbent, adsorbate]; `isotherm_t_ref` [K, > 0] with indices [sorbent]. `validity` may name
  T only (`[T_lo, T_hi]`); any other variable is `validity_range_invalid` (existing). An adsorbate is a component of
  the method with entries in the set; a gas component without entries is not adsorbed (outside the slot's support).
- **The sorbent** is a component record (ADR 0061 D3): `amount_basis: mol`, `molar_mass` of the formula unit,
  `charge: 0`, `elements` of the formula unit (or null), entries for phase `s:<form>`: molar heat capacity (constant,
  J/(mol K), = M_s times the per-kg value PrISMa lists) and mass density of the crystal (constant, kg/m3). Property
  names follow ADR 0061 D4's registered vocabulary; the build lane maps "molar heat capacity" and "density" to the
  registered names and logs the mapping as a DECISION.
- **Rights.** One whole-source row for the Zenodo deposit in `src/openflowsheet/records/rights-register.json` (D11):
  `source_id: zenodo.11244258`, assessment `permitted`, conditions "CC-BY-4.0: attribute Charalambous et al., Nature 632
  (2024) 89-94, doi:10.1038/s41586-024-07683-8, data doi:10.5281/zenodo.11244258", basis the deposit's licence field,
  `source_sha256` computed by `document_sha256` of the sources entry the extract's records carry. It is written when
  the extract exists (WO4); 0.7's gated cases are synthetic and need no row.
- **The extract** (WO4): `benchmarks/prisma/zenodo/` holds only the rows 0.8's first cases need (Isotherm-Simulated
  rows for Zeolite_13X, MgMOF74, CALF20, CO2 and N2; Zeo++ density and Cp for the three; the Cement UK TSA-dry KPI rows
  for the three), a `SOURCE.json` with each archive's SHA-256 and the Zenodo md5 (`KPIs_Simulated.zip`
  d0c80bbc828ad1064e895f008f8704fa, `Material_Properties.zip` 2fe178fd3c1a0d3bdb921d2f247dfb4a, from the record's
  metadata), the licence and the attribution, and a script `scripts/prisma_extract.py --check`. **Not committed in this
  pass:** the download was refused by this session's permission layer (finding F1, section 8).

### 1.5 Validity and its refusal (PRISMA-S-6)

T outside the set's `validity` is `out_of_domain` (`refusals.yaml`, the existing property-method rule "outside it
OpenFlowsheet stops instead of extrapolating"); without a declared validity the model is evaluated for every T > 0.
Outside Σθ < 1 the root is absent (1.2), not a refusal. Parameters ≤ 0 where section 1.4 requires > 0, an entry indexed
on a component that is itself confined, or an adsorbate the method lacks (`parameter_set_component_missing`, existing)
are refused at validation.

## 2. The phase model `langmuir-iast-v1`

Notation: adsorbates i = 1..m in the slot's support with n_i > 0; sorbent s; m_s = n_s M_s; q_i = n_i/m_s;
N_a = Σ_i n_i; n_tot = n_s + N_a; R = 8.31446261815324 J/(mol K); T° = 298.15 K; P° = 1e5 Pa.

### 2.1 Pure isotherms

q_i^0(f, T) = q_sat,i b_i(T) f/(1 + b_i(T) f), b_i(T) = b_ref,i exp[(Q_i/R)(1/T − 1/T_ref)].
Reduced spreading pressure of the pure isotherm: ψ_i(f) = ∫_0^f q_i^0 d ln f = q_sat,i ln(1 + b_i f), so
f_i^0(ψ) = expm1(ψ/q_sat,i)/b_i(T) and q_i^0(ψ) = q_sat,i (1 − e^{−ψ/q_sat,i}) = −q_sat,i expm1(−ψ/q_sat,i).

### 2.2 IAST, inverse direction (amounts → fugacities)

ψ solves Φ(ψ) = Σ_i q_i/q_i^0(ψ) − 1 = 0. Φ decreases strictly from +∞ (ψ → 0+) to Σ_i q_i/q_sat,i − 1 (ψ → ∞), so a
root exists, is unique and positive iff Σ_i q_i/q_sat,i < 1. Then

  ln f_i = ln(n_i/N_a) + ln expm1(ψ/q_sat,i) − ln b_i(T),   ln f_s = v̂_s (P − P°)/(RT) − M_s ψ.

Equal capacities (q_sat,i = q_s for all i): e^{−ψ/q_s} = 1 − Σθ, f_i = θ_i/(b_i (1 − Σθ)), the extended Langmuir
inverse (claim C1). One adsorbate: the pure Langmuir inverse. The root is computed by any safeguarded method to full
binary64 precision (the replica in the generator uses bisection to adjacent doubles; its floor is in section 5).

### 2.3 Fields of `PhaseModelValues` (`methods/phase_model.py:76`)

`ln_phi` is derived from ln f by the identity `ln_fugacity` applies (`phase_model.py:116`):
ln φ_k = ln f_k − ln(n_k/n_tot) − ln P for every k of the support, sorbent included, with n_tot the sum of the slot's
amount vector. `h` = H/n_tot, `s` = S/n_tot, `v` = V/n_tot, `rho` = (m_s + Σ_i n_i M_i)/V. `present` (R = 1) is False
outside the domain and wherever an amount of the support is ≤ 0; `character` NaN.

### 2.4 Derivatives and partial molar properties (the formulas the binary64 replica checks, claim C7)

With q_i^0 = q_i^0(ψ) and D = Σ_j q_j e^{−ψ/q_sat,j}/(q_j^0)² > 0:
  ∂ψ/∂n_j = 1/(q_j^0 m_s D) (adsorbate j),   ∂ψ/∂n_s = −1/(n_s D).
  ∂ln f_i/∂n_j = δ_ij/n_i − 1/N_a + (1/q_i^0) ∂ψ/∂n_j,   ∂ln f_i/∂n_s = (1/q_i^0) ∂ψ/∂n_s,
  ∂ln f_s/∂n_k = −M_s ∂ψ/∂n_k   (k any component).
  ∂ln f_i/∂T = Q_i/(RT²),   ∂ln f_s/∂T = −v̂_s (P − P°)/(RT²),   ∂ln f_i/∂P = 0,   ∂ln f_s/∂P = v̂_s/(RT).
The matrix ∂ln f_k/∂n_j is symmetric and Σ_k n_k ∂ln f_k/∂n_j = 0 (Gibbs-Duhem); both are asserted (A3).
Gibbs-Helmholtz, h̄_k = h_k^0(T) − RT² ∂ln f_k/∂T (h_k^0 = h_k^{ig} for an adsorbate):
  H = n_s [h_s^0(T) + v̂_s (P − P°)] + Σ_i n_i [h_i^{ig}(T) − Q_i],
  S = n_s [s_s^0(T) + R M_s ψ] + Σ_i n_i [s_i^{ig,0}(T) − R ln(f_i/P°) − Q_i/T],   V = n_s v̂_s.
The generator computes h̄ and s̄ from mpmath derivatives of the 50-digit ln f, not from these formulas.

## 3. The registered cases (why each is in the list)

### 3.1 Parameter sets (synthetic; `reference.json` `parameter_sets`)

| Set | Adsorbate: q_sat [mol/kg], b_ref [1/Pa], Q [J/mol] | T_ref | Why |
| --- | --- | --- | --- |
| A8 | CO2: 5, 1e-5, 0 | 298.15 | Q8.A7's face: ties the production model to F5's existing assertion |
| EQ | CO2: 5, 1e-5, 30000; N2: 5, 2e-7, 15000 | 298.15 | equal capacities: IAST has the extended Langmuir closed form |
| NE | CO2: 4, 2e-5, 35000; N2: 6, 3e-7, 16000 | 298.15 | unequal capacities: IAST needs the ψ root and differs from extended Langmuir by 2.1 % (N1) |

### 3.2 Sorbent S1 and the synthetic gas

S1: M_s = 0.125 kg/mol (the test face's, `x08_methods.py:389`), c_p = 900 J/(kg K) (112.5 J/(mol K)), ρ_s = 1500
kg/m3, h_s(T°) = s_s(T°) = 0. Gas: ideal (ln φ = 0), c_p CO2 37.1, N2 29.1 J/(mol K), h^{ig} = c_p (T − T°),
s^{ig,0} = c_p ln(T/T°); M CO2 0.0440095, N2 0.0280134 kg/mol. The flash cases run on a test face that composes this
ideal gas with the production isotherm model (WO2), so their expectations are independent of any EOS.

### 3.3 Phase-model states (`phase_model_states`; n in mol, S the sorbent)

| Id | Set | T [K] | P [Pa] | n | Why |
| --- | --- | --- | --- | --- | --- |
| M1 | A8 | 298.15 | 1e5 | CO2 5, S 16 | θ = 1/2: f = 1e5 Pa exactly (Q8.A7) |
| M2 | A8 | 298.15 | 1e5 | CO2 1e-5, S 16 | Henry regime θ = 1e-6: ln f = ln(q/(q_sat b)) + O(θ) |
| M3 | A8 | 298.15 | 1e5 | CO2 9.99, S 16 | θ = 0.999: the conditioning edge, ln(1 − θ) |
| M4 | EQ | 310.15 | 101325 | CO2 2, N2 0.5, S 16 | binary at T_LOW, closed form |
| M5 | EQ | 393.15 | 101325 | CO2 0.2, N2 0.05, S 16 | T_HIGH: the van 't Hoff factor at its largest |
| M6 | NE | 310.15 | 101325 | from f = (20042.085, 81282.915) Pa | PrISMa's cement dry feed (y 0.1978/0.8022) at T_LOW |
| M7 | NE | 393.15 | 101325 | from f = (1e5, 1e3) Pa | CO2-rich, N2 trace: a near-zero minor loading |
| M8 | NE | 298.15 | 101325 | from f = (3e6, 3e6) Pa | Σθ = 0.98: the IAST root near the domain edge |
| X1 | NE | 298.15 | 1e5 | CO2 4, N2 6, S 16 | Σ q/q_sat = 1 exactly: absent |
| X2 | NE | 298.15 | 1e5 | CO2 4.8, N2 7.2, S 16 | Σ q/q_sat = 1.2: absent |

M6-M8's amounts are the binary64 rounding of the forward-IAST loadings; their expected ln f is the 50-digit inverse at
the rounded state, which agrees with the chosen fugacities within 3.1e-15 (claim C2). Every state has P ≠ P° except
M1-M3, so the sorbent's volume term is exercised; at M1-M3 it vanishes and is asserted to.

### 3.4 Flash cases (`flash_cases`; feed CO2 1.978, N2 8.022, S 16 mol = 2 kg; P = 101325 Pa)

| Id | Spec | Set | Expected (rounded here; full values in the JSON) | Why |
| --- | --- | --- | --- | --- |
| F1 | TP 310.15 K | EQ | adsorbed CO2 0.767773, N2 0.126603 mol; y_CO2 0.132910 | closed-form mixture inside the flash |
| F2 | TP 310.15 K | NE | adsorbed CO2 0.944021, N2 0.221388 mol; y_CO2 0.117038 | IAST root inside the flash; EL would miss by 2.1 % |
| F3 | TP 310.15 K | NE, M_s 1.25, S 1.6 mol | equal to F2 (amounts and H) | formula-unit invariance; per-formula-unit loading would miss by 13 % (N5) |
| F4 | PH | NE | T 322.958499 K; adsorbed CO2 0.691339, N2 0.174275 | adiabatic adsorption of the unmixed feed at 310.15 K: +12.81 K |
| F5 | heater 310.15 → 393.15 K | NE | duty 206966.993 J = sensible 174866.392 + Σ Q_i Δn 32100.601 | the isosteric term is 15.5 % of the duty (N3) |
| F6 | TP 298.15 K, 1e5 / 1e4 Pa | A8 | q 2.5 / 0.4545454545454545 mol/kg | Q8.A7 on the production model |

F5's feed and product are the closed inventory (gas and adsorbed leave together), so the duty is H(393.15 K) − H(310.15
K) of equilibrium states, the quantity PrISMa's S9-S11 approximate.

## 4. Reference values

`benchmarks/prisma/reference.json` (18 027 bytes) holds, per phase-model state, ln f of every support component, ψ,
∂ln f/∂n (a matrix by column j), ∂ln f/∂T, ∂ln f/∂P, h̄, s̄, H, S, V and the loadings; per flash case the amounts, T,
H or duty, and the slot heat capacity `Cp`; `claims` (61), `floors_bound`, `tolerances`, and `prisma_0_8` (the deposit's metadata and the Cement UK
TSA-dry numbers from the scoping digest, marked reported and unverified). Floats are the binary64 roundings of 50-digit
mpmath values. The generator imports no OpenFlowsheet code.

**Claims the generator asserts before writing** (it refuses to emit when one fails): C1 IAST = extended Langmuir at
equal capacities (M4, M5, F1; ≤ 1e-35 relative); C2 forward and inverse IAST agree at the rounded states (≤ 1e-11,
measured 7e-17, 4e-17, 3.1e-15); C3 R T² ∂ln f_i/∂T = Q_i at every binary state (≤ 1e-20); C4 Gibbs-Duhem and symmetry
(≤ 1e-18); C5 F5's duty decomposition (≤ 1e-25); C6 F3 = F2 (≤ 1e-30); C7 the binary64 replica of section 2.4 against
the 50-digit references, floor ≤ tolerance/10 for every quantity; C8 no root at X1, X2; C9 Q8.A7's numbers; C10
adiabatic adsorption heats, heating desorbs; C11 ∂H/∂T at fixed n equals n_s M_s c_p,s + Σ n_i c_p,i (central
difference at 50 digits, ≤ 1e-18; measured 2e-37). **Negative controls** (each must move a checked value far beyond its
tolerance): N1 extended Langmuir at unequal capacities (2.1 % at F2), N2 sorbent without ψ (Gibbs-Duhem residual 1.0 to
1.0e3), N3 isosteric term dropped (15.5 % of F5's duty), N4 van 't Hoff sign flipped (52-59 % at F1, F2), N5 loading
per formula unit instead of per kg (13 % at F3).

## 5. Floors (measured)

The generator's binary64 replica implements sections 2.2-2.4 directly (bisection on ψ to adjacent doubles) and is
compared with the 50-digit references at every registered state; `floors_bound` stores the bounding power of ten.

| Quantity | Measured floor | Tolerance | Margin |
| --- | --- | --- | --- |
| ln f, absolute | ≤ 1e-13 (worst M3, M8: ln(1 − θ) and the root near the edge) | 1e-11 | ≥ 100 |
| ∂ln f/∂n row-relative; T ∂ln f/∂T absolute | ≤ 1e-13 | 1e-9 | ≥ 1e4 |
| h̄, relative to abs(h̄) + RT | 0 at the registered states (short exact sums) | 1e-11 | the roundoff of an implementation's other operation order, about 1e-15 |
| flash amounts, relative (scipy `fsolve` on the forward model) | ≤ 1e-15 | 1e-9 | ≥ 1e6 |

## 6. Tolerances, with their arguments

- **ln f, 1e-11 absolute** (A1). Above the floor by ≥ 100 (the worst state is M3, where 1 − θ = 1e-3 costs three
  digits). Below anything worth catching: the smallest registered defect, IAST replaced by extended Langmuir at unequal
  capacities, moves ln f by about 2e-2; a missing volume term moves ln f_s by v̂_s ΔP/(RT) = 4.3e-8 at P = 101325 Pa.
- **Derivatives, 1e-9 row-relative** (A2): ∂ln f/∂n of column j relative to the largest entry of that column; ∂ln f/∂T
  times T and ∂ln f/∂P times P absolute. An implementation's analytic derivatives differ from the reference by the
  binary64 floor (≤ 1e-13); 1e-9 also admits an implementation that differentiates the ψ root by a converged Newton
  rather than in closed form. The smallest defect worth catching (the ∂ψ/∂n_s term dropped) is order one.
- **Gibbs-Duhem and symmetry, 1e-10** (A3). Gibbs-Duhem per column j relative to max(1, the largest |n_k ∂ln f_k/∂n_j|
  of the column); symmetry relative to the column's largest |∂ln f_k/∂n_j|. The implied ∂ln f is recovered from ln φ's
  Field by adding δ_kj/n_k − 1/n_tot (A2's identity), so the sum carries terms of size 1 whose rounding is a few ε
  absolute; the floor is a few ε times that scale (measured 2.2e-16). The defect (no ψ in ln f_s) is ≥ 6.25e-7 on it
  (M2, column S), above the tolerance by ≥ 6e3. (Ruling on FINDING PRISMA-WO1-F1, PRISMA review question 2.)
- **h̄, s̄, H, S, 1e-11** relative to abs(value) + RT (A4, A5); **V, ρ, 1e-14 relative** (A6, one product and one
  quotient).
- **Flash amounts, 1e-9 relative; PH temperature, 1e-6 K; duty, 1e-9 relative** (A9-A13). ADR 0064 D1's ln-fugacity
  residual target is 1e-10, and every case here has ∂ln n/∂ln f ≤ 1, so a converged flash is within about 1e-10 in
  amounts; 1e-9 leaves a factor 10. The PH energy row is scaled by R T₀ n (ADR 0064 D1); at its 1e-10 target the
  temperature error is ≤ 1e-10 · R T₀ n_tot / C_p,tot ≈ 3e-9 K, so 1e-6 K leaves a factor 300. The smallest registered
  defects (N1 2.1 %, N4, N5 13 %, N3 15 %) exceed every tolerance by ≥ 1e6.
- **Q8.A7, 1e-12 relative** (A8): unchanged from F5's assertion (`tests/f5/test_adsorbed.py:55`).
- **Implicit rows** (A14): the existing `DERIVATIVE_TOL` of `tests/test_implicit_rows_w2c2.py` with its own measured
  floor; no new tolerance.

## 7. Assertions

Phase-model level (WO1; states of 3.3; the implementation's ln f is `ln_fugacity(values, P, n)` of its own fields):

- **PRISMA.A1** At M1-M8, ln f of every adsorbate and of the sorbent within 1e-11 of `ln_f`; at M1-M3 the sorbent's
  volume term is exactly 0 (P = P°); at M4-M8 it is nonzero.
- **PRISMA.A2** At M1-M8, the derivatives of ln f implied by `ln_phi`'s Field (∂ln f_k/∂n_j = ∂ln φ_k/∂n_j + δ_kj/n_k −
  1/n_tot; ∂ln f_k/∂T = ∂ln φ_k/∂T; ∂ln f_k/∂P = ∂ln φ_k/∂P + 1/P) within section 6's 1e-9 of `d_ln_f_d_n`,
  `d_ln_f_d_T`, `d_ln_f_d_P`; ∂ln f_i/∂P of each adsorbate is 0 within 1e-9/P.
- **PRISMA.A3** At M1-M8, Gibbs-Duhem per column within 1e-10 of max(1, the column's largest |n_k ∂ln f_k/∂n_j|), and
  symmetry within 1e-10 of the column's largest |∂ln f_k/∂n_j|, both from the implementation's own derivatives.
- **PRISMA.A4** At M1-M8, H = n_tot·h within 1e-11 of `H`; each h̄_k = h + n_tot ∂h/∂n_k within 1e-11 of `h_bar`
  (relative to abs(value) + RT); n_tot ∂h/∂T within 1e-9 relative of `Cp` = n_s M_s c_p,s + Σ_i n_i c_p,i (claim C11)
  (Q_i constant, so the slot's heat capacity carries no adsorption term).
- **PRISMA.A5** At M1-M8, S = n_tot·s and s̄_k within 1e-11 of `S`, `s_bar` (same scale).
- **PRISMA.A6** At M1-M8, V = n_tot·v within 1e-14 relative of `V`; ρ = (m_s + Σ n_i M_i)/V within 1e-14 relative.
- **PRISMA.A7** At X1 and X2, `present` is False and every field value is NaN; no exception is raised.
- **PRISMA.A8** Set A8 through the production model reproduces Q8.A7 (F6): q = 2.5 and 0.4545454545454545 mol/kg
  within 1e-12 relative; the existing C2 dormant-sorbent and C3 role-conflict checks pass with the production model.

Flash level (WO2; test face = synthetic ideal gas + production isotherm model):

- **PRISMA.A9** F1 at TP: gas and adsorbed amounts of CO2 and N2 within 1e-9 relative of `flash_cases` F1.
- **PRISMA.A10** F2 at TP: the same against F2.
- **PRISMA.A11** F3 at TP (M_s = 1.25 kg/mol, 1.6 mol, c_p 1125 J/(mol K)): amounts and H within 1e-9 relative of F2's
  references and of the implementation's own F2 result.
- **PRISMA.A12** F4 at PH (H_spec = 25283.654666666665 J): T within 1e-6 K of 322.95849852991336 K, amounts within 1e-9
  relative; the result is a converged PH flash, not a refusal.
- **PRISMA.A13** F5 through `std.heater` (or two TP flashes where no heater test face exists; WO2 records which): the
  duty within 1e-9 relative of 206966.9926986426 J, the outlet amounts within 1e-9 relative.
- **PRISMA.A14** `implicit_rows` at PH with the adsorbed slot (F4's state) against Richardson central differences of
  `flash_face` in z, T, P and H, within `DERIVATIVE_TOL` (the C5 pattern of `tests/f5/test_adsorbed.py`).

Refusals and records (WO2, WO3):

- **PRISMA.A15** PS, TV, PBETA, TBETA with an active adsorbed slot: `construct_unavailable` with construct
  `flash_face:<spec>:adsorbed`, bytes unchanged from today; PH no longer in that list.
- **PRISMA.A16** A `kg`-basis sorbent (a confined component with `amount_basis: kg`): `construct_unavailable`,
  construct `sorbent_basis:kg`, at validation, naming the component.
- **PRISMA.A17** A reaction whose stoichiometry names a confined sorbent: `construct_unavailable`, construct
  `reaction:confined_sorbent`, at validation, naming reaction and component.
- **PRISMA.A18** A set with validity T ∈ [273.15, 473.15] K: evaluation at 393.15 K succeeds; at 500 K the flash is
  refused `out_of_domain` with what = temperature, value 500 K, the range's ends.
- **PRISMA.A19** `isotherm_parameter_invalid(<set>, <key>, <property>)` for each of: q_sat = 0, b_ref = −1e-5,
  T_ref = 0, an `isotherm_*` entry indexed on the sorbent alone as adsorbate; a valid set passes. A set naming an
  adsorbate the method lacks is `parameter_set_component_missing` (existing).
- **PRISMA.A20** A dormant sorbent with the production model: Q8.A7 C2 holds (phase inactive, no stability record).
- **PRISMA.A28** (section 8, ruling on DECISION PRISMA-WO2-3) TP of F4's feed at 150 K, and PH F4 on the box (150, 1500)
  K, are `construct_unavailable(flash_face:adsorbed_alone, design-lane)`.
- **PRISMA.A21** (WO4) `scripts/prisma_extract.py --check` passes: the extract's bytes match, `SOURCE.json` carries
  each archive's SHA-256 and the Zenodo md5 above (the md5 is verified against the archive when it is present), and the
  rights register has the Zenodo row. Until WO4 runs, A21 is **blocked**, not passed.

## 8. Unsupported paths, findings and open questions

**What an implementation reports when it cannot.** Every path in 1.1's "to 0.8" list that a user can reach in 0.7 is
a typed refusal (A15-A17) or `out_of_domain` (A18); none returns a number. Specifically: an isotherm kind other than
`langmuir-iast-v1` in a method description is `construct_unavailable` with construct `isotherm:<kind>`; a
`SOLID(model=<id>)` without a confined component stays refused as now (`test_solid_solution_refused`).

- An adsorbed-only state (the slot holds the whole feed; no gas forms when the gas trial's tangent-plane distance
  against the slot's fugacities is ≥ 0, for an ideal gas Σ_i f_i ≤ P) is a TP outcome that 0.7 does not compute: TP is
  refused `construct_unavailable(flash_face:adsorbed_alone, design-lane)`, and PH is refused the same way when a box
  end is such a state. A12 runs on the T box [200, 1500] K. **PRISMA.A28** TP of F4's feed at 150 K, and PH F4 on the
  box (150, 1500) K, are that refusal. To 0.8: when no fluid slot is left, the stability test takes the adsorbed
  slot's ln f as the gas trial's reference, and PH's bracket accepts a gas-absent box end. (Ruling on DECISION
  PRISMA-WO2-3, PRISMA review question 3.)
- **F1 (finding, needs a fact).** The Zenodo download was refused in this session: Zenodo answered 403 ("unusual
  traffic") to the default client, and the permission layer refused the retry and a WebFetch. The deposit's metadata
  (licence `cc-by-4.0`, published 2024-05-22, md5 per file) was read once and is recorded in `prisma_0_8`. **Default:**
  WO4 runs on the workstation where the orchestrator or the user can approve the download; nothing gated in 0.7 waits
  for it.
- **Q1 (needs the user's preference).** 0.7 scope. A: as registered (phase model, TP/PH flash, records; cycle and KPIs
  in 0.8). B: A plus dual-site Langmuir now (adds a nested root and a loading-dependent heat; one more design pass).
  C: A plus the TSA-dry cycle now (two new unit kinds and the extract; a design pass and a 0.7 slip). **Default A.**
- **Q2 (needs a fact).** Can a `SOLID` phase model of a composed method read the method's `h_ig` and `s_ig` of the
  adsorbates (ADR 0063:20, `ig` state) without a new interface? Settled by WO1's premise check (one grep and one
  call). **Default:** yes through the method's `ig` evaluation; if not, WO1 stops and reports, and section 9.3's
  amendment carries the interface.
- **Q3 (needs a fact).** The Zenodo KPI units (spec_heat MJ/mol, working capacity mol/kg; scoping §5, inferred). WO4
  settles them by the stated cross-check (spec_heat × 1000/44.0095 = spec_heat_tot in GJ/t at every row of the three
  materials). **Default:** inferred units, reported, not gated.
- **Q4 (needs the user's preference; asked only if the user wants it).** A `kg`-basis sorbent (activated carbon,
  supported amines, no formula unit). **Default:** refused in 0.7 (A16); 0.8 design pass if a user needs it.

## 9. Proposed ADR text (Status: Proposed; one card for 9.1 to 9.4 and Q1)

Amendment numbers are the next free ones at acceptance (wp/X11 and wp/X17 propose amendments to 0061 and 0063).

### 9.1 ADR 0064 Amendment (PrISMa, 0.7): the adsorbed phase model — Status: Proposed

*Decision.* D1 gains: "An active adsorbed slot `SOLID(model=<id>)` takes TP and PH; PS, TV, PBETA and TBETA stay
refused `construct_unavailable`. Its phase model gives ln f for every component of its support: for an adsorbate the
fugacity of the gas in equilibrium with its loadings; for the confined sorbent ln f_s = v̂_s (P − P°)/(RT) − M_s ψ,
ψ the reduced spreading pressure, so that Σ n ln f is the slot's Gibbs energy over RT and Gibbs-Duhem holds over the
whole support. Outside the isotherm's domain the root is absent." D2 is unchanged (Q8.R7: no trial). *Alternatives
rejected:* the sorbent's ln f constant (breaks Gibbs-Duhem, so the TP Gibbs descent minimises the wrong function);
extended Langmuir at unequal capacities (no Gibbs energy); refusing PH (no heater or flash energy balance with a
sorbent, which every TSA step needs). *Affected requirements:* Q8.R7, Q8.A7 (now also on the production model).
*Migration:* the `construct_unavailable` refusal for PH with an adsorbed slot is lifted (`multiphase.py:957, :1424`;
`tests/f5/test_adsorbed.py`'s refusal parametrisation loses PH); no released number, hash or replay moves (no released
case carries a sorbent); F0 unchanged. *Acceptance evidence:* exit test E-F5-13 = PRISMA.A1-A15, A18, A20 on
`wp/PRISMA`, CI green, F0.

### 9.2 ADR 0062 Amendment (PrISMa): the sorbent's amount basis — Status: Proposed

*Decision.* A component confined to an adsorbed phase has `amount_basis: mol` with the formula unit's molar mass; a
`kg`-basis one is refused `construct_unavailable(sorbent_basis:kg)` in 0.7. *Alternative rejected:* `kg` basis now
(mixes amount kinds inside one slot's n_tot, h and v̂; ADR 0064 D1's rows assume one kind). *Affected:* Q7.R1's NC
rule gains this exception for stoichiometric frameworks. *Migration:* none. *Evidence:* A11, A16.

### 9.3 ADR 0063 Amendment (PrISMa): composition of an isotherm phase model — Status: Proposed

*Decision.* A method may compose a `SOLID(model=<id>)` phase model of kind `langmuir-iast-v1` whose parameters are one
`parameter_set` (ADR 0061:10); the model reads the method's ideal-gas `h_ig`, `s_ig` of each adsorbate (Q2.R9 (b))
and the sorbent record's constants. Other isotherm kinds are `construct_unavailable(isotherm:<kind>)`. *Migration:*
none. *Evidence:* A1-A8, A18.

### 9.4 ADR 0061 Amendment (PrISMa): isotherm entries, sorbent record, the Zenodo source — Status: Proposed

*Decision.* Section 1.4's property names and rules; the catalogue code `isotherm_parameter_invalid(<set>, <key>,
<property>)` (records.yaml); the rights-register row for `zenodo.11244258` (CC-BY-4.0, conditions = attribution).
*Migration:* one new code in `released-codes.txt` at release. *Evidence:* A19, A21.

## 10. What this does not establish

- **Nothing here validates against PrISMa.** Every gated number is synthetic and checks that the implementation computes
  the registered model correctly (numerical verification). Agreement of a Langmuir-IAST fit with PrISMa's GCMC
  isotherms, or of any OpenFlowsheet cycle with PrISMa's KPIs, is 0.8 work and will be a reported comparison against
  CC-BY data, not a validation of either model against experiment.
- The numbers in `prisma_0_8` come from the scoping digest, inspected 2026-10-27 without a file hash; they may not be
  cited as evidence until WO4 re-takes them from the hashed extract.
- Single-site Langmuir is no claim about real CO2/N2 adsorption on any material; parameter sets NE and EQ are not fits.
- The steady-state reading of the cycle (1.1) is a design judgement, not a derivation; 0.8's registration must show it
  reproduces at least one PrISMa KPI before it is relied on.
- IAST's accuracy for real mixtures, excess versus absolute loading, and the heat of adsorption's loading dependence
  are outside this model and are not tested.
- s and v are asserted at the phase-model level only; no PS or TV flash with a sorbent is claimed.

## 11. Work orders (branch `wp/PRISMA`; one `reviewer` pass after WO2, before the merge)

| WO | Lane | Files | Assertions | Acceptance |
| --- | --- | --- | --- | --- |
| WO1 isotherm phase model | Opus | `src/openflowsheet/methods/isotherm.py` (new), its registration in the method composition (ADR 0063), `tests/prisma/test_isotherm_model.py` | A1-A8, A18 (model side) | all listed assertions at section 6's tolerances against `benchmarks/prisma/reference.json`; premise check Q2 first; measured worst errors logged in `docs/PRISMA_DECISIONS.md` |
| WO2 flash with sorbent at PH | Opus | `src/openflowsheet/phase/multiphase.py` (lift PH at :957, :1424), `tests/f5/test_adsorbed.py`, `tests/prisma/test_prisma_flash.py`, an ideal-gas + isotherm test face | A9-A15, A20 | listed assertions; `tests/f5/`, surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and F0 pass; the wall time of one PH point with the slot against one TP point measured and logged (no gate in 0.7) |
| WO3 records and refusals | Sonnet | record validation for `isotherm_*` entries and the sorbent; `messages/catalogue/records.yaml` (`isotherm_parameter_invalid`); refusals A16, A17; property-name mapping DECISION | A16, A17, A19 | listed assertions; catalogue tests pass |
| WO4 Zenodo extract | Sonnet, workstation, download approved | `benchmarks/prisma/zenodo/` (rows of 1.4), `SOURCE.json`, `scripts/prisma_extract.py --check`, rights row | A21, Q3 | `--check` passes; SHA-256 and md5 recorded; units cross-check result logged |
| WO5 docs and evidence | Sonnet | user page "Adsorbed phase" (one example: F2 as a `std.flash`), `evidence/PRISMA/<commit>/manifest.json` with the harvest step of `docs/LINE07_RULES.md` | none | docs build; harvest tests pass |

Order: WO1, then WO2; WO3 beside WO1; WO4 whenever approved; WO5 last. The generator's `--check` runs in every WO's
acceptance.

## 12. Register entries proposed

R-1111 (1.1, scope and the cycle ruling), R-1112 (1.2, semantics and the sorbent's fugacity), R-1113 (1.3, enthalpy
and PH), R-1114 (1.4, records and rights), R-1115 (1.5 and 6, validity and tolerances), R-1116 (8 F1, the extract is a
workstation work order); text in `docs/decision-register.md`.

## 13. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/prisma_reference.py --check   # about 30 s

mpmath 1.3.0 and scipy 1.15.3 (main's venv). The JSON is written with sorted keys and Python's shortest float repr;
`floors_bound` stores powers of ten so that a platform's libm cannot move a byte.

## 14. Rulings R1 (build-lane questions of WO1 and WO3)

Design lane, `specifier`, LINE07-PRISMA-R1 (2026-12-17; base f394974c). Answers DECISION PRISMA-WO1-2 (a) to (c)
and the five questions WO3 stopped on. Authority: sections 1 to 13 and the accepted amendments (ADR 0064 Amendment
8, ADR 0062 PRISMA-A2, ADR 0063 PRISMA-A3, ADR 0061 Amendment 2). Two rulings need text beyond them (14.8); the build
lane proceeds on these rulings and the branch's merge waits for that card. **This section supersedes** section 1.4's
"phase = `SOLID(model=<id>)`" and its sentence leaving the sorbent's property names to a build-lane mapping; nothing
else above changes. Codes and pointers marked *measured* were taken at f394974c with `records.validate` on the F3
fixture `parameter-set-maximal` with one entry changed.

### 14.1 R1-0: the sorbent in the composition (conventions, `_temperature_box`, `_kij`)

**Binding.** A substream's lock composes an isotherm phase model when it matches an *isotherm set*: a
`parameter_set` with at least one `isotherm_*` entry. Its sorbent is the component matched (ADR 0061 D5, the lock's
own matching by record SHA or InChIKey) to the single index of its `isotherm_t_ref` entry; its adsorbates are the
components matched to the second index of its other entries. The model is `SOLID(model=<the set record's id>)` of kind
`langmuir-iast-v1` (record ids, `^[A-Za-z0-9][A-Za-z0-9_.:-]*$`, fit `labels._RENDERED`). In 0.7 a substream has at
most one isotherm set; a second is `construct_unavailable(isotherm_set:several:<substream>, design-lane)`. Only a
native method composes it (`cubic.pr-v1`); a delegating method keeps refusing a set it does not read
(`records_not_delegable`, unchanged). A set reaches a substream when any of its keys matches one of the substream's
components; it binds there only when its `isotherm_t_ref` key matches a component of that substream, and is otherwise
passed over, except that a non-`isotherm_*` entry in an isotherm set is `records_not_delegable(<method>, <substream>)`
on every substream the set reaches. The adsorbates are the substream's components matched to the second index; an
adsorbate key that matches none is passed over. A bound set with no adsorbate in the substream is
`records_not_delegable`. A27's equality clause may run on any admitted revision whose substream holds the sorbent and
at least one adsorbate. (PRISMA review, question 5.)

**Partition** in `compose_native` (`methods/native.py:279`): the sorbent's record goes to `IsothermParameters`
(`molar_mass`, and `solid_cp`, `solid_density` in its anchor phase, 14.4); every other substream record is a fluid
record, and only fluid records reach `factory.parameters`, `_kij` and `_temperature_box`. The provider's `components`
are the substream's in substream order, sorbent included; its evaluator is `AdsorbedMethod(components, fluid face,
[LangmuirIast])`; `describe_method().phase_models` is `AdsorbedMethod.phase_model_supports()`, so `FLUID` holds the
fluid components, `SOLID(model=<id>)` holds `LangmuirIast.support`, and `phase.labels.confined_components` gives
exactly the sorbent.

**`_temperature_box`** (`native.py:398`) stays the intersection of the fluid records' `ideal_gas_cp` validity (the
adsorbates are among them, so h_ig is inside its range). The set's `validity` is not intersected into
`_temperature_box`: it is the model's own `out_of_domain` when the slot is evaluated (DECISION PRISMA-WO1-5, A18).
PH's bracket, which evaluates the slot at the box ends, uses the box intersected with the validity of each active
isotherm model (review M2, DECISION LINE07-PRISMA-REV-1). *Rejected:* intersecting the validity into
`_temperature_box` (refuses states with a dormant sorbent whose slot is never evaluated).

**`_kij`** (`native.py:367`) reads the non-isotherm sets only, as today. An isotherm set with an entry that is not
`isotherm_*`, and a `cubic.pr_kij` entry with an index matched to the sorbent, are `records_not_delegable(<method>,
<substream>)`, the existing code for a set the method does not read. *Rejected:* passing over a sorbent k_ij (silence
for a mis-keyed set).

**Reference state.** The sorbent's native datum in a composition is zero: h_s(T°) = s_s(T°) = 0 in section 2.4's H
and S. Its formation enters once, through `convention.shifts` (`methods/convention.py:149`), as every other
component's does. The composition's `AnchorEvaluator` answers for the sorbent `phases(sorbent) = (a,)`, with a its
record's `anchor_phase`, which must be the `s:<form>` carrying both `solid_cp` and `solid_density` (else
`records_not_delegable`), and `evaluate(sorbent, a)` = the model's own pure-framework value at (T°, P°),
`AnchorValue(h_s^0(T°) + v̂_s (P° − P°), s_s^0(T°))`, which is (0.0, 0.0) exactly; for every other component it
answers as `CubicAnchors` (`methods/cubic_pr.py:487`). D4 then gives Δ_s = Δf h°_s(a) and Δˢ_s = s°_s(a), or Q2.R4's
0 with the notice `entropy_datum(<sorbent>)` when the record has no formation. On ELEMENTAL-ref-v1 this is section
1.2's "formation values when present, else 0", read as the shifted values. `IsothermParameters.sorbent_h_ref` and
`sorbent_s_ref` (`methods/isotherm.py:123-124`) are removed in the wiring commit, with the two arguments at
`tests/prisma/test_isotherm_model.py:107-108` (both 0.0 in `reference.json`): a second entry point for a datum is how
it gets counted twice. No reference value moves. *Rejected:* baking the formation into the model and reporting it as
the anchor value (totals agree, but the datum lives in two places and `shifts` reports Δ_s = 0 for a sorbent that has
formation data); a bridge (no method evaluates a sorbent in another phase).

**Identity.** `isotherm.py` computes the slot, so it joins `cubic.pr-v1`'s implementation modules and the method's
self_sha256 moves. `cubic.pr-v1` is in no released registry (*measured*: absent from `v0.6.0`'s
`registry/builtin/methods.json`), so every pin it moves is re-pinned in the same commit with its reason (pre-1.0
policy). F0 is expected unchanged; a move of F0 is a STOP. A composition without an isotherm set is unchanged bitwise.
Assertions PRISMA.A22, A23.

### 14.2 R1-1: the phase of `isotherm_*` entries

**`phase: null`** on every `isotherm_*` entry. Record phase tokens are `ig|aq|l|s:<form>` (ADR 0061 D3,
`$defs/phase`), and the model id is a composition name that a record cannot know. Precedent: `wilson_lambda`, a
liquid-phase parameter stored with phase null. The key (property, null, indices) then admits one value per
(sorbent, adsorbate) pair. *Rejected:* widening `$defs/phase` with `SOLID(model=<id>)` (a frozen-schema change for a
name owned by the method side); the sorbent's `s:<form>` (claims a property of the pure framework, and two forms would
admit two values for one pair). *Measured:* phase `SOLID(model=x)` is `record_schema_invalid(/entries/<i>/phase)` by
the schema, and `s:MOF` on a core id whose row says null is the same code and pointer by the core table
(`records/validate.py:323`). Card sentence 14.8 (b). Assertion PRISMA.A24.

### 14.3 R1-2: quantity kinds

Section 9.2 does not cover them, and a namespace does not avoid them: every constant entry needs a registered kind
(`_form_errors` calls `_si`, `records/validate.py:284`); *measured:* `isotherm.q_sat` with kind `specific_amount` is
`record_unit_invalid(/entries/0)` today. ADR 0062 D1 gains three kinds, additively as X17-A1 added four:

| Kind | SI unit | Dimension (L, M, t, Θ, N, I, J) | Exclusive lower bound | Used by |
| --- | --- | --- | --- | --- |
| `specific_amount` | `mol/kg` | (0, −1, 0, 0, 1, 0, 0) | none | `isotherm_q_sat` (IUPAC's "specific amount adsorbed") |
| `reciprocal_pressure` | `1/Pa` | (1, −1, 2, 0, 0, 0, 0) | none | `isotherm_b_ref` |
| `mass_density` | `kg/m3` | (−3, 1, 0, 0, 0, 0, 0) | 0 | `solid_density` |

q_sat > 0 and b_ref > 0 are the set's rules (14.4), not the kinds', as for `pressure`. Q stays `molar_enthalpy`,
T_ref `temperature`, c_p `molar_heat_capacity`. Rows go into `schemas/units.json`, the three tables of
`units/__init__.py` and the kind enum of `schemas/quantity.schema.json` (agreement tests
`tests/test_schemas_p01.py::test_units_json_and_the_python_table_agree` and
`::test_quantity_schema_kind_enum_matches_the_unit_table`). That enum is served, so the served MCP tool list
moves; register it with a `without_prisma` link as F2 and X17 did. X17-A1 edits the same tables on `wp/X17`; the second to merge rebases.
*Rejected:* existing kinds by reparametrising: q_sat per formula unit ties the set to one record's formula unit (the
confusion N5 measures at 13 %); 1/b in Pa renames the accepted `isotherm_b_ref`; density as `molar_volume` rewrites
section 1.4's accepted "density kg/m3" and turns a published value into a transformed one. Card sentence 14.8 (a).
Assertion PRISMA.A26.

### 14.4 R1-3: core ids, not namespaced ids

Parameter-set core ids, `CORE_PROPERTIES["parameter_set"]` (`records/model.py:83`); ADR 0061 Amendment 2 adopts these
names, which is D4's "additive amendment":

| Id | Form | Kind | Phase | Indices | Value |
| --- | --- | --- | --- | --- | --- |
| `isotherm_q_sat` | constant | `specific_amount` | null | [sorbent, adsorbate] | finite, > 0 |
| `isotherm_b_ref` | constant | `reciprocal_pressure` | null | [sorbent, adsorbate] | finite, > 0 |
| `isotherm_q` | constant | `molar_enthalpy` | null | [sorbent, adsorbate] | finite, any sign |
| `isotherm_t_ref` | constant | `temperature` | null | [sorbent] | finite, > 0 |

Component core ids, new (card sentence 14.8 (b)):

| Id | Form | Kind | Phase | Meaning |
| --- | --- | --- | --- | --- |
| `solid_cp` | constant | `molar_heat_capacity` | class `s:` (any `s:<form>`) | J/(mol K) per formula unit |
| `solid_density` | constant | `mass_density` | class `s:` | kg/m3 of the crystal |

`CoreProperty.phase` gains the value `"s:"` (`PHASE_CLASSES[-1]`), meaning the class: `_core_errors` compares by
`phase_class` for such a row and exactly otherwise. With these entries and no formation, D6 step 3 derives the anchor
`s:<form>`, with no `anchor_defaulted`.

**Set structure** (record validation, `_set_errors`, for a set with any `isotherm_*` entry). Each breach is
`isotherm_parameter_invalid(<set id>, <key>, <property>)`, entries taken in normalised order:
(i) exactly one `isotherm_t_ref`, with one index s (the sorbent) and a value > 0; when it is missing, key = the first
index of the first `isotherm_*` entry; a second one names its own index;
(ii) every other `isotherm_*` entry has indices [s, a] with a ≠ s; else key = its last index;
(iii) each adsorbate a has all three of q_sat, b_ref and q; property = the first one missing in table order;
(iv) the values of the table above (key a, or s for T_ref);
(v) no `isotherm_*` entry carries its own `validity` (the set's is the domain, 1.5);
(vi) the set's `validity` names `T` only; another variable is the existing `validity_range_invalid(/validity,
<variable>)` (the generic set rule admits `P`).
*Rejected:* `isotherm.*` namespaced ids. X17's precedent served another need: X11 owns transport core ids in 0.8 and
X17 must not move component record SHAs. Here the sorbent record is new, Amendment 2 already adopts core-syntax
names, `solid_cp` and `solid_density` belong to every solid (F6's too), and moving a namespace to core later renames
entries and moves every SHA that carries them. Assertions PRISMA.A24, A25.

### 14.5 R1-4: construct strings for A16 and A17

`construct_unavailable` keeps its two params; the names go inside `construct`, after a fixed prefix, as in
`flash_face:<spec>:adsorbed`:
- **A16:** `construct_unavailable(sorbent_basis:kg:<component id>, design-lane)`, once per confined component whose
  record has `amount_basis: kg`; the id is the revision's `component_set` id.
- **A17:** `construct_unavailable(reaction:confined_sorbent:<reaction_set id>/<reaction id>/<component id>,
  design-lane)`, once per (reaction, confined component in its stoichiometry, any coefficient). Reaction ids are unique
  only within their set (`revision_v2/validate.py:176`); `/` is outside the uid alphabet, so the three ids split
  unambiguously.
- **Foundation `design-lane`:** both are 0.8 design passes (1.1), like the adsorbed-slot refusals A15 keeps. Not `F4`:
  `v2_admission` drops F2's `construct_unavailable(<c>, F4)` as previews on the compiled branch (`_f4_preview`,
  `application/validation.py:595`), so the revision would be admitted. Not `F5`: F5 is in this version.
*Rejected:* a new catalogue code with a component slot (a released code for two 0.8 placeholders); the bare
`sorbent_basis:kg` (names no component, which A16 requires). Assertion PRISMA.A27.

### 14.6 R1-5: where `confined` comes from

**From the records, at validation.** On `v2_admission`'s compiled branch, beside
`units_v2.binding.with_record_components` (`units_v2/binding.py:167`; the same record-stack reads and the same
`data_unavailable` skip), `ValidationContext.confined` is the set of sorbents of the isotherm sets listed in
`component_set.parameter_sets`, each `isotherm_t_ref` key matched to a component by the lock's D5 matching (one
function, reused). The A16 rule (a confined component whose facts say `kg`) and the A17 rule (in `reactions()`,
`revision_v2/validate.py:212`) are F2 errors. A populated `confined` also makes the existing
`solid_role_conflict(<sorbent>)` (`revision_v2/validate.py:261`) live, as Q8.R2 intends. *Rejected:*
`phase.labels.confined_components` of a method composed at validation (validation composes nothing today, and a
`kg`-basis sorbent fails composition for want of a molar mass before its confinement is known, so A16 could never be
emitted); a revision member listing confined components (a second statement of what the set states, free to disagree
with it). Under R1-0 the composed description holds the same set; PRISMA.A27 asserts the equality.

### 14.7 Assertions added

Every expectation below is a code, a string or an exact float, except A22's one tolerance.

- **PRISMA.A22** (R1-0, convention) `cubic.pr-v1` composed on ELEMENTAL-ref-v1 over {CO2, N2, S1} with set NE:
  `describe_method().anchors["S1"] == ("s:crystal", AnchorValue(0.0, 0.0))` exactly. S1 without formation:
  `shifts["S1"] == 0.0`, `entropy_shifts["S1"] == 0.0`, notice `entropy_datum(S1)`. S1 with formation in `s:crystal`
  h = −1.0e6 J/mol, s = 200 J/(mol K): `shifts["S1"] == -1.0e6`, `entropy_shifts["S1"] == 200.0` exactly, and at M1-M8
  the slot's shifted H with that formation minus H without it equals n_S·(−1.0e6) within **1e-12 relative**.
  Floor: a binary64 replica of `shift_flow`'s operation order at M1-M8 with Δf h° ∈ {−1e6, −2.5e6, 3.3e5} errs by at
  most 1.2e-16 relative (*measured* this pass), margin ≥ 8e3; the defects it catches (sorbent shift dropped, or
  counted twice through the removed fields) err by 1.
- **PRISMA.A23** (R1-0, partition) Same composition: provider `components` in substream order with S1;
  `phase_models` = (`FLUID` over {CO2, N2}, `SOLID(model=<set id>)` over S1's support);
  `confined_components(...) == ("S1",)`; `capabilities.domain["T"]` equals the fluid records' `ideal_gas_cp` box with
  the set's validity [273.15, 473.15] present; a `cubic.pr_kij` CO2-N2 set beside NE is read. `records_not_delegable`
  for (a) a `cubic.pr_kij` entry inside the isotherm set, (b) a `cubic.pr_kij` entry indexed on S1, (c) S1 without
  `solid_density` in its anchor phase; `construct_unavailable(isotherm_set:several:<substream>, design-lane)` for two
  isotherm sets. Control: at f394974c the same call is `records_not_delegable` (`parameters_from_records` refuses S1).
  Every existing `cubic.pr-v1` test passes unchanged (the no-isotherm path, bitwise).
- **PRISMA.A24** (R1-1, R1-3, records) S1 as a record (`synthetic: true`, `amount_basis: mol`, `molar_mass` 0.125
  kg/mol, `charge: 0`, `elements: null`, `solid_cp` 112.5 J/(mol K) and `solid_density` 1500 kg/m3 on `s:crystal`)
  registers with no error and anchor `s:crystal`, no `anchor_defaulted`. Set NE (S1, CO2, N2; phase null) registers
  with no error. With i the entry's index in the normalised record: `solid_cp` on `ig` or null, and an `isotherm_*`
  entry on `s:crystal` or `SOLID(model=x)`, are `record_schema_invalid(/entries/<i>/phase)`; `isotherm_q_sat` with kind
  `dimensionless`, or with unit `mol/g`, is `record_unit_invalid(/entries/<i>)`. Control (*measured* at f394974c): an
  `isotherm_q_sat` entry is `record_schema_invalid(/entries/<i>/property)` today.
- **PRISMA.A25** (R1-3, set structure; extends A19) One case per rule (i) to (vi) of 14.4 with its exact code and
  params; set NE passes.
- **PRISMA.A26** (R1-2, kinds) `KINDS`, `KIND_SI_UNITS`, `KIND_LOWER_BOUNDS_EXCLUSIVE` and `schemas/units.json` carry
  14.3's three rows exactly and `tests/test_schemas_p01.py` passes; the served-list move is registered, and
  `without_prisma` restores the previous digest exactly.
- **PRISMA.A27** (R1-4, R1-5, validation) Through `v2_admission(revision, records)`: a revision over {CO2, N2, S1}
  with set NE and one `std.flash` has `confined == {"S1"}`, equal to `set(confined_components(...))` of its composed
  method, and carries neither refusal below. S1 with `amount_basis: kg` (fed by mass): outcome `refused`, refusals
  contain `construct_unavailable(sorbent_basis:kg:S1, design-lane)`. Reaction `r1` of set `rs` naming S1: refusals
  contain `construct_unavailable(reaction:confined_sorbent:rs/r1/S1, design-lane)`. Controls: both revisions without
  NE in `parameter_sets` carry neither refusal (an empty `confined` cannot pass this); S1 in a `solid` substream gives
  `solid_role_conflict(S1)`.

Work orders: A24 to A26 and A27 without its equality clause are WO3's (with R1-5's `confined` source); A22, A23,
A27's equality clause and the wiring of R1-0 go to a WO after WO2 (or WO2's second part), since WO5's compiled
`std.flash` example needs them.

### 14.8 ADR text that needs a card (one card for both)

- **(a) ADR 0062, Amendment PRISMA-A2, appended:** "D1 gains three quantity kinds (additive): `specific_amount`
  `mol/kg` (0,−1,0,0,1,0,0), `reciprocal_pressure` `1/Pa` (1,−1,2,0,0,0,0), `mass_density` `kg/m3` (−3,1,0,0,0,0,0);
  exclusive lower bounds none, none and 0."
- **(b) ADR 0061, Amendment 2, appended:** "Isotherm entries carry `phase: null` (D3's tokens do not include
  `SOLID(model=<id>)`; registration section 14 corrects section 1.4). The core component ids gain `solid_cp`
  (constant, `molar_heat_capacity`) and `solid_density` (constant, `mass_density`), each on a phase of the
  `s:<form>` class."

R1-0, R1-4, R1-5 and the four parameter-set core ids are inside the accepted text.

### 14.9 Open, not ruled here (each with a default)

- **WO1-F1** (A3's margin at M2, column S; *needs a ruling*, the fact is measured: 5.0e-11 against 1e-10). Not in
  this brief. Default: WO1's reading, the column's scale is max(largest |n_k ∂ln f_k/∂n_j|, 1); ruled in the
  package's `reviewer` round.
- **`isotherm:<kind>`'s foundation** (WO1 wrote `F5`; *design consistency*). Default: `design-lane` in the wiring
  commit, for 14.5's reason (F5 is in this version); unreleased, so no released byte moves.
- **A22's floor in the generator** (*needs a fact from the implementation*). This pass commits section 14 alone, so
  the replica floor is not a generator claim. Default: the wiring WO logs its measured worst in
  `docs/PRISMA_DECISIONS.md`; the generator gains it as claim C12 at its next change.

### 14.10 What this section does not establish

- No new science: these rulings are records, composition and refusal plumbing for the model of sections 1 and 2.
  Section 10 stands unchanged.
- The data-driven binding (one isotherm set per substream, native methods only) is the 0.7 reading of PRISMA-A3, not
  a design for several sorbents, other isotherm kinds or delegating methods.
- The record route and the composed description agree on the registered fixtures (A27); that is not a proof for
  every lock.
- A22's floor comes from a replica of `shift_flow`'s operation order, not from the implementation.
- The kind names are this repository's; `specific_amount` follows IUPAC's adsorption term, not a unit standard.
