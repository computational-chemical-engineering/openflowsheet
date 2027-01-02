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

**External models.** `external/template/` is the start for an author who wants to use a detailed model, written in any
tool, as a unit of a flowsheet; its `README.md` needs no knowledge of this repository. `external/shift_reactor/` is a
second model, with two outlets and its own derivatives. A flowsheet cannot hold such a unit yet (X27-WO5); the model
side and its process can be used (`src/openflowsheet/adapters/external/session.py`).

**The reactor documents.** `gibbs-reactor.changeset.json` and `equilibrium-reactor.changeset.json` are version 2
change sets of the water-gas shift, one per equilibrium reactor; `tests/x13/test_x13_examples.py` solves each with the
command line (`project init`, `api commit_change`, `api solve`). `stirred-tank-reactor.changeset.json` and
`plug-flow-reactor.changeset.json` are the two reactors with rates.

They name their component records by digest, and those are the test records of a source checkout. An installed package
has no component record with a standard entropy, so there each of the four validates `INVALID` with `component_unknown`.
`reactor-records.json` has the same nine records (H2, N2, NH3, CO, CO2, H2O, CH4, O2, Ar) under a source of a user's
own, `user.x13`. Register them in the project, put the digests that `register_record` returns in the change set, and
solve:

```python
import json
from pathlib import Path

from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch

records = Path("examples/reactor-records.json").read_text("utf-8")
change = json.loads(Path("examples/gibbs-reactor.changeset.json").read_text("utf-8"))

LocalApplication.create("plant").close()
with LocalApplication.open("plant") as app:
    file = {"format": "record-v2-json", "content": records}
    registered = dispatch(app, "register_record", {"file": file})["results"]
    ids = [record["id"] for record in json.loads(records)]
    digests = {name: found["record_sha256"] for name, found in zip(ids, registered)}
    for edit in change["edits"]:
        if edit["path"] == ["component_set"]:
            for component in edit["value"]["components"]:
                component["record"] = digests[component["id"]]
    dispatch(app, "commit_change", change)
    asked = {"revision_id": change["new_revision_id"], "policy_id": "default"}
    result = dispatch(app, "solve", asked)
print(result["outcome"], result["verification_status"])
```

The records are test data for these examples: critical constants, heat capacity (200 to 1000 K), formation enthalpy and
standard entropy, each with its citation. Check their rights and their range before another use.
`tests/x13/test_x13_examples.py` runs this text for each of the four and holds the file to the test records.

**The level loop.** `level-loop-revision.json` and `level-loop-scenario.json` are a steam drum with a level controller
(`std.flash.dynamic`, `std.pid.dynamic`) and a step of its feed. `submit_run` with the run kind `transient` runs them:

```sh
openflowsheet project init plant
openflowsheet api --project plant commit_change --json-file change.json   # sets the members of level-loop-revision.json
openflowsheet api --project plant submit_run --json-file run.json
```

`change.json` has one edit, `{"operation": "set", "path": [<member>], "value": ...}`, under `edits` for each member of
the revision but `revision_id` and `parent_revision`, with `"new_revision_id": "level-drum-r1"`,
`"expected_revision": null` and an `idempotency_key`; `run.json` is `{"run_kind": {"id": "transient"}, "documents": {"revision":
{"revision_id": "level-drum-r1"}, "dynamic_scenario": {"document": <level-loop-scenario.json>}}, "idempotency_key":
"run-1"}`. The run reaches 1800 s and its certificate is `VERIFIED`: the scenario records `every_step`. With `record` as an
interval the certificate is `UNVERIFIED`. Read the values with
`openflowsheet trajectory --project plant --job job-000001 --variable 'drum~x[level]'`.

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
