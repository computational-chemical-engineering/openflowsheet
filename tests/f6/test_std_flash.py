"""F6-W5b4a: `std.flash` (sheet §4.7, F6S.A6, FLS-1) through `run_v2_compiled` on the sheet
method at C = 3 (`test_route_c3`'s fixture), its routed outlets by ADR 0065 D9.

FLS-B25/B50/B75: a pure-B feed (0, 1, 0) mol/s at 300 K, P_r, into the flash with the duty
Q_spec = ṁ (ĥ_D - ĥ_1) (ĥ_D the registered value, ĥ_1 the feed's closed form, in `Decimal`), so
the drum's ĥ is the registered one within a solve's rounding.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, Final

import pytest
from sheet_method import P_R, ROOT, M, closed_state, ids
from test_route_c3 import (
    PRESSURE,
    _connection,
    _fixed,
    _instance,
    _quantity,
    _run,
    revision,
)
from test_route_c3 import sheet_route as _sheet_route

from openflowsheet.std.flash import Flash

HEAT: Final = [2, 1, -3, 0, 0, 0, 0]
TEMPERATURE: Final = [0, 0, 0, 1, 0, 0, 0]
P: Final = float(P_R)
PURE_B: Final = (0.0, 1.0, 0.0)
FEED_1: Final = (1.0, 1.0, 1.0)
REF: Final = json.loads(
    (ROOT / "docs/derivations/scripts/f6_std_seed_reference.json").read_text(encoding="utf-8")
)


def _ref(*path: str) -> Decimal:
    node: Any = REF
    for key in path:
        node = node[key]
    return Decimal(node)


@pytest.fixture
def sheet_route(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """`test_route_c3`'s route on the sheet method, with `std.flash` built by its factory."""
    units = _sheet_route.__wrapped__(monkeypatch)
    units["std.flash"] = lambda p: Flash(p["pressure_drop"])
    return units


def _amounts(n: tuple[float, ...]) -> list[dict[str, Any]]:
    from test_route_c3 import _amounts as amounts

    return amounts("I", n)


def flash_revision(n: tuple[float, ...], t_feed: float, q: float) -> dict[str, Any]:
    """feed (n, t_feed, P_r) -> flash (Q_spec q, ΔP 0) -> `vapor` to sink `sv`, `liquid` to `sl`."""
    feed = _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", t_feed, TEMPERATURE),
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
    specifications = [*_amounts(n), _fixed("q_flash", "flash~Q[duty]", "heat_rate", "W", q)]
    return revision([feed, drum, *sinks], connections, specifications)


def _q_for(n: tuple[float, ...], t_feed: float, h_drum: Decimal) -> float:
    mass = sum(Decimal(M) * Decimal(a) for a in n)
    return float(mass * (h_drum - closed_state(n, t_feed, P).h))


def _port(found: Any, connection: str) -> tuple[tuple[float, ...], float]:
    problem, x = found.problem, found.result.x
    vids = ids(problem.topology.layouts[connection])
    return tuple(problem.at(v, x) for v in vids["n"]), problem.at(vids["h"], x)


@pytest.mark.parametrize(("case", "beta"), [("FLS-B25", 0.25), ("FLS-B50", 0.5), ("FLS-B75", 0.75)])
def test_f6s_a6_pure_b_drum(sheet_route: dict[str, Any], case: str, beta: float) -> None:
    """C1: T = 360 K, β within (P); `vapor` holds only VAPOR, `liquid` only LIQUID; B's port
    amounts β and 1 - β."""
    h_drum = _ref("cases", case, "h")
    found = _run(flash_revision(PURE_B, 300.0, _q_for(PURE_B, 300.0, h_drum)))
    problem, x = found.problem, found.result.x
    assert found.result.outcome == "CONVERGED", found.result.message
    assert abs(problem.at("flash~x[h]", x) - float(h_drum)) <= 1e-9 * abs(float(h_drum))
    (n_v, _), (n_l, _) = _port(found, "V"), _port(found, "L")
    assert abs(n_v[1] - beta) <= 1e-10 and abs(n_l[1] - (1.0 - beta)) <= 1e-10
    assert n_v[0] == n_v[2] == n_l[0] == n_l[2] == 0.0
    assignment = problem._assignments["flash"]  # noqa: SLF001
    assert assignment.port("vapor") == ("VAPOR",) and assignment.port("liquid") == ("LIQUID",)
    evaluation = problem.model.evaluate("flash#drum", problem.point_inputs("flash#drum", x))
    assert abs(evaluation.temperature - 360.0) <= 3e-9


CERT_2_CHECKS: Final = (
    "residual.flash.fls_h_vapor, residual.flash.fls_h_liquid, residual.flash.route_vapor_1, "
    "residual.flash.route_liquid_1 (declared forms of routed rows), "
    "phase_admissibility.{feed#feed,flash#drum}.{equilibrium,spec,stability} unsupported "
    "(one-component support, F6-W5b2b-F4)"
)


@pytest.mark.xfail(strict=True, reason=f"CERT-2 (F6-W5b4b) and F6-W5b2b-F4: {CERT_2_CHECKS}")
def test_f6s_a6_pure_b_drum_certifies(sheet_route: dict[str, Any]) -> None:
    """C6: FLS-B75's certificate grades `VERIFIED` (FAILED today: the verifier checks the routed
    rows' declared forms, and refuses a one-component support)."""
    h_drum = _ref("cases", "FLS-B75", "h")
    found = _run(flash_revision(PURE_B, 300.0, _q_for(PURE_B, 300.0, h_drum)))
    assert found.certificate.verification_status == "VERIFIED"
