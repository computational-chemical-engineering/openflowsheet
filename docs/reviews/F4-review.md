# F4 review: method boundaries, the verifier's part, the refused scalar trial (`wp/F4-WO4b` at dc3bd812)

Reviewer (design lane), 2026-12-22. Brief `docs/briefs/LINE07-F4-REVIEW.md`; diff 6f732a43..dc3bd812. Specification: ADR 0063
D4, D5, D8 and E-F4-1 to -8; Q1.A6, Q1.R3, Q2.R1 to R9, Q2.A5, Q2.A9 (a); ADR 0064 64-m; `docs/derivations/F4-BND-design.md`. The slice
review is not repeated. Not a sign-off. Probes: `~/.cache/line07/f4review/p*.py` (one core, not committed), numbers below.

**Verdict: merge yes, after three must-fixes (M-1 to M-3).** The dispatch is right in every run I tried: 11 `std.*` units with the
override on the unit, on the rest, and on all; a recycle with the override on each of its four units, and the tear on either
boundary connection of the valve; zero flow; two-phase streams; a registered pair with different native references. No input was found that
gives a wrong number with a method whose reference state is right. What is missing is what would tell a user, a test or the
certificate that a reference state or an assignment is wrong. The three fixes are small, move no existing run's bytes and touch no
`COMPILER_MODULES` file (M-3 moves the catalogue SHA in its two fixtures and the generated page once more).

## Must fix

**M-1. The Q1.A6 run test passes with the consumer's reference state wrong by 10 kJ/mol.** `tests/f4/test_bnd_boundary.py:165-171`.
`h_res` is the difference of two composed Ḣ, so it contains the reference error it should expose. Planted `t4.ig-v1`'s NH3 anchor
value 1.0e4 J/mol off its own face (`plug/wrong_anchor.py`): all 24 tests of `test_bnd_boundary.py`, `test_bnd_plumbing.py`,
`test_boundary.py` pass; jump −34.33 K for −10.16 K, `h_res/c_p^ig` −34.01 K "agrees" to 0.9 %, H2's duty 7099.58 W for
6599.58 W. This is E-F4-4's primary evidence, and design D7 calls the expectation independent. **Fix:** take `h_res` from the
native PR face without any shift (`CubicPR.evaluate` h at (T_A, P, n) minus `ideal_gas`' mixture h); it is −321.593439264145
J/mol against the test's correct −321.593439264143 and −1079.17 under the fault. Add the fault as the test's mutation control.

**M-2. The certificate takes the assignment of methods to units from the run.** `verify/v2_certificate.py:498, 716, 1384, 1463, 1706`;
DECISION F4-WO4c-3. The verifier re-evaluates each side on a fresh composition, but which composition a point or stream belongs
to is `solver_model.point_composition` and the topology's `stream_methods`. Three planted dispatch faults, all `CONVERGED`,
`VERIFIED`, no row failing: (a) H2's override ignored (ĥ(c3) −1320335.9 for −1314909.7 J/kg); (b) c2, produced under `t4.ig-v1`,
keyed `cubic.pr-v1` (ĥ(c2) −2153952.7 for −2126967.9 J/kg, `specification.T_H1` passes under the wrong method, `model_version`
equal to the correct run's); (c) the override on H1 applied to H2. Before this branch a run had one method and the question did
not exist; now the override is the one thing the certificate does not cover, and no artifact but `revision.json` names it.
Precedent for reading declarations from the revision: `V2Evidence.specifications`, `UnitTerms.reactions`. **Fix:** hand the
verifier a copy of the document's `property_methods` and each connection's `from`; fail `state_point.<p>` and
`stream_point.<c>` when the composition's method id is not the revision's for that instance (a derived point: its stream's producer).
No new row, so no certificate without overrides moves. A 15-line prototype (`p12.py`) is silent on both correct runs and names
the wrong points and streams in (b) and (c). Test: the three faults, not `VERIFIED`.

**M-3. The `refused` notice tells the user something false.** `messages/catalogue/notices.yaml:241-242`: "Nothing is needed. A
converged run with flow in the stream reports the difference." With registered methods: `cubic.pr-v1` -> sink under
`composed.pr-c1-v1` at 5e3 Pa (below its 1e4 Pa) is `CONVERGED`, `VERIFIED`, with flow, and reports `refused`. The consuming (or
producing) method cannot represent the stream at all. **Fix:** the text says, for `refused`, that one of the two methods has no
state at the stream's (n, ĥ, P), that the stream lies outside its range or the reference states disagree, and that the
assignment should be checked. The codes and args stay.

## Should fix

**S-1. A wrong reference state is `VERIFIED` (needs a decision; I would do both parts, the first now).** `methods/convention.py:155`.
(a) A method that names `ELEMENTAL-ref-v1` as its native convention gets no shifts, and the records' formation data are never
read. Probe: `t4.ig-v1` so declared: `VERIFIED`, `energy_balance.overall` pass, shifts `{}`, H2's duty **23784.28 W for 6599.58 W**,
the boundary notice `refused` ("Nothing is needed"). No registered method does this (native ids `PR-C1-ref-v1`, `IAPWS95-ref-v1`,
`COOLPROP-DEF-ref-v1`, `WILSON-IG-ref-v1`); an extension can. Correction: shift on `ELEMENTAL` always
(`... == native_convention and convention != ELEMENTAL`); probe `p26.py` then gives −10.164007175308484 K. `convention.py` is in
`COMPILER_MODULES`, so this moves `compiler_sha256` once and nothing else (no registered method takes the branch). (b) An anchor evaluator that
disagrees with its own face (M-1's fault) cannot be seen by any energy row: both sides share one ĥ, so the rows close by
construction. An independent check exists: pure c on both sides at (T°, low P), both on the convention. `cubic.pr-v1` against
`t4.ig-v1` at 1 Pa: at most 5.6e-4 J/mol over the five components; 1.0e4 under the fault, 4.6e4 and 7.5e4 under (a). State, tolerance and
components it applies to (both sides anchored `ig`, within both ranges) are a design-lane line in D5; F4-WO6 or a tail item.

**S-2. A bridged consumer is not reported.** `material/boundary.py:146-157` (`as_notice`), `application/v2_compiled_run.py` `_notices`.
Q2.R8: the bridge is carried and its δ "appears in the reported T jump". Probe (`p8.py`): X with formation in `l` (−1.0e5) and `ig`
(−6.0e4 J/mol), producer liquid-only, consumer ideal gas: `VERIFIED`, jump **−266.67 K**, the report holds `anchor_bridged(t4.ig-v1, X,
l->ig)`, and none of the ten files of the run contains the word. The design's reason (D6: "the bridges are its composition's")
fails because nothing writes the composition's either; the code is catalogued as a notice and has no emitter. Correction: `_notices` adds
each report's `bridges`. Not reachable with today's registered methods and legacy records; reachable with project records or an
extension.

**S-3. `admit_boundaries` compares a basis with itself.** `application/v2_method_sets.py:136-139`: both sides get the same
`true_basis` object, so `species_basis_incompatible`, `species_dropped` and `method_boundary_conversion` cannot occur in a run.
Acceptable in 0.7 (one definition per connection), but it must be said (ruling 7), and the hard-coded `true_basis` should be
`material.definitions.species_basis(entry, charges)`, so a group basis is not silently read as a true one.

## Notes

- N-1. A dormant recycle leaves s4 at about 1e-33 mol/s (the same without a boundary), and the notice then reports a 4.735 K jump
  as if the stream flowed. `boundary_jumps` tests exact zero, as Q1.R4 says; harmless.
- N-2. An unknown or misspelt override id is refused `construct_unavailable(property_methods, F6-WO5)`: typed, but it names neither the
  instance nor the method and tells the user to wait for a later version.
- N-3. Only tests call `admit`, `method_set_shifts`, `record_anchor`, `anchor_rule`, `convert` and `side_of` (about 50 of
  `boundary.py`'s 268 lines). Keep `admit` and `convert` (D5's text); the mutation seam `anchor_rule` belongs in the tests.
- N-4. The catalogue example pairs `cubic.pr-v1` with `composed.wilson-ig-v2`, which cannot share records (`records_not_delegable`).
- N-5. A liquid read by a gas-only method is admitted (pump and flash probes: −114.8 K, `VERIFIED`). D5 has no phase clause; the jump is
  the only sign. The jump also says nothing about a different vapour fraction at equal T.
- N-6. Pre-existing, not this branch (same on 6f732a43): with n_NH3 exactly 0, `composed.pr-c1-v1` is UNVERIFIED at every point,
  although its LIQUID (pure NH3) cannot form.
- N-7. Code health against `main`: only `boundary.py` rises (0.0 to 1.0, logged, F4-WO6a-2); touched files fall in total.

## Rulings

1. **Conservation.** Component amounts, P and ĥ (so Ḣ) are single variables of the connection, equal on both sides by construction; T
   jumps. Accept. Measured: Q, each side's fresh Ḣ at its own T against ṁ ĥ 2.1e-16 relative; recycle, overall against the heater's
   duty within 1e-11 W in 2234 W, and the duty bitwise equal with and without the boundary around a valve. The jump is stated to the user
   as a run-evidence notice, not in the certificate; a bridge is not (S-2). **A wrong anchor or a claimed convention passes as
   `VERIFIED`** (S-1); a wrong record does not (records come from the one lock, delegating methods refuse foreign ones); a wrong
   basis cannot arise in 0.7 (S-3). The registered pairs are sound: `cubic.pr-v1` | `composed.pr-c1-v1` agree within 2.3e-13 J/mol per
   component; `composed.iapws95-v1` | `composed.coolprop-heos-v1`, two independent codes, within 2.7e-9 J/mol at three states.
2. **Verifier.** It never reads the `BoundaryReport` and writes no boundary row; it recomputes both sides' points from the lock, but
   trusts the run's assignment: must-fix M-2. The jump is computed by the run on the solver's model and is unverified; right for a
   notice, to be stated.
3. **Refusals.** Accept. Typed and reached at run level: `anchor_unavailable`, `convention_mismatch` (two native-convention cases),
   `records_not_delegable`, `property_methods:side`, the object form, `instance_missing`, `id_duplicate`. Unreachable in a run:
   `species_basis_incompatible`, `method_boundary_conversion` (S-3). Zero flow is a typed notice reason; a recycle and a tear on a
   boundary connection need no refusal (both `VERIFIED`, the hint's T read under the producer). Missing: none; wrong text, M-3.
4. **Identity.** Accept. One lock row per (substream, method); the lock and x do not depend on override order; an override naming the
   default leaves lock and x unchanged; moving an override moves `model_version`; without overrides nothing but `compiler_sha256` moves
   (the engineer's F0 and byte probe, not repeated). Bundles of both registered pairs replay `exact_replay`, `MATCH`, both methods in
   `extensions_used`.
5. **F4-WO6a.** Accept: 64-m and STAB1.A17 (b) state this case, and the former result was a false pass on a NaN (base: `ValueError`).
   Reach: with NH3 present at 5 MPa, UNVERIFIED from 390 K up, VERIFIED at 350 K. **Reading "refused" as "no such phase" is a trap**: the face
   sets `present` false for every refusal, and at 199 K the message is `out_of_domain`, at 390 K `no_liquid_root`. **A narrower
   amendment is sound**: a new end class `absent`, only where the model states that its complete root set at (T, P) holds no root of its
   kind, only for the scalar test (its one admissible composition, so nothing is left unsearched), and only when another
   candidate with the same equation of state covers that composition; also a model with no component in the support. The C = 1 path
   already reads it so (IAPWS-95 at 500 K, 1e5 Pa: LIQUID refused, `pass` `exact`). Not for 0.7's F4; an F5 tail item.
6. **DECISIONs not accepted.** F4-WO4c-3 as far as "the assignment is the solver's" (M-2). F4-BND D6's reason for leaving out the bridges
   (S-2). F4-WO4b-3's finding is superseded: a registered pair with a physical jump exists (next line). All others accepted, R3 (m2)
   and R4 (the producer's T, which is Q1.R3) included.
   F4-BND R1 answered: over all legacy record files two sets carry two composing methods: `m01` (PR | PR-C1; two-phase at 260 K, jump
   **0.2295 K**, `VERIFIED`) and `s07` water (IAPWS-95 | CoolProp, jump −2.8e-11 K, `VERIFIED`). Add both as run tests of Q1.A6.
7. **Exits.** Met: E-F4-1 and E-F4-3 (slice and X08 manifests), E-F4-5 (slice and F6 manifests), E-F4-7 (X08 manifest), E-F4-8 (F6's run-level test;
   here per method). E-F4-2 met with limitations. **E-F4-4 not met until M-1**; Q1.A1's evidence was not found by name in `tests/f5` or
   the F5 manifests, the close-out must name it. E-F4-6 met, `species_basis_incompatible` at module level only. Limitations the manifest must
   state: Q1.A6 rests on a test-only ideal-gas method unless the registered pairs are added; m2 is not a γ-φ method; Q2.A5's reacting
   refusal is a function no route calls (the v2 route gives the notice `reaction_heat_datum`, ADR 0065 Amendment 9-6); one method set
   per unit, no `side`, no object form; energy rows cannot detect a wrong reference state (S-1); the jump is unverified; a run
   refuses no basis conversion because none can occur; F2's `validate` still refuses native method ids (F4-WO4c-8).
8. **Tests that pass with the feature broken.** `test_wo_b_2_q1_a6_run` (M-1); no test plants a dispatch fault into the certificate (M-2):
   `test_wo_a_6` swaps the verifier's provider, which any value comparison sees; `test_boundary.py`'s Q1.A6 has a 2.27e-13 K jump and
   duties defined from the Ḣ they are checked against. `test_wo_b_4` now pins a limitation, not the mechanics. Needless complexity: N-3 only.

## ADR text owed

- **ADR 0063 D8** (with M-2): "The verifier reads each instance's method set from the revision; a point or a stream composed under
  another method fails its check."
- **ADR 0063 D5**, as built: one method set per instance, an override is a registered method id, `side` and the object form refused; a
  stream's T, derived specification and check are the producer's; the report is the notice `method_boundary` or
  `method_boundary_unevaluated` with the consumer's `anchor_bridged`; a non-identity C is refused `method_boundary_conversion`. Add the two
  codes to "New catalogue codes".
- **ADR 0063 D4** (S-1 (a)): on `ELEMENTAL-ref-v1` the shifts are always computed. D5's reference check only if S-1 (b) is adopted.
- **ADR 0064 64-m:** nothing now; the `absent` amendment of ruling 5 is a separate proposal.

## Not established

F0, the wide and surface suites, lint and types (the engineer's runs; the orchestrator's run at dc3bd812 is queued); the CLI, HTTP and MCP
routes; PERF and the cost of the extra fresh compositions; the VCM case; a group basis in a run (three forms I tried were
`schema_invalid` at parse); entropy across a boundary beyond the compressor and turbine probes; `t4.ig-v1` under `std.component_separator`
ends `EVALUATION_ERROR` with and without a boundary, so I took it for the test method's and did not trace it.
