"""F6-W5b1c task 3 (C3): the v2-compiled run route at C = 3 for unrouted units (finding
F6-W5b1-F5).

F6S.A1 FEED-1 and F6S.A5 VLV-2 as v2 revisions through `run_v2_compiled` on the sheet method
(`sheet_method.py`): the route's topology, start (`_start`, the generic `copy_inlet` rule,
DECISION F6-W5b1c-6), solve and certificate. The sheet method is test-only (ADR 0063's route
composes no SYN-001 method, finding A4-a), so the route's material (`_material`) and its layout
facts (`_facts`, M = 0.1 kg/mol) are the sheet's; the valve at C = 3 is W5b1's `SheetValve`
(DECISION F6-W5b1-3), given by the route's unit builder. Each run is `VERIFIED` and its ĥ and T
are bitwise the hand-assembled path's (`sheet_method.certified`). A revision whose unit declares a
routed outlet at C = 3 stays refused typed (W5b-5); the production valve at C = 3 runs (F5-WO2a).

Run with `-s` for the numbers.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import struct
from collections.abc import Mapping
from typing import Any, Final

import pytest
from sheet_method import (
    COMPONENTS,
    FACTS,
    ROOT,
    RUN_POLICY,
    SUBSTREAM,
    Sheet,
    certified,
    closed_state,
    fresh,
    ids,
    pins,
    solve_from,
    start,
)
from test_std_feed import P, T
from test_std_feed import _solved as solved_feed
from test_std_valve import CASES, SheetValve, run_valve

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.v2_compiled_run import V2RunRefusedError, run_v2_compiled
from openflowsheet.std.feed import Feed
from openflowsheet.std.sink import Sink

#: The sheet's lock (X08's, `sheet_method.fresh`), its components' records for the revision.
LOCK: Final = fresh()[0]._lock  # noqa: SLF001
RECORDS: Final = {c["id"]: c["record"] for c in LOCK.document["components"]}
METHOD_ID: Final = "test.syn001-elemental"


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _quantity(kind: str, unit: str, value: float, dimension: list[int]) -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": dimension,
        "meaning": f"sheet {kind}",
        "role": "fixed",
    }


TEMPERATURE: Final = [0, 0, 0, 1, 0, 0, 0]
PRESSURE: Final = [-1, 1, -2, 0, 0, 0, 0]


def _instance(name: str, model: str, parameters: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": name,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": {"sink": "product_sink"}.get(name, name),
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _connection(name: str, source: tuple[str, str], target: tuple[str, str]) -> dict[str, Any]:
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": "sheet",
    }


def _fixed(name: str, variable: str, kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "id": name,
        "target": {"variable": variable},
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "F6-W5b1c (sheet §4)",
    }


def revision(
    instances: list[dict[str, Any]],
    connections: list[dict[str, Any]],
    specifications: list[dict[str, Any]],
) -> dict[str, Any]:
    """A v2 revision on the sheet's components (one `mat-v1` `h_mass` definition `sheet`, one
    fluid substream holding W, H, HO), its units, connections and specifications."""
    base = copy.deepcopy(route_base())
    base["component_set"] = {
        "components": [{"id": c, "record": RECORDS[c]} for c in COMPONENTS],
        "parameter_sets": [],
    }
    # the method the sheet's materials are composed under (`sheet_method`, `routed_support`)
    base["property_methods"] = {"default": "cubic.pr-v1", "overrides": []}
    base["materials"]["definitions"] = [
        {
            "id": "sheet",
            "template": "mat-v1",
            "thermal_coordinate": "h_mass",
            "substreams": [
                {
                    "id": SUBSTREAM,
                    "kind": "mixed",
                    "components": list(COMPONENTS),
                    "conserved_basis": {"preset": "true"},
                    "grids": [],
                    "attributes": [],
                }
            ],
        }
    ]
    base.update(instances=instances, connections=connections, specifications=specifications)
    return base


def route_base() -> dict[str, Any]:
    """FB-04's revision, the template of the sheet's (its header, convention and sections)."""
    return json.loads((ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8"))


def _amounts(connection: str, n: tuple[float, ...]) -> list[dict[str, Any]]:
    return [
        _fixed(f"n_{connection}_{c}", f"{connection}@{SUBSTREAM}~n[{c}]", "molar_flow", "mol/s", a)
        for c, a in zip(COMPONENTS, n, strict=True)
    ]


def feed1() -> dict[str, Any]:
    """FEED-1: (1, 1, 1) mol/s at 300 K, P_r into a sink."""
    feed = _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", T, TEMPERATURE),
            "p_spec": _quantity("pressure", "Pa", P, PRESSURE),
        },
    )
    sink = _instance("sink", "std.sink", {})
    return revision(
        [feed, sink],
        [_connection("S1", ("feed", "outlet"), ("sink", "inlet"))],
        _amounts("S1", (1.0, 1.0, 1.0)),
    )


def _feed(t: float, p: float) -> dict[str, Any]:
    return _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", t, TEMPERATURE),
            "p_spec": _quantity("pressure", "Pa", p, PRESSURE),
        },
    )


def vlv2() -> dict[str, Any]:
    """VLV-2: (1, 1, 1) mol/s at (360 K, 1.8e5 Pa) through a valve to P_r into a sink. A v2
    material connection has a port at both ends (no boundary inlet), so the inlet is a
    `std.feed`'s outlet at (T_I, P_I) (DECISION F6-W5b1c-7)."""
    n, t_in, p_in, p_out = CASES["VLV-2"]
    valve = _instance(
        "valve", "std.valve", {"p_spec": _quantity("pressure", "Pa", p_out, PRESSURE)}
    )
    return revision(
        [_feed(t_in, p_in), valve, _instance("sink", "std.sink", {})],
        [
            _connection("I", ("feed", "outlet"), ("valve", "inlet")),
            _connection("O", ("valve", "outlet"), ("sink", "inlet")),
        ],
        _amounts("I", n),
    )


def vlv2_by_hand() -> tuple[Sheet, Any, Any]:
    """`vlv2()` assembled by hand (`sheet_method.Sheet`), solved from the hand path's start
    (outlet ĥ 0, P 1e5; the feed's ĥ its closed form)."""
    n, t_in, p_in, p_out = CASES["VLV-2"]
    sheet = Sheet()
    sheet.add(Feed(t_in, p_in), "feed", {"outlet": ["I"]}, {"t_spec": t_in, "p_spec": p_in})
    sheet.add(SheetValve(p_out), "valve", {"inlet": ["I"], "outlet": ["O"]}, {"p_spec": p_out})
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    problem = sheet.problem()
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    h_in = float(closed_state(n, t_in, p_in).h)
    values = {**dict(zip(i["n"], n, strict=True)), i["h"]: h_in, i["P"]: p_in}
    values.update({**dict(zip(o["n"], n, strict=True)), o["h"]: 0.0, o["P"]: 1e5})
    values["feed~x[feed_t]"] = t_in
    result = solve_from(problem, start(problem, values))
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


@dataclasses.dataclass(frozen=True)
class _SheetMaterial:
    """The route's `_Material` on the sheet method: the same lock and fresh composition as the
    hand path (`sheet_method.fresh`), the method set the hand path binds."""

    scales: Any
    lock: Any = LOCK
    substreams: Mapping[str, tuple[str, ...]] = dataclasses.field(
        default_factory=lambda: {SUBSTREAM: COMPONENTS}
    )
    convention: str | None = None

    @property
    def descriptor(self) -> Any:
        return type("Descriptor", (), {"id": METHOD_ID})()

    def method_set_sha256_of(self, instance: str) -> str:
        return "m" * 64

    def fresh(self) -> Any:
        return fresh()


class RoutedValve(SheetValve):
    """`SheetValve` declaring its outlet routed (a stand-in for a routed outlet, W5b-5)."""

    def declare(self, binding: Any) -> Any:
        return dataclasses.replace(super().declare(binding), routing=(("in", ("outlet",)),))


@pytest.fixture
def sheet_route(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The route on the sheet method; `units` maps a model id to its test class's builder."""
    units: dict[str, Any] = {}
    builder = route._builder

    def build(registry: Any, model_id: str, version: str, mode: Any = "steady") -> Any:
        return units.get(model_id) or builder(registry, model_id, version, mode)

    monkeypatch.setattr(route, "_material", lambda r, s, scales: _SheetMaterial(scales))
    monkeypatch.setattr(route, "_facts", lambda r, lock: FACTS)
    monkeypatch.setattr(route, "_builder", build)
    return units


def _run(document: dict[str, Any]) -> Any:
    return run_v2_compiled(document, None, RUN_POLICY)  # type: ignore[arg-type]


def _outlet(found: Any, connection: str) -> tuple[float, float, tuple[str, ...]]:
    """(ĥ, T, signature) of `connection` in a certified run."""
    problem, x = found.problem, found.result.x
    (point,) = (p for p in found.certified.stream_points if p.connection == connection)
    return (
        problem.at(ids(problem.topology.layouts[connection])["h"], x),
        point.temperature,
        point.signature,
    )


def _feed1_by_hand(h0: float) -> tuple[float, float, Any]:
    """W5b1's hand path (`test_std_feed._solved`) from ĥ0: (ĥ, T, the solved x)."""
    sheet, problem, hand = solved_feed(Feed(T, P), h0)
    assert hand.outcome == "CONVERGED", hand.message
    (point,) = certified(sheet, problem, hand).stream_points
    return problem.at(ids(problem.topology.layouts["S1"])["h"], hand.x), point.temperature, hand


def test_f6s_a1_feed1_through_the_route(sheet_route: dict[str, Any]) -> None:
    """VERIFIED; ĥ and T bitwise the hand path's from the route's own seed (the feed point's ĥ
    at t_spec, `_start`). From W5b1's cold start (ĥ0 = 0) ĥ is bitwise too, T 1 ulp off: that
    Newton step leaves n[HO] at 1 − 3.3e-16 against its pin 1.0 (the route starts on the pins
    and takes no step)."""
    found = _run(feed1())
    h, t, signature = _outlet(found, "S1")
    h_seed, t_seed, _ = _feed1_by_hand(h)
    h_cold, t_cold, cold = _feed1_by_hand(0.0)
    print(
        f"\nFEED-1 route: {found.result.outcome} in {len(found.result.attempts)} attempt(s); "
        f"{found.certificate.verification_status}; h {h!r} T {t!r} {signature}; hand from the "
        f"route's seed h {h_seed!r} T {t_seed!r}; hand from 0 h {h_cold!r} T {t_cold!r} "
        f"(n {tuple(float(v) for v in cold.x[:3])})"
    )
    assert found.certificate.verification_status == "VERIFIED"
    assert signature == ("LIQUID",)
    assert _bits(h) == _bits(h_seed) == _bits(h_cold)
    assert _bits(t) == _bits(t_seed)
    assert abs(t - t_cold) <= 1e-13


def test_f6s_a5_vlv2_through_the_route(sheet_route: dict[str, Any]) -> None:
    sheet_route["std.valve"] = lambda p: SheetValve(p["p_spec"])
    found = _run(vlv2())
    sheet, problem, hand = vlv2_by_hand()
    by_hand = certified(sheet, problem, hand)
    h, t, signature = _outlet(found, "O")
    h_i = found.problem.at(ids(found.problem.topology.layouts["I"])["h"], found.result.x)
    h_hand = problem.at(ids(problem.topology.layouts["O"])["h"], hand.x)
    (point,) = (p for p in by_hand.stream_points if p.connection == "O")
    # W5b1's VLV-2 (the inlet pinned at the closed form's ĥ, `test_std_valve.run_valve`)
    n, t_in, p_in, p_out = CASES["VLV-2"]
    h_in = float(closed_state(n, t_in, p_in).h)
    w5b1, pinned, by_pin = run_valve(n, h_in, p_in, p_out)
    (pin_point,) = (p for p in certified(w5b1, pinned, by_pin).stream_points if p.connection == "O")
    print(
        f"\nVLV-2 route: {found.result.outcome} in {len(found.result.attempts)} attempt(s); "
        f"{found.certificate.verification_status}; h_O {h!r} T_O {t!r} {signature}; "
        f"hand h_O {h_hand!r} T_O {point.temperature!r} {point.signature}; W5b1 pinned h_O "
        f"{h_in!r} T_O {pin_point.temperature!r} (|d h| {abs(h - h_in):.2e}, |d T| "
        f"{abs(t - pin_point.temperature):.2e})"
    )
    assert found.certificate.verification_status == "VERIFIED"
    assert signature == ("VAPOR", "LIQUID")
    assert _bits(h) == _bits(h_i) == _bits(h_hand)
    assert _bits(t) == _bits(point.temperature)
    assert abs(t - pin_point.temperature) <= 3e-9


def test_a_c3_valve_the_route_does_not_build_is_refused_typed(sheet_route: dict[str, Any]) -> None:
    """A routed outlet at C = 3 (W5b-5) stays `construct_unavailable(flash:multicomponent,
    F5-WO2)`. (The production valve's C = 1 rows, DECISION S2-4, were refused the same way until
    F5-WO2a: `test_the_production_valve_at_c3_runs_the_route`.)"""
    sheet_route["std.valve"] = lambda p: RoutedValve(p["p_spec"])
    with pytest.raises(V2RunRefusedError) as refused:
        _run(vlv2())
    assert [c.code for c in refused.value.refusals] == ["construct_unavailable"]
    assert refused.value.refusals[0].params == {
        "construct": "flash:multicomponent",
        "foundation": "F5-WO2",
    }


def test_the_production_valve_at_c3_runs_the_route(sheet_route: dict[str, Any]) -> None:
    """F5-WO2a: the production `std.valve` (the route's own builder) names `mole[<component>]`
    by the carried index; VLV-2 is VERIFIED, its outlet ĥ, T and signature bitwise `SheetValve`'s
    (`test_f6s_a5_vlv2_through_the_route`)."""
    production = _run(vlv2())
    sheet_route["std.valve"] = lambda p: SheetValve(p["p_spec"])
    sheet = _run(vlv2())
    assert production.certificate.verification_status == "VERIFIED"
    h, t, signature = _outlet(production, "O")
    h_sheet, t_sheet, signature_sheet = _outlet(sheet, "O")
    assert (_bits(h), _bits(t), signature) == (_bits(h_sheet), _bits(t_sheet), signature_sheet)
