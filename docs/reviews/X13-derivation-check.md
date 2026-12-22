# X13 derivation check (derivation-checker, 2026-12-22)

Object: `docs/derivations/X13-spec.md` at a9f7f210, claims 1 to 5 of `docs/briefs/LINE07-D08-X13-CHECK.md`. Own model (ideal gas and
Peng-Robinson from the formulas, 40 to 60 digits; only the JSON's component data are shared) and own binary64 solver, in
`~/.cache/line07/d08x13c/` (scripts and logs, not kept in the repository). The spec's kernel was run only as the object under test.
Tags: [d] derived, [m] measured here.

| Claim | Verdict |
| --- | --- |
| 1. Support theorem (2.3) | **holds with conditions**: mass-conserving reactions; every species of S+ can enter every flowing phase with bounded ln φ (no pure condensed phase) |
| 2. Modified RAND step (2.4) | the step **holds** (it is Newton); the basis rule of 2.2 is **false** as a safe choice; the line search of step 4 is **false** as a descent guarantee, for ideal and for cubic phases |
| 3. Loss claims (2.4, 2.7) | **false as stated**: the chosen form, with the specified basis, loses traces at stoichiometric feeds; the extent form does not fail on EQ6 |
| 4. Derivatives (2.5) | equations (2.3) and the datum **hold with conditions**; the zero column for j ∉ supp is **false**; the variational definition of `rx` in 2.1 is **false** at (h, P) |
| 5. Reverse rate (3.1), Radau IIA (3.3) | consistency **holds with a condition** (Π a^α > 0); order 5 **holds with a condition** (rates smooth along the path); "the estimate is larger" is **false** |

## 1. Support theorem

*Own route [d].* The support of the minimiser equals {i : max n_i over the feasible polytope > 0}: a feasible n with n_i > 0 gives
ν = n − n_I, non-negative off supp, so i ∈ S+; conversely a small positive multiple of such ν is feasible. The average n* of points with n_i > 0, one per i, is
positive on S+. From a point with n_i = 0, i ∈ S+, the direction n* − n has slope −∞ through ln x_i and no +∞ term: a +∞ term
needs a decreasing n_j that is already zero, which is infeasible. For several phases the same argument is made in one flowing phase. At (h, P) apply it at the solution's own T.
The proof in the text is the same argument and is correct under these assumptions, of which the text states only the last, in passing:

- **Mass conservation**: some w > 0 with wᵀν = 0 for all ν ∈ R. Without it a minimum need not exist, or is n = 0 (a declared set with ν = (1, 1, 1)).
  ADR 0065 A9-Q4 leaves the element check of a declared set to another item, so `std.equilibrium_reactor` needs a refusal of its own.
- **Mixed phases only.** *Counterexample with a pure condensed phase:* CO 1, H2O 3, list CO, H2O, CO2, H2, C(s), 1000 K, 1 bar. 2 CO = C + CO2
  puts C(s) in S+, but the carbon activity of the gas is 0.0073 (JANAF K), so n_C = 0 exactly [m]. Section 10 excludes solids; the
  theorem should say so itself, or X18 and carbon deposition will inherit it.
- ln φ bounded holds for `cubic` at any composition at fixed T, P > 0 [d]; a component absent from one phase cannot occur there.

*Falsifier [m]* (`f1_support`): 886 random systems (3 to 7 species, 328 with dependent rows, 203 with restricted reactions, 343 with a species
outside S+): cone definition against polytope support, 0 mismatches. 165 solved in 40 digits: 162 give a positive KKT point on S+, which for the convex
ideal G is the minimum; 3 did not converge in my solver and are not counted as evidence.

## 2. The modified RAND step

**Newton: holds.** M̂ Δn − s 1 = Bᵀλ − μ̄ follows from H = M̂ − 11ᵀ/n_tot; Φ n = 0 (homogeneity of degree 0) and symmetry give (2.1), (2.2) [d].
In u = ln n Newton's step is Δn/n of the same linear system, so the exponential update stays quadratic [d]. Against a dense Newton step in
(ln n, λ) at 9 infeasible two-phase PR states: largest difference 3.5e-31 at 50 digits [m].

**Regularity [d].** If every M̂_p is regular, (2.2) is regular iff the Hessian of G is regular on {Σ_p B Δn_p = 0}. For positive definite M̂_p
(ideal phases, stage 3, or locally stable phases) this is: B has full row rank and B n_1 … B n_π are linearly independent. It fails:
- for two equal phases, and at a **reactive azeotrope** (B n_1 ∥ B n_2 with different compositions), where the split at TP is indeterminate;
- for **π = E + 1**, which 2.6 admits at (h, P): the zero block alone makes (2.2) singular. There T is not free, H jumps at fixed T, and
  the nested solve and "the T column follows from the energy row" (2.5) do not exist. Only the bordered system with T inside is admissible;
- at a spinodal of a phase, where det M̂_p = 0, even if the full Newton matrix is regular.

**Basis choice: false.** Pivots "in the order of decreasing n_I" (2.2) are safe only while the *abundant species at equilibrium* span the
E conserved quantities. If they do not, Σ_i n_i B_i B_iᵀ is singular to working accuracy and no diagonal equilibration repairs it. The correct
condition [d]: with the basis of largest *current* amounts (greedy on n), B_ei ≠ 0 implies n_i ≤ n_e, so after symmetric scaling S = I + K Kᵀ
with |K_ei| ≤ |B_ei|: its condition number is bounded independently of every trace. A trace basis species is by itself harmless
(H2 2, O2 1.5, 500 K: H2 = 5.858e-23, both bases agree to 2e-13 [m]).

*Counterexample [m]* (`f3_stoich`, exact values from one scalar equation at 60 digits), ideal face, 1 bar, feed H2 2, O2 1 or CO 2, O2 1:

| Case | exact trace | spec's kernel in binary64 | own solver, feed basis | own solver, largest-amount basis |
| --- | --- | --- | --- | --- |
| H2, 500 K | H2 1.40022168603e-15 | **does not converge** | no convergence, error 36, condition 2e15 | 1.5e-14, condition 2.6 |
| H2, 700 K | H2 1.03399240962e-10 | **does not converge** | no convergence, 7e-6 | 3.1e-14 |
| H2, 1000 K | H2 4.9623643234e-7 | O2 off by 1.4e-8 | 7.8e-10 | 2.1e-14 |
| CO, 500 K | CO 5.26601453653e-17 | **ZeroDivisionError** | "converged", O2 off by a factor 37 | 6.9e-14 |
| CO, 700 K | CO 2.31895738955e-11 | **does not converge** | no convergence, 2e-4 | 4.9e-15 |

Errors are relative. CH4 1, O2 2 at 600 K: the spec's kernel *converges*, to O2 5.666e-13 against 5.552e-13, silently 2 % off. The registered
cases do not see this: in all of them the abundant products span B. With the largest-amount basis EQ5 and EQ6 are reproduced to all printed digits.

**Line search of step 4: false as a guarantee.**
- *Ideal phase, or stage 3 with true μ̄:* at a **feasible** point μ̄ᵀΔn = −Σ Δn_pᵀ H_p Δn_p < 0, so a small enough step descends [d; 0 ascents in 200 points, m].
  A full step need not; "the step descends" in stage 3 is a statement about the direction.
- *But the exponential update leaves the feasible set at order ω²*, and G off the set can be below its minimum. From a feasible point of EQ2 full steps give
  (G − G*)/RT = −3.8, −0.050, −1.4e-5, −1.9e-12 with balance residuals 0.047, 4.8e-4, 2.1e-7, 3.1e-14 [m]: convergence is from below, so the
  *correct* step raises G and the rule halves it, without end. "After the balances hold" has no tolerance that cures this, since δG = λᵀδb.
- *Cubic phase:* H_p can be indefinite, and then the Newton direction can ascend and no ω helps. VL3's data (300 K, 100 bar), one-phase reaction equilibrium
  with M̂ eigenvalue −0.408, split feasibly with 5 % of the attainable second phase: slope **+14.95**; G rises for w = 2⁻¹⁶ and 2⁻²², and falls by 65 at
  w = 2⁻⁴ only because the balances are lost [m]. The substitution direction there has slope −2.48.
- *Without any line search (the prototype)* Newton may stop at a stationary point that is not a minimum (caught by step 5 only if the local stability
  search finds the witness), collapse onto two equal phases, or cycle to a typed failure. It is not wrong on the registered cases.
- Minimal correction: test the slope of the merit G − λᵀ(Σ B n − b) with the new λ, which is −Σ Δn_pᵀ H_p Δn_p at any point; if it is not
  negative, take the stage-3 step (Φ = 0); and measure decrease with a balance penalty, not with G alone.

## 3. Loss claims

- *Element sums lose an excess: holds.* CO 1, CO2 1e-20: C = O = 1.0 in binary64, difference 0 instead of 1e-20 [m].
- *Extents lose a consumed feed species: holds.* VL3's N2 through 1 − ξ: 1.3e-6 relative; at 1e-17: 0. EQ5's N2: doubles near 1e-20 are spaced by 1 % of it [m].
- *"An extent form errs by 1 on EQ6" (A1): false.* O2 is absent from the feed, so n_O2 = ξ exactly; bisection on ξ in binary64 gives 3.7069170301230945e-61,
  6.4e-15 from the registered value [m]. EQ5's N2 and VL3 are the cases that reject extents.
- *The chosen form does not lose: false with the specified basis*, section 2's table; 2.7's claim of relative accuracy and A1's 1e-10 fail at every
  stoichiometric combustion feed tried (H2, CO, CH4; 500 to 1000 K). It holds in every case tried with the basis re-chosen by current amounts and b = B n_I recomputed exactly.
- *Text error in 2.2:* its own rule gives for EQ6 the basis CO, CO2 (row CO2 + 2 O2 = 1e-20), not "CO and O2 … ½ CO2 + O2 = 5e-21".
- b is exact only from the doubles of n_I; for several inlets the sum Σ_k n_k,c must also be exact, or an excess between streams is lost [d].

## 4. Derivatives

**(2.3) and the energy row: hold.** ∂μ̄/∂T = −h̄/(RT²) and ∂μ̄/∂P = v̄/(RT) with h̄ on the datum of g°; the differentiated conditions give (2.3) [d].
dT = (dḢ − Σ h̄·dn|_T)/(C_p + Σ h̄·∂n/∂T), whose denominator is C_p plus a non-negative term for a locally stable point [d] (AD1: 1.1228 C_p). At AD1, with the
inlet enthalpy moving with n_I, all columns for n_I and Ḣ agree with central differences within 7.3e-23 at 40 digits [m]; own T = 825.95066072818 K and
ξ = 0.893207516646602 equal the registered values. Conditions: π ≤ E for the nested form (section 2), and no phase at its spinodal.

**Datum: holds.** Any shift of h by element constants leaves T unchanged (0.0 [m]); the formation reference must be in both streams and in h̄: with it dropped
AD1 gives 584.72 K, no heat of reaction [m]. This agrees with ADR 0065 Amendment 9's reading of `reaction_heat_datum`.

**Zero column: false.** 2.5 says a component j ∉ supp has the zero column. For j ∈ S+ \ supp nothing changes in S+, and the column is that of (2.3): at AD1
∂n_CO2/∂n_I,CO2 = 0.95113, ∂T/∂n_I,CO2 = −82.2 K s/mol, one-sided and central alike [m]. It also contradicts the same paragraph: with CO and H2O alone the
columns have rank 2, not E = 3. Only j ∉ S+ needs the frozen-pattern convention (and there the true one-sided derivative is not zero either; an absent inert gives 1).
Effect: a recycle that carries a product loses Newton's quadratic convergence. A11 as written cannot see it, since a central difference at n_I,j = 0 needs a negative amount.
Correction: "j ∉ S+".

**Definition of `rx` in 2.1: false at (h, P).** "Least Gibbs energy among all states with … the enthalpy" is not the equilibrium. dG at fixed H, P is
(μ + S h̄/C_p)·dn, so its stationary point has non-zero affinity [d]. AD1: least G on that set is at complete conversion, ξ → 1, T = 850.29 K; the largest
S is at ξ = 0.8932075, T = 825.95066 K [m]. The equations of 2.4 and 2.5 solve the second, correct one. Correction: "largest entropy at given
(n_I, H, P); equivalently least G at its own T".

## 5. Kinetics

**Reverse rate: holds with a condition.** r = k Π a^α (1 − Q/K), with Q, K on the same P°, for any α and any scaling of ν, if all a_c > 0 [d]. On the boundary
"exactly where the affinity is zero" is false: r = 0 also when Π a^α = 0 and Π a^(α+ν) = 0. *Example admitted by the rules:* CO + H2O = CO2 + H2 with
α_CO = 2, α_H2O = 1 (reverse orders 1, 0, 1, 1), feed CO2 1, H2 1: r = 0 at the inlet, so a plug flow of any length returns the feed, while equilibrium at 700 K
has CO 0.245794. "A long reactor is the Gibbs reactor" (PF3) needs Π a^α > 0 or a non-zero reverse term at the inlet, and every reaction reversible. V6's product r ln(K/Q) is
0·∞ there and must be defined. A notice is enough.

**Order 5: holds for smooth rates.** Tableau: stage order 3, quadrature exact to degree 4, not 5; R₃ as stated; positivity threshold 5.14892565377; PF1 at N = 4 and 8:
0.9502084887021923, 0.9502127864407307, as registered [m]. *Condition:* the rate must be smooth along the path. A non-integer order q ∈ (1, 4) of a
species **absent at the inlet** is admitted by the rules and gives order q + 1 [d]. A = 1.5 B, α_A = 1 (reverse order 1.5 in B), pure A, k V = 3, K = 1:
the error ratio per doubling tends to 5.65 = 2^2.5 (N = 64), against 31.6 for the smooth control with reverse order 2 [m]. The error itself stays small
(7e-8 at N = 8), so this weakens the claim and the suggestion N', not the scheme.

**Estimate: ε = (32/31)|ξ_N − ξ_2N| is right at order 5.** "Order not yet reached: the estimate is larger, never silent" is **false**: with observed ratio
ρ = e_N/e_2N, ε/|e_N| = (32/31)|1 − 1/ρ| [d], below 1 for every 0.51 < ρ < 32, and PF2's own ratios (27.6 to 31.6) are all in that range. Adiabatic
first-order ignition, 750 cases (N = 2 to 32): ε is below the true error in 686, at worst 0.46 of it (true 1.29e-3, ε 5.9e-4) [m]. No case passed the 1e-6
threshold with a true error above it, so the check is usable; "never silent" is not proven.
Correction: drop the sentence, or run a third grid and quote ρ.

## Corrections the specification needs

1. 2.2 and 2.4: basis by largest *current* amounts, re-chosen at least after the ideal stage and whenever the order changes, b recomputed exactly each time. Register H2 2, O2 1
   at 500 K (H2 1.40022168603e-15, O2 7.00110843017e-16, ideal, 1 bar) and an exact excess (O2 = 1 + 1e-12 as a double: H2 3.704732675781e-17). **Blocks WO2.**
2. 2.4 step 4: a merit function with the balances in it, and the Φ = 0 step when the Newton direction does not descend. **Blocks WO2.**
3. 2.5: zero column only for j ∉ S+; add a one-sided test to A11. (h, P) with π = E + 1: bordered system only. **Blocks WO3.**
4. 2.1: the definition of `rx` at (h, P). 2.3: the two conditions. 2.2: the EQ6 example. A1: "an extent form errs by 1 on EQ6".
5. 3.1: the boundary case. 3.3: the smoothness condition and the sentence on the estimate.

## Not checked

The damping formulas quoted from NASA RP-1311, stage 1's start beyond its positivity, the stability search, critical points and three phases, the registered values other
than EQ1's closed form, EQ5, EQ6, AD1 and PF1, `benchmarks` data and published tables, sections 4, 5, 8 and 9 except where quoted, and any repository code.
