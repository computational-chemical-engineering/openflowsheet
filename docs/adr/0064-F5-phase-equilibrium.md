# ADR 0064 — F5: phase-equilibrium framework, stability, the discrete-coordinate contract

**Status:** **Accepted, 2026-12-03** (the user, Decision Desk `ofs-line07-slice-adr-accept`, choice A, signed
2026-12-03T16:21:25Z: accepted as amended after the 0.7 slice exit SX (8/8 at wp/F8 0b70bfd2), the card's items 1 to 6
at wp/F8 9f74219c). Proposed 2026-11-05. W1 pass P2; Accepted after the W1 P2 reviewer pass; built in 0.6 on `wp/F5`.
**Author:** design lane (`architect`). **Refines:** `target-architecture.md` §2.2, §3 F5. **Adopts verbatim:** Q4.R2–R8
and Q4.A1–A11 (Amendment 2, S5); Q5.R1–R8 and Q5.A1–A10; Q8.R7, Q8.A3, A5, A7; Q1.A3, A4, A7; Q3.R6. Legacy providers
and their delegating compositions stay `split` (Amendment 2). **Amends:** ADR 0005 for v2 (count lattice,
`relabel`, `root_switch`, discrete-coordinate product); ADR 0051 D1 and ADR 0012 for v2 documents; `SolvePolicy`
(`phase_contract` value `F5-phase-contract-v3`); `SolutionCertificate` (one optional field, D7). Builds on ADR 0062
(`PhaseId`, set rendering) and ADR 0063 (`MaterialModel`, composed methods).

## Decisions

### D1. Service (`openflowsheet/phase/`)

`flash(inputs, spec, candidates, method, basis) -> EquilibriumResult(phases: tuple[PhaseOutlet(phase: PhaseId, n,
T, P, v̂, character?), …], signature, stability: StabilityReport, records)`; `stability(state, active, trial_set) ->
StabilityReport(tm_min, witness, W_p and ι_p per next slot, trial_set, claim, near_threshold, reason)`. Specs `TP, PH,
PS, TV, PBETA(<phase>), TBETA(<phase>)` with quantity kinds (ADR 0062 D2). Providers answer TP evaluations only.

**Unrestricted flash** (openings, discovery): Michelsen's stage-wise scheme. Start from the opening's candidate single
phase of least Gibbs energy at the feed; repeat { stability over the trial set; if a witness, add a slot seeded from W
(next ordinal of its family and qualifier); solve the equilibrium at the enlarged set; drop a slot by the removal rule
below } until stable or the slot limit below is reached.

**Equilibrium at a fixed set, every spec.**
- *Unknowns:* ln n_{p,i} for each active slot p and each component i of its support with z_i > 0, plus the spec's free
  variable: T for PH, PS and PBETA; P for TV and TBETA; none for TP.
- *Residuals:* ln f_{p,i} − ln f_{1,i} = 0 for p ≥ 2; the component balances; the spec scaled per ADR 0063 D6
  (Ḣ − ṁĥ, Ṡ − ṁŝ, V − ṁv̂, n_{p,tot} − β n_tot).
- *Iteration:* successive substitution (≤ 5 steps, TP only), then Newton. The line search is Gibbs descent for TP and
  the residual norm otherwise.
- *π = C + 1:* the system stays regular (the free variable is fixed by equilibrium, the spec fixes the amounts). For
  C = 1 it reduces to T = Tsat(P) (vocabulary `Tsat`), or P = Psat(T), and the lever rule. Both phases are then
  evaluated at saturation, inside the legacy guard.
- *β = 0:* the incipient phase takes the form of unknowns ln W_i, residuals ln W_i + ln φ_i(W) − d_i = 0, and
  Σ W_i = 1.
- *Removal and collapse:* a slot whose amount falls below τ_β·n_tot is dropped and the set re-solved; τ_β = 1e-12
  (orchestrator decision 2026-11-05, `docs/roadmap/decisions.md`), to be fixed by O-2's measurement (risk 4). Two slots
  of one model within τ_comp in composition (and, under FLUID, in ln v̂) are merged and recorded.
- *Slot limits:* at most C active slots for TP and C + 1 otherwise, C counting components with z_i > 0.

**Unrestricted flash, non-TP specs:** a bracketed search on the free variable over the unrestricted TP flash discovers
the set. When the bracket collapses onto a set change across which the spec residual changes sign, the set is the union
of both sides, and the fixed-set solve above finishes the point. Derivatives to the outer problem come from the
implicit-function theorem on the converged augmented Jacobian. The ln-fugacity residual target is ≤ 1e-10 (O-2).

### D2. Trial sets (F1 kind `stability_trial_set`; built-in `F5-trials-v1`, core)

Payload: ordered generators `wilson_vapour` (W = zK), `wilson_liquid` (W = z/K), `near_pure[i]` for each z_i > 0 (others
1e-10), each a local minimisation of tm* in Michelsen's α-variables (SS then Newton, tolerance 1e-12 on the gradient);
triviality per Q5.R3 (τ_comp, plus the root rule under FLUID); ties by generator order. Pure-solid and one-component
confined candidates take the scalar test, claim `exact`. Wilson K uses the records' T_c, P_c and ω; a method declaring
composition-free K or `Psat` uses K = Psat/P instead; with neither, the two Wilson generators are skipped and recorded.
A method may select another registered set.

### D3. Contract value `F5-phase-contract-v3`

Discrete coordinates are F1 `discrete_coordinate` descriptors; F5 ships `phase_set` (per state point; one count chain
per family and qualifier; TX and X25 add theirs). Attempt signature = tuple in plan order of (coordinate, point, value
rendering); adjacency per the note §2.2.3 verbatim. ADR 0005 D2–D7 carry over with "regime" read as "discrete
coordinate". **Dispatch:** a run that compiles through the v1 path (a v1 document, or a v2 document lowered by ADR 0062
D12) runs the existing T05b controller code unchanged under the new value. Every v2-compiled run takes the generalised
controller (`phase/contract.py`). At two-candidate points of a `split` legacy or delegating method, that controller
keeps the legacy admissibility decision and opens from the provider's own TP flash (Q5.R5). Labels: Q4.R3 order at
openings and closures, `relabel(...)` and `root_switch(...)` records.

### D4. Regime discovery (FB-04 (2))

Every opening runs D1's unrestricted flash at the initializer's state for each point; the result is the opening
signature. v2 `phase_assertion` (preview) is checked at closure (`phase_regime_mismatch`); v1 keeps ADR 0051 D1. The
FB-04 turbine's isentropic reference is a PS state point with candidates = the method's; no phase is declared.

### D5. Indicators (Q5.R8)

ι_p = tm*(W_p) for the next slot per family and qualifier, W_p continued from the previous evaluation by one local
Newton solve; defined iff non-trivial and λ_min(B) > 0, else `indicator_untracked`. Closed forms for pure solids and
composition-free K. FLUID: one W per distinct non-trivial minimum found at the opening; ι = their minimum.

### D6. Confined phases beside a FLUID model (A2-c)

Two representations of a phase rich in the confined component are both admitted by default, and the stability test
decides by Gibbs energy (a lower-Gibbs unconfined witness fails the point; generically only one is active). A method
may declare `confined_exclusive: [<component>]` (the X21 free-water choice): its unconfined model then omits that
`near_pure` trial and no unconfined slot whose largest mole fraction is that component (ties by definition order) is
a witness or opened; every pass is then at most `local`, with limitation `confined_exclusion(<component>)`. X21 decides
its method's declaration.

### D7. Certificate and verifier

`SolutionCertificate` gains `phase_report: PhaseReport | None = None`, **omitted from every serialization and from
`r0_projection` when `None`** (legacy certificates byte-identical; F0 M3/M5 prove it). `PhaseReport` per point:
signature rendering, labels, relabels, `phase_stability {result, claim_level, witness: {W, tm, trial} | null, trial_set,
reason, near_threshold, tm_min}`. The verifier's independent implementation (`verify/phase_check.py`, no import of
`phase/`) re-checks equilibrium residuals, non-negative amounts, stability at its claim level and every witness with a
fresh composition (Q5.A3). Unsupported reasons: `no_fugacity_model`, `charged_species_tpd`, `near_critical`,
`near_spinodal`.

### D8. Formulations and the conserved-basis slot

Procedural (default); `smooth` reserved; `lifted` refused `formulation_unsupported(lifted)`. The slot is ADR 0062's
basis object (A, R); F5 solves A = I, R = ∅ only and refuses R ≠ ∅ `capability_missing(…, conserved_basis)` until X13.

## Alternatives rejected

- *The generalised controller for v1-path runs*: decision equivalence would rest on re-deriving T05b;
  dispatch makes it true by construction, and E-F5-2 still tests the generalisation.
- *Exclusive confinement as the default* (A2-c): suppresses a real instability silently; a declaration says so.
- *Gibbs minimisation in a global solver*: no guarantee at acceptable cost (Q5 rejected list).

## Migration proof

F0 PASS; decision equivalence: every corpus case under `F5-phase-contract-v3` gives identical attempt and event
sequences, signatures and bitwise floats; only `policy_sha256` differs.

## Exit tests

- **E-F5-1** Decision equivalence (dispatch path) over the corpus. **E-F5-2** The same with the generalised controller
  forced (test seam) on every two-candidate point: identical R0 sequences and bitwise floats, with openings at
  two-candidate points taken from the provider's TP flash, as D3's dispatch rule requires.
- **E-F5-3** Q4.A1–A11; Q5.A1–A10 (100 % at τ_tm = 1e-8, every registered feed outside [1e-9, 1e-7]).
- **E-F5-4** Registered LLE and VLLE systems: phase compositions within 1e-8 absolute and |Δ ln x| ≤ 1e-8 for every x < 1e-2 (registration X08 finding F7; Amendment 3, 64-h) of an independent 50-digit
  implementation; Q1.A3, A4, A7. Default systems (specifier registers): symmetric Margules A = 2.4 with ideal gas and
  synthetic Antoine (`split`); `cubic.pr-v1` water/n-hexane with a synthetic-labelled k_ij (`single`).
- **E-F5-5** Q8.A3, A5, A7. **E-F5-6** The FB-04 isentropic reference as a test-only PS state-point probe on
  `composed.iapws95-v1` (wet outlet, no declared phase): β and h within the registered tolerance of an independent
  IAPWS-95 evaluation; the full FB-04 turbine `VERIFIED` is ADR-F6's exit. **E-F5-7** Q5.A9 (c). **E-F5-8** D6 both ways
  on Q4.A10's fixture.
- **E-F5-9** O-2: max |tm*| of active phases as trials at the registered converged states ≤ 1e-10; O-8: N = 50 timing
  logged.
- **E-F5-10** TV, PBETA(β = 0, bubble) and TBETA(β = 1, dew) on E-F5-4's Margules system against closed forms, plus a
  binary PH point at π = C + 1 (VLLE at fixed P), each within 1e-8 relative.

## New catalogue codes

`phase_inactive`, `inactive_phase_read`, `indicator_untracked`, `relabel`, `root_switch`, `confined_exclusion`,
`formulation_unsupported`, `no_fugacity_model`, `charged_species_tpd`, `near_critical`, `near_spinodal`,
`reactivation_seed_unavailable`.

## Work orders (`wp/F5`; after F4-WO4)

(Line note, 2026-11-29, LINE07 slice, the user's adoption of the Codex review row 1, `docs/LINE07_DECISIONS.md`.) WO1, WO2 and WO5's E-F5-6 are built first as **S1** (the service at C = 1: TP, PH, PS, discovery, the C = 1 reduction, scalar stability; E-F5-6, Q1.A1, E-F5-9's O-2 clause at E-F5-6's states; C > 1 refused `construct_unavailable(flash:multicomponent, F5-WO2)`), then **W1** (WO1's rest), **W2** (WO2's rest), **W5** (D6, E-F5-8, E-F5-9 in full). WO3 as **S2a** (value, `phase_set`, dispatch; E-F5-1), **S2b** (the attempt loop for v2-compiled runs; C = 1 indicators) and **W3** (E-F5-2). WO4 as **S3** (the certificate field, `verify/phase_check.py` at C = 1, N4, F0 M3/M5) and **W4** (D5's indicators, C > 1 checks, Q5.A8, A9, E-F5-7).

| # | WO | Files | Acceptance | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **F5-WO1** Stability and trial sets | `phase/{stability,trials}.py`; `F5-trials-v1` descriptor | Q5.A1–A7, A10 | no | Opus |
| 2 | **F5-WO2** N-phase flash, specs, labels | `phase/{flash,order,labels}.py` | E-F5-3 (Q4), E-F5-4, -5, -10 | no | Opus |
| 3 | **F5-WO3** Contract v3 and dispatch | `phase/contract.py`; `solve-policy` enum value; discrete-coordinate descriptor | E-F5-1, -2 | no | Opus; reviewer-adjacent |
| 4 | **F5-WO4** Indicators, certificate, verifier | `phase/indicators.py`; `verify/phase_check.py`; certificate field | Q5.A8, A9; E-F5-7; F0 M3/M5; an AST test that no `asdict`/`astuple` of `SolutionCertificate` appears (N4) | no | Opus |
| 5 | **F5-WO5** FB-04 PS probe and confinement | registered cases; D6 | E-F5-6, -8, -9 | no | Opus |
| 6 | Close-out | manifest, catalogue, gate, CI | all E-F5 | no | Sonnet |

**Unblocks:** F6 (the full FB-04 turbine `VERIFIED` moves to ADR-F6's exit, E-F5-6; port routing of FLUID phases by
density or `character`, fixed at openings and recorded, A2-b; zero-holdup forms of Q1.R8 belong to F6/F7), PrISMa
(Q8.R7), X21 (D6), X13 (the slot).

## Risks (each with a default)

1. **E-F5-2 may fail** where T05b's choices are not the count lattice (fact). Default: dispatch keeps E-F5-1; a failure
   goes to the reviewer as a finding on ADR 0005's generalisation.
2. **Root continuation near merging roots** (D09 limitation; fact). Default: `near_critical`/`near_spinodal` unsupported.
3. **Registered LLE/VLLE systems** need the specifier's registration (design lane). Default: E-F5-4's two systems.
4. **Phase-removal threshold τ_β** (W1 P2 review S7; D1). *Needs:* fact (O-2's measurement). *Default:* 1e-12 of the
   total amount (orchestrator decision 2026-11-05, `docs/roadmap/decisions.md`); one constant, changed by the
   measurement.

## Edits `target-architecture.md` needs

§2.2.1–2: Amendment 2's FLUID text and `root_switch`; §2.2.3: dispatch; §2.2.6: `EquilibriumResult`, TP-only providers;
§8: `FlashResult` row → `EquilibriumResult`, certificate row → optional `phase_report`; §9.4 (1): `FLUID(water)` and D6;
§3 F5 exit: "Q4.A1–A7" → "Q4.A1–A11", "Q5.A1–A9" → "Q5.A1–A10", add E-F5-2.

## Review applied (W1 P2 review, `docs/reviews/W1-P2-review.md`, 2026-11-05)

Status stays Proposed. The τ_β default follows `docs/roadmap/decisions.md` (2026-11-05).

| Finding | Edit |
| --- | --- |
| M1 (0064-1) | D1: non-TP and fixed-set text replaced by the augmented fixed-set system and the unrestricted non-TP search. |
| M2 (0064-2) | D3: dispatch to T05b for v1-path runs only; generalised controller for every v2-compiled run; alternative reworded. |
| M2 (0064-3) | E-F5-6: test-only PS probe on `composed.iapws95-v1`; full FB-04 `VERIFIED` moved to ADR-F6 (Unblocks, F5-WO5). |
| S7 (0064-1) | D1: removal (τ_β, risk 4), collapse, slot limits, β = 0 form; unrestricted-flash loop points at them; D2: Wilson K rule. |
| S7 (0064-4) | E-F5-10 added (TV, PBETA, TBETA, binary PH at π = C + 1); listed in F5-WO2. |
| S8 (0064-5) | E-F5-2: openings at two-candidate points from the provider's TP flash. |
| N4 | F5-WO4 acceptance: AST test that no `asdict`/`astuple` of `SolutionCertificate` appears. |
| Ruling 2 | D3 dispatch restricted to v1-path runs (above); D7 field accepted unchanged. |

Not applied: none of the edits for this ADR.

## Amendment 1 (2026-11-30, F5 slice review SL-16, `docs/reviews/F5-slice-review.md`): the build's rulings

Status stays Proposed. Each clause below is the review's text, added to the decision it names.

- **D3 (Ruling 3, F-3).** The K03 core receives a v3 signature as `(coordinate:subject, rendering)` pairs;
  `solve-event.schema.json`'s signature item admits that form besides the legacy regime enum.
- **D7 (Ruling 5, S3-4).** At a PH or PS point the independent check also re-evaluates D1's spec residual on the
  fresh composition, t − Σ_p n_p x_p(T, P) − Σ_c n_c Δ_c with x = h or s, within the caller's tolerance: τ_E of the
  point's unit (ADR 0063 D6) for Ḣ, τ_E/T at the point's T for Ṡ. Without a stated tolerance the row is
  `unsupported`.

## Amendment 3 (2026-12-12, X08; card ofs-line07-x08-adr-amend A)

Numbered 3, not 2: the header's "Amendment 2" (lines 7-8, 170) names Amendment 2 of `docs/roadmap/foundation-rulings.md` (S5), not a section of this ADR.

Accepted by the user on Decision Desk card `ofs-line07-x08-adr-amend` (option A, signed 2026-12-11T15:17Z, VERIFIED 2026-12-12). Each entry names the section it edits and quotes its source, the design lane's ruling text, verbatim; the amended sections are not rewritten here, except 64-h (E-F5-4, in place). Status unchanged.

- **64-a** (D7). Source `docs/derivations/F6-X08-batch-rulings.md:342`, quoted whole:
  > **64-a** (ADR 0064 D7, after "…with a fresh composition (Q5.A3)."): "The verifier judges the point's support, the
  > components with n_i ≠ 0.0 after signed-zero normalisation, as the solver does: absent components are excluded from
  > trial phases and from every residual and sum. A method with a phase-model face is judged on its face at every support
  > size; the frozen-protocol C = 1 path serves only methods without a face (LINE07-X08 ruling 9)."

- **64-b** (D1, "π = C + 1" bullet). Source `docs/derivations/F6-X08-round2-rulings.md:165`, quoted whole:
  > **64-b** (ADR 0064 D1, in the "π = C + 1" bullet, after "Both phases are then evaluated at saturation, inside the
  > legacy guard."): "At discovery the two-phase set is admitted only if both lever-rule amounts, computed as the
  > fixed-set solve computes them, are nonzero; a lever amount of exactly 0.0 (the spec target within rounding of one
  > phase's saturated flow) leaves that phase out, and the point is the other phase alone, solved as a one-phase point
  > (the tie rule of a spec residual of exactly 0.0, stated in the amounts). τ_β's removal does not apply at C = 1. At a
  > fixed set a zero lever amount is refused as before (LINE07-X08 round 2, ruling 3)."

- **64-c** (D1). Source `docs/derivations/F6-X08-round3-rulings.md:143-152`, quoted whole:
  > **64-c** (ADR 0064 D1). In *Unrestricted flash*, "until stable or the slot limit below is reached" becomes "until
  > stable (stable within τ_β included, below) or the slot limit below is reached". Append to *Removal and collapse*:
  > "At C ≥ 2, a witness whose slot, staged and solved at the point's (T, P), is dropped by this rule while every other
  > slot of the set survives lies below τ_β, and the attempt closes on the set without it. The stage-wise loop detects
  > this when the test returns that witness again (same model and its root's declared branch at W, W within τ_comp) on the set from which its slot
  > was dropped. A bracketed search's closure (its in-set solve or the union) stages and solves the witness's slot once
  > at TP. `phase_stability` is then `stable` with reason `within_tau_beta` and claim `local`, `tm_min` keeps the
  > witness's tm*, and the record `stable_within_tau_beta(<point>, <label>: <trial>, tm* <tm>, <the removal's value>)`
  > names it. A witness whose slot survives is a witness as before. The bracket evaluates the TP flash at both ends of
  > its box, whose signs prove a root inside it, and a failure there refuses the point (LINE07-X08 round 3, ruling 2)."

- **64-d** (D7). Source `docs/derivations/F6-X08-round3-rulings.md:153-155`, quoted whole:
  > **64-d** (ADR 0064 D7, after "…and every witness with a fresh composition (Q5.A3)."): "A `stable` claim with reason
  > `within_tau_beta` (D1) is checked as a `local` pass; the verifier does not re-derive the dropped phase's amount
  > (LINE07-X08 round 3, ruling 2)."

- **R8** (D1). Source `docs/derivations/F5-WO2b-design.md:248-250`, quoted whole:
  > **R8 (fact)** Supports for a delegating method live in the face table, not in its description. Default: DECISION
  > now; offer ADR 0064 D1 the sentence "(for a delegating method whose descriptor declares no support, its face states
  > the delegate's phase rule: `composed.pr-c1-v1` LIQUID = {NH3}, R-143)" at the next card; not blocking.

- **64-e** (New catalogue codes). Text as accepted on the card (`docs/reviews/X08-review.md`, "ADR card texts"):
  > `root_absent` (a notice: a slot's model has no present root at the state; not `root_switch`).

- **64-f** (D4, appended). Text as accepted on the card (`docs/reviews/X08-review.md`, "ADR card texts"):
  > A refused or failed attempt's record carries the numbers behind its cause (ι, tm_min, a swapped
  > row's value, a vanishing amount, the last residual norm) and the catalogued notes its screen or closure met
  > (`indicator_untracked`, `root_absent`). The contract's result carries the nearest result: the last attempt that
  > converged, else the last accepted iterate, else none. These are diagnostics: no certificate, R0 projection or
  > bundle carries them (LINE07 X08-R, ruling 1).

- **64-g** (D5, Q5.R8 reading). Text as accepted on the card (`docs/reviews/X08-review.md`, "ADR card texts"):
  > An indicator that turns from undefined to negative is not refined by the controller: the screen
  > reads no sign there, and the closure's full trial search (D1) decides (DECISION F5-W4b-5).

- **64-h** (Exit tests, E-F5-4 (X08-F7)). Text as accepted on the card (`docs/reviews/X08-review.md`, "ADR card texts"):
  > Exit-test edit: the E-F5-4 line read "within 1e-8 absolute of an independent 50-digit
  > implementation"; after "1e-8 absolute" is added "and |Δ ln x| ≤ 1e-8 for every x < 1e-2 (registration X08 finding F7)".
  > Applied in place in E-F5-4.

### Notes accepted with this amendment

3. Diagnostics choices recorded with 64-e/64-f: LINE07-X08-WO4-Q4 (a terminal BOUND_BLOCKED with amount
   observations reads as zero flow; no new field or code) and X08-WO4-C-1 to -3 (optional `phase_amounts` accessor,
   class-map precedence in the test only, the stall message names the last `root_absent`; no numeric change).
4. Named 0.7 limitations: E-F5-5 (X08.A14 kinetic heater half, X08.A15 salt disappearance) not met; finding
   X08-WO6-F1 (the Rachford-Rice coordinate pass bound 20 + 2Λ holds for π ≤ S only; for π > S, 247 of 372000 calls
   hit the 500-pass cap; design lane, 0.8).
5. Defaults set to 0.8: native failure details into bundle v2; an outlet-state coverage pre-check; decanter solve
   profiling (about 6.5 min per solve, LINE07-X08-WO3a-F1).
   *(Note to 4 and 5, card `ofs-08-x11-rest` A, 2026-12-30: the bound, the failure details and the pre-check are in 0.9, roadmap "F5-NOTES"; the solve time was done in 0.7, 398 s to 2.54 s.)*
6. For the reader, not changes: X08-DA-1 (admission reads the unit's D16 `coverage.feed` block as its liquid need)
   and X08-DA-2 (the code `liquid_components_excluded` is catalogued in refusals.yaml).
7. E-F6-4 is now met in full (case half 50/50), not a limitation.

Item 7 supersedes the review's last line ("E-F6-4's case half not met"). Reviewed text: `docs/reviews/X08-review.md` lines 274-320.


## Amendment 4 (Accepted 2026-12-16, LINE07-FL1): the early union at an invariant set change

**Status: Accepted, 2026-12-16** (the user, Decision Desk `ofs-line07-fl1-accept`, choice A, signed 2026-12-16T07:24:33Z,
with FL1 OQ-5 default: no; proposed 2026-12-15). Derivation: `docs/derivations/FL1-ph-flash-set-change.md` (cited as
FL1 §n). References: `docs/derivations/scripts/fl1_reference.json`, from `fl1_reference.py` (`--check`; 49 claims).
Measurements: `docs/derivations/scripts/fl1_fix_probe.py` at wp/RR f7952f53. Amended in place by the fix round of
2026-12-16 (note at the end). It rests on Amendment 5 (STAB1) for the stability test that A5 reads.
If accepted, it supersedes the PERF-P2 design note §5.2 (P2-a2) and its work order P2-4. The PERF design lane
re-points that note under ADR 0080 A10. Measured motive: 44 cold TP flashes per drum PH flash, of which the last 38
narrow a bracket whose answer is already fixed (FL1 §1, §2.5, §2.7).

### Decisions

- **64-i** (D1, *Unrestricted flash, non-TP specs*, appended). "In PH and PS without a given opening, at each bracket
  [lo, hi], after the in-set attempt (unchanged, in the same order), the early union is attempted when its gate
  holds. Let S be the number of components with z_i > 0. The gate is:
  - (G1) both ends hold exactly S slots;
  - (G2) matching hi's slots one to one to lo's (same model and root, closest pairs first by max|Δx|, ties by lower
    lo index, then lower hi index) leaves one slot unmatched on each side, so S − 1 are shared. The union U is lo's
    slots plus hi's unmatched slot, labelled `_next(U, model)`. A root is an index among the present roots: a
    one-root vapour end has the liquid's key and is matched to it (FL1 §2.7, pure W);
  - (G3) no two slots of U share model and root within τ_comp;
  - (G4) the lever of U at t0 = (lo + hi)/2 (`_lever`'s rows and scale, solved without the clamp) has full numerical
    rank under `lstsq`'s default cutoff, and every amount is > τ_β n. A property evaluation that fails (`root_absent`)
    or a `numpy.linalg.LinAlgError` fails the gate. G4 tests rank, not conditioning (FL1 §2.3).

  The gate is necessary, not sufficient: G1 and G2 also hold across two kinks with a regime between (FL1 §2.6, the
  misfire), and the acceptance below decides. The attempt is speculative. It works on copies, and whatever its
  outcome, lo, hi, their sets and residuals, the tried set and every record except its own are left as they were. It
  solves U with the spec from the gate's amounts at t0. It is accepted if and only if:
  - (A1) the solve returns without an exception, and its returned state is converged, recomputed there: the largest
    |Δ ln f| ≤ 1e-10 (`_LN_F_TARGET`), every balance row |Σ_p n_{p,i} − z_i|/z_i ≤ 1e-11, and the spec row
    |Σ_p n_p h_p − H*|/(|H*|/Σz) ≤ 1e-11 (s for PS). These are the solve's own bounds (`multiphase.py:887`).
    `_newton` can stop on a tiny full step without its residual test (`:899`). A `FlashError` or a
    `numpy.linalg.LinAlgError` (a singular Newton matrix) raised by the solve fails A1. Any other exception
    propagates: it is a defect, not a rejection;
  - (A2) no slot was removed, and at the returned state every slot's amount is finite and > τ_β n (recomputed:
    `_newton` tests β before its final update, `:849`-`:853`);
  - (A3) lo ≤ T ≤ hi;
  - (A4) no two solved slots share model and root within τ_comp (and, under FLUID, within τ_comp in ln v̂);
  - (A5) the stability test at the solved (T, P) returns result **`pass`** (the result word; `stable` is its
    reason), **and every candidate model of the test has at least one answered job**. For a model that takes the
    trial set, that means a trial outcome with finite tm* in the report's `trials` (`trials.UNANSWERED` is +inf); a
    model tested by a scalar test (the report's `solids`) is covered by it. A5 checks this itself. With this check,
    an FL1 built on a test without Amendment 5's coverage rule still cannot accept a vacuous pass.

  An accepted union is the point's result, with the record `early union at [lo, hi] K: union of N slots`. A rejected
  attempt is recorded as `early union at [lo, hi] K not accepted: <code>`. `<code>` is one of:
  - `no_convergence` (A1);
  - `vanished` (A2);
  - `outside_bracket` (A3);
  - `collapsed` (A4);
  - `witness` (A5, result `fail`);
  - `unassessed (<reason>)` (A5 otherwise). `<reason>` is the test's reason for `unsupported` (`near_critical`,
    `near_spinodal`, or Amendment 5's `trial_search_incomplete` or `trial_search_refused`), or
    `uncovered <model>` for a pass with no answered job on candidate `<model>` (the first in candidate order).

  `unassessed` is kept distinct from `witness`: a witness proves the union unstable, while `unassessed` records that
  the test did not decide. Every code except `no_convergence` settles the key pair (κ(lo), κ(hi)), κ being the sorted
  multiset of (model, root), and the pair is not attempted again in this flash. A gate failure is neither an attempt
  nor a record. Bisection continues unchanged, and the end path (collapse to 1e-12, today's strict union, `_lever`, the
  τ_β closure) is unchanged."
- **64-j** (D1, the acceptance reading). "An early union is accepted on FL1 §2.4's premises: a converged fixed-set
  solution (A1) with positive amounts (A2) whose one tangent-plane test passes with usable coverage (A5). It is the
  PH (PS) solution to the extent of the test's claim. With `local` the union inherits the trial set's limitation, as
  the fallback does. A pass with tm_min inside the τ_tm band is near threshold, as at every closure. The shipped test
  has two gaps: τ_tm, and the finite trial set, which Amendment 5 narrows and does not close. With an exact test, the
  bracket width, the matching, the gate and settling decide cost only. With the finite test, when it misses a witness,
  they can select between an early result and a different fallback result, and neither is then certified (FL1 §2.4).
  No width threshold is used."
- **64-k** (D1, module docstring). "The TP flash's apparent set change at an invariant T lies within τ_tm/|dtm*/dT| of
  it (FL1 §2.5: 2.35e-7 K at the drum). The end path's union may therefore converge outside its own final bracket, and
  that is not an error."
- **Unchanged:** TP; `_spec_bracket` (TV, PBETA, TBETA); a given opening (E-F5-2's path); kinks and face-of-simplex
  jumps, which fail G1 (FL1 §2.8); the in-set attempt's model-multiset rule.

### Alternatives rejected

- *A width threshold* (codex's ablation used 3.125 K): it is tuned to F5 and is rejected by the brief.
- *Attempting at every bracket without settling:* up to about 40 failed solves on edge targets (a saturated outlet
  re-flashed). *Attempting once per key pair whatever the outcome:* a far first start (the drum's first gate is a
  50 K bracket) would lose the speed-up for good.
- *A root-aware rule for the in-set attempt:* it would change today's result where the conflated attempt succeeds (a
  liquid root at lo and a vapour root at hi of one continuous fluid).
- *A direct Newton (Michelsen 1987) with no bracket:* it loses 64-c's proof of a root in the box and the unchanged
  fallback.
- *A τ_β closure inside the early path:* it duplicates the end path's closure. A witness settles the pair instead.
- *A conditioning bound in G4* (fix round; codex: rank is not conditioning): it would be a new constant, and it would
  guard the wrong thing. An accepted union is as accurate as the fixed-set solve at the invariant point. That is the
  same system the end path's union solves, and the accuracy is claimed only at the registered states (FL1 §2.3). The
  gate decides only whether to try, and A1 decides convergence.
- *A gate that fires only at an invariant change* (fix round; derivation check, claim 5): the two end sets cannot
  tell an invariant point from two kinks with a regime between (FL1 §2.6, the misfire). A misfire costs one settling
  attempt per key pair.
- *Accepting `unsupported` as "no witness"* (fix round; codex, `stability.py:402`; STAB1 §10): an `inconclusive` or
  all-refused test would then accept a union that the fallback might reject. The early path is speculative, and the
  fallback is always available, so anything but a covered `pass` rejects.
- *An early closure at kinks:* the discrete result at a rounding-ambiguous target would move (FL1 §2.8, OQ-5).

### Affected requirements and migration impact

- ADR 0064 D1 (64-i to 64-k); E-F5-10 is now also met on the early path; new exit test E-F5-11. No frozen interface,
  schema, certificate field or catalogue code changes. Records are diagnostics (64-f; FL1 OQ-3, a STOP if one is
  identity-bearing).
- **ADR 0080.**
  - *D2.9 is kept.* The verifier's fresh model and the solver model both run the amended `phase/multiphase.py`, so
    `v2_certificate.py:326` (`state_point.<point>`, tolerance 0.0, a same-algorithm bitwise check) stays exact and
    holds by construction. Codex's failure there came from a solver-only patch. No work order ships the change on one
    side only.
  - *Kept exact:* D2.1 (determinism), D2.3 (verifier results and refusals) and D2.8 (X08 discrete identity: labels,
    models, roots, counts).
  - *Moved:* floats where an early union is accepted (Newton's stopping point, within (γ): codex measured 6e-14 K).
    This is a D5 algorithmic change. Family S5 ("early union") takes E-F5-11's states, and S6 runs F5 end to end.
    Each moved F0 row and working pin is judged by D4: X08 pins against `benchmarks/x08/reference.json`, the battery
    against FL1's JSON, any `s11-th` row against its CoolProp anchor, `m02` labelled NO ANCHOR (FL1 OQ-4).
    `corpus_identity.py --diff` gives the verdict, or D4.7's report by hand until WO-POL-1 merges. INVESTIGATE goes to
    D4.6.
  - *Unchanged:* where no union is accepted, results are bitwise unchanged apart from the `early union` records.
  - *Discrete results* (fix round): equal at every registered state (FL1.A2, A14). Elsewhere an accepted early union
    can differ discretely from today's only where its test misses a witness (FL1 §2.4). Such an F0 row is a discrete
    change: the pre-1.0 policy investigates it first, and it is never re-pinned as a float move.
  - *PERF counters* are re-pinned with cause (D3.5).
- **Amendment 5 (STAB1, proposed).** A5 reads that amendment's result word and coverage (64-m). On a v1 base, A5's own
  coverage check applies. The fix round re-measured N_TP under an emulation of F5-trials-v2 and found it unchanged at
  every registered PH flash (FL1 §2.7). FL1.A16 and FL1.A17 (a) to (c) need STAB1-WO1 on their base, and are `blocked`
  until then. Recommended order: STAB1 merges first.

### Exit test E-F5-11 (assertions FL1.A0 to A18)

**Setup.**
- Method `cubic.pr-v1` on the X08 W/H records (HO absent), P = 101 325 Pa, feeds as in the JSON
  `inputs.feeds_mol_per_s`, and the method's box (200, 1000) K.
- **Target rule:** a PH (PS) target is Σ_p n_p h_p (s_p) from the method's own TP evaluation at the registered
  (T, P, x_p, β_p) doubles. The θ states sit at T₃ with amounts β(θ).
- Expected values are the JSON's.
- **EU off** is a private module switch that restores today's `_bracketed` bit for bit.

**Tolerances** (floors: X08 §5, |Δ ln f| floor 5.33e-15 at PR-VLLE; D1's target 1e-10 gives |δx| ≲ 1e-10 and
|δT|/T ≲ 1e-11):
- **τ_T = 1e-10 relative.** That is 10 times the solve floor. The solver's and the reference's T₃ agree to about
  7e-13 relative (FL1 §2.5). The smallest error worth catching is a bracket point returned in place of the union's T:
  7e-10.
- **Compositions:** E-F5-4's tolerances (1e-8 absolute, and |Δ ln x| ≤ 1e-8 for x < 1e-2), 100 times the floor.
- **Amounts β:** 1e-8 absolute per mole of feed. The floor is about 3e-10 (lever error from 1e-10 compositions). The
  smallest error worth catching is a permuted grid θ, which moves β_V by 0.128 or more (`theta_spacing`); the drum θ
  lies 0.0141 from θ = 1/4 in β_V, 1.4e6 tolerances.
- **Recomputed residuals** (A1 of 64-i): the solve's own bounds. Measured at the accepted unions (`fl1_fix_probe.py`):
  |Δ ln f| ≤ 5.2e-14, balance rows ≤ 2.7e-14, spec row ≤ 6.1e-13, so the bounds 1e-10, 1e-11 and 1e-11 sit 16 to
  1 900 times above the floor. A1 catches a returned state off by 1e-9 in one balance row (FL1.A8 (h)), 100 times
  above its bound.
- **(γ)** as ADR 0080 D4.2(d) defines it, for EU on against off.

**Assertions.**
- **FL1.A0** `fl1_reference.py --check` PASS (49 claims).
- **FL1.A1** *Inside the jump (PH).*
  - States: both feeds at θ = 1/4, 1/2 and 3/4, and the drum θ.
  - Result: 3 slots (two liquid roots, one vapour root), T within τ_T of `T3.T3`, and x within tolerance.
  - β within 1e-8 of `jump.<feed>.theta.<θ>.beta` (`drum_beta` for the drum θ).
  - The acceptance record is present and there is no `set change at` record. The test's result is `pass` (reason
    `stable`), with no witness and an answered job on every candidate model.
- **FL1.A2** *The fallback, judged on its own, then the same answer.* Each A1 case with EU off meets A1's value checks
  against the JSON on its own (3 slots, T, x, β; not the record checks). Only then: within (γ) of EU on, with every
  discrete field equal (slot count, models, roots, labels after the closure, stability result, claim level). Parity
  alone is not evidence, because both paths share the trial set (FL1 §2.4).
- **FL1.A3** *Phase-rule invariance.* Over the seven A1 results (three grid θ for each of two feeds, and the drum θ),
  T and each phase's composition agree pairwise within (γ). β_V differs by 0.12 or more between any two grid θ of one
  feed (`theta_spacing.min_grid_beta_V_gap`: 0.1859 drum, 0.1282 hexane side). The drum θ's β_V differs from
  θ = 1/4's by 0.01 or more (`theta_spacing.drum_theta_nearest_grid_beta_V_gap`, 0.014087). A result that ignored θ
  fails both.
- **FL1.A4** *Both sides of T₃.*
  - States `drum_below`, `drum_above`, `hexane_below`, `hexane_above`.
  - Result: 2 slots of the registered kinds, T within τ_T, and x and β within tolerance.
  - No acceptance record.
  - Bitwise equal to EU off after the `early union` records are deleted: slots, T, residual, iterations, report,
    added, and the remaining records.
- **FL1.A5** *Single regime.* `drum_single_LL`, `drum_single_VL` and `drum_single_V`, as A4.
- **FL1.A6** *Edges (vanishing amounts).*
  - States: θ = 0 and θ = 1 for both feeds.
  - No acceptance record, and bitwise equal to EU off as in A4.
  - T within τ_T of T₃. Every phase with amount > 1e-8 n is within 1e-8 of its edge β. The vanishing phase is absent
    or holds ≤ 1e-8 n.
- **FL1.A7** *Matching and near duplicates.*
  - On the registered end sets (`hexane_below` with `hexane_above`; `drum_below` with `drum_above`), the greedy union
    has 3 slots for both pairs. Today's strict τ_comp rule gives 4 for the hexane pair and 3 for the drum pair (JSON
    `near_duplicate`).
  - All 4 slot-order permutations of the two ends (2! × 2!) give the same union (models, roots, compositions, labels), and
    bitwise the same solved result.
- **FL1.A8** *Rejection codes* (constructed unit cases).
  - (a) `no_convergence`: the pair is not settled, and a second attempt follows at the next eligible bracket (a spy
    counts two).
  - (b) `vanished`, (c) `witness`, (d) `collapsed`, (e) `outside_bracket`: each settles the pair (one attempt per
    pair). In (c) the end path's closure runs as today.
  - (f) A gate failure (a lever amount ≤ τ_β, or `root_absent` at t0): no solve and no record.
  - (g) A `numpy.linalg.LinAlgError` injected into the attempt's solve: `no_convergence`, the pair not settled. The
    flash's result is bitwise equal to EU off after the `early union` records are deleted (the bracket intact).
  - (h) A solve double that returns a state with one balance row at 1e-9 (a tiny-step stop): `no_convergence`.
  - (i) A solve double that returns a slot with amount 0.5 τ_β n (after the final update): `vanished`.
  - (j) Near-degenerate levers, on the gate helper. A constructed union whose lever matrix has σ_min/σ_max below
    `lstsq`'s cutoff fails the gate (rank), with no record. One at 1e-10, above the cutoff, passes G4: the gate
    filters rank, not conditioning, and A1 to A5 decide.
  - (k) An exception of another type (a `TypeError` double) propagates out of the flash.
- **FL1.A9** *C = 1.* Pure W at θ = 1/4, 1/2 and 3/4: 2 slots, T within τ_T of `pure_W.T_sat`, β_V within 1e-8 of θ,
  the acceptance record, and within (γ) of EU off with every discrete field equal.
  - *Amended by Amendment 7, 64-q; FL1 §8.*
- **FL1.A10** *PS.* Drum θ = 1/2 and pure W θ = 1/2, with the target rule on s: the T, x and β of A1 and A9 (θ is
  convention-free), and the acceptance record.
  - *Amended by Amendment 7, 64-q; FL1 §8.*
- **FL1.A11** *Derivatives* (the implicit rows).
  - At drum θ = 1/2, dβ_p/dĥ is within 1e-6 relative of `dbeta_dh_per_J_per_mol`.
  - At the same state, |dT/dĥ| ≤ 1e-6 × the value at `drum_below`. The derivative vanishes there: FL1 OQ-2 measures
    its floor.
  - At `drum_below` and `drum_above`, dT/dĥ is within 1e-6 relative of `dT_dh_fd`. The derivative is nonzero there.
- **FL1.A12** *Unchanged paths.* E-F5-1 and E-F5-2 pass bitwise. A PH flash with a given opening carries no
  `early union` record and is bitwise equal with EU on and off.
- **FL1.A13** *Cost* (re-measured by the fix round, FL1 §2.7).
  - *Amended by Amendment 7, 64-q; FL1 §8.*
  - On the X08 drum point, `_tp` calls per PH flash = 2 + k, where k is read from the accepted record's bracket width
    (800/2^k K).
  - Prediction: k = 4, bracket [300.0, 350.0] K, N_TP = 6 (`bisection_drum.first_gate`); pure W θ = 1/2: k = 2,
    bracket [200, 400] K, N_TP = 4 (`pure_W.first_gate`; the draft's 3 was wrong, FL1 OQ-1). Measured by the probe
    under v1 and under the v2 emulation: 6 and 4, and 8 for the hexane-side θ states (k = 6, reported, not predicted).
  - Pass if N_TP ≤ prediction + 4, which is 10 for the drum (codex's ablation point) and 8 for pure W. A result
    other than the prediction is reported with every attempt's code (FL1 OQ-1).
  - Re-measured on the base FL1-WO1 builds on. If STAB1-WO1 is on it, N_TP is measured there with F5-trials-v2 and
    compared with these predictions; a difference is reported with the trace and amends FL1 §2.7 (rule 6).
  - `solve_set` and `tangent_plane` counts are reported old against new, with v2's share of the evaluations when
    F5-trials-v2 runs.
- **FL1.A14** *End to end (ADR 0080 D5 S6).*
  - F5 cold, c1 and c2: CONVERGED and VERIFIED; `state_point.decanter#drum` value 0.0; every verifier (id, result)
    equal to the parent's.
  - Drum T and every outlet within (γ) of the parent, and within X08's registered tolerances of its reference.
  - Balances within τ_kind.
  - The acceptance record on each of the three drum `_bracketed` calls.
  - F5 cold N = 3 median and c2 one sample, reported against the parent.
- **FL1.A15** *Determinism.* A1 and A14 rerun in a fresh process are bitwise equal (ADR 0080 D2.1).
- **FL1.A16** *WH-340: each path against independent truth* (STAB1.A9's PH case; STAB1 §10). z = (0.1, 99.9) mol,
  H = `[stab1: ph.H_target_J]` (−2 329 502.2280198388 J), the method's box, on F5-trials-v2:
  - EU off, judged on its own: 2 slots (L1 on the liquid root, V on the vapour root); T within τ_T of `[stab1: ph.T]`
    (339.99806094966475 K); x, y and β_V within STAB1.A9's tolerances.
  - EU on, judged on its own: the same checks.
  - Only then: EU on within (γ) of EU off, every discrete field equal, and no `early union` acceptance record.
    Measured under the v2 emulation (`fl1_fix_probe.py`): 11 TP flashes on both paths; the one gate evaluation that
    passes G1 ([339.0625, 340.625] K, both ends L1 + V) fails G2, so no attempt is made, and the in-set attempt
    closes on L1 + V at 339.99806094966465 K.
  - With v1 forced (the trial-set seam): EU off returns single L1 with T within τ_T of 341 K (the shared defect,
    asserted as a characterisation; 7 TP flashes measured). EU on is reported with its records, not asserted.
  - `blocked` until STAB1-WO1 is on the base.
- **FL1.A17** *Unassessed is not a pass* (STAB1 §10). At the drum θ = 1/2 attempt, a test double replaces the
  attempt's own stability call only (a seam on the helper; the flash's other tests are untouched):
  - (a) every job refused, on STAB1-WO1's base (`unsupported`, `trial_search_refused`): rejected
    `unassessed (trial_search_refused)`;
  - (b) `unsupported` with reason `near_critical`: `unassessed (near_critical)`;
  - (c) `fail` with a witness: `witness`;
  - (d) `pass` whose `trials` hold no answered job on candidate `FLUID` (what a test without Amendment 5's coverage
    rule reports when every job is refused): `unassessed (uncovered FLUID)`.
  - In each case the pair is settled, the four records are pairwise distinct, and the flash's result is bitwise
    equal to EU off after the `early union` records are deleted (the fallback decides).
  - (a) is `blocked` until STAB1-WO1 is on the base. (b) to (d) run on either base. This narrows STAB1-F1, which
    blocks all of A17.
- **FL1.A18** *The misfire: the gate is not sufficient* (derivation check, claim 5; FL1 §2.6). On the gate-and-union
  helper, z = (0.1, 99.9) mol, the target of A16, the bracket [300, 342] K, each end's set from `_tp` at its T:
  - The ends: 2 slots each, L1 + aq at 300 K and L1 + V at 342 K, x and β within tolerance of `states.misfire_lo`
    and `states.misfire_hi` (β_aq 6.0738e-4 and β_V 0.42118). These states are registered *because* the feed has no
    jump (`z_W < x_W(L1)` at T₃, generator claim) while its ends satisfy G1 and G2.
  - The gate holds (G1 to G4).
  - The attempt is rejected `vanished` (the aqueous slot is removed; measured amount fraction 9.2e-14), with its
    record, and the pair is settled: a second call on the same pair makes no solve (a spy counts one).
  - The full PH flash at this target is bitwise equal with EU on and EU off after the `early union` records are
    deleted, on the base FL1-WO1 builds on (no attempt is made on its own bisection, measured under v1 and the v2
    emulation).

An implementation that cannot run an assertion reports it as `blocked` with the reason in the decisions file. A
missing assertion is never a pass.

### Work orders (branch `wp/FL1` from the current numerics head: wp/RR f7952f53, or `main` once RR merges)

| # | WO | Files | Acceptance | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **FL1-WO1** Early union | `phase/multiphase.py` (`_bracketed`, one private gate-and-union helper, the EU switch, docstring 64-k); `tests/f5/test_fl1_early_union.py` | FL1.A0 to A13, A15, A17 (b) to (d) and A18 (flash level); A16 and A17 (a) once STAB1-WO1 is on the base, `blocked` before; FL1 OQ-1 trace, OQ-2 floor, OQ-3 answer and OQ-6 count in the decisions file; `tests/f5`, `tests/f6`, `tests/x08`, `tests/test_t03_phase*` green except the working pins that move, which are listed and not re-pinned | moves floats where a union is accepted | Opus |
| 2 | **FL1-WO2** The registered move | X08 working pins and PERF counts re-pinned with cause; F0 `--diff` (or the D4.7 report); the ADR 0080 D5 S5 and S6 report; manifest | FL1.A14; D4 verdict RE-PIN, or INVESTIGATE routed to D4.6; the surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`; F0 on the branch | registered move (ADR 0080 D4, D5) | Opus; Sonnet for the manifest |

One `reviewer` pass covers both before the merge. The merge waits for this amendment's card.

### Findings for the orchestrator (no other document is edited here)

- **FL1-F1.** `docs/derivations/F5-perf-hypotheses.md` gives the drum's box as (150, 1500) K and the count formula with
  1350 K. The box is (200, 1000) K (`_temperature_box`), and the measured width is 800/2^42 bitwise (FL1 §1).
- **FL1-F2.** The bisection closes on the τ_tm band edge, T₃ − 2.3511e-7 K, not on T₃ (FL1 §2.5).
- **FL1-F3.** PERF-P2 §5.2, P2-4 and ADR 0080 D5's S5 row should cite this amendment.
- **FL1-F4 (fix round).** The decisions log's "A5 reads `result == stable`" (LINE07_DECISIONS, STAB1-FIX entry) uses
  the reason word. The result word is `pass` (`stability.py:406`), and 64-i A5 now reads it.
- **FL1-F5 (fix round).** The STAB1 count harness and this fix round's probe score job 2 on its held root. A point
  that is a witness only on its reporting root is not counted by either. STAB1-WO1's own counts settle it (FL1 OQ-6).

### Fix round (2026-12-16, LINE07-FL1-FIX)

Applied in place from the derivation check (`docs/reviews/FL1-derivation-check.md`), codex's check
(`docs/derivations/FL1-CHK-codex.md`) and STAB1's consequences (Amendment 5 Finding STAB1-F1; STAB1 §10; codex
STAB1-CHK item 4). The early-union design, the bit-identical fallback and the (200, 1000) K box are not reopened.
Amendment 5's stability test is cited, not restated. Reference: 49 claims (was 41). New measurement script:
`fl1_fix_probe.py` at wp/RR f7952f53. FL1 §7 has the item-by-item table for the derivation.

| # | item | where it landed |
| --- | --- | --- |
| 1 | Checker claims 1 and 2 (rank X = S, affinely independent phases for S ≥ 3); codex's §2.1/§2.3 conditions (nonzero feasible interval, regular phase blocks, H unique iff h annihilates feasible differences, C_p > 0 a premise) | FL1 §2.1, §2.3 |
| 2 | Checker claim 3: A5 checks tm* ≥ −τ_tm, not ≥ 0; two gaps; "both paths wrong identically" and "settling is cost-only" withdrawn (codex) | 64-j; FL1 §2.4, §5; Discrete results (migration impact); FL1 OQ-7 |
| 3 | Checker claim 5: the gate fires without an invariant change; G2 is the general rule; the misfire at z_W = 0.001 on [300, 342] K | 64-i (the gate is necessary, not sufficient); Alternatives rejected; FL1 §2.6, §2.8; **FL1.A18** |
| 4 | Codex: A5's "no witness" includes `unsupported` (`stability.py:402`) | 64-i A5; Alternatives rejected |
| 5 | Codex: explicit final amounts, residual, balance, spec, no collapse | 64-i A1, A2; Tolerances (recomputed residuals, measured floors); FL1.A8 (h), (i) |
| 6 | Codex: LinAlgError in the speculative try is a failure with the bracket intact; other exceptions propagate | 64-i (speculative attempt, A1, G4); FL1.A8 (g), (k) |
| 7 | Codex: conditioning beyond rank; near-degenerate levers | Alternatives rejected; FL1 §2.3; FL1.A8 (j) |
| 8 | Codex: §2.1/§2.3 conditions | as item 1 |
| 9 | Codex: keep A14 | FL1.A14 unchanged |
| 10 | Codex: FL1.A3 impossible as written | FL1.A3 (seven results; grid spacing and the drum θ apart, generator `theta_spacing`) |
| 11 | STAB1-F1: A5 reads the result `pass` (`stable` is the reason) and usable coverage per candidate, checked by A5 itself; all-refused rejected; `unassessed` distinct from `witness` | 64-i A5 and the codes; FL1.A1; **FL1.A17** (a) to (d) |
| 12 | STAB1-F1: 64-j "to the extent of the test's claim" | 64-j |
| 13 | STAB1-F1: N_TP re-measured with F5-trials-v2 (emulated; the build re-measures on STAB1's base) | FL1 §2.7 (drum 6 unchanged; pure W 4, the draft's 3 corrected; hexane side 8); FL1.A13; FL1 OQ-1, OQ-6 |
| 14 | STAB1-F1, codex STAB1-CHK item 4: WH-340 exercised; each path judged against independent truth, then parity | FL1.A2 (the fallback judged on its own), **FL1.A16** (measured under the emulation: no early attempt at WH-340, both paths L1 + V at 339.99806094966465 K) |

Also fixed: `fl1_reference.py` as first committed failed `ruff check` (61 findings) and `ruff format --check`, which
CI runs on the whole tree. It now passes both (a file-level noqa for the mathematical names, as `stab1_reference.py`
has), and its output is unchanged by the reformatting (`--check`).

Not applied: nothing of the brief. Narrowed: STAB1-F1 blocks FL1.A17 in full, and this round blocks only A17 (a),
since (b) to (d) use doubles that exist on either base. New assertion ids: FL1.A16 and A17 (from STAB1-F1, now in
this exit test), FL1.A18, and FL1.A8 (g) to (k). Changed: A0, A1, A2, A3, A13, and the work order's acceptance. Open
for the user: FL1 OQ-5, unchanged, with its default. New facts to measure: OQ-6 and OQ-7, with defaults.

## Amendment 5 (Accepted 2026-12-16, LINE07-STAB1): the trial set must reach the vapour branch

**Status: Accepted, 2026-12-16** (the user, Decision Desk `ofs-line07-stab1-accept`, choice A, signed
2026-12-16T07:23:46Z, with the defaults STAB1-Q4..Q8; proposed 2026-12-16). Amendment 4 Accepted the same day. Derivation: `docs/derivations/STAB1-trial-coverage.md`
(cited as STAB1 §n). References: `docs/derivations/scripts/stab1_reference.json`, from `stab1_reference.py` (`--check`;
111 claims; independent 50-digit PR, cited `[stab1: <key>]`). Measurements: `docs/derivations/scripts/stab1_f5_count.py`
and `stab1_panel_probe.py` at wp/RR f7952f53. Amended in place by the fix round of 2026-12-16 (note at the end). Motive (two sources, FL1 check claim 3 and codex STAB-1; STAB1 §1): at W/H, n = (0.1, 99.9) mol,
340 K, 101 325 Pa the shipped test passes single L1 (`pass`, `local`, tm_min 0.5628) while a vapour witness has
tm* = −0.0432744961; PH at H = n h_L(341 K) returns L1 at 341 K instead of L1 + V at 339.998060949665 K. In F5's own
decanter run, 12 tests make the same error, all in the verifier's bracketed re-flash of the L outlet (`stream_point.L`;
call stack measured, STAB1 §1): intermediate tests, no final certificate known wrong. The cause (STAB1 §3-§4):
the least-Gibbs root rule is right pointwise, but a local search on the envelope cannot cross its concave kinks, and
no v1 start lies in the vapour minimum's basin, because Wilson's ideal-solution K puts the vapour start next to the
feed.

### Decisions

- **64-l** (D2; Q5.R2 as adopted). "The built-in trial set is `F5-trials-v2`; `F5-trials-v1` stays registered,
  unchanged and selectable (a method's selection, or a test seam), and every report names the set that ran. Its jobs,
  per fluid model, in order (ties by this order):
  1. the v1 jobs unchanged: `wilson_vapour`, `wilson_liquid`, `near_pure[<c>]` per support component, on the
     least-Gibbs root at every evaluation (`single`) or on their model (`split`), with v1's K source and minimiser;
  2. `ideal_vapour`, only for a `single` model whose face has R ≥ 2 roots: start W_i = exp(d_i) on the support (0
     elsewhere), v1's minimiser with ln φ taken at every evaluation on the largest present root;
  3. the skip rule (S): job 2 is not run once the test has retained a witness from an earlier job (a witness already
     decides `fail`; S changes only which witness is reported and whether job 2's end enters `minima`);
  4. jobs are merged (run once, the outcome reported under each id) only when identical: the same model, the same root
     policy (envelope, or held on the largest present root) and bitwise the same start W; never by W alone.
  Each job has a terminal point and, kept apart, an optional witness. The terminal point takes exactly one class, the
  first that applies in this order: `refused` (an iterate had no present root, `trial_unanswered`, Q5.R5: no terminal
  point); `nonfinite` (its tm*, gradient or composition not finite); `trivial` (Q5.R3, tested on the reporting root;
  converged or not, as v1); `superseded` (job 2 only: converged and non-trivial where the largest root is not
  least-Gibbs); `stationary` (converged, non-trivial, its root least-Gibbs there); `capped` (non-trivial, not converged
  at the Newton cap). The **reporting root** of a point is the least-Gibbs present root at its W, from the same face
  evaluation: tm* is reported on it and triviality is tested on it (for the v1 jobs it is the root they ran on).
  **Witness retention:** every evaluation of every job, iterate or line-search point W, is scored on its reporting
  root; W is retained if it is non-trivial there and scores below −τ_tm; a job's witness is its terminal point if that
  is retained, else its least-scoring retained point (ties by evaluation order); the test's witness is the least over
  the jobs (ties by job order). The witness record {job, evaluation index, W, reporting root, score as tm*, `terminal`}
  is separate from the job's terminal data {W, root, tm*, class, converged, gradient}. `split` methods and
  composition-free-K methods get no job 2. The descriptor payload adds `{"id": "ideal_vapour", "start": "exp(d)",
  "root": "largest_present", "for": "single, R >= 2", "skip": "a witness already retained"}`, `"merge": "identical
  model, root policy and start"` and `"retention": "least_gibbs_score"` to v1's payload, title `Stability trial set
  F5-trials-v2 (Wilson vapour, Wilson liquid, near-pure, ideal vapour on the largest root)`."
- **64-m** (D2, D7; Q5.R4 as adopted, the claim at C > 1). "In order: `fail` if a witness exists, whatever the other
  jobs' classes; `unsupported` with `near_critical` or `near_spinodal` by Q5.R4's rule read on the v1 jobs only;
  `unsupported` with reason `trial_search_incomplete` and claim level `inconclusive` if a job ended `capped` or
  `nonfinite`, with the record `trial_search_incomplete(<point>, <model>: <trial>, <gradient>)` naming the first;
  `unsupported` with reason `trial_search_refused` and claim level `inconclusive` if a candidate model has no answered
  job (every job on it `refused`), with the record `trial_search_refused(<point>, <model>)` naming the first, so a test
  whose every job is refused is never a pass; else `pass`, `exact` where Q5.R4 says so and `local` otherwise, the
  limitation text unchanged. `inconclusive` is never read as pass: the flash closes on its set as for `near_critical`,
  and the verifier's stability row is `unsupported`, so the run is UNVERIFIED with `unsupported_check`. A `refused` job
  is the method's admissibility decision at its composition, not a gap among the jobs that answered; a pass with
  refused jobs keeps their records."
- **64-n** (D5). "The FLUID `minima` (hence D5's tracked W and ι) read the `stationary` ends only; `tm_min` is the
  least of the `stationary` ends' tm*, the test's witness score and the scalar tests; a `superseded` end is recorded in
  the trials only. A retained point that is not a `stationary` end proves `fail` but is no minimum: it supplies no
  tracked W or ι by itself. What supplies them is a `stationary` end (witness or not). What every witness supplies is
  the flash's seed (the stage-wise loop stages its model's slot from W on its reporting root), which needs tm*(W) < 0,
  not stationarity. A W found by job 2 is continued on the least-Gibbs root, as every tracked W is."
- **Unchanged:** the C = 1 scalar test and root enumeration; pure solids and one-component confined candidates; D6;
  τ_tm, τ_comp, the near-threshold band; the minimiser and its tolerances; the K source; the `starts` and `reverse`
  test seams (a test double runs only its own starts, `trial_set` `test-double`).

### Alternatives rejected

Every start on every branch, and liquid-held twins (+31.5 % evaluations on F5's case, no decisive witness; STAB1 §6.4
and STAB1-Q2; Theorem 1 requires both branches searched but does not show that only the largest lacked a start: that
is premise (L), supported by the panel and the scans); exp(d) on the envelope (it reaches the aqueous minimum at
WO-340, not the vapour branch); a dense scan at run time (binary only; it is the oracle); a fixed root index, Wilson
starts alone, FL1's A5 as sufficient (ruled out by the brief); a global method (Q5).

**The draft skip rule S0, rejected for now** (DECISION LINE07-STAB1-skip; STAB1 §6.4): job 2 not run when an envelope
job ended converged on the largest present root with at least two present. Its endpoint equivalence fails at SB-300
(codex STAB1-CHK item 2): the trivial Wilson ends at a composition maximum trigger it while job 2 ends 0.019 away in
x1 (no false pass there, none found by either check). Cost +1 043 (+7.1 %) on F5's case, 290 of its 407 skips on
trivial ends only. **S0 without trivial triggers (S0x)** costs +3 066 (+21.0 %), more than S. Either is admitted as a
solver-only cost heuristic (never in the verifier) only with (i) a proof of (V)'s uniqueness clause for the model
class, (ii) a run-time check that the triggering end is a strict local minimum on the largest root (for a trivial end,
λ_min > 0 at the reference), and (iii) the forced-on versus skipped comparison as an assertion (STAB1-Q7).

### Affected requirements and migration impact

- **This ADR:** D2 (64-l), D2 and D7 (64-m), D5 (64-n); Q5.R2, Q5.R3's "any W" (retention) and Q5.R4 as adopted by the
  header; Q5.R5's refusal as read by the claim (a candidate refused at every job is not assessed, so not a pass;
  STAB1-Q4); new catalogue codes `trial_search_incomplete` and `trial_search_refused`; E-F5-3 and E-F5-9 unchanged;
  new exit test E-F5-12.
- **No schema change:** `phase_stability.claim_level` is a string and `result` keeps its three words;
  `verify/phase_report.py` `REASONS["unsupported"]` gains `trial_search_incomplete` and `trial_search_refused`.
- **Cost** (STAB1 §6.5, measured on v1's flow): +6 or +7 face evaluations per test where job 2 runs on the X08 faces;
  on F5's case **+1 490 on 14 634 trial evaluations (+10.2 %)** under S, 344 of 560 tests skipping (every test with a v1
  witness; +3 885, +26.5 %, with no skip). Retention costs no evaluation; on F5's case it adds no `fail` and moves no
  reported witness. In 14 skipped tests job 2 would have added a minimum to `minima`, in none a deeper witness.
- **ADR 0080.** An algorithmic change to the stability test. Its discrete changes are intended exactly where v1 misses
  a decisive witness; this amendment is the D4.6.3 ruling that accepts them, naming the rows (E-F5-12's WH-339,
  WH-340, WH-341 and their flashes, STAB1.A1, A8, A9) and their references (`[stab1: …]`). Elsewhere:
  - *Kept exact:* D2.1; D2.3 (every check (id, result), status, refusal path: F5's `stream_point.L` re-flash changes its
    path above T₃, and an (id, result) change there is a STOP); D2.8 (labels, models, roots, counts); D2.9 (cache on
    and off; E-F5-1 and E-F5-2 are unaffected, v1-path runs never reach the test and split jobs are v1's).
  - *Moved:* phase-report `trial_set` (a word in the R0 projection of every v2 run at C > 1) and `tm_min` where job 2
    reaches a positive vapour minimum below v1's (WH-338: 0.5275 → 0.0137); D5's ι where that minimum is now tracked
    (only at tests without a witness, under S);
    working pins over them (D3.5) re-pinned with reason "STAB1: trial set F5-trials-v2"; served digests by the
    `without_<pkg>` rule; `registry_sha256` and the built-in pins (D2.11) for the new descriptor.
  - *F0:* predicted PASS. No M2-M6 corpus run takes the C > 1 test (SYN-001, T05b, m02 and s11-gp are v1 runs on
    legacy dispatch; s11-th is C = 1) and M9 hashes no `phase/` or `verify/` file. `corpus_identity.py --diff` (or D4.7's
    report) decides; a move explained by the registry snapshot is RE-PIN under D4.3.
- **FL1 and VS1:** findings STAB1-F1 and STAB1-F2 below; neither must be re-sequenced behind this amendment as a whole
  (STAB1 §10).

### Exit test E-F5-12 (assertions STAB1.A0 to A18)

**Setup.** Method `cubic.pr-v1` on the X08 PR records (as `tests/f5/test_stability_cgt1.py` `_pr` builds it),
P = 101 325 Pa; for SB-300 on the synthetic records `inputs.synthetic.SB` (T_c, P_c, ω, k_ij as given; M and
cp_ig_b0 enter nothing tested) at the state's own `P`. States: `inputs.states` of the JSON (ten), z = n/Σn, the
active set one FLUID phase at z on its least-Gibbs root, the candidates `("FLUID",)`. *v1 forced:* `F5-trials-v1`
selected. Seams: skip rule off; retention off; job 2 capped (SS 0, Newton 0). Face doubles (A6, A17, A18): a
two-component `single` (A17 (b): `split`) evaluator returning scripted roots and ln φ per call, as `tests/f5` already
builds doubles. Expected values are the JSON's.

**Tolerances** (STAB1 §8; floors measured, production against the reference: on the nine X08 states |Δtm*| ≤ 2.9e-15,
|Δx| ≤ 9.4e-14; at SB-300 |Δtm*| ≤ 1.3e-16, |Δx| ≤ 2.2e-13, job 2's shallow minimum):
- **tm\*, tm_min, a witness's tm\*: 1e-10 absolute**, 4.5 decades above the floor; the smallest error worth catching is
  a job stopped at its start (8.0e-4 at WH-340) or a wrong basin (0.055 or more, the closest pair of distinct minima on
  the panel, WH-z2-335).
- **Compositions:** E-F5-4's, 1e-8 absolute and |Δ ln x| ≤ 1e-8 for x < 1e-2 (the aqueous minima have x down to 1.8e-54).
- **T:** τ_T = 1e-10 relative; **β:** 1e-8 absolute per mole of feed (FL1's, Amendment 4).
- **Counts:** exact, except A12's cost band.

**Assertions.**
- **STAB1.A0** `stab1_reference.py --check` PASS (111 claims).
- **STAB1.A1** *The defect.* At WH-339, WH-340, WH-341: `fail`; witness trial `ideal_vapour`, tm* within 1e-10 of
  `states.<s>.expected.v2.witness.tm_star`, its x_W within tolerance of `….witness.x1`; its root is root 2 and is the
  least-Gibbs root at W; `recheck_witness` reproduces tm* within 1e-12 (Q5.A3). v1 forced: `pass`, `local`, tm_min
  within 1e-10 of `….expected.v1.tm_min` (the aqueous minimum: the shipped answer).
- **STAB1.A2** *Stable side and the vanishing state.* WH-338: `pass`, `local`, tm_min within 1e-10 of
  `….expected.v2.tm_min` (0.0137120896, the vapour); v1 forced: tm_min of `….expected.v1` (0.5274583469). At z of
  WH-340 and T = `bubble.T_double`: `pass`; job 2 runs and sets tm_min, |tm_min| ≤ 1e-12 (the reference −1.34e-16; the
  floor about 3e-15); not `near_threshold` (|tm_min| < 1e-9, Q5.R3's band).
- **STAB1.A3** *The panel against the oracle.* At each of the ten states: the result is `oracle.result` and
  `expected.v2.result`; a `fail` has `expected.v2.witness` (trial exact, tm* and x within tolerance); a `pass` has
  `local` and tm_min within 1e-10 of `expected.v2.tm_min`; job 2 matches `expected.ideal_vapour_job` (`run` false: no
  `ideal_vapour` outcome; else its terminal class is `class` and it has a witness iff `witness`). v1 forced reproduces
  `expected.v1` the same way, so v1 is wrong exactly at WH-339, WH-340, WH-341.
- **STAB1.A4** *Each job's end against the descent basins.* At each state, each v1 job's end is trivial iff
  `starts.<job>.envelope_descent_ends.trivial` (a start at z, `stationary_start`, ends there converged), else within
  tolerance of its x1 and tm*; job 2's end (where it runs) is `starts.ideal_vapour.largest_descent_ends`. Under v2
  every v1 job's minimisation is bitwise v1 forced's.
- **STAB1.A5** *The skip rule S.* At WH-z2-335, WO-z5-380, HO-z5-500 and SB-300 (`skip_rule_predicts_skip`) there is no
  `ideal_vapour` outcome; at the other six job 2 runs. With S off (seam), at all ten states: result, witness and tm_min
  equal `expected.v2_skip_off` (= `expected.v2`); job 2 ends within tolerance of
  `starts.ideal_vapour.largest_descent_ends` with `expected.ideal_vapour_job_skip_off`'s class and witness; `minima`
  gains an entry exactly where `adds_a_minimum` (WH-z2-335) and is otherwise unchanged. S also fires on a retained
  witness that is not a terminal point (A18 (c)).
- **STAB1.A6** *Retention and the reported root.* (a) A constructed face double (two components, `single`, one root)
  on which a job's first evaluation scores tm* = −0.01 and its end is trivial: `fail` with that job's witness at
  −0.01; with retention off, `pass`. (b) WO-340: job 2 is `superseded`, its score on the reporting root within
  1e-10 of `starts.ideal_vapour.largest_descent_ends.rescored_tm_star` (+0.757160158, no witness); tm_min, `minima` and
  the result are v1 forced's bitwise. (c) A witness found by job 2 is reported on the least-Gibbs root at W (A1).
- **STAB1.A7** *Inconclusive is a result.* WH-338 with job 2 capped: job 2 `capped` (its start scores
  +0.0144863221, `states.WH-338.tm_star_at_exp_d_on_largest`); result `unsupported`, reason `trial_search_incomplete`,
  claim level `inconclusive`, the record names `ideal_vapour`; in a certificate the `phase_admissibility.<p>.stability`
  row is `unsupported` and the status UNVERIFIED with `unsupported_check`, never VERIFIED. Control: the same cap at
  WH-340 gives `fail` with tm* within 1e-10 of `states.WH-340.tm_star_at_exp_d_on_largest` (−0.0424767048): the
  start's own evaluation is the witness.
- **STAB1.A8** *TP flash.* TP at WH-340: two slots of the FLUID model, one on root 0 and one on root 2, β_V within 1e-8 of
  `tp340.beta_V`, x and y within tolerance of `tp340`, stability `pass` `local`. v1 forced: one slot (L1).
- **STAB1.A9** *PH flash.* Target H = (Σ_i n_i) h(341 K, z) on the method's own face, least-Gibbs root (Amendment
  4's target rule): two slots, T within τ_T of `ph.T`, x, y within tolerance, β_V within 1e-8 of `ph.beta_V`, stability
  `pass` `local`. v1 forced: single L1, T within τ_T of 341 K.
- **STAB1.A10** *VS1.* When ADR 0081's verifier is on the base: E-VS1-6.5 (STAB1-F2); else `blocked`.
- **STAB1.A11** *End to end (ADR 0080 D5 S6).* F5 cold, c1, c2: CONVERGED, VERIFIED, every (id, result) equal to the
  parent's; the solution state bitwise equal to the parent's (the solve's tests gain no witness; measured: the 12
  new witnesses are in the L outlet's re-flash), else within (γ) with every discrete field equal and the cause
  reported; `stream_point.L`'s derived signature equal and T within (γ). The count of tests where only job 2 has a
  witness is reported (12 at f7952f53's flow). Any (id, result) or status change is a STOP (D2.3).
- **STAB1.A12** *Cost.* Over F5's case, face evaluations inside the trial jobs: v2 − v1 ≤ 15 % of v1 (prediction
  +10.2 %, 1 490 on 14 634, measured on v1's flow; v2's own flow differs where the 12 new witnesses re-route the
  verifier's re-flash, so the count is reported with that difference); the skip count reported (prediction 344 of 560,
  every test with a v1 witness). The band catches the skip rule missing (+26.5 %) and twins (+31.5 %); a count above
  12 % is reported to the design lane (STAB1-Q8), not absorbed.
  *Note (2026-12-16, STAB1 review `docs/reviews/STAB1-review.md`, STOP STAB1-close-Q1 decided):* the 15 % band is
  missed on v2's flow (+17.6 %) and stays recorded as missed; A12 is judged by A12': (i) zero tests run job 2 after an
  earlier job retained a witness, (ii) job 2 costs at most 10 face evaluations per run (`tests/f5/test_stab1_a12_cost.py`).
- **STAB1.A13** *Unchanged paths.* (a) The MG and SYN-001 states of `tests/f5/test_stability_cgt1.py`: v2's report
  bitwise v1 forced's except `trial_set`. (b) E-F5-1 and E-F5-2 bitwise. (c) Over tests/f5, tests/x08, tests/f6 and
  F5 cold, c1, c2: the counts of tests with a `capped` or `nonfinite` job and of tests with a candidate whose every
  job is `refused` (prediction 0 and 0); a VERIFIED run that turns UNVERIFIED is a STOP (STAB1-Q1). (d) F0 as
  predicted under migration impact.
- **STAB1.A14** *Census* (STAB1 §9). Every certified `pass` at C > 1 in the suites of A13 (c), re-judged on the method's
  face on both outer roots: S = 2 on STAB1 §8's logit grid; S = 3 on u_k = ln(x_k/x_3), k = 1, 2, over [−60, 60]² at
  step 0.5. A grid point with tpd < −τ_tm on any present root is a witness (Corollary 1); its count at certified
  passes must be 0, else a STOP. Counts by support size go into the decisions file.
- **STAB1.A15** *Determinism.* A1, A3, A11 and A16 rerun in a fresh process are bitwise equal (ADR 0080 D2.1).
- **STAB1.A16** *A trivial end at a composition maximum (SB-300; codex STAB1-CHK item 2).* (a) `wilson_vapour` and
  `wilson_liquid` end converged and `trivial` at z (|Δx| ≤ 1e-8) on root 2 with three roots present, each without a
  witness (`starts.<job>.envelope_descent_ends`: `stationary_start`); λ_min of the stability matrix at z is negative
  (sign only; −0.476 measured at f7952f53: z is a maximum, `reference_stationary.kind`). (b) Result `fail`, witness `near_pure[S1]`, tm* within 1e-10
  of `expected.v2.witness.tm_star` (−0.146788980523), x1 within tolerance; `near_pure[S2]` ends within tolerance of
  `starts.ideal_vapour.largest_descent_ends` (x1 0.877047302543, tm* −1.9227065025e-4). (c) Under S: no `ideal_vapour`
  outcome. (d) S off: job 2 ends `stationary` with a witness, x1 within 1e-8 and tm* within 1e-10 of
  `starts.ideal_vapour.largest_descent_ends`, one root present there; result, witness and tm_min equal
  `expected.v2_skip_off`; `minima` unchanged (job 2's end is near_pure[S2]'s). (e) v1 forced: (a) and (b) bitwise.
  The generator's claims make (a) S0's trigger and (d)'s end 0.019 away from it: the case on which S0's endpoint
  equivalence fails.
- **STAB1.A17** *Coverage and refusals (64-m).* Face doubles: (a) every job refused: result `unsupported`, reason
  `trial_search_refused`, claim `inconclusive`, the record names the model; in a certificate the stability row is
  `unsupported` and the status UNVERIFIED, never VERIFIED. (b) A `split` double with candidates (VAPOR, LIQUID) whose
  LIQUID jobs are all refused and whose VAPOR jobs answer without a witness: `unsupported` `trial_search_refused`
  naming LIQUID. (c) Some jobs refused on each candidate, the others answered without a witness: `pass` `local` with
  the `trial_unanswered` records. (d) A refused job before a job that finds a witness: `fail` with that witness. The
  control (c) keeps (a) and (b) from passing by an accidental "never pass".
- **STAB1.A18** *End classes, the reporting root and the witness record (64-l, 64-n).* Face doubles: (a) priority: a
  job whose terminal point is non-finite at the reference composition is `nonfinite`, not `trivial`, and the test is
  `inconclusive`; the same job with a finite terminal point at z is `trivial` and the test passes (control). (b) A
  retained witness at a job's first evaluation (tm* −0.01) followed by each of a `trivial`, `superseded` (job 2),
  `refused` and `capped` terminal: in each, `fail` with the witness's W, reporting root and score from the retained
  point, `terminal` false, and the job's own terminal class as constructed; the witness is in neither `minima` nor D5's
  tracked W (`indicators.open_tracking` gives no tracked W from it). (c) The same retained witness on a v1 job of an R
  = 3 double: no `ideal_vapour` outcome under S. (d) Job 2 whose terminal point is z on the held largest root while the
  least-Gibbs root at z is the reference's: `trivial` on the reporting root (tm* 0), not `superseded` and not a
  witness.

An implementation that cannot run an assertion reports it `blocked` with the reason in the decisions file. A missing
assertion is never a pass.

### Work orders (branch `wp/STAB1` from the current numerics head: wp/RR f7952f53, or `main` once RR merges)

| # | WO | Files | Acceptance | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **STAB1-WO1** Trial set v2 | `phase/trials.py` (job 2, the skip rule S, merging, end classes and priority, the reporting root, retention and the witness record, payload and ids), `phase/stability.py` (64-m with coverage, 64-n, `CLAIM_INCONCLUSIVE`), `verify/phase_report.py` (the two reasons), `registry/builtin/phase.json` by `scripts/registry_builtin.py --write`; `tests/f5/test_stab1_coverage.py` with the seams and the face doubles | STAB1.A0 to A9, A13 (a) to (c) on the suites, A15 to A18; `tests/f5`, `tests/x08`, `tests/test_t03_phase*` green except the working pins that move, listed and not re-pinned | moves discrete results at the named rows only | Opus |
| 2 | **STAB1-WO2** The registered move | F5 end to end, the cost count, the census script (`scripts/stab1_census.py`), F0 `--diff` (or D4.7's report), working pins and provenance re-pinned with cause, manifest and its harvest rows | STAB1.A11, A12, A14, A13 (d); the surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py` | registered move (ADR 0080 D4.6.3, this amendment) | Opus; Sonnet for the manifest |

One `reviewer` pass covers both before the merge, which waits for this amendment's card. No method's `coverage.feed`
changes, so no admitted triple moves.

### Findings for the orchestrator (no other document is edited here)

- **STAB1-F1 (Amendment 4, FL1; STAB1 §10).** A5 accepts iff the test's result is `pass` (`stable` is the reason) and
  every candidate has an answered job (usable coverage); `fail` rejects with `witness`, every `unsupported` reason
  and an uncovered pass with a new code `unassessed`, kept distinct from `witness`; an all-refused test is a
  rejection. 64-j must say the union is the solution to the extent of the test's claim (a `local` union inherits the
  trial set's limitation; τ_tm band as at every closure), and FL1 §2.4 must name both gaps (FL1 check gaps 1 and 2).
  New FL1.A16: STAB1.A9 with EU on and off, each path judged against `[stab1: ph]` on its own, then within (γ) of each
  other (parity alone is not evidence); v1 forced, EU off single L1 (EU on reported). New FL1.A17: all-refused,
  `near_critical` and `fail` doubles give `unassessed`, `unassessed`, `witness`. FL1.A13's N_TP per PH flash is
  re-measured on the STAB1 base (changed intermediate TP phase sets can move the bracketing). FL1-WO1 can proceed
  now; FL1.A16 and A17 are `blocked` until STAB1-WO1 is on its base. Recommended order: STAB1 merges first.
- **STAB1-F2 (ADR 0081, VS1; STAB1 §10).** D4.1 runs a superset of the solver's jobs with no skip: v1's and VS1's
  as-is starts plus `ideal_vapour` held on the largest root, always; jobs merged only by model, root policy and W; the
  end classes with their priority, the reporting root and retention with its separate witness record. E-VS1-1.3's
  counts and the audit-mode counts are re-derived with v2 (prediction: drum 12, feed point 9). New E-VS1-6.5: the
  claimed single L1 at WH-340 fails stability with tm* within 1e-3 relative of −0.0432744961, status FAILED, and
  passes with `ideal_vapour` removed. New E-VS1-6.6: STAB1.A18 (b)'s four retained-witness cases on the verifier's
  search. E-VS1-6.5 needs VERIFY-1's binding (T and P bound to x; one source so far, not live on the shipped certify
  path): a claim with T rewritten to 338 K while x holds 340 K must fail by the binding. WO-VS1-1 waits for this text,
  not its code; WO-VS1-2 to -4 proceed.
- **STAB1-F3.** Q5.R4's "unsupported … not by itself preventing VERIFIED" contradicts `verify/verdict.py` `grade`
  (an `unsupported` row in a required category gives UNVERIFIED); 64-m relies on the code (STAB1-Q5, Q6).
- **STAB1-F4.** ADR 0080 D5's family table could gain "S7 trial coverage: E-F5-12's panel, its bubble state and either
  side"; not edited here.
- **STAB1-F5.** `docs/roadmap/foundation-rulings.md` Q5.R2 and Q5.R4 describe v1, and Q5.R5 does not say that a
  candidate refused at every job is not assessed; a pointer to this amendment is due when it is accepted.

### Fix round (2026-12-16, LINE07-STAB1-FIX)

Applied in place from the derivation check (`docs/reviews/STAB1-derivation-check.md`, "checker") and codex's check
(`docs/derivations/STAB1-CHK-codex.md`, "codex"), as judged in `docs/LINE07_DECISIONS.md` ("STAB1-CHK judged";
DECISION LINE07-STAB1-skip). Theorem 1, Corollary 1 and exp(d) as a generator are not reopened; the WH-340 numbers are
not re-measured. Reference: 111 claims (was 100); the nine X08 states' values are unchanged, SB-300 is added.

| # | item | where it landed |
| --- | --- | --- |
| 1a | Checker must-fix 1: assumption (a), the reference on its own least-Gibbs root | STAB1 §2 |
| 1b | Checker must-fix 2: (V)'s uniqueness only among points with at least two roots | STAB1 §5 (V) |
| 1c | Checker must-fix 4: §1 "certify" → "pass"; the measured caller (`stream_point.L`, the verifier's bracketed re-flash; 413 of 560 tests are verifier calls) | STAB1 §1; this amendment's motive |
| 1d | Checker must-fix 5: §5 "only if" → "if" (a sufficient condition) | STAB1 §5 |
| 1e | Codex item 1: tm* and tpd share a sign at s = 1 or after minimising the scale, not at any s; thresholds kept distinct | STAB1 §2 |
| 1f | Codex item 1: §6.4's "only the largest branch lacked a start" is not Theorem 1's: qualified as premise (L), with its support | STAB1 §6.4; Alternatives rejected |
| 2a | The skip rule: S, "skip job 2 once a witness is retained" (checker must-fix 3 is moot: no trivial-end trigger remains) | 64-l item 3; STAB1 §6.1 (3) |
| 2b | S's cost on F5's case (`stab1_f5_count.py` at f7952f53): **+1 490 on 14 634 (+10.2 %)**, 344 skips; +447 against the draft S0's +1 043, −2 395 against no skip's +3 885; no reported witness moved, 14 tests where `minima` would gain job 2's end | STAB1 §6.5; migration impact; A12 (band 15 %) |
| 2c | Codex's synthetic binary registered as SB-300 (Tc 343.235 K, Pc 1 256 981 Pa, ω 0, k_ij 0.775, 300 K, 1e6 Pa, z (0.89621, 0.10379), reference root 2; job 2 ends x1 0.877047302543, tm* −1.92270650e-4), exit assertion **STAB1.A16** | `inputs.states.SB-300`; STAB1 §8; A3, A5, A16 |
| 2d | The draft rule S0, and S0 without trivial triggers (S0x, +3 066, +21.0 %), rejected for now, with the proof that would admit either (STAB1-Q7) | Alternatives rejected; STAB1 §6.4 |
| 2e | The verifier runs exp(d) without a skip | STAB1-F2; STAB1 §10 |
| 3a | A refused job cannot make `local` pass vacuously: usable coverage per candidate; all-refused is `unsupported` (`trial_search_refused`, `inconclusive`), never a pass; FL1's `unassessed` kept distinct from `witness` (checker item 6, codex item 4; STAB1-Q4's default changed) | 64-m; STAB1 §7; **STAB1.A17**; A13 (c) |
| 3b | The witness record separate from terminal convergence; a non-stationary witness supplies no D5 seed or indicator (a `stationary` end does; every witness seeds the flash's slot) | 64-l, 64-n; STAB1 §6.3 |
| 3c | Priority among `refused`, `nonfinite`, `trivial`, `superseded`, `stationary`, `capped` (`unconverged` split into the last and `nonfinite`); rescoring and triviality on the reporting root; merging only by model, root policy and W | 64-l; STAB1 §6.1 (4), §6.2; **STAB1.A18** |
| 4 | §10, codex item 4 in full: FL1 A5 reads `pass` and coverage, rejects all-refused; N_TP re-measured; FL1.A16 judges each EU path against `[stab1: ph]`, new FL1.A17; VS1 a no-skip superset with the binding mutation (VERIFY-1), E-VS1-6.5 (WH-340 fails) and new E-VS1-6.6 | STAB1 §10; STAB1-F1, STAB1-F2 |

Not applied: nothing of the brief. New measurement scripts: `stab1_panel_probe.py` and the counters added to
`stab1_f5_count.py`. Open for the user: STAB1-Q4 (now defaulting to "not a pass"), Q5, Q6, and the new Q7 (admit S0 or
S0x) and Q8 (A12's band), with defaults in STAB1 §12.

## Amendment 6 (Accepted 2026-12-19, LINE07-W3-A2): the near band at C > 1 contains 0

**Status: Accepted, 2026-12-19** (card `ofs-line07-w3-accept` A; proposed 2026-12-17, design lane, `specifier`; DECISION
W3-A2-1 in `docs/W3_DECISIONS.md`; finding W3-MM-F1). Takes effect with the merge of wp/W3 (A6-Q2 closed at its default:
the W3 amendment card). Amends, once accepted: Q5.R3 as adopted by this ADR (its near band at C > 1) and
Amendment 5's STAB1.A2 (its last clause). Nothing else in Amendment 5, the STAB1 derivation or
`stab1_reference.json` changes.

### Decisions

1. **Q5.R3's near band at C > 1** (adopts W3 rulings §4, W3-R1-5, as ADR text): `near_threshold` at C > 1 is set iff
   tm_min is defined and |tm_min| ≤ 1e-7 (10 τ_tm). The band contains 0. Q5.R3's "|tm*_min| ∈ [1e-9, 1e-7]" is
   withdrawn at C > 1. C = 1 keeps |tm| ≤ τ_tm on a method without a phase-model face (`phase.stability`); on a face the
   one-component report is `tangent_plane`'s and is flagged at |tm_min| ≤ 1e-7, as at C > 1 (W3 rulings §19.5, W3-F1-F1). τ_tm, the witness rule (tm* < −τ_tm) and the
   result words do not change. `phase/stability.py` on wp/W3 implements this (`near = tm_min is not None and
   abs(tm_min) <= NEAR_BAND[1]`). `NEAR_BAND[0]` decides nothing.
2. **STAB1.A2 as amended** (the full bullet, replacing Amendment 5's):
   - **STAB1.A2** *Stable side and the vanishing state.* WH-338: `pass`, `local`, tm_min within 1e-10 of
     `….expected.v2.tm_min` (0.0137120896, the vapour), and not `near_threshold` (tm_min above 1e-7); v1 forced:
     tm_min of `….expected.v1` (0.5274583469). At z of WH-340 and T = `bubble.T_double`: `pass`; job 2 runs and sets
     tm_min, |tm_min| ≤ 1e-12 (the reference −1.34e-16; the floor about 3e-15); `near_threshold` (the phase boundary
     lies inside the C > 1 band |tm_min| ≤ 1e-7, Amendment 6).
3. **The C = 1 witness rule** (W3 rulings §19, F1-a, F1-b; card `ofs-line07-w3-accept` A, 2026-12-19): "At C = 1 the
   verifier's scalar test takes Q5.R3's witness rule, as the solver's one-component test on a phase-model face does: a
   witness iff tm* < −τ_tm. An evaluated `stability` pass with tm_min < 0 carries `near_threshold` (W3 rulings §19,
   F1-a, F1-b)."
4. **The witness's slot** (W3 rulings §13.1 (c), (d); card `ofs-line07-w3-accept` A, 2026-12-19): a witness's slot is born
   holding its root's declared density branch at W; the 64-c sentence "(same model and root, W within τ_comp)" reads "(same
   model and its root's declared branch at W, W within τ_comp)".
5. **The βP point** (W3 rulings §17.5, S1-d; card `ofs-line07-w3-accept` A, item 1d, 2026-12-19): adopts as ADR text
   W3 rulings §17.2 (S1-a) items 1 to 3 and 7 (β's phase on a `single` face at C_active > 1; the incipient sign),
   §17.3 (S1-b), the table of §17.4 (S1-c) item 2, and §17.7's two rows, which extend Amendment 1 D7's phase_check
   spec row.

### Why

- **What the flag means here.** It marks a stability answer that an input change too small for the run to resolve
  would reverse. The phase boundary is tm_min = 0; τ_tm only keeps round-off from producing a witness. A band with a
  lower edge turns the flag off as the state approaches the boundary. Along WH-340's z, tm_min is about linear in T near
  T_b (+0.013712089641861769 at 338 K, −0.014464108540475973 at 339 K, measured at bcfc91c0; slope about −0.028 per K,
  an estimate), so [1e-9, 1e-7] flags roughly 3.5e-8 K ≤ |T − T_b| ≤ 3.5e-6 K and leaves the boundary itself
  unflagged. A flag that is off on the boundary and on beside it serves no reading of "near".
- **ADR 0007 D2.4.** Its ratio band is written for a quantity against a non-zero threshold. Q5.R3 applied it to |tm|,
  which already was not D2.4's literal threshold (−τ_tm). It took D2.4's scale, not its logic. The result word `pass` is
  indeed robust at tm_min = −1e-15, but the phase layer's flag also carries the phase set's ambiguity (W3 rulings §14.2,
  §14.3: the phase report and the verifier's `near_threshold` limitation). That ambiguity is largest at 0.
- **Consistency.** C = 1 already flags |tm| ≤ τ_tm. STAB1's own §11 lists the bubble state as sitting in the τ_tm band
  (not established). Amendment 5's clause gives no argument of its own: it states what the code band at its base gave.
  Over-flagging is the safe direction, because the flag adds a limitation and never removes one.
- **Rejected.** (a) Keep the lower edge at C > 1: this reopens W3-R1-5, PB-C prop loses its flag (tm_min
  4.5166315132405543e-11, R5.A4), and the non-monotonicity above remains. (b) A special case for boundary states: a rule
  keyed on a state is not a rule. (c) Drop A2's flag clause: the vanishing state would then carry no assertion on the
  flag that exists for it.

### Exit test (E-F5-12, STAB1.A2): the assertions it implies

- At the bubble state, `found.near_threshold` is True. Measured at bcfc91c0: tm_min −1.1102230246251565e-15, flag True.
- At WH-338 (v2), `report.near_threshold` is False and tm_min > 1e-7. Measured: 0.013712089641861769, flag False.
- **Margins.** The band edge 1e-7 sits 5 decades above A2's own bound 1e-12 and about 8 decades above the measured
  value. WH-338's tm_min sits 5.1 decades above the edge. A platform effect (floor about 3e-15) cannot flip either flag.
- **What the pair catches.** A lower edge put back fails the bubble clause. A dropped flag fails the bubble clause. A
  flag stuck on, or a band with no upper edge, fails the WH-338 clause.

### Affected requirements and migration impact

- **Code:** none; wp/W3 already implements decision 1. **Test:** two lines in `tests/f5/test_stab1_coverage.py`
  (DECISION W3-A2-1).
- **Nothing pinned moves.** No reference value, generator claim, pin, digest or registered run moves.
  `stab1_reference.py --check` keeps 111 claims; its bubble claim is |tm*| < 1e-12, unchanged. F0 passed on the merged
  tree cf0cdd6e with decision 1 in force (W3-MM2: M1 50/50 to M9 42/42), so U-1 (a released flag flip) does not arise.
- **Order:** `main` keeps the lower edge and Amendment 5's clause until wp/W3 merges. This amendment takes effect with
  that merge.
- **Not changed:** `tests/f5/test_stability_cgt1.py:231` and `:359` test |tm_min| against [1e-9, 1e-7] without reading
  the flag. Both stay true; `:232` asserts the flag itself at the MG feeds. E-F5-3's parenthetical (A6-Q1).

### Open questions (each with a default)

| id | question | kind | default | what settles it |
| --- | --- | --- | --- | --- |
| A6-Q1 | E-F5-3 says "every registered feed outside [1e-9, 1e-7]". Under decision 1, "not flagged" means \|tm_min\| > 1e-7. Should it read that? | needs a fact | Leave the text unchanged. It stays literally true, and `test_x08_a8_feeds` asserts the flag off at the MG feeds. | tm_min of each registered Q5.A1–A10 feed at C > 1 on wp/W3. If all exceed 1e-7, rewrite the parenthetical. If any lies below 1e-9, that is a U-1 flip and goes to the user. |
| A6-Q2 | Which card carries this amendment? | the user's preference | The W3 amendment card (U-2 (a)), action "accept ADR 0064 Amendment 6 (the C > 1 near band contains 0; STAB1.A2's vanishing state is near_threshold)". wp/W3 does not merge before it. | the user |

### What this amendment does not establish

- That any stability verdict near tm_min = 0 is reproducible across platforms. It changes only when the flag is set.
- Anything about C = 1's band, or a unified upper edge for C = 1 and C > 1 (W3 rulings Q-3 stays open).
- That registered runs beyond the tests carry no new flag. F0's result is the evidence for that, not this text.

## Amendment 7 (Accepted 2026-12-17, LINE07-X09-FL1): the saturation route at C_active = 1

**Status: Accepted, 2026-12-17** (the user, Decision Desk `ofs-line07-x09-fl1`, choice A, signed 2026-12-17T07:33:40Z;
proposed 2026-12-17). Design lane (`specifier`), brief `docs/briefs/LINE07-X09-FL1.md`, on `wp/X09` at
706d2315; ruling DECISION X09-FL1-1 (`docs/X09_DECISIONS.md`). Registration of the route: `docs/derivations/
X09-registration.md` §4 (X09.A1 to A11, A17). Amended assertion text: `docs/derivations/FL1-ph-flash-set-change.md` §8.
Measurements: `docs/derivations/scripts/x09_fl1_probe.py` (exits non-zero when a claim fails). Motive: X09-WO2 built
§4's route, and E-F5-11's FL1.A9, A10 and A13 (Amendment 4, Accepted) assert the early union for exactly that class
(X09-WO2-7). D1's "non-TP specs: a bracketed search" has no exception for it. The X09 registration stated that it
amends no ADR, and that statement fails at D1 and at E-F5-11. Both are Accepted text, so they change by amendment.

### Decisions

- **64-o** (D1, *Unrestricted flash, non-TP specs*, appended). "A PH, PS, PBETA or TBETA flash without a given opening,
  whose feed has exactly one component with a positive amount (C_active = 1, every other amount exactly 0.0), on a
  face with `fluid_model == "single"` whose only phase model is the unconfined `FLUID`, holding that component and
  stating `critical_constants`, is answered by the saturation route of the X09 registration §4, not by the bracketed
  search: T_sat(P) (P_sat(T) for TBETA) by safeguarded Newton on ln φ^L − ln φ^V between the smallest and largest
  roots, then the lever rule in h or s, or a one-phase solve in T outside the dome. Where no three-root interval
  exists the request is refused `saturation_absent(<component>, P|T)`. The closure (stability report, slots, labels)
  is the core's. The record is `pure_saturation(<point>, <saturation steps | none>, <one-phase steps>)`. On a `single`
  face PBETA and TBETA name β's phase by character, `vapour_like` or `liquid_like` (DECISION X09-WO2-1); `phase=
  "FLUID"` keeps its old path. Every other flash keeps the core's path, 64-i included: C_active = 1 on a `split` face,
  on a face without `critical_constants` or with more than one phase model, and any flash with a given opening."
- **64-p** (the switch). `multiphase._PURE_SATURATION` is a private module switch for tests, as EU off is. False
  restores the core's path bit for bit for the class of 64-o (measured: FL1's pure-W results, EU on and off, are
  bitwise 00ee594c's; FL1 §8). It is not a policy, schema field or public option.
- **64-q** (E-F5-11, FL1.A9, A10 and A13 amended). Each pure-W assertion is split in two:
  - (a) the early union with the route off: the accepted text unchanged, including A13's N_TP = 4 at k = 2;
  - (b) production at the defaults: the same values against `fl1_reference.json`, the route's record and no
    `early union` or `set change at` record, within (γ) of (a) with every discrete field equal; for A13 (b), at most
    20 face evaluations (X09 §4's budget).

  The text is FL1 §8. The drum and hexane-side parts of A10 and A13 are unchanged. On acceptance a pointer line
  ("amended by Amendment 7, 64-q; FL1 §8") is added under FL1.A9, A10 and A13 in Amendment 4's E-F5-11. Their text
  above is kept.

### Alternatives rejected

- *Keep the early union as the production path at C_active = 1* (withdraw §4 for PH and PS). It answers correctly: on
  FL1's pure-W states it is within 4.6e-16 relative in T and 6.7e-16 in β_V of the route. But it costs 246 to 1 297
  face evaluations there against the route's 16, and 60 to 1 632 against 13 to 17 at X09's NH3 states. The user's
  speed requirement (2026-12-13) and X09.A10's budget of 20 decide against it. This is option B on the card.
- *Restrict 64-o to faces FL1 does not register* (rejected by the engineer, X09-WO2-7). X08's W face and M01's NH3
  face are the same kind of face, so the line would run by record set, and production behaviour would then depend on
  which registration names a component.
- *Rewrite FL1's pure-W assertions to assert the route only.* G2's one-root key ("a one-root vapour end has the
  liquid's key", 64-i; FL1 §2.7) would lose its only registered state, and it is still live code for C_active = 1
  outside 64-o's class.
- *Drop only the record clause and keep (γ) at the defaults.* At the defaults the EU switch does not reach these
  states (measured: bitwise equal), so "within (γ) of EU off" would compare the route with itself. That relaxes a
  check.
- *Reach the core's path through a face that hides `critical_constants`.* It works without a private switch, but it
  ties FL1's tests to 64-o's "when" (Edmister's seed), which may change. The switch is the established pattern
  (`_EARLY_UNION`, `_union_solve`, `_union_test`).

### Affected requirements and migration impact

- ADR 0064 D1 (64-o) and E-F5-11 (64-q). R-1093 (X09 §4) rests on this amendment. Its stated premise, "about 43
  halvings per in-dome state", predates Amendment 4. With the early union the core's cost is 4 TP flashes, and the
  route is kept for its face-evaluation count (R-1121).
- No frozen interface or schema changes, and no certificate field. Two catalogue codes are added by X09-WO2:
  `saturation_absent` (refusal) and `pure_saturation` (notice).
- ADR 0080: D2.9 holds by construction, since the verifier and the solver run the same `phase/multiphase.py`. Discrete
  results are equal at every measured state (D2.8). Floats move within (γ) where the route replaces the bracket. The
  moved pins are X09-WO2-6's registered re-pins (a) to (d) under the pre-1.0 policy, and F0 is unchanged there.
- `wp/X09` merges only after this amendment is Accepted on a signed card (LINE07 rules, Proposed ADRs).

### Exit evidence

E-F5-11 as amended: FL1.A9 (a) and (b), A10 and A13 (a) and (b) pass in `tests/f5/test_fl1_early_union.py`, every
other FL1 assertion unchanged. X09.A1 to A11 and A17 pass in `tests/x09/test_x09_pure.py`. `x09_fl1_probe.py` prints
`claims OK`, and its route-off digest equals the one it prints on a 00ee594c tree. Two mutations are each caught,
reported in `docs/X09_DECISIONS.md` and not committed: the route forced off in the (b) calls fails each (b), and the
route left on in the (a) calls fails each (a) at its record line.

## Amendment 8 (Accepted 2026-12-17, LINE07-PRISMA): the adsorbed phase model

*Numbered after Amendment 6 (wp/W3) and Amendment 7 (wp/X09).*

**Status: Accepted, 2026-12-17** (the user, Decision Desk `ofs-line07-prisma-adr`, choice A (PrISMa's 0.7 scope A), signed 2026-12-17T07:32:37Z; proposed 2026-12-17). Design lane (`specifier`), registration `docs/derivations/PrISMa-registration.md` section 9 (this text), section 11 (work orders); register R-1111 to R-1116.

*Decision.* D1 gains: "An active adsorbed slot `SOLID(model=<id>)` takes TP and PH; PS, TV, PBETA and TBETA stay
refused `construct_unavailable`. Its phase model gives ln f for every component of its support: for an adsorbate the
fugacity of the gas in equilibrium with its loadings; for the confined sorbent ln f_s = v̂_s (P − P°)/(RT) − M_s ψ,
ψ the reduced spreading pressure, so that Σ n ln f is the slot's Gibbs energy over RT and Gibbs-Duhem holds over the
whole support. Outside the isotherm's domain the root is absent." D2 is unchanged (Q8.R7: no trial). *Alternatives
rejected:* the sorbent's ln f constant (breaks Gibbs-Duhem, so the TP Gibbs descent minimises the wrong function);
extended Langmuir at unequal capacities (no Gibbs energy); refusing PH (no heater or flash energy balance with a
sorbent, which every TSA step needs). *Affected requirements:* Q8.R7, Q8.A7 (now also on the production model).
*Migration:* the `construct_unavailable` refusal for PH with an adsorbed slot is lifted (`multiphase.py:957, :1424`;
`tests/f5/test_adsorbed.py`'s refusal parametrisation loses PH); no released number, hash or replay moves (no released
case carries a sorbent); F0 unchanged. *Acceptance evidence:* exit test E-F5-13 = PRISMA.A1-A15, A18, A20 on
`wp/PRISMA`, CI green, F0.

## Amendment 9 (Accepted 2026-12-20, LINE07-F6GAP): the βP point on a delegating pure-fluid method

**Status: Accepted, 2026-12-20** (the user, Decision Desk `ofs-line07-f6gap-am`, choice A (the two methods provide
`flash:PBETA`), signed 2026-12-20T13:42:35Z). Design lane (`specifier`), rulings `docs/derivations/F6GAP-rulings.md`
section 2 (semantics, rows, edges, refusals, certificate; this text is its section 2.6), assertions F6GAP.G1.1 to
G1.12 (section 2.7); register R-1126. Built by the second capability-contract trial (card `ofs-line07-cap-pilot-2`
A), after CH07's MM work order merges.

*Decision.* Amendment 6 item 5's table (W3
rulings §17.4 item 2) gains, above its last row, the row "a method that is not a `NativeProvider`, lists one component
and answers `Tsat` | β* ∈ {0, 1}: served | 0 < β* < 1: served", with the semantics, rows, edge rules E1 and E2, the
refusals and the certificate rows of `docs/derivations/F6GAP-rulings.md` §2.1 to §2.4; its last row reads "`beta_phase`
None and not that route, or the provider neither a `NativeProvider` nor that route". Amendment 6 item 5's adopted
§17.7 rows gain §2.4 items 2 and 3 for that route. Errata in the same commit as the matrix move: ADR 0062 D2's "Today
`flash:PBETA` is provided by `cubic.pr-v1`" names the methods that then provide it; ADR 0065's errata line "0.7.0
counts 54 / 5 / 19 / 52 / 26 of 156" reads the counts the move measures. *Alternatives rejected:* the edge as bulk plus
incipient (amends ADR 0065 D6 and Q5.R7 for an inactive family's column; §17.4's measured 13.5 % and 53.6 % column
errors are exactly what it would have to avoid); T-specified condensers in the equivalence map (reads the legacy
run's solution, forbidden by Amendment 10 (1)); deferring (TH-C1, TH-C2 stay refused, the canonical Rankine
specification stays unserved on the two methods `thermal.heater` serves it on). *Affected:* E-F6-5, -6 (TH-C1, TH-C2),
X10G's 0.7.0 counts, W3S1.A10's third clause, W3S3.A4. *Migration:* no released number; the moved pins of §2.7 G1.12.

*Card choice A, in its words:* "on a delegating property method with one component that answers Tsat
(composed.iapws95-v1, composed.coolprop-heos-v1), a beta/P state point is the saturated pair at T = Tsat(P) for every
beta in [0, 1], the empty phase kept at amount zero so that the edges beta = 0 and 1 are served with exact derivatives
and certified by a saturation row; mixtures stay refused. Those two methods then provide flash:PBETA, and the
component separator's two coverage rows on them move from limitation to built when their cases verify (0.7.0 counts
56 / 5 / 17 / 52 / 26 of 156), with ADR 0062 D2's and ADR 0065's count sentences corrected in the same commit."

## Amendment 10 (Accepted 2026-12-22, LINE07-F5-REVIEW): F5's close at 0.7

**Accepted, 2026-12-22** (the user, Decision Desk `ofs-line07-f5-adr-am10`, choice A, signed 2026-12-22T13:46:50Z).
Source: `docs/reviews/F5-review.md` (rulings 1, 3, 4, 7; must-fixes M-1 to M-3).

- **10-1 (E-F5-2, Risk 1).** E-F5-2 is not met and stays recorded so: 75 of 82 two-candidate points agree. The seven
  others are all the corpus's restarts after `phase_disappeared`, where the opening follows from the cause (T03 §4.6;
  under v3, `vanishing_slot`) and not from the provider's TP flash. D3's dispatch stays: v1-path runs keep the T05b
  controller. Decision equivalence of the generalised controller at disappearance restarts is not claimed.
- **10-2 (E-F5-3, E-F5-5).** Not met in 0.7 and moved to 0.8: Q5.A10 (a)'s attempt-level record (F5-W2a4-1); Q8.A7's
  kinetic heater (F5-W2d2-F2); Q8.A5's salt disappearance (F5-W2d-F1). The 0.7 release notes name them.
- **10-3 (D6).** The unconfined model is the fluid model that holds every component some fluid model of the method
  holds (a sorbent does not count). `confined_exclusive` may name only a component that has a one-component confined
  fluid model. Solver and verifier test every one-component confined model, declared or not. A feed or converged set
  D6 leaves without an admissible slot is refused `construct_unavailable`. Before a registered method declares it, X21
  decides (i) whether the exclusion covers `liquid_like` roots only: as written it also bars vapour led by the
  component and passes its liquid above the boiling point; (ii) a trial start at the exclusion's edge.

*Migration:* none; no registered method declares `confined_exclusive` and no released number moves. *Evidence:*
`evidence/F5/` manifest at the fixed head.

## Amendment 11 (Accepted, 2026-12-23, LINE07-F6-SATB): a unit inlet on a phase boundary

*Numbered after Amendment 10 (LINE07-F5-REVIEW).*

**Status: Accepted, 2026-12-23** (the user, Decision Desk `ofs-line07-f6-adr`, choice A, signed
2026-12-23T08:32:32Z; text as written at 7e60dd712; proposed
2026-12-22). Register R-1131. Design lane (`specifier`), ruling `docs/derivations/F6-SAT-rulings.md` (ruling 1,
sections 1 to 7; finding F6-SAT-F2, section 9, ruled by the orchestrator as proposed there). Built on `wp/F6-INT`.

**D1 at one component.** The removal rule (a slot below τ_β n_tot is dropped) holds at C = 1 on a method without a
phase-model face, in discovery and at a fixed set, at PH and PS points; the βP point keeps its pair (Amendment 9). The
solver's scalar test there takes a witness iff tm* < −τ_tm, as the verifier's does (Amendment 6, decision 3).

**D3, the cycle rule of `F5-phase-contract-v3`.** ADR 0005 D4's `no_repeated_signature` is replaced under v3 by
`no_repeated_signature_without_progress`: a restart into a signature this solve has attempted, differing from the frozen
one in `phase_set` entries only, opens iff the scaled residual norm at its opening is at most 0.1 times the norm at that
signature's last opening; otherwise the solve ends `ACTIVE_SET_CYCLING`. The attempt budget, the opening checks, the
controllers' exhaustion and every closure test are unchanged. Contracts v1 and v2 keep `no_repeated_signature`.

**Policy.** `SolvePolicy.cycle_rule` and `schemas/solve-policy.schema.json` gain that second value (`const` becomes
`enum`); `F6-compiled-v1` carries it. The default is unchanged, so every other policy keeps its bytes. A v3 run under a
policy with `no_repeated_signature` keeps the old rule.

**D7, the sign of a machine's work (F6-SAT-F2).** `bounds_and_domain.<unit>.work` is judged at the tolerance of the unit's
own work row (`residual.<unit>.mch_work`, 1e-6 W under `F6-compiled-v1`) instead of 0, because a sign below the accuracy
of W carries no information; an excess inside it is flagged `near_threshold`. Measured: of the registered machine cases
only `std.pump` on `composed.wilson-ig-v2` has W = 0 by the method (its liquid enthalpy does not depend on P); the
smallest non-zero work is 1.2334 W (`std.pump` on `composed.iapws95-v1`), so the tolerance is 8.1e-7 of it.

*Alternatives rejected* (the ruling's section 2): the removal rule without the cycle rule (all four TH-R1 legs cycle) and
the reverse (one still fails); accepting a signature whose violation is below the certificate's tolerance; inheriting the
outlet's phase set; a stated limit (no drum whose liquid is pumped would run in 0.7); a tolerance on `P.inlet` (the
verifier would forgive a set the solver got wrong). *Affected:* E-F6-6, L07-6, ADR 0005 D4 under v3,
`docs/interfaces-frozen.md` section 2.2 (`solve-policy`). *Migration:* no released policy carries the new value and no
released digest moves (v0.6.0 has neither `F6-compiled-v1` nor contract v3); `policy_sha256(F6-compiled-v1)` moves.
*Acceptance evidence:* SAT.A1 to A11 (`tests/f6/test_saturated_inlet.py`, `tests/f5/test_recurrence.py`).

## Amendment 12 (Accepted, 2026-12-24, LINE08-X13): the conserved-basis slot is filled

**Status: Accepted, 2026-12-24** (the user, card `ofs-08-x13-adr-0082` A, no note, signed 2026-12-24T19:42:44Z; ADR 0082, which has the full text, the rejected alternatives and the
exit tests). It changes no result of an existing unit.

- **D8** (ADR 0082 D2). `FlashBasis` gains `reacting`; `None` is the service as before, bit for bit. With it set, `flash` and the opened-point route take TP and PH only and answer
  by `docs/derivations/X13-spec.md` 2.2 to 2.6. This replaces "refuses R != ∅ until X13".
- **D1** (ADR 0082 D2). For such a point the slot limits are E at TP and E + 1 otherwise, E the rank of the conserved basis over the species that can be present. They limit the
  result, not the search. Signature, phase ids, screens and closure are unchanged.

## Amendment 13: the screen of a held solve (2026-12-27)

**Status: Accepted, 2026-12-27**, by the user (Decision Desk card `ofs-08-resumed-run`, option A, signed 2026-12-27T20:40:43Z, verified; the text as at 5fe153ae6). Design lane (`specifier`, LINE08-D08-TX-R9; the card's text: `docs/briefs/TX-R9-card.md`). Derivation, measurements, rejected alternatives: `docs/design/TX-design.md`, 15.1. Register R-1428.

**D3, D5 (ADR 0005 D3, "a flagged trial asks the kernel for its regime").** In the held solve at an event of a run in time, and only there: once a line search has a refused trial whose signature is adjacent to the frozen one, a later trial of it with an indicator below -tau_tm (1e-8, the limit of the closure's test) is refused, reported in that signature, without asking the kernel. A trial with an indicator between -tau_tm and 0 asks each time.
An indicator below -tau_tm is a witness against the frozen set by the closure's test, so the refusals, the restart and the closure are those of D3, but where the kernel's flash answers the frozen set all the same: its search misses W; the new phase would hold less than tau_beta = 1e-12 of the matter (ADR 0064 D1, `within_tau_beta`), which needs a dissolved trace with K above about 1e4, or a heavy trace in a vapour with K below about 1e-4; its answer is a set of the same name at another T; or it is a delegating method, whose answer does not rest on tau. There a trial is refused that D3 accepts, so the digits after it can move and a solve can end otherwise. No state is accepted that the closure refuses. A steady solve asks as before.

*Migration.* None; no stored number, policy value or pin moves. *Acceptance:* the tests of TX-WO10 (`TX-design.md`, section 9): bit-equal runs with the rule and without it on the registered cases, and a stub kernel that answers the frozen set at -3e-8.
