# ADR 0081 — VS1: the verifier checks the claimed state instead of re-solving it

**Status:** **Proposed, 2026-12-15** (design lane, `specifier`, LINE07-VS1; brief `docs/briefs/LINE07-VS1.md`). Takes
effect when Accepted on a signed Decision Desk card; no branch built on it merges before that.
**Authority for the mathematics:** `docs/derivations/VS1-certificate-checks.md` (cited as "the derivation", §n).
**Reference values:** `docs/derivations/scripts/vs1_reference.json`, generator `vs1_reference.py` (`--check`), cited
as `[vs1: <key>]`.
**Amends, by pointer** (each section's text stands until this ADR is Accepted; the replacement text is in "Amended
text" below): ADR 0063 D8 and the reading of E-F4-8; ADR 0064 D7 (the verifier's stability check at C > 1); ADR 0065
D11 ("Stream points", finding F6S-a); ADR 0080 D7.8 (a clarification). It changes the meaning, not the ids or the
corpus results, of four check ids covered by ADR 0080 D2.3 (table in D8).
**Why one new ADR, not three amendments:** the change crosses the verifier sections of three accepted ADRs and one rule
of ADR 0080, and it is one decision with one set of exit tests. FL1 amends ADR 0064 (Amendment 4, proposed,
1227f2a1) at the same time; a separate file keeps the two texts apart. Their one overlap, `v2_certificate.py:326`, is
compatible in either merge order: FL1 keeps today's check exact by running the amended flash on both sides, and D3
below makes the check independent of the flash (VS1-Q5).

## Context

On F5 (the X08 decanter, wp/RR f7952f53) `certify` takes 33.0 s of a 44.7 s profiled run, 2.8 times the solve, because
it re-runs discovery: the drum's PH point is re-flashed twice (44 cold TP flashes each, the bisection closing on the
invariant point T₃), and each outlet is re-flashed from (P, h), which for a saturated outlet again bisects onto a
phase boundary (33 TP flashes for V and for L). The derivation shows that a claimed state which passes the TP checks
and one global tangent-plane search is the unique (P, h) equilibrium (its Theorem 4.5, under premises it states and
asserts at the registered states), that a routed outlet inherits its point's tangent plane and stability (Corollary
4.6), and that re-flashing a saturated outlet from (P, h) is ill-posed in its phase set within the certificate's own
energy tolerance (§4.7 N3: the flip threshold at F5's vapour is 3.35e-6 W, 1.05e4 times below τ_E).

## Decisions

### D1. The claim

For every non-dormant state point the verifier judges a **claimed state**: the signature labels in order, T, P, and
per active slot its phase model, held root (a `single` method's root index; none for `split`) and component amounts in
the method's order. The claim is captured once, at the start of `certify`, **by value**, from the solver model's
evaluation at the x handed to `certify` (`solver_model.evaluate(point, inputs(x))`: its T, `phase_amounts`, `roots`,
signature). It is the answer under test, like x, never a cache: no value the verifier computes is served from it.
`V2Evidence` is unchanged. A capture that raises (a refusal at x) fails `state_point.<point>` with reason
`claim_absent(<refusal>)`, and the point's `phase_admissibility.<point>.*` rows are `unsupported(claim_absent)`.
Dormant points (ADR 0065 D6) are not captured and keep `not_applicable(ZERO_FLOW)`.

### D2. Opening at the claim: no rediscovery in default mode

Every fresh model opens a non-dormant point **at its claim**: the claim's signature, the fixed-set state seeded from its
floats, with no unrestricted flash (ADR 0064 D1 "Unrestricted flash"), no bracketed search and no TP flash. Its
evaluation at x is ADR 0064 D1's fixed-set solve from that seed; its implicit-function derivatives feed check (8);
`discover` returns the claimed phases evaluated on the fresh face, which R3's routing and the zero-flow form selection
read. A fixed-set solve that fails is a refusal, as today (`fresh evaluation refused`).

### D3. Check (2) `state_point.<point>`: recomposition at the phase models

At each claimed phase (T, P, x_j = n_j / Σ n_j, model, root), every output of the fresh face is compared **bitwise**
with the solver face's output at the identical inputs. Value: the number of differing floats; tolerance 0.0; pass iff
0. This is E-F4-8's claim (a fresh composition is the same function), now independent of how either side found the
state, so a change to the solver's discovery (FL1) no longer moves it. `Certified.recomposed_floats` counts the floats
compared.

### D4. Check (5) on the claim

`phase_check`'s rows judge the claim's floats **as given** (no Newton step): `amounts`, `balance`, `equilibrium`
(1e-10), `spec` (τ_E, or τ_E/T at PS), `stability`, with today's tolerances and dispatch.

- **D4.1 Stability at C > 1: an independent trial-set search** (`verify/tpd_search.py`, importing nothing of
  `openflowsheet.phase`). Plane: d_i of the first active phase whose support holds the point's. Starts, in this order,
  identical starts run once: for each active phase j in signature order, with base b = x_j: the start as-is on the
  minimum-Gibbs root, `wilson_vapour` (b·K), `wilson_liquid` (b/K); then `near_pure[i]` once per support component
  (others 1e-10), as ADR 0064 D2 defines the generators and the K source. Each start on each fluid model of the method.
  Each minimises tm* (substitution then Newton, gradient ≤ 1e-12; caps 30 and 30) and ends as **witness** (final
  tm* < −τ_tm, also at a cap; derivation Lemma 2), **trivial** (within τ_comp of an active phase on the same root,
  Q5.R3), **stationary** or **unconverged** (a cap without a witness). The row fails iff a witness exists (the least
  tm*, ties by start order); is `unsupported(tpd_unconverged(<start>))` iff a start is unconverged and none witnesses;
  keeps ADR 0064 D7's `near_critical` and `near_spinodal`; else passes at claim level `local` (`exact` where the face
  declares composition-free K, as now), the limitation text byte-identical. Its value is the least tm* over non-trivial
  ends. At π = 1 the starts are the solver's own trial set plus the as-is start. A stated witness is still re-checked by
  `recheck_witness` (Q5.A3).
- **D4.2 Canonical claims.** The `signature` row also fails, with reason `claim_not_canonical(<cause>)`, first cause
  in this order: `duplicate` (two slots of one model within τ_comp in composition, and in ln v under FLUID),
  `below_tau_beta` (a slot with amount < τ_β · Σ n), `slot_limit` (more than C slots at TP or C + 1 otherwise; C the
  components with z_i > 0). These are ADR 0064 D1's merge, removal and limit rules.

### D5. Stream points (replaces ADR 0065 D11's "Stream points" paragraph)

For every flowing material connection, the derived state's **source**, in order: **(a) point-bound**, a non-dormant
point of the producer side whose amount inputs are the connection's amount variables and whose P is bitwise the
connection's P at x: that point's claim; **(b) routed**, a routed port (D9) of a point whose P is bitwise the
connection's: the routed phases at the point's (T, P); **(c) otherwise**, the connection's PH point re-flashed on the
fresh model (today's `stream_point_checks`, kept with its behaviour). For (a) and (b): per component
|n_c − Σ_{j∈port} n_j,c| ≤ `KIND_TOLERANCE["molar_flow"]`, |ṁĥ − Σ_{j∈port} n_j h_j| ≤ τ_E of the producer unit
(`unsupported` without τ_E), T inside the method's domain; no tangent-plane search (derivation Corollary 4.6). The check
`stream_point.<connection>` fails `stream_point_refused(<connection>)` when its source point has no accepted claim
through a refusal or (c)'s re-flash is refused, fails `stream_point_inconsistent(<connection>, <n|h>)` when a row
exceeds its tolerance, else passes; a dormant connection stays `not_applicable(ZERO_FLOW)`. Such a run is never
`VERIFIED` when the check fails. The derived `StreamPoint` (T, signature, amounts) is the source's; its labels are
rendered as the method's opening renders that phase set (Q4.R3). `Certified` gains `stream_sources:
tuple[(connection, "point" | "routed" | "rediscovered"), ...]`, a side number outside the certificate.

### D6. The audit keeps rediscovery

`certify(evidence, policy, audit=True)` adds, on a third fresh composition: per non-dormant point
`audit.rediscovery.<point>` (category `phase_admissibility`): the point opened by ADR 0064 D1's unrestricted flash at x,
pass iff its signature equals the claim's, |T − T_claim| ≤ 1e-9 T and each slot's amounts are within
`KIND_TOLERANCE["molar_flow"]` after label matching; per source-(a)/(b) connection `audit.stream_point.<connection>`
(category `bounds_and_domain`): today's re-flash, pass iff its signature equals the derived one and T is within 1e-9
relative. Both required in audit mode; absent otherwise. **When:** on request; in two CI tests (F5 cold, FB-04); once per
release candidate over every v2-compiled end-to-end case of the corpus (the RC preflight list). Never automatically.
An audit failure is a STOP to the design lane (derivation §6).

### D7. Independence (clarifies ADR 0080 D7.8)

Fresh providers and no shared cache, as today. The verifier reads the solver's answer by value (x, and the claim of
D1), and the solver's phase models only in check (2). The audit uses its own fresh composition. The judgement code
(`phase_check`, `tangent_plane`, `tpd_search`) imports nothing of `phase/`.

### D8. Interaction with ADR 0080

| ADR 0080 | Effect |
| --- | --- |
| D2.3 kept exact | No check id is added or removed in default mode; every corpus (id, result) and status is expected unchanged (E-VS1-2.2); a change is a STOP, never a re-pin. The meanings below change; new reasons `claim_absent`, `claim_not_canonical`, `stream_point_inconsistent`, `tpd_unconverged`; audit ids exist only with `audit=True` and are not in F0 M5 |
| D2.8 X08 discrete identity | stream derived states' discrete fields unchanged (E-VS1-1.6, 2.3) |
| D2.9 same algorithm bitwise (E-F4-8) | E-F4-8 is read at the face (D3): still bitwise, now independent of the discovery algorithm |
| D3.5, D4 | certificate floats (row values, `recomposed_floats`) move; re-pinned under D4 with reason "VS1"; the solver's numbers do not move |
| D5 (S6 end to end) | VS1 is judged by E-VS1-1 and E-VS1-2 against its parent; S6 uses this verifier afterwards |
| D7.8 | kept, clarified (D7) |
| OQ-10 (backend) | unaffected |

| Check id | Before | After |
| --- | --- | --- |
| `state_point.<p>` | the fresh rediscovery's point values bitwise equal to the solver's; signatures equal | D3 at each claimed phase; `claim_absent` (D1) |
| `phase_admissibility.<p>.stability` (C > 1) | `local`: active phases as trials only | D4.1's search |
| `phase_admissibility.<p>.signature` | labels are the active phases | plus D4.2 |
| `phase_admissibility.<p>.{amounts, balance, equilibrium, spec}` | on the verifier's rediscovered point | on the claim (D4) |
| `stream_point.<c>` | PH re-flash; fails only on refusal | D5; also fails on inconsistency |
| `residual.*`, regularity, `phase_routing`, `zero_flow_form.*` | points opened by rediscovery | points opened at the claim (D2); results unchanged, floats move at roundoff |

## Alternatives rejected

- **Verifier-local reuse of a freshly computed flash** (codex F5-REV-1 finding 2, short term): keeps one rediscovery per
  point and check (2)'s path dependence; no correctness gain over checking.
- **Keep rediscovery and make it cheaper through FL1 alone:** FL1 cuts a drum flash from 44 to about 10 TP flashes, but
  three rediscoveries and four re-flashes remain, and so does the saturated-outlet ill-posedness (N3).
- **Check (2) within a tolerance at the point level:** loses E-F4-8's exactness; D3 keeps it at lower cost.
- **The solver's `phase.stability.tangent_plane` on a fresh evaluator for D4.1:** cheaper to build, but the judgement
  would be the solver's own code, against ADR 0064 D7.
- **A tangent-plane search per stream:** unnecessary by Corollary 4.6; the per-phase bases of D4.1 contain its starts.
- **Rediscovery as a fallback when a claim is refused:** a refused claim is a wrong answer, so the status is FAILED
  either way; the fallback adds a flash and hides which part of the answer was wrong.
- **An automatic audit on near-threshold tm\*:** every saturated outlet has tm* = 0 at its siblings, so the trigger would
  restore the old cost.
- **The overall composition z as an extra base:** VS1-Q7.

## Affected requirements

ADR 0063 D8, E-F4-8 (reading); ADR 0064 D7, E-F5-3 (Q5.A3 kept), E-F5-9 (unchanged); ADR 0065 D11, E-F6-22 (expectation
unchanged); ADR 0080 D2.3, D2.8, D2.9, D7.8; support-matrix promise P3 ("VERIFIED certifies residuals at registered
tolerances"): preserved.

## Migration impact

No schema, stored artifact, released number, solver float or replay changes. `V2Evidence` and `SolutionCertificate` are
unchanged; `Certified` gains `stream_sources`. F0: M5 expected unchanged (E-VS1-2.2); nothing the solver computes moves,
so M2, M4 and M7 do not move. Certificate floats and `recomposed_floats` are re-pinned under ADR 0080 D4. Two test seams
move and are recorded: `tests/f6/test_fb04_verified.py`'s `_OneUlp` (check (2)'s mutation) moves from the solver model's
point evaluation to the solver face (E-VS1-9.3), and `tests/f6/test_x08_r7_saturated_point.py`'s spy follows the re-flash
function if its entry moves; its pinned `TABLE` does not change (E-VS1-2.3).

## Amended text (applies on acceptance)

- **ADR 0063 D8** reads: "A v2 run is recomposed from its data lock (fresh `compose`, no shared cache); every state
  point is re-evaluated at the run's claimed phase state (ADR 0081 D1, D2), and its recomposition is judged bitwise at
  the phase models' outputs (ADR 0081 D3)." **E-F4-8** reads "… equals the solver-side phase-model values bitwise at
  every claimed phase (ADR 0081 D3)".
- **ADR 0064 D7**, after "…every witness with a fresh composition (Q5.A3).": "It judges the run's claimed state (ADR
  0081 D1); at C > 1 its stability check is ADR 0081 D4.1's trial-set search."
- **ADR 0065 D11**, the paragraph "Stream points (finding F6S-a)" is replaced by ADR 0081 D5.
- **ADR 0080 D7.8** gains: "The verifier reads the solver's answer (x and each point's claimed state, ADR 0081 D1) by
  value, and the solver's phase models only in check (2)."

## Exit tests (F0 PASS implied on each; values from `[vs1: …]`; tolerance arguments in the derivation §7)

Bands: "±1 %" and "1e-3 relative" compare the code's response with the reference's response to the same perturbation
(the code-to-reference gap moves a response by about 1e-6 relative, VS1-Q8; a wrong first phase moves it by 16.6 %).
"Bitwise" is ADR 0080 D1's. Every assertion's measured value goes into the package's decisions file.

**E-VS1-1 F5 cold, default mode.**
1. Status VERIFIED; every check's (id, result) equal to the parent commit's certificate on the same x.
2. Under `certify`: 0 calls of `_bracketed`, `_spec_bracket`, `_tp` and the unrestricted flash, counted by wrapping
   (as F5 Test 2 did). Exact. (Non-vanishing twin: E-VS1-10.4.)
3. D4.1 starts: 11 at `decanter#drum`, 8 at the feed point `[vs1: starts]`; minimisations = starts × 1. Exact.
4. PR `evaluate` calls under `certify` ≤ 1 500 (derivation §5.4: worst case 1 160 at the caps); the measured count and
   the parent's are quoted (VS1-Q2).
5. `stream_sources`: `I` point, `V`, `L`, `H` routed, none rediscovered. Exact.
6. Each outlet's `StreamPoint.temperature` bitwise equal to the drum claim's T; one phase; rendering equal to the
   parent's `StreamPoint` rendering; `I`'s equal to the feed point claim's T bitwise.
7. `phase_admissibility.decanter#drum.stability` passes at claim level `local`, limitation text byte-identical.
8. Reported, not asserted: `certify` wall time, median of 3 on a quiet host (the cost model expects under 1 s).

**E-VS1-2 FB-04 and the corpus.**
1. FB-04 VERIFIED; every (id, result) equal to the parent's.
2. F0 M5 and the `coverage_matrix --check` rows keep every (id, result, reason) and status; every assertion of the
   expected-refusal and mutation tests holds unchanged, except the re-targeted seam of E-VS1-9.3. On a mutated state
   the one registered class of change is E-VS1-7.3's (a moved ĥ on a source-(a) or (b) connection now also fails
   `stream_point`); the build lane lists every certificate in the test suites where it occurs. Any other change is a
   STOP (VS1-Q6).
3. `tests/f6/test_x08_r7_saturated_point.py`'s `TABLE`: unchanged bitwise.
4. `tests/x08/test_decanter.py` A22 and A23 pass unchanged (outlet T within 1e-8 relative of T₃).

**E-VS1-3 The Corollary at F5 (test-only).**
1. For each outlet V, L, H, D4.1's search with that outlet's phase as the only active phase at the drum claim's
   (T, P): result pass; least non-trivial tm* ≥ −1e-12 or none (the sibling floor is 5.42e-15
   `[vs1: drum.floor_53bit.sibling_tm_star]`; τ_tm is not the bar because a sibling at tm* = 0 is the expected end).
2. In at least one of the three runs a start ends at a sibling phase (|tm*| ≤ 1e-12, composition within τ_comp):
   the search reaches the shared plane's other points. A miss is a STOP (the search misses a minimum the scan shows).
3. At the drum claim itself the three as-is starts end trivial.

**E-VS1-4 Wrong claimed T at the drum** (the captured claim's T moved, nothing else; a test seam overrides a claim).
1. δ = +1e-4 K: `equilibrium` fails, value within ±1 % of `[vs1: drum.wrong_T."1e-4".equilibrium_row_by_first_phase]`
   for the claim's first phase (by composition: x_W ≈ 0.193 V, 1.894114e-5; ≈ 0.0019 L1 or ≈ 1 L2, 2.208091e-5).
2. `spec` fails, value within ±1 % of 1.366180 W.
3. `balance` and `amounts` pass with values bitwise equal to the unperturbed certificate's.
4. Status FAILED. 5. The same at δ = −1e-4 K (1.894115e-5 or 2.208093e-5; 1.366180 W).

**E-VS1-5 Wrong lever at the drum** (balance kept by construction).
1. Each slot's amounts n_j,i + ε v_j x_j,i with ε = −1.093934951922382e-4 mol/s and v = (V −1, L1 0.8083615695877840,
   L2 0.1916384304122160) `[vs1: drum.wrong_lever]`, x_j the claim's compositions: `spec` fails, value within ±1 % of
   3.513054 W (100 τ_E).
2. `balance`, `equilibrium` and `amounts` pass (the balance moves by about 1e-12 mol/s, against 3.1e-8).
3. Status FAILED.

**E-VS1-6 Metastable claimed phase sets.**
1. F5's drum claimed as superheated L1 + L2 at its own inputs: built on the method by the fixed-set solve at {FLUID,
   FLUID.2}, both on the liquid root, from `[vs1: metastable.drum_LL]` (T_m 377.5437 K, x_W^L1 0.008610780,
   x_H^L2 8.284e-15, n 60.521 / 39.479 mol/s; VS1-Q4), its T within 1e-5 K of T_m. `equilibrium`, `balance`, `amounts`
   and `spec` pass; `stability` fails with a witness; least tm* within 1e-3 relative of −2.605454; witness w_W within
   1e-3 of 0.30499; status FAILED.
2. F5's method, a TP point at 300 K, 101 325 Pa holding one liquid at z_W = 0.0099 on the liquid root (verifier level):
   `stability` fails, least tm* within 1e-3 relative of −23.49021, witness w_W > 0.99; `amounts`, `balance` pass;
   `equilibrium` not applicable.
3. MG (`split`, the X08 MG method of `tests/f5/x08_methods.py`), one LIQUID at z_A = 0.25, 300 K, 1e5 Pa: `stability`
   fails, least tm* within 1e-3 relative of −0.06773829, the witness on the LIQUID model with w_A within 1e-3 of
   0.86391; no witness on the VAPOR model (its tm* is +0.640).
4. Twins: the method's own TP flash at the (T, P, z) of 6.2 and 6.3 gives claims whose `stability` passes.

**E-VS1-7 A stream with the wrong ĥ.**
1. x[`V~h`] + 2.4059125115235207 J/kg (100 τ_E / ṁ_V): `stream_point.V` fails `stream_point_inconsistent(V, h)`,
   value in [99 τ_E, 101 τ_E] = [3.477923, 3.548185] W; `residual.dec_h_vapor` fails.
2. x[`V~h`] + 0.0002405912511523521 J/kg (0.01 τ_E / ṁ_V): `stream_point.V` passes.
3. The registered change: at the parent commit 7.1's `stream_point.V` passes (the re-flash finds a state at the shifted
   ĥ); recorded old against new in the decisions file.
4. E-F6-22 (x[`S2~h`] = 5.0e7 J/kg) keeps `stream_point_refused(S2)`; the build lane records S2's source.

**E-VS1-8 Canonical claims** (verifier level, F5's method, the drum claim's T, P and V, L2 compositions).
1. A TP point at the V outlet's amounts N y, claimed as V (N y − f N x_L2) + L2 (f N x_L2): at f = 3e-12 every row
   passes; at f = 3e-13 `signature` fails `claim_not_canonical(below_tau_beta)` and every other row passes (the
   equilibrium values are about 1.24e-11 and 1.24e-12 `[vs1: canonical]`, both below 1e-10).
2. The drum claim with L1 split into two slots of equal amounts and identical composition on the same root:
   `signature` fails `claim_not_canonical(duplicate)`; `equilibrium`, `balance` and `spec` pass.

**E-VS1-9 Independence.**
1. At `certify` entry every fresh provider's exact cache holds 0 entries.
2. Poison: after the capture, every solver-side exact-cache value set to NaN (test seam); every check other than
   `state_point.*` keeps (id, result, value bitwise).
3. A solver face whose ln φ output is moved by one ulp at one phase fails `state_point.<point>` with value ≥ 1, on FB-04
   and on F5 (the re-targeted `_OneUlp`); the same ulp on the solver model's point evaluation (today's seam) passes
   `state_point` and every row: a one-ulp claim is a valid claim (recorded as the seam's move).
4. `verify/tpd_search.py` imports nothing of `openflowsheet.phase` (pinned as `tests/f5/test_stability_cgt1.py` pins
   `tangent_plane.py`).

**E-VS1-10 Audit.**
1. F5 cold with `audit=True`: every `audit.rediscovery.*` and `audit.stream_point.*` passes; the T differences quoted.
2. FB-04 the same.
3. The audit certificate's checks are the default certificate's, (id, result) equal, plus the audit ids; status equal.
4. Under the audit the counters of E-VS1-1.2 are > 0.

## Work orders

Build lane, Opus, in order, on `wp/VS1` (`.claude/worktrees/vs1`); one `reviewer` pass before the merge, which also
needs this ADR Accepted.

| WO | Scope | Acceptance |
| --- | --- | --- |
| WO-VS1-1 | `verify/tpd_search.py` (D4.1) and the C > 1 `stability` row; D4.2 in the `signature` row | E-VS1-6.2 to 6.4, E-VS1-8, E-VS1-9.4; D4.1's start count on a built drum point (11); `tests/f5/test_phase_check*.py`, `tests/f5/test_stability_cgt1.py` and the F5 suite unchanged |
| WO-VS1-2 | D1 capture; `MaterialModel.open_claimed` and `discover` at the claim (D2); D3; check (5) on the claims (no `verify:` point opened); the claim-override seam; `_OneUlp` re-targeted | E-VS1-1.1, 1.2 (points), 1.7; E-VS1-2.1, 2.2; E-VS1-4; E-VS1-5; E-VS1-6.1; E-VS1-9.1 to 9.3; the surface suites |
| WO-VS1-3 | D5 sources, rows and reasons; `stream_sources`; the re-flash kept for (c) and the audit | E-VS1-1.5, 1.6; E-VS1-2.3, 2.4; E-VS1-3; E-VS1-7 |
| WO-VS1-4 | D6 audit, its two CI tests and the RC preflight entry (`docs/derivations/release-procedure.md`); the count harness and timing report; manifest with its harvest rows | E-VS1-10; E-VS1-1.2 (streams), 1.4, 1.8; F0 on the branch |

Each report quotes the measured counts, each control's value against its band, and every (id, result) change found;
the only expected ones are E-VS1-7.3 and E-VS1-9.3's seam. A value outside its band is reported to the design lane,
which amends the derivation; the harness does not bend (rule 6).

## Open questions

VS1-Q1 to VS1-Q10 in the derivation §10, each with its default; work proceeds on the defaults.

## What this ADR does not establish

Global stability beyond the trial set (claim level `local` stays); the premises M1 and M3 on runs other than the
registered states; the provider's correctness; empirical validation (F5's PR parameters and MG are synthetic); streams
without a claim source (they keep the re-flash); solver speed or FL1's flash; certificate float identity (relaxed under
ADR 0080 D4). Derivation §9 states each.
