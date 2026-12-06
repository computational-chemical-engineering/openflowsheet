"""F6-W5b4b (ruling LINE07-F6-cert, CERT-2): the v2 certificate at routed outlets on `std.flash`
through `run_v2_compiled` (the sheet method at C = 3, `test_std_flash`'s route).

The verifier routes the drum from `x` (R3: `discover` on the fresh model, `routing.route`), puts
each routed row `x[port_k] - Σ n_p,k` and each `fls_h_<port>` (declared ṁ ĥ, minus Σ n_p h_p of
its own assignment, DECISION F6-W5b4b-1) in check (1) and in check (8)'s matrix (R6), compares
the run's claimed `phase_routing` with its own (R7, R8), and grades a dormant drum's routing
`not_applicable(ZERO_FLOW)` (R10). Gates CR-1 to CR-7 with the amendments of DECISION
LINE07-W5b4b-gates:

- CR-1 FLS-B75 (one-component support): the routing check and every routed and `fls_h` row
  pass; the not-passing set is F6-W5b2b-F4's `unsupported` set alone.
- CR-1b FLS-1 in duty (C = 3, two-phase): `VERIFIED`, `vapor` {VAPOR}, `liquid` {LIQUID}.
- CR-2 the subcooled drum: `vapor` empty, `flash_outlet_vapor` selected, its label row bitwise
  0.0, `VERIFIED`.
- CR-3 (N7) the outlets' full states exchanged: the routed rows whose sides differ and both
  `fls_h` rows fail, nothing else.
- CR-4 (N8) the claim's port lists exchanged: the routing check alone; (N9) both: the routed rows
  and the routing check.
- CR-5 (N10) D9's vapour-family step dropped in the verifier (DECISION F6-W5b4a2-2's variant):
  CR-1 and CR-1b fail on their routed rows.
- CR-6 the dormant drum: `VERIFIED`, the routing check `not_applicable` `ZERO_FLOW`, nothing
  discovered or evaluated at the drum, the Q1.A9 counter unmoved through certification.
- CR-7 the verifier's opened residual and Jacobian bitwise `V2Problem.residual/jacobian` at the
  run's final opening (an entry two phases sum into may differ by <= 2 ulp, O3: logged).
"""

from __future__ import annotations

import math
import struct
from collections import Counter
from dataclasses import replace
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import ids
from test_std_flash import (
    _fls_1_duty,
    _pure_b,
    _run,
    _subcooled,
    flash_revision,
)
from test_std_flash import evaluations as _evaluations
from test_std_flash import sheet_route as _sheet_route

from openflowsheet.material.model import LABEL_INPUTS, MaterialModel
from openflowsheet.units_v2 import routing
from openflowsheet.verify import v2_certificate
from openflowsheet.verify.v2_certificate import Certified, certify

ROUTING: Final = "phase_admissibility.flash.phase_routing"
ROUTED: Final = tuple(
    f"residual.flash.route_{port}_{k}" for port in ("vapor", "liquid") for k in range(3)
)
FLS_H: Final = ("residual.flash.fls_h_vapor", "residual.flash.fls_h_liquid")
#: F6-W5b2b-F4: one-component support at the pure-B feed and drum (parked for the design lane).
F4: Final = frozenset(
    (f"phase_admissibility.{point}.{check}", "unsupported")
    for point in ("feed#feed", "flash#drum")
    for check in ("equilibrium", "spec", "stability")
)


@pytest.fixture
def sheet_route(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    return _sheet_route.__wrapped__(monkeypatch)  # type: ignore[no-any-return]


@pytest.fixture
def evaluations(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    return _evaluations.__wrapped__(monkeypatch)  # type: ignore[no-any-return]


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _checks(certified: Certified) -> dict[str, Any]:
    return {c.id: c for c in certified.certificate.checks}


def _failing(certified: Certified) -> set[str]:
    return {c.id for c in certified.certificate.checks if c.result == "fail"}


def _not_passing(certified: Certified) -> set[tuple[str, str]]:
    return {
        (c.id, c.result)
        for c in certified.certificate.checks
        if c.result not in ("pass", "not_applicable")
    }


def _routed_pass(certified: Certified) -> None:
    """The routing check and every routed and `fls_h` row present and passing."""
    checks = _checks(certified)
    for check_id in (ROUTING, *ROUTED, *FLS_H):
        assert checks[check_id].result == "pass", (check_id, checks[check_id])
    assert not checks[ROUTING].near_threshold


def _case(name: str) -> Any:
    return {"B75": lambda: _pure_b("FLS-B75"), "FLS-1": _fls_1_duty}[name]()


def _exchanged(found: Any) -> tuple[float, ...]:
    """The run's `x` with the full states (amounts, ĥ, P) of `V` and `L` exchanged."""
    problem = found.problem
    v, liquid = (ids(problem.topology.layouts[c]) for c in ("V", "L"))
    at = {vid: i for i, vid in enumerate(problem.variable_ids)}
    x = list(found.evidence.x)
    pairs = [*zip(v["n"], liquid["n"], strict=True), (v["h"], liquid["h"]), (v["P"], liquid["P"])]
    for a, b in pairs:
        x[at[a]], x[at[b]] = x[at[b]], x[at[a]]
    return tuple(x)


def _differing(found: Any) -> set[str]:
    """CR-3's expected failing ids: the routed rows whose two sides differ, both `fls_h` rows."""
    problem, x = found.problem, found.result.x
    v, liquid = (ids(problem.topology.layouts[c]) for c in ("V", "L"))
    differ = {
        f"residual.flash.route_{port}_{k}"
        for k, (a, b) in enumerate(zip(v["n"], liquid["n"], strict=True))
        if problem.at(a, x) != problem.at(b, x)
        for port in ("vapor", "liquid")
    }
    return differ | set(FLS_H)


def _swapped_claim(found: Any) -> tuple[tuple[str, str, str], ...]:
    """The run's claim with the routing's port lists exchanged."""
    assignment = found.problem._assignments["flash"]  # noqa: SLF001
    (p, a), (q, b) = assignment.ports
    rendering = replace(assignment, ports=((p, b), (q, a))).render()
    claimed = tuple(
        (c, s, rendering if c == "phase_routing" else v) for c, s, v in found.evidence.claimed
    )
    assert claimed != found.evidence.claimed
    return claimed


# -- CR-1, CR-1b, CR-2 --


def test_cr1_b75_routed_rows_pass(sheet_route: dict[str, Any]) -> None:
    """CR-1: FLS-B75: the routing check and every routed and `fls_h` row pass; the grade is
    `VERIFIED` but for F6-W5b2b-F4's `unsupported` set (`test_std_flash` keeps that strict
    xfail)."""
    found = _case("B75")
    checks = _checks(found.certified)
    print(
        f"\nCR-1 B75: {found.certificate.verification_status}; not passing "
        f"{sorted(_not_passing(found.certified))}; routing {checks[ROUTING].reason!r}; "
        + "; ".join(f"{i.split('.')[-1]} {checks[i].value!r}" for i in (*ROUTED, *FLS_H))
    )
    _routed_pass(found.certified)
    assert _not_passing(found.certified) == F4
    assert found.certificate.verification_status == "UNVERIFIED"


def test_cr1b_fls_1_duty_is_verified(sheet_route: dict[str, Any]) -> None:
    """CR-1b: FLS-1 in duty through the route: `VERIFIED`, D9's ports, every routed row
    passing."""
    found = _case("FLS-1")
    assignment = found.problem._assignments["flash"]  # noqa: SLF001
    checks = _checks(found.certified)
    print(
        f"\nCR-1b FLS-1: {found.certificate.verification_status}; {assignment.render()}; "
        + "; ".join(f"{i.split('.')[-1]} {checks[i].value!r}" for i in (*ROUTED, *FLS_H))
    )
    assert assignment.port("vapor") == ("VAPOR",) and assignment.port("liquid") == ("LIQUID",)
    _routed_pass(found.certified)
    assert found.certificate.verification_status == "VERIFIED"


def test_cr2_subcooled_drum_is_verified(sheet_route: dict[str, Any]) -> None:
    """CR-2: FEED-1, Q = 0: `vapor` empty, `flash_outlet_vapor` present, its label row bitwise
    0.0; `VERIFIED`."""
    found = _subcooled()
    checks = _checks(found.certified)
    label = checks["residual.flash.h_label_vapor"]
    print(
        f"\nCR-2: {found.certificate.verification_status}; h_label_vapor {label.value!r}; "
        f"routing {found.problem._assignments['flash'].render()}"  # noqa: SLF001
    )
    assert found.problem._assignments["flash"].port("vapor") == ()  # noqa: SLF001
    assert checks["phase_admissibility.flash.zero_flow_form.flash_outlet_vapor"].result == "pass"
    assert _bits(label.value) == _bits(0.0)
    assert checks[ROUTING].result == "pass"
    assert found.certificate.verification_status == "VERIFIED"


# -- CR-3, CR-4 (N7, N8, N9) --


@pytest.mark.parametrize("case", ["B75", "FLS-1"])
def test_cr3_exchanged_outlets_fail_their_routed_rows(
    sheet_route: dict[str, Any], case: str
) -> None:
    """CR-3 (N7): the outlets' full states exchanged: the failing ids are exactly the routed
    rows whose sides differ and both `fls_h` rows; the balances and the routing check pass."""
    found = _case(case)
    certified = certify(replace(found.evidence, x=_exchanged(found)))
    checks = _checks(certified)
    print(f"\nCR-3 {case}: failing {sorted(_failing(certified))}")
    assert _failing(certified) == _differing(found)
    assert checks[ROUTING].result == "pass"
    for check in certified.certificate.checks:
        if check.id.startswith(("material_balance.", "energy_balance.")):
            assert check.result == "pass", check


@pytest.mark.parametrize("case", ["B75", "FLS-1"])
def test_cr4_n8_exchanged_claim_fails_the_routing_check(
    sheet_route: dict[str, Any], case: str
) -> None:
    """CR-4 (N8): the claim's port lists exchanged: the failing ids are exactly the routing
    check, `selection_mismatch(run=<claim>, state=<verifier's>)`."""
    found = _case(case)
    certified = certify(replace(found.evidence, claimed=_swapped_claim(found)))
    reason = _checks(certified)[ROUTING].reason
    print(f"\nCR-4 N8 {case}: failing {sorted(_failing(certified))}; {reason}")
    assert _failing(certified) == {ROUTING}
    assert certified.certificate.verification_status == "FAILED"


@pytest.mark.parametrize("case", ["B75", "FLS-1"])
def test_cr4_n9_consistent_forgery_fails(sheet_route: dict[str, Any], case: str) -> None:
    """CR-4 (N9): CR-3's `x` with N8's claim: the routed rows and the routing check all fail."""
    found = _case(case)
    forged = replace(found.evidence, x=_exchanged(found), claimed=_swapped_claim(found))
    certified = certify(forged)
    print(f"\nCR-4 N9 {case}: failing {sorted(_failing(certified))}")
    assert _failing(certified) == _differing(found) | {ROUTING}


# -- CR-5 (N10) --


@pytest.mark.parametrize("case", ["B75", "FLS-1"])
def test_cr5_n10_verifier_without_the_vapour_family_fails_routed_rows(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    """CR-5 (N10, DECISION F6-W5b4a2-2's variant in the verifier): D9's vapour-family step
    dropped (every slot by ordinal over `light_to_heavy`) routes VAPOR and LIQUID both to
    `liquid`; the run's certificate fails on its routed rows, named."""
    found = _case(case)

    def by_ordinal(phases):  # type: ignore[no-untyped-def]
        return (), tuple(p.id for p in phases), ()

    monkeypatch.setattr(routing, "_groups", by_ordinal)
    certified = certify(found.evidence)
    failing = _failing(certified)
    print(f"\nCR-5 {case}: {certified.certificate.verification_status}; failing {sorted(failing)}")
    problem, x = found.problem, found.result.x
    vapour = ids(problem.topology.layouts["V"])["n"]
    moved = {
        f"residual.flash.route_{port}_{k}"
        for k, vid in enumerate(vapour)
        if problem.at(vid, x) != 0.0
        for port in ("vapor", "liquid")
    }
    assert certified.certificate.verification_status == "FAILED"
    assert failing == moved | set(FLS_H) | {ROUTING}


# -- CR-6 --


def test_cr6_dormant_drum(
    sheet_route: dict[str, Any], evaluations: Counter[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """CR-6: the dormant drum in duty: `VERIFIED`; the routing check `not_applicable`
    `ZERO_FLOW`; the routed rows pass; the drum never discovered nor evaluated and the Q1.A9
    counter unmoved through certification."""
    found = _run(flash_revision((0.0, 0.0, 0.0), 300.0, 0.0))
    discovered: Counter[str] = Counter()
    original = MaterialModel.discover

    def spy(self: MaterialModel, point: str, inputs: Any) -> Any:
        discovered[point] += 1
        return original(self, point, inputs)

    monkeypatch.setattr(MaterialModel, "discover", spy)
    before, counted = LABEL_INPUTS.count, dict(evaluations)
    certified = certify(found.evidence)
    checks = _checks(certified)
    print(
        f"\nCR-6: {certified.certificate.verification_status}; routing {checks[ROUTING].result} "
        f"{checks[ROUTING].reason}; Q1.A9 {LABEL_INPUTS.count - before}; discovered "
        f"{dict(discovered)}; evaluations {counted} -> {dict(evaluations)}"
    )
    assert certified.certificate.verification_status == "VERIFIED"
    assert (checks[ROUTING].result, checks[ROUTING].reason) == ("not_applicable", "ZERO_FLOW")
    for check_id in ROUTED:
        assert checks[check_id].result == "pass"
    assert LABEL_INPUTS.count == before
    assert discovered["flash#drum"] == 0 and evaluations["flash#drum"] == 0


# -- CR-7 --


def _ulps(a: float, b: float) -> int:
    def ordinal(value: float) -> int:
        bits = struct.unpack("<q", struct.pack("<d", value))[0]
        return bits if bits >= 0 else -(bits & 0x7FFFFFFFFFFFFFFF)

    return abs(ordinal(a) - ordinal(b))


@pytest.mark.parametrize("case", ["B75", "FLS-1", "subcooled", "dormant"])
def test_cr7_the_opened_routed_system_is_the_run_s(sheet_route: dict[str, Any], case: str) -> None:
    """CR-7: the verifier's opened residual and Jacobian at `x` against `V2Problem.residual` and
    `.jacobian` at the run's final opening: residual bitwise, CSC structure bitwise, values
    bitwise but for an entry two or more phases sum into (<= 2 ulp, logged); the routing check
    near threshold iff the verifier's `route` flags it ("not exercised" otherwise)."""
    found = {
        "B75": lambda: _case("B75"),
        "FLS-1": lambda: _case("FLS-1"),
        "subcooled": _subcooled,
        "dormant": lambda: _run(flash_revision((0.0, 0.0, 0.0), 300.0, 0.0)),
    }[case]()
    verifier = v2_certificate._Verifier(found.evidence)  # noqa: SLF001
    verifier.compiled_checks()
    assert verifier.opened is not None
    residual, matrix = verifier.opened
    x = np.array(found.evidence.x, dtype=np.float64)
    run_residual, run_matrix = found.problem.residual(x), found.problem.jacobian(x)
    assert [_bits(v) for v in residual] == [_bits(float(v)) for v in run_residual]
    for field in ("indices", "indptr"):
        assert getattr(matrix, field).tobytes() == getattr(run_matrix, field).tobytes(), field
    differing = [
        (i, _ulps(float(a), float(b)))
        for i, (a, b) in enumerate(zip(matrix.data, run_matrix.data, strict=True))
        if _bits(float(a)) != _bits(float(b))
    ]
    routing_check = verifier.routing["flash"]
    print(
        f"\nCR-7 {case}: rows {len(residual)}, nnz {matrix.nnz}, differing entries "
        f"{differing}; routing {routing_check.rendering} near_threshold "
        f"{routing_check.near_threshold}"
    )
    assert all(ulps <= 2 for _, ulps in differing)
    assert not any(math.isnan(v) for v in residual)
