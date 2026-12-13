# X08 review and ruling round (reviewer, X08-R), 2026-12-10

Design lane, `reviewer`. Branch `wp/X08` at 359cccf6, range `f7c7dc59..359cccf6` (342 first-parent commits). Brief
`docs/briefs/LINE07-X08-R.md`; rules `docs/LINE07_RULES.md`. Facts taken from the orchestrator battery `x08-close`
at 829d1741 (5765 passed, 7 xfailed strict, 0 failed; slice 8/8; F0 9/9; matrix 50 of 53 admitted VERIFIED) and not
re-run. Spot-runs of my own: `tests/f4/test_q9_route.py -k "q9_a4_origin or q9_a7_a_fitted"` (2 passed, 91.7 s);
a count of the G2 n-columns that the 1e-7 step tested and the 1e-5 step skips (0 of 20 states lose a column).

## Verdict in one paragraph

`std.decanter` is `std.flash` with the port set {vapor, light, heavy} and nothing else (a normalised diff of the two
modules differs only in ids, port tuple, routing and docstrings), so X08.A20's "rows verbatim" holds by construction
and the byte-unchanged pins (tests/f6/test_std_decanter.py:141-145) hold. The decanter case's checks (A22 to A25,
tests/x08/test_decanter.py) test what they claim: class-S amounts, traces in ln, ĥ within τ_E/ṁ, drum and outlet T
within 1e-8, Q bitwise, three mutations that fail. `_rachford_rice` (phase/multiphase.py:368-463) is round 4
section 3, step by step; `within_tau_beta` (multiphase.py:1068-1127, 1176-1190; stability.py:432-443) is round 3
section 2's rule (1)-(3) and its bracket form, with `tm_min` kept as 64-c/64-d say. The delegated face
(methods/delegated_face.py) places the delegate's floats unchanged; its derivative checks are sound, and the G2 step
change narrows no column. I found no relaxed tolerance, removed case or narrowed denominator that is not either
ruled or on a card. One ruled item was not built (F-1), and the certificate reports `pass` for a test it never runs.
That is a must-fix. X08-WO4-B is the other item scheduled before the merge (ruling 1).

## Findings

**F-1 (must fix).** `src/openflowsheet/verify/v2_certificate.py:890-951`: `phase_admissibility.<unit>.inlet`
passes by construction for a `single` method. The test is `held = inadmissible in labels`, and a `single` method's
labels are `FLUID`, `FLUID.2`, ..., so they never hold `LIQUID` or `VAPOR`. Batch ruling 12
(`docs/derivations/F6-X08-batch-rulings.md` §12) deferred DECISION F6-W5b3-5 until "the work order that first runs a
`single` method through a machine case", which "builds the exemption from that field [`description.fluid_model`],
with one case per branch". F5-WO2a was that order: `benchmarks/f6/coverage-matrix.json` has `cubic.pr-v1` x
`std.turbine`, `std.compressor` and `std.pump` VERIFIED. It did not build the exemption. Failure scenario: a
`cubic.pr-v1` turbine whose inlet FLUID is `liquid_like` is certified with the row `pass`, reason "". The sheet
(`F6-std-seed.md:201-203`) says "under `single` no character test", so a `pass` row is a placeholder success
(CLAUDE.md, Scientific conduct). *Fix (X08-WO5, Sonnet, before the merge):* when the method's `fluid_model` is
`single`, the row is `not_applicable`, with a reason naming sheet §4.8. Test one case per branch: `split` LIQUID at a
turbine inlet fails; `single` is `not_applicable`; `split` without the phase passes. Report the inlet character of the
three `cubic.pr-v1` machine cases, which is sheet open question F6S-Q4's fact. A VERIFIED status that changes is a
STOP. compiler_sha256 does not move (v2_certificate.py is not in COMPILER_MODULES), and no released byte moves.

**F-2 (should fix, before the merge, in X08-WO5).** `tests/f6/test_reactivation.py:374`: the reason of this strict
xfail says the test "does not hold as written". The scenario does not arise in this configuration: X08-R1 measured a
release at attempt 1's restart, CONVERGED in 3 attempts, count 0. The refusal it wants is proved on the probe mixer
(`test_reactivation_probes.py`, C2). A strict xfail marks an open gap, not a wrong test. *Fix:* assert the measured
path (released by the turbine's `t_seed` at the restart, 3 attempts, count 0) and cite the probe test for the
refusal; manifest limitations[11] then goes. This removes no check: the refusal assertion stays in the probe test.

**F-3 (should fix, X08-WO5).** `tests/f4/test_q9_route.py` (Q9.A4 and Q9.A7) still calls the imperative
`pytest.xfail(f"Q9.A4 {CLOSES}")` when the session returns the F5-WO1 refusal `TODAY`. Both tests now pass (spot-run).
A regression to `TODAY` would xfail silently: non-strict, and not counted among the 7. *Fix:* delete the two
`isinstance(..., Coded)` escapes and their `TODAY`/`CLOSES` constants.

**F-4 (should fix, not blocking).** `phase/multiphase.py:430-436`: the (C) pass has never executed. X08-WO2c2
acceptance c counted (C) 0 times in 62412 shadow calls, and F1 to F4 do not reach it. Round 4 OQ-R4-2 asks whether a
constructed test is owed: yes. (C) can only fire beside a truncated direction. At a held slot p (β_p = 0, g_p < 0),
the full Newton component is −(h⁻¹)_pp g_p > 0 whenever h is positive definite, so the hold cannot drop p. *Fix:* run
a bounded search over operands with a singular h (two bitwise-identical slots plus a third at β = 0, or π > S) with
the instrumented RR of `~/.cache/line07/x08-wo2c2-scratch/`. Commit the first call that takes (C) as a test: KKT
within 3(π+S)εr, at most 20 + 2Λ lstsq calls. If the search finds none, state in the docstring that (C) is not
reached and why.

**F-5 (note).** `multiphase.py:384-386`: the docstring says that converged means |g_p| ≤ τ r_p. The stop only
enforces |q| ≤ τ r (not (N)) and |ρ| ≤ τ r (not (Fl)), so it guarantees |g| = |ρ − q| ≤ 2τ r = 4(π+S)εr. X08-WO2c2
measured a maximum of 2.26 units of (π+S)εr, above τ's 2 units and below the gate's 3. The gate held with 0
exceptions in 62412 calls, but the gate's 3(π+S)εr is not implied by the algorithm. *Fix:* make the docstring (and
round 4 §1 ruling 1, on the next design touch) say "within 2τ r_p", or record the gate as empirical. No code change.

**F-6 (note).** `tests/x08/test_decanter.py:219-221` reads τ_E from the run's own certificate
(`energy_balance.decanter.tolerance`), and A22 and A23 scale with it. An inflated τ_E would loosen both unseen.
*Fix:* also assert τ_E equal to the X08-WO3 value (0.0351 W, the ADR 0007 D2.4 value at this case), or compute it
from the case data.

**F-7 (note).** `DelegatedFace.refusals` (F5-WO2b-1-2) and `MaterialModel._tracked` (F5-W4b-2) are mutable state on
objects that a run reuses (a face is cached per composition). This is sound single-threaded. It is a hazard if one
material model ever serves concurrent solves (the job runner). Name it in the module docstrings.

**F-8 (note).** The F5-WO2b-3a-4 pins are sha256 of `repr(flash(...))`, recorded on x86_64 only. If a macOS or
Windows leg of the merge CI differs, the remedy is the X07a `bitwise_baseline` row, not a tolerance.

**F-9 (note).** `methods/delegated_face.py` `_filled`: the +0.0 n-columns of h and ln φ at a zero amount are not the
function's derivative (∂ ln φ_i/∂n_c at n_c = 0 is finite and in general non-zero). Where the amount is an unknown
whose Newton update is forced to zero by the balances (every flow measured), a wrong column multiplies δ = 0 and
moves nothing. A start that seeds a present component at 0.0 would take one inexact Newton direction, a matter of
convergence and not of the result. Design note R4's "never an unknown" should read "never moved by a Newton step".

## Rulings

### 1. X08-WO4 Q0-Q3 (the brief can be amended into X08-WO4-B from these alone)

- **Q0, the carrier.** A native failure's public carrier is the phase contract's `ContractResult`
  (`phase/contract.py:311`) with its `AttemptRecord`s (:293), which the public route returns as
  `V2CompiledRun.result` (`run_v2_compiled`; `on_run` in `application/revision_run.py`). X08-WO4-B extends these, and
  its test reads them. The legacy carriers (`FailureBundle`, `RegionAttempt.observations`, the region partial
  checkpoint) are not touched. Bundle v2 gains no artifact in X08: a serialized native failure (a v2
  `failure-bundle.json` built from `ContractResult`) changes bundle v2's artifact set, which is ADR 0067's. It is a
  named 0.7 limitation. **Needs a decision** (scope, the user's): I would put it in 0.8.
- **Q1, observations.** Yes. `AttemptRecord.observations: Mapping[str, float]` (default empty, read-only) has
  `RegionAttempt.observations`' meaning: the numbers behind the attempt's cause. They are copied from
  `Decision.observations` and from values the contract already holds at that decision; the solver computes nothing
  new. Keys:
  - `iota:<point>:<label>`: D5's ι at the refused screen;
  - `tm_min:<point>`: the closure test's tm_min of the refused set;
  - `swapped_row:<row>`: as today;
  - `amount:<point>:<label>`: a vanishing slot's amount at the decision;
  - `residual_norm`: the core's last ‖r‖ on a numerical failure.

  Floats are kept as computed. The field is excluded from `render()` and from every hash, certificate, R0 projection
  and bundle.
- **Q2, the nearest valid result.** `ContractResult.nearest: NearestResult | None`, with fields `attempt`,
  `kind`, `x`, `signature` and `residual_norm`:
  - `kind = "converged_attempt"`: the last attempt whose core outcome was CONVERGED (its settled x, at the signature
    the closure rejected);
  - else `kind = "accepted_step"`: K03 §12.5's partial-checkpoint meaning, the core's last accepted iterate of the
    last attempt (if the core does not return one, it is `None`, logged);
  - else `None`, when the run was refused before any step.

  No admissibility claim goes beyond `kind`. `merge_best_iterate` is a region-merge notion and is not used. The field
  is excluded from every serialization, as Q1.
- **Q3, the ambiguous class.** Both reach the record. `AttemptRecord.notes: tuple[str, ...]` holds the rendered
  catalogued codes that the attempt's screen or closure met: `indicator_untracked(<point>, <label>)` (an ADR 0064
  code) and the new notice `root_absent(<point>, <label>, <root>)` (64-e below). The uncoded `FlashError` at
  `multiphase.py:222` takes the code as its message prefix. An absent root is not `root_switch`, which records a
  change between present roots (`_tp`).
- **Class map for Part A** (on the carrier alone):
  - wrong regime: cause `kernel_disagrees` or `inadmissible` on a `phase_set` coordinate;
  - zero flow: `kernel_disagrees` on a `zero_flow_form` coordinate, or terminal `zero_flow_conflict(<row>)`;
  - ambiguous: a note `indicator_untracked` or `root_absent`, with no phase-set cause;
  - numerical: a Newton failure outcome with no cause.

  Telling wrong regime from zero flow by the coordinate kind is accepted; no new cause word.
- **Amended brief.**
  - **Part A:** the committed step-0 table; one parametrized test over its producible cells and the four classes,
    reading `ContractResult`.
  - **Part B:** the three fields, the `root_absent` catalogue entry (notices, complete) and the conversion of every
    xfail. A strict xfail stays only for a cell the table marks not producible (MG root ambiguity), and it names its
    reason.
  - **C1 to C3** as written.
  - **C4:** compiler_sha256 moves (`phase/` is in COMPILER_MODULES), registered with its cause; the message-catalogue
    sha moves, registered. No certificate, R0, bundle, replay or served-digest byte moves; any such move is a STOP.
    F0 PASS; slice 8/8; `--case x08-decanter` 2/2.
  - **C5:** as written, with matrix 50 of 53 (not 26/55).

### 2. X08-R11-Q1 (a), (b)

Both are closed. (a) is closed by round 3 §3: no selection by kind, absolute point pressures marked by the ratio
form. (b) is closed by X08-R11b (a5c6f7d7, 90680b5e): 15 ratio parameters checked, 0 problems, turbine rows bitwise,
`tests/f6/test_coverage_domain.py` 4 passed. Nothing of R11-Q1 stays open. The outlet-state gap is ruling 3's, not
R11-Q1's. Card text **7-11 (replaced)** goes on the ADR 0065 card verbatim from `F6-X08-round3-rulings.md:195-202`,
and the superseded round 2 text (`F6-X08-round2-rulings.md:113`) does not. Clause 7-12 (ruling 3) sits next to it.

### 3. LINE07-F5-WO2b3b-F1 and the basis moves 390 -> 370 -> 360 K

The case was moved inside the method's declared domain; this is not a relaxation. No tolerance, criterion, domain or
verdict rule moved. At 390 K the cases were refused typed (wilson's flash bracket is its declared T domain), never
falsely VERIFIED. At 360 K the state is VAPOR only, and the isentropic, O1 and heater-outlet margins are 15.6, 7.59
and 20.45 K. The move departs from round 3 OQ-4's default (lower the compressor r), but that default would not have
fixed the heater outlet (408.8 K at 390 K), so a single basis change is the right fix. Adopted. Round 3 rejected
moving bases as the fix for the pressure conflict because the next narrow-domain method meets the same problem; that
is exactly F5-WO2b3b-F1. D16's clause "each a T, P, z inside the method's domain" is too weak and gains 7-12. An
outlet-state pre-check is not required before 0.7.0: a wrong VERIFIED needs a method that evaluates outside its
declared domain without refusing, and none was observed. The guard is a post-run check, which reads each admitted
case's certified stream and state points against `describe().domain`, as a 0.8 Sonnet order. **Needs a decision**
(it is cheap): I would put it in 0.8.

### 4. The F5-WO2b items

- F5-WO2b-1-1: adopt.
- F5-WO2b-1-2: adopt (F-7).
- F5-WO2b-1-3: adopt.
- F5-WO2b-1-4: adopt. The 1e-5 step skips no column that 1e-7 tested (reviewer count). Read the note's G2 step as
  1e-5 n_tot.
- F5-WO2b-2-1: adopt (R4's split as ruled).
- F5-WO2b-2-2: adopt.
- F5-WO2b-2-3: adopt.
- F5-WO2b-2-4: adopt. 8f29afd8 restores inertness at one-component points, as measured.
- F5-WO2b-2-5: adopt.
- F5-WO2b-2-6: adopt.
- F5-WO2b-3a-0: adopt. Moving :955 would send a declared-phase delegated point to the native batch path.
- F5-WO2b-3a-1: adopt.
- F5-WO2b-3a-2: adopt. ds/dn_i at n_i = 0 is unbounded (−R ln x_i), so a typed PS refusal is the correct answer and
  not a gap.
- F5-WO2b-3a-3: adopt. The analytic-zero check is the right instrument where the FD is exactly 0.
- F5-WO2b-3a-4: adopt (F-8).
- DECISION F5-WO2b4-1: adopt. It is conservative: no NaN reaches a certificate.
- DECISION F5-WO2b4-2: adopt. It is test-only, and n must follow the phases to keep the balance.
- LINE07-F5-WO2b1-G2: adopt, as -1-4.
- LINE07-F5-WO2b1-R4: adopt, for the reason under -3a-2 (F-9 on the +0.0 columns).
- LINE07-F5-WO2b2-tm: adopt. tm is 0 analytically, so |tm| ≤ 1e-14 and "not a witness" is tighter than τ_tm.
- LINE07-F5-WO2b4-F2: adopt. No reader of `entropy_flow` exists, and native and wilson certificates are unchanged.

### 5. The manifest's limitations[14]

- X08-WO3-1: adopt. Registration erratum, X08.A25: "with the replay class `identical`" becomes "with S-5's
  criterion (`exact_replay`, `MATCH`, 0 differences, bitwise floats, structural, R0 and state SHAs equal)".
- X08-WO3-2: adopt. The spy returns the route's own run, and the `solution_state` equality ties it to the bundle.
- X08-WO3-3: adopt. A24 says test doubles; the routed rows are linear in the phase amounts.
- X08-WO3-4: adopt.
- X08-WO3-5: adopt.
- X08-WO2-1: adopt. Registration erratum, §4: "`inlet` (material, many)" becomes "`inlet` (material, one connection,
  as `std.flash`, DECISION F6-W5b4a-1)". Several feeds go through a `std.mixer`.
- X08-WO2-2: adopt.
- X08-WO2-3: adopt.
- F5-W4b-2: adopt (F-7).
- F5-W2d2-3: adopt. The sorbent term Q ln(1 − θ) is the lattice-gas Gibbs-Duhem partner of the Langmuir row.
- F6-W5b6b-3: adopt.
- F5-WO2b3b-basis: ruling 3.
- Also adopted (for the reviewer in L2222, L2236): LINE07-X08-WO2-F1 and LINE07-X08-WO3a-ii.

### 6. The seven strict xfails and the not-met rows

- [3], [9], [10] (E-F6-4 case half): follow the user's card `ofs-line07-prc1-liquid-2`. If option A is signed, its
  order runs before the merge and both strict xfails convert. Otherwise merge with the half named as a 0.7 limitation.
- [6] A14 (F5-W2d2-F2): merge, named as a 0.7 limitation. It needs a v2 unit with a solid substream (F6 rest, 0.8).
- [7] F5-W2a4-1: merge, named. The reason is honest: the final root is right, and only the record Q5.A10 (a) asks for
  is missing. It goes to 0.8 with X08-WO4's notes.
- [8] A15 (F5-W2d-F1): merge, named. It needs a watched variable in the contract (0.8).
- [11]: not a limitation. F-2 converts it before the merge.
- [12] F6-W5b2b-F1: merge, named. It has the same root as F5-W2b-F1 and F5-W2c2-F3 (no V or β specification
  vocabulary): one 0.8 design item.
- E-F5-5 (A14, A15) and E-F6-4's case half go on the ADR acceptance card as not met, for the user.

### 7. The older parked list

- F6-W4b2-2: adopt.
- F6-W4b2-4: adopt (closure order zero flow, phase, routing, swapped row).
- F6-W4b2-5: adopt (A16 passes).
- F6-W4b1-3: adopt (ADR 0012 D4 (c)'s label row).
- F6-W4b1-5: adopt.
- F6-W4b1-F2: closed by batch ruling 4 (X08-R3).
- F4-WO5-5: adopt.
- Q-F5-W1-1: registration erratum. PR-LL300's "vapour stationary point tm* = 0.93295444536891319" is stationary
  on the vapour root only, not under Q5.R3, and is asserted nowhere.
- F5-W1-7: adopt. Its minima are regression pins, not Ref values.
- F5-W2a-2: adopt (D1 is silent; substitution on a failed descent is standard).
- F5-W2a-3: adopt.
- F5-W2a2-6: adopt.
- F5-W2a4-1: ruling 6.
- F5-W2a5-5: no defect. The 2.06e-7 K offset is τ_tm/|∂tm/∂T|, D1's own resolution. Q4.A10's 1e-9 K reads on the
  continued (warm) path.
- F5-W2b-F1, F5-W2c2-F3: one 0.8 design item (V and β specification vocabulary; ruling 6 [12]).
- F5-W2b-F2: keep the 200 cold points (ruling 8).
- F5-W2c2-2: adopt.
- F5-W2c2-F1, F5-W2c2-F2: typed `design-lane` refusals stay; 0.8 (no admitted case).
- F5-W2d-F1, F5-W2d2-F2: ruling 6.
- F5-W2d2-F1: wire when the first production adsorbed method lands; nothing is lost today.
- F5-W2d2-F3: 0.8 design (h, s, v of an adsorbed phase; a solid-solution trial).
- F5-W4a-3: adopt.
- F5-W4a-F1: closed (`evaluation.phase_amounts` into `PhasePoint`, v2_certificate.py:848-863).
- F5-W4a-F2: typed `unsupported` stays; 0.8.
- F5-W4b-2: adopt.
- F5-W4b-3: adopt.
- F5-W4b-5: adopt.
- F5-W4b-6: adopt.
- F5-W4b-F1: ADR erratum 64-g below.
- F4-WO5c-3: closed by round 5 rulings 1 and 2 and X08-WO3 (A22 passes).
- F6-W5b1b-F1, F6-W5b2b-F3: closed by batch ruling 11 (X08-R9).
- F6-CERT1-F2: closed by batch ruling 4.
- F6-W5b3-5: ruling 12's trigger fired; F-1.
- LINE07-CERT1-CF3: adopt. The verdict stays FAILED, and the set is physically forced (Q ≠ 0 at zero flow cannot
  close energy).
- X08-R8-1: adopt.
- X08-R8-2: adopt (a check on the state, not a residual).
- LINE07-X08-R10-FB04: adopt as a correction. The old value omitted a phase (14.3 % off IAPWS-95), the new value is
  0.9 % off, and no released byte moved (F0 9/9).
- Registration findings: F1, F2, F4, F5, F6, F8, F9 and F10 are closed by their defaults (F4-WO5, F6-W4b, X08-WO2).
  F3 and F7 go on the card (below).

### 8. LINE07-X08-WO3a-F1 (6.5 min per decanter solve)

Acceptable for the merge. It is not a correctness defect; no bound is registered (round 5 OQ-R5-1); A22 to A25 run
it. The likely cost is the PH bracket's far-end TP flashes (round 3 OQ-6, F5-W2b-F2's cause). Profiling and a
warm-started bracket are a 0.8 order. **Needs a decision** only if the user wants 0.7.0's CI time down; then the
profile alone runs before the RC.

## ADR card texts

ADR 0065 (with Amendment 7):

| id | section | text |
| --- | --- | --- |
| 7-1 to 7-4, 7-6 to 7-9 | as listed | `F6-X08-batch-rulings.md` lines 83, 88, 93, 159, 256, 259, 288 and 379 |
| 7-5 (replaced) | D9 | `F6-X08-round2-rulings.md:82`; the batch text at line 217 is superseded |
| 7-10 | D6 | `F6-X08-round2-rulings.md:73` |
| 7-11 (replaced) | D16 | `F6-X08-round3-rulings.md:195-202` |
| D1 carried index | D1 | `F5-WO2b-design.md:98-104` (`BoundConnection.carried`) |
| R2 | D16 | `F5-WO2b-design.md:240-241`: pr-c1 compressor and turbine refused at admission by `requires vocab:s:1` (55 -> 53); the user's preference |
| 7-12 (new, ruling 3) | D16, after 7-11 | see below |
| X08-F3 | D16, line note | see below |
| Sheet S-1 to S-3 | `F6-std-seed.md` | `F6-X08-batch-rulings.md` lines 98, 101, 383 (they ride with the card) |

- **7-12 text:** "A bases state is chosen so that every state point of each admitted case it feeds (outlets and
  internal points included) lies inside the method's domain; a case that leaves it is a defect of the bases entry
  or the block, not a refusal (LINE07 X08-R, ruling 3)."
- **X08-F3 text:** "`std.decanter` (X08 registration §4) joins the seed; no seeded unit changes (X08-R)."

ADR 0064:

| id | section | text |
| --- | --- | --- |
| 64-a | D7 | `F6-X08-batch-rulings.md:342` |
| 64-b | D1, π = C + 1 bullet | `F6-X08-round2-rulings.md:165` |
| 64-c | D1 | `F6-X08-round3-rulings.md:143-152` |
| 64-d | D7 | `F6-X08-round3-rulings.md:153-155` |
| R8 | D1 | `F5-WO2b-design.md:249-250` (the clarifying sentence on a delegating method's supports) |
| 64-e (new, ruling 1) | New catalogue codes | see below |
| 64-f (new, ruling 1) | D4, appended | see below |
| 64-g (new, F5-W4b-F1) | D5, Q5.R8 reading | see below |
| 64-h (X08-F7) | Exit tests, E-F5-4 | see below |

- **64-e text:** "`root_absent` (a notice: a slot's model has no present root at the state; not `root_switch`)."
- **64-f text:** "A refused or failed attempt's record carries the numbers behind its cause (ι, tm_min, a swapped
  row's value, a vanishing amount, the last residual norm) and the catalogued notes its screen or closure met
  (`indicator_untracked`, `root_absent`). The contract's result carries the nearest result: the last attempt that
  converged, else the last accepted iterate, else none. These are diagnostics: no certificate, R0 projection or
  bundle carries them (LINE07 X08-R, ruling 1)."
- **64-g text:** "An indicator that turns from undefined to negative is not refined by the controller: the screen
  reads no sign there, and the closure's full trial search (D1) decides (DECISION F5-W4b-5)."
- **64-h text:** after "1e-8 absolute", add "and |Δ ln x| ≤ 1e-8 for every x < 1e-2 (registration X08 finding F7)".

Not amendments: E-F5-5 (A14, A15) and E-F6-4's case half are not met and go on the card as such.

## Not examined

I did not read, beyond the anchors cited:
- `units_v2/{reactivation,routing,compile,forms}.py`;
- `material/model.py`;
- `application/v2_compiled_run.py`;
- `phase/{indicators,trials,labels,order,fixed_set,flash}.py`;
- `methods/{cubic_pr,native}.py` (judged at F4-WO5);
- `scripts/{coverage_matrix,zero_flow_coverage,slice_e2e}.py`, apart from what the logs and tests show;
- the records importers;
- std units other than the decanter.

X08 ready for the merge: yes after must-fixes (F-1, plus X08-WO4-B as ruled; F-2 and F-3 ride in X08-WO5).
