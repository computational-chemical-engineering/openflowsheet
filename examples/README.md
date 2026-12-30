# `examples/`

Executable tutorials and the inspectable end-to-end demonstrations of the runtime
(blueprint §15, §16). An example here must run against the public application contract only,
with no private path that bypasses validation. The one addition is the assessment layer
(`openflowsheet.assessment`, E01), which no transport offers yet: `rankine-cost-and-gwp.ipynb`
solves through the contract and then assesses the solved state read from the run's replay bundle.

**The notebooks.** Six Jupyter notebooks, rendered with their output on the documentation site
(`docs-site/examples/`, built by `.github/workflows/site.yml`). Outputs are not committed; the site
build executes them, and `tests/test_doc_examples.py` executes them again and compares each number a
notebook's closing cell states in bold with the value it computes.

| Notebook | What it shows | Needs |
| --- | --- | --- |
| `rankine-cycle.ipynb` | A Rankine cycle on IAPWS-95 water; reading the state and the certificate | — |
| `refrigeration-cycle.ipynb` | An R134a vapour-compression cycle on CoolProp | the `coolprop` extra (a stated skip without it) |
| `methanol-water-column.ipynb` | A 20-stage methanol–water column on the Wilson γ–φ basis | — |
| `what-if-and-refusals.ipynb` | A sweep by edits; a state outside the domain; a unit on the wrong basis | — |
| `heat-recovery.ipynb` | Generic `std.*` units on IAPWS-95 water: a template used twice and an energy connection | — |
| `rankine-cost-and-gwp.ipynb` | Capital and operating cost and climate impact of the Rankine cycle (E01 assessment, synthetic LCA background) | a source checkout (the Rankine change set) |

**The reactor documents.** `gibbs-reactor.changeset.json` and `equilibrium-reactor.changeset.json` are version 2
change sets of the water-gas shift, one per equilibrium reactor; `tests/x13/test_x13_examples.py` solves each with the
command line (`project init`, `api commit_change`, `api solve`).

**The level loop.** `level-loop-revision.json` and `level-loop-scenario.json` are a steam drum with a level controller
(`std.flash.dynamic`, `std.pid.dynamic`) and a step of its feed. `submit_run` with the run kind `transient` runs them:

```sh
openflowsheet project init plant
openflowsheet api --project plant commit_change --json-file change.json   # sets the members of level-loop-revision.json
openflowsheet api --project plant submit_run --json-file run.json
```

`change.json` has one `set` edit for each member of the revision but `revision_id` and `parent_revision`, with
`"new_revision_id": "level-drum-r1"`, `"expected_revision": null` and an `idempotency_key`; `run.json` is `{"run_kind": {"id": "transient"}, "documents": {"revision":
{"revision_id": "level-drum-r1"}, "dynamic_scenario": {"document": <level-loop-scenario.json>}}, "idempotency_key":
"run-1"}`. The run reaches 1800 s and its certificate is `VERIFIED`: the scenario records `every_step`. With `record` as an
interval the certificate is `UNVERIFIED`.

An example is a demonstration, never gate evidence by itself: release claims come from the
registered benchmark cases and the evidence manifests (plan §5.1, §6).

**The example plugin (X01).** `plugins/demo/` is a minimal installable extension distribution:
one entry point in `openflowsheet.extensions` and one message catalogue. The documentation site's
"Plugins (extensions)" page (`docs-site/guide/plugins.md`) explains it, and
`tests/test_x01_example_plugin.py` discovers it through the registry's entry-point discovery.

**The reference journey (M07).** `scripts/m07_journey.py run` writes the journey's record and
`render` its report, `journey.md` (M07 spec §6.2, ADR 0041): one decision taken through four
rungs of fidelity, with its limits stated. The report is a demonstration of a workflow on a
registered test configuration, never gate evidence by itself; nothing in it is validated against
plant data.
