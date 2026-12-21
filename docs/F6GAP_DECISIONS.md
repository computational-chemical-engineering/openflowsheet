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

## STOP F6GAP-S3 (2026-12-21): `judge_m3`'s whole-string substitution leaves two `plan_id` values moved (OQ-6 fails)
Rulings A1 §9.2 item 4 at P = 1b8fecf6 (clean), run `f6gap-repin` (log `~/.cache/line07/f6gap-repin.log`, step outputs
in `~/.cache/line07/f6gap-repin/`). (a) `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1 (13 read(s) from 4 caller(s)),
unpinned 0, vacuous 0, foreign 0; command exit 0`, inner `F0 PASS` M1-M9. (b) `F0 FAIL` exactly fact 1's line, `predict
--against-log PASS: M2 5, M3 5, M6 2, M9 1`. (c) `F0 DIFF STOP: 13 moved (M1 0/50, M2 5/61, M3 5/61, M4 0/61, M5 0/61,
M6 2/131, M7 0/52, M8 0/105, M9 1/42)` (report sha256 ca4b0476e154106b...): the 8 M2/M6/M9 rows RE-PIN, the 5 M3 rows
STOP. Each M3 row substituted `model_version` at 4 pointers (`/structural/`, `/execution_plan/`,
`/execution_plan/steps/0/solve_plan/`, `/execution_plan/structural_report_ref/`) and still missed (GP-C1 3e853f9b vs
6e6ab158). Nothing recorded; tree clean.
Cause (diagnostic probe, GP-C1 solved at the head and at ba10a9ae, projections diffed): exactly 6 values differ, the 4
`model_version` strings and 2 `plan_id` strings, `/execution_plan/plan_id` and `/execution_plan/steps/0/solve_plan/plan_id`, of the form `<configuration>-<impl12>-<data12>-T06-revision-v2-execution` and
`...-region0`: the model_version stem as a prefix. §9.2 item 3 (iii) forbids a prefix replacement, so M3 stays STOP
under the ruling as written (OQ-6's default: STOP to the design lane, nothing recorded). Falsifier: substituting in
addition the stem `FSR1-bc372927fece-wilson-ig-v2-5d3b7b9d70d8-033e10b3f151-` -> `...-fff6d9ebaea2-...-` at the start
of each `plan_id` value reproduces the registered 6e6ab158 bitwise. Proposed (design lane decides): (iii) also replaces
the measured stem `<configuration>-<impl12>-<data12>` by the registered one where a value under a key named `plan_id`
starts with it followed by `-`; T6 stays (no other prefix replaced); a T7 for the plan_id case. Without a ruling the
re-pin commit cannot be made, and GAP-1's G1.12 F0 PASS is not checkable.

## DECISION F6GAP-REPIN-1 (engineer 3, 2026-12-21T03:14:32Z): the F0 re-pin of the wilson edit (rulings A1 §9.2 item 4, A2 §10.3)
Parent P = a6578740 (F6GAP.A2.C: `-k "a1_ or a2_"` 10 passed; the three f0 files 18 failed, 63 passed, the same 18
ids as `~/.cache/line07/f6gap-a1-f0diff.log`). Driver `~/.cache/line07/f6gap-repin/repin.sh` (A2 reason and §10.3
pointer checks added), job `f6gap-repin-a2`, log `~/.cache/line07/f6gap-repin-a2.log`: SUMMARY PASS (a)-(f).
(a) pin PASS |E| 1, pinned 1, unpinned 0, inner F0 PASS M1-M9; (b) F0 FAIL with exactly fact 1's line, predict PASS
M2 5, M3 5, M6 2, M9 1; (c) `F0 DIFF RE-PIN: 13 moved (M1 0/50, M2 5/61, M3 5/61, M4 0/61, M5 0/61, M6 2/131, M7
0/52, M8 0/105, M9 1/42)`. The 13 rows: M2 and M3 of s11-gp/GP-C1, GP-C2, GP-C3, GP-M1, GP-M2; M6
sample/provider/wilson-ig-v2/evaluate_phase and /flash; M9 src/openflowsheet/thermo/wilson_ig_v2.py. Each M3 row's
substituted_r0_sha256 equals its registered value (6e6ab158, f7ab5873, aa3f4988, 219d884e, 9a2e05d0); each has the
same 6 pointers (4 `/model_version`, 2 `/plan_id` under `/execution_plan/`, none `/constants_sha256`), GP-C1's set
exactly facts 2 and 3's: OQ-9 answered yes. (d) record rc 0, exactly the two registry files modified; m6-identity.json
moves only the two wilson members' implementation_sha256 (fff6d9eb... -> 5d3b7b9d...). (e) report sha256
e649d0ca820fd8d3ad9b33558ddf9b581efad459027ef2abb13c87aa8b5e300a = the registry's repins[-1].report_sha256 (copy at
`evidence/F6GAP/f0-repin-A1/f0-diff.json`). (f) `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6
85/85, M7 52/52, M8 105/105, M9 42/42`. Reason: F6GAP GAP-2: wilson-ig-v2 answers ds/dn of the present components at a zero amount (F6GAP-rulings 3.2 item 1); its source-hash implementation_sha256 moves; identity rows only, no number moves (rulings A1 9.2, A2 10).

## STOP F6GAP-S4 (engineer 3, 2026-12-21T03:27Z): the re-pin's consumers (rulings A1 §9.2 item 4 (g), A2 §10.4 step 3)
At ca3a6da2 (the re-pin commit, made as (g) orders), job `f6gap-e3-consumers` (driver
`~/.cache/line07/f6gap-e3/consumers.sh`, outputs in `~/.cache/line07/f6gap-e3/`): `registry_builtin --check` clean
(registry_sha256 b24c6d6b...); `test_t07_w2d_noncanonical.py` (no xdist) 95 passed; consumers (the three f0 files +
test_f1_builtin_identity, -n 8) **3 failed, 84 passed**; surface (`test_t07_*`, `test_t08_w2_*`,
`test_m07a_surface_chain`, -n 8) **2 failed, 2462 passed, 28 skipped**.
1. f0 consumers. A2 §10.4 step 3: "The 18 f0 tests must now pass. If they do not, it is a STOP with the failing ids."
   17 of the 18 pass. Failing: (a) `test_f0_diff.py::test_record_appends_one_repin_entry_only_after_a_re_pin[RE-PIN]`
   (one of the 18): it asserts `written["repins"] == [<one entry>]`; the registry now already holds this re-pin's entry,
   so the copy holds two. (b) `test_a_phase_branch_leaf_that_appears_is_a_discrete_change` and (c)
   `test_the_state_hashes_are_counted_per_artifact` (new, passed before): `--record` wrote `state_hash_counts` (61 runs)
   into `corpus.json` for the first time (D4.2(e); the registry had no such key before), and both tests' first leg
   models a registry without counts ("until then the gap is named"): now `INVESTIGATE: discrete result state hashes
   per artifact differs ({'solution-certificate.json': 2, 'solve-events.json': 8, ...} -> None)`. Facts: the re-pin
   added two top-level keys, `repins` (ordered, (e)) and `state_hash_counts` (not named in §9.2 item 5); F0 --check PASS.
   Proposal (design lane decides; changes tests, not the tool): (a) assert `written["repins"][:-1] ==
   registered.get("repins", [])` and `[-1] == <the entry>`; (b), (c) run the uncounted leg on a registry copy without
   `state_hash_counts` and add a leg with the registered counts (RE-PIN). Each test keeps its assertions' intent.
2. Surface. `test_t07_w5c_signatures.py::test_binding_outcome_is_unchanged[S11:C-MW]` (binds 8fb2721b... -> c9f1d7fa...)
   and `[S11:GP-M1]` (binds 004bdba0... -> 39ffb015...). Both pass at ba10a9ae (scratch worktree, 2 passed). A probe
   (`~/.cache/line07/f6gap-e3/binding_probe.py`, base vs head `_structure`) differs in exactly one value each: `label`
   `FSR1-12aad7d1b210-wilson-ig-v2-fff6d9ebaea2-033e10b3f151` -> `...-5d3b7b9d70d8-...` (C-MW) and
   `FSR1-84c29c236fb5-...` likewise (GP-M1): the wilson implementation term M2 judged, nothing else. §9.2 item 5 allows a
   served-surface digest to move only through `registry_sha256` ("Anything else is a STOP"), and CAP-PILOT-2 §6 stops
   on a moved pin not named in B8 (2). Proposal: register the two pins as moved by the same edit (regenerate the two
   EXPECTED rows with the test's `__main__`, comment citing F6GAP-REPIN-1), in the re-pin's follow-up commit.
Nothing changed after ca3a6da2 except this record. GAP-1 not started.

## Engineer 4 (2026-12-21): the re-pin's consumers (rulings A3)
- DECISION F6GAP-REPIN-2: W5c S11:C-MW 8fb2721b… → c9f1d7fa…, S11:GP-M1 004bdba0… → 39ffb015…, moved through the
  label's wilson-ig-v2 implementation term only (rulings A3 §11.2 item 3); `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1
  (2 read(s) from 1 caller(s)), unpinned 0, vacuous 0, foreign 0; command exit 0` (pinned table = base EXPECTED, 80/80,
  key order equal; head differs in exactly those two rows); STOP F6GAP-S4 ruled by A3.
- DECISION F6GAP-PIN-3: PERF-2 consumers of F6GAP-PIN-1 and PIN-2: F1 576693d8 → c2fc75c6, F5D e4871014 → 3ecf8e05
  (`F6GAP_MOVED`); `without_perf2` restores wilson-ig-v2's P0 `self_sha256` (rulings A3 §11.2 item 6).

## DECISION F6GAP-5 (engineer 5, 2026-12-21): the flash layer's refusal of a β outside [0, 1]
On the saturated-β route (`phase.flash.saturated_beta`), `flash()` normalises β (`β + 0.0`) and
refuses a β that is not finite or outside [0, 1] with `FlashRefusedError(Coded("invalid_spec",
{"quantity": "beta", "value": repr(β)}))` before any provider call (`_checked_beta`). The rulings
fix only the material layer's form (§2.3, with `point`); the flash has no point id, so the params
are the other two, and the material layer, which checks first, raises its own form. A typed
refusal, not `FlashError`: β is a document value, never an iterate (§2.3's reason). Native
methods unchanged. Alternative: `ValueError` (malformed request) or `FlashError`. Revert:
`phase/flash.py` `_checked_beta` and its call in `flash()`.

## DECISION F6GAP-6 (engineer 5, 2026-12-21): E2 at the material layer; `amount_weighted` unchanged (flagged)
E2 (rulings §2.2) is applied where the material layer forms an empty family's extensive outputs
(`_two_phase_outputs`, `whole`): its `enthalpy_flow`/`entropy_flow` contribution is `y + 0.0`;
its `<family>.n` is +0.0 with row (n: +0.0, β: ±n, P: +0.0). `units_v2/points.py`
`amount_weighted` stays the symbolic product `<slot>.n * <slot>.h`: +0.0 wherever o_p ≥ 0 (every
G1 state on the native convention, W-450 included), but −0.0 at an empty slot with o_p < 0
(measured: iapws95 on ELEMENTAL, β 1, LIQUID.h = −38353.13 J/mol). Normalising there would edit
every unit's expression graph (CasADi drops `x + 0.0`), so it is left for the design lane.
Measured also: o_p's n and β columns are bitwise +0.0 at n = 1 (G1.5's states); at n = 2.5 the
quotient rule of `output_partials` (as on the PH route) leaves roundoff (|·| ≤ 4.6e-12 J/mol per
mol/s). Alternative: normalise in `amount_weighted`; drop y_n for PBETA intensive outputs.
Revert: `material/model.py` `_two_phase_outputs`.

## DECISION F6GAP-7 (engineer 6, 2026-12-21): how the verifier re-creates a βP edge's empty slot (flagged)
Rulings §2.4 item 1 says the claim carries the positive slots and "the verifier re-creates" the
empty one; the solver's signature and its `phase_report` entry name the saturated pair (§2.1).
Reading: (1) `capture` drops a slot of exactly zero total at a βP point (signature and slots
together; only the saturated-β route produces one); (2) `open_claimed` opens a faceless one-slot
βP claim on that route at `phase.flash.saturated_pair()` (factored out of `discover`, unchanged),
E1 evaluating the empty family; (3) check (2)'s `_off_claim` and the stream source's slot read
skip the re-created slot (+0.0, a family the claim does not name) only where the slot counts
differ, so every other route is unchanged; (4) `phase_check` restates the route (faceless, one
component, `Tsat`): the `signature` row reads the entry's pair as the claim's label plus the
incipient family (membership; the order is the entry's, as the claim's order always was the
solver's), `equilibrium` stays ONE_PHASE at an edge (§2.4 item 3), `saturation` is two-sided
(|tm*| ≤ τ_tm), failed when the incipient is refused or claimed as the bulk. Measured (separator
D16 case, β 1 on O1): iapws95 VERIFIED, saturation tm* −2.671e-15; coolprop VERIFIED, 6.786e-15.
Alternative: keep the empty slot in the claim (amends ADR 0081 D1.1 cause 4). Revert: this commit.

## DECISION F6GAP-PIN-4 (engineer 6, 2026-12-21): `COMPILER_SHA256_PIN` re-pinned for GAP-1
GAP-1's edits to `phase/flash.py`, `phase/fixed_set.py` and `material/model.py` (29220f19,
53aa034e, 95a61be0, f28c99b8) move the pin by construction (rulings §2.5; B8 (2)): 5e6421d3 ->
12bbc29b. Consumers: `tests/f6/test_structure_v2.py`, PERF-2 `F6GAP_MOVED` (re-take pending,
A3 §11.2 item 6). OQ-2: `msg_catalogue.py check` PASS with `invalid_spec` raised with params
(a stub entry, no args declared): no catalogue move.

## DECISION F6GAP-8 (engineer 7, 2026-12-21): S5's own-point check skips an isentropic reference (TH-C2 Watch)
Finding (checkpoint 6's Watch): TH-C2's step 1 failed only on `own point G#isen at S2: T
325.3748421590814 vs 336.3204458395399`. Both numbers are the std leg's own and both are right:
325.3748421590814 is the isentropic T at 1e6 Pa from (270 K, 2e5 Pa) (CoolProp PropsSI direct
325.3748421591868, rel 3.2e-13), 336.3204458395399 is S2's actual outlet T at η 0.75 (CoolProp
direct 336.32044585433925, rel 4.4e-11). Std against legacy at every connection: T ratio ≤ 1.14e-7,
Ḣ ≤ 3.6e-9, n, P, β 0.0; evaporator outlet S5 T 263.0737275397669 vs 263.0737275397668, Ḣ
40059.691149304366 both, VAPOR both. So no divergence: `_own_points` (review S5) took the
compressor's isentropic point (inlet amounts, outlet P) for a drum content point. Latent since
F6WO6 (no compared std leg with an isentropic unit VERIFIED before GAP-1/GAP-2); GP-M1 failed the
same way (`M#isen at S2: T 387.4100709023451 vs 391.7211073484868`; the first is P14's
387.41007090234444, rel 1.7e-15). Fix: an entropy-specified point that is not at a connection is
skipped (it is at no stream state; S5's scope is points at stream states); every other point is
checked as before (GP-C1 (3, []) unchanged). After: TH-C2 step 1 equivalent, own points [4, 0];
GP-M1 equivalent, [2, 0]. Test `tests/f6/test_equivalence_run.py::test_s5_an_isentropic_
reference_is_at_no_stream_state` failed before ((3, [M#isen ...]) != (2, [])), passes after. No
tolerance, record or pin moved. Alternative: hold the isentropic point against a PS sibling at the
inlet's s (re-evaluates the same function; checks nothing). Revert: this commit.

## FINDING F6GAP-E7-1 (engineer 7, 2026-12-21): TH-C1 step 1 fails on a one-ulp β at the β 0 edge (for the design lane)
After F6GAP-8, TH-C1's step 1 fails only on `S5.beta: 1.0552581188023242e-17 vs 0.0 (dimensionless,
ratio 1e+09)` and R1's band `near ['S5.VAPOR']`. The std run's own βP point at S5 is exact: amounts
(+0.0, 1.0), T 318.9563289239362 (legacy's bitwise). The harness reads Π from a detached PH
sibling (DECISION F6WO6-4) at the stream's ĥ 191805.94455948097 J/kg, one ulp above h_L, and the
re-flash returns VAPOR 1.055e-17 mol/s; Ḣ 3455.435495232192 vs legacy 3455.4354952321914. D2.1 has
no floor for `dimensionless` and R1's band holds any phase amount in [0, 2 τ]. Not a GAP-1 defect;
a prediction miss under brief §6 (reported, not a STOP). Not changed here: a β floor relaxes D2.1,
and reading Π from the run's own point at a connection reverses F6WO6-4; both are design-lane.
Default if asked: read Π from the run's own point where one is at the connection.

## STOP F6GAP-S5 (engineer 7, 2026-12-21): G1.5's intensive n and β columns are not bitwise +0.0
G1.5 (rulings §2.2's table, §2.7): "every entry of ... each o_p's n and β columns bitwise as
written" (+0.0). Measured at the material layer's XP point (native convention, per_phase (h, n)),
G1.2's states, n 1 and 2.5, (∂h/∂n, ∂h/∂β):
W-101325 β 0.25 n 1, h_L: (9.094947017729282e-13, -1.2126596023639042e-12);
W-1.0e6 β 0 n 2.5, h_L: (7.275957614183426e-13, -1.8189894035458565e-12);
W-1.0e6 β 1 n 2.5, h_L: (0.0, -1.8189894035458565e-12);
W-450 β 0 n 2.5, h_L: (-7.275957614183426e-13, 1.8189894035458565e-12);
W-450 β 1 n 2.5, h_L: (0.0, 1.8189894035458565e-12).
Every other (state, β, n), h_V everywhere and both R-327353 edges: (+0.0, +0.0). The flash layer's
T and amount rows are bitwise §2.2's (G1.3, G1.5, G1.8 pass). Source (as DECISION F6GAP-6 notes
for n 2.5): `output_partials`' quotient rule on the per-phase molar output; F6GAP-6 recorded n 1
as bitwise +0.0, which W-101325 β 0.25 contradicts. Not chosen here: dropping y_n for PBETA
intensive outputs (F6GAP-6's alternative) changes a derivative path, and a tolerance on G1.5
widens the ruling. Held in `tests/f5/test_f6gap_gap1.py::test_g1_5_an_intensive_outputs_n_and_
beta_columns_are_positive_zero` as `xfail(strict=True)` (the deviations listed, never hidden).
Default if asked: form an intensive output's n and β columns as +0.0 on the saturated-β route
(the table's rows, no quotient), with F6GAP-6's `amount_weighted` question in the same ruling.

## DECISION F6GAP-S5-A4 (engineer 8, 2026-12-21): S5 ruled by A4; o_p rows from §2.2's table on the saturated-β route
Rulings A4 §12.2 built in `material/model.py` `_two_phase_outputs`: on a βP point (in
`_evaluate_two_phase` only the saturated-β route) the row of each `<family>.<item>` output with
item in h, s, v, Z, cp and of the channel's `<family>.h` is `o_T · T_row_j + (o_P if j is P else
0.0)`, no amount term; `<family>.n`, T and the mixture flows keep their rows. Before-record (A4
§12.7 step 1; scratch driver, per_phase h, s, v, Z, cp, n of both families, mixture T and
enthalpy_flow, G1.2's 20 (state, β, n) points, 840 entries, `~/.cache/line07/f6gap-e8/before.txt`):
h_L's (n, β) entries are fact 1's five pairs bitwise (0x1p-40, -0x1.5555555555555p-40 at
W-101325 β 0.25 n 1; ±0x1.999999999999ap-41 and ∓0x1p-39 at the four n 2.5 edges). **OQ-17:**
one more nonzero item, s_L at W-450 β 0.25 n 2.5: (2.842170943040401e-15,
-9.473903143468002e-15); v, Z and cp: no nonzero n or β entry anywhere (A4.1's check is coverage
only for them); h_V and the R-327353 states: none. After (`after.txt`, A4.2): exactly those 10
entries differ, each now +0.0; the other 830 entries bitwise equal (P entries included); no
-0.0 anywhere. Tests: G1.5 extended to every served item, `xfail` removed (A4.1); A4.4 added.

## DECISION F6GAP-PIN-5 (engineer 8, 2026-12-21): `COMPILER_SHA256_PIN` re-pinned for A4 §12.2
The edit above moves the pin by construction (`material/model.py` is in `COMPILER_MODULES`; A4
fact 6; B8 (2)): 12bbc29b -> 4884c0fb. Consumers: `tests/f6/test_structure_v2.py` (moved in the
same commit) and PERF-2 `F6GAP_MOVED` (the re-take, checkpoint item 4b, after this commit).

## DECISION F6GAP-7-A4 (engineer 8, 2026-12-21): the capture's drop tied to the saturated-β route
Rulings A4 §12.4 built in `verify/v2_certificate.py` `capture`: a zero-total slot at a βP point is
dropped only when the run's method is on the saturated-β route, read once per capture and only
at such a slot, by `phase_check._saturated_pair` (no face, one component, `Tsat`) on
`fresh_material()`'s provider (the verifier imports nothing of `phase`; the same restatement
F6GAP-7 uses). Elsewhere the capture is the pre-GAP-1 code bit for bit, so a zero slot reaches
D1.1 cause 4. A4.3 (a) to (c) in `tests/f5/test_f6gap_gap1.py` (iapws95 at 101325 Pa and coolprop
at 327353 Pa, β 1): 0 as captured; >= 1 with the re-created slot at (5e-324,) and with its family
the bulk's. (d) by reading.

## DECISION F6GAP-E7-1-A4 (engineer 8, 2026-12-21): Π from the run's own point at a connection; F6WO6-4 narrowed
Rulings A4 §12.5 built in `scripts/f6_equivalence.py`: `_own_pi` (called from `std_leg` after
`_std_streams`, which still returns the PH siblings unchanged) replaces Π(c)'s T and per-phase
amounts by the first own point at c in registration order (slots with amount > 0.0 by legacy
label; a declared-phase point: its phase); n, P and Ḣ stay the sibling's. The "at connection"
test is shared (`_at_connections`, also used by `_own_points`), and `_own_points` is still handed
the siblings' streams. **F6WO6-4 is narrowed** to connections without an own point. Build
choice: the report key `own_pi` is per leg, `[left, right]`, as `own_points` is (step 2 compares
two std legs). Step 1 on the 9 frozen ids (serial, `~/.cache/line07/f6gap-e8-step1.log`):
equivalent GP-C1 [3, 0], GP-C2 [2, 0], GP-C3 [3, 0], GP-M1 [2, 0], TH-C1 [5, 0], TH-C2 [4, 0],
TH-V1 [2, 0] (own_points unchanged from the record and from F6GAP-8; 7 of 9); TH-R1 REFUSED
(`construct_unavailable(initializer:cycle, F6-WO5)`, GAP-3); GP-M2 legacy INITIALIZATION_FAILED
(GAP-4). Every max_ratio <= 1 (largest GP-C2 dimensionless 0.0113, as recorded). TH-C1 (A4.5):
own_pi holds `S5 <- C.outlet_vapor_fraction#xp`, Π(S5).β +0.0, phases {LIQUID}, T
318.9563289239362, failures, r1, r1_near, r2_differ empty; with the pre-edit harness at the same
`src/`: fact 8's two failures, own_points [5, 0]. Max ratios moved within D2.1 where an own point
now gives T (GP-C1 dimensionless 1.0e-4 -> 9.68e-5; TH-V1 temperature 3.98e-7 -> 1.71e-7).
Test `tests/f6/test_equivalence_run.py::test_a4_5_th_c1_pi_at_s5_is_the_runs_own_point`.

## STOP F6GAP-S6 (engineer 9, 2026-12-21): G1.7's 1e-6 bound misses on cp_L at TH-C1/C (1.21e-6) [RULED by A5, rulings §13; DECISION F6GAP-S6-A5]
G1.7 reads "P columns of Ḣ and each o_p", o_p being G1.5's every served item (h, s, v, Z, cp,
both families). Measured at G1.7's 5 (state, β) cases, 55 (output, case) pairs, central
differences of points re-opened at P(1 ± 1e-5): Ḣ worst 4.53e-9 (TH-C1/C), h 4.53e-9, s 2.96e-9,
v 2.27e-9, Z 3.10e-9, cp_V 6.46e-10; cp_L 3.32e-8 at W-101325 (above 1e-8, reported) and
**1.211e-6 at TH-C1/C (1e4 Pa, 318.956 K): a miss on 1e-6**. Mutation (o_T τ' omitted): every
pair > 1e-2 (min 3.66e-2, Z_L at TH-C2/E; Ḣ's >= 0.999), so the falsifier bites. Diagnosis (not a
ruling): the column is cp_L,T τ' + cp_L,P, each accurate on its own (cp_L,T against constant-P
central differences converges to 1.4e-8 at step 1e-5 T; cp_L,P to 2.5e-8 at ±500 Pa; τ' within
1e-12 by G1.2); along saturation the difference stays at 1.2e-6 to 1.4e-6 for steps 1e-5 and
1e-6, 8.4e-7 at 3e-5, 2.5e-7 at 1e-4, 6.4e-8 at 3e-4, 6.7e-7 at 1e-3. cp_L near its minimum
(about 308 K) changes by 2e-8 relative over the stencil, so a per-point value noise of order
1e-12 J/(mol K) (the re-opened liquid root and Tsat solves) is 1e-6 of the difference: the
falsifier, not the column, is the likely limit. **Needs (design lane):** whether G1.7's o_p
includes cp at TH-C1/C at 1e-6, or the reference for cp is formed otherwise (a wider step, the
composed partials). Not chosen here. Recorded as `xfail(strict=True)` on the one parameter
`test_g1_7_p_columns_against_central_differences[TH-C1/C-0.0-cp]` (the G1.5 pre-A4 pattern); no
tolerance widened, no case dropped. Work that does not depend on it continued.

## DECISION F6GAP-9 (engineer 9, 2026-12-21): G1.10 built on `phase_check` with the capture's claim
`tests/f5/test_f6gap_gap1.py::_checked` forms the claim as `capture` does (empty slot dropped on
this route) and check (5)'s `PhasePoint` as `_phase_point` does (β* from x, tolerance
`KIND_TOLERANCE["molar_flow"]`, no roots: faceless); the report entry lists the point's signature
(both families, as `_phase_report` writes it) with the stability claim `exact`. "Binds" is read as
the claim opening through `open_claimed` on a fresh model with `_off_claim` 0 (D1.1 cause 7 and
the slot predicate); causes 1 to 6 run end to end in the separator D16 case (G1.11) and B3's std
legs. Measured: saturation |value| <= 4.76e-14 (TH-C1/C) at the 11 edges, spec 0.0, no row
`unsupported`; ±1e-5 K at W-450 2.1670290e-7 / 2.1670291e-7 (reference 2.1670053e-7), R-327353
3.1547004e-7 / 3.1547007e-7 (3.1547036e-7), all `fail`; the three-digit check is the ruling's
quoted precision, no new tolerance. β 0.25: both slots, `equilibrium` pass, no `saturation`.

## DECISION F6GAP-PIN-6 (engineer 9, 2026-12-21): the PERF-2 re-take for GAP-1 (rulings A3 §11.2 item 6)
Consumers of F6GAP-PIN-4, PIN-5 and GAP-1's registry move. `F6GAP_MOVED`: F1 c2fc75c6 -> c9fa29e7,
F5D 3ecf8e05 -> e3910dfe, F4 unmoved; comment extended. Evidence (`~/.cache/line07/f6gap-e9/`,
`fresh.sh` = the test's `fresh` run, thread pins 1, core 3): base 6df291d5 (git archive) and head
ee600685 samples equal in every field but digests, timings, load and git_sha (x, checks, outcome,
status, counters equal; F1 `structural_sha256` moves with `model_version`); count files equal but
for `wall_s`; F1's three certificate documents differ in `model_version` alone. `without_perf2`
gains `provides_moved` (with `provides_at`, the P0 lists; `_rows_at` shared with `self_at`, which
is otherwise unchanged): the two composed methods' P0 `provides` (no `flash:PBETA`) restored with
their descriptor digests; asserted load-bearing (without it `registry_sha256` != 1134d5d6), and
every other leg of the test passes it so that each still isolates its own move.
`tests/test_perf2_reconstruct.py` (thread pins 1): 32 passed, 8 skipped (was 2 failed).

## MEASURED F6GAP-B3 (engineer 9, 2026-12-21T06:01Z): the end measurement at 5bab4d67 (rulings §4.4)
`~/.cache/line07/f6gap-e9/b3.sh` through run.sh (serial, thread pins 1; log `~/.cache/line07/f6gap-e9-b3.log`):
`f6_equivalence.py --write` rc 0, `f6_parity.py --write` and `--check` PASS (3 families, closed []),
`f6gap_reference.py --check` PASS (38 claims). Summary: record sha256 65fedc99...; ids frozen 9 observed 9, missing,
extra, duplicates, skipped all empty; the 9 `document_sha256` equal frozen = corpus = case file. Step 1 equivalent 7
of 9 (GP-C1, GP-C2, GP-C3, GP-M1, TH-C1, TH-C2, TH-V1; prediction 7 held); GP-M2 std VERIFIED, legacy
INITIALIZATION_FAILED `isentropic_state_two_phase(M)` (GAP-4, `legacy_refused` in parity.json); TH-R1 std REFUSED
`initializer:cycle` (GAP-3). Step 2 equivalent 3 of 4 (TH-C1, TH-C2, TH-V1; TH-R1 refused on both legs; prediction 3
held). Controls (A4.6): Wilson GP-C1, IAPWS-95 TH-C1, CoolProp TH-C2, all `fails: true` (3 fails). No
`state_point_spec:beta/P` or `flash:PS:zero_amount` refusal left. `tests/f6/test_parity.py` E-F6-20's non-equivalent
list moves to the measured [GP-M2, TH-R1] (rulings §4.2's expected movement; thermal still not at parity);
`tests/f6/test_equivalence_run.py` 10 passed (`test_9_th_c2_live_matches_the_record` passes after the write).

## DECISION F6GAP-B9 (engineer 9, 2026-12-21): the code-health rises against ba10a9ae, each with its reason (for the orchestrator)
`codehealth diff --base ba10a9ae --head <head>`: DIFF FAIL, debt over touched files 160.3 -> 179.9 (fell 2.0 in 1
file, rose 21.6 in 4; shape functions 240 -> 253, cognitive 1381 -> 1469). Attributed per commit (`codehealth diff
--base c^ --head c`):
- `phase/flash.py` 46.0 -> 55.4: cc1f3a06 +1.0 (GAP-2's zero-amount screen in the delegated PS retry, rulings §3.2),
  29220f19 +6.2 (the saturated-β route in `flash()`, rulings §2.2: "one implementation, the flash layer and the
  material layer read it alike"), 53aa034e +2.2 (`_checked_beta`, DECISION F6GAP-5). New capability where the ruling
  puts it.
- `phase/fixed_set.py` 36.8 -> 39.0: 29220f19 (PBETA in the C = 1 two-phase reduction, rulings §2.2 names it).
- `material/model.py` 22.0 -> 30.0: 95a61be0 +11.0 (E1 and E2, rulings §2.2), b5588929 -3.0 (A4 `_chained_row`).
- `verify/phase_check.py` 8.0 -> 10.0 and `large_file` (nloc 1024 > 1000): f28c99b8 (the saturation row on this
  route, `_saturated_pair`, `_incipient`, `_recreated`, `_saturation_pair`, rulings §2.4 items 2 and 3).
- `thermo/wilson_ig_v2.py` 38.0 -> 36.0 (fell); `verify/v2_certificate.py` rose at f28c99b8 and fell back at 3cefd57d.
No paydown in the trial: a move out of `phase/` or `material/` changes `compiler_sha256` (pin, PERF-2 `F6GAP_MOVED`,
F0 M2) and the candidate after B3 was measured. Paydown items: (1) the saturated-β flash route to its own module
(`phase/saturated_beta.py`, the CH07 `pure_saturation.py` pattern); (2) the four saturated-β certificate functions to a
module beside `phase_check_reads.py`, which brings `phase_check.py` under nloc 1000 without a compiler move (no `verify/`
module is in `COMPILER_MODULES`, checked). Alternative: pay (2) down before the candidate (bit-identical; B3 then re-run at that SHA). Reversible
by: doing (2) in its own commit and re-running B9.

## DECISION F6GAP-S6-A5 (engineer 10, 2026-12-21): S6 ruled by A5; G1.7 against D4 at r 2e-3
Rulings A5 §13.5 item 1, built as given: `tests/f5/test_f6gap_gap1.py` G1.7 only. `P_STEP: Final = 2e-3`;
`_p_stencil` re-opens the XP point at `p * (1.0 + j * P_STEP)`, j in (-2, -1, 1, 2), and returns the four
evaluations; the reference is `(8.0 * (o[1] - o[-1]) - (o[2] - o[-2])) / (12.0 * P_STEP * p)`; `P_REL = 1e-6`,
`MUTATION_REL = 1e-2`, the mutation and the per-pair print unchanged; `_p_case` and its strict xfail removed (plain
product of cases and items). Run (main `.venv`, thread pins 1, serial, `-s -rxXs`): the module 102 passed, 0 xfailed,
xpassed or skipped, 115 s. A5.1: 55 pairs, worst 4.679e-9 (cp_L, TH-C1/C), next 1.542e-10 (cp_L, W-101325, each beta),
every non-cp pair <= 5.971e-11 (v_V, TH-C1/C), Hdot <= 1.080e-11: fact 5 reproduced to 3 digits. A5.2: mutation min
3.657e-2 (Z_L, TH-C2/E), Hdot's 0.9994 to 1.415. A5.3: 30 test ids (5 cases x 6 items, 55 pairs), the same list as
at a724106c (collected and diffed), all 30 pass. STOP F6GAP-S6 closed.

## DECISION F6GAP-B9-P2 (engineer 10, 2026-12-21): paydown (2), the saturated-beta certificate functions moved
Orchestrator's ruling (DECISION LINE07-F6GAP-B9, main): paydown (2) now, own commit, bit-identical. New module
`src/openflowsheet/verify/phase_check_saturated.py` beside `phase_check_reads.py` holds, moved verbatim (AST-equal to
bb05766e's definitions; every remaining definition of `phase_check.py` AST-equal too): `_saturated_pair`, `_incipient`,
`_recreated`, `_saturation_pair`, and with them `_edge` (read by `_recreated`) and the constants `TAU_TM`, `CATEGORY`
(read by `_saturation_pair`). Build choice: those three move with the four so that the new module needs nothing of
`verify.phase_check` at run time (no import cycle; the `phase_check_reads.py` pattern, TYPE_CHECKING import of
`PhasePoint`, `_One` only); `phase_check.py` imports all of them back, so `phase_check.TAU_TM`, `CATEGORY` and
`__all__` are unchanged for every importer. Alternative: import `TAU_TM` from `tpd_search` and restate `CATEGORY`
(two definitions of one constant). Reversible by: reverting this commit. `v2_certificate.py` imports
`_saturated_pair` from its new home; `tests/f5/test_phase_check_c1.py`'s R-016 import scan covers the new module. No
`verify/` module is in `COMPILER_MODULES`: no pin moves. Proof (`~/.cache/line07/f6gap-e10/paydown.sh`, log
`~/.cache/line07/f6gap-e10-paydown.log`, .venv-testmap -n 8, thread pins 1): the phase-check and certificate
consumers (tests/f5 delegated_verifier, f6gap_gap1, flash_specs_w2b, phase_check_c1/cgt1/fluid, stab1_coverage,
vs1_*; tests/w3 hr1_reads, w3s1_*, w3s2_claimed_edge, w3_trial_path, component_separator; tests/f6;
test_perf3_verifier_bookkeeping, test_evidence_manifests, test_f1_builtin_identity, test_perf2_reconstruct): 1977
passed, 28 skipped, 1 xfailed (test_cycle_start, standing), **1 failed:
`tests/f6/test_vr3_specification_check.py::test_sc20_the_coverage_matrix_and_f0_hold`** (asserts 54 VERIFIED in the
committed matrix; the matrix says 56 since 4fca68a0, G1.11; reads a JSON, independent of this move; DECISION
F6GAP-10). F0 PASS M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
`f6gap_reference.py --check` PASS (38 claims). codehealth: `phase_check.py` nloc 986 (was 1024), `large_file` gone,
file smells none; the new module debt 0, nloc 52.

## DECISION F6GAP-10 (engineer 10, 2026-12-21): SC20's VERIFIED count follows G1.11's matrix move (54 -> 56)
`tests/f6/test_vr3_specification_check.py::test_sc20_the_coverage_matrix_and_f0_hold` asserts the committed
coverage matrix's VERIFIED count; it read 54 and the matrix holds 56 since 4fca68a0 (G1.11: the separator rows on
`composed.iapws95-v1` and `composed.coolprop-heos-v1` to `built`, counts 56 / 5 / 17 / 52 / 26 as ruled). It passed at
the pinned base ba10a9ae (B9's base run, tests/f6 0 failed), so it is a consumer of G1.11's move missed at 4fca68a0,
not a standing failure. The assertion moves to the ruled 56 and the docstring names the move; no other count moved.
Reading: the ruling names the count, so this is a consumer of a named move (B8 (2)), not a re-pin of an equivalence
check. Alternative: a STOP to the orchestrator. Reversible by: reverting this commit. Test: 1 passed.

## MEASURED F6GAP-B9-2 (engineer 10, 2026-12-21): B9 re-run after paydown (2)
`codehealth diff --base ba10a9ae --head 74eba913` (log `~/.cache/line07/f6gap-e10/b9.log`): DIFF FAIL, 8 touched files,
debt 160.30 -> 179.90 (fell 2.0 in 1 file, rose 21.6 in 4; relocated share 10.80); shape functions 240 -> 253,
cognitive 1381 -> 1469, params 656 -> 697, function nloc 4382 -> 4564. Per file: `material/model.py` 22.0 -> 30.0,
`phase/fixed_set.py` 36.8 -> 39.0, `phase/flash.py` 46.0 -> 55.4, `thermo/wilson_ig_v2.py` 38.0 -> 36.0,
`verify/phase_check.py` 8.0 -> 10.0 (function smells of f28c99b8's rows; no `large_file`: nloc 986 < 1000);
`verify/phase_check_saturated.py` new, debt 0. Difference from F6GAP-B9: `large_file` cleared, debt totals unchanged
(the smell carried no debt points). Every rise is DECISION F6GAP-B9's, read and accepted by the orchestrator
(LINE07-F6GAP-B9); paydown (1) (flash route to its own module) is on the code-health backlog.

## DECISION F6GAP-11 (engineer 10, 2026-12-21): two derived files regenerated for the named registry and matrix moves (flagged)
B8 at the first candidate 31f1cadf found two consumers of B8 (2)'s named moves (registry: `flash:PBETA` provided by
`composed.iapws95-v1` and `composed.coolprop-heos-v1`; matrix: G1.11, counts 56 / 5 / 17 / 52 / 26) left stale:
(1) `docs/derivations/scripts/x10g_reference.py --check` FAIL (on main 25b46005 the same script PASSes, so not
standing): `--write` moves exactly committed `built` 54 -> 56, `limitation` 19 -> 17, `flash:PBETA` added to the two
methods' `provides`, and the two separator `flash:PBETA` limitation rows removed; nothing else. (2)
`tests/test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today` failed on
`capability_page/valid/two_property_methods.json`; `scripts/t07_schema_fixtures.py --write` (writes only differing
fixtures) rewrote 4 fixtures (capability_page valid and invalid, capability_descriptor valid and invalid): in each, the
two methods' `provides` gain `flash:PBETA` and their `descriptor_sha256` and `self_sha256` move (iapws95-v1 dfb080d9 ->
0ef240aa, coolprop-heos-v1 849cfc47 -> 386cd7b3), and the page's `registry_sha256` becomes the branch's pinned
b3c3d6be (DECISION F6GAP-PIN-2). Reading: consumers of moves the rulings name (B8 (2)), regenerated by their own
generators, not re-pins of an equivalence check. Alternative: a STOP to the orchestrator. Reversible by: reverting
this commit. Tests: `test_t07_w5e_application_results.py`, `tests/f6/test_coverage_ci.py`,
`tests/f6/test_admission_sides.py` 77 passed; `x10g_reference.py --check` PASS. No `src/` change.

## DECISION F6GAP-MERGE-1 (engineer LINE07-F6GAP-MERGE, 2026-12-21): the merge of `main` 907ca69d, three conflicts
Merge e23a708b of local `main` 907ca69d into wp/F6GAP 9175f733 (brief `docs/briefs/LINE07-F6GAP-MERGE.md`). `main` had
moved from the brief's c0290e9d by one `docs/LINE07_STATE.md` commit (907ca69d); merged as it stood. Resolutions:
(1) `docs/adr/0059-evidence-work-package-ids.md`: both "Amendment 9" kept; F6GAP's (2026-12-20, `F6WO6` recorded and
`F6GAP`) stays 9, CH07's (2026-12-21) renumbered Amendment 10, its text kept and a merge note appended (the pattern
order after the merge; frozen evidence citing "Am9" for CH07 means Amendment 10). A grep of the merged tree finds no
live reference to "ADR 0059 Am9" meaning CH07 (CH07's commit subject cites "ADR 0059 D3"; `docs/CH07_DECISIONS.md`
and `evidence/CH07/` cite no amendment number), so nothing else was edited and no frozen text is stale.
(2) `schemas/evidence-manifest.schema.json`: `...|F6WO6|F6GAP|CH07)$` (dates' order). (3)
`tests/test_evidence_manifests.py`: `F6GAP_ALTERNATIVE` then `CH07_ALTERNATIVE`, the schema's order; CH07's admitted
and refused ids kept. Schema pin: none exists (no tracked file holds the schema's content hash, apart from the frozen
`release/rc-trees/*.json` records of earlier releases; 23c4b14a is a commit, not a pin), so none moved. Alternative:
CH07's text kept as Amendment 9 and F6GAP's renumbered (rejected: the brief orders by date). Reversible by: re-doing the
merge. The auto-merged `src/` (CH07's `_Frame` moved to `phase_check_reads.py`, imported back by `phase_check.py`)
needed no edit. Re-measure of B1-B9 at e23a708b: `docs/CAP2_ACCEPTANCE.md` "Re-measure at e23a708b"; no B1-B7a number
moved.

## DECISION F6GAP-B9-BL (fix-round engineer, 2026-12-21): the B9 paydown items named on the code-health backlog
Appended to DECISION F6GAP-B9 (review `docs/reviews/F6GAP-review.md` 18596dd0, should-fix 1). The `material/model.py`
rise (`_evaluate_two_phase` 2.0 -> 7.0, `_two_phase_outputs` 0 -> 3.0; 22.0 -> 30.0 over the file) goes to backlog item
**LINE07-CH-BL-TWOPHASE**: a `_TwoPhase` field for the empty-family amounts in place of the `n if empty else ...` pair,
done at the next planned `COMPILER_SHA256_PIN` move so that it costs no pin of its own. Paydown (1) (the saturated-beta
flash route to `phase/saturated_beta.py`, the CH07 `pure_saturation.py` pattern; it moves `compiler_sha256`) is backlog
item **LINE07-CH-BL-SATBETA**, the "code-health backlog (next CH pass)" of DECISION LINE07-F6GAP-B9 on `main`. No
backlog file with ids exists (`docs/LINE07_RULES.md`, `docs/CH07_DECISIONS.md` name none); the ids follow the line's
`LINE07-<TOPIC>-<NAME>` form (as LINE07-TESTHEALTH-MPDPS in `docs/LINE07_STATE.md`'s backlog line) and are recorded
here; the orchestrator carries them into the state file's backlog line on `main`. Alternative: a new backlog file in
`docs/`. Reversible by: moving the two ids to such a file.

## 2026-12-21 CI1 (run 50806480342 at 5cf48f1a), orchestrator

- DECISION F6GAP-CI1-1 (consumer missed by the re-pin): `tests/test_rel_wheel_f2.py::test_the_registered_m3_at_c` pinned GP-C1's pre-A1 `artifact_r0_sha256` 6e6ab158...; F0's corpus holds 28cead06... since the 13-row re-pin (F6GAP.A1, `evidence/F6GAP/f0-repin-A1/f0-diff.json`). Literal updated; red on default-install, macOS and locally. The consumers run before the push did not select this file (lesson for the 0.8 command manifest: every test that echoes an F0 pin is a consumer).
- DECISION F6GAP-CI1-2 (guard order): GAP-1 makes `composed.coolprop-heos-v1` provide `flash:PBETA`, so `test_6_the_delegating_rows_are_refused_typed[composed.coolprop-heos-v1]` took the `provided` branch and compiled without CoolProp on legs without the extra (default-install, macOS; W3-CI1 F). `require_coolprop()` now precedes both branches; the admission assertion is still judged everywhere.
- DECISION F6GAP-CI1-3 (T at W-450): `test_g1_4_values_at_w450` asserted `t == 450.0`; macOS gives 449.9999999999998 (2 ulp). T is the saturation solve's output at W-450's P, and F6GAP.G1.4 (rulings §2.7 row 4) registers no T clause, only h and H/n within 1e-12 rel; the test now judges T at the same 1e-12 rel. Not a relaxation of a registered assertion. Alternative: keep bitwise T and mark it Linux-only. Reversible by: reverting the one line. The macOS h clauses were not reached in CI1 and are judged by CI2.
- DECISION F6GAP-CI1-4 (G1.9 R134a bounds off the reference host): G1.9 (rulings §2.7 row 9) registers the message "exactly", with CoolProp's p_sigma bounds [962.7481429511513, 4053023.446630308] measured on ref-x86-64. aarch64 (CI1) gives [962.7481429511481, 4053023.446630397] (3.3e-15, 2.2e-14 rel). The test keeps the exact string on (x86_64, Linux) and elsewhere asserts the code, P and both bounds within 1e-12 rel. **For the design lane's ruling round** (a G1.9 erratum naming the platform of its digits). Alternative: exact everywhere and an aarch64 xfail. Reversible by: reverting the test edit.
- DECISION F6GAP-CI1-5 (TH-C2 live record off the reference host): `tests/f6/test_equivalence_run.py::test_9_th_c2_live_matches_the_record` compared the live S11-TH-C2 run with the record bit for bit; on aarch64 CoolProp moves `max_ratio` (heat_rate 3.6e-09 -> 7.2e-09, temperature 0.0 -> 1.71e-07), every verdict field equal. The test keeps the bitwise comparison on (x86_64, Linux); elsewhere every field but `max_ratio` exactly and every `max_ratio` <= 1 (the equivalence criterion). For the design lane's ruling round with CI1-4. Reversible by: reverting the test edit.
- CI1 categories (all legs read 16:30Z): (1) stale GP-C1 pin consumer, every check leg and default-install (CI1-1); (2) CoolProp guard order, default-install, macOS, windows (CI1-2); (3) bitwise T at W-450, macOS (CI1-3); (4) CoolProp last digits on aarch64, G1.9 and TH-C2 live (CI1-4, CI1-5); identity job a consequence (no leg uploaded artifacts: "G05 needs two platforms; found 0"); codehealth informational (B9's accepted rises).
