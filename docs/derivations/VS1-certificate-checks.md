# VS1: what the certificate must establish, and the cheapest independent checks that establish it

**Status:** proposed (design lane, `specifier`, LINE07-VS1; brief `docs/briefs/LINE07-VS1.md`), 2026-12-15. It is the
mathematical authority of the proposed **ADR 0081** (`docs/adr/0081-VS1-verifier-checks-claims.md`), which carries the
decisions, the numbered exit tests and the work orders. Nothing here binds before ADR 0081 is Accepted on a signed card.
**Amended in place by the fix round of 2026-12-16** (LINE07-VS1-FIX; the item list and where each landed is ADR 0081's
"Fix round (2026-12-16)"; log `docs/VS1_DECISIONS.md`): §2, §3, §4.1, §4.4 to §4.8, §5, §6, §7, §8, §9, §10.
**Reference values:** `docs/derivations/scripts/vs1_reference.json`, written by
`docs/derivations/scripts/vs1_reference.py` (mpmath at 50 and 60 digits, agreeing to 1e-30; 127 asserted claims;
`--check` regenerates and compares byte for byte). It reuses the independent models of
`docs/derivations/scripts/x08_reference.py`, recomputes the X08 chain it needs and asserts agreement with
`benchmarks/x08/reference.json`, with FL1's chain (`fl1_reference.json`) and with STAB1's (`stab1_reference.json`, the
WH-340 witness to 1e-30). JSON keys are cited below as `[vs1: drum.wrong_T]`, STAB1's as `[stab1: …]`. The trial set
is ADR 0064 Amendment 5 (F5-trials-v2; STAB1, `docs/derivations/STAB1-trial-coverage.md`), cited, not restated.

## 1. Authority and scope

- **Scope.** The certificate of a v2-compiled run (`verify/v2_certificate.py`, checks (1) to (8), and the routing
  discovery R3): what it claims about the run's state points and streams, and how each claim is checked. Not the v1
  certificate. Not the solver's flash: FL1 (`docs/briefs/LINE07-FL1.md`) changes how the solver finds a PH state, this
  document how the verifier judges one.
- **Consistent with:** ADR 0063 D8 (fresh composition, no shared cache), ADR 0064 D1 (the fixed-set equations, τ_β,
  τ_comp), D2 (the trial set `F5-trials-v1`) and Amendment 5 (`F5-trials-v2`: 64-l, 64-m, 64-n), D7 (the verifier imports nothing of `phase/`), ADR 0065 D6, D9, D11,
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
| The solved drum T₃ against the reference (fix round; corrects the draft's row) | 335.1677757530086 K (17 digits 335.16777575300864), reference 335.16777575300861 K: −3.0e-17 relative, within one ulp (5.7e-14 K). The draft's [335.16777551776613, 335.16777551794803] K was the parent re-flash's PH bisection bracket, not a solved T | codex VS1-CHK item 3; this round's probe (`tests/x08/test_decanter.py` fixture, f7952f53, 42.6 s); `[vs1: drum.T3]` |
| The parent's re-flashed stream T at f7952f53 | V and L 335.1677757530086 K (the drum's bitwise), H 335.1677757530084 K (2 ulps below), I 300.00000000000006 K | same probe |
| τ_E at F5 | 0.03513054025519541 W | `tests/x08/test_decanter.py` pin (X08-WO3, A22) |

## 3. What the certificate claims

A VERIFIED v2 certificate asserts, for the run's state x:

- **C1 Equations.** Every compiled row r_k(x, y(x)) is within its tolerance, where y are the state-point outputs.
- **C2 Equilibrium points.** At every non-dormant state point with inputs (n, a, b) (spec (a, b) = (h, P), (s, P) or
  (T, P)), its phase state is **the** equilibrium at those inputs: the global Gibbs minimum at its (T, P), with the spec
  satisfied.
- **C3 Streams.** Every flowing connection's (n, ĥ, P) has a derived equilibrium state inside the method's domain, and
  the derived state the certificate reports (T, phase set, amounts) is that state.

C2 and C3 as written are the **exact** statements (§4.5, §4.6). What a VERIFIED certificate establishes is weaker in
two stated ways (fix round, codex VS1-CHK item 3): the rows hold within their tolerances, so the state is identified
to their resolution (§4.8); and condition (d) of the Theorem is established over a finite, local trial search (claim
level `local`, §4.7 N2), so C2 holds "to the extent of the search". C3's derived state is the routed subset by
definition, exact in amounts only to the bound of §4.8.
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
- **(M3) Contact injectivity** (fix round; the draft's "lever regularity at π = C + 1" was too weak, checker claim 1,
  codex VS1-CHK item 3). Let Π be the set of **every** zero-TPD contact on the claim's tangent plane at (T_c, P): each
  phase (model, root, composition) with tm = 0, whether claimed or not (a sibling phase at zero amount counts). The
  global minimisers at (T_c, P, n) are the lever vectors β ≥ 0 over Π with X β = n (X the compositions as columns).
  M3: the map β ↦ (X β, h·β) is injective on that feasible set. A sufficient condition is full column rank of the
  (C + 1) × |Π| matrix [X; h] (so |Π| ≤ C + 1). It fails, for example, for two distinct contacts with equal
  composition and equal molar enthalpy (codex's binary example): M3 restricted to the claimed phases is then vacuous
  and the split is indeterminate even with C_p > 0.

For F5's method (PR, ideal-gas c_p > 0, Soave α with κ > 0, k_ij ≤ 1) M1 holds on mechanically stable roots:
α^(1/2) = 1 + κ(1 − √(T/T_c)) is affine in √T with negative slope, so each (α_i α_j)^(1/2) and hence a_m(T) has a
positive second T-derivative; C_v^res = T a_m″/(2√2 b) · ln((Z + (1+√2)B)/(Z + (1−√2)B)) ≥ 0, and C_p > C_v > 0 where
(∂P/∂v)_T < 0, **provided C_v^ig = c_p^ig − R > 0** (C_v = C_v^ig + C_v^res; checker claim 1). F5's c_p^ig are 4R
(W) and 17R (H), so M1 holds on F5 globally; the generator asserts c_p^ig > R, and a_m″ > 0, (∂P/∂v)_T < 0 and c_p > 0
at the three drum phases `[vs1: drum.premises]` (c_p = 121.59, 189.18, 80.889 J/(mol K) for V, L1, L2). M3 holds at
the drum: the landscape scan finds exactly three zero-TPD contacts, the claimed V, L1, L2, and no other stationary
point (§4.2, `[vs1: drum.stationary_points]`), and their scaled [X; h] matrix has cond_∞ = 8.787
`[vs1: drum.lever_cond_inf_scaled]`; the generator asserts the conjunction. **M1 and M3 are checked at the registered
states only, never by the verifier at run time** (§9).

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
strictly increasing**, jumps allowed. By Danskin's theorem G_eq is differentiable at T exactly where every global
minimiser at T has the same S (equivalently the same H, since G is common), and has a kink, with H_eq jumping by
ΔH = T ΔS, where the minimisers' H differ. Generically (fixed P) that happens where π = C + 1 phases coexist, an
invariant point, and the jump is the whole three-phase interval (FL1's derivation §2.1 states the same). It also
happens at lower π under a degeneracy: at an azeotropic z of a binary two phases of composition z coexist at one T
only, and H_eq jumps at π = 2 = C (fix round; the draft's "π ≤ C ⇒ H_eq continuous" was false there, checker claim 1).
Where a phase appears or vanishes at zero amount with a unique minimiser (a dew, bubble or LLE boundary) H_eq is
continuous with a kink in slope. The Theorem below needs only the monotonicity, not continuity. At F5 H_eq jumps at T₃ from H₋ = −3 170 052.68 W
(L1 + L2) to H₊ = −781 892.73 W (V + L2), and the drum's target H_D = −2 527 774.27 W lies inside it, at 0.269 of the
jump `[vs1: drum.H_minus_W, H_plus_W, H_D_W]` (H6's fact, now asserted). FL1's separately written chain gives the
same H₋/n, H₊/n and position θ; the generator asserts agreement to 1e-30 with `fl1_reference.json` `jump.drum`.

### 4.5 Theorem (checking a claim is equivalent to re-flashing)

*Let a claimed state at (T_c, P) with phases j satisfy (a) Σ_j n_j = n, n_j ≥ 0; (b) equal ln f across phases;
(c) Σ_j n_j h_j(T_c, P, x_j) = H; (d) tm(w) ≥ 0 for **all** w on every root of every candidate model. Under M1, M2 and
M3 (contact injectivity over every zero-TPD contact at T_c, §4.1) it is the unique (P, H, n) equilibrium, which is what
a correct re-flash from (P, h) returns.* (Restricted by the fix round: the draft required M3 at the claimed phases
only, at π = C + 1.)

*Proof.* (a), (b) make the claim a stationary configuration at (T_c, P); (d) and Lemma 1 make it the global minimum
there, so H ∈ [H_eq(T_c−), H_eq(T_c+)] by (c). By Lemma 3 at most one T satisfies that, so T_c = T*. At T* the global
minimisers are the feasible lever vectors over the contact set Π of §4.1 (every phase on the plane with tm = 0, not
only the claimed ones); (c) selects one, and M3 makes it unique. ∎

*PS analogue.* Replace (c) by Σ_j n_j s_j(T_c, P, x_j) = S. By M1, G_eq is strictly concave, so S_eq = −G_eq′ is
strictly increasing and S fixes T* as H does. At T*, every feasible lever vector over Π has the same G (Σ_k β_k g_k =
μ·X β = μ·n on the plane), so h·β = μ·n + T* s·β: the map β ↦ (Xβ, s·β) is injective exactly when β ↦ (Xβ, h·β) is.
The same M3 makes the PS claim unique. *TP:* T is given, and the amounts are unique iff X alone is injective on the
feasible set (|Π| ≤ C with full rank); ADR 0081 D4.2's TP slot limit (C) is that rule's discrete half.

*Exact against toleranced.* The Theorem is an exact statement: (a) to (c) as equalities, (d) over all w. The verifier
establishes (a) to (c) within its row tolerances (§4.8) and (d) over a finite local search (§4.7 N2). What a VERIFIED
certificate claims is therefore the toleranced, `local` reading of C2 and C3 (§3), never the exact one.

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
checks that it is that subset** (its amounts and its ĥ against the routed phases).

*Conditions* (fix round, codex VS1-CHK item 5). The inheritance holds for a subset of a **verified** point (bound, every
row passed), at an **identical** P, under the same method, support and component convention, with the subset's
membership taken from the fresh model's routing at x, not from the claim or the solver. A point that failed or is
`unsupported` confers nothing (ADR 0081 D5's parent rule). What is inherited is the point's claim level: a `local`
point gives a `local` stream, and a restricted support (a stream lacking a component) is a face of the simplex that the
point's search did not search separately; the inheritance there rests on the exact statement, not on the search. The
enthalpy agreement is extensive (|ṁĥ − Σ n_j h_j| ≤ τ_E), so the specific error it admits grows as ṁ falls. F5's three outlets are such subsets
(V, L1, L2 at T₃; the siblings lie on the plane at tm* = 0 to 1e-40, and the 53-bit floor of that tm* is 5.42e-15
`[vs1: drum.floor_53bit]`).

### 4.7 Where the equivalence fails

- **N1 Premises.** Where M1 fails (a model with C_p ≤ 0 somewhere on the path) H_eq can be non-monotone and several T
  can carry a G minimum with the given H. The check accepts any of them; a re-flash's bracket also returns one root of
  H_eq(T) = H, not necessarily the entropy maximum. Neither path is protected; the premise is the method's (§9). Where
  M3 fails the amounts are not unique; both paths return one combination.
- **N2 The search is not exhaustive.** For a method without composition-free K, (d) is established by a finite local
  multistart (claim level `local`), on both paths. A job establishes nothing where it ends `capped`, `nonfinite` or
  `refused` without a witness: such a test is `unsupported`, never a pass (64-m; ADR 0081 D4.1), while a witness
  retained at any evaluation is decisive (Lemma 2). A well that no job's trajectory enters is missed; the narrow-basin
  double (§8) is the registered instance. Rediscovery adds one weak piece of evidence: a second, differently started
  path (stage-wise from the feed's least-Gibbs phase), with the same generators. If the method admits two locally
  stable answers, today's signature comparison in check (2) shows the disagreement. That evidence is what default mode
  gives up and the audit (§6) keeps. The verifier's search starts from every phase's composition and runs every job of
  the solver's final test (§5.2), which already contains the starts that the replaced stream re-flashes used.
- **N3 A re-flash from (P, h) of a saturated stream is ill-posed in its discrete result.** At the boundary the phase set
  is a discontinuous function of h. For F5's vapour outlet, an enthalpy deficit δH condenses δH/(h_V − h_cond) mol/s at
  T₃, split into L1 and L2 with L2 fraction b = 0.19164. The larger slot, L1 (fraction 1 − b), crosses τ_β n_V first:
  the re-flash's signature changes from one to two phases ({V, L1}) at **δH₁ = 7.95e-7 W, 4.42e4 times below τ_E**, and
  to three once b·δH/(h_V − h_cond) ≥ τ_β n_V, at **δH* = 3.35e-6 W, 1.05e4 times below τ_E**
  `[vs1: streams.reflash_flip]` (fix round: the draft said "one to three", skipping {V, L1}, checker claim 3). These
  are the reference's lever arithmetic for an exact flash; whether a given re-flash flips at them depends on its own
  bracket and stop rules, so they predict, and do not prove, a discrete flip of the solver (codex VS1-CHK item 5);
  ADR 0081 E-VS1-10.7 measures it.
  Within the tolerance at which the certificate accepts the routed enthalpy row, the re-flash's phase set is decided by
  the sign of a residual the certificate treats as zero; the X08-R7 case (§2) hit exactly this, at one ulp. The claim
  source of §5.3 (the point's verified phases) is well defined there; the re-flash is not. **The two agree only when
  the routed enthalpy deficit is below δH₁.**
- **N4 No claim source.** A stream that is not a verified point's phase subset at the point's pressure (§5.3 (c)) has no
  claimed state: existence of its derived state needs a solve, and the re-flash stays for it.

### 4.8 The tolerance version

The claim passes at tolerances, not exactly, so the identified state is the equilibrium to within the rows' resolution.
At F5's drum: the equilibrium row (1e-10) resolves T to 5.28e-10 K (first phase V) or 4.53e-10 K (first phase L1 or L2);
the spec row (τ_E) resolves T to 2.57e-6 K at fixed amounts `[vs1: drum.wrong_T.*.…_resolution_K]`. The first is
6 400 times below X08 A22's 1e-8 relative (3.4e-6 K); the second alone would be comparable to it, so it is the
equilibrium row, not the spec row, that pins T. The solved T₃ of the code agrees with the 50-digit reference to
−3.0e-17 relative, within one ulp (§2; fix round: the draft's 2.35e-7 K was the parent re-flash's bisection bracket,
codex VS1-CHK item 3). The fixed-set stop criterion (‖r‖₂ ≤ 1e-13) bounds the solved T's error by 1e-13 × 5.28e-10 K /
1e-10 = 5.3e-13 K (1.6e-15 relative).

For a routed stream the amounts are pinned only to the energy row: an extensive deficit up to τ_E is a condensate of up
to τ_E/(h_V − h_cond) = **1.094e-6 mol/s** at F5's V, 35.3 times the molar-flow tolerance 3.1e-8
`[vs1: streams.reflash_flip.condensate_bound_mol_per_s]` (checker claim 2). The drum's lever split is resolved by its
spec row to the same bound. The derived phase set of a routed stream is therefore the point's subset **by definition**,
and its amounts are exact only to that bound; it is not a claim that the stream's own (n, ĥ) re-flash has that set
(N3).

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

**Binding** (fix round; VERIFY-1, codex VS1-CHK item 1). A claim is a copy, and a copy can disagree with x: codex
showed `_judge` giving the same six results for a PhasePoint with T + 1 K or P + 1000 Pa as for the true one, and D3
compares faces at equal inputs, so it cannot see this either. Today's shipped path is not exposed (it builds the
PhasePoint from the verifier's own model output and x, `v2_certificate.py:883-901`); a claim read from the solver is.
So before any evaluation everything the claim must share with x is derived from x and the fresh composition alone (P,
T at TP, the support, the component order, the spec target, the models and root ranges), and the claim is refused,
`claim_unbound(<cause>)`, when it is non-finite or disagrees (ADR 0081 D1.1, seven causes in a fixed order). A wrong
T at PH is not a binding failure (T is the PH unknown): the equilibrium and spec rows refuse it (E-VS1-4).

**One state** (fix round, codex VS1-CHK item 2). The fresh model evaluates the point at the claim itself: no Newton
step at x, every output a fresh face evaluation at the claim's (T, P, x_j, root). The rows of check (5), the residuals,
the regularity check and R3 then judge the same state, and a wrong claim cannot be repaired by a refinement before the
residual rows see it. The draft's "fixed-set solve from the seed" judged two states (the claim, and its Newton
neighbour) and would have needed a drift bound between them.

### 5.2 Per non-dormant point (C2, C6)

| Claim | Cheapest independent check | Cost per point |
| --- | --- | --- |
| balance, non-negative amounts, equal ln f, spec | `phase_check`'s rows on the claim's floats as given (no Newton step): amounts ≥ 0; Σ_j n_j,i − n_i within `KIND_TOLERANCE["molar_flow"]`; worst ln f difference ≤ 1e-10; spec within τ_E (PH) or τ_E/T (PS) | π fresh face evaluations |
| canonical signature | ADR 0064 D1's own rules: no two slots of one model within τ_comp in composition (and in ln v under FLUID); every slot's amount ≥ τ_β · Σ n; at most C slots at TP, C + 1 otherwise | none |
| binding (fix round) | P, T at TP, support, component order, models, roots and labels derived from x and the fresh composition; the claim must agree (ADR 0081 D1.1) | none (comparisons) |
| global stability (Lemma 1) | Amendment 5's rules (64-l, 64-m, 64-n) on a superset of the solver's final-test jobs, no skip, over the plane of the first active phase holding the support: per base b ∈ {x_j, every active phase}: `as_is` on the least-Gibbs root, b·K, b/K; then `near_pure[i]` per support component; then `ideal_vapour` (exp(d), largest root) on a `single` face with R ≥ 2; merged only if identical in model, root policy and W; each on each candidate fluid model; witness retention at every evaluation | (3π + C_s + 1) jobs on a `single` cubic, ≤ 60 evaluations each |
| C6 recomposition | at each claimed phase (T, P, x_j, root), every output of the fresh face equal bitwise to the solver face's at the same inputs | 2π face evaluations |
| C1, C5, R3 | the fresh model opens the point *at the claim* and evaluates it there (no unrestricted flash, no bracket, no Newton step at x); its implicit-function rows at the claim feed check (8) | π face evaluations |

The search's outcome per job follows Amendment 5 (fix round; the draft's four outcomes are replaced): a terminal class
in 64-l's priority (`refused`, `nonfinite`, `trivial`, `superseded`, `stationary`, `capped`) and, kept apart, a witness
record when any evaluation of the job, iterate or line-search point, scores below −τ_tm on its reporting root (Lemma 2:
a witness need not be stationary or final). The row: `fail` iff a witness is retained; `near_critical`, `near_spinodal`
by ADR 0064 D7; `unsupported(tpd_unconverged(<job>))` iff a job ended `capped` or `nonfinite` (64-m's
`trial_search_incomplete`); `unsupported(tpd_unanswered(<model>))` iff a candidate model has no answered job (64-m's
`trial_search_refused`); else `pass` at claim level `local` (`exact` where the face declares composition-free K, with
today's closed-form check of the inactive models), the limitation text unchanged. No skip rule: the verifier's extra
starts could retain a witness or trigger an end where the solver would still run `ideal_vapour`, so a skipping
verifier would not contain the solver's search (STAB1 §10). At π = 1 the jobs are the solver's own plus `as_is`. The
as-is start reproduces today's local test (a held metastable root shows) and the per-phase bases contain the starts the
replaced stream re-flashes used. F5: 12 jobs at the drum (π = 3, C_s = 2), 9 at the feed point (π = 2), pairwise
distinct (logit gap > 1e-3, so no merge) `[vs1: starts, start_jobs]`; the audit's base z adds 3 at each
`[vs1: starts_audit]`.

### 5.3 Per flowing connection (C3)

The derived state's **source**, in order:

- **(a) point-bound:** a non-dormant point of the producer side whose amount inputs are the connection's amount
  variables, at a P bitwise equal to the connection's: the derived state is that point's verified claim (F5's feed `I`);
- **(b) routed:** the connection is a routed port (ADR 0065 D9) of a point at a P bitwise equal to the connection's:
  the derived state is the routed phases at the point's (T, P) (F5's `V`, `L`, `H`);
- **(c) otherwise:** today's PH re-flash on the fresh model (N4).

For (a) and (b) the rows are: per component |n_c − Σ_{j∈port} n_j,c| ≤ `KIND_TOLERANCE["molar_flow"]`;
|ṁĥ − Σ_{j∈port} n_j h_j| ≤ τ_E of the producer unit (extensive, §4.6); T in the method's domain. No search (Corollary
4.6). (a) and (b) need the same method as the point and a P bitwise equal; otherwise the connection is (c), recorded in
`stream_sources`. The port's membership is the fresh routing's at x; the parent must be verified, else the row is
`unsupported(stream_point_unsourced(<c>, <point>))` (fix round, codex VS1-CHK item 5). Results:
`stream_point_refused(<c>)` when the source point has no claim (a refusal at capture), or (c)'s re-flash is refused
(E-F6-22 unchanged); `stream_point_inconsistent(<c>, <n|h>)` when a row exceeds its tolerance; else pass. Today a
stream with a wrong ĥ passes `stream_point` (the re-flash finds some state at the wrong ĥ); with (a) and (b) it fails.

### 5.4 Cost at F5

Per run in default mode (recounted with F5-trials-v2 by the fix round): 10 face evaluations for C6, about 6 for the
claim-opened evaluations and their derivatives, 5 for the point rows, and 21 jobs (12 + 9). With the search's cap of 60
face evaluations per job (30 substitution plus 30 Newton steps, a line-search point counting) the worst case is
21 × 60 + 21 = 1 281 PR evaluations (asserted ≤ 1 500 by the generator); at the 5 to 20 steps a converging job
typically takes, about 130 to 440. The audit adds 6 jobs, the rediscovery flashes and re-flashes (path-dependent,
counted, not bounded) and 961 face evaluations per binary point for the scan (1 922 at F5). Today's verifier makes roughly 1.5e4 (33.0 s at 2.2 ms, an inference the build lane replaces by a count).
At 2.2 ms per evaluation the verifier drops from 33 s to under 1 s on F5, below the solve with or without FL1; the
per-evaluation factor (K1) applies on top. Budget registered in ADR 0081: ≤ 1 500 evaluations under `certify`.

## 6. Independence: kept, lost, gained; the audit

Rewritten by the fix round: the draft's claim 5 (independence) was not established (checker): its starts are seeded
from the claim, its π = 1 starts are the solver's own trial set, and the audit's rediscovery is `MaterialModel.open`,
the solver's discovery on a fresh instance (`v2_certificate.py:316-318`). Stated honestly:

- **Kept.** Data independence (fresh composition from the data lock); state independence (no solver cache, no solver
  object read except the claim capture and check (2)); the claim bound to x before it is used (§5.1); the verifier's
  judgement code imports nothing of `phase/` (`phase_check`, `tangent_plane`, `tpd_search`).
- **What default mode establishes** at the bound (T, P): (a) to (c) of the Theorem within the rows' tolerances, a
  bitwise recomposition at every claimed phase, the residuals and regularity at the claim itself, and no evaluation of
  any job of a start family **containing the solver's final-test jobs** below −τ_tm.
- **What it does not establish.** (i) Global stability (N2). (ii) Independence from the solver's generators: the same
  rules (ADR 0064 D2, 64-l) on the same plane, so a coverage defect of the generators, as STAB-1 was, is shared; default
  mode reveals defects of the solver's trial code, a skipped, misapplied or overridden test, and every wrong component of
  the claim (§8), not a gap in the generator family. (iii) Independence from the claim: the per-phase bases are the
  claimed compositions and the plane is the claim's (`near_pure` and `ideal_vapour` depend on it through d only).
  (iv) That the solver's discovery reproduces the claim from x: same-algorithm determinism, which ADR 0080 D2.1, D2.9
  and F0 M7 (replay) keep. (v) The provider: the same code on fresh instances.
- **Gained.** The stability judgement at C > 1 becomes a trial search in independent code that contains the solver's
  (today it is the active phases as trials plus the solver's own code freshly instanced). Check (2) stops depending on
  the discovery path, so a solver algorithm change (FL1) no longer fails it for a last-bit difference while the state
  is still judged in full. A stream with a wrong ĥ is refused. Saturated outlets get a well-defined derived state (N3).
- **The audit adds** (ADR 0081 D6), on a third fresh composition: rediscovery, compared with the claim slot for slot by
  model, root and composition (a differential on the discovery path, same algorithm); `audit.stability`, D4.1's search
  with the base z (starts independent of the claimed compositions); `audit.scan`, for a binary support, tm on a fixed
  961-point logit grid on every candidate model (independent of the claimed compositions and of every generator,
  exhaustive only to the grid: §8's narrow-basin double shows its resolution); and today's re-flash per (a)/(b) stream,
  where a difference only in sibling phases at T within the band is classed `saturation_ambiguous` (N3), not a
  disagreement. The scan is the one check in either mode that can refuse a wrong, self-consistent claim that both
  discovery paths reproduce (E-VS1-10.5, WH-340 with `ideal_vapour` removed), and only for binaries. The audit runs on
  request, in two CI tests (F5 cold and FB-04) so the path cannot rot, and once per release candidate over every
  v2-compiled end-to-end case of the corpus; never on user runs unless requested, never automatically on a
  near-threshold value (every saturated outlet has tm* = 0 at its siblings). An audit `fail` is a STOP to the design
  lane: by the Theorem it means a witness the default search missed, a failed premise (N1), or a disagreement of the
  discovery path.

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
| binding (fix round) | exact (bitwise P, T at TP; exact 0.0 outside the support) | none: the claim is the solver's evaluation at x, so a true claim agrees bitwise | T + 1 K, P + 1000 Pa, a NaN, a zero slot, an absent root, a swapped label (E-VS1-11.1) |
| claim T against the reference (E-VS1-1.9) | 1e-12 relative | measured −3.0e-17 (§2); the stop criterion bounds the error by 1.6e-15 (§4.8) | 600 above the bound; a wrong parameter or root moves T₃ by ≥ 1e-8 relative (A22's band), 1e4 above |
| audit scan | τ_tm on the grid's tm | the drum's and feed's least grid tm are +2.2e-20 and +1.5e-24 in the reference (no grid witness); float64 tm near a contact is ~1e-16 | WH-340's least grid tm −0.0423594 (23 points), MG's −0.0654828: ≥ 4e6 τ_tm |
| saturation class | sibling match within τ_comp; T within 1e-9 | as rediscovery | −10 δH* gives both condensate slots ≥ 10 τ_β n_V; −δH₁/10 both ≤ 0.1 τ_β n_V `[vs1: streams.saturation_edge]` |

The ±1 % and 1e-3 relative bands of ADR 0081's controls compare the code's response with the reference's response to
the same perturbation: the code-to-reference gap is 3e-17 relative in T₃ (§2, corrected by the fix round; the draft's
7e-10 was a bracket edge) and ≤ 1e-8 in compositions (E-F5-4's tolerance, not a measured gap), which moves a response
by at most about 1e-6 relative; a dropped term, a permuted phase or a wrong reference phase changes it by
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
| *(fix round)* the metastable drum, its generator starts | every generator start (Wilson from both liquids, near-pure, exp(d)) is a witness at its first evaluation, so E-VS1-6.1 (b) tests the new starts without the as-is ones (the draft's 6.1 passed on today's local test alone, checker claim 4); exp(d) scores −2.604443 against the stationary −2.605454 | `metastable.drum_LL.generator_start_scores` |
| *(fix round)* PR 300 K single liquid: all stationary points | z (trivial), w_W 0.77051 at tm* +0.044843 (no witness; the checker's), the witness at −23.49: a job may end `stationary` at the second | `metastable.pr_tp_single_liquid.stationary_points` |
| *(fix round)* a present but wrong root at the drum | each drum slot has three roots at T₃; V on its liquid root, L1 or L2 on the vapour root, fail `equilibrium` by 4.09, 4.61, 40.4: a bound claim refused by the rows, not the binding | `wrong_root` |
| *(fix round)* WH-340 (STAB1's state, recomputed here) | the missed-root case: single L1 at 340 K, least-Gibbs root held, passes every v1 job; the vapour witness tm* −0.0432744961 at w_W 0.10070 agrees with STAB1's chain to 1e-30; the audit grid finds it at u = −2.2 (least tm −0.0423594) | `wh340`, `audit_scan.points.WH-340` |
| *(fix round)* the drum and the feed point on the scan grid | no grid witness (least +2.2e-20, +1.5e-24): the scan's pass at F5 is a real pass | `audit_scan.points` |
| *(fix round)* MG on the scan grid | `split`, per model: 47 LIQUID grid witnesses (least −0.0654828 at u = 1.8), none on VAPOR (least +1.0212) | `audit_scan.points.MG-300` |
| *(fix round)* the narrow-basin double | an ideal binary at z = (0.5, 0.5) plus a well −exp(−((u − 5.05)/σ)²) in ln φ_1: every start's first step lands at z, so the search misses the well at both σ (tm ≈ −0.339 inside); the scan finds σ = 0.3 (4 points, least −0.313127) and misses σ = 0.03 (narrower than the 0.1 step). Synthetic, a face double | `narrow_basin_double` |
| *(fix round)* V's saturation edge | ĥ − 10 δH*/ṁ (both condensate slots above τ_β n_V), − δH₁/(10 ṁ) (both below), + 10 δH*/ṁ (superheat 4.1e-11 relative): the audit's three classes | `streams.saturation_edge` |

Controls perturb the run's own claim, or are built on the method by its own fixed-set solve from a registered start;
the reference supplies the expected response. (Fix round: the draft's reason, a 7e-10 code-to-reference gap that
would fail the 1e-10 row, was a bracket edge, §2; the solved T₃ agrees to one ulp. The rule stands because a control
must test the code's claim, not the reference's rounding.)

## 9. What this does not establish

- **Not a proof of global stability** beyond the trial set: claim level `local` stays for methods without
  composition-free K, and the limitation text stays.
- **Not independence of default mode from the solver's generators or from the claim** (§6 (ii), (iii)). The audit's
  scan supplies generator- and claim-independent evidence for binary supports only, to its grid's resolution; a basin
  narrower than the local grid step is missed by both modes (the narrow-basin double).
- **Not the premises at run time.** M1 (C_p > 0) and M3 (lever regularity) are asserted at the registered states by
  the generator, not checked by the verifier on other runs. A method that violates M1 can have non-unique PH solutions
  that neither the claim check nor a re-flash detects (N1).
- **Not the provider's correctness.** The verifier evaluates the same provider code on a fresh composition; E-F4 and
  E-F5 test that code against references.
- **Not validation.** F5's PR parameters and k_ij are synthetic; MG is synthetic; WH-338 and WH-340 reuse X08's
  synthetic PR; the narrow-basin double is not a thermodynamic model (its ln φ violates Gibbs-Duhem on purpose; it
  tests the search only). These are numerical-verification fixtures, not empirical validation of any fluid.
- **Not a measured solver flip.** δH₁ and δH* are the reference's lever arithmetic for an exact flash (N3).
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
| VS1-Q7 | Add the overall composition z as a search base | needs the user's preference | **amended by the fix round** (codex VS1-CHK item 4): in the audit, yes (`audit.stability`); in default mode, no: z is not a phase, the per-phase bases already contain every start the replaced re-flashes used, and the cost is the user's to accept |
| VS1-Q8 | The code-to-reference response gap at the controls | needs a fact: the build lane quotes unperturbed and perturbed row values | ≤ 1e-6 relative; a larger gap is a finding against the bands, which are then amended here. **Narrowed by the fix round:** T₃'s gap is measured, −3.0e-17 (§2); the compositions' is still to be quoted |
| VS1-Q9 | Does any replay path re-run `certify` on a v2 bundle without the solver model? | needs a fact: grep the replay mode | no; if yes, the claim capture reads the bundle's state, D1.1's binding applies to it unchanged, and the work order says so |
| VS1-Q10 | The search's caps (30 + 30) | needs a fact: F5's and the corpus's starts converge within them | **settled by the fix round:** 30 + 30 iterations and at most 60 face evaluations per job (a line-search point counts); a `capped` or `nonfinite` end without a witness is `unsupported(tpd_unconverged)`, never a pass; a cap with a retained witness is `fail` (64-m) |
| VS1-Q11 | The audit's binary scan (961 evaluations per binary point, audit only) | needs the user's preference | yes, in the audit only; default mode keeps the search alone (the user's speed requirement) |
| VS1-Q12 | Does any default-mode check evaluate a point away from x's bits (so a fixed-set solve runs from the claim)? | needs a fact: count `solve_set` calls under `certify` by input | no; if yes, each such evaluation is listed with its check, and a solve that changes the signature or a root is a refusal of that check, never a silent repair |

## 11. Citations (from memory; not checked against the texts in this session)

Baker, Pierce and Luks, SPE Journal 22 (1982) 731-742 (the tangent-plane criterion; one plane at equilibrium).
Michelsen, Fluid Phase Equilibria 9 (1982) 1-19 and 21-40 (stability analysis; the modified tm* and its
stationary points; the flash). Michelsen, Fluid Phase Equilibria 33 (1987) 13-27 (multiphase isenthalpic and
isentropic flash). Michelsen, Fluid Phase Equilibria 158-160 (1999) 617-626 (state-function based flash
specifications; the PH problem as a maximisation over T). Michelsen and Mollerup, *Thermodynamic Models: Fundamentals
and Computational Aspects*, 2nd ed. (2007). Lemmas 2 and 3 and the Theorem are proved here and do not depend on the
citations.
