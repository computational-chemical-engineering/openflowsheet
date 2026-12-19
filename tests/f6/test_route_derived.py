"""W3-WO13 (finding F6-W5b2b-F2): sheet C3's `{derived: T, stream}` target through
`run_v2_compiled`.

C1: FLS-1 in T specification (`test_std_flash.run_t(FEED_1, 350.0)`, hand-assembled) as a v2
revision: a `std.feed` at (FEED-1, 300 K, P_r) into the drum (a v2 connection has a port at both
ends), `{derived: T, version 1.0.0, stream: V}` at 350 K. The route's problem is the hand
assembly's (`sheet_method.Sheet` with the same feed, units, connections and rows): the same ids,
rows, kinds and nominals, and from the route's start (`_start`) the same solve, bitwise. Against
`run_t` (inlet pinned at its closed-form ĥ, outlets re-seeded from 0) every shared value is
compared and the largest relative difference printed and bounded.

C2 (W3-WO13 step 2): an opening that raises `StatePointRefusedError` (the pure-B drum at
T_spec = 360 K = T_sat, `specification_degenerate` at the XP point, F6S.A6 C1) returns its typed
refusal on the route (`V2RunRefusedError`), never an untyped exception.

Run with `-s` for the numbers.
"""

from __future__ import annotations

import dataclasses
import struct
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import RUN_POLICY, Sheet, certified, pins, solve_from
from test_route_c3 import (
    PRESSURE,
    TEMPERATURE,
    _amounts,
    _connection,
    _instance,
    _quantity,
    revision,
)
from test_route_c3 import sheet_route as _sheet_route
from test_std_flash import FEED_1, PURE_B, SPEC, P, run_t

from openflowsheet.application.v2_compiled_run import V2RunRefusedError, _start, run_v2_compiled
from openflowsheet.registry.tokens import Coded
from openflowsheet.std.feed import Feed
from openflowsheet.std.flash import Flash
from openflowsheet.std.sink import Sink
from openflowsheet.units import KINDS
from openflowsheet.units_v2 import reactivation
from openflowsheet.units_v2.types import SpecificationRow

T_FEED: Final = 300.0
X_INPUT: Final = f"{SPEC}~x[T]"


@pytest.fixture
def sheet_route(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """`test_route_c3`'s route on the sheet method, with `std.flash` built by its factory."""
    units = _sheet_route.__wrapped__(monkeypatch)
    units["std.flash"] = lambda p: Flash(p["pressure_drop"])
    return units


def _bits(value: float) -> str:
    return struct.pack("<d", value).hex()


def derived_t(stream: str, t: float) -> dict[str, Any]:
    """Sheet C3's T target on `stream` (`W3-WO9-2`'s form)."""
    return {
        "id": SPEC,
        "target": {"derived": "T", "version": "1.0.0", "stream": stream},
        "kind": "temperature",
        "unit": "K",
        "value": t,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "W3-WO13 C1 (sheet C3, FLS-1 T)",
    }


def flash_t_revision(n: tuple[float, ...], t: float, stream: str = "V") -> dict[str, Any]:
    """feed I (n, 300 K, P_r) -> flash (ΔP 0) -> `vapor` to `sv`, `liquid` to `sl`; T_spec `t`."""
    feed = _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", T_FEED, TEMPERATURE),
            "p_spec": _quantity("pressure", "Pa", P, PRESSURE),
        },
    )
    drum = _instance(
        "flash", "std.flash", {"pressure_drop": _quantity("pressure", "Pa", 0.0, PRESSURE)}
    )
    sinks = [
        {**_instance(s, "std.sink", {}), "semantic_role": "product_sink"} for s in ("sv", "sl")
    ]
    connections = [
        _connection("I", ("feed", "outlet"), ("flash", "inlet")),
        _connection("V", ("flash", "vapor"), ("sv", "inlet")),
        _connection("L", ("flash", "liquid"), ("sl", "inlet")),
    ]
    specifications = [*_amounts("I", n), derived_t(stream, t)]
    return revision([feed, drum, *sinks], connections, specifications)


def by_hand(n: tuple[float, ...], t: float, stream: str = "V") -> Sheet:
    """`flash_t_revision` assembled by hand (`sheet_method.Sheet`, the X input's kind there)."""
    sheet = Sheet()
    sheet.add(Feed(T_FEED, P), "feed", {"outlet": ["I"]}, {"t_spec": T_FEED, "p_spec": P})
    ports = {"inlet": ["I"], "vapor": ["V"], "liquid": ["L"]}
    sheet.add(Flash(0.0), "flash", ports, {"pressure_drop": 0.0})
    for sink, connection in (("sv", "V"), ("sl", "L")):
        sheet.add(Sink(), sink, {"inlet": [connection]})
    # the revision's ids (`_amounts`), so the rows are named as the route names them
    found = pins(sheet.connections["I"], n)
    names = [a["id"] for a in _amounts("I", n)]
    sheet.specifications.extend(
        dataclasses.replace(row, id=name) for row, name in zip(found, names, strict=True)
    )
    sheet.specifications.append(
        SpecificationRow(
            SPEC, X_INPUT, "temperature", t, tuple(KINDS["temperature"]), ("T", stream)
        )
    )
    return sheet


def test_c1_fls_1_t_through_the_route_is_the_hand_assembly(sheet_route: dict[str, Any]) -> None:
    """C1: the route runs the `{derived}` target; its problem is the hand assembly's and, from
    the route's start, its solution bitwise; it grades as the hand path's certificate does."""
    found = run_v2_compiled(flash_t_revision(FEED_1, 350.0), None, RUN_POLICY)  # type: ignore[arg-type]
    problem, result = found.problem, found.result
    sheet = by_hand(FEED_1, 350.0)
    hand = sheet.problem()
    assert hand.variable_ids == problem.variable_ids
    assert hand.row_ids == problem.row_ids
    assert hand.column_nominal == problem.column_nominal
    assert hand.declared_tolerance == problem.declared_tolerance
    assert hand.declared_nominal == problem.declared_nominal
    assert problem.topology.kinds[X_INPUT] == "temperature"
    assert problem.compiled.points[f"{SPEC}#xp"].spec_inputs == (X_INPUT, "V~P")
    seeded = _start(hand)
    assert seeded[hand.variable_ids.index(X_INPUT)] == 350.0
    seeded = hand.reactivate(seeded, reactivation.labelled_at(hand, seeded))
    again = solve_from(hand, seeded)
    route_x = [_bits(float(v)) for v in result.x]
    hand_x = [_bits(float(v)) for v in again.x]
    differ = [v for v, a, b in zip(problem.variable_ids, route_x, hand_x, strict=True) if a != b]
    grade = found.certificate.verification_status
    hand_grade = certified(sheet, hand, again).certificate.verification_status
    print(
        f"\nFLS-1 T route: {result.outcome}, {len(result.attempts)} attempt(s), "
        f"{sum(a.iterations for a in result.attempts)} iteration(s), {grade}; hand from the "
        f"route's start: {again.outcome}, {hand_grade}; differing ids {differ}"
    )
    assert result.outcome == again.outcome == "CONVERGED", result.message
    assert differ == []
    assert grade == hand_grade == "VERIFIED"


def test_c1_fls_1_t_route_against_run_t(sheet_route: dict[str, Any]) -> None:
    """C1 against `run_t(FEED_1, 350.0)` (inlet pinned at its closed-form ĥ, outlets from 0):
    every shared id's value, the largest relative difference named (DECISION W3-WO13-2). Both
    runs end at the rounding floor of one root, so the gap is a few ε whose count follows the
    factorization's operation order; E-1 bounds it at 1e-12 on every host (W3 rulings §24.2)."""
    found = run_v2_compiled(flash_t_revision(FEED_1, 350.0), None, RUN_POLICY)  # type: ignore[arg-type]
    _, hand, solved = run_t(FEED_1, 350.0)
    assert found.result.outcome == solved.outcome == "CONVERGED"
    ours = dict(zip(found.problem.variable_ids, (float(v) for v in found.result.x), strict=True))
    theirs = dict(zip(hand.variable_ids, (float(v) for v in solved.x), strict=True))
    shared = [v for v in hand.variable_ids if v in ours]
    assert set(hand.variable_ids) - set(shared) == set()
    gaps = {
        v: abs(ours[v] - theirs[v]) / max(abs(theirs[v]), np.finfo(float).tiny)
        for v in shared
        if ours[v] != theirs[v]
    }
    worst = max(gaps.items(), key=lambda item: item[1], default=("-", 0.0))
    print(f"\nroute vs run_t: {len(shared)} shared ids, {len(gaps)} differ; largest {worst}")
    for vid, gap in sorted(gaps.items(), key=lambda item: -item[1]):
        print(f"  {vid}: route {ours[vid]!r} run_t {theirs[vid]!r} rel {gap:.3e}")
    # E-1 (W3 rulings §24.2): floor 3.26e-15 worst over five BLAS kernels, a 307x margin; every
    # defect C1 targets moves a shared value by >= 6e-8. A breach is reported, never widened here.
    assert worst[1] <= 1e-12


def test_c2_an_opening_refusal_is_typed_on_the_route(sheet_route: dict[str, Any]) -> None:
    """C2: pure B at P_r, T_spec = 360 K = T_sat: the XP point's opening raises
    `StatePointRefusedError(specification_degenerate(fls_t))`; the route returns it typed."""
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(flash_t_revision(PURE_B, 360.0), None, RUN_POLICY)  # type: ignore[arg-type]
    print(f"\npure-B drum, T_spec 360 K through the route: {refused.value.refusals}")
    assert refused.value.refusals == (Coded("specification_degenerate", {"specification": SPEC}),)
