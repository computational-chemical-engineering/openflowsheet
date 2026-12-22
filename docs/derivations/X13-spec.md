# X13: equilibrium (Gibbs) and kinetic reactors as `std.*` units

**BLOCKED (2026-12-22): do not build on this text.** The derivation check (`docs/reviews/X13-derivation-check.md`) found the basis choice, the line search on G and the least-G definition at (h, P) false. WO2 and WO3 wait for the correction (D08-X13-R2).

**Status:** specification, design lane (`specifier`), 2026-12-22, brief `docs/briefs/LINE07-D08-X13.md`. Not reviewed.
**Generator:** `docs/derivations/scripts/x13_reference.py` (model in `x13_kernel.py`), values in `x13_reference.json`,
`--check` recomputes byte for byte (about 2 min on one core). It imports nothing of `openflowsheet`.

## 0. Authority and scope

This document fixes the equations, the algorithm, the refusals and the acceptance numbers of four steady units on the
`h_mass` coordinate: `std.gibbs_reactor`, `std.equilibrium_reactor`, `std.cstr`, `std.pfr` (roadmap 0.8, X13). It fills
the conserved-basis slot of ADR 0064 D8 (Q3.R6). It is consistent with ADR 0011 D2 (total enthalpy on a formation
datum), ADR 0063 D4 and Q2.R1 to R10 (`ELEMENTAL-ref-v1`, third-law entropy), ADR 0064 D1 to D7, and ADR 0065 with
Amendment 9. The interface additions it needs are listed in section 8 as findings; an ADR must carry them, this document
does not change a frozen interface. Where this document and an accepted ADR disagree, the ADR holds.

Notation: C components, amounts n in mol/s, T° = 298.15 K, P° = 1e5 Pa, R = 8.31446261815324 J/(mol K). A bar over μ
means divided by RT: μ̄_i = g°_i(T)/(RT) + ln(x_i φ_i P/P°), with g°_i = h_ig,i − T s_ig,i of the pure ideal gas at P° on
`ELEMENTAL-ref-v1`. ln K_r = −Σ_c ν_cr g°_c/(RT). Q_r is the reaction quotient in fugacities f_c/P°.

## 1. First fact: which property methods carry a Gibbs reactor

It needs, for every component whose amount can change by reaction: h with a formation enthalpy, **s with an absolute
entropy**, and ln φ, all from one method. Read in the code at bb7d0fa7:

| Method | h, formation datum | s, S shift | ln φ | g° at T (`h_ig`, `s_ig`) | Carries a Gibbs reactor |
| --- | --- | --- | --- | --- | --- |
| `cubic.pr-v1` | yes | yes | yes | yes, both items | **the method does; the shipped records do not** |
| `composed.wilson-ig-v2` | yes | yes | yes | no: the items are not in its vocabulary | no |
| `composed.pr-c1-v1` | yes | **no `s`** | yes | no | never (Q2.R10 (a)) |
| `composed.iapws95-v1`, `composed.coolprop-heos-v1` | yes | yes | yes | no | no: one component, no reaction |

- **No shipped record has an absolute entropy.** The legacy importer writes every formation entry as `{phase: ig, h,
  s: null}` (`records/importers/legacy.py`, `formation`). `m01`, `l01` and `s10` have h only; `w3`, `x08`, `s05` and `s07`
  have no formation data. The record schema has the field (ADR 0061 D3, `formation[].s`), so a user's record can carry it.
- **The refusal exists and is never called.** `methods.convention.check_reaction(records, coefficients, reads="g")`
  raises `component_not_reaction_consistent(<c>)`; no module calls it. X13 is its first caller.
- **Upper temperature.** The only ideal-gas form is `cp_ig_poly4_theta`, valid 200 to 1000 K in the shipped records.
  Industrial reforming (1100 to 1200 K) is outside the domain and is refused by it (open question X13-Q2).

**Consequence.** In 0.8 the equilibrium units, and reversible kinetics, run on `cubic.pr-v1` with records that have s°.
Irreversible kinetics driven by partial pressure need only h and run on every multi-component method. The X13 records
(section 6.1) supply s° for H2, N2, NH3, CO, CO2, H2O, CH4, O2 and Ar. They are **new** records: adding s° to an existing
one would move its identity.

## 2. The equilibrium units

### 2.1 Units and rows

Both units: ports `inlet` (material, many), `outlet` (material, one), `duty` (energy); parameter `p_spec` (Pa); owned
`Q[duty]`. Inlet sums as `std.conversion_reactor`: n_I,c = Σ_k n_k,c, Ḣ_I = Σ_k ṁ_k ĥ_k.

State point `rx`: amounts `{port: inlet}`, specification (h `specific`, P), both read from `{port: outlet}`, conserved
basis (R, B) of 2.2, candidates the method's, outputs the amounts per phase. It is the state of least Gibbs energy among
all states with the conserved amounts of n_I, the pressure P_O and the enthalpy Ḣ(T, P_O, n) = ṁ(n) ĥ_O.

| Row | Equation | Kind |
| --- | --- | --- |
| `mole[<c>]` | n_O,c − Σ_p n_p,c(`rx`) = 0 | molar_flow |
| `rx_p` | P_O − p_spec = 0 | pressure |
| `rx_energy` | Q + Ḣ_I − ṁ_O ĥ_O = 0 | heat_rate |

That is C + 2 rows for n_O, P_O, ĥ_O, and Q is closed by one specification. **Adiabatic:** `{variable: <U>~Q[duty]}` = 0.
**T and P given:** `{derived: T}` on the outlet (sheet C3), and Q is then the duty. No row contains a heat of reaction:
Ḣ carries the formation enthalpies (ADR 0011 D2). The inlet pressures are not constrained, as in the conversion reactor.

`std.gibbs_reactor` has no `reactions` member: R is every reaction the element balances admit.
`std.equilibrium_reactor` declares `reactions: {multiplicity: "many"}`; R is the span of the referenced reactions, and
everything else is conserved. It adds an owned extent and a row per reaction:
`rx_extent[<r>]`: ξ_r − Σ_c L_rc (n_O,c − n_I,c) = 0, L = (NᵀN)⁻¹Nᵀ in exact rationals, N the C × |R| matrix of ν. The
reactions must be linearly independent (`reactions_dependent`). The certificate's check (3) then applies as it is.

Zero flow: form `reactor_dormant`, reactivation and `t_seed` exactly as `std.conversion_reactor` (Amendment 9-7);
extents are 0 there because `mole` and `rx_extent` are linear and homogeneous.

### 2.2 The conserved basis

For the Gibbs reactor, A is the element matrix (one row per element) and R = ker A; for the equilibrium reactor, R is
given and A is any rational basis of the left null space of N. The solver never uses A itself. It uses **B, the reduced row
echelon form of A over the reachable species S+ (2.3)**, with the pivot columns taken in the order of decreasing n_I,
ties by component order; all in exact rational arithmetic. The pivots are the **basis species**. Then:

- dependent element rows disappear (rank E = rank of A over S+), so no element matrix is ever singular;
- b = B n_I, computed exactly from the doubles of n_I (`fractions.Fraction`) and rounded once.

*Why not element amounts in floating point.* Feed CO = 1 and CO2 = 1e-20 mol/s with O2 in the list: the element amounts
are C = 1 + 1e-20 and O = 1 + 2e-20, both 1.0 in binary64. The oxygen excess, which decides CO2 and O2, is gone. With basis
species CO and O2 the second row is ½ CO2 + O2 = 5e-21, exact. Case EQ6 registers this, and the generator asserts that the
plain element form fails on it.

### 2.3 Which species can be present: S+

Let supp be the species with n_I,c > 0 (exactly). **Definition.** S+ = supp ∪ {i : some ν ∈ span R has ν_i > 0 and ν_j ≥ 0
for every j ∉ supp}.

**Theorem.** At equilibrium n_i > 0 for every i ∈ S+ and n_i = 0 exactly for every i ∉ S+.
*Proof.* (i) If i ∉ supp and n is feasible, then ν = n − n_I ∈ span R with ν_j = n_j ≥ 0 off supp; so n_i > 0 implies
i ∈ S+. (ii) For each i ∈ S+ \ supp take its ν; their sum, scaled small enough, added to n_I gives a feasible n* with
n*_i > 0 on all of S+ (species of supp stay positive for a small step). (iii) Let n be a feasible point with n_i = 0 for some
i ∈ S+. Along n + t(n* − n) the derivative of G/RT at t → 0⁺ contains (n*_i − 0) ln x_i → −∞, and every other term is
bounded or also → −∞, because ln φ_i is bounded for a cubic equation at a flowing phase. So n is not a minimum. ∎

Consequences, each a registered case: an **absent element** removes all its species; an **inert** (no ν touches it)
passes through; a species can be **forced to zero although every element is present** (feed pure CO, list CO, CO2, O2:
2 CO2 = 2 CO + O2 cannot run backwards without O2 or CO2). In that last case an element-potential code diverges
(λ_O → −∞), and no test on element amounts finds it. S+ depends only on the zero pattern of n_I, so it is structural:
it is fixed at the opening like a phase set, by a rational linear feasibility test per absent species.

### 2.4 Formulation chosen: potentials of the basis species, solved by the modified RAND step

**Choice.** Lagrange multipliers λ (one per row of B, equal to μ̄ of the basis species) with ln n as the species variable,
and the second-order "modified RAND" step for non-ideal phases.
**Sources:** White, Johnson and Dantzig, J. Chem. Phys. 28 (1958) 751 (RAND); Gordon and McBride, NASA RP-1311 (1994)
(the start and the step control); Smith and Missen, *Chemical Reaction Equilibrium Analysis* (Wiley 1982) (basis species);
Tsanas, Stenby and Yan, Ind. Eng. Chem. Res. 56 (2017) 11983, doi:10.1021/acs.iecr.7b02714 (several non-ideal phases).

**Why not reaction extents.** (1) n = n_I + N ξ loses traces: at VL3 nitrogen is 2.07e-11 of a 1 mol/s feed, and a
difference of doubles leaves it 5 digits; at 1e-17 none. ln n keeps full relative accuracy (measured below 1e-13).
(2) Positivity is built in, not imposed by step cuts. (3) The linear system has size E + π (π phases), independent of the
number of species. Extents stay right for kinetics (section 3), where they are the physical unknowns.

**Conditions** at fixed (T, P) and phases p = 1..π, over S+:
Σ_p B n_p = b, and μ̄_p = Bᵀ λ for every p. The second says at once that every reaction's affinity is 0 in each phase and that
fugacities are equal between phases.

**Step.** Let Φ_p,ij = ∂ ln φ_i/∂n_j, M̂_p = diag(1/n_p) + Φ_p, s_p = Σ_j Δn_p,j / n_p,tot. Linearising μ̄_p = Bᵀλ:
M̂_p Δn_p − s_p 1 = Bᵀλ − μ̄_p. By Gibbs-Duhem Φ_p n_p = 0, so M̂_p n_p = 1, hence M̂_p⁻¹ 1 = n_p and

  Δn_p = s_p n_p + M̂_p⁻¹ (Bᵀλ − μ̄_p).    (2.1)

Multiplying by 1ᵀ and using the symmetry of M̂_p gives n_pᵀ(Bᵀλ − μ̄_p) = 0. With the balances, the system for (λ, s) is

  [ Σ_p B M̂_p⁻¹ Bᵀ   B n_1 … B n_π ] [ λ ]   [ b − Σ_p B n_p + Σ_p B M̂_p⁻¹ μ̄_p ]
  [ (B n_p)ᵀ          0            ] [ s ] = [ n_pᵀ μ̄_p                         ]    (2.2)

It is solved after row and column equilibration (a trace element gives entries of its own size). The update is
ln n_p ← ln n_p + ω Δn_p/n_p. For an ideal phase M̂⁻¹ = diag(n) and (2.2) is the classical RAND/CEA system.

**Algorithm** (normative; its order is what the hard cases need):
1. *Ideal stage*, one phase, φ = 1, from n_i = u_i / |S+|, where u_i is the least b_e/B_ei over the rows (of B and of A)
   without negative entries on S+, or n_I,tot if none. Damping ω as NASA RP-1311 eqs. 3.1 to 3.3. Stop at
   max|Δ ln n| ≤ 1e-3. (From a uniform start a trace element costs one step per e-fold: about 60 steps for EQ5 and EQ6
   against 13 and 11.)
2. *Stability* of that composition n° on the real method (F5's trials). A witness opens a second phase: start from n° and
   0.2 n°_tot W. The test is rigorous at n°, since splitting n° at fixed total lowers G.
3. *Substitution*: at most 8 steps with φ updated and Φ = 0 in M̂. M̂ is then positive definite and the step descends. This
   stage is required: at VL3 Newton started directly does not converge, because the one-phase state is intrinsically
   unstable (M̂ indefinite).
4. *Newton* with Φ, to max|Δ ln n| ≤ 1e-12. At TP a step that raises G/RT after the balances hold is halved.
5. *Stability* at the result; add a slot at a witness, drop one below τ_β n_tot (ADR 0064 D1), and repeat from 3.

**Uniqueness.** For ideal phases G is convex on the feasible set, so the solution is the global minimum. For a non-ideal
method the claim is that of the stability test: local search (ADR 0064 D7).

### 2.5 Enthalpy specification and derivatives

At (h, P) the unknown T joins with the row Ḣ(T, P, n) − ṁ(n) ĥ_O = 0. A nested scalar solve or the bordered system
are both admitted; the converged state decides. Derivatives of the outputs come from the implicit-function theorem on (2.2):
differentiating the conditions with ∂μ̄_i/∂T = −h̄_i/(RT²) and ∂μ̄_i/∂P = v̄_i/(RT) gives the same matrix with right-hand side

  [ B dn_I + Σ_p B M̂_p⁻¹ m_p ; n_pᵀ m_p ],  m_p = (∂μ̄_p/∂T) dT + (∂μ̄_p/∂P) dP,    (2.3)

and dn_p = ds_p n_p + M̂_p⁻¹(Bᵀ dλ − m_p); the T column follows from the energy row. The columns of `rx` in n_I have rank E
at fixed (T, P): that is correct, not a defect. A component j ∉ supp has the zero column, and the zero pattern of n_I is
compared at closure; if it changed, the point is reopened and the reopening recorded.

### 2.6 Phases

- *Slot limit.* At TP at most E phases, otherwise E + 1, with E = rank B. This replaces "C" in ADR 0064 D1 for a point
  with R ≠ ∅ (the phase rule with C − E independent reactions). A single isomerisation (E = 1) at TP is one phase.
- *Stability test unchanged.* At equilibrium the tangent plane over species is μ̄ = Bᵀλ, the same plane F5's test uses at
  composition n_p. So F5's `stability()` at the equilibrium composition is the exact test of the reacting system, over S+.
- *The signature* of `rx` is an ordinary `phase_set` coordinate (ADR 0064 D3). The outlet connection's own flash at
  (n_O, ĥ_O, P_O) must give the same phases; that is assertion A14, not a new row.

### 2.7 Traces and underflow

ln n_i is the working variable, so no floor is applied. A result below 2.2250738585072014e-308 (the least normal double)
is returned as +0.0 with the notice `trace_underflow(<instance>, <c>)`. Relative accuracy of traces is claimed for the
point `rx`. On the connection, n_O is accurate to the row tolerance of `mole` (absolute); no relative claim is made there.

## 3. Kinetic units

### 3.1 Rate laws

Today the data model admits a `kinetics` envelope `{kind, version, …}` on a reaction set (ADR 0062 D5, D11), registers no
kind, and refuses every set that has one. X13 registers one kind, **`power_law` 1.0.0**, whose body is per reaction r:

`{k_ref: Quantity, T_ref: Quantity, E_a: Quantity, orders: {<c>: number}, reversible: bool}`, and per set
`driving: "partial_pressure" | "fugacity" | "concentration"`.

With a_c = x_c P/P°, x_c φ_c P/P°, or (x_c/v)/(1 mol/m³), and k(T) = k_ref exp(−(E_a/R)(1/T − 1/T_ref)):

- irreversible: r = k Π_c a_c^α_c;
- reversible: **r = k (Π_c a_c^α_c − K⁻¹ Π_c a_c^(α_c + ν_c))**, K from the method's g°.    (3.1)

Because every a is dimensionless, k_ref always has the kind mol/(m³ s), whatever the orders. Then r = k Π a^α (1 − Q/K), so r
is zero exactly where the affinity ln(K/Q) is zero and has its sign: r · ln(K/Q) ≥ 0 by construction. (3.1) is written as a
difference because the product form is 0·∞ when a reactant is absent.

Rules (refusals in section 5): each order is 0 or ≥ 1; for a reversible reaction each reverse order α_c + ν_c is 0 or ≥ 1; and
`reversible` requires `driving: fugacity`. With another driving force the zero of the rate would not be the equilibrium of
the method, and a long reactor would not agree with the Gibbs reactor. Between 0 and 1 the derivative at an absent
component is infinite. Rates are per reactor volume; a rate per catalyst mass is multiplied by the bulk density by the user.

### 3.2 `std.cstr`

Ports, `p_spec` and `Q` as 2.1; parameter `volume` (m³); `reactions: many`, owned ξ_r. Point `rx`: PH at the outlet
(n_O, ĥ_O, P_O), one phase. Rows: `rate[<r>]`: ξ_r − V r_r(T, P_O, n_O) = 0; `mole[<c>]`: n_O,c − n_I,c − Σ_r ν_cr ξ_r = 0;
`rx_p`; `rx_energy`. Dependent reactions are allowed: the rates fix each extent. Two active slots at `rx` are refused
(`reaction_phase_ambiguous`): which phase reacts, and in what volume, is not in the model. Zero flow: form
`reactor_dormant` also swaps every `rate[<r>]` for ξ_r − 0 = 0, since a rate at a dormant point is undefined.

**Several steady states exist** (KC3 has three). The default start is the inlet state with ξ = 0; Newton in
ξ from there reaches the least converted state of KC3, and from 0.97 the most converted (generator claims). Another state is reached by a declared start (`initialization_hint`, ADR 0065 D8). A result never
claims uniqueness or stability; the evidence carries `steady_state_not_unique_checked(<instance>)`.

### 3.3 `std.pfr`

Steady plug flow, isobaric at `p_spec`, one phase. Unknown functions of z ∈ [0, 1] (volume fraction): ξ_r(z), and
n(z) = n_I + N ξ(z), so the element balance holds identically. dξ_r/dz = V r_r(T, P, n), ξ(0) = 0.
Structural parameters: `elements` N (integer, 1 to 256) and `thermal`:
`uniform_flux`: Ḣ(z) = Ḣ_I + z Q (Q = 0 adiabatic); `isothermal`: T(z) = T_R, an owned variable, with Q the total duty.

**Discretisation:** N equal elements, 3-stage Radau IIA collocation (Hairer and Wanner, *Solving ODEs II*, 1996, IV.5):
order 5, L-stable, last stage at the element's end. With e = 1..N, i = 1..3, s = √6:

c = ((4 − s)/10, (4 + s)/10, 1), and the matrix a:
(88 − 7s)/360, (296 − 169s)/1800, (−2 + 3s)/225; (296 + 169s)/1800, (88 + 7s)/360, (−2 − 3s)/225; (16 − s)/36, (16 + s)/36, 1/9.

- `colloc[<r>][<k>]`: ξ_r,(e,i) − ξ_r,(e−1,3) − (V/N) Σ_j a_ij r_r at node (e,j) = 0, k = 3(e − 1) + i;
- `node_h[<k>]` (`uniform_flux`): H_k − Ḣ_I − ((e − 1 + c_i)/N) Q = 0; the node's point is (H `extensive`, P);
- `iso` (`isothermal`): ṁ_O ĥ_O − Ḣ^TP(n_O, T_R, P_O) = 0; the node's point is (T_R, P);
- `mole[<c>]`: n_O,c − n_I,c − Σ_r ν_cr ξ_r,3N = 0; `rx_p`; `rx_energy`.

All 3N node points are rows and points of the flowsheet system, so the property calls are one batch per iteration, and
residual and Jacobian are one function. The start is a march, element by element, of the same equations (`initialize`).
Why not finite volumes: order 1 or 2 needs far more points for the same error. Why not an adaptive integrator inside a block:
its step choice makes the residual discontinuous in the inlet.

**Error control.** N is the revision's and is never changed silently (it is structural and enters `model_version`).
1. *Before:* on first-order decay all stages stay positive while k V/N < 5.14892565; above it a stage is negative, which
   the rate law reads as an invalid trial. A march that fails for this reason reports
   `discretisation_unresolved(<instance>, <elements>)`.
2. *After:* the verifier marches the same reactor with 2N elements and estimates ε = (32/31) max_r |ξ_N − ξ_2N|. The check
   `discretisation.<instance>` passes iff ε ≤ 1e-6 · max_r |ξ_2N|. A miss fails the certificate and reports the estimate
   and the suggestion N' = ⌈N (ε/tol)^(1/5)⌉. Under (order not yet reached) the estimate is larger, never silent.

## 4. What the verifier checks independently

It uses a fresh composition, its own rate and equilibrium code (no import of the solver's), the claimed slots of `rx` (ADR 0081)
and ν and element matrices read from the revision and records, never from the unit.

- **V1 Conserved amounts**, `conserved_balance.<unit>.<basis row or element>`, on the claim of `rx`:
  |Σ_p A n_p − A n_I| ≤ 1e-10 · Σ_c |A_c| n_I,c **of that row**, so a trace element is judged at its own size. On the connection
  the present check (3) (equilibrium and kinetic units) or the same sum within the flow tolerance (Gibbs unit).
- **V2 Affinity**, `reaction_equilibrium.<unit>.<k>`: |ln(Q_k/K_k)| ≤ 1e-8 for an exact basis of the reactions over S+, in
  each phase. Reactions are chosen by the verifier from the records.
- **V3 Support:** the verifier's own S+ equals the set of non-zero amounts.
- **V4 Phases:** ADR 0064 D7's checks on `rx`, over S+.
- **V5 Energy:** check (4) unchanged. It is a heat of reaction because every reacting component has a formation datum;
  otherwise `reaction_heat_datum` (kinetic units) or refusal (equilibrium units).
- **V6 Rates:** `rate.<unit>.<r>`: |ξ_r − V r_r| within the flow tolerance; for a reversible reaction also r_r ln(K/Q) ≥ 0.
- **V7 Discretisation** (`std.pfr`): section 3.3.
- **V8 Outlet amounts** ≥ 0: check (7), as it is.

## 5. Refusals and notices

Existing codes keep their meaning: `capability_missing(<unit>, <method>, <clause>)`, `component_not_reaction_consistent(<c>)`,
`references_invalid`, `construct_unavailable`. New ones:

| Code | When | Where |
| --- | --- | --- |
| `capability_missing(…, vocab:s_ig:1)` (existing) | an equilibrium unit, or a reversible reaction, on a method without `h_ig`, `s_ig`, `lnphi` | admission |
| `component_not_reaction_consistent(<c>)` (existing) | c reacts (some ν ∈ R has ν_c ≠ 0) and its record lacks h or s°; an inert is admitted | binding |
| `elements_unknown(<instance>, <c>)` | Gibbs unit, a record with `elements: null` | binding |
| `charged_reaction_unsupported(<instance>, <c>)` | a component with charge ≠ 0 (X18) | binding |
| `reactions_dependent(<instance>)` | equilibrium unit, rank N < number of reactions | binding |
| `rate_order_unsupported(<set>, <r>, <c>)` | an order, or a reverse order, outside {0} ∪ [1, ∞) | binding |
| `rate_equilibrium_inconsistent(<set>, <r>)` | `reversible` without `driving: fugacity` | binding |
| `reaction_phase_ambiguous(<instance>, <signature>)` | two phases at a kinetic point | opening, closure |
| `discretisation_unresolved(<instance>, <N>)` | 3.3 | start, closure |
| `reaction_equilibrium_not_converged(<instance>, <stage>)` | 2.4 ends without convergence; the stage is named, no state is returned | opening |
| notice `trace_underflow(<instance>, <c>)` | 2.7 | evidence |
| notice `steady_state_not_unique_checked(<instance>)` | every kinetic unit | evidence |

A state with T outside the records' range is refused by the method's domain, unchanged.

## 6. Registered cases

### 6.1 Data

`records` in the JSON: M, T_c, P_c, ω of `benchmarks/l01` and `m01`; CO from Lemmon and Span (2006). b0..b4 are the
low-range NASA-7 coefficients (McBride, Gordon and Reno, NASA TM-4513, 1993) from Cantera 3.2.0 `nasa_gas.yaml`, whose SHA-256
equals the one `benchmarks/s10/nasa7-low.json` records. Δf h° (2 decimals, elements 0) and s° (4 decimals) are the
polynomials' values at T°, so h, s and c_p have one source. k_ij = 0 for every pair.

### 6.2 Against published values

| Quantity | Registered | Published | Difference |
| --- | --- | --- | --- |
| log10 K, water-gas shift, 700 K / 1000 K | 0.973837 / 0.156967 | 0.975 / 0.158 (NIST-JANAF) | ≤ 0.0023 at 600 to 1000 K |
| log10 K, CH4 + H2O = CO + 3 H2, 700 K / 1000 K | −3.561378 / 1.423227 | −3.577 / 1.419 (NIST-JANAF) | ≤ 0.020 |
| log10 K, N2 + 3 H2 = 2 NH3, 700 K / 1000 K | −4.056633 / −6.469922 | −4.058 / −6.468 (NIST-JANAF) | ≤ 0.0024 |
| % NH3 at 400 °C; 1, 30, 100, 200 atm | 0.4383, 10.763, 26.103, 39.178 | 0.44, 10.7, 25.1, 36.3 (Haber 1914) | 0.4, 0.6, 4.0, 7.9 % |
| % NH3 at 500 °C; 1, 30, 100, 200 atm | 0.1298, 3.669, 10.829, 18.886 | 0.129, 3.62, 10.4, 17.6 (Haber 1914) | 0.7, 1.3, 4.1, 7.3 % |

Haber's table is Z. Elektrochem. 20 (1914) 600, as reprinted in *Physical and Chemical Data of Nitrogen Fixation* (Ministry
of Munitions, London 1918), p. 18; the original was not seen. The growth of the difference with pressure is Peng-Robinson with
k_ij = 0 against data of that time; it is a plausibility check of signs, stoichiometry and P°, not a validation of the method.

### 6.3 Equilibrium cases (amounts in mol/s; all digits in the JSON)

"Liquid" is the total liquid amount, the sum of the JSON's `liquid_like`.

| Id | Species, feed | T, P | Face | Result | Why registered |
| --- | --- | --- | --- | --- | --- |
| EQ1 | CO 1, H2O 1, CO2, H2 | 700 K, 1 bar | ideal | CO2 0.754205885065860 | closed form √K/(1 + √K) |
| EQ2 | CH4 1, H2O 3, CO, CO2, H2 | 1000 K, 25 bar | ideal | CH4 0.495313272625890 | two reactions, mole change |
| EQ3 | as EQ2 | as EQ2 | PR | CH4 0.498008066103983, CO 0.185524868651537, H2 1.82244286693253 | ln φ enters; mutations below |
| EQ4 | N2 1, H2 3, NH3, Ar 0.1 | 700 K, 150 atm | PR | NH3 0.843730478350077 | strong non-ideality, an inert |
| EQ5 | CH4 1, H2O 3, N2 1e-20 and CO, CO2, H2, O2, NH3, Ar | 800 K, 1 bar | ideal | O2 1.42247873124357e-26, N2 1.42519501590731e-34, NH3 1.99999999999997e-20, Ar 0 | trace element, trace product, absent element |
| EQ6 | CO 1, CO2 1e-20, O2 | 1000 K, 1 bar | ideal | O2 3.70691703012307e-61 | the trace that element amounts lose |
| EQ7 | CO 1, CO2, O2 | 1000 K, 1 bar | ideal | the feed, bitwise | forced zero, no absent element |
| EQ8 | CH4 0.5, H2O 2, CO 1, CO2 0.1, H2 0.3; R = shift | 700 K, 25 bar | PR | ξ 0.88606152509807; CH4 0.5 exactly | declared reactions; unrestricted, CH4 would be 0.798447786292644 |
| AD1 | CO 1, H2O 3; from 600 K, Q = 0 | 1 bar | PR | T 825.950660728180 K, ξ 0.893207516646602 | exothermic |
| AD2 | CH4 1, H2O 3, H2 0.2; from 1000 K, Q = 0 | 25 bar | PR | T 837.241952684277 K, CH4 0.830740742078498 | endothermic, two reactions |
| VL1 | CO 1, H2O 3 | 440 K, 25 bar | PR | CO 0.00230695459035449, liquid 1.08162 | condensation doubles the unconverted CO (one phase: 0.00108947360843135) |
| VL2 | N2 1, H2 4, Ar 0.5 | 340 K, 100 bar | PR | N2 3.85365362530512e-08, liquid 0.907481 | condensing product, trace reactant |
| VL3 | as VL2 | 300 K, 100 bar | PR | N2 2.0708852725488e-11, liquid 1.763127 | direct Newton fails |

The liquid of VL1's feed appears at 460.298362563 K at 25 bar. Mutations of EQ3, largest change of an amount: s° set to 0
1.79; h set to 0 1.18; ln φ dropped 0.0098; P° = 101325 Pa 0.0083 mol/s. The tolerance below is 1e-9: seven decades lower.

### 6.4 Kinetic cases (reaction CO + H2O = CO2 + H2)

| Id | Definition | Result | Why registered |
| --- | --- | --- | --- |
| KC1 | CSTR, r = k a_CO (partial pressure), 700 K, 2 bar, CO 1, H2O 1, k_ref 2 mol/(m³ s) at 700 K, V 1.5 m³ | Da = 3, ξ = 0.75 | closed form, independent of the equation of state |
| KC4 | KC1's data with N2 + 3 H2 → 2 NH3, r = k a_N2, N2 1, H2 3 | ξ = (10 − √52)/4 = 0.697224362268005 | closed form with a mole change, on a method without s |
| KC2 | CSTR, reversible (3.1), 700 K, 25 bar, CO 1, H2O 2, CO2 0.1, k_ref 0.05 | ξ(0.1 m³) 0.343950040555903, ξ(10) 0.889029242861592, ξ(1e6) 0.908675018045963; equilibrium 0.908675221377514 | tends to the Gibbs state as 1/V |
| KC3 | CSTR, adiabatic from 500 K, 1 bar, CO 1, H2O 3, r = k a_CO, k_ref 4 at 640 K, E_a 120 kJ/mol, V 1 m³ | T = 500.545872987958, 640.855835595682, 756.491983436818 K | three steady states |
| PF1 | KC1 in a PFR, isothermal | exact 1 − e⁻³ = 0.950212931632136; discrete N = 4: 0.950208488702192, N = 8: 0.950212786440731 | the **discrete** outlet is a closed form: 1 − R₃(−Da/N)^N |
| PF2 | PFR, adiabatic from 600 K, 1 bar, CO 1, H2O 3, reversible, k_ref 10 at 700 K, E_a 60 kJ/mol, V 1 m³ | ξ exact 0.785208248796293, T 800.811325006073 K; N = 16: 0.785208383202501 | reference by quadrature, not by the scheme |
| PF3 | PF2 with V = 5 m³, N = 40 | ξ − ξ(AD1) = −2e-17 | a long reactor is the Gibbs reactor |

E_a of KC1 and PF1 is 80 kJ/mol, of KC2 60 kJ/mol, with T_ref 700 K. R₃(−y) = (1 − 2y/5 + y²/20)/(1 + 3y/5 + 3y²/20 + y³/60).
PF2 errors at N = 4, 8, 16, 32, 64: 1.15e-4, 4.18e-6, 1.34e-7, 4.28e-9, 1.35e-10; ratios 27.6, 31.1, 31.4, 31.6 (order 5 gives 32).

## 7. Numbered assertions

**Floors, measured** by running the specified algorithm in binary64 (generator, stderr lines) against 50 digits: largest
relative error of any amount 6.5e-14 for EQ1 to EQ7 (traces included) and 7.5e-14 for VL1 to VL3. An implementation with
analytic Φ should do no worse.

| Id | Assertion | Tolerance and argument |
| --- | --- | --- |
| X13.A1 | Kernel, ideal face: EQ1, EQ2, EQ5, EQ6: every amount as registered, including 3.7e-61 | 1e-10 relative: floor 6.5e-14, margin 1500; an extent form errs by 1 on EQ6 |
| X13.A2 | EQ7: the outlet equals the feed; EQ5: Ar | bitwise +0.0 / equal |
| X13.A3 | S+ of the seven patterns in `structure` | exact sets |
| X13.A4 | Kernel, `cubic.pr-v1`: EQ3, EQ4 | 1e-9 relative: floor 1.3e-14, plus the method's own roundoff (section 7.1) |
| X13.A5 | Mutations of EQ3 (s° = 0, h = 0, φ = 1, P° = 1 atm) each fail A4 | each moves an amount ≥ 8.2e-3 mol/s |
| X13.A6 | Element balances of EQ5 per element, N at 2e-20 | V1's 1e-10 of the row; control: judged at an absolute 3.1e-8 mol/s, dropping all nitrogen passes, so the relative form is required |
| X13.A7 | EQ8: extent and CH4 | 1e-9 relative; CH4 bitwise 0.5 |
| X13.A8 | VL1, VL2, VL3: amounts per phase, from splits 0.05, 0.2 and 0.5 | 1e-9 relative: floor 7.5e-14 |
| X13.A9 | VL3 converges; with stage 3 removed it is allowed to fail but must return `reaction_equilibrium_not_converged` | typed result, no state |
| X13.A10 | VL1's feed: one phase at 460.8 K, two at 459.8 K | signature |
| X13.A11 | Derivatives of `rx` (2.3) at EQ3, AD1, VL1 against central differences, relative step 1e-5 and 2e-5 with Richardson | 1e-6 relative; the implementer measures and quotes the floor first (F5 measured 2.81e-9 on PBETA); control: dropping m_p fails |
| X13.A12 | Unit solve, T given: EQ3 with the feed at 1000 K, 25 bar: VERIFIED, Q = 102424.022345101 W | amounts 3.1e-8 mol/s; Q within 1e-2 W (the flow tolerance times 2.3e5 J/mol, plus τ_E) |
| X13.A13 | Unit solve, adiabatic: AD1, AD2: VERIFIED | T within 1e-4 K: the flow tolerance times the reaction heat over the heat capacity is 1e-5 K (AD1) and 3e-5 K (AD2); amounts 1e-7 mol/s; each mutation of A5 moves T by kelvins |
| X13.A14 | Unit solve at VL1: outlet connection's phase set equals that of `rx` | signature; vapour amount 3.1e-8 mol/s |
| X13.A15 | Published values: section 6.2 recomputed through the tool's method | JANAF 0.03 in log10 K; Haber 5 % to 100 atm, 10 % at 200 atm |
| X13.A16 | Refusals of section 5: one test per code; PR-C1: `capability_missing`; `l01` records on `cubic.pr-v1`: `component_not_reaction_consistent` naming the first reacting component in component order; an Ar record without s° as an inert: admitted | exact code and parameters |
| X13.A17 | KC1 on `cubic.pr-v1`; KC4 on `composed.pr-c1-v1` (`m01` records) and `cubic.pr-v1` | ξ within 3.1e-8 mol/s |
| X13.A18 | KC2 at three volumes; \|ξ(1e6) − ξ_eq\| = 2.03331551e-7 | 3.1e-8 mol/s; control: a solver K 1 % off fails V6 at V = 1e6 (by the sign test if too high, by the row if too low) |
| X13.A19 | KC3: default start gives T₁; a start at T₃'s state gives T₃; neither run claims uniqueness | T within 1e-4 K (A13's argument); notice present |
| X13.A20 | PF1: discrete outlet at N = 1, 2, 4, 8, 16 equals the closed form of the scheme | 3.1e-8 mol/s; N = 1, 2, 4, 8 differ from the exact outlet by 4.6e-3 to 1.5e-7, so another scheme fails |
| X13.A21 | PF2: N = 16 equals the registered discrete value | 3.1e-8 mol/s; the exact value differs by 1.34e-7, so the test tells scheme from solution |
| X13.A22 | PF2: ε at N = 16 within a factor 1.5 of 1.34e-7; the check passes at 16 and fails at 4 | threshold 7.85e-7: errors 1.34e-7 and 1.15e-4 |
| X13.A23 | PF3 equals AD1's extent | 3.1e-8 mol/s |
| X13.A24 | Zero flow of each unit: VERIFIED, all outlet amounts and extents +0.0, ĥ_O the first inlet's | bitwise |
| X13.A25 | Verifier independence: one solver-side defect each in ln φ, s°, K and a_ij is caught by V2, V2, V6 and V7 | the named check fails |

### 7.1 Cross-check already made

`docs/derivations/scripts/x13_crosscheck.py` evaluates the shipped `cubic.pr-v1` with ADR 0063 D4's shifts at EQ3 and EQ4: h, v and
ln φ agree with the reference model within 2.2e-16 relative (ln φ 5e-17 absolute), and with s° in the records (H − TS)/(RT) equals
Σ n μ̄ within 1.5e-16 relative. So the method carries a Gibbs reactor as it stands; only data are missing. With `s: null` every one
of the nine components is refused `component_not_reaction_consistent`. The reference stays the expectation; this is not one.

## 8. Findings: interface additions an ADR must carry (not made here)

- **F1 (ADR 0065 D2, state points).** A point may declare `basis: "elements" | "references"`; without it A = I, R = ∅ as now.
- **F2 (ADR 0064 D1, D8).** The conserved-basis slot is filled by 2.2 to 2.6; "C" in the slot limits reads E for such a point.
- **F3 (ADR 0065 D2, D4, D6).** An index kind `node` for internal variables, rows and state points, whose length is 3 × a
  structural integer parameter; ids `xi[<r>][<k>]`. X22 (rate-based columns) and TX will need the same.
- **F4 (ADR 0065 D7).** A label row on `xi` with the label zero.
- **F5 (ADR 0062 D1).** Quantity kinds `volume` (m³) and `volumetric_reaction_rate` (mol/(m³ s)); neither exists.
- **F6 (ADR 0062 D5, D13).** `kinetics_kind` `power_law` 1.0.0, its body schema no longer preview; the binder's blanket refusal
  narrows to unregistered kinds. `tests/test_f8_fr1.py` uses a `power_law` set as its refused example: it needs another kind.
- **F7 (ADR 0061 D12).** An import mapping that reads `standard_entropy` into `formation[].s`, for the new `x13` profile only.
- **F8 (catalogue).** The codes of section 5.

## 9. Work orders (each about one engineer context; order as listed)

| # | Work | Acceptance | Size |
| --- | --- | --- | --- |
| WO1 | Records `benchmarks/x13` with s°, F7, rights row for NASA TM-4513 reuse | JSON `records` reproduced; no existing record SHA moves; A15's JANAF part | S (Sonnet) |
| WO2 | Kernel: S+, basis, algorithm 2.4, TP, with an ideal test-only face and `cubic.pr-v1` | A1 to A9 | L (Opus) |
| WO3 | (h, P), phase appearance, derivatives; slot in the phase service (F1, F2) | A8, A10, A11 | L (Opus) |
| WO4 | `std.gibbs_reactor`, `std.equilibrium_reactor`; verifier V1 to V5; refusals; coverage rows | A7, A12 to A16, A24, A25 | L (Opus), `reviewer` |
| WO5 | `power_law`, quantity kinds, `std.cstr`, V6 | A16 to A19, A24 | M (Opus) |
| WO6 | Index `node`, `std.pfr`, V7 | A20 to A25 | L (Opus), `reviewer` |

WO1 and WO2 can start before the ADR is accepted; they touch no frozen interface. WO5 does not depend on WO2 to WO4 except for
the K of reversible rates, which needs only g°. The ADR (section 8) is needed before WO3.

## 10. Out of 0.8

Charged species and speciation (X18); solids as reaction products (carbon deposition: **a Gibbs result for CH4 or CO without
C(s) in the list can be metastable against carbon**, and the evidence says so by listing the species); approach temperatures;
kinetics in two phases; pressure drop, dispersion, wall heat transfer coefficients, catalyst effectiveness; fractional and
negative orders, Langmuir-Hinshelwood and `expression` laws; rates per catalyst mass; dynamic reactors (TX); steady-state
multiplicity search; c_p above 1000 K; Gibbs reactors on `composed.wilson-ig-v2`.

## 11. Open questions

| Id | Question | Kind | Default |
| --- | --- | --- | --- |
| X13-Q1 | Is `std.equilibrium_reactor` in 0.8, or only the Gibbs unit the roadmap names? | the user's preference | in: same kernel, one more manifest; droppable without touching the rest |
| X13-Q2 | A two-range c_p form (NASA-7 above 1000 K), so that reforming runs at industrial temperatures? | the user's preference | not in 0.8; refused by the domain. If wanted: one correlation form plus a reader, size S to M; its slope jumps at 1000 K |
| X13-Q3 | Fractional reaction orders, common in fitted rate laws? | the user's preference | refused typed; later through `expression` with a > 0 required |
| X13-Q4 | Is 1e-6 relative the right discretisation threshold? | needs a fact | yes; settled by A22 and the first real case |
| X13-Q5 | Does 2.4 converge near a critical point or with three phases? | needs a fact | not claimed; typed non-convergence. Settled by a sweep of VL2's feed over 250 to 420 K and 10 to 300 bar in WO3 |
| X13-Q6 | Do several extra node points slow the flowsheet solve? | needs a fact | accept; WO6 reports time per iteration at N = 32 (96 points) |

None of these blocks WO1 or WO2.

## 12. What this document does not establish

- **Accuracy of any reactor against plant or laboratory data.** The published values test K and one mixture family. Peng-Robinson
  with k_ij = 0 is off by 4 % at 100 atm and 8 % at 200 atm for ammonia, and VL1 to VL3 are numerical references only:
  k_ij = 0 for water with gases is not a usable model of condensing syngas.
- That the binary64 kernel in `x13_kernel.py` is production code. It is the reference and the falsifier. Its Φ is a
  finite difference, and its G line search of step 4 is not implemented (no registered case needed it).
- Global optimality for a non-ideal method: stability is a local search. The 50-digit solutions satisfy the optimality conditions
  and F5's trial starts, no more.
- The rate constants, which are invented, or the kinetics of any catalyst.
- Uniqueness or stability of a steady state.
- That the units converge inside a recycle; no flowsheet was solved.
- Independent review of 2.3's theorem and 2.4's derivation. Both are numerically confirmed on the registered cases only.
