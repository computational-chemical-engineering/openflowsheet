# STAB1: what a registered stability trial set must cover (derivation)

**Authority and scope.** Design lane (`specifier`), LINE07-STAB1, 2026-12-16; brief `docs/briefs/LINE07-STAB1.md`;
standing rules `docs/LINE07_RULES.md`. This note is the mathematics behind ADR 0064 Amendment 5 (proposed, same
date; cited there as "STAB1 §n"). It governs the tangent-plane test at C > 1 on a `single` (FLUID) phase model with
several real roots, the registered trial set `F5-trials-v2`, its claim rule, and exit test E-F5-12. It does not
change the C = 1 scalar test, pure solids, confined one-component candidates, `split` methods' jobs or the
composition-free-K closed forms, except for the witness-retention rule (§6.3), which applies to every job.

**Reference values.** `docs/derivations/scripts/stab1_reference.json`, written by `stab1_reference.py` beside it
(`--check`: byte-for-byte, 100 claims; about 80 s). Its PR arithmetic is the X08 generator's independent 50-digit
implementation (`x08_reference.py`, imports nothing of OpenFlowsheet), so every expected number below comes from that
model, not from the code under test. Cited as `[stab1: <key>]`. **Measurements** of the shipped code (wp/RR
f7952f53) come from `docs/derivations/scripts/stab1_f5_count.py` (a pytest plugin; usage in its docstring) and from
scratch probes whose numbers the generator reproduces; they are labelled *measured*.

**Inputs not re-measured** (brief): FL1 derivation check claim 3 (`docs/reviews/FL1-derivation-check.md:15-22`) and
codex `docs/derivations/STAB-1-codex.md`. The generator reproduces each of their numbers to the digits printed (claims
"WH-340: … reproduce codex …", "PH: …").

---

## 1. The defect

System: X08's PR on the W/H face (HO absent), P = 101 325 Pa, feed n = (W 0.1, H 99.9) mol, so z_W = 0.001. At 340 K
the shipped TP flash returns one liquid L1 (root 0), stability `pass`, claim `local`, tm_min 0.5628275440 (codex;
`[stab1: states.WH-340.expected.v1]`). The truth is L1 + V: β_V = 0.006878480411, x_W = 5.832343593e-4, y_W =
0.06117301811 `[stab1: tp340]`. The single liquid has a vapour witness: tm* = −0.04327449605 at y_W = 0.1007003826,
on the largest root, which is the least-Gibbs root there `[stab1: states.WH-340.branches.largest.minima[0]]`. The PH
flash at H = n h_L(341 K, z) = −2 329 502.2280198 J returns single L1 at 341 K; the truth is L1 + V at
339.998060949665 K, β_V = 6.863323930e-3, G lower by 0.012189 RT for the 100 mol `[stab1: ph]`.

*Measured, new here:* the defect also fires inside F5's own registered case. Over the X08 decanter run (A22, public
route, solve and certify; 560 tangent-plane tests on the PR face) 12 tests certify a single liquid at the L1
composition of T₃ (x_W = 0.0018967) at T from 335.1677775 to 337.5 K, with tm_min from +7.1e-8 to +0.088, while the
vapour job of §6 finds tm* from −4.8e-8 to −0.064 (`stab1_f5_count.py`, `new_only`). The T sequence is the bisection
of the box (200, 1000) K (337.5, 335.9375, 335.546875, …) and the composition is the drum's L outlet, so by both these
are the verifier's PH re-flash of that outlet (FL1 Test 2's `stream_point:L`, 33 TP flashes; the harness does not
record the caller). The re-flash still closes on T₃, so no final certificate is
known wrong (codex item 4), but the v1 test was wrong 12 times in a registered run.

## 2. Setting and notation

- Support: the S components with z_i > 0 (ADR 0064 Amendment 3, 64-a). Reference: the tested state's first active
  phase, composition z on its root; d_i = ln z_i + ln φ_i(z).
- Q5.R1: tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(W) − d_i − 1) over the support. With W = s·x (Σ x = 1) and the
  normalised distance tpd(x) = Σ_i x_i (ln x_i + ln φ_i(x) − d_i), minimising over s gives s = exp(−tpd) and
  min_s tm* = 1 − exp(−tpd). So tm* and tpd have the same sign, and a stationary point has tm* = 1 − Σ W.
- A FLUID face gives R real roots Z > B in ascending order (R = 3 for a cubic; `present` marks them). The **outer
  branches** at x: s(x) = the smallest present root, ℓ(x) = the largest. Where one root is present, s = ℓ. The face's
  root index of ℓ is R_present − 1 (index 2 where three are present).
- tpd_b(x), g_b(x) = Σ x_i ln φ_i^b(x) for b ∈ {s, ℓ}; the **envelope** tpd_env(x) = tpd on the least-Gibbs root at x
  (Q5.R3's rule, `trials.evaluate_point` with `root=None`).
- A **switching point** is an x where two present roots have equal g; the envelope changes root there.
- A binary face is parametrised by u = ln(x_1/x_2); d tpd/du = x_1 x_2 F(x) with F = (ln x_1 + ln φ_1 − d_1) −
  (ln x_2 + ln φ_2 − d_2). Stationary points are the zeros of F; a minimum is a sign change of F from − to +.

## 3. Four facts about the roots and the envelope

**Lemma 1 (the middle root).** At fixed (T, P, x), the middle root of a cubic never has the least Gibbs energy, and at
a fold, where two roots merge and vanish, the surviving root has the lower Gibbs energy.

*Proof.* At fixed T, P, x the roots differ only in their residual part, ordered as G̃(v) = A(T, v, x) + Pv.
dG̃/dv = P − p(v), so the roots of p(v) = P are the critical points of G̃, and d²G̃/dv² = −∂p/∂v. For PR, p → +∞ as
v → b⁺ and p → 0 as v → ∞, so the critical points alternate min, max, min (three roots) or are one minimum. A maximum
between two minima of a function of one variable exceeds both, so g_middle > max(g_s, g_ℓ). At a fold the middle root
and one outer root merge at an inflection whose value is the limit of the maximum's, which exceeds the remaining
minimum. ∎ *Executable:* every scanned point with three roots (claim "Lemma 1").

**Proposition 1 (the envelope).** tpd_env = min(tpd_s, tpd_ℓ) wherever a root exists, and tpd_env is continuous on the
face: across a fold the least-Gibbs root is the survivor on both sides (Lemma 1), and across a switching point both
roots have equal g, hence equal tpd.

**Theorem 1 (decomposition).** The tested state is stable on the model, tpd_env ≥ 0 on the whole simplex, if and only if
tpd_s ≥ 0 and tpd_ℓ ≥ 0 on the whole simplex. *Proof:* Proposition 1. ∎

**Corollary 1 (any root is a valid witness; report it on the least-Gibbs root).** For any W and any present root r,
tm*_env(W) ≤ tm*_r(W): the two differ by Σ W_i (ln φ_i^r − ln φ_i^env) ≥ 0. So tm*_r(W) < −τ_tm on any root proves
instability, and re-scoring W on its least-Gibbs root gives a value at least as negative. That re-scored value is what
Q5.A3's recheck (`verify/tangent_plane.recheck_witness`, least-Gibbs root) reproduces.

**Lemma 2 (which minima decide).** min_x tpd_env = min_b min_x tpd_b, since minima commute. If the least branch minimum
m (over both branches) is attained at x* on branch b*, then b* is least-Gibbs at x*: otherwise tpd_env(x*) < m, a
contradiction. So the global minimum of tpd_env, and in particular every decisive negative minimum, is a stationary
point of one outer branch **at a point where that branch is least-Gibbs**. A minimum of a branch at a point where the
other branch is least-Gibbs (call it *superseded*) never decides stability. Minima lie in the interior of the
simplex: ∂tm*/∂W_i contains ln W_i → −∞ as W_i → 0. ∎ *Executable:* claim "Lemma 2" at every panel state.

**Lemma 3 (the envelope's barriers).** At a transversal switching point the envelope is the minimum of two smooth
functions that cross, so its directional derivative drops across it: a concave kink. Where the one-sided slopes have
opposite signs the kink is a local maximum. A descent (a path along which tpd_env decreases) cannot pass a local
maximum. So on a binary face the descent basin of an envelope minimum is the open interval between its nearest
envelope maxima, smooth or kinks. In more dimensions a switching surface with opposing slopes is a ridge, and the same
holds along any descent path. ∎ *Executable:* the generator's sign walk of F on the least-Gibbs branch never stops at
a kink (claim "no descent ends at a kink of the envelope").

## 4. Why the minimum-Gibbs rule does not carry a search into the vapour basin (brief item 1)

The rule is right pointwise: Corollary 1 makes every root a valid witness, and the envelope is the model's Gibbs
function. What it cannot do is move a **local** search across a barrier of Lemma 3. At WH-340 the envelope takes the
smallest root for x_W < 0.01328736 and for x_W > 0.95636744, and the largest root between them
`[stab1: states.WH-340.switches_x1]`. The vapour minimum (x_W 0.1007004) has the envelope basin (0.01328736,
0.95636744) `[stab1: states.WH-340.vapour_envelope_basin_x1]`. v1's starts all lie outside it:

| start (v1) | normalised x_W | root the envelope takes | where its descent ends `[stab1: states.WH-340.starts]` |
| --- | --- | --- | --- |
| `wilson_vapour` (z K) | 3.3634e-4 | smallest | the feed (trivial) |
| `wilson_liquid` (z / K) | 2.96927e-3 | smallest | the feed (trivial) |
| `near_pure[W]` | 1 − 1e-10 | smallest | the aqueous minimum, tm* +0.5628275440 |
| `near_pure[H]` | 1e-10 | smallest | the feed (trivial) |
| `ideal_vapour` (exp(d), v2) | 0.10614944 | **largest** | **the vapour, tm* −0.0432744961** |

Hence v1's tm_min is the aqueous minimum, 0.56282754, which codex measured (claim "v1's measured tm_min is the
aqueous minimum"). On the held largest branch the face has three roots everywhere and tpd_ℓ has one minimum and no
maximum, so every start held on it reaches the vapour (claim "the largest branch exists on the whole face and has no
maximum"; measured: all five starts held on the largest root converge to tm* −0.0432744961).

*Why Wilson misplaces the vapour start.* Wilson's K is an ideal-solution estimate: at 340 K, K_W = 0.3196446,
K_H = 0.9509871 `[stab1: states.WH-340.wilson_K]`. The liquid's non-ideality is the point here: d_W = −2.2358839
`[stab1: states.WH-340.d]`, so φ_W^L(z) = exp(d_W)/z_W = 106.9, and the true K_W at the PH answer is
y_W/x_W = 0.0612289/0.000583773 = 104.9 `[stab1: ph]`, about 330 times Wilson's. Wilson's vapour start is that much
too poor in water and lands in the feed's basin.

*What exp(d) is.* exp(d_i) = z_i φ_i(z) = f_i(z)/P, the vapour an ideal gas would have in equilibrium with the
reference. It is the stationary point of the ideal-gas trial phase, tm*_ig(W) = 1 + Σ W_i (ln W_i − d_i − 1), which is
strictly convex (Hessian diag(1/W_i)) with the unique minimum 1 − Σ_i exp(d_i): the modified-Raoult bubble function.
On the vapour-like branch ln φ_i^ℓ = O(B) with B = b_m P/(RT) small at low reduced pressure, so the real vapour
stationary point W_V = exp(d − ln φ^ℓ(W_V)) is a perturbation of exp(d): at WH-340 the normalised x_W are 0.10614944
and 0.10070038, and tm* at W = exp(d) on the largest root is already −0.04247670 against the minimum −0.04327450
`[stab1: states.WH-340.tm_star_at_exp_d_on_largest]`.

## 5. The coverage requirement (brief item 1)

**Requirement.** For each fluid phase model of the method, for each outer branch b (one branch if the face has R = 1),
and for each local minimum of tpd_b that lies where b is least-Gibbs (Lemma 2: the only minima that can decide),
including minority phases (incipient phases far from z: the vapour of a liquid feed, a near-pure liquid at a vertex,
a second liquid), the trial set must contain a start whose minimisation, on the function it is run on (the envelope,
or b held), has that minimum in its descent basin. Witnesses are then valid on any root (Corollary 1).

A finite set meets this only relative to premises that place the basins, because basins are not computed at run
time. F5-trials-v2 rests on two:

- **(V) vapour premise.** On the largest branch, the decisive vapour minimum is unique, and exp(d) lies in its descent
  basin on tpd_ℓ. Motivated by §4 (near-ideal vapour at low reduced pressure); it fails near a critical point and at
  high pressure, where the largest root can be a dense fluid.
- **(L) liquid premise.** Every decisive minimum of tpd_s lies in the envelope descent basin of a Wilson liquid or
  near-pure start (Michelsen's heuristic for liquid splits and minority liquids).

Neither is checked at run time, which is why a pass stays `local` with the limitation "local search; global
stability not established" (Q5.R4). What the run **can** check is whether every registered job reached a definite
end; when one did not, the set has not searched its own targets, and the claim is `inconclusive` (§7). The panel of
§8 checks (V) and (L) against the oracle at nine states; the census of §9 is the evidence for the corpus.

**The rule in two sentences.** A state is stable under the minimum-Gibbs root rule if and only if the tangent-plane
distance is non-negative on both outer root branches of every fluid model, so a trial set covers it only if each
decisive minimum of each branch, minority phases included, lies in the descent basin of a start minimised on that
branch or on the envelope there. The rule picks the right root at every point but cannot carry a local search across
the envelope's concave kinks, so the vapour branch needs a start of its own, exp(d) held on the largest root.

## 6. The generator set F5-trials-v2 (brief item 2)

### 6.1 Jobs

For each fluid model, in this order (ties by this order):

1. The v1 jobs, unchanged: `wilson_vapour`, `wilson_liquid`, `near_pure[<c>]` per support component, on the envelope
   (`single`) or on their model (`split`), with v1's K source, minimiser and triviality rule. Their outcomes are
   bitwise v1's.
2. **`ideal_vapour`**, only for a `single` model whose face has R ≥ 2: start W_i = exp(d_i) on the support (0
   elsewhere); the v1 minimiser (SS_STEPS substitutions, then Newton, gradient ≤ 1e-12, NEWTON_STEPS), with ln φ taken
   at every evaluation on the **largest present root** (the face's `one_phase_ph` convention, `methods/phase_model.py`
   `_pick`).
3. **Skip rule (S).** Job 2 is not run for a model when one of its envelope jobs ended converged on the largest present
   root with at least two roots present (root index R_present − 1 ≥ 1). Under (V) that end is the vapour branch's
   unique decisive minimum, which job 2 would reach. *Measured* on F5's case: 407 of 560 tests skip; in all 407, job 2
   run anyway ends at the same point (max |Δx| 3.13e-13, max |Δtm*| 8.9e-16; `stab1_f5_count.py`, `skip_*`).

`split` methods and methods declaring composition-free K get no job 2: each split model is its own branch and its
VAPOR model is convex near ideal (Wilson's vapour start reaches its minimum); composition-free K is exact.

### 6.2 End classes

Each job ends in exactly one class:

| class | condition |
| --- | --- |
| `witness` | §6.3 |
| `trivial` | its end is within τ_comp of an active phase of the same model on the same root (Q5.R3) |
| `stationary` | converged (max\|∇_α tm*\| ≤ 1e-12), non-trivial, and its root is least-Gibbs at its end |
| `superseded` | job 2 only: converged and non-trivial, but the largest root is not least-Gibbs at its end (Lemma 2: not decisive) |
| `refused` | the method has no present root at an iterate (`trial_unanswered`, Q5.R5): its admissibility decision |
| `unconverged` | none of the above: the cap reached without a witness, or a non-finite tm* or gradient |

`tm_min` and D5's `minima` (hence ι) read the `stationary` and `witness` ends and the scalar tests, as today; a
`superseded` end is recorded in the trials, not in `tm_min` or `minima`. A tracked W found by job 2 is continued on the
envelope, as every D5 indicator is.

### 6.3 Witness retention

Every evaluation of every job at an iterate or line-search point W is scored on the least-Gibbs root at W, from the same
face evaluation (the face returns every root; no extra call). A job's witness is its final point if that point scores
below −τ_tm and is non-trivial; otherwise the least-scoring non-trivial evaluation below −τ_tm, if any. The test's
witness is the least over the jobs (ties by job order, then evaluation order); it is reported with its W, its score as
tm* and the least-Gibbs root at W (Corollary 1). A job whose final point is a witness keeps it, so every v1 witness is
unchanged; retention only adds witnesses that v1 discarded.

### 6.4 Alternatives rejected

- **Every start on every branch** (the brief's question). Three times the jobs; Theorem 1 shows that only the largest
  branch lacked a start. *Liquid-held twins* (each `wilson_liquid` or `near_pure` start re-run held on the smallest
  root when its envelope path left it): *measured* +662 jobs and +4 616 evaluations (+31.5 %) on F5's case, and no
  decisive witness (91 tests with a twin witness, all of which v1 already failed). By Lemma 2 a liquid minimum where
  the vapour root is least-Gibbs is superseded; at WO-z5-380 the twin's aqueous minimum (tm* −4.466) is such a one
  `[stab1: states.WO-z5-380.branches.smallest]`. Left as open question STAB1-Q2.
- **exp(d) on the envelope instead of held.** It suffices at WH-340 (exp(d) lies in the vapour basin), but at WO-340
  exp(d) is in a region where the liquid is least-Gibbs and its envelope descent reaches the aqueous minimum, not the
  vapour branch `[stab1: states.WO-340.starts.ideal_vapour]`. Holding the branch targets the branch.
- **A fixed root index; Wilson starts alone; FL1's A5 pass as sufficient.** Ruled out by the brief (codex item 3; FL1
  check claim 3).
- **A dense scan at run time.** Binary faces only, and its resolution is a premise of its own. It is the oracle
  (§8, §9), not the test.
- **A global method** (interval Newton, tunnelling). Q5's rejection stands.

### 6.5 Cost (the user: solver speed is essential)

*Measured* at wp/RR f7952f53 (`stab1_f5_count.py` and the panel probes; job 2 run through the production minimiser on a root-holding wrapper and
discarded, so the counts are those the implementation will spend):

| | v1 | v2 additions |
| --- | --- | --- |
| one test, binary FLUID (panel states) | 29 to 32 face evaluations (4 jobs × 6-7, plus 5 for the plane and λ_min) | +6 or +7 when job 2 runs; 0 when skipped |
| F5's case, 560 tests, trial evaluations | 14 634 | **+1 043 (+7.1 %)** with the skip rule (153 tests run job 2); +3 885 (+26.5 %) without it |
| unconverged ends | 0 | 0 |

So the extra tm* evaluations for F5's fixture run are 1 043, about 7 % of the stability test's evaluations and fewer
of the run's. Witness retention costs no evaluation. FL1 (stability tests per drum flash 143 → 21) and VS1 (no
verifier re-flash) lower the base; the 7 % applies to what remains.

## 7. The claim (brief item 3)

At C > 1, in this order:

1. **fail** if a witness exists (§6.3).
2. **unsupported (`near_critical`, `near_spinodal`)** by Q5.R4's rule, read on the **v1 jobs only** (every answered v1
   job trivial and λ_min < τ_spin), so v1's classification stands wherever v2 finds no witness.
3. **unsupported (`trial_search_incomplete`), claim level `inconclusive`** if any job ended `unconverged`. Never read as
   pass. The flash closes on its set as it does for `near_critical` (`multiphase.py` closes when `witness` is None);
   the record `trial_search_incomplete(<point>, <model>: <trial>, <gradient>)` names the first such job; the verifier's
   stability row is `unsupported`, so the run is UNVERIFIED with limitation `unsupported_check` (`verify/verdict.py`
   `grade`, phase_admissibility is a required category).
4. **pass**: claim `exact` where Q5.R4 says so (unchanged), else `local` with the unchanged limitation text.

A `refused` job is not a gap: it is the method's admissibility decision (Q5.R5). A test whose every job is refused
keeps today's result (STAB1-Q4).

**Where the claim levels live and who reads them** (wp/RR f7952f53 anchors):

| what | where |
| --- | --- |
| words | `phase/types.py:42` `CLAIM_EXACT`; `phase/stability.py:144-145` `CLAIM_LOCAL`, `LOCAL_LIMITATION`; new `CLAIM_INCONCLUSIVE` beside them; the verifier restates them (`verify/phase_check.py:119-121`, independence) |
| decided | `phase/stability.py` `tangent_plane` (:396-408) |
| carried | `phase/flash.py:363` `native_report` (claim = claim_level or result) → `StabilityReport` → `PhaseReport.phase_stability.claim_level` (`verify/phase_report.py`; `REASONS["unsupported"]` gains `trial_search_incomplete`) → the R0 projection (`run/identity.py:222`) |
| read | the stage-wise loop and bracket closures (`multiphase.py`, witness only); FL1's early-union A5 (must read `result`, §10); D5 indicators (`minima`); the verifier (`verify/phase_check.py:623-668`: `unsupported` → unsupported row; `exact` needs composition-free K; else `local`); `verify/verdict.py` `grade` (unsupported in a required category → UNVERIFIED); VS1's D4.1 search (its own copy) |

## 8. The panel and its oracle (brief item 4)

**Oracle.** On a binary face, per state: the plane of the single phase at z on its least-Gibbs root; tpd_s and tpd_ℓ on
a logit grid u ∈ [−160, 160] (step 0.1 for |u| ≤ 20, 0.5 beyond; the check grid halves both; 20 digits), every sign
change of F refined at 50 digits; minima classified trivial / least-Gibbs / superseded; the verdict "unstable iff the
least non-trivial minimum has tm* < −τ_tm". U = 160 because the aqueous minimum on W/HO sits at u = 124
(x_HO = 1.8e-54 at 340 K). Executable claims: the two grids find the same minima; every refined point has F = 0 and lies
in its bracket; no grid point lies below the least refined minimum; the 50- and 60-digit chains agree to 1e-40.

**Panel** (`[stab1: inputs.states]`, each with its reason):

| state | face, n (mol), T | oracle | v1 (expected = measured) | v2 expected | why registered |
| --- | --- | --- | --- | --- | --- |
| WH-340 | W/H, (0.1, 99.9), 340 K | fail −0.04327450 (V) | pass 0.5628275 | fail, `ideal_vapour` | the defect |
| WH-341 | same, 341 K | fail −0.07272754 | pass 0.5793610 | fail, `ideal_vapour` | the defect at v1's PH T |
| WH-339 | same, 339 K | fail −0.01446411 | pass 0.5455397 | fail, `ideal_vapour` | the defect 0.51 K above the bubble point |
| WH-338 | same, 338 K | pass, least 0.01371209 (V) | pass 0.5274583 | pass, tm_min 0.01371209 | stable side: tm_min tells whether job 2 ran |
| WH-z2-335 | W/H, (0.2, 99.8), 335 K | fail −0.06128082 (aq.) | fail, `near_pure[W]` | the same | two negative basins on two branches; the deeper is v1's |
| WO-340 | W/HO, (0.1, 99.9), 340 K | pass, least 0.5641170 (aq.) | pass 0.5641170 | the same; job 2 superseded | one-root feed; V and aq. minima at the same vertex, V superseded |
| WO-z5-380 | W/HO, (5, 95), 380 K | fail −5.635819 (V) | fail, `wilson_vapour` | the same; job 2 skipped | an envelope start reaches V: the skip rule; a superseded aq. minimum |
| HO-z5-450 | H/HO, (5, 95), 450 K | pass, least 0.4870220 (V) | pass 0.4870220 | the same; skipped | k_ij = 0, Wilson accurate: stable control |
| HO-z5-500 | H/HO, (5, 95), 500 K | fail −0.02206880 (V) | fail, `wilson_vapour` | the same; skipped | near-ideal witness control |

The other two faces are the remaining binary faces of the X08 ternary, so the panel covers its whole edge: **W/HO**
because the aqueous liquid and the vapour sit at the same vertex on different branches (the branch distinction is
needed), and its feed lies in the one-root region; **H/HO** because k_ij = 0 makes Wilson accurate, so v1 is right and
v2 must agree. v1 is wrong exactly at WH-339, WH-340 and WH-341 (claim). The vanishing state: the bubble point of
z_W = 0.001 is T_b = 338.48944836399 K; at the double nearest it the vapour minimum's tm* is −1.34e-16 (claim:
|tm*| < 1e-12, not exactly 0), and it is above +1e-3 at 338 K and below −1e-3 at 339 K `[stab1: bubble]`.

**Floors** (*measured*, production against the reference on all nine states): |Δtm*| ≤ 2.9e-15, |Δx| ≤ 9.4e-14 for job 2
and for v1's tm_min. Hence the exit test's tm* tolerance 1e-10 (4.5 decades above the floor) and composition tolerance
1e-8 (E-F5-4's), both far below the smallest errors worth catching: a job stopped at its start moves tm* by 8.0e-4 at
WH-340 (−0.04247670 against −0.04327450); a wrong basin by 0.055 or more (the closest pair of distinct minima on the
panel, WH-z2-335's −0.0612808 and −0.0058996).

## 9. What would clear the corpus (brief, "say what evidence would be")

Codex scanned FL1's seven states and F5's PR-LL scan: clean, and that is not a corpus clearance. Clearance is a
**census**: every certified `pass` at C > 1 in the registered suites and runs (tests/f5, tests/x08, tests/f6 v2 cases,
F5 cold/c1/c2), re-judged by an oracle that does not search: on a binary support, the §8 two-branch scan on the
method's face (vectorised; the face is not what is under test here, the search is); on S = 3, a barycentric grid in
logit coordinates on both outer roots at a stated resolution. Zero oracle witnesses at certified passes clears the
corpus at that resolution; one is a STOP. The 12 F5 tests of §1 are intermediate flashes, not certified states, and
are reported separately. Exit test STAB1.A14.

## 10. What FL1 and VS1 must change

**FL1 (ADR 0064 Amendment 4, proposed).**
- *A5* reads "the stability test at the solved (T, P) returns result `stable`". A test that returns `unsupported`
  (`near_critical`, `near_spinodal`, `trial_search_incomplete`) rejects the union with a new code `unassessed`, which
  settles the pair as `witness` does. Today's A5 ("no witness") would accept an `inconclusive` test.
- *64-j* reads "… is the PH (PS) solution to the extent of the test's claim": with `local` the union inherits the trial
  set's limitation, as the fallback does; with a pass inside the τ_tm band the acceptance is near threshold, as at
  every closure. FL1 §2.4's "the finite trial set is the only gap" names both gaps (τ_tm, FL1 check gap 1; the trial
  set, gap 2, narrowed by F5-trials-v2, not closed).
- *New assertion FL1.A16*: STAB1.A9's PH case with EU on and EU off, both on F5-trials-v2: two slots (L1, V), within
  (γ) of each other, every discrete field equal, both within STAB1.A9's tolerances of `[stab1: ph]`. With v1 forced,
  EU off returns single L1 at 341 K (the shared defect); EU on is reported with its record and code, not asserted.
- *Counts*: FL1.A13's N_TP is unchanged; `tangent_plane` evaluation counts are reported with v2's share.
- *Sequencing*: FL1 can absorb this. FL1-WO1's assertions compare EU on and off on one build, so it can proceed now;
  FL1.A16 needs both changes and is `blocked` until STAB1-WO1 is on its base. Recommended: STAB1 merges first.

**VS1 (ADR 0081, proposed).**
- *D4.1* adds, after the near-pure starts, `ideal_vapour` (exp(d) of the plane, held on the largest present root)
  with the skip rule (S) read over its envelope starts, the end classes of §6.2 (a `superseded` end is no minimum)
  and the retention rule of §6.3 (codex VS1-CHK item 4 asks for exactly this). Its `unsupported(tpd_unconverged(…))`
  is §7's `inconclusive` in the verifier's words; keep both words.
- *E-VS1-1.3*: start counts re-derived by VS1's generator. Prediction: the drum stays at 11 (its as-is V start ends on
  the largest root, so the skip rule drops job 2) and the feed point goes from 8 to 9.
- *New E-VS1-6.5*: the claimed single L1 at WH-340 (T = 340 K from x) fails `stability` with a witness within 1e-3
  relative of −0.0432744961 `[stab1: states.WH-340.expected.v2.witness]`; status FAILED; with `ideal_vapour` removed
  (seam) the row passes. This is the non-vacuous test of the new start that the VS1 check found missing (item 4:
  E-VS1-6.1 is vacuous).
- *VERIFY-1* (codex VS1-CHK item 1, one source so far): E-VS1-6.5 means something only if the row is evaluated at the T
  and P of x. Mutation: the claim's T rewritten to 338 K (where single L1 is stable, WH-338) while x holds 340 K must
  fail, by the binding check, not by stability. VS1 adopts the binding before E-VS1-6.5 counts.
- *Sequencing*: WO-VS1-1 (`tpd_search`) implements this text, so it waits for Amendment 5's text, not its code; WO-VS1-2
  to -4 proceed. VS1's D5 removes the L outlet's re-flash where §1's 12 tests live (it remains in audit mode).

## 11. What this derivation does not establish

- **Global stability.** F5-trials-v2 covers under (V) and (L), which are checked on nine binary states, not at run time.
  `local` keeps its meaning. A ternary or larger support is not on the panel (STAB1-Q3).
- **That the panel validates anything physical.** The X08 PR parameters are synthetic (k_ij labelled as such in X08);
  this is numerical verification of a search against an independent evaluation of the same model.
- **That no registered certificate is wrong.** That needs the census (§9), not yet run.
- **That the descent basins of §4 and §8 are the production minimiser's basins.** They are the 1-D descent basins of
  the functions; SS steps are not local. E-F5-12 compares the production jobs' ends with them at every panel state.
- **Anything about refused jobs.** A refusal is admissibility (Q5.R5); a search cut short by one is not examined here.
- **The cost of FL1 or VS1**, or any count under them; §6.5 is measured at f7952f53.
- **The τ_tm band.** A witness with −τ_tm ≤ tm* < 0 is not reported (Q5.R3); the bubble state of §8 sits there.

## 12. Open questions (each with its default; work proceeds on the default)

| id | question | kind | default | what settles it |
| --- | --- | --- | --- | --- |
| STAB1-Q1 | Does any registered VERIFIED run end with an `unconverged` job (it would turn UNVERIFIED)? | needs a fact | `inconclusive` stands; F5's case measured 0 of 560 | STAB1.A13's count over tests/f5, tests/x08, tests/f6 and F5 cold/c1/c2; a non-zero count at a VERIFIED run is a STOP to the design lane |
| STAB1-Q2 | Liquid-held twins (§6.4) for premise (L) at vapour-selected vertices? | needs a fact | not in v2 | the census: a decisive liquid minimum missed by v2 anywhere registered |
| STAB1-Q3 | Premises (V), (L) at S ≥ 3 | needs a fact | claim stays `local` | the census's S = 3 grid; a ternary panel state if it finds a miss |
| STAB1-Q4 | A test whose every job is refused passes `local` with tm_min null today: keep? | needs the user's preference | keep (Q5.R5: admissibility, not a gap) | a ruling on refusal semantics; no registered case is known to hit it |
| STAB1-Q5 | `inconclusive` makes a run UNVERIFIED (rule 5) rather than VERIFIED with a limitation | needs the user's preference | UNVERIFIED, as `near_critical` already is in `grade` | the user |
| STAB1-Q6 | Q5.R4's sentence "unsupported … not by itself preventing VERIFIED" contradicts `verify/verdict.py` `grade` | needs the user's preference (finding) | the code's behaviour; the sentence is stale | an amendment of Q5.R4's text, not made here |
