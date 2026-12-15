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
  > this when the test returns that witness again (same model and root, W within τ_comp) on the set from which its slot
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
6. For the reader, not changes: X08-DA-1 (admission reads the unit's D16 `coverage.feed` block as its liquid need)
   and X08-DA-2 (the code `liquid_components_excluded` is catalogued in refusals.yaml).
7. E-F6-4 is now met in full (case half 50/50), not a limitation.

Item 7 supersedes the review's last line ("E-F6-4's case half not met"). Reviewed text: `docs/reviews/X08-review.md` lines 274-320.


## Amendment 4 (proposed, 2026-12-15, LINE07-FL1): the early union at an invariant set change

**Status: proposed.** The ADR stays Accepted as amended through Amendment 3. This amendment takes effect only when it
is accepted on a signed Decision Desk card. Derivation: `docs/derivations/FL1-ph-flash-set-change.md` (cited as
FL1 §n). References: `docs/derivations/scripts/fl1_reference.json`, from `fl1_reference.py` (`--check`; 41 claims).
If accepted, it supersedes the PERF-P2 design note §5.2 (P2-a2) and its work order P2-4. The PERF design lane
re-points that note under ADR 0080 A10. Measured motive: 44 cold TP flashes per drum PH flash, of which the last 38
narrow a bracket whose answer is already fixed (FL1 §1, §2.5, §2.7).

### Decisions

- **64-i** (D1, *Unrestricted flash, non-TP specs*, appended). "In PH and PS without a given opening, at each bracket
  [lo, hi], after the in-set attempt (unchanged, in the same order), the early union is attempted when its gate
  holds. Let S be the number of components with z_i > 0. The gate is:
  - (G1) both ends hold exactly S slots;
  - (G2) matching hi's slots one to one to lo's (same model and root, closest pairs first by max|Δx|, ties by lower
    lo index, then lower hi index) leaves one slot unmatched on each side. The union U is lo's slots plus hi's
    unmatched slot, labelled `_next(U, model)`;
  - (G3) no two slots of U share model and root within τ_comp;
  - (G4) the lever of U at t0 = (lo + hi)/2 (`_lever`'s rows and scale, solved without the clamp) has full numerical
    rank under `lstsq`'s default cutoff, and every amount is > τ_β n. A property evaluation that fails (`root_absent`)
    fails the gate.

  The attempt solves U with the spec from the gate's amounts at t0. It is accepted if and only if:
  - (A1) the solve returns;
  - (A2) no slot was removed;
  - (A3) lo ≤ T ≤ hi;
  - (A4) no two solved slots share model and root within τ_comp (and, under FLUID, within τ_comp in ln v̂);
  - (A5) the stability test at the solved (T, P) returns no witness.

  An accepted union is the point's result, with the record `early union at [lo, hi] K: union of N slots`. A rejected
  attempt is recorded as `early union at [lo, hi] K not accepted: <code>`, where `<code>` is `no_convergence` (A1),
  `vanished` (A2), `outside_bracket` (A3), `collapsed` (A4) or `witness` (A5). Every code except `no_convergence`
  settles the key pair (κ(lo), κ(hi)), κ being the sorted multiset of (model, root), and the pair is not attempted
  again in this flash. A gate failure is neither an attempt nor a record. Bisection continues unchanged, and the end
  path (collapse to 1e-12, today's strict union, `_lever`, the τ_β closure) is unchanged."
- **64-j** (D1, the acceptance reading). "An early union is accepted on FL1 §2.4's premises alone: a converged fixed-set
  solution with positive amounts whose one tangent-plane test passes is the PH (PS) solution. Its stability claim
  (`local` or `global`) is the test's, as at every closure. The bracket width, the matching and the gate decide cost,
  never correctness. No width threshold is used."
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
  - *PERF counters* are re-pinned with cause (D3.5).

### Exit test E-F5-11 (assertions FL1.A0 to A15)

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
  smallest error worth catching is a permuted θ, which moves β by 0.12 or more.
- **(γ)** as ADR 0080 D4.2(d) defines it, for EU on against off.

**Assertions.**
- **FL1.A0** `fl1_reference.py --check` PASS (41 claims).
- **FL1.A1** *Inside the jump (PH).*
  - States: both feeds at θ = 1/4, 1/2 and 3/4, and the drum θ.
  - Result: 3 slots (two liquid roots, one vapour root), T within τ_T of `T3.T3`, and x within tolerance.
  - β within 1e-8 of `jump.<feed>.theta.<θ>.beta` (`drum_beta` for the drum θ).
  - The acceptance record is present and there is no `set change at` record; stability is stable, with no witness.
- **FL1.A2** *Same answer as the fallback.* Each A1 case with EU off is within (γ), and every discrete field is equal:
  slot count, models, roots, labels after the closure, stability result, claim level.
- **FL1.A3** *Phase-rule invariance.* Over the eight A1 results, T and each phase's composition agree pairwise within
  (γ), while β_V differs by 0.12 or more between any two θ of one feed.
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
- **FL1.A9** *C = 1.* Pure W at θ = 1/4, 1/2 and 3/4: 2 slots, T within τ_T of `pure_W.T_sat`, β_V within 1e-8 of θ,
  the acceptance record, and within (γ) of EU off with every discrete field equal.
- **FL1.A10** *PS.* Drum θ = 1/2 and pure W θ = 1/2, with the target rule on s: the T, x and β of A1 and A9 (θ is
  convention-free), and the acceptance record.
- **FL1.A11** *Derivatives* (the implicit rows).
  - At drum θ = 1/2, dβ_p/dĥ is within 1e-6 relative of `dbeta_dh_per_J_per_mol`.
  - At the same state, |dT/dĥ| ≤ 1e-6 × the value at `drum_below`. The derivative vanishes there: FL1 OQ-2 measures
    its floor.
  - At `drum_below` and `drum_above`, dT/dĥ is within 1e-6 relative of `dT_dh_fd`. The derivative is nonzero there.
- **FL1.A12** *Unchanged paths.* E-F5-1 and E-F5-2 pass bitwise. A PH flash with a given opening carries no
  `early union` record and is bitwise equal with EU on and off.
- **FL1.A13** *Cost.*
  - On the X08 drum point, `_tp` calls per PH flash = 2 + k, where k is read from the accepted record's bracket width
    (800/2^k K).
  - Prediction: k = 4, bracket [300.0, 350.0] K, N_TP = 6 (`bisection_drum.first_gate`); pure W θ = 1/2:
    N_TP = 3 (`pure_W.first_gate`).
  - Pass if N_TP ≤ prediction + 4, which is 10 for the drum (codex's ablation point) and 7 for pure W. A result
    other than the prediction is reported with every attempt's code (FL1 OQ-1).
  - `solve_set` and `tangent_plane` counts are reported old against new.
- **FL1.A14** *End to end (ADR 0080 D5 S6).*
  - F5 cold, c1 and c2: CONVERGED and VERIFIED; `state_point.decanter#drum` value 0.0; every verifier (id, result)
    equal to the parent's.
  - Drum T and every outlet within (γ) of the parent, and within X08's registered tolerances of its reference.
  - Balances within τ_kind.
  - The acceptance record on each of the three drum `_bracketed` calls.
  - F5 cold N = 3 median and c2 one sample, reported against the parent.
- **FL1.A15** *Determinism.* A1 and A14 rerun in a fresh process are bitwise equal (ADR 0080 D2.1).

An implementation that cannot run an assertion reports it as `blocked` with the reason in the decisions file. A
missing assertion is never a pass.

### Work orders (branch `wp/FL1` from the current numerics head: wp/RR f7952f53, or `main` once RR merges)

| # | WO | Files | Acceptance | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **FL1-WO1** Early union | `phase/multiphase.py` (`_bracketed`, one private gate-and-union helper, the EU switch, docstring 64-k); `tests/f5/test_fl1_early_union.py` | FL1.A0 to A13 and A15 (flash level); FL1 OQ-1 trace, OQ-2 floor and OQ-3 answer in the decisions file; `tests/f5`, `tests/f6`, `tests/x08`, `tests/test_t03_phase*` green except the working pins that move, which are listed and not re-pinned | moves floats where a union is accepted | Opus |
| 2 | **FL1-WO2** The registered move | X08 working pins and PERF counts re-pinned with cause; F0 `--diff` (or the D4.7 report); the ADR 0080 D5 S5 and S6 report; manifest | FL1.A14; D4 verdict RE-PIN, or INVESTIGATE routed to D4.6; the surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`; F0 on the branch | registered move (ADR 0080 D4, D5) | Opus; Sonnet for the manifest |

One `reviewer` pass covers both before the merge. The merge waits for this amendment's card.

### Findings for the orchestrator (no other document is edited here)

- **FL1-F1.** `docs/derivations/F5-perf-hypotheses.md` gives the drum's box as (150, 1500) K and the count formula with
  1350 K. The box is (200, 1000) K (`_temperature_box`), and the measured width is 800/2^42 bitwise (FL1 §1).
- **FL1-F2.** The bisection closes on the τ_tm band edge, T₃ − 2.3511e-7 K, not on T₃ (FL1 §2.5).
- **FL1-F3.** PERF-P2 §5.2, P2-4 and ADR 0080 D5's S5 row should cite this amendment.
