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
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import pytest

HERE: Final = Path(__file__).resolve().parent
EXT: Final = HERE / "bnd_ext"
for _path in (EXT, HERE, HERE.parent):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from compose_support import indexed  # noqa: E402
from t4_methods import IG_ID, M1_ID, M2_ID  # noqa: E402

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


def _descriptor(ident: str = IG_ID, attribute: str = "METHOD") -> dict[str, Any]:
    document = copy.deepcopy(dict(default_registry().resolve("property_method", PR).document))
    document["id"] = ident
    document["title"] = f"Property method {ident} (test only: cubic.pr-v1's ideal-gas form)"
    document["implementation"] = {
        "modules": ["t4_methods.py"],
        "factory": {"module": "t4_methods", "attribute": attribute, "key": None},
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
            "descriptors": [
                _descriptor(),
                _descriptor(M1_ID, "METHOD_M1"),
                _descriptor(M2_ID, "METHOD_M2"),
            ],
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


def _feed(
    ident: str,
    connection: str,
    amounts: tuple[float, ...] = N,
    *,
    components: list[tuple[str, str]] | None = None,
    state: tuple[float, float] = (T_FEED, P_FEED),
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    parameters = {
        "t_spec": _quantity("temperature", "K", state[0], [0, 0, 0, 1, 0, 0, 0]),
        "p_spec": _quantity("pressure", "Pa", state[1], [-1, 1, -2, 0, 0, 0, 0]),
    }
    rows = [
        _spec(
            f"n_{connection}_{c}",
            {"variable": f"{connection}@{SUBSTREAM}~n[{c}]"},
            "molar_flow",
            "mol/s",
            n,
        )
        for (c, _), n in zip(components or records(), amounts, strict=True)
    ]
    return _instance(ident, "std.feed", "feed", parameters), rows


def _heater(ident: str) -> dict[str, Any]:
    pressure_drop = _quantity("pressure", "Pa", 0.0, [-1, 1, -2, 0, 0, 0, 0])
    return _instance(ident, "std.heater", "heater", {"pressure_drop": pressure_drop})


def _t_out(ident: str, stream: str, value: float) -> dict[str, Any]:
    target = {"derived": "T", "version": "1.0.0", "stream": stream}
    return _spec(ident, target, "temperature", "K", value)


def revision_p(disjoint: bool = False) -> dict[str, Any]:
    """P, or P' with `disjoint` (module docstring)."""
    feed, amounts = _feed("F", "S1")
    instances = [feed, _heater("H1"), _instance("K", "std.sink", "product_sink", {})]
    connections = [_connection("S1", "F", "H1"), _connection("S2", "H1", "K")]
    specifications = [*amounts, _t_out("T_out", "S2", T_OUT)]
    overrides: list[dict[str, str]] = []
    if disjoint:
        feed_g, amounts_g = _feed("G", "S3")
        instances += [feed_g, _instance("L", "std.sink", "product_sink", {})]
        connections.append(_connection("S3", "G", "L"))
        specifications += amounts_g
        overrides = [{"instance": "G", "method_set": IG_ID}, {"instance": "L", "method_set": IG_ID}]
    revision_id = "f4-bnd-p-prime" if disjoint else "f4-bnd-p"
    return _document(revision_id, instances, connections, specifications, overrides)


def _chain(feed: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The instances and connections of `feed` F -> c1 -> H1 -> c2 -> H2 -> c3 -> sink K."""
    sink = _instance("K", "std.sink", "product_sink", {})
    ends = (("c1", "F", "H1"), ("c2", "H1", "H2"), ("c3", "H2", "K"))
    return [feed, _heater("H1"), _heater("H2"), sink], [_connection(*end) for end in ends]


#: WO-B item 2's outlet temperatures of H1 and H2 (K).
T_H1, T_H2 = 320.0, 600.0


def revision_q(
    overrides: Mapping[str, str] | None = None, amounts: tuple[float, ...] = N
) -> dict[str, Any]:
    """WO-B item 2's Q: feed F (300 K, 5 MPa, `amounts`) -> c1 -> H1 (T mode, 320 K) -> c2 -> H2
    (T mode, 600 K) -> c3 -> sink K, default `cubic.pr-v1`, `overrides` by instance (default:
    `t4.ig-v1` on H2 and K, so c2 is the one boundary)."""
    assigned = {"H2": IG_ID, "K": IG_ID} if overrides is None else overrides
    feed, rows = _feed("F", "c1", amounts)
    instances, connections = _chain(feed)
    specifications = [*rows, _t_out("T_H1", "c2", T_H1), _t_out("T_H2", "c3", T_H2)]
    listed = [{"instance": i, "method_set": m} for i, m in assigned.items()]
    return _document("f4-bnd-q", instances, connections, specifications, listed)


def _document(
    revision_id: str,
    instances: list[dict[str, Any]],
    connections: list[dict[str, Any]],
    specifications: list[dict[str, Any]],
    overrides: list[dict[str, str]],
    *,
    components: list[tuple[str, str]] | None = None,
    default: str = PR,
) -> dict[str, Any]:
    rows = components or records()
    ids = [c for c, _ in rows]
    return {
        "schema_version": 2,
        "revision_id": revision_id,
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": sha} for c, sha in rows],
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
        "property_methods": {"default": default, "overrides": overrides},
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


# -- WO-B items 6 and 7: Q2.A9 (a)'s run half on the synthetic X --------------------------------

#: The provenance of every X datum (D8: origin `synthetic`).
_SYNTHETIC: Final = {"derivation": "direct", "origin": ["synthetic"], "source": "test.f4-bnd"}


def _datum(meaning: str, kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "kind": kind,
        "meaning": meaning,
        "provenance": _SYNTHETIC,
        "unit": unit,
        "value": value,
    }


def _constant(prop: str, kind: str, unit: str, value: float) -> dict[str, Any]:
    meaning = f"{prop} of the synthetic X (F4-BND D8)"
    return {"form": "constant", "property": prop, **_datum(meaning, kind, unit, value)}


def x_record(store: Any, h_ig: float | None = None) -> str:
    """D8's synthetic X (one component, no InChIKey, M = 0.1 kg/mol, formation only in `l`:
    Δf h° = −1.0e5 J/mol, s° = 150.0 J/(mol K); no bridge datum; PR entries T_c = 600 K,
    P_c = 3.0e6 Pa, ω = 0.3, c_p/R = 150.0/R), built on `m01`'s argon record's layout and
    registered in `store`'s project store; its SHA. With `h_ig` (J/mol) the record also has a
    formation entry in `ig` (s° = 250.0 J/(mol K)): the datum an ig-only method bridges by."""
    from openflowsheet.records.identity import identify  # noqa: PLC0415

    record = copy.deepcopy(dict(store.record(records()[3][1])))
    record.pop("legacy")
    cp = {"b0": 150.0 / 8.31446261815324, "b1": 0, "b2": 0, "b3": 0, "b4": 0}
    formation = {
        "phase": "l",
        "h": _datum("Δf h° of the synthetic X in l", "molar_enthalpy", "J/mol", -1.0e5),
        "s": _datum("s° of the synthetic X in l", "molar_entropy", "J/(mol K)", 150.0),
    }
    formations = [formation]
    if h_ig is not None:
        h = _datum("Δf h° of the synthetic X in ig", "molar_enthalpy", "J/mol", h_ig)
        s = _datum("s° of the synthetic X in ig", "molar_entropy", "J/(mol K)", 250.0)
        formations.append({"phase": "ig", "h": h, "s": s})
    record.update(
        id="X",
        name="synthetic X",
        synthetic=True,
        anchor_phase="l",
        identifiers={},
        elements=None,
        elemental_verification="NOT_APPLICABLE",
        sources={"test.f4-bnd": {"citation": "F4-BND design note D8 (test only)", "version": "1"}},
        molar_mass=_datum("Molar mass of the synthetic X", "molar_mass", "kg/mol", 0.1),
        entries=[
            _constant("acentric_factor", "dimensionless", "1", 0.3),
            _constant("critical_pressure", "pressure", "Pa", 3.0e6),
            _constant("critical_temperature", "temperature", "K", 600.0),
            {
                "coefficients": cp,
                "form": "cp_ig_poly4_theta",
                "phase": "ig",
                "property": "ideal_gas_cp",
                "provenance": _SYNTHETIC,
                "validity": {"T": [200, 1000]},
            },
        ],
        formation=formations,
    )
    outcome = identify(record)
    assert outcome.errors == (), outcome.errors
    sha: str = store.register(outcome, principal="tester").record_sha256
    return sha


def revision_r(sha: str, disjoint: str | None = None) -> dict[str, Any]:
    """WO-B item 6's R1 on X (`sha`): feed F (1.0 mol/s, 350 K, 1e5 Pa) -> heater H (T mode,
    400 K) -> sink K, default `t4.m1-v1`; with `disjoint` a method id, R1 plus feed G (1.0 mol/s,
    400 K, 1e5 Pa) -> sink L, both overridden to that method (R2: `t4.m2-v1`, R3: `t4.ig-v1`)."""
    x = [("X", sha)]
    feed, rows = _feed("F", "S1", (1.0,), components=x, state=(350.0, 1.0e5))
    instances = [feed, _heater("H"), _instance("K", "std.sink", "product_sink", {})]
    connections = [_connection("S1", "F", "H"), _connection("S2", "H", "K")]
    specifications = [*rows, _t_out("T_H", "S2", 400.0)]
    overrides: list[dict[str, str]] = []
    if disjoint is not None:
        feed_g, rows_g = _feed("G", "S3", (1.0,), components=x, state=(400.0, 1.0e5))
        instances += [feed_g, _instance("L", "std.sink", "product_sink", {})]
        connections.append(_connection("S3", "G", "L"))
        specifications += rows_g
        overrides = [{"instance": i, "method_set": disjoint} for i in ("G", "L")]
    return _document(
        "f4-bnd-r", instances, connections, specifications, overrides, components=x, default=M1_ID
    )


def revision_s(sha: str) -> dict[str, Any]:
    """Review F4 S-2's S on X (`sha`): feed F (1.0 mol/s, 600 K, 1e5 Pa) -> c1 -> H1 (T mode,
    700 K) -> c2 -> H2 (T mode, 800 K) -> c3 -> sink K, default `t4.m1-v1`, H2 and K overridden to
    `t4.ig-v1`, which reaches X's `l` anchor by the bridge l -> ig."""
    x = [("X", sha)]
    feed, rows = _feed("F", "c1", (1.0,), components=x, state=(600.0, 1.0e5))
    instances, connections = _chain(feed)
    specifications = [*rows, _t_out("T_H1", "c2", 700.0), _t_out("T_H2", "c3", 800.0)]
    overrides = [{"instance": i, "method_set": IG_ID} for i in ("H2", "K")]
    return _document(
        "f4-bnd-s", instances, connections, specifications, overrides, components=x, default=M1_ID
    )


def water() -> list[tuple[str, str]]:
    """`s07`'s water record, (id, SHA)."""
    rows = indexed("benchmarks/s07/components.yaml")
    return [(r["id"], r["sha256"]) for r in rows if r["id"] == "H2O"]


def revision_w(overrides: Mapping[str, str], default: str) -> dict[str, Any]:
    """Q's flowsheet on `s07`'s water: feed (1.0 mol/s, 300 K, 1e5 Pa) -> 350 K -> 500 K."""
    feed, rows = _feed("F", "c1", (1.0,), components=water(), state=(300.0, 1.0e5))
    instances, connections = _chain(feed)
    specifications = [*rows, _t_out("T_H1", "c2", 350.0), _t_out("T_H2", "c3", 500.0)]
    listed = [{"instance": i, "method_set": m} for i, m in overrides.items()]
    return _document(
        "f4-bnd-w",
        instances,
        connections,
        specifications,
        listed,
        components=water(),
        default=default,
    )
