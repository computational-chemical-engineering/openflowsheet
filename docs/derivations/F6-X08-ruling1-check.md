# F6-X08 ruling 1 check: the singular warm start (independent derivation check)

`derivation-checker`, 2026-12-07. Brief `docs/briefs/LINE07-X08-R1-check.md`. Claim: §1 of
`docs/derivations/F6-X08-batch-rulings.md` (lines 14-107). Read: sheet `F6-std-seed.md` §3, §4.3-4.10, §5;
ADR 0065 D7, D8 and the code and tests on `wp/X08` at 403794cc (read only). Tags: (D) derived, (M) measured,
(E) estimate.

## Verdict: holds with amendments

The rank argument is right, per unit, at every dormancy pattern, under both readings of "pattern" (mole rows
holding or not). Step 0's prediction is met in its failure set. The outlet trigger leaves every per-unit block
regular, changes no form at a pattern whose mole rows hold, and turns FB-04's singular warm start into a
two-attempt solve to the cold root. The amendments fix one wording of the prediction, the scope of the "labelled
iff dormant" sentence (7-1, 7-2, check 1'), and the D7 exposure statement (open question 3). They also record a
flowsheet-level label cycle that neither trigger rule removes. None of them changes the ruling's mechanism.

## Re-derivation (done before reading §1's argument)

1. (D) Columns and rows. A connection S carries (n_S, ĥ_S, P_S). The producer of S fixes ĥ_S with one row: a
   balance with coefficient -ṁ_S (heater `htr_energy`, machine `mch_energy`, mixer `mix_energy`, flash
   `fls_h_<port>`, a T-form feed), the C3 X-form row (+ṁ_S), a copy (valve, splitter: coefficient 1), or
   `ĥ - ĥ_spec` (h_mass feed). Every other entry in ĥ_S's column is in the consumer: +ṁ_S in its balance, 0 from
   a point with amounts n_S when n_S = +0.0 (C4), or -1 in a consumer copy or label row. That row is the
   matching row of the consumer's own target, so it cannot be ĥ_S's pivot as well.
2. (D) So with a balance or X-form producer, ĥ_S has no pivot exactly when ṁ_S = 0, and ṁ_S = Σ M_c n_S,c with
   M_c > 0 vanishes exactly when every amount is +0.0 (a nonnegative sum is +0.0 only if each term is). This
   holds whatever the inlets carry. The fix is a label row on ĥ_S that replaces S's producer row: the outlet
   trigger. A copy producer never loses its pivot.
3. (D) The swap removes only rows that are no longer needed. With duty or work fixed (Q pin, `mch_work`), the
   balance pins ĥ_O, and it is the balance that leaves. With an X-form spec, the X-form row pins ĥ_O and the
   balance pins Q. C5 swaps the X-form row and the balance then pins Q (= -ṁ_I ĥ_I at a start: regular, if
   unphysical). `tie_isen_s`, `mch_work` and `mch_p` keep their pivots (x[isen_s], W, P_O) at any outlet state.
4. (D) Per unit under (a), the inlet trigger: singular at every pattern with an inlet flowing and the outlet
   dormant, for the heater (both modes), the machines and the mixer, and nowhere else. At (inlet dormant,
   outlet flowing) the block is regular, but a flowing outlet is labelled.
   Under (b), the outlet trigger: regular at all 2^k patterns, and a form unit's outlet is labelled iff it is
   dormant. The flash ĥ_D's coefficient is ṁ_D = Σ inlets, so the inlet trigger is its own-port trigger. Its
   outlet forms already read their own connections (`forms.selected`, `port_dormant`).
5. (D) At a pattern where the unit's mole rows hold **bitwise**, outlet-dormant ⇔ all-inlets-dormant, so (a) and
   (b) select the same forms. A tolerance-converged root does not give this by itself; see item C5 below.
6. (D) Chains. Mole rows are linear, so a full step (or any α > 0) makes every lagging outlet flow at once. The
   flipped forms all disagree with the first trial together: one restart.

This agrees with §1 on every point. §1 states item 5's "bitwise" only implicitly (open question 3).

## Counterexamples tried

| # | Attempt | Outcome |
| --- | --- | --- |
| C1 | A pattern regular under (a) that (b) makes singular, any `std.*` unit, any set | none: 156 patterns × sets, 0 failures under (b) (M, F1) |
| C2 | A converged root (mole rows hold) whose forms or Jacobian (b) changes | none: 64 such patterns give identical lines under (a) and (b), including smin (M, F1). FB-04 roots: same signature (M, F2, F3) |
| C3 | An ambiguous "port of the connection it labels": splitter (no form, copies), flash (ĥ_D: inlet port = drum amounts; outlets: own port), mixer (label targets its one outlet) | not ambiguous for `std.*` (D). Wording gap: a port of **several** outlet connections is dormant only when all are, so 7-1's "exactly when the connection is dormant" holds only for one-connection ports. `compile._label_target` already refuses the others (amendment A2) |
| C4 | Copy units and the h_mass feed against 7-1/7-2's "labelled iff dormant" | the sentence fails literally: a dormant valve or splitter outlet, or an h_mass feed, carries no label (its row is regular without one). Check 1' as written would fail them (A2, A3) |
| C5 | D7 `+0.0` premise (open question 3) | FB-04 lands exact in both directions (M, F2, F3). "No new exposure" is not exact: a connection into a unit with no form (a sink, a released port, FB-04's S2) is read by no trigger under (a) and is read under (b). Toy LU of a mixer mole row with both inlets switched off: 0/10 000 residues from bitwise-consistent starts, 2 511/10 000 (≤ 4.4e-16) from starts one ulp off (M, F4). Where a root is not bitwise, (a) and (b) can select differently. This was already a D7 hazard; (b) moves it, it does not create it (A4) |
| C6 | A flowsheet-level cycle: recycle loop mixer → heater → valve(P_spec) → splitter → recycle, mixer inlets [R, F] | full Jacobian rank 18/19 at the dormant root **and** at the warm start (F flowing, loop dormant), under (a) **and** (b). The mixer label, the heater label, the valve copy and the splitter copy sum to zero. With [F, R]: (a) 19/19 root, 18/19 warm; (b) 19/19 both (M, F5). Not introduced by (b), and invisible to a per-unit E-F6-9 (A5) |
| C7 | Rider (`isen_s`) under the outlet trigger | trigger-only (b) on FB-04: label-input count 6, all `turbine#isen` input 1 (x[isen_s]), in the Jacobian, the residual and the reopen's `Turbine.reseed` (M, F2). This is exactly the DECISION F6-W4b3c-2 coupling that step 3 removes. That step 3 brings the count to 0 is not checked |
| C8 | ṁ_S = 0 with nonzero amounts (negative iterates cancelling) | the form is not selected and the column is dead. This needs an exact floating-point cancellation, so it is not reachable in practice (E) |

## Falsifiers (scratch scripts outside the worktree, not committed; `PYTHONDONTWRITEBYTECODE=1`)

Directory `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/d4fa7e47-1dd7-4af7-a083-82a88196c7aa/scratchpad/`.
- **F1 = R1 step 0** (`r1_falsifier.py a|b`, about 2 min each). The generator's `judge` with the mole-row skip
  removed: checks 1, 1' (form units), 2 and 4 at every pattern, and check 3 where the mole rows hold. It runs on
  the 11 generated `--check` cases and on the 11 hand-built cases of `tests/f6/test_zero_flow_coverage.py`.
  Mode b patches `contribute` of `Heater`, `Machine` and `Mixer` to trigger `("port", "outlet")`.
  - (a): 156 judged, 92 with failing mole rows, 34 failing (all at failing-mole-row patterns). 19 rank
    failures: `mch_energy` (turbine, compressor, both pumps, hand-built and generated), `htr_energy` (heater,
    duty 0/1000 **and T 300/450**, generated duty), `mix_energy` (mixer at [outlet], [I1,outlet], [I2,outlet],
    hand-built and generated). Each one is at (some inlet flowing, outlet dormant). The other 15 are check-1'
    failures at the mirror (inlet dormant, outlet flowing). Feed, sink, valve, splitter, flash: 0.
  - (b): 156 judged, 0 failing. Logs `r1_mode_a.log`, `r1_mode_b.log`.
- **F2** FB-04 warm 0 → 1 (`r1_fb04_warm.py`, `r1_fb04_warm_spy.py`), helpers of `tests/f6/test_reactivation.py`.
  (a): `LINEAR_SOLVE_FAILED` at iteration 0, "SuperLU: Factor is exactly singular" (the escalation reproduced).
  (b), trigger only: CONVERGED, 2 attempts, final signature = cold, max |Δx|/max(1,|x|) = 5.55e-17,
  label-input count 6 (C7).
- **F3** FB-04 mirror 1 → 0 (`r1_fb04_mirror.py`). (a): CONVERGED, 1 attempt. (b): CONVERGED, 2 attempts. Both
  leave S1 and S2 amounts `0x0.0p+0` and are bitwise equal to the cold n = 0 root, with label-input count 0.
  Under (b) a 1 → 0 warm start takes one more attempt, which R1's before/after log should register.
- **F4** toy LU (scipy `splu`) of `n_M - n_1 - n_2` (C5).
- **F5** recycle loop (`r1_recycle.py`, `r1_recycle_valve.py`), full compiled Jacobian rank (C6).

## Amendments (exact text)

- **A1** (§1, X08-R1 step 0): replace "Run the generator with the mole-row skip disabled, on every `std.*` unit
  with today's triggers." with "Run the generator with the mole-row skip disabled, with today's triggers, on the
  generated cases (`--check`) and on the hand-built cases of `tests/f6/test_zero_flow_coverage.py` (the heater's
  T sets and the flash's sets exist only there)." Replace "heater in X-form mode (the no-read refusal, or the
  X-form row named)" with "heater in X-form mode (`htr_energy` named, as in duty mode: `_missing` names only the
  unit's rows, and the dead column is ĥ_O)".
- **A2** (7-1, last sentence): "A connection whose producer declares a form triggered on that connection's port
  (a port of one connection) then has its field labelled exactly when it is dormant, at every state, a start
  included. A `copy_inlet` outlet and an `h_mass` feed keep their own row, which is regular at dormancy."
- **A3** (7-2's added sentence, and check 1' in X08-R1 step 2): "At every pattern, the field of each connection
  whose producer declares a form on its port is labelled iff the connection is dormant."
- **A4** (open question 3): replace "The outlet trigger reads the same connection a downstream inlet trigger
  already reads, so there is no new exposure." with "The outlet trigger reads the connections that downstream inlet triggers already read, except
  one into a unit with no form (a sink, a released port: FB-04's S2), which is newly read. FB-04 lands exactly
  in both directions (check F2/F3 in `F6-X08-ruling1-check.md`). A mole row whose start is not bitwise
  consistent can leave a few ulp after one Newton step at a summed outlet."
- **A5** (new open question 10, fact): "A dormant recycle loop whose mixer lists the recycle first is a cycle of
  label and copy rows: singular under either trigger rule, at a root and at a start (rank 18/19, check C6).
  E-F6-9 is per unit and cannot see it. **Default:** a D7 finding outside ruling 1."

## Not checked

Step 3 (rider release by the reading point's dormancy) and the count 0 it promises. Registry and fixture
regeneration, and digests. Chains longer than FB-04's (the "one restart" claim is derived only). Whether F5's
Newton ever stops on a tolerance root whose mole rows are not bitwise (the cheapest falsifier: two feeds →
mixer → sink, both feeds 0.1 and 0.2 → 0 from a converged root, under (b), and assert the outlet amount
`.hex() == '0x0.0p+0'` and the mixer's form `present`). §2 to §14 of the note.
