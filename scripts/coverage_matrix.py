"""F6-WO2, F6-W5b6a (ADR 0065 D16): the coverage matrix, its verdict table and its generated cases.

    python scripts/coverage_matrix.py --write   # writes benchmarks/f6/coverage-matrix.json
    python scripts/coverage_matrix.py --check   # regenerates it in memory and compares

Each prints one summary line, writes every row to the log (`--log`, default
`<tmpdir>/coverage-matrix.log`) and exits 0 only on success.

**Axes** (D16): every registered v2 `unit_model` (payload `manifest_format`
`openflowsheet-unit-manifest-v2`) with `execution.class: native` × every registered
`property_method` × the definitions the unit accepts among D16's two, `nTP-v1` and the template
`mat-v1`: those a `conn:` token of its `requires` (unit-level or a side's) names, both when it
names none (build decision WO2-3). The registry is the built-in one
(`Registry.build(builtin_tables=discovery.builtin_tables())`, E-F1-5's: no installed extension
enters a committed table). Rows are sorted by (unit id, unit version, method id, method version,
definition).

**Verdict** of a triple: D5's per-side admission (`units_v2.admission.admit_sides`) with every
side bound to (method, definition): in 0.6 every side of an instance takes the default method set
(D5). A row holds `admitted` and the refusal `{code, params}`; notices are left out (they move with
evidence and stability, not with admission).

**Cases** (D16; F6-W5b6a): each admitted triple runs its generated case (`case_revision`): the
feed(s) at the state of the method's entry in `benchmarks/f6/coverage-bases.yaml` that the unit's
`coverage.feed` names -> the unit (instance `unit`, its `coverage` parameters and
specifications) -> sink(s), through `run_v2_compiled` under FB-04's policy `F6-compiled-v1`. A
row's `case` holds the outcome's stable members: `status` (the certificate's
`verification_status`, or `refused` with the typed refusal, `error` with the exception, `missing`
with the reason: no `coverage` block, no bases entry, no such state), the solve `outcome`, the
number of `attempts` and the `failing` check ids. The log adds per case the worst residual check
against its tolerance and the energy check's value and tolerance (E-F6-19); `null` for a refused
triple. The table is `-v2` (rows gained `case`).

**Check:** the committed table equals the regenerated one; every refusal carries a catalogued
code (D16: "CI fails ... on an untyped refusal"); every admitted case is `VERIFIED` (a missing
bases entry or state is a failure, never a skip; no exception list); every bases state's phase set
re-measured by the method's own TP flash (`measure`) equals the recorded one. The summary line
names each problem, the misses by triple. D2's rule (`coverage` required at `implemented`) is
checked here too (`uncovered`).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
TABLE: Final = ROOT / "benchmarks" / "f6" / "coverage-matrix.json"
TABLE_FORMAT: Final = "openflowsheet-coverage-matrix-v2"
BASES: Final = ROOT / "benchmarks" / "f6" / "coverage-bases.yaml"
BASES_FORMAT: Final = "openflowsheet-coverage-bases-v1"
#: D16's named feed states.
STATES: Final = ("liquid", "vapour", "two_phase", "supercritical")
#: The case's header (convention, sections, provenance) is FB-04's revision's.
TEMPLATE: Final = ROOT / "benchmarks" / "f5" / "fb04" / "revision.json"
#: The case's names: the unit's instance (which `coverage.specifications` targets name), the one
#: `mat-v1` definition and its one `mixed` substream.
UNIT: Final = "unit"
DEFINITION_ID: Final = "mat"
SUBSTREAM: Final = "mixed"
FEED: Final = "std.feed"
SINK: Final = "std.sink"
VERIFIED: Final = "VERIFIED"
#: D16's definition axis: the legacy definition and the material template.
DEFINITIONS: Final = ("nTP-v1", "mat-v1")
NATIVE: Final = "native"


def _v2_native(unit: Any) -> bool:
    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    payload = unit.payload
    return bool(
        payload.get("manifest_format") == MANIFEST_FORMAT
        and payload.get("execution", {}).get("class") == NATIVE
    )


def accepted_definitions(unit: Any) -> tuple[str, ...]:
    """The definitions of `DEFINITIONS` a `conn:` token of the unit's `requires` (unit-level or a
    side's) names; all of them when it names none."""
    clauses = [
        *unit.requires,
        *(c for side in unit.payload.get("sides", ()) for c in side["requires"]),
    ]
    named = {
        token.split(":")[1] for clause in clauses for token in clause if token.startswith("conn:")
    }
    found = tuple(name for name in DEFINITIONS if name in named)
    return found if named else DEFINITIONS


def verdict_rows(registry: Any) -> list[dict[str, Any]]:
    """Every (unit, method, definition) verdict on the axes, sorted."""
    from openflowsheet.units_v2.admission import admit_sides, side_ids

    units = [unit for unit in registry.descriptors(("unit_model",)) if _v2_native(unit)]
    methods = registry.descriptors(("property_method",))
    definitions = {
        entry.id: entry
        for entry in registry.descriptors(("connection_definition",))
        if entry.id in DEFINITIONS
    }
    rows = []
    for unit in units:
        for method in methods:
            for name in accepted_definitions(unit):
                definition = definitions[name]
                verdict = admit_sides(unit, {side: (method, definition) for side in side_ids(unit)})
                rows.append(
                    {
                        "unit": unit.id,
                        "unit_version": unit.version,
                        "method": method.id,
                        "method_version": method.version,
                        "definition": name,
                        "admitted": verdict.admitted,
                        "refusal": None
                        if verdict.refusal is None
                        else verdict.refusal.as_document(),
                    }
                )
    return rows


# -- the generated cases (D16; F6-W5b6a) --


def load_bases(path: Path = BASES) -> dict[str, Any]:
    """The bases file's method entries by method id (`{}` when the file is missing: every admitted
    triple then fails as missing)."""
    import yaml

    if not path.is_file():
        return {}
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if document.get("bases_format") != BASES_FORMAT:
        raise ValueError(f"{path}: bases_format {document.get('bases_format')!r}")
    return dict(document["methods"])


def _store() -> Any:
    """A fresh stack: an empty in-memory project store over the committed legacy records."""
    from openflowsheet.records.importers.legacy import available_records
    from openflowsheet.records.stack import LegacyStore, StoreStack
    from openflowsheet.records.store import RecordStore

    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records))


def _quantity(kind: str, unit: str, value: float, meaning: str) -> dict[str, Any]:
    from openflowsheet.units import dimension_of

    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": list(dimension_of(kind)),
        "meaning": meaning,
        "role": "fixed",
    }


def _instance(name: str, unit: Any, parameters: Mapping[str, Any]) -> dict[str, Any]:
    roles = unit.payload.get("semantic_roles") or ["other"]
    return {
        "id": name,
        "model": {"id": unit.id, "version": unit.version, "artifact_ref": None},
        "semantic_role": roles[0],
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _slots(unit: Any, direction: str) -> list[str]:
    """The unit's material ports of `direction`, one entry per connection the case makes: a port
    of multiplicity `many` takes two (DECISION F6-W5b6a-3)."""
    found = []
    for port in unit.payload["ports"]:
        if port["kind"] == "material" and port["direction"] == direction:
            multiplicity = port["multiplicity"]
            found.extend([port["name"]] * (2 if multiplicity == "many" else int(multiplicity)))
    return found


def _state_parameters(state: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "t_spec": _quantity("temperature", "K", float(state["T"]), "coverage feed T"),
        "p_spec": _quantity("pressure", "Pa", float(state["P"]), "coverage feed P"),
    }


def _instantiated(name: str, kind: str, given: Mapping[str, Any], state: Mapping[str, Any]) -> Any:
    """A coverage parameter's quantity. A ratio `{value: r, unit: "1", of: "feed.P"}` is r times the
    pressure of the method's own feed state (ADR 0065 D16; LINE07-X08 round 3, ruling 3)."""
    if "of" in given:
        if given["of"] != "feed.P":
            raise ValueError(f"coverage {name}: unknown ratio base {given['of']!r}")
        return _quantity(kind, "Pa", float(given["value"]) * float(state["P"]), f"coverage {name}")
    return _quantity(kind, given["unit"], float(given["value"]), f"coverage {name}")


def case_revision(unit: Any, method: Any, entry: Mapping[str, Any]) -> dict[str, Any]:
    """D16's case of (unit, method, `mat-v1`): feed(s) at the bases entry's state named by the
    unit's `coverage.feed` -> the unit (instance `unit`, its `coverage` parameters and
    specifications) -> sink(s), as a v2 revision on FB-04's header (DECISION F6-W5b6a-3)."""
    from openflowsheet.registry import default_registry

    coverage = unit.payload["coverage"]
    state = entry["states"][coverage["feed"]]
    kinds = {p["name"]: p["quantity_kind"] for p in unit.payload["parameters"]}
    parameters = {
        name: given
        if isinstance(given, str)  # a choice parameter's string, as given (X08 ruling 6)
        else _instantiated(name, kinds[name], given, state)
        for name, given in coverage["parameters"].items()
    }
    feed_unit = default_registry().resolve("unit_model", FEED)
    sink_unit = default_registry().resolve("unit_model", SINK)
    inlets, outlets = _slots(unit, "inlet"), _slots(unit, "outlet")
    instances, connections, fed = [], [], []
    if not inlets:  # the unit is a feed: its T, P are the state's
        parameters = {**_state_parameters(state), **parameters}
    for index, port in enumerate(inlets, 1):
        instances.append(_instance(f"feed{index}", feed_unit, _state_parameters(state)))
        connections.append(_connection(f"F{index}", (f"feed{index}", "outlet"), (UNIT, port)))
        fed.append(f"F{index}")
    instances.append(_instance(UNIT, unit, parameters))
    for index, port in enumerate(outlets, 1):
        instances.append(_instance(f"sink{index}", sink_unit, {}))
        connections.append(_connection(f"O{index}", (UNIT, port), (f"sink{index}", "inlet")))
        if not inlets:
            fed.append(f"O{index}")
    components = [c["id"] for c in entry["components"]]
    total = float(entry["total_flow"])
    amounts = [
        {
            "id": f"n_{connection}_{c}",
            "target": {"variable": f"{connection}@{SUBSTREAM}~n[{c}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": total * float(z),
            "tolerance": {"absolute": 1e-9},
            "role": "fixed",
            "provenance": "coverage feed amounts (ADR 0065 D16)",
        }
        for connection in fed
        for c, z in zip(components, state["z"], strict=True)
    ]
    document = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document.update(
        revision_id=f"coverage-{unit.id}-{method.id}",
        convention=entry["convention"],
        component_set={
            "components": [{"id": c["id"], "record": c["record"]} for c in entry["components"]],
            "parameter_sets": list(entry["parameter_sets"]),
        },
        property_methods={"default": method.id, "overrides": []},
        instances=instances,
        connections=connections,
        specifications=[*amounts, *coverage["specifications"]],
    )
    document["materials"]["definitions"] = [
        {
            "id": DEFINITION_ID,
            "template": "mat-v1",
            "thermal_coordinate": document["materials"]["thermal_coordinate"],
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
    ]
    return document


def _connection(name: str, source: tuple[str, str], target: tuple[str, str]) -> dict[str, Any]:
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": DEFINITION_ID,
    }


def _coded(error: BaseException) -> Any:
    """The typed refusal an exception carries (`coded`, or a `V2RunRefusedError`'s first), or
    `None`."""
    refusals = getattr(error, "refusals", None)
    if refusals:
        return refusals[0]
    return getattr(error, "coded", None)


def run_case(unit: Any, method: Any, bases: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """The case of (unit, method) through `run_v2_compiled` under FB-04's policy: its table
    outcome and its log detail (residual, tolerance, energy-check margin; E-F6-19)."""
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    entry = bases.get(method.id)
    coverage = unit.payload.get("coverage")
    if coverage is None:
        return {"status": "missing", "reason": "no coverage block"}, ""
    if entry is None:
        return {"status": "missing", "reason": "no bases entry"}, ""
    if coverage["feed"] not in entry["states"]:
        return {"status": "missing", "reason": f"bases entry lacks state {coverage['feed']}"}, ""
    try:
        found = run_v2_compiled(case_revision(unit, method, entry), _store(), F6_COMPILED_V1)
    except ImportError as error:
        return {"status": "missing", "reason": f"{type(error).__name__}: {error}"}, ""
    except Exception as error:  # noqa: BLE001 - every failure is the case's outcome
        coded = _coded(error)
        if coded is not None:
            return {"status": "refused", "refusal": coded.as_document()}, ""
        return {"status": "error", "error": f"{type(error).__name__}: {error}"}, ""
    certificate = found.certificate.as_document()
    checks = certificate["checks"]
    outcome = {
        "status": certificate["verification_status"],
        "outcome": found.result.outcome,
        "attempts": len(found.result.attempts),
        "failing": sorted(c["id"] for c in checks if c["result"] == "fail"),
    }
    return outcome, _detail(checks)


def _detail(checks: Sequence[Mapping[str, Any]]) -> str:
    """The log's numbers of a run: the residual check with the largest |value|/tolerance and the
    energy check's value and tolerance."""
    ratios = [
        (abs(c["value"]) / c["tolerance"], c)
        for c in checks
        if c["category"] == "residual" and c["tolerance"] and c["value"] is not None
    ]
    parts = []
    if ratios:
        _, worst = max(ratios, key=lambda item: item[0])
        parts.append(f"residual {worst['id']} {worst['value']!r} tolerance {worst['tolerance']!r}")
    for check in checks:
        if check["category"] == "energy_check" and check["value"] is not None:
            parts.append(
                f"energy {check['id']} {check['value']!r} tolerance {check['tolerance']!r}"
            )
    return "; ".join(parts)


def _material_of(method: Any, entry: Mapping[str, Any]) -> Any:
    """The route's material of `method` over the bases entry's components."""
    from openflowsheet.application import v2_compiled_run as route
    from openflowsheet.material.scales import energy_scales
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.revision_v2 import parse

    document = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document.update(
        convention=entry["convention"],
        component_set={
            "components": [{"id": c["id"], "record": c["record"]} for c in entry["components"]],
            "parameter_sets": list(entry["parameter_sets"]),
        },
        property_methods={"default": method.id, "overrides": []},
    )
    document["materials"]["definitions"][0]["substreams"][0]["components"] = [
        c["id"] for c in entry["components"]
    ]
    return route._material(  # noqa: SLF001 - the route's own composition
        parse(document), _store(), energy_scales(F6_COMPILED_V1.as_document())
    )


def measure(method: Any, entry: Mapping[str, Any], name: str) -> list[str]:
    """The phase set the method's own TP flash gives the bases state `name` (DECISION
    F6-W5b6a-1): a delegating method's frozen-protocol flash (`LIQUID`, `VAPOR`, or both for
    `TWO_PHASE`), a native method's phase-service flash (its signature's labels)."""
    from openflowsheet.compiled import EvaluationContext
    from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
    from openflowsheet.material.state import StreamState
    from openflowsheet.methods.native import NativeProvider
    from openflowsheet.thermo import FlashRequest

    state = entry["states"][name]
    n = tuple(float(entry["total_flow"]) * float(z) for z in state["z"])
    t, p = float(state["T"]), float(state["P"])
    material = _material_of(method, entry)
    model, provider = material.fresh()
    if not isinstance(provider, NativeProvider):
        # The frozen protocol's context, as `compose` builds it for its own reads (PERF-5b, codex
        # PERF-5-RES): the method's id and the provider's data digest.
        context = EvaluationContext(method.id, provider.describe().data_sha256)
        found = provider.flash(
            FlashRequest(state=StreamState(n=n, temperature=t, pressure=p)), context
        )
        if found.status != "ok":
            return [f"{found.status}: {found.message}"]
        return (
            ["LIQUID", "VAPOR"] if found.phase_signature == "TWO_PHASE" else [found.phase_signature]
        )
    ids = tuple(f"m.n{i}" for i in range(len(n)))
    model.state_point(
        "m",
        StateInputs(ids, ("m.T", "m.P")),
        (("T", "temperature"), ("P", "pressure")),
        next(iter(material.substreams)),
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("T",)),
    )
    model.open("m", (*n, t, p))
    return list(model.signature("m") or ())


def table_document(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {"table_format": TABLE_FORMAT, "rows": [dict(row) for row in rows]}


def render(document: Mapping[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def untyped(rows: Iterable[Mapping[str, Any]], catalogued: Any) -> list[str]:
    """The rows refused without a catalogued code, as `unit/method/definition: <code>`."""
    found = []
    for row in rows:
        code = None if row["refusal"] is None else row["refusal"]["code"]
        if not row["admitted"] and (code is None or code not in catalogued):
            found.append(f"{row['unit']}/{row['method']}/{row['definition']}: {code}")
    return found


def _builtin_registry() -> Any:
    from openflowsheet.registry import Registry, discovery

    return Registry.build(builtin_tables=discovery.builtin_tables())


def _counts(registry: Any, rows: Sequence[Mapping[str, Any]]) -> str:
    units = sum(1 for unit in registry.descriptors(("unit_model",)) if _v2_native(unit))
    methods = len(registry.descriptors(("property_method",)))
    admitted = [row for row in rows if row["admitted"]]
    verified = sum(1 for row in admitted if row["case"]["status"] == VERIFIED)
    return (
        f"{len(rows)} triples ({units} v2 native units x {methods} methods x accepted definitions; "
        f"{len(admitted)} admitted, {verified} cases VERIFIED; {len(rows) - len(admitted)} refused)"
    )


def _log(
    path: Path,
    rows: Sequence[Mapping[str, Any]],
    details: Mapping[tuple[str, str, str], str],
    lines: Iterable[str],
) -> None:
    body = []
    for row in rows:
        key = (row["unit"], row["method"], row["definition"])
        head = (
            f"{row['unit']} {row['unit_version']} | {row['method']} {row['method_version']} | "
            f"{row['definition']} | "
        )
        if not row["admitted"]:
            body.append(head + json.dumps(row["refusal"], sort_keys=True))
            continue
        case = json.dumps(row["case"], sort_keys=True)
        body.append(
            head + f"admitted | case {case}" + (f" | {details[key]}" if details[key] else "")
        )
    path.write_text("\n".join([*body, *lines]) + "\n", encoding="utf-8")


def uncovered(registry: Any) -> list[str]:
    """ADR 0065 D2: the registered v2 `unit_model`s at `status` `implemented` or above without a
    `coverage` block, as `id version` (DECISION F6-W5b6a-5). The registry refuses such a unit
    since ruling LINE07-W5b6a-Q2 (a) (DECISION F6-W5b6b-4), so this finds none in a registry that
    builds; kept as the check's own statement of the rule."""
    from openflowsheet.registry.descriptor import STATUSES
    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    floor = STATUSES.index("implemented")
    return [
        f"{unit.id} {unit.version}"
        for unit in registry.descriptors(("unit_model",))
        if unit.payload.get("manifest_format") == MANIFEST_FORMAT
        and STATUSES.index(unit.status) >= floor
        and "coverage" not in unit.payload
    ]


def _bases_problems(registry: Any, bases: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """Each bases state re-measured (`measure`): the problems (a phase set that differs from the
    recorded one, a state outside `STATES`, a measurement that raises) and the log lines."""
    problems, lines = [], []
    for method_id, entry in sorted(bases.items()):
        method = registry.resolve("property_method", method_id)
        for name, state in entry["states"].items():
            if name not in STATES:
                problems.append(f"bases {method_id}: unknown state {name}")
                continue
            try:
                found = measure(method, entry, name)
            except Exception as error:  # noqa: BLE001 - a measurement that raises is a problem
                found = [f"{type(error).__name__}: {error}"]
            lines.append(f"bases {method_id} {name} T={state['T']!r} P={state['P']!r} -> {found}")
            if found != list(state["phase_set"]):
                problems.append(
                    f"bases {method_id} {name}: measured {found}, recorded {state['phase_set']}"
                )
    return problems, lines


def domain_problems(
    rows: Sequence[Mapping[str, Any]],
    units: Mapping[tuple[str, str], Any],
    methods: Mapping[tuple[str, str], Any],
    bases: Mapping[str, Any],
) -> tuple[list[str], list[str]]:
    """ADR 0065 D16 (LINE07-X08 round 3, ruling 3): every admitted triple's ratio coverage
    parameter (`{value: r, unit: "1", of: "feed.P"}`) puts r times the method's own feed state
    pressure inside the method's `describe().domain["P"]` (bounds inclusive, as `verify.checks`
    compares a state against the domain). The problems, one
    `coverage_parameter_out_of_domain(<unit>, <method>, <parameter>)` per violation, and one log
    line per ratio parameter checked, whether or not the triple constructs. A parameter in a
    pressure unit is a difference and is not checked, nor is a choice parameter (a string). A
    triple without a bases entry has no provider here, and one without its feed state has no
    pressure to judge (the case reports it `missing`); the latter's log line says so."""
    problems, lines = [], []
    for row in rows:
        if not row["admitted"]:
            continue
        unit = units[(row["unit"], row["unit_version"])]
        method = methods[(row["method"], row["method_version"])]
        entry = bases.get(method.id)
        coverage = unit.payload.get("coverage")
        if coverage is None or entry is None:
            continue
        ratios = {
            name: given
            for name, given in coverage["parameters"].items()
            if not isinstance(given, str) and "of" in given
        }
        if not ratios:
            continue
        kinds = {p["name"]: p["quantity_kind"] for p in unit.payload["parameters"]}
        state = entry["states"].get(coverage["feed"])
        for name, given in ratios.items():
            head = f"domain {row['unit']} {row['method']} {name}"
            if state is None:
                lines.append(f"{head}: no feed state {coverage['feed']} (case reports missing)")
                continue
            pascal = _instantiated(name, kinds[name], given, state)["value"]
            low, high = _material_of(method, entry).fresh()[1].describe().domain["P"]
            inside = low <= pascal <= high
            lines.append(
                f"{head}={given['value']!r} x {state['P']!r} = {pascal!r} Pa in [{low!r}, {high!r}]"
                f" -> {'inside' if inside else 'OUTSIDE'}"
            )
            if not inside:
                problems.append(
                    f"coverage_parameter_out_of_domain({row['unit']}, {row['method']}, {name})"
                )
    return problems, lines


def run(mode: str, log: Path, table: Path = TABLE, bases_path: Path = BASES) -> int:
    from openflowsheet.messages.catalogue import CATALOGUE

    registry = _builtin_registry()
    rows = verdict_rows(registry)
    bases = load_bases(bases_path)
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    details: dict[tuple[str, str, str], str] = {}
    misses = []
    for row in rows:
        row["case"] = None
        if row["admitted"]:
            unit = units[(row["unit"], row["unit_version"])]
            method = methods[(row["method"], row["method_version"])]
            row["case"], details[(row["unit"], row["method"], row["definition"])] = run_case(
                unit, method, bases
            )
            if row["case"]["status"] != VERIFIED:
                misses.append(f"{row['unit']}@{row['method']}")
    text = render(table_document(rows))
    problems = [f"untyped refusal {item}" for item in untyped(rows, CATALOGUE)]
    problems.extend(f"no coverage block at implemented: {item}" for item in uncovered(registry))
    bases_found, lines = _bases_problems(registry, bases)
    problems.extend(bases_found)
    domain_found, domain_lines = domain_problems(rows, units, methods, bases)
    problems.extend(domain_found)
    lines.extend(domain_lines)
    if misses:
        problems.append(f"{len(misses)} admitted cases not VERIFIED: {', '.join(misses)}")
    if mode == "write":
        table.parent.mkdir(parents=True, exist_ok=True)
        table.write_text(text, encoding="utf-8", newline="\n")
    elif not table.is_file():
        problems.append(f"{table.relative_to(ROOT)} is missing (run --write)")
    elif table.read_text(encoding="utf-8") != text:
        problems.append(f"{table.relative_to(ROOT)} differs from the regenerated table")
    _log(log, rows, details, [*lines, *problems])
    verdict = "FAIL" if problems else ("written" if mode == "write" else "clean")
    detail = f"; {len(problems)} problems: {' | '.join(problems)}" if problems else ""
    print(f"coverage_matrix --{mode}: {verdict}, {_counts(registry, rows)}{detail}; log {log}")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument(
        "--log", type=Path, default=Path(tempfile.gettempdir()) / "coverage-matrix.log"
    )
    arguments = parser.parse_args(argv)
    return run("write" if arguments.write else "check", arguments.log)


if __name__ == "__main__":
    sys.exit(main())
