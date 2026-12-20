"""ADR 0065 D17 equivalence harness, as ruled by `docs/derivations/F6WO6-S1-ruling.md` (Proposed
Amendment 10): step 1 (E-F6-5) `std.*` on `h_mass` in the legacy provider's native convention
against the legacy units on their `T` flowsheet; step 2 (E-F6-6) the same `std.*` document with
`ELEMENTAL-ref-v1`.

The corpus and each case's status are the registration's (`docs/derivations/scripts/
f6wo6_corpus.json`, written by its generator); the legacy -> `std.*` correspondence is
`benchmarks/f6/equivalence-map.yaml`. `std_document(case, legacy)` builds the `std.*` document of a
`compared` case: the legacy instance and connection ids, one `mat-v1` definition on `h_mass`, the
case's `std_method` and convention, every legacy parameter and specification through the map.

Run: `PYTHONPATH=src .venv/bin/python scripts/f6_equivalence.py [--case ID ...]`.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import yaml

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # noqa: E402

MAP: Final = ROOT / "benchmarks" / "f6" / "equivalence-map.yaml"
MAP_FORMAT: Final = "openflowsheet-f6-equivalence-map-v1"
CORPUS: Final = ROOT / "docs" / "derivations" / "scripts" / "f6wo6_corpus.json"
DEFINITION: Final = "mat"
SUBSTREAM: Final = "mixed"
#: Sheet C3's derived ids -> their quantity kind and SI unit.
DERIVED_KINDS: Final[Mapping[str, tuple[str, str]]] = {
    "T": ("temperature", "K"),
    "vapor_fraction": ("dimensionless", "1"),
}
#: A std instance variable's quantity kind by the variable's suffix.
VARIABLE_KINDS: Final[Mapping[str, tuple[str, str]]] = {"Q[duty]": ("heat_rate", "W")}


def load_map(path: Path = MAP) -> dict[str, Any]:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if document.get("format") != MAP_FORMAT:
        raise ValueError(f"{path}: format {document.get('format')!r}, expected {MAP_FORMAT}")
    models: dict[str, Any] = document["models"]
    return models


def load_corpus(path: Path = CORPUS) -> dict[str, Any]:
    corpus: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return corpus


def legacy_document(case: Mapping[str, Any]) -> dict[str, Any]:
    document: dict[str, Any] = json.loads((ROOT / case["case"]).read_text(encoding="utf-8"))
    return document


def _parameter_quantity(std_unit: Any, name: str, value: Any, unit: str | None) -> Any:
    """A std parameter's instance value: a choice string as given, else one quantity of the
    manifest's kind."""
    if isinstance(value, str):
        return value
    kinds = {p["name"]: p["quantity_kind"] for p in std_unit.payload["parameters"]}
    return cm._quantity(kinds[name], unit or "1", float(value), "F6-WO6 equivalence map")


def _spec(
    spec_id: str, target: Mapping[str, Any], kind: str, unit: str, value: float
) -> dict[str, Any]:
    return {
        "id": spec_id,
        "target": dict(target),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "F6-WO6 equivalence map (ADR 0065 D17)",
    }


def _derived(form: Mapping[str, Any]) -> bool:
    spec = form.get("spec")
    return isinstance(spec, Mapping) and "derived" in spec


class _Builder:
    """The std document's instances, parameters and specifications, filled from the legacy one."""

    def __init__(self, legacy: Mapping[str, Any], models: Mapping[str, Any]) -> None:
        from openflowsheet.registry import default_registry

        self.legacy = legacy
        self.models = models
        self.registry = default_registry()
        self.model_of = {i["id"]: i["model"]["id"] for i in legacy["instances"]}
        self.entry = {i: models[m] for i, m in self.model_of.items()}
        self.std = {i: self.registry.resolve("unit_model", e["std"]) for i, e in self.entry.items()}
        self.parameters: dict[str, dict[str, Any]] = {i: {} for i in self.model_of}
        self.specifications: list[dict[str, Any]] = []
        self.dropped: list[dict[str, str]] = []
        #: (instance, legacy port) -> the connection leaving it.
        self.outlet = {
            (c["from"]["instance"], c["from"]["port"]): c["id"] for c in legacy["connections"]
        }

    def form(
        self,
        instance: str,
        form: Mapping[str, Any],
        legacy_spec: Mapping[str, Any] | None,
        value: Any,
        unit: str | None,
        stream: str | None,
    ) -> None:
        spec_id = legacy_spec["id"] if legacy_spec else f"{instance}.{form}"
        if "parameter" in form:
            self.parameters[instance][form["parameter"]] = _parameter_quantity(
                self.std[instance], form["parameter"], value, unit
            )
        elif "implied" in form:
            self.dropped.append({"specification": spec_id, "reason": form["implied"]})
        elif form["spec"] == "amounts":
            assert legacy_spec is not None and stream is not None
            component = legacy_spec["target"]["component"]
            target = {"variable": f"{stream}@{SUBSTREAM}~n[{component}]"}
            self.specifications.append(_spec(spec_id, target, "molar_flow", "mol/s", value))
        elif "derived" in form["spec"]:
            derived = form["spec"]["derived"]
            kind, si = DERIVED_KINDS[derived]
            target = {"derived": derived, "version": "1.0.0", "stream": stream}
            self.specifications.append(_spec(spec_id, target, kind, unit or si, float(value)))
        else:
            suffix = form["spec"]["variable"]
            kind, si = VARIABLE_KINDS[suffix]
            target = {"variable": f"{instance}~{suffix}"}
            self.specifications.append(_spec(spec_id, target, kind, unit or si, float(value)))

    def instance_forms(self) -> None:
        for legacy_instance in self.legacy["instances"]:
            name, entry = legacy_instance["id"], self.entry[legacy_instance["id"]]
            for key, given in (entry.get("defaults") or {}).items():
                value = given if isinstance(given, str) else given["value"]
                unit = None if isinstance(given, str) else given["unit"]
                self.parameters[name][key] = _parameter_quantity(self.std[name], key, value, unit)
            for key, quantity in legacy_instance["parameters"].items():
                form = (entry.get("parameters") or {})[key]
                stream = self._only_outlet(name) if _derived(form) else None
                pseudo = {"id": f"{name}.{key}", "target": {}}
                self.form(name, form, pseudo, quantity["value"], quantity["unit"], stream)

    def _only_outlet(self, instance: str) -> str:
        streams = [c for (i, _), c in self.outlet.items() if i == instance]
        if len(streams) != 1:
            raise ValueError(f"{instance}: a derived target needs one outlet, found {streams}")
        return streams[0]

    def specification_forms(self) -> None:
        source = {
            c["id"]: (c["from"]["instance"], c["from"]["port"]) for c in self.legacy["connections"]
        }
        for spec in self.legacy["specifications"]:
            target = spec["target"]
            if target["object_type"] == "instance":
                name = target["object_id"]
                form = self.entry[name]["specifications"][target["path"]]
                stream = self._only_outlet(name) if _derived(form) else None
            else:
                stream = target["object_id"]
                name, port = source[stream]
                form = self.entry[name]["outlet_specifications"][port][target["path"]]
            self.form(name, form, spec, spec["value"], spec["unit"], stream)


def _instance_document(name: str, std_unit: Any, role: str, parameters: Mapping[str, Any]) -> Any:
    roles = std_unit.payload.get("semantic_roles") or ["other"]
    document = cm._instance(name, std_unit, parameters)
    document["semantic_role"] = role if role in roles else roles[0]
    return document


def std_document(
    case: Mapping[str, Any],
    legacy: Mapping[str, Any],
    models: Mapping[str, Any],
    *,
    convention: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """The `std.*` document of a `compared` case (ruling 2.1, assertion 3) and the legacy
    specifications the map drops as implied. `convention` defaults to the case's
    `step1_convention` (step 2 passes `ELEMENTAL-ref-v1`)."""
    build = _Builder(legacy, models)
    build.instance_forms()
    build.specification_forms()
    method = case["std_method"]
    entry = cm.load_bases()[method]
    records = {c["id"]: c["record"] for c in entry["components"]}
    components = list(legacy["component_set"]["components"])
    ports = {i: build.entry[i].get("ports") or {} for i in build.model_of}
    connections = [
        {
            "id": c["id"],
            "kind": "material",
            "from": {
                "instance": c["from"]["instance"],
                "port": ports[c["from"]["instance"]].get(c["from"]["port"], c["from"]["port"]),
            },
            "to": {
                "instance": c["to"]["instance"],
                "port": ports[c["to"]["instance"]].get(c["to"]["port"], c["to"]["port"]),
            },
            "definition": DEFINITION,
        }
        for c in legacy["connections"]
    ]
    instances = [
        _instance_document(
            i["id"], build.std[i["id"]], i["semantic_role"], build.parameters[i["id"]]
        )
        for i in legacy["instances"]
    ]
    document: dict[str, Any] = json.loads(cm.TEMPLATE.read_text(encoding="utf-8"))
    document.update(
        revision_id=f"f6-equivalence-{legacy['revision_id']}",
        convention=convention or case["step1_convention"],
        component_set={
            "components": [{"id": c, "record": records[c]} for c in components],
            "parameter_sets": list(entry["parameter_sets"]),
        },
        property_methods={"default": method, "overrides": []},
        instances=instances,
        connections=connections,
        specifications=build.specifications,
    )
    document["materials"] = {
        "thermal_coordinate": "h_mass",
        "definitions": [
            {
                "id": DEFINITION,
                "template": "mat-v1",
                "thermal_coordinate": "h_mass",
                "substreams": [
                    {
                        "id": SUBSTREAM,
                        "kind": "mixed",
                        "components": components,
                        "conserved_basis": {"preset": "true"},
                        "grids": [],
                        "attributes": [],
                    }
                ],
            }
        ],
    }
    return document, build.dropped


def run_std(document: Mapping[str, Any]) -> Any:
    """The std leg through `run_v2_compiled` under FB-04's policy (as the coverage matrix runs)."""
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    return run_v2_compiled(document, cm._store(), F6_COMPILED_V1)


def run_legacy(document: Mapping[str, Any]) -> tuple[Any, Any, Any]:
    """The legacy leg (ruling 2.1): bind, plan and execute under `T06_REVISION_V2`, certificate
    by `verify_revision` (the route of `tests/s11_thermal_support.solve`)."""
    from openflowsheet.application.revision_binding import RevisionBinding, bind_revision_flowsheet
    from openflowsheet.orchestrator.execution import ExecutionPlan
    from openflowsheet.orchestrator.executor import execute_plan
    from openflowsheet.orchestrator.policies import T06_REVISION_V2
    from openflowsheet.orchestrator.revision import plan_revision
    from openflowsheet.verify.certificate import verify_revision

    binding = bind_revision_flowsheet(document)
    if not isinstance(binding, RevisionBinding):
        raise ValueError(f"legacy binding refused: {binding}")
    plan, _ = plan_revision(binding, T06_REVISION_V2)
    if not isinstance(plan, ExecutionPlan):
        raise ValueError(f"legacy plan refused: {plan}")
    run = execute_plan(
        plan=plan, flowsheet=binding.flowsheet, spec=binding.spec, policy=T06_REVISION_V2
    )
    return binding, run, verify_revision(binding, document, run)


def compared_cases(corpus: Mapping[str, Any], only: Sequence[str] = ()) -> list[dict[str, Any]]:
    return [
        c
        for c in corpus["cases"]
        if c["status"] == "compared" and (not only or c["revision_id"] in only)
    ]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case", action="append", default=[], help="a revision id (repeatable)")
    args = parser.parse_args(argv)
    models, corpus = load_map(), load_corpus()
    for case in compared_cases(corpus, args.case):
        legacy = legacy_document(case)
        document, _ = std_document(case, legacy, models)
        status = run_std(document).certificate.as_document()["verification_status"]
        print(f"{case['revision_id']}: std {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
