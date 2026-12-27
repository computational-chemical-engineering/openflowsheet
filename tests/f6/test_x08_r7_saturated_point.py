"""LINE07-X08-R7, X08-R12: the stream point at a saturated pure-fluid outlet (ruling 8, finding
F6-W5b6a-F3; round 2, ruling 3).

`std.flash` on `composed.coolprop-heos-v1` (R134a, the coverage matrix's case) converges with
β = 0.461. The verifier's fresh composition is taken from that run, and the stream point
(`verify.stream_point`'s state point: PH, candidates "method", equilibrium) is evaluated at each
outlet's (n, ĥ, P) and at ĥ ± k ulp, k = 1, 4, 16.

Established (docs/F6_DECISIONS.md `## X08-R7`): O1's ĥ is the method's ĥ_V,σ(P) to the bit, but
its spec target ṁ·ĥ rounds one ulp below Ḣ_V,σ = n·h_V(T_σ). The search's sign tests admit
{VAPOR, LIQUID} (r_V = Ḣ_V,σ − ṁĥ > 0) while the lever rule rounds β to 1.0, so the liquid
amount is exactly 0.0; the same holds at ĥ − 1 and ĥ − 4 ulp. Until X08-R12 the provider refused
that phase's residual evaluation as a dormant state, and the certificate failed
`stream_point.O1`. Round 2, ruling 3 (`## X08-R12`): `phase.flash.discover` leaves out a phase
whose lever amount (`phase.fixed_set.lever_rule`, the fixed-set solve's arithmetic) is exactly
0.0, so those three points are VAPOR alone; a fixed set still refuses the zero amount.

`TABLE` pins every point's phase set and T to the bit, measured before and after the rule (a
regression fixture): only O1 at 0, −1 and −4 ulp moved, from refused to VAPOR. Water's case
(iapws95, where r_V is exactly 0.0 and the sign test's tie decides) is pinned the same way and
did not move.

F6-SAT ruling 1, item 1 (ADR 0064 Amendment 11; move M2): a lever amount below τ_β n_tot leaves its
phase out as an amount of 0.0 does. 16 ulp of ĥ is about 1e-15 in β, so the eleven rows that held
the pair (`BELOW`) are one phase: VAPOR at O1, LIQUID at O2, T moved by at most 29 ulp.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402
from x08_platform_support import same_or_within_policy  # noqa: E402

import openflowsheet.verify.stream_point as sp  # noqa: E402
import openflowsheet.verify.v2_certificate as vc  # noqa: E402
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs  # noqa: E402
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state, extensive, spec_target  # noqa: E402
from openflowsheet.phase.fixed_set import lever_rule, solve_fixed_set  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402
from openflowsheet.thermo import EvaluationContext  # noqa: E402

METHOD: Final = "composed.coolprop-heos-v1"
WATER: Final = "composed.iapws95-v1"
OFFSETS: Final = (0, 1, -1, 4, -4, 16, -16)
#: The offsets (ulp of ĥ) at which O1's lever amount of LIQUID is exactly 0.0 (refused
#: `LIQUID at saturation: dormant_state: composition undefined` before X08-R12).
RULED: Final = (0, -1, -4)
RECORD: Final = "lever amount of LIQUID is 0.0: VAPOR alone"
#: Ruling 1's record, by connection, and the offsets it is written at, by method.
BELOW_RECORD: Final = {
    "O1": "lever amount of LIQUID is below tau_beta: VAPOR alone",
    "O2": "lever amount of VAPOR is below tau_beta: LIQUID alone",
}
BELOW: Final = {
    METHOD: {"O1": (-16,), "O2": (1, 4, 16)},
    WATER: {"O1": (-1, -4, -16), "O2": (0, 1, 4, 16)},
}
PAIR: Final = (PhaseId("VAPOR", None, 1), PhaseId("LIQUID", None, 1))
#: Per method, (connection, k) -> (phase set, T as hex).
TABLE: Final = {
    METHOD: {
        ("O1", 0): (("VAPOR",), "0x1.20e277baa2e01p+8"),
        ("O1", 1): (("VAPOR",), "0x1.20e277baa2e01p+8"),
        ("O1", -1): (("VAPOR",), "0x1.20e277baa2e01p+8"),
        ("O1", 4): (("VAPOR",), "0x1.20e277baa2e01p+8"),
        ("O1", -4): (("VAPOR",), "0x1.20e277baa2e01p+8"),
        ("O1", 16): (("VAPOR",), "0x1.20e277baa2e02p+8"),
        ("O1", -16): (("VAPOR",), "0x1.20e277baa2dffp+8"),
        ("O2", 0): (("LIQUID",), "0x1.20e277baa2e02p+8"),
        ("O2", 1): (("LIQUID",), "0x1.20e277baa2e02p+8"),
        ("O2", -1): (("LIQUID",), "0x1.20e277baa2e01p+8"),
        ("O2", 4): (("LIQUID",), "0x1.20e277baa2e04p+8"),
        ("O2", -4): (("LIQUID",), "0x1.20e277baa2e00p+8"),
        ("O2", 16): (("LIQUID",), "0x1.20e277baa2e08p+8"),
        ("O2", -16): (("LIQUID",), "0x1.20e277baa2dfcp+8"),
    },
    WATER: {
        ("O1", 0): (("VAPOR",), "0x1.74c1848e633d8p+8"),
        ("O1", 1): (("VAPOR",), "0x1.74c1848e633d8p+8"),
        ("O1", -1): (("VAPOR",), "0x1.74c1848e633d8p+8"),
        ("O1", 4): (("VAPOR",), "0x1.74c1848e633d7p+8"),
        ("O1", -4): (("VAPOR",), "0x1.74c1848e633d8p+8"),
        ("O1", 16): (("VAPOR",), "0x1.74c1848e633dbp+8"),
        ("O1", -16): (("VAPOR",), "0x1.74c1848e633d2p+8"),
        ("O2", 0): (("LIQUID",), "0x1.74c1848e633d6p+8"),
        ("O2", 1): (("LIQUID",), "0x1.74c1848e633d8p+8"),
        ("O2", -1): (("LIQUID",), "0x1.74c1848e633d5p+8"),
        ("O2", 4): (("LIQUID",), "0x1.74c1848e633dep+8"),
        ("O2", -4): (("LIQUID",), "0x1.74c1848e633c0p+8"),
        ("O2", 16): (("LIQUID",), "0x1.74c1848e633f5p+8"),
        ("O2", -16): (("LIQUID",), "0x1.74c1848e633bcp+8"),
    },
}

pytestmark = pytest.mark.bitwise_baseline(row="X08-R7")


def _run(method: str) -> dict[str, Any]:
    """The converged run's outcome, the verifier's fresh material model and its stream inputs."""
    captured: dict[str, Any] = {}
    original = vc.stream_point_checks

    def spy(model: Any, streams: Any, *sources: Any) -> Any:
        # every connection's inputs, sourced or not (ADR 0081 D5: a routed outlet is not
        # re-flashed, so the table's points are this test's own, `_point`)
        captured["model"], captured["streams"] = model, {s.connection: s for s in streams}
        return original(model, streams, *sources)

    registry = cm._builtin_registry()  # noqa: SLF001 - the matrix's own registry
    vc.stream_point_checks = spy
    try:
        captured["outcome"], _ = cm.run_case(
            registry.resolve("unit_model", "std.flash"),
            registry.resolve("property_method", method),
            cm.load_bases(),
        )
    finally:
        vc.stream_point_checks = original
    return captured


@pytest.fixture(scope="module")
def case() -> dict[str, Any]:
    require_coolprop()
    return _run(METHOD)


@pytest.fixture(scope="module")
def water() -> dict[str, Any]:
    return _run(WATER)


def _shifted(h: float, k: int) -> float:
    for _ in range(abs(k)):
        h = math.nextafter(h, math.copysign(math.inf, k))
    return h


def _point(case: dict[str, Any], connection: str, k: int) -> tuple[Any, ...] | BaseException:
    """`stream_point_checks`'s evaluation of `connection` at ĥ shifted by k ulp on the verifier's
    model (a fresh point id per call): (phase set, T, the opening's records), or the exception
    it raises."""
    model, stream = case["model"], case["streams"][connection]
    point = f"stream_point:x08r7:{connection}:{k}:{len(model._points)}"  # noqa: SLF001
    inputs = (*stream.n, _shifted(stream.h, k), stream.pressure)
    try:
        model.state_point(
            point,
            StateInputs((tuple(f"{point}.n{i}" for i in range(len(stream.n))),), ("h", "P")),
            sp._PH,  # noqa: SLF001 - the check's own spec
            stream.substream,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(per_phase=("n",), mixture=("T",)),
        )
        opened = model.open(point, inputs)
        evaluated = model.evaluate(point, inputs)
    except Exception as error:  # noqa: BLE001 - every refusal is the measurement
        return error
    return model.signature(point), float(evaluated.values[0]), opened.records


def _table(case: dict[str, Any], method: str) -> None:
    for (connection, k), (phases, temperature) in TABLE[method].items():
        found = _point(case, connection, k)
        assert not isinstance(found, BaseException), (connection, k, found)
        # the phase set everywhere; T bitwise on Linux x86-64, ADR 0007 D2.1 on aarch64 (one ulp
        # apart there: O2 k = 0, 288.8846394202848 against 288.88463942028477; X08-CI1)
        assert found[0] == phases, (connection, k, found[:2])
        assert same_or_within_policy(found[1], float.fromhex(temperature)), (connection, k, found)
        ruled = method == METHOD and connection == "O1" and k in RULED
        below = k in BELOW[method][connection]
        assert [r for r in found[2] if r.startswith("lever amount")] == (
            [RECORD] if ruled else [BELOW_RECORD[connection]] if below else []
        ), (connection, k, found[2])


def _o1(case: dict[str, Any]) -> tuple[Any, ...]:
    stream = case["streams"]["O1"]
    _point(case, "O1", 0)  # a point of the check's own spec on the model (ADR 0081 D5)
    point = next(p for i, p in case["model"]._points.items() if i.startswith("stream_point:"))  # noqa: SLF001
    provider = point.composition.provider
    context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
    return stream, point, provider, context


def test_case_verified(case: dict[str, Any]) -> None:
    assert case["outcome"] == {
        "status": "VERIFIED",
        "outcome": "CONVERGED",
        "attempts": 1,
        "failing": [],
    }


def test_table_phase_sets_and_temperatures(case: dict[str, Any]) -> None:
    """Every point of both outlets at ĥ and ĥ ± k ulp: its phase set and T to the bit; ruling 3's
    record at O1's three ruled offsets only, F6-SAT ruling 1's at `BELOW`."""
    _table(case, METHOD)


def test_iapws95_table(water: dict[str, Any]) -> None:
    """Water's case: VERIFIED, its 14 points; X08-R12's amount of exactly 0.0 never occurs, F6-SAT
    ruling 1's record at `BELOW`."""
    assert water["outcome"]["status"] == "VERIFIED"
    _table(water, WATER)


def test_o1_lever_rule_rounds_the_liquid_to_zero(case: dict[str, Any]) -> None:
    """The cause in numbers: ĥ(O1) = Ḣ_V,σ/ṁ bitwise, but ṁĥ is one ulp below Ḣ_V,σ, so the
    search's sign tests admit two phases while β = (ṁĥ − Ḣ_L,σ)/(Ḣ_V,σ − Ḣ_L,σ) rounds to 1.0
    exactly; `lever_rule` answers the same."""
    stream, point, provider, context = _o1(case)
    n, pressure = stream.n, stream.pressure
    mass = math.fsum(m * a for m, a in zip(point.masses, n, strict=True))
    low = provider.describe().domain["T"][0]
    saturation = evaluate_state(provider, "VAPOR", n, low, pressure, ("Tsat",), context)
    t_sat = float(saturation.values["Tsat"])
    h_v, h_l = (
        extensive(
            provider, "h", evaluate_state(provider, f, n, t_sat, pressure, ("h",), context), n
        )[0]
        for f in ("VAPOR", "LIQUID")
    )
    target, _ = spec_target("specific_enthalpy", stream.h, n, point.masses, mass)
    assert stream.h == h_v / mass
    assert h_v - target == math.ulp(target) > 0.0
    beta = (target - h_l) / (h_v - h_l)
    assert beta == 1.0
    assert sum(n) - beta * sum(n) == 0.0
    lever = lever_rule(provider, PAIR, n, "h", target, pressure, context)
    assert (lever.temperature, lever.beta, lever.amounts) == (t_sat, 1.0, (sum(n), 0.0))


def test_fixed_set_still_refuses_the_zero_amount(case: dict[str, Any]) -> None:
    """Ruling 3 is a discovery rule: the fixed set {VAPOR, LIQUID} at O1 is refused as before."""
    stream, point, provider, context = _o1(case)
    inputs = (*stream.n, stream.h, stream.pressure)
    text = r"^LIQUID at saturation: dormant_state: composition undefined$"
    with pytest.raises(FlashError, match=text):
        solve_fixed_set(provider, PAIR, inputs, sp._PH, point.masses, context)  # noqa: SLF001


def test_ruling_8_every_point_evaluates(case: dict[str, Any]) -> None:
    """Ruling 8: at a pure fluid's saturated outlet (P, ĥ) with ĥ in [ĥ_L,σ, ĥ_V,σ] fixes the
    state; every point of both outlets, at ĥ and ĥ ± k ulp, evaluates (X08-R12)."""
    refused = [
        (connection, k)
        for connection in ("O1", "O2")
        for k in OFFSETS
        if isinstance(_point(case, connection, k), BaseException)
    ]
    assert refused == []
