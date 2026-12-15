# FL1: the PH/PS flash at a phase-set change (LINE07-FL1)

Design lane (`specifier`), 2026-12-15, brief `docs/briefs/LINE07-FL1.md`, on `main` at 6c448707; code read at wp/RR
f7952f53 (`.claude/worktrees/rr`). Reference values: `docs/derivations/scripts/fl1_reference.json`, written by
`docs/derivations/scripts/fl1_reference.py` (mpmath, 50 digits, 40 emitted; the PR arithmetic of `x08_reference.py`,
independent of `openflowsheet`; `--check` recomputes at 50 and 60 digits and byte-compares; it asserts 41 claims and
refuses to emit when one fails). The JSON governs every number; this text quotes 17 digits or fewer. The decisions are
proposed as ADR 0064 Amendment 4 (end of that ADR).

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

**Monotonicity.** For a fixed configuration (amounts and compositions of each phase), G(T) is concave in T, because
∂²G/∂T² = −C_p/T < 0 for every mechanically stable phase. G_eq is the minimum of concave functions, so it is concave.
Hence S_eq = −dG_eq/dT is non-decreasing, and since dH_eq = T dS_eq at fixed (P, n), **H_eq(T) is non-decreasing**.
It increases strictly inside a regime (C_p,eff > 0; generator: 98.7 to 2593 J/(mol K) at the registered states) and
can jump where G_eq has a kink.

**Where it jumps.** At a fixed T with π equilibrium phases, the amounts β (per mole of feed) satisfy Xβ = z, where X
is the S × π matrix of phase compositions. H = Σ_p β_p h_p is single-valued if and only if that system fixes β.
- *π ≤ S, distinct phases.* X has full column rank, β is unique, and H_eq is continuous. A set change here (a bubble,
  dew or LLE boundary) adds a phase with β = 0, so H_eq has a **kink**: C_p,eff jumps.
- *π = S + 1.* X has a one-dimensional null space spanned by ν (Σ_p ν_p = 0 and Xν = 0). The admissible amounts are
  β₀ + tν, t ∈ [t₋, t₊], the interval on which every β_p ≥ 0, and H = H₀ + t (h·ν). **H_eq jumps** at T₃ by
  ΔH = (t₊ − t₋)(h·ν), which is nonzero if and only if the reaction enthalpy Δh_r = h·ν ≠ 0. For the drum, normalised
  to ν_V = 1: ν = (L1 −0.80836156958778393, V 1, aq −0.19163843041221601) and Δh_r = 32 113.920661790893 J/mol.
- *Degenerate π ≤ S* (an azeotropic feed, where two phases have equal composition) also leaves β non-unique. It is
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
   det[Xᵀ | s] ≠ 0, which is det[Xᵀ | h] ≠ 0 after a row operation. Each phase must also be intrinsically stable
   (∂μ/∂x nonsingular: not at a spinodal or a critical point) and the phases must be distinct.
2. *Extensive block:* the lever system M β = (z; H*), regular if and only if det M ≠ 0.

The two determinants are the same condition. **The union system is regular at T₃ if and only if (R1) each phase is
intrinsically stable and no two are equal, and (R2) Δh_r ≠ 0, that is, the jump exists.** Under R1 and R2 Newton
converges locally quadratically. For the drum, `_lever`'s scaled matrix (rows x_W, x_H, h/|ĥ*|) has
σ_min/σ_max = 0.185, so `numpy.linalg.lstsq` reports full rank with a margin of 10^14. The regularity is a property
of the point, not of the bracket that led there: no bracket width enters.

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

Consequences for the design:
- *Correctness does not depend on how the candidate set was found.* Any candidate that satisfies the theorem's
  premises is the answer, whatever the bracket width, the matching or the starting amounts. Bracket width, matching
  and starting amounts affect cost only.
- *The premises are checkable:* the converged fixed-set solve (equal fugacities, balances, spec), positive amounts
  (no slot below τ_β), and one call to D2's trial set at the converged (T, P).
- *The finite trial set is the only gap,* and it is the gap every D1 closure already has. The claim level `local` or
  `global` is the test's, unchanged. An early union accepted on these premises makes exactly the claim the end path's
  union makes. If the trial set misses a witness, both paths are wrong in the same way, because they solve the same
  set (2.6).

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
minus one phase. Both registered feeds satisfy this (generator: both edge states have exactly one vanishing amount).
So the phase rule says when the ends have reached the invariant point's neighbourhood:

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
filter**. Correctness rests on 2.4. Its failure is not an attempt and costs about S + 1 property evaluations.

**Outcome and retry.** An attempt solves U with the spec from the gate's amounts. A failed attempt either *settles*
the key pair κ = (multiset of (model, root) at lo, the same at hi) or does not:
- A `FlashError` (no convergence: the start was too far) settles nothing. The next bracket retries with a better start.
- A vanished slot, a witness, a T outside the closed bracket, or a collapsed pair settles κ. U's own solution at T₃ is
  then not the answer, and a narrower bracket of the same key pair solves the same U.

The extra cost is therefore bounded: at most one settling attempt per key pair, plus failed-convergence retries,
which are no more than today's per-bracket in-set attempts.

### 2.7 Cost, predicted from the phase diagram

The midpoints are a deterministic function of T₃, the dew point and the box. The generator simulates them in IEEE
doubles and claims every midpoint before the gate lies at least 1e-3 K from T₃ and from the dew point, outside the
band. With T_dew(z_W = 0.4) = 351.27256204413322 K, the gate first opens at bracket k = 4, [300, 350] K, t0 = 325 K.
The lever there is (L1 0.4607, V 0.2245, aq 0.3148), all three slots have both PR branches, and the cost is
**N_TP = 6 if that attempt converges** (codex's ablation, with a 3.125 K threshold, measured 10 at k = 8). For pure W
(C = 1) at θ = 1/2, the PR cubic has one root at (600 K, P), so the gate fails at k = 0 and opens at k = 1, [200, 600] K
(t0 = 400 K, β_V = 0.4638): **N_TP = 3**. Whether Newton converges from those starts is a fact the build measures
(OQ-1).

### 2.8 Kinks are not changed

At a non-invariant change the union is the larger end set, and the target lies on one side. A union attempt there
either converges with a trace slot, or loses a slot by τ_β and returns the other side's set. At a target at the kink
itself (a saturated outlet re-flashed at its own ĥ, H7), which of the two the solve returns depends on rounding, so an
early rule would move discrete results. G1 excludes these cases (|U| ≤ S), so they keep today's path bit for bit. H7's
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

The registered states are chosen for these reasons:
- θ = 1/4, 1/2 and 3/4 lie inside the jump, so all three amounts are nonzero. A permuted θ moves β_V by at least 0.12.
- θ = 0 and θ = 1 are registered *because* one amount vanishes there.
- 334.5 K and 335.75 K lie on either side of T₃, at least 0.58 K from it (about 2 × 10^6 band widths).
- The single-regime states lie 1 K or more inside their regimes.
- z_W = 0.1 is the feed on which the strict and greedy unions disagree.
- Pure W is the C = 1 jump.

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

- **No global-minimum proof beyond the trial set.** 2.4 is exact for an exact tangent-plane test. With D2's finite
  trial set the claim level stays `local` or `global` as the test reports it, the same as the end path's.
- **No convergence proof for Newton from the gate's start.** Local quadratic convergence follows from R1 and R2. The
  basin and the predicted N_TP = 6 and 3 are measured by the build (OQ-1).
- **No timing.** Counts are predicted. Times are the work order's measurements (codex's 12.84 s F5 cold is one
  diagnostic sample of a related ablation, not a budget).
- **Not validation.** Every value is a 50-digit consequence of the X08 synthetic PR records (`synthetic: true`), not
  agreement with data. A passing battery is numerical verification of the flash, not empirical validation.
- **No kinks, no TV/PBETA/TBETA, no given opening, no degenerate (azeotropic or face) jumps** (2.8, OQ-5).
- **No verifier design.** H7 and H1 (the verifier's rediscovery) are remedy 2's.

## 6. Open questions (each with a recommended default; work proceeds on the default)

- **OQ-1 (needs a fact).** Does the drum's first attempt (k = 4, t0 = 325 K) converge, and does pure W's (k = 1,
  t0 = 400 K)? *Measurement:* FL1-WO1's trace of every attempt (bracket, code, Newton steps). *Default:* the retry
  rule of 2.6 as written. A measured N_TP other than 6 (drum) or 3 (pure W) is reported with its codes, and this note
  is amended (rule 6). It is not a failure unless A13's bound fails.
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
