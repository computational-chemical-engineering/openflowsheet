# Changelog

## Unreleased

### Fixed

- **Flowsheets that the program cannot compute are refused before the solve, with a message that names the construct
  (`construct_unavailable`).** In 0.8.0 a version 2 document with a stream whose substream is of kind `solid` was
  computed as a fluid and could end `VERIFIED`: solids got the enthalpy of the fluid. A stream on a group basis
  (`conserved_basis` with `groups`) with no fast reactions was computed with each group as the component of the same
  id; when the groups are not exactly the components, the numbers can be wrong, and the certificate then ends `FAILED`.
  Other such documents ended in a program error without a message: more than one substream, substream ids that differ
  between definitions, an adsorbed phase (the sorbent of an isotherm set in a stream), and an attribute of a kind that
  a plugin registers. Amounts on a `kg` or segment-mol basis were accepted by the check and refused only by the run.
  **Is your document affected?** Look at the material definitions that a stream names, and at the component records:
  any substream of a kind other than `mixed`, more than one substream, substream ids that are not the same everywhere,
  any entry in `attributes`, `groups` in `conserved_basis`, a sorbent among a substream's components, or a component
  record whose `amount_basis` is not `mol`. A result that 0.8.0 gave for a `solid` substream is not right; do not use
  it.
- **A definition that no stream names is ignored.** In 0.8.0 one could stop a good flowsheet with a program error
  (it added a substream id) or with `carried_components_mismatch` (it stood first and held fewer components).

### Flowsheets of `std.*` units in which a flow goes to zero (X28F)

A steady run that converged in 0.8.0 from its usual starts gives the same numbers. These runs failed in 0.8.0 and are repaired:

- **A recycle that stops.** A flash evaporates all of its feed while its liquid goes back, or condenses all of it while its vapour goes back. In 0.8.0 such a
  run could end `BOUND_BLOCKED`. Now it is started once more with the recycle empty, as was done before only with a `std.cstr` in the flowsheet. The result has
  the notice `empty_start_used`, because the flows given as starting values were then not used.
- **A reactant that is used up.** In 0.8.0 a run could end `BOUND_BLOCKED` where a flow falls steeply to zero, for example two reactants that run out together
  in a reactor with a recycle. Now, when every other start has failed, it is solved once more with such a flow kept at zero for a step. The result has the
  notice `last_start_used`.
- **A flash that has only just a second phase.** In 0.8.0 a run a fraction of a watt above the bubble point could be refused `reactivation_seed_unavailable`.
  Now it gives a result, with the notice `last_start_used` and the limitation `near_threshold` on the stability check of that point: the number of phases there
  is decided within the tolerance.
- **A flash outside the temperature range of its method.** In 0.8.0 such a run could stop with an error of the program, and its job was refused `unsupported`.
  Now it is a failed run, `EVALUATION_ERROR`, with a message that names the unit, and with a bundle.
- **The certificate of a failed run whose state could not be checked** names that state now. In 0.8.0 the name was empty, and the bundle of such a run was
  reported as tampered.

A run that fails takes longer than in 0.8.0, by at most two more solves.

**Known limitation, also in 0.8.0: trace flows in a recycle with very little purge.** Where a recycle returns all but a thousandth or less of its flow, the flow
of a component that is present only as a trace, and that reacts, can be wrong although the result is `VERIFIED`. In the cases measured, a `std.cstr` with its
outlet returned, the error was at most 1.7e-7 mol/s with a purge of 1/1000 and 2.6e-6 mol/s with a purge of 1/10 000; an estimate of its limit is 1e-9 mol/s
divided by the purge. Where less than about 1e-9 mol/s of the component is fed, the result can be many times the true flow (29 times in one case). Nothing in
the result or its certificate shows it. What to do is in the guide, [Limitations and
support](https://computational-chemical-engineering.github.io/openflowsheet/guide/limitations/#known-limitations-worth-knowing-first).

## v0.8.0 — released 2027-01-01

*Notes at the release candidate C = `98d31112676514219dce7cabbb192b019e14a1b2` (RP §9.2 step 3; line `0.8`, gate set
`v0.8-gate-v1`, envelope `v0.8-envelope-1`, evidence package REL080). Nothing below is released until the tag; the tag
and every publication are the user's. 0.8.0 claims V11 to V20, W21 to W26 and X31; W27 is not claimed. The verdicts are
`docs/reviews/REL080-verdicts.md` (judged 2026-12-31); at C two gates FAIL, as stated below.*

*0.8 adds time. A flowsheet with a drum and a level controller can now be run from a start state through disturbances and events, there are four reactor
units, and optimisation works on Linux, macOS and Windows. Steady flowsheets of 0.7.1 give the same numbers.*

### In short

- **New:** runs in time, with events, control and restart from a checkpoint; reactors at equilibrium and with rates; optimisation on four platforms; a stopped
  optimisation can go on.
- **Good for:** the response of a flash drum and its level loop to a change of feed; the outlet of a shift, reforming or ammonia reactor at equilibrium; a tank or
  tubular reactor with power-law kinetics.
- **Not for:** relief and blowdown, vessels that run empty, batch recipes, catalyst models, or any result you need validated against plant data.
- **Check a cooled tubular reactor:** a cooled `std.pfr`, or one with an endothermic reaction beside an exothermic one, that stands close to the point where cooling
  just takes away the heat of reaction can be reported as verified with a steady profile while the real one ignites or goes out. No message warns of it. Solve again with the
  duty changed a little; if the check `discretisation.<unit>` then fails, do not trust the first result. More under "Reactors".
- **What you must do:** build the optimisation environment again if you use it. Replay a bundle of a `std.*` run with the version that made it.
  Everything else is under "What changes for an existing user".

### Runs in time (F7, TX; ADR 0066, ADR 0083)

- **`submit_run` with the run kind `transient`** follows the amounts and energies in a flowsheet from a scenario: the start state, inputs that change in time,
  events and the end time. It works in Python, on the command line, over HTTP and over MCP.
- **Two units hold something in time:** `std.flash.dynamic`, a vertical drum in which a phase can appear or disappear, and `std.pid.dynamic`, a controller with
  integral action and limits.
- **Read the result** with `get_trajectory`, or on the command line:

  ```console
  $ openflowsheet trajectory --project plant --job job-000001 --variable 'drum~x[level]' --variable 'drum~x[p]'
  ```

  The repository's `examples/level-loop-revision.json` and `examples/level-loop-scenario.json` are a complete pair: a steam drum, a level controller and a step of the
  feed, 1800 s. The run is `VERIFIED`; `examples/README.md` has the commands.
- **Record every step if you need `VERIFIED`.** With `record` as an interval the balances from step to step cannot be checked and the run is `UNVERIFIED`.
- **Stop and go on:** a run writes checkpoints; give one as `resume_from` of a new request. It goes on only under the same program version, with the same
  revision, scenario, options and policy; otherwise `checkpoint_incompatible`.
- **A co-simulated unit** may keep its own time steps: Python code from a plugin that exchanges values with the flowsheet at a fixed interval. It gives energy only, one per
  run. Nothing controls the error of the exchange: run again with half the interval to see it.
- **How the integrator was checked:** on the eight registered cases that the integrator IDAS can state, IDAS is first held to closed-form and 50-digit values, and our
  integrator is then held to IDAS, within 100 times the relative tolerance, at 1e-6 and 1e-8. Both integrate the same equations, so this does not show that
  the model equations are right.
- **A version 1 flowsheet cannot run in time.** `submit_run` refuses it before there is a job: `unsupported`, with `mode_unsupported` in the detail. Commit the flowsheet as a
  version 2 document with a unit that runs in time, or use the run kind `simulation` for its steady solve.

Limits of runs in time:

- An event that a quantity of the run sets off exactly at an exchange reaches a co-simulated unit one interval later.
- A gas that enters a full liquid too slowly to form a bubble within a quarter of the time to the next change ends the run (`reinitialisation_failed`). Move the next change later,
  lengthen the run, or start with gas in the drum.
- **Two known faults** end a run with `time_step_refused` (`step_too_short`). Each has a test that is expected to fail. (1) Where the property method has no answer, for example steam between 647
  and 648 K at 22.0 MPa: the results up to there hold, but the reason should be `domain`. (2) At `rtol` 1e-8 with a breakpoint 0.1 s before a phase disappears: leave the breakpoint out, or move it.
- An event whose condition is not linear in what it reads can be counted on rounding, without a message. Write `P - 24.5 bar`, not a power of it. A run that ends too close to an event to
  decide says `event_in_band`.
- A vessel that drains empty ends the run there (`holdup_dormancy_unsupported`); a tank open to the air is refused.
- `list_capabilities` with the kind `run_kind` also lists `study`, `synthesis`, `batch`, `analysis` and `acquisition`. They are declared only and are refused `run_kind_unavailable`.

### Reactors (X13; ADR 0082)

- **`std.gibbs_reactor`** gives the outlet at chemical and phase equilibrium among the components of your flowsheet that the elements of the feeds allow. **`std.equilibrium_reactor`** does so for the reactions you name.
  **`std.cstr`** is a mixed tank and **`std.pfr`** a plug-flow reactor, both with one `power_law` rate law.
- **Compared with published values:** ammonia from a 1:3 feed is within 5 % (relative) of Haber's 1914 values up to 100 atm and within 10 % at 200 atm, and log10 K of three reactions is within 0.03 of
  NIST-JANAF from 600 to 1000 K.
- **Bring your own data for equilibrium.** The two equilibrium reactors and every `reversible` rate need component records with a standard entropy, for `cubic.pr-v1`, and the package has none.
  For a first try, register the repository's `examples/reactor-records.json` (H2, N2, NH3, CO, CO2, H2O, CH4, O2, Ar) in your project with
  `register_record` and put the digests it returns in your document; `examples/README.md` has the lines. The file is not part of the installed package. They are test data for these
  examples, valid from 200 to 1000 K: check their rights and range before another use.
- Without these records each of the four reactor examples validates `INVALID` with `component_unknown` on an installed package.

Limits of the reactors:

- No condensed solid, no ions and no approach temperature. A Gibbs result for CH4 or CO without solid carbon in the list can be metastable against carbon. States above 1000 K, industrial reforming included, are outside the
  range of these records.
- `std.equilibrium_reactor` takes independent reactions with reactants and products on both sides that conserve an amount; others are refused (`reactions_dependent`, `reactions_not_conservative`).
- `std.cstr` and `std.pfr`: one phase; reaction orders 0 or at least 1; no Langmuir-Hinshelwood law and no rate per catalyst mass. A reactor can have several steady states; the run does not look for
  others and says so (`steady_state_not_unique_checked`). An irreversible reaction at almost full conversion can be `UNVERIFIED` although the state is right.
- `std.pfr`: **a cooled reactor, or one with an endothermic reaction beside an exothermic one, that stands close to the point where cooling just takes away the heat of
  reaction can be reported as verified with a steady profile while the real one ignites or goes out. No message warns of it.** What you can do: solve again with the duty
  changed a little. With a small change of the duty the check `discretisation.<unit>` fails; if it does, do not trust the first result. On the one case where this was
  repeated, the duty moved by -1, 0.2 and 5 % made the check fail each time, while the extent of reaction moved by at most 5.1 %, so do not wait for a large change of the
  result. This is not shown to find every such case. This is an open finding with a test that is expected to fail.
- Two more tests of the reactors are expected to fail. Each plants a fault in a rule at a phase boundary, and the state of the test does not use that rule. They show no wrong result.

### Optional parts on four platforms (X07b)

- **Optimisation** runs on Linux x86-64, Linux aarch64, macOS arm64 and Windows x86-64. The package builds and checks the environment itself, from locks it carries:

  ```console
  $ python -m openflowsheet.environments build nlp --prefix ./ofs-nlp
  $ python -m openflowsheet.environments verify ./ofs-nlp
  ```

- The NLP adapter calls cyipopt directly; PyNumero and `libpynumero_ASL` are gone, and Pyomo is installed only on Linux x86-64, for the trust-region study.
- An optimisation record names the environment it was made in. Its replay is claimed on the same platform identity only.
- **CoolProp** and the Brightway part of **LCA** are tested on the same four platforms.
- **The C1 reactor** (`c1.reactor`) and external models run on the four platforms; 0.7 refused Windows. On the three other than Linux x86-64 the reactor agrees with the Linux x86-64
  record within 1e-6 at ten points, on GitHub runners; equal bits are not claimed. Windows on ARM and Intel Macs are not supported. You build its environment yourself
  (`python -m openflowsheet.adapters.pymrm.env build`). These results were measured at `0ae5aefe8`; the adapter code has not changed since, and the same job passed on macOS arm64, Linux aarch64 and Windows x86-64 at `af57e4089`, before the candidate. It was not run at the candidate.

### Jobs, optimisation and speed

- **A stopped `optimization` job can go on** (`resume_from`) once one of its starts has ended: the ended starts are not computed again. A `simulation` cannot; submit it again.
- **The text of the tool `cancel_job` is wrong on one point.** It says that a cancelled job cannot be resumed. Correct is: a cancelled `solve` or `simulation` cannot, but a cancelled `optimization` or
  `transient` job that has written a checkpoint can be gone on from, by a new job with that checkpoint as `resume_from`. The text is corrected in 0.9.
- **Steady Peng-Robinson flowsheets solve faster,** with the same solution bit for bit. Processor time with the change and just before it, on one workstation: start, solve and certificate of a 10-stage column 17.6 s for 67.8 s, the vinyl chloride
  process 9.7 s for 17.6 s, a decanter 0.70 s for 1.35 s. A pure-water turbine case does not change.

### Fixed

- **A file `ipopt.opt` in the working directory is no longer read.** Until now its lines won over the options the optimiser sets, while the report still listed those. With `max_iter 3` in the file each start of
  a test problem that solves in 16 to 21 iterations ended `SOLVER_FAILED` after three, and the report said `max_iter` 500.
- A run with a zero feed, a specified outlet temperature and a flowing outlet hint no longer ends in `ValueError: phase_report: stable reason 'zero_flow'` (also in 0.7.0).
- **Amounts handed to a property method in the wrong order are refused** (`carried_components_mismatch`). Before, two material definitions that list the components of one substream in different orders, or some group bases
  (seen in 0.7.0), could give a converged run with a wrong duty; in the cases found the certificate said `FAILED`.

### What changes for an existing user

- **Numbers:** the corpus of released steady results is unchanged.
- **One replay rule changed** (ADR 0025, Amendment 1). Where a matrix is nearly singular (`rcond_1` under 1e-5 in both records), a replay no longer compares the two estimates of the norm of its
  inverse with each other; the error bound, the rank and the regularity status are still compared. Between two records that the program wrote, this can turn a `MISMATCH`
  into a `MATCH`, never the reverse. The id of the comparison policy is the same, `T08-numerical-policy-v2`.
- **Optimisation: build the environment again.** 0.8 runs only in an environment made by `python -m openflowsheet.environments build nlp`; one made by the script of 0.7, which is gone, is refused (`nlp_solver_unavailable`).
- **Replay of older bundles.** A bundle of a `std.*` run made by 0.7.1 does not replay as equal on 0.8: the report says `MISMATCH` with `extension_changed`, because the program's own identity is part of the comparison. In the case
  tried, the steam turbine, a new solve on 0.8 gave the same solution state. Replay such a bundle with 0.7.1, or solve again. A version 1 bundle (`SYN-001-nominal`) still replays bitwise.
- **Do not open a project of 0.8 with 0.7.1.** Once a project has a run in time or an optimisation that was resumed, 0.7.1 cannot list its jobs and answers `internal_error`.
- **A right document can now be refused.** On a group basis whose groups are single components under other names (for example `aa` for C2H4 and `zz` for Cl2), 0.7.0 gave a right, `VERIFIED` result; 0.8 refuses it with
  `carried_components_mismatch`. Use the true basis: it gives the same answer.
- **The five records of the vinyl chloride example have new digests** (table below), because vinyl chloride had the wrong InChIKey. Right is `BZHJMEDXRYGGRV-UHFFFAOYSA-N`; it was `BLYOHBPLFYXHQX-UHFFFAOYSA-N`. No number in the records changed. A project that has the
  old records still solves; a new document that names an old digest is committed but validates `INVALID`. A parameter set of yours that names an old digest or the old key no longer matches, and **no message
  of its own says so**.
- New: the operations `submit_run` and `get_trajectory`, the command `trajectory`, and the task `transient` of `validate` (`READY_FOR_TRANSIENT`). A steady solve of a flowsheet with a unit that runs in time is refused with
  `mode_unsupported` and the unit's name.
- Plugins can declare the kinds `run_kind` and `solver_route`, and a unit that integrates itself. They cannot declare a `holdup_kind`.

**Digests that moved**

| Digest | 0.7.1 | 0.8.0 | Why |
| --- | --- | --- | --- |
| Record C2H4 | `e0deaeb69b22` | `6aed1e7c6f14` | the source file of the five records changed |
| Record Cl2 | `a1cd2c3ec28e` | `00e831d273a8` | the same |
| Record EDC | `55dbd8e0343b` | `db058f3db31c` | the same |
| Record VC | `609b5cfe65f7` | `c919e7204603` | the same, and its InChIKey |
| Record HCl | `fb2c3a0ef791` | `01f24b23fc83` | the same |
| Served MCP surface | `01991c1591bd` (c_21) | `f47762139e9d` (c_33) | Links c_22 to c_33: run kinds, reactors, `submit_run`, checkpoints, the environment record, the scenario, `get_trajectory` |
| Message catalogue | `15fe1cd2a826` | `cb38f58dbbfa` | 615 entries, 538 in 0.7.1 |
| Extension registry, built-in tables | `6dfe5bb29b15` | `749e29c1c4b4` | New units, run kinds and solver routes: 129 descriptors, 101 in 0.7.1 |
| `compiler_sha256` of version 2 runs | `1d8b9be70897` | `70343f4aaf71` | The compiler takes units that run in time and reactors, and the refusal above |

### What agents have been tested on

In the campaign `v17-c3` an agent completed 27 of 30 registered tasks over MCP (24 were needed). It ran on the product of 0.6.0, with one pinned model. The result is carried to 0.8.0 without new runs, across twenty changes of the tools. **No agent has used the operations that
0.7 and 0.8 add:** none has started a run in time, read a trajectory, resumed an optimisation or used a reactor through the tools. One old task, T10, expects the answer "not supported" to a run in time; that answer holds for
its version 1 document only.
**V17 is PASS** at the candidate, on the row `V17 carry` (`release/acceptances.md`): `v17-c3`'s files are unchanged since 0.7.1, and no agent has seen the twenty links
c_14 to c_33. Task T09 was completed in 1 of 3 runs and T10 in 2 of 3. Record: `docs/reviews/V17C3-G17-verdict.md`.

### Registered exits that are not plainly met

- **E-F7-5, partly met:** a vessel that drains is followed up to the moment it is empty. What happens after it is not there; moved to 0.10 (X26).
- **E-F7-6, not built:** refilling an emptied vessel; moved to 0.10 (X26).
- **E-F7-11, partly met:** a unit cannot have an integer state in time (`construct_unavailable`); moved to 0.10 (X26).
- **E-F7-1, met with a test-only property method:** no property method of the package evaluates a group basis, so you cannot run such a tank.
- **The co-simulated unit (L08-3)** is met by a Python unit inside the program; no other program was connected. **The agreement with IDAS (L08-5)** is met on the eight registered cases that IDAS can state. **The environments (L08-6)** are met for optimisation, judged at the candidate. For the reactor environment the evidence at the candidate is insufficient; it was measured before, as said above.
- **Checks that say `fail` in the manifests:** in F7 its exits (as above), its closing run (one test, the review of a tool text that was not yet signed) and its generator checks (37 of 39: one known failure, repaired since, and one that needs an archive that was not there); in TX its generator checks (36 of 37, the same archive); in INFRA-1 its full check list (one of 115 rows, the same known failure). The first X07b manifest has two for macOS and Windows; the next one, at `0f817d499`, has both as passed.

### Work behind these features, with its manifests

- **SCALE-B:** property calls in batches, the speed above. The equality of batched and single calls was judged on one Linux x86-64 machine in the manifest.
  Manifest `evidence/SCALE-B/15df50b4776aa68cacdb8dd4add8ea31ec37b346/manifest.json`.
- **INFRA-1:** one list of the repository's generator checks and a command to run before a push, for developers. Manifest `evidence/INFRA-1/57ebf1aac3232adf1db408113f114dc2bccf0c5c/manifest.json`.
- **CH08:** restructured code with the released results identical, the refusal `carried_components_mismatch` and the corrected InChIKey. Manifest `evidence/CH08/cf5efae1cff01d72b6e08265743e2e1c676b889e/manifest.json`.
- **A known error in a document:** section 12 of `docs/m03-ipopt-audit.md` still calls ADR 0032 Amendment 2 Proposed. It is Accepted. The line is corrected in 0.9.

### Moved to 0.9 or later

- **0.9:** a faster, compiled Peng-Robinson; property estimation (Joback) and data from the web (NIST WebBook, PubChem, ThermoML); fits of other forms and of k_ij; the check of a property method's own reference state; three phase-equilibrium
  items open since 0.7; and the design toolkit: sizing and costing, rigorous exchangers, a flowsheet editor, CAPE-OPEN, rate-based columns, petroleum assays.
- **0.10:** batch recipes, relief and blowdown, emptied vessels, synthesis, electrolytes.
- **No release planned yet:** transport properties of dense gases and liquid mixtures, adsorption cycles, and the parts of the version 2 document that are still refused.

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.8 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38, L-X04-1, L-X04-2, L-X04-3 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-12-31 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the same 149 starts
  as at 0.7.1. Its acceptance of 2026-12-25 lapsed at C.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C.
- **W26 PASS**: G14 not judged at 0.8.0: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63). 0.8.0 does not
  claim W27 either.

The accepted failure clauses in force at C (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-12-31 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.8-envelope-1`
(`benchmarks/t08/support_envelope.yaml`). The limits of runs in time and of the reactors (L-F7-1, L-F7-2, L-TX-1 to L-TX-8,
L-X13-1 to L-X13-4) are stated in the sections above.

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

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
- human numerical and process-modelling review is pending in the manifests of the packages of 0.8

## v0.7.1 — released 2026-12-26

*Notes at the release candidate C = `2944a87e01bf57dda23bac44a46f7e89058be474` (RP §9.2 step 3; line `0.7`, gate set
`v0.7-gate-v1`, envelope `v0.7-envelope-2`, evidence package REL071). Nothing below is released until the tag; the tag
and every publication are the user's. 0.7.1 is a patch release of 0.7.0 with one repair. It claims what 0.7.0 claims,
V11 to V20, W21 to W26 and X31; W27 is not claimed. The verdicts are `docs/reviews/REL071-verdicts.md` (judged
2026-12-25); at C two gates FAIL, as stated below.*

### Fixed

- **In 0.7.0, a `std.*` parameter given a quantity of the wrong kind was used by its number, and the run could be
  reported `VERIFIED`.** For example, a `p_spec` of 2634450 K was solved as 2634450 Pa; a `t_spec` given as a pressure
  and a `pressure_drop` given as a temperature were also reported `VERIFIED`. 0.7.1 refuses such a parameter when you
  solve, with `parameter_quantity_invalid`, and names the unit instance and the parameter. The same holds for each member
  of a parameter given per component, for the parameters of a template, and for a quantity whose stated dimension is not
  that of its kind.
- A parameter stated in another kind of the same dimension, for example a split fraction as `mole_fraction`, is refused
  too; its 0.7.0 result can be right, but the document must state the declared kind.
- **`validate` does not see it:** it still answers `READY_FOR_SIMULATION` for such a flowsheet. The refusal comes from
  `solve`.
- **Which releases have the error:** 0.7.0 only. Earlier releases solve no `std.*` flowsheet, and a wrong kind on one of the older units
  (`syn001.*`, `c1.*`, `thermal.*`) is refused by `validate` with `parameter_kind_unsupported`, in 0.7.0 too.
- **What to do:** install 0.7.1 and solve your `std.*` flowsheets of 0.7.0 again. If a parameter is refused, correct it,
  and do not rely on the 0.7.0 result of that document.
- No other change: the numbers of the registered cases are those of 0.7.0, and there is no new operation. No agent run
  was made for 0.7.1.

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.7 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38, L-X04-1, L-X04-2, L-X04-3 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-12-25 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the same 149 starts
  as at 0.7.0. Its acceptance of 2026-12-24 lapsed at C because `src/openflowsheet/` changed.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C.
- **V17 PASS** rests on the carry of `v17-c3`'s agent evidence, measured on the product of 0.6.0, across the eight links
  c_14 to c_21, which no agent has seen. In `v17-c3` one pinned model, over MCP only, completed 27 of 30 runs (threshold
  24). Task T09 was completed in 1 of 3 runs and T10 in 2 of 3, and T10 is not measured on 0.7. No false verification was
  found among the 32 certificates that were judged; 11 certificates were not judged. Record:
  `docs/reviews/V17C3-G17-verdict.md`.
- **W26 PASS**: G14 not judged at 0.7.1: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63). 0.7.1 does not
  claim W27 either.

The accepted failure clauses in force at C (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-12-25 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.7-envelope-2`
(`benchmarks/t08/support_envelope.yaml`). The declared misses E-F5-2, E-F5-3 and E-F5-5 of the 0.7.0 section stay.

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

### What it is not

The 0.7 line's registered phrases.

- numerical verification, not empirical validation
- no global optimality
- the release is judged on Linux only, except that v2 lowering and the steam-turbine case are also judged on Windows and macOS
- bundles reproduce across platforms only between Linux x86-64 and aarch64
- the nlp and reactor environments and the coolprop extra are Linux only, and Windows refuses external models
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; a second liquid needs Peng-Robinson
- the thermal.* units take declared stream phases and do not discover them
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.7.0
- no CFD or Peclet refinement
- no external benchmark score
- std.* units are steady-state only
- no std.* distillation column and no std.* kinetic reactor
- no optimisation of std.* flowsheets
- a plugin's units and methods are selectable only in v2 documents on the h_mass coordinate
- no run detects a property method whose own reference state is wrong
- no certificate row detects a temperature cross in a heat connection
- the v2 schema is registered, not frozen byte for byte, and its preview slots are refused
- no agent campaign on the operations 0.7 adds
- no job resume, and no branch merge or rebase
- no TLS or OAuth on the HTTP server

Human numerical and process-modelling review is pending: no manifest of these packages carries such a sign-off.

## v0.7.0 — released 2026-12-24

*Notes at the release candidate C2 = `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d` (RP §9.2 step 3; line `0.7`, gate set
`v0.7-gate-v1`, envelope `v0.7-envelope-1`, evidence package REL070). Nothing below is released until the tag; the
tag and every publication are the user's. 0.7.0 is the multiphase core and the generic units (R-1070, ADR 0057
Amendment 3): F4, F5, F6, F8 WO4 and WO6, the X items and PrISMa. It claims what 0.6 claims, V11 to V20, W21 to W26 and
X31; W27 is not claimed. The verdicts are `docs/reviews/REL070-verdicts.md` (judged 2026-12-24); at C2 two gates FAIL,
as stated below.*

### In short

- **New:** generic `std.*` units, property methods chosen per flowsheet and per unit, phase discovery up to two liquids
  and a vapour, a decanter, energy connections, steady controllers, reusable templates, transport properties, an adsorbed
  phase, and a heat-capacity fit.
- **Good for:** steady flowsheets where you do not know the phases in advance: a turbine that may end wet, a decanter, a
  chloride plant with recycles.
- **Not for:** dynamics, distillation columns and kinetic reactors on the new route (there is no such `std.*` unit),
  sizing and costing hooks, or any result you need validated against plant data.
- **For an existing user:** the `syn001.*`, `c1.*` and `thermal.*` units stay. The registered version 1 corpus gives the
  same numbers bit for bit; the identity of `wilson-ig-v2` moved, and a start outside the corpus can differ in its last
  digits (R-1085, R-1086).
- **No agent has used the operations that 0.7 adds.** The agent results below are those of the campaign `v17-c3`, which
  ran on the product of 0.6.0.

### F6, X10, W3 — generic units (ADR 0065, accepted 2026-12-03)

- Thirteen process units and one controller: `std.feed`, `std.sink`, `std.mixer`, `std.splitter`, `std.valve`,
  `std.heater`, `std.pump`, `std.compressor`, `std.turbine`, `std.flash`, `std.decanter`, `std.conversion_reactor`,
  `std.component_separator` and `std.pid`.
- **A steam turbine that ends wet needs no declared phases.** 0.7 solves a steam-turbine expansion whose isentropic state is wet (water, IAPWS-95; 3.0 MPa, 623.15 K to 75 kPa, eta 0.85) with no declared phases; the run is VERIFIED and its outlet quality and enthalpy agree with an independent 50-digit IAPWS-95 reference (|d beta| 4e-16, h 6e-15 relative).
- **The coverage matrix is complete:** each of its 168 pairs of unit and property method is classified. 61 are built: 56
  have a case that ends `VERIFIED`, and 5 are `std.pid`, which has no material stream and so no case. The other 107 are
  refused with a reason: 56 name an older method whose composed form is built, 28 name internal methods, 18 are stated
  limitations and 5 are not meaningful. Complete means that every pair is classified, not that every pair is built.
- **Seider's vinyl chloride process** runs with recycles and compares with the book's Table 2.7: 160 cells, none outside
  the registered tolerance; the largest temperature difference is 2.35 K (tolerance 3 K). This is a comparison with a
  published flowsheet, not validation against a plant.
- **Equivalence with the legacy units.** `std.*` is equivalent to the legacy units on every compared corpus case (8 of 9; on GP-M2 the legacy turbine refuses a two-phase isentropic outlet, S11.A81, and `std.turbine` solves it VERIFIED); 78 corpus cases are `equivalence_pending` (the `syn001` leg and units outside the seed).
  No legacy unit family is at parity and none is closed.
- Manifests: F6 `evidence/F6/23fcbb3a…/manifest.json`, X10 `evidence/X10g/58875472…/manifest.json` (its 132 pairs; the
  168 are counted at C2), W3 `evidence/W3/20dd603f…/manifest.json`.

### F6 — energy connections, controllers, signals and templates (ADR 0065 D10, D11, D13)

- **Energy connections** join the duty or work ports of two units, so that the heat one gives is the heat the other
  takes. The value is positive from the `from` unit to the `to` unit. Between units that declare their heat path, the
  certificate has a row `heat_direction` that fails when the whole giving side is colder than the whole receiving side.
  It does not see a temperature cross: an exchanger whose cold outlet is warmer than its hot inlet can be `VERIFIED`, so
  compare the end temperatures yourself. The component separator and work connections have no such row.
- **Controllers:** `std.pid` holds a measured quantity at its setpoint by moving a specification or a parameter of
  another unit. At steady state it is an exact condition: either the setpoint is met, or the output stands at a limit and
  the run says so (`controller_saturated`). A proportional-only law is refused in steady mode.
- **Signals** carry a stream temperature, a duty or another variable to a specification or parameter elsewhere.
- **Templates:** a stored revision can be a block in another one, several times and up to 8 levels deep, with chosen
  ports and parameters exposed. The tested flowsheets with templates give bit for bit the solution of the same
  flowsheet written flat.

Limits of these parts:

- **Scaling is met with a thin margin (E-F6-15).** On a repeated-stage column of 10 to 100 stages the compile time grows
  with the exponent 0.598 in the number of stages and the time per iteration with 1.254 (limit 1.3 for each); all five
  sizes verify. The result rests on N = 100, where the first solve stagnates and a second start converges; N = 263 was
  not run on the current code. No bundle records which start was used. The planned 10,000-variable rate-based probe
  cannot be built, since `std` has no rate-based stage.
- A controller at its limit can fail when the state there lies across a phase boundary from the setpoint. A run can also
  report `CONVERGED` with a row out of tolerance; the verifier then fails it, so it is never `VERIFIED`.
- A signal that writes a setpoint far from the value declared in the document does not end `VERIFIED`. A heat curve has
  no public operation yet.
- A phase-set change costs one of the policy's 5 attempts, so a flowsheet that meets two can end `ATTEMPTS_EXHAUSTED`.
  With several controllers a repeated joint regime ends the search `ACTIVE_SET_CYCLING`. One recorded controller case
  with a 300 K feed ends `EVALUATION_ERROR` before any attempt. All three are typed failures.
- At very small flows (the recorded case: a feed of 3.4e-5 mol/s) a derived specification or signal can miss its check of
  1e-6 K, and the run is then not `VERIFIED`.
- A stream that returns to flow at exactly the end of the two-phase region (vapour fraction 1) can end `FAILED`.
- The certificate judges the flattened flowsheet; nothing independent checks the flattening of templates itself.
- A replay bundle names its templates but does not contain them. Without the template revision in the project, a replay
  is an inspection only.
- A solve policy of contract version 1 or 2 that names the new cycle rule runs under the old, stricter rule without a
  message (F6-SATB-4). A policy that loosens the `heat_rate` tolerance also loosens the check on the sign of a machine's
  work (F6-SATB-5).

### F4 — property methods (ADR 0063, accepted 2026-12-03)

- A version 2 flowsheet names its property method in `property_methods.default`. For `std.*` units: `cubic.pr-v1`
  (Peng-Robinson, vapour and liquid, components from records), `composed.iapws95-v1`, `composed.coolprop-heos-v1`,
  `composed.wilson-ig-v2` and `composed.pr-c1-v1`.
- **One unit can use another method** (`property_methods.overrides`, one method per unit). Enthalpies are put on one
  reference, so the energy balance closes across the boundary, and the run reports the temperature difference between the
  two methods there. That difference is information; no certificate row judges it.
- The verifier reads the method assignment from the flowsheet itself: a unit computed with another method than the one
  assigned fails (`method_not_assigned`).
- **A wrong reference state inside a property method is not detected.** Every energy balance still closes, because both
  sides share one enthalpy. The registered pair `composed.iapws95-v1` and `composed.coolprop-heos-v1` agrees within
  2.7e-9 J/mol at three states, and `cubic.pr-v1` is paired with `composed.pr-c1-v1`; `composed.wilson-ig-v2` is in
  neither pair. The limit matters for methods you add. A check is planned for 0.8.
- Overrides are exercised with two built-in pairs and test methods only. A reaction with inconsistent reference data
  gives the notice `reaction_heat_datum`, not a refusal.
- Manifest `evidence/F4/930d8c75…/manifest.json`.

### F5, X08, X09, STAB1 — phase equilibrium (ADR 0064, accepted 2026-12-03; ADR 0081, accepted 2026-12-16)

- The solver opens each state with a flash and a stability test, and finds one phase, vapour and liquid, two liquids, or
  two liquids and a vapour. The verifier checks the claimed state with its own local stability search instead of solving
  it again.
- **A decanter** (`std.decanter`) with vapour, light liquid and heavy liquid outlets: the registered case is `VERIFIED`
  with no declared phase, and its bundle replays bitwise between the installed package and the checkout, both ways.
- **Pure ammonia with Peng-Robinson** flashes on a saturation route (13 to 17 evaluations a state, 60 to 1632 before), and
  a saturation request above the critical point is refused (`saturation_absent`). Against CoolProp's equation of state the
  registered states differ by at most 0.27 K in saturation temperature, 0.99 % in saturation pressure and 3.75 % in heat
  of vaporization. The method is not validated for ammonia, and its liquid volume is 11.7 % high at the registered state.
  The legacy route's refusals are unchanged.
- A derived temperature specification on a routed outlet (`std.flash` in T mode) now compiles and starts.
- **The PyMRM ammonia reactor has a wider box** by explicit choice of the variant `pymrm-6089593-g2-nz800-s123-v4`: inlet
  573.15 to 773.15 K (v3: 643.15 to 733.15 K), 21 of 21 points `ok` in each of two equal runs. v3 is unchanged. This is
  a regression at the pinned model, not a validation.
- **Not met (E-F5-2):** the generalised phase controller opens as the older one does at 75 of 82 registered two-candidate
  points. The other 7 are restarts after a phase disappeared. Version 1 flowsheets keep the older controller.
- **Partly met (E-F5-3, E-F5-5):** three items are open and moved to 0.8: the attempt-level record of a root switch
  (Q5.A10 (a)), a heater with kinetics on a stream that carries solids (Q8.A7), and the disappearance of a precipitated
  salt (Q8.A5). One registered vapour value of a stability test (Q-F5-W1-1) is also not reproduced as specified.
- **Two misses are recorded for the stability test (STAB1).** On the registered decanter case the new set of trial phases
  costs 17.6 % more evaluations than the old one (the registered band was 15 %). In one case at a phase boundary the
  verifier's audit passed where the registration expected `saturation_ambiguous`; the review found that expectation wrong,
  and the case was registered again as a pass, beside a new one that does give that answer.
- At C2 the audit of version 2 certificates covered 2 certificates and 20 rows (14 pass, 6 not applicable). The corpus
  issues no version 2 certificate, so its part of the audit is empty.
- Manifests: F5 `evidence/F5/76212487…/manifest.json`, X08 `evidence/X08/26932a44…/manifest.json`, X09
  `evidence/X09/74ec881e…/manifest.json`, STAB1 `evidence/STAB1/633ac45a…/manifest.json`.

### X17 — transport properties and the stream table (ADR 0068, amended)

- `get_stream_table(transport=True)` adds viscosity (`mu`) and thermal conductivity (`lambda`) per phase and gas
  diffusivity (`D_ms`) per binary pair, computed on read from the converged state; no residual, certificate or replay
  reads them. Pure fluids use CoolProp 8.0.0's reference correlations (`transport.coolprop-v1`); gas mixtures, and every
  diffusivity, use dilute-gas kinetic theory (`transport.kinetic-gas-v1`).
- The parameter set `x17-transport-v1` ships in the package, with its attributions in `NOTICE`.
- Refused, never extrapolated: gas mixtures above reduced density 0.05 and liquid mixtures. Liquid diffusivity and
  derivatives of transport items are not provided. No value is validated against experiment.
- Reported, not gated: for pure gases at 1e3 Pa the kinetic theory differs from CoolProp's reference correlations by up
  to 7.4 % in viscosity, 8.2 % in the thermal conductivity of nonpolar gases and 31 % in that of polar gases.
- The dipole moments were not checked against their primary table (NSRDS-NBS 10, question X17 Q1). For ammonia the choice
  of branch would change only if the true value were 1.439 D or less; 1.47 D is used.
- `get_stream_table` also serves runs with `std.*` units, without transport: the run is compiled again from its bundle
  without a solve, and `transport=True` is refused (`construct_unavailable(stream_table:transport, unassigned)`).
- Manifest `evidence/X17/29d23fc7…/manifest.json`.

### X11 — fitting component data (ADR 0061 Amendment 1)

- `fit_record` fits the ideal-gas heat-capacity correlation `cp_ig_poly4_theta` to a table of temperatures and heat
  capacities (Python, HTTP `POST /v1/records/fit`, MCP, and `records fit --request`). No other correlation can be fitted.
- A record search shows each record's origins, and a run that reads an estimated entry says so (`estimated_data_read`).
  0.7 produces no estimated value itself; estimation (group contribution) and web fetchers are in 0.8.
- Manifest `evidence/X11/0ecfa3e4…/manifest.json`.

### PrISMa — the adsorbed phase (ADR 0064 Amendment 8, ADR 0061 Amendment 2, ADR 0062 and 0063 PRISMA-A2 and A3)

- The flash routine can flash a gas (TP or PH) against a solid sorbent with a multi-component single-site Langmuir
  isotherm and ideal adsorbed solution theory (`langmuir-iast-v1`), on `cubic.pr-v1`. Isotherm parameters are an ordinary
  parameter set with a temperature validity; three quantity kinds are new. User page: "Adsorbed phase".
- Refused, never a number: a temperature outside the set's validity, an adsorbed-only state, the other flash types, a
  sorbent on a `kg` basis, a reaction naming the sorbent, and several isotherm sets in one substream.
- No test runs it through a `std.flash` unit. The compiled route was exercised through one `std.heater`, without a
  certificate; no other unit, recycle or mixed gas and sorbent network was tried.
- The evidence is synthetic: nothing is compared with a measured isotherm. A small extract of the published PrISMa data
  is in the repository with its CC-BY-4.0 attribution (`benchmarks/prisma/zenodo/`); no case uses it yet.
- Manifest `evidence/PrISMa/0d7017a8…/manifest.json`; it predates the extract.

### F8 — replay bundle v2 and run evidence (ADR 0067 WO4 and WO6)

- Runs with `std.*` units write replay bundle v2, which holds the data lock and the records your rights allow, and
  `reproduce` reruns it. Each such bundle carries `run-evidence.json`: which methods, records and notices the run used.
  Changing the review status or attestation of a method moves no identity of the run.
- Replay of a v2 bundle across architectures is not judged at the release candidate.
- Manifest `evidence/F8/eca9f965…/manifest.json`.

### Verification, speed and the work behind these features

- **VR:** a replay now compares the rerun's outcome with the bundle's manifest, the certificate reconciles the phase
  report with the compiled points, and the declared tolerance of a specification is checked. Manifest
  `evidence/VR/e841c340…/manifest.json`.
- **RR:** the inner solve for the phase amounts no longer runs into its pass limit on the registered decanter case (903
  capped calls before, 0 after). Manifest `evidence/RR/f6abebb8…/manifest.json`.
- **PERF:** property evaluations are reused within a run when the inputs are exactly equal; every solution vector of the
  package's benchmark set stayed equal. Manifest `evidence/PERF/600a4d34…/manifest.json`.
- **PERF-VCM:** a timing probe of the vinyl chloride process takes 16.1 s instead of 24.5 s (median of 3 on one
  workstation), with bit-identical property results. Manifest `evidence/PERF-VCM/0eed0773…/manifest.json`.
- **E0:** faster cold starts. The registered decanter case took 416.5 s on the public route when first built (X08); its
  cold-start benchmark was measured at 2.54 s. Both are single workstation figures, not taken again at C2. Manifest
  `evidence/E0/c39f3d97…/manifest.json`.
- **F6WO6:** the comparison of `std.*` with the legacy units, the rule for retiring a legacy unit family, and an adapter
  for version 1 units that own no variable. Its own two equivalence criteria were not met there; the counts above are
  F6's, after F6GAP. Manifest `evidence/F6WO6/bc83ec7a…/manifest.json`.
- **F6GAP:** two gaps that comparison found are closed: a vapour fraction as specification with the pure-fluid methods,
  and an entropy flash with a component at zero flow. Manifest `evidence/F6GAP/f40c695c…/manifest.json`.
- **V17C3:** the tasks, reference answers and scorer of the campaign `v17-c3`. The manifest covers the build, not the
  campaign's result. Manifest `evidence/V17C3/c691ae44…/manifest.json`.
- **CH07:** restructured code; the registered corpus is identical. Manifest `evidence/CH07/05113094…/manifest.json`.
- **POL:** a developer tool that judges each moved result by its size and sign (ADR 0080). Manifest
  `evidence/POL/c39f3d97…/manifest.json`.

### Parts of the version 2 document: registered and preview

- **Registered at 0.7.0**, so that a change needs a recorded amendment: `property_methods.default` (a registered method
  id), per-unit `property_methods.overrides` (`{instance, method_set}`) and `instances[].template`. The byte-level freeze
  of the schema is left to a rehearsal in 0.9.
- **Preview into 0.8, refused today and open to change:** a method per side of a unit, and a method set written as an
  object; phase assertions on connections and in lists of candidates; declared port maps; every use of expressions;
  kinetics in reaction sets; derived quantities by expression (only built-in ones are admitted); equipment classes and
  costing hooks; the content of `sections`.
- The registry marks the `std.*` units and the new methods `preview`, and a run that uses them repeats that as the notice
  `preview_kind`.

### What changes for an existing user

- Version 2 documents that 0.6 refused may now run. With the policy `default` they use `F6-compiled-v1`, which
  `get_project` now lists; a version 1 policy is refused on them.
- `list_models` still lists the legacy units only. Use `list_capabilities`
  (`openflowsheet capabilities --kind unit_model --prefix std.`) for the new ones.
- `check_admission` accepts a method per side; one operation is new, `fit_record`; `get_stream_table` has the option
  `transport`.

Digests that moved:

| Digest | 0.6.0 | 0.7.0 at C2 | Why |
| --- | --- | --- | --- |
| Implementation of `wilson-ig-v2` | `fff6d9ebaea2` | `5d3b7b9d70d8` | A component at exactly zero flow takes no part in a delegated entropy flash. No computed value of the corpus moved; its identity rows were registered again (R-1127, R-1128). A 0.6.0 bundle on this method may not match on replay; that was not run. |
| Served MCP surface | `de241b22b436` (c_13) | `01991c1591bd` (c_21) | Links c_14 to c_21: R-1077, R-1078, R-1079, R-1081, R-1109, PRISMA-A2 (R-1136), R-1101 and F5-A11 (R-1131) |
| Message catalogue | `430780d5bb11` | `15fe1cd2a826` | New codes; 538 entries, of which 305 are stubs |
| Extension registry, built-in tables | `1b7db34e3922` | `6dfe5bb29b15` | New units and methods; 101 descriptors |
| `compiler_sha256` of version 2 runs | none | `1d8b9be70897` | New: 0.6.0 compiled no version 2 run |

The list of released message codes (`released-codes.txt`) was not extended at 0.7.0. The test that no released code is
ever removed therefore covers the 363 codes listed since the 0.4.0 line, and not yet the 175 other codes of the
catalogue. The list is extended on `main` after the release.

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.7 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38, L-X04-1, L-X04-2, L-X04-3 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-12-24 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the registered
  failure; they are the same 149 starts as at 0.6.0. Its acceptance of 2026-11-29 lapsed at C2 because
  `src/openflowsheet/` changed. The user accepted it again for 0.7.0 on 2026-12-24.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C2.
- **V17 PASS** rests on the carry of `v17-c3`'s agent evidence, measured on the product of 0.6.0, across the eight links
  c_14 to c_21, which no agent has seen. In `v17-c3` one pinned model, over MCP only, completed 27 of 30 runs (ten tasks,
  three runs each; threshold 24; one-sided lower 95 % bound 0.761). Task T09 was completed in 1 of 3 runs and T10 in 2 of
  3. No false verification was found among the 32 certificates that were judged; 11 certificates were not judged. There
  was no unauthorized action. The campaign does not measure T10 on 0.7: its reference answer no longer matches the
  policies that 0.7 offers, since `F6-compiled-v1` was added. Earlier campaigns: `v17-c1` 19 of 30 (not met), `v17-c2`
  25 of 30 (met). Record: `docs/reviews/V17C3-G17-verdict.md`.
- **W26 PASS**: G14 not judged at 0.7.0: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not
  claimed.

The accepted failure clauses in force at C2 (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-12-24 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.7-envelope-1`
(`benchmarks/t08/support_envelope.yaml`).

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

**Acceptances.**

The seven rows of `release/acceptances.md` at C2 (`release_gate.py --line 0.7 --rc C --lapses`):

- V14 (b): accepted 2026-12-24, "Confirm both answers, continue the release" (the 2026-11-29 row lapsed at C2).
- X31 (c): accepted 2026-10-30, stands.
- Claim set (V11 to V20, W21 to W26 and X31 claimed; W27 not claimed): accepted 2026-10-30, stands.
- V17 carry (`v17-c3`'s agent evidence across c_14 to c_21, and T08.B50's surface across all twenty-one links): accepted
  2026-12-24, "Confirm both answers, continue the release", stands.
- M02 N1 (the reactor child process ships with its no-isolation label): accepted 2026-11-22, stands.
- M03 N1 (the licences of the optional `nlp` extra): accepted 2026-11-29, stands.
- coolprop and lca licences: accepted 2026-10-30, stands.

### What it is not

The 0.7 line's registered phrases.

- numerical verification, not empirical validation
- no global optimality
- the release is judged on Linux only, except that v2 lowering and the steam-turbine case are also judged on Windows and macOS
- bundles reproduce across platforms only between Linux x86-64 and aarch64
- the nlp and reactor environments and the coolprop extra are Linux only, and Windows refuses external models
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; a second liquid needs Peng-Robinson
- the thermal.* units take declared stream phases and do not discover them
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.7.0
- no CFD or Peclet refinement
- no external benchmark score
- std.* units are steady-state only
- no std.* distillation column and no std.* kinetic reactor
- no optimisation of std.* flowsheets
- a plugin's units and methods are selectable only in v2 documents on the h_mass coordinate
- no run detects a property method whose own reference state is wrong
- no certificate row detects a temperature cross in a heat connection
- the v2 schema is registered, not frozen byte for byte, and its preview slots are refused
- no agent campaign on the operations 0.7 adds
- no job resume, and no branch merge or rebase
- no TLS or OAuth on the HTTP server

Human numerical and process-modelling review is pending: no manifest of these packages carries such a sign-off.

## v0.6.0 — released 2026-11-29

*Notes at the release candidate C' = `139a20e774ee45c506a7577414f01231e12b5b42` (RP §9.2 step 3; line `0.6`, gate set
`v0.6-gate-v1`, envelope `v0.6-envelope-1`, evidence package REL060). Nothing below is released until the tag; the
tag and every publication are the user's. 0.6.0 is the line the user chose (R-1070, ADR 0057 Amendment 3): F2, F8
WO1–WO3 and WO5, and X06. It claims what 0.5 claims, V11–V20, W21–W26 and X31; W27 is not claimed. The verdicts are
`docs/reviews/REL060-verdicts.md` (judged 2026-11-29); at C' two gates FAIL, each with a standing acceptance, as
stated below.*

### F2 — the material model (ADR 0062, accepted 2026-11-27; ADR 0019 Amendment 9)

- Quantity kinds with one spelling rule (`schemas/units.json`) and provider-level material types in
  `openflowsheet.material` (re-exported from `openflowsheet.thermo`).
- Connection definitions as an F1 kind (`connection_definition`, `schemas/connection-definition.schema.json`), with
  attribute, derived-quantity, kinetics and section payload kinds; phase ids and variable ids with their grammars;
  the material layout and `solution-state-v2`.
- `Specification` v2 and `ProcessRevision` v2 (`schemas/specification-v2.schema.json`,
  `schemas/process-revision-v2.schema.json`). `parse_revision` reads a document by its `schema_version`. A v2 document
  that v1 can express is lowered to its v1 twin and solved by the same solve as before: a lowered run is a v1 run in
  every artifact (D8), so no released number, hash or replay moves. Any other v2 document is refused with each
  construct it uses, once each, as `construct_unavailable(<construct>, <foundation>)`.
- `commit_change`, `preview_change`, `diff_revisions`, `validate_revision`, `check_admission` and run submission accept
  v2 documents; results gain no field. `check_admission` adds F2's checks (thermal coordinate, port compatibility,
  solid roles, grids, basis validity, signal kinds) to its notices and refusals. Optimization and revision-region
  continuation lower a v2 document as the solve does.
- The served surface gains chain link c_11 (R-1072). Manifest `evidence/F2/fb75c409…/manifest.json`.

### F8 — identity and replay v2 (ADR 0067 WO1–WO3 and WO5, accepted 2026-11-27; ADR 0019 Amendment 12)

- `RunManifest` v2 (optional members of `run-manifest.schema.json`), with the `replay-report`, `records-index` and
  `run-evidence` schemas; `bundle_format` is a non-structural field.
- The replay-bundle v2 format (`run/bundle_v2.py`; `run/bundle.py` unchanged): a bundle that carries its data lock
  and embeds the records its rights allow.
- Replay of a v2 bundle (`run/replay_v2.py`; one dispatch line in `run/replay.py`): integrity, format, numerical
  policy, environment, then a comparison of the bundle's `extensions_used` with the current registry
  (`extension_unavailable`, `extension_changed`) and a cross-check of the recorded usage. The application's replay of
  a v2 bundle returns `inspected_archived_results` with `NOT_RUN` and
  `construct_unavailable(v2 bundle rerun, F8-WO6)`. Solve paths write v1 bundles only; F8-WO6, the wiring of
  v2-compiled runs, is not in 0.6.0.
- Per-platform reference records (`run/platform_refs.py`, ADR 0067 D7): the comparator uses the current platform's
  record where one exists and reports `platform_reference_used(<platform>)`; a test holds the R0 projections of a
  case's records identical. No registered case has a per-platform record yet.
- The served surface gains chain link c_13 (R-1076). Not in 0.6.0 either: the evidence report (F8-WO4, with F4) and
  decision records with `forced_replay` (F8-WO7, refused `construct_unavailable(forced_replay, TX)`).
  Manifest `evidence/F8/18676313…/manifest.json`.

### X06 — application capabilities (ADR 0078, accepted 2026-11-26; ADR 0019 Amendment 18, accepted 2026-11-28)

- Four application capabilities and nine operations. The served surface gains chain link c_12 (R-1073). Manifest
  `evidence/X06/1a2782d1…/manifest.json`.
- MCP over streamable HTTP: `serve-http` serves the MCP tools at `/mcp`, stateless, with the bearer token checked on every request and a `403` for a foreign `Origin`.
- Branches: `list_branches`, `create_branch`, `delete_branch` and an optional `branch` on `commit_change` and `preview_change`; a branch is a store ref, in no revision, and promotion is `restore_from`.
- Project solve policies: `register_solve_policy` and `get_solve_policy` for immutable, validated `user.` policies, which a job names by id and a bundle replays without the project.
- In-band administration: `get_policy`, `grant_capability`, `revoke_capability` and `set_ambient_pressure`, off until `openflowsheet project administration on`, refused on a non-loopback server, never over-granting the caller.
- Not in 0.6: job resume, deferred to F7 D14 (ADR 0078 D3).

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.6 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38, L-X04-1, L-X04-2, L-X04-3 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-11-29 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the registered
  failure, unchanged since 0.4.0. Its acceptance of 2026-11-23 lapsed at C' because `src/openflowsheet/` changed;
  the user accepted it again on 2026-11-29.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C'.
- **V17 PASS** rests on the carry of `v17-c2`'s agent evidence (on the R-137 surface) across thirteen links, R-192 to
  R-1051 and 0.6.0's R-1072, R-1073 and R-1076, which the user confirmed for 0.6.0 on 2026-11-29. No agent has yet
  driven F1's or F3's tools, F2's widened `check_admission`, X06's operations or F8's schema changes; the campaign
  `v17-c3` is the first item for 0.7.
- **W26 PASS**: G14 not judged at 0.6.0: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not
  claimed.

The accepted failure clauses in force at C' (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-11-29 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.6-envelope-1`
(`benchmarks/t08/support_envelope.yaml`).

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

**Acceptances.**

All seven rows of `release/acceptances.md` stand at C' (`release_gate.py --line 0.6 --rc C --lapses`):

- V14 (b): accepted 2026-11-29, "Accept V14 (b) for 0.6." (the 2026-11-23 row lapsed at C').
- X31 (c): accepted 2026-10-30, stands.
- Claim set (V11 to V20, W21 to W26 and X31 claimed; W27 not claimed): accepted 2026-10-30, stands.
- V17 carry (thirteen links, R-192 to R-1076): accepted 2026-11-29, "Carrying v17-c2 for 0.6.0, with v17-c3 the
  first item for 0.7. Make sure it is done then."
- M02 N1 (the reactor child process ships with its no-isolation label): accepted 2026-11-22, stands.
- M03 N1 (the licences of the optional `nlp` extra): accepted again 2026-11-29 at C' (Decision Desk card
  `ofs-rel060-m03n1`).
- coolprop and lca licences: accepted 2026-10-30, stands.

### What it is not

The 0.6 line's registered phrases.

- numerical verification, not empirical validation
- no global optimality
- the release is judged on Linux only, except that v2 lowering is also judged on Windows and macOS
- bundles reproduce across platforms only between Linux x86-64 and aarch64
- the nlp and reactor environments and the coolprop extra are Linux only, and Windows refuses external models
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; no liquid-liquid split
- no automatic liquid/vapour regime switching for pure fluids
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.6.0
- no CFD or Peclet refinement
- no external benchmark score
- v2 revision documents solve only on the legacy route
- no solve reads the component record store
- a plugin adds no unit model or property method that a solve uses
- no F4 property methods, F5 phase equilibrium or F6 std.* unit models
- no run writes a v2 bundle, and a v2 bundle is inspected, not rerun
- no job resume, and no branch merge or rebase
- no TLS or OAuth on the HTTP server

## v0.5.1 — released 2026-11-24

*Notes at the release candidate C' = `ee934680d94879032b34ae8649baa31ff5a210c8` (RP §9.2 step 3; line `0.5`, gate set
`v0.5-gate-v1`, envelope `v0.5-envelope-2`, evidence package REL051). Nothing below is released until the tag; the
tag and every publication are the user's. 0.5.1 is a patch release of 0.5.0: one fix (X32) and a current PyPI page.
It claims what 0.5.0 claims, V11–V20, W21–W26 and X31; W27 is not claimed. The verdicts are
`docs/reviews/REL051-verdicts.md` (judged 2026-11-23); at C' two gates FAIL, each with a standing acceptance, as
stated below.*

### Fixed

- `README.md`'s status (the PyPI page) described 0.3.0: its table, its claims line and the quickstart's download tag
  now name the current release, and `tests/test_readme_current.py` checks the table's first row and the tag at every
  release (REL051).
- `openflowsheet project grant` prints the token alone on standard output and the capability, principal and
  rights on standard error, so the Coding Agents recipe `grant ... > token.txt` writes the file
  `serve-mcp --token-file` reads. In 0.4.0 the five labelled lines went to stdout and `serve-mcp` refused the file.
  A script that parsed `grant`'s stdout now reads the token as the whole of stdout, and the `capability`,
  `principal` and `rights` lines from stderr; `--capability-id` fixes the capability id in advance, for a later
  `revoke` (R-1064).

### The release procedure for a patch release (RP amendment A-14, R-1069)

- A minor line can now carry a patch release with its own evidence package. The loader check RP.L11 takes the id of
  `<line>.Z` for the largest Z the line's `covers` admits (`scripts/release_gate.py`), and RP.S02's version table is
  built around that release (`scripts/release_evidence_manifest.py`); a line that covers only `<line>.0` is checked
  as before. The 0.5 line covers 0.5.0 and 0.5.1, with package REL051 for 0.5.1. No change to the simulator.

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.5 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38, L-X04-1, L-X04-2, L-X04-3 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-11-23 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the registered
  failure, unchanged since 0.4.0. Its acceptance of 2026-11-22 lapsed at C' because `src/openflowsheet/` changed;
  the user accepted it again on 2026-11-23.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C'.
- **V17 PASS** rests on the carry of `v17-c2`'s agent evidence (on the R-137 surface) across ten links, R-192 to
  R-1051, as at 0.5.0. No agent has yet driven F1's or F3's tools; a campaign `v17-c3` is planned for 0.6.
- **W26 PASS**: G14 not judged at 0.5.1: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not
  claimed.

The accepted failure clauses in force at C' (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-11-23 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.5-envelope-2`
(`benchmarks/t08/support_envelope.yaml`).

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

**Acceptances.**

All seven rows of `release/acceptances.md` stand at C' (`release_gate.py --line 0.5 --rc C --lapses`):

- V14 (b): accepted 2026-11-23, "Accept for 0.5.1 (Recommended)" (the 2026-11-22 row lapsed at C').
- X31 (c): accepted 2026-10-30, stands.
- Claim set (V11 to V20, W21 to W26 and X31 claimed; W27 not claimed): accepted 2026-10-30, stands.
- V17 carry (ten links, R-192 to R-1051): accepted 2026-11-22, stands.
- M02 N1 (the reactor child process ships with its no-isolation label): accepted 2026-11-22, stands.
- M03 N1 (the licences of the optional `nlp` extra): accepted 2026-10-30, stands.
- coolprop and lca licences: accepted 2026-10-30, stands.

### What it is not

The 0.5 line's registered phrases (its W27 phrase, which names 0.5.0, holds for 0.5.1 too).

- numerical verification, not empirical validation
- no global optimality
- the release is judged on Linux only, not on Windows or macOS
- bundles reproduce across platforms only between Linux x86-64 and aarch64
- the nlp and reactor environments and the coolprop extra are Linux only, and Windows refuses external models
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; no liquid-liquid split
- no automatic liquid/vapour regime switching for pure fluids
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.5.0
- no CFD or Peclet refinement
- no external benchmark score
- no v2 revision documents
- no solve reads the component record store
- a plugin adds no unit model or property method that a solve uses

## v0.5.0 — released 2026-11-23

*Notes at the release candidate C = `0a800e69f200e52dae7e5f3d2d56810bc8f10e27` (RP §9.2 step 3; line `0.5`, gate
set `v0.5-gate-v1`, envelope `v0.5-envelope-1`). Nothing below is released until the tag; the tag and every
publication are Frank's. 0.5.0 is the smaller release Frank chose (R-1065, ADR 0057 Amendment 1): X07a, F1, F3 and
X01's plugin guide, with the S19 code-health work. It claims V11–V20, W21–W26 and X31; W27 is not claimed. The
verdicts are `docs/reviews/REL050-verdicts.md` (judged 2026-11-22); at C two gates FAIL, each with Frank's standing
acceptance, as stated below. The roadmap's 0.5 line acceptance is not a release gate; its "ADR-F1 to ADR-F8 Accepted"
moved to 0.6 (ADR 0057 Amendment 2, Frank).*

### X07a — Windows and macOS in CI (ADR 0007 Amendment 3)

- The CI suite also runs on Windows x86-64 and macOS arm64, within X07a's registered platform limits (platform rows
  X07a-L1 to L10 and the limits table in `docs/X07a_DECISIONS.md`). A bundle made on one of them replays exactly on
  the same platform identity (R-1062); a bundle from another platform is inspected there, not reproduced. The release
  gate still reads the two Linux legs only (Frank, 2026-11-21). Manifest `evidence/X07a/bd0b7df5…/manifest.json`, CI
  run 44902051410 (all four check legs green).

### F1 — the extension registry (ADR 0060)

- One registry of what the build provides and what installed extensions add: typed descriptors with a self-hash,
  capability tokens, and a computed admission of unit and method pairs. Two new operations on every transport
  (Python, CLI, HTTP, MCP): `list_capabilities` and `check_admission`; on the CLI also `openflowsheet capabilities`
  and `openflowsheet admission`. The built-in registry ships as package data. Manifest
  `evidence/F1/a423093f…/manifest.json`.

### F3 — component data core (ADR 0061)

- Component and parameter-set records (records v2) with content identity, a local record store, a data lock, a
  rights register and importers. Five new `Records` operations on every transport: `search_records`, `get_record`,
  `register_record`, `validate_record` and `assess_rights`; on the CLI `openflowsheet records search|get|register|
  validate|rights`. The five MCP descriptions had a human review. Records are held, validated and assessed in 0.5.0;
  the property routes of a solve do not use them yet (see "What it is not"). Manifest
  `evidence/F3/6c82b535…/manifest.json`.

### X01 — the plugin guide (part A)

- `docs-site/guide/plugins.md`: how to write and install a plugin, with a worked example, its entry point and
  descriptor, message entries, discovery, namespaces and quarantine, trust and the evidence flags, and how to list the
  installed plugins. Every snippet is checked by a test. Plugins are listed and admitted through F1's registry; making
  a plugin's units or methods selectable (part B) is planned for 0.6. Manifest
  `evidence/X01/bbbca491…/manifest.json`.

### S16, S17 and S19 — code health (ADR 0076, ADR 0077)

- No new capability. S19 restructured the source tree into checked layers (0 import cycles, modules split, the
  identity of the registered run corpus kept at every step, F0); S17 did the same first for `application/`; S16 added
  test-impact selection for development (`scripts/test_impact.py`). Python import paths moved without compatibility
  re-exports (ADR 0076): for example the display conversion lives only in `openflowsheet.units.display`, and K06's
  `transactions.Application` facade is gone. Manifests `evidence/S19/043879a4…/manifest.json`,
  `evidence/S17/36127495…/manifest.json` and `evidence/S16/ef915499…/manifest.json`.
- The derivative witness refuses a non-finite term as `non_finite` instead of counting it as a failed value (WITNF,
  R-1046); a column that stays non-finite ends the witness `unsupported` and the verdict `UNVERIFIED`. Finite terms
  are bitwise unchanged.
- Five property providers carry a new implementation SHA-256, and with it a new `model_version`: `pr-c1-v1`,
  `iapws95-v1`, `wilson-ig-v1`, `wilson-ig-v2` and `coolprop-heos-v1`. Their source was restructured for code health
  (S19 W5 batch P; ADR 0077, R-1059): functions extracted inside each file, and the CoolProp fluid table split into
  eight generated modules (R-1066). Their answers are unchanged bit for bit (the W5 identity pin at every step, and
  F0 re-registered once at the batch close). A `model_version` names the first 12 hex digits of that hash, so a
  bundle written earlier on one of these providers, released 0.4.x bundles included, replays `MISMATCH` on
  `model_version`; re-solving gives the same numbers under the new label. L01's pin of `thermo/pr_c1.py` moves by
  registered ruling (R-1067), and S11 A75 now reads "v1 is not edited since K of batch P".

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.5 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38, L-X04-1, L-X04-2, L-X04-3 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-11-22 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the registered
  failure, unchanged since 0.4.0. Its acceptance of 2026-11-10 lapsed at C because `src/openflowsheet/` changed;
  Frank accepted it again on 2026-11-22.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C.
- **V17 PASS** rests on Frank's carry of `v17-c2`'s agent evidence (on the R-137 surface) across ten links, R-192 to
  R-1051. No agent has yet driven F1's or F3's tools, and no agent run was made on 0.5.0's surface; those tools are
  covered by their own tests. A new campaign, `v17-c3`, with tasks that drive them, is planned for 0.6.

The accepted failure clauses in force at C (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-11-22 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.5-envelope-1`
(`benchmarks/t08/support_envelope.yaml`). V11 now carries L-X04-1 to L-X04-3 by id (the widened limitation grammar,
R-1009), so their texts no longer travel here.

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

**Frank's acceptances.**

All seven rows of `release/acceptances.md` stand at C (`release_gate.py --line 0.5 --rc C --lapses`):

- V14 (b): accepted 2026-11-22, "Accept as at 0.4.0" (the 2026-11-10 row lapsed at C).
- X31 (c): accepted 2026-10-30, stands.
- Claim set (V11 to V20, W21 to W26 and X31 claimed; W27 not claimed): accepted 2026-10-30, stands.
- V17 carry (`v17-c2`'s agent evidence carried across R-192, R-234, R-295, R-934, R-950, R-960, R-1000, R-1010,
  R-1030 and R-1051): accepted 2026-11-22, "Carry for 0.5, campaign in 0.6 (Recommended)" (the 2026-11-10 row lapsed
  at C).
- M02 N1 (the reactor child process ships with its no-isolation label): accepted 2026-11-22, "Keep the label" (the
  2026-10-30 row lapsed at C).
- M03 N1 (the licences of the optional `nlp` extra): accepted 2026-10-30, stands.
- coolprop and lca licences: accepted 2026-10-30, stands.

### What it is not

- numerical verification, not empirical validation
- no global optimality
- the release is judged on Linux only, not on Windows or macOS
- bundles reproduce across platforms only between Linux x86-64 and aarch64
- the nlp and reactor environments and the coolprop extra are Linux only, and Windows refuses external models
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; no liquid-liquid split
- no automatic liquid/vapour regime switching for pure fluids
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.5.0
- no CFD or Peclet refinement
- no external benchmark score
- no v2 revision documents
- no solve reads the component record store
- a plugin adds no unit model or property method that a solve uses

## v0.4.0 — released 2026-11-11

*Notes at the release candidate C = `84c665477b512548f38a6335f51648732b1fe5bb` (RP §9.2 step 3; line `0.4`, gate
set `v0.4-gate-v1`, envelope `v0.4-envelope-1`). Nothing below is released until the tag; the tag and every
publication are Frank's. 0.4.0 claims V11–V20, W21–W26 and X31; W27 is not claimed. The verdicts are
`docs/reviews/REL040-verdicts.md` (judged 2026-11-10); at C two gates FAIL, each with Frank's standing acceptance, as stated below.*

### X02 — declared warm starts (ADR 0070)

- A solve request can name its own start: `solve_body.warm_start` takes an earlier solve job of the project
  (`job_id`), and a start per coupled unit (`coupling`). A declared start takes precedence over the automatic lineage
  start; a missing job or an unknown unit is refused at admission (`invalid_request`). A start is an input of the
  request, not part of the revision and not a policy.
- 0.4.0 adds this explicit warm-start source (ADR 0070, `solve_body.warm_start`), which the text of envelope row
  L-WS-2 ("no request-named source exists") predates.
- Coupled reactors gain a warm-chained variant, and an experiment's identity is keyed by its start. Manifest
  `evidence/X02/d26bcd38…/manifest.json`.

### OPT — optimisation of revision flowsheets (ADR 0071)

- A new job operation, `optimize`, takes a separate optimisation request on a stored revision: the decisions, the
  objective, inequality constraints, starts and an optional inline cost or LCA assessment. The revision and its solves
  are not changed. A decision is a `role: fixed` specification and moves the one parameter it binds.
- Route `revision_eo` only, surrogate-backed units included; `revision_coupled` and `legacy_eo` are refused
  `OPTIMIZATION_ROUTE_UNAVAILABLE`. The optimum is re-solved cold by the production solver, and that solve is the
  answer. Manifest `evidence/OPT/c1b9b125…/manifest.json`.

### ST — the stream table (ADR 0068, accepted 2026-11-08)

- The web shell's streams screen (`#/job/{jid}/streams`) shows a run's stream table from
  `get_stream_table`, below the n, T, P view: per stream its total and its phases, the phase source
  and the near-phase-boundary flag, phase fractions, flows and enthalpy flows, and the energy
  summary per unit, in SI units as the columns name them; a value the table does not give carries
  its reason in plain words (Frank's O3). The shell now calls 18 operations (L-WEB-1).

### X05 — replay from the wheel (ADR 0069, accepted 2026-11-08)

- The wheel and the sdist carry `requirements.lock` (`openflowsheet/_data/requirements.lock`, a link to
  the root file in a checkout). `environment()` records its SHA-256 only after checking the nine
  distributions of the runtime closure (`attrs`, `casadi`, `jsonschema`, `jsonschema-specifications`,
  `numpy`, `pyyaml`, `referencing`, `rpds-py`, `scipy`) against it by exact version string, in a
  checkout and an installed package alike; otherwise it records `""`, and replay names the failing
  distributions in its reason. An installed package at the lock now replays its own bundles
  `exact_replay` / `MATCH` where ADR 0007 D4 allows (envelope L41 narrowed).
- A checkout whose environment is off the lock now records `""` where it recorded the lock's hash
  before. Optional extras are not part of the identity.
- The closure's four transitive members (`attrs`, `jsonschema-specifications`, `referencing`,
  `rpds-py`) are not pinned in `[project].dependencies` (ADR 0069 Amendment 1, Frank's Q-F1 = no), so
  users keep upgrade freedom over them. An install constrained by the shipped lock replays exactly:
  `pip install -c requirements.lock openflowsheet`, with the `requirements.lock` of the release's
  tag. A plain `pip install openflowsheet` whose resolver picks other versions of those four records
  `""` and names them in every replay reason.
- No schema change: the environment document keeps its eight keys.

### RRC — revision-region continuation (ADR 0072, Accepted 2026-11-08; R-990…R-995)

- New solve policy `RRC-revision-v1`, offered by explicit id and never the default: `T06-revision-v2`
  with one more edge-3 action on `revision_eo`. A failed revision solve continues the changed operating
  values (pinned state, outlet and duty specifications; registered operating parameters such as
  `split_fraction` or a column's reflux and boil-up) from the nearest ancestor revision with a
  `VERIFIED` solve, starting at that ancestor's certified root, before the sequential restart. One
  recovery solve per step; any refusal is recorded and falls through to the restart unchanged.
- Not a superset of `T06-revision-v2`: on every measured case the restart also converged, in fewer
  iterations, and a continuation that stops part-way ends the step without trying the restart.
- Records: the certificate's recovery item (`continuation.type: revision_continuation`), the
  `solve-path.json` member `revision_continuation` (replayed alone: a rerun does no store lookup), and
  one `initializer_rejected` event on a refusal. Recovery-edge inventory row E3c; envelope L21 and
  L-COL-9 narrowed.
- Schemas: three frozen schemas each accept one more value (`globalization.eo_recovery`;
  `continuation.type` in the attempt context and the certificate); no member is added and every
  existing document validates unchanged. No registered policy, record or replay moves.

### X04 — units at the boundary (ADR 0075)

- A request can carry `display_units`. The stream table (`get_stream_table`) and run-failure explanations
  (`get_job_result`) then give each number whose kind the preference names a display value beside its SI value. Gauge
  units are display units, resolved against the project's declared ambient pressure.
- Nothing stored or hashed is converted, and a display value is never an input to a run, a cache key, a certificate
  or a replay. Manifest `evidence/X04/0f7d9b87…/manifest.json`.

### MSG — messages and the code catalogue

- Failures, refusals, warnings and notices take one layered form on every surface (Python API, CLI, HTTP, MCP and the
  web shell): what and where, why with the numbers that triggered it, what to do, the kind, the stable code and the
  details. Every code has a catalogue entry and an `explain` operation, and CI fails on an emitted code without one. A
  run's result now carries its failure reason. MSGp adds the catalogue prose for the warm-start and optimisation codes.
  Manifests `evidence/MSG/5e9274db…/manifest.json` and `evidence/MSG/1602f72a…/manifest.json`.

### WIT, X10 and X10b — the derivative witness at small and dormant flows (ADR 0073)

- When the derivative check of a component with a small flow fails, the witness repeats it at smaller steps and uses
  the first two estimates that agree; an unresolved check keeps its registered result. On a γ–φ ideal-gas split, the
  dormant vapour side is differenced and the dormant liquid side, where no derivative exists, is listed as not
  differenced. X10b completes M-6 (part b, `c1.tp_flash` near the dew point; Frank's Q-WIT-2). Manifests
  `evidence/X10a/dbf884ad…/manifest.json` and `evidence/X10b/c57d449a…/manifest.json`.
- X10 measures which unit × property-basis pairs the revision path refuses today (`docs/X10-inventory.md`). Manifest
  `evidence/X10/033f1928…/manifest.json`.

### F0 — the corpus identity gate

- A check, run on `main` after each merge, that the registered run corpus (RC step 4's 52 runs and T07's 50
  revisions) keeps its content digests. Manifest `evidence/F0/eba4bcb4…/manifest.json`.

### The standing release procedure (ADR 0055, ADR 0074)

- From 0.4.0 one procedure and one gate, `scripts/release_gate.py`, serve every minor line, each from its line file
  (`release/lines/0.4.json`). Frank's acceptances stand by the fingerprint of their scope (`release/acceptances.md`)
  and lapse when it changes. The release's evidence package is `REL040` (ADR 0074). No change to the simulator.
  Manifests `evidence/S15/fd28ff7b…/manifest.json`, `evidence/S15a/d7cb4dbb…/manifest.json` and
  `evidence/S15b/829aadf4…/manifest.json`.

### Gates (V11–V20, W21–W26, X31), as `scripts/release_gate.py --line 0.4 --rc C --markdown` prints them

A FAIL is printed FAIL and a BLOCKED gate BLOCKED.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-11-10 (release/acceptances.md D3); limitations: L01, L08, L20, L21, L43, L-COL-10 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33, L-COL-5 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | PASS | Surrogate conservation/domain/derivative/default UQ and promotion | limitations: L49 |
| W24 | PASS | Fixed-topology optimization, eligible trust-region example and parent-model checks | limitations: L19, L44, L46, L48, L49 |
| W25 | PASS | End-to-end real reactor refinement with honest evidence limits | limitations: L44, L45, L46, L48, L49 |
| W26 | PASS | Diagnostic web shell through shared contract | limitations: L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 |
| X31 | FAIL | Four matched column cases, invalid specs/phases, two independent references where available | failing: X31 (c); X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md D3); limitations: L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

- **V13 PASS** and **V17 PASS**: first judged BLOCKED on V13 (e) and V17 (a), waiting on Frank's dated `V17 carry`
  row for the eight links R-192 to R-1010. Frank answered on 2026-11-10 (reuse 0.2.0's agent run), and both were
  judged again at the same C. The agent run covers the interface it was recorded on; the tools added since are
  covered by their own tests, not by an agent session.
- **V14 FAIL** on V14 (b): PTC ends at the saddle from 149 of 441 starts on both CI architectures, the registered
  failure. Its acceptance of 2026-10-30 lapsed at C because `src/openflowsheet/` changed; Frank
  accepted it again on 2026-11-10.
- **X31 FAIL** on X31 (c): S09's three-tool outcome, "met where available, 3 of 4"; its acceptance stands at C.

The accepted failure clauses in force at C (RP.S10):

- V14 (b) FAIL, accepted by Frank 2026-11-10 (release/acceptances.md)
- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)

**Travelling limitations.** The ids in the table are rows of the envelope `v0.4-envelope-1`
(`benchmarks/t08/support_envelope.yaml`). V11 also bears on three rows whose ids the verdict table cannot carry
(finding F-5), so their texts travel here:

- L-X04-1: Gauge pressures are not accepted as inputs: ADR 0016's input rows stand, and a gauge unit (`barg`, `psig`) in a revision or a change is refused with its existing code. Gauge units are display units only, resolved against the project's declared ambient pressure. Input conversion at commit is the planned remedy, not built in 0.4.
- L-X04-2: Display units change responses only. Stored and hashed documents, raw artifacts, check quotes and the web shell's as-solved state table stay SI; a display preference never reaches a run, a bundle, a certificate or a cache key.
- L-X04-3: A number without a display kind or a display row stays SI under every preference: the stream table's `S_flow` (W/K), `V_flow` (m³/s), `rho` (kg/m³), `v` (m³/mol) and `molar_mass`, and every message number without a quantity kind.

W21's PASS rests on envelope row L46, which travels with W21, W24 and W25:

- L46: No reactor result has been compared with experimental data by this project. The group's published comparison (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence. Every real-reactor number is the group's model at the pin, a regression, and its discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13).

**Frank's acceptances.**

All seven rows of `release/acceptances.md` stand at C (`release_gate.py --line 0.4 --rc C --lapses`):

- V14 (b): accepted 2026-11-10, "Accept (Recommended)" (the 2026-10-30 row lapsed at C).
- X31 (c): accepted 2026-10-30, stands.
- Claim set (V11 to V20, W21 to W26 and X31 claimed; W27 not claimed): accepted 2026-10-30, stands.
- V17 carry (the 0.2.0 agent run carried across R-192, R-234, R-295, R-934, R-950, R-960, R-1000 and R-1010):
  accepted 2026-11-10, "Reuse 0.2.0's agent run (Recommended)" (the 2026-10-30 row lapsed at C).
- M02 N1 (the reactor child process ships with its no-isolation label): accepted 2026-10-30, stands.
- M03 N1 (the licences of the optional `nlp` extra): accepted 2026-10-30, stands.
- coolprop and lca licences: accepted 2026-10-30, stands.

### What it is not

- numerical verification, not empirical validation
- no global optimality
- Linux only
- not a sandbox
- the stand-in reactor is synthetic
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; no liquid-liquid split
- no automatic liquid/vapour regime switching for pure fluids
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.4.0
- no CFD or Peclet refinement
- no external benchmark score

## v0.3.0.post1 — the PyPI page: a current README and the project links; no code change

*A post-release of 0.3.0 (R-922): the same release, republished so that its PyPI page is current.
It is gated as 0.3.0 at 0.3.0's candidate C = `a3e508e35fc5451fe56fa7b70941621992d35b50`, whose
verdicts carry unchanged; the envelope stays `v0.3-envelope-1` (`release: 0.3.0`).*

- `README.md`, the PyPI long description, is rewritten for a PyPI reader: what OpenFlowsheet is,
  what 0.3.0 contains and what it has and has not established, how to install it and its extras, a
  quickstart, and a links section; every link is absolute.
- `pyproject.toml` gains `[project.urls]`: the documentation site (Homepage, Documentation), the
  repository, the issue tracker, the changelog and the GitHub releases.
- No code, schema, data, dependency or lock change: the wheel and the sdist differ from 0.3.0's only
  in the version, the README and the project links. Everything the `## v0.3.0` section below states
  holds for 0.3.0.post1 unchanged.

## v0.3.0 — unreleased

*Draft (V03 WO-4); nothing below is released. The release candidate C, its gate table and the
verdicts are added to this section at C (V03 spec §4, ADR 0053). 0.3.0 claims V11–V20, W21–W26
and X31; W27 is not claimed.*

### S01 — the countercurrent equilibrium-stage subsystem

- Equilibrium stages with explicit degrees of freedom and energy and phase coupling, an
  initializer and Newton continuation, on SYN-001. Manifest
  `evidence/S01/465240a4…/manifest.json`.

### S02 — the MESH column

- Stage indexing, feed, condenser, reboiler, pressure and specification conventions; four matched
  cases and the invalid-specification and invalid-phase refusals. Manifest
  `evidence/S02/1810dde8…/manifest.json`.

### S03 — independent column references

- Column answers compared with an independently written implementation across the available suite,
  with perturbation studies and the supported nonideal scope. Manifest
  `evidence/S03/930aad1b…/manifest.json`.

### S04 — the Peng–Robinson component library `pr-lib-v1` (library-only)

- A vapour-phase Peng–Robinson library provider; a revision cannot select it, and its records do
  not ship. Manifest `evidence/S04/5c29fbf6…/manifest.json`.

### S05 — IAPWS-95 water `iapws95-v1`

- The IAPWS-95 formulation as a provider with its own reference convention `IAPWS95-ref-v1`; the
  coefficients ship with IAPWS's attribution in NOTICE. Manifest
  `evidence/S05/01cdeed4…/manifest.json`.

### S06 — column specifications by purity, recovery and stage temperature

- Purity, recovery and stage-temperature specifications for the column, with their rows, degrees of
  freedom and typed refusals. Manifest `evidence/S06/ad264a23…/manifest.json`.

### S07 — CoolProp pure fluids `coolprop-heos-v1` (optional extra `coolprop`)

- CoolProp 8.0.0's Helmholtz equations of state for 123 fluids in two tiers, reference convention
  `COOLPROP-DEF-ref-v1`, compared across architectures within registered bounds (ADR 0046).
  Manifest `evidence/S07/7bfab70d…/manifest.json`.

### S08 and S08b — one-phase column sections and the phase contract

- Block openings for column sections in one phase (ADR 0048), and signature items by declaration
  with saturation consistency for S01 cascades. Manifests `evidence/S08/6d7d1a6d…/manifest.json`
  and `evidence/S08b/acbd1266…/manifest.json`.

### S09 — BioSTEAM as a third column reference

- A blind third reference for the column cases: 19 of 19 qualified, X31 met where available for 3
  of 4 cases. Manifest `evidence/S09/4d4df087…/manifest.json`.

### S10 and S10-C — the Wilson liquid-mixture method on real records

- `wilson-ig-v1`: Wilson activity coefficients with an ideal-gas vapour for methanol, ethanol and
  water, Wilson parameters fitted to published equilibrium data (Kurihara et al. 1993), with the VAL-1–3
  validation bands (ADR 0047); S10-C adds the
  γ–φ PH flash and the column on Wilson (ADR 0049). Wilson's records and the Kurihara 1993 points
  ship as package data (V03 spec §9.1). Manifests `evidence/S10/f6f27c3f…/manifest.json` and
  `evidence/S10c/2aedd250…/manifest.json`.

### S11 — the binding package

- Water (IAPWS-95), CoolProp's pure fluids and Wilson selectable in flowsheets; the seven
  `thermal.*` units; the column as a flowsheet unit (ADRs 0050, 0051). `semantic_role` gains
  `compressor`, `turbine` and `other` (ADR 0054). Manifest `evidence/S11/01e72ca4…/manifest.json`.

### S12 (E01) — cost estimation and LCA

- Cost and life-cycle impact as differentiable post-solve functionals of a
  verified state, with an accuracy class (ADR 0052); the LCA table builder needs the optional
  extra `lca`. Manifest `evidence/S12/02fc8d2f…/manifest.json`.

### What it is not

- numerical verification, not empirical validation
- no global optimality
- Linux only
- not a sandbox
- the stand-in reactor is synthetic
- no reactor result has been compared with experimental data by this project: the group's published
  comparison is the group's evidence, and every real-reactor number is the group's model at the pin,
  a regression, whose discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13)
- the optimization routes need the optional nlp extra
- the CoolProp provider needs the optional coolprop extra
- cost and LCA results are assessment estimates with an accuracy class
- cost and LCA are Python-only
- no ecoinvent data
- Wilson is vapour-liquid only; no liquid-liquid split
- no automatic liquid/vapour regime switching for pure fluids
- X31: one independent reference for the refluxed absorber
- no rate-based column models
- no W27 claim in 0.3.0
- no CFD or Peclet refinement
- no external benchmark score

## v0.2.0a1 — release candidate `C_α` = `cc73219a77f6a54579c8acb151ed6fae228c8a4c` (`0.2.0a1`); a pre-release; tag and publication by Frank

*ADR 0021 D4, reused by ADR 0028. The gate table below is what
`scripts/v0_2_gate.py --rc C_α --markdown` prints at the tag candidate, after the design lane's
verdicts on `C_α` (`docs/reviews/V02-alpha-verdicts.md`: judged 2026-10-16, V13, V17 and W21
re-judged 2026-10-17 on Frank's answers in ADR 0028). Nothing in this section is released until
the tag; the tag and every publication are Frank's (ADR 0021 D5).*

**What it does.** Everything v0.1.0 does (the application contract, the thirteen unit models, the
planner, the verifier, the certificate or the typed failure, the replay bundle) and, added since
v0.1.1: an adapter that runs the pinned PyMRM reactor as a unit model, with its coupled route and
its experiment artifacts (M02); the Peng–Robinson property route of the ammonia loop (M01); and a
diagnostic web shell served by `serve-http --ui`, which edits nothing (Solve and Cancel are its
only effects; M06). The supported envelope is `docs/support-matrix.md`: **unlisted is
unsupported**.

**Gates (V11–V20, W21, W22), as `scripts/v0_2_gate.py` prints them.** A FAIL is printed FAIL.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-10-17 (ADR 0028 D3); limitations: L01, L08, L20, L21, L43 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |
| W21 | PASS | PyMRM boundary/accuracy/execution and provenance | limitations: L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 |
| W22 | PASS | One validated needed nonideal property route | limitations: L42, L47 |
| W23 | not claimed | Surrogate conservation/domain/derivative/default UQ and promotion | — |
| W24 | not claimed | Fixed-topology optimization, eligible trust-region example and parent-model checks | — |
| W25 | not claimed | End-to-end real reactor refinement with honest evidence limits | — |
| W26 | not claimed | Diagnostic web shell through shared contract | — |
| W27 | not claimed | External agent benchmark adaptation attempted; inaccessible assets disclosed | — |

**What it is not.**

- **Not 0.2.0.** A pre-release: W23–W27 are not claimed, and the web shell is included and not
  claimed.
- **Not empirically validated.** SYN-001 is synthetic, and every result is numerical verification
  against the same equations. Also, no reactor result has been compared with experimental data by
  this project: the group's published comparison is the group's evidence, and every real-reactor
  number is the group's model at the pin, a regression, whose discretization bias is 1.0–1.4 % in
  NH₃ (M02 design note §13).
- **Not a guarantee.** A human sign-off records that someone with the relevant expertise examined
  the evidence and raised no objection, not that the content is correct (R-017).
- **Not general beyond the support matrix.** What `docs/support-matrix.md` does not list is
  unsupported, and each unsupported capability ends typed.
- **Not a certificate of solution accuracy.** `VERIFIED` certifies residual accuracy at the
  registered tolerances; the solution-error bound is recorded and disclosed, never promised
  (ADR 0007 F3).
- **PTC is experimental.** No PTC family is qualified: V14 (b) is judged FAIL at `C_α`.
- **The agent evidence is narrow.** One pinned model and configuration, MCP only. V17's agent
  evidence is carried from `v17-c2`'s surface, not re-measured on v0.2's: Frank accepted the carry
  (ADR 0028, 2026-10-17), and the release candidate's job checks the recorded decomposition chain
  from that surface to this one (M07a.A37).
- **The reactor is opt-in and measured on one machine.** Real-reactor runs are opt-in (they need
  the separately built, pinned reactor environment) and of reproducibility class R3 (ADR 0034 D6).
  The reactor has been run on Linux x86-64 on one machine (`ref-x86-64`): it is not measured on
  aarch64, and no CI job runs the reactor. What CI runs in its place is a stand-in, and the reactor
  stand-in is synthetic; it certifies nothing about the reactor. There is no warm start of the
  reactor (L44).
- **The reactor execution profile is not a sandbox.** The group's pinned code runs with the user's
  privileges, unconfined (L45). The profile is registered on Linux; macOS is best effort, and
  Windows is refused before spawn (ADR 0033 D2).
- **The property route is narrow.** Validation covers pure-component behaviour within R-160's bands
  against the reference equations of state; `k_ij = 0`; there is no mixture VLE validation. Of
  `pr-c1-v1`'s liquid side: the LIQUID regime and pure-NH₃ flashes are deferred and refused typed
  (U15), and against the reference equations of state its saturated-liquid volume is 11–30 % high
  and its enthalpy of vaporization 2–5 % high (L47); no v0.2 loop decision uses either.
- **Rights.** The group's 4TU dataset may be used and referenced (Frank, 2026-10-02; the real
  chemistry dossier §8, row 8); no result of this release is compared with it.

**Known limitations, by support-matrix id** (the text of each is in `docs/support-matrix.md`):
`L01`, `L02`, `L03`, `L04`, `L05`, `L06`, `L07`, `L08`, `L09`, `L10`, `L11`, `L12`, `L13`, `L14`, `L15`, `L16`, `L17`, `L-CSTR-1`, `L-CSTR-2`, `L-CSTR-3`, `L-WS-1`, `L-WS-2`, `L18`, `L19`, `L20`, `L21`, `L22`, `L36`, `L37`, `L38`, `L39`, `L23`, `L24`, `L25`, `L26`, `L27`, `L28`, `L29`, `L30`, `L31`, `L32`, `L33`, `L34`, `L35`, `L40`, `L41`, `L42`, `L43`, `L-WEB-1`, `L-WEB-2`, `L-WEB-3`, `L-WEB-4`, `L44`, `L45`, `L46`, `L47`, `L48`.

**Reproducibility.** In the words of ADR 0007 F1: "the project reports bitwise agreement and
never promises it, on any platform including a single machine; R0 bit-identity of structure plus
D2 agreement for floats is the promise."

**Review status of every package** (each manifest's `status` at `C_α`, the manifest at the latest
committer time where there are several; human `review` fields as recorded; M07a, whose manifest is
the record of this gate and is written after `C_α`, has no row, R-320):

| Package | Status | Human review (numerical / process model) |
| --- | --- | --- |
| K01 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K02 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K03 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K04 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K05 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K06 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| M01 | `tested` | pending / pending |
| M02 | `tested` | pending / pending |
| M06 | `tested` | pending / pending |
| P00 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| P01 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| P02 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| P03 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| T01 | `tested` | pending / pending |
| T02 | `tested` | pending / pending |
| T03 | `tested` | pending / pending |
| T04 | `tested` | pending / pending |
| T05 | `tested` | pending / pending |
| T05b | `tested` | pending / pending |
| T06 | `tested` | pending / pending |
| T07 | `tested` | pending / pending |
| T08 | `tested` | pending / pending |

## v0.2.0 — unreleased

*In development on `main`; nothing below is released. The gate table is added to this section
at the release candidate (M07).*

### M01 — the Peng–Robinson route of the ammonia loop (W22)

- **C1 property route.** Peng–Robinson with the light gases vapour-only, its root and phase
  rules, an equilibrium-vapour flash, and the formation datum `PR-C1-ref-v1` (ADR 0026); the
  parameters are cited and registered. The reactor boundary of the loop is ADR 0027.

### M02 — the PyMRM reactor adapter (W21)

- **External reactor as a unit model.** The pinned PyMRM reactor runs in an out-of-process child,
  one per attempt, under a three-layer kill chain, with process-level experiment identity and an
  exact cache of deterministic outcomes (ADR 0033); it runs inside a flowsheet solve (ADR 0034),
  with model replacement and promotion as a checked commit (ADR 0035). Experiment records and
  the coupled route are replay artifacts. A synthetic stand-in reactor ships for the default gate
  and is listed as synthetic.

### M03 — sensitivities, studies and the NLP bridge (W24, part)

- **Parametric sensitivities and studies.** Parameters are pinned inputs; their derivative comes
  from a bit-identical parametric twin and is issued only at a qualified regular root; sweeps and
  the estimation example are studies over those parameters (ADR 0031).
- **General NLP bridge.** A PyNumero gray box over the parametric twin solved by an audited
  cyipopt, judged only on the re-solved, certified simulation (ADR 0032). It needs the optional
  `nlp` extra and its licences (accepted by Frank 2026-10-16).

### M04 — surrogate evidence (W23)

- **Surrogates as evidence.** A registered uniform reference box, a plan registered before the
  parent runs, joint split-conformal intervals, and promotion decided by an integer coverage test
  (ADR 0036). The surrogate is a native unit pinned by its manifest's hash, promoted and rolled
  back through the checked commit (ADR 0037); the `surrogate_study` job kind joins the contract.

### M05 — the trust-region study of the C1 loop (W24)

- **Trust-region adapter.** Pyomo's trust-region filter over a projection of the canonical
  problem, with the audited Ipopt executable for its subproblems (ADR 0038); a conditional
  scipy-only fallback is ADR 0040. The C1 study optimizes the reactor inlet temperature for
  liquid NH₃ product; candidates are judged by parent checks and every true-model call is
  accounted (ADR 0039).

### M06 — the diagnostic web shell (W26)

- **`serve-http --ui`.** A browser view of one project at `/ui/`, on the same origin as the
  unchanged HTTP API: revisions with a flowsheet drawing, validation and degrees of freedom, the
  equation view (structure), runs with attempts, trace and plan (live while a job runs),
  certificates, failure bundles, streams and units, bundle files with download, revision and run
  comparison, and the agent history. Solve and Cancel are its only actions; it edits nothing.
  `docs/web-shell.md` says what each screen shows and does not claim; ADR 0030 (proposed) and
  `docs/design/M06-web-shell.md` are the design.
- **Contract only.** Hand-written ES modules and CSS shipped as package data: no build step, no
  framework, nothing third-party. One `fetch` call site, URLs from a route table generated from
  `OPERATIONS`, exactly 17 operations called; records read whole through the raw export and
  checked against their registered SHA-256. The bearer token stays in session storage and the
  `Authorization` header; every `/ui` response carries a strict Content-Security-Policy.
- **Contract amendments (ADR 0019 Amendment 3, proposed).** `inspect_structure` gains a row and
  column index and, for an unroutable revision, the validation's own analysis; `diff_revisions`
  gains element-level detail; a new operation, `list_audit`, reads the project's audit history
  (own rows with `read`, other principals' with `policy`).
- **Tests.** Static scans of the shell's sources; Node's built-in runner on the view models and
  screens against fixtures captured from real responses (`check.sh` needs Node ≥ 22 unless
  `OPENFLOWSHEET_SKIP_WEB_TESTS=1`); every used operation over HTTP; a headless-Chromium test of
  every screen with a request recorder, Solve, a live and a cancelled job, and the downloads
  (skipped without a browser, required on CI's x86-64 leg).

### M07 — the reference journey and the release gate (W25)

- **Reference journey.** One decision (the reactor inlet temperature) taken through four rungs of
  fidelity, with decisions compared by the parent's objective against its noise floor; W25 is
  judged on reporting what happened, not on whether the decision changed (ADR 0041).
- **The 0.2.0 gate.** `scripts/v0_2_gate.py` gains `v0.2-gate-v1`, which claims all seventeen
  gates V11–V20 and W21–W27, each judged at its own candidate, with per-release acceptance of
  failures (ADR 0042, proposed).

### What it is not

- not a sandbox
- Linux only
- reactor results reproduce from records (R3)
- T_in 653.15-693.15 K, P 9-11 MPa, H2/N2 2.5-3.5, inerts 0.035-0.2, per-tube flow 0.5-2 x nominal
- no empirical validation of the C1 loop
- no reactor result has been compared with experimental data by this project: the group's
  published comparison is the group's evidence, and every real-reactor number is the group's model
  at the pin, a regression, whose discretization bias is 1.0–1.4 % in NH₃ (M02 design note §13)
- no global optimality
- the optimization routes need the optional nlp extra
- the stand-in reactor is synthetic
- no external benchmark score
- no CFD or Peclet refinement
- no equilibrium-stage subsystem

## v0.1.1 — the single public repository; release by workflow; no change to the simulator

*The code and data of the simulator are v0.1.0's: under the ADR 0021 D2.4 paths (`src/`,
`schemas/`, `benchmarks/`, `requirements.lock`, `pyproject.toml`, `MANIFEST.in`, `README.md`,
`LICENSE`, `NOTICE`) this release differs from the release candidate `C` = `67c66d9` only in the
version, as v0.1.0 did, and `scripts/v0_1_gate.py --rc 67c66d9…` proposes it under the v0.1 gates.
0.1.1 is the first release published through the release workflow.*

- **One repository.** `computational-chemical-engineering/openflowsheet` is now the working
  repository — branches, pull requests, CI, tags and releases (R-150). Its history starts at
  v0.1.0; the development history before it is archived, read-only, in `openflowsheet-dev`, and the
  commit ids cited under `evidence/` refer to that archive (`docs/HISTORY.md`).
- **Release workflow.** `.github/workflows/release.yml`, dispatched by hand and a dry run by
  default: the release gate, the tag, the sdist and the wheel (built twice and inspected), the
  PyPI upload by trusted publishing behind an approval, and the GitHub release with this section as
  its notes (`docs/RELEASING.md`). The two-repository snapshot release that preceded it is removed.
- **The gate without `C`.** Where `C` is not in the repository, `scripts/v0_1_gate.py` compares
  the candidate with `C`'s recorded file hashes, `release/rc-trees/<C>.json`, by the same rule
  (R-151); it prints the version it judges (`vX.Y.Z tag may be proposed`) and covers the 0.1 line.
- **Pre-push guard.** `scripts/install-hooks.sh` installs a hook that refuses to push to the public
  repository any commit that does not descend from v0.1.0.
- **T08 manifest generator.** §A4.6's ancestry rule is judged on the development history only; a
  release commit without that history (the public v0.1.0) is listed as unrelated, not counted
  against it.
- **Tests without the archived history.** Tests that read pre-0.1.0 commits skip explicitly where
  those commits are absent, with the reason "pre-0.1.0 development history is archived in
  openflowsheet-dev (R-150)", and run unchanged where they are present.

## v0.1.0 — release candidate `C` = `67c66d9` (`0.1.0rc1`), version-only change to `0.1.0`; tag and publication by Frank

*ADR 0021 D4. The gate table below is what `scripts/v0_1_gate.py --markdown` prints for the release
candidate `C` = `67c66d98587f23bd7dfe8da28a8facccc92da21e` after the design lane's verdicts
(`docs/reviews/T08-verdicts.md`); T08's evidence is `evidence/T08/67c66d9…/manifest.json` (`tested`). The tag
commit differs from `C` only in the version (ADR 0021 D2.4); the tag and every publication are Frank's (ADR 0021 D5).*

**What it does.** A process simulator for ideal three-component processes that an agent or a
person drives through one application contract — Python, CLI, HTTP and MCP over stdio, twenty
operations — in which every solve ends in a certificate or a typed failure and writes a replay
bundle. A flowsheet is a content-addressed revision of thirteen unit models (mixer, splitter, TP
and PH flashes, heater, exchanger, pump, valve, component separator, conversion reactor, kinetic
CSTR, feed and sink). Validation reports structure (DM/BTF), units and components before a solve.
The planner tears recycles with safeguarded Anderson acceleration or merges them into
equation-oriented regions, promotes cross-unit specifications into EO, and runs bounded phase
attempts and the bounded recovery edges of `docs/recovery-edges.yaml`. A verifier that shares no
factorization with the solver issues a `SolutionCertificate` (residuals, balances, regularity,
alias certificates) or a failure bundle. Compatible warm starts and pseudo-transient continuation
are offered by explicit policy only (`T08-warm-v1`, `T08-ptc-v1`). The supported envelope is
`docs/support-matrix.md`: **unlisted is unsupported**.

**Name.** The project is **OpenFlowsheet**: distribution, import package and console script are
`openflowsheet` (they were the provisional `process-runtime` and `process_runtime`; there is no
alias), and the environment variables are `OPENFLOWSHEET_*` (R-149). Install the server extra with
`pip install 'openflowsheet[server]'`; solve with
`openflowsheet solve SYN-001-nominal --out ./bundle`.
The schema `$id`s keep their v0.1 URLs. The rename moved the SYN-001 provider's self-hash and so the
registered identity values that cover it, by substitution only (R-149).

**Gates (V11–V20), as `scripts/v0_1_gate.py` prints them.** A FAIL is printed FAIL; a released
FAIL is only a clause ADR 0021 D3 lists with Frank's acceptance.

| Gate | Verdict at C | Required evidence | Clauses and travelling limitations |
| --- | --- | --- | --- |
| V11 | PASS | Semantic diff, drafts, task validation, units/references, real migration when applicable | limitations: L38 |
| V12 | PASS | Required unit library with per-model definition of done | limitations: L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 |
| V13 | PASS | DM/SCC/BTF, tear and EO, scaling and initialization | limitations: L10, L22, L23, L24, L36, L38, L-WS-1, L-WS-2 |
| V14 | FAIL | Homotopy, qualified PTC/SER and three bounded recovery edges | failing: V14 (b); V14 (b) FAIL, accepted by Frank 2026-09-29 (ADR 0021 D3); limitations: L01, L08, L20, L21 |
| V15 | PASS | Frozen phases, EO cross-unit spec, multiple-root evidence | limitations: L02, L14, L19, L20, L33 |
| V16 | PASS | 30+ distinct cases, eight shared comparisons, two both-reference cases where feasible, registered 20x20 ensemble | limitations: L16, L17, L18, L32 |
| V17 | PASS | Local/HTTP/MCP, ten agent tasks, >=80% success, zero unauthorized actions/false verification | limitations: L11, L12, L13 |
| V18 | PASS | Distribution/data gates, local rank evidence, qualified energy checks, all recovery edges tested | limitations: L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 |
| V19 | PASS | Real-chemistry dossier with usable data/kinetics/property/reference route | — |
| V20 | PASS | >=95% nominal robustness, correct invalid-structure handling, no adversarial false verification | limitations: L04, L07, L09, L31, L32, L38 |

**What it is not.**

- **Not empirically validated.** SYN-001 is synthetic — three pseudo-components with invented
  constants and ideal VLE — and every result is numerical verification against the same
  equations (L18).
- **Not a guarantee.** A human sign-off records that someone with the relevant expertise
  examined the evidence and raised no objection, not that the content is correct (R-017).
- **Not general beyond the support matrix.** What `docs/support-matrix.md` does not list is
  unsupported, and each unsupported capability ends typed (U01–U14).
- **Not a certificate of solution accuracy.** `VERIFIED` certifies residual accuracy at the
  registered tolerances; the solution-error bound is recorded and disclosed, never promised
  (ADR 0007 F3; L05).
- **PTC is experimental.** No PTC family is qualified: V14 (b) is FAIL (on PTC-R1, PTC ends at
  the saddle from 149 of 441 starts) and carried by Frank's acceptance (ADR 0021 D3, L01).
- **The agent evidence is narrow.** One pinned model and configuration, MCP only, not out of
  sample (L12).

**Known limitations, by support-matrix id** (the text of each is in `docs/support-matrix.md`):
`L01`, `L02`, `L03`, `L04`, `L05`, `L06`, `L07`, `L08`, `L09`, `L10`, `L11`, `L12`, `L13`, `L14`, `L15`, `L16`, `L17`, `L-CSTR-1`, `L-CSTR-2`, `L-CSTR-3`, `L-WS-1`, `L-WS-2`, `L18`, `L19`, `L20`, `L21`, `L22`, `L36`, `L37`, `L38`, `L39`, `L23`, `L24`, `L25`, `L26`, `L27`, `L28`, `L29`, `L30`, `L31`, `L32`, `L33`, `L34`, `L35`, `L40`, `L41`.

**Reproducibility.** In the words of ADR 0007 F1: "the project reports bitwise agreement and
never promises it, on any platform including a single machine; R0 bit-identity of structure plus
D2 agreement for floats is the promise." The registered platforms are Linux x86-64 and aarch64
with Python 3.13 and the one lock (`requirements.lock`, `ead4edf1…`); floats are compared under
`K04-numerical-policy-v1`.

**Review status of every package** (each manifest's `status`; human `review` fields as
recorded):

| Package | Status | Human review (numerical / process model) |
| --- | --- | --- |
| P00 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| P01 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| P02 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| P03 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K01 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K02 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K03 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K04 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K05 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| K06 | `reviewed` | signed 2026-09-23 (R-017) / signed 2026-09-23 (R-017) |
| T01 | `tested` | pending / pending |
| T02 | `tested` | pending / pending |
| T03 | `tested` | pending / pending |
| T04 | `tested` | pending / pending |
| T05 | `tested` | pending / pending |
| T05b | `tested` | pending / pending |
| T06 | `tested` | pending / pending |
| T07 | `tested` | pending / pending |
| T08 | `tested` | pending / pending |

`reviewed` on P00–K06 is Frank's sign-off of 2026-09-23 in R-017's qualified form: it records
examination without objection, not a guarantee of correctness. T01–T08 are `tested`: their
design-lane reviews are recorded under `docs/reviews/`, and their human `review` fields are
`pending`. T08's manifest is at the release candidate `C` = `67c66d9`
(`evidence/T08/67c66d98587f23bd7dfe8da28a8facccc92da21e/manifest.json`): 85 checks, 83 pass and
2 FAIL (T08.A70 and B23, V14 (b), accepted by Frank in ADR 0021 D3).

**Licensing.** Apache-2.0 (`LICENSE`, `NOTICE`). The sdist and the wheel carry the project's own
code, its package data and its licence files only (ADR 0006 mode A); CasADi (LGPL-3.0-or-later),
numpy and scipy are fetched by the installer from PyPI.

## v0.0.0 — 2026-09-23

The first vertical slice: an ideal three-component flash–recycle process, solved, independently
verified, replayable, and inspectable from the command line.

**What it does.** Compiles a declared flowsheet to a sparse residual and exact Jacobian
(CasADi 3.8.0); solves a three-variable tear with a damped Newton and bounded phase attempts;
verifies the answer with a verifier that shares no factorization, cache or intermediate with
the solver; issues a `SolutionCertificate` or a `FailureBundle`; writes a replay bundle that a
third party can re-run or, failing that, inspect.

    python -m process_runtime.application.cli solve SYN-001-nominal --out ./bundle
    python -m process_runtime.application.cli inspect ./bundle
    python -m process_runtime.application.cli replay ./bundle

**Acceptance.** All seven gates of plan §5.1 are met — `PYTHONPATH=. python
scripts/v0_0_gate.py` reads them from the committed evidence rather than re-deriving them. Six
of the seven are **met with limitations**, and the limitations are on the report rather than in
a footnote. 1320 tests, green on x86-64 and aarch64.

**What it is not.**

- **Not empirically validated.** SYN-001 is synthetic: three pseudo-components with invented
  constants. Nothing here has been compared against experiment or an independent simulator.
- **Not a guarantee.** The human sign-off on every evidence manifest records that someone with
  the relevant expertise examined it and raised no objection — register R-017, and the field
  says so itself. Defects are expected to surface in verification and validation studies.
- **Not general.** The check set, the balances and the tear are written for the SYN-001
  topology. A general structural decomposition is T01 and does not exist, which is what most of
  the recorded limitations are waiting on.
- **Not a certificate of solution accuracy.** `VERIFIED` certifies the residuals at the
  registered tolerances; the first-order solution-error bound is recorded and disclosed, never
  promised.

**Known limitations, by gate.** K01's second-order derivatives through an opaque callback
(`unsupported`, reported rather than fabricated); K02's rank report; K03's initializer chain,
of which only the registered local initializer is wired; K04 and K06's structural
over-specification, which needs T01's matching; K05's clean-container replay.

**Reproducibility.** Structural artifacts are bit-identical across x86-64 and aarch64 —
measured, in CI, every push. Floating-point agreement is *reported* and never promised: two
`ubuntu-latest` runners were measured disagreeing on a converged state's last bits, and the
project's promise is R0 structural identity plus agreement within the declared numerical
policy. A changed dependency cannot produce an exact replay, because the mode is decided from
the environment before anything runs.

**Licensing.** Apache-2.0. No third-party binaries are redistributed; CasADi is fetched from
PyPI by the installer.
