# F6GAP build decisions and STOPs (CAP-PILOT-2; brief `docs/briefs/CAP-PILOT-2.md`)

Append-only. Each entry: id, date (UTC), the choice, the alternative, how to revert.

## DECISION F6GAP-1 (2026-12-21): wilson-ig-v2's `LIMITATION_ADDED` text kept byte-unchanged
The describe() limitation string ("d s/d n is refused at a zero mole fraction") stays as it is: it is
still true for the zero component's own derivative, and changing it would move the provider's
description bytes beyond the ruling's §3.2 item 1. The module docstring states the restated A78 rule.
Alternative: reword it to "d s/d n_c is refused at x_c = 0". Revert: edit `thermo/wilson_ig_v2.py`.
Note: the provider's `implementation_sha256` hashes its source file, so it moves by construction with
the ruling's edit (to be listed with the moved pins in B8 (2)).

## DECISION F6GAP-2 (2026-12-21): G2.5 norm for analytically zero amount-row entries
G2.5's phase-amount rows are judged |fd − analytic| / scale_j with scale_j = max(max_p |∂n_p/∂x_j|,
n/|x_j|): a one-phase point's ∂n_V/∂S and ∂n_V/∂P are exactly zero analytically (computed 4.5e-18 and
1.1e-21, roundoff) and their elementwise relative error is undefined. T's row is judged elementwise.
Alternative: skip analytically zero entries. Revert: `tests/f5/test_f6gap_gap2.py` `scale`.

## DECISION F6GAP-3 (2026-12-21): the G2.6 refusal predicate is screened at the converged point
`delegated_flash` (PS with an exactly-zero amount) passes `native_flash` a `screen` that asks the
face for `s` at each converged slot before the IFT rows are formed and refuses
`construct_unavailable(flash:PS:zero_amount, design-lane)` when a present component's column is
non-finite; the rows are then checked finite as well. Reason: with a delegate that still refuses
ds/dn (the R4 split, NaN columns) the solve converges but `multiphase.implicit_rows` raises
`LinAlgError("Singular matrix")` on the NaN Jacobian, which is untyped; `multiphase.py` is off limits.
Alternative: catch `LinAlgError` and convert (would also convert a genuinely singular system).
Revert: `phase/flash.py` `delegated_flash` and the `screen` keyword of `native_flash`.

## DECISION F6GAP-4 (2026-12-21): the absent component's T-row column is the IFT's −0.0, not normalised
At an absent component the PS point's `temperature_row` column reads −0.0 (the implicit-function
solve's negation of a +0.0 column; R4's PH path does the same); the amount rows read +0.0. G2.4 asks
`== 0.0`, which holds. Normalising would add a post-pass over the rows. Alternative: copysign the
absent columns to +0.0 in `delegated_flash`. Revert: add that pass.

## STOP F6GAP-S1 (2026-12-21): G2.4's "|·| > 1e2" contradicts the ruling's own P13 at (Z2, 1e-12)
G2.4 asks, at the traces 1e-300 and 1e-12, the C2H5OH column of T's row finite with |·| > 1e2
("measured ≥ 6.4e2, P13"). P13 itself lists 1e-12: −2.38e3 (Z1), −2.21e3 (360 K), −4.77e1 (357 K = Z2).
Measured: Z1 1e-12 −2.379e3, Z2 1e-12 −4.768e1 (P13's value to 3 digits); 1e-300 passes at both.
The test asserts the ruling literally, so node
`tests/f5/test_f6gap_gap2.py::test_g2_4_a_trace_takes_part[Z2-357.0-90000.0-families1-1e-12]` fails.
Needs: the design lane's reading of G2.4's bound (proposed: > 1e2 at 1e-300 only; at 1e-12 finite and
nonzero, quoted). No tolerance changed here.

## DECISION F6GAP-PIN-1 (2026-12-21): `COMPILER_SHA256_PIN` re-pinned for GAP-2
`phase/flash.py` is in `COMPILER_MODULES`: the pin moves by construction (ruling §3.5; B8 (2)),
84ede3cd -> 5e6421d3. Consuming test: `tests/f6/test_structure_v2.py`.

## DECISION F6GAP-PIN-2 (2026-12-21): builtin `registry_sha256` re-pinned for GAP-2 (flagged)
`thermo/wilson_ig_v2.py`'s `implementation_sha256` hashes its own source, so the ruling's §3.2 item 1
edit moves the built-in `registry_sha256` 03aa9f67 -> b24c6d6b (`scripts/registry_builtin.py
--write`; no `registry/builtin/*.json` table byte moved). The ruling's §3.5 names only
`COMPILER_SHA256_PIN` for GAP-2; the registry pin is in B8 (2)'s list (it moves again with GAP-1's
`flash:PBETA`). Flagged to the orchestrator; consumers `tests/test_f1_builtin_identity.py`, F0.

## STOP F6GAP-S2 (2026-12-21): GAP-2's ruled wilson edit moves F0 (M2, M3, M6, M9)
`scripts/corpus_identity.py --check` at cc1f3a06: FAIL, M1 50/50, M2 FAIL 5/61, M3 FAIL 5/61, M4 61/61,
M5 61/61, M6 FAIL 2/85, M7 52/52, M8 105/105, M9 FAIL 1/42 (log
`~/.cache/line07/tmp/f6gap-g2e/corpus-identity.log`). The failing cases are s11-gp/GP-C1, -C2, -C3, -M1 and
-M2. Their registered `model_version` carries wilson-ig-v2's `implementation_sha256` prefix
(`...-wilson-ig-v2-fff6d9ebaea2-...`), and that sha256 hashes `thermo/wilson_ig_v2.py`'s source. So any edit
to that file, including the one §3.2 item 1 requires, moves those cases' identity (M2, M3 `artifact_r0_sha256`)
and the M6/M9 rows. Brief §6: "any F0 move" is a STOP. The pre-1.0 policy keeps M6 exact, and ADR 0065 D17
does not let legacy bytes move. Not re-pinned. The design lane must choose between (a) moving the rule into
a module outside the hashed source (e.g. the delegated face, against R4's "one function"), (b) a registered F0
re-take of the five S11-GP cases with the reason, or (c) something else. A changed number was not checked:
the S11 GP suites pass at this tree (787 passed in f5 + S11), so the move looks like identity only, not values.
