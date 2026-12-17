# FL1: the PH/PS flash at a phase-set change (LINE07-FL1)

Design lane (`specifier`), 2026-12-15, brief `docs/briefs/LINE07-FL1.md`, on `main` at 6c448707; code read at wp/RR
f7952f53 (`.claude/worktrees/rr`). Reference values: `docs/derivations/scripts/fl1_reference.json`, written by
`docs/derivations/scripts/fl1_reference.py` (mpmath, 50 digits, 40 emitted; the PR arithmetic of `x08_reference.py`,
independent of `openflowsheet`; `--check` recomputes at 50 and 60 digits and byte-compares; it asserts 49 claims and
refuses to emit when one fails). The JSON governs every number; this text quotes 17 digits or fewer. The decisions are
proposed as ADR 0064 Amendment 4 (end of that ADR). Amended in place by the fix round of 2026-12-16 (LINE07-FL1-FIX;
§7 lists each item); measurements of the fix round: `docs/derivations/scripts/fl1_fix_probe.py`.
Amended on 2026-12-17 by §8 (LINE07-X09-FL1, DECISION X09-FL1-1): pure W's assertions after X09's saturation route.

## 0. Authority and scope

- **Authority.** ADR 0064 D1 (the fixed-set system, the bracketed search, removal and collapse, slot limits),
  Amendments 1 and 3 (64-b, 64-c, 64-f); ADR 0080 D2, D4, D5; the X08 registration
  (`docs/derivations/X08-decanter-registration.md`, systems and tolerances, section 5); the measured facts of
  `docs/derivations/F5-perf-hypotheses.md` (Test 1, Test 2) and `docs/derivations/F5-REV-1-codex.md` (finding 1).
- **Scope.** PH and PS on the phase-model face (`_bracketed`), without a given opening. TV, PBETA and TBETA
  (`_spec_bracket`, which refuses an interior set change), the TP flash, the verifier and the kernels are out of scope.

## 1. Facts used, and one correction

Measured (not re-measured here): per drum PH flash 44 `_tp`, 219 `solve_set`, 143 stability tests; final bracket
[335.16777551776613, 335.16777551794803] K; stream V and L re-flashes 33 `_tp` each with a final width of about
3.7e-7 K. Codex's ablation (union at the first two-plus-two bracket at or under 3.125 K): 8.83 s to 1.44 s, `_tp`
44 to 10, `solve_set` 219 to 28, stability tests 143 to 21, T within 6e-14 K.

**Correction (finding FL1-F1).** The facts give the box as (150, 1500) K and the count as
2 + ⌈log₂(1350/1.82e-10)⌉. That box is `flash_face`'s default. The drum's box is the method's domain,
`methods/native.py` `_temperature_box`: the intersection of the records' `ideal_gas_cp` validity, (200, 1000) K for
the X08 records. The measured final width is 800/2^42 = 1.8189894035458565e-10 K, bitwise (generator claim). The
stopping rule is hi − lo ≤ 1e-12·hi, so the count is N_TP = 2 + ⌈log₂(800/(1e-12 T*))⌉ = 2 + 42 = 44. The stream
re-flashes match 800/2^31 = 3.73e-7 K exactly, so their 33 needs no shared-edge correction. The counts stand. The
formula and the box in the hypotheses file are wrong.

## 2. Derivation

Notation: P is fixed and the feed is n with support S = #{i: z_i > 0}. G_eq(T) is the least Gibbs energy over all
phase splits at (T, P, n), and H_eq, S_eq are the H and S of that split. A *set* is the list of slots (model, root,
amounts).

### 2.1 The phase rule, and the shape of H_eq(T)

At fixed P the intensive degrees of freedom are F′ = S − π + 1. With π = S + 1 phases F′ = 0: T and every phase
composition are fixed by P alone. For F5's drum (S = 2, HO at zero flow) VLLE exists at the one temperature
T₃ = 335.16777575300861 K.

**Monotonicity.** Premise (P1): every phase considered has C_p > 0. That is thermal stability (C_v > 0) together
with mechanical stability ((∂P/∂V)_T < 0, which gives C_p ≥ C_v). Mechanical stability alone does not imply C_p > 0
(fix round, codex), so P1 is a premise of the model, not a consequence of root selection. Under P1, for a fixed
configuration (amounts and compositions of each phase), G(T) is concave in T, because ∂²G/∂T² = −C_p/T < 0. G_eq is
the minimum of concave functions, so it is concave. Hence S_eq = −dG_eq/dT is non-decreasing, and since
dH_eq = T dS_eq at fixed (P, n), **H_eq(T) is non-decreasing**. It increases strictly inside a regime (C_p,eff > 0;
generator: 98.7 to 2593 J/(mol K) at the registered states) and can jump where G_eq has a kink. Nothing is claimed
where a model violates P1; the generator asserts C_p,eff > 0 at every registered state, not P1 everywhere.

**Where it jumps.** At a fixed T with π equilibrium phases, the amounts β (per mole of feed) satisfy Xβ = z and
β ≥ 0, where X is the S × π matrix of phase compositions. Call d a *feasible difference* when Xd = 0 and β ± εd is
admissible for some ε > 0. H = Σ_p β_p h_p is single-valued if and only if h·d = 0 for every feasible difference
(codex); it is in particular single-valued when no feasible difference exists, that is when the admissible β is
unique. Compositions lie on the hyperplane Σ_i x_i = 1, which misses the origin, so the columns of X are linearly
independent if and only if the π compositions are **affinely independent**. For S = 2 two distinct compositions are
affinely independent; for S ≥ 3 pairwise distinct compositions need not be (three collinear compositions are not).
- *π ≤ S, rank X = π (affinely independent phases).* β is unique, and H_eq is continuous. A set change here (a
  bubble, dew or LLE boundary) adds a phase with β = 0, so H_eq has a **kink**: C_p,eff jumps.
- *π = S + 1, rank X = S (the S + 1 compositions affinely span the composition simplex).* X has a one-dimensional null
  space spanned by ν (Σ_p ν_p = 0 and Xν = 0). The admissible amounts are β₀ + tν, t ∈ [t₋, t₊], the interval on
  which every β_p ≥ 0, and H = H₀ + t (h·ν). **H_eq jumps** at T₃ by ΔH = (t₊ − t₋)(h·ν), which is nonzero if and
  only if the feasible interval has nonzero length (t₋ < t₊: the feed lies in the relative interior of the hull of the
  S + 1 compositions, so an admissible β with every β_p > 0 exists) and the reaction enthalpy Δh_r = h·ν ≠ 0. For the
  drum, normalised to ν_V = 1: ν = (L1 −0.80836156958778393, V 1, aq −0.19163843041221601) and
  Δh_r = 32 113.920661790893 J/mol. A feed outside that hull has no admissible β with all S + 1 phases: its H_eq has
  no jump at T₃ (the misfire feed of 2.6, z_W = 0.001 < x_W(L1) = 0.0019, is one; generator claim).
- *Degenerate cases:* rank X < π with π ≤ S (an azeotropic feed, where two phases have equal composition, or for
  S ≥ 3 affinely dependent phases), and rank X < S at π = S + 1, leave β with more than one free direction. They are
  outside the scope of this note.

PS is the same with s: across the jump T dS = dH at constant T₃, so ΔS = ΔH/T₃ and s·ν = (h·ν)/T₃. The proof uses
s_p = (h_p − μ·x_p)/T and μ·Xν = 0.

### 2.2 Inside the jump: amounts, the lever and the derivatives

Write θ ∈ [0, 1] for the position of the target in the jump, H* = H₋ + θ ΔH. Then **β(θ) = (1 − θ)β₋ + θβ₊**, where
β₋ and β₊ are the two-phase lever amounts at T₃ of the lower and upper edge sets. They come from compositions alone:
β₋ is L1 + aq for both registered feeds, and β₊ is V + aq for z_W = 0.4 and L1 + V for z_W = 0.1. The parameter θ is
convention-free: the same θ gives the same amounts for PH and PS. Equivalently, β is the solution of the
(S + 1) × (S + 1) lever system M β = (z; H*/n) with M = [X; hᵀ].

The implicit-function theorem applied inside the jump gives, exactly: **dT/dH = 0; dx_p/dH = 0; dβ/dh = M⁻¹ e_{S+1}**,
the same for every feed (generator: equal for both feeds to 1e-38). For the drum the values are L1 −2.5171687322176506e-5,
V 3.1139144003360480e-5 and aq −5.9674566811839704e-6 per J/mol, equal to X08's `dn_dH_mol_per_J` to 1e-30. Outside
the jump dT/dĥ = 1/C_p,eff ≠ 0. The registered values are 6.775e-3 (LL, 334.5 K) and 2.003e-3 (V + aq, 335.75 K)
K per J/mol.

### 2.3 The direct formulation and when it is well posed

D1's fixed-set system *is* the direct isenthalpic formulation (Michelsen 1987): unknowns ln n_{p,i} for π slots and
T; rows: (π − 1)S equal-fugacity rows, S balances, one spec row. At π = S + 1 there are (S + 1)S + 1 unknowns and
rows, so the system is square. Writing ln n_{p,i} = ln n_p + ln x_{p,i}, the fugacity rows depend only on (x, T): each
phase block has the null vector n_p, which `solve_set`'s Jacobian shows as δ_ij − x_j + n_j ∂ ln φ_i/∂n_j with zero row
sums. The Jacobian therefore splits:

1. *Intensive block:* the invariant point E(x, T) = 0, with S² unknowns and S² rows. By Gibbs–Duhem at dP = 0,
   x_p·dμ + s_p dT = 0 for every one of the S + 1 phases. The point is isolated (regular) if and only if
   det[Xᵀ | s] ≠ 0, which is det[Xᵀ | h] ≠ 0 after a row operation. Each phase block must also be regular: ∂ ln f/∂n
   of the phase, restricted to the complement of its null vector n_p, nonsingular (intrinsically stable: not at a
   spinodal or a critical point); and rank X = S (2.1). Pairwise distinct compositions do not give rank S for S ≥ 3.
2. *Extensive block:* the lever system M β = (z; H*), regular if and only if det M ≠ 0. Positive amounts at the
   solution need, in addition, a nonzero feasible interval (2.1) with H* strictly inside the jump.

The two determinants are the same condition. **The union system is regular at T₃ if and only if (R1) each phase block
is regular and rank X = S, and (R2) Δh_r ≠ 0, that is, the jump exists.** Under R1 and R2 Newton converges locally
quadratically. For the drum, `_lever`'s scaled matrix (rows x_W, x_H, h/|ĥ*|) has σ_min/σ_max = 0.185, so
`numpy.linalg.lstsq` reports full rank with a margin of 10^14. The regularity is a property of the point, not of the
bracket that led there: no bracket width enters.

**Rank is not conditioning (fix round, codex).** Full numerical rank of the lever says only that the start exists.
The accuracy of a converged union is that of the fixed-set solve at the invariant point: an error in β of order
κ·(the residual), κ the union Jacobian's condition number. The end path's union solves the same system at the same
point, so the two paths share that accuracy, and FL1 claims it only at the registered states. There the lever's
σ_min/σ_max is emitted per feed (`jump.<feed>.lever_sigma_min_over_max`, 0.185 drum, 0.172 hexane side at θ = 1/2),
and the probe measured 0.128 to 0.341 for `_lever`'s matrix at the accepted brackets' t0 (2.7). The gate does not
filter on conditioning (Amendment 4, Alternatives rejected); a near-degenerate lever is a constructed unit case
(FL1.A8 (j)).

### 2.4 What certifies the result: one tangent-plane test

**Theorem.** Let σ be a phase split at (T, P) whose phases have equal fugacities, whose amounts are positive and
satisfy the balances, and whose H(σ) = H*. If the tangent-plane distance of every trial phase relative to σ is
non-negative, then σ is the PH solution: it maximises S over every state of (P, n) with enthalpy H*.

*Proof.* The tangent-plane condition makes σ the global minimiser of G at (T, P, n) (Baker, Pierce and Luks 1982;
Michelsen 1982a), so G_eq(T) = H* − T S(σ). Let S_max(H) be the largest entropy at enthalpy H. It is concave, and
G_eq(T) = min_H [H − T S_max(H)] (Legendre duality). Taking H = H*, G_eq(T) ≤ H* − T S_max(H*), so
S(σ) ≥ S_max(H*). The reverse inequality holds by definition of S_max. ∎

The function Φ(T) = (G_eq(T) − H*)/T satisfies Φ′ = (H* − H_eq)/T². Its maximiser is the T of the PH solution, with
Φ(T*) = −S_max(H*). This is the one-dimensional form of the isenthalpic problem. By 2.1 the maximiser is unique: H_eq
is monotone, strictly so inside a regime, and set-valued only at T₃.

The theorem's test is **exact**: tm* ≥ 0 for every composition on every root of every candidate model (an all-phase
supporting plane). The global PH (PS) conclusion holds for exactly that.

Consequences for the design (amended by the fix round, from the derivation check, claim 3, and codex FL1-CHK):
- *With an exact test, correctness does not depend on how the candidate set was found.* Any candidate that satisfies
  the theorem's premises is the answer, whatever the bracket width, the matching, the starting amounts, the gate or
  the settling of a key pair. For an exact test these decide cost only.
- *The premises are checkable, and the acceptance checks them explicitly:* the converged fixed-set solve, recomputed
  at the returned state (equal fugacities, balances, spec: `_newton` may stop on a tiny full step without its
  residual test, `multiphase.py:899`), finite amounts above τ_β n after the final update (`_newton` tests β before
  its last step, `:849`-`:853`), no collapse, and one call to D2's trial set at the converged (T, P) whose result is
  `pass` with an answered job on every candidate model.
- *The shipped test is not exact, and it has two gaps.* (1) **τ_tm:** it passes at tm* ≥ −τ_tm, not tm* ≥ 0, so a
  set metastable by less than τ_tm passes; near T₃ that is the band of 2.5 (2.35e-7 K at the drum). (2) **The finite
  trial set:** a local multistart can miss a branch, and two starts with the same (model, root) key can converge to
  different stationary points. Gap 2 is measured: STAB1 (ADR 0064 Amendment 5,
  `docs/derivations/STAB1-trial-coverage.md`) found the shipped v1 set passing single L1 at WH-340, and F5-trials-v2
  narrows the gap without closing it.
- *Hence an accepted union is the PH (PS) solution to the extent of its test's claim.* With `local` it inherits the
  trial set's limitation, as the fallback does; with a pass inside the τ_tm band it is near threshold, as at every
  closure. The claim level is the test's, unchanged.
- *Withdrawn: "both paths are wrong in the same way".* It holds only for the union itself. An early acceptance at
  bracket k skips every later in-set attempt and the end path. When the test misses a witness, the fallback can
  reach a different set, so the discrete results of the two paths can differ. Neither is then certified. For the
  same reason the gate and settling are cost-only only for an exact test: with the finite test, settling a key pair
  selects between an early result and the fallback's. E-F5-11 therefore judges each path on its own against
  independent truth (FL1.A1, A2, A16), and asserts parity only in addition.

### 2.5 What the 1e-12 bisection actually resolves: the τ_tm band

The TP flash accepts a set whose least tm* is ≥ −τ_tm (τ_tm = 1e-8, `stability.py:384`). Near T₃ the third phase's
tm* is linear in T, tm*(T) ≈ m (T − T₃), so a metastable two-phase set passes for |T − T₃| < δ = τ_tm/|m|. The
generator gives, at T₃ (tm* = 0 there to 1e-50):

| third phase as trial | reference set | m (1/K) | δ (K) |
| --- | --- | --- | --- |
| V | L1 + aq (stable below) | −0.034382276645621906 | 2.9085e-7 |
| L1 | V + aq (stable above) | 0.042533289482273147 | 2.3511e-7 |
| aq | L1 + V (stable above, z_W = 0.1) | 0.17941222212927393 | 5.5738e-8 |

The measured bracket lies wholly below T₃. Its upper end is T₃ − 2.3506058e-7 K, which is T₃ − δ_L1 to within the
bracket's own width (generator claim). The TP flash returns the metastable V + aq down to T₃ − δ_L1, so **once the width falls
below about δ (halving 32 of 42) the bisection resolves the τ_tm band edge, not T₃**, and every halving after the
first two-plus-two bracket (halving 4, 2.7) only narrows a bracket whose answer is already fixed. The end path's union then converges to T₃,
2.35e-7 K above its own final bracket (finding FL1-F2). An indirect measurement follows: the bracket's edge equals
T₃,ref − δ_L1 to 4.9e-11 K, less than its width of 1.8e-10 K, so the solver's T₃ and the reference T₃ agree to
about 2.3e-10 K (7e-13 relative). Two consequences:
1. Narrowing past about δ buys nothing. The union's answer is fixed by the invariant point (2.3), not by the bracket.
2. A requirement that the union's T lie in the bracket is implied by the theorem outside the band, and is false
   inside it. It is a consistency guard that may reject a correct union inside the band, never an acceptance
   criterion (2.6, A3).

### 2.6 When to attempt the union, with no width threshold

The bracket's job is to propose a candidate set. Its ends' TP sets say which regimes they lie in. For a feed strictly
inside the composition simplex of the S + 1 phases, the regimes adjacent to T₃ both have S phases, each the union
minus one phase, so the two ends share S − 1 phases and differ in one (for S = 2, "share one phase"; in general one
slot unmatched on each side). Both registered feeds satisfy this (generator: both edge states have exactly one
vanishing amount). So the phase rule gives a **necessary** condition for the ends to have reached the invariant
point's neighbourhood, and the gate tests it:

- **G1.** Both ends hold exactly S slots.
- **G2.** A one-to-one matching of hi's slots to lo's (same model, same root, closest pairs first by max|Δx|, ties by
  lower lo index then lower hi index; the `_relabels` pattern) leaves one slot unmatched on each side. The union U is
  lo's slots plus hi's unmatched slot (label `_next(U, model)`), so |U| = S + 1. The matching is one-to-one, so a
  common phase whose composition differs between the ends by more than τ_comp still counts once. For z_W = 0.1 the
  hexane-rich phase differs by 1.05e-4 between 334.5 and 335.75 K. Today's strict rule would form 4 slots there, the
  greedy rule 3. For the drum the aqueous phase differs by 5.5e-19 and both rules give 3.
- **G3.** No two slots of U share model and root within τ_comp (D1's collapse rule).
- **G4.** The lever at t0 = (lo + hi)/2 (`_lever`'s matrix and scaling, solved by `lstsq` without the clamp) has full
  numerical rank and every amount > τ_β n. A property evaluation that fails (`root_absent`) fails the gate.

These use only D1's existing constants (τ_comp, τ_β) and numpy's documented rank cutoff. The gate is a **cost
filter**. Correctness rests on 2.4 and the acceptance. Its failure is not an attempt and costs about S + 1 property
evaluations. A `FlashError` (`root_absent`) or `numpy.linalg.LinAlgError` raised while the gate evaluates is a gate
failure.

**The gate is not sufficient (fix round; derivation check, claim 5).** G1 and G2 also hold across two kinks with a
regime between, where no invariant point lies. The measured case is the feed of STAB1's WH-340, z_W = 0.001 (100 mol),
on the constructed bracket [300, 342] K with the target n h_L1(341 K): its ends are L1 + aq at 300 K and L1 + V at
342 K (generator `states.misfire_lo`, `misfire_hi`), they share only L1, and the single-L1 regime lies between. The
feed lies outside the three-phase interval (z_W < x_W(L1) = 0.0019 at T₃), so its H_eq has no jump. The gate holds
there (G4's lever at t0 = 321 K: L1 87.29, aq 0.0360, V 12.67 mol, `fl1_fix_probe.py`). The attempt then loses the
aqueous slot (amount fraction 9.2e-14) and is rejected `vanished`, settling the pair, at the cost of one solve. The
natural bisection of the box does not reach that bracket for this target (no gate opens on it: every bracket has a
single-slot end or, at the last, two equal key sets; 2.7), and the derivation check found no misfire on a face of the
simplex or with a trace third component (S = 3). The cost bound below covers misfires: at most one settling attempt per key pair.

**Outcome and retry.** An attempt is speculative: it works on copies, and whatever its outcome the bracket (lo, hi,
their sets and residuals), the tried set and every record except its own are left as they were, so a rejection
continues exactly as EU off would. It solves U with the spec from the gate's amounts. A failed attempt either
*settles* the key pair κ = (multiset of (model, root) at lo, the same at hi) or does not:
- No convergence settles nothing: a `FlashError` or a `numpy.linalg.LinAlgError` (a singular Newton matrix) raised by
  the solve, or a returned state whose recomputed residuals exceed the solve's own bounds. The next bracket retries
  with a better start. Any other exception is a defect and propagates.
- A vanished slot (removed, or at or below τ_β n after the final update), a T outside the closed bracket, a collapsed
  pair, a witness, or a test that does not assess the union (`unassessed`) settles κ. With an exact test U's own
  solution at T₃ is then not the answer, and a narrower bracket of the same key pair would solve the same U. With the
  finite test a later start might converge elsewhere (2.4), so settling forgoes that retry; the fallback then decides.

The extra cost is therefore bounded: at most one settling attempt per key pair, plus failed-convergence retries,
which are no more than today's per-bracket in-set attempts.

### 2.7 Cost, predicted from the phase diagram

The midpoints are a deterministic function of T₃, the dew point and the box. The generator simulates them in IEEE
doubles and claims every midpoint before the gate lies at least 1e-3 K from T₃ and from the dew point, outside the
band. With T_dew(z_W = 0.4) = 351.27256204413322 K, the gate first opens at bracket k = 4, [300, 350] K, t0 = 325 K.
The lever there is (L1 0.4607, V 0.2245, aq 0.3148), all three slots have both PR branches, and the cost is
**N_TP = 6 if that attempt converges** (codex's ablation, with a 3.125 K threshold, measured 10 at k = 8). For pure W
(C = 1) at θ = 1/2 the draft predicted k = 1 and N_TP = 3. **That was wrong** (fix round, measured). A slot's root is
an index among the present roots. At 1000 K and at 600 K the PR cubic of pure W has one root, so the vapour end's slot
is (FLUID, 0), the liquid end's key: G2 matches the two and leaves no slot over, at k = 0 and at k = 1. The gate opens
at k = 2, [200, 400] K (t0 = 300 K, β_V = 0.5938): **N_TP = 4** (`pure_W.first_gate`; the generator now models G2's
root indices and claims k = 2).

**Re-measured (fix round), `fl1_fix_probe.py` at wp/RR f7952f53.** The probe records today's bisection trace (EU off)
and runs Amendment 4's gate and attempt, as fixed here, on each bracket in order. An early union changes nothing before
it is accepted, so N_TP with EU on is 2 + k at the first accepted bracket. It runs each flash twice: with the shipped
trial set (v1), and with an emulation of F5-trials-v2. The emulation adds job 2 (W = exp(d), held on the largest
root) unless a v1 job already ends on a witness, and enters job 2's end only when it is a witness, reported and
rescored on its reporting root. It does not emulate retention of non-terminal points; on F5's case retention adds no
`fail` (STAB1 §6.1 (3), `retention_only` 0).

| PH flash (box (200, 1000) K) | N_TP, EU off: v1 / v2 | N_TP, EU on: v1 / v2 | first accepted bracket, Newton steps | tests v1 / v2 |
| --- | --- | --- | --- | --- |
| X08 drum (θ_drum) and drum θ = 1/4, 1/2, 3/4 | 44 / 44 | 6 / 6 | k = 4, [300, 350] K, 5 | 143 / 143 |
| hexane side θ = 1/4, 1/2, 3/4 | 44 / 44 | 8 / 8 | k = 6, [325, 337.5] K, 4 to 5 | 140 / 140 |
| pure W θ = 1/2 | 43 / 43 | 4 / 4 | k = 2, [200, 400] K, 8 (G2 failed at k = 0, 1) | 0 / 0 |
| WH-340 (`[stab1: ph]`) | 7 / 11 | 7 / 11 | none (one G2 failure under v2) | 10 / 19 |

Under the v2 emulation, job 2 adds no witness in any drum or hexane-side flash (98 of 143 drum tests skip it; none of
the 45 it runs ends below −τ_tm on its held root); pure W takes the scalar test (C = 1), not the trial set. A point that
is a witness only on its reporting root is not emulated, so this is a measurement of the emulation, not of v2 (OQ-6).
On it, the TP phase sets along those bisections, and the predicted N_TP, are unchanged: **6 for the drum (the
prediction stands), 4 for pure W, 8 for the hexane side**. The 12 intermediate tests that v2 changes in F5's run (STAB1 §1) are the verifier's re-flash of the L outlet, a kink target outside the early
path (2.8). At WH-340, v2 changes the result as STAB1.A9 expects: v1 stops at k = 5 on a wrong in-set single L1 at
341 K, and the emulated v2 continues to L1 + V at 339.99806094966465 K (reference 339.99806094966475 K,
`[stab1: ph.T]`), with no early attempt on either path. Every accepted union had all recomputed residuals at or below
5.2e-14 (ln f), 2.7e-14 (balance) and 6.1e-13 (spec), and stability `pass`; its T equals T₃ (or T_sat) to within
6e-14 K, as codex measured. These are emulated counts: FL1.A13 re-measures them on the base FL1-WO1 builds on (OQ-6).

### 2.8 Kinks are not changed

At a non-invariant change the union is the larger end set, and the target lies on one side. A union attempt there
either converges with a trace slot, or loses a slot by τ_β and returns the other side's set. At a target at the kink
itself (a saturated outlet re-flashed at its own ĥ, H7), which of the two the solve returns depends on rounding, so an
early rule would move discrete results. G1 excludes these cases (|U| ≤ S), so they keep today's path bit for bit.
Two kinks with a regime between can pass G1 and G2 (the misfire of 2.6). The attempt there cannot be accepted with
every slot positive unless the union is a genuine invariant point of the feed, so it is rejected (measured:
`vanished`) at the cost of one solve, and the path continues as today's. H7's
remedy is the verifier's (remedy 2), not this one. The same holds for a feed on a face of the simplex inside a jump
(z = y₃): the upper side has fewer than S slots, G1 fails, and that case costs today's 44 TP. It is named as a
limitation (OQ-5).

## 3. Sanity values (JSON keys in brackets)

| Quantity | Value |
| --- | --- |
| T₃ [`T3.T3`] | 335.16777575300861 K (equals X08 PR_VLLE to 1e-38) |
| x_W: L1, V; ln x_H: aq [`T3.x`, `T3.ln_x_trace`] | 0.0018966551956604988; 0.19317161358314697; −40.634043135091694 |
| h (J/mol): L1, V, aq [`T3.h_molar`] | −24 383.934315052189; 4 214.6154199599878; −42 727.702416351705 |
| Jump, drum z_W = 0.4 [`jump.drum`] | h₋ = −31 700.526805656511, h₊ = −7 818.9272964401625, Δ = 23 881.599509216347 J/mol |
| Jump, z_W = 0.1 [`jump.hexane_side`] | h₋ = −26 186.93900030891, h₊ = −9 715.9745925133102 J/mol |
| Drum θ [`jump.drum.drum_theta`] | 0.26894279547228439 (β = L1 0.43946784168188102, V 0.20000000000000004, aq 0.36053215831811897) |
| θ = 1/2, drum: β [`jump.drum.theta.0.5`] | L1 0.30057007779971889, V 0.37182628307403537, aq 0.32760363912624568 |
| θ = 1/2, z_W = 0.1: β | L1 0.69440925041529222, V 0.25644586628428612, aq 0.049144883300421625 |
| Edges (vanishing) | θ = 0: β_V = 0 (both feeds); θ = 1: β_L1 = 0 (drum), β_aq = 0 (z_W = 0.1) |
| Below T₃, 334.5 K, LL [`states.drum_below`] | β_L1 0.60110999852549718; x_W^L1 0.0018465813714960823; ĥ −31 799.117493789941 |
| Above T₃, 335.75 K, V + aq [`states.drum_above`] | β_V 0.74869252841301326; y_W 0.19860292813151675; ĥ −7 532.3363459624161 |
| z_W = 0.1 above, V + L1 [`states.hexane_above`] | β_V 0.55740462667973301; x_W^L1 0.0017413628063470757 |
| Single regime: 320 K LL, 340 K V + aq, 380 K V | ĥ −33 927.451121984093; −5 166.9057873410111; 7 889.8134560089047 |
| Dew points [`dew`] | 351.27256204413322 K (z_W = 0.4); 338.63167655882677 K (z_W = 0.1) |
| Pure W [`pure_W`] | T_sat 374.52605110843488 K, Δh_vap 41 997.218057801925 J/mol |
| Pure W first gate [`pure_W.first_gate`] | k = 2, [200, 400] K, t0 = 300 K, β_V = 0.59383974237728165, N_TP = 4 |
| θ spacing [`theta_spacing`] | least grid β_V gap 0.18591314153701769 (drum), 0.12822293314214307 (hexane side); drum θ to θ = 1/4: 0.014086858462982340 |
| Misfire, z_W = 0.001, 300 K, L1 + aq [`states.misfire_lo`] | x_W^L1 3.9285751735907e-4; β_aq 6.0738109687073677e-4; ĥ −31 024.690089401197 J/mol |
| Misfire, 342 K, L1 + V [`states.misfire_hi`] | x_W^L1 2.2102194061231359e-5, y_W 2.3438851751617548e-3; β_V 0.42118398398942775; ĥ −10 914.908904788773 J/mol |
| Misfire target [`states.misfire_lo.h_target_molar`] | n h_L1(341 K)/n = −23 295.022280198387 J/mol (STAB1's to 1.1e-21 relative) |

The registered states are chosen for these reasons:
- θ = 1/4, 1/2 and 3/4 lie inside the jump, so all three amounts are nonzero. A permuted θ moves β_V by at least 0.12.
- θ = 0 and θ = 1 are registered *because* one amount vanishes there.
- 334.5 K and 335.75 K lie on either side of T₃, at least 0.58 K from it (about 2 × 10^6 band widths).
- The single-regime states lie 1 K or more inside their regimes.
- z_W = 0.1 is the feed on which the strict and greedy unions disagree.
- Pure W is the C = 1 jump.
- The misfire states (fix round) are registered *because* the feed has no jump (z_W < x_W(L1) at T₃) while the
  bracket's ends satisfy G1 and G2: they make the gate's insufficiency executable (FL1.A18).

Every registered state's stability is asserted by a 400-point scan on both roots, with least non-trivial tm* ≥ 0.0227.

## 4. Citations (which were checked)

- M. L. Michelsen, "Multiphase isenthalpic and isentropic flash algorithms", Fluid Phase Equilibria 33 (1987) 13–27,
  doi 10.1016/0378-3812(87)87002-4. **Bibliographic data verified** (2026-12-15, secondary indices). The paper
  extends the stage-wise isothermal procedure to PH and PS and reports a limitation on isobutane–water. Its full text
  was **not read**. The formulation of 2.3 and the Φ function of 2.4 are derived here, not quoted from it.
- M. L. Michelsen, "The isothermal flash problem. Part I. Stability" and "Part II. Phase-split calculation", Fluid
  Phase Equilibria 9 (1982) 1–19 and 21–40. From memory, **not verified**.
- L. E. Baker, A. C. Pierce, K. D. Luks, "Gibbs energy analysis of phase equilibria", SPE Journal 22 (1982) 731–742.
  From memory, **not verified**. It is cited for the tangent-plane criterion, which 2.4 uses as stated in D2.
- M. L. Michelsen, J. M. Mollerup, *Thermodynamic Models: Fundamentals and Computational Aspects*, 2nd ed. (2007).
  From memory, **not verified**.

No result here depends on a citation. Every step is derived above, and the numbers come from the generator.

## 5. What this does not establish

- **No global-minimum proof beyond the test.** 2.4 is exact for an exact tangent-plane test. The shipped test has two
  gaps, τ_tm and the finite trial set (2.4), and the claim level stays `local` or `global` as the test reports it, the
  same as the end path's. F5-trials-v2 narrows the second gap and does not close it.
- **No agreement of the two paths where the test misses a witness.** There an early acceptance and the fallback can
  return different discrete results (2.4). Parity at the registered states (FL1.A2) is not a correctness argument.
- **No conditioning bound.** The gate tests rank only; accuracy is claimed only at the registered states (2.3).
- **No claim that the gate fires only at an invariant change.** It does not (2.6, the misfire).
- **No measurement of v2 itself.** The fix round's counts under v2 come from an emulation (2.7: job 2 scored on its
  held root, no retention). FL1.A13 and A16 measure the implementation (OQ-6).
- **No convergence proof for Newton from the gate's start.** Local quadratic convergence follows from R1 and R2. The
  basin and the predicted N_TP = 6 and 3 are measured by the build (OQ-1).
- **No timing.** Counts are predicted. Times are the work order's measurements (codex's 12.84 s F5 cold is one
  diagnostic sample of a related ablation, not a budget).
- **Not validation.** Every value is a 50-digit consequence of the X08 synthetic PR records (`synthetic: true`), not
  agreement with data. A passing battery is numerical verification of the flash, not empirical validation.
- **No kinks, no TV/PBETA/TBETA, no given opening, no degenerate (azeotropic or face) jumps** (2.8, OQ-5).
- **No verifier design.** H7 and H1 (the verifier's rediscovery) are remedy 2's.

## 6. Open questions (each with a recommended default; work proceeds on the default)

- **OQ-1 (needs a fact; partly answered by the fix round).** Does the drum's first attempt (k = 4, t0 = 325 K)
  converge, and does pure W's? *Measured by the probe (2.7):* the drum's converges in 5 Newton steps and is accepted
  (codex measured the same); pure W's gate opens at k = 2, not k = 1 (the draft's prediction was wrong and is
  amended), and its attempt converges in 8 steps. *Remaining measurement:* FL1-WO1's trace of every attempt (bracket,
  code, Newton steps) on the implementation. *Default:* the retry rule of 2.6 as written. A measured N_TP other than
  6 (drum) or 4 (pure W) is reported with its codes, and this note is amended (rule 6). It is not a failure unless
  A13's bound fails.
- **OQ-2 (needs a fact).** The floor of the implicit dT/dH inside the jump (exact value 0). *Measurement:* FL1-WO1
  quotes |dT/dĥ| at the θ states. *Default:* FL1.A11's tolerance 1e-6 × |dT/dĥ| outside. The tolerance is amended if
  the measured floor is within a factor 10 of it.
- **OQ-3 (needs a fact).** Do the flash's `records` reach a certificate, R0 projection or bundle? *Default:* no (the
  64-f reading: diagnostics). FL1-WO1 confirms by `grep` and test. If one does, that is a STOP to the design lane,
  because the new record texts would be identity.
- **OQ-4 (needs a fact).** Which F0 runs contain an accepted early union (C = 1 wet states in `s11-th` or FB-04, if
  they reach `_bracketed` without an opening)? *Default:* judged by ADR 0080 D4 against their anchors; NO ANCHOR rows
  labelled as such.
- **OQ-5 (needs the user's preference).** Should the 44-TP cost of face-of-simplex jumps (z = y₃) and of kink targets
  (H7) be attacked in the flash? *Default:* no. Remedy 2 (verifier) covers the measured H7 cost; a kink rule would
  move discrete results at rounding-ambiguous edges.
- **OQ-6 (needs a fact; fix round).** Do N_TP and the WH-340 result on the implemented F5-trials-v2 equal the
  emulation's (2.7: drum 6, pure W 4, hexane side 8; WH-340 11 TP, L1 + V at 339.99806094966465 K, no early attempt)?
  *Measurement:* FL1.A13 and A16 on a base with STAB1-WO1. *Default:* the emulated values are the predictions. A
  difference is reported with the trace, and 2.7 is amended (rule 6). It is a failure only if A13's bound or A16's
  checks fail.
- **OQ-7 (needs a fact; fix round).** Does any F0 run or registered case reach an accepted early union whose test
  misses a witness, so that its discrete result differs from EU off's? *Measurement:* FL1-WO2's F0 `--diff` (any row
  whose discrete fields differ between EU on and off). *Default:* none expected (FL1.A2 and A14 at the registered
  states). A row that differs is a discrete change: it is investigated and reported, never re-pinned as a float move.

## 7. Fix round (2026-12-16, LINE07-FL1-FIX)

Applied in place from the derivation check (`docs/reviews/FL1-derivation-check.md`, "checker"), codex's check
(`docs/derivations/FL1-CHK-codex.md`, "codex") and STAB1's consequences (STAB1 §10; codex STAB1-CHK item 4). The
early-union design, the bit-identical fallback and the (200, 1000) K box are not reopened. Generator: 49 claims (was
41). New measurement script: `fl1_fix_probe.py` (at wp/RR f7952f53; it changes no production file).

| # | item | where it landed |
| --- | --- | --- |
| 1 | Checker claims 1, 2: rank X = S and "affinely independent" for S ≥ 3, in place of "π ≤ S, distinct phases" | 2.1, 2.3 |
| 2 | Codex: §2.1/§2.3 conditions (rank X = S, nonzero feasible interval, regular phase blocks); H single-valued iff h annihilates the feasible differences; mechanical stability alone does not give C_p > 0 (premise P1) | 2.1, 2.3 |
| 3 | Checker claim 3, codex: two gaps (τ_tm and the trial set); "the finite trial set is the only gap" and "both paths wrong in the same way" withdrawn; "settling is cost-only" holds for an exact test only | 2.4; 5 |
| 4 | Checker claim 5: the gate is necessary, not sufficient; G2 (one slot unmatched per side, S − 1 shared) is the general rule; the misfire at z_W = 0.001 on [300, 342] K registered and measured (`vanished`, one solve) | 2.6; 3; generator `states.misfire_*`; FL1.A18 |
| 5 | Codex: explicit final amounts, residual, balance, spec and no collapse (`_newton`'s tiny-step stop and its β test before the final update) | 2.4, 2.6; 64-i A1, A2; FL1.A8 (h), (i) |
| 6 | Codex: LinAlgError in the speculative try is a failure with the bracket intact | 2.6; 64-i; FL1.A8 (g), (k) |
| 7 | Codex: conditioning beyond rank; near-degenerate levers tested | 2.3; Amendment 4 Alternatives rejected; FL1.A8 (j) |
| 8 | Codex: A5's "no witness" includes `unsupported` (`stability.py:402`); STAB1 §10: A5 reads result `pass` and coverage per candidate, rejects all-refused, new code `unassessed` distinct from `witness` | 64-i A5; FL1.A1, A17 |
| 9 | STAB1 §10: 64-j "to the extent of the test's claim" | 64-j; 2.4 |
| 10 | Codex: FL1.A3 impossible as written (seven results, not eight; the drum θ lies 0.014 from θ = 1/4) | FL1.A3; generator `theta_spacing` (2 claims) |
| 11 | STAB1 §10: N_TP re-measured with F5-trials-v2 (emulated): drum 6 unchanged, pure W 4 (the draft's 3 was wrong), hexane side 8 | 2.7; generator `pure_W.first_gate`; FL1.A13; OQ-1, OQ-6 |
| 12 | STAB1 §10, codex STAB1-CHK item 4: WH-340, each path against independent truth (`[stab1: ph]`), then parity; v1's shared defect asserted for EU off | FL1.A2, A16 |
| 13 | Codex: keep A14 | FL1.A14 unchanged |
| 14 | (found here) the generator failed `ruff check` and `ruff format --check`, which CI runs | `fl1_reference.py` linted; output unchanged |


## 8. Amendment of 2026-12-17: pure W after X09's saturation route (LINE07-X09-FL1, DECISION X09-FL1-1)

Design lane (`specifier`), brief `docs/briefs/LINE07-X09-FL1.md`, on `wp/X09` at 706d2315. Proposed with ADR 0064
Amendment 6 (64-o to 64-q); the assertions below are E-F5-11's as that amendment amends them. Sections 0 to 7 are not
edited; this section supersedes them where it says so. Measurements: `docs/derivations/scripts/x09_fl1_probe.py`
(it changes no production file and exits non-zero when one of its claims fails).

**Why.** X09-WO2 (`docs/derivations/X09-registration.md` §4) answers a PH, PS, PBETA or TBETA flash whose feed has one
component with a positive amount, on a `single` face whose only phase model is the unconfined `FLUID`, holding that
component and stating `critical_constants`, by a saturation route (DECISION X09-WO2-2's reading). Pure W on X08's
record is such a face, so in production FL1's pure-W states no longer reach `_bracketed`. FL1.A9, A10's pure half and
A13's `pure_W` case asserted the early union there and failed at their record line only (X09-WO2-7).

**Scope, amended.** Section 0's scope ("PH and PS on the phase-model face (`_bracketed`), without a given opening")
now excludes the class above in production: that class is X09 §4's (ADR 0064 64-o, proposed). FL1 still governs every
PH and PS that reaches `_bracketed`, at C_active = 1 too (a `split` face, a face without `critical_constants`, more
than one phase model), and its pure-W states are judged on the core's path with the **route off**: the private module
switch `multiphase._PURE_SATURATION` set False, as EU off is `_EARLY_UNION` set False. Sections 2.7 and 3
(`pure_W.first_gate`: k = 2, [200, 400] K, N_TP = 4) are facts of that path and are unchanged.

**Measured at 706d2315** (`x09_fl1_probe.py`; P = 101 325 Pa, n = 100 mol, the box (200, 1000) K, FL1's target rule):

| path | PH θ = 1/4, 1/2, 3/4 and PS θ = 1/2 | face evaluations | `_tp` | `solve_set` | `tangent_plane` |
| --- | --- | --- | --- | --- | --- |
| route (the defaults) | `pure_saturation(point, 4, 0)`; \|ΔT\|/T 6.1e-16, \|Δβ_V\| ≤ 5.6e-16 | 16, 16, 16, 16 | 0 | 0 | 1 |
| route off, EU on | `early union at [200.0, 400.0] K`; \|ΔT\|/T 1.5e-16, \|Δβ_V\| ≤ 4.4e-16 | 246, 685, 1 060, 1 297 | 4 | 8 to 11 | 5 to 8 |
| route off, EU off | `set change at [374.5260511081142, 374.526051108478] K`; \|ΔT\|/T 3.0e-16 | 2 690 to 16 945 | 43 | 86 to 128 | 44 to 86 |

Deviations are against `pure_W.T_sat` and θ. The route is within (γ) of both core paths at all four states, with every
discrete field equal (labels, (model, root), signature, stability result `pass`, claim level `exact`). With the route
off, the route-off results (EU on and off, the full result: T, slots, records, residual, iterations, signature,
characters, stability) are bitwise those of 00ee594c, before X09-WO2: the probe's `route-off digest` is
0df553c6fda34d01… on both trees. The switch therefore restores the core's path bit for bit, and (a) below judges
the same computation FL1 registered. At the defaults the EU switch has no effect on these states (the route runs
before `_bracketed`; measured bitwise), so FL1.A9's "(γ) of EU off" read at the defaults would compare the route with
itself. That is why the record clause is not simply dropped.

**Amended assertions (E-F5-11).** The old text is kept below each.

- **FL1.A9** *C = 1* (amended 2026-12-17). Pure W at θ = 1/4, 1/2 and 3/4, PH.
  - (a) *The early union, route off.* With `multiphase._PURE_SATURATION` False: 2 slots, T within τ_T of
    `pure_W.T_sat`, β_V within 1e-8 of θ, the acceptance record, and within (γ) of EU off (route off too) with every
    discrete field equal.
  - (b) *Production, the route.* At the defaults: 2 slots, T within τ_T of `pure_W.T_sat`, β_V within 1e-8 of θ; a
    record beginning `pure_saturation(`, no record beginning `early union` and none containing `set change at`; and
    within (γ) of (a)'s EU-on result with every discrete field equal.
  - Old text (2026-12-16): "Pure W at θ = 1/4, 1/2 and 3/4: 2 slots, T within τ_T of `pure_W.T_sat`, β_V within 1e-8
    of θ, the acceptance record, and within (γ) of EU off with every discrete field equal."
- **FL1.A10** *PS* (amended 2026-12-17). The drum at θ = 1/2, unchanged: the T, x and β of A1 and the acceptance
  record (C = 2; the switch does not reach it). Pure W at θ = 1/2 with the target rule on s:
  - (a) route off: the T and β of A9 (a) and the acceptance record;
  - (b) at the defaults: the T and β of A9 (b), its record clause, and within (γ) of (a) with every discrete field
    equal.
  - Old text (2026-12-16): "Drum θ = 1/2 and pure W θ = 1/2, with the target rule on s: the T, x and β of A1 and A9
    (θ is convention-free), and the acceptance record."
- **FL1.A13** *Cost* (amended 2026-12-17 for pure W only; the drum and hexane-side bullets are unchanged).
  - (a) Pure W θ = 1/2 with the route off: everything the old text asserts, unchanged (`_tp` calls = 2 + k from the
    accepted record's bracket; prediction k = 2, [200, 400] K, N_TP = 4; pass if N_TP ≤ 8 and (k, N_TP) = (2, 4);
    within (γ) of EU off, route off too).
  - (b) Pure W θ = 1/2 at the defaults: A9 (b)'s values and record clause, and **at most 20 face evaluations** (X09 §4's
    budget; every `evaluate` call reaching the face handed to `flash_face`, as X09-WO2-5 counts). Measured 16. The
    `_tp`, `solve_set` and `tangent_plane` counts are reported against (a)'s (measured 0, 0, 1 against 4, 10, 7), not
    asserted.
  - Old text (2026-12-16), its pure-W parts: "pure W θ = 1/2: k = 2, bracket [200, 400] K, N_TP = 4
    (`pure_W.first_gate`; the draft's 3 was wrong, FL1 OQ-1)" and "Pass if N_TP ≤ prediction + 4, which is 10 for the
    drum (codex's ablation point) and 8 for pure W."

**Tolerances.** τ_T, 1e-8 on β and (γ) are E-F5-11's, unchanged. On the route their floor is the saturation's
|ln φ^L − ln φ^V| ≤ 1e-12, which bounds |δT|/T by 1e-12 RT/Δh_vap = 7.4e-14 for W at 374.5 K (Δh_vap 41 997 J/mol,
section 3): τ_T = 1e-10 sits 1 350 times above it, and 1.6e5 times above the measured 6.1e-16. The smallest errors
worth catching are those of section 2.5 and E-F5-11 (a bracket point, 7e-10 relative; a permuted θ, 0.5 in β_V at
θ = 1/4 and 3/4, which is why those two states stay in A9: at θ = 1/2 a liquid-vapour swap leaves β_V unchanged).
The budget of 20 sits 4 above the measured 16 and 12 times below the cheapest core path (246), so it catches the
bracket running, not the route's own step count.

**What this amendment does not establish.** Not that FL1's early union is exercised by a production pure-component
PH/PS on a `single` FLUID face with critical constants: it is not, by design. Not the route's correctness beyond the
four pure-W states and X09's NH3 states (X09.A1 to A11, A17). Not the cost of any other C_active = 1 face. Section 5
otherwise stands.
