"""Flowsheet documents with one reactor on the X13 records, solved through the v2 route: feeds
`F1`, `F2`, ... -> the reactor `R` -> the sink, outlet connection `S`."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

from openflowsheet.application import v2_compiled_run
from openflowsheet.application.v2_compiled_run import (
    V2CompiledRun,
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.units_v2.compile import CompileRefusedError

ROOT: Final = Path(__file__).resolve().parents[2]
UNIT: Final = "R"
SUBSTREAM: Final = "fluid"
#: The committed records by file path and component id.
_INDEX: Final = {
    entry["path"]: {
        r["id"]: r["sha256"] for r in entry["records"] if r["record_type"] == "component"
    }
    for entry in json.loads(
        (ROOT / "src/openflowsheet/records/legacy_index.json").read_text("utf-8")
    )["files"]
}
X13: Final = "benchmarks/x13/components.yaml"
SHIFT: Final = {"CO": -1, "H2O": -1, "CO2": 1, "H2": 1}
_DIMENSIONS: Final = {
    "temperature": [0, 0, 0, 1, 0, 0, 0],
    "pressure": [-1, 1, -2, 0, 0, 0, 0],
    "volume": [3, 0, 0, 0, 0, 0, 0],
    "dimensionless": [0] * 7,
    "molar_flow": [0, 0, -1, 0, 1, 0, 0],
    "volumetric_reaction_rate": [-3, 0, -1, 0, 1, 0, 0],
    "molar_enthalpy": [2, 1, -2, 0, -1, 0, 0],
}


def quantity(kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": _DIMENSIONS[kind],
        "meaning": kind,
        "role": "fixed",
    }


def instance(name: str, model: str, role: str, parameters: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": name,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def specification(
    name: str, target: Mapping[str, Any], kind: str, unit: str, value: float
) -> dict[str, Any]:
    return {
        "id": name,
        "target": dict(target),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "X13-spec section 6",
    }


def _connection(name: str, source: str, target: str) -> dict[str, Any]:
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": source, "port": "outlet"},
        "to": {"instance": target, "port": "inlet"},
        "definition": "fluid",
    }


def document(
    model: str,
    species: Sequence[str],
    feeds: Sequence[tuple[Mapping[str, float], float]],
    pressure: float,
    *,
    temperature: float | None = None,
    duty: float = 0.0,
    reactions: Mapping[str, Mapping[str, int | tuple[int, int]]] | None = None,
    kinetics: Mapping[str, Any] | None = None,
    parameters: Mapping[str, Any] | None = None,
    method: str = "cubic.pr-v1",
    records: str = X13,
) -> dict[str, Any]:
    """The revision: each of `feeds` is (amounts in mol/s, T in K); the outlet's `temperature` is
    specified, or else the `duty`."""
    instances, connections, specifications = [], [], []
    for k, (amounts, t) in enumerate(feeds, 1):
        given = {
            "t_spec": quantity("temperature", "K", t),
            "p_spec": quantity("pressure", "Pa", pressure),
        }
        instances.append(instance(f"f{k}", "std.feed", "feed", given))
        connections.append(_connection(f"F{k}", f"f{k}", UNIT))
        specifications += [
            specification(
                f"n_{k}_{c}", {"variable": f"F{k}@{SUBSTREAM}~n[{c}]"}, "molar_flow", "mol/s",
                float(amounts.get(c, 0.0)),
            )
            for c in species
        ]  # fmt: skip
    reactor = instance(
        UNIT, model, "reactor",
        {"p_spec": quantity("pressure", "Pa", pressure), **(parameters or {})},
    )  # fmt: skip
    sets = []
    if reactions is not None:
        reactor["references"] = ["rs"]
        listed = [
            {
                "id": r,
                "stoichiometry": {
                    c: list(v) if isinstance(v, tuple) else [v, 1] for c, v in nu.items()
                },
                "scope": [SUBSTREAM],
            }
            for r, nu in reactions.items()
        ]
        sets = [{"id": "rs", "reactions": listed}]
        if kinetics is not None:
            sets[0]["kinetics"] = dict(kinetics)  # type: ignore[assignment]
    if temperature is not None:
        target = {"derived": "T", "version": "1.0.0", "stream": "S"}
        specifications.append(specification("t_out", target, "temperature", "K", temperature))
    else:
        target = {"variable": f"{UNIT}~Q[duty]"}
        specifications.append(specification("q", target, "heat_rate", "W", duty))
    fluid = {
        "id": SUBSTREAM,
        "kind": "mixed",
        "components": list(species),
        "conserved_basis": {"preset": "true"},
        "grids": [],
        "attributes": [],
    }
    return {
        "schema_version": 2,
        "revision_id": "x13",
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": _INDEX[records][c]} for c in species],
            "parameter_sets": [],
        },
        "materials": {
            "thermal_coordinate": "h_mass",
            "definitions": [
                {
                    "id": "fluid",
                    "template": "mat-v1",
                    "thermal_coordinate": "h_mass",
                    "substreams": [fluid],
                }
            ],
        },
        "reaction_sets": sets,
        "property_methods": {"default": method, "overrides": []},
        "instances": [*instances, reactor, instance("product", "std.sink", "product_sink", {})],
        "connections": [*connections, _connection("S", UNIT, "product")],
        "specifications": specifications,
        "sections": {},
        "provenance": {
            "actor": "X13",
            "operation": "create",
            "timestamp": "2026-12-25T00:00:00Z",
        },
    }


def rate(
    k_ref: float,
    t_ref: float,
    e_a: float,
    orders: Mapping[str, float],
    reversible: bool = False,
) -> dict[str, Any]:
    """One reaction's member of a `power_law` body, in SI."""
    return {
        "k_ref": quantity("volumetric_reaction_rate", "mol/(m3 s)", k_ref),
        "T_ref": quantity("temperature", "K", t_ref),
        "E_a": quantity("molar_enthalpy", "J/mol", e_a),
        "orders": dict(orders),
        "reversible": reversible,
    }


def power_law(
    rates: Mapping[str, Mapping[str, Any]], driving: str = "partial_pressure"
) -> dict[str, Any]:
    """The `kinetics` object of a set with these `rates`."""
    listed = {r: dict(found) for r, found in rates.items()}
    return {"kind": "power_law", "version": "1.0.0", "driving": driving, "rates": listed}


def run(revision: Mapping[str, Any]) -> V2CompiledRun:
    return run_v2_compiled(
        revision,
        StoreStack(RecordStore.in_memory(), LegacyStore(available_records)),
        F6_COMPILED_V1,
    )


def refusals(revision: Mapping[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """The typed refusals the service answers, as (code, parameters)."""
    try:
        run(revision)
    except (CompileRefusedError, V2RunRefusedError) as refused:
        return [(coded.code, dict(coded.params)) for coded in refused.refusals]
    raise AssertionError("not refused")


def failing(found: V2CompiledRun) -> list[tuple[str, str | None]]:
    """The checks of the certificate that do not pass, with their reasons."""
    return [
        (c.id, c.reason)
        for c in found.certificate.checks
        if c.result not in ("pass", "not_applicable")
    ]


def outlet(found: V2CompiledRun) -> dict[str, float]:
    state, prefix = found.state(), f"S@{SUBSTREAM}~n["
    return {v[len(prefix) : -1]: a for v, a in state.items() if v.startswith(prefix)}


def failed_solves(monkeypatch: Any, count: int) -> None:
    """The first `count` solves of a run end as failed, whatever rounding makes of them."""
    solve, made = v2_compiled_run._solved_from, []

    def solved(problem: Any, start: Any) -> Any:
        if len(made) < count:
            made.append(made[0] if made else replace(solve(problem, start), outcome="STAGNATION"))
            return made[-1]
        return solve(problem, start)

    monkeypatch.setattr(v2_compiled_run, "_solved_from", solved)
