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

(h, P), derivatives of `rx`, A10 to A25, A28 to A30, A32, A36; the notices and refusals of section 5 (`underflowed` and `conservative` are ready for them).
IS1 from two slots (not a registered start at E = 1) takes 119 steps; the oracle ends in `steps`.
