# F6GAP review (B10 of CAP-PILOT-2)

Reviewer: design lane (`reviewer`), 2026-12-21, brief `docs/briefs/LINE07-F6GAP-REVIEW.md`. Branch `wp/F6GAP` at
c5ec9ce6 (merge candidate e23a708b), diff `git diff 907ca69d...HEAD` (63 files). Design authority read:
`docs/derivations/F6GAP-rulings.md` §2, §3, A1 §9.2, A2 §10.2, A3 §11.2, A4 §12, A5 headings; `docs/F6GAP_DECISIONS.md`
entries 5 to MERGE-1. Read in full: every `src/` hunk, `tests/f5/test_f6gap_gap1.py`, `tests/f5/test_f6gap_gap2.py`, the
`scripts/f0_diff.py`, `scripts/corpus_identity.py` and `scripts/f6_equivalence.py` hunks, the merge's conflict hunks
(`git show e23a708b --cc`). Run by the reviewer: `codehealth diff --base 907ca69d --head HEAD` only (no tests; B1 to B9
were re-measured at e23a708b by the build, `docs/CAP2_ACCEPTANCE.md`).

## Verdict

**Approve.** No must-fix. Three should-fix items, all cheap, none touching numerics or a pin; nine notes.

Non-goals hold: `phase/multiphase.py`, `phase/contract.py`, `application/v2_compiled_run.py` have an empty diff against
main; no production tolerance is added (τ_tm and `KIND_TOLERANCE["molar_flow"]` are reused, `TAU_TM` moved verbatim);
no corpus case is added, removed or re-registered (two coverage rows move `limitation` to `built` as G1.11 rules).

## What was checked and found sound

- **flash:PBETA rows.** `phase/fixed_set.py:226` `_beta_split` forms §2.2's table exactly: T row (+0.0 per n, +0.0 for
  β, τ' for P), n_V (β, n, +0.0), n_L (1.0 − β, 0.0 − n, +0.0), amounts assigned by family (`:249`), β normalised
  `+ 0.0`. Interior β never yields an exactly zero slot (fl(β n) < n for β < 1), so E1 fires only at the edges.
- **Material layer.** `material/model.py:1118` (E1: the empty family evaluated at the whole n) and `:1962`/`:1997`:
  molar o_p rows are o_T·T_row + o_P (A4 §12.2), `<family>.n` and the flows keep the amount term, E2 is `y += 0.0` on
  Python floats (not folded). Through `point_eval.extensive` the empty slot's flow gives value 0·h (normalised), n
  partial h_p, so Ḣ's β column is n (h_V − h_L) at every β; G1.4 and G1.6 would catch an inactive or double-counted
  slot. The rows describe the served function; G1.7's fourth-order stencil with its mutation check pins the P column.
- **Edges and refusals.** β checked before any provider call at both layers (`flash.py:168`, `_beta_refusal`); NaN and
  ±inf fail `0 <= β <= 1`; −0.0 normalised; P outside `Tsat` reaches `DomainError` with the provider text.
- **Certificate.** The capture's drop (`verify/v2_certificate.py:485`) is gated on `beta` in the spec and on
  `_saturated_pair` (a native provider has a face, so it never drops): A4.3 (d) holds by reading. `_off_claim` is
  reached only for faceless claims, and a native face evaluation carries the claim's slot count (incipient kept apart),
  so `_off_claim`/`_evaluated_slot` change nothing off this route. `saturation` is two-sided, fails a bulk-as-incipient
  claim, and the ±1e-5 K test bites at ≥ 21 τ_tm.
- **GAP-2.** `thermo/wilson_ig_v2.py` refuses only a requested derivative of a zero component, and leaves every earlier
  answer unchanged. `delegated_flash`'s full-support path is the old call, unchanged. The zero-amount path screens the
  converged point and the implicit rows, so no NaN row leaves the flash. Absent iff exactly 0.0 (−0.0 included). The
  traces take part, and G2.4's trace identity would catch a threshold, a dropped −R ln x or log10.
- **F0 re-pin.** The 13 rows each have the named cause: M2 ×5 move only the implementation term (fff6d9ebaea2 to
  5d3b7b9d70d8); M3 ×5 are judged by hash-equal substitution (`judge_m3`, sound by construction, a structural change
  stays a STOP); M6 ×2 sample keys; M9 ×1 equals `sha256(wilson_ig_v2.py)` at HEAD (0979773a…). `m6-identity.json`
  moves only the two `implementation_sha256` values. The W5c pins (2), `COMPILER_SHA256_PIN` (three logged moves) and
  `builtin-sha256.txt` each name their cause.
- **Fixture regenerations.** F6GAP-10 (SC20 54 to 56) and F6GAP-11: `x10g_reference.json` moves exactly built/limitation
  counts, two `provides` entries and two limitation rows; the four schema fixtures move only `flash:PBETA`,
  `descriptor_sha256`, `self_sha256`, `registry_sha256`.

## Must-fix

None.

## Should-fix

1. **B9 bookkeeping: `material/model.py` +8.0 has no paydown item.** DECISION F6GAP-B9 names paydown (1) (flash route
   to its own module) and (2) (done), but the model rise (`_evaluate_two_phase` 2.0 to 7.0, `_two_phase_outputs` 0 to
   3.0) goes to none, which LINE07-CH-1 requires. Add one line to the decision naming a CH backlog item (for example: a
   `_TwoPhase` field for the empty-family amounts in place of the `n if empty else …` pair, done at the next planned
   `COMPILER_SHA256_PIN` move so that it costs no extra pin). Also record paydown (1)'s backlog id: the decision says it is
   on the backlog without naming it.
2. **G1.3's falsifier "a lever on list position" cannot bite** (`tests/f5/test_f6gap_gap1.py:185`). Every caller passes
   the canonical (VAPOR, LIQUID) pair, so a positional `(β n, n − β n)` gives identical results. Add one direct
   `solve_fixed_set` call with `active` reversed, asserting the amounts and rows by family. Test only, no pin.
3. **`_saturation_pair`'s docstring claims a character check the code does not make**
   (`verify/phase_check_saturated.py:67`). A4 §12.4 rules that evaluating the family is the character check. Say so in
   the docstring, so that no later reader assumes a `vapour_like`/`liquid_like` read exists. Docstring only, no pin
   (`verify/` is outside `COMPILER_MODULES`).

## Notes (no action required)

1. `tests/f5/test_f6gap_gap1.py:295` `_rel(0.0 * h, expected) > 0.3` is always 1.0, and G1.6's `dropped` check reads only
   the reference. They document falsifiers but assert nothing about the code.
2. G1.10 builds the claim and `PhasePoint` by hand (DECISION F6GAP-9). The real `capture`, `_claimed_slots` and
   `_phase_point` run only in the coverage-matrix separator rows and the B3 trial runs.
3. `phase/flash.py:529`: a non-`ok` `s` answer in the screen becomes `construct_unavailable(flash:PS:zero_amount)`. This
   cannot happen today, because the flash has just evaluated `s` at that state. If it ever did, a state failure would
   read as a capability refusal. The minimal guard is `FlashError(answer.message)` on a non-`ok` status.
4. `_claimed_slots` composes a fresh provider (`fresh_material()`, `v2_certificate.py:495`) once per verification with
   an edge. The verifier already does this at `:1707`. It costs a little time and changes no result.
5. `discover()` (`flash.py:634`) returns the saturated pair for any PBETA call. It relies on `flash()`'s gate, so an
   assert on `saturated_beta` would document that contract.
6. F6GAP-8's skip (`scripts/f6_equivalence.py:610`) keys on any entropy-specified content point, which is wider than
   "isentropic reference". It is equivalent today.
7. G1.8 compares T, the amounts and their rows between layers, but not the per-phase h that the ruling lists. The flash
   result does not carry them.
8. At an interior β, β n can underflow to an exactly zero slot. The certificate then fails its signature row, which is
   not a false pass. The case is pathological.
9. G1.9's "no provider call" holds by reading (both checks precede any evaluation) and is not instrumented.

## Rulings on the held items

1. **F6GAP-6: accept** (A4 §12.3). Every reader of `amount_weighted` sums one point's slots with a nonzero bulk term.
   IEEE gives (+0) + (−0) = +0, and the canonical form normalises zeros in every hash. Normalising inside the product
   would be folded away or would zero G1.6's β column. The material-layer E2 is built as ruled.
2. **F6GAP-7 (as amended by A4 §12.4, DECISION F6GAP-7-A4): accept.** The drop is route-gated, the opening re-creates the
   pair (`_claimed_signature`), and `_off_claim` and `_evaluated_slot` act only on a count mismatch that only this route
   produces. A4.3's three falsifiers pass, and (d) is confirmed by reading.
3. **E7-1 (A4 §12.5): accept as built.** `_own_points` is still handed the siblings (A4.6's falsifier is absent),
   `own_pi` is recorded per leg, and A4.5 pins TH-C1's S5. No tolerance was added.
4. **F6GAP-MERGE-1: accept.** The hunks match the decision: F6GAP's text is Amendment 9 and CH07's is Amendment 10 with
   a merge note. The pattern is additive (`...|F6WO6|F6GAP|CH07)$`) and the test alternatives are in the schema's order.
   No live reference cites "0059 Am9" for CH07 (grep). Main's `COMPILER_SHA256_PIN` equals the base's (84ede3cd), so
   the merge moves no pin.
5. **B9 (160.30 to 179.90): accept every rise as caused.** `flash()` 20.0 to 27.4, `discover` +1, `native_flash` +1
   (the route and the `screen` hook); `solve_fixed_set` +1.2 and `_beta_split` 1.0 (ruled placement); `material/model.py`
   +8.0 (E1/E2); `phase_check` +2.0 (route dispatch); `wilson_ig_v2.evaluate_phase` −2.0. None of these is duplicated
   code. Each sits in the function the ruling names, and moving any of them now would move `COMPILER_SHA256_PIN` after
   B3. The bookkeeping gap is should-fix 1.
6. **Drifted anchors: a later CH item, not the fix round.** Every drifted anchor is in an older package's record
   (F5-WO2b, PERF-plan, STAB1, W3, VR, X10G, E01 and others). Most of the drift is CH07's (`v2_compiled_run.py` is
   unchanged by F6GAP), and none is in F6GAP's authority documents. A single docs-only anchor sweep after the merge is
   enough. The one F6GAP-owned reference, `docs/F6GAP_DECISIONS.md:355`, names the planned module
   `phase/saturated_beta.py`. It resolves when paydown (1) lands, or it can be reworded then.

## Not examined

The PERF-2 re-take (`benchmarks/perf/reconstruct.py`, `tests/test_perf2_reconstruct.py`) beyond its pin comments; the
regenerated records `benchmarks/f6/equivalence*.json`, `parity.json`, `coverage-matrix.json` beyond their counts;
`f6gap_reference.py`'s arithmetic (its inputs are independent: mpmath IAPWS-95, CoolProp's own values); the A5 stencil
derivation; the docs and ADR prose beyond the errata lines. None of the tests or gates was re-run here.
