"""LINE07 F6-WO7d: ADR 0065 D11's `heat_direction` check and heat curves on the compiled route.

Q5.A12 (a) to (f) (the sheet cases HD-*) and L07-SPEC1 S1.7's CR-1, each value within
τ_E/(ṁ ĉ_p) = 3.4e-6 K of its closed form and the result words exact; the curves against the sheet
method's closed forms (`sheet_method.closed_state`, `decimal`). The runs are
`test_energy_connections.py`'s.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from typing import Any, Final

import pytest
from sheet_method import M, closed_state
from test_energy_connections import (
    FORWARD,
    OFF,
    REVERSED,
    T_BOUND,
    N,
    _cr_1,
    _document,
    _hd_a,
    _run,
    _t,
    sheet_route,  # noqa: F401 (a fixture)
)
from test_std_flash import flash_revision

from openflowsheet.application.v2_heat_curve import HeatCurve, heat_curves
from openflowsheet.registry import default_registry
from openflowsheet.verify import CheckResult, v2_energy, v2_heat
from openflowsheet.verify.v2_certificate import certify

CHECK: Final = "heat_direction.Q1"
#: ṁ ĉ_p of (1, 1, 1) mol/s, W/K.
CAPACITY: Final = 300.0
#: τ_E of a side, W (3.4e-6 K times `CAPACITY`): the cumulative heat's bound.
Q_BOUND: Final = T_BOUND * CAPACITY

pytestmark = pytest.mark.usefixtures("sheet_route")


def _row(certificate: Any) -> CheckResult | None:
    rows = [c for c in certificate.checks if c.id.startswith("heat_direction")]
    assert [c.id for c in rows] in ([], [CHECK])
    return rows[0] if rows else None


def _judged(
    document: dict[str, Any], value: float | None, word: str, status: str
) -> tuple[Any, CheckResult]:
    run = _run(document)
    row = _row(run.certificate)
    assert row is not None
    print(f"\n{run.result.outcome} {run.certificate.verification_status} {row}")
    assert run.result.outcome == "CONVERGED"
    spelled = f"{row.result}({row.reason})" if row.result == "not_applicable" else row.result
    assert (spelled, row.near_threshold) == (word, False)
    if value is None:
        assert row.value is None
    else:
        assert row.value is not None and abs(row.value - value) <= T_BOUND
        assert (row.tolerance, row.category) == (1e-6, "bounds_and_domain")
    assert run.certificate.verification_status == status
    return run, row


def _pair(
    donor: tuple[float, float],
    receiver: float,
    ends: tuple[str, str] = FORWARD,
    amounts: Mapping[int, Any] | None = None,
) -> dict[str, Any]:
    """The donor's inlet and specified outlet T, the receiver's inlet T."""
    return _document((donor[0], receiver), [_t("T_1", "O1", donor[1])], ends, amounts)


def test_q5_a12_a_a_hotter_donor_passes() -> None:
    _judged(_pair((340.0, 320.0), 300.0), -40.0, "pass", "VERIFIED")


def test_q5_a12_b_a_colder_donor_fails_the_run() -> None:
    run, _ = _judged(_pair((300.0, 290.0), 320.0), 20.0, "fail", "FAILED")
    assert [c.id for c in run.certificate.checks if c.result == "fail"] == [CHECK]


def test_q5_a12_c_equality_passes() -> None:
    _judged(_pair((310.0, 300.0), 310.0), 0.0, "pass", "VERIFIED")


def test_q5_a12_d_no_heat_flow() -> None:
    _judged(_pair((340.0, 340.0), 300.0), None, "not_applicable(no_heat_flow)", "VERIFIED")


def test_q5_a12_e_a_dormant_donor() -> None:
    document = _pair((340.0, 320.0), 300.0, amounts={1: OFF})
    _judged(document, None, "not_applicable(zero_flow)", "VERIFIED")


def test_q5_a12_f_the_direction_is_the_sign_of_q() -> None:
    run, _ = _judged(_pair((300.0, 290.0), 320.0, REVERSED), 20.0, "fail", "FAILED")
    assert run.state()["Q1~Q"] < 0.0


def test_q5_a12_mutation_ignoring_the_sign_passes_f(monkeypatch: pytest.MonkeyPatch) -> None:
    """Planted: |Q| for Q. Case (f) then reads `pass` (-40 K), so (f)'s test catches it; (b)'s,
    declared from the donor, does not."""
    read = v2_energy.connection_flow
    monkeypatch.setattr(
        "openflowsheet.verify.v2_heat.connection_flow", lambda c, at: abs(read(c, at))
    )
    _judged(_pair((300.0, 290.0), 320.0, REVERSED), -40.0, "pass", "VERIFIED")
    _judged(_pair((300.0, 290.0), 320.0), 20.0, "fail", "FAILED")


@pytest.mark.parametrize("ends", [FORWARD, REVERSED], ids=["forward", "reversed"])
def test_s1_7_cr_1(ends: tuple[str, str]) -> None:
    _judged(_cr_1(ends), -130.0, "pass", "VERIFIED")


def test_the_flag_is_one_sided() -> None:
    """Q5.R10: near threshold iff τ/10 < value <= 10 τ; a value far below -τ is not flagged."""
    side = v2_heat.HeatInterval(v2_heat.HeatEnd(("a",)), v2_heat.HeatEnd(("a",)))
    sink = v2_heat.HeatInterval(v2_heat.HeatEnd(("b",)), v2_heat.HeatEnd(("b",)))
    connection = {
        "id": "Q1", "definition": "heat-v1",
        "from": {"instance": "A", "port": "duty"}, "to": {"instance": "B", "port": "duty"},
    }  # fmt: skip

    def judged(value: float) -> tuple[str, bool]:
        at = {"a": 0.0, "b": value}
        (row,) = v2_heat.heat_direction_checks(
            [connection],
            {"Q1~Q": 1.0},
            {"A": {"duty": side}, "B": {"duty": sink}},
            lambda end: tuple(at[c] for c in end.connections),
        )
        return row.result, row.near_threshold

    expected = {
        -5e-6: ("pass", False), 1e-7: ("pass", False), 5e-7: ("pass", True), 1e-6: ("pass", True),
        2e-6: ("fail", True), 9e-6: ("fail", True), 1.1e-5: ("fail", False),
    }  # fmt: skip
    assert {value: judged(value) for value in expected} == expected
    work = {**connection, "definition": "work-v1"}
    intervals = {"A": {"duty": side}, "B": {"duty": sink}}
    assert v2_heat.heat_direction_checks([work], {"Q1~W": 1.0}, intervals, lambda end: ()) == []


def test_item_4_an_end_without_an_interval_has_no_row() -> None:
    """D11 names no word for it: the row is absent, and nothing else of the certificate moves."""
    run = _run(_pair((300.0, 290.0), 320.0))
    units = tuple(
        dataclasses.replace(u, heat_ports={}) if u.instance == "E-102" else u
        for u in run.evidence.units
    )
    certificate = certify(dataclasses.replace(run.evidence, units=units)).certificate
    assert _row(certificate) is None
    kept = [c for c in run.certificate.checks if c.id != CHECK]
    assert list(certificate.checks) == kept


def test_the_registered_heat_ports() -> None:
    found = {}
    for name in ("heater", "flash", "decanter", "conversion_reactor", "component_separator",
                 "pump", "turbine", "compressor", "valve", "mixer", "feed", "sink"):  # fmt: skip
        payload = default_registry().resolve("unit_model", f"std.{name}", "1.0.0").document
        ports = payload["payload"]["heat_ports"]
        found[name] = [(p["port"], p["side"], p["from"], p["to"]) for p in ports]
    outlet, drum = [("duty", "main", "inlet", "outlet")], [("duty", "main", "inlet", "drum")]
    assert {k: v for k, v in found.items() if v} == {
        "heater": outlet, "conversion_reactor": outlet, "flash": drum, "decanter": drum,
    }  # fmt: skip


# -- heat curves --


def _inverse(h: float) -> float:
    """T of (N, ĥ, P_r) by bisection on the sheet's closed ĥ(T)."""
    low, high = 280.0, 450.0
    for _ in range(60):
        middle = 0.5 * (low + high)
        if float(closed_state(N, middle, 1.0e5).h) < h:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def _holds(curve: HeatCurve, q: float, t_closed: Callable[[float], float]) -> None:
    """`curve` has 21 points evenly spaced in Q from 0 to `q`, each T the closed one there."""
    assert (curve.port, curve.side) == ("duty", "main")
    assert (len(curve.temperatures), len(curve.heats)) == (21, 21)
    worst = 0.0
    for k, (t, heat) in enumerate(zip(curve.temperatures, curve.heats, strict=True)):
        assert abs(heat - q * k / 20) <= Q_BOUND, k
        worst = max(worst, abs(t - t_closed(q * k / 20)))
    print(f"\n{curve.instance}: max |T - closed| {worst!r} K, Q {curve.heats[-1]!r} W")
    assert worst <= T_BOUND


def test_heat_curve_hd_a_is_linear() -> None:
    donor, receiver = heat_curves(_run(_hd_a()))
    assert (donor.instance, receiver.instance) == ("E-101", "E-102")
    _holds(donor, -6000.0, lambda q: 340.0 + q / CAPACITY)
    _holds(receiver, 6000.0, lambda q: 300.0 + q / CAPACITY)


def test_heat_curve_cr_1_has_the_latent_plateau() -> None:
    """The liquid and vapour branches are linear; between the bubble (347.441 K) and dew (374.270
    K) points 90000 W of latent heat and the glide's sensible heat are taken up."""
    donor, receiver = heat_curves(_run(_cr_1()))
    mass = M * sum(N)
    for curve, t_in, q in ((donor, 430.0, -120000.0), (receiver, 300.0, 120000.0)):
        h_in = float(closed_state(N, t_in, 1.0e5).h)
        _holds(curve, q, lambda heat, h=h_in: _inverse(h + heat / mass))  # type: ignore[misc]
    plateau = [t for t in receiver.temperatures if 347.441181981 < t < 374.270304118]
    assert len(plateau) == 16
    assert receiver.temperatures[1] == pytest.approx(320.0, abs=T_BOUND)


def test_heat_curve_of_a_flash_ends_at_its_drum() -> None:
    run = _run(flash_revision(N, 300.0, 60000.0))
    (curve,) = heat_curves(run)
    h_in = float(closed_state(N, 300.0, 1.0e5).h)
    _holds(curve, 60000.0, lambda heat: _inverse(h_in + heat / (M * sum(N))))


def test_heat_curves_are_no_identity() -> None:
    """The projection changes no byte of the run, and no artifact holds it."""
    run = _run(_hd_a())
    before = (run.certificate.as_document(), run.state(), repr(run.artifacts))
    assert len(heat_curves(run)) == 2
    assert (run.certificate.as_document(), run.state(), repr(run.artifacts)) == before
    assert "heat_curve" not in before[2]


def test_heat_curves_need_a_verified_run() -> None:
    assert heat_curves(_run(_pair((300.0, 290.0), 320.0))) == ()


def test_a_dormant_side_has_no_curve() -> None:
    (curve,) = heat_curves(_run(_pair((340.0, 320.0), 300.0, amounts={1: OFF})))
    assert curve.instance == "E-102"
    assert max(abs(q) for q in curve.heats) <= Q_BOUND
