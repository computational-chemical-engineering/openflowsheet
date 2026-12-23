# REL070: the user documentation against the code, for 0.7's subjects

LINE07-REL070-NOTES part B, 2026-12-22. Page lines are those of the base `ab7760b0f`, before the fixes. `T` true, `S` stale, `M` missing. Fix column: "done" is in
this branch's part B or C commit, "D<n>" is a decision or a change under `src/` listed below, "at the cut" is the README, which its test pins to the released version, "merge" waits for code that is not in this tree. `src` stands for `src/openflowsheet`.

**Method.** Read in full: `README.md`, `index`, `agents`, `design`, `api/index`, the guide pages `concepts`, `limitations`, `property-bases`, `interfaces`, `adsorbed-phase`, `examples/index`, `examples/README.md`.
Searched for 0.7's subjects only: the other guide pages, the tutorials, `getting-started`, the rest of `api`. The five notebooks and the quickstart were run by their tests. The 58 new codes:
47 have an `action`, which was read; 11 are stubs. **Not checked:** the text of `messages/*.md` for codes older than 0.7, and optimisation of a `std.*` run by running it (no audited `nlp` environment here; read from the code).

**Counts** (rows of the tables): 25 true, 24 stale, 16 missing.

## Findings that need a change in `src/` or a decision

- **REL070N-F1: controllers do not work for a user. Fix before 0.7.0.** A revision with `std.pid` is refused by `validate` and `solve`: `signal_kind_mismatch` on both of its signals.
  `src/revision_v2/validate.py:446-450` compares the port's kind with the connection's, and `std.pid`'s ports say `from_port` (`src/registry/builtin/std.json:2434`, `src/std/pid.py:44`). The compiler's own
  check admits the same document (`units_v2.binding.admit` returns no refusal), and the solve called directly gives `VERIFIED`. The F6 tests call `run_v2_compiled` directly, so none sees it. Measured on `_pid_loop()` of
  `tests/w3/test_w3_signals.py` and on the example plant, at `ab7760b0f` and at `wp/F6-FIX` 7a351060. Held by a strict xfail: `tests/test_heat_recovery_example.py::test_the_public_route_admits_the_controlled_plant`.
  Default: `validate` skips the comparison for `from_port`, as the compiler binds the kind; one public test per F6 construct.
- **REL070N-F2: a temperature cross is `VERIFIED`.** Hot water in at 360 K, cold water out at 370 K: `VERIFIED`, `heat_direction.Q` passes. As designed (`src/verify/v2_heat.py:13`, "necessary, not sufficient"; ADR 0065 D11), but a user will
  read the row as more than it is. Now said in the guide, the example and the draft notes. Default: keep the check in 0.7, and rename or extend it in 0.8.
- **D3. `list_models` omits the `std.*` units** while the unit catalogue calls it the run-time list. Default: keep (its form is the version 1 signature); the guide points to `list_capabilities`.
- **D4. No stream temperature or phase table for `std.*` runs.** `get_stream_table` refuses (`src/application/stream_table.py:1138`), and the state holds enthalpies. A user cannot read an outlet temperature through the contract. Default: 0.8, stated in the notes.
  `heat_curve` (`src/application/v2_heat_curve.py:40`) has no public operation either.
- **D5. The text of `construct_unavailable`** says that derived targets, energy and signal connections and other property methods are unavailable, which 0.7 makes untrue. For the stream table its action says to "remove `stream_table:...` from the document".
  Default: rewrite the `why` with the preview slots of L07-SPEC1 3.3; give the stream table its own code.
- **D6. `mode_unsupported`'s action** ("run the flowsheet in a mode its units declare") does not help for `law: p` in steady mode (`src/application/v2_controllers.py:111`). Default: name `law: pi`.
- **D7. `inactive_phase_read`'s action** speaks of a unit's row and a zero-flow form. For a controller reading a stream without flow (`src/application/v2_controllers.py:267`) the user needs "the stream has no flow". Default: a second sentence.
- **D8. Eleven codes are stubs** (`complete: false`; `explain` says "No plain-language explanation is written yet"): `controller_regime_changed`, `_open`, `_unknown`, `controller_tolerance_missing`, `not_v2_compiled`, `routing_order_changed`,
  `specification_degenerate`, `template_cycle`, `template_port_unknown`, `template_unavailable`, `vanishing_slot`. A user meets the template and controller codes first. Default: write those seven before `msg_catalogue.py freeze`.
- **D9. L12's agent numbers are `v17-c2`'s** (`docs/support-matrix.md:116`, `docs-site/messages/limitations.md:527`: bound 0.681, T09 0/6, T10 1/3). `v17-c3`: bound 0.761, T09 1/3, T10 2/3 (`docs/reviews/V17C3-G17-verdict.md`).
  The row is in the release envelope. Default: the 0.7 envelope takes `v17-c3`'s.
- **D10. X01 in the 0.7 line** ("library-only providers and units become selectable") has no work order, exit or line row. On the version 2 route methods and units are resolved from the registry; no test runs an installed plugin's unit through the application.
  Default: the guide says unsupported, as now.
- **D11. A rejected version 2 document names internal work packages** (`construct_unavailable(property_methods, F4)` and `(property_methods, F6-WO5)` for one unknown method id). Default: one refusal, naming the method id.
- **D12. `src/run/bundle_v2.py:3-6`** says that nothing in `src/` writes a v2 bundle. Stale docstring. Default: fix with the next edit of that file.

## README and home page

| Page:line | Statement | | Evidence | Fix |
| --- | --- | --- | --- | --- |
| README:17-20 | 0.6.0 is the released version | T | `tests/test_readme_current.py` | at the cut |
| README:23 | "component record store (...; no solve reads it yet)" | S | `src/application/v2_compiled_run.py:12`, X08.A22 | at the cut; text in the draft notes |
| README:23 | replay-bundle v2: "no solve writes it yet" | S | F8.E-F8-2; probe: `bundle_format` v2 | at the cut |
| README:28-31 | "no liquid–liquid split", "no solve that reads the component record store" | S | X08.A22 | at the cut |
| README:28-31 | a fit of the heat-capacity correlation only; estimation in 0.8 | T | `docs/derivations/X11-registration.md` | |
| README:50-87 | quickstart, Python and command line | T | `tests/test_doc_examples.py`, `tests/test_readme_current.py` | |
| index:14-16 | verdicts, one contract | T | `src/verify/verdict.py` | |
| index:24-28 | table of what it can model | M | no generic units, methods or templates | done |
| index:26 | Peng–Robinson "for the ammonia-synthesis loop" only | S | `cubic.pr-v1` | done |

## Property methods and overrides, phases

| Page:line | Statement | | Evidence | Fix |
| --- | --- | --- | --- | --- |
| property-bases:3-6 | `record_source` selects the one basis | S | true of version 1 only; `src/units_v2/binding.py:691` | done |
| property-bases:8-14 | the five bases, components and domains | T | `docs/support-matrix.md` | |
| property-bases:16-18 | `model_unsupported(thermal.pump)` on Wilson | T | `what-if-and-refusals.ipynb` | |
| property-bases:25-28 | no phase discovery | S | true of `thermal.*` only | done |
| property-bases:52-56 | C1 is vapour only, liquid unsupported | T | R-1092 | |
| limitations:13-14 | bases and units supported | M | the methods and `std.*` | done |
| limitations:29 | "a revision has no property-method member" | S | `schemas/process-revision-v2.schema.json` `property_methods` | done |
| limitations:47-49 | "there is no regime discovery" | S | F8.S-2; `src/phase/flash.py` | done |
| concepts:5-7 | the component set also selects the basis | S | version 1 only | done |
| concepts:67-77 | refusals are typed | T | probes: `liquid_components_excluded`, `records_not_delegable` | |
| (none) | which methods exist, which records they take | M | `src/registry/builtin/`; probe: 4 water records, one accepted | done, `generic-units` |
| (none) | per-unit overrides, `method_boundary`, F4R-4's limit | M | `docs/F4_DECISIONS.md` F4-WO4d (wp/F4-WO4b) | merge, text 1 |
| adsorbed-phase:3-24 | model, methods, one set per substream | T | `src/methods/isotherm.py`, `native.py` | |
| adsorbed-phase:26-46 | records and units | T | `src/records/isotherm_rules.py` | |
| adsorbed-phase:48-66 | nine refusals | T | codes in `src/phase/multiphase.py`, `src/revision_v2/confined.py`, `src/methods/isotherm.py` | |
| adsorbed-phase:68-97 | example F2, numbers | T | `tests/prisma/test_prisma_flash.py`, 16 passed | |
| adsorbed-phase:110-111 | "The Zenodo data extract ... has not been made" | S | true here, untrue on main (`benchmarks/prisma/zenodo/`) | merge, text 2 |

## `std.*` units, controllers, energy connections, templates, expressions

| Page:line | Statement | | Evidence | Fix |
| --- | --- | --- | --- | --- |
| units:1-10 | every model the binder admits (version 1); generated | T | `doc_pages.py --check` | |
| (none) | the 14 `std.*` models, ports, parameters, how to list them | M | `src/registry/builtin/std.json` | done, `generic-units` |
| (none) | energy connections: sign, target | M | L07-SPEC1 1.4; `src/units_v2/energy.py` | done |
| (none) | what `heat_direction` does not see | M | REL070N-F2 | done |
| (none) | signals and controllers | M | REL070N-F1 | done, as a warning |
| (none) | templates, `content_sha256`, replay | M | `src/application/v2_templates.py:28` | done |
| (none) | recycles need an `initialization_hint` | M | `src/application/v2_compiled_run.py:1648`, `tests/f6/test_cycle_start.py` | done |
| (none) | expressions and the other preview slots are refused | M | `tests/f6/test_preview_slots.py` | done |
| concepts:17-28 | validation stages, statuses | S | a version 2 document reports `SCHEMA-01` alone (probe) | done |
| concepts:41-45 | the policy behind `default` | S | `src/orchestrator/policies.py:167` | done |
| concepts:98-99 | signs of work and heat | T | L07-SPEC1 1.4 S1-R2; connections added | done |
| limitations:19-21 | the offered policies | S | `F6-compiled-v1` missing | done |
| limitations:33 | optimisation refused for coupled and `legacy_eo` | S | also for `std.*`: `src/application/validation.py:232` | done |
| limitations:35 | dynamics not representable | T | `modes: [steady]` in every `std.*` manifest | |
| limitations:55 | agent evidence: one model, MCP only | T | `docs/reviews/V17C3-G17-verdict.md` | |
| agents:62-63 | `list_models` states every model | S | D3 | done |
| agents:52-54 | check the verdict, not the outcome | T | the example's 290 K case | |
| plugins:12-16 | a plugin's declared kinds are listed | T | `tests/test_x01_example_plugin.py` | |
| plugins:16-18 | a plugin cannot add a unit or method; the binder reads its own table | S | version 1 only; D10 | done |
| plugins:182-183 | ADR 0062 and 0065 "still Proposed" | S | both Accepted | done |
| plugins:191-192 | `preview` "until its ADR is Accepted" | S | Accepted, and still `preview`: `src/registry/descriptor.py:252-270` | done |
| plugins:195-196 | the v2 form is "not yet specified" | S | `schemas/model-manifest-v2.schema.json` | done |
| plugins:273-281 | selectability | S | as 16-18 | done |

## Replay, stream table, interfaces, examples

| Page:line | Statement | | Evidence | Fix |
| --- | --- | --- | --- | --- |
| concepts:81-84 | bundle content, `reproduce` with `rerun` | T | probe: `MATCH` on a `std.*` run with templates | |
| (none) | a templated run's replay needs the template | M | F6-review ruling 5 | done |
| stream-table:20-24 | what is refused | M | version 2 runs: `tests/test_f8_v2_public.py::test_sl18f_3_...` | done |
| (none) | `transport` option, sources, refusals | M | ADR 0068 X17-A3 (main) | merge, text 3 |
| interfaces:3-18 | four transports, one table | T | `docs-site/api/operations.md`, generated | |
| interfaces:81 | "the five offered solve policies" | S | six: `get_project` (probe) | done |
| interfaces:123 | resume "is not offered in 0.6" | S | nor in 0.7 | done |
| interfaces:136-141 | the web shell's stream table | T | version 1 runs | |
| examples/index:10-16 | five notebooks | T | `tests/test_doc_examples.py` | |
| examples/index:10-16 | an example of 0.7's units | M | | done, `heat-recovery.ipynb` |

## `action` texts of the codes 0.7 added

| Codes | Statement | | Evidence | Fix |
| --- | --- | --- | --- | --- |
| `liquid_components_excluded`, `records_not_delegable` | choose another method; use the records it delegates to | T | both provoked (probes) | |
| the other 41 with an `action` | | read | no contradiction seen; not checked against the raising code, and not counted | |
| `controller_saturated` | widen the limit, change the setpoint | T | example plant at 1500 W | |
| `semantic_role_mismatch` | `list_capabilities` shows the roles | T | payload member `semantic_roles` (probe) | |
| `mode_unsupported` | run in a declared mode | S | D6 | D6 |
| `inactive_phase_read` | read through the weighted output | S | D7 | D7 |
| 11 stubs | none | M | D8 | D8 |

Older codes whose text 0.7 makes untrue: `construct_unavailable` (D5), and `signal_kind_mismatch` for `std.pid` (F1).

## Texts to apply when F4, F5 and X17 are in the tree

1. `guide/generic-units.md`, after "Property methods": "One unit can use another method: `property_methods.overrides` holds `{instance, method_set}`, at most one per unit. Both methods are put on one
   enthalpy reference, and the run reports the temperature difference between them as the notice `method_boundary`. No check judges that difference. A run also does not detect a method whose own reference state is wrong:
   its energy balances still close. This concerns methods that an extension adds."
2. `guide/adsorbed-phase.md`, last item: "A small extract of the PrISMa deposit is in `benchmarks/prisma/zenodo/`. No case uses it yet."
3. `guide/stream-table.md`, after "Getting it": "`transport=True` adds each phase's viscosity and thermal conductivity and the gas diffusivity of each binary pair. Pure fluids use CoolProp's correlations, gas
   mixtures dilute-gas kinetic theory. Dense-gas and liquid mixtures are refused, and no value is validated against experiment."

## Checked by running

1. In a project in memory: commit, validate, solve, `reproduce` of `std.*` flowsheets with a template and an energy connection; `get_project`, `list_models`, `list_capabilities`, `list_revisions`, `search_records`, `get_stream_table`.
2. The command lines `capabilities`, `admission` and `explain`; the quickstart's and README's commands through their tests.
3. Overrides at `wp/F4-WO4b` 14a4a3bf: a per-unit override validates `READY_FOR_SIMULATION`; the tried pair (IAPWS-95 with CoolProp) then ends in the typed refusal `records_not_delegable`; `side` is refused. No override was solved through the application
   (the tests solve one through `run_v2_compiled_session`).

## LINE07-DOCFIX

Hub's blind test of 2026-12-23, checked against the code at dc2f191e5 (brief `docs/briefs/LINE07-DOCFIX.md`).

| # | Finding | Evidence | Repair |
| --- | --- | --- | --- |
| 1 | Anderson and restart shown as offered | `docs/recovery-edges.yaml:79,101` (E1 library-only); L43 | `index.md`, `guide/limitations.md`; also the support matrix's Topologies statement (`support_envelope.yaml`) |
| 2 | "human review pending in every manifest" | `review.numerical` and `review.process_model` signed in 10 of 150 package manifests (`evidence/{P00..P03,K01..K06}/*/manifest.json`) | separate last commit (waits for the user): `index.md`, `guide/limitations.md`, `README.md` |
| 3 | optimisation validation "not offered" | `application/validation.py:112`, `local.py:388-413`, `cli.py:1062-1070` | `guide/concepts.md`: text and `READY_FOR_OPTIMIZATION` row |
| 4 | other kinds' payloads "checked only to be an object" | `registry/__init__.py:254-291`, `registry/descriptor.py:152-177` | `guide/plugins.md` |
| 5 | platforms Linux only | `getting-started/install.md:58,88`; matrix Platforms row | `guide/limitations.md`. L15's text ("Linux x86-64 and aarch64 only") is NOT changed: it moves the message catalogue's sha256, pinned in `application_results/message_entry` fixtures (`tests/test_t07_w5e_application_results.py` failed); open |
| 6 | "every call" audited | `bindings/mcp_http.py:18-19`; `docs/design/T07-jobs-and-bindings.md` 10.7 (effects and refusals only: successful reads are not audited either) | `agents.md`, `guide/interfaces.md` |
| 7 | `pr-c1-v1` "vapour only", "liquid unsupported" | `thermo/pr_c1.py:3-6,777-778`; L42 | `guide/property-bases.md` |
| 8 | notices also in run evidence | `run/evidence.py:18-25`; `application/revision_run.py:1026` | `guide/plugins.md` |
| 9 | `derived_quantity` with phase candidates refused | `registry/__init__.py:208-218` | `guide/plugins.md` |
| 10 | matrix U02 and units page miss `std.*` | `list_capabilities --prefix std.`; `scripts/doc_pages.py` `FAMILIES` | `support_envelope.yaml` (U02, unit-models statement; matrix re-emitted), `doc_pages.py` header (`units.md` re-emitted) |

Checks: `scripts/doc_pages.py --check` and `msg_catalogue.py sync-limitations --check` clean; ruff clean; msg, t07, t08_w2, m07a, x04, f1-identity tests 2989 passed, 1 failed (item 5's L15, reverted), rerun of the affected files 110 passed. No `src/` change.
