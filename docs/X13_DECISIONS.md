# X13 build decisions

Package X13 (`docs/derivations/X13-spec.md`). One entry per choice; the evidence is the test or the command named.

## WO2: the kernel at (T, P) (`src/openflowsheet/reaction/`, tests in `tests/x13/`)

**X13-WO2-SHRINK (numerics; for the reviewer).** FINDING LINE08-X13-BUBBLE is not a matter of two equal G. At S7's offsets up to
+1e-6 the one-phase state has a witness (tm* = -2.06e-6 at (a), -2.52e-6 at (b), offset 0), so the two-phase state is the answer and
the rule "fewer phases" alone still ends in `newton`. The cause is 2.4's contraction test below ε_G, "M at most half the last M": a slot
that must shrink to the share 1 - M is moved by e^-M, so the next M is 1 - (1 - M) e^M, above M/2 for M > 0.64. The oracle's log at (a):
M = 0.656, then 0.337 refused four times although the sequence converges quadratically. -> A full step also contracts when the share it finds
is at least 0.9 of (1 - M) e^M (for M > 0.5; `descent.contracted`). No constant of 2.4 is changed, the 0.9 is new. The specification's
2.4 should say it. Alternative: the typed failure. Reversible by: that function's last line; control `test_s7_control_halving_alone`.

**X13-WO2-FEWER.** The orchestrator's rule is kept behind it: a descent with several slots whose steps no longer contract gives up its least
slot; the state with fewer phases is the result when G <= G_kept + ε_G and it has no witness, else the exit is `newton`. `near_threshold` is
set whenever the last removal left G within ε_G. With the halving test alone the rule answers in a band at the bubble point itself
(+2.3309e-6 to +2.331e-6 of (a)); with SHRINK no state of the sweeps or the hold-out reached it. A converged two-phase state is
returned as such, also where G does not resolve it, and is not marked. In the last 1e-9 below the bubble point the one-phase
state would pass the stability test too (|tm*| < 1e-9). Reversible by: `Landing.ask == "stalled"`.

**X13-WO2-LAMBDA.** (2.2) is solved for λ - λ₀ (λ₀: μ̄ of the basis species in the largest slot) and scaled symmetrically by the basis amounts and
the slot totals. The same step in exact arithmetic; it removes the rounding of B M̂⁻¹ μ̄ at |μ̄| of order 100.

**X13-WO2-ST5 (miss of a control).** A26's control (basis kept from the feed) must err by more than 1e-10 on eleven cases. Ten do; ST5 errs by
6.5e-11 at most, because of that scaling (right basis: 2.1e-14). The test asks 1e-11 for ST5. A26 itself is met.

**X13-WO2-TRIALS.** Step 5 uses F5's starts, but all trials run in one batch: four substitution rounds, then the lower of the substitution and a
Newton point; tm* always from its definition. On OM1 (k = -0.5) it finds a lower witness than the oracle's substitution (-0.389 against
-0.277), so the default start needs no ω = ½ there; the test shows ω = ½ from another start. `phase.stability.tangent_plane` is not used: its
witness threshold is 1e-8, the specification's 1e-9. `phase.trials.k_values` is.

**X13-WO2-SPLUS.** S+ by an exact phase-one simplex on the reduced rows instead of Fourier-Motzkin elimination, whose size can grow doubly
exponentially with the reactions. Equal to the oracle on 150 random sets.

**X13-WO2-P0.** A5's fourth mutation follows the reference's recipe (P of the case times 1e5/101325, φ included): 8.255e-3 mol/s. Changing ln(P/P°) alone
moves 8.13e-3, below the registered 8.2e-3.

**FINDING X13-WO2-VALUES.** `cubic.pr-v1` has no call for ln φ alone: `evaluate` always forms all properties and derivatives, 1.9 ms for 1 point and 2.0 ms
for 10 (the oracle's ln φ: 0.02 ms). It is about 85 % of the kernel's time (profile, 51 states of S4), so the kernel batches its calls. A
value-and-∂/∂n path in the method is the way to a faster kernel; it is an edit of a property method and not made here.

**Code health.** New files at 9.8 to 10.0; debt 4 (the parameter count of `equilibrium` and `GibbsPoint`), kept: they are the problem's inputs.

### Measured (TR09, one core, 2026-12-24)

- Sweeps S1 to S6 (`x13_sweeps.py --check --solver x13_support:solver`, `tests/x13` on PYTHONPATH): 1930 states, 0 failures, 0 witnesses, 0 above; most steps 45.
- Hold-out `hold.py` on this kernel, seeds 501, 502, 91, 92: 30 254 states, 0 failures, 0 own witnesses, 819 boundaries. Most steps 68, on one state (seed 502; the
  oracle takes 58 there): above the sweeps' 60, which binds S1 to S6 only.
- Time of S1 to S6, solves only: kernel 127.2 s (median 51.6 ms, largest 516 ms); oracle 39.1 s (8.6 ms, 1093 ms).

### Left for later work orders

(at the end of WO2) (h, P), derivatives of `rx`, A10 to A25, A28 to A30, A32, A36; the notices and refusals of section 5 (`underflowed` and `conservative` are ready for them).
IS1 from two slots (not a registered start at E = 1) takes 119 steps; the oracle ends in `steps`.

## WO3a: derivatives and the state at (h, P) (`reaction/response.py`, `reaction/enthalpy.py`)

**X13-WO3a-Q8 (closed by D08-X13-R4, spec 13.4; built in WO3c: decided by the share, no bound on tm\*).** X13-Q8's registered rule was built and tried, and **not adopted**: it returns a state with a witness
beyond the registered -1e-9. At its state (N2 0.0012, NH3 0.4023, H2O 3.6919, 379.4 K, 12141153.32889871 Pa) `x13_sweeps.judge` says:

| offset in P | without the rule | with it |
| --- | --- | --- |
| 0 | typed `phases` | one phase, marked, tm* = -1.396e-9: **witness** |
| -1e-9 | typed `phases` | one phase, marked, tm* = -2.194e-9: **witness** |
| +1e-9, +5e-9, +1e-8 | one phase, tm* -5.98e-10, 2.60e-9, 6.59e-9 | the same |
| -2e-9, -3e-9, -4e-9, -5e-9, -1e-8 | two phases, share 1.78e-12 to 5.57e-12 | the same |

That is the rule itself, not its code: inside the band no state passes both tests, as the slot asked for holds less than tau_beta. The scans of `x13_shrink.py`
(1 72; 7402 60 critical; 11 60) on the patched kernel used it in 9, 0 and 7 solves, all in two bands (that state, and one at 220.2 K, 1.8276 MPa), least tm* -2.61e-9. In exact terms
|tm*| < phi' tau_beta, so the bound grows with phi'. The control holds (two phases at -1e-8). The branch keeps the typed `phases`; the rule is one commit on the
local branch `wp/X13-Q8`. *Proposed:* adopt it with a bound of its own on tm* (-1e-8, F5's witness threshold, covers all that was seen; below it, `phases` stays), and amend "the returned
state has no witness" in 2.4 and the judge for marked states. That is a change of a registered tolerance, so it is not made here.

**X13-WO3a-CYCLE (closed, spec 13.4: adopted as built, 2.5 rule (i); numerics of the path, not of the state; own commit).** 2.5's search has no guard against Newton jumping across a kink of H_eq(T). At H2's state 35 (N2 1, H2 3, H2O 1.92,
149.61 bar) it goes from 409 to 543 K and back; the bracket closes on that pair without shrinking: 35 solves (oracle 24). -> Between two known ends, a step
longer than half the step before the last is replaced by the midpoint (the usual safeguard of a bracketed Newton): 10 solves. The accepted state is the same by
2.5's theorem. 2.5 should say it. Reversible by: `_Bracket.jumps`.

**X13-WO3a-SLACK (closed, spec 13.4: adopted with 1e-5 T, not 1e-9; one constant beside 2.5; own commit, for the reviewer).** 2.5 gives the (h, P) system up when T leaves the bracket. Just above a bubble point the (T, P) solve returns one phase while
tm* > -1e-9, so the bracket's lower end can lie above the true T: NH3 1, Ar 6.804e-8, 669865.006927574 Pa, -68172.62062437722 W ends 3.2e-8 K above it (vapour share 1.4e-10), and every start is
the typed `enthalpy`, in the oracle too. The same cause as X13-Q8: the width of the witness threshold. -> That system may leave the bracket by 1e-9 T (`Controls.bracket_slack`; the need is 1e-9 RT/dh). The
acceptance rule is unchanged and is by itself the proof of the state (2.5's theorem). Without it 5 of 294 solves of the hold-out failed (seed 42, enthalpies within 1e-7 to 1e-1 of an end of a jump). Reversible by: that constant set to 0.

**X13-WO3a-SCALE.** (2.4) and (2.5) are solved with h/(RT) less its part B'eta (eta: the basis species in the largest slot) and theta' = -dT/T. The same system in exact arithmetic; formation
enthalpies cancel before rounding. Against the 50-digit columns of AD1 and VL1: at most 1.4e-12 relative.

**X13-WO3a-ENTHALPY.** `held="enthalpy"` holds the enthalpy flow in W. Matter that enters with its own h_j adds h_j times the column of the flow (AD1's CO2 at 600 K: 0.95113366, -82.168694 K s/mol).
An enthalpy flow outside the domain's range is the typed `enthalpy`, as a bracket without a state is; WO3b must tell the two apart if the refusal has to name the domain.

**X13-WO3a-SINGULAR.** No derivative (a slot at its spinodal, or the scaled matrix without full rank in binary64: at (T, P) more phases than rows, a reactive azeotrope) is
`EquilibriumDerivativeSingularError`. In the search such a slope only means that the next T comes from the bracket.

**A11, the floor.** Central differences at 1e-5 and 2e-5 with Richardson, largest relative error over all entries: EQ3 3.0e-9, AD1 3.0e-7 (its P column: 1 bar moves T by 1.8e-6 K/Pa, near the
stop in T), VL1 1.0e-7. With 1e-4: 1.2e-10, 5.2e-8, 7.7e-9, so the differences are the floor, not the derivative.

**FINDING X13-WO3a-ENDLESS (closed, spec 13.4; built in WO3c: a restored slot is moved by cut Newton steps).** 2.4 says that removal and restoration cannot cycle. They can: CO2 1, CH4 1.6773934713039192e-9, H2O 0.31889 at 275.30522528976996 K, 3641987.3390095523 Pa
(and CH4 1.0933045102969797e-9, H2O 0.30578, 250.88814959826016 K, 1809798.6101185922 Pa), three phases within about 1e-6 of T. The third slot is removed by 4 (b), the state without it lies 2.4e-9 higher in G/RT and
is refused, ten steps later the slot is asked to leave again, and so on: over 4000 steps, no end; the oracle neither. The search at (h, P) lands there because Ḣ rises steeply over that width. *Done here:* the 400 steps of 2.4 hold for the
whole solve, so the exit is the typed `steps` (own commit; S1 to S6 bit-identical). *Not done, a miss:* these states have no result at (T, P) nor at (h, P). *Proposed:* at (h, P), a (T, P) solve that is typed between two known ends leads to
the (h, P) system from those ends, whose acceptance rule is its own proof; at (T, P), a longer wait after each restoration.

**FINDING X13-WO3a-SATURATION (closed, spec 13.4: a limit of binary64 at (T, P); 2.4, "A limit").** At (T, P), NH3 1 with Ar 2.27e-12 at 315199.75820215076 Pa ends in `newton` at 265.3542938822193 K, in a band about 1e-13 wide in relative T (the oracle fails over
about 1e-12). Found by bisecting T to its last digits. The search at (h, P) did not meet it; if it did, the typed `newton` would pass through.

### Measured (TR09, one core, 2026-12-24)

- H1 and H2 (`x13_sweeps.py --check`): 114 states, 0 failures, 0 witnesses; most solves 5 and 10. S1 to S6: 1930 states bit-identical to WO2.
- Time per state, kernel (oracle): H1 median 119 ms (14), largest 148 (22); H2 median 404 ms (85), largest 1229 (540). The cause is X13-WO2-VALUES.
- Own hold-outs at (h, P), starts 200, 600 and 1000 K, judged by the reference: seed 31 (180 solves) 0 failures; seeds 42, 43 (inside a jump, traces 1e-14 to 1e-3; 294 and 291 solves) 0 failures,
  0 witnesses, T equal over the starts within 3.7e-10 K. Seed 32, run in part (76 of 100 feeds; from the 44th on not judged): 3 solves of two feeds end in `steps` (X13-WO3a-ENDLESS), a miss. The (T, P) solves that built these feeds typed `phases` 4 times and `newton` once,
  at saturation temperatures bisected to their last digits.

## WO3c: states at a phase boundary (spec 2.4 and 2.5 as amended by D08-X13-R4, set S8)

**X13-WO3c-TEXT (three places where the text says more than the reference kernel).** The text was built: (a) the reach of a restored state ends when a slot leaves by 4 (a) or two are added, the reference keeps
it until a slot is opened or removed by 4 (b), (d); (b) a witness stays unopened while |G - G_opening| <= eps_G, the reference tests only the fall of G; (c) the slot opened last is followed through all
descents after its opening (its two spared steps and its leaving below tau_beta), the reference in the first of them only. Both readings were run side by side on the 3000 solves of the two hold-outs below: bit-identical phases and marks. No state was found where they differ, so there are no two numbers to report.
Reversible by: `Course.moved`, `Course.unopened`, `Descent._merge`.

**X13-WO3c-CONTROLS (two misses).** The reference's seven controls are in `test_x13_boundary.py`. Five fail at their named rows. Two do not fail in this kernel: N3 with a slack of 1e-9 T (nor with 0) and N1 without the closure
of the enthalpy flow. From 205, 480 and 990 K the search reaches both states by a way that does not need the rule. They stay in the list as strict `xfail`. *In their place:* N1 from a start at the state itself, where without the closure
the residual is 4.6e-8 of RT n_tot. J6 is the control of a slack at all. The width of the slack above 1e-9 T has no control here: 900 more hold-out solves (h 8203) end typed 0 times at 1e-9 T as well.

**X13-WO3c-S7.** The control "halving alone" of set S7 does not fail any more by itself: the second opening after a miss (4 (d)) finds the state too. The control now takes both rules out. Each is still tested alone (S7's 14 states; M1 with `reopenings` 0).

**X13-WO3c-BOUND.** Section 2.5 gives no separate bound on the residual of a state with an unopened phase; the test holds J5 to the same 1e-9 RT n_tot. The (h, P) system has no test of its own on the residual (its sigma <= 1e-8 could leave more than 1e-9 where
the heat of a phase change is large): measured on hold-out h 8203, 5.5e-14 at most over its 101 states of that system, and 6.9e-10 over the 799 that end in T.

**X13-WO3c-SOLVER.** `x13_support:solver` (three values) stays for `x13_sweeps.py`, whose judge unpacks three. `x13_support:boundary_solver` takes the start and returns `near_threshold`, for `x13_boundary.py`; B5 is checked at (h, P) as well.

**For WO3b.** A result at (h, P) from the (h, P) system never carries `near_threshold`; one that the search in T ends with does. An enthalpy flow outside the domain is still the typed `enthalpy`. `EnthalpyState.solves` counts typed solves too; the seventh passes its own stage on.
The derivatives are those of the returned slots, so an unopened phase has no part in them (test at Q8).

### Measured (TR09, one core, 2026-12-25)

- S8 (`x13_boundary.py --check --solver x13_support:boundary_solver`): 24 states OK, B5 included. C1 37 steps, C2 34: the numbers of the specification.
- S1 to S6, H1, H2: 0 failures, 0 witnesses, most steps 38, 16, 30, 37, 39, 8, 5, 10. Against WO3a 21 of the 1930 states at (T, P) differ, by at most 5.6e-13 of all matter and in no number of phases; the 114 at (h, P) are bit-identical.
- Hold-outs: h 8101 and t 8102, 1500 solves each: 0 wrong, 0 typed, T equal over the starts within 5.2e-10 K; h 8203, 900 solves: 0 wrong, 0 typed. The first two ran at d58ff62da; the commit after it changes no result (2044 sweep states bit-identical).
  The reference kernel itself ended in `stability` twice while it searched the boundaries of h 8101; these are not counted solves.
- Time per state (process time, the better of two runs, WO3a and WO3c in turn on one core): H1 median 124 and 123 ms, largest 151 and 151; H2 median 407 and 409 ms, largest 1226 and 1239.
- F0 PASS on all nine measures; `tests/x13` and `tests/f6/test_structure_v2.py` 194 passed, 2 xfailed; debt over the touched files 7.0 before and after.

## WO3b: the reactive point in the phase service and the compiler (D1, D2), 2026-12-25, base 6f8c59985

Tests: `tests/x13/test_x13_flash.py` (E-X13-3, E-X13-4), `tests/x13/test_x13_reactor_point.py` (E-X13-1, the compiled probe).

- **X13-WO3b-INPUTS.** With `reacting` the inputs of `flash` are the amounts of every inlet, one after the other, then the two spec values; every row has a column per
  input. No further interface. Block input names stay `n[i]` at one inlet and are `n[k][i]` at more.
- **X13-WO3b-DATUM.** The formation data are the method's convention constants (ADR 0063 D4), so the flash reads no record and Ḣ is the one of all other rows.
- **X13-WO3b-FIXED (for the reviewer).** An opened point at other inputs is solved at its number of phases from the opening's state (`reaction/fixed.py`: 2.4's descent or
  system (2.5), untested). Where that gives no state, or S+ is another, the unrestricted solve answers if it has as many phases, else `SetChangedError`. New S+ at closure:
  `settle` replaces the opening by the flash there. "Reopening recorded" (2.5) is **not** built: no record says that S+ changed. Alternative: the full kernel at every
  evaluation (about 0.1 s each). Reversible by: `reactive.solve_at`.
- **X13-WO3b-UNOPENED.** A witness of F5's test at a state that the kernel marks `near_threshold` is no witness (reason `within_tau_beta`): without it the closure would refuse S8's states with an unopened phase.
- **X13-WO3b-WILSON.** `reaction/slots.py` imported `phase.trials` and `phase` now imports `reaction`: a cycle. The Wilson K moved to `methods/wilson_k.py`, read by both; the same expression.
- **X13-WO3b-LAYER.** `openflowsheet.reaction` stands directly below `openflowsheet.material` in `repo-layers`; own commit.
- **X13-WO3b-DOMAIN.** `EnthalpyOutsideDomainError`, a subclass of the typed `enthalpy`: the bracket closed with one side never seen. The service names the domain in a `FlashError`, as for T.
- **X13-WO3b-ELEMENTS.** `elements_unknown` is also raised at a `"references"` point for a component that a reaction names (the kernel scales by atoms per molecule); an inert there needs no elements.
- **X13-WO3b-DERIVED.** A derived target (sheet C3) on an outlet routed from a point with a basis is refused as on a point that is not PH: the point's amounts are not the outlet's.
- **X13-WO3b-CLAIM.** `open_claimed` (and `anchor`, `open_at`) refuse such a point, `construct_unavailable(claimed_state:conserved_basis, X13-WO4)`.
- `StateInputs.extents` (D3) is not added: nothing here reads it.
- **FINDING X13-WO3b-ULP.** ST9 and ST10 are met by the compiled point at the inlets' own doubles (error below 1e-10; control above 1e-6). They are **not** met at the end of a flowsheet
  solve: Newton's linear solve moves the specified 2.0 mol/s to 1.9999999999999998, 2e4 times the excess of 1e-20, and the outlet is then off by 0.11 and 0.20 relative in the traces. The
  point answers its inputs correctly. To meet it there, a satisfied specification would have to keep its value to the bit (the numerics layer, not X13's); for the design lane.
  Closed, see `docs/LINE08_DECISIONS.md` (2026-12-25).

### Measured

- S8 through `flash`: `x13_boundary.py --check --solver flash_support:service_solver`: OK, 24 states (L1 is a registered typed exit).
- Compiled probe, VL1 from two inlets, two phases: Jacobian against central differences 9.2e-10 at (T, P) and 3.3e-10 at (h, P); the differences among themselves 3.8e-9 and 9.7e-10; control (second slot dropped) above 1e-3.
  Balances within 1e-10, energy within 1e-9 RT n_tot.
- Before the wide run: `tests/x13` and `tests/test_package_imports.py` 257 passed, 2 xfailed (at the service commit); `tests/f4` with four files of f6 and f7 239 passed; mypy (523 files) and ruff over src clean.

### Where this order stopped (context limit)

Not done, in this order:
1. `reacting=None` bit for bit on F5's flashes: the plugin is `/home/eajfpeters/.cache/line07/x13wo3b.BEmE/flash_dump.py`, run by `/home/eajfpeters/.cache/line07/x13wo3b.BEmE/dump.sh <tree> <name> tests/f5` (it hashes every answer of the flash entries and of `evaluate`, `open`,
   `stability`, `indicators` per test); `/home/eajfpeters/.cache/line07/x13wo3b.BEmE/base` is the source at 6f8c59985. Run it on both trees, compare `base.txt` with the new one.
2. Metadata of all v2 cases against the base under its source hashes and module set (F7-WO2a's method); E-X13-2's manifest documents and descriptor SHAs against the base.
3. The wide run `x13wo3b` (summary in `/home/eajfpeters/.cache/line07/x13wo3b.BEmE/wide.out`): judge it; expected failures are the pins of 4 and the message page.
4. The page `docs-site/messages/refusals.md` by its generator, if its test asks for the new codes; then the pins of `compiler_sha256` (PERF-2 F1 cold and replay, F5D certificates) in one commit of their own.
5. H1 and H2 whole through `flash` (`x13_sweeps.py --solver flash_support:sweep_solver`; a part of each is in the tests), F0, `codehealth diff`.

Outcomes (X13-WO3d, 2026-12-25):
1. `reacting=None`: the orchestrator's comparison, not run here.
2. Done. 17 of 17 v2 cases equal in every member (structure, model version, states, verification, checks, 34 metadata documents) under the base's source hashes and module set;
   as built they differ in `metadata`, `model_version`, `structure`. `std.*`: 14 of 14 manifests, descriptor documents and descriptor SHAs equal, as built.
3. The orchestrator's wide run at 1dde9a355: 16 failures, F0 PASS. Fixed here: `StateInputs.inlets` in four scripts, `EquilibriumResult.reaction` out of `repr`.
   Again: only the two `compiler_sha256` tests fail (perf2 certificate digest, the digest pin); `tests/x13` 245 passed, 2 xfailed; equivalence 29, coverage CI 17, coverage cases 7.
4. `scripts/doc_pages.py --check`: up to date, nothing regenerated. The pins of `compiler_sha256` are **not** re-taken: item 5's stop, and a fix of it moves the hash again.
5. H1 (54 states) and H2 (60) through the service: 0 failures, 0 witnesses. `codehealth diff` 6f8c59985..bd5f7d748: **FAIL**, debt over touched files 413.90 -> 440.10 (a stop):
   new brain function `phase/flash.py:210 flash` (cognitive 41, nloc 76); `repo-layers` violations `phase.reactive -> material.phase_id` (:36), `-> material.point_eval` (:37),
   `units_v2.reacting -> registry.tokens` (:33). Debt rose in `material/model.py` 2.0, `phase/flash.py` 2.2, `phase/reactive.py` 2.0, `reaction/enthalpy.py` 6.0,
   `reaction/fixed.py` 4.0, `units_v2/compile.py` 4.0, `units_v2/manifest.py` 6.0.

**For WO4.** `std.point_requests` does not pass `basis` on; `record_component_facts` is not touched. The verifier's own points (`material_spec`) know no basis. Underflowed species are in `ReactionRecord.underflowed` for `trace_underflow`; nothing emits the notice yet.

## WO3e: wp/F7 (F7-WO2c) merged, code health, pins, 2026-12-25, base 567cc4588

Merge ab008d8e9 (wp/F7 at d35d9593a); code health e880e6927; tests `tests/x13/test_x13_entering.py`.

- **X13-WO3e-UNFORMED (for the reviewer; corrects the brief's premise).** At a point with a conserved basis the switch `MaterialModel.entering` moves no bit. The columns cover every component of S+,
  an absent product or reactant included. They do **not** cover a component that no reaction can form from the inlets (outside S+: an absent inert, or H2O and H2 for a feed of CO and CO2):
  S+ is held there and the column is wrong by 1.0 to 3.0 of the row's largest entry. With the switch on, `no_derivative` names it at every inlet; the column itself stays as it was.
  Alternative: F7-absent's column for an inert; a component that enlarges S+ needs a derivation first. Reversible by: `FaceRows.no_derivative` in `reactive.implicit_rows_at`. R-1153.
- **X13-WO3e-ENTROPY.** F7-WO2c names every absent component where the entropy enters. Not at a conserved basis: a component of S+ has a finite amount in the slots, so dS/dn is finite and tested.
- **X13-WO3e-DORMANT.** A dormant point names `point.count` inputs: every amount of every inlet.
- **X13-WO3e-TARGET.** `reactive_point` moved from `phase/reactive.py` to `phase/flash.py`, beside `native_target`: the caller forms the spec's target, as for `multiphase`. `phase.reactive` then imports
  `material.phase_id` for annotations only and `material.point_eval` not at all. Alternative: the same import as `phase/flash.py`, whose edge is an old violation. R-1154.
- **X13-WO3e-CODES.** `reacting_system` returns (code, params) pairs; `units_v2/compile.py` raises them as `Coded`. The neighbours import `Coded` themselves, each an old violation. R-1154.
- **X13-WO3e-CONDITIONS.** `reaction.response.Conditions` (P, datum, phase model, T domain) replaces four parameters of `search_enthalpy`, `from_slots` and `at_slots`.
- **X13-WO3e-MODEL.** The merge took `material/model.py` past 2000 lines (2022). `chained` and `entering_partials` moved to `material/point_eval.py`, and `SPECS`, a second copy of `phase.types.SPECS`, was dropped.

### Measured

- Columns against one-sided differences of second order, six cases, TP and PH, one and two inlets, all rows (T, h, n, enthalpy flow, entropy flow, slot amounts, enthalpies and volumes):
  worst 8.9e-8 of the row's largest entry (1e-5). Rows that vanish at (T, P), with as many phases as conserved rows, are judged against their value per mole of feed.
- Exact comparison of ab008d8e9 and e880e6927: F5 253 tests with 5799 answers, X13 86 tests with 1330 answers, S8, H1 and H2 156 answers: 0 differ. S8 OK (24 states); H1 54 and H2 60 states, 0 failures, 0 witnesses.
- `codehealth diff` against 6f8c59985: before 518.90 -> 556.20 with 7 failures, after 529.90 -> 513.60 with one, `phase/multiphase.py` over 2000 lines (2010; CH08).
- Wide run `x13w3e` at e880e6927: 3198 passed, 2 failed (the digest pin and PERF-2's certificate digest), 9 skipped, 24 xfailed; F0 PASS on M1 to M9.

**X13-WO3e-PIN.** Cause: `compiler_sha256` alone. With wp/F7's source hashes and module set the merged code meets the old certificates and `x_sha256` of all four samples.

| Pin | Old | New |
| --- | --- | --- |
| `compiler_sha256` | fbd0293b | a77655f2 |
| PERF-2 F1 cold and replay | 59d553ba | f491d608 |
| PERF-2 F5D | a23cb881 | 7a4eb1f9 |
| PERF-2 F4 | | unmoved |

**For WO4 to WO6.** Use `flash.reactive_point`, not `reactive.reactive_point`. A dynamic reactor with an absent inert has a column that is no derivative, named in `no_derivative`.

## X13-WO1: the records of profile `x13` (2026-12-25)

- **X13-WO1-MAP.** The importer reads `standard_entropy` in the mapping `critical_entropy` (`critical`, with the value as formation `ig`'s `s`), which only profile `x13` names. Every other mapping refuses the parameter, as before. R-1159.
- **X13-WO1-PROV.** `formation` (h and s) is classified as `s10`'s H(298.15 K): origin computed and measured, derivation generated. No input file is pinned (the coefficients are inside `x13_reference.json`, which other work rewrites), so each record holds `fit_inputs_unhashed` for h, s and M. R-1159.
- **X13-WO1-RIGHTS.** Every record states `permitted with conditions: cite NASA TM-4513`, as S10-RC-01 rules for the file `benchmarks/s10/nasa7-low.json` comes from; the critical constants are read as the l01/m01 seed rows read theirs. R-1160.
- **X13-WO1-FILE.** `benchmarks/x13/components.yaml` states no `reference_convention` (its datum is the NASA-7 polynomial's, not ATcT) and is a checkout file, not package data. CO has `cas` (from `benchmarks/s07`) and `formula` only: the repository holds no InChI or InChIKey for it. R-1161.

### Closed by D08-X13-A32 (below): T08.A32 fails on the new file

`tests/test_t08_w2_inventory.py`, three tests, since `benchmarks/x13/components.yaml` is tracked. The other failures of the branch's test files are those of 9e3cc576e's tree.

1. A32 (i): the file is in neither registry. "Adding a file takes a design-lane amendment that names its vetting"; ADR 0082 names none.
2. A32 (v'): `b_k` of `x13_reference.json` is one ulp off the exact decimals of `benchmarks/m01`, `l01` and `s10` for H2, N2, CH4, H2O and CO2 (e.g. H2 `b2` -19.478150999999997 against -19.478151), so the files disagree outside the conventions' data. The work order asks the JSON's digits; the reference generator would have to give the exact decimals.
3. A32 (ii): CO needs `inchi` and `inchikey`, which are not in the repository.

(2) and (3) were found by registering the file in a scratch run of `_a32_problems`; they are the only other problems it gives.

## X13-UNITS: the equilibrium units through the service (2026-12-25)

- **X13-UNITS-CLAIM** (closes X13-WO3b-CLAIM). `open_claimed` and `anchor` open a point with a `basis` at the claimed slots without a solve (`phase.reactive.claimed`; accuracy NaN, no test). `open_at` with a changed phase set is refused `construct_unavailable(open_at:conserved_basis, TX)`: only events of a dynamic run need it. R-1163.
- **X13-UNITS-ROUTE.** The outlet's amounts are the framework's rows `route_outlet_<k>` (`phase_routing`, all phases to `outlet`), not rows `mole[<c>]` of the unit: the same equation, one code path. R-1163.
- **X13-UNITS-DERIVED** (closes X13-WO3b-DERIVED). `{derived: T}` on an outlet routed from a point with a `basis` is evaluated on the outlet's own slots, as on any outlet without a source point: the point's inputs are the inlets' amounts. R-1163.
- **X13-UNITS-REQUIRES.** The manifests require `vocab:s_ig:1` and `vocab:lnphi:1`; a method without entropy gives one refusal, `vocab:s_ig:1`, not three. The missing `h_ig` is still refused by the phase service. Coverage: built on `cubic.pr-v1` (both cases VERIFIED), stated limitation on `composed.pr-c1-v1` and `composed.wilson-ig-v2`. R-1162.
- **X13-UNITS-VERIFIER.** `verify/reaction_check.py`: S+ by a linear program per absent component (HiGHS), where the solver has an exact simplex; the reactions of V2 are the null vectors with the most abundant components as basis, so there is one check `reaction_equilibrium.<unit>.<k>` per component outside that basis. V1's rows for declared reactions carry the name of the component that only the row holds. V3 is one row, `reaction_support.<unit>` (count, tolerance 0). `phase_check` gets the amounts the reactions leave. `material_balance.<unit>.*` of the Gibbs unit is per element on the connections' slots, within the flow tolerance; V1 judges the claim at 1e-10 relative. R-1164.
- **X13-UNITS-START.** The start solves the unit's own equilibrium on a detached model: at the given outlet T, else at the inlets' enthalpy plus the duty (`application/v2_reactor_start.py`). R-1163.
- **X13-UNITS-CODES.** Two answers differ from the words of A16, both from rules that exist and apply to every unit. (a) ν = (1, 1, 1) is `references_invalid(<instance>, one_sided)` (ADR 0065, a reaction without both signs), refused before the binding; `reactions_not_conservative` answers two-sided sets (CO = CO2 with CO2 = 2 CO). (b) `component_not_reaction_consistent` is given for every reacting component that lacks data, in component order, not for the first only. R-1165.
- **X13-UNITS-KIND** (ADR 0082 D5). `volumetric_reaction_rate` in `units`, `schemas/units.json`, the quantity schema and the display table, with the input unit `kmol/(m3 h)`. ADR 0016's registered table and the support envelope stay as they are: the row is named in `units.LATER_CONVERSION_ROWS`, which their two checks leave out. The served tool list moves by the kind and its sentence only (link c_23, digest e55970a0). R-1166.
- **X13-UNITS-POWER-LAW** (ADR 0082 D6). The body is closed by `schemas/kinetics-power-law-v1.schema.json` and `revision_v2/kinetics.py` (reactions and components named, quantity kinds, k_ref and E_a not negative); a problem is `schema_invalid(/reaction_sets/<i>/kinetics...)` in `validate` and in the route's admission. A unit that requires kinetics refuses a set without them `references_invalid(<instance>, kinetics)`, a new reason; an order on a component the unit does not carry is `not_carried`. R-1167.
- **X13-UNITS-LABELS** (ADR 0082 D4). `ZeroFlowFormInstance.labels` holds `Label(row, field, label, variable)`; the three-member tuples of the shipped units stay valid, so none of their modules changes. A label on `xi` or `x` replaces the swapped row member by member. That row is reported `not_applicable(zero_flow)` and not tested at closure, unlike a swapped energy row: a rate at a dormant point is undefined. R-1168.
- **X13-UNITS-CSTR** (X13-spec 3.2; `std/cstr.py`, `std/rate_law.py`, `units_v2/rates.py`). A rate reads T, P and x, and the point's mean of `v`, `lnphi_<c>` and `g_ig_<c>` (g°_c/(RT) on the formation data), three new per-phase outputs of `material/point_eval.py`; no row reads a raw phase output. The unit asks for the outputs its rates need, so a rate driven by partial pressures runs on a method without entropy. Two phases are refused at every opening, trial openings included. Every quotient is 0 at a denominator 0, since the backend evaluates a swapped row too.
- **X13-UNITS-ENTERING.** A problem with a unit that has rates sets `MaterialModel.entering`: its extents start at 0, where a product's column is otherwise 0 and Newton's first direction points out of the feasible set (KC1 and KC2 ended `BOUND_BLOCKED`). No other steady problem changes. This widens R-1149. R-1169.
- **X13-UNITS-V6** (`verify/rate_check.py`). The spec's sign test is a row of its own, `rate_direction.<unit>.<r>`, on the claimed extent, not on the verifier's rate (which has the right sign by construction). Its value is |ln(K/Q)| where the signs oppose, its limit V2's 1e-8; an extent within the flow tolerance has no sign. `rate_at_rest` compares the notice with the verifier's own products. On a method without a face (PR-C1) V6 judges rates driven by partial pressures; other rates are `unsupported`, so that result is UNVERIFIED.
- **X13-UNITS-KC2-LIMIT** (a finding). At V = 1e6 m³ the extent of KC2 is met (the test's limit is 3.1e-8 mol/s) and V6 passes, but the certificate is not VERIFIED: the regularity check gives `ILL_CONDITIONED`, and the row `rate[r1]` (limit 1e-9 mol/s) is not resolved: one unit in the last place of ĥ_O moves it by 1.5e-9, and it read 3.6e-9 before and 1.0e-10 after a change of rounding. The tolerance is not changed. Question to the design lane: whether A18 needs VERIFIED at that volume.

- **X13-UNITS-VOID-LABEL** (ADR 0082 D4 is silent). A specification that fixes T_R of an isothermal `std.pfr` at zero flow makes the label on T_R void: the specification stays, and the row `iso`, which the label would have replaced, leaves for the next label, that of ĥ (`units_v2.forms.label_rows`). ADR 0065's C5 alone would swap the specification out and leave Q undetermined. R-1180.
- **X13-UNITS-NODE-POINTS.** The manifest of `std.pfr` declares two indexed points, `node` (h `extensive`, P) for `uniform_flux` and `node_t` (T, P) for `isothermal`; an instance has the one of its `thermal`. The grammar has one spec per point, and `thermal` is structural, so the choice is made at the declaration. R-1181.
- **X13-UNITS-NODE-NAMES** (a defect of e9b7f174e, repaired). The registered manifest of `std.pfr` failed the manifest schema: `H` and `T_R` are outside `^[a-z][a-z0-9_]*$`. The variables are `h_node` and `t_reactor`, with the ids `<unit>~x[h_node][<k>]` and `<unit>~x[t_reactor]`; the schema did not change. The test that reads every built-in manifest (`w3/test_w3s1_grammar.py`) had not been run at that commit. R-1181.
- **X13-UNITS-SCALE.** The kind `enthalpy_flow` of a node's H takes the nominal of `heat_rate` (`v2_run_report._SCALED_AS`): the policy document has no such kind, both are W, and a new kind in the policy would move its digest and every certificate. R-1182.
- **X13-UNITS-PATH-CHECKS.** For a plug flow the verifier gives `discretisation.<unit>` (V7) and `rate_at_rest.<unit>.<r>` at the outlet; V6's rows `rate` and `rate_direction` do not exist for it, because no ξ_r = V r_r holds: V7's own march integrates the verifier's rate. R-1183.
- **X13-UNITS-AMBIGUOUS.** `reaction_phase_ambiguous(<instance>, <signature>)` is given once per instance and signature over all points of the unit, not once per node: 3N equal refusals say nothing more. R-1184.
- **X13-UNITS-PROVIDES.** What a rate needs of its method is asked through `material.model.Composition.lacks`, beside `_delegate`, which asks the registry already. `units_v2/rates.py` no longer imports the registry, and `methods/compose.py`, which is in the identity of the shipped composed methods, does not change.
- **X13-UNITS-PATTERNS** (a finding, for the design lane). E-F6-9's generator judges every dormancy pattern, also those that no mole balance allows. `scripts/zero_flow_coverage.py` leaves the reactors out (its probe material has one component), so `tests/x13/test_x13_nodes.py` runs it on the four units and both values of `thermal`. The two patterns a balance allows (feed and outlet both flowing, both dormant) have no failure on any set of specifications, labels bitwise; without the label on T_R the isothermal block is singular (the control of E-X13-7). Of the two others: with the outlet alone dormant, the points of the equilibrium units and the nodes of `std.pfr` are evaluated with a label among their inputs (3 or 6 evaluations; 18 for two elements), because these points take the feed's amounts and the form follows the outlet; with the feed alone dormant, `iso` does not read T_R and the isothermal block is singular when the duty or the outlet's T is given. `std.cstr` has no failure. The test holds these failures as they are. Question: is E-F6-9 to be read on the patterns a balance allows, or are the forms to follow the feed as well? Default: the first.
- **X13-UNITS-Q6** (answers X13-Q6). PF2 on `cubic.pr-v1`, TR09, one core, medians of 7: one iteration (residual and Jacobian at a new state) takes 0.035 s at N = 1, 0.21 s at N = 8 and 0.85 s at N = 32 (96 points, 206 variables), of which the residual is 0.75 s: 8 to 9 ms per node, linear in N. The start is the solution of the same equations, so PF2 needs no iteration at N = 1, 8 and 32. The whole run at N = 32 takes 80 s: in a profile at N = 8 (29 s with the profiler) the opening is 14 s, 0.55 s per node (the flash at (h, P) with its stability search), the verifier 9 s and the start 3 s. No computation is repeated between nodes, so nothing was changed.

**X13-UNITS-PIN.** Cause: the source hashes in `compiler_sha256`, and the two new descriptors. With the source hashes of 170e08a4a all four PERF-2 samples give the old certificates and `x_sha256`, and 17 of 17 v2 cases and 14 of 14 older `std.*` units are equal (E-X13-2, E-X13-12). `registry_sha256` moved in e6b7eff92, with the table it is the digest of.

| Pin | Old | New |
| --- | --- | --- |
| `compiler_sha256` | a77655f2 | a8be83c1 |
| PERF-2 F1 cold and replay | f491d608 | 00171f33 |
| PERF-2 F5D | 7a4eb1f9 | 97fd1e37 |
| PERF-2 F4 | | unmoved |
| `registry_sha256` | 5660c6b0 | f20b9f89 |

**X13-UNITS-PIN2.** Cause: the source hashes in `compiler_sha256`, and `units_v2/rates.py` in its module set. With the source hashes and the module set of 170e08a4a all four PERF-2 samples give the certificates of 170e08a4a (f491d608, F5D 7a4eb1f9) and the same `x_sha256`.

| Pin | Old | New |
| --- | --- | --- |
| `compiler_sha256` | a8be83c1 | 004d78b0 |
| PERF-2 F1 cold and replay | 00171f33 | 2b99d15c |
| PERF-2 F5D | 97fd1e37 | 353f6768 |
| PERF-2 F4 | | unmoved |

**X13-UNITS-X10G.** `x10g_reference.py` claimed that every material unit with a v2 manifest is one of the 13 of the 0.7.0 set, so the four units broke it (180 rows for 132). Choice: the 0.7.0 set and the emitted bytes stay; the four units are named in `LATER_UNITS`, and their 48 committed rows must have the class, admission, code, capability and VERIFIED case that X10G's rule predicts. All 48 do. Controls: a dropped row, a changed class and an unverified case each fail. Alternative: extend the registration's projection by the four units (new counts, design lane). Reversible by: reverting its commit.

**X13-UNITS-PIN3.** Cause: the source hashes in `compiler_sha256`, `units_v2/nodes.py` and `material/reacted.py` in its module set, and the descriptor of `std.pfr`. With the source hashes and the module set of 170e08a4a all four PERF-2 samples give the certificates of 170e08a4a (f491d608, F5D 7a4eb1f9) and the same `x_sha256`; 17 of 17 v2 cases and 14 of 14 older `std.*` units are equal (E-X13-2, E-X13-12).

| Pin | Old | New |
| --- | --- | --- |
| `compiler_sha256` | 004d78b0 | 0c438136 |
| PERF-2 F1 cold and replay | 2b99d15c | 05ebe7f3 |
| PERF-2 F5D | 353f6768 | 0fafa7cc |
| PERF-2 F4 | | unmoved |
| `registry_sha256` | 57667545 | f7965f91 |

### Open (design lane)

X13-UNITS-CODES (a): is A16's example to read "two-sided and not conservative", or is `one_sided` to give way for `std.equilibrium_reactor`? As built: the first; `tests/x13/test_x13_unit_refusals.py` holds both answers.

## D08-X13-A32: the vetting of the X13 records (2026-12-25, design lane; X13-spec 13.5)

- **X13-A32-REGISTRY.** `benchmarks/x13/components.yaml` is in `VETTED_RECORD_FILES`, vetted by `benchmarks/x13/records-vetting.json` (`x13_records_vetting.py`, 14 equalities, 14 controls).
  The file states no reference convention; (v') compares it with M01, L01 and S10. R-1175.
- **X13-A32-BK.** `x13_kernel.record` forms b_k exactly and rounds once; 10 of 45 moved by one ulp. No registered value moves by more than 4.7e-15 relative (duty 6.2e-11 W); `x13_sweeps.json` does not
  change. X13-WO1's open item 2 named five substances; CO is the sixth. R-1176.
- **X13-A32-CO.** InChI and InChIKey of CO from the NIST Chemistry WebBook, equal to PubChem and CoolProp; the key is recomputed from the InChI. Supersedes that part of X13-WO1-FILE. R-1177.
- **X13-A32-RIGHTS.** The line `permitted with conditions: cite NASA TM-4513` stays; S10-RC-01 supports it for b_k, h and s only. `rights.notes` says what the rest rests on. R-1178, X13-Q9 (shipping: no, by default).
- **X13-A32-W3KEY (finding, not changed).** W3's `VC` record carries an InChIKey that is not its InChI's. R-1179. Measured on CoolProp 8.0.0's fluid files: of 126 fluids with a standard InChI, 121 keys equal the
  computed one; R1123, n-Perfluorobutane, R1233zd(E), n-Perfluoropentane and VinylChloride do not. Only VinylChloride is a record here (`git grep` of the five keys: `benchmarks/w3/components.yaml` alone).

### Digests that moved

| File | What | Why |
| --- | --- | --- |
| `benchmarks/x13/components.yaml` | bytes | b_k, CO's identifiers, notes, header |
| `src/openflowsheet/records/legacy_index.json` | the `x13` entry: `file_sha256` and the nine record digests | the source entry of each record holds the file's digest |
| `src/openflowsheet/records/rights-register.json` | `source_sha256` of `legacy.x13` | the same |
| `benchmarks/f6/coverage-bases.yaml` | the 8 `x13` record digests | records |
| `examples/gibbs-reactor.changeset.json`, `examples/equilibrium-reactor.changeset.json` | the record digests | records |
| `tests/fixtures/schemas/application_results/record_page/` (two files) | the X13 water record in the resolution of `water` | `t07_schema_fixtures.py --write` |
| `tests/test_f3_operations.py` | the digest of the resolution of `water`, aa45cd58 to c8a689eb | the same record; without it the digest is fe78ba0c, as before X13-WO1 |

No digest of a case, a manifest or another profile moved: the index changes in its `x13` entry only. No Python source of `src/` changed, so `compiler_sha256` stays.

**For the engineer on `wp/X13`.** At a merge take these files from here and run `x13_records.py --check`, `x13_records_vetting.py --check`, `records_legacy_index.py --check` and `t07_schema_fixtures.py`. A digest of an X13
record that was written after 9c39ca4d3 is to be renewed.

## X13-WO7: the second start of the kinetic reactors and the verifier's root (2026-12-25; rows W1 to W3 of X13-rulings section 9; base 062c9e4c3)

- **X13-WO7-READER** (R-1240). `verify/claimed_phase.py` reads ln φ and v for V2, V6 and V7. It takes the row by `methods.phase_model.held_root`, the function under `audit.on_branches`: `on_branches` returns a branch, and a value needs the row. The callers hand the values to `reaction_check` and `rate_check`, which so import nothing new. Composition is not renormalised, so that every other certificate keeps its bytes. An unread phase gives `rate.<unit>` or `reaction_equilibrium.<unit>` `unsupported` with the reason.
- **X13-WO7-ONE-PASS** (R-1241). The march runs inside the pass of `v2_repropagation`, one second solve for tears and tanks together. A tank whose march stops takes its ordinary start in that pass, and the solve is still tried: a tear or another tank can cure the run. The outlet of a tank that is itself a declared tear takes the marched state in this pass, else ξ and the outlet would disagree.
- **X13-WO7-NOTICE** (R-1242). `steady_state_not_found` names the tanks whose march stopped, each with its reason; only when none stopped does every marched tank get `flowsheet`. A dormant tank gets none. The notice needs a first failure of `RETRY`: any other outcome has no second start.
- **X13-WO7-HELD** (R-1243). The march evaluates its point in the phases it was opened with and opens it anew only where they have no answer: 3.9 s against 10.5 s for KC6 (1.7 s before, failed). The held phases answer beyond the records' range, so each evaluation checks T against the method's domain, and the end is opened once: two phases or no opening there is `domain`. Without the check an irreversible KC6 fed at 800 K was `flowsheet`, which is false.
- **X13-WO7-SLOPE** (R-1244). `application/v2_start_march.py::PointRates` holds the rates and slopes that `std.pfr` had, for both marches. Where a reaction can move neither way (A to B to C fed with A alone) its column is 0; the reference `settle` stops there as `exhausted`. The step control and the end rest on f itself. KC7 fed with CO 1 and H2O 1.9 alone is VERIFIED (ξ 0.732590, 0.005212).
- **X13-WO7-SPENT** (R-1245). The march of an element of `std.pfr` runs at the enthalpy flow of the element's end.

### Measured (TR09, one core; 36 cases against 062c9e4c3)

| Cases | Before | Now |
| --- | --- | --- |
| 25 cases, among them each one that converged with a certificate A47 does not name (KC1 to KC5, A19's two starts, KC6 at 0.42 and 1.5, PF1 to PF4, three equilibrium units) | | state, attempts, counters, calls of the material model and certificate equal, bitwise |
| A47: 489.6 and 495 K | FAILED, `rate.R.r1` NaN | VERIFIED, 1.8e-13 and 5.8e-13 mol/s; state bitwise |
| KC4's reaction on `composed.pr-c1-v1`, fugacity and concentration | `rate.R` unsupported | `rate.R.r1` pass, 2.8e-13 and 3.4e-15; state bitwise |
| KC6 at k_ref 2 | STAGNATION | VERIFIED, `initializer_repropagated` |
| KC6 at k_ref 3, 4.2, 42 | BOUND_BLOCKED | VERIFIED at the registered states |
| KC7; KC8 | | VERIFIED; `exhausted` |
| PF6, N = 8 | refused `discretisation_unresolved(R, 8)` | VERIFIED |
| PF5, N = 4 and 8 | refused `discretisation_unresolved(R, N)` | `LINE_SEARCH_FAILED`, FAILED (open item 1) |

In series: two tanks as KC6 are VERIFIED at k_ref 2, 3, 4.2 and 42 (ξ of the second 0.092, 0.058 at k_ref 2 and 3, 0.0039 at 42) and fed at 560 and 600 K. In a recycle: VERIFIED for a feed at 600 K (recycle 0.2) and 640 K (0.2 and 0.5), and with a preheater from 500 K; the failures are open item 2.
Controls, in a scratch copy with the root read as the row, no march and no second start of an element: 15 of 25 new tests fail, those of A42 (k_ref 3 and more), A43, A44, A46 and A47 on the face among them.
tests/x13 and three neighbours: 536 passed, 1 skipped, 2 xfailed. `x13_ignition.py --check` 46 claims, `x13_reference.py --check` 385. `codehealth diff --base 062c9e4c3`: PASS, debt 48.00 -> 48.00.

### Open (design lane)

1. **X13-WO7-PF5.** PF5 through the service (N = 4 and 8) was refused `discretisation_unresolved(R, N)`. Its last element now has the ignited solution, as the spec has it, and the run ends `LINE_SEARCH_FAILED`, certificate FAILED, with no code for the cause. The start is solved to rounding of the element's own equations, and the rows `colloc` stand at 4.1e-8 mol/s there, against a tolerance of 1e-9: at 930 K the rate constant of 300 kJ/mol is so large that the last digit of ĥ moves the row. It is KC2's limit (ruling 2) on another unit. Proposal: `rate_beyond_resolution` for `std.pfr` too (W5 has it for `std.cstr` only).
2. **X13-WO7-RECYCLE.** A tank with a part of its outlet returned to its inlet has the state of the tank alone. KC6 fed at 560 K (recycle 0.2 and 0.5, cold and hot hints) and at 600 K (recycle 0.5, hint at 600 K) ends unconverged with `steady_state_not_found(R, flowsheet)`; alone both converge from the march (ξ 0.633018, 0.668871). In the second pass the tear still holds the split of the unmarched outlet. Proposal, not tried: one more propagation from the marched outlet before the solve.

## X13-WO8: rows W4 to W6 of X13-rulings section 9 (2026-12-25)

- **X13-WO8-REVERSE** (R-1246). `rate_beyond_resolution` takes the reverse term as the rate without it less the rate, both from the point `rx` at the run's last state (`application/v2_run_report.resolution_notices`). No notice where the point has no state there or the outlet is dormant. No function is added to `std/rate_law.py`, so no descriptor hash and no pin moves.
- **X13-WO8-RESTING** (R-1247). The phase report skips a point that was opened dormant or closes with reason `zero_flow`. The CHANGELOG has the fault of 0.7.0 under Unreleased.
- **X13-WO8-EXCEPTION** (R-1248). The registered exception of ADR 0065 note 14-2 is `REGISTERED_EXCEPTIONS` in `scripts/zero_flow_coverage.py`, applied by `judge`. "Outlet dormant and an inlet flowing" is read from the trigger of the outlet's form. A pair it names must fail exactly its clause, else it is a failure.

### Open (design lane)

1. **X13-WO8-PFR-FORMS.** The two forms of ADR 0082 Amendment 1-2 do not give ruling 4 when T_R is specified. A freed swap row passes only to a later label of the same form (`units_v2/forms.label_rows`), and `iso` and the label on ĥ_O are now in two forms. Built as written, `std.pfr` isothermal, set `T_R`, fails at (outlet dormant) and (both dormant) with `zero_flow_form_missing(R, iso)`, and `test_a24_zero_flow[isothermal-T_R]` gives UNVERIFIED. Measured with `reactor_dormant` swapping `iso` instead of `rx_energy` in that set: all four patterns of the set pass. The missing piece is how a form learns that the other form freed `iso`: a change of `forms.py`/`compile.py`, or other forms. Row W4's `std.pfr` part is not built; the patch as tried is `~/.cache/line07/x13wo8/w4-two-forms.patch` (not in the repository).

## X13-WO9: W4's rest, W7, W8 and the closing work (2026-12-25; base e1a5d3f87)

- **X13-WO8-PFR-FORMS** is closed by DECISION LINE08-X13-FREED-ROW (orchestrator, for the reviewer; R-1255). `units_v2/forms.without_void` resolves the void labels of all forms of a unit once, at compile; `label_rows` then knows nothing of them. A form without a void label, and one that takes no freed row, is returned as it is. The generator finds 0 failures for `std.pfr` in its five specification sets at all four patterns, without an exception.
- **X13-WO9-FLOWS** (R-1256). `v2_run_report.reverse_flows` gives S of a tank and of `std.pfr` with one reader, one constant 2e13. The amounts of a node are the inlets' plus N ξ, as the point's own, so the reader is right on a failed run too. A law without a reverse term is no longer evaluated for the notice. The text of `rate_beyond_resolution` says what to do for each unit.
- **X13-WO9-THIRD** (R-1257). The third start is a second `tried` of the same class in `v2_repropagation`: another fresh problem, the pass `_refilled`, the same exceptions. It runs also after a second start that was refused or never opened (`merged` then has no record to rename). `steady_state_not_found` tells how the tank's last march ended; a tank without feed in the third start keeps the second's.
- **X13-WO9-EMPTY** (R-1258). Where the empty tear is the whole outlet of the tank, its amounts say nothing of the extents: the march starts at ξ = 0. Else the least-squares ξ of "all feed is gone" would be the start (0.6125 for KC6 at 560 K in place of 0).
- **X13-WO9-PIN.** Cause: the source hashes of `units_v2/{compile,forms}.py` in `compiler_sha256` (0c438136 -> d44d603b); the module set is the same. With the source hashes and the module set of 170e08a4a all four PERF-2 samples give the certificates of 170e08a4a (f491d608, F5D 7a4eb1f9) and the same `x_sha256`; 17 of 17 v2 cases and 14 of 14 older `std.*` units are equal (U1). The registry digest moved for the two forms of `std.pfr` alone (f7965f91 -> ed27ac2e).
- **The guide** says where to give the hint. Its list "What is not available" still named kinetic reactors and kinetics in reaction sets; corrected.
- `_evidence_points` and `_declared_spec` moved from `v2_compiled_run.py` to `v2_run_report.py` unchanged: the first had passed 2000 lines of code (2010).

### Measured (TR09, one core)

| What | Number |
| --- | --- |
| Label rows of every unit in the coverage gate and in E-X13-7 but `std.pfr`, against e1a5d3f87 | equal: 14 and 10 forms with their specification sets |
| Control: a freed row lost at the end of its form | 4 tests fail, `test_a24_zero_flow[isothermal-T_R]` among them |
| A48 (PF5, N = 4) | not converged, notice given, S = 6.96e6 mol/s to 1 % |
| A49 (PF7) | converged, only `discretisation.R` fails, S = 7.05e3 mol/s to 1 %, no notice |
| Controls of A49 | V r_b of the reactor: the notice appears; order rule off: no check fails |
| A50 (560 K, 0.2 and 0.5; 600 K, 0.5); 640 K, 0.2 | VERIFIED after three solves; VERIFIED after two, one more composition |
| A50, tear on the mixed inlet, 560 K, 0.2 | not converged, `steady_state_not_found(R, flowsheet)` |
| A51 (RC1) | VERIFIED at the registered state |
| Control of A50: tears as discarded | 560 K, 0.2 fails |
| 35 cases without `std.pfr` against e1a5d3f87 under its source hashes, 12 of them converged at the second start | state, attempts, counters and certificate equal, bitwise |
| 10 cases of `std.pfr` | state, counters and checks equal, bitwise; the attempts name the new form |

### Open (design lane)

1. **X13-WO9-VID.** `U1~x[a][b]` parses since e9b7f174e, and a test of ADR 0065 D4 says it must not. ADR 0082 D3 allows the second index of `x` and `xi` as a decimal without leading zeros only; `material/vid.py` does not check that. Proposal: check it; the test stands. Not built: it moves the compiler pin, and U9 asks for one wide run after the last change of `src/`.

## X13-WO10: the node number of an id, and the closing run (2026-12-25; base d3feecd1e)

- **X13-WO10-VID** (R-1259). `material/vid.py` refuses an `x` or an `xi` whose second index is not `[1-9][0-9]*` (ADR 0082 D3). The upper bound K is not known there and is not checked. Every caller renders a node number from `str(k)`, k from 1, or `node_ids`; no rendered id changes.
- **X13-WO10-PIN.** Cause: the source hash of `material/vid.py` in `compiler_sha256` (d44d603b -> 0584013d). With the source hashes and the module set of 170e08a4a all four PERF-2 samples give the certificates of 170e08a4a (f491d608, F5D 7a4eb1f9) and the same `x_sha256`; 17 of 17 v2 cases and 14 of 14 older `std.*` units are equal (U1). `registry_builtin.py --check` is clean; the registry digest stays ed27ac2e.


**The nine generator checks that ended UNMET in X13-WO9** (`--affected 170e08a4a`; nothing was installed). Eight are not checks of this package: `c2_openidaes450_facts_v2`, `m06_w27_facts` (no `w27_archive`), `m06_w27_acquire` (no `w27_archive_file`), `m03_ipopt_inventory`, `m05_trsp_inventory` (no `nlp_env`), `s05_crosscheck` (no `iapws`), `s10_records_vetting` (no `cantera`), `x17_oracle` (no `chemicals`). The ninth, `x13_records_vetting` (no `cantera`), **is** a check of this package (X13.A38 to A40) and was not run here; `benchmarks/x13/{components.yaml,records-vetting.json}`, its two other record files and its script are unchanged since 7014f4f86, the commit that wrote its output.

## X13-WO11: the fixes of the review (2026-12-25; base ae85421c8)

Source: `docs/reviews/LINE08-X13-review.md`. Every finding held when built. Faults were put into a scratch clone or by a patch in the test.

- **M1** (R-1290, 0e587afdd). The row `isothermal.<unit>` of every isothermal `std.pfr`, with T or with the duty specified. Q is read as the outlet's enthalpy flow less the inlets', as V7 reads it; check (4) ties it to `Q[duty]`.
- **M2** (R-1291, fd2635572). As the reviewer proposed, with one condition more. DECISION X13-WO11-REST: the part of f that the least-squares step leaves has to be small too. Without it a constant rate (slope 0) counts as a rest, and `test_the_ends_of_a_march_without_a_steady_state` fails (`steady` for `exhausted`).
- **S1** (ee54ab873), **S2** (a0a12cb57): tests only. A foreign species in a claim is stopped by the binding (`state_point.R#rx`, cause `support`) before V3; the test puts it into the phase that V3 reads.
- **M3, S3, N6, S4** (R-1292, R-1293): text. DECISION LINE08-X13-S4: the words on a recorded reopening are struck, not built, since no reader needs the record.
- **Pins:** none moved. compiler 0584013d; PERF-2 F1 18f3bdbe, F5D a684656c, under the base's hashes f491d608 and 7a4eb1f9 as at 170e08a4a; registry ed27ac2e.

| Item | With the fix | Without |
| --- | --- | --- |
| M1, PF1, `iso` reads node 1, N = 4; 16 | FAILED by `isothermal.R` alone, 7680.3 W; 7744.8 W | VERIFIED |
| M1, PF1 right, N = 4; 16 | row passes, 5.8e-11 W, tolerance 5.5e-4 W | no row |
| M2, PF6 split in two at half k_ref, N = 8 | VERIFIED, PF6's extent to 3.1e-8 mol/s | `LinAlgError` |
| M2, two parallel irreversible reactions, N = 8 | `discretisation_unresolved(R, 8)`, as one gives | `LinAlgError` |
| M2, singular element, both `_newton` | `None`; `MarchError` | `LinAlgError` |
| S1, EQ3 without CO in S+ | the test asks that `reaction_support.R` alone fails | test fails when V3 ignores missing species |
| S1, argon 1e-9 mol/s in V3's phase | `reaction_support.R` and `conserved_balance.R.Ar` fail | test fails when V3 ignores foreign species |
| S2, one tank without the step cap | `steady` | `steps` |

**No state moved.** 36 reactor cases (method of X13-WO7) and the 81 runs that the tests of `std.cstr`, `std.pfr`, the second start, the claimed phase and the recycles (A17 to A51) make at both commits: state, outcome, counters, start, notices and checks equal to 9a934cc8a, bitwise, but for the new row, which passes in all.

**The fault class of M1 at the other three units** (T of the outlet specified, feed at 700 K, the point `rx` reads ĥ of the inlet; R-1294). They have no row `iso`; the outlet's T is a derived specification on S.

| Unit | T specified | Result | Failing checks |
| --- | --- | --- | --- |
| `std.gibbs_reactor` (EQ3) | 1000 K | CONVERGED, FAILED | `specification.t_out` (off by 300 K), `stream_point.S` (65 kW) |
| `std.equilibrium_reactor` (shift, CO 1, H2O 2) | 1000 K | CONVERGED, FAILED | `specification.t_out`, `stream_point.S` |
| `std.cstr` (KC1's law, V 0.003 m³, hint at its solution) | 800 K | CONVERGED, FAILED | `stream_point.S` |
| `std.cstr`, V 0.3 m³, rates taken at T + 5 K | 800 K | CONVERGED, FAILED | `rate.R.r1` |

With V 0.3 m³ the first fault does not converge at `std.cstr`. No unit but `std.pfr` has the gap: its nodes are not the source of S.

## X13-CLOSE: the close of the package (2026-12-25; base 24447c857)

- **Merge.** `main` (75d96e9a9) was already an ancestor of 24447c857. `wp/D08-T07` (2c9760235) merged; the one conflict was `docs/decision-register.md`, both sides kept in number order. No conflict in `src/`.
- **Pins moved by the merge: none.** The merge changes no file of `src/`. `t07_reference.py --check` exits 0, and the 12 generator checks due since 24447c857 pass (`scripts/generator_checks.py --affected 24447c857`).
- **Pins the support rows moved.** The four rows L-X13-1 to L-X13-4 need catalogue entries: `msg_catalogue.py sync-limitations` and `doc_pages.py` (four stubs, `complete: false`), which moves the catalogue's sha256 (ed3ac737 -> f3b89d8d) in two `message_entry` fixtures, re-taken by `t07_schema_fixtures.py --write`.

## X13-CLOSE2-PIN (2026-12-26)

- Cause: the source hash of `units_v2/manifest.py` in `compiler_sha256` (0584013d -> 3af63d52), changed by e5c4f1535 (F7-REVIEW-A, A1). The commit missed the two pins; the prepush at 9d52bdc7f found them. At a71357ffa, whose `src/` and `schemas/` differ in that one file only, both pins held. PERF-2: F1 27f83535, F5D 132d9c7f; `x_sha256` equal on all four samples, F4 unmoved.

## X13-WO12: the splitter's part in the third start (W9), and the rehearsal of other platforms (2026-12-26; base 7a745f5cb; R-1342)

**W9** (X13-rulings 14). `v2_repropagation.parted_states`: in the third start, and only there, a splitter gives each branch φ of its inlet's amounts, at the inlet's ĥ and P.

- FINDING, other units whose start copies one inlet to several outlets: none. Read from the 18 `std` manifests and from the start's branches: `copy_inlet` is `std.valve`'s (one outlet) and `std.splitter`'s; `std.flash` and `std.decanter` start from their routed phases, `std.component_separator` from its split rows; every other unit has at most one outlet.
- DECISION X13-WO12-STATE: the third start is a state of its problem (`V2Problem.refilling`, set by `_refilled`), as `settling` is, not an argument through three functions as the ruling sketched: that argument raised the file's debt from 31 to 35. The copy branch stays as it was. Reversible: commit 580ce02a0.
- `compiler_sha256` does not cover the two files. No pin moved.

MEASURED, the third solve alone, unperturbed and under 40 seeds of the rehearsal's library; solves that fail, of 41:

| Kernel, start | 560 K, 0.2 | 560 K, 0.5 | 600 K, 0.5 |
| --- | --- | --- | --- |
| Haswell, whole outlet copied | 13 | 14 | 11 |
| Nehalem, whole outlet copied | 14 | 13 | 11 |
| Haswell and Nehalem, parts (W9) | 0 | 0 | 0 |

With the parts every one of the 246 solves takes 1 iteration; without them up to 15. Least singular value at the start (rows, then columns, scaled to largest entry 1): 2.1e-17, 1.1e-16 and 6.8e-17 with the whole outlet, 2.8e-8 at 560 K, 0.5 and at 600 K with the parts. The counts differ from ruling 14's (8, 9, 10; 7, 8, 10), which used another choice of the moved results.

MEASURED, identity: the 143 runs that `tests/x13` made through `run_v2_compiled` at 7a745f5cb, against the same at 580ce02a0: x, outcome, counters, certificate and state documents and notices are bitwise equal in 139, among them A42, A50 (c), (d) and its control, A51 and all runs that end at the first or the second start. The 4 others are the third starts of A50 (a) (three) and (b): VERIFIED before and after.

**The rehearsal**, `scripts/platform_rehearsal.py --seed n -- <pytest arguments>`.

- DECISION X13-WO12-REHEARSAL: 0, 1, infinities, nan and subnormal results stay, since every library gives exp(0) = 1 and log(1) = 0 exactly. A `bitwise_baseline` node is left out, as on a platform where its bits were not recorded (X07a ruling P2); `tests/x13` and `tests/f7` have none.
- Reached: `exp` and `log` of `math` and `numpy`, from Python in the test process. Not reached: other functions (`expm1`, `log1p`, `log10`, `pow`), CasADi's compiled functions, the C++ kernels, CoolProp, SciPy, OpenBLAS (its kernel is chosen by `OPENBLAS_CORETYPE`), and processes that a test starts.

| Run | `tests/x13` passed, failed | `tests/f7` passed, failed | Failed |
| --- | --- | --- | --- |
| seed 1, Haswell | 515, 1 | 324, 0 | A25's control [0.99] |
| seed 2, Haswell | 516, 0 | 324, 0 | |
| seed 3, Haswell | 515, 1 | 324, 0 | A34 |
| seed 1, Nehalem | 515, 1 | 324, 0 | A18 [1e6 m³] |

No failure is an exact pin of the reference platform, so nothing was repaired. The three are open, and their assertions are unchanged:

- FINDING X13-WO12-KC2 (a run that does not converge). KC2 at 1e6 m³, `test_a18_kc2_tends_to_the_equilibrium[1000000.0]` and `test_a25_a_solver_with_a_wrong_equilibrium_constant_fails_v6`, assert CONVERGED. Of 20 seeds, LINE_SEARCH_FAILED in: A18 0 on Haswell and 2 on Nehalem; A25 [1.01] 0 and 1; A25 [0.99] 1 and 0. The largest residual left is 1.35e-9 to 2.81e-9 against the rate row's 1e-9 (one ulp of ĥ moves that row by 3.1e-9, ruling 2); in A18 the extent is right to 1.3e-15 mol/s. Ruling 13 read A18 as "stay" from 20 values of k_ref on Haswell. *Proposed default:* as at 1e7 m³, assert the extent, the notice and "not VERIFIED", and take the outcome from CONVERGED or LINE_SEARCH_FAILED; A25 at a smaller volume.
- FINDING X13-WO12-A34 (a registered number that rounding decides). `test_a34_accuracy_and_the_floor_of_the_split` expects the exit `newton` at a stopping tolerance of 0. A state whose potentials round to exact equality meets 0 and is returned: under 21 of 41 seeds (0 to 40) one of VL2, VL3, VL4 does (accuracy 0 to 6.3e-16), EQ5 and TP3 under none. The test already leaves EQ3 and VL1 out for this reason. Ruling 13 read it as "a limit that nothing can meet"; 0 is met. *Proposed default:* a negative tolerance, which no state meets, if the controls admit it.
- FINDING X13-WO12-HELD-BASES (not of rounding). `tests/f7/test_held_bases.py` does not import when it runs alone: `probe_units` is in `tests/f6`, which the file does not put on the path; it passes in one process with files that do. Its row above is with `tests/f6` on the path. Left to F7's branch, which works on these files.

## X13-WO13: the verifier's march takes the all-hot solution (2026-12-28; base 5004e8157; R-1441)

Order: `docs/briefs/LINE08-X13-WO13.md`; authority: X13-rulings 13, *Default*, and 15 (X13-TWO-NOTICES).

**The fault, shown first** (commit af5fac4b3). A Newton start with stage 1 at 0.1 mol/s beyond the element's beginning and stages 2 and 3 at the far state puts the last element of the grids 4 and 8 on C. With N = 2, k_ref 0.1548828, 260 kJ/mol V7 passes the outlet 0.93237231: order 1.04354, ε 8.8167e-7 below 9.3237e-7. The outlets are the registered ones to 1e-12.

**The repair** (`_March._all_hot`).

- *Stage 3 hot:* |ξ_3 − ξ_2| below 1e-3 of |ξ_3 − x|, the element's change (largest over the reactions), and that change above 1e-6 of ξ_3. Measured, one reaction: at most 1.8e-6 where hot; at least 0.36 elsewhere from 260 kJ/mol, and 2.2e-3 in the scan with 120 kJ/mol. At 120 kJ/mol an ignition is mild and the numbers come close to the limit, but the false outlets there have ε at least 1.1e4 times its limit.
- *Another solution:* stage 1 differs by more than the same 1e-3 of the change. Same solution: 5e-15 mol/s at most; another one: 0.7. If stage 1 is hot already, nothing is solved again.
- DECISION X13-WO13-START: the second solve starts with all stages at the element's own stage 3, not at `_spent`'s state as the ruling and the brief say. Both give the same solution (3e-15 mol/s in the scan of one reaction, 2e-14 with two). `_spent` costs 0.5 to 20 s, this 0.1 s; and with a second reaction not yet ended the far state is the end of both reactions, which leads to another solution (0.80 mol/s apart, consecutive, k 1e-2). Reversible: one line.
- FINDING: an element before the ignition has an ignited solution too (PF5, all elements), so a second solve without the test of stage 3 would make false ignitions.

**What moved.** Nothing: value, order, outcome and the two marches' outlets of 16 checks (PF1 at N = 1 to 16, PF2 at 2 to 16, PF3 to PF7, PF6 as two halves, the served example) are equal bit for bit. PF5 through the service does not converge, so V7 has no row there. Time of the check, s, before and after:

| | PF1, 16 | PF2, 16 | PF3 | PF4 | PF5 | PF6 | PF7 | example |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| before | 4.94 | 5.97 | 11.11 | 3.05 | 12.48 | 4.67 | 17.16 | 2.90 |
| after | 5.01 | 5.94 | 11.28 | 2.94 | 12.47 | 4.70 | 16.91 | 2.86 |

**A36, A48, A49.** The verifier's grids of 8 and 16 cannot be C any more. A36 (its own march gives N = 4 too): HHH alone. A49 (the solver's outlet): HHH or CHH. A48 asserts no end of the eight and stays as it is.

**The scan** (`python -m benchmarks.x13.two_outlets`, result beside it; every igniting element is put on C first). The order is counted where ε is below its limit; elsewhere ε fails the outlet.

| | Marches | Wrong outlets | of these ε below its limit | Marches with a wrong end that passes, before | after | Largest order after, HHH and CHH |
| --- | --- | --- | --- | --- | --- | --- |
| X13-spec 3.3 (120, 300 kJ/mol) | 66 | 59 | 21 | 0 | 0 | −0.967, 0.469 |
| 260 to 350 kJ/mol, k_ref 0.95 to 0.9995 of ignition | 84 | 77 | 54 | 9 | 0 | −0.962, 0.472 |

Where a wrong end has an order of 1 or more, ε is at least 1.7e4 times its limit. The 9 are ends HCC at 260 and 275 kJ/mol, order 1.002 to 1.037. The ruling's 26 of 84 is another choice of k_ref, which is not in the repository.

**Two reactions** (the shift at 0.999 of its ignition, 260 and 300 kJ/mol, with a second one; every outlet is wrong). The claim of the ruling does not hold.

| Second reaction, k(500 K) | Marches | ε below its limit | Marches with a wrong end that passes, before | Wrong ends that pass, after |
| --- | --- | --- | --- | --- |
| parallel, the shift again at 60 kJ/mol, 1e-4 to 1e-2 | 18 | 0 | 0 | 0 |
| consecutive, methanation at 120 kJ/mol, 1e-7 to 1 | 30 | 7 | 5 | **4** |

The 4 are at 300 kJ/mol: HHH at k 1e-7 (N = 1 and 2; order 1.148, 1.040) and 1e-6 (N = 4; 1.162), CHH at 1e-7 (N = 4; 1.219). The limit 1e-3 of "hot" separates nothing with a second reaction of k 1e-2 or 1, whose own extent moves between stages 2 and 3 (8.6e-4 and 1.01e-3 are the nearest numbers); stage 1 can stay cold there, and ε is 990 times its limit or more.

- FINDING X13-V7-SLOW-SECOND (**open, a design question; the order's stop**). *Smallest case:* the shift at k(500 K) 0.140676 (0.999 of its ignition), 300 kJ/mol; methanation at k(500 K) 3e-8, 120 kJ/mol, orders CO 1, H2 3; feed CO 1, H2O 3, H2 0.05, CH4 0.01 mol/s at 500 K and 1 bar, 1 m³, N = 1. V7 passes: ε 0.100 of its limit, order 1.070; the outlet has 0.931 mol/s of CO converted, the reactor 0.205. *Why:* the slow reaction moves by 9.3e-8, 4.6e-8, 2.3e-8 mol/s on the three grids, in proportion to the hot length V/N; that is a difference of order 1, larger than the one of order −1 of the ignited reaction. The repair does not touch it: all stages are hot. At N = 1, 2 and 4 the scan finds such a k.
  *Through the service*, the feed and volume times 1e-3 and 1e-4, N = 1 and 2: V7 passes in 4 runs of 4 and no check fails; the certificate was UNVERIFIED each time (at 1e-4 the regularity is RANK_DEFICIENT), never VERIFIED. That is not a protection by design.
  *Proposal:* V7 also fails where the last element of the finest march ignites (stage 3 hot, stage 1 or the element's beginning not), since then no grid shows that the ignition lies before the outlet. PF6, which ignites inside the reactor, would keep its verdict. To decide it: whether a false ignition can lie one element earlier at 4N, and what a right reactor that ignites in its last element is told.
  Registered as a strict `xfail`, `test_a_slow_second_reaction_does_not_hide_a_false_outlet`.
- FINDING X13-V7-NO-INTERMEDIATE: with reactions in series and neither the intermediate nor the last product in the feed (H2 and CH4 both 0) the check's march fails at the inlet ("a stage has a negative amount"): the difference quotient of the second extent has a negative amount on both sides. V7 is then `unsupported` and the run cannot be VERIFIED. Seen with the check's march alone, not through the service; it was so before this order; not repaired.

**X13-TWO-NOTICES.** `steady_state_not_found(<unit>, flowsheet)` is left out for a tank that `rate_beyond_resolution` names; the other reasons and the other tanks keep theirs. No notice is reworded. L-X13-3 (source: `benchmarks/t08/support_envelope.yaml`): the run "can then end UNVERIFIED ... or fail, in both cases with a right state"; its three derived files are written by their generators.

**Pins.** The hash of the message catalogue in the two `message_entry` fixtures moved with L-X13-3's text, 6d6ba1e0 to 37c4121c; written by `scripts/t07_schema_fixtures.py --write` in a commit of their own.

| Gate | Result |
| --- | --- |
| Repair taken out | the two tests of `test_the_check_s_marches_take_the_all_hot_solution` fail |
| 114 test files (`tests/x13`, surface suites, files that name a changed file), by exit code | 113 at 0; `test_t07_w5e_application_results.py` failed on the pin above and passes with it (61) |
| Rehearsal, seeds 0 to 4 on Haswell and Nehalem, the tests of this order (23) | 10 runs of 10 pass |
| Changed test files in the default environment | 66 passed, 1 skipped, 1 xfailed |
| F0 | PASS, M1 to M9 |
| ruff check and format; mypy | clean; 666 files |
| `generator_checks.py --affected 5004e8157` | 31 PASS; `wo_ledger` fails, for merges without a row |
| `codehealth diff --base 5004e8157` | debt 5.00 to 5.00 |

**Not verified.** Windows, macOS and ARM themselves. More than two reactions, isothermal reactors, and N above 4 in the scan. That no run through the service can be VERIFIED at an outlet of X13-V7-SLOW-SECOND.

## X13-WO20: V7 follows a jump of its march (2026-12-28; base 8fe49bdf0; R-1447)

Order: `docs/briefs/LINE08-X13-WO20.md`; authority: X13-rulings 16 (W10) and `docs/reviews/LINE08-X13-check3.md`.

**Built** in `verify/plug_flow_check.py`.

- *The rule.* `_March.outlet` notes its first element that jumps and the state before it, so the 4N march is not made twice. `estimated` is the row by ε and the order. Only where it passes and an element jumps, `_March.divided` marches on; it starts Newton's steps at the step's own beginning alone, without `_spent` and `_all_hot`. The outlets of all added marches are those of the prototype bit for bit (the 6 `ends` and 16 `controls` of `resolved_march.json`).
- *The slope.* `_shifted` gives differences. Where neither side is allowed, both states are taken with every amount raised by 2 size max|ν|.
- *The words.* The two reasons of ruling 16, the action of `discretisation_unresolved`, L-X13-4 with the balance in a user's words.

**A number of the ruling that the build does not give.** Ruling 16 and A55 say that the reason of X13-V7-PLACE names 6.8e-4 mol/s. The rule takes the largest over the reactions, and that is the first extent's, 7.9e-4 (0.921255 against 0.922045); 6.8e-4 is the second's (0.008326 against 0.007644). The ruling's own ratio, 1142 times the limit, belongs to 7.9e-4. DECISION X13-WO20-DISTANCE: the reason names the largest, 0.00079 -> as the rule judges. Alternative: the extent with the largest relative distance. Reversible: one line.

**What moved.** Nothing on the 16 controls: value, order, outcome, reason and the two marches' outlets are equal bit for bit. PF6 has its added march, from element 11 of 32. Time of the check, s, process time, before and after:

| | PF1, 16 | PF2, 16 | PF3 | PF4 | PF5 | PF6 | PF6, two halves | PF7 | example |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| before | 4.78 | 5.78 | 10.79 | 2.83 | 12.04 | 4.57 | 5.26 | 16.66 | 2.73 |
| after | 4.80 | 5.72 | 10.76 | 2.84 | 12.05 | 8.22 | 9.51 | 16.56 | 2.73 |

**A53 to A59** (`tests/x13/test_x13_jump_rule.py`): all pass. A53's largest shift is 3.7e-5 on the prototype's grid of steps, within 3 % of the review's 3.8e-5. A54: at N = 4 with methanation 1e-7 the check's own outlet fails on the order as before, and the solver's end CHH on the rule. The registered `xfail` of X13-V7-SLOW-SECOND is A54's first case and passes. FINDING X13-V7-BALANCE has a strict `xfail` on the first row of the review's table.

**Controls,** each planted in a separate worktree and taken out.

| Planted | Result |
| --- | --- |
| the rule out | 7 of the 8 tests of A54 and A55 fail; the eighth is the case that the order fails |
| the last step of 1/1024 out | 5 of the 6 tests of A54 fail: the end is still refused, but for another reason |
| the misfit read at the element's end | 8 of 9 fail, with the test of the misfit itself |
| `_shifted` as it was | both tests of A59 fail; the run is UNVERIFIED |

A first form of the third control (the end's weights against the state at the beginning) makes every step jump, and its march took too long to finish; it was stopped.

**A measurement for the design lane** (`benchmarks/x13/growth_per_element.py`, `.json`; no verdict reads it). The growth of an element is its length times the largest real part of an eigenvalue of V dr/dx along the energy balance, at its stages; only elements that do not jump count. The pole of the scheme's growth factor is 3.64.

| Group | Cases, V7 passes | Largest growth of an element, the three grids, where V7 passes | The same, all cases | Largest on the 4N grid, all cases | Sum over the reactor (4N), all cases | Where the largest lies |
| --- | --- | --- | --- | --- | --- | --- |
| the balance cases (N = 1, 2) | 3, 3 | 58.95 to 67.5 | the same | 14.74 to 16.88 | 65.2 to 111 | the last element; N = 1: the only one |
| the 16 controls | 16, 8 | −0.094 to 0.550 | −0.75 to 0.550 | −0.75 to 0.518 | 0 to 2.16 | PF6: the inlet at N, z = 0.28 at 4N, before the ignition |
| consecutive (N = 8): the scan of ruling 16 and the shift at 1.3 | 32, 4 | 0.498 to 0.644 | 0.482 to 0.644 | 0.293 to 0.644 | 2.39 to 2.97 | the elements before the ignition |
| cooled, away from the balance | 20, 15 | 0.123 to 0.583 | 0.123 to 0.615 | 0.031 to 0.583 | 0.57 to 3.83 | the inlet where the duty is above the balance, else before the ignition or at the outlet |

One number separates them here. The largest growth is at most 0.644 in every case that is not at the balance, 5.6 times below 3.64, and at least 58.9 at the balance, 16 times above it. On the 4N grid alone it is at least 14.7, 4.0 times above. The sum separates too, 3.83 against 65.2, but its margin has no pole to be read against.
*Limits:* three balance cases, all of one reaction and of N = 1 and 2; the right ones have N of 8 or more where V7 passes. The 20 cooled reactors are methanation at 80, 120 and 300 kJ/mol with 0.25, 0.5, 0.75, 1.5 and 2 times the balancing duty (N = 8, growth 1 per reactor length at the inlet) and the five of ruling 16 with −300 W (N = 16). Between 0.75 and 1.5 times the balance nothing was measured. A first choice of the 15, in an excess of H2, had no march in 12 of them and was replaced. No rule is proposed.

**Not changed, seen:** `docs-site/guide/generic-units.md` says that the check fails "with the number to try"; the two new reasons name no number.

- FINDING X13-V7-PLACE-ROUNDING (seen in the rehearsal, seed 2 on Nehalem). In X13-V7-PLACE the igniting element of the grid of 16 can end with stage 1 cold. `_all_hot` leaves it: with a second reaction of k 1e-2 stages 2 and 3 differ by about 1.04e-3 of the change, just above its limit of 1e-3 (X13-WO13 says that this limit separates nothing there). The order is then −0.000 and V7 refuses the outlet before the rule is asked. The wrong outlet is refused either way, for another reason. A right outlet of such a reactor could be refused by the same rounding; not looked for. The test of A55 allows both reasons and judges the rule on the all-hot outlets. No limit is changed.

| Gate | Result |
| --- | --- |
| 122 test files (`tests/x13`, surface suites, files that name a changed file), by exit code, at f729b4ce5 | 122 at 0 |
| Rehearsal, seeds 0 to 4 on Haswell and Nehalem, the new test file | first form: 9 of 10, seed 2 on Nehalem fails (the finding above). Second form: 9 of 10, the same seed, by a fault of the test's own spy. Final form: seed 2 on Nehalem, 0 on Haswell and 1 on Nehalem pass; the other seven were not repeated after the last change, which is one assertion on the path that only seed 2 takes |
| Seeds 5 to 10 on both, the tests of false outlets and the `xfail` | 12 of 12 pass (second form) |
| The new test file here and in the default environment | 28 passed, 1 xfailed in each (second form; A55 again in the final form) |
| F0 | PASS, M1 to M9; no corpus case moves |
| ruff check and format; mypy | clean; 669 files |
| `generator_checks.py --affected 90fa287b0` | 31 PASS; `wo_ledger` fails, for a merge without a row |
| `codehealth diff --base 90fa287b0` | debt 2.00 to 2.00, 0 failures |

**Not verified.** Windows, macOS and ARM themselves. The balance through the service. The growth between 0.75 and 1.5 times the balancing duty, and right reactors at N below 8.

## X13-WO21: rounding no longer stops V7's added march (2026-12-29; base ba692bf41; R-1447)

Order: `docs/briefs/LINE08-X13-WO21.md`; authority: `docs/reviews/LINE08-X13-review2.md`, findings 1, 3 and 4.

**Built** in `verify/plug_flow_check.py`.

- *The amount.* `stage` reads an amount from -1e-15 of the largest feed up to 0 as 0 (`_TRACE`); below that it refuses as before. All marches of the check use `stage`, so the 2N and 4N marches have it too.
- *The step.* `shrinks` is at least 0.1, and the guard on h is read after every step.
- *The message:* "a march in shorter steps found no solution from element n of the g of the finest grid on"; n is the element where the march stopped, not the one where it began.

**The two causes are apart.** The review says that the first repair alone makes all five of `SERIES` pass. With the guard after every step that is not so: without the bound on `shrinks` 620 K and 682 K stop. There the first step is refused 6 and 9 times because Newton's steps do not converge in it, not for an amount, and the old rule then shortened every later step by all of it.

**The larger scan** (600 series reactors of `crash2.py`, seed 1, cheap method; one line per reactor). The first element of the 4N march jumps in 572. The added march from the inlet:

| | outlet | gave up | crash |
| --- | --- | --- | --- |
| before | 558 | 10 | 1 |
| after | 569 | 0 | 0 |

(The other 3 have no march with N elements, before or after.) No exception, and no "found no solution". The check itself, on all 597 with a march: pass 546 -> 560, `unsupported` 25 -> 13, crash 1 -> 0, fail 25 -> 24. No pass became anything else, and each pass is within ε's limit of the march from the inlet. Verdicts or reasons that differ:

| Reactors (index) | Before -> after | Cause |
| --- | --- | --- |
| 40, 80, 97, 171, 327, 360, 393, 446, 475, 584 | gave up -> pass | finding 1 |
| 423 | crash -> pass | finding 1 |
| 274, 427 | `unsupported`, no solution in a march with 2N or 4N elements -> pass | the same rounding in `element` |
| 460 | fail, ε 1.13 mol/s -> pass | the same: Newton's first try was refused, and the start from far downstream gave a false ignition on the finer grids. The extent, 0.0426, is that of the march from the inlet |
| 391, 397 | fail by the jump -> fail by the order | the finer grids take the other solution; the outlet is wrong in both |

*The 13 that stay `unsupported`, and the 3 without a march, are not rounding.* In each the march with N, 2N or 4N elements stops, not the added one. Newton's last move asks for an amount from -1e-8 to -3.5 mol/s, over 1e6 times the tolerance; with amounts down to -1e-6 of the feed admitted, either the march still fails or its solution has an amount of -1e-8 to -6e-7 of the feed: the scheme's own negative stage.

*The claimed outlet of this scan is the check's own march with N elements, and it changed by rounding in 77 of the 597:* an element that ignites can take its other solution. For the solver nothing changes. **The crash was never seen on the registered method;** the scan is on the cheap one.

**The words: where the review's proposal was not true.**

- *Reason 1.* "The elements place this jump wrongly" is false where the jump is at the inlet and only the split between two reactions is wrong. Now: "do not resolve this jump, or make one that the reactor does not have".
- *Action.* "Use more elements" is not a help for two reactions that compete at the inlet: of four such reactors (cheap method) none passes with 4, 16 or up to 64 times N (at most 64 elements), and all four pass with a feed 60 or 120 K colder, one of them with 8 elements for 2. For the reaction that speeds itself up both help (X13-V7-AUTOCATALYTIC, registered: at N = 16 and 64 the extent is right to 0.3 % and the check asks for 81 elements; 40 K colder it passes at N = 1). The text gives each cause its own cure.
- *Guide.* A number of elements is also given where the composition jumps, if ε or the order fails; the place and the distance only where they pass; and the third reason, the ignition at the outlet, was missing.
- *L-X13-4:* as proposed; repeated on the first balance case with the duty moved by -1, 0.2 and 5 %: the check fails in all three, and the extent moves by at most 5.1 %.

**Tests.** `SERIES`; the tolerance itself; ten planted refusals; steps that only shrink; the shift by two rate laws, N = 2, 10.3 times ε's limit; A55's rule path asserts that ε passed.

**Controls,** in a separate worktree, on the tests of rounding, A54, A55 and the new ones (12):

| Planted | Result |
| --- | --- |
| the tolerance at 0 | 2 fail: `SERIES` 475 K, the test of the tolerance |
| the bound on `shrinks` out | 3 fail: `SERIES` 620 K and 682 K, the ten refusals |
| the distance allowed 1000 times ε's limit | 1 fails: the new case at 10.3 times |
| the guard read after a refused step only | the test of shrinking steps fails |

**What moved.** Nothing on the 16 controls: value, order, outcome, reason and the marches' outlets are equal bit for bit, the added marches of PF6 included.

**Merge of main (64b9817ef), ca05f69d0.** Three conflicts, those of the brief. Pin re-taken: the catalogue's hash in the two `message_entry` fixtures, because the merged catalogue has this branch's action and L-X13-4 and main's limitations. The registry digest did not move.

| Gate, at d888c070a (only this log is newer) | Result |
| --- | --- |
| 167 test files (`tests/x13`, the surface suites, files that the merge or the pins touch), by exit code | 165 at 0; `test_m02_pymrm_env.py` and `test_m03_nlp_greybox.py` select no test in the default environment (exit 5) |
| A53 to A59 | pass (37 passed, 1 xfailed: X13-V7-BALANCE) |
| F0 | PASS, M1 to M9 |
| ruff check and format; mypy; `registry_builtin.py --check` | clean; 675 files; clean |
| `generator_checks.py --affected 5004e8157` | 115 PASS, 0 FAIL, 9 UNMET of 124 |
| `codehealth diff --base main` | debt 5.00 to 5.00, 0 failures |

**Not verified.** The crash on the registered method; Windows, macOS and ARM; the rehearsal of other BLAS kernels; the two test files that select nothing here.

## W3-VCKEY: the InChIKey of vinyl chloride (2026-12-30; base e290d5aed, branch wp/CH08; R-1463, closes the finding of R-1179)

- **The key.** RDKit 2026.09.3 in a scratch environment gives BZHJMEDXRYGGRV-UHFFFAOYSA-N for the file's InChI of VC, as `inchikey` of `x13_records_vetting.py` does. The other four keys of the file (C2H4, Cl2, EDC, HCl) follow from their InChIs by both.
- **DECISION W3-VCKEY-1.** The vetting compared the key with CoolProp's `INCHI_KEY`, which is the wrong one. -> `inchikey_of_inchi` takes its place, as X13-spec 13.5 says; still twelve equalities. The InChI itself is still compared with CoolProp's. With the old key the vetting now fails for VC alone.
- **DECISION W3-VCKEY-2.** The rights row `legacy.w3` is kept by hand and names the source by a digest that holds the file's. -> only `source_sha256` is moved (2cdcf253 -> 8a01bd5e); assessment, conditions, basis, who and when are as before, since the terms did not change. Alternative: a second row; `seed_problems` refuses the stale one.

| What moved | From -> to | Why |
| --- | --- | --- |
| `benchmarks/w3/components.yaml` | 361dccee -> 2551508e | the key |
| the five records of profile `w3` | C2H4 e0deaeb6 -> 6aed1e7c; Cl2 a1cd2c3e -> 00e831d2; EDC 55dbd8e0 -> db058f3d; VC 609b5cfe -> c919e720; HCl fb2c3a0e -> 01f24b23 | each names the file's digest in its `sources`; VC has the key too |
| `records/legacy_index.json`, `records-vetting.json`, `rights-register.json` | those digests | they hold the file's or the records' |
| W3's revision and change sets (case, HR, PB), `coverage-bases.yaml`, `vcm_case.py`, two test files | the five record digests | they name the records |

- **Not moved.** The tables and the digest of the registry (`registry_builtin.py --write` changed nothing); F0 (PASS on M1 to M9); `release/`.
- **No number moves.** The seven W3 cases (the VCM flowsheet, HR, PB-A to PB-E) committed and solved by the CLI before and after, 149 JSON documents each: all 7590 numbers are equal except the 7 elapsed times; 602 strings differ in a digest only; the rest are the start times and the key itself. All CONVERGED.
- **Old projects.** A project keeps its own copies of its records, so it still solves (run: the HR project made before the change, CONVERGED). A document that names the old digests in a new project is committed but validates INVALID, and `solve` refuses it (`revision_not_ready`; run). The file is not in the wheel.
