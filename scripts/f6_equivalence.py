"""ADR 0065 D17 equivalence harness, as ruled by `docs/derivations/F6WO6-S1-ruling.md` (Proposed
Amendment 10): step 1 (E-F6-5) `std.*` on `h_mass` in the legacy provider's native convention
against the legacy units on their `T` flowsheet; step 2 (E-F6-6) the same `std.*` document with
`ELEMENTAL-ref-v1`.

The corpus and each case's status are the registration's (`docs/derivations/scripts/
f6wo6_corpus.json`, written by its generator); the legacy -> `std.*` correspondence is
`benchmarks/f6/equivalence-map.yaml`. `std_document(case, legacy)` builds the `std.*` document of a
`compared` case: the legacy instance and connection ids, one `mat-v1` definition on `h_mass`, the
case's `std_method` and convention, every legacy parameter and specification through the map.

Run: `PYTHONPATH=src .venv/bin/python scripts/f6_equivalence.py [--case ID ...] [--write]`;
`--summary` prints CAP-PILOT-2's summary of the written record (`summary`); `--check` runs every
case live and judges the result by EQ-1 to EQ-5 (`check`), exit 1 on any miss.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import yaml

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # noqa: E402
import f6_parity  # noqa: E402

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
            assert stream is not None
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
        return str(streams[0])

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


def _map_ordered(
    connections: Sequence[Mapping[str, Any]], ports: Mapping[str, Mapping[str, str]]
) -> list[Mapping[str, Any]]:
    """The legacy connections with those that meet one std port of multiplicity 2 (several legacy
    ports mapped onto it, e.g. a splitter's `recycle` and `purge` onto `outlet`) put in the map's
    listed order within the positions they hold (map header; review S3); every other connection
    keeps its place. A port-order parameter (`split_fraction` on the first branch) then follows
    the map, not the document's connection order."""
    ordered = list(connections)
    for instance, mapping in ports.items():
        for std_port in set(mapping.values()):
            listed = [legacy for legacy, std in mapping.items() if std == std_port]
            if len(listed) < 2:
                continue
            for side in ("from", "to"):
                at = [
                    k
                    for k, c in enumerate(ordered)
                    if c[side]["instance"] == instance and c[side]["port"] in listed
                ]
                found = sorted(
                    (ordered[k] for k in at), key=lambda c: listed.index(c[side]["port"])
                )
                for k, c in zip(at, found, strict=True):
                    ordered[k] = c
    return ordered


def _cyclic(connections: Sequence[Mapping[str, Any]]) -> bool:
    """Whether the connections' instance graph holds a cycle (sources removed until none is)."""
    left = {(c["from"]["instance"], c["to"]["instance"]) for c in connections}
    while left:
        targets = {to for _, to in left}
        kept = {edge for edge in left if edge[0] in targets}
        if kept == left:
            return True
        left = kept
    return False


def legacy_tears(legacy: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """GAP-3: the `initialization_hint` of each connection the legacy route tears, by that route's
    own rule (`RevisionFlowsheet.traverse` without guesses, T05 §1.5): a dormant stream labelled
    with the `(T, P)` of the torn unit's first computed inlet. One causal pass over the bound
    document: no equation is solved and no legacy run is read. `{}` on an acyclic document,
    which is not bound (a CoolProp case needs no extra here)."""
    if not _cyclic(legacy["connections"]):
        return {}
    from openflowsheet.application.revision_binding import RevisionBinding, bind_revision_flowsheet

    binding = bind_revision_flowsheet(legacy)
    if not isinstance(binding, RevisionBinding):
        raise ValueError(f"legacy binding refused: {binding}")
    first = binding.flowsheet.traverse()
    components = legacy["component_set"]["components"]

    def guess(kind: str, unit: str, value: float) -> dict[str, Any]:
        quantity = cm._quantity(kind, unit, value, "F6-WO9a: the legacy route's tear start")
        return {**quantity, "role": "free"}

    hints: dict[str, dict[str, Any]] = {}
    for stream in first.torn:
        seed = first.streams[stream]
        hints[stream] = {
            f"{stream}@{SUBSTREAM}~n[{c}]": guess("molar_flow", "mol/s", n)
            for c, n in zip(components, seed.n, strict=True)
        }
        hints[stream][f"{stream}~T"] = guess("temperature", "K", seed.temperature)
        hints[stream][f"{stream}~P"] = guess("pressure", "Pa", seed.pressure)
    return hints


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
    tears = legacy_tears(legacy)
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
            **({"initialization_hint": tears[c["id"]]} if c["id"] in tears else {}),
        }
        for c in _map_ordered(legacy["connections"], ports)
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
    by `verify_revision` (the route of `tests/s11_thermal_support.solve`); `None` for a run that
    did not converge (K04 §3: no certificate; GP-M2 is S11.A81's typed initializer refusal)."""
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
    if run.outcome != "CONVERGED":
        return binding, run, None
    return binding, run, verify_revision(binding, document, run)


def compared_cases(corpus: Mapping[str, Any], only: Sequence[str] = ()) -> list[dict[str, Any]]:
    return [
        c
        for c in corpus["cases"]
        if c["status"] == "compared" and (not only or c["revision_id"] in only)
    ]


# --- The relation (ruling 2.3): Π, R1, R2 and the verdict ----------------------------------

#: ADR 0025 D5's absolute floors by quantity kind (ruling 2.3); a kind absent here compares
#: relatively only (ADR 0007 D2.3).
FLOOR: Final[Mapping[str, float]] = {
    "molar_flow": 3.1e-8,
    "heat_rate": 1.01e-3,
    "temperature": 1e-6,
    "pressure": 1e-2,
}
#: ADR 0007 D2.1's relative part, as `run/compare.py` registers it.
RELATIVE: Final = 1e-9
#: Assertion 8's control: the first feed's amounts on the std leg times (1 + 1e-6).
CONTROL_FACTOR: Final = 1.0 + 1e-6
SHIFTED: Final = "ELEMENTAL-ref-v1"
_SPEC_HP: Final = (("h", "specific_enthalpy"), ("P", "pressure"))
_CHECK_PREFIXES: Final = ("material_balance.", "energy_balance.")
_INSTANCE_QUANTITIES: Final[Mapping[str, tuple[str, str]]] = {
    "Q": ("Q[duty]", "heat_rate"),
    "W": ("W[work]", "heat_rate"),
}


def ratio(kind: str, a: float, b: float) -> float:
    """|a - b| over D2.1's bound max(1e-9 max(|a|, |b|), τ_kind); at most 1 is within."""
    difference = abs(a - b)
    if difference == 0.0:
        return 0.0
    bound = max(RELATIVE * max(abs(a), abs(b)), FLOOR.get(kind, 0.0))
    return difference / bound if bound > 0.0 else float("inf")


@dataclass(frozen=True)
class Stream:
    """One connection's Π (target-architecture §2.4): amounts, P, T, Ḣ (native convention), the
    per-phase amounts by legacy label; `dormant` with exact `+0.0` amounts otherwise."""

    dormant: bool
    n: tuple[float, ...]
    t: float | None
    p: float
    h_flow: float | None
    phases: Mapping[str, tuple[float, ...]]

    def signature(self) -> frozenset[str]:
        """R1: the phases whose amount exceeds τ_molar_flow."""
        floor = FLOOR["molar_flow"]
        return frozenset(k for k, n in self.phases.items() if math.fsum(n) > floor)

    def near(self) -> list[str]:
        """R1's STOP band: a phase amount within τ_molar_flow of the threshold."""
        floor = FLOOR["molar_flow"]
        return sorted(k for k, n in self.phases.items() if abs(math.fsum(n) - floor) <= floor)

    def beta(self) -> float:
        total = math.fsum(self.n)
        return math.fsum(self.phases.get("VAPOR", ())) / total if total > 0.0 else 0.0


@dataclass
class Leg:
    """One leg's verdict and Π, or its typed refusal."""

    status: str
    refusal: str = ""
    streams: dict[str, Stream] = field(default_factory=dict)
    instances: dict[str, dict[str, float]] = field(default_factory=dict)
    checks: dict[str, str] = field(default_factory=dict)
    #: Step 2: per connection Σ n_c Δ_{m,c} of the leg's convention (0 on a native one).
    shift: dict[str, float] = field(default_factory=dict)
    #: A std leg's own-point cross-check (review S5, `_own_points`): points checked, and each
    #: disagreement between a run's own point and the detached sibling's at its connections.
    own_checked: int = 0
    own_differ: list[str] = field(default_factory=list)
    #: Rulings F6GAP A4 §12.5: each connection whose Π is the run's own point there,
    #: `"<connection> <- <point id>"` (`_own_pi`).
    own_pi: list[str] = field(default_factory=list)


def _rendered(coded: Any) -> str:
    return f"{coded.code}({', '.join(str(v) for v in coded.params.values())})"


def _balance_checks(certificate: Mapping[str, Any]) -> dict[str, str]:
    return {
        c["id"]: c["result"]
        for c in certificate["checks"]
        if str(c["id"]).startswith(_CHECK_PREFIXES)
    }


def legacy_leg(document: Mapping[str, Any]) -> Leg:
    """The legacy leg's verdict and Π, read through the stream table (legacy rendering)."""
    from openflowsheet.application import stream_table
    from openflowsheet.application.binding_common import Unbound
    from openflowsheet.application.revision_binding import provider_for
    from openflowsheet.models.revision_flowsheet import component_basis
    from openflowsheet.run import solution_state

    binding, run, verified = run_legacy(document)
    if verified is None:
        return Leg(run.outcome, str(run.message).split("\n", 1)[0])
    certificate = verified.as_document()
    leg = Leg(certificate["verification_status"], checks=_balance_checks(certificate))
    ids = list(binding.spec.variable_ids)
    state = solution_state.document(ids, [run.state[i] for i in ids])
    provider = provider_for(component_basis(document))
    if isinstance(provider, Unbound):
        raise ValueError(f"legacy provider unbound: {provider}")
    table = stream_table.build(
        document,
        state,
        certificate,
        {},
        provider=provider,
        source={"job_id": None, "bundle_id": None},
    )
    for record in table["streams"]:
        (sub,) = record["substreams"]
        phases: dict[str, tuple[float, ...]] = {}
        for phase in sub.get("phases", []):
            name = phase["id"]["family"]
            phases[name] = tuple(float(v) for v in phase["n"])
        leg.streams[record["id"]] = Stream(
            bool(record["dormant"]),
            tuple(float(v) for v in sub["n"]),
            record.get("T"),
            float(record["P"]),
            sub.get("H_flow"),
            phases,
        )
    for key, value in run.state.items():
        instance, _, name = key.rpartition(".")
        if name in _INSTANCE_QUANTITIES and instance and "." not in instance:
            leg.instances.setdefault(instance, {})[name] = float(value)
    return leg


def _std_streams(
    run: Any, shifts: Mapping[str, float]
) -> tuple[dict[str, Stream], dict[str, float]]:
    """Each connection's Π on the std leg: (n, ĥ, P) the run's state, T, Ḣ and the per-phase
    amounts from a PH point at that state on the run's own model (its detached sibling, the
    method's equilibrium candidates; DECISION F6WO6-4)."""
    from openflowsheet.application.v2_compiled_run import _carried
    from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
    from openflowsheet.phase.labels import label

    at = run.state()
    model = run.problem.model.detached()
    streams: dict[str, Stream] = {}
    shift: dict[str, float] = {}
    for name, layout in run.problem.topology.layouts.items():
        amount_ids = tuple(layout.variable_id(layout.slots[i]) for i in _carried(layout))
        components = tuple(cid.rpartition("[")[2].rstrip("]") for cid in amount_ids)
        n = tuple(at[v] for v in amount_ids)
        p = at[f"{name}~P"]
        shift[name] = math.fsum(
            nc * shifts.get(c, 0.0) for nc, c in zip(n, components, strict=True)
        )
        if all(v == 0.0 for v in n):
            streams[name] = Stream(True, n, None, p, None, {})
            continue
        pid = f"f6eq:{name}"
        model.state_point(
            pid,
            StateInputs((amount_ids,), (f"{pid}:h", f"{pid}:P")),
            _SPEC_HP,
            layout.substreams[0].substream,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(mixture=("enthalpy_flow",)),
        )
        inputs = (*n, at[f"{name}~h"], p)
        model.open(pid, inputs)
        point = model.evaluate(pid, inputs)
        labels = [label(f).render() for f in model.signature(pid) or ()]
        phases = {
            k: tuple(float(v) for v in amounts)
            for k, amounts in zip(labels, point.phase_amounts, strict=True)
        }
        streams[name] = Stream(False, n, point.temperature, p, float(point.values[0]), phases)
    return streams, shift


def _amount_ids(run: Any) -> dict[str, tuple[str, ...]]:
    """Each connection's carried amount variable ids."""
    from openflowsheet.application.v2_compiled_run import _carried

    return {
        name: tuple(layout.variable_id(layout.slots[i]) for i in _carried(layout))
        for name, layout in run.problem.topology.layouts.items()
    }


def _stream_amounts(point: Any) -> tuple[str, ...]:
    """The amount ids of a point that is at one stream; a point of several inlets is refused."""
    if len(point.inputs.inlets) != 1:
        raise ValueError(f"a point of {len(point.inputs.inlets)} inlets is at no one stream")
    return point.inputs.inlets[0]


def _at_connections(point: Any, amounts: Mapping[str, tuple[str, ...]]) -> list[str]:
    """The connections a run's own point is at (review S5; F6GAP rulings A4 §12.5): its amount
    variables are `c`'s and its P variable is `c~P`. Any other point is a content point."""
    p_id = point.inputs.spec[1]
    own = _stream_amounts(point)
    return [c for c, n in amounts.items() if n == own and p_id == f"{c}~P"]


def _own_pi(run: Any, siblings: Mapping[str, Stream]) -> tuple[dict[str, Stream], list[str]]:
    """F6GAP rulings A4 §12.5 (F6WO6-S1 §2.3 assertion 5): at a flowing connection where the run
    has its own point (`_at_connections`, the first in registration order), Π's T and per-phase
    amounts are that point's at x: the slots of its rendered signature with amount > 0.0 by
    legacy label (a declared-phase point: its phase). n, P and Ḣ stay the PH sibling's
    (`_std_streams`), which is Π elsewhere (DECISION F6WO6-4) and stays the cross-check
    (`_own_points` is handed `siblings`). Returns Π and `own_pi`."""
    from openflowsheet.phase.labels import label

    at = run.state()
    model = run.problem.model
    amounts = _amount_ids(run)
    streams = dict(siblings)
    own: list[str] = []
    read: set[str] = set()
    for pid, point in model._points.items():  # the run's own points, in registration order
        targets = [
            c for c in _at_connections(point, amounts) if c not in read and not streams[c].dormant
        ]
        if not targets:
            continue
        evaluation = model.evaluate(
            pid, tuple(at[v] for v in (*point.inputs.amounts, *point.inputs.spec))
        )
        rendered = model.signature(pid)
        if rendered is None:
            phases = {label(point.phase).render(): tuple(evaluation.phase_amounts[0])}
        else:
            phases = {
                label(f).render(): tuple(float(v) for v in n)
                for f, total, n in zip(
                    rendered, evaluation.amounts, evaluation.phase_amounts, strict=True
                )
                if total > 0.0
            }
        for c in targets:
            sibling = siblings[c]
            streams[c] = Stream(
                False, sibling.n, evaluation.temperature, sibling.p, sibling.h_flow, phases
            )
            own.append(f"{c} <- {pid}")
            read.add(c)
    return streams, own


def _own_points(
    run: Any, document: Mapping[str, Any], streams: Mapping[str, Stream]
) -> tuple[int, list[str]]:
    """Review S5: where the run has its own point at a stream state, its T and phase signature
    against the detached sibling's (`_std_streams`, DECISION F6WO6-4), so that a sibling that
    opens a saturated outlet differently is not silent. A point is at connection `c` when its
    amounts and P are `c`'s (a feed, an XP specification point): T within D2.1 and the same
    signature. A unit's content point (amounts of an inlet, P of an outlet of the same instance:
    a drum) holds the state its flowing outlets leave at: each outlet's T within D2.1, its
    signature within the point's, no phase on two outlets, and together they hold the point's
    phases (one flowing outlet: the same signature). The signature is
    R1's (a phase counts above τ_molar_flow; a declared-phase point is its phase). Returns the
    points checked and the disagreements."""
    from openflowsheet.phase.labels import label

    at = run.state()
    model = run.problem.model
    amounts = _amount_ids(run)
    outlets: dict[str, list[str]] = {}
    for connection in document["connections"]:
        outlets.setdefault(connection["from"]["instance"], []).append(connection["id"])
    floor = FLOOR["molar_flow"]
    checked = 0
    differ: list[str] = []
    for pid, point in model._points.items():  # the run's own points, in registration order
        p_id = point.inputs.spec[1]
        targets = _at_connections(point, amounts)
        content = not targets
        if content and point.spec[0][0] == "s":
            # DECISION F6GAP-8: an isentropic reference (the inlet's amounts and entropy at the
            # outlet's P) is at no connection's state; the outlet is at h_in + Δh_s/η
            continue
        if content:
            mine = outlets.get(pid.partition("#")[0], [])
            inlet = any(n == _stream_amounts(point) for n in amounts.values())
            if not inlet or p_id not in {f"{c}~P" for c in mine}:
                continue
            targets = [c for c in mine if not streams[c].dormant]
        if not targets:
            continue
        evaluation = model.evaluate(
            pid, tuple(at[v] for v in (*point.inputs.amounts, *point.inputs.spec))
        )
        rendered = model.signature(pid)
        if rendered is None:
            own = frozenset({label(point.phase).render()})
        else:
            own = frozenset(
                label(f).render()
                for f, n in zip(rendered, evaluation.amounts, strict=True)
                if n > floor
            )
        checked += 1
        held: set[str] = set()
        for c in targets:
            t, signature = streams[c].t, streams[c].signature()
            if t is None or ratio("temperature", evaluation.temperature, t) > 1.0:
                differ.append(f"{pid} at {c}: T {evaluation.temperature!r} vs {t!r}")
            if (signature <= own and not signature & held) if content else (signature == own):
                held |= signature
            else:
                differ.append(f"{pid} at {c}: signature {sorted(own)} vs {sorted(signature)}")
        if content and held != own:
            differ.append(f"{pid}: phases {sorted(own)}, outlets hold {sorted(held)}")
    return checked, differ


def std_leg(document: Mapping[str, Any]) -> Leg:
    """The std leg's verdict and Π, or its typed refusal (a refused leg is reported, never
    dropped: ruling before run 3)."""
    from openflowsheet.application.v2_compiled_run import V2RunRefusedError

    try:
        run = run_std(document)
    except V2RunRefusedError as error:
        return Leg("REFUSED", ", ".join(_rendered(c) for c in error.refusals))
    certificate = run.certificate.as_document()
    leg = Leg(certificate["verification_status"], checks=_balance_checks(certificate))
    if leg.status != "VERIFIED":
        return leg
    shifts: Mapping[str, float] = {}
    if document["convention"] == SHIFTED:
        (composition,) = run.problem.model._compositions.values()  # one substream (`mixed`)
        shifts = composition.provider.describe_method().shifts
    siblings, leg.shift = _std_streams(run, shifts)
    leg.own_checked, leg.own_differ = _own_points(run, document, siblings)
    leg.streams, leg.own_pi = _own_pi(run, siblings)
    at = run.state()
    for instance in (i["id"] for i in document["instances"]):
        for name, (suffix, _) in _INSTANCE_QUANTITIES.items():
            variable = f"{instance}~{suffix}"
            if variable in at:
                leg.instances.setdefault(instance, {})[name] = at[variable]
    return leg


def _positive_zero(values: Sequence[float]) -> bool:
    return all(v == 0.0 and math.copysign(1.0, v) > 0.0 for v in values)


def compare(left: Leg, right: Leg) -> dict[str, Any]:
    """The relation of ruling 2.3 between two legs: the same verdict (both `VERIFIED`), R1's
    signatures, R2's shared balance checks, and every Π quantity within D2.1 (Ḣ net of each
    leg's own convention shift). `max_ratio` is per kind; `equivalent` iff everything holds."""
    report: dict[str, Any] = {
        "verdicts": [left.status, right.status],
        "refusals": [r for r in (left.refusal, right.refusal) if r],
    }
    if left.status != "VERIFIED" or right.status != "VERIFIED":
        report["equivalent"] = False
        return report
    worst: dict[str, float] = {}
    failures: list[str] = []
    r1: list[str] = []
    near: list[str] = []

    def put(kind: str, where: str, a: float | None, b: float | None) -> None:
        if a is None or b is None:
            failures.append(f"{where}: absent ({a}, {b})")
            return
        r = ratio(kind, a, b)
        worst[kind] = max(worst.get(kind, 0.0), r)
        if r > 1.0:
            failures.append(f"{where}: {a!r} vs {b!r} ({kind}, ratio {r:.3g})")

    if set(left.streams) != set(right.streams):
        failures.append(f"connections {sorted(left.streams)} vs {sorted(right.streams)}")
    flowing = 0
    for name in sorted(set(left.streams) & set(right.streams)):
        a, b = left.streams[name], right.streams[name]
        if a.dormant or b.dormant:
            if not (a.dormant and b.dormant and _positive_zero(a.n) and _positive_zero(b.n)):
                failures.append(f"{name}: dormancy {a.dormant} vs {b.dormant}")
            continue
        flowing += 1
        for k, (x, y) in enumerate(zip(a.n, b.n, strict=True)):
            put("molar_flow", f"{name}.n[{k}]", x, y)
        put("pressure", f"{name}.P", a.p, b.p)
        put("temperature", f"{name}.T", a.t, b.t)
        h_a = None if a.h_flow is None else a.h_flow - left.shift.get(name, 0.0)
        h_b = None if b.h_flow is None else b.h_flow - right.shift.get(name, 0.0)
        put("heat_rate", f"{name}.H_native", h_a, h_b)
        put("dimensionless", f"{name}.beta", a.beta(), b.beta())
        sig_a, sig_b = a.signature(), b.signature()
        if sig_a != sig_b:
            r1.append(f"{name}: {sorted(sig_a)} vs {sorted(sig_b)}")
        near.extend(f"{name}.{k}" for k in (*a.near(), *b.near()))
        for phase in sorted(sig_a & sig_b):
            for k, (x, y) in enumerate(zip(a.phases[phase], b.phases[phase], strict=True)):
                put("molar_flow", f"{name}.{phase}.n[{k}]", x, y)
    for instance in sorted(set(left.instances) & set(right.instances)):
        for q in sorted(set(left.instances[instance]) & set(right.instances[instance])):
            put(
                "heat_rate",
                f"{instance}.{q}",
                left.instances[instance][q],
                right.instances[instance][q],
            )
    shared = sorted(set(left.checks) & set(right.checks))
    r2 = [c for c in shared if left.checks[c] != right.checks[c]]
    failures.extend(f"own point {d}" for d in (*left.own_differ, *right.own_differ))
    report.update(
        flowing=flowing,
        own_points=[left.own_checked, right.own_checked],
        own_pi=[left.own_pi, right.own_pi],
        max_ratio={k: float(f"{v:.3g}") for k, v in sorted(worst.items())},
        failures=failures,
        r1=r1,
        r1_near=near,
        r2_shared=len(shared),
        r2_differ=r2,
        equivalent=not failures and not r1 and not near and bool(shared) and not r2,
    )
    return report


def control_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Assertion 8's control: the first feed's specified amounts times `CONTROL_FACTOR`."""
    control = json.loads(json.dumps(document))
    feed = next(i["id"] for i in control["instances"] if i["model"]["id"] == "std.feed")
    outlet = next(c["id"] for c in control["connections"] if c["from"]["instance"] == feed)
    for spec in control["specifications"]:
        if str(spec["target"].get("variable", "")).startswith(f"{outlet}@"):
            spec["value"] *= CONTROL_FACTOR
    return dict(control)


RESULT: Final = ROOT / "benchmarks" / "f6" / "equivalence.json"
RESULT_FORMAT: Final = "openflowsheet-f6-equivalence-v1"


def coolprop_available() -> bool:
    import importlib.util

    return importlib.util.find_spec("CoolProp") is not None


def step1(case: Mapping[str, Any], models: Mapping[str, Any]) -> tuple[dict[str, Any], Leg, Leg]:
    legacy = legacy_document(case)
    document, _ = std_document(case, legacy, models)
    std, old = std_leg(document), legacy_leg(legacy)
    return compare(std, old), std, old


def step2(case: Mapping[str, Any], models: Mapping[str, Any], native: Leg) -> dict[str, Any]:
    """Ruling 2.2: the std leg on `ELEMENTAL-ref-v1` against the native one (assertions 10-13)."""
    document, _ = std_document(case, legacy_document(case), models, convention=SHIFTED)
    shifted = std_leg(document)
    report = compare(native, shifted)
    if native.status == "VERIFIED" and shifted.status == "VERIFIED":
        largest = max(abs(v) for v in shifted.shift.values())
        report["max_abs_shift_W"] = float(f"{largest:.6g}")
        report["non_vacuous"] = largest > 1e3 * FLOOR["heat_rate"]
        kept = Leg(
            shifted.status,
            streams=shifted.streams,
            instances=shifted.instances,
            checks=shifted.checks,
        )
        doubled = Leg(
            shifted.status,
            streams=shifted.streams,
            instances=shifted.instances,
            checks=shifted.checks,
            shift={k: -v for k, v in shifted.shift.items()},
        )
        report["control_fails"] = [
            not compare(native, kept)["equivalent"],
            not compare(native, doubled)["equivalent"],
        ]
    return report


def run_all(only: Sequence[str] = (), *, controls: bool = True) -> dict[str, Any]:
    models, corpus = load_map(), load_corpus()
    coolprop = coolprop_available()
    cases: dict[str, Any] = {}
    control: dict[str, Any] = {}
    for case in compared_cases(corpus, only):
        rid = case["revision_id"]
        if case["basis"] == "CoolProp" and not coolprop:
            cases[rid] = {"skipped": "import CoolProp (the `coolprop` extra) not available"}
            continue
        report, std, _ = step1(case, models)
        entry: dict[str, Any] = {"basis": case["basis"], "step1": report}
        entry["step2"] = step2(case, models, std)
        cases[rid] = entry
        if controls and case["basis"] not in control and report["equivalent"]:
            legacy = legacy_document(case)
            document = control_document(std_document(case, legacy, models)[0])
            perturbed = compare(std_leg(document), legacy_leg(legacy))
            control[case["basis"]] = {"case": rid, "fails": not perturbed["equivalent"]}
    for entry in cases.values():
        # DECISION F6WO6-5: a basis with no case holding step 1 has no meaningful control
        if controls and "basis" in entry and entry["basis"] not in control:
            control[entry["basis"]] = {"case": None, "fails": None, "reason": "no case holds"}
    pending = [
        {"revision_id": c["revision_id"], "status": c["status"], "reason": c["reason"]}
        for c in corpus["cases"]
        if c["status"] != "compared"
    ]
    compared = [r for r in cases.values() if "skipped" not in r]
    return {
        "format": RESULT_FORMAT,
        "ruling": "docs/derivations/F6WO6-S1-ruling.md",
        "counts": {
            "corpus": len(corpus["cases"]),
            "compared": len(compared),
            "skipped": len(cases) - len(compared),
            "pending": len(pending),
            "step1_equivalent": sum(r["step1"]["equivalent"] for r in compared),
            "step2_equivalent": sum(r["step2"]["equivalent"] for r in compared),
        },
        "cases": cases,
        "controls": control,
        "pending": pending,
    }


#: The second trial's frozen record (F6GAP rulings §4.1): the 9 ids, their documents' digests and
#: the step-2 denominator.
FROZEN: Final = ROOT / "docs" / "derivations" / "scripts" / "f6gap_reference.json"


def _with_duplicates(text: str) -> tuple[dict[str, Any], list[str]]:
    """`text` parsed as JSON, and every key that an object holds more than once."""
    duplicates: list[str] = []

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        keys = [k for k, _ in items]
        duplicates.extend(sorted({k for k in keys if keys.count(k) > 1}))
        return dict(items)

    return json.loads(text, object_pairs_hook=pairs), duplicates


def _file_sha256(document: Path) -> str:
    """A case document's digest as `f6wo6_corpus.py` forms it (sorted keys, UTF-8)."""
    import hashlib

    loaded = json.loads(document.read_text(encoding="utf-8"))
    text = json.dumps(loaded, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _outcome(step: Mapping[str, Any]) -> str:
    """One step's verdict line: `equivalent`, else `not_equivalent` with the legs' verdicts."""
    if step["equivalent"]:
        return "equivalent"
    return f"not_equivalent {'/'.join(step['verdicts'])} {step['refusals'] or step.get('failures')}"


def _digests(case: Mapping[str, Any], in_corpus: Mapping[str, Any]) -> tuple[str, str | None, str]:
    """A frozen case's document digest: as frozen, as the corpus lists it, of the file now."""
    listed = in_corpus.get(case["revision_id"], {}).get("document_sha256")
    return case["document_sha256"], listed, _file_sha256(ROOT / case["case"])


def summary(text: str, frozen: Mapping[str, Any], corpus: Mapping[str, Any], sha: str) -> list[str]:
    """CAP-PILOT-2 B3/B4's structured summary of a written record (`text`, the JSON of
    `RESULT`): SHA; frozen ids against observed, duplicates, skips; each frozen document digest
    against the corpus and the case file at this SHA; ids per verdict and step; the counts over
    their denominators (E-F6-5 over the 9; E-F6-6 over the frozen step-2 set); each case's one
    step-1 status (L07-SPEC1 G4.1); the GAP-3 (TH-R1)
    and GAP-4 (GP-M2) lines; the controls."""
    import hashlib

    result, duplicates = _with_duplicates(text)
    cases = result["cases"]
    ids = [c["revision_id"] for c in frozen["cases"]]
    step2_ids = [c["revision_id"] for c in frozen["cases"] if c["step2_in_denominator"]]
    in_corpus = {c["revision_id"]: c for c in corpus["cases"]}
    skipped = sorted(k for k, v in cases.items() if "skipped" in v)
    lines = [
        f"SHA {sha} record {hashlib.sha256(text.encode('utf-8')).hexdigest()}",
        f"ids frozen {len(ids)} observed {len(cases)} missing {sorted(set(ids) - set(cases))} "
        f"extra {sorted(set(cases) - set(ids))} duplicates {duplicates} skipped {skipped}",
    ]
    for case in frozen["cases"]:
        rid = case["revision_id"]
        pinned, listed, held = _digests(case, in_corpus)
        verdict = "equal" if pinned == listed == held else "DIFFERS"
        lines.append(
            f"document {rid} {verdict} frozen {pinned[:12]} corpus "
            f"{str(listed)[:12]} file {held[:12]}"
        )
    counted = {"step1": ids, "step2": step2_ids}
    for step, denominator in counted.items():
        held = [rid for rid in denominator if rid in cases and "skipped" not in cases[rid]]
        good = [rid for rid in held if cases[rid][step]["equivalent"]]
        lines.append(f"{step} equivalent {len(good)} of {len(denominator)}: {good}")
        for rid in held:
            if rid not in good:
                lines.append(f"{step} {rid}: {_outcome(cases[rid][step])}")
    statuses = {
        k: f6_parity.case_status(k, v["step1"]) for k, v in sorted(cases.items()) if "step1" in v
    }
    lines.append(f"step1 statuses {json.dumps(statuses)}")
    for gap, rid in (("GAP-3", "S11-TH-R1"), ("GAP-4", "S11-GP-M2")):
        if rid in cases and "skipped" not in cases[rid]:
            entry = cases[rid]
            lines.append(
                f"{gap} {rid}: step1 {_outcome(entry['step1'])}; step2 {_outcome(entry['step2'])}"
            )
    lines.append(f"controls {json.dumps(result['controls'], sort_keys=True)}")
    return lines


#: `--check`'s registered expectations (`docs/briefs/REL070-line-0.7.md` D-5, EQ-1 to EQ-3).
EXPECTED_COUNTS: Final[Mapping[str, int]] = {
    "corpus": 87,
    "compared": 9,
    "pending": 78,
    "skipped": 0,
}
EXPECTED_STEP1: Final[Mapping[str, int]] = {
    "equivalent": 8,
    "legacy_refused": 1,
    "not_equivalent": 0,
    "refused": 0,
}
EXPECTED_LEGACY_REFUSED: Final = ["S11-GP-M2"]
EXPECTED_STEP2: Final = ["S11-TH-C1", "S11-TH-C2", "S11-TH-R1", "S11-TH-V1"]


def _eq1(
    result: Mapping[str, Any], frozen: Mapping[str, Any], corpus: Mapping[str, Any]
) -> list[str]:
    """EQ-1: the counts, the frozen ids, and each frozen document digest against the corpus and
    the case file."""
    counts = {k: result["counts"][k] for k in EXPECTED_COUNTS}
    misses = [] if counts == EXPECTED_COUNTS else [f"counts {counts}"]
    ids = sorted(c["revision_id"] for c in frozen["cases"])
    if sorted(result["cases"]) != ids:
        misses.append(f"ids {sorted(result['cases'])}, frozen {ids}")
    in_corpus = {c["revision_id"]: c for c in corpus["cases"]}
    moved = [c["revision_id"] for c in frozen["cases"] if len(set(_digests(c, in_corpus))) != 1]
    return misses + ([f"document_sha256 differs {moved}"] if moved else [])


def _eq2(run: Mapping[str, Any]) -> list[str]:
    """EQ-2: the step-1 statuses (`f6_parity.case_status`) and the one legacy refusal."""
    statuses = {rid: f6_parity.case_status(rid, entry["step1"]) for rid, entry in run.items()}
    held = list(statuses.values())
    refused = sorted(rid for rid, status in statuses.items() if status == "legacy_refused")
    if (
        {k: held.count(k) for k in EXPECTED_STEP1} == EXPECTED_STEP1
        and len(held) == sum(EXPECTED_STEP1.values())
        and refused == EXPECTED_LEGACY_REFUSED
    ):
        return []
    return [f"step1 statuses {statuses}"]


def _eq3(run: Mapping[str, Any]) -> list[str]:
    """EQ-3: step 2 is equivalent for exactly the registered cases, and in each of them the second
    convention shifts the heat rates and both of the step's controls fail."""
    good = sorted(rid for rid, entry in run.items() if entry["step2"]["equivalent"] is True)
    vacuous = [
        rid
        for rid in good
        if run[rid]["step2"].get("non_vacuous") is not True
        or run[rid]["step2"].get("control_fails") != [True, True]
    ]
    misses = [] if good == EXPECTED_STEP2 else [f"step2 equivalent {good}"]
    return misses + ([f"step2 shows nothing {vacuous}"] if vacuous else [])


def _eq4(controls: Mapping[str, Any], frozen: Mapping[str, Any]) -> list[str]:
    """EQ-4: every frozen basis has a control, and every control fails the relation."""
    absent = sorted({c["basis"] for c in frozen["cases"]} - set(controls))
    held = sorted(basis for basis, control in controls.items() if control["fails"] is not True)
    misses = [f"control absent {absent}"] if absent else []
    return misses + ([f"control did not fail {held}"] if held else [])


def check(
    result: Mapping[str, Any], frozen: Mapping[str, Any], corpus: Mapping[str, Any]
) -> dict[str, list[str]]:
    """The misses of a full run's `result` per criterion EQ-1 to EQ-4; all empty is a pass."""
    run = {rid: entry for rid, entry in result["cases"].items() if "skipped" not in entry}
    return {
        "EQ-1": _eq1(result, frozen, corpus),
        "EQ-2": _eq2(run),
        "EQ-3": _eq3(run),
        "EQ-4": _eq4(result["controls"], frozen),
    }


def _report_check(result: Mapping[str, Any]) -> int:
    """EQ-5: one line per criterion, then the verdict as the last line; the exit status."""
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))["trial"]
    found = check(result, frozen, load_corpus())
    for criterion, misses in found.items():
        print(f"{criterion} {'FAIL ' + '; '.join(misses) if misses else 'PASS'}")
    failed = any(found.values())
    print(f"equivalence check: {'FAIL' if failed else 'PASS'}")
    return 1 if failed else 0


def _head() -> str:
    import subprocess

    found = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    return found.stdout.strip() or "unknown"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case", action="append", default=[], help="a revision id (repeatable)")
    parser.add_argument("--write", action="store_true", help=f"write {RESULT.name}")
    parser.add_argument(
        "--summary",
        action="store_true",
        help=f"print the trial's summary of the written {RESULT.name} (runs nothing)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="judge a full live run by EQ-1 to EQ-5; exit 1 on any miss",
    )
    args = parser.parse_args(argv)
    if args.check and (args.case or args.write or args.summary):
        parser.error("--check judges a full run: not with --case, --write or --summary")
    if args.summary:
        frozen = json.loads(FROZEN.read_text(encoding="utf-8"))["trial"]
        text = RESULT.read_text(encoding="utf-8")
        for line in summary(text, frozen, load_corpus(), _head()):
            print(line)
        return 0
    result = run_all(args.case)
    for item in result["pending"]:
        print(f"{item['revision_id']}: {item['status']}: {item['reason']}")
    for rid, entry in result["cases"].items():
        if "skipped" in entry:
            print(f"{rid}: skipped ({entry['skipped']})")
            continue
        one, two = entry["step1"], entry["step2"]
        print(
            f"{rid}: step1 {'equivalent' if one['equivalent'] else 'not_equivalent'} "
            f"{one['verdicts']} {one.get('max_ratio', one['refusals'])}; step2 "
            f"{'equivalent' if two['equivalent'] else 'not_equivalent'} {two['refusals'] or ''}"
        )
    print(f"controls {result['controls']}")
    print(f"SUMMARY counts {result['counts']}")
    if args.write:
        RESULT.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return _report_check(result) if args.check else 0


if __name__ == "__main__":
    raise SystemExit(main())
