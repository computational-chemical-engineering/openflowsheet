"""F6-W5b4a: `std.flash` (sheet §4.7, F6S.A6, FLS-1) through `run_v2_compiled` on the sheet
method at C = 3 (`test_route_c3`'s fixture), its routed outlets by ADR 0065 D9.

FLS-B25/B50/B75: a pure-B feed (0, 1, 0) mol/s at 300 K, P_r, into the flash with the duty
Q_spec = ṁ (ĥ_D - ĥ_1) (ĥ_D the registered value, ĥ_1 the feed's closed form, in `Decimal`), so
the drum's ĥ is the registered one within a solve's rounding.

The T specification (sheet C3 on a routed outlet: the drum's T, DECISION F6-W5b4a2-1) is
hand-assembled (`sheet_method.Sheet`): the route refuses `{derived}` targets (F6-W5b2b-F2).
"""

from __future__ import annotations

import json
import struct
from collections import Counter
from decimal import Decimal
from typing import Any, Final

import pytest
from sheet_method import (
    P_R,
    ROOT,
    M,
    Sheet,
    certified,
    closed_state,
    ids,
    pin,
    pins,
    solve_from,
    start,
    tau_e,
)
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
from test_std_feed import evaluations as _evaluations

from openflowsheet.material.model import StatePointRefusedError
from openflowsheet.registry.tokens import Coded
from openflowsheet.std.flash import Flash
from openflowsheet.std.sink import Sink
from openflowsheet.units import KINDS
from openflowsheet.units_v2 import routing
from openflowsheet.units_v2.types import SpecificationRow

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
    _check_pure_b(_pure_b(case), case, beta)


def _pure_b(case: str) -> Any:
    h_drum = _ref("cases", case, "h")
    return _run(flash_revision(PURE_B, 300.0, _q_for(PURE_B, 300.0, h_drum)))


def _check_pure_b(found: Any, case: str, beta: float) -> None:
    h_drum = _ref("cases", case, "h")
    problem, x = found.problem, found.result.x
    assert found.result.outcome == "CONVERGED", found.result.message
    assert abs(problem.at("flash~x[h]", x) - float(h_drum)) <= 1e-9 * abs(float(h_drum))
    assignment = problem._assignments["flash"]  # noqa: SLF001
    assert assignment.port("vapor") == ("VAPOR",), f"{case}: vapor <- {assignment.port('vapor')}"
    assert assignment.port("liquid") == ("LIQUID",), (
        f"{case}: liquid <- {assignment.port('liquid')}"
    )
    (n_v, _), (n_l, _) = _port(found, "V"), _port(found, "L")
    assert abs(n_v[1] - beta) <= 1e-10 and abs(n_l[1] - (1.0 - beta)) <= 1e-10
    assert n_v[0] == n_v[2] == n_l[0] == n_l[2] == 0.0
    evaluation = problem.model.evaluate("flash#drum", problem.point_inputs("flash#drum", x))
    assert abs(evaluation.temperature - 360.0) <= 3e-9


def test_f6s_a6_mutation_routing_by_slot_ordinal_sends_b75_vapour_to_liquid(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """C1's mutation: the slots routed by ordinal over `light_to_heavy` in place of D9's families
    (no vapour group; DECISION F6-W5b4a2-2): B75's VAPOR lands in `liquid` and C1's check fails on
    the `vapor` port, named."""

    def by_ordinal(phases):  # type: ignore[no-untyped-def]
        return (), tuple(p.id for p in phases), ()

    monkeypatch.setattr(routing, "_groups", by_ordinal)
    found = _pure_b("FLS-B75")
    print(f"\nslot ordinal: {found.problem._assignments['flash'].render()}")  # noqa: SLF001
    with pytest.raises(AssertionError, match=r"FLS-B75: vapor <- \(\)"):
        _check_pure_b(found, "FLS-B75", 0.75)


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


# -- the T specification: sheet C3's X-form row on the drum (hand-assembled, F6-W5b2b-F2) --

SPEC: Final = "fls_t"
DUTY: Final = "flash~Q[duty]"


def t_sheet(n: tuple[float, ...], t: float, stream: str = "V") -> Sheet:
    """feed I (n, 300 K, P_r) -> flash (ΔP 0) -> sinks on `V`, `L`; `{derived: T, stream}`."""
    sheet = Sheet()
    sheet.add(Flash(0.0), "flash", {"inlet": ["I"], "vapor": ["V"], "liquid": ["L"]})
    for sink, connection in (("sv", "V"), ("sl", "L")):
        sheet.add(Sink(), sink, {"inlet": [connection]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", _h_1(n)))
    sheet.specifications.append(pin(inlet["P"], "pressure", P))
    sheet.specifications.append(
        SpecificationRow(
            SPEC, f"{SPEC}~x[T]", "temperature", t, tuple(KINDS["temperature"]), ("T", stream)
        )
    )
    return sheet


def _h_1(n: tuple[float, ...]) -> float:
    return float(closed_state(n if any(n) else FEED_1, 300.0, P).h)


def run_t(n: tuple[float, ...], t: float, stream: str = "V") -> tuple[Sheet, Any, Any]:
    """Upstream propagation's start (ĥ_D = ĥ_1, Q = 0, P = P_r), re-seeded as the route."""
    sheet = t_sheet(n, t, stream)
    problem = sheet.problem()
    i, v, liquid = (ids(problem.topology.layouts[c]) for c in ("I", "V", "L"))
    values = {
        **dict(zip(i["n"], n, strict=True)), i["h"]: _h_1(n), i["P"]: P, v["P"]: P,
        liquid["P"]: P, "flash~x[h]": _h_1(n), f"{SPEC}~x[T]": t,
    }  # fmt: skip
    return sheet, problem, solve_from(problem, start(problem, values))


def test_c3_t_on_a_routed_outlet_is_the_drums_t() -> None:
    """The X-form row reads the drum's inputs (n_1, `fls_t~x[T]`, P_D = `V~P`), not the port's;
    C5: `flash_dormant`'s label of ĥ_D takes the X-form row's place, `fls_energy` stays."""
    problem = t_sheet(FEED_1, 350.0).problem()
    inlet = ids(problem.topology.layouts["I"])
    assert problem.row_ids[-2:] == (f"{SPEC}#spec", f"{SPEC}#xform")
    xp = problem.compiled.points[f"{SPEC}#xp"]
    assert xp.amounts == inlet["n"] and xp.spec_inputs == (f"{SPEC}~x[T]", "V~P")
    (label,) = problem.compiled.labels[("flash", "flash_dormant")]
    assert (label.swapped, label.target, label.tested) == (f"{SPEC}#xform", "flash~x[h]", False)
    for port in ("vapor", "liquid"):
        (label,) = problem.compiled.labels[("flash", f"flash_outlet_{port}")]
        assert label.swapped == f"flash.fls_h_{port}"


@pytest.mark.parametrize("stream", ["V", "L"])
def test_f6s_a6_t_specification_on_the_pure_b_drum_is_degenerate(stream: str) -> None:
    """C1: pure B at P_r, T_spec = 360 K = T_sat: refused `specification_degenerate(fls_t)` at
    the XP point's opening, whichever routed outlet names it."""
    with pytest.raises(StatePointRefusedError) as refused:
        run_t(PURE_B, 360.0, stream)
    print(f"\npure B drum, T_spec 360 K on {stream}: {refused.value.coded}")
    assert refused.value.coded == Coded("specification_degenerate", {"specification": SPEC})


def test_fls_1_t_specification() -> None:
    """C2 (T half): FEED-1, T_spec = 350 K: Q = HTR-T's within τ_E (S); the drum's T 350 K, β
    and the vapour amounts as HTR-T's (P); `vapor` <- VAPOR, `liquid` <- LIQUID (D9)."""
    sheet, problem, result = run_t(FEED_1, 350.0)
    assert result.outcome == "CONVERGED", result.message
    x = result.x
    q = problem.at(DUTY, x)
    v = ids(problem.topology.layouts["V"])
    vapour = tuple(problem.at(a, x) for a in v["n"])
    beta = sum(Decimal(a) for a in vapour) / 3
    drum = problem.model.evaluate("flash#drum", problem.point_inputs("flash#drum", x))
    bound = tau_e(FEED_1, FEED_1)
    print(
        f"\nFLS-1 T: Q {q!r} (|d| {abs(Decimal(q) - _ref('cases', 'HTR-T', 'Q')):.2e}, bound "
        f"{bound:.2e}); T_D {drum.temperature!r}; β {beta:.17f}; n_V {vapour!r}"
    )
    assert abs(Decimal(q) - _ref("cases", "HTR-T", "Q")) <= Decimal(bound)
    assert abs(drum.temperature - 350.0) <= 3e-9
    assert abs(beta - _ref("cases", "HTR-T", "beta")) <= Decimal("1e-10")
    for found, registered in zip(vapour, REF["cases"]["HTR-T"]["nV"], strict=True):
        assert abs(Decimal(found) - Decimal(registered)) <= Decimal("1e-10")
    assignment = problem._assignments["flash"]  # noqa: SLF001
    assert assignment.port("vapor") == ("VAPOR",) and assignment.port("liquid") == ("LIQUID",)


CERT_2_ROUTED: Final = (
    "residual.flash.fls_h_vapor, residual.flash.fls_h_liquid, residual.flash.route_vapor_{0,1,2}, "
    "residual.flash.route_liquid_{0,1,2} (declared forms of routed rows)"
)


@pytest.mark.xfail(strict=True, reason=f"CERT-2 (F6-W5b4b): {CERT_2_ROUTED}")
def test_fls_1_t_specification_certifies() -> None:
    """C6: FLS-1 in T specification grades `VERIFIED` (FAILED today, CERT-2)."""
    sheet, problem, result = run_t(FEED_1, 350.0)
    assert certified(sheet, problem, result).certificate.verification_status == "VERIFIED"


# -- FLS-1 in duty, the subcooled drum, the dormant drum (C2 duty half, C3, C4) --

FORMS: Final = ("flash_dormant", "flash_outlet_vapor", "flash_outlet_liquid")


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _fls_1_duty() -> Any:
    return _run(flash_revision(FEED_1, 300.0, float(_ref("cases", "HTR-T", "Q_double"))))


def _subcooled() -> Any:
    return _run(flash_revision(FEED_1, 300.0, 0.0))


def test_fls_1_duty_specification(sheet_route: dict[str, Any]) -> None:
    """C2 (duty half, through the route): FEED-1, Q_spec = HTR-T's Q: the drum's T 350 K, β and
    the vapour amounts as HTR-T's (P), ĥ_D as HTR-T's ĥ_O within τ_E/ṁ (S); D9's ports."""
    found = _fls_1_duty()
    problem, x = found.problem, found.result.x
    assert found.result.outcome == "CONVERGED", found.result.message
    h_drum = problem.at("flash~x[h]", x)
    (vapour, _), _ = _port(found, "V"), _port(found, "L")
    beta = sum(Decimal(a) for a in vapour) / 3
    drum = problem.model.evaluate("flash#drum", problem.point_inputs("flash#drum", x))
    bound = tau_e(FEED_1, FEED_1) / (3 * M)
    h_out = _ref("cases", "HTR-T", "h_out")
    print(
        f"\nFLS-1 duty: ĥ_D {h_drum!r} (|d| {abs(Decimal(h_drum) - h_out):.2e}, bound "
        f"{bound:.2e}); T_D {drum.temperature!r}; β {beta:.17f}; n_V {vapour!r}; "
        f"{found.certificate.verification_status}"
    )
    assert abs(Decimal(h_drum) - h_out) <= Decimal(bound)
    assert abs(drum.temperature - 350.0) <= 3e-9
    assert abs(beta - _ref("cases", "HTR-T", "beta")) <= Decimal("1e-10")
    for got, registered in zip(vapour, REF["cases"]["HTR-T"]["nV"], strict=True):
        assert abs(Decimal(got) - Decimal(registered)) <= Decimal("1e-10")
    assignment = problem._assignments["flash"]  # noqa: SLF001
    assert assignment.port("vapor") == ("VAPOR",) and assignment.port("liquid") == ("LIQUID",)


def test_subcooled_drum(sheet_route: dict[str, Any]) -> None:
    """C3 (through the route): FEED-1, Q = 0: the drum is all LIQUID; `vapor` dormant with
    `flash_outlet_vapor` selected and ĥ_V bitwise ĥ_1; ĥ_L within 1e-14 relative of ĥ_D."""
    found = _subcooled()
    problem, x = found.problem, found.result.x
    assert found.result.outcome == "CONVERGED", found.result.message
    h_1, h_drum = (
        problem.at(ids(problem.topology.layouts["I"])["h"], x),
        problem.at("flash~x[h]", x),
    )
    (n_v, h_v), (n_l, h_l) = _port(found, "V"), _port(found, "L")
    selected = {f: problem.zero_flow_form(f"flash:{f}", x) for f in FORMS}
    print(
        f"\nsubcooled: ĥ_1 {h_1!r}, ĥ_D {h_drum!r}, ĥ_V {h_v!r}, ĥ_L {h_l!r} (rel "
        f"{abs(h_l - h_drum) / abs(h_drum):.1e}); n_V {n_v}; forms {selected}; "
        f"{problem._assignments['flash'].render()}; {found.certificate.verification_status}"  # noqa: SLF001
    )
    assert n_v == (0.0, 0.0, 0.0) and n_l == FEED_1
    assert selected == {
        "flash_dormant": "absent",
        "flash_outlet_vapor": "present",
        "flash_outlet_liquid": "absent",
    }
    assert "flash.h_label_vapor" in problem.row_ids and "flash.fls_h_vapor" not in problem.row_ids
    assert _bits(h_v) == _bits(h_1)
    assert abs(h_l - h_drum) <= 1e-14 * abs(h_drum)


@pytest.mark.xfail(strict=True, reason=f"CERT-2 (F6-W5b4b): {CERT_2_ROUTED}")
@pytest.mark.parametrize("case", ["duty", "subcooled"])
def test_fls_1_and_subcooled_certify(sheet_route: dict[str, Any], case: str) -> None:
    """C6: FLS-1 in duty and the subcooled drum grade `VERIFIED` (FAILED today, CERT-2; the
    subcooled drum fails the `liquid` rows only)."""
    found = _fls_1_duty() if case == "duty" else _subcooled()
    assert found.certificate.verification_status == "VERIFIED"


@pytest.fixture
def evaluations(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """`test_std_feed`'s count of the material model's evaluations past the dormant shortcut."""
    return _evaluations.__wrapped__(monkeypatch)  # type: ignore[no-any-return]


def _dormant_checks(problem: Any, x: Any, evaluations: Counter[str], label: str) -> None:
    """Every form selected, ĥ_D's label row in place of `label`, Q bitwise +0.0, ĥ_D bitwise
    ĥ_1, the drum never evaluated."""
    h_1, h_drum = (
        problem.at(ids(problem.topology.layouts["I"])["h"], x),
        problem.at("flash~x[h]", x),
    )
    q = problem.at(DUTY, x)
    selected = {f: problem.zero_flow_form(f"flash:{f}", x) for f in FORMS}
    print(f"\ndormant: ĥ_1 {h_1!r} ĥ_D {h_drum!r} Q {q!r}; {selected}; {dict(evaluations)}")
    assert set(selected.values()) == {"present"}
    assert "flash.h_label_drum" in problem.row_ids and label not in problem.row_ids
    assert _bits(q) == _bits(0.0) and _bits(h_drum) == _bits(h_1)
    assert evaluations["flash#drum"] == 0


def test_dormant_drum_duty(sheet_route: dict[str, Any], evaluations: Counter[str]) -> None:
    """C4 (through the route): a dormant feed, Q_spec = 0: `flash_dormant` swaps `fls_energy`
    for ĥ_D's label; `VERIFIED`."""
    found = _run(flash_revision((0.0, 0.0, 0.0), 300.0, 0.0))
    assert found.result.outcome == "CONVERGED", found.result.message
    _dormant_checks(found.problem, found.result.x, evaluations, "flash.fls_energy")
    assert found.certificate.verification_status == "VERIFIED"


def test_dormant_drum_t_specification(evaluations: Counter[str]) -> None:
    """C4 with T_spec = 350 K (hand-assembled): C5 swaps the X-form row for ĥ_D's label,
    `fls_energy` stays and gives Q = 0; the XP point is never evaluated either; `VERIFIED`."""
    sheet, problem, result = run_t((0.0, 0.0, 0.0), 350.0)
    assert result.outcome == "CONVERGED", result.message
    _dormant_checks(problem, result.x, evaluations, f"{SPEC}#xform")
    assert "flash.fls_energy" in problem.row_ids and sum(evaluations.values()) == 0
    assert certified(sheet, problem, result).certificate.verification_status == "VERIFIED"
