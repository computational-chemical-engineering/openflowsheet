# STAB1: what a registered stability trial set must cover (derivation)

**Authority and scope.** Design lane (`specifier`), LINE07-STAB1, 2026-12-16; brief `docs/briefs/LINE07-STAB1.md`;
standing rules `docs/LINE07_RULES.md`. This note is the mathematics behind ADR 0064 Amendment 5 (proposed, same
date; cited there as "STAB1 §n"). It governs the tangent-plane test at C > 1 on a `single` (FLUID) phase model with
several real roots, the registered trial set `F5-trials-v2`, its claim rule, and exit test E-F5-12. It does not
change the C = 1 scalar test, pure solids, confined one-component candidates, `split` methods' jobs or the
composition-free-K closed forms, except for the witness-retention rule (§6.3), which applies to every job.

**Reference values.** `docs/derivations/scripts/stab1_reference.json`, written by `stab1_reference.py` beside it
(`--check`: byte-for-byte, 111 claims; about 80 s). Its PR arithmetic is the X08 generator's independent 50-digit
implementation (`x08_reference.py`, imports nothing of OpenFlowsheet), so every expected number below comes from that
model, not from the code under test. Cited as `[stab1: <key>]`. **Measurements** of the shipped code (wp/RR
f7952f53) come from `docs/derivations/scripts/stab1_f5_count.py` (a pytest plugin; usage in its docstring) and from
scratch probes whose numbers the generator reproduces; they are labelled *measured*.

**Inputs not re-measured** (brief): FL1 derivation check claim 3 (`docs/reviews/FL1-derivation-check.md:15-22`) and
codex `docs/derivations/STAB-1-codex.md`. The generator reproduces each of their numbers to the digits printed (claims
"WH-340: … reproduce codex …", "PH: …").

**Fix round** (LINE07-STAB1-FIX, 2026-12-16; brief `docs/briefs/LINE07-STAB1-FIX.md`): amended in place after the
derivation check (`docs/reviews/STAB1-derivation-check.md`) and codex's check (`docs/derivations/STAB1-CHK-codex.md`).
Changed: §1 (the caller, measured), §2 (assumption (a); the scale), §5 ((V) on two-root points; "if"), §6 (skip rule S,
identical jobs, end-class priority, the witness record), §6.4 (Theorem 1's reach; the draft skip rule S0 rejected for
now), §6.5 (cost under S), §7 (coverage and refusals), §8 (state SB-300), §10 (codex item 4), §11, §12. The item list is
ADR 0064 Amendment 5's "Fix round" note. New measurement: `stab1_panel_probe.py` (the shipped jobs at the ten states
with retention scoring) and the retention and skip counters of `stab1_f5_count.py`, both at f7952f53.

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
route, solve and certify; 560 tangent-plane tests on the PR face) 12 tests **pass** a single liquid at the L1
composition of T₃ (x_W = 0.0018967) at T from 335.1677775 to 337.5 K, with tm_min from +7.1e-8 to +0.088, while the
vapour job of §6 finds tm* from −4.8e-8 to −0.064 (`stab1_f5_count.py`, `new_only`). **The caller is measured**: all
12 have the call stack `verify/v2_certificate.certify → point_checks → verify/stream_point.stream_point_checks →
material/model.open → phase/flash.native_flash → multiphase.flash_face → _bracketed → _tp → _test →
stability.tangent_plane` (derivation check §7; 413 of the 560 tests are verifier calls, 147 the solve's), and codex's
trace names the check `stream_point.L` at `stream_point:L` (STAB1-CHK item 3). They are the verifier's bracketed (PH)
re-flash of the L outlet, whose T sequence is the bisection of the box (200, 1000) K (337.5, 335.9375, 335.546875, …).
These are intermediate bracket tests, not certificates: the re-flash still closes on T₃, so no final certificate is
known wrong (codex items 3 and 4), but the v1 test passed wrongly 12 times in a registered run.

## 2. Setting and notation

- Support: the S components with z_i > 0 (ADR 0064 Amendment 3, 64-a). Reference: the tested state's first active
  phase, composition z on its root; d_i = ln z_i + ln φ_i(z).
- **Assumption (a): the reference is on its own least-Gibbs root at z** (the tested phase is the method's phase
  there). Theorem 1, Corollary 1's "trivial" and the panel use it (every panel state's `reference_root` is least-Gibbs;
  generator claim "the reference is never the middle root" and `plane`). If it fails, tpd_env(z) < 0 on the other
  root, so the state is unstable and the test must say so; Q5.R3's root test keeps that point a witness rather than
  trivial, because triviality also needs the same root.
- Q5.R1: tm*(W) = 1 + Σ_i W_i (ln W_i + ln φ_i(W) − d_i − 1) over the support. With W = s·x (Σ x = 1) and the
  normalised distance tpd(x) = Σ_i x_i (ln x_i + ln φ_i(x) − d_i), tm*(s·x) = 1 + s (tpd(x) + ln s − 1). At s = 1 it
  equals tpd(x); minimising over s gives s = exp(−tpd) and min_s tm* = 1 − exp(−tpd). **So tm* and tpd have the same
  sign at s = 1 and after minimising the scale, not at an arbitrary s** (codex STAB1-CHK item 1): tm*(s·x) can be
  positive where tpd(x) < 0 (s far from exp(−tpd)), but never negative where tpd(x) ≥ 0, since tm*(s·x) ≥ 1 −
  exp(−tpd(x)). Hence a W with tm*(W) < −τ_tm proves tpd(W/ΣW) < −ln(1 + τ_tm) < 0 at any W, stationary or not
  (Q5.R3's "any W"; the basis of retention, §6.3). The thresholds stay distinct: the verdict is tm* < −τ_tm at a
  reported W (Q5.R3), which at the stationary scale is tpd < −ln(1 + τ_tm); instability itself is tpd < 0; the band
  between is not reported (§11). A stationary point has tm* = 1 − Σ W.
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

- **(V) vapour premise.** Among the points where at least two roots are present, tpd_ℓ has at most one decisive local
  minimum (the vapour), and exp(d) lies in its descent basin on tpd_ℓ. A decisive minimum of tpd_ℓ where one root is
  present is a minimum of tpd_s too (s = ℓ there) and falls under (L); the derivation check found 463 such minima in
  22 800 binary states, none changing a verdict. Motivated by §4 (near-ideal vapour at low reduced pressure); it
  fails near a critical point and at high pressure, where the largest root can be a dense fluid. (V) is a coverage
  premise for job 2; since the fix round no skip rule rests on it (§6.1).
- **(L) liquid premise.** Every decisive minimum of tpd_s lies in the envelope descent basin of a Wilson liquid or
  near-pure start (Michelsen's heuristic for liquid splits and minority liquids).

Neither is checked at run time, which is why a pass stays `local` with the limitation "local search; global
stability not established" (Q5.R4). What the run **can** check is whether every registered job reached a definite
end and every candidate model had an answered job; when not, the set has not searched its own targets, and the claim
is `inconclusive` (§7). The panel of
§8 checks (V) and (L) against the oracle at ten states; the census of §9 is the evidence for the corpus.

**The rule in two sentences.** A state is stable under the minimum-Gibbs root rule if and only if the tangent-plane
distance is non-negative on both outer root branches of every fluid model, so a trial set covers it if each
decisive minimum of each branch, minority phases included, lies in the descent basin of a start minimised on that
branch or on the envelope there (a sufficient condition, not a necessary one: one retained point with tpd_env < 0
already decides an unstable state, §6.3). The rule picks the right root at every point but cannot carry a local search across
the envelope's concave kinks, so the vapour branch needs a start of its own, exp(d) held on the largest root.

## 6. The generator set F5-trials-v2 (brief item 2)

### 6.1 Jobs

For each fluid model, in this order (ties by this order):

1. The v1 jobs, unchanged: `wilson_vapour`, `wilson_liquid`, `near_pure[<c>]` per support component, on the envelope
   (`single`) or on their model (`split`), with v1's K source, minimiser and triviality rule. Their minimisations are
   bitwise v1's, and so are their outcomes except that a non-finite end is classed `nonfinite`, where v1's comparisons
   read it as trivial (§6.2; measured 0 such ends).
2. **`ideal_vapour`**, only for a `single` model whose face has R ≥ 2: start W_i = exp(d_i) on the support (0
   elsewhere); the v1 minimiser (SS_STEPS substitutions, then Newton, gradient ≤ 1e-12, NEWTON_STEPS), with ln φ taken
   at every evaluation on the **largest present root** (the face's `one_phase_ph` convention, `methods/phase_model.py`
   `_pick`).
3. **Skip rule (S)** (fix round; DECISION LINE07-STAB1-skip). Job 2 is not run once the test has retained a witness
   (§6.3) from an earlier job. A witness proves `fail` (Corollary 1, §2), so S never changes the result; it changes
   only which witness is reported (the least among the jobs that ran) and whether job 2's end enters `minima`.
   *Measured* on F5's case (`stab1_f5_count.py`): S skips 344 of 560 tests, exactly those where a v1 job has a witness
   (retention adds none, `retention_only` 0); job 2 run anyway would have retained a lower score in none of them
   (`S_skip_deeper` 0) and would have added a minimum to `minima` in 14 (`S_skip_new_minimum`). On the panel S skips at
   WH-z2-335, WO-z5-380, HO-z5-500 and SB-300; with S off the verdict, the witness and tm_min are unchanged at all ten
   states, and `minima` gains job 2's vapour minimum at WH-z2-335 only `[stab1: states.<s>.expected.v2_skip_off,
   …ideal_vapour_job_skip_off]` (claims "the default skip rule S drops …", "with S off, …"). The verifier runs job 2
   with no skip (§10).
4. **Identical jobs.** An implementation that runs two jobs once must have them identical: the same model, the same
   root policy (the envelope, or held on the largest present root) and bitwise the same start W; the outcome is then
   reported under each job's id. Jobs that differ in root policy are never merged: exp(d) held and an envelope job from
   the same W are different searches. (SB-300's two Wilson jobs are identical: equal K.)

`split` methods and methods declaring composition-free K get no job 2: each split model is its own branch and its
VAPOR model is convex near ideal (Wilson's vapour start reaches its minimum); composition-free K is exact.

### 6.2 End classes and their priority

A job has a **terminal point** (its last iterate; none if it was refused) and, kept apart from it, an optional
**witness** (§6.3). The terminal point takes exactly one class, the first that applies in this order:

| priority | class | condition |
| --- | --- | --- |
| 1 | `refused` | an iterate had no present root (`trial_unanswered`, Q5.R5); the job has no terminal point |
| 2 | `nonfinite` | the terminal tm*, gradient or composition is not finite |
| 3 | `trivial` | the terminal composition is within τ_comp of an active phase of the same model and, under the FLUID root rule, its reporting root has \|Δ ln v\| ≤ τ_comp from that phase's (Q5.R3); converged or not, as in v1 |
| 4 | `superseded` | job 2 only: converged and non-trivial, and the largest present root is not least-Gibbs there (Lemma 2: not decisive) |
| 5 | `stationary` | converged (max\|∇_α tm*\| ≤ 1e-12 on the job's root policy), non-trivial, its root least-Gibbs there |
| 6 | `capped` | non-trivial and not converged when NEWTON_STEPS is reached |

The order: a refused job has no point to classify; a non-finite point cannot be compared (v1 compares with `>`, so a
NaN composition reads as within τ_comp and a NaN end passes as trivial: the one place v2's classes differ from v1's
reading of its own ends; measured 0 such ends on F5's case and on the panel); triviality before convergence keeps v1's
rule (a trivial end is no search target, converged or not); `superseded` before `stationary` because job 2 converges on
its held root.

The **reporting root** of a terminal point or a retained point is the least-Gibbs present root at its W (Q5.R3's rule,
`trials.evaluate_point` with `root=None`), from the same face evaluation. tm* is reported on it, and triviality is
tested on it (codex STAB1-CHK item 4). For a v1 job it is the root the job ran on, so nothing of v1 moves; for job 2 it
can be a smaller root than the held one, and its score there is at most the held score (Corollary 1). A `superseded`
end keeps both values in its record.

`minima` (hence D5's tracked W and ι) take the `stationary` ends only, deduplicated as today (model, composition
within τ_comp, ln v); `tm_min` is the least of the `stationary` ends' tm*, the test's witness score and the scalar
tests. A `superseded` end is recorded in the trials only.

### 6.3 Witness retention and the witness record

Every evaluation of every job, iterate or line-search point W, is scored on its reporting root (the face returns
every root; no extra call). W is a **retained point** if it is non-trivial on that root (Q5.R3) and its score is below
−τ_tm. A job's witness is its terminal point if that is a retained point, else its least-scoring retained point (ties
by evaluation order), else none. The test's witness is the least over the jobs' witnesses (ties by job order). A job
whose terminal point is a witness keeps it, so every v1 job's witness is unchanged; retention adds a witness only to a
job whose terminal point is not one. *Measured*: on F5's case retention adds no `fail` (0 of 560) and never reports a
lower witness than v1's (0); at the ten panel states no v1 job without a final witness retains one (least retained
score +1.03e-10; `stab1_panel_probe.py`, `[stab1: inputs.measured.fix_round_probe]`).

**The witness record is separate from the job's terminal data** (codex STAB1-CHK item 4): the witness carries {job id,
evaluation index, W, its reporting root, its score as tm*, `terminal`: whether W is the job's terminal point}; the job
carries {terminal W, its root, tm*, class, converged, gradient}, whatever its witness. A retained point proves
instability (§2: tm*(W) < −τ_tm at any scale gives tpd < 0), but it is not a stationary point, so by itself it is no
minimum: it enters `tm_min` only as the test's witness score, never `minima`, and supplies no D5 tracked W or ι. **What
does** is a `stationary` end (Q5.R8's "lowest-tm* converged non-trivial outcome", `phase/indicators.py`), a witness or
not. What every witness supplies is the flash's seed: the stage-wise loop stages a slot of the witness's model from W
on its reporting root (`multiphase.py`), and that needs tm*(W) < 0, not stationarity.

### 6.4 Alternatives rejected

- **Every start on every branch** (the brief's question). Three times the jobs. Theorem 1 says both outer branches
  must be searched; it does not say which branch lacked a start (codex STAB1-CHK item 1). That only the largest did is
  premise (L) for the smallest branch: supported, not proved, by the nine X08 panel states (v1 reaches every decisive
  smallest-branch minimum there, claim "v1's expected verdict is wrong exactly at WH-339, WH-340 and WH-341"), by the
  measured twins below and by the derivation check's binary scans (§5 there: 0 misses in 33 712 states).
  *Liquid-held twins* (each `wilson_liquid` or `near_pure` start re-run held on the smallest root when its envelope
  path left it): *measured* +662 jobs and +4 616 evaluations (+31.5 %) on F5's case, and no decisive witness (91 tests
  with a twin witness, all of which v1 already failed). By Lemma 2 a liquid minimum where the vapour root is
  least-Gibbs is superseded; at WO-z5-380 the twin's aqueous minimum (tm* −4.466) is such a one
  `[stab1: states.WO-z5-380.branches.smallest]`. Left as open question STAB1-Q2.
- **exp(d) on the envelope instead of held.** It suffices at WH-340 (exp(d) lies in the vapour basin), but at WO-340
  exp(d) is in a region where the liquid is least-Gibbs and its envelope descent reaches the aqueous minimum, not the
  vapour branch `[stab1: states.WO-340.starts.ideal_vapour]`. Holding the branch targets the branch.
- **The draft skip rule S0** (Amendment 5 as first proposed): job 2 not run when an envelope job ended converged on
  the largest present root with at least two present. Its rationale was endpoint equivalence under (V): that end is the
  vapour branch's unique decisive minimum, which job 2 would reach. As measured it counted a `trivial` end as a
  trigger (derivation check, assumption (b)), and a trivial end need not be a minimum: at **SB-300** (codex STAB1-CHK
  item 2) z is a stationary maximum of tpd on its own root 2 of three, the equal-K Wilson jobs stop there (gradient 0),
  S0 fires, and job 2 run anyway ends 0.019 away in x1, at tm* −1.92e-4 on one root `[stab1: states.SB-300]`. No false
  pass follows there (the near-pure jobs find −0.1468) and neither check found one (the derivation check: 0 losses in
  56 512 binary states), but endpoint equivalence is refuted as a general claim. Cost on F5's case +1 043 (+7.1 %,
  407 skips, 290 of them triggered by trivial ends only).
- **S0 without trivial triggers (S0x), rejected for now.** +3 066 (+21.0 %) on F5's case, dearer than S: the trivial
  triggers were most of S0's saving. What would admit S0 or S0x as a cost heuristic: (i) a proof, for the method's
  model class, of (V)'s uniqueness clause (tpd_ℓ has at most one local minimum among points with two or more roots
  present; the derivation check's second-virial estimate is a start, not a proof); (ii) a run-time check that the
  triggering end is a strict local minimum on the largest root (the stability matrix there positive definite before
  the Newton shift; for a trivial end, λ_min > 0 at the reference, which SB-300 violates), which by itself cannot prove
  uniqueness (codex); and (iii) the forced-on versus skipped comparison (verdict, witness, retention, non-convergence)
  on the panel, SB-300 and F5's case, kept as an assertion. Until then S stands.
- **A fixed root index; Wilson starts alone; FL1's A5 pass as sufficient.** Ruled out by the brief (codex item 3; FL1
  check claim 3).
- **A dense scan at run time.** Binary faces only, and its resolution is a premise of its own. It is the oracle
  (§8, §9), not the test.
- **A global method** (interval Newton, tunnelling). Q5's rejection stands.

### 6.5 Cost (the user: solver speed is essential)

*Measured* at wp/RR f7952f53 (`stab1_f5_count.py` and `stab1_panel_probe.py`; job 2 run through the production
minimiser on a root-holding wrapper and discarded, so the counts are those the implementation will spend on v1's flow):

| | v1 | v2 additions |
| --- | --- | --- |
| one test, binary FLUID (panel states) | 29 to 32 face evaluations (4 jobs × 6-7, plus 5 for the plane and λ_min) | +6 or +7 where job 2 runs on the X08 faces (10 at SB-300 with S off); 0 when skipped |
| F5's case, 560 tests, trial evaluations | 14 634 | **+1 490 (+10.2 %) with S** (job 2 runs in 216 tests, skipped in 344); +3 885 (+26.5 %) with no skip; S0 +1 043 (+7.1 %) and S0x +3 066 (+21.0 %), both rejected (§6.4) |
| capped, non-finite or refused ends; tests with every job refused | 0 | 0 |

So S's extra tm* evaluations on F5's fixture run are 1 490, about 10 % of the stability test's evaluations and fewer of
the run's: 447 more than the draft S0, 2 395 fewer than no skip. Witness retention costs no evaluation. FL1 (stability
tests per drum flash 143 → 21) and VS1 (no verifier re-flash) lower the base; the 10 % applies to what remains. The
count under F5-trials-v2 itself differs a little from this one, because the 12 new witnesses re-route the verifier's
re-flash (§1); A12 reports it.

## 7. The claim (brief item 3)

At C > 1, in this order:

1. **fail** if a witness exists (§6.3), whatever the other jobs' classes: a refusal, a cap or a non-finite end never
   masks a witness.
2. **unsupported (`near_critical`, `near_spinodal`)** by Q5.R4's rule, read on the **v1 jobs only** (every answered v1
   job trivial and λ_min < τ_spin), so v1's classification stands wherever v2 finds no witness.
3. **unsupported (`trial_search_incomplete`), claim level `inconclusive`** if any job ended `capped` or `nonfinite`.
   Never read as pass. The flash closes on its set as it does for `near_critical` (`multiphase.py` closes when
   `witness` is None); the record `trial_search_incomplete(<point>, <model>: <trial>, <gradient>)` names the first such
   job; the verifier's stability row is `unsupported`, so the run is UNVERIFIED with limitation `unsupported_check`
   (`verify/verdict.py` `grade`, phase_admissibility is a required category).
4. **unsupported (`trial_search_refused`), claim level `inconclusive`** if some candidate model has no answered job
   (every job on it `refused`), with the record `trial_search_refused(<point>, <model>)` naming the first. In
   particular **a test whose every job is refused is never a pass** (fix round, checker item 6 and codex item 4).
   Read as rule 3 is, by the flash and the verifier.
5. **pass**: claim `exact` where Q5.R4 says so (unchanged), else `local` with the unchanged limitation text.

A `refused` job is the method's admissibility decision at that composition (Q5.R5), not a gap in the jobs that
answered; but a refusal searches nothing, so a pass needs **usable coverage**: at least one answered job per candidate
model (rule 4). A pass with some refused jobs keeps their `trial_unanswered` records. `unsupported` keeps its typed
reasons distinct (`near_critical`, `near_spinodal`, `trial_search_incomplete`, `trial_search_refused`), and a reader that
must accept or reject on the test (FL1's A5) rejects all of them under one code, `unassessed`, distinct from `witness`
(§10). Measured: 0 refused jobs and 0 all-refused tests on F5's case (`v1_refused`, `all_refused`).

**Where the claim levels live and who reads them** (wp/RR f7952f53 anchors):

| what | where |
| --- | --- |
| words | `phase/types.py:42` `CLAIM_EXACT`; `phase/stability.py:144-145` `CLAIM_LOCAL`, `LOCAL_LIMITATION`; new `CLAIM_INCONCLUSIVE` beside them; the verifier restates them (`verify/phase_check.py:119-121`, independence) |
| decided | `phase/stability.py` `tangent_plane` (:396-408) |
| carried | `phase/flash.py:363` `native_report` (claim = claim_level or result) → `StabilityReport` → `PhaseReport.phase_stability.claim_level` (`verify/phase_report.py`; `REASONS["unsupported"]` gains `trial_search_incomplete` and `trial_search_refused`) → the R0 projection (`run/identity.py:222`) |
| read | the stage-wise loop and bracket closures (`multiphase.py`, witness only); FL1's early-union A5 (must read `result == pass` and coverage, §10); D5 indicators (`minima`); the verifier (`verify/phase_check.py:623-668`: `unsupported` → unsupported row; `exact` needs composition-free K; else `local`); `verify/verdict.py` `grade` (unsupported in a required category → UNVERIFIED); VS1's D4.1 search (its own copy) |

## 8. The panel and its oracle (brief item 4)

**Oracle.** On a binary face, per state: the plane of the single phase at z on its least-Gibbs root; tpd_s and tpd_ℓ on
a logit grid u ∈ [−160, 160] (step 0.1 for |u| ≤ 20, 0.5 beyond; the check grid halves both; 20 digits), every sign
change of F refined at 50 digits; minima classified trivial / least-Gibbs / superseded; the verdict "unstable iff the
least non-trivial minimum has tm* < −τ_tm". U = 160 because the aqueous minimum on W/HO sits at u = 124
(x_HO = 1.8e-54 at 340 K). A state's three-root windows narrower than the inner step are scanned at step 0.002 in u
(`scan_windows`; SB-300's are x1 ∈ (0.892, 0.903) and (0.097, 0.108), 0.2 wide in u). A start at z on the reference's
root ends there (its gradient is zero), whatever kind of stationary point z is (`stationary_start`). Executable claims:
the two grids find the same minima; every refined point has F = 0 and lies in its bracket; no grid point lies below
the least refined minimum; the 50- and 60-digit chains agree to 1e-40.

**Panel** (`[stab1: inputs.states]`, each with its reason):

| state | face, n (mol), T | oracle | v1 (expected = measured) | v2 expected | why registered |
| --- | --- | --- | --- | --- | --- |
| WH-340 | W/H, (0.1, 99.9), 340 K | fail −0.04327450 (V) | pass 0.5628275 | fail, `ideal_vapour` | the defect |
| WH-341 | same, 341 K | fail −0.07272754 | pass 0.5793610 | fail, `ideal_vapour` | the defect at v1's PH T |
| WH-339 | same, 339 K | fail −0.01446411 | pass 0.5455397 | fail, `ideal_vapour` | the defect 0.51 K above the bubble point |
| WH-338 | same, 338 K | pass, least 0.01371209 (V) | pass 0.5274583 | pass, tm_min 0.01371209 | stable side: tm_min tells whether job 2 ran |
| WH-z2-335 | W/H, (0.2, 99.8), 335 K | fail −0.06128082 (aq.) | fail, `near_pure[W]` | the same; job 2 skipped (S); with S off it adds the vapour minimum −0.0058996 to `minima` | two negative basins on two branches; the deeper is v1's |
| WO-340 | W/HO, (0.1, 99.9), 340 K | pass, least 0.5641170 (aq.) | pass 0.5641170 | the same; job 2 superseded | one-root feed; V and aq. minima at the same vertex, V superseded |
| WO-z5-380 | W/HO, (5, 95), 380 K | fail −5.635819 (V) | fail, `wilson_vapour` | the same; job 2 skipped (S) | an envelope start reaches V (S0 exact here); a superseded aq. minimum |
| HO-z5-450 | H/HO, (5, 95), 450 K | pass, least 0.4870220 (V) | pass 0.4870220 | the same; job 2 runs, ends at `wilson_vapour`'s minimum | k_ij = 0, Wilson accurate: stable control |
| HO-z5-500 | H/HO, (5, 95), 500 K | fail −0.02206880 (V) | fail, `wilson_vapour` | the same; skipped (S) | near-ideal witness control |
| SB-300 | S1/S2 synthetic, (0.89621, 0.10379), 300 K, 1e6 Pa | fail −0.1467890 | fail, `near_pure[S1]` | the same; skipped (S); job 2 with S off: x1 0.877047302543, tm* −1.92270650e-4, one root | a trivial end at a composition maximum (codex STAB1-CHK item 2): S0's counterexample |

The other two faces are the remaining binary faces of the X08 ternary, so the panel covers its whole edge: **W/HO**
because the aqueous liquid and the vapour sit at the same vertex on different branches (the branch distinction is
needed), and its feed lies in the one-root region; **H/HO** because k_ij = 0 makes Wilson accurate, so v1 is right and
v2 must agree. v1 is wrong exactly at WH-339, WH-340 and WH-341 (claim). The vanishing state: the bubble point of
z_W = 0.001 is T_b = 338.48944836399 K; at the double nearest it the vapour minimum's tm* is −1.34e-16 (claim:
|tm*| < 1e-12, not exactly 0), and it is above +1e-3 at 338 K and below −1e-3 at 339 K `[stab1: bubble]`.

**SB-300** (fix round; codex's synthetic binary, `[stab1: inputs.synthetic.SB]`): two equal components (T_c 343.235 K,
P_c 1 256 981 Pa, ω 0) with k_12 = 0.775, at 300 K and 1e6 Pa, z1 = 0.89621. At z three roots exist with Σ x ln φ
−0.41112362, −0.40926273, −0.41170414: the reference is root 2, the largest and least-Gibbs. z lies inside the
spinodal: F = +5.10623e-5 at z1 − 1e-5 and −5.11937e-5 at z1 + 1e-5, so z is a stationary **maximum** of tpd on its own
root, the one panel state where the reference is not a local minimum (claim). Equal K put both Wilson starts at z,
where the gradient vanishes: they end there, converged and trivial on the largest of three roots, which is exactly
S0's trigger. Job 2 (exp(d) at x1 0.72381, held) ends at x1 0.877047302543 with one root present and tm* −1.92270650e-4;
near_pure[S2] reaches the same point and near_pure[S1] the deeper −0.146788980523 at x1 0.99504694, the oracle's least.
So the verdict is `fail` with or without job 2, S skips it, and S0's endpoint equivalence fails by 0.019 in x1. Codex's
printed tm* (−0.00019227065027) is 2.0e-14 from the reference (two units of its last digit); the fix round's probe of
the same production code gives −1.9227065024952e-4, 2.5e-17 from it (claims "SB-300: …").

**Floors** (*measured*, production against the reference): on the nine X08 states |Δtm*| ≤ 2.9e-15, |Δx| ≤ 9.4e-14 for
job 2 and for v1's tm_min; at SB-300 |Δtm*| ≤ 1.3e-16 and |Δx| ≤ 2.2e-13 (job 2's shallow minimum, converged at
gradient 1.6e-13; `stab1_panel_probe.py`). Hence the exit test's tm* tolerance 1e-10 (4.5 decades above the floor) and
composition tolerance 1e-8 (E-F5-4's, 4.6 decades above), both far below the smallest errors worth catching: a job stopped at its start moves tm* by 8.0e-4 at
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

**FL1 (ADR 0064 Amendment 4, proposed).** Codex STAB1-CHK item 4 in full; the checker's §6 caveat (b).
- *A5* reads "the stability test at the solved (T, P) returns result **`pass`**" (the result word of Q5.R4; `stable`
  is its reason, not its result) **and every candidate model of the test has at least one answered job** (usable
  coverage, §7 rule 4, checked by A5 itself so that an FL1 built against a test without rule 4 cannot accept a vacuous
  pass). Anything else rejects the union: `fail` with code `witness`; `unsupported` (`near_critical`, `near_spinodal`,
  `trial_search_incomplete`, `trial_search_refused`) and a pass without coverage with a new code **`unassessed`**,
  distinct from `witness` in the record, which settles the pair as `witness` does. An all-refused test is a rejection,
  never an acceptance. Today's A5 ("no witness") would accept an `inconclusive` or an all-refused test.
- *64-j* reads "… is the PH (PS) solution to the extent of the test's claim": with `local` the union inherits the trial
  set's limitation, as the fallback does; with a pass inside the τ_tm band the acceptance is near threshold, as at
  every closure. FL1 §2.4's "the finite trial set is the only gap" names both gaps (τ_tm, FL1 check gap 1; the trial
  set, gap 2, narrowed by F5-trials-v2, not closed).
- *New assertion FL1.A16*: STAB1.A9's PH case with EU on and EU off, both on F5-trials-v2: two slots (L1, V), every
  discrete field equal, **each path judged on its own against `[stab1: ph]`** within STAB1.A9's tolerances (T within
  τ_T, x, y, β_V), and only then the two within (γ) of each other: parity between the paths is not evidence, since
  both share the trial set. With v1 forced, EU off returns single L1 at 341 K (the shared defect); EU on is reported
  with its record and code, not asserted.
- *New assertion FL1.A17*: a test double whose every job is refused at the solved (T, P): the union is rejected with
  code `unassessed`, not accepted, and the record names `trial_search_refused`; a double returning `near_critical`
  likewise; a double returning `fail` rejects with `witness`. Three codes, three records.
- *Counts*: FL1.A13's N_TP per PH flash is **re-measured on the STAB1 base**, not carried over: a changed intermediate
  TP phase set (the 12 tests of §1, and any test where v2 finds a witness v1 missed) can move the PH bracketing; FL1.A13's
  expected counts are re-derived there. `tangent_plane` evaluation counts are reported with v2's share.
- *Sequencing*: FL1-WO1's assertions compare EU on and off on one build, so it can proceed now; FL1.A16 and A17 need
  STAB1-WO1 on their base and are `blocked` until then. Recommended: STAB1 merges first.

**VS1 (ADR 0081, proposed).** Codex STAB1-CHK item 4 in full.
- *D4.1* runs **a superset of the solver's jobs, with no skip rule**: v1's starts, VS1's as-is starts, and
  `ideal_vapour` (exp(d) of the plane, held on the largest present root) always. A skip in the verifier could drop job 2
  where the solver would run it (VS1's extra as-is starts can retain a witness or trigger an end the solver never
  reaches), so the verifier would no longer contain the solver's search. Jobs are merged only when identical in model,
  root policy and start W (§6.1 item 4), never by W alone. The end classes and their priority (§6.2; a `superseded` end
  is no minimum), the reporting-root rescoring and triviality, and the retention rule with its separate witness record
  (§6.3) apply as written; codex VS1-CHK item 4 asked for retention. Its `unsupported(tpd_unconverged(…))` is §7's
  `inconclusive` in the verifier's words; keep both words, and add the verifier's word for rule 4 (no answered job on a
  candidate).
- *E-VS1-1.3*: start counts re-derived by VS1's generator, with v2 and no skip. Prediction: one more start at each
  point (drum 11 → 12, feed point 8 → 9). Audit-mode counts re-derived the same way.
- *New E-VS1-6.5* (the explicit failure at WH-340): the claimed single L1 at WH-340 (T = 340 K from x) fails
  `stability` with a witness within 1e-3 relative of −0.0432744961 `[stab1: states.WH-340.expected.v2.witness]`;
  status FAILED; with `ideal_vapour` removed (seam) the row passes. This is the non-vacuous test of the new start that
  the VS1 check found missing (item 4: E-VS1-6.1 is vacuous).
- *New E-VS1-6.6*: the four retained-witness cases of STAB1.A18 (b) on the verifier's own search (a retained witness
  followed by a trivial, superseded, refused or capped end): each `fail` with the retained point's W, root and score.
- *VERIFY-1, the binding mutation* (codex VS1-CHK item 1, one source so far; not live on the shipped certify path, which
  takes T from the verifier's own model output and P from x): E-VS1-6.5 means something only if the row is evaluated at
  the T and P of x. Mutation: the claim's T rewritten to 338 K (where single L1 is stable, WH-338) while x holds 340 K
  must fail, by the binding check, not by stability. VS1 adopts the binding before E-VS1-6.5 counts.
- *Sequencing*: WO-VS1-1 (`tpd_search`) implements this text, so it waits for Amendment 5's text, not its code; WO-VS1-2
  to -4 proceed. VS1's D5 removes the L outlet's re-flash where §1's 12 tests live (it remains in audit mode).

## 11. What this derivation does not establish

- **Global stability.** F5-trials-v2 covers under (V) and (L), which are checked on ten binary states, not at run time.
  `local` keeps its meaning. A ternary or larger support is not on the panel (STAB1-Q3).
- **That the panel validates anything physical.** The X08 PR parameters are synthetic (k_ij labelled as such in X08),
  and SB-300 is codex's synthetic binary, chosen to put the reference inside the spinodal; this is numerical
  verification of a search against an independent evaluation of the same model.
- **That a skip rule weaker than S is safe.** S0 and S0x are rejected for now (§6.4); no proof of (V)'s uniqueness
  clause is given, and the checker's 56 512 states without a loss are a scan, not a proof. S's own safety is by
  construction (a witness already decides `fail`); its effect on the reported witness and on `minima` is measured on
  F5's case and the panel only.
- **That no registered certificate is wrong.** That needs the census (§9), not yet run.
- **That the descent basins of §4 and §8 are the production minimiser's basins.** They are the 1-D descent basins of
  the functions; SS steps are not local. E-F5-12 compares the production jobs' ends with them at every panel state.
- **That refusals are rare or harmless.** §7 rule 4 makes an uncovered candidate `inconclusive`; whether any registered
  run has one is counted by STAB1.A13 (c) (F5's case: 0). A search cut short by a refusal on a candidate that has other
  answered jobs still passes `local`; which basins the refused job would have reached is not examined.
- **That the measured counts hold under F5-trials-v2's own flow.** §6.5 and §6.1's skip counts are taken on v1's flow;
  the 12 new witnesses re-route the verifier's re-flash, so A12 measures the count again.
- **The cost of FL1 or VS1**, or any count under them; §6.5 is measured at f7952f53.
- **The τ_tm band.** A witness with −τ_tm ≤ tm* < 0 is not reported (Q5.R3); the bubble state of §8 sits there.

## 12. Open questions (each with its default; work proceeds on the default)

| id | question | kind | default | what settles it |
| --- | --- | --- | --- | --- |
| STAB1-Q1 | Does any registered VERIFIED run end with a `capped` or `nonfinite` job, or a candidate with every job refused (it would turn UNVERIFIED)? | needs a fact | `inconclusive` stands; F5's case measured 0 of 560 for each | STAB1.A13 (c)'s counts over tests/f5, tests/x08, tests/f6 and F5 cold/c1/c2; a non-zero count at a VERIFIED run is a STOP to the design lane |
| STAB1-Q2 | Liquid-held twins (§6.4) for premise (L) at vapour-selected vertices? | needs a fact | not in v2 | the census: a decisive liquid minimum missed by v2 anywhere registered |
| STAB1-Q3 | Premises (V), (L) at S ≥ 3 | needs a fact | claim stays `local` | the census's S = 3 grid; a ternary panel state if it finds a miss |
| STAB1-Q4 | A test whose every job (on some candidate) is refused passes `local` with tm_min null today | needs the user's preference | **changed by the fix round**: `unsupported` (`trial_search_refused`), claim `inconclusive`, never a pass (§7 rule 4; the orchestrator's ruling on checker item 6 and codex item 4). Alternative: keep today's pass, reading an all-refused candidate as the method's admissibility decision (Q5.R5) | the user's ruling on refusal semantics; no registered case is known to hit it (F5's case: 0) |
| STAB1-Q5 | `inconclusive` makes a run UNVERIFIED (rule 5) rather than VERIFIED with a limitation | needs the user's preference | UNVERIFIED, as `near_critical` already is in `grade` | the user |
| STAB1-Q6 | Q5.R4's sentence "unsupported … not by itself preventing VERIFIED" contradicts `verify/verdict.py` `grade` | needs the user's preference (finding) | the code's behaviour; the sentence is stale | an amendment of Q5.R4's text, not made here |
| STAB1-Q7 | Admit S0 or S0x (§6.4) as a cost heuristic in the solver (never in the verifier)? | needs a fact | no: S (+1 490 on F5's case, against S0's +1 043 and S0x's +3 066) | a proof of (V)'s uniqueness clause for the model class plus the run-time minimum check and the forced-on comparison of §6.4 (i) to (iii); then the user's cost call |
| STAB1-Q8 | A12's cost band: v2 − v1 ≤ 15 % of v1 | needs a fact | 15 % (prediction +10.2 %; catches no skip at +26.5 % and twins at +31.5 %) | A12's count under F5-trials-v2's own flow; if it exceeds 12 % the band is re-argued here, not widened in the test |
