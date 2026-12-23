# Draft: release notes for 0.7.0

Working text for the 0.7.0 entry of `CHANGELOG.md` (LINE07-REL070-NOTES, 2026-12-22). Everything below "The entry" is meant to be moved there
at the cut. Each claim names its evidence in an HTML comment. Paths are in the repository; `(main)`, `(wp/F4-WO4b)` and `(wp/F6-FIX)` say where a path
lives until those branches merge. `PENDING(<id>)` marks what was open when this was written; the list of them is at the end.

---

## The entry

## v0.7.0: PENDING(REL070): date, release candidate, gate table, verdicts

*0.7 is the multiphase core and the generic units. A flowsheet can now be written in the version 2 document with units that work on any suitable
property method, and the solver finds the phases itself. Flowsheets written for 0.6 run as before.*
<!-- docs/roadmap/roadmap.md "### 0.7"; scope card ofs-line06-rest, R-1070 -->

### In short

- **New:** generic `std.*` units, property methods chosen per flowsheet and per unit, phase discovery up to two liquids and a vapour, a
  decanter, energy connections, steady controllers, reusable templates, transport properties, an adsorbed phase, and a heat-capacity fit.
- **Good for:** steady flowsheets where you do not know the phases in advance: a turbine that may end wet, a decanter, a chloride plant with recycles.
- **Not for:** dynamics, distillation columns and kinetic reactors on the new route (there is no `std.*` unit for them), sizing and costing hooks, or any result you need validated against plant data.
- **For an existing user:** nothing to change. The `syn001.*`, `c1.*` and `thermal.*` units stay, and no released solution value moved.
  <!-- F0 PASS M1 to M9: docs/F4_DECISIONS.md F4-WO6 (wp/F4-WO4b); docs/F6_DECISIONS.md F6-WO8c; none closed: benchmarks/f6/parity.json -->

### Generic units (F6, X10; ADR 0065)

- Thirteen process units and one controller: `std.feed`, `std.sink`, `std.mixer`, `std.splitter`, `std.valve`, `std.heater`, `std.pump`, `std.compressor`,
  `std.turbine`, `std.flash`, `std.decanter`, `std.conversion_reactor`, `std.component_separator` and `std.pid`.
  <!-- src/openflowsheet/registry/builtin/std.json; src/openflowsheet/std/ -->
- **A textbook turbine needs no declared phases.** Steam expanded from 3 MPa, 623.15 K to 75 kPa ends wet, and the solve finds that itself.
  The result is `VERIFIED` and agrees with the registered reference to 7e-16 relative in the work.
  <!-- benchmarks/f5/fb04/; evidence/F8/eca9f96541a82d1008a13cd212cac0fbef84d7c2/manifest.json F8.S-2; docs/derivations/L07-SPEC1-rulings.md section 4 -->
- **The coverage matrix is complete:** every pair of unit and property method is either built, with a case that verifies, or refused with a reason.
  `std.pid` has no material stream and therefore no case in the matrix.
  <!-- benchmarks/f6/coverage-matrix.json; evidence/X10g/58875472550ba3ed3c50fb90b15cd7b496f20665/manifest.json X10G.E-F6-4; R-1098 -->
  PENDING(REL070): the counts at the release candidate (`scripts/coverage_matrix.py --check`).
- **Seider's vinyl chloride process** runs with recycles and compares with the book's Table 2.7: 160 cells, none outside the registered tolerance; the
  largest temperature difference is 2.35 K (tolerance 3 K). This is a comparison with a published flowsheet, not validation against a plant.
  <!-- evidence/W3/20dd603f58ee51ae7ac57d3a3d54d42ec74c4edb/manifest.json VCM.A13 and limitations -->
- **Equivalence with the legacy units** is PENDING(L07-6, E-F6-6). Measured so far: on the 9 corpus cases that can be compared, the first step gives 8
  equivalent; on the ninth (GP-M2) the legacy turbine refuses a two-phase isentropic outlet and `std.turbine` solves it. The second step
  (native against elemental reference) holds for 3 of 4 cases: on the Rankine case TH-R1 the elemental leg ends `ACTIVE_SET_CYCLING`. 78 corpus cases
  are `equivalence_pending`.
  <!-- docs/F6_DECISIONS.md F6-WO9a; benchmarks/f6/equivalence.json; card ofs-line07-f6wo6-gap4; docs/derivations/L07-SPEC1-rulings.md 2.4 -->
  <!-- If and only if G4.3 and G4.4 are met at the RC, replace the item by the sentence G4.5 allows: "`std.*` is equivalent to the legacy units on every
  compared corpus case (8 of 9; on GP-M2 the legacy turbine refuses a two-phase isentropic outlet, S11.A81, and `std.turbine` solves it VERIFIED); 78 corpus
  cases are `equivalence_pending` (the `syn001` leg and units outside the seed)." Never: "equivalent on the corpus", "on 9 of 9", or an accuracy claim
  for GP-M2's std result. -->

### Energy connections, controllers and templates (F6; ADR 0065 D10, D11, D13)

- **Energy connections** join the duty or work ports of two units, so that the heat one gives is the heat the other takes. The value is positive from
  the `from` unit to the `to` unit. For a heat connection between units that declare their heat path, the certificate has a row `heat_direction` that
  fails when the whole giving side is colder than the whole receiving side. **It does not see a temperature cross:** an exchanger whose cold outlet is warmer than
  its hot inlet can be `VERIFIED`, so compare the end temperatures yourself. The component separator and work connections have no such row.
  <!-- docs/derivations/L07-SPEC1-rulings.md 1.4; tests/f6/test_energy_connections.py; tests/f6/test_heat_direction.py; src/openflowsheet/verify/v2_heat.py:13; examples/heat-recovery.ipynb (370 K case); docs/reviews/F6-review.md ruling 9 (wp/F6-FIX) -->
- **Controllers:** `std.pid` holds a measured quantity at its setpoint by moving a specification or a parameter of another unit. At steady state it is
  an exact condition: either the setpoint is met, or the output stands at a limit and the run says so (`controller_saturated`). A proportional-only law
  is refused in steady mode.
  <!-- tests/f6/test_q5_a11.py; tests/w3/test_w3_signals.py; docs/F6_DECISIONS.md F6-WO7b -->
  PENDING(REL070N-F1): a revision with `std.pid` is refused by the public `validate` and `solve` (`signal_kind_mismatch`), so this item must not be
  released as available before that is fixed. <!-- docs/REL070_DOC_AUDIT.md, finding REL070N-F1 -->
- **Signals** can carry a stream temperature, a duty or another variable from one place to a specification or parameter elsewhere.
  <!-- tests/w3/test_w3_signals.py; tests/f6/test_energy_connections.py PR-1 -->
- **Templates:** a stored revision can be used as a block in another one, several times and up to 8 levels deep, with chosen ports and parameters exposed.
  A flowsheet with templates gives bit for bit the solution of the same flowsheet written flat.
  <!-- tests/f6/test_templates.py; tests/f6/test_template_run.py; tests/f6/test_template_energy.py; docs/F6_DECISIONS.md F6-WO8, F6-MM -->

Limits of these parts:

- **Scaling is as registered, with a thin margin (E-F6-15, met).** On a repeated-stage column of 10 to 100 stages the compile time grows with the exponent 0.564
  in the number of stages and the time per iteration with 1.261 (limit 1.3 for each). All five sizes verify. At N = 100 stages the first solve stagnates and
  the second start, which a failed compiled solve now gets, converges to a `VERIFIED` run. A bundle does not say which start was used.
  <!-- benchmarks/f6/scaling/repropagated.json; docs/F6_DECISIONS.md SCALE-A, DECISION SCALE-A-2 -->
- A controller at its limit can fail when the state there lies across a phase boundary from the setpoint, and such a run can report
  `CONVERGED` with a row out of tolerance; the verifier then fails it, so it is never `VERIFIED`.
  <!-- docs/reviews/F6-review.md S2 and Q-F6-WO7b-E (wp/F6-FIX) -->
- Several interacting controllers: PENDING(F6-FIX). Each loop alone needs at most three attempts; for two loops the search was being corrected.
  <!-- docs/reviews/F6-review.md S1 (wp/F6-FIX) -->
- A stream that returns to flow at exactly the end of the two-phase region (vapour fraction 1) can end `FAILED`.
  <!-- docs/reviews/F6-review.md ruling 4 (wp/F6-FIX) -->
- The certificate judges the flattened flowsheet. Nothing independent checks the flattening of templates itself.
  <!-- docs/reviews/F6-review.md ruling 2 (wp/F6-FIX) -->
- A replay bundle names its templates but does not contain them. Without the template revision in the project, a replay is
  an inspection only (`rerun_unsupported(template_unavailable)`). <!-- docs/reviews/F6-review.md ruling 5 (wp/F6-FIX) -->
- Three checks that the review found too trusting (derived specifications, tracking controllers, parameters set by a signal) are PENDING(F6-FIX).
  <!-- docs/reviews/F6-review.md M1 to M3 (wp/F6-FIX) -->

### Property methods (F4; ADR 0063)

- A version 2 flowsheet names its property method in `property_methods.default`. Available: `cubic.pr-v1` (Peng-Robinson, vapour and liquid, components from
  records), `composed.iapws95-v1`, `composed.coolprop-heos-v1`, `composed.wilson-ig-v2` and `composed.pr-c1-v1`.
  <!-- src/openflowsheet/registry/builtin/; evidence/F4/930d8c758af17aa609cd70592a3b2f5fa303a166/manifest.json F4.E-F4-1, -3 (wp/F4-WO4b) -->
- **One unit can use another method** (`property_methods.overrides`, one method per unit). Enthalpies are put on one reference, so the energy balance closes
  across the boundary, and the run reports the temperature difference between the two methods there (`method_boundary`).
  That difference is information; no check judges it.
  <!-- docs/F4_DECISIONS.md F4-WO4d; docs/adr/0063-F4-property-methods.md Amendment F4-REVIEW (wp/F4-WO4b); F4.E-F4-2 -->
- The verifier reads the method assignment from the flowsheet itself: a unit computed with another method than the one assigned fails
  (`method_not_assigned`). <!-- F4R-3; docs/F4_DECISIONS.md F4-FIX (wp/F4-WO4b) -->
- **A run does not detect a property method whose own reference state is wrong.** Every energy balance still closes, because both sides share one enthalpy.
  The built-in methods agree within 2.7e-9 J/mol, so this concerns methods you add. A check is planned for 0.8.
  <!-- F4R-4; card ofs-line07-f4-adr-review A; docs/adr/0063-F4-property-methods.md (wp/F4-WO4b) -->
- Overrides are exercised with two built-in pairs and test methods only. A reaction with inconsistent reference data gives the notice
  `reaction_heat_datum`, not a refusal. <!-- evidence/F4/930d8c75.../manifest.json limitations (wp/F4-WO4b) -->

### Phase equilibrium (F5, X08, X09; ADR 0064)

- The solver opens each state with a flash and a stability test, and finds one phase, vapour and liquid, two liquids, or two liquids and a vapour. The verifier
  repeats the stability test with its own search. <!-- evidence/F5/7621248755a530c33daea6b367f0ba2023e1085e/manifest.json (main); evidence/STAB1/633ac45a43d901cbcc454af8a7f47b4f1b3685d6/manifest.json STAB1.A0-A9; ADR 0081 -->
- **A decanter** (`std.decanter`) with vapour, light liquid and heavy liquid outlets, verified without a declared phase and replayed bitwise from the installed
  package. <!-- evidence/X08/26932a44de8e54405d007618f16673b138bedcd8/manifest.json X08.A22, A25 -->
- **Pure ammonia with Peng-Robinson** flashes on a saturation route; a saturation request above the critical point is refused (`saturation_absent`).
  Its liquid volume is 11.7 % high at the registered state, and the method is not validated for ammonia.
  <!-- evidence/X09/ (both manifests); CHANGELOG.md "X09" -->
- **The PyMRM ammonia reactor has a wider box** by explicit variant choice: inlet 573.15 to 773.15 K (was 643.15 to 733.15 K), 21 of 21 points `ok` in each of two
  equal runs. A regression at the pinned model, not a validation. <!-- evidence/X09/; CHANGELOG.md "X09"; R-1094 -->
- **Not met (E-F5-2):** the opening of the older phase controller agrees with the property method's own flash at 75 of 82 registered two-candidate points. The
  other 7 are restarts after a phase disappeared, where the opening follows from the cause. Version 1 flowsheets keep the older controller.
  <!-- benchmarks/f5/e-f5-2-differing.json (main); docs/adr/0064-F5-phase-equilibrium.md Amendment 10-1; card ofs-line07-f5-adr-am10 A -->
- **Moved to 0.8**, three items: the attempt-level record of a root switch (Q5.A10 (a)), a heater with kinetics on a stream that carries solids (Q8.A7), and
  the disappearance of a precipitated salt (Q8.A5). <!-- ADR 0064 Amendment 10-2; card ofs-line07-f5-adr-am10 A -->

### Transport properties (X17)

- `get_stream_table(transport=True)` adds viscosity and thermal conductivity per phase and gas diffusivity for each binary pair. Pure fluids use CoolProp's
  reference correlations, gas mixtures dilute-gas kinetic theory.
  <!-- evidence/X17/29d23fc7d5d06ae3fbf12f3ab91697cc4ec4da19/manifest.json (main); ADR 0068 X17-A3; card ofs-line07-x17-routing A -->
- Dense-gas mixtures (reduced density above 0.05) and liquid mixtures are refused, not extrapolated; liquid diffusivity is not there. No value is
  validated against experiment. <!-- the same manifest, limitations -->
- The dipole moments were not checked against their primary table (NSRDS-NBS 10, question X17 Q1). For ammonia the choice of branch would change only if the true
  value were 1.439 D or less; 1.47 D is used. <!-- the same manifest, limitation "Q1"; docs/reviews/X17-review.md ruling 4 -->
- The stream table reads runs of the legacy units only; for a run with `std.*` units it is refused, and so are its transport properties.
  <!-- tests/test_f8_v2_public.py::test_sl18f_3_the_stream_table_of_a_v2_job_is_unsupported_typed -->

### Data and the adsorbed phase (X11, PrISMa)

- `fit_record` fits the ideal-gas heat-capacity correlation to a table of temperatures and heat capacities. Other correlations cannot be fitted. Estimation
  (group contribution) and web fetchers are in 0.8. A run that reads estimated data says so (`estimated_data_read`).
  <!-- evidence/X11/0ecfa3e45ce03f4caf139809f77b345388a3cba8/manifest.json; docs/derivations/X11-registration.md "To 0.8" -->
- A gas can be flashed (TP or PH) against a solid sorbent with a multi-component Langmuir isotherm (IAST). Other flash types, an adsorbed-only state and
  reactions with the sorbent are refused. The evidence is synthetic: nothing is compared with a measured isotherm.
  <!-- evidence/PrISMa/0d7017a83c081304a3fccdca6e3e08dbe798cbb7/manifest.json; docs-site/guide/adsorbed-phase.md -->
- A small extract of the published PrISMa data is in the repository, with its CC-BY-4.0 attribution. No case uses it yet.
  <!-- benchmarks/prisma/zenodo/SOURCE.json (main); docs/PRISMA_DECISIONS.md PRISMA-WO4 (main) -->

### Replay, evidence and speed

- **Runs with `std.*` units write replay bundle v2**, which holds the data lock and the records your rights allow. `reproduce` reruns it.
  Each bundle carries `run-evidence.json`: which methods, records and notices the run used.
  <!-- evidence/F8/eca9f96541a82d1008a13cd212cac0fbef84d7c2/manifest.json F8.E-F8-2, -4, -6, -7; tests/f4/test_q9_route.py -->
- That these evidence statuses move no identity was shown on edited records, first at function level and then on the compiled route.
  <!-- docs/LINE07_WORKORDERS.yaml E-F8-7; the F8 manifest's own limitation is older than tests/f4/test_q9_route.py -->
- **The verifier checks the claimed state instead of solving it again**, and three gaps in dormant streams, recorded tolerances and derived specifications were closed.
  <!-- ADR 0081, R-1089; evidence/VR/e841c3403390f04ed71b50227958992665b07556/manifest.json; docs/reviews/VR-review.md -->
- **Faster multiphase solves:** the registered decanter case took about 416 s on the public route when first built, and its
  cold-start benchmark now takes 2.5 s on the same workstation.
  <!-- evidence/X08/26932a44.../manifest.json X08.A22 (416.5 s); evidence/E0/c39f3d9743ea1ef66af1a122b177bbd33a6c03ac/manifest.json E0.F5-cold (3.562 to 2.539 s) -->
- **Agents:** in the campaign `v17-c3` an agent completed 27 of 30 registered tasks over MCP (threshold 24), with no false verification and no unauthorized
  action. It ran on the 0.6.0 product with one pinned model and has not used the operations 0.7 adds. The gate's verdict for 0.7.0 is PENDING(V17).
  <!-- docs/reviews/V17C3-G17-verdict.md; benchmarks/t07/v17/runs/v17-c3/ -->

### Parts of the version 2 document: fixed and preview

Fixed for later versions: `property_methods.default` (a registered method id); per-unit `property_methods.overrides`
(PENDING(F4-merge)); `instances[].template` (PENDING(F6-merge)).
<!-- docs/derivations/L07-SPEC1-rulings.md 3.3 rows 1, 2, 7; docs/reviews/F6-review.md ruling 5: "Slot 7 is ready"; row 2 confirmed at F4-WO4d's judgment, LINE07_WORKORDERS.yaml -->

Preview, refused today and open to change: a method per side of a unit; a method set written as an object; phase assertions on connections and in lists of
candidates; declared port maps; every use of expressions; kinetics in reaction sets; derived quantities by expression; equipment classes and
costing hooks; the content of `sections`.
<!-- the same table, rows 3 to 6 and 8 to 13; tests/f6/test_preview_slots.py -->

The registry marks the `std.*` units and the new methods `preview`, and each run repeats that as the notice `preview_kind`.
<!-- src/openflowsheet/registry/descriptor.py:252-270 -->

### What changes for an existing user

- Version 1 flowsheets, their hashes, bundles and replays are unchanged. <!-- F0 PASS, as above -->
- Version 2 documents that 0.6 refused may now run. With the policy `default` they use `F6-compiled-v1`, which `get_project` now lists; a version 1 policy is
  refused on them. <!-- src/openflowsheet/orchestrator/policies.py:139,167; tests/test_f8_v2_public.py e1, e3 -->
- `list_models` still lists the legacy units only. Use `list_capabilities` (`openflowsheet capabilities --kind unit_model --prefix std.`) for the new ones.
  <!-- docs/REL070_DOC_AUDIT.md, probe 1 -->
- `check_admission` accepts a method per side; one operation is new, `fit_record`; `get_stream_table` has the option `transport`.
  <!-- R-1079; R-1109; R-1103 -->

**Digests that moved**

| Digest | From | To | Why |
| --- | --- | --- | --- |
| Implementation of `wilson-ig-v2` | `fff6d9ebaea2` | `5d3b7b9d70d8` | A component at exactly zero flow takes no part in a delegated entropy flash. No computed value of the corpus moved; its identity rows were registered again. |
| Served MCP and HTTP surface | `D_13` | PENDING(REL070) (`D_20` on `main`) | Links c_14 to c_20: phase, method and unit messages, the policy `F6-compiled-v1`, `fit_record`, the isotherm kinds, transport |
| Message catalogue and registry | 0.6.0's | PENDING(REL070) | New codes, units and methods; frozen at the candidate with `msg_catalogue.py freeze` and `check` |
| `compiler_sha256` of version 2 runs | none in 0.6.0 | PENDING(F6-merge) | New: 0.6.0 compiled no version 2 run |

<!-- wilson: docs/LINE07_DECISIONS.md:5431 (main), R-1127, R-1128, docs/F6GAP_DECISIONS.md; surface: R-1077, R-1078, R-1079, R-1081, X11 (c_18), PrISMa (c_19), X17 (c_20) in docs/decision-register.md (main) -->

### What it is not

- numerical verification, not empirical validation
- no global optimality
- not dynamic: every `std.*` unit runs in steady mode only <!-- src/openflowsheet/registry/builtin/std.json `modes` -->
- PENDING(REL070): the 0.7 line's registered phrases, platforms, gate table, travelling limitations and acceptances, as `scripts/release_gate.py --line 0.7` prints them
- human numerical and process-modelling review is pending in every manifest <!-- evidence/*/*/manifest.json `review` -->

---

## Not part of the entry

### README status row, for the cut commit

> New in 0.7.0: generic `std.*` units with property methods chosen per flowsheet and per unit, phase discovery up to vapour with two liquids, a decanter, energy
> connections, controllers (PENDING(REL070N-F1)) and templates, transport properties in the stream table, an adsorbed phase, and replay of these runs from bundle v2.

The sentence after the table then drops the phrase on the liquid-liquid split and "no solve that reads the component record store", which 0.7 makes untrue
(`evidence/X08/26932a44.../manifest.json` X08.A22; `src/openflowsheet/application/v2_compiled_run.py`).

### PENDING list

| Id | What decides it |
| --- | --- |
| L07-6, E-F6-6 | TH-R1's second step; at the RC G4.3 and G4.4 decide. If not met, moving it to 0.8 is the user's decision, never a smaller denominator |
| E-F6-15 | Met by the second start (SCALE-A): compile slope 0.564, iteration slope 1.261, limit 1.3. Nothing open |
| F6-FIX | the review's M1 to M3, S1, S3 to S5: fixed on `wp/F6-FIX`, not judged or merged. If S1 lands, delete the limit on interacting controllers |
| REL070N-F1 | `std.pid` on the public route. If not fixed, move controllers to "library only" |
| V17 | G17 is MET for `v17-c3` on 0.6.0's product. What is open is the release verdict and how it covers links c_14 to c_20 |
| F4-merge, F6-merge | CI and merge; the slots, hashes and matrix counts follow |
| X01 | "Library-only providers and units become selectable" is a line item of the roadmap with no work order, exit or line row in the ledger. Not claimed above |
| REL070 | line file 0.7, candidate, gate table, digests, catalogue freeze |

### "Owed at REL070" (`docs/LINE07_STATE.md`, main), point by point

| Point | Where |
| --- | --- |
| E-F5-2 not met, 75 of 82 | Phase equilibrium |
| Three F5 items to 0.8 | Phase equilibrium |
| A wrong reference state is not detected (F4R-4) | Property methods |
| E-F6-15 (met since SCALE-A), N = 100 by the second start | Limits of energy connections, controllers and templates |
| S2, Q-F6-WO7b-E, beta = 1 start, flattening, local template | the same list |
| `msg_catalogue.py freeze` and `check` at the RC head | Digest table; a step of the cut, not done here |
| X17 Q1 (NSRDS-NBS 10) | Transport properties |
| `wilson-ig-v2` hash | Digest table |
| ADR 0080 text for F6GAP A1 F4 and A2 F7 | Not a user-facing note. ADR text is still owed (design lane) |
| F8 manifest: E-F8-7 limitation out of date | Replay; the manifest itself is corrected at the close-out |
| E-F4-8's run-level clause in no manifest | Closed: `evidence/F4/930d8c75.../manifest.json` F4.E-F4-8 names `tests/f6/test_fb04_verified.py` (wp/F4-WO4b) |
