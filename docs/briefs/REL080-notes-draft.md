# Draft: release notes for 0.8.0

Working text for the 0.8.0 entry of `CHANGELOG.md` (REL080-WC, 2026-12-31, at `a331a41f5`). Everything below "The entry" is meant to be moved there at the
cut. Each claim names its evidence in an HTML comment. Paths are in the repository. `PENDING(<id>)` marks what is still open; the list of them is at the end.
"run here" means: run for this draft on Linux x86-64, on the source of `a331a41f5`, not at the release candidate.

---

## The entry

## v0.8.0: PENDING(REL080): date, release candidate, gate table, verdicts

*0.8 adds time. A flowsheet with a drum and a level controller can now be run from a start state through disturbances and events, there are four reactor
units, and optimisation works on Linux, macOS and Windows. Steady flowsheets of 0.7.1 give the same numbers.*
<!-- docs/roadmap/roadmap.md "### 0.8"; F0: evidence/TX/f9c1b2a4343a31dd5df7393a77e51985058abbef/manifest.json TX.F0; evidence/CH08/cf5efae1cff01d72b6e08265743e2e1c676b889e/manifest.json CH08.F0 -->

### In short

- **New:** runs in time, with events, control and restart from a checkpoint; reactors at equilibrium and with rates; optimisation on four platforms; a stopped
  optimisation can go on.
- **Good for:** the response of a flash drum and its level loop to a change of feed; the outlet of a shift, reforming or ammonia reactor at equilibrium; a tank or
  tubular reactor with power-law kinetics.
- **Not for:** relief and blowdown, vessels that run empty, batch recipes, catalyst models, or any result you need validated against plant data.
- **What you must do:** build the optimisation environment again if you use it. Replay a bundle of a `std.*` run with the version that made it.
  Everything else is under "What changes for an existing user".

### Runs in time (F7, TX; ADR 0066, ADR 0083)

- **`submit_run` with the run kind `transient`** follows the amounts and energies in a flowsheet from a scenario: the start state, inputs that change in time,
  events and the end time. It works in Python, on the command line, over HTTP and over MCP.
  <!-- src/openflowsheet/registry/builtin/runs.json; schemas/dynamic-scenario.schema.json; src/openflowsheet/application/bindings/descriptions/submit_run.md; docs-site/guide/runs-in-time.md -->
- **Two units hold something in time:** `std.flash.dynamic`, a vertical drum in which a phase can appear or disappear, and `std.pid.dynamic`, a controller with
  integral action and limits. <!-- src/openflowsheet/registry/builtin/std.json; tests/tx/test_submit_run_fill.py test_a_phase_that_appears; tests/tx/test_registered.py -->
- **Read the result** with `get_trajectory`, or on the command line:

  ```console
  $ openflowsheet trajectory --project plant --job job-000001 --variable 'drum~x[level]' --variable 'drum~x[p]'
  ```

  The repository's `examples/level-loop-revision.json` and `examples/level-loop-scenario.json` are a complete pair: a steam drum, a level controller and a step of the
  feed, 1800 s. The run is `VERIFIED`; `examples/README.md` has the commands.
  <!-- run here: submit_run VERIFIED, the trajectory command prints the rows; examples/README.md "The level loop"; examples/level-loop-scenario.json t_end -->
- **Record every step if you need `VERIFIED`.** With `record` as an interval the balances from step to step cannot be checked and the run is `UNVERIFIED`.
  <!-- run here with interval_s 60: UNVERIFIED; tests/tx/test_certificate.py test_without_the_accepted_steps -->
- **Stop and go on:** a run writes checkpoints; give one as `resume_from` of a new request. It goes on only under the same program version, with the same
  revision, scenario, options and policy; otherwise `checkpoint_incompatible`. <!-- tests/tx/test_resumed_job.py; docs/support-matrix.md L-TX-7 -->
- **A co-simulated unit** may keep its own time steps: Python code from a plugin that exchanges values with the flowsheet at a fixed interval. It gives energy only, one per
  run. Nothing controls the error of the exchange: run again with half the interval to see it.
  <!-- tests/tx/test_cosimulated_unit.py; docs-site/guide/plugins.md; docs/support-matrix.md L-TX-2 -->
- **How the integrator was checked:** on the eight registered cases that the integrator IDAS can state, IDAS is first held to closed-form and 50-digit values, and our
  integrator is then held to IDAS, within 100 times the relative tolerance, at 1e-6 and 1e-8. Both integrate the same equations, so this does not show that
  the model equations are right. <!-- tests/tx/test_idas.py; docs/derivations/scripts/tx_reference.json; evidence/TX/f9c1b2a4343a31dd5df7393a77e51985058abbef/manifest.json TX.IDAS -->
- **A version 1 flowsheet cannot run in time.** `submit_run` refuses it before there is a job: `unsupported`, with `mode_unsupported` in the detail. Commit the flowsheet as a
  version 2 document with a unit that runs in time, or use the run kind `simulation` for its steady solve.
  <!-- src/openflowsheet/application/validation_service.py:368; tests/tx/test_transient_version_1.py -->

Limits of runs in time:

- An event that a quantity of the run sets off exactly at an exchange reaches a co-simulated unit one interval later. <!-- docs/support-matrix.md L-TX-2 -->
- A gas that enters a full liquid too slowly to form a bubble within a quarter of the time to the next change ends the run (`reinitialisation_failed`). Move the next change later,
  lengthen the run, or start with gas in the drum. <!-- L-TX-5; tests/tx/test_start_step.py test_too_little_gas_ends_typed -->
- **Two known faults** end a run with `time_step_refused` (`step_too_short`). Each has a test that is expected to fail. (1) Where the property method has no answer, for example steam between 647
  and 648 K at 22.0 MPa: the results up to there hold, but the reason should be `domain`. (2) At `rtol` 1e-8 with a breakpoint 0.1 s before a phase disappears: leave the breakpoint out, or move it.
  <!-- L-TX-6; tests/tx/test_submit_run_fill.py:147 (TX-FIX-D-S7); tests/tx/test_short_steps.py:125 (TX-WO14-A) -->
- An event whose condition is not linear in what it reads can be counted on rounding, without a message. Write `P - 24.5 bar`, not a power of it. A run that ends too close to an event to
  decide says `event_in_band`. <!-- L-TX-8; docs-site/guide/events.md; tests/tx/test_event_band.py -->
- A vessel that drains empty ends the run there (`holdup_dormancy_unsupported`); a tank open to the air is refused. <!-- L-TX-4; tests/tx/test_registered.py test_the_drain_ends_the_run -->
- `list_capabilities` with the kind `run_kind` also lists `study`, `synthesis`, `batch`, `analysis` and `acquisition`. They are declared only and are refused `run_kind_unavailable`.
  <!-- L-F7-1; src/openflowsheet/registry/builtin/runs.json status `declared`; tests/test_f7_submit_run.py -->

### Reactors (X13; ADR 0082)

- **`std.gibbs_reactor`** gives the outlet at chemical and phase equilibrium among the components of your flowsheet that the elements of the feeds allow. **`std.equilibrium_reactor`** does so for the reactions you name.
  **`std.cstr`** is a mixed tank and **`std.pfr`** a plug-flow reactor, both with one `power_law` rate law.
  <!-- src/openflowsheet/registry/builtin/std.json; src/openflowsheet/registry/builtin/material.json `power_law`; docs-site/guide/generic-units.md -->
- **Compared with published values:** ammonia from a 1:3 feed is within 5 % (relative) of Haber's 1914 values up to 100 atm and within 10 % at 200 atm, and log10 K of three reactions is within 0.03 of
  NIST-JANAF from 600 to 1000 K. <!-- tests/x13/test_x13_unit_refusals.py test_ammonia_against_haber, test_equilibrium_constants_against_janaf -->
- **Bring your own data for equilibrium.** The two equilibrium reactors and every `reversible` rate need component records with a standard entropy, for `cubic.pr-v1`, and the package has none.
  For a first try, register the repository's `examples/reactor-records.json` (H2, N2, NH3, CO, CO2, H2O, CH4, O2, Ar) in your project with
  `register_record` and put the digests it returns in your document; `examples/README.md` has the lines. The file is not part of the installed package. They are test data for these
  examples, valid from 200 to 1000 K: check their rights and range before another use.
  <!-- examples/README.md, its Python text run here on gibbs-reactor.changeset.json: CONVERGED VERIFIED; tests/x13/test_x13_examples.py (all four); X13-Q9: docs/REL080-WA_DECISIONS.md; pyproject.toml [tool.setuptools.package-data] names neither file -->
- Without these records each of the four reactor examples validates `INVALID` with `component_unknown` on an installed package. <!-- examples/README.md; scripts/wheel_l08.py WL-6 -->

Limits of the reactors:

- No condensed solid, no ions and no approach temperature. A Gibbs result for CH4 or CO without solid carbon in the list can be metastable against carbon. States above 1000 K, industrial reforming included, are outside the
  range of these records. <!-- docs/support-matrix.md L-X13-1; tests/x13/test_x13_flash.py test_a_temperature_outside_the_domain_names_it -->
- `std.equilibrium_reactor` takes independent reactions with reactants and products on both sides that conserve an amount; others are refused (`reactions_dependent`, `reactions_not_conservative`).
  <!-- L-X13-2; tests/x13/test_x13_unit_refusals.py test_the_route_refuses -->
- `std.cstr` and `std.pfr`: one phase; reaction orders 0 or at least 1; no Langmuir-Hinshelwood law and no rate per catalyst mass. A reactor can have several steady states; the run does not look for
  others and says so (`steady_state_not_unique_checked`). An irreversible reaction at almost full conversion can be `UNVERIFIED` although the state is right.
  <!-- L-X13-3; tests/x13/test_x13_cstr.py -->
- `std.pfr`: check a cooled reactor near the point where cooling just takes away the heat of reaction. It can be reported with that steady profile, without a warning, while the real one ignites
  or goes out. This is an open finding with a test that is expected to fail. A small change of the duty makes the check fail.
  <!-- L-X13-4; tests/x13/test_x13_jump_rule.py:351 (X13-V7-BALANCE) -->
- Two more tests of the reactors are expected to fail. Each plants a fault in a rule at a phase boundary, and the state of the test does not use that rule. They show no wrong result. <!-- tests/x13/test_x13_boundary.py:57; evidence/X13/c5d223def7b58bcd4452c81e02e2558298af0193/manifest.json limitations -->

### Optional parts on four platforms (X07b)

- **Optimisation** runs on Linux x86-64, Linux aarch64, macOS arm64 and Windows x86-64. The package builds and checks the environment itself, from locks it carries:

  ```console
  $ python -m openflowsheet.environments build nlp --prefix ./ofs-nlp
  $ python -m openflowsheet.environments verify ./ofs-nlp
  ```

  <!-- src/openflowsheet/environments/locks/; evidence/X07b/0f817d499cc68ee88378135e68140748e56756fe/manifest.json G7; `verify` run here on a built environment: "as locked"; `build` not run here (it downloads) -->
- The NLP adapter calls cyipopt directly; PyNumero and `libpynumero_ASL` are gone, and Pyomo is installed only on Linux x86-64, for the trust-region study.
  <!-- pyproject.toml `nlp`; src/openflowsheet/environments/locks/trust-region.pip.lock -->
- An optimisation record names the environment it was made in. Its replay is claimed on the same platform identity only.
  <!-- docs/decision-register.md R-1349; schemas/optimization-report.schema.json; docs-site/guide/optimisation.md -->
- **CoolProp** and the Brightway part of **LCA** are tested on the same four platforms. <!-- evidence/X07b/0f817d499cc68ee88378135e68140748e56756fe/manifest.json G7 -->
- **The C1 reactor** (`c1.reactor`) and external models run on the four platforms; 0.7 refused Windows. On the three other than Linux x86-64 the reactor agrees with the Linux x86-64
  record within 1e-6 at ten points, on GitHub runners; equal bits are not claimed. Windows on ARM and Intel Macs are not supported. You build its environment yourself
  (`python -m openflowsheet.adapters.pymrm.env build`). These results were measured at `0ae5aefe8`; the adapter code has not changed since. PENDING(REL080-REACTOR): the job before the candidate.
  <!-- evidence/X07b/6034e8cb5dd4ba4c539f0a80fb687f4bb8be43f9/manifest.json; `git diff 0ae5aefe8 a331a41f5 -- src/openflowsheet/adapters` is empty; docs-site/getting-started/install.md -->

### Jobs, optimisation and speed

- **A stopped `optimization` job can go on** (`resume_from`) once one of its starts has ended: the ended starts are not computed again. A `simulation` cannot; submit it again.
  <!-- tests/test_f7_optimize_resume_nlp.py; docs/support-matrix.md L-F7-2; tests/test_f7_submit_run.py test_a_kind_without_checkpoints_refuses_resume_from -->
- **The text of the tool `cancel_job` is wrong on one point.** It says that a cancelled job cannot be resumed. Correct is: a cancelled `solve` or `simulation` cannot, but a cancelled `optimization` or
  `transient` job that has written a checkpoint can be gone on from, by a new job with that checkpoint as `resume_from`. The text is corrected in 0.9.
  <!-- src/openflowsheet/application/bindings/descriptions/cancel_job.md; tests/tx/test_resumed_job.py test_a_cancelled_job_leaves_a_checkpoint_to_go_on_from; docs/LINE08_DECISIONS.md 2026-12-30 20:47Z Q-3 -->
- **Steady Peng-Robinson flowsheets solve faster,** with the same solution bit for bit. Processor time with the change and just before it, on one workstation: start, solve and certificate of a 10-stage column 17.6 s for 67.8 s, the vinyl chloride
  process 9.7 s for 17.6 s, a decanter 0.70 s for 1.35 s. A pure-water turbine case does not change.
  <!-- docs/PERF_DECISIONS.md:1286-1294 (the parent is the branch before SCALE-B, not 0.7.1); evidence/SCALE-B/15df50b4776aa68cacdb8dd4add8ea31ec37b346/manifest.json B2, B5 -->

### Fixed

- **A file `ipopt.opt` in the working directory is no longer read.** Until now its lines won over the options the optimiser sets, while the report still listed those. With `max_iter 3` in the file each start of
  a test problem that solves in 16 to 21 iterations ended `SOLVER_FAILED` after three, and the report said `max_iter` 500.
  <!-- src/openflowsheet/studies/nlp/greybox.py:307; tests/test_m03_nlp_greybox.py:575; the numbers: CHANGELOG.md "Unreleased" -->
- A run with a zero feed, a specified outlet temperature and a flowing outlet hint no longer ends in `ValueError: phase_report: stable reason 'zero_flow'` (also in 0.7.0).
  <!-- docs/X13_DECISIONS.md:375 (X13-WO8-RESTING, R-1247) -->
- **Amounts handed to a property method in the wrong order are refused** (`carried_components_mismatch`). Before, two material definitions that list the components of one substream in different orders, or some group bases
  (seen in 0.7.0), could give a converged run with a wrong duty; in the cases found the certificate said `FAILED`.
  <!-- src/openflowsheet/units_v2/compile.py:404-423; docs/reviews/CH08-review.md N2; R-1462 -->

### What changes for an existing user

- **Numbers:** the corpus of released steady results is unchanged. <!-- TX.F0, CH08.F0, X13.F0 -->
- **Optimisation: build the environment again.** 0.8 runs only in an environment made by `python -m openflowsheet.environments build nlp`; one made by the script of 0.7, which is gone, is refused (`nlp_solver_unavailable`).
  <!-- src/openflowsheet/environments/__init__.py:128 (no record: refused); R-1349; scripts/build-m03-ipopt-env.sh absent -->
- **Replay of older bundles.** A bundle of a `std.*` run made by 0.7.1 does not replay as equal on 0.8: the report says `MISMATCH` with `extension_changed`, because the program's own identity is part of the comparison. In the case
  tried, the steam turbine, a new solve on 0.8 gave the same solution state. Replay such a bundle with 0.7.1, or solve again. A version 1 bundle (`SYN-001-nominal`) still replays bitwise.
  <!-- run here: benchmarks/f5/fb04/changeset.json solved with v0.7.1, `openflowsheet replay --rerun` with both; solution-state.json equal; cause: src/openflowsheet/units_v2/compile.py:1226 and the digest table; intended: ADR 0067 D5 step 5, a changed built-in reruns, "in general `MISMATCH`" -->
- **Do not open a project of 0.8 with 0.7.1.** Once a project has a run in time or an optimisation that was resumed, 0.7.1 cannot list its jobs and answers `internal_error`.
  <!-- run here with v0.7.1 on a project with a `transient` job; resumed optimisation: docs/reviews/LINE08-F7-review-C.md C-8 -->
- **A right document can now be refused.** On a group basis whose groups are single components under other names (for example `aa` for C2H4 and `zz` for Cl2), 0.7.0 gave a right, `VERIFIED` result; 0.8 refuses it with
  `carried_components_mismatch`. Use the true basis: it gives the same answer.
  <!-- docs/reviews/CH08-review.md N1; docs/decision-register.md R-1462; src/openflowsheet/units_v2/compile.py:422 -->
- **The five records of the vinyl chloride example have new digests** (table below), because vinyl chloride had the wrong InChIKey. Right is `BZHJMEDXRYGGRV-UHFFFAOYSA-N`; it was `BLYOHBPLFYXHQX-UHFFFAOYSA-N`. No number in the records changed. A project that has the
  old records still solves; a new document that names an old digest is committed but validates `INVALID`. A parameter set of yours that names an old digest or the old key no longer matches, and **no message
  of its own says so**. <!-- benchmarks/w3/components.yaml; R-1463; src/openflowsheet/methods/native.py:423-434 (a key matched to none is absent); docs/LINE08_DECISIONS.md 2026-12-30 12:49Z, 13:22Z -->
- New: the operations `submit_run` and `get_trajectory`, the command `trajectory`, and the task `transient` of `validate` (`READY_FOR_TRANSIENT`). A steady solve of a flowsheet with a unit that runs in time is refused with
  `mode_unsupported` and the unit's name. <!-- src/openflowsheet/application/bindings/descriptions/; run here: solve of level-drum-r1 -->
- Plugins can declare the kinds `run_kind` and `solver_route`, and a unit that integrates itself. They cannot declare a `holdup_kind`. <!-- docs-site/guide/plugins.md; code `holdup_kind_builtin_only` -->

**Digests that moved**

| Digest | 0.7.1 | 0.8.0 | Why |
| --- | --- | --- | --- |
| Record C2H4 | `e0deaeb69b22` | `6aed1e7c6f14` | the source file of the five records changed |
| Record Cl2 | `a1cd2c3ec28e` | `00e831d273a8` | the same |
| Record EDC | `55dbd8e0343b` | `db058f3db31c` | the same |
| Record VC | `609b5cfe65f7` | `c919e7204603` | the same, and its InChIKey |
| Record HCl | `fb2c3a0ef791` | `01f24b23fc83` | the same |
| Served MCP surface | `01991c1591bd` (c_21) | PENDING(REL080) (`f47762139e9d`, c_33, today) | Links c_22 to c_33: run kinds, reactors, `submit_run`, checkpoints, the environment record, the scenario, `get_trajectory` |
| Message catalogue | `15fe1cd2a826` | PENDING(REL080) (`4ae4bd2e261c` today) | 615 entries, 538 in 0.7.1 |
| Extension registry, built-in tables | `6dfe5bb29b15` | PENDING(REL080) (`749e29c1c4b4` today) | New units, run kinds and solver routes: 129 descriptors, 101 in 0.7.1 |
| `compiler_sha256` of version 2 runs | `1d8b9be70897` | PENDING(REL080) (`70343f4aaf71` today) | The compiler takes units that run in time and reactors, and the refusal above |

<!-- src/openflowsheet/records/legacy_index.json at v0.7.1 and here; scripts/m07a_rc.py LINKS; the other three computed here on both sources -->

### What agents have been tested on

In the campaign `v17-c3` an agent completed 27 of 30 registered tasks over MCP (24 were needed). It ran on the product of 0.6.0, with one pinned model. The result is carried to 0.8.0 without new runs, across twenty changes of the tools. **No agent has used the operations that
0.7 and 0.8 add:** none has started a run in time, read a trajectory, resumed an optimisation or used a reactor through the tools. One old task expects the answer "not supported" to a run in time; for the
version 1 document that it uses, that is still the answer.
<!-- docs/reviews/V17C3-G17-verdict.md; benchmarks/t08/support_envelope.yaml L12; card ofs-08-rel080-v17-carry A, docs/LINE08_DECISIONS.md 2026-12-30 22:02Z; tests/tx/test_transient_version_1.py; tests/test_rel_v17_record.py -->
PENDING(V17): the verdict and the row `V17 carry` at the candidate.

### Registered exits that are not plainly met

- **E-F7-5, partly met:** a vessel that drains is followed up to the moment it is empty. What happens after it is not there; moved to 0.10 (X26). <!-- docs/F7_DECISIONS.md:826; docs/adr/0066-F7-problem-ir-run-kinds.md Amendment 1, A-5 -->
- **E-F7-6, not built:** refilling an emptied vessel; moved to 0.10 (X26). <!-- docs/F7_DECISIONS.md:827 -->
- **E-F7-11, partly met:** a unit cannot have an integer state in time (`construct_unavailable`); moved to 0.10 (X26). <!-- docs/F7_DECISIONS.md:832; ADR 0066 Amendment 2, B-4 -->
- **E-F7-1, met with a test-only property method:** no property method of the package evaluates a group basis, so you cannot run such a tank. <!-- tests/f7/test_group_tank.py; docs/F7_DECISIONS.md:822 -->
- **The co-simulated unit (L08-3)** is met by a Python unit inside the program; no other program was connected. **The agreement with IDAS (L08-5)** is met on the eight registered cases that IDAS can state. **The environments (L08-6)** are met; the reactor environment as said above.
  <!-- docs/LINE08_WORKORDERS.yaml line_items -->
- **Checks that say `fail` in the manifests:** in F7 its exits (as above), its closing run (one test, the review of a tool text that was not yet signed) and its generator checks (37 of 39: one known failure, repaired since, and one that needs an archive that was not there); in TX its generator checks (36 of 37, the same archive); in INFRA-1 its full check list (one of 115 rows, the same known failure). The first X07b manifest has two for macOS and Windows; the next one, at `0f817d499`, has both as passed.
  <!-- evidence/F7/7416112931b8d9290123aa17cbeeb74584dda5e3/manifest.json; evidence/TX/f9c1b2a4343a31dd5df7393a77e51985058abbef/manifest.json; evidence/INFRA-1/57ebf1aac3232adf1db408113f114dc2bccf0c5c/manifest.json; evidence/X07b/9fb46de5875263f75c7fdcd1024eae4c84e0ce3a/manifest.json; repair: docs/LINE08_DECISIONS.md:165 -->

### Work behind these features, with its manifests

- **SCALE-B:** property calls in batches, the speed above. The equality of batched and single calls was judged on one Linux x86-64 machine in the manifest.
  Manifest `evidence/SCALE-B/15df50b4776aa68cacdb8dd4add8ea31ec37b346/manifest.json`.
- **INFRA-1:** one list of the repository's generator checks and a command to run before a push, for developers. Manifest `evidence/INFRA-1/57ebf1aac3232adf1db408113f114dc2bccf0c5c/manifest.json`.
- **CH08:** restructured code with the released results identical, the refusal `carried_components_mismatch` and the corrected InChIKey. Manifest `evidence/CH08/cf5efae1cff01d72b6e08265743e2e1c676b889e/manifest.json`.
- **A known error in a document:** section 12 of `docs/m03-ipopt-audit.md` still calls ADR 0032 Amendment 2 Proposed. It is Accepted. The line is corrected in 0.9.
  <!-- docs/adr/0032-*.md Amendment 2; docs/LINE08_DECISIONS.md:569 -->

### Moved to 0.9 or later

- **0.9:** a faster, compiled Peng-Robinson; property estimation (Joback) and data from the web (NIST WebBook, PubChem, ThermoML); fits of other forms and of k_ij; the check of a property method's own reference state; three phase-equilibrium
  items open since 0.7; and the design toolkit: sizing and costing, rigorous exchangers, a flowsheet editor, CAPE-OPEN, rate-based columns, petroleum assays.
- **0.10:** batch recipes, relief and blowdown, emptied vessels, synthesis, electrolytes.
- **No release planned yet:** transport properties of dense gases and liquid mixtures, adsorption cycles, and the parts of the version 2 document that are still refused.
  <!-- docs/roadmap/roadmap.md "### 0.9", "### 0.10", "## Later, no line yet" -->

### What it is not

- numerical verification, not empirical validation
- no global optimality
- the release is judged on Linux; on Windows and macOS only v2 lowering, the steam-turbine case, the registered runs in time, the registered reactor examples and the nlp, coolprop and lca environments are judged
- bundles reproduce across platforms only between Linux x86-64 and aarch64
- external models and the nlp and reactor environments run only on Linux x86-64 and aarch64, Windows x86-64 and macOS arm64, and the trust-region study on Linux x86-64 only
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need an nlp environment that openflowsheet builds from its own locks
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; a second liquid needs Peng-Robinson
- the thermal.* units take declared stream phases and do not discover them
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.8.0
- no CFD or Peclet refinement
- no external benchmark score
- only std.flash.dynamic and std.pid.dynamic hold a state in time
- no std.* distillation column, and no std.* reactor with dispersion, pressure drop or a catalyst pellet model
- no optimisation of std.* flowsheets
- a plugin's units and methods are selectable only in v2 documents on the h_mass coordinate
- no run detects a property method whose own reference state is wrong
- no certificate row detects a temperature cross in a heat connection
- the v2 schema is registered, not frozen byte for byte, and its preview slots are refused
- no agent campaign on the operations 0.7 and 0.8 add
- no resume of a simulation job, and no branch merge or rebase
- no TLS or OAuth on the HTTP server
- the certificate of a run in time does not bound its error in time
- a run in time has no replay bundle
- a co-simulated unit is Python code inside the program, not an FMU, and its run is never VERIFIED
- no record in the package states an absolute entropy, so equilibrium reactors and reversible kinetics need records of your own
- no reactor model is validated against plant or laboratory data
- PENDING(REL080): the gate table, travelling limitations and acceptances, as `scripts/release_gate.py --line 0.8` prints them
- human numerical and process-modelling review is pending in the manifests of the packages of 0.8 <!-- evidence/{F7,TX,X13,X07b,SCALE-B,CH08}/*/manifest.json `review` -->

---

## Not part of the entry

### PENDING list

| Id | What decides it |
| --- | --- |
| REL080 | date, release candidate, the gate table with travelling limitations and acceptances, the verdicts, the four digests at the candidate, the catalogue freeze |
| V17 | the verdict on V17 and the row `V17 carry` at the candidate (card `ofs-08-rel080-v17-carry` A; amendment A-18) |
| REL080-REACTOR | the job `reactor: all`, dispatched once before the candidate (`docs/briefs/REL080-line-0.8.md` Q-6) |

Also at the cut: the README status row, and `V14 (b)`, which the line note expects to lapse (`docs/briefs/REL080-line-0.8.md` section 5).

### "Unreleased" of `CHANGELOG.md`, point by point

| Point | Where |
| --- | --- |
| `submit_run`, run kinds and routes listed | Runs in time; What changes |
| Resume of `optimization`, not of `simulation` | Jobs, optimisation and speed |
| 0.7.1 cannot list the jobs | What changes; widened: a run in time does the same (run here) |
| `transient`: scenario, certificate, checkpoints, interval record, no replay bundle, exchange, breakpoint | Runs in time and its limits; the replay bundle in What it is not |
| `std.flash.dynamic`, `std.pid.dynamic`, `mode_unsupported` | Runs in time; What changes |
| Zero feed `ValueError`; `ipopt.opt` | Fixed |
| X07b: nlp, cyipopt, record, CoolProp, LCA, C1 reactor | Optional parts on four platforms |

Dropped: nothing.

### Differences between the log and the code

| Log, brief or note | Code or run |
| --- | --- |
| "0.7.1 cannot list its jobs" only after a resumed optimisation (`CHANGELOG.md`; F7 review C-8) | also after any `transient` job: 0.7.1 answers `internal_error` to `list_jobs` and `get_job` (run here) |
| No entry found on the replay of 0.7.1's v2 bundles (searched for `0.7` with `bundle` in the LINE08, TX, F7, CH08 and PERF logs) | `MISMATCH`, `extension_changed`, with an equal solution state (one case, run here) |
| R-1349: an optimisation needs an environment that carries the record; it does not say what this means for a user of 0.7 | an environment without the record is refused (`src/openflowsheet/environments/__init__.py:128`, read, not run), so one built for 0.7 must be built again |
| F7's manifest: E-F7-1 partly, no mutation control for E-F7-5, `constants_sha256` untested | all three closed later (F7-WO10, F7-FIX-C; `docs/F7_DECISIONS.md:822`, `:826`, `:832`) |
| Line note, section 6: "CH08's change of the W3 records' digests ... `INVALID`" | right for a new document; an existing project still solves |

### What the brief asks, with the line

| Item | Line |
| --- | --- |
| 1. The 34 phrases, each once | 215 to 248; counted by script in the entry: 34 phrases, each 1 time |
| 2. Section 6: L-TX-5, L-TX-6, L-TX-7, L-TX-8 | 61, 64, 46, 66 |
| 2. L-X13-2, L-X13-3, L-X13-4 | 90, 93, 96 |
| 2. L-F7-1, L-F7-2 | 69, 122 |
| 2. TX-FIX-D-S7, TX-WO14-A; X13's expected failures | 64, 96, 97 |
| 2. E-F7-5, E-F7-11, E-F7-6 | 187, 189, 188 |
| 2. Checks that say `fail` | 193 |
| 2. W3 digests and InChIKey | 154, 165 |
| 2. SCALE-B, INFRA-1, CH08 with manifests | 198, 200, 201 |
| 2. Reactor environment at `0ae5aefe8` | 116 |
| 2. Rest of X11 in 0.9 or later | 207 |
| 3. `carried_components_mismatch`, N1; digests; InChIKey; the silent parameter set | 151, 165, 154, 156 |
| 3. `cancel_job` (Q-3) | 123 |
| 3. `docs/m03-ipopt-audit.md` section 12 | 202 |
| 4. Agent evidence | 179 |
| 5. Refusal on version 1; reactor records, not in the package, how to register | 53, 78 |
| 6. Moved to 0.9 or later | 205 |
| 7. Exits and line items not plainly met | 185 |
