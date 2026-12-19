"""F6-W5b2b: F6S.A4's T and quality modes of `std.heater` (sheet §4.5, C3, C5), hand-assembled.

The outlet specification is a `{derived: X, stream: O}` target lowered by `units_v2.binding`
(here built as the `SpecificationRow` it returns) and compiled by `units_v2.compile` to the X
input `htr_out~x[X]`, its pin `htr_out#spec`, the XP point `htr_out#xp` and the X-form row
`htr_out#xform`: ṁ_O ĥ_O - Ḣ^XP(n_O, X, P_O) = 0. The duty `Q[duty]` is free. F2's validation
refuses every `{derived}` target (`construct_unavailable(derived:<id>, F4)`), so no case runs
through `run_v2_compiled` (finding F6-W5b2b-F2).

- HTR-R(T): the X-form row at HTR-T's closed form (R); HTR-T: T_spec = 350 K gives β, the
  vapour amounts, ĥ_O and Q of sheet §4.5 (S, P);
- pure B (0, 1, 0) at 300 K, T_spec = 360 K = T_sat(P_r): `specification_degenerate(htr_out)` at
  the XP point's opening;
- quality β = 0.25: the XP point is a βP point (W3 rulings §17, finding F6-W5b2b-F1 closed): ĥ_O
  the registered FLS-B25's; certified `VERIFIED`, its spec row β* n − n_V (W3S1.V1, §17.7);
  quality 0 (a split face's edge) refused typed at the XP point's opening,
  `state_point:PBETA:split_edge` (W3S1.A12);
- C5, the dormant inlet in T mode: the X-form row leaves for ĥ_O's label (`not_applicable`,
  `zero_flow`), `htr_energy` stays: ĥ_O bitwise ĥ_I, Q = +0.0 (B); `VERIFIED` on the opened
  system (ruling LINE07-F6-cert, CF-6).

Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from decimal import Decimal
from typing import Any, Final

import numpy as np
import pytest
import sheet_method
from sheet_method import (
    STARTS,
    M,
    Sheet,
    certified,
    closed_state,
    evidence,
    ids,
    pin,
    pins,
    solve_from,
    start,
    start_h,
    tau_e,
)
from test_std_heater import BETA_HTR, DUTY, H_HTR, N1, P_R, Q_HTR, T_I, ZERO, SheetHeater, _bits

from openflowsheet.material.model import ClaimedSlot, ClaimedState, StatePointRefusedError
from openflowsheet.material.scales import PolicyScalesError
from openflowsheet.registry.tokens import Coded
from openflowsheet.std.sink import Sink
from openflowsheet.units import KINDS
from openflowsheet.units_v2.binding import DERIVED
from openflowsheet.units_v2.types import SpecificationRow
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.v2_certificate import certify

SPEC: Final = "htr_out"
XP: Final = f"{SPEC}#xp"
PURE_B: Final = (0.0, 1.0, 0.0)
#: Sheet §4.6 FLS-B25's ĥ (pure B, 360 K, β = 0.25), the quality case's registration.
H_B25: Final = Decimal("-163149.99999999997")
#: Sheet §4.5 HTR-T's vapour amounts (mol/s).
VAPOUR_HTR: Final = (
    Decimal("0.20153742984785378"),
    Decimal("0.07809825365168478"),
    Decimal("0.024470486780644716"),
)


def outlet_spec(quantity: str, value: float) -> SpecificationRow:
    """What `units_v2.binding` lowers `{derived: quantity, stream: O}` to."""
    kind = DERIVED[quantity]
    return SpecificationRow(
        SPEC, f"{SPEC}~x[{quantity}]", kind, value, tuple(KINDS[kind]), (quantity, "O")
    )


def _h_in(n: tuple[float, ...]) -> float:
    return float(closed_state(n if any(n) else N1, T_I, P_R).h)


def mode_sheet(n: tuple[float, ...], quantity: str, value: float) -> Sheet:
    sheet = Sheet()
    sheet.add(SheetHeater(0.0), "heater", {"inlet": ["I"], "outlet": ["O"]})
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", _h_in(n)))
    sheet.specifications.append(pin(inlet["P"], "pressure", P_R))
    sheet.specifications.append(outlet_spec(quantity, value))
    return sheet


def _start_values(problem: Any, n: tuple[float, ...], t: float, h0: float) -> dict[str, float]:
    """Upstream propagation's start (n_O = n_I, P_O = P_I), ĥ_O = `h0`, Q = 0."""
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    return {
        **dict(zip(i["n"], n, strict=True)), i["h"]: _h_in(n), i["P"]: P_R,
        **dict(zip(o["n"], n, strict=True)), o["h"]: h0, o["P"]: P_R, f"{SPEC}~x[T]": t,
    }  # fmt: skip


def run_t_mode(n: tuple[float, ...], t: float, h0: float = 0.0) -> tuple[Sheet, Any, Any]:
    sheet = mode_sheet(n, "T", t)
    problem = sheet.problem()
    return sheet, problem, solve_from(problem, start(problem, _start_values(problem, n, t, h0)))


def test_c3_t_mode_compiles_the_x_form_row() -> None:
    """Sheet C3's ids: the X input after the owned duty, `<S>#spec` then `<S>#xform`, the XP
    point an `equilibrium` point at O's amounts with spec inputs (X input, P_O)."""
    problem = mode_sheet(N1, "T", 350.0).problem()
    compiled = problem.compiled
    o = ids(problem.topology.layouts["O"])
    assert problem.variable_ids[-2:] == (DUTY, f"{SPEC}~x[T]")
    assert compiled.spec.equation_ids[-2:] == (f"{SPEC}#spec", f"{SPEC}#xform")
    point = compiled.points[f"{SPEC}#xp"]
    assert point.discovered
    assert (point.amounts, point.spec_inputs) == (o["n"], (f"{SPEC}~x[T]", o["P"]))
    assert compiled.derived == {f"{SPEC}#xp": (("T", "specific"), ("P", "specific"))}
    assert compiled.rows[f"{SPEC}#xform"].raw_reads == frozenset()
    assert compiled.rows[f"{SPEC}#xform"].equation.origin == "specification#derived"


def test_f6s_a4_htr_t_x_form_row_at_the_closed_form() -> None:
    """(R): the X-form row's |r| <= 1e-12 x its largest |term| at HTR-T's closed form (the XP
    point opened there)."""
    problem = mode_sheet(N1, "T", 350.0).problem()
    values = _start_values(problem, N1, 350.0, float(H_HTR))
    values[DUTY] = Q_HTR
    x = np.array([values.get(v, 0.0) for v in problem.variable_ids])
    problem.model.open(f"{SPEC}#xp", problem.point_inputs(f"{SPEC}#xp", x))
    found = dict(zip(problem.row_ids, problem.residual(x), strict=True))
    term = abs(M * 3 * float(H_HTR))
    relative = {r: abs(found[r]) / term for r in (f"{SPEC}#xform", "heater.htr_energy")}
    print(f"\nHTR-R(T) |r|/max|term|: {relative}")
    assert max(relative.values()) <= 1e-12


def test_f6s_a4_htr_t_mode() -> None:
    """HTR-T: VERIFIED; ĥ_O within τ_E/ṁ and Q within τ_E of the registration (S); T_O 350 K,
    β and the vapour amounts (P)."""
    sheet, problem, result = run_t_mode(N1, 350.0)
    assert result.outcome == "CONVERGED", result.message
    certificate = certified(sheet, problem, result)
    point = {p.connection: p for p in certificate.stream_points}["O"]
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    q = problem.at(DUTY, result.x)
    vapour = dict(point.amounts)["VAPOR"]
    total = sum(Decimal(a) for _, a in point.amounts)
    beta = Decimal(vapour) / total
    xp = problem.model.evaluate(f"{SPEC}#xp", problem.point_inputs(f"{SPEC}#xp", result.x))
    signature = problem.model.signature(f"{SPEC}#xp")
    vapour_amounts = xp.phase_amounts[signature.index("VAPOR")]
    status = certificate.certificate.verification_status
    bound = tau_e(N1, N1)
    print(
        f"\nHTR-T: {status}; ĥ_O {h!r} (|d| {abs(Decimal(h) - H_HTR):.2e}, bound "
        f"{bound / (M * 3):.2e}); Q {q!r} (|d| {abs(Decimal(q) - Decimal(Q_HTR)):.2e}, bound "
        f"{bound:.2e}); T_O {point.temperature!r}; β {beta:.17f} (|d| "
        f"{abs(beta - BETA_HTR):.2e}); XP {signature} n_V {vapour_amounts!r}"
    )
    assert status == "VERIFIED"
    assert abs(Decimal(h) - H_HTR) <= Decimal(bound / (M * 3))
    assert abs(Decimal(q) - Decimal(Q_HTR)) <= Decimal(bound)
    assert abs(Decimal(point.temperature) - 350) <= Decimal("3e-9")
    assert abs(beta - BETA_HTR) <= Decimal("1e-10")
    for found, registered in zip(vapour_amounts, VAPOUR_HTR, strict=True):
        assert abs(Decimal(found) - registered) <= Decimal("1e-10")


def test_f6s_a4_pure_b_at_saturation_is_degenerate() -> None:
    """Pure B at P_r with T_spec = 360 K = T_sat(P_r): (T, P) does not fix the state; the XP
    point's opening refuses `specification_degenerate(htr_out)`, typed (not a solver failure)."""
    with pytest.raises(StatePointRefusedError) as refused:
        run_t_mode(PURE_B, 360.0)
    print(f"\npure B, 360 K: {refused.value.coded}")
    assert refused.value.coded == Coded("specification_degenerate", {"specification": SPEC})


@pytest.mark.parametrize(("t", "refused"), [(360.0, True), (359.0, False)])
def test_a_claim_at_saturation_is_refused_as_open_refuses_it(t: float, refused: bool) -> None:
    """STAB1 review should-fix 3: the verifier's opening at a claim (`open_claimed`) applies
    sheet C3 as `open` does. The claim is the flash's own answer at x (pure B, T_spec, P_r):
    at 360 K = T_sat both openings refuse `specification_degenerate(htr_out)`; at 359 K neither
    does."""
    problem = mode_sheet(PURE_B, "T", t).problem()
    values = _start_values(problem, PURE_B, t, 0.0)
    x = np.array([values.get(v, 0.0) for v in problem.variable_ids])
    point = f"{SPEC}#xp"
    inputs = problem.point_inputs(point, x)
    found = problem.model.discover(point, inputs)
    claim = ClaimedState(
        tuple(phase.render() for phase in found.signature),
        found.temperature,
        P_R,
        tuple(ClaimedSlot(o.phase.family, 0, o.n) for o in found.phases),
    )
    print(f"\nclaim at {t} K: {claim}; flash tm_min {found.stability.tm_min!r}")
    if not refused:
        problem.model.open(point, inputs)
        assert problem.model.open_claimed(point, inputs, claim) is not None
        return
    with pytest.raises(StatePointRefusedError) as by_open:
        problem.model.open(point, inputs)
    with pytest.raises(StatePointRefusedError) as by_claim:
        problem.model.open_claimed(point, inputs, claim)
    expected = Coded("specification_degenerate", {"specification": SPEC})
    assert by_open.value.coded == by_claim.value.coded == expected


def test_f6s_a4_pure_b_off_saturation_is_not_degenerate() -> None:
    """The control: T_spec = 359 K fixes a liquid state, ĥ_O the closed form's within τ_E/ṁ.
    The grade is `VERIFIED`: the verifier judges the one-component support of the C = 3 sheet
    method on its face (ruling 9, LINE07-X08-R8; `UNVERIFIED` before, finding F6-W5b2b-F4)."""
    sheet, problem, result = run_t_mode(PURE_B, 359.0)
    assert result.outcome == "CONVERGED", result.message
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    closed = closed_state(PURE_B, 359.0, P_R).h
    assert abs(Decimal(h) - closed) <= Decimal(tau_e(PURE_B, PURE_B) / M)
    certificate = certified(sheet, problem, result).certificate
    not_passing = {c.id for c in certificate.checks if c.result not in ("pass", "not_applicable")}
    stability = next(c for c in certificate.checks if c.id.endswith(f"{SPEC}#xp.stability"))
    print(f"\npure B, 359 K: ĥ_O {h!r}; {certificate.verification_status}; tm* {stability.value!r}")
    assert not_passing == set()
    assert stability.result == "pass" and stability.value is not None and stability.value > 0.0
    assert certificate.verification_status == "VERIFIED"


def test_f6s_a4_quality_edge_is_refused_typed() -> None:
    """Quality 0 on pure B: the split face's edge is refused typed at the XP point's opening
    (W3 rulings §17.4 item 2: the incipient's family is inactive, Q5.R7)."""
    problem = mode_sheet(PURE_B, "vapor_fraction", 0.0).problem()
    values = _start_values(problem, PURE_B, 360.0, 0.0)
    x = np.array([values.get(v, 0.0) for v in problem.variable_ids])
    point = f"{SPEC}#xp"
    with pytest.raises(StatePointRefusedError) as refused:
        problem.model.open(point, problem.point_inputs(point, x))
    assert refused.value.coded == Coded(
        "construct_unavailable",
        {"construct": "state_point:PBETA:split_edge", "foundation": "design-lane"},
    )


def run_quality_b25(beta0: float = 0.25) -> tuple[Sheet, Any, Any]:
    """Pure B at quality 0.25, the X input started at `beta0` (its pinned value by default)."""
    sheet = mode_sheet(PURE_B, "vapor_fraction", 0.25)
    problem = sheet.problem()
    values = {**_start_values(problem, PURE_B, 360.0, 0.0), f"{SPEC}~x[vapor_fraction]": beta0}
    result = solve_from(problem, start(problem, values))
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


def test_f6s_a4_quality_b25() -> None:
    """Pure B, β = 0.25: ĥ_O = FLS-B25's ĥ (R). The X input starts at its pinned value."""
    _, problem, result = run_quality_b25()
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    print(f"\nquality 0.25: h_O {h!r} rel {abs(Decimal(h) - H_B25) / abs(H_B25):.2e}")
    assert abs(Decimal(h) - H_B25) <= Decimal("1e-12") * abs(H_B25)


def test_w3r5_a4_policy_without_dimensionless_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """W3R5.A4 (W3 rulings §18.3): a policy without the two `dimensionless` entries is still
    refused before the solve, `PolicyScalesError` naming the kind."""
    policy = sheet_method.RUN_POLICY
    monkeypatch.setattr(
        sheet_method,
        "RUN_POLICY",
        dataclasses.replace(
            policy,
            scales={k: v for k, v in policy.scales.items() if k != "dimensionless"},
            residual_tolerances={
                k: v for k, v in policy.residual_tolerances.items() if k != "dimensionless"
            },
        ),
    )
    with pytest.raises(PolicyScalesError, match="'dimensionless'"):
        mode_sheet(PURE_B, "vapor_fraction", 0.25).problem()


@pytest.mark.parametrize("beta0", [0.20, 0.30])
def test_w3r5_a5_pin_row_floor(beta0: float) -> None:
    """W3R5.A5 (W3 rulings §18.2): off-pin starts converge onto the pin, x[β] within one ulp of
    1.0 of β* = 0.25 (measured 0.0)."""
    _, problem, result = run_quality_b25(beta0)
    beta = problem.at(f"{SPEC}~x[vapor_fraction]", result.x)
    print(f"\nstart {beta0}: x[beta] {beta!r}, |x - 0.25| {abs(beta - 0.25)!r}")
    assert abs(beta - 0.25) <= 2.2e-16


def _vapour_moved(by: float) -> Any:
    """The claim seam: the XP point's VAPOR slot's amount of B moved by `by` (mol/s)."""

    def seam(claims: Mapping[str, ClaimedState | str]) -> dict[str, ClaimedState | str]:
        claim = claims[XP]
        assert isinstance(claim, ClaimedState)
        slots = tuple(
            ClaimedSlot(s.model, s.root, (s.n[0], s.n[1] + by, s.n[2])) if label == "VAPOR" else s
            for label, s in zip(claim.signature, claim.slots, strict=True)
        )
        return {**claims, XP: dataclasses.replace(claim, slots=slots)}

    return seam


def test_f6s_a4_quality_b25_certified() -> None:
    """W3S1.V1 (W3 rulings §17.7): the quality case VERIFIED, its βP spec row β* n − n_V within
    `KIND_TOLERANCE["molar_flow"]`; the claim's VAPOR amount moved by 10 × that tolerance fails
    the row."""
    sheet, problem, result = run_quality_b25()
    tolerance = KIND_TOLERANCE["molar_flow"]
    row = f"phase_admissibility.{XP}.spec"
    certified_run = certified(sheet, problem, result).certificate
    checks = {c.id: c for c in certified_run.checks}
    moved = certify(evidence(sheet, problem, result), claim_override=_vapour_moved(10 * tolerance))
    mutant = {c.id: c for c in moved.certificate.checks}
    print(
        f"\nV1: {certified_run.verification_status}; spec {checks[row].value!r} (tolerance "
        f"{tolerance!r}); VAPOR + 10 tol: spec {mutant[row].result} {mutant[row].value!r}, "
        f"{moved.certificate.verification_status}"
    )
    assert certified_run.verification_status == "VERIFIED"
    assert checks[row].result == "pass" and checks[row].tolerance == tolerance
    assert checks[row].value is not None and abs(checks[row].value) <= tolerance
    assert f"phase_admissibility.{XP}.saturation" not in checks  # β* = 0.25 is not an edge
    assert mutant[row].result == "fail"
    assert moved.certificate.verification_status != "VERIFIED"


def _dormant(h0: float | None = None) -> tuple[Sheet, Any, Any]:
    """The dormant inlet from upstream propagation's start (ĥ_O = ĥ_I, as the route seeds a
    heater's outlet), or from ĥ_O = `h0`."""
    sheet, problem, result = run_t_mode(ZERO, 350.0, h0=_h_in(ZERO) if h0 is None else h0)
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


def test_f6s_a4_c5_dormant_inlet_t_mode() -> None:
    """C5: `heater_dormant` swaps the X-form row (not `htr_energy`) for ĥ_O's label, reported
    `not_applicable(zero_flow)`; ĥ_O bitwise ĥ_I, Q = +0.0 (B)."""
    _, problem, result = _dormant()
    (label,) = problem.compiled.labels[("heater", "heater_dormant")]
    o = ids(problem.topology.layouts["O"])
    h, q = problem.at(o["h"], result.x), problem.at(DUTY, result.x)
    print(
        f"\nHTR-T dormant: ĥ_O {h!r}, ĥ_I {_h_in(ZERO)!r}, Q {q!r}; swapped {label.swapped} "
        f"{label.report}; labelled {sorted(problem.labelled)}; rows {problem.row_ids[-3:]}"
    )
    assert (label.swapped, label.report) == (f"{SPEC}#xform", ("not_applicable", "zero_flow"))
    assert "heater.htr_energy" in problem.row_ids
    assert f"{SPEC}#xform" not in problem.row_ids
    assert problem.swapped_rows(result.x) == ()  # a specification's row is never tested
    assert _bits(h) == _bits(_h_in(ZERO))
    assert _bits(q) == _bits(0.0)
    assert problem.labelled == frozenset({o["h"]})


def test_f6s_a4_c5_dormant_certificate_has_no_limitation() -> None:
    """The dormant T-mode certificate: the XP point's D-S6 (5) row `not_applicable(ZERO_FLOW)`;
    every other check passes or is `not_applicable`; check (8) screens the opened system (ruling
    LINE07-F6-cert R6) with no limitation (finding F6-W5b2-F1 closed)."""
    sheet, problem, result = _dormant()
    certificate = certified(sheet, problem, result).certificate
    checks = {c.id: c for c in certificate.checks}
    other = {(c.id, c.result, c.reason) for c in certificate.checks}
    other = {c for c in other if c[1] not in ("pass", "not_applicable")}
    row = checks[f"phase_admissibility.{SPEC}#xp"]
    print(f"\nHTR-T dormant certificate: {certificate.verification_status}; {other}")
    assert (row.result, row.reason) == ("not_applicable", "ZERO_FLOW")
    assert other == set()
    assert certificate.limitations == ()


def test_f6s_a4_c5_dormant_from_a_far_start_is_bitwise() -> None:
    """A form present at the start reaches its label by a Newton step, one ulp off from
    ĥ_O = 1e6 (finding F6-W5b2b-F3); the settle pass makes it the copy (LINE07-X08 ruling 11)."""
    _, problem, result = _dormant(1.0e6)
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    assert _bits(h) == _bits(_h_in(ZERO))


@pytest.mark.parametrize("at", STARTS)
def test_f6s_a4_c5_dormant_from_every_start_is_bitwise(at: str) -> None:
    """C5's dormant label from each measured ĥ_O (LINE07-X08 ruling 11): ĥ_O bitwise ĥ_I."""
    _, problem, result = _dormant(start_h(at, _h_in(ZERO)))
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    assert _bits(h) == _bits(_h_in(ZERO)), (h, _h_in(ZERO))


def test_f6s_a4_c5_dormant_t_mode_certifies() -> None:
    sheet, problem, result = _dormant()
    assert certified(sheet, problem, result).certificate.verification_status == "VERIFIED"
