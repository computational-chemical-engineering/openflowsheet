# VS1: what the certificate must establish, and the cheapest independent checks that establish it

**Status:** proposed (design lane, `specifier`, LINE07-VS1; brief `docs/briefs/LINE07-VS1.md`), 2026-12-15. It is the
mathematical authority of the proposed **ADR 0081** (`docs/adr/0081-VS1-verifier-checks-claims.md`), which carries the
decisions, the numbered exit tests and the work orders. Nothing here binds before ADR 0081 is Accepted on a signed card.
**Reference values:** `docs/derivations/scripts/vs1_reference.json`, written by
`docs/derivations/scripts/vs1_reference.py` (mpmath at 50 and 60 digits, agreeing to 1e-30; 83 asserted claims;
`--check` regenerates and compares byte for byte). It reuses the independent models of
`docs/derivations/scripts/x08_reference.py`, recomputes the X08 chain it needs and asserts agreement with
`benchmarks/x08/reference.json`. JSON keys are cited below as `[vs1: drum.wrong_T]`.

## 1. Authority and scope

- **Scope.** The certificate of a v2-compiled run (`verify/v2_certificate.py`, checks (1) to (8), and the routing
  discovery R3): what it claims about the run's state points and streams, and how each claim is checked. Not the v1
  certificate. Not the solver's flash: FL1 (`docs/briefs/LINE07-FL1.md`) changes how the solver finds a PH state, this
  document how the verifier judges one.
- **Consistent with:** ADR 0063 D8 (fresh composition, no shared cache), ADR 0064 D1 (the fixed-set equations, τ_β,
  τ_comp), D2 (the trial set `F5-trials-v1`), D7 (the verifier imports nothing of `phase/`), ADR 0065 D6, D9, D11,
  ADR 0080 D2.3, D2.8, D2.9, D7.8. Where it changes what those sections say, ADR 0081 amends them by pointer and says so.
- **Rejected before this document (not reopened):** sharing any cache between solver and verifier; dropping the
  stability check; trusting the solver's phase set.

## 2. Facts (measured; sources)

| Fact | Value | Source |
| --- | --- | --- |
| F5 cold profile at wp/RR f7952f53 | `certify` 33.0 s of 44.7 s; PR `evaluate` 16 959 calls at 2.2 ms | `docs/derivations/F5-perf-hypotheses.md`, Test 1 |
| Discovery in the verifier | drum PH re-flashed twice, 44 TP flashes each (`compiled_checks`, `point_checks`); `stream_point:V`, `:L` 33 each, `:H` 2, `:I` 5 | same, Test 2 |
| Why 33 per outlet | every outlet of an equilibrium stage is saturated: the PH bracket closes on a phase-set change (H7) | same, Test 2 |
| A saturated outlet's re-flash has already failed on roundoff | R134a `std.flash`: ṁĥ one ulp below Ḣ_V,σ admitted {VAPOR, LIQUID} with β rounded to 1.0, failing `stream_point.O1` until X08-R12 | `tests/f6/test_x08_r7_saturated_point.py` docstring |
| Today's C > 1 stability row | `local`: active phases as trials only, "no search of its own"; the global evidence comes from the fresh rediscovery | `verify/phase_check.py` docstring |
| Today's check (2) | fresh rediscovery's point values bitwise equal to the solver's; a solver-only algorithm change fails it on one float | `v2_certificate.py:326`; codex F5-REV-1 finding 2 |
| T₃ of the code against the reference | code bracket [335.16777551776613, 335.16777551794803] K; reference 335.16777575300861 K: 7.0e-10 relative | Test 2; `[vs1: drum.T3]` |
| τ_E at F5 | 0.03513054025519541 W | `tests/x08/test_decanter.py` pin (X08-WO3, A22) |

## 3. What the certificate claims

A VERIFIED v2 certificate asserts, for the run's state x:

- **C1 Equations.** Every compiled row r_k(x, y(x)) is within its tolerance, where y are the state-point outputs.
- **C2 Equilibrium points.** At every non-dormant state point with inputs (n, a, b) (spec (a, b) = (h, P), (s, P) or
  (T, P)), its phase state is **the** equilibrium at those inputs: the global Gibbs minimum at its (T, P), with the spec
  satisfied.
- **C3 Streams.** Every flowing connection's (n, ĥ, P) has a derived equilibrium state inside the method's domain, and
  the derived state the certificate reports (T, phase set, amounts) is that state.
- **C4 Balances** per unit and overall (checks (3), (4)); **C5 Regularity** of the fresh Jacobian (check (8));
  **C6 Recomposition:** a fresh composition from the data lock is the same function as the solver's (E-F4-8, check (2)).

C1, C4 and C5 already cost a residual and Jacobian evaluation. The cost is in C2, C3 and C6, which today are
established by re-solving (rediscovery). The rest of this document replaces re-solving by checking.

## 4. The uniqueness argument

### 4.1 Setting and premises

Fixed P and amounts n (C components with n_i > 0). A *configuration* κ is a set of phases with fixed amounts n_j,i
(Σ_j n_j = n) on fixed roots; G_κ(T) its Gibbs energy at (T, P). Premises:

- **(M1) Thermal stability:** each configuration's C_p,κ = Σ_j n_j c_p,j > 0 on the method's temperature domain.
- **(M2) Existence:** at each T in the domain the global minimum G_eq(T) = min_κ G_κ(T) is attained.
- **(M3) Lever regularity** at π = C + 1: the (C + 1) × π matrix of the phases' compositions and molar enthalpies has
  full column rank.

For F5's method (PR, ideal-gas c_p > 0, Soave α with κ > 0, k_ij ≤ 1) M1 holds on mechanically stable roots:
α^(1/2) = 1 + κ(1 − √(T/T_c)) is affine in √T with negative slope, so each (α_i α_j)^(1/2) and hence a_m(T) has a
positive second T-derivative; C_v^res = T a_m″/(2√2 b) · ln((Z + (1+√2)B)/(Z + (1−√2)B)) ≥ 0, and C_p > C_v > 0 where
(∂P/∂v)_T < 0. The generator asserts a_m″ > 0, (∂P/∂v)_T < 0 and c_p > 0 at the three drum phases
`[vs1: drum.premises]` (c_p = 121.59, 189.18, 80.889 J/(mol K) for V, L1, L2). M3 holds at the drum: the scaled lever
matrix has cond_∞ = 8.787 `[vs1: drum.lever_cond_inf_scaled]`. **M1 and M3 are checked at the registered states only,
never by the verifier at run time** (§9).

### 4.2 Lemma 1 (one plane for all phases; Baker, Pierce and Luks 1982)

At equilibrium the chemical potentials are equal across phases, so d_i = ln x_j,i + ln φ_j,i(T, P, x_j) is the same
for every phase j: one tangent plane. The configuration is the global G minimum at (T, P) **iff** the tangent-plane
distance tm(w) = Σ_i w_i (ln w_i + ln φ_i(w) − d_i) ≥ 0 for every trial composition w on every root. Hence **one global
search decides the stability of all phases at once, against any one of them as reference.** At F5's drum the three
planes agree to 1e-40, and tm(x_j) = 0 at each phase `[vs1: drum.phases.*.d]`.

### 4.3 Lemma 2 (a witness need not be stationary)

With W = s·w, Σ w = 1, Michelsen's modified distance is tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(w) − d_i − 1)
= 1 + s(tm(w) + ln s − 1). Its minimum over s > 0 is at s = e^(−tm(w)) and equals 1 − e^(−tm(w)). So
tm*(W) ≥ 1 − e^(−tm(w)), and **tm*(W) < 0 at any W implies tm(w) < 0**: the configuration is not the global minimum.
So a search that stops at an iteration cap with tm* < −τ_tm has still found a witness; stability, by contrast, needs
every search to end at a stationary point or a trivial solution. (ADR 0081 D4.1 runs each start to its end, so the
reported value does not depend on where a witness was first seen.)

### 4.4 Lemma 3 (the equilibrium enthalpy is strictly increasing in T)

For a fixed configuration, d²G_κ/dT² = −C_p,κ/T < 0 (M1): G_κ is strictly concave. A minimum of strictly concave
functions is strictly concave, so G_eq is strictly concave (M2), S_eq = −G_eq′ (one-sided where G_eq has kinks) is
strictly increasing, and since dG_eq = −S_eq dT, dH_eq = d(G_eq + T S_eq) = T dS_eq > 0 as a measure. **H_eq(T) is
strictly increasing.** Where a phase appears or vanishes at zero amount (a dew, bubble or LLE boundary, π ≤ C at fixed
P) G_eq is C¹ and H_eq is continuous with a kink in slope. Where π = C + 1 phases coexist at fixed P (an invariant
point) G_eq has a kink and H_eq jumps by ΔH = T ΔS, the whole three-phase interval (FL1's derivation §2.1 states the
same). At F5 H_eq jumps at T₃ from H₋ = −3 170 052.68 W
(L1 + L2) to H₊ = −781 892.73 W (V + L2), and the drum's target H_D = −2 527 774.27 W lies inside it, at 0.269 of the
jump `[vs1: drum.H_minus_W, H_plus_W, H_D_W]` (H6's fact, now asserted). FL1's separately written chain gives the
same H₋/n, H₊/n and position θ; the generator asserts agreement to 1e-30 with `fl1_reference.json` `jump.drum`.

### 4.5 Theorem (checking a claim is equivalent to re-flashing)

*Let a claimed state at (T_c, P) with phases j satisfy (a) Σ_j n_j = n, n_j ≥ 0; (b) equal ln f across phases;
(c) Σ_j n_j h_j(T_c, P, x_j) = H; (d) tm(w) ≥ 0 for all w. Under M1 to M3 it is the unique (P, H, n) equilibrium,
which is what a correct re-flash from (P, h) returns.*

*Proof.* (a), (b) make the claim a stationary configuration at (T_c, P); (d) and Lemma 1 make it the global minimum
there, so H ∈ [H_eq(T_c−), H_eq(T_c+)] by (c). By Lemma 3 at most one T satisfies that, so T_c = T*. At T* the global
minimisers form the convex set of lever combinations of the coexisting phases; (c) selects one, uniquely by M3. ∎

The same argument read through Michelsen's state-function formulation: Φ(T) = (G_eq(T) − H)/T has
Φ′(T) = (H − H_eq(T))/T², which changes sign exactly once (Lemma 3), so the PH solution is the unique maximiser of Φ
(Michelsen 1999, cited from memory, see §11). FL1's derivation §2.4 proves the existence half independently, by
Legendre duality (the claim maximises S at fixed H); its concavity of S_max(H) is M1. The two derivations agree, and
FL1 §2.8 names the saturated-outlet re-flash and the face case z = y₃ as this remedy's, not its own.

### 4.6 Corollary (saturated outlets inherit the point's certificate)

A stream made of a subset S of a verified point's phases, at the point's (T, P), has the point's tangent plane: its
phases are point phases, and Lemma 1's d_i is the same. Its tm(w) is the point's function, restricted to the stream's
support, so its global stability is implied by the point's. Its (P, H_S, n_S) equilibrium is, by the Theorem applied to
the stream, the subset S at (T, P). **A routed outlet therefore needs no tangent-plane search and no flash: only the
checks that it is that subset** (its amounts and its ĥ against the routed phases). F5's three outlets are such subsets
(V, L1, L2 at T₃; the siblings lie on the plane at tm* = 0 to 1e-40, and the 53-bit floor of that tm* is 5.42e-15
`[vs1: drum.floor_53bit]`).

### 4.7 Where the equivalence fails

- **N1 Premises.** Where M1 fails (a model with C_p ≤ 0 somewhere on the path) H_eq can be non-monotone and several T
  can carry a G minimum with the given H. The check accepts any of them; a re-flash's bracket also returns one root of
  H_eq(T) = H, not necessarily the entropy maximum. Neither path is protected; the premise is the method's (§9). Where
  M3 fails the amounts are not unique; both paths return one combination.
- **N2 The search is not exhaustive.** For a method without composition-free K, (d) is established over the trial set
  (claim level `local`), on both paths. Rediscovery adds one weak piece of evidence: a second, differently started path
  (stage-wise from the feed's least-Gibbs phase). If the method admits two locally stable answers, today's signature
  comparison in check (2) shows the disagreement. That evidence is what default mode gives up and the audit (§6) keeps.
  The verifier's search starts from every phase's composition (§5.2), which already contains the starts that the
  replaced stream re-flashes used.
- **N3 A re-flash from (P, h) of a saturated stream is ill-posed in its discrete result.** At the boundary the phase set
  is a discontinuous function of h. For F5's vapour outlet, an enthalpy deficit δH condenses δH/(h_V − h_cond) mol/s at
  T₃, split into L1 and L2 with L2 fraction b = 0.19164; the re-flash's signature changes from one to three phases once
  b·δH/(h_V − h_cond) ≥ τ_β n_V, that is at **δH* = 3.35e-6 W, 1.05e4 times below τ_E** `[vs1: streams.reflash_flip]`.
  Within the tolerance at which the certificate accepts the routed enthalpy row, the re-flash's phase set is decided by
  the sign of a residual the certificate treats as zero; the X08-R7 case (§2) hit exactly this, at one ulp. The claim
  source of §5.3 (the point's verified phases) is well defined there; the re-flash is not. **The two agree only when
  the routed enthalpy residual is below δH*.**
- **N4 No claim source.** A stream that is not a verified point's phase subset at the point's pressure (§5.3 (c)) has no
  claimed state: existence of its derived state needs a solve, and the re-flash stays for it.

### 4.8 The tolerance version

The claim passes at tolerances, not exactly, so the identified state is the equilibrium to within the rows' resolution.
At F5's drum: the equilibrium row (1e-10) resolves T to 5.28e-10 K (first phase V) or 4.53e-10 K (first phase L1 or L2);
the spec row (τ_E) resolves T to 2.57e-6 K at fixed amounts `[vs1: drum.wrong_T.*.…_resolution_K]`. The first is
6 400 times below X08 A22's 1e-8 relative (3.4e-6 K); the second alone would be comparable to it, so it is the
equilibrium row, not the spec row, that pins T. The code's own T₃ sits 2.35e-7 K from the 50-digit reference (§2): that is the
model gap, not the check's resolution, and it is why no control below builds a claim from reference floats on the
code's method (§8).

## 5. The checks

### 5.1 The claim, and why checking it is not trusting it

The **claim** of a non-dormant point is the solver's answer for its inner state at x: signature labels, T, P, and per
active slot its model, held root and component amounts. It is read once, by value, at the start of `certify`, from the
solver model's evaluation at the x handed to the verifier (the call today's check (2) already makes). After that the
verifier reads the solver only in check (2). The claim is part of the answer under test, like x; it is not a cache: no
value the verifier computes is served from it. Trusting the phase set would mean accepting it; here every component
of the claim is re-derived from fresh providers and any wrong component is refused (§8): a wrong T by the equilibrium
and spec rows, a wrong lever by the spec row, a missing or metastable phase by the stability search, an extra or
duplicated phase by the canonical rule. Because the capture reads the solver at the x given, a test that mutates x
gets the solver's claim at the mutated x, so existing mutation tests keep their meaning.

### 5.2 Per non-dormant point (C2, C6)

| Claim | Cheapest independent check | Cost per point |
| --- | --- | --- |
| balance, non-negative amounts, equal ln f, spec | `phase_check`'s rows on the claim's floats as given (no Newton step): amounts ≥ 0; Σ_j n_j,i − n_i within `KIND_TOLERANCE["molar_flow"]`; worst ln f difference ≤ 1e-10; spec within τ_E (PH) or τ_E/T (PS) | π fresh face evaluations |
| canonical signature | ADR 0064 D1's own rules: no two slots of one model within τ_comp in composition (and in ln v under FLUID); every slot's amount ≥ τ_β · Σ n; at most C slots at TP, C + 1 otherwise | none |
| global stability (Lemma 1) | one search over the plane of the first active phase holding the support: per base b ∈ {x_j, every active phase}: the start as-is on the minimum-Gibbs root, b·K, b/K; plus `near_pure[i]` once per support component; identical starts once; each on each fluid model | (3π + C_s) minimisations |
| C6 recomposition | at each claimed phase (T, P, x_j, root), every output of the fresh face equal bitwise to the solver face's at the same inputs | 2π face evaluations |
| C1, C5, R3 | the fresh model opens the point *at the claim* (its signature, seeded from its floats; no unrestricted flash, no bracket); the fixed-set solve of ADR 0064 D1 evaluates it at x, and its implicit-function derivatives feed check (8) | ≤ 2 Newton iterations |

The search's outcome per start: **witness** (final tm* < −τ_tm, also when a cap is hit; Lemma 2), **trivial** (ends
within τ_comp of an active phase on the same root, Q5.R3), **stationary** (gradient ≤ 1e-12, tm* ≥ −τ_tm),
**unconverged** (a cap without a witness). The row fails iff a witness exists; it is `unsupported(tpd_unconverged)` iff a
start is unconverged and none is a witness; ADR 0064 D7's `near_critical` and `near_spinodal` stay; otherwise it passes
at claim level `local` (`exact` where the face declares composition-free K, as now), with the limitation text unchanged.
At π = 1 the bases reduce to the solver's own trial set. The as-is start reproduces today's local test (a held
metastable root shows) and the per-phase bases contain the starts the replaced stream re-flashes used. F5: 11 starts at
the drum (π = 3, C_s = 2), 8 at the feed point (π = 2) `[vs1: starts]`.

### 5.3 Per flowing connection (C3)

The derived state's **source**, in order:

- **(a) point-bound:** a non-dormant point of the producer side whose amount inputs are the connection's amount
  variables, at a P bitwise equal to the connection's: the derived state is that point's verified claim (F5's feed `I`);
- **(b) routed:** the connection is a routed port (ADR 0065 D9) of a point at a P bitwise equal to the connection's:
  the derived state is the routed phases at the point's (T, P) (F5's `V`, `L`, `H`);
- **(c) otherwise:** today's PH re-flash on the fresh model (N4).

For (a) and (b) the rows are: per component |n_c − Σ_{j∈port} n_j,c| ≤ `KIND_TOLERANCE["molar_flow"]`;
|ṁĥ − Σ_{j∈port} n_j h_j| ≤ τ_E of the producer unit; T in the method's domain. No search (Corollary 4.6). Results:
`stream_point_refused(<c>)` when the source point has no accepted claim through a refusal, or (c)'s re-flash is
refused (E-F6-22 unchanged); `stream_point_inconsistent(<c>, <n|h>)` when a row exceeds its tolerance; else pass. Today
a stream with a wrong ĥ passes `stream_point` (the re-flash finds some state at the wrong ĥ); with (a) and (b) it fails.

### 5.4 Cost at F5

Per run in default mode: 10 face evaluations for C6, about 6 for the claim-opened evaluations and their derivatives,
5 for the point rows, and 19 minimisations. With the search's caps (30 substitution plus 30 Newton steps per start) the
worst case is 19 × 60 + 21 ≈ 1 160 PR evaluations; at the 5 to 20 steps a converging start typically takes, about
150 to 400. Today's verifier makes roughly 1.5e4 (33.0 s at 2.2 ms, an inference the build lane replaces by a count).
At 2.2 ms per evaluation the verifier drops from 33 s to under 1 s on F5, below the solve with or without FL1; the
per-evaluation factor (K1) applies on top. Budget registered in ADR 0081: ≤ 1 500 evaluations under `certify`.

## 6. Independence: kept, lost, gained; the audit

- **Kept.** Data independence (fresh composition from the data lock); state independence (no solver cache, no solver
  object read except the claim capture and check (2)); the verifier's judgement code imports nothing of `phase/`
  (`phase_check`, `tangent_plane`, and the new search).
- **Lost in default mode.** (i) The second, differently started discovery path (N2). (ii) The certificate's implicit
  assertion that a fresh run of the solver's discovery from x reproduces its set: that is a same-algorithm determinism
  property, which ADR 0080 D2.1, D2.9 and F0 M7 (replay) keep.
- **Gained.** The stability judgement at C > 1 becomes a real trial-set search in independent code (today it is the
  solver's own code, freshly instanced, plus a local test). Check (2) stops depending on the discovery path, so a
  solver algorithm change (FL1) no longer fails it for a last-bit difference while the state is still judged in full.
  A stream with a wrong ĥ is refused. Saturated outlets get a well-defined derived state (N3).
- **The audit keeps rediscovery.** `audit=True` adds, per non-dormant point, the unrestricted flash at x on a third
  fresh composition, compared with the claim (signature equal, T within 1e-9 relative, slot amounts within
  `KIND_TOLERANCE["molar_flow"]`), and per (a)/(b) stream today's re-flash, compared with the derived state. It runs on
  request, in two CI tests (F5 cold and FB-04) so the path cannot rot, and once per release candidate over every
  v2-compiled end-to-end case of the corpus. It never runs automatically on a near-threshold value: every saturated
  outlet has tm* = 0 at its siblings, so such a trigger would bring the old cost back. An audit disagreement is a STOP
  to the design lane: by the Theorem it means either the search missed a witness or a premise failed (N1, N2), or N3's
  flip occurred.

The 1e-9 relative T band of the audit: the two paths solve the same equations to the fixed-set stop criterion
(‖r‖₂ ≤ 1e-13); the equilibrium row's T resolution at F5 is 5e-10 K = 1.6e-12 relative (§4.8), so 1e-9 is about 600
times above the converged difference and 10 times below X08 A22's 1e-8.

## 7. Tolerances (each above its floor, below the smallest error worth catching)

| Row | Tolerance | Measured floor | Smallest error worth catching, and margin |
| --- | --- | --- | --- |
| equilibrium | 1e-10 (ADR 0064 D1, O-2) | 6.16e-15 at 53 bits at the drum `[vs1: drum.floor_53bit]`; x08 `--floor` 5.33e-15 | a T error of 1e-4 K gives 1.89e-5 to 2.21e-5, 1.9e5 above it; resolution 5e-10 K |
| spec | τ_E = 0.03513 W (A22 pin) | the converged run's own spec residual (to be quoted by the build lane; no floor claimed here) | 1e-4 K gives 1.366 W (39 τ_E); the lever control is 100 τ_E by construction |
| stability | τ_tm = 1e-8 (ADR 0064 Q5) | sibling tm* at 53 bits 5.42e-15 (5.4e-7 of τ_tm) | metastable witnesses −2.61, −23.5, −0.0677 `[vs1: metastable]`, ≥ 6.8e6 τ_tm |
| canonical | τ_β = 1e-12, τ_comp (ADR 0064 D1) | amount fractions are exact ratios | fractions 3e-12 and 3e-13, a factor 3 either side; both hold the equilibrium row below 2e-11 `[vs1: canonical]` |
| stream n, ĥ | molar flow kind; τ_E | as the routed rows | ĥ shifted by 100 τ_E/ṁ fails, by 0.01 τ_E/ṁ passes `[vs1: streams.wrong_h]` |
| audit T | 1e-9 relative | ≤ 1.6e-12 relative (§6) | 10 below A22's 1e-8 |

The ±1 % and 1e-3 relative bands of ADR 0081's controls compare the code's response with the reference's response to
the same perturbation: the code-to-reference gap is 7e-10 relative in T₃ and ≤ 1e-8 in compositions (E-F5-4), which
moves a response by about 1e-6 relative; a dropped term, a permuted phase or a wrong reference phase changes it by
16 % or more (the first-phase table `[vs1: drum.wrong_T.*.equilibrium_row_by_first_phase]` differs by 16.6 % between
V and the liquids, so a test that names the wrong first phase fails the 1 % band).

## 8. Registered states and why each is in the list

| State | Why it is here | Keys |
| --- | --- | --- |
| F5 drum, three phases at T₃ | the invariant point where the re-flash bisects (H6); the claim must pass; one plane (Lemma 1), a landscape with exactly three stationary points, all at tm* = 0, and tm > 0 at both pure-component ends (0.00189, 2.25e-18) | `drum.*` |
| F5 outlets V, L, H at T₃ | saturated (H7); the Corollary's subject; the re-flash is ill-posed there (N3) | `streams.outlets`, `streams.reflash_flip` |
| drum with T ± 1e-4 K | a wrong claimed state where only T-dependent rows may move: the balance and amounts rows stay bitwise, so a dropped term shows | `drum.wrong_T` |
| drum with the lever shifted along the composition null vector v | balance and ln f unchanged, so the spec row alone must catch it (π = C + 1 is where only the spec fixes the amounts) | `drum.wrong_lever` |
| drum's (P, H_D) as superheated L1 + L2 at T_m = 377.544 K | a metastable claimed phase set at the PH point itself: equilibrium, balance and spec hold, only stability may refuse (one stationary point with tm* = −2.6055 at w_W = 0.305, a vapour; both slots also hold roots that are not minimum-Gibbs at their composition, so the as-is starts witness too: −0.963, −0.108) | `metastable.drum_LL` |
| PR, 300 K, one hexane-rich liquid at z_W = 0.0099 | metastable at π = 1 on F5's method (binodal 3.93e-4 < z_W < spinodal 0.249, ∂ln f_W/∂ln x_W > 0): the near-pure start must find the water witness (tm* = −23.49) | `metastable.pr_tp_single_liquid` |
| MG (`split`), 300 K, one liquid at z_A = 0.25 | the same on the other method family and code path, closed-form spinodal 0.29588 (witness −0.06774 at w_A = 0.8639; vapour tm* = +0.640, so the vapour model must not witness) | `metastable.mg_tp_single_liquid` |
| V at T₃ with an incipient L2 slot of fraction 3e-12 and 3e-13 | the canonical rule alone decides (both hold ln f within 2e-11) | `canonical` |
| stream V with ĥ + 100 τ_E/ṁ and + 0.01 τ_E/ṁ | wrong h refused; the sub-threshold twin shows the row is not failing for another reason | `streams.wrong_h` |

No control is built from the reference's floats on the code's method: the 7e-10 gap would fail the 1e-10 equilibrium
row for the wrong reason. Controls perturb the run's own claim, or are built on the method by its own fixed-set solve
from a registered start; the reference supplies the expected response.

## 9. What this does not establish

- **Not a proof of global stability** beyond the trial set: claim level `local` stays for methods without
  composition-free K, and the limitation text stays.
- **Not the premises at run time.** M1 (C_p > 0) and M3 (lever regularity) are asserted at the registered states by
  the generator, not checked by the verifier on other runs. A method that violates M1 can have non-unique PH solutions
  that neither the claim check nor a re-flash detects (N1).
- **Not the provider's correctness.** The verifier evaluates the same provider code on a fresh composition; E-F4 and
  E-F5 test that code against references.
- **Not validation.** F5's PR parameters and k_ij are synthetic; MG is synthetic. These are numerical-verification
  fixtures, not empirical validation of any fluid.
- **Not streams without a source** (§5.3 (c)): they keep the re-flash and its ill-posedness at saturation.
- **Not solver speed, and not FL1's design.** The cost figures are the verifier's on F5.
- **Not replay identity of certificates.** Certificate floats move under ADR 0080 D4 (relaxed); only (id, result) and
  the status are kept exact.
- **The landscape scans** are exhaustive for a binary up to the logit grid's resolution (0.25 in ln(w_W/w_H) over
  ±60); two stationary points closer than one grid step would be missed. They are references for expected outcomes,
  not part of the verifier.

## 10. Open questions (each with a default; work proceeds on it)

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| VS1-Q1 | Audit cadence | needs the user's preference | CI on F5 cold and FB-04; every RC over the corpus; never automatic |
| VS1-Q2 | Today's PR `evaluate` count under `certify` on F5 cold (the 1.5e4 above is inferred) | needs a fact: count mode at the VS1 base | the 1 500 budget stands; a measured VS1 count above it is a finding that amends ADR 0081, never a raised bound |
| VS1-Q3 | Is each routed outlet's P bitwise equal to its point's P at F5's and FB-04's roots? | needs a fact: compare the floats | yes (a unit-coefficient linear row); if not, ADR 0081 is amended to a pressure tolerance, not a silent fall to (c) |
| VS1-Q4 | Can the method's fixed-set solve hold both liquid roots at the metastable drum state? | needs a fact: the build lane tries it | yes from the registered start; else a test-only Newton on the face; the expectation is unchanged |
| VS1-Q5 | FL1's ADR 0064 Amendment 4 (1227f2a1) keeps today's `v2_certificate.py:326` exact by construction (both sides run the amended flash); ADR 0081 D3 replaces that check by the face-level comparison | needs the orchestrator's preference on the wording only | compatible in either merge order (FL1.A14's `state_point.decanter#drum` value 0.0 holds under both); no edit to either text; after VS1 merges, ADR 0081 D3 governs `:326` |
| VS1-Q6 | Does the stronger search change any corpus (id, result)? | needs a fact: E-VS1-2 | none; a change is a STOP to the design lane (a found witness is a solver defect), never a re-pin |
| VS1-Q7 | Add the overall composition z as a search base | needs the user's preference | no: z is not a phase, and the per-phase bases already contain every start the replaced re-flashes used |
| VS1-Q8 | The code-to-reference response gap at the controls | needs a fact: the build lane quotes unperturbed and perturbed row values | ≤ 1e-6 relative; a larger gap is a finding against the bands, which are then amended here |
| VS1-Q9 | Does any replay path re-run `certify` on a v2 bundle without the solver model? | needs a fact: grep the replay mode | no; if yes, the claim capture reads the bundle's state and the work order says so |
| VS1-Q10 | The search's caps (30 + 30) | needs a fact: F5's and the corpus's starts converge within them | the caps stand; a capped start without a witness is `unsupported(tpd_unconverged)`, never a pass |

## 11. Citations (from memory; not checked against the texts in this session)

Baker, Pierce and Luks, SPE Journal 22 (1982) 731-742 (the tangent-plane criterion; one plane at equilibrium).
Michelsen, Fluid Phase Equilibria 9 (1982) 1-19 and 21-40 (stability analysis; the modified tm* and its
stationary points; the flash). Michelsen, Fluid Phase Equilibria 33 (1987) 13-27 (multiphase isenthalpic and
isentropic flash). Michelsen, Fluid Phase Equilibria 158-160 (1999) 617-626 (state-function based flash
specifications; the PH problem as a maximisation over T). Michelsen and Mollerup, *Thermodynamic Models: Fundamentals
and Computational Aspects*, 2nd ed. (2007). Lemmas 2 and 3 and the Theorem are proved here and do not depend on the
citations.
