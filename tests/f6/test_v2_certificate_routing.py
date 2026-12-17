"""F6-W5b4b (ruling LINE07-F6-cert, CERT-2): the v2 certificate at routed outlets on `std.flash`
through `run_v2_compiled` (the sheet method at C = 3, `test_std_flash`'s route).

The verifier routes the drum from `x` (R3: `discover` on the fresh model, `routing.route`), puts
each routed row `x[port_k] - Σ n_p,k` and each `fls_h_<port>` (declared ṁ ĥ, minus Σ n_p h_p of
its own assignment, DECISION F6-W5b4b-1) in check (1) and in check (8)'s matrix (R6), compares
the run's claimed `phase_routing` with its own (R7, R8), and grades a dormant drum's routing
`not_applicable(ZERO_FLOW)` (R10). Gates CR-1 to CR-7 with the amendments of DECISION
LINE07-W5b4b-gates:

- CR-1 FLS-B75 (one-component support): the routing check and every routed and `fls_h` row
  pass; `VERIFIED` (F6-W5b2b-F4's `unsupported` set closed by LINE07-X08-R8, ruling 9).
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

import dataclasses
import math
import struct
from collections import Counter
from dataclasses import replace
from typing import Any, Final

import numpy as np
import pytest
from probe_routed_units import POINT, UNIT, Drum
from routed_support import (
    ELEMENTAL,
    POLICY,
    REFERENCE,
    SUBSTREAM,
    P,
    Z,
    method,
    x08_lock,
)
from sheet_method import ids
from test_route_c3 import (
    PRESSURE,
    _connection,
    _fixed,
    _instance,
    _quantity,
    _SheetMaterial,
    revision,
)
from test_std_flash import (
    TEMPERATURE,
    _fls_1_duty,
    _pure_b,
    _run,
    _subcooled,
    flash_revision,
)
from test_std_flash import evaluations as _evaluations
from test_std_flash import sheet_route as _sheet_route

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.material.layout import ComponentFacts, MaterialFacts
from openflowsheet.material.model import LABEL_INPUTS, Composition, MaterialModel
from openflowsheet.material.scales import energy_scales
from openflowsheet.methods.native import compose_method
from openflowsheet.std.flash import ROUTING as FLASH_ROUTING
from openflowsheet.units_v2 import routing
from openflowsheet.units_v2.routing import Routing
from openflowsheet.verify import v2_certificate
from openflowsheet.verify.v2_certificate import Certified, certify

ROUTING: Final = "phase_admissibility.flash.phase_routing"
ROUTED: Final = tuple(
    f"residual.flash.route_{port}_{k}" for port in ("vapor", "liquid") for k in range(3)
)
FLS_H: Final = ("residual.flash.fls_h_vapor", "residual.flash.fls_h_liquid")
#: ADR 0081 D5 (E-VS1-12.1; orchestrator ruling VS1-WO3-Q2, a registered class re-taken on
#: wp/STAB1): under a routing mutation the outlet streams are judged on their port's claim and
#: fail `stream_point_inconsistent(<c>, n)`; the status was FAILED before and stays FAILED.
STREAMS: Final = frozenset({"stream_point.V", "stream_point.L"})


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
    `VERIFIED` (F6-W5b2b-F4's `unsupported` feed and drum rows closed by LINE07-X08-R8)."""
    found = _case("B75")
    checks = _checks(found.certified)
    print(
        f"\nCR-1 B75: {found.certificate.verification_status}; not passing "
        f"{sorted(_not_passing(found.certified))}; routing {checks[ROUTING].reason!r}; "
        + "; ".join(f"{i.split('.')[-1]} {checks[i].value!r}" for i in (*ROUTED, *FLS_H))
    )
    _routed_pass(found.certified)
    assert _not_passing(found.certified) == set()
    assert found.certificate.verification_status == "VERIFIED"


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
    assert _failing(certified) == _differing(found) | STREAMS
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
    assert _failing(certified) == _differing(found) | {ROUTING} | STREAMS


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
    assert failing == moved | set(FLS_H) | {ROUTING} | STREAMS


def test_r3_a_phase_the_fresh_signature_lacks_fails_every_routed_row(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """R3: an assignment naming a phase the fresh signature does not hold fails every routed and
    `fls_h` row `routing_phase_not_open(<phase>)`; the routing check is
    `unsupported(routing_undetermined)` (DECISION F6-W5b4b-2), check (8) `INCONCLUSIVE`."""
    found = _case("FLS-1")
    original = v2_certificate.route

    def foreign(entry: Any, phases: Any) -> Any:
        routed = original(entry, phases)
        ports = tuple(
            (port, ("FLUID.9",) if port == "vapor" else found_)
            for port, found_ in routed.assignment.ports
        )
        return replace(routed, assignment=replace(routed.assignment, ports=ports))

    monkeypatch.setattr(v2_certificate, "route", foreign)
    certified = certify(found.evidence)
    checks = _checks(certified)
    reasons = {checks[i].reason for i in (*ROUTED, *FLS_H)}
    print(
        f"\nR3 foreign phase: {certified.certificate.verification_status}; failing "
        f"{sorted(_failing(certified))}; {reasons}; routing {checks[ROUTING].result} "
        f"{checks[ROUTING].reason}; regularity {certified.certificate.regularity.status} "
        f"{certified.certificate.regularity.inconclusive_reason}"
    )
    assert _failing(certified) == {*ROUTED, *FLS_H}
    assert reasons == {"routing_phase_not_open(FLUID.9)"}
    assert (checks[ROUTING].result, checks[ROUTING].reason) == (
        "unsupported",
        "routing_undetermined",
    )
    assert certified.certificate.regularity.inconclusive_reason == "routing_undetermined"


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


# -- E-F6-10 (e): `cubic.pr-v1` water/n-hexane at 300 K, 5 bar in `std.flash`, through the route --
# X08 registration PR-LL (X08.A17 (e)): W and H (n-hexane-like), not PR-INV's HO (LINE07-W5b4b-ho).

PR_COMPONENTS: Final = ("W", "H")
PR_MASSES: Final = {c: float(REFERENCE["inputs"]["PR"]["M"][c]) for c in PR_COMPONENTS}
PR_LOCK: Final = x08_lock(PR_COMPONENTS)
PR_RECORDS: Final = {c["id"]: c["record"] for c in PR_LOCK.document["components"]}


def _pr_fresh() -> tuple[MaterialModel, Any]:
    """A fresh `cubic.pr-v1` composition on W, H (PR-LL) and its model."""
    descriptor = method("cubic.pr-v1")
    provider = compose_method(descriptor, PR_LOCK, SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return MaterialModel(PR_LOCK, [composition], energy_scales(POLICY)), provider


@dataclasses.dataclass(frozen=True)
class _PrMaterial(_SheetMaterial):
    """The route's `_Material` on `cubic.pr-v1` over W, H (X08's lock)."""

    @property
    def descriptor(self) -> Any:
        return type("Descriptor", (), {"id": "cubic.pr-v1"})()

    def fresh(self) -> Any:
        return _pr_fresh()


def _pr_revision(z: tuple[float, ...], t: float, p: float) -> dict[str, Any]:
    """feed (z, t, p) -> flash (Q 0, ΔP 0) -> sinks on `V`, `L`, on W, H."""
    feed = _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", t, TEMPERATURE),
            "p_spec": _quantity("pressure", "Pa", p, PRESSURE),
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
    amounts = [
        _fixed(f"n_I_{c}", f"I@{SUBSTREAM}~n[{c}]", "molar_flow", "mol/s", a)
        for c, a in zip(PR_COMPONENTS, z, strict=True)
    ]
    specifications = [*amounts, _fixed("q_flash", "flash~Q[duty]", "heat_rate", "W", 0.0)]
    document = revision([feed, drum, *sinks], connections, specifications)
    document["component_set"]["components"] = [
        {"id": c, "record": PR_RECORDS[c]} for c in PR_COMPONENTS
    ]
    for definition in document["materials"]["definitions"]:
        for substream in definition["substreams"]:
            substream["components"] = list(PR_COMPONENTS)
    return document


@pytest.fixture
def pr_route(sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    facts = MaterialFacts(
        PR_COMPONENTS, {c: ComponentFacts("mol", PR_MASSES[c]) for c in PR_COMPONENTS}, {}
    )
    monkeypatch.setattr(route, "_material", lambda r, s, scales: _PrMaterial(scales))
    monkeypatch.setattr(route, "_facts", lambda r, lock: facts)


def test_e_f6_10_e_through_the_route(pr_route: None) -> None:
    """E-F6-10 (e) through `run_v2_compiled`: water/n-hexane (z = (0.5, 0.5)) at 300 K, 5 bar,
    Q = 0. The routed reads, the run's and the certificate's, take n_p, h_p by slot from the
    point's channels (LINE07-X08 ruling 5; round 2, ruling 1), and the chain's per-phase outputs
    are pooled over FLUID, FLUID.2 (round 2, ruling 1), so the feed's ĥ is the full one. Analytic
    expectation: an adiabatic flash at the feed's own P of a stream already at equilibrium, so
    the drum stays at 300 K with the feed point's two phases and amounts. Was a strict xfail on
    findings X08-R4-F1, F2 (the drum at 386.45 K with three phases, certificate FAILED)."""
    found = _run(_pr_revision(Z, 300.0, P))
    problem, x = found.problem, found.result.x
    assignment = problem._assignments["flash"]  # noqa: SLF001
    drum = problem.compiled.routed["flash"].point
    at = {
        point: problem.model.evaluate(point, problem.point_inputs(point, x))
        for point in problem.compiled.points
    }
    feed = "feed#feed"
    t = at[drum].temperature
    print(
        f"\nE-F6-10 (e) route: {found.result.outcome}, {found.certificate.verification_status}, "
        f"{assignment.render()}; T_drum {t!r} K (|T - 300| {abs(t - 300.0):.2e}); drum amounts "
        f"{at[drum].amounts}, feed point {feed} amounts {at[feed].amounts}"
    )
    assert found.result.outcome == "CONVERGED"
    assert found.certificate.verification_status == "VERIFIED"
    assert abs(t - 300.0) <= 1e-6
    assert problem.model.signature(drum) == problem.model.signature(feed) == ("FLUID", "FLUID.2")
    assert len(at[drum].amounts) == len(at[feed].amounts) == 2
    for a, b, quoted in zip(at[drum].amounts, at[feed].amounts, (0.50020, 0.49980), strict=True):
        assert abs(a - b) <= 1e-6 * abs(b)
        assert round(b, 5) == quoted
    assert assignment.port("vapor") == ()
    assert len(assignment.port("liquid")) == 2


def test_e_f6_10_e_two_liquids_leave_by_liquid() -> None:
    """E-F6-10 (e), hand-assembled (the route's own case is `test_e_f6_10_e_through_the_route`):
    `std.flash`'s routing entry on the probe drum (`probe_routed_units.Drum`, routed rows only,
    no `fls_h` rows) over `cubic.pr-v1` water/n-hexane, z = (0.5, 0.5), T = 300 K, 5 bar: two
    liquid-like FLUID phases, no vapour; both leave by `liquid` in density order, the hexane-rich
    one first, `vapor` none (W1 P3 review's M4). No certificate: the probe is not a v2-compiled
    run."""
    flash = Routing.from_manifest(FLASH_ROUTING)
    drum = Drum(_pr_fresh()[0], flash, PR_MASSES, Z, P, 300.0)
    result = drum.solve(300.0)
    assert result.outcome == "CONVERGED", result.render()
    x = result.x
    found = drum.problem.model.discover(POINT, drum.problem.point_inputs(POINT, x))
    phases = {
        p.phase.render(): (p.character, p.q, 1.0 / p.v, p.n[1] / sum(p.n)) for p in found.phases
    }
    assignment = drum.problem._assignments[UNIT]  # noqa: SLF001
    print(f"\nE-F6-10 (e): {assignment.render()}; phases (character, q, rho, x_H) {phases}")
    assert {c for c, _, _, _ in phases.values()} == {"liquid_like"}
    rich = max(phases, key=lambda ph: phases[ph][3])
    assert assignment.port("vapor") == ()
    assert assignment.port("liquid")[0] == rich and len(assignment.port("liquid")) == 2
    assert result.near_threshold == {UNIT: ()}
