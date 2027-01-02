# X13: equilibrium (Gibbs) and kinetic reactors as `std.*` units

**Corrected after two derivation checks** (`docs/reviews/X13-derivation-check.md`, `X13-derivation-check-2.md`); section 13 lists every change. No third check follows: WO2 and WO3 are judged on
the registered cases, on the sweeps of section 6.6 and by their `reviewer`. Amended 2026-12-24 after WO2 (section 13.3): the share test and `near_threshold` in 2.4, open question X13-Q8.
Amended 2026-12-25 after WO3a (section 13.4): states at a phase boundary in 2.4 and 2.5, set S8, X13-Q8 closed.
Amended 2026-12-25 after WO1 (section 13.5): T08.A32 admits the record file and names its vetting; b_k are the exact decimals of their source, so
that the last of 15 printed digits moved in five registered numbers.

**Status:** specification, design lane (`specifier`), 2026-12-22, briefs `docs/briefs/LINE07-D08-X13.md` and `LINE07-D08-X13-R2.md`; revised 2026-12-24, brief `LINE08-D08-X13-R3.md`. Not reviewed.
**Generator:** `docs/derivations/scripts/x13_reference.py` (model in `x13_kernel.py`, the cases of 6.5 in `x13_cases.py`), values in `x13_reference.json`,
`--check` recomputes byte for byte (about 3 min on one core). It imports nothing of `openflowsheet`.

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
basis (R, B) of 2.2, candidates the method's, outputs the amounts per phase. It is the state of **largest entropy** among
all states with the conserved amounts of n_I, the pressure P_O and the enthalpy Ḣ(T, P_O, n) = ṁ(n) ĥ_O; equivalently, a state
of least Gibbs energy at its own temperature that has this enthalpy (2.5). It is not the least Gibbs energy at given enthalpy.
The inlets' amounts reach the point one stream at a time, so that their sum is exact (2.2).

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
reactions must be linearly independent (`reactions_dependent`) and conservative (`reactions_not_conservative`, 2.3). The certificate's check (3) then applies as it is.

Zero flow: form `reactor_dormant`, reactivation and `t_seed` exactly as `std.conversion_reactor` (Amendment 9-7);
extents are 0 there because `mole` and `rx_extent` are linear and homogeneous.

### 2.2 The conserved basis

For the Gibbs reactor, A is the element matrix (one row per element) and R = ker A; for the equilibrium reactor, R is
given and A is any rational basis of the left null space of N. The solver never uses A itself. It uses **B, the reduced row
echelon form of A over the reachable species S+ (2.3), with the pivot columns taken in the order of decreasing current
amount** N_i = Σ_p n_p,i, ties by component order, in exact rational arithmetic. The E pivots are the **basis species**. Then:

- dependent element rows disappear (E = rank of A over S+), so no element matrix is ever singular;
- b = B n_I, computed exactly from the doubles (`fractions.Fraction`) and rounded once. With several inlets n_I = Σ_k n_k is
  summed as rationals too: an excess of 1e-20 between two streams of 1 mol/s survives (ST9, ST10), in a sum of doubles it does not.

**Why the current amounts.** (a) If B_ei ≠ 0 for a species i outside the basis, then N_i ≤ N_e: otherwise i could replace e
and the elimination in decreasing order would have taken i first. (b) So, scaled with the basis amounts, the matrix of an
ideal phase is Σ_i N_i B_ei B_fi/√(N_e N_f) = (I + K Kᵀ)_ef with |K_ei| = |B_ei| √(N_i/N_e) ≤ |B_ei|, and its condition
number is at most 1 + Σ B_ei² (sum outside the basis), **whatever the traces are**. Measured at the registered solutions: 1.0 to 3.1,
against 2e15 (ST1) to 2e44 (ST4) with pivots in the order of the feed. (c) Every term of balance row e is at most
|B_ei| N_e, so the row is resolved to a few units in the last place of its own basis amount.

**When it is chosen again.** Before each linear solve, if some B_ei ≠ 0 has ln N_i > ln N_e + ln 10; b is then recomputed from the
rationals. (The bound in (b) becomes 1 + 10 Σ B_ei².) This is free of side effects: the iterate is ln n, and with B → QB,
b → Qb, λ → Q⁻ᵀλ every step Δ ln n of 2.4 is unchanged, so a change of basis changes rounding only. **λ belongs to the B it was solved with**:
an inner solve may change the basis, so any later use of λ (the slope, the stop) takes the B of its own solve.

**Scope of the bound.** It is for the ideal matrix; a real phase adds the factor cond(K_p) of 2.4. For two phases at (T, P) with all elements but one at
trace level, the two border columns of (2.2) are parallel to the order of the traces: such a state is solved at (h, P), where the enthalpies separate them (2.5).

**What stays regular when an element is present only in traces.** Its basis species has diagonal 1 in the scaled matrix like
any other. The bordered matrix (2.2) also stays regular: for one phase its Schur complement is vᵀ(I + KKᵀ)⁻¹v with
v_e = (Bn)_e/√(n_e n_tot). A conservative system (2.3) has w > 0 with w = Σ_e w_e B_e, so Σ_e w_e (Bn)_e = wᵀn ≥ w_min n_tot,
some v_e ≥ w_min/(E w_max), and the complement is at least (w_min/(E w_max))²/(1 + 10 Σ B²): no trace enters. Two elements at
trace level at once are TR1 (all reacting matter, in argon) and TR2 (C and N in steam and hydrogen).

*Why not element amounts in floating point.* Feed CO = 1 and CO2 = 1e-20 mol/s with O2 in the list: the element amounts
are C = 1 + 1e-20 and O = 1 + 2e-20, both 1.0 in binary64. The oxygen excess, which decides CO2 and O2, is gone. The rule
above gives the basis CO, CO2 with the second row CO2 + 2 O2 = 1e-20, exact. Case EQ6 registers this.

### 2.3 Which species can be present: S+

Let supp be the species with n_I,c > 0 (exactly). **Definition.** S+ = supp ∪ {i : some ν ∈ span R has ν_i > 0 and ν_j ≥ 0
for every j ∉ supp}.

**Conditions.** (C1) *Conservative reactions:* some w > 0 has wᵀν = 0 for every ν ∈ R. Without it amounts can grow without
bound or vanish, and a minimum need not exist. (C2) *No pure condensed phase:* every species of S+ can be present in every
phase of the point, and there ln φ_i is bounded for all compositions at the given T, P. This holds for `cubic` and the ideal gas.

**Theorem.** Under C1 and C2, at equilibrium n_i > 0 for every i ∈ S+ and n_i = 0 exactly for every i ∉ S+.
*Proof.* (i) If i ∉ supp and n is feasible, then ν = n − n_I ∈ span R with ν_j = n_j ≥ 0 off supp; so n_i > 0 implies
i ∈ S+. (ii) For each i ∈ S+ \ supp take its ν; their sum, scaled small enough, added to n_I gives a feasible n̂ with
n̂_i > 0 on all of S+ (species of supp stay positive for a small step). (iii) By C1 the feasible set is compact, so a minimum
exists. Let n be feasible with n_i = 0 for some i ∈ S+. Along n + t(n̂ − n) the derivative of G/RT at t → 0⁺ contains
n̂_i ln x_i → −∞, and every other term is bounded or also → −∞ (C2; a term → +∞ would need a decreasing species that is
already 0). So n is not a minimum. ∎

*C2 is needed.* CO 1, H2O 3 with C(s) in the list at 1000 K, 1 bar: 2 CO = C + CO2 puts C(s) in S+, but the carbon activity of
the gas is 0.0073 (derivation check), so n_C(s) = 0. A solid is absent or present by an inequality, not by S+.

**Two refusals follow.** C1: `reactions_not_conservative(<instance>)`, for a declared set. The test is exact and is the function
of the definition: by Stiemke's lemma C1 holds iff the S+ of the empty support is empty (no ν ≥ 0, ν ≠ 0, in span R). For the
Gibbs unit C1 always holds (w = the number of atoms). C2: `condensed_phase_unsupported(<instance>, <c>)`, for a reacting component
whose formation anchor is a solid form (`s:<form>`).

Consequences, each a registered case: an **absent element** removes all its species; an **inert** (no ν touches it)
passes through; a species can be **forced to zero although every element is present** (feed pure CO, list CO, CO2, O2:
2 CO2 = 2 CO + O2 cannot run backwards without O2 or CO2). In that last case an element-potential code diverges
(λ_O → −∞), and no test on element amounts finds it. S+ depends only on the zero pattern of n_I, so it is structural:
it is fixed at the opening like a phase set, by a rational linear feasibility test per absent species. At (h, P) the theorem is
applied at the solution's own T; S+ does not depend on T.

### 2.4 Formulation chosen: feasible steps that lower G, Newton where it is safe

**Choice.** Lagrange multipliers λ (one per row of B, equal to μ̄ of the basis species) with ln n as the species variable. Every
iterate satisfies the balances, so G itself is the merit function. Two steps: the *substitution step*, which always lowers G,
and the second-order "modified RAND" step (Newton), used only where it is a descent direction and accepted only if G falls.
**Sources.** White, Johnson and Dantzig, J. Chem. Phys. 28 (1958) 751 (RAND); Smith and Missen, *Chemical Reaction Equilibrium
Analysis* (Wiley 1982) (basis species); Tsanas, Stenby and Yan, Ind. Eng. Chem. Res. 56 (2017) 11983,
doi:10.1021/acs.iecr.7b02714 (modified RAND, several non-ideal phases); Mine and Fukushima, J. Optim. Theory Appl. 33 (1981) 9,
doi:10.1007/BF00935173 (the substitution step's convergence: convex plus smooth function, minimise the convexified model, search on
the segment); Luenberger and Ye, *Linear and Nonlinear Programming*, "spacer step theorem" (mixing in other steps).

**Conditions** at fixed (T, P) and phases p = 1..π, over S+:
Σ_p B n_p = b, and μ̄_p = Bᵀ λ for every p. The second says at once that every reaction's affinity is 0 in each phase and that
fugacities are equal between phases. Every phase uses the root of least Gibbs energy at its composition.

**Balancing (the inner solve).** For amounts a_ip > 0, Π(a)_ip = a_ip exp(Σ_e B_ei v_e) with v such that Σ_p B Π(a)_p = b.
v minimises ψ(v) = Σ_i a_i exp((Bᵀv)_i) − vᵀb with a_i = Σ_p a_ip. ψ is strictly convex, and it has a minimum because
b = B n̂ with n̂ > 0 (2.3 (ii)). Newton: S δ = b − BN with S = Σ_i N_i B_i B_iᵀ, t = Bᵀδ, then **ω = 1/max(1, max_i t_i)** (so ω = 1 when every t_i < 0).
*Lemma: this step length lowers ψ by at least 0.28 ω Σ_i N_i t_i², term by term, without evaluating ψ.* With δᵀ(b − BN) = Σ N_i t_i²,
ψ(v + ωδ) − ψ(v) = Σ_i N_i (e^{ωt_i} − 1 − ωt_i − ωt_i²); for 0 < ωt_i ≤ 1, e^τ − 1 − τ ≤ 0.72 τ², and for t_i < 0 it is ≤ τ²/2. ∎
So the solve converges from any a > 0, quadratically at the end, and a trace row is judged by its own terms, not in a sum it is lost in.
Stop after the step with max|t| ≤ 1e-8. Any a exp(Bᵀv₀) has the same Π: before the solve the amounts are scaled so that the
basis species keep their current values, and then by exp(−c w_i), w of 2.3 (the number of atoms), until none exceeds its bound u_i.
- *Iteration limit.* Far from the solution one step moves about one e-fold, up or down, so the count is linear in the distance (octane 1, O2 4, H2O 8 at 300 K:
  2193 steps). The limit is **100 + 4 ⌊max_i ℓ_i − min_i ℓ_i + max_e |ln b_e − ℓ_e|⌋**, ℓ_i = ln Σ_p a_ip after the scaling, e over the basis rows with b_e > 0. Beyond it: `balance`. Largest share used: 0.22 on
  octane feeds at 250 to 500 K, 0.19 in the sweeps of 6.6.
- *Underflow.* Row e is divided by its basis amount, so amounts enter only as ratios: R_ef = Σ_i B_ei B_fi exp(ℓ_i − ℓ_e), right-hand side b_e exp(−ℓ_e) − Σ_i B_ei exp(ℓ_i − ℓ_e),
  R δ = that. By the basis rule every exponential of a ratio is ≤ 10, and the diagonal is ≥ 1, so no element's row vanishes however small its amounts are, and there is no lower limit on
  an amount during the solve. If some ln|b_e| − ℓ_e > 600, all right-hand sides are multiplied by η = exp(600 − max_e(ln|b_e| − ℓ_e)) and ω t = t'/max(η, max_i t'_i); the same step, without overflow.

**Substitution step.** Split G/RT = g + f, g = Σ_ip n_ip (g°_i/RT + ln(P/P°) + ln n_ip) convex, f = Σ_ip n_ip ln φ_ip − Σ_p N_p ln N_p
smooth. The model g + (f linearised at n) has on the feasible set the unique minimiser

  n̄ = Π(n exp(−μ̄)),  and exceeds its minimum at n by  D(n) = Σ_ip [n ln(n/n̄) − n + n̄] ≥ 0.    (2.1)

Set n ← n + ω(n̄ − n), ω = 1, ½, ¼, ... until G/RT falls by at least 1e-4 ω D (ω < 1e-12: `substitution`). Both ends satisfy the balances and are positive, so
every point of the segment does. Descent needs only that f is differentiable: along n̄ − n the slope of G is −(D(n, n̄) + D(n̄, n)) ≤ −D. ω = 1 needs f below its tangent. That is true
for ideal phases (−N ln N is concave), and no counterexample was found on Peng-Robinson with k_ij = 0 (the second check: 400 random points and 671 steps), nor in the 4468 substitution steps
of S1 to S5 (6.6). `cubic.pr-v1` takes k_ij from the records, and with a strong one ω = 1 fails: case OM1 (k = −0.5; none of 1500 feeds at −0.25 needed it here, one point did in the second check). With ω = 1 a trace lands on its equilibrium with the rest in one step; with ω < 1 an excess trace falls by the factor 1 − ω only.
*Stretch.* When ω = 1 passed and Newton was refused or barred at this iterate, try n_m = Π(n (n̄/n)^m) for m = 2, 4, 8, ... while m · max|ln(n̄/n)| ≤ 40, and keep the last that lowers G/RT by more than ε_G
below the one before. A slot that fades or grows by a constant factor per step (1 − tm*, tm* its tangent-plane distance) then does so by that factor to the power m.

**Theorem (convergence from any start).** Let the number of phases be fixed, with N_p bounded away from 0. From any start
n > 0 (made feasible by Π) the substitution step is defined, G decreases, D → 0, and every accumulation point **of the iterates at which a substitution step is taken**
satisfies the conditions above.
*Proof.* The feasible set is compact (C1), ∇f is uniformly continuous on it, and G is bounded below. By convexity of g,
G(n + ω(n̄ − n)) ≤ G(n) − ωD + o(ω) uniformly, so ω is bounded below while D ≥ ε > 0; as the total decrease is finite,
D → 0. n ↦ n̄ is continuous (unique minimiser on a compact set), so D = 0 at an accumulation point n*. Then
n* = n̄(n*) > 0 on S+, and (2.1) reads μ̄ = Bᵀλ. ∎
*Root switch.* The least root is the global minimum over V of the Helmholtz form F(n, V), which is smooth in n at fixed V; so f(n + ωd) ≤ f(n) + ω∇f·d + Cω²|d|² on either branch, and the
proof holds through a switch. A limit there is stationary for one of its least roots, and step 5 tests the other.
*Limits of it.* One phase always has N bounded below (C1); a second phase with N_2 → 0 leaves by step 4, not by the theorem. At a critical point no rate is claimed. The stretch only adds
descent to a step that already satisfies the test, so the theorem covers it. With Newton steps between (at least every eleventh step is a substitution step: Luenberger and Ye's spacer step theorem) the statement
is the same, for the substitution iterates. If (2.2) is regular and every K_p positive definite at such a point, Newton's steps tend to 0 there and all accumulation points agree; otherwise nothing is claimed.

**Newton step.** Let Φ_p,ij = ∂ ln φ_i/∂n_j, M̂_p = diag(1/n_p) + Φ_p, H_p = M̂_p − 11ᵀ/N_p (the Hessian of G/RT), s_p = Σ_j Δn_p,j/N_p.
Linearising μ̄_p = Bᵀλ: M̂_p Δn_p − s_p 1 = Bᵀλ − μ̄_p. By Gibbs-Duhem Φ_p n_p = 0, so M̂_p⁻¹ 1 = n_p, Δn_p = s_p n_p + M̂_p⁻¹(Bᵀλ − μ̄_p),
and with the symmetry of M̂_p

    [ Σ_p B M̂_p⁻¹ Bᵀ   B n_1 … B n_π ] [ λ ]   [ b − Σ_p B n_p + Σ_p B M̂_p⁻¹ μ̄_p ]
    [ (B n_p)ᵀ          0            ] [ s ] = [ n_pᵀ μ̄_p                         ]    (2.2)

M̂_p⁻¹ = q K_p⁻¹ q with q = diag(√n_p), K_p = I + q Φ_p q, which is I on traces. **Newton is tried only if every K_p has a Cholesky
factor.** Then H_p ≥ 0 (Cauchy-Schwarz with M̂_p n_p = 1) and at a feasible point the slope of G/RT along Δn is
−Σ_p Δn_pᵀH_pΔn_p < 0. A solution with some K_p not positive definite is a phase that splits, so nothing is lost. The step is
**n⁺ = Π(n ρ(w s_p) exp(w(Δn/n − s_p)))**, ρ(x) = 1 + x for x > 0 and e^x otherwise: feasible, and equal to n + wΔn to second order. The slot's own part s_p acts as a factor, because the amount of a slot of fixed composition enters
G linearly: a slot opened 1000 times too small reaches its size in one step. With m = max_p max(−s_p, max_i |Δn_ip/n_ip − s_p|): w = 1 if m ≤ 1, else 1/m; the step is refused if m ≥ 100 (after a restoration it is not: step 5). It is accepted iff G/RT falls by at
least 1e-4 w of the slope; if not, w is divided by 4, at most three times. Otherwise (and when (2.2) is singular: a zero pivot) the substitution step is taken from n. After ten Newton steps in a row a substitution step is taken.
*Damped step.* Where Newton is barred, (2.2) is solved with αΦ_p for Φ_p, α the first of 0.95, 0.8, 0.5 at which every K_p = I + α q Φ_p q has a Cholesky factor. Gibbs-Duhem holds for αΦ_p, so M̂_p n_p = 1 and (2.2) stand, H_p(α) ≥ 0 by the same
argument, and the direction is one of descent; α = 0 is the substitution step to first order. It is refused if m ≥ 100 (with the same exception); w = 1/max(1, m), divided by 4 at most three times until G/RT falls by at least 1e-4 w of the slope (no allowance ε_G), and only while w times the slope is above ε_G. If no α serves, the substitution step is taken.
It is needed where a phase is just inside its spinodal and the substitution step creeps (max|ln n̄/n| of 1e-4 to 1e-3 for hundreds of steps near the critical point of CO2: CO2 0.6513, H2 0.0237, CH4 0.0114, NH3 0.0121, N2 0.007, H2O 0.0102, 298.7 K, 70.97 bar).
**The slope is formed as Σ_p Δn_pᵀ(μ̄_p − Bᵀλ)**: the same number as Σ_p Δn_pᵀμ̄_p, but the latter carries the rounding of BΔn = 0 times |μ̄|, 5e-10 where the slope is below 1e-20, and then the test
for resolution below never applies.

**Resolution and stop.** G/RT is known to ε_G = 1e-14 Σ|n μ̄|, and every test above allows ε_G. While the predicted decrease is above ε_G, G decides. Below it, a cut step (w < 1) is accepted iff G does not rise by more than ε_G, and a full
step iff it **contracts**: with M = max|Δn/n| of this step and M₀ of the last full unresolved one, M ≤ M₀/2, or ½ < M₀ < 1 and 1 − M ≥ 0.9 (1 − M₀) e^M₀ (the *share test*, below). The descent has **converged** in exactly three cases:
(i) a Newton step with M ≤ 1e-12 (the state after it is returned);
(ii) *the floor of the split*: a full unresolved Newton step that no longer contracts, with σ = max_p max(|s_p| N_p/n_tot, max_i |Δn_ip/n_ip − s_p|) ≤ 1e-5, every |s_p| ≤ 1e-2, the last M ≤ 1e-2, and |μ̄_ip − (Bᵀλ)_i| ≤ 1e-10 for every species in every slot (λ_e = μ̄_e of the basis species in the
largest slot, not Newton's λ, which carries the condition of its matrix). The rounding of μ̄ (1e-13 to 1e-12) times the conditioning of the split is then all that is left. Newton's step estimates the distance to the solution, so the compositions, and the amount of each slot as a share of all matter, are within about σ; the state is returned with `accuracy` = σ. σ is 1e-13 to 1e-11 in
the sweeps, up to 1e-8 near the critical point of a split, where two slots of nearly one composition exchange matter at almost no cost in G. A slot that has just appeared is known to σ of n_tot, not of itself;
(iii) Newton barred at this iterate and a substitution step with max|ln(n̄/n)| ≤ 1e-9; step 5 then decides.
A full unresolved step that does not contract and does not meet (ii) is a miss. The fourth miss is the typed failure `newton` with one slot; with several, 4 (d) decides. So a converged state is not typed as a failure for its rounding, and nothing passes whose
conditions fail by 1e-10. Traces need no resolution in G: they affect neither N_p nor φ, and one full substitution step puts each at its equilibrium with the rest.

**The share test** (rule X13-WO2-SHRINK; every number here is a claim of `x13_shrink.py --check`). *Why halving alone is wrong.* Let Newton want a slot to shrink to the share 1 − M₀ of itself, s_p = −M₀. The step moves it by e^{−M₀}, not by
1 − M₀. If G is quadratic in the slot's amount, the next step finds the share (1 − M₀) e^{M₀}, so its M is 1 − (1 − M₀) e^{M₀} = M₀²/2 + M₀³/3 + ..., which is above M₀/2 for M₀ > 0.64380. The sequence converges quadratically and is refused. It happens on
a phase boundary, where a slot of 1e-8 of the matter still has to shrink while G no longer resolves it (set S7 of `tests/x13/test_x13_bubble.py`; there M₀ = 0.656 is followed by 0.337, four times).
*It cannot cycle or widen a result.* For ½ < M₀ < 1 a step that passes has 1 − M ≥ 0.9 e^{M₀} (1 − M₀) ≥ 1.483 (1 − M₀), so M < M₀, always: from 1 − M₀ = 1e-16 at most 42 such steps lead to M ≤ ½, from 1e-4 at most 11, and below ½ only halving
passes. A state is still returned only by (i) to (iii). The test looks at M alone, whatever made it; for a slot that grows (moved by 1 + s_p) it admits up to 0.46 where halving admits 0.35 (at M₀ = 0.7), which the same bound makes harmless.
*Where 0.9 fails.* Let r be the share found over (1 − M₀) e^{M₀}, β the slot's amount per mole of all matter, φ = dG/dβ with the other amounts equilibrated, κ = φ''/φ'. Newton at β finds β* + ½κ(β − β*)² to second order, and β' = β e^{−M₀}, so for κ ≤ 0 r ≥ 1, and for κ > 0
r ≥ 1 − ½ κβ M₀²/(1 − M₀). A step is unresolved only if φ'(M₀β)² ≤ ε_G/n_tot. For two phases at fixed K and small β, with A = Σ z_i (K_i − 1)² and B = Σ z_i (K_i − 1)³, φ' = A and κ = 3A − 2B/A ≤ 3A + 2. Hence **r ≥ 0.9 whenever**

    1 − M₀ ≥ 5 (3√A + 2/√A) √(ε_G/n_tot),    √(ε_G/n_tot) = 5.5e-7 at Σ|n μ̄| = 30 n_tot.    (2.6)

So the test can fail only for a slot that must vanish almost entirely: a share below 1.4e-5 at A = 1 and 2.6e-3 at A = 1e5; and in a wider corner, 5.5e-3 at A = 1e-6, where two phases are nearly alike (critical point, azeotrope, reactive azeotrope). For K that depends on composition the form is
the same with the true φ' and κ, which are not bounded here. A failure is a miss: it leads to 4 (d) or to a typed exit, never to a wrong state that passes step 5.
*Measured* (`x13_shrink.py --scan`, the built kernel, states at 1e-10 to 3e-4 relative in P on both sides of a boundary): `--scan 1 72` and `--scan 7402 60 critical` (feeds rich in CO2 or NH3 near its critical
point), 10 694 solves, 132 boundaries. The step after one with ½ < M₀ < 1 did not halve in 1063 cases; the share test passed 1058 (least r 0.913, median 1.0000) and refused 5. Four of these have 1 − M₀ ≤ 7.8e-5. **The fifth lies outside (2.6):** 1 − M₀ = 0.097, r = 0.80, at
CO2 1, H2 0.0011, CH4 0.0032, NH3 0.0012, N2 0.0234, H2O 0.0015, 301.6 K, 7695181.418910026 Pa, next to the critical point of CO2, where K depends on the composition: there (2.6) is no bound. None of the five ended in a failure, and the reference kernel's judge accepts the state returned at the three feeds they belong to.
After a refusal the slot has not moved by e^{−M₀}, so the next test finds r near e^{−M₀}: such repeats are not counted. The one failure of the two scans is the band below, not this test.

**Why this and not the others.** *G with no balance control* (the first version): the update n exp(ωΔn/n) alone leaves the balances at order ω²,
and G off the feasible set can lie below its minimum (EQ2: −0.085 after one step), so its line search is meaningless. *A penalty* on the
balances needs weights above |λ_e|, which are of order 100, and does not see trace rows. *A shifted Hessian or a trust region* gives a
descent direction where Φ is indefinite, at the price of a factorisation per trial; dropping Φ is the same cure with a convergence proof.
*Reaction extents:* 2.8.

**Algorithm** (normative; the constants are part of it):
1. *Ideal stage*, one phase, φ = 1, from n_i = u_i/|S+|, where u_i is the least b_e/B_ei over the rows (of B and of A) without
   negative entries on S+, or n_I,tot if none; or from any declared positive start. The first step is a substitution step.
   Stop at max|Δn/n| ≤ 1e-3 (ideal gas method: 1e-12, and this is the end). A start with several slots skips steps 1 and 2.
2. If E > 1: *stability* of that composition n° on the real method (step 5's test). A witness opens a slot (step 6).
3. *Descend* on the real method at the present number of slots: a substitution step, then Newton under the rules above, until the stop, at most 400 steps in **all descents of the solve together** (`steps`; a refused Newton step
   and the step taken in its place are one). When a slot has left, whether K_p is positive definite is unknown until it is formed for the slots that stay: stop (iii) and 4 (c) never use the answer of an earlier iterate.
4. *A slot leaves*, during 3:
   (a) below τ_β n_tot (1e-12) it is dropped, but the slot opened last not in the first two steps after its opening (its first amount is step 6's guess); two slots of one composition and volume (1e-6) are added into one (ADR 0064 D1);
   (b) **if Newton's solution has s_p ≤ −1 for some slot, the slot with the least s_p is dropped at once**, its matter goes to the others through Π, and 3 starts again. The state before the first
   of several removals in a row is **kept**, with its G_kept.
   (c) if some K_p was not positive definite at three iterates in a row, step 5's test is made now, at this iterate; a witness opens a slot when π < E, otherwise the descent goes on and (b) and (c) wait for ten steps.
   (d) at the fourth miss with several slots, the slot of least amount is dropped as in (b). If step 5 then asks to restore the kept state, which did not converge, then with a witness, once per solve, step 6 opens it
   at the state without the slot, and otherwise the exit is the typed `newton`.
5. *Stability* **at every state the descent returns, whatever its number of slots**: F5's trials from every slot (Wilson's K and 1/K on that slot's composition, and the near-pure starts once). A trial is a witness W if tm(W) < −1e-9; the W of least tm is used.
   For a trial that has not converged, 1 − ΣW is not tm: tm is formed from its definition at the last composition.
   - *After a removal by 4 (b) it was right* iff G ≤ G_kept + ε_G when there is no witness, or G < G_kept − ε_G when there is one. Otherwise the kept state is restored and 3 goes on from it; 4 (b) and (c) wait for ten steps, and until the slots change
     again no Newton or damped step is refused for m ≥ 100: it is cut to w = 1/m like any other.
   - *A phase below τ_β* (rule X13-Q8): when the slot opened for W leaves by 4 (a), W is **left unopened**: as long as G stays within ε_G of its value at that opening, a trial that ends within 1e-3 of W in every mole fraction is no witness. Other witnesses count as before.
   - No witness: this is the result (if some K_p is not positive definite: `stability`). It carries **`near_threshold`** iff a W is left unopened, or a slot was removed by 4 (b) or (d) since the last opening or restoration and G ≥ G_kept − ε_G.
   - A witness: step 6; the ninth opening is `phases`. The kept state is forgotten.
6. *Open or replace.* With π < E slots: **open** eW, taken from the slot with the largest room min_i n_ip/W_i among those with Σ_i W_i(μ̄_i(W) − μ̄_ip) < 0; e is halved from half of that room until
   Σ_i W_i(μ̄_i(W) − μ̄_ip) ≤ 0 at n_p − eW and G ≤ G(before) + ε_G. (`split` after 200 halvings.) The derivative decides because near a phase boundary the fall of G, of order tm², is below ε_G.
   At the limit π = E, **replace**: solve [B n_1 … B n_π] c = −B W; W enters with e = min over c_p < 0 of 1/|c_p|, the slots become (1 + e c_p) n_p, and the slot that reaches 0 leaves. At E = 1 this puts W in the place of the phase.
Every exit without convergence is typed with its stage (`balance`, `newton`, `substitution`, `steps`, `split`, `phases`, `stability`,
`enthalpy`) and returns no state.

**Why a slot removed wrongly comes back, and what ends the descent.** *It comes back:* the kept state is feasible. If the state reached without the slot is the least one, G ≤ G_kept; if G is above G_kept, or a witness is found with G not below it, the
removal gained nothing and the kept state is restored, slot included. *What holds:* a trial removal ends with the kept state, unchanged, or with a state whose G is below G_kept − ε_G, or with the result; every other step lowers G. So the G of the states that are kept or
opened never rises, and it falls by more than ε_G at every removal after which a slot is opened again: no state is opened twice.
*What does not hold* (corrected 2026-12-25; this text said that it cannot cycle): the ten steps after a restoration may lead nowhere. S8's C1 has three slots, two of them CO2 that differ by a trace of 1.7e-9 of CH4, and only that trace curves G along the split between them.
Newton asks for s_p ≤ −1; the state without that slot lies 2.4e-9 higher, so the refusal is right; then every Newton step has m ≥ 100 and was refused, and a substitution step moves the small slot by 4.9e-6 of itself. Ten steps later Newton asks the same. *Waiting longer does not help:*
the descent at these three slots is still under way after 2000 steps. *The rule:* the bound on m is there against directions that empty a slot. Here G has just shown that the slot stays, and a step cut to 1/m, which shrinks no slot by more than a factor e, is accepted only if G falls. So
the cut step is safe and makes the progress that the substitution step does not: C1 ends after 37 steps, C2 after 34, both with two phases (another slot had to leave). *What ends every solve* is the bound of 400 steps on the whole of it: with a state, or typed `steps`.
*Comparing with G at the last opening instead is not enough*: at N2 1, H2 2.62, H2O 0.79, 301.7 K, 9.82 bar a slot is opened at a state that is not yet stationary, removed, and opened
again at a G that is lower each time by less and less, eight times. *The replacement lowers G:* at a stationary state μ̄_p = Bᵀλ, and G is linear in the amounts of
phases of fixed composition, so G falls by exactly e |tm(W)|; some c_p is negative because wᵀ(Σ c_p n_p + W) = 0 with w > 0.
*Why 4 (b) and not the amounts alone:* at the one-phase solution the slot fades by 1 − tm* per substitution step, and Newton, which asks for s_p < −1, was refused by max|Δn/n| ≤ 1 each time: 27.6/tm* steps to τ_β, a band along every phase boundary (VL4: tm* = 9.2e-4, 3e4 steps).

**What `near_threshold` says.** The last removal of slots (4 (b) or (d)) left G within ε_G of the kept state's, so G did not decide between the two phase sets; the stability test did: the returned state has no witness (tm ≥ −1e-9), or its only witnesses are phases left unopened, which hold less than τ_β of all matter. *A reader may conclude* that the state with
more slots differs from this one by less than G resolves, and that the reported number of phases rests on the tangent plane alone. *A reader may not conclude:* (a) from the mark, how far in P, T or feed the boundary is; (b) from its absence, that no boundary is near. Not marked are a resolved
two-phase state, however small its second slot (its accuracy is σ of n_tot), a one-phase state that never opened a slot, and one whose slot left by 4 (a). The mark changes no value and fails no check. It is not the `near_threshold` of F5's stability report, which says that tm is close to
its threshold (ADR 0064 D7); ADR 0082 D8 serves the two in different objects.

**A slot that must vanish almost entirely.** Where (2.6) fails, the slot sits at 1e4 times its size or more, G does not resolve it and Newton asks for s_p just above −1: four misses, 4 (d), and the witness is found again. Its size is not learnt by descending to it, but step 6 opens a witness within a factor two
of it. Without that second opening CH4 1.2e-5 in H2O 2.45 (S8's M1, M2: 262 K, 2.42 MPa) is typed `newton` from −3e-8 to +1e-8 relative in T, in the reference kernel and in the build alike; with it the second phase is followed from 5.9e-11 of all matter to τ_β.

**A phase that holds less than τ_β (X13-Q8, decided).** Step 5 asks for a slot at tm* < −1e-9; 4 (a) and ADR 0064 D1 say that a slot below τ_β n_tot is no phase. Near a boundary the share of the new slot is β* = |tm*|/φ' (φ' of the share test), so for φ' > 1000 both can hold,
and the slot was opened and dropped until the typed `phases`. *The rule* decides by the share, not by tm*: the slot is opened, takes a substitution and a Newton step (one step of a growing slot multiplies it by 1 + s_p, so it reaches its size), and if it is then below τ_β the state without it is the result.
*Its error* is less than 1e-12 of all matter in the wrong phase and ½|tm*|β* in G/RT per mole. *Why no bound on tm\*:* φ' grows with K without a limit that the method knows. At N2 1, H2O 3e-7, 203 K, 1.27 MPa (S8's D1) tm* = −7.2e-7 and the share is 2.2e-13, so a bound of −1e-8 would type a right state.
*Why the two steps:* 1e-9 below the first state (Q8−1e-9) the share is 1.304e-12, a phase, but step 6 starts it below τ_β; dropped at once, it would be lost.

| P relative to 12141153.32889871 Pa (N2 0.0012, H2 0, NH3 0.4023, H2O 3.6919, 379.4 K) | +1e-8, +5e-9, +1e-9 | 0 | −1e-9 | −5e-9 | −1e-8 |
| --- | --- | --- | --- | --- | --- |
| share of the second phase, 40 digits | none asked for | 8.30e-13 | 1.304e-12 | 3.20e-12 | 5.57e-12 |
| result | one phase | one phase, marked | two phases | two phases | two phases |

**A limit: the split of a nearly pure fluid at (T, P) (finding X13-WO3a-SATURATION).** Between two slots of a fluid with a trace z of another, φ' lies between z(K − 1)² at the liquid end and z(1 − 1/K)² at the vapour end, and a rounding r in the difference of two μ̄ moves the split by r/φ'.
Where φ' < 1e5 r this exceeds the 1e-5 of stop (ii), and the exit is `newton`: T and P in binary64 do not say what the split is, so no rule can. *Measured* at 41 temperatures across the two-phase band of NH3 1 with Ar z at 315199.75820215076 Pa (265.354 K):

| z | 2.27e-12 | 1e-11 | 1e-10, 1e-9, 1e-8, 1e-7 |
| --- | --- | --- | --- |
| width of the band, relative in T | 3.1e-12 | 3.5e-10 | 4.4e-9 to 4.5e-6 |
| typed `newton` | 40 of 41 | 4 of 41, about 3.4e-11 of T | 0 |

A caller that knows the enthalpy gets the state from 2.5 (HJ3, HJ4 have such traces).

**Measured** (generator, binary64). All 23 cases of section 6.3 from 4 starts each (default, uniform, two spreads over 40 e-folds), real-method
cases with E > 1 from 2 more with two phases, VL1 to VL3 also from splits 0.05, 0.2, 0.5, VL3 also from the ascent point: all converge to the 50-digit
state within 6.3e-14 relative, traces included, in 2 to 12 steps, and G never rises above ε_G within a descent. 120 random systems (3 to 7 species, feeds down to
1e-25, 300 to 1000 K, 1 to 200 bar): 624 solves, all starts agree within 1e-11. At VL3's ascent point Newton has slope +14.947 and
K_p is indefinite; the rule takes a substitution step, a damped step and 5 or 6 Newton steps to VL3's state. Section 6.6 has the sweeps.

**Uniqueness.** For ideal phases G is convex on the feasible set, so the solution is the global minimum. For a non-ideal
method the claim is that of the stability test: local search (ADR 0064 D7).

### 2.5 Enthalpy specification and derivatives

**The state.** At (h, P) equilibrium is the feasible state of **largest entropy** with Ḣ(T, P, n) = ṁ(n) ĥ_O =: H. It is not the state of
least G among those with that enthalpy: at fixed (H, P), dG = Σ(μ_i + S h̄_i/C_p) dn_i, which is not zero where the affinities are.
AD1: S = 910.04373 J/(s K) at the registered state (825.95 K, ξ 0.8932) and 908.96 at ξ = 0.999999 (850.29 K), where G is 2.1e4 J/s *lower*.

**Theorem.** If n* is a state of least G at its own temperature T* and H(T*, n*) = H, then no feasible state with enthalpy H has a
larger entropy. *Proof.* For fixed n, S(T, n) − H(T, n)/T* has the derivative C_p(1/T − 1/T*), so with C_p > 0 it is largest at T*, where it is
−G(T*, n)/T* ≤ −G(T*, n*)/T* = S* − H/T*. A state (T', n) with H(T', n) = H thus has S − H/T* ≤ S* − H/T*. ∎
The conditions are C_p > 0 along the path at fixed n and G least **globally**; where the least root changes on the path, S − H/T* jumps by ΔS (1 − T_s/T*), of the sign of the smooth part.
So everything of 2.3, 2.4 and 2.6 applies at T*, unchanged, and only the search for T* is new. It needs step 5 at every T: with a local minimum returned at one of them H_eq is not monotone.

**The search.** G_min/(RT) is an infimum of functions of β = 1/(RT) that are each concave (∂²(G/RT)/∂β² = −RT² C_p), so it is concave, and
the enthalpy H_eq(T) of the least-G states **never decreases with T**, over a phase that appears included. Its root is bracketed by the method's temperature domain and found by
Newton with the slope 1/(∂T/∂Ḣ) of (2.4), stopped at |ΔT| ≤ 1e-12 T with |Ḣ − H| ≤ 1e-9 RT n_tot. No enthalpy in the domain's range: the method's domain refusal.
*Three rules of the path* (they choose the next T or the next start, and none of them accepts a state). (i) Between two known ends a Newton step longer than half the step before the last one is replaced by the midpoint: across a kink of H_eq(T) Newton can jump to and fro between two temperatures
while the bracket stays (H2's state N2 1, H2 3, H2O 1.92 at 149.61 bar: 409 and 543 K). (ii) If |ΔT| ≤ 1e-12 T but Ḣ is not within 1e-9 RT n_tot of H, Ḣ rises so steeply that T does not fix the split: the (h, P) system below is started from this state, and if that is not accepted the search goes on as when Newton leaves
the bracket. (iii) A T at which 2.4 ends typed does not end the search: with both ends known the (h, P) system is tried from them, else the next T is halfway to the farther end of the bracket; the seventh such T passes its type on. An unresolved slope (2.4 singular) counts as a step that leaves the bracket.

**The jump, and the steep rise.** At π = E + 1 (a pure fluid, an isomer pair) H_eq jumps at one T. With a trace of an inert it is continuous, but rises over a bracket too small for a search in T, and **a bracket closed at 1e-12 T is no
proof of a jump**: the lever rule then mixes a liquid and a vapour that are not in equilibrium for the trace (NH3 with Ar 1e-12: 31 times too much argon in the liquid). One rule serves both. Whenever Newton leaves the bracket and the states a
(H_a > H) and b (H_b < H) at its two ends are known:
1. *Start.* w = (H − H_b)/(H_a − H_b), T = wT_a + (1 − w)T_b, and the slots of w a and (1 − w) b together, each on the branch (low or high root) it has there; a slot of a and one of b are added into one when their volumes
   differ by less than 0.2 in ln v and their mole fractions by less than 0.1. More than E + 1 slots: go to 4.
   If slots were added and step 3 does not accept, steps 2 and 3 are repeated with none added: close to a critical point two phases are as near as that (S8's N2: ln v differs by 0.155).
2. *Solve the (h, P) system* at this number of slots by Newton in (ln n, T): the matrix of (2.4) with the right-hand side

       [ b − Σ_p B n_p + Σ_p B M̂_p⁻¹ μ̄_p ;  n_pᵀ μ̄_p ;  Σ_p Ḣ_p − H − Σ_p h̄_pᵀ M̂_p⁻¹ μ̄_p ],   Δn_p = s_p n_p + M̂_p⁻¹(Bᵀλ − μ̄_p − h̄_p θ),  ΔT = −RT² θ.    (2.5)

   It is (2.2) with one more linearised condition, Σ_p (h̄_pᵀΔn_p) + C_p ΔT = H − Σ_p Ḣ_p. Each Δ ln n is clipped to [−1, 1], the amounts go through Π, ΔT is clipped to T/50. **It has converged** when M = max(|Δ ln n|, |ΔT|/T) ≤ 1e-12, or when all of this holds: M no longer
   halves, the last M and every |s_p| are ≤ 1e-2, σ ≤ 1e-8, and σ ≤ 1e-12 or no longer halves. σ is that of 2.4 with |ΔT|/T in the maximum: max(|ΔT|/T, max_p max(|s_p| N_p/n_tot, max_i |Δn_ip/n_ip − s_p|)). The state carries `accuracy` = σ.
   It gives up after 40 iterations, when T leaves the bracket by more than 1e-5 T, when s_p ≤ −1 three times in a row, or when a slot falls below τ_β.
3. *Accept* iff every K_p is positive definite and step 5 of 2.4 finds no witness from any slot at this T. By the theorem it is then the state, whatever the start was.
4. Otherwise halve the bracket and go on. A bracket below 1e-12 T with no accepted state is the typed failure `enthalpy`.
At π = E + 1 T is fixed by equilibrium, not free, and (2.5) is regular there (below), while (2.2) is not. HJ1 (no reaction), HJ2 (reactive) and HJ3, HJ4 (trace) register it.

*Why σ and not M.* The amount of a slot is the difference of balances, so rounding moves it by 4e-16 to 1e-13 of n_tot: a slot of share 1e-10 has Δ ln n of 1e-6 to 1e-3 for ever, and a stop at 1e-8 is not reached although the state is right (S8's J1 to J4). σ counts the slot's own scale s_p by its share.
It does **not** weigh the rest of Δ ln n: that is the slot's composition, and a share of 1e-10 times an error of 100 % would pass. Traces, in the large slot and in the small one, are therefore resolved relatively as before: against 40 digits the mole fractions of the small slots of J1 to J4 and J6 are right
within 5.3e-12 relative, HJ3 and HJ4 within 5.4e-13. M must have stopped halving as well, so that nothing Newton can still improve is left.
*Why T may leave the bracket, and why that is safe.* The lower end is a state of 2.4, which returns one phase as long as tm* ≥ −1e-9. That is true up to 1e-9 RT/Δh, relative in T, beyond the boundary (Δh: heat taken up per mole of the new phase formed), so an end can lie on the wrong side of the T sought: by 1.1e-10 T at the bubble point J6, and by 2.8e-7 T at N3, where two liquids are nearly alike and Δh is about 2e-3 RT.
The slack of 1e-5 T covers Δh ≥ 1e-4 RT. It cannot return another state: the bracket serves the start and the giving up, while step 3 accepts by K_p, by the stability test at the T found and by Ḣ = H, and those are the conditions of the theorem.

**Derivatives.** With θ = d(1/(RT)) = −dT/(RT²), h̄_p, v̄_p the partial molar enthalpies and volumes and m_p = h̄_p θ + v̄_p dP/(RT), the
conditions differentiate to dn_p = ds_p n_p + M̂_p⁻¹(Bᵀdλ − m_p) and the bordered symmetric system

    [ Σ B M̂⁻¹Bᵀ       B n_p    −Σ B M̂⁻¹h̄          ] [ dλ ]   [ B dn_I + Σ B M̂⁻¹v̄ dP/(RT)       ]
    [ (B n_p)ᵀ         0        −Ḣ_p              ] [ ds ] = [ V_p dP/(RT)                      ]    (2.4)
    [ −(Σ B M̂⁻¹h̄)ᵀ   −Ḣ_p     Σ h̄ᵀM̂⁻¹h̄ + RT²C_p ] [ θ  ]   [ κ dP − dḢ − Σ h̄ᵀM̂⁻¹v̄ dP/(RT)     ]

(sums over p; Ḣ_p = n_pᵀh̄_p and V_p = n_pᵀv̄_p of phase p; C_p and κ the derivatives of the total Ḣ in T and P at fixed amounts).
At (T, P), drop the last row and column with θ given. For locally stable phases (2.4) is regular iff the vectors (B n_p, Ḣ_p) are linearly
independent. *Proof.* With a zero right-hand side, rows 1 and 3 give, with the Hessians H_p of 2.4, Σ_p dn_pᵀH_pdn_p = −θ Σ_p h̄_pᵀdn_p = −RT²C_p θ² ≤ 0, so θ = 0 and
dn_p = ds_p n_p (the kernel of H_p); then Bᵀdλ = 0, dλ = 0, and Σ_p ds_p (B n_p, Ḣ_p) = 0. ∎
So it serves π = E + 1 as well, where the system at (T, P) does not exist: **at (h, P) the implementation uses (2.4), never a nested derivative.** Special case: one component, two phases gives dT/dP = TΔv/Δh (HJ1, within 1e-18). It is singular for two slots of one
composition, at a spinodal, and at (T, P) where B n_1 ∥ B n_2 (a reactive azeotrope: the split is not determined).

**Zero columns.** Only a component j ∉ S+ has the zero column. A product absent from the feed is in S+ and has the column of (2.4) like any other:
AD1, adding CO2 at 600 K, ∂n_CO2/∂n_I,CO2 = 0.95113366 and ∂T/∂n_I,CO2 = −82.168694 K s/mol. For j ∉ S+ the zero is a convention for a
frozen S+: a real amount of j changes S+ (an absent inert would come out with derivative 1). The zero pattern of n_I is compared at closure; if it
changed, the point is reopened. The columns of `rx` in n_I have rank E at fixed (T, P): that is correct, not a defect.

### 2.6 Phases

- *Slot limit.* **Of the result, not of the search:** at TP at most E phases, otherwise E + 1, with E = rank B. A witness at the limit replaces a slot (2.4 step 6). This replaces "C" in ADR 0064 D1 for a point
  with R ≠ ∅ (the phase rule with C − E independent reactions). A single isomerisation (E = 1) at TP is one phase, but it can have two local minima of one phase, vapour-like and liquid-like (IS1), so step 5 is needed there too. The (E + 1)th phase
  arises only from (2.5), never from a solve at TP.
- *Stability test unchanged, at (T, P) and at (h, P).* At equilibrium the tangent plane over species is μ̄ = Bᵀλ, the same plane F5's test uses at
  composition n_p. So F5's `stability()` at the equilibrium composition and **its own T** is the exact test of the reacting system, over S+; by 2.5's
  theorem it is also the test for the largest entropy. A comparison of G between states of different T decides nothing.
- *The signature* of `rx` is an ordinary `phase_set` coordinate (ADR 0064 D3). The outlet connection's own flash at
  (n_O, ĥ_O, P_O) must give the same phases; that is assertion A14, not a new row.

### 2.7 Traces and underflow

ln n_i is the working variable, so no floor is applied. A result below 2.2250738585072014e-308 (the least normal double)
is returned as +0.0 with the notice `trace_underflow(<instance>, <c>)`. Relative accuracy of traces is claimed for the
point `rx`, **with the basis of 2.2 and b from exact sums**; with a basis fixed by the feed it is false (ST1 to ST10 and TR1 all fail, the
control in the generator). On the connection, n_O is accurate to the row tolerance of `mole` (absolute); no relative claim is made there.

### 2.8 Why not reaction extents

n = n_I + N ξ holds a species only to the spacing of doubles at its **fed** amount. Best case (exact ξ, rounded once), largest relative error of an amount:

| | EQ1 to EQ4, EQ6 | VL1 | VL2 | VL3 | EQ5 | ST1 | ST2, ST4 | ST3 | TR1 | TR2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| extents | ≤ 3.1e-16 | 1.5e-14 | 1.1e-9 | 1.3e-6 | 3.0e-3 | 4.9e-2 | 1 | 4.2e-6 | 1.4e-6 | 9.5e-3 |
| 2.4, worst start | ≤ 3.5e-14 | 2.3e-14 | 8.4e-14 | 2.8e-14 | 1.9e-14 | 1.5e-14 | 4.9e-14 | 7.1e-15 | 1.4e-14 | 2.3e-14 |

So extents do as well on EQ1 to EQ4 and on EQ6 (its trace O2 is a product and equals ξ; the first version of this text said they fail there, which was false), and
they fail wherever a fed species is consumed to a trace: every complete conversion, which is what a Gibbs reactor is mostly used for. Extents
measured from complete conversion instead of the feed would hold these, but the reference state then has to follow the solution, which is what the
basis of 2.2 does. The choice stands for that reason and for positivity without step cuts. Its linear system has size E + π against C − E for
extents; that is no argument either way. Extents stay right for kinetics (section 3), where they are the physical unknowns.

## 3. Kinetic units

### 3.1 Rate laws

Today the data model admits a `kinetics` envelope `{kind, version, …}` on a reaction set (ADR 0062 D5, D11), registers no
kind, and refuses every set that has one. X13 registers one kind, **`power_law` 1.0.0**, whose body is per reaction r:

`{k_ref: Quantity, T_ref: Quantity, E_a: Quantity, orders: {<c>: number}, reversible: bool}`, and per set
`driving: "partial_pressure" | "fugacity" | "concentration"`.

With a_c = x_c P/P°, x_c φ_c P/P°, or (x_c/v)/(1 mol/m³), and k(T) = k_ref exp(−(E_a/R)(1/T − 1/T_ref)):

- irreversible: r = k Π_c a_c^α_c;
- reversible: **r = k (Π_c a_c^α_c − K⁻¹ Π_c a_c^(α_c + ν_c))**, K from the method's g°.    (3.1)

Because every a is dimensionless, k_ref always has the kind mol/(m³ s), whatever the orders. **Where Π_c a_c^α_c > 0**,
r = k Π a^α (1 − Q/K), so r is zero exactly where the affinity ln(K/Q) is zero and has its sign: r · ln(K/Q) ≥ 0. (3.1) is written as a
difference because the product form is 0·∞ when a reactant is absent.

**Where Π a^α = 0** the rate is −k K⁻¹ Π a^(α+ν) ≤ 0: right in sign, and zero if that product vanishes too. Then the reaction rests away from
equilibrium. The rules below admit this: α_CO = 2, α_H2O = 1 (reverse orders 1, 0, 1, 1) with CO2 and H2 fed gives r = 0 at the inlet, and a
plug flow of any length returns the feed, while equilibrium has CO 0.245857247108 (KC5). It is what the declared law says, so it is not refused, but it is
never silent: the notice `reaction_at_rest(<instance>, <r>)` is given when both terms of a reversible rate are exactly 0 at the outlet
state. "A long reactor is the Gibbs reactor" (PF3) holds only if every reaction is reversible and none is at rest at the inlet.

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

**Second start, after a failed solve only** (D08-X13-R5, ruling 7). From ξ = 0 Newton fails on a tank that heats itself faster than its flow
cools it: with f(ξ) = V r(ξ) − ξ and f'(0) > 0 the first step goes to a negative extent. Such a tank has a steady state (KC6), and the way there is
its own start-up: dξ/ds = f(ξ) from the start's extents, with the outlet's other variables from the inlets, ξ and the duty (or T, when it is
specified). For one reaction it ends at the first root above ξ = 0, the least converted steady state; for several it is the same march on the vector ξ.
When the first solve ends in an outcome of `v2_repropagation.RETRY`, each `std.cstr` is started once more at the end of this march
(`settle` of `x13_ignition.py`, the reference for its result), in the propagation order; the second solve is used only if it converges. So a run that
converges at the first solve is unchanged to the bit.
- Step σ: δ = (I/σ − ∂f/∂ξ)⁻¹ f(ξ). First σ = 1e-2 n_tot/max|f|. σ is at most half the growth time 1/μ, μ the largest real part of the eigenvalues
  of ∂f/∂ξ, while μ > 0: a longer step can jump over a root.
- Error e = (σ/2) max|f(ξ + δ) − f(ξ)|/n_tot. For e > 1e-2: repeat with σ·max(0.1, 0.9 √(1e-2/e)); else accept, and σ·min(10, 0.9 √(1e-2/e)).
- A trial with a negative amount or T outside the method: σ/4. When the move is then below 1e-6 n_tot: stop, `exhausted` or `domain`.
- End: μ ≤ 1e-9 J, J the largest entry of |∂f/∂ξ|, and Newton's step δ_N ≤ 1e-10 n_tot. Reactions that stop together have a line of rest states: ∂f/∂ξ is singular there and its largest
  eigenvalue rounding of either sign. So δ_N is the least-squares step without the singular values below 1e-9 of the largest, and the part of f that it leaves has to be ≤ 1e-10 n_tot J (R-1291). After 400 accepted steps: stop, `steps`. The registered cases take 17 and 18 steps.

**Third start, for a tank in a recycle** (D08-X13-R6, ruling 12). When the second start gave no converged result, the flowsheet has a `std.cstr` and the first
start discarded the state of a tear, there is one propagation more with those tears empty: amounts 0, ĥ and P as discarded. The tanks march as above, now on
what the feeds bring. In this propagation, and in no other, `std.splitter` gives each branch its part of the inlet, not a copy of it
(D08-X13-R7, ruling 14; W9): with the whole outlet in the recycle Newton's matrix is singular. Then each tear takes the state that its source gave in this same propagation, and one solve starts there. It is used only if it
converges, with the attempts and counters of all three solves; `start_source` stays `initializer_repropagated`. A refusal or a numerical failure on the way ends it and
the run reports its first result. So a run that converges at the first or the second start is unchanged to the bit. Not covered: a tear that is the mixed inlet of the tank. *Proposed, 2027-01-01 (X28F, R-1474):* "the flowsheet has a `std.cstr`" goes from the condition: ADR 0065 Amendment 15 gives this start to every flowsheet with a declared tear. For a flowsheet with a tank nothing changes.

A stop, or a last solve that fails, gives the notice `steady_state_not_found(<instance>, <reason>)` on the failed run: `exhausted` (a component is used
up while its declared rate stays positive: on this path the law has no steady state, KC8), `domain`, `steps`, or `flowsheet` (the tank has a state,
the flowsheet did not converge from it). Its text names `initialization_hint`. Not promised: that a state which only a recycle or a feed-effluent
exchange sustains is found, or that two roots closer than one step are told apart.

### 3.3 `std.pfr`

Steady plug flow, isobaric at `p_spec`, one phase. Unknown functions of z ∈ [0, 1] (volume fraction): ξ_r(z), and
n(z) = n_I + N ξ(z), so the element balance holds identically. dξ_r/dz = V r_r(T, P, n), ξ(0) = 0.
Structural parameters: `elements` N (integer, 1 to 256) and `thermal`:
`uniform_flux`: Ḣ(z) = Ḣ_I + z Q (Q = 0 adiabatic); `isothermal`: T(z) = T_R, an owned variable, with Q the total duty.

**Discretisation:** N equal elements, 3-stage Radau IIA collocation (Hairer and Wanner, *Solving ODEs II*, 1996, IV.5):
L-stable, last stage at the element's end, **order 5 where the rate is smooth along the path**. A forward or reverse order q ∈ (1, 4), not an
integer, of a species absent at the inlet gives r a term in ξ^q there and lowers the order to q + 1: PF4 has q = 1.5 and falls by 5.6 per
doubling, 2^2.5, not by 32. The case is admitted, without a graded first element: its error is small (5.9e-9 at N = 8, below the threshold of the
check), and the check below measures it whatever the order is. With e = 1..N, i = 1..3, s = √6:

c = ((4 − s)/10, (4 + s)/10, 1), and the matrix a:
(88 − 7s)/360, (296 − 169s)/1800, (−2 + 3s)/225; (296 + 169s)/1800, (88 + 7s)/360, (−2 − 3s)/225; (16 − s)/36, (16 + s)/36, 1/9.

- `colloc[<r>][<k>]`: ξ_r,(e,i) − ξ_r,(e−1,3) − (V/N) Σ_j a_ij r_r at node (e,j) = 0, k = 3(e − 1) + i;
- `node_h[<k>]` (`uniform_flux`): H_k − Ḣ_I − ((e − 1 + c_i)/N) Q = 0; the node's point is (H `extensive`, P);
- `iso` (`isothermal`): ṁ_O ĥ_O − Ḣ^TP(n_O, T_R, P_O) = 0; the node's point is (T_R, P);
- `mole[<c>]`: n_O,c − n_I,c − Σ_r ν_cr ξ_r,3N = 0; `rx_p`; `rx_energy`.

All 3N node points are rows and points of the flowsheet system, so the property calls are one batch per iteration, and
residual and Jacobian are one function. The start is a march, element by element, of the same equations (`initialize`).
Where Newton in an element fails from the state at its start (a reaction that ignites inside the element), it is tried once more from the end of
the march of 3.2 with f = V r(ξ), from the same state: the equilibrium, or the spent feed, far downstream. Only when that fails too is the element
unresolved (item 1 below). The verifier judges the result as any other (item 2; PF6; D08-X13-R5, ruling 7).
Why not finite volumes: order 1 or 2 needs far more points for the same error. Why not an adaptive integrator inside a block:
its step choice makes the residual discontinuous in the inlet.

**Error control.** N is the revision's and is never changed silently (it is structural and enters `model_version`).
1. *Before:* on first-order decay all stages stay positive while k V/N < 5.14892565; above it a stage is negative, which
   the rate law reads as an invalid trial. A march that fails for this reason reports
   `discretisation_unresolved(<instance>, <elements>)`.
2. *After:* the verifier marches the same reactor with 2N and 4N elements and estimates **ε = (4/3) max_r |ξ_N − ξ_4N|**. The check
   `discretisation.<instance>` passes iff ε ≤ 1e-6 · max_r |ξ_4N|. It also reports the observed order
   p̂ = log2(d₁/d₂), d₁ = max_r |ξ_N − ξ_2N|, d₂ = max_r |ξ_2N − ξ_4N|, **unclipped, and the check fails when p̂ < 1**; no order is formed when d₂ ≤ 1e-11 max_r |ξ_4N| (the grids agree to rounding), so the verifier's march is solved
   to 1e-13. A miss fails the certificate and reports ε, p̂ and the suggestion N' = ⌈N (ε/tol)^(1/min(p̂, 5))⌉ when p̂ ≥ 1, 4N when it is not.
   *What ε is:* e_N ≤ |ξ_N − ξ_4N| + e_4N, so ε ≥ e_N whenever e_4N ≤ e_N/4, that is when two doublings gain a factor 4 between them (order 1
   is enough). It is an estimate, not a bound: no finite set of grids proves that condition. The two-grid form (32/31)|ξ_N − ξ_2N| assumes order 5
   and falls below the error whenever a doubling gains less than 32. On adiabatic ignition (62 cases, N = 2 to 16) it does so in 60,
   down to 0.81 of the error; the three-grid form does not in these 62 (least ratio 1.32), nor on PF2 and PF4. **It can:** an implicit element that contains the ignition point has no unignited solution. If the
   true ignition lies just beyond the outlet, all three grids ignite in their last element and agree near equilibrium: PF5 has ε = 7e-8 and an error of 0.79. The departure from equilibrium
   after one element grows as 1/h, so the raw order is −1 where every grid takes the same kind of solution, and p̂ < 1 fails it. In a scan of 66 such marches (E_a 120 and 300 kJ/mol, k at 0.95 to 0.9995 of ignition, N = 1, 2, 4) ε alone passes 21 outlets with errors up to 0.84; with the order none passes.
   **An ignited element has a second solution** (stage 1 cold, ruling 13), and rounding decides which one a march takes: for PF5 and PF7 the order is one of eight numbers, all below 1. At 260 kJ/mol one of the eight is 1.04, so the order rule is no proof there (X13-V7-TWO-OUTLETS).
   (closed, X13-WO13; R-1441.) The check's own marches now take the all-hot solution wherever they find stage 1 cold and stages 2 and 3 hot, so two ends are left: HHH, order about −1, and CHH, order at most 0.51 (the solver's own grid can still be cold). Both fail. Shown for one reaction: ruling 13's derivation, and a scan of
   150 marches of the shift (120 to 350 kJ/mol) in which no wrong outlet passes, with the largest order 0.472 (CHH) where ε is below its limit.
   **For two reactions it does not hold (X13-V7-SLOW-SECOND, open):** beside a false ignition a slow second reaction moves by an extent proportional to the element's length. That makes the order 1, and where the extent is small ε passes: at 300 kJ/mol, N = 1, with methanation at k(500 K) = 3e-8, ε is 0.10 of its limit and the order 1.070, on an
   outlet wrong by 0.73 mol/s. All grids are all hot there, so the choice of the solution does not help (`benchmarks/x13/two_outlets.py`).
   3. *The jump rule* (D08-X13-R9, ruling 16, R-1445; replaces nothing above; **built by X13-WO20**, order W10). Where ε and p̂ both pass, the check looks for the first element of its 4N march that **jumps**: for some reaction r whose extent changes by more than 1e-11 max_c n_I,c in the element,
   |1.5580782 ξ_r,1 − 0.8914115 ξ_r,2 + ξ_r,3/3 − ξ_r(z_e)| > 0.01 max_i |ξ_r,i − ξ_r(z_e)|. That is the parabola through the three stages, read at the element's beginning; an ignited element misses by at least 1/3. If there is none, the verdict stands and nothing is computed. If there is one, the check marches on from the beginning of that element in steps of at most 1/(4N) that do not jump,
   with a node at z = 1 − 1/1024 and one last step from there. With ξ* the outlet of this march the check also needs (4/3) max_r |ξ_N − ξ*_r| ≤ 1e-6 max_r |ξ*_r|. If the last step jumps, it fails. In every march of the check an amount from −1e-15 max_c n_I,c up to 0 is read as 0 (2026-12-29, X13-WO21): it is a component not fed, with rounding. This closes X13-V7-SLOW-SECOND, and finds a second wrong outlet that ε and p̂ pass, an ignition placed wrongly inside the reactor (X13-V7-PLACE).
   *What the check still cannot see:* (a) a false outlet on which the three grids agree to 1e-11, or approach each other by a factor 2 or more by accident: three outlets carry no more information than that, and refining N is the only test; (b) an extent whose
   own difference is small beside the largest one (ε and p̂ are taken over the largest); (c) which of several solutions of one element was taken, if every grid takes the wrong one; (d) an error of the model, not of the grid;
   [2026-12-28, X13-WO20, by `docs/reviews/LINE08-X13-check3.md`] (e) a cooled reactor, or one with an endothermic reaction beside an exothermic one, that stands near the unstable balance of its heat: every grid can stay on the balance, without a jump, while the reactor ignites or is quenched (X13-V7-BALANCE); (f) an autocatalyst fed below 1e-11 of the largest feed.

## 4. What the verifier checks independently

It uses a fresh composition, its own rate and equilibrium code (no import of the solver's), the claimed slots of `rx` (ADR 0081)
and ν and element matrices read from the revision and records, never from the unit.

- **V1 Conserved amounts**, `conserved_balance.<unit>.<basis row or element>`, on the claim of `rx`:
  |Σ_p A n_p − A n_I| ≤ 1e-10 · Σ_c |A_c| n_I,c **of that row**, so a trace element is judged at its own size. On the connection
  the present check (3) (equilibrium and kinetic units) or the same sum within the flow tolerance (Gibbs unit).
- **V2 Affinity**, `reaction_equilibrium.<unit>.<k>`: |ln(Q_k/K_k)| ≤ 1e-8 for an exact basis of the reactions over S+, in
  each phase. Reactions are chosen by the verifier from the records.
- **V3 Support:** the verifier's own S+ equals the set of non-zero amounts.
- **V4 Phases:** ADR 0064 D7's checks on `rx`, over S+, at the claimed T. With V2 and V5 this certifies the largest entropy at (h, P) (2.5's
  theorem), to the reach of a local stability search. No check compares G between states of different T.
- **V5 Energy:** check (4) unchanged. It is a heat of reaction because every reacting component has a formation datum;
  otherwise `reaction_heat_datum` (kinetic units) or refusal (equilibrium units).
- **V6 Rates:** `rate.<unit>.<r>`: |ξ_r − V r_r| within the flow tolerance; for a reversible reaction also r_r ln(K/Q) ≥ 0,
  where the product counts as 0 if r_r is exactly 0; if both terms of r_r are exactly 0, the notice `reaction_at_rest` must be present.
  ln φ and v are read on the branch that holds the claimed root, by the reader of the phase check (`audit.on_branches`), and on a method without a
  phase face from the fresh provider's own evaluation at the claimed phase (D08-X13-R5, rulings 3 and 8). An unreadable root is no pass.
- **V7 Discretisation** (`std.pfr`): section 3.3, the unclipped order included. The check's marches take the all-hot solution of an element that ignites (3.3; X13-WO13). For `isothermal` also `isothermal.<unit>`: |H(ξ_N, T_R) − (Ḣ_I + Q)|, H from the check's own march at the
  claimed T_R, within the unit's energy tolerance τ_E. The marches take T_R from the state, and Q is free, so no other check ties T_R to the outlet (ADR 0082 Amendment 1-9, Proposed; R-1290).
  (D08-X13-R9, ruling 16; built by X13-WO20.) V7 also fails where its 4N march has an element that jumps and a march in steps that do not jump ends elsewhere, or jumps in the last 1/1024 of the reactor (3.3, item 3).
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
| `reactions_not_conservative(<instance>)` | equilibrium unit, no w > 0 with wᵀν = 0 for all its reactions (2.3 C1) | binding |
| `condensed_phase_unsupported(<instance>, <c>)` | equilibrium unit, a reacting component anchored on a solid form (2.3 C2) | binding |
| `rate_order_unsupported(<set>, <r>, <c>)` | an order, or a reverse order, outside {0} ∪ [1, ∞) | binding |
| `rate_equilibrium_inconsistent(<set>, <r>)` | `reversible` without `driving: fugacity` | binding |
| `reaction_phase_ambiguous(<instance>, <signature>)` | two phases at a kinetic point | opening, closure |
| `discretisation_unresolved(<instance>, <N>)` | 3.3 | start, closure |
| `reaction_equilibrium_not_converged(<instance>, <stage>)` | 2.4 or 2.5 ends without convergence; the stage is named (list in 2.4), no state is returned | opening |
| notice `trace_underflow(<instance>, <c>)` | 2.7 | evidence |
| notice `reaction_at_rest(<instance>, <r>)` | 3.1 | evidence |
| notice `steady_state_not_unique_checked(<instance>)` | every kinetic unit | evidence |
| notice `steady_state_not_found(<instance>, <reason>)` | `std.cstr`, 3.2: the solve failed from both starts; `reason` is `exhausted`, `domain`, `steps` or `flowsheet` | evidence of a failed run |
| notice `rate_beyond_resolution(<instance>, <r>)` | `std.cstr`: V times the reverse term of r_r at the run's last state is at least 2e13 times the tolerance of the row `rate[<r>]` (2e4 mol/s at 1e-9): rounding of ĥ alone moves the row by a fifth of its tolerance or more (KC2). `std.pfr`: the same with max over e, i of (V/N) Σ_j \|a_ij\| r_b,r(e, j), the reverse flow of one element, and the row `colloc[<r>][<k>]` (PF5; D08-X13-R6, ruling 11); with `isothermal` it comes early, by a factor of about ten | evidence, converged or not |

`references_invalid(<instance>, one_sided)` (ADR 0065 Amendment 9-1) is given for a reaction with only products or only reactants, on every unit and
before `reactions_not_conservative`, which then answers two-sided sets.

A state with T outside the records' range is refused by the method's domain, unchanged.

## 6. Registered cases

### 6.1 Data

`records` in the JSON: M, T_c, P_c, ω of `benchmarks/l01` and `m01`; CO from Lemmon and Span (2006). b0..b4 are the
low-range NASA-7 coefficients (McBride, Gordon and Reno, NASA TM-4513, 1993) from Cantera 3.2.0 `nasa_gas.yaml`, whose SHA-256
equals the one `benchmarks/s10/nasa7-low.json` records: b_k = a_(k+1)·1000^k, exact in decimal and rounded once to binary64, the
form M01, L01 and S10 use (13.5). Δf h° (2 decimals, elements 0) and s° (4 decimals) are the
polynomials' values at T°, so h, s and c_p have one source. k_ij = 0 for every pair. The record file `benchmarks/x13/components.yaml`
is generated from `records` and vetted by `benchmarks/x13/records-vetting.json` (13.5).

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
| EQ2 | CH4 1, H2O 3, CO, CO2, H2 | 1000 K, 25 bar | ideal | CH4 0.495313272625891 | two reactions, mole change |
| EQ3 | as EQ2 | as EQ2 | PR | CH4 0.498008066103983, CO 0.185524868651536, H2 1.82244286693253 | ln φ enters; mutations below |
| EQ4 | N2 1, H2 3, NH3, Ar 0.1 | 700 K, 150 atm | PR | NH3 0.843730478350077 | strong non-ideality, an inert |
| EQ5 | CH4 1, H2O 3, N2 1e-20 and CO, CO2, H2, O2, NH3, Ar | 800 K, 1 bar | ideal | O2 1.42247873124357e-26, N2 1.42519501590731e-34, NH3 1.99999999999997e-20, Ar 0 | trace element, trace product, absent element |
| EQ6 | CO 1, CO2 1e-20, O2 | 1000 K, 1 bar | ideal | O2 3.70691703012307e-61 | the trace that element amounts lose |
| EQ7 | CO 1, CO2, O2 | 1000 K, 1 bar | ideal | the feed, bitwise | forced zero, no absent element |
| EQ8 | CH4 0.5, H2O 2, CO 1, CO2 0.1, H2 0.3; R = shift | 700 K, 25 bar | PR | ξ 0.88606152509807; CH4 0.5 exactly | declared reactions; unrestricted, CH4 would be 0.798447786292644 |
| AD1 | CO 1, H2O 3; from 600 K, Q = 0 | 1 bar | PR | T 825.950660728180 K, ξ 0.893207516646601 | exothermic |
| AD2 | CH4 1, H2O 3, H2 0.2; from 1000 K, Q = 0 | 25 bar | PR | T 837.241952684277 K, CH4 0.830740742078498 | endothermic, two reactions |
| VL1 | CO 1, H2O 3 | 440 K, 25 bar | PR | CO 0.00230695459035449, liquid 1.08162 | condensation doubles the unconverted CO (one phase: 0.00108947360843135) |
| VL2 | N2 1, H2 4, Ar 0.5 | 340 K, 100 bar | PR | N2 3.85365362530512e-08, liquid 0.907481 | condensing product, trace reactant |
| VL3 | as VL2 | 300 K, 100 bar | PR | N2 2.0708852725488e-11, liquid 1.763127 | Newton can climb: ascent point below |
| HJ1 | NH3 1 (alone), Ḣ = -61986.10673129994 W | 10 bar | PR | T 298.144688950301 K, vapour 0.25 | π = E + 1: the enthalpy lies in the jump |

**Near-stoichiometric and trace feeds**, all ideal, 1 bar. ST1 to ST3, ST5 to ST10 and TR1 are roots of one scalar equation; ST4 and TR2 satisfy the
optimality conditions at 50 digits. ST9 and ST10 need two inlets: 1 + 1e-20 is not a double.

| Id | Feed | T | Result |
| --- | --- | --- | --- |
| ST1 | H2 2, O2 1; H2O | 500 K | H2 1.40022168603468e-15, O2 7.00110843017340e-16 |
| ST2, ST3 | CO 2, O2 1; CO2 | 500, 700 K | CO 5.26601453653045e-17, 2.31895738955144e-11 |
| ST4 | CH4 1, O2 2; CO2, H2O, CO, H2 | 600 K | O2 5.55165325698577e-13, CH4 2.67698086346776e-45 |
| ST5, ST7, ST9 | ST1 and a second inlet with O2 1e-6, 1e-12, 1e-20 | 500 K | H2 3.70493258572566e-20, 3.70489734399191e-17, 1.40021501939975e-15 |
| ST6, ST8, ST10 | ST1 and a second inlet with H2 1e-6, 1e-12, 1e-20 | 500 K | O2 1.37265254647721e-33, 1.37265185261527e-21, 7.00107509687975e-16 |
| TR1 | H2 2e-15, O2 1e-15, Ar 1; H2O | 500 K | H2 1.11135668865890e-25: both reacting elements are traces, and stoichiometric |
| TR2 | H2O 1, H2 1, CO2 1e-18, N2 1e-20; all nine | 700 K | CH4 9.88691186419947e-19, CO 1.08578243302178e-21: C and N are traces |

**Starts.** Every case runs from `cap` (2.4 step 1), `uniform`, `spread` and `spread_reversed` (ln n_i = ln n_I,tot − 40 {(i + 1) 0.6180339887498949}, {} the
fractional part, i from 0 over S+, and its mirror 40 (1 − {})); real-method cases with E > 1 also from the two spreads as two phases, in both orders.
**VL3's ascent point** (`globalization_controls`): the one-phase reaction equilibrium of VL3, with 5 % of the attainable amount of its witness split off.

The liquid of VL1's feed appears at 460.298362563 K at 25 bar. Mutations of EQ3, largest change of an amount: s° set to 0
1.79; h set to 0 1.18; ln φ dropped 0.0098; P° = 101325 Pa 0.0083 mol/s. The tolerance below is 1e-9: seven decades lower.

### 6.4 Kinetic cases (reaction CO + H2O = CO2 + H2)

| Id | Definition | Result | Why registered |
| --- | --- | --- | --- |
| KC1 | CSTR, r = k a_CO (partial pressure), 700 K, 2 bar, CO 1, H2O 1, k_ref 2 mol/(m³ s) at 700 K, V 1.5 m³ | Da = 3, ξ = 0.75 | closed form, independent of the equation of state |
| KC4 | KC1's data with N2 + 3 H2 → 2 NH3, r = k a_N2, N2 1, H2 3 | ξ = (10 − √52)/4 = 0.697224362268005 | closed form with a mole change, on a method without s |
| KC2 | CSTR, reversible (3.1), 700 K, 25 bar, CO 1, H2O 2, CO2 0.1, k_ref 0.05 | ξ(0.1 m³) 0.343950040555903, ξ(10) 0.889029242861592, ξ(1e6) 0.908675018045963; equilibrium 0.908675221377514 | tends to the Gibbs state as 1/V |
| KC5 | CSTR and PFR, CO2 1, H2 1 fed, 700 K, 1 bar, (3.1) with α_CO = 2, α_H2O = 1, any k and V | ξ = 0 exactly, notice `reaction_at_rest` | both terms vanish; equilibrium has CO 0.245857247108 |
| KC3 | CSTR, adiabatic from 500 K, 1 bar, CO 1, H2O 3, r = k a_CO, k_ref 4 at 640 K, E_a 120 kJ/mol, V 1 m³ | T = 500.545872987958, 640.855835595682, 756.491983436818 K | three steady states |
| PF1 | KC1 in a PFR, isothermal | exact 1 − e⁻³ = 0.950212931632136; discrete N = 4: 0.950208488702192, N = 8: 0.950212786440731 | the **discrete** outlet is a closed form: 1 − R₃(−Da/N)^N |
| PF2 | PFR, adiabatic from 600 K, 1 bar, CO 1, H2O 3, reversible, k_ref 10 at 700 K, E_a 60 kJ/mol, V 1 m³ | ξ exact 0.785208248796293, T 800.811325006073 K; N = 16: 0.785208383202501 | reference by quadrature, not by the scheme |
| PF3 | PF2 with V = 5 m³, N = 40 | ξ − ξ(AD1) = −2e-17 | a long reactor is the Gibbs reactor |

| PF5 | PFR, adiabatic from 500 K, 1 bar, CO 1, H2O 3, ideal gas, reversible (3.1), k_ref 0.13375 at 500 K, E_a 300 kJ/mol, V 1 m³ | exact 0.13851; N = 4, 8, 16: 0.93237250, 0.93237248, 0.93237244; ε = 7.3e-8 | **the check must fail**: ε alone passes with an error of 0.79; raw order −0.970 where all grids are ignited in all stages, else one of the eight of ruling 13 |
| PF4 | PFR, isothermal 700 K, 1 bar, CO 1, H2O 1, CO2 0.5, V 1 m³, the shift with ν = (−1.5, −1.5, 1.5, 1.5), orders 1.5, 1.5, k 8, E_a 0 | ξ exact 0.24685423616038; N = 8: 0.24685424201137 | reverse order 1.5 in H2, absent at the inlet: order 2.5 |
| KC6 | CSTR, adiabatic, 640 K, 1 bar, CO 1, H2O 1.7, CO2 0.05, H2 0.2, reversible (3.1), orders CO 1, H2O 1, k_ref 4.2 at 680 K, E_a 70 kJ/mol, V 0.9 m³ | ξ 0.672657271106887, T 871.095744125502 K; k_ref 0.42: 0.0441380173776392, 656.589525753921; 3: 0.652785969537113, 864.868035802975 | one steady state, ignited: Newton from ξ = 0 fails for k_ref above 1.997 |
| KC7 | KC6 with a second reaction CO + 3 H2 = CH4 + H2O, orders CO 1, H2 3, k_ref 0.2 at 680 K, E_a 100 kJ/mol, reversible | ξ 0.670175974327201, 0.0119821952711753; T 893.499808095308 K | the start is a march on a vector |
| KC8 | CSTR, isothermal 700 K, 2 bar, CO 2, H2O 1, KC1's law, V 1.5 m³ | none: the root 4/3 is above the water fed; `steady_state_not_found(…, exhausted)` | the law has no steady state with positive amounts |
| PF6 | PFR, adiabatic from 540 K, 1 bar, CO 1, H2O 3, reversible (3.1), k_ref 4 at 640 K, E_a 120 kJ/mol, V 20 m³, N = 8 | ξ 0.917492967214901, T 778.947747402355 K (equilibrium, reached within 1e-9 at z = 0.415; ξ = 0.5 at z = 0.382) | an ignition inside one element |

| PF7 | PF5 on `cubic.pr-v1`, 1000 times smaller: feed CO 0.001, H2O 0.003, V 0.001 m³, k_ref 0.13543, N = 4 | exact 2.28257819e-4; the grid's outlet is ignited, within 1e-9 of the equilibrium 9.32541181960211e-4 | PF5's false outlet where rounding does not stop the solve |
| RC1 | KC6 fed at 570 K, a separator behind it that returns 0.3 of CO, 0.3 of H2O, 0.05 of CO2, 0.05 of H2 at 570 K, 1 bar | ξ 0.665843955767761, T 765.581867183047 K | a recycle that changes the composition; the tank alone has 0.648146 |

KC6 fed at 560 and 600 K: ξ 0.633017522154071 and 0.668870949218494, T 787.830758405646 and 834.698872731058 K; a returned part of the tank's own outlet changes neither.
KC6 to KC8, PF6, PF7 and RC1: `docs/derivations/scripts/x13_ignition.json`, 50 digits, from a march and a root search (KC) and a quadrature of dz = dξ/f (PF6), not from the service.
E_a of KC1 and PF1 is 80 kJ/mol, of KC2 60 kJ/mol, with T_ref 700 K. R₃(−y) = (1 − 2y/5 + y²/20)/(1 + 3y/5 + 3y²/20 + y³/60).
PF2 errors at N = 4, 8, 16, 32, 64: 1.15e-4, 4.18e-6, 1.34e-7, 4.28e-9, 1.35e-10; ratios 27.6, 31.1, 31.4, 31.6 (order 5 gives 32).
PF4 errors at N = 4 to 128: 1.15e-7, 5.85e-9, 5.56e-10, 8.45e-11, 1.47e-11, 2.6e-12; ratios 19.6, 10.5, 6.58, 5.77, 5.65 (order 2.5 gives 5.66).

### 6.5 Cases added after the second check (50 digits in the JSON: `phase_changes`, `joint`, `plug_flow.PF5`)

PR, k_ij = 0 unless stated. IsoA and IsoB are **two invented isomers** C5H12 (`synthetic_records`: round numbers for T_c, P_c, ω, c_p, h and s, no substance is meant), so no source and no rights are involved.

| Id | Species, feed | T or Ḣ, P | Result | Why registered |
| --- | --- | --- | --- | --- |
| VL4 | N2 1, H2 3, H2O 2.6, NH3 | 334 K, 21 bar | one phase, N2 1.61340201669828e-5; least tm 9.16e-4 | a second slot opens and must leave |
| TP3 | CO .01, CH4 .04, Ar .34, H2 .001, CO2 .06, H2O .08, NH3 .47 | 272 K, 96 bar | three phases | a stationary two-slot state has a witness; stability on every result |
| IS1 | IsoA 1, IsoB | 350 K, 6.09 bar | one phase, IsoB 0.791935172528041; the other minimum IsoB 0.869327683436, tm there −4.3e-3, G/RT 4.3e-3 higher | E = 1: the witness replaces the slot |
| OM1 | N2 1, H2 3, H2O 3.5, NH3; **k(NH3, H2O) = −0.5** (chosen, no fit) | 387 K, 3 bar | two phases, N2 0.132319055798, NH3 1.7353618884 | one substitution step needs ω = ½ |
| HJ2 | IsoA 1, IsoB | −169930.91849991036 W, 6.3 bar | T 351.836547935441 K, IsoB 0.345962896813271 vapour, 0.472128978576217 liquid; dT/dP 7.48598697e-5 K/Pa | π = E + 1 with a reaction: two compositions, one G |
| HJ3 | NH3 1, Ar 1e-12 | −61986.10673129994 W, 10 bar | T 298.144688950162 K, vapour NH3 0.250000000000485, Ar 9.75565314403133e-13; liquid Ar 2.44346855968674e-14 | lever rule alone: 31 times too much Ar in the liquid |
| HJ4 | NH3 1, Ar 1e-6 | the same | T 298.144550028562 K, vapour NH3 0.250000484674351, Ar 9.75565493338437e-7; liquid Ar 2.44345066615633e-8 | H_eq continuous and steep |

VL4, TP3 and IS1 run from every start of 6.3; HJ2 to HJ4 from 250, 600 and 950 K (HJ2 also from 352 K).

### 6.6 Acceptance sweeps (`docs/derivations/scripts/x13_sweeps.py`, states in `x13_sweeps.json`)

`python x13_sweeps.py --check` solves every state from the default start and judges the result with the reference kernel: element balances (1e-10), energy (1e-3 W, sets H1 and H2), **no witness from F5's starts at any slot (tm < −1e-9)**, except one whose phase holds less than τ_β, G/RT not above the
recorded one by more than 1e-9 relative, at most 60 steps (every substitution, Newton, refused Newton and damped step of all stages and trial removals; for H1 and H2: solves at (T, P)). It exits 0 only with 0 failures. **`--solver module:function` puts WO2's or WO3's kernel under the same judgment** (interface in the file's docstring); `--sets` takes a part.

| Set | States | Drawn |
| --- | --- | --- |
| S1 | 150, N2 1, H2 3, H2O 0.2 to 4; 300 to 450 K, 3 to 500 bar | by the second check (its t11, t14) |
| S2 | 450, shift, ammonia with argon, reforming; 300 to 500 K, 3 to 316 bar | by the second check (t14) |
| S3 | 220, 3 to 7 random species; 200 to 450 K, 1 to 1000 bar | by the second check (t7: its 219 results and its one failure) |
| S4 | 660 within 1 % in P of a phase boundary, half uniform, half with log-uniform distance 1e-6 to 1e-2: ammonia and water, syngas and water, random systems | here; **used while the algorithm was repaired** |
| S5 | 330, drawn as S4 with another seed | here, **after the algorithm was frozen** |
| S6 | 120, the isomers within 3 % in P of their switch at 320, 350, 380 K | here |
| H1 | 54 at (h, P): NH3 with Ar 1e-4 to 1e-14 at vapour 0.02, 0.25, 0.7, 0.98; the isomers through their jump | here |
| H2 | 60 at (h, P): ammonia and water, syngas and water, 320 to 480 K, 2 to 316 bar | here |
| S8 | 24 at a phase boundary, in `x13_boundary.json` (below) | here and by WO3a's hold-outs |

**The judge and a state with a witness.** The judge does not read the mark. For a returned state with tm* < −1e-9 it brings the state's slots and one of the witness to rest at 40 digits, with no slot dropped, and reads the share of the phase asked for: below τ_β the state passes (2.4, X13-Q8), else it is `witness`; undecided counts as `witness`.

Results of the reference kernel (steps as of 2026-12-25, with the rules of 13.4; phases and failures did not change):

| Set | Failures | With a witness | Phases 1 / 2 / 3 | Most steps |
| --- | --- | --- | --- | --- |
| S1 (150) | 0 | 0 | 79 / 71 / 0 | 36 |
| S2 (450) | 0 | 0 | 198 / 252 / 0 | 16 |
| S3 (220) | 0 | 0 | 106 / 97 / 17 | 30 |
| S4 (660) | 0 | 0 | 289 / 324 / 47 | 38 |
| S5 (330) | 0 | 0 | 144 / 172 / 14 | 40 |
| S6 (120) | 0 | 0 | 120 / 0 / 0 | 8 |
| H1 (54) | 0 | 0 | 10 / 44 / 0 | 5 (solves at T, P) |
| H2 (60) | 0 | 0 | 25 / 35 / 0 | 10 |

S1 failed in 15 states before this revision, and 17 states of S3 were returned with a witness. The boundaries of S4 and S5 were found by scans in P, 25 976 more solves (seeds 20261224, 777 and 4242). The scans of the first two seeds met failures while the rules were being
repaired (31, then 1; and 4, with 2 more among the drawn states); each was cured by a rule of 2.4, not by leaving a state out, and all of them converge now. The third seed was drawn after the last change of the descent: 8520 solves in its scan and the 330 states of S5, no failure.

**S8, states at a phase boundary** (`x13_boundary.py`, about 40 s). `--check` recomputes `x13_boundary.json` byte for byte (T and the share of every slot at 40 digits, no slot dropped, from the (T, P) or (h, P) conditions alone) and solves every state; those at (h, P) from 205, 480 and 990 K. `--solver module:function` as in `x13_sweeps.py`.

| Rows | Given | Why registered |
| --- | --- | --- |
| J1 to J4 | (h, P) | least share 1.4e-10 to 1.1e-9: the stop of (2.5) must not ask for M ≤ 1e-8; J2 has three slots, J3 and J4 a trace |
| J5 | (h, P) | the phase asked for holds 8.8e-13: 2.4's rule for a phase below τ_β, met by the search in T |
| J6 | (h, P) | a bubble point whose lower end lies 1.1e-10 T above the state: the slack |
| N1, N2 | (h, P) | CO2 with CH4 1e-5 and 1e-9, 0.18 K below the critical point: \|ΔT\| ≤ 1e-12 T leaves 4e-4 W open; two phases with volumes within 20 % |
| N3 | (h, P) | next to a liquid-liquid critical point of ammonia and water: the end of the bracket lies 2.8e-7 T from the state |
| Q8, seven rows | (T, P) | 2.4's table: the count of phases changes between 0 and −1e-9 |
| D1, D2 | (T, P) | a phase below τ_β at tm* = −7.2e-7, and one of 1.34e-12, just above τ_β |
| C1, C2 | (T, P) | the restored slot that Newton could not move |
| M1, M2 | (T, P) | the slot that must vanish almost entirely, with 2.9e-12 and 6.1e-13 left |
| K1 | (T, P) | one phase left after a slot whose K_p was indefinite: typed `stability` if that answer is kept |
| L1 | (T, P) | the limit of 2.4: `newton`, or a state that passes the judge; no other exit |

Assertions, on every row and from every start: **B1** no typed exit (L1: `newton` only). **B2** the judge passes the state. **B3** the number of phases is the registered one. **B4** at (T, P) the sorted shares
within 1e-14 (floor 5.6e-16; least share of a second phase 1.3e-12); at (h, P) T within 1e-8 K (floor 1.8e-10 K; at J6 the end of the bracket is 3.2e-8 K from the state) and the shares within 5e-12 (floor 8.8e-13; least share 1.4e-10); for N1 to N3, where two phases differ little, 1e-7 K and 2e-7 (floors 1.4e-8 K and 3.1e-8;
without the closure of Ḣ N1 is off by 5e-7); to each the share left unopened is added.
**B5** if the phase asked for is below τ_β, the state at (T, P) carries `near_threshold`. *Controls*, each run by `--check`: the stop at M ≤ 1e-12 only (J2 typed `enthalpy`), no slack (J6 typed), a slack of 1e-9 T (N3 typed), no closure of Ḣ (N1 fails B4), no spared steps (Q8−1e-9 fails B3), the bound m ≥ 100 kept after a restoration (C1 typed `steps`), no second opening after a miss (M1 typed `newton`), and tm* of D1 below −7.1e-7.

**Hold-outs** (`x13_boundary.py --holdout h|t SEED SOLVES`; eight families, a trace of 1e-13 to 1e-4 in half of the feeds, 1 to 200 bar). A boundary in T is found by bisection. Kind t solves at (T, P) at a relative distance of 1e-10 to 1e-4 from it, on both sides in T and in P; kind h at an enthalpy between or beside those of two states so far
apart, from three starts. The judge is that of the sweeps.

| Seeds | Solves | Wrong states | Typed | In the search for the boundaries (to 1e-12 T for kind t) |
| --- | --- | --- | --- | --- |
| h 101, 201, 301, 401, 501, 601; t 102, 202, 302, 502, 602, while the rules were being repaired | 6852 and 6600 | 0 | 3 `enthalpy` (one feed: N3) | 8 `newton`, 2 `stability`; causes: halving alone, no 4 (d), K_p of a slot that had left, M1 |
| h 701, t 702, after the last change | 1500 and 1500 | 0 | 0 | 36 830 solves, 1 `stability` |

Left typed, both met only in the search: `stability` within about 1e-6 of T of the critical point of a mixture (CO 0.0101, CO2 0.0183, H2 4.3e-7, 267.5363 K, 13538735.5 Pa: K_p is not positive definite and tm* = 3.8e-10, above the threshold), and one `newton` (seed 602: N2 2.3e-10, NH3 0.003, H2O 0.0041, 322.2415 K, 9788249.1 Pa) at which the
build's kernel, with an analytic Φ, returns two phases.

## 7. Numbered assertions

**Floors, measured** by running the specified algorithm in binary64 (generator, lines `measured` on stderr) against 50 digits, over every registered
start: largest relative error of any amount 6.3e-14 for the cases of 6.3 (traces included; 5.1e-14 before section 13.5 and 8.4e-14 before 13.2, which the table quotes), 7.6e-13 for those of 6.5. An implementation with analytic Φ should do no worse. A tolerance of 1e-10
leaves a factor above 1000 to this floor.

| Id | Assertion | Tolerance and argument |
| --- | --- | --- |
| X13.A1 | Kernel, ideal face: EQ1, EQ2, EQ5, EQ6 from the four one-phase starts: every amount as registered, including 3.7e-61 | 1e-10 relative: floor 8.4e-14; extents err by 3e-3 on EQ5 |
| X13.A2 | EQ7: the outlet equals the feed; EQ5: Ar | bitwise +0.0 / equal |
| X13.A3 | S+ of the seven patterns in `structure` | exact sets |
| X13.A4 | Kernel, `cubic.pr-v1`: EQ3, EQ4 | 1e-9 relative: floor 1.3e-14, plus the method's own roundoff (section 7.1) |
| X13.A5 | Mutations of EQ3 (s° = 0, h = 0, φ = 1, P° = 1 atm) each fail A4 | each moves an amount ≥ 8.2e-3 mol/s |
| X13.A6 | Element balances of EQ5 per element, N at 2e-20 | V1's 1e-10 of the row; control: judged at an absolute 3.1e-8 mol/s, dropping all nitrogen passes, so the relative form is required |
| X13.A7 | EQ8: extent and CH4 | 1e-9 relative; CH4 bitwise 0.5 |
| X13.A8 | VL1, VL2, VL3: amounts per phase, from every start of 6.3 and from splits 0.05, 0.2 and 0.5 | 1e-9 relative: floor 8.4e-14 |
| X13.A9 | VL3 from the ascent point: the first step is a substitution step, G/RT never rises by more than ε_G, VL3's state is reached. Control: Newton without the Cholesky test has slope +14.947 there | amounts 1e-9 relative; slope 1e-6 relative; G on every accepted step |
| X13.A10 | VL1's feed: one phase at 460.8 K, two at 459.8 K | signature |
| X13.A11 | Derivatives of `rx` (2.4) at EQ3 (T, P), AD1 and VL1 (h, P) against central differences, relative step 1e-5 and 2e-5 with Richardson, S+ held (the kernel's entry takes b, so a negative step from 0 is legal). **AD1 includes the columns of CO2 and H2, absent from the feed**: registered with CO2 entering at 600 K, 0.95113366 and −82.168694 K s/mol. A component outside S+: the zero column, bitwise | 1e-6 relative; at 50 digits the two agree within 1e-18; the implementer measures and quotes the floor first (F5 measured 2.81e-9 on PBETA); controls: dropping m_p fails, a zero CO2 column fails by 0.95 |
| X13.A12 | Unit solve, T given: EQ3 with the feed at 1000 K, 25 bar: VERIFIED, Q = 102424.022345101 W | amounts 3.1e-8 mol/s; Q within 1e-2 W (the flow tolerance times 2.3e5 J/mol, plus τ_E) |
| X13.A13 | Unit solve, adiabatic: AD1, AD2: VERIFIED; the kernel's (h, P) search from 250, 600 and 950 K, and VL1 at its own enthalpy gives 440 K and two phases | T within 1e-4 K (kernel: 1e-8 K, floor 3e-10 K): the flow tolerance times the reaction heat over the heat capacity is 1e-5 K (AD1) and 3e-5 K (AD2); amounts 1e-7 mol/s; each mutation of A5 moves T by kelvins |
| X13.A14 | Unit solve at VL1: outlet connection's phase set equals that of `rx` | signature; vapour amount 3.1e-8 mol/s |
| X13.A15 | Published values: section 6.2 recomputed through the tool's method | JANAF 0.03 in log10 K; Haber 5 % to 100 atm, 10 % at 200 atm |
| X13.A16 | Refusals of section 5: one test per code; PR-C1: `capability_missing`; `l01` records on `cubic.pr-v1`: `component_not_reaction_consistent` once for each reacting component without the datum, in component order; an Ar record without s° as an inert: admitted; a declared reaction with ν = (1, 1, 1): `references_invalid(<instance>, one_sided)` (section 5); the two-sided set {CO = CO2, CO2 = 2 CO}: `reactions_not_conservative`; a reacting component anchored on `s:graphite`: `condensed_phase_unsupported` | exact code and parameters |
| X13.A17 | KC1 on `cubic.pr-v1`; KC4 on `composed.pr-c1-v1` (`m01` records) and `cubic.pr-v1` | ξ within 3.1e-8 mol/s |
| X13.A18 | KC2 at three volumes; \|ξ(1e6) − ξ_eq\| = 2.03331551e-7. V = 0.1 and 10: VERIFIED. V = 1e6, where rounding decides whether the run ends CONVERGED or LINE_SEARCH_FAILED (X13-rulings 15); in **both** ends: ξ, notice `rate_beyond_resolution`, regularity `ILL_CONDITIONED` with reason `relative`, certificate not VERIFIED, no check fails but the rate's (`residual.R.rate[r1]`, V6's `rate.R.r1`), each at most 3.1e-7. Converged: V6 is given and its sign test passes. Failed: the certificate has no V6 | ξ: 3.1e-8 mol/s. The rate's two rows: 3.1e-7 mol/s, which is 100 units in the last place of ĥ (3.1e-9 each); measured at most 2.0e-8. **Control:** a solver K 1 % off: ξ(1e6) is wrong by 7.1e-4, and at V = 1e3 the run converges and V6 alone fails (by row and sign test if K is too high, by the row if too low): row 3.2 mol/s against 3.1e-8, sign 7.1e-3 against 1e-8; with the right K VERIFIED |
| X13.A19 | KC3: default start gives T₁; a start at T₃'s state gives T₃; neither run claims uniqueness | T within 1e-4 K (A13's argument); notice present |
| X13.A20 | PF1: discrete outlet at N = 1, 2, 4, 8, 16 equals the closed form of the scheme | 3.1e-8 mol/s; N = 1, 2, 4, 8 differ from the exact outlet by 4.6e-3 to 1.5e-7, so another scheme fails |
| X13.A21 | PF2: N = 16 equals the registered discrete value | 3.1e-8 mol/s; the exact value differs by 1.34e-7, so the test tells scheme from solution |
| X13.A22 | PF2: ε (three grids) at N = 16 between 1 and 1.5 times 1.34e-7; the check passes at 16 and fails at 4; p̂ at 16 above 4.8 | threshold 7.85e-7: ε 1.79e-7 and 1.54e-4 |
| X13.A23 | PF3 equals AD1's extent | 3.1e-8 mol/s |
| X13.A24 | Zero flow of each unit: VERIFIED, all outlet amounts and extents +0.0, ĥ_O the first inlet's; T_R null, or its specified value when it is specified | bitwise |
| X13.A25 | Verifier independence: one solver-side defect each in ln φ, s°, K and a_ij is caught by V2, V2, V6 and V7 | the named check fails, and the run converges, so that the check is what refuses it. K 1 % off: KC2 at V = 1e3 m³, the numbers of A18's control |
| X13.A26 | Kernel, ideal face: ST1 to ST10, TR1, TR2 from the four one-phase starts. Control: the basis taken from the feed and kept fails ST1 to ST10 and TR1 | 1e-10 relative: floor 6.3e-14; the control errs by more than 1e-10 or does not converge |
| X13.A27 | On every kernel run of A1, A4, A7, A8, A26: G/RT rises on no accepted step by more than ε_G; at most 20 steps; every exit without convergence is typed (test: `balance` limited to 1 iteration, steps limited to 2) | the generator claims the same of the prototype; a full step without Π puts EQ2 0.085 below the minimum of G/RT |
| X13.A28 | (h, P): at AD1 the entropy of the solution exceeds that at ξ ± 0.01 and at 0.999999, while G at 0.999999 is lower than at the solution. HJ1 from 250, 600 and 950 K: two phases, T and the vapour amount; dT/dP by (2.4) | S within 1e-6 J/(s K): the least gap is 0.00553 J/(s K); T 1e-8 K, amount 1e-8 mol/s; dT/dP = 3.22934669671e-5 K/Pa within 1e-6 relative |
| X13.A29 | KC5, CSTR and PFR: extent bitwise 0, notice present, certificate passes; KC2 and PF2: notice absent | exact |
| X13.A30 | PF4: N = 8 equals the registered discrete value; ε at N = 8 is 1 to 1.5 times the error; p̂ at N = 32 is 2.5 ± 0.2 (registered values: 2.53) | 1e-9 on ξ with a tightened solve (the 3.1e-8 of A21 exceeds the error of 5.9e-9); p̂ from the march, whose floor must be below 1e-12 |

| X13.A31 | VL4, TP3, IS1 from every start of 6.3 and OM1 from the default start: number of phases and every amount; VL4: a slot is removed on the way; TP3: three slots; IS1: not the other minimum | 1e-9 relative (floor 7.6e-13); at most 60 steps. Control: without 2.4 step 4 (b) and the stretch VL4 ends in `steps`; without the replacement IS1 returns IsoB 0.8693 |
| X13.A32 | HJ2, HJ3, HJ4: T, both slots, traces included; HJ2: dT/dP by (2.4) | T 1e-8 K, amounts 1e-8 relative, dT/dP 1e-6 relative (floors 2e-12 K, 8e-13). Control: the lever rule without (2.5) is wrong by a factor 31 in HJ3's liquid argon |
| X13.A33 | `x13_sweeps.py --check --solver <the implementation>`: S1 to S6 (WO2), H1 and H2 (WO3) | 0 failures, 0 witnesses, at most 60 steps |
| X13.A34 | A returned state carries `accuracy` (σ of 2.4), ≤ 1e-5. With the limit of (i) and the 1e-10 of (ii) both set to −1, which no state meets, no state is returned: the exit is the typed `newton`, or the typed `steps` if and only if the last two Newton steps are exactly 0 (0 ≤ 0/2 contracts, 2.4). EQ3, EQ4, EQ5, VL1 to VL4, TP3, IS1 | exact code. Not a limit of 0: rounding meets it (X13-rulings 15) |
| X13.A35 | Inner solve: amounts (1, 3, 0.5, 0.5) for the shift with the feed (1, 3, 0, 0) (every t_i < 0): ω = 1, positive amounts, balances to 1e-13; the shift with argon 1e-200 mol/s: argon 1e-200 within 1e-12 relative, no non-finite number | exact ω; a double-precision ratio form has floor 1e-15 |
| X13.A36 | PF5, on the verifier's check with its own march (the service does not converge there, A48; through the service: A49): `discretisation.<instance>` fails, ε is below its limit (it alone would pass), and the outlet of N = 4 and the pair (ε, order) named in the evidence are **one of the eight ends** of `false_outlets.A36` in `x13_ignition.json`: orders −3.114 to 0.987 (ruling 13; changed by D08-X13-R7) (X13-WO13: the check's own grids are H now, so of the eight only HHH and CHH are left; this test's own march gives HHH) | outlet 1e-10 (two solutions 3.1e-8 apart, scatter 1e-14); ε 0.5 %, order ± 0.01: the nearest two ends of one outlet differ by 0.22 in the order; a clipped order, one of the wrong sign and the two-grid ε are none of the eight |
| X13.A37 | `x13_boundary.py --check --solver <the implementation>`: S8 (WO3), assertions B1 to B5 of 6.6 | 6.6; the reference kernel runs the controls as well |
| X13.A38 | T08.A32 with `benchmarks/x13/components.yaml` in `VETTED_RECORD_FILES` finds no problem. Controls on X13's records, each failing its clause alone: an unregistered id (i); CO without `inchikey` (ii); an empty provenance (iii); H2's b_2 one ulp off (v′). Stating `PR-C1-ref-v1` for the file: (v) | exact |
| X13.A39 | `x13_records_vetting.py --check`: 0 with Cantera 3.2.0's `nasa_gas.yaml`, 2 without it, never 0 without it | byte for byte |
| X13.A40 | The 14 equalities of 13.5 hold on the 9 records, and each of the 14 controls turns exactly its own equality on each record. The literals read from Cantera's file equal those typed in `x13_kernel.py` | exact: every expectation is one correctly rounded binary64 number, the same on every machine, and the smallest error worth catching is the ulp this section removes. No h or s lies within 5e-4 J/mol or 5e-6 J/(mol K) of a rounding boundary, 40 decades above the 50-digit evaluation |
| X13.A41 | b_0 to b_4 equal bitwise those of `m01` (5 records), `l01` (7) and `s10` (1). Control: the product of the rounded a_(k+1) and 1000^k differs for H2, N2, CO, CO2, H2O, CH4 | exact |
| X13.A42 | KC6 at k_ref 0.42, 3 and 4.2, default start: VERIFIED at the state of 6.4. At 0.42 the first solve converges and `start_source` is the initializer's; at 3 and 4.2 it is `initializer_repropagated` | 3.1e-8 mol/s and 1e-4 K; control: without the second start, 3 and 4.2 end BOUND_BLOCKED |
| X13.A43 | KC7, default start: VERIFIED, both extents | 3.1e-8 mol/s, 1e-4 K; control: ξ_2 = 0.012 is 4e5 tolerances |
| X13.A44 | KC8: failed outcome, notice `steady_state_not_found(R, exhausted)`; no steady-state result is served. KC6 at 4.2 converged: notice absent | exact |
| X13.A45 | Every kinetic case that converged at the first solve before the second start existed (KC1 to KC5, A19's two starts): state vector and attempts | bitwise |
| X13.A46 | PF6: VERIFIED with N = 8 at the extent and T of 6.4 | 3.1e-8 mol/s, 1e-4 K; control: without the element's second start `discretisation_unresolved(R, 8)` |
| X13.A47 | V6 and V2 read the claimed root on its branch: `std.cstr`, adiabatic, CO 1, H2O 3, 1 bar, V 1 m³, reversible, orders CO 1, H2O 1, k_ref 1 at 640 K, E_a 70 kJ/mol, feed at 489.6 and 495 K: VERIFIED; KC4 on `composed.pr-c1-v1`: `rate.R.r1` passes | 3.1e-8 mol/s; control: the claimed ξ raised by 1e-6 fails `rate.R.r1` on both methods |
| X13.A48 | PF5 through the service on `cubic.pr-v1`, N = 4: FAILED, notice `rate_beyond_resolution(R, r1)`; not converged and no steady-state result served, or, rarely by rounding, converged and `discretisation.R` fails (changed by X13-rulings 15). Notice absent for PF2 (N = 16), PF6 and PF7 | S = 6.96e6 mol/s to 1 %, or 0.624 of it where stage 1 of the ignited element is cold (changed by D08-X13-R7), at least 200 times the threshold; the solve met its tolerance in 2 of 42 rehearsed runs |
| X13.A49 | PF7 through the service: converged; the outlet and the pair (ε, order) are **one of the eight ends** of `false_outlets.A49` times 0.001: ε 4.5e-11 to 1.17e-10, below its limit 9.3e-10, orders −3.105 to 0.975 (ruling 13; changed by D08-X13-R7); `discretisation.R` is the only failing check; certificate FAILED; notice `rate_beyond_resolution` absent; S = 7.05e3 mol/s or 0.624 of it (X13-WO13: the check's own grids are H now, so of the eight only HHH and CHH are left; rounding still decides which, by the solver's own grid) | tolerances as A36, outlet 1e-13 mol/s; outlet within 1e-9 of the equilibrium. Controls: without the order rule VERIFIED; with V r_b of the whole reactor (2.8e4) the notice appears |
| X13.A50 | (changed by D08-X13-R7, ruling 13) KC6 with a part of its outlet returned, the tear on the recycle with a hint of that part of the feed. **(a)** 560 K, 0.2 and 0.5, hint 560 K; 600 K, 0.5, hint 600 K, as served: VERIFIED at the state of 6.4, no notice. **(b)** 560 K, 0.2, the first two solves counted as failed: the tank's march ends at 0.067951 in the second start and at 0.633018 in the third; VERIFIED, `initializer_repropagated`, three solves. **(c)** 640 K, 0.2, the first solve counted as failed: VERIFIED with two solves, no third composition. **(d)** The tear on the mixed inlet, 560 K, 0.2: at most one march, which ends at 0.070474; then VERIFIED at the state of 6.4 without the notice, or FAILED with `steady_state_not_found(R, flowsheet)` and no steady-state result served; no other end | state 3.1e-8 mol/s, 1e-4 K; ends of the marches 1e-6 (the two are 0.565 apart; scatter over kernels and hints below 1e-8). Control: with the tears at their discarded state in place of empty the third march ends at 0.067951, notice `flowsheet` |
| X13.A51 | RC1, hint 0.3, 0.3, 0.05, 0.05 of the feed at 570 K: VERIFIED | 3.1e-8 mol/s, 1e-4 K; control: the tank alone differs by 0.018 mol/s |
| X13.A52 | (added by D08-X13-R7, ruling 14; built by W9) The third solve of A50 (b), and of 560 K, 0.5 and 600 K, 0.5 with the first two solves counted as failed: the start holds in each branch of the splitter its part of the tank's outlet; one attempt, at most 2 Newton iterations | parts bitwise or within 1e-15 relative; closed form: the first step is exact (measured: 1 iteration in 123 variants, 6e-15). Control: with the whole outlet in both branches the least singular value of the matrix at the start, rows and columns scaled to 1, is below 1e-14 (6e-17; with the parts 3e-8 to 4e-8). The number of iterations is no control: it is 4 to 11 by rounding |
| X13.A53 | (A53 to A59 added by D08-X13-R9, ruling 16; built by X13-WO20, `tests/x13/test_x13_jump_rule.py`) `python -m benchmarks.x13.resolved_march --check`: the least misfit of the seven patterns is 0.333333; the largest shift of a step that does not jump is 3.7e-5 of its length [3.8e-5 on the finer grid of the review] (p = 1) and at most 1.07e-5 for p ≥ 3; every such step has w < 0.8; 1/1024 is 26.4 times 3.7e-5 | equal in three digits; the numbers are a closed algebraic value and a maximum over a fixed grid, with a floor of 1e-12 |
| X13.A54 | V7 fails on the smallest case of X13-V7-SLOW-SECOND (k_ref 0.140676, methanation 3e-8, N = 1) and at methanation 1e-7 (N = 1, 2, 4) and 1e-6 (N = 4), for the check's own outlet and, at N = 4, for the solver's end CHH; the reason is that of the last 1/1024 | exact. The reactor ignites at z = 1.0010, the outlet is wrong by 0.73 mol/s. Control: without the rule the check's own outlet passes in four of the five |
| X13.A55 | One reaction, X13-V7-AUTOCATALYTIC (N = 1): V7 fails, ξ* = 9.23e-4, first jump in element 1 of 4. X13-V7-PLACE (N = 8): V7 fails, ξ* = (0.922045, 0.007644), first jump in element 23 of 32, reason with the distance 6.8e-4 [2026-12-28: 7.9e-4, the first extent's, which is the largest; 6.8e-4 is the second's] | ξ* within 2 %: the linear growth alone gives 8.9e-4, the false outlet is 0.932; X13-V7-PLACE: (1 − 1/1.3) times 0.031 to 0.035 mol/s is 0.0072 to 0.0081, the claim is 0.008326, ξ* to 1e-5. Control: without the rule both pass |
| X13.A56 | PF1 (N = 1 to 16), PF2 (2 to 16), PF3, PF4, PF5, PF7 and the served example: V7's value, order, outcome and reason as before W10, no added march. PF6: the same, and an added march | bitwise |
| X13.A57 | PF6 and the shift at 1.3 of its ignition with methanation 3e-8 (N = 8): V7 passes, with an added march each | (4/3)\|ξ_N − ξ*\| at most 0.01 of the limit (measured 3.6e-4 and 3.0e-3): a right ignited reactor keeps its verdict |
| X13.A58 | The added march on isothermal autocatalysis (CO + H2O = CO2 + H2, irreversible, orders CO 1, H2 1, 500 K), H2 fed s = 1e-4, 1e-7 and 1e-10, growth 8, 12, 16, 20, 24, N = 1 and 8: ignited or not as the closed form (s + ξ)/(1 − ξ) = s exp(growth z/(1 + s/4)²) says at z = 1 | exact on every case; the ignitions nearest to the outlet are at 0.9594 and 1.0074 of the length, 41 and 7 times 1/1024 away |
| X13.A59 | X13-V7-NO-INTERMEDIATE: shift and methanation, feed CO 1, H2O 3 alone (600 K, 1 bar, 1 m³; k_ref 10 at 700 K, 60 kJ/mol, and 0.05, 80 kJ/mol, both reversible), N = 16: VERIFIED. The check's march of A → B → C → D from pure A, isothermal, first order, V k/n = 0.75, 1.25, 0.5, with 16 elements: 0.527633447259, 0.248840813438, 0.0426746682817 | VERIFIED; 1e-8 mol/s on the closed form (the scheme's own error is 1.1e-11, 1.9e-10 and 9.7e-11; a lost coupling gives no solution at all). Control: with the slope as it was both are `unsupported` |

### 7.1 Cross-check already made

`docs/derivations/scripts/x13_crosscheck.py` evaluates the shipped `cubic.pr-v1` with ADR 0063 D4's shifts at EQ3 and EQ4: h, v and
ln φ agree with the reference model within 7.8e-16 relative (ln φ 6.2e-17 absolute), and with s° in the records (H − TS)/(RT) equals
Σ n μ̄ within 1.5e-16 relative. So the method carries a Gibbs reactor as it stands; only data are missing. With `s: null` every one
of the nine components is refused `component_not_reaction_consistent`. The reference stays the expectation; this is not one.

## 8. Findings: interface additions an ADR must carry (not made here)

- **F1 (ADR 0065 D2, state points).** A point may declare `basis: "elements" | "references"`; without it A = I, R = ∅ as now.
  Its amounts input takes the inlets one by one, so that the point sums them exactly (2.2); a sum in binary64 loses ST9 and ST10.
- **F2 (ADR 0064 D1, D8).** The conserved-basis slot is filled by 2.2 to 2.6; "C" in the slot limits reads E for such a point.
- **F3 (ADR 0065 D2, D4, D6).** An index kind `node` for internal variables, rows and state points, whose length is 3 × a
  structural integer parameter; ids `xi[<r>][<k>]`. X22 (rate-based columns) and TX will need the same.
- **F4 (ADR 0065 D7).** A label row on `xi` with the label zero.
- **F5 (ADR 0062 D1).** Quantity kinds `volume` (m³) and `volumetric_reaction_rate` (mol/(m³ s)); neither exists.
- **F6 (ADR 0062 D5, D13).** `kinetics_kind` `power_law` 1.0.0, its body schema no longer preview; the binder's blanket refusal
  narrows to unregistered kinds. `tests/test_f8_fr1.py` uses a `power_law` set as its refused example: it needs another kind.
- **F7 (ADR 0061 D12).** An import mapping that reads `standard_entropy` into `formation[].s`, for the new `x13` profile only.
- **F8 (catalogue).** The codes of section 5, and the evidence field `accuracy` of a point `rx` (σ of 2.4).

## 9. Work orders (each about one engineer context; order as listed)

| # | Work | Acceptance | Size |
| --- | --- | --- | --- |
| WO1 | Records `benchmarks/x13` with s°, F7, rights row for NASA TM-4513 reuse | JSON `records` reproduced; no existing record SHA moves; A15's JANAF part | S (Sonnet) |
| WO2 | Kernel at (T, P): S+, basis, inner solve in ratio form, substitution step with stretch, Newton and damped step, stop, **slots 1 to E with leave, restore, open, replace**, stability on every result; ideal test-only face and `cubic.pr-v1` | A1 to A9, A26, A27, A31, A33 (S1 to S6), A34, A35 | L (Opus) |
| WO3 | (h, P) by 2.5: the bracket search and the system (2.5) from the union of the slots; phase appearance, derivatives (2.4); slot in the phase service (F1, F2) | A8, A10, A11, A13 (kernel part), A28, A32, A33 (H1, H2) | L (Opus) |
| WO4 | `std.gibbs_reactor`, `std.equilibrium_reactor`; verifier V1 to V5; refusals; coverage rows | A7, A12 to A16, A24, A25 | L (Opus), `reviewer` |
| WO5 | `power_law`, quantity kinds, `std.cstr`, V6 | A16 to A19, A24, A29 | M (Opus) |
| WO6 | Index `node`, `std.pfr`, V7 with the unclipped order | A20 to A25, A29, A30, A36 | L (Opus), `reviewer` |

**WO1 and WO2 can start now**, before the ADR is accepted; they touch no frozen interface. No third derivation check follows (DECISION LINE08-X13-R3-LAST): the registered cases, A33 and the `reviewer` judge WO2 and WO3. `x13_kernel.py` is the oracle for the order of the steps where a sentence here leaves doubt; if the two differ, this text is amended. WO5 does not depend on WO2 to WO4 except for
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
| X13-Q5 | Does 2.4 converge near a critical point or with three phases? | needs a fact | Three phases: yes, in S3, S4, S5 and TP3; four were not met. Near a critical point: S4 and S5 hold such states and all converge, with `accuracy` up to 1e-8; at the critical point itself nothing is claimed, and the exits are typed. The earlier sentence that the prototype types a missed third phase was false: it returned 17 such states without notice |
| X13-Q6 | Do several extra node points slow the flowsheet solve? | needs a fact | accept; WO6 reports time per iteration at N = 32 (96 points) |

| X13-Q7 | The constants of 2.4: slack 10, spacer 10, 3 iterates before the early test, α 0.95/0.8/0.5, m < 100 | needs a fact | keep: every registered case, 120 random systems and 6.6 pass with them; WO2 reports time and steps before changing one, and A33 judges a change |
| X13-Q8 | The band of 2.4 in which a slot is wanted (tm* < −1e-9) and is below τ_β | **closed 2026-12-25** (2.4, "A phase that holds less than τ_β") | the state without the slot, marked; decided by the share, with no bound on tm* |
| X13-Q9 | May `benchmarks/x13/components.yaml` ship in a wheel or an sdist? | the user's preference | no: a checkout file, not package data, as `l01`'s records (`docs/C12_DECISIONS.md`, 2026-10-23, "Keep unshipped for now"). 13.5 item 4 says which terms are unresolved |

None of these blocks WO1 or WO2.

## 12. What this document does not establish

- **Accuracy of any reactor against plant or laboratory data.** The published values test K and one mixture family. Peng-Robinson
  with k_ij = 0 is off by 4 % at 100 atm and 8 % at 200 atm for ammonia, and VL1 to VL3 are numerical references only:
  k_ij = 0 for water with gases is not a usable model of condensing syngas.
- That the binary64 kernel in `x13_kernel.py` is production code. It is the reference and the falsifier. Its Φ is a finite difference.
- A rate of convergence near a critical point or a spinodal, or convergence to the *global* minimum of a non-ideal G: the theorem of 2.4 gives a
  stationary point below the start, for a fixed number of phases with none vanishing; that the changes of slots end is argued in 2.4, that they end in few steps is measured (6.6).
- That every state next to a boundary has a result. S8 and the hold-outs of 6.6 are nine species at k_ij = 0, distances of 1e-10 to 1e-4 relative; the limit of 2.4 (a trace below 1e-10 on a saturation line at (T, P)) and the immediate neighbourhood of a mixture's critical point (`stability`) stay without one, and at a distance of 0.18 K from a critical point only CO2 with CH4 was tried.
- That the sweeps cover every feed: they cover nine species of the shipped kind at k_ij = 0, two invented isomers, and no feed with four phases.
- That the three-grid check is safe: 3.3 lists what it cannot see.
- That ε bounds the discretisation error: it does if two doublings gain a factor 4 (3.3).
- Equilibrium with a pure condensed phase. 2.3 is false there, and the units refuse it. X18 needs its own support rule.
- Global optimality for a non-ideal method: stability is a local search. The 50-digit solutions satisfy the optimality conditions
  and F5's trial starts, no more.
- The rate constants, which are invented, or the kinetics of any catalyst.
- Uniqueness or stability of a steady state.
- That the units converge inside a recycle; no flowsheet was solved.
- Independent review of this revision. The second check confirmed the choice of 2.4, 2.2, the entropy theorem, the monotone H_eq, the matrix (2.4) and the march; the stretch, the damped step, stop (ii), the rule for leaving slots, the replacement and
  the right-hand side (2.5) are new here and rest on the arguments given, the 50-digit cases and the sweeps.
- What the cited books and papers contain beyond the use made of them: none was opened for this revision.

## 13. Changes after the two checks

### 13.1 First check

Findings of `docs/reviews/X13-derivation-check.md`, in the order of brief `LINE07-D08-X13-R2`. All were reproduced here; none is refuted.

| Finding | Verdict | Change |
| --- | --- | --- |
| 1. Basis in the order of the feed loses stoichiometric feeds | accepted | 2.2: basis by current amounts, re-chosen in the solve, bound on the condition number, trace elements; exact sum over inlets; ST1 to ST10, TR1, TR2; A26. EQ6's example basis corrected to CO, CO2 |
| 2. The line search on G guarantees no descent (ideal: balances lost at order ω²; cubic: Newton can climb) | accepted | 2.4 rewritten: feasible steps through Π, substitution step with convergence proof, Newton only with K_p positive definite and G falling; in the prototype; all cases from 4 to 10 starts; ascent point registered; A9, A27. The damping of NASA RP-1311 is no longer used |
| 3. Least G at (h, P) is not the equilibrium; π = E + 1 | accepted | 2.1, 2.5 (entropy theorem, monotone H_eq(T), jump by the lever rule, bordered system (2.4)), 2.6, V4; HJ1; A28 |
| 4. Theorem 2.3 needs conditions; zero column only for j ∉ S+ | accepted | C1, C2 and their two refusals; 2.5 "Zero columns"; A11 with AD1's CO2 column 0.951 |
| 5. Loss claims of 2.4, 2.7, A1 | accepted | 2.8 with both forms' numbers. Extents do as well on EQ1 to EQ4, EQ6; the choice stands because they lose 15 others |
| 6. Reverse rate at a vanishing product; order 5; the estimate | accepted | 3.1 condition, notice `reaction_at_rest`, KC5, V6; order q + 1 stated, PF4 kept without refusal; three-grid estimate instead of the claim "never silent"; A22, A29, A30 |

Every amount, temperature and enthalpy registered before the check is reproduced by the new algorithm to all 40 printed digits; none moved.

### 13.2 Second check (`docs/reviews/X13-derivation-check-2.md`, brief `LINE08-D08-X13-R3`)

Every finding was reproduced, or its case solved, here. None is refuted.

| Finding | Verdict | Change |
| --- | --- | --- |
| 1. A slot that must vanish does so at 1 − tm* per step | accepted | 2.4 step 4 (b): Newton's s_p ≤ −1 removes it on trial, judged by G against the kept state; the stretch of the substitution step; VL4, A31. The check's form (compare nothing, let stability decide) can cycle, and so can a comparison with G at the last opening: example in 2.4 |
| 1. Wording: ω = 1, traces, root switch, spacer, no case with ω < 1 | accepted | 2.4 "Substitution step", theorem, "Root switch", "Limits of it"; OM1 |
| 1. The stop is below the floor of some states | accepted | 2.4 "Resolution and stop" (ii), `accuracy`, the slope formed with μ̄ − Bᵀλ; A34 |
| 2. Sign of ω, no limit, underflow | accepted | 2.4 "Balancing": ω = 1/max(1, max t), limit linear in the distance, ratio form; A35 |
| 3. E = 1: wrong minimum, or endless | accepted | 2.4 step 6, 2.6: the limit bounds the result; the witness replaces a slot by an exact exchange that lowers G by e\|tm\|; IS1, S6 |
| 3. No stability test on two slots | accepted | 2.4 step 5 on every returned state, slots 1 to E; TP3; 17 of S3's states have three phases |
| 4. Scope of the condition bound | accepted | 2.2 "Scope of the bound" |
| 5 (a), (b). Conditions of the entropy theorem | accepted | 2.5 |
| 5 (c). No reactive case at π = E + 1 | accepted | HJ2 |
| 5 (d). False jump with a trace inert | accepted | 2.5 "The jump, and the steep rise", (2.5); HJ3, HJ4, H1 |
| 6. The three-grid check passes an error of 0.79 | accepted | 3.3: unclipped order, failure below 1, and what it cannot see; PF5, A36 |
| Q5's false sentence | accepted | X13-Q5 |

**Found here, beyond the check:** (a) near a boundary the fall of G at an opening is below ε_G, so the derivative decides (step 6); (b) a phase just inside its spinodal makes the substitution step creep with Newton barred: the damped step; (c) a slot opened far too small: ρ(s_p); (d) λ used with a basis it was
not solved for (2.2).

No value registered before this revision moved: all 1150 entries of the earlier `x13_reference.json` (claims apart) are reproduced character by character, and all 293 earlier claims still hold.

### 13.3 After WO2 (brief `LINE08-X13-ADR`)

| Origin | Verdict | Change |
| --- | --- | --- |
| X13-WO2-SHRINK, the constant 0.9 | right, with a bound | 2.4: the share test, its termination, (2.6); `x13_shrink.py`. The reference kernel `x13_kernel.py` keeps halving alone: it is typed `newton` on S7 and reproduces every registered value, so none moves |
| X13-WO2-FEWER, `near_threshold` | the rule is right; the term was undefined | 2.4: step 4 (d), step 5, "What `near_threshold` says" |
| Found by the scan of the share test | open | 2.4 "A band with no result", X13-Q8 |
| Section 8 | carried | by ADR 0082, which also decides two things the findings left open: how a node gets its amounts (D3), and a label for T_R of an isothermal `std.pfr` at zero flow (D4) |

### 13.4 After WO3a (brief `LINE08-D08-X13-R4`)

| Origin | Verdict | Change |
| --- | --- | --- |
| The stop of the (h, P) system (orchestrator) | the stop was wrong; the proposal holds if only s_p is weighed by the share, not the whole of Δ ln n | 2.5 step 2, "Why σ and not M" |
| X13-Q8, a bound of −1e-8 on tm* (WO3a) | refused: D1 has tm* = −7.2e-7 at a share of 2.2e-13; and the registered default loses a phase of 1.3e-12 (Q8−1e-9) | 2.4 steps 4 (a) and 5: decided by the share after two steps; the judge computes it |
| X13-WO3a-ENDLESS, a longer wait (WO3a) | refused: 2000 steps at the restored slots do not end; "cannot cycle" was false | 2.4 step 5: after a restoration a Newton step is cut, not refused; 400 steps for the whole solve |
| The same, the (h, P) system after a typed solve (WO3a) | adopted, with a bound of six | 2.5, rule (iii) of the path |
| X13-WO3a-CYCLE | adopted as built | 2.5, rule (i) of the path |
| X13-WO3a-SLACK | adopted, but 1e-9 T is too narrow: N3 needs 2.8e-7 T; 1e-5 T | 2.5 step 2, "Why T may leave the bracket" |
| X13-WO3a-SATURATION | a limit, at most about 4e-11 relative in T | 2.4, "A limit" |
| Found here: a slot that must vanish almost entirely | typed `newton` in a band 4e-8 wide in T, reference kernel and build | 2.4 step 4 (d): the witness is opened once more |
| Found here: K_p of a slot that has left | defect of the reference kernel and of the build (`Descent._merge` leaves `_convex`): typed `stability` at K1 | 2.4 step 3 |
| Found here, near the critical point of CO2 | typed `enthalpy`, or Ḣ 3e-3 W off | 2.5 step 1 (slots not added), rule (ii) of the path |
| The reference kernel | had halving alone and no 4 (d), against 2.4; both added | `x13_kernel.py`; `x13_reference.json` and `x13_sweeps.json` do not change |

### 13.5 T08.A32 admits `benchmarks/x13/components.yaml` (brief `LINE08-D08-X13-A32`; R-1175 to R-1179)

T08.A32 lets a real record (`synthetic: false`) into the repository only in a file that a design-lane amendment registers with its vetting (M01 spec 3.5,
R-158; L01 spec 12.4, R-529; S10 spec 18 A5-1, R-722; W3 panel 7 (a)). ADR 0082 D7 orders this file and names no vetting; this section does. A32's
clauses (i) to (vi) do not change. No clause is relaxed.

**1. Registry and convention (R-1175).** The file enters `VETTED_RECORD_FILES`, with the ids H2, N2, NH3, CO, CO2, H2O, CH4, O2, Ar, the vetting
`benchmarks/x13/records-vetting.json` and the predicate `_x13_vetted`. It is not a provider-identity file (clause (vi)), because its records hold data.
It states **no** `reference_convention`, and must not:
- `PR-C1-ref-v1` is M01's and L01's datum: Δf h° from ATcT. Here Δf h° is the value of the NASA-7 polynomial at 298.15 K (for CH4 −74599.57 J/mol).
- `ELEMENTAL-ref-v1` is the convention the method is composed on. It takes its constants from the records and is never taken as native (`methods/convention.py`).
- A new name would be an entry of `docs/interfaces-frozen.md` section 3 for a file that no provider reads natively.

A file that states none is compared with M01, L01 and S10 by (v′): name, composition and every shared parameter but Δf h°, which is convention data.
`benchmarks/w3/components.yaml` states none either; the two files share no id, and if they ever did, (v) would compare whole records, the stricter rule.
`standard_entropy` is **not** added to the convention data: s° is on one scale (third law, 1 bar) in every file, so a second file that states it is compared.

**2. b_k are the exact decimals (R-1176).** `x13_kernel.record` rounded a_(k+1) to 53 bits, multiplied by 1000^k and rounded again, so 10 of
the 45 b_k were one ulp off a_(k+1)·1000^k, in six substances (CO too, which no other file holds). The generator now forms the product exactly and
rounds once. Rejected: a tolerance of one ulp in (v′), because a second arithmetic for one source is what (v′) exists to find; and correcting the record file alone,
because the reference and the records must hold one number. Effect on the registered values, old file against new, every number of each:

| File | Numbers that moved | Largest change | Against its tolerance |
| --- | --- | --- | --- |
| `x13_reference.json` | 347 of 1346 entries | 4.7e-15 relative (log10 K of methane reforming at 900 K, a difference of large terms); amounts 1.1e-15; T 6.6e-14 K; duty 6.2e-11 W | 0.03; 1e-10; 1e-8 K; 1e-2 W |
| `x13_boundary.json` | 10 of 378 | 1.3e-17 of all matter in a share | 1e-14 |
| `x13_sweeps.json` | 0 of 25771 | 0 | |

The two evaluations in binary64 of the generator take the same number of steps from every start. The five values `extent_form_best_relative_error` of EQ1 to EQ4 and EQ6 are
roundoff themselves and moved by up to a factor 5, at 1e-16. Five numbers quoted to 15 digits in 6.3 moved in the last one and are corrected there; the measured floor
of 6.3 is 6.3e-14 (ST4) where it was 5.1e-14. h and s did not move. The generator claims both statements about its records (exact product; roundings of h and s at 50 digits).

**3. CO's identifiers (R-1177).** CAS RN 630-08-0, `InChI=1S/CO/c1-2`, `UGFAIRIUMAVXCW-UHFFFAOYSA-N`: NIST Chemistry WebBook,
https://webbook.nist.gov/cgi/cbook.cgi?ID=C630080, read 2026-12-25. PubChem (CID 281, https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/281/property/InChI,InChIKey/JSON) and
CoolProp 8.0.0's fluid file state the same InChI and key. The InChIKey is a function of the InChI (SHA-256 of its layers in the InChI software's base-26 letters), so the vetting computes it. That
function gives the keys of the other eight records too, which came from `chemicals` 1.5.2 by way of M01 and L01.

**4. The rights line (R-1178).** `permitted with conditions: cite NASA TM-4513` stands as the file's one line, and it covers less than the file:

| Values | Rests on |
| --- | --- |
| b_0 to b_4, Δf h°, s° of the nine | S10-RC-01, and L01's RC-03: NTRS determines the *report* a US Government work, public use permitted, without third-party material. The rows were written for S10's and L01's species, which do not include NH3 and CO; both are in the same report |
| T_c, P_c, ω, M, identifiers of the eight | not S10-RC-01. The same values as in `benchmarks/m01` and `l01`, whose register rows are `permitted` as published constants quoted with their citations (ADR 0061 D11). `docs/l01-rights-check.md` RC-01, RC-02, RC-07 and RC-08 leave their terms **unresolved** |
| T_c, P_c, ω, M of CO; its identifiers | the same reading, by analogy: one paper of J. Chem. Eng. Data (ACS), like L01's C3H8 in RC-01. The identifiers as in RC-07 |

So the assessment `permitted` in the rights register is the project's reading and no finding on the second and third rows. The records' `rights.notes` now say this; before, they named
S10-RC-01 without saying what it does not cover. Whether the file ships stays open (X13-Q9).

**The vetting.** `docs/derivations/scripts/x13_records_vetting.py` writes and checks the JSON. It reads neither `x13_records.py`, `x13_kernel.py` nor `x13_reference.json`, and imports
nothing of `openflowsheet`. Its sources are Cantera 3.2.0's `nasa_gas.yaml` (SHA-256 `4de6199d…67e4db`, read as text), the M01 and L01 records, and CoolProp 8.0.0's fluid file for CO's
T_c, P_c, ω, M and CAS RN (EOS `Lemmon-JCED-2006`; the paper itself was not opened). It refuses to write when the file states a convention, when the ids are not the nine in their order,
when a control does not turn exactly its own equality, or when a statement below about h and s is false.

| Equality | What it compares, exactly | Control |
| --- | --- | --- |
| `name` | the registered name | upper case |
| `elemental_composition` | the registered composition = the counts in `identifiers.formula`, in the InChI's formula layer and in Cantera's file | H set to 9 |
| `identifiers_source` | the four identifiers = those of the M01 and L01 records; CO: item 3 and CoolProp's CAS RN | last character of the CAS RN |
| `inchikey_of_inchi` | the key = the one computed from the InChI | first letter, in the source too |
| `parameter_keys_units` | exactly the 12 parameters, each with its unit and kind | a thirteenth |
| `critical_constants_source` | T_c, P_c, ω: value, unit, dimension, kind and the text of the provenance as in M01 and L01; CO: CoolProp's values, "Lemmon and Span, J. Chem. Eng. Data 51 (2006) 785" | P_c one ulp up |
| `molar_mass_source` | the same for M | M one ulp up |
| `molar_mass_iupac_interval` | M within Σ n_e [A_e,min, A_e,max] (CIAAW table of 2024: H 1.00784 to 1.00811, C 12.0096 to 12.0116, N 14.00643 to 14.00728, O 15.99903 to 15.99977, Ar 39.792 to 39.963 g/mol), what `elemental_verification: VERIFIED` means (W3 panel 7 (b)) | one H more, in the source too |
| `nasa7_low_range_decimal` | b_k = a_(k+1)·1000^k, exact, rounded once | b_0 one ulp up |
| `nasa7_range_200_1000` | bounds 200 and 1000 K; the fit starts at 200 K and its first range ends at 1000 K or above (Ar has one range, 200 to 6000 K) | the first range ending at 900 K |
| `nasa7_source_quoted` | the provenance of b_k, Δf h° and s° names TM-4513, the low range and Cantera's file | "low range" altered |
| `formation_enthalpy_h298` | Δf h° = R(a₁T° + … + a₅T°⁵/5 + a₆), 50 digits, rounded to 2 decimals. For H2, N2, O2 and Ar this gives 0: the polynomials' own values are at most 1.95e-5 J/mol | plus 0.01 |
| `standard_entropy_s298` | s° = R(a₁ ln T° + a₂T° + … + a₅T°⁴/4 + a₇), 50 digits, rounded to 4 decimals | plus 0.0001 |
| `rights_statement` | the line of item 4, the notes, and `rights.source` naming TM-4513 | the line without its condition |

`_x13_vetted` holds when an id has exactly these 14 equalities, all true, `retrieval_all_equal` is true and `retrieval_failures` empty, the literals come from the file with the SHA-256 above,
`records_sha256` is that of the committed bytes, `inputs_sha256` names exactly the M01 and L01 files with their digests now, and `generator` is the script. A change of any of the three files therefore
needs a new `--emit --nasa-yaml PATH`.

**What the vetting does not establish.** That any value is right: it shows that the file holds what its sources state. The comparison of s° and log10 K with NIST-JANAF is X13.A15 and the
generator's claims (s° within 0.13 J/(mol K) for five species). It does not show that TM-4513 prints what Cantera's file holds, or that Lemmon and Span print what CoolProp's holds; neither document was opened. It decides
no rights question.

**Found on the way, not changed (R-1179).** The InChIKey of `VC` in `benchmarks/w3/components.yaml`, `BLYOHBPLFYXHQX-UHFFFAOYSA-N`, is not the key of its InChI. That is `BZHJMEDXRYGGRV-UHFFFAOYSA-N`, as the function
above and the NIST Chemistry WebBook (https://webbook.nist.gov/cgi/cbook.cgi?ID=C75014) give. CoolProp 8.0.0's fluid file carries the wrong key, and W3's vetting compares with that file. The correction moves W3's
record digests, so it is a work order of its own; its vetting should take `inchikey_of_inchi`. Done 2026-12-30 (W3-VCKEY, R-1463).

### 13.6 Rulings D08-X13-R5 (`docs/derivations/X13-rulings.md`; R-1230 to R-1236)

3.2: the second start and its reports. 3.3: the second start of an element. Section 4 V6: how ln φ and v are read. Section 5: two notices, and which code
answers a one-sided reaction. 6.4: KC6, KC7, KC8, PF6. A16, A18, A24 corrected; A42 to A47 added. No tolerance changed. A18 no longer asks for a VERIFIED certificate at 1e6 m³:
the document asked for a residual below its own rounding.

### 13.7 Rulings D08-X13-R6 (`docs/derivations/X13-rulings.md` rulings 11 and 12; R-1250 to R-1252)

3.2: a third start for a tank in a recycle. Section 5: `rate_beyond_resolution` for `std.pfr`, by the reverse flow of one element. 6.4: PF7, RC1, KC6 at 560 and 600 K. A36 says where it is tested; A48 to A51 added.
No tolerance changed.

### 13.8 After the review of the units (`docs/reviews/LINE08-X13-review.md`; brief `LINE08-X13-WO11`; R-1290 to R-1294)

2.5: a changed S+ is reopened; the words on a record of it are struck, none was built (DECISION LINE08-X13-S4). 3.2: the end of the march where reactions stop together.
Section 4 V7: the row `isothermal.<unit>`. No tolerance changed.

### 13.9 Rulings D08-X13-R7 (`docs/derivations/X13-rulings.md` rulings 13 and 14; R-1336 to R-1338)

A36, A48, A49 and A50 no longer pin what rounding decides: which of two solutions an ignited element takes, and whether a solve from a cold tank converges. 3.3 names the second solution and the limit of the order rule. 3.2: the third start gives each branch of a splitter its part (W9, not yet built); A52 added. No tolerance of the program changed.

### 13.10 Rulings D08-X13-R8 (`docs/derivations/X13-rulings.md` ruling 15; R-1346)

A18 at 1e6 m³ states what holds whether the run converges or not; its control and A25's K are judged at 1e3 m³, where the solver's row resolves the rate; A34 uses limits that no state meets, on all nine states, and names the second typed exit.
No tolerance of the program changed. In the tests the two rows of the rate at 1e6 m³ have the bound 3.1e-7 instead of "V6 passes" (3.1e-8), and the extent keeps 3.1e-8.

### 13.11 X13-WO13 (R-1441)

3.3 and V7: the check's marches take the all-hot solution of an element that ignites, which closes X13-V7-TWO-OUTLETS for one reaction. A36 and A49 keep two of their eight ends, HHH and CHH. No tolerance and no rule of the order changed.

### 13.12 Rulings D08-X13-R9 (`docs/derivations/X13-rulings.md` ruling 16; R-1445)

3.3 item 3 and section 4 V7: the jump rule, decided and not yet built (W10) [2026-12-28: built by X13-WO20]. A53 to A59 added. The sentence of 3.3 that "both fail" is shown for one reaction with orders in its reactants only: with order 1 in a product fed as a trace V7 passes a false outlet today (X13-V7-AUTOCATALYTIC).
No tolerance changed; the rule judges by ε's own limit.

(2026-12-28; X13-WO20; `docs/reviews/LINE08-X13-check3.md`.) 3.3, "What the check still cannot see": (e) and (f) added. The rule does not close V7: FINDING X13-V7-BALANCE is open, pinned by a strict `xfail`.
