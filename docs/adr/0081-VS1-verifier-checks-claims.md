# ADR 0081 — VS1: the verifier checks the claimed state instead of re-solving it

**Status:** **Accepted, 2026-12-16** (the user, Decision Desk `ofs-line07-vs1-accept`, choice A, signed
2026-12-16T07:24:36Z, with the VS1-Q1, Q7, Q11 defaults). Proposed 2026-12-15 (design lane, `specifier`, LINE07-VS1;
brief `docs/briefs/LINE07-VS1.md`). **Amended in place by
the fix round of 2026-12-16** (LINE07-VS1-FIX; section "Fix round (2026-12-16)" at the end; log `docs/VS1_DECISIONS.md`).
**Authority for the mathematics:** `docs/derivations/VS1-certificate-checks.md` (cited as "the derivation", §n).
**Reference values:** `docs/derivations/scripts/vs1_reference.json`, generator `vs1_reference.py` (`--check`; 127
claims), cited as `[vs1: <key>]`; STAB1's `docs/derivations/scripts/stab1_reference.json` cited as `[stab1: <key>]`.
**Trial set:** ADR 0064 Amendment 5 (`docs/adr/0064-F5-phase-equilibrium.md` :462, STAB1, proposed), cited by its
decision ids 64-l, 64-m, 64-n; it is not restated here.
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
and a global tangent-plane search is the unique (P, h) equilibrium (its Theorem 4.5, under premises it states and
asserts at the registered states, including contact injectivity M3 over every zero-TPD contact), that a routed outlet
inherits its point's tangent plane and stability (Corollary 4.6), and that re-flashing a saturated outlet from (P, h)
is ill-posed in its phase set within the certificate's own energy tolerance (§4.7 N3: the first flip at F5's vapour is
at 7.95e-7 W, 4.4e4 times below τ_E). The verifier's search is finite and local (claim level `local`); what default mode
does and does not establish about independence is stated in D7. STAB-1 (the solver's trial set never entered the
vapour branch; ADR 0064 Amendment 5) is the defect under D4.1: the verifier runs Amendment 5's rules on a superset of
the solver's jobs.

## Decisions

### D1. The claim

For every non-dormant state point the verifier judges a **claimed state**: the signature labels in order, T, P, and
per active slot its phase model, held root (a `single` method's root index; none for `split`) and component amounts in
the method's order. The claim is captured once, at the start of `certify`, **by value**, from the solver model's
evaluation at the x handed to `certify` (`solver_model.evaluate(point, inputs(x))`: its T, `phase_amounts`, `roots`,
signature). It is the answer under test, like x, never a cache: it carries **no output, residual, derivative or
iteration count**, and no value the verifier computes is served from it. `V2Evidence` is unchanged. A capture that
raises (a refusal at x) fails `state_point.<point>` with reason `claim_absent(<refusal>)`, and the point's
`phase_admissibility.<point>.*` rows are `unsupported(claim_absent)`. Dormant points (ADR 0065 D6) are not captured and
keep `not_applicable(ZERO_FLOW)`. A test seam may override a captured claim (E-VS1-4 to 6, 11, 12); D1.1 is what makes
an override meaningful.

### D1.1 Binding the claim to x (fix round; VERIFY-1, codex VS1-CHK item 1)

Before any fresh evaluation, the verifier derives per non-dormant point **from x and its own fresh composition only**
(never from the claim): the amounts n (the point's amount variables), the spec pair (P; T at TP; the h or s target at
PH or PS, formed from x as `native_target` forms it), the support S = {i : n_i > 0}, the method's component order, its
phase models and each model's root range. The claim is **bound** iff every test below holds; the first that fails, in
this order, is the cause:

1. `nonfinite`: every float of the claim (T, P, every amount) is finite;
2. `P`: the claim's P is bitwise x's P;
3. `T`: at TP the claim's T is bitwise x's T; at PH or PS the claim's T lies inside the method's temperature domain;
4. `support`: each slot's amount vector has the method's length, is exactly 0.0 at every component outside S, and
   has a positive total (a zero slot has no composition);
5. `model`: each slot's model is a phase model of the method and a candidate at the point;
6. `root`: under `single` the slot's root index is one the fresh face reports present at the slot's (T, P, x_j);
   under `split` there is none;
7. `label`: the claim's signature equals, slot for slot, the signature the method's rendering gives the claimed slots
   (ADR 0064 Q4.R3 order, Q4.R6 families).

An unbound claim fails `state_point.<point>` with reason `claim_unbound(<cause>)`; the point is not evaluated further:
its `phase_admissibility.<point>.*` rows are `unsupported(claim_unbound)`, and its source-(a)/(b) streams follow D5's
parent rule. The spec row's target is always x's, never the claim's. On a real run the claim is the solver model's
evaluation at x, so binding fails only when the capture is wrong or a seam overrides it: no corpus (id, result) moves.

*Amended 2026-12-19 (Accepted, card `ofs-line07-w3-accept` A; W3 rulings §16.4, HR1-3).* "Under `single` a held root names a density branch (ADR 0064 Q4.R6, W3 rulings §12): test 6 holds iff the held root reads a present root at the slot's (T, P, x_j) (`held_root`), and D6's matching compares the branch each slot reads at its own state (W3 rulings §16)."

### D2. Opening at the claim: one state, no rediscovery in default mode (amended, codex VS1-CHK item 2)

Every fresh model opens a bound point **at its claim**: the claim's signature, slots, roots and T, with no
unrestricted flash (ADR 0064 D1 "Unrestricted flash"), no bracketed search, no TP flash and **no Newton step at x**.
At x's input bits the point's state is the claim itself; every output the fresh model reports there (point outputs,
routed port quantities, the implicit-function rows that feed check (8), the zero-flow form selection R3 reads) is a
fresh face evaluation at the claim's (T, P, x_j, root), and the fixed-set residual is recomputed on the fresh face.
So checks (1), (5), (7), (8) and R3 judge **one state, the claim**, and no wrong claim is repaired before it is judged.
This is, by design, the `_bits(inputs) == opened` branch of `material/model.py:851`; because D1's claim holds no
residual or iteration count, nothing on that branch is served from the solver. Away from x's bits (no default-mode
check is expected to evaluate there, VS1-Q12) ADR 0064 D1's fixed-set solve runs from the claim. A fresh evaluation
that raises is a refusal, as today (`fresh evaluation refused`). (The draft "fixed-set solve from the seed at x" is
withdrawn: it judged the claim in check (5) and a Newton-refined neighbour in checks (1) and (8).)

*Amended 2026-12-19 (Accepted, card `ofs-line07-w3-accept` A; W3 rulings §20.6).* "At a βP point on a `single` face at β\* ∈ {0, 1} (W3 rulings §17), the opening completes the claim with the incipient slot, which the claim does not carry and which adds nothing to any value: at one component the feed's composition on root 2 (β\* = 0) or 0 (β\* = 1); at more, the tangent-plane stationary point at the claim's (T, P) against the claimed slot, from the Wilson start of the incipient's side and held on that root. No claimed float moves and nothing else is solved; the incipient enters only the implicit-function rows. A completion that finds no stationary point or lands on the claimed slot, and any claimed opening whose rows are singular, refuses the fresh evaluation (`state_point.<point>`: `claimed_incipient(<point>: unsolved | trivial)`, `claimed_rows(<point>: singular)`) (W3 rulings §20)."

### D3. Check (2) `state_point.<point>`: recomposition at the phase models

At each claimed phase (T, P, x_j = n_j / Σ n_j, model, root), every output of the fresh face is compared **bitwise**
with the solver face's output at the identical inputs. Value: the number of differing floats; tolerance 0.0; pass iff
0. This is E-F4-8's claim (a fresh composition is the same function), now independent of how either side found the
state, so a change to the solver's discovery (FL1) no longer moves it. `Certified.recomposed_floats` counts the floats
compared. D3 no longer sees the point-level assembly (mixture outputs, routing): a solver-side assembly defect shows
in the fresh residual rows at x, in check (5)'s spec row and in D5's rows (control E-VS1-11.5). `state_point.<point>`
also carries D1's `claim_absent` and D1.1's `claim_unbound`.

### D4. Check (5) on the claim

`phase_check`'s rows judge the claim's floats **as given** (no Newton step): `amounts`, `balance`, `equilibrium`
(1e-10), `spec` (τ_E, or τ_E/T at PS; target from x, D1.1), `stability`, with today's tolerances and dispatch.

- **D4.1 Stability at C > 1: the verifier's trial search** (`verify/tpd_search.py`, importing nothing of
  `openflowsheet.phase`; amended by the fix round). It applies ADR 0064 Amendment 5's rules in its own code: the job
  rules of 64-l items 1, 2 and 4; its end classes and their priority, the reporting root, witness retention at every
  evaluation and the separate witness record; 64-m's result order; 64-n's `tm_min`. It runs them on a **superset of
  the solver's jobs with no skip rule** (64-l item 3 is not applied; DECISION LINE07-STAB1-skip):
  - *Plane:* d_i of the first active phase whose support holds the point's (the solver's reference phase).
  - *Jobs*, in this order, on each candidate fluid model: for each active phase j in signature order, base b = x_j:
    `as_is[j]` (b, on the least-Gibbs root at every evaluation), `wilson_vapour[j]` (b·K), `wilson_liquid[j]` (b/K);
    then `near_pure[i]` per support component (others 1e-10); then `ideal_vapour` (W = exp(d) on the support, held on
    the largest present root) on a `single` model whose face has R ≥ 2 roots. K and the generators are ADR 0064 D2's.
    The solver's final test runs the j = 1 Wilson jobs, `near_pure` and `ideal_vapour` from the same reference
    (`phase/trials.py` `run_trials(reference=…)`), so the verifier's jobs contain the solver's; the as-is starts and
    the other bases are the verifier's additions. Jobs merge only when identical in model, root policy and start W
    bitwise. At F5: 12 jobs at the drum, 9 at the feed point, no merge `[vs1: starts, start_jobs]`.
  - *Minimiser:* substitution then Newton, gradient ≤ 1e-12, at most 30 + 30 iterations and **at most 60 face
    evaluations per job**, a line-search point counting as an evaluation (the evaluation budget, E-VS1-1.4).
  - *Result*, the first that applies: `fail` iff a witness is retained at any evaluation of any job (Lemma 2), value
    the witness's score (ties by job order), the witness record {job, evaluation, W, reporting root, score,
    `terminal`} in the row; `unsupported` with `near_critical` or `near_spinodal` by ADR 0064 D7; `unsupported(
    tpd_unconverged(<job>))` iff a job ended `capped` or `nonfinite` (64-m's `trial_search_incomplete`);
    `unsupported(tpd_unanswered(<model>))` iff a candidate model has no answered job (64-m's
    `trial_search_refused`); else `pass` at claim level `local`, value the least tm* over `stationary` ends, the
    limitation text byte-identical. Where the face declares composition-free K the claim may be `exact` and today's
    closed-form check of every inactive model is kept unchanged.
  - A solver-reported `unsupported` stability claim stays `unsupported` (the verifier never upgrades a claim); a
    solver-stated witness is still re-checked by `recheck_witness` (Q5.A3).
- **D4.2 Canonical claims.** The `signature` row also fails, with reason `claim_not_canonical(<cause>)`, first cause
  in this order: `duplicate` (two slots of one model within τ_comp in composition, and in ln v under FLUID),
  `below_tau_beta` (a slot with amount < τ_β · Σ n), `slot_limit` (more than C slots at TP or C + 1 otherwise; C the
  components with z_i > 0). These are ADR 0064 D1's merge, removal and limit rules.

### D5. Stream points (replaces ADR 0065 D11's "Stream points" paragraph; amended, codex VS1-CHK item 5)

For every flowing material connection, the derived state's **source**, in order: **(a) point-bound**, a non-dormant
point of the producer side whose amount inputs are the connection's amount variables, whose method is the
connection's and whose P is bitwise the connection's P at x: that point's claim; **(b) routed**, a routed port (D9) of
such a point (same method, P bitwise the connection's): the port's phases at the point's (T, P); **(c) otherwise**,
the connection's PH point re-flashed on the fresh model (today's `stream_point_checks`, kept with its behaviour). A
connection that meets neither (a) nor (b), for example by a pressure mismatch, is (c), and `stream_sources` records it,
so the fall is never silent (VS1-Q3).

- **Membership** (b): the port's phases are those the **fresh** model's routing (ADR 0065 D9, R3 on the fresh
  composition, at the claim) assigns at x; never the claim's or the solver's assignment.
- **Parent rule:** (a) and (b) confer a result only from a verified parent: the source point bound (D1.1), its
  `state_point` and every `phase_admissibility` row `pass`. Otherwise the stream's row is
  `unsupported(stream_point_unsourced(<connection>, <point>))`: never a pass, never a fall to (c).
- **Rows** for (a) and (b): per component |n_c − Σ_{j∈port} n_j,c| ≤ `KIND_TOLERANCE["molar_flow"]`;
  |ṁĥ − Σ_{j∈port} n_j h_j| ≤ τ_E of the producer unit (`unsupported` without τ_E); T inside the method's domain; no
  tangent-plane search (derivation Corollary 4.6). The enthalpy row is **extensive**, as the energy-balance rows are: a
  stream of small ṁ passes with a specific error up to τ_E/ṁ (control E-VS1-12.4). The derived state is the routed
  subset by definition, exact in amounts only to τ_E/(h_V − h_cond) (1.094e-6 mol/s at F5's V, 35.3 times the
  molar-flow tolerance `[vs1: streams.reflash_flip.condensate_bound_mol_per_s]`; derivation §4.8).
- **Results:** `stream_point_refused(<connection>)` when (c)'s re-flash is refused or the source has no claim
  (`claim_absent`); `stream_point_unsourced(<connection>, <point>)` by the parent rule;
  `stream_point_inconsistent(<connection>, <n|h>)` when a row exceeds its tolerance; else pass; a dormant connection
  stays `not_applicable(ZERO_FLOW)`. Such a run is never `VERIFIED` when the check fails or is unsupported.
- The derived `StreamPoint` (T, signature, amounts) is the source's; its labels are rendered as the method's opening
  renders that phase set (Q4.R3). `Certified` gains `stream_sources: tuple[(connection, "point" | "routed" |
  "rediscovered"), ...]`, a side number outside the certificate.
- **The 12 wrong single-L1 tests of F5's run** (ADR 0064 Amendment 5's motive; STAB1 §1: the verifier's bracketed
  re-flash of `stream_point.L`): L is source (b), so in default mode its re-flash and those tests no longer run
  (E-VS1-1.2's counters). In audit mode `audit.stream_point.L` re-flashes on the fresh model with the base's trial set:
  on F5-trials-v1 the same intermediate tests pass single L1 wrongly (the re-flash still closes on the right set), on
  F5-trials-v2 job 2 finds their witnesses (STAB1.A11). In neither mode do they judge the claim.

### D6. The audit (amended, codex VS1-CHK items 4 and 6)

`certify(evidence, policy, audit=True)` adds, on a third fresh composition:

- per non-dormant point, `audit.rediscovery.<point>` (category `phase_admissibility`): the point opened by ADR 0064
  D1's unrestricted flash at x; pass iff its slots match the claim's one to one **by model, root and composition
  within τ_comp** (labels are not used to match), |T − T_claim| ≤ 1e-9 T, and each matched slot's amounts are within
  `KIND_TOLERANCE["molar_flow"]`. It is a differential test of the discovery path (same algorithm and generators, a
  different start: stage-wise from the feed), not an independent proof.
- per non-dormant point at C > 1, `audit.stability.<point>` (category `phase_admissibility`): D4.1's search with the
  base z = n/Σn added after the phase bases (`as_is[z]`, `wilson_vapour[z]`, `wilson_liquid[z]`, merged where
  identical, so nothing is added at π = 1), judged as D4.1. At F5: 15 jobs at the drum, 12 at the feed point `[vs1: starts_audit]`. These are the
  starts that do not depend on the claimed compositions (VS1-Q7).
- per non-dormant point whose support has exactly two components, `audit.scan.<point>` (category
  `phase_admissibility`): tm(w) = Σ_i w_i (ln w_i + ln φ_i(w) − d_i) against the point's plane at each of the 961 grid
  compositions u = ln(w_1/w_2) ∈ {m/2 : 41 ≤ |m| ≤ 320} ∪ {k/10 : |k| ≤ 200}, w_1 = 1/(1 + e^−u), w_2 = 1/(1 + e^u),
  on every candidate model (under `single`, on the least-Gibbs present root at w: a negative tm on any root implies
  one there, STAB1 Corollary 1). Fail iff a grid point has tm < −τ_tm (value: the least grid tm; its u and model
  reported); else pass. At any other support: `not_applicable(scan_support_not_binary)`, recorded. It is independent
  of the claimed compositions and of every start generator, and exhaustive only to the grid: a well narrower than the
  local step is missed (E-VS1-6.7).
- per source-(a)/(b) connection, `audit.stream_point.<connection>` (category `bounds_and_domain`): today's re-flash;
  pass iff its slots match the derived state's by model, root and composition within τ_comp and its T is within 1e-9
  relative; `unsupported(saturation_ambiguous(<connection>))` iff they differ only by slots that match sibling phases
  of the source point (by model, root and composition within τ_comp) and T is within the band (N3's ill-posedness,
  classified apart from a disagreement); else fail.

All four are required in audit mode and absent otherwise. **When:** on request; in two CI tests (F5 cold, FB-04); once
per release candidate over every v2-compiled end-to-end case of the corpus (the RC preflight list). Never
automatically. An audit `fail` is a STOP to the design lane (derivation §6); a `saturation_ambiguous` row is recorded
in the decisions file and is not a STOP.

### D7. Independence (clarifies ADR 0080 D7.8; rewritten by the fix round)

**Kept.** Fresh providers and no shared cache. The verifier reads the solver's answer by value (x, and the claim of
D1, bound to x by D1.1), and the solver's phase models only in check (2). The judgement code (`phase_check`,
`tangent_plane`, `tpd_search`) imports nothing of `phase/`. The audit uses its own fresh composition.

**What default mode establishes**, at the (T, P) bound to x, on fresh providers: the claim is canonical, non-negative,
balanced, equal in ln f to 1e-10 and on spec to τ_E (or τ_E/T), its recomposition is bitwise the solver's at every
claimed phase, the residuals and regularity hold at the claim itself, and no evaluation of any job of a start family
that **contains every job of the solver's final stability test** scores below −τ_tm.

**What default mode does not establish.** (i) Global stability: a witness outside every job's basin is missed (claim
level `local`). (ii) Independence from the solver's trial set: the verifier's jobs come from the same generator rules
(ADR 0064 D2, 64-l) on the same plane, so a coverage defect of the generators (STAB-1 was one) is shared and default
mode cannot reveal it. What it does reveal is a defect of the solver's trial code, a test the solver skipped,
misapplied or acted against, and every wrong component of the claim (§8 of the derivation). (iii) Independence from
the claim: the per-phase bases are the claimed compositions and the plane is the claim's, so a wrong claim chooses
part of its own starts (`near_pure` and `ideal_vapour` depend on it only through the plane). (iv) That the solver's
discovery reproduces the claim from x: a determinism property kept by ADR 0080 D2.1, D2.9 and F0 M7.

**What the audit adds.** Rediscovery: a second discovery path (a differential, same algorithm). `audit.stability`:
starts independent of the claimed compositions. `audit.scan`: for a binary support, the one check in either mode that
depends on neither the claimed compositions nor any start generator, so it is the only one that can refuse a wrong,
self-consistent claim that both discovery paths reproduce (E-VS1-10.5), to the grid's resolution. Neither mode tests
the provider (the same code on fresh instances) or the premises M1 to M3 at run time, and the audit covers the two CI
cases and the corpus at each release candidate, never user runs.

### D8. Interaction with ADR 0080

| ADR 0080 | Effect |
| --- | --- |
| D2.3 kept exact | No check id is added or removed in default mode; every corpus (id, result) and status is expected unchanged (E-VS1-2.2); a change is a STOP, never a re-pin. The meanings below change; new reasons `claim_absent`, `claim_unbound`, `claim_not_canonical`, `stream_point_inconsistent`, `stream_point_unsourced`, `tpd_unconverged`, `tpd_unanswered`; audit ids (`audit.rediscovery`, `audit.stability`, `audit.scan`, `audit.stream_point`) and the result reasons `saturation_ambiguous`, `scan_support_not_binary` exist only with `audit=True` and are not in F0 M5 |
| D2.8 X08 discrete identity | stream derived states' discrete fields unchanged (E-VS1-1.6, 2.3) |
| D2.9 same algorithm bitwise (E-F4-8) | E-F4-8 is read at the face (D3): still bitwise, now independent of the discovery algorithm |
| D3.5, D4 | certificate floats (row values, `recomposed_floats`) move; re-pinned under D4 with reason "VS1"; the solver's numbers do not move |
| D5 (S6 end to end) | VS1 is judged by E-VS1-1 and E-VS1-2 against its parent; S6 uses this verifier afterwards |
| D7.8 | kept, clarified (D7) |
| D7.12 | WO-VS1-2's edit of `material/model.py` moves `compiler_sha256` and every v2 `model_version` (migration impact) |
| OQ-10 (backend) | unaffected |

| Check id | Before | After |
| --- | --- | --- |
| `state_point.<p>` | the fresh rediscovery's point values bitwise equal to the solver's; signatures equal | D3 at each claimed phase; `claim_absent` (D1); `claim_unbound` (D1.1) |
| `phase_admissibility.<p>.stability` (C > 1) | `local`: active phases as trials only | D4.1's search (a superset of the solver's F5-trials-v2 jobs, no skip, retention) |
| `phase_admissibility.<p>.signature` | labels are the active phases | plus D4.2 |
| `phase_admissibility.<p>.{amounts, balance, equilibrium, spec}` | on the verifier's rediscovered point | on the claim (D4) |
| `stream_point.<c>` | PH re-flash; fails only on refusal | D5; also fails on inconsistency; `unsupported` under an unverified parent |
| `residual.*`, regularity, `phase_routing`, `zero_flow_form.*` | points opened by rediscovery | the claim itself (D2); results unchanged, floats may move at roundoff |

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
- **The overall composition z as a default-mode base:** VS1-Q7 (it is an audit base since the fix round).
- **A fixed-set Newton solve at x from the claim (the draft D2), with a drift bound back to the claim** (fix round):
  certifies two states (the claim in check (5), its refined neighbour in checks (1) and (8)) and needs a drift
  tolerance of its own; evaluating at the claim needs neither.
- **The skip rule S in the verifier** (fix round; STAB1 §10): the verifier's extra as-is starts can retain a witness or
  end where the solver would still run job 2, so a skipping verifier would not contain the solver's search.
- **A claim-independent search in default mode** (fix round): the binary scan costs 961 evaluations per binary point
  (about 2 s at 2.2 ms), against the user's speed requirement, and exists for binaries only; the z starts add cost
  without removing generator dependence. Both run in the audit (VS1-Q7, VS1-Q11).
- **A specific-enthalpy stream row** (fix round): stricter than the energy-balance rows it sits beside and
  ill-conditioned as ṁ → 0; the extensive row and its documented consequence (E-VS1-12.4) are kept.

## Affected requirements

ADR 0063 D8, E-F4-8 (reading); ADR 0064 D7, E-F5-3 (Q5.A3 kept), E-F5-9 (unchanged), Amendment 5 (64-l, 64-m, 64-n
applied in the verifier with no skip; STAB1-F2); ADR 0065 D11, E-F6-22 (expectation unchanged); ADR 0080 D2.3, D2.8,
D2.9, D7.8, D7.12; support-matrix promise P3 ("VERIFIED certifies residuals at registered tolerances"): preserved.

## Migration impact

No schema, stored artifact, released number, solver float or replay changes. `V2Evidence` and `SolutionCertificate` are
unchanged; `Certified` gains `stream_sources`. F0: M5 expected unchanged (E-VS1-2.2); nothing the solver computes moves,
so M4 and M7 do not move. Certificate floats and `recomposed_floats` are re-pinned under ADR 0080 D4. **Provenance
(codex VS1-CHK item 7):** WO-VS1-2 edits `material/model.py` (D2's `open_claimed`), which is in `COMPILER_MODULES`
(`compile/structure_v2.py`), so `compiler_sha256` and with it every v2 run's `model_version` move: one line per move in
`docs/VS1_DECISIONS.md` (old → new, commit, edited files) under ADR 0080 D7.12, pins re-taken in the same commit; the
build lane lists which F0 M2 corpus runs are v2-compiled (prediction: none, as Amendment 5's F0 note), and a move of M2
on any is reported under the pre-1.0 policy, not absorbed. Two test seams move and are recorded:
`tests/f6/test_fb04_verified.py`'s `_OneUlp` (check (2)'s mutation) moves from the solver model's point evaluation to
the solver face (E-VS1-9.3), and `tests/f6/test_x08_r7_saturated_point.py`'s spy follows the re-flash function if its
entry moves; its pinned `TABLE` does not change (E-VS1-2.3). Two classes of (id, result) change are registered, both on
mutated states only: E-VS1-7.3 (a moved ĥ on a source-(a) or (b) connection now fails `stream_point`) and E-VS1-12.7
(a stream whose source point is not verified is now `unsupported(stream_point_unsourced)`).

## Amended text (applies on acceptance)

- **ADR 0063 D8** reads: "A v2 run is recomposed from its data lock (fresh `compose`, no shared cache); every state
  point is evaluated at the run's claimed phase state, bound to x (ADR 0081 D1, D1.1, D2), and its recomposition is
  judged bitwise at the phase models' outputs (ADR 0081 D3)." **E-F4-8** reads "… equals the solver-side phase-model
  values bitwise at every claimed phase (ADR 0081 D3)".
- **ADR 0064 D7**, after "…every witness with a fresh composition (Q5.A3).": "It judges the run's claimed state (ADR
  0081 D1); at C > 1 its stability check is ADR 0081 D4.1's search, which applies Amendment 5's rules to a superset of
  the solver's jobs without the skip rule."
- **ADR 0065 D11**, the paragraph "Stream points (finding F6S-a)" is replaced by ADR 0081 D5.
- **ADR 0080 D7.8** gains: "The verifier reads the solver's answer (x and each point's claimed state, bound to x, ADR
  0081 D1, D1.1) by value, and the solver's phase models only in check (2). What default mode does not establish about
  independence, and what the audit adds, is ADR 0081 D7."

## Exit tests (F0 PASS implied on each; values from `[vs1: …]`; tolerance arguments in the derivation §7)

Bands: "±1 %" and "1e-3 relative" compare the code's response with the reference's response to the same perturbation
(the code-to-reference gap moves a response by about 1e-6 relative, VS1-Q8; a wrong first phase moves it by 16.6 %).
"Bitwise" is ADR 0080 D1's. Every assertion's measured value goes into `docs/VS1_DECISIONS.md`. An implementation that
cannot run an assertion reports it `blocked` with the reason there; a missing assertion is never a pass.

**E-VS1-1 F5 cold, default mode.**
1. Status VERIFIED; every check's (id, result) equal to the parent commit's certificate on the same x.
2. Under `certify`: 0 calls of `_bracketed`, `_spec_bracket`, `_tp` and the unrestricted flash, and 0 fixed-set solves
   at x's input bits, counted by wrapping (as F5 Test 2 did). Exact. (Non-vanishing twin: E-VS1-10.4.)
3. D4.1's jobs, counted from the search's job log (the minimiser wrapped, not the formula): 12 at `decanter#drum`, 9
   at the feed point `[vs1: starts]`, in the order `[vs1: start_jobs]` without the `z` jobs (the reference names the
   bases by phase in Q4.R3 order: L1, V, L2 are FLUID, FLUID.2, FLUID.3); 0 merges; minimisations = jobs. Exact.
4. PR `evaluate` calls under `certify` ≤ 1 500 (derivation §5.4: worst case 21 × 60 + 21 = 1 281 at the evaluation
   caps); the measured count and the parent's are quoted (VS1-Q2).
5. `stream_sources`: `I` point, `V`, `L`, `H` routed, none rediscovered. Exact.
6. Each outlet's `StreamPoint.temperature` bitwise equal to the drum claim's T; one phase; rendering equal to the
   parent's `StreamPoint` rendering; `I`'s equal to the feed point claim's T bitwise. (At f7952f53 the parent's
   re-flashed H is 2 ulps below the drum's T and I is 300.00000000000006 K: registered float moves under ADR 0080 D4.)
7. `phase_admissibility.decanter#drum.stability` passes at claim level `local`, limitation text byte-identical.
8. Reported, not asserted: `certify` wall time, median of 3 on a quiet host (the cost model expects under 1 s).
9. The drum claim's T within 1e-12 relative of `[vs1: drum.T3]` (measured −3.0e-17 at f7952f53, two sources; the
   fixed-set stop criterion bounds the T error by 1.5e-15 relative, derivation §7).

**E-VS1-2 FB-04 and the corpus.**
1. FB-04 VERIFIED; every (id, result) equal to the parent's.
2. F0 M5 and the `coverage_matrix --check` rows keep every (id, result, reason) and status; every assertion of the
   expected-refusal and mutation tests holds unchanged, except the re-targeted seam of E-VS1-9.3. On a mutated state
   the registered classes of change are E-VS1-7.3's and E-VS1-12.7's; the build lane lists every certificate in the
   test suites where either occurs. Any other change is a STOP (VS1-Q6).
3. `tests/f6/test_x08_r7_saturated_point.py`'s `TABLE`: unchanged bitwise.
4. `tests/x08/test_decanter.py` A22 and A23 pass unchanged (outlet T within 1e-8 relative of T₃).

**E-VS1-3 The Corollary at F5 (test-only).**
1. For each outlet V, L, H, D4.1's search with that outlet's phase as the only active phase at the drum claim's
   (T, P): result pass; least non-trivial tm* ≥ −1e-12 or none (the sibling floor is 5.42e-15
   `[vs1: drum.floor_53bit.sibling_tm_star]`; τ_tm is not the bar because a sibling at tm* = 0 is the expected end).
2. In at least one of the three runs a start ends at a sibling phase (|tm*| ≤ 1e-12, composition within τ_comp):
   the search reaches the shared plane's other points. A miss is a STOP (the search misses a minimum the scan shows).
3. At the drum claim itself the three as-is starts end trivial.

**E-VS1-4 Wrong claimed T at the drum** (the captured claim's T moved, nothing else; the claim-override seam; bound,
since T is free at PH).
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

**E-VS1-6 Metastable claimed phase sets and the search's own controls.**
1. *(rewritten: the draft was vacuous as a test of the new starts, derivation check claim 4)* F5's drum claimed as
   superheated L1 + L2 at its own inputs: built on the method by the fixed-set solve at {FLUID, FLUID.2}, both on the
   liquid root, from `[vs1: metastable.drum_LL]` (T_m 377.5437 K, x_W^L1 0.008610780, x_H^L2 8.284e-15, n 60.521 /
   39.479 mol/s; VS1-Q4), its T within 1e-5 K of T_m. (a) `equilibrium`, `balance`, `amounts` and `spec` pass;
   `stability` fails; least tm* within 1e-3 relative of −2.605454, witness w_W within 1e-3 of 0.30499; status FAILED.
   (b) The same with the two `as_is` jobs removed (seam): `stability` still fails, now on the generator jobs alone;
   every one of them is a witness at its first evaluation `[vs1: metastable.drum_LL.generator_start_scores]` (the
   `ideal_vapour` start scores −2.604443), so the reported score lies between the stationary witness and that start's
   score, [−2.605454, −2.604443] widened by 1e-3 relative: [−2.6081, −2.6018]. (c) With
   only the `as_is` jobs (today's local test): `stability` fails too (as-is scores −0.963, −0.108). (a) to (c) show
   both start families refuse it independently.
2. F5's method, a TP point at 300 K, 101 325 Pa holding one liquid at z_W = 0.0099 on the liquid root (verifier level):
   `stability` fails, least tm* within 1e-3 relative of −23.49021, witness w_W > 0.99; `amounts`, `balance` pass;
   `equilibrium` not applicable. The landscape has a third stationary point, w_W 0.77051 at tm* +0.044843, which is no
   witness `[vs1: metastable.pr_tp_single_liquid.stationary_points]`: a job that ends there is `stationary`.
3. MG (`split`, the X08 MG method of `tests/f5/x08_methods.py`), one LIQUID at z_A = 0.25, 300 K, 1e5 Pa: `stability`
   fails, least tm* within 1e-3 relative of −0.06773829, the witness on the LIQUID model with w_A within 1e-3 of
   0.86391; no witness on the VAPOR model (its tm* is +0.640).
4. Twins: the method's own TP flash at the (T, P, z) of 6.2 and 6.3 gives claims whose `stability` passes.
5. *(from STAB1 §10, the non-vacuous test of `ideal_vapour`)* The claimed single L1 at WH-340 (F5's method; T = 340 K,
   P = 101 325 Pa, z `[vs1: wh340.z]`, both from x): `stability` fails with a witness score within 1e-3 relative of
   −0.0432744961 `[vs1: wh340.witness_tm_star]` (= `[stab1: states.WH-340.expected.v2.witness]` to 1e-30), w_W within
   1e-3 of 0.100700; status FAILED. With `ideal_vapour` removed (seam) the row passes `local` (the v1 result,
   tm_min 0.5628 `[stab1: states.WH-340.expected.v1.tm_min]`). Counts only with D1.1 live (E-VS1-11.2). The status
   is judged on a test-only one-point v2 case on F5's method at these inputs (a feed of (0.1, 99.9) mol/s W/H into one
   TP point, built in WO-VS1-2, claim-override seam); WO-VS1-1 asserts the row alone.
6. STAB1.A18 (b)'s four retained-witness cases on the verifier's search (face doubles; a retained witness with tm*
   −0.01 at a job's first evaluation, followed by a `trivial`, `superseded`, `refused` or `capped` terminal): each
   `fail` with the retained point's W, reporting root and score, `terminal` false, the job's terminal class as built.
7. *Narrow basin* (codex VS1-CHK item 4; a face double, `[vs1: narrow_basin_double]`): a binary `single` face with one
   root, no K source (Wilson jobs skipped and recorded), ln φ_1(w) = −A exp(−((u − u0)/σ)²), ln φ_2 = 0, A = 1,
   u0 = 5.05, claimed single phase at z = (0.5, 0.5) at TP. Every start's first step lands at z (|ln φ_1| < 1e-50 at
   each start), so for σ = 0.3 and σ = 0.03 alike the default row passes `local` with the limitation text (the search is
   local and says so), although the well holds tm ≈ −0.339. The audit scan fails σ = 0.3 (4 grid witnesses, least
   grid tm −0.313127) and passes σ = 0.03 (none: the well is narrower than the 0.1 step), its stated resolution.
8. *Caps* (STAB1.A7 on the verifier): WH-338's claimed single L1 with `ideal_vapour` capped at its first evaluation
   (its start scores +0.0144863221 `[stab1: states.WH-338.tm_star_at_exp_d_on_largest]`): `unsupported(
   tpd_unconverged(ideal_vapour))`, status UNVERIFIED, never VERIFIED. Control: the same cap at WH-340 gives `fail`
   with the start's own score within 1e-10 of −0.0424767048 `[stab1: states.WH-340.tm_star_at_exp_d_on_largest]`.
   Status on 6.5's test-only case at 338 K and 340 K.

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
1. F5 cold with `audit=True`: every `audit.rediscovery.*`, `audit.stability.*`, `audit.scan.*` and
   `audit.stream_point.*` passes; the T differences quoted; `audit.stability` runs 15 and 12 jobs
   `[vs1: starts_audit]`; `audit.scan` finds no grid witness at the drum or the feed point (the reference's least grid
   tm is +2.2e-20 and +1.5e-24 `[vs1: audit_scan.points]`, so the code's least must be ≥ −τ_tm).
2. FB-04 the same, with `audit.stability` and `audit.scan` `not_applicable` (C = 1).
3. The audit certificate's checks are the default certificate's, (id, result) equal, plus the audit ids; status equal.
4. Under the audit the counters of E-VS1-1.2 are > 0.
5. *A disagreement only the scan sees* (the natural injected disagreement): E-VS1-6.5's WH-340 claim with
   `ideal_vapour` removed from D4.1 and from `audit.stability` (seam): default mode passes `stability`; `audit.scan`
   fails, least grid tm within 1e-6 relative of −0.04235935792 at u = −2.2 (23 grid witnesses)
   `[vs1: audit_scan.points.WH-340]`; the audit status is FAILED (on 6.5's test-only case).
   `audit.rediscovery` is reported, not asserted: it fails where the base runs F5-trials-v2 and passes on v1.
6. *The comparator fails when it must* (codex VS1-CHK item 6): a seam scaling the rediscovered drum T by (1 + 1e-8)
   fails `audit.rediscovery.decanter#drum`; by (1 + 1e-10) it passes. A seam permuting the rediscovered slots' labels
   with their states unchanged passes (matching is by model, root and composition).
7. *Saturation edge* at V (`[vs1: streams.saturation_edge]`; each shift below τ_E/100, so default mode passes):
   x[`V~h`] − 2.2952803e-5 J/kg (−10 δH*, both condensate slots above τ_β n_V): `audit.stream_point.V` is
   `unsupported(saturation_ambiguous(V))`, not `fail`; x[`V~h`] − 5.4414253e-8 J/kg (−δH_first/10, both slots below):
   passes; x[`V~h`] + 2.2952803e-5 J/kg (superheat, T moves by 4.1e-11 relative): passes. Measured outcomes that differ
   are reported to the design lane (rule 6).
8. *Mixed models* (verifier level): E-VS1-6.3's MG claim through `audit.scan`: fails on LIQUID, least grid tm within
   1e-6 relative of −0.06548279 at u = 1.8 (47 grid witnesses); VAPOR has none (least +1.0212)
   `[vs1: audit_scan.points.MG-300]`.

**E-VS1-11 Binding and one state** (codex VS1-CHK items 1, 2; VERIFY-1).
1. At F5 (claim-override seam, x unchanged), each: `state_point.<p>` fails `claim_unbound(<cause>)`, every
   `phase_admissibility.<p>.*` row is `unsupported(claim_unbound)`, status FAILED: (a) feed point (TP) T + 1 K →
   `T`; (b) feed point P + 1000 Pa → `P`; (c) drum P + 1000 Pa → `P`; (d) drum T = NaN → `nonfinite`; (e) one drum
   slot's amounts all 0.0 → `support`; (f) one drum slot's root index 3 (never present on a cubic) → `root`; (g) the
   drum's FLUID and FLUID.2 labels swapped with the slots unchanged → `label`; (h) one drum slot's model replaced by a
   name the method does not hold → `model`. Twin: the unmodified claims bind (E-VS1-1.1).
2. WH-340 (verifier level, TP): the claim's T rewritten to 338 K while x holds 340 K fails `claim_unbound(T)`, and its
   stability row is `unsupported(claim_unbound)`: the binding refuses it, not the stability search (STAB1 §10).
3. A present but wrong root (bound, so the rows judge it): the drum's V slot claimed on its liquid root fails
   `equilibrium` with a value within ±1 % of 4.094733; L1 on its vapour root, of 4.610341 `[vs1: wrong_root]`; status
   FAILED.
4. One state: under `certify`, 0 fixed-set solves at x's bits (E-VS1-1.2) and at least one fresh face evaluation per
   claimed slot at the claim's inputs; E-VS1-4.2's spec value (1.366 W) is computed from those fresh outputs.
5. Assembly (D3's lost reach): a solver-model seam active during the solve that adds 100 τ_E to the drum's mixture
   enthalpy output (faces untouched) gives a CONVERGED run whose certificate fails
   `phase_admissibility.decanter#drum.spec` with a value within ±1 % of 3.513054 W; a solve under the light/heavy
   routing swap of `test_x08_a24_manifest_light_heavy_swapped_fails_a22` fails `stream_point.L` and `stream_point.H`
   with `stream_point_inconsistent(<c>, n)`. Each status FAILED.

**E-VS1-12 Routed sources** (codex VS1-CHK item 5).
1. Swapped ports: x's `L` and `H` connection variables exchanged (amounts and ĥ): `stream_point.L` and `stream_point.H`
   fail `stream_point_inconsistent(<c>, n)`; status FAILED.
2. Missing phase: the drum claimed without its L2 slot (labels re-rendered, so it binds): `balance` fails;
   `stream_point.H` is `unsupported(stream_point_unsourced(H, decanter#drum))`; status FAILED.
3. Unverified parent: under E-VS1-6.1 (a)'s claim every source-(a)/(b) stream of the drum is `unsupported(
   stream_point_unsourced(…))`; none passes.
4. Extensive h (row level, on the drum claim's V phase): the port amounts and the connection's scaled by λ = 1e-9 with
   ĥ off by 0.5 τ_E/(λ ṁ_V) pass (value 0.5 τ_E); the same Δĥ at λ = 1 fails `stream_point_inconsistent(V, h)`.
5. Pressure mismatch: x[`V~P`] + 1000 Pa: `stream_sources` records V as `rediscovered`, the routed pressure residual
   fails; status FAILED.
6. A multi-slot port (row level): a port {L1, L2} of the drum claim with the connection's amounts and ṁĥ their sums
   passes; with L2's amounts left out of the connection, `stream_point_inconsistent(<c>, n)`.
7. The registered class: the build lane lists every certificate in the test suites where a `stream_point` row moves
   from pass to `unsupported(stream_point_unsourced)`.

## Work orders

Build lane, Opus, in order, on `wp/VS1` (`.claude/worktrees/vs1`); one `reviewer` pass before the merge, which also
needs this ADR Accepted.

| WO | Scope | Acceptance |
| --- | --- | --- |
| WO-VS1-1 | `verify/tpd_search.py` (D4.1: the superset, end classes and priority, reporting root, retention and the witness record, the evaluation cap) and the C > 1 `stability` row; D4.2 in the `signature` row; the scan function (D6) | E-VS1-6.2 to 6.8 at verifier level (6.5 and 6.8 without the status), E-VS1-8, E-VS1-9.4, E-VS1-10.8; the job count on a built drum point (12); `tests/f5/test_phase_check*.py`, `tests/f5/test_stability_cgt1.py` and the F5 suite unchanged |
| WO-VS1-2 | D1 capture and D1.1 binding; `MaterialModel.open_claimed` and `discover` at the claim (D2, one state); D3; check (5) on the claims (no `verify:` point opened); the claim-override seam; `_OneUlp` re-targeted; the `compiler_sha256` move (D7.12) | E-VS1-1.1, 1.2 (points), 1.7, 1.9; E-VS1-2.1, 2.2; E-VS1-4; E-VS1-5; E-VS1-6.1, the status parts of 6.5 and 6.8; E-VS1-9.1 to 9.3; E-VS1-11; the surface suites |
| WO-VS1-3 | D5: sources, membership from the fresh routing, the parent rule, rows and reasons; `stream_sources`; the re-flash kept for (c) and the audit | E-VS1-1.5, 1.6; E-VS1-2.3, 2.4; E-VS1-3; E-VS1-7; E-VS1-12 |
| WO-VS1-4 | D6 audit (slot matching, `audit.stability`, `audit.scan`, the saturation class), its two CI tests and the RC preflight entry (`docs/derivations/release-procedure.md`); the count harness and timing report; manifest with its harvest rows | E-VS1-10; E-VS1-1.2 (streams), 1.3, 1.4, 1.8; F0 on the branch |

Each report quotes the measured counts, each control's value against its band, and every (id, result) change found;
the only expected ones are E-VS1-7.3's, E-VS1-12.7's and E-VS1-9.3's seam. A value outside its band is reported to the
design lane, which amends the derivation; the harness does not bend (rule 6). Sequencing: WO-VS1-1 implements
Amendment 5's text, not its code, so it needs neither STAB1's branch nor its merge.

## Open questions

VS1-Q1 to VS1-Q12 in the derivation §10, each with its default; work proceeds on the defaults. The fix round settles
Q7 for the audit and Q10, and narrows Q8 (T₃ measured); Q11 and Q12 are new.

## What this ADR does not establish

Global stability beyond the trial set (claim level `local` stays); independence of default mode from the solver's
generator rules or from the claim (D7 (ii), (iii)); the premises M1 and M3 on runs other than the registered states;
the provider's correctness; empirical validation (F5's PR parameters, MG, SB-300 and the narrow-basin double are
synthetic); the scan beyond binary supports or below its grid step; streams without a claim source (they keep the
re-flash); solver speed or FL1's flash; certificate float identity (relaxed under ADR 0080 D4). Derivation §9 states
each.

## Fix round (2026-12-16)

Sources: the derivation check `docs/reviews/VS1-derivation-check.md` ("checker"), codex's check
`docs/derivations/VS1-CHK-codex.md` ("codex", items 1 to 7), VERIFY-1 (`docs/LINE07_DECISIONS.md`, "VERIFY-1 on the
shipped certify path"), and STAB1's consequences (`docs/derivations/STAB1-trial-coverage.md` §10; ADR 0064
Amendment 5's STAB1-F2; codex STAB1-CHK item 4). Log: `docs/VS1_DECISIONS.md`. Reference: 127 claims (was 83); every
earlier value is unchanged except `starts` (11, 8 → 12, 9).

| # | Item | Where it landed |
| --- | --- | --- |
| 1 | Checker claim 1: M3 over every zero-TPD contact (codex 3: [X; h] injective over all feasible contacts), Lemma 3's continuity claim false at an azeotrope, c_p^ig > R, (d) exhaustive; the restricted theorem with its PS analogue; exact result separated from the toleranced, `local` C2 and C3 | derivation §3, §4.1, §4.4, §4.5; Context; D7; generator `drum: M3 …`, `c_p^ig > R` |
| 2 | Checker claim 2: the derived phase set is the routed subset by definition, exact in amounts only to τ_E/Δh = 1.094e-6 mol/s (35.3 × the flow tolerance) | D5 "Rows"; derivation §4.6, §4.8; `streams.reflash_flip.condensate_bound_*` |
| 3 | Checker claim 3: the first flip is {V, L1} at 7.95e-7 W (4.4e4 below τ_E), before the three-phase 3.35e-6 W | Context; derivation §4.7 N3; `streams.reflash_flip.dH_first_W` |
| 4 | Checker claim 4: E-VS1-6.1 vacuous for the new starts; 6.2's extra stationary point | E-VS1-6.1 rewritten (generator jobs alone, as-is alone), 6.2 note; `metastable.drum_LL.generator_start_scores`, `metastable.pr_tp_single_liquid.stationary_points` |
| 5 | Checker claim 5 and the brief: independence stated honestly | D7 rewritten; derivation §6; the audit's claim- and generator-independent scan (D6, E-VS1-10.5) |
| 6 | Codex 1 and VERIFY-1: bind the claim to x before evaluation; mutations T + 1 K, P + 1000 Pa, wrong root, wrong label, non-finite, zero support | D1.1; E-VS1-11.1 to 11.3; reason `claim_unbound`; `wrong_root` |
| 7 | Codex 2: certify one state; no Newton repair; `material/model.py:851`; D3's lost assembly reach; poison after capture | D1 (no output in the claim), D2 rewritten, D3 note; E-VS1-11.4, 11.5; E-VS1-9.2 kept |
| 8 | Codex 3: restricted theorem, PS analogue; §4.8's 2.35e-7 K is the old bracket edge: the solved T₃ is within one ulp of the reference (codex 335.16777575300864; this round's probe 335.1677757530086, −3.0e-17) | derivation §2, §4.5, §4.8, §8; E-VS1-1.9 |
| 9 | Codex 4: a finite local multistart; unanswered, capped or non-finite never a pass; intermediate witnesses; composition-free K kept; cap with and without witness, missed-root and narrow-basin controls; z and Wilson starts in the audit; actual job counts | D4.1 rewritten on Amendment 5; D6 `audit.stability`; E-VS1-1.3, 6.5 to 6.8; reasons `tpd_unconverged`, `tpd_unanswered`; `narrow_basin_double` |
| 10 | Codex 5: routed inheritance only for a verified subset bound to the routing at x; swapped ports, missing phase, tiny flow, pressure mismatch, multi-slot; h extensive; δH* is the reference's lever arithmetic, not a measured solver flip | D5 (membership, parent rule, extensive row, visible fall to (c)); E-VS1-12; derivation §4.7 |
| 11 | Codex 6: adversarial audit CI, injected disagreement, matching by model/root/composition, saturation ambiguity classified apart, rediscovery a differential | D6; E-VS1-10.5 to 10.8 |
| 12 | Codex 7: WO-VS1-2 moves `compiler_sha256` and v2 `model_version`s (ADR 0080 D7.12); M2 coverage | Migration impact; D8 row D7.12; WO-VS1-2 |
| 13 | STAB1: D4.1 takes F5-trials-v2's exp(d) job and retention, no skip, a superset of the solver's jobs, merging by model, root policy and W | D4.1; Alternatives rejected (S in the verifier) |
| 14 | STAB1: E-VS1-6.5 (WH-340, needs the binding) and E-VS1-6.6 (STAB1.A18 (b)) | E-VS1-6.5, 6.6, 11.2; `wh340` (recomputed, agrees with STAB1's chain to 1e-30) |
| 15 | STAB1: counts with v2 (drum 11 → 12, feed 8 → 9; audit 15, 12); budget worst case 1 281 ≤ 1 500 | E-VS1-1.3, 1.4, 10.1; derivation §5.4; `starts`, `starts_audit`, `start_jobs` |
| 16 | STAB1: the 12 wrong single-L1 tests in F5's run are the verifier's `stream_point.L` re-flash | D5 last item |

Not applied: nothing of the brief. Not decided here: VS1-Q11 (the scan, the user's preference; default: in the audit
only) and VS1-Q12 (a fact). No other ADR is edited; ADR 0064 Amendment 5 is cited, not restated.
