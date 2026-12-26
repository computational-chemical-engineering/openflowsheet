# LINE08-F7-REVIEW-A: the first part of F7 (declarations, operators, opened points, absent components)

**Reviewer:** design lane (`reviewer`), 2026-12-25. **Reviewed:** `git diff 44bc9d1ab d35d9593a -- src schemas` and `tests/f7`. Read
only: no code or text was changed. **Against:** ADR 0066 with Amendment 1, `docs/derivations/F7-absent.md`, `docs/F7_DECISIONS.md`.
**Runs:** scratch scripts in `~/.cache/line07/tmp.4mt0Aa7h7h` (not kept in the repository); the numbers below are theirs. The later
branch `wp/F7` was read only to see whether a finding is repaired there (at 4d70df1fa).

## Findings

### A1. Must-fix: a steady unit manifest that 0.7.1 took is refused

`units_v2/manifest.py`, `_differential_columns` (new) runs for every v2 manifest, whatever its `modes`. Input: a manifest with `modes: ["steady"]`,
a control volume, a `holdup_balance` row for the amounts and one for the energy, and no internal variable of field `N` or `U`
(ADR 0008 D3's use of the word: it places the entries of PTC's mass matrix). At 44bc9d1ab `manifest_problem` accepts it; at d35d9593a it is
refused at `/rows/0/accumulation/holdup/kind`, and an extension package with it no longer loads (`extension_invalid`). The compiler of the
same commit says the opposite: "A steady unit's `holdup_balance` row stays algebraic (A-3)" (`units_v2/holdups.py`, `unit_problem`), and A-3 gives
owned holdups to the dynamic variant only. No built-in manifest and none on `wp/X13` has such a row. `wp/F7` has not repaired it.
**Smallest fix:** in `_differential_columns`, skip the `holdup_balance` branch when `"dynamic"` is not in `manifest["modes"]`; one valid fixture.

### A2. Should-fix: the manifest check accepts wrong holdups and rate states

Twelve documents made from the valid fixture `drum-contents-point`, each with one error; `manifest_problem` accepts all twelve: (1) a `state_rate` row with the dimension of its state, not per time; (2) a state whose
`dimension` is not its `quantity_kind`'s; (3) an `amount` row in W; (4) a `U` variable of kind `temperature`; (5) one scalar `N` for a `carried` row;
(6) two rows with one (cv, kind, index); (7) two `state_rate` rows of one state; (8) `N` and `U` without a row; (9) `state_rate` and
holdups with `modes: ["steady"]`; (10) a `wall_energy` row in a volume that does not list it; (11) an `internal_energy` row in a volume with
`energy: false`; (12) a second volume whose row shares the first one's `N`. ADR 0066 D3 asks (1) and (2) ("D3.2's dimension rule: row = state
dimension with time exponent lowered by one"), D4 the bijection of (6), (7), (8). The valid fixture itself is wrong: its `molar_flow` rows
have `[0,0,-1,0,0,1,0]` (ampere, not mol) and its `heat_rate` rows `[1,2,-3,0,0,0,0]` (m kg2 s-3). The compiler checks the unit's code
(`unit_problem`: dimension, pairing), never the document, so document and code can differ. The base accepts all 12 as well: the gap is
older, but this part gives the members their meaning. **Smallest fix:** in `_differential_columns`, the dimension rule against
`units.dimension_of`, one row per (cv, kind, index) and per state symbol, `state_rate` only with `dynamic` in `modes`; correct the fixtures.

### A3. Should-fix: the compiler accepts a map that pairs the wrong columns

`units_v2/holdups.py`, `_pair_problem`. With the test's tank (five components): (a) the pairs of two components exchanged, `n_hold[C2H4]` with
`~N[Cl2]` and the reverse: compiled, no refusal, and each amount then integrates the other's balance; (b) `HoldupDecl.amounts` with two components
exchanged: compiled, and the contents' point reads one as the other; (c) every pair declared `attribute`: compiled, since an attribute may be of
any kind, and the amounts lose their lower bound 0 (`v2_compiled_run._lower_bounds` reads `amount` pairs only); (d) a `state_rate` row in Pa/s paired
with the algebraic column `V1~x[p]`: `unit_problem` returns `None`, though D4 says "a `state_rate` row with an `r` column". `OwnedVariable.role` has
the information and nothing reads it for this. **Smallest fix:** a holdup pair's column has the role of a holdup, a rate state's that of a rate state;
a column of kind `amount` is never an `attribute`; a volume's `amounts` are its `amount` pairs' columns in row order and in the carried order of its substream.

### A4. Should-fix: a metadata document may hold an unregistered holdup kind, or a rate row outside the map

`serialize.differential_map_problem`. A document with `holdup_kind: "enthalpy"` in every holdup pair passes `check_metadata_document` (run). D3 says "for
v2 manifests both assert that every `holdup_balance` row names a registered holdup kind", and never an enthalpy. A `state_rate` row that no pair
names passes too, also in a document without a map (by reading: only the rows of the pairs are compared); D4's bijection has "every `state_rate`
row" on one side. The compiler cannot write either. **Smallest fix:** two more reasons there, `holdup_kind` and `unpaired_row` (for `state_rate` only: a
steady unit's `holdup_balance` row may stay out).

### A5. Should-fix, needs a decision: an exactly singular algebraic block is only a limitation

`dynamic/index.py`, `BlockCondition.limitation`. System: N' = -F, and two rows that both read N + T; pattern full, as a point's block always is.
F is in no row that fixes it (index 2). `check_structure` passes, `algebraic_condition` gives `rcond_1 = None` and the notice
`dae_index_near_singular(0)`, whose text says "hardly determined". D7 gives the limitation for an estimate "below tau_idx" and does not treat
an exact zero. The pattern of a point is full whatever its values are, so the matching cannot see this. I would refuse at `None` with
`dae_index_unsupported` (rows of the left null direction) and keep the limitation for a number. Not blocking: no run in time is reachable on `main`.

### A6. Notes

1. `differential_map_invalid(<reason>)` from `compile_units` names no unit and no row, and its text says "OpenFlowsheet writes this map itself, so
   no input of yours can correct it". For an extension unit the pairs are the author's. Add `instance` and `row` before the code is released.
2. The steady start's threshold is on a scaled estimate. N' = in - 1e-9 N (scaled) is determined and is refused `initial_state_undetermined(N)`. With the
   design's theta = 100 s that is a residence time above 1e10 s, so it is no practical case; it is one as soon as a scale is far off.
3. At this commit nothing in `dynamic/` reads `no_derivative`, so a rank answer is not reported with that list (F7-absent section 4). `wp/F7` has it
   (`dynamic/opening.py` `no_derivatives`, `IndexRefusedError.from_rank`).
4. `wp/F7`'s changes of `manifest.py`, `holdups.py` and `index.py` do not repair A1, A2, A3 or A5; I did not look for A4 there.

## Answers

**1. Steady users.** One way found, A1. Else none. By reading, each switch is off or empty for a steady problem: `entering` is `False | any(dynamic)`
(`units_v2/compile.py`, `compile_units`) on a model built per compile (`v2_compiled_run.py:416`), and `implicit_rows` without it takes the old
statement; channels are `("h",)`; `differential_map` is written only when not `None`; `_lower_bounds` adds an empty dictionary; `PTC_ROW_SIGN` has one more
key that no steady row has; `solve(opening=None)` builds the same slots in the same order; the application binds steady only and refuses a
manifest without `steady` (`v2_compiled_run.py:505`). I did not repeat F0 (recorded PASS on M1 to M9 for each work order).

**2. Residual and Jacobian: the same function.** Own cases, central differences with Richardson (one-sided at a zero amount), relative to the row:
opened point moved by `open_at` from two phases to one and back, then read at other inputs, C5, C3, C1, all values, amounts, h and v by slot: 1.1e-10,
and equal to a fresh flash within 7.5e-13; step operator with random a and psi and held operator at a disturbed state after a
prescribed opening: 1.2e-10, no entry outside `pattern()`; `wilson-ig-v2` with one and two absent components, declared and opened one-phase PH
points, liquid and vapour (the case F7-absent section 9 calls not measured): 5.7e-9.

**3. Index and rank.** Passes with index 2: A5 (with a notice). Refused though determined: A6.2. Rank deficient and accepted silently: none found
(an exact dependency gives `None`; two rows that differ by 1e-7 give 2.5e-8, above the limit, as registered).

**4. Declarations.** A2, A3, A4. Null payloads: `attribute` has `quantity_kind` and `dimension` null, `angular_momentum` only `quantity_kind` null. The schema's
text explains both, but one null has two meanings ("no kind fits" and "that of the attribute held").

**5. Do the tests test?** Ten faults in a scratch clone, against `tests/f7` and `tests/f6/test_manifest_v2.py` (376 pass without a fault). Eight are caught: the
rank read on the unscaled Jacobian; no dimension check of a pair; the `PS` column claimed as a derivative; no lower bound on held amounts; `detached()`
without `entering`; `anchor` dropping the trial phases; `exact_columns` lost by the held operator; a leaving slot not watched in two phases.
Two pass unseen:
- **A7, should-fix:** `phase/contract.py`, `_open`: with `unrouted = None` a prescribed routing is thrown away and routed again at x; all 376 pass. In
  `test_contract_opening.py` the prescribed assignment is the one the state gives anyway. An event at a changed character of a phase needs
  the difference. Fix: prescribe the other assignment and assert it on the first attempt's signature.
- **A8, should-fix:** `dynamic/operators.py`, `_Held.row_tolerance`: with the declared tolerance returned (mol/s on a row in mol) all 376 pass. Fix: assert
  the value for one amount and the energy in `test_the_held_rows_and_nothing_else`.

**6. What becomes public with the merge.** Message codes freeze at a release, not at the merge (`msg_catalogue.py freeze`; none of the new ones is in
`released-codes.txt`), so nothing here blocks. Before 0.8.0 I would change:
- `outputs: ["enthalpy_flow"]` of a point over `{holdup}` means J, not W ("contents, not flows", schema text). One name with two dimensions in a manifest;
  I would refuse the `_flow` names there and add `enthalpy` (the per-phase outputs do not have the problem). Needs a decision: A-3 has it so.
- `state_rate` (a row's accumulation) beside `rate_state` (a pair's kind): D4 has both words; easily confused, but settled there.
- `differential_map_invalid`: parameters, A6.1. `dae_index_near_singular`: its `rcond` is text, "0" for "exactly singular"; see A5.
- The four quantity kinds `volume`, `time`, `amount`, `energy` are what A-3b lists, with the dimensions it gives. Keep.

## Verdict

**This part may go to `main` with X13 after A1.** Its numerics are sound where I could try them. A2, A3, A4, A7 and A8 before the first run in time
is reachable for a user, that is before 0.8.0; A5 at the design lane's next ruling round.

**Checked:** about 45 statements of about 90 that the notes, docstrings and messages of this part make (an estimate); wrong: the message text of A6.1 and the claim
"additions only" (A1). **Not decided:** whether a shipped steady flowsheet that converges has an estimate below 1e-8 and so could not be a start (no v2
certificate was measured). **Not examined:** `dynamic/watch.py` and the controller's regimes against R1 and R2 beyond one planted fault and a reading;
beta points and adsorbed slots; the message texts beyond four; code health; speed; F0 and the CI legs were not run.
