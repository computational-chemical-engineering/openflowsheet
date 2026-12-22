"""F4-BND (design note §6, WO-A): the `t4` extension registry and the run-level revisions.

`registry()` is the built-in registry plus the extension package `t4` (`bnd_ext/t4_methods.py`),
whose `t4.ig-v1` descriptor is `cubic.pr-v1`'s document with the id and the factory changed, so
the units that admit `cubic.pr-v1` admit it. `serve(registry, monkeypatch)` hands it to the route,
to admission and to `default_registry` (as `tests/w3/test_w3s1_notice.py` does).

`revision_p(disjoint)` is WO-A item 4's revision P on `m01`'s five records: feed F (300 K, 5 MPa,
n = (0.3, 0.1, 0.05, 0.01, 0.2) mol/s in record order H2, N2, NH3, Ar, CH4) -> heater H1 (T mode,
320 K) -> sink K, default `cubic.pr-v1`; with `disjoint` it is P': P plus feed G (same state) ->
sink L, both overridden to `t4.ig-v1`."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any, Final

import pytest

HERE: Final = Path(__file__).resolve().parent
EXT: Final = HERE / "bnd_ext"
for _path in (EXT, HERE, HERE.parent):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from compose_support import indexed  # noqa: E402
from t4_methods import IG_ID  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.registry import (  # noqa: E402
    ExtensionPackage,
    Registry,
    default_registry,
    discovery,
)
from openflowsheet.units_v2 import binding as unit_binding  # noqa: E402

PR: Final = "cubic.pr-v1"
M01: Final = "benchmarks/m01/components.yaml"
SUBSTREAM: Final = "mixed"
DEFINITION: Final = "gas"
N: Final = (0.3, 0.1, 0.05, 0.01, 0.2)
T_FEED, P_FEED, T_OUT = 300.0, 5.0e6, 320.0


def records() -> list[tuple[str, str]]:
    """`m01`'s five component records, (id, SHA) in record order."""
    rows = sorted(
        (r for r in indexed(M01) if r["record_type"] == "component"), key=lambda r: r["position"]
    )
    return [(r["id"], r["sha256"]) for r in rows]


def _descriptor() -> dict[str, Any]:
    document = copy.deepcopy(dict(default_registry().resolve("property_method", PR).document))
    document["id"] = IG_ID
    document["title"] = "Property method t4.ig-v1 (test only: cubic.pr-v1's ideal-gas form)"
    document["implementation"] = {
        "modules": ["t4_methods.py"],
        "factory": {"module": "t4_methods", "attribute": "METHOD", "key": None},
    }
    return document


def registry() -> Registry:
    package = ExtensionPackage(
        distribution="t4-dist",
        distribution_version="1.0.0",
        entry_point="t4",
        import_root=EXT,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "t4",
            "descriptors": [_descriptor()],
        },
    )
    found = Registry.build(builtin_tables=discovery.builtin_tables(), packages=[package])
    assert found.quarantined == (), found.quarantined
    return found


def serve(found: Registry, monkeypatch: pytest.MonkeyPatch) -> None:
    """`found` served to the route, to admission and to `default_registry`."""
    import openflowsheet.registry as registry_module  # noqa: PLC0415

    monkeypatch.setattr(route, "default_registry", lambda: found)
    monkeypatch.setattr(unit_binding, "_registry", lambda _=None: found)
    monkeypatch.setattr(registry_module, "default_registry", lambda: found)


def _quantity(kind: str, unit: str, value: float, dimension: list[int]) -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": dimension,
        "meaning": "F4-BND WO-A item 4",
        "role": "fixed",
    }


def _instance(ident: str, model: str, role: str, parameters: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": ident,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": parameters,
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _connection(ident: str, source: str, target: str) -> dict[str, Any]:
    return {
        "id": ident,
        "kind": "material",
        "from": {"instance": source, "port": "outlet"},
        "to": {"instance": target, "port": "inlet"},
        "definition": DEFINITION,
    }


def _spec(ident: str, target: dict[str, Any], kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "id": ident,
        "target": target,
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-09},
        "role": "fixed",
        "provenance": "F4-BND WO-A item 4",
    }


def _feed(ident: str, connection: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    parameters = {
        "t_spec": _quantity("temperature", "K", T_FEED, [0, 0, 0, 1, 0, 0, 0]),
        "p_spec": _quantity("pressure", "Pa", P_FEED, [-1, 1, -2, 0, 0, 0, 0]),
    }
    amounts = [
        _spec(
            f"n_{connection}_{c}",
            {"variable": f"{connection}@{SUBSTREAM}~n[{c}]"},
            "molar_flow",
            "mol/s",
            n,
        )
        for (c, _), n in zip(records(), N, strict=True)
    ]
    return _instance(ident, "std.feed", "feed", parameters), amounts


def revision_p(disjoint: bool = False) -> dict[str, Any]:
    """P, or P' with `disjoint` (module docstring)."""
    feed, amounts = _feed("F", "S1")
    heater = _instance(
        "H1",
        "std.heater",
        "heater",
        {"pressure_drop": _quantity("pressure", "Pa", 0.0, [-1, 1, -2, 0, 0, 0, 0])},
    )
    target = {"derived": "T", "version": "1.0.0", "stream": "S2"}
    instances = [feed, heater, _instance("K", "std.sink", "product_sink", {})]
    connections = [_connection("S1", "F", "H1"), _connection("S2", "H1", "K")]
    specifications = [*amounts, _spec("T_out", target, "temperature", "K", T_OUT)]
    overrides: list[dict[str, str]] = []
    if disjoint:
        feed_g, amounts_g = _feed("G", "S3")
        instances += [feed_g, _instance("L", "std.sink", "product_sink", {})]
        connections.append(_connection("S3", "G", "L"))
        specifications += amounts_g
        overrides = [{"instance": "G", "method_set": IG_ID}, {"instance": "L", "method_set": IG_ID}]
    ids = [c for c, _ in records()]
    return {
        "schema_version": 2,
        "revision_id": "f4-bnd-p-prime" if disjoint else "f4-bnd-p",
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": sha} for c, sha in records()],
            "parameter_sets": [],
        },
        "materials": {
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
                            "components": ids,
                            "conserved_basis": {"preset": "true"},
                            "grids": [],
                            "attributes": [],
                        }
                    ],
                }
            ],
        },
        "reaction_sets": [],
        "property_methods": {"default": PR, "overrides": overrides},
        "instances": instances,
        "connections": connections,
        "specifications": specifications,
        "sections": {},
        "provenance": {
            "actor": "F4-WO4c",
            "operation": "create",
            "timestamp": "2026-12-22T00:00:00Z",
        },
    }
