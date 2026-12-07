"""LINE07-X08-R7: the refused stream point at a saturated pure-fluid outlet (ruling 8, finding
F6-W5b6a-F3).

`std.flash` on `composed.coolprop-heos-v1` (R134a, the coverage matrix's case) converges with
β = 0.461 and its certificate fails `stream_point.O1`. The verifier's fresh composition is taken
from that run, and the stream point (`verify.stream_point`'s state point: PH, candidates
"method", equilibrium) is evaluated at each outlet's (n, ĥ, P) and at ĥ ± k ulp, k = 1, 4, 16.

Established (docs/F6_DECISIONS.md `## X08-R7`): O1's ĥ is the method's ĥ_V,σ(P) to the bit, but
its spec target ṁ·ĥ rounds one ulp below Ḣ_V,σ = n·h_V(T_σ). `phase.flash.discover` therefore
admits {VAPOR, LIQUID} (r_V = Ḣ_V,σ − ṁĥ > 0), the lever rule of `phase.fixed_set` rounds
β to 1.0, so the liquid amount is exactly 0.0, and the residual evaluation of that phase at its
own amounts is refused by the provider as a dormant state. The same holds at ĥ − 1 and ĥ − 4 ulp;
every other point of both outlets evaluates. Ruling 8 wants every point to evaluate; the fix
needs a choice the design lane has not made (ESCALATION X08-R7-Q1), so that test is a strict
xfail.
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

import openflowsheet.verify.stream_point as sp  # noqa: E402
import openflowsheet.verify.v2_certificate as vc  # noqa: E402
from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state, extensive, spec_target  # noqa: E402
from openflowsheet.thermo import EvaluationContext  # noqa: E402

METHOD: Final = "composed.coolprop-heos-v1"
OFFSETS: Final = (0, 1, -1, 4, -4, 16, -16)
#: The offsets (ulp of ĥ) at which O1's point is refused, and the refusal's text after the
#: point id (raised as `DomainError` by `MaterialModel._flash` from the `FlashError` of
#: `phase.fixed_set.solve_fixed_set`'s residual loop).
REFUSED: Final = (0, -1, -4)
TEXT: Final = "LIQUID at saturation: dormant_state: composition undefined"

pytestmark = pytest.mark.bitwise_baseline(row="X08-R7")


@pytest.fixture(scope="module")
def case() -> dict[str, Any]:
    """The converged run's outcome, the verifier's fresh material model and its stream inputs."""
    require_coolprop()
    captured: dict[str, Any] = {}
    original = vc.stream_point_checks

    def spy(model: Any, streams: Any) -> Any:
        captured["model"], captured["streams"] = model, {s.connection: s for s in streams}
        return original(model, streams)

    registry = cm._builtin_registry()  # noqa: SLF001 - the matrix's own registry
    vc.stream_point_checks = spy
    try:
        captured["outcome"], _ = cm.run_case(
            registry.resolve("unit_model", "std.flash"),
            registry.resolve("property_method", METHOD),
            cm.load_bases(),
        )
    finally:
        vc.stream_point_checks = original
    return captured


def _shifted(h: float, k: int) -> float:
    for _ in range(abs(k)):
        h = math.nextafter(h, math.copysign(math.inf, k))
    return h


def _point(case: dict[str, Any], connection: str, k: int) -> BaseException | None:
    """`stream_point_checks`'s evaluation of `connection` at ĥ shifted by k ulp on the verifier's
    model (a fresh point id per call); the exception it raises, or `None`."""
    model, stream = case["model"], case["streams"][connection]
    point = f"stream_point:x08r7:{connection}:{k}"
    inputs = (*stream.n, _shifted(stream.h, k), stream.pressure)
    try:
        model.state_point(
            point,
            StateInputs(tuple(f"{point}.n{i}" for i in range(len(stream.n))), ("h", "P")),
            sp._PH,  # noqa: SLF001 - the check's own spec
            stream.substream,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(per_phase=("n",), mixture=("T",)),
        )
        model.open(point, inputs)
        model.evaluate(point, inputs)
    except Exception as error:  # noqa: BLE001 - every refusal is the measurement
        return error
    return None


def _innermost(error: BaseException) -> tuple[str, str]:
    traceback = error.__traceback__
    assert traceback is not None
    while traceback.tb_next is not None:
        traceback = traceback.tb_next
    code = traceback.tb_frame.f_code
    return Path(code.co_filename).name, code.co_name


def test_case_fails_by_o1(case: dict[str, Any]) -> None:
    assert case["outcome"] == {
        "status": "FAILED",
        "outcome": "CONVERGED",
        "attempts": 1,
        "failing": ["stream_point.O1"],
    }


def test_o1_refusal_text_and_layer(case: dict[str, Any]) -> None:
    """The measured table: O1 refused at 0, -1 and -4 ulp with the dormant-state refusal of the
    liquid phase, raised in the lever rule's residual loop; every other point evaluates."""
    for connection in ("O1", "O2"):
        for k in OFFSETS:
            error = _point(case, connection, k)
            if connection == "O1" and k in REFUSED:
                assert type(error) is DomainError
                assert str(error) == f"stream_point:x08r7:O1:{k}: {TEXT}"
                assert _innermost(error) == ("model.py", "_flash")
                assert error.__cause__ is not None
                assert _innermost(error.__cause__) == ("fixed_set.py", "solve_fixed_set")
            else:
                assert error is None, (connection, k, error)


def test_o1_lever_rule_rounds_the_liquid_to_zero(case: dict[str, Any]) -> None:
    """The cause in numbers: ĥ(O1) = Ḣ_V,σ/ṁ bitwise, but ṁĥ is one ulp below Ḣ_V,σ, so the
    search admits two phases while β = (ṁĥ − Ḣ_L,σ)/(Ḣ_V,σ − Ḣ_L,σ) rounds to 1.0 exactly."""
    stream = case["streams"]["O1"]
    point = next(p for i, p in case["model"]._points.items() if i.startswith("stream_point:"))  # noqa: SLF001
    provider = point.composition.provider
    context = EvaluationContext(point.composition.method, provider.describe().data_sha256)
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


@pytest.mark.xfail(
    strict=True,
    reason="F6-W5b6a-F3 / ESCALATION X08-R7-Q1: the lever rule rounds O1's liquid amount to 0.0",
)
def test_ruling_8_every_point_evaluates(case: dict[str, Any]) -> None:
    """Ruling 8: at a pure fluid's saturated outlet (P, ĥ) with ĥ in [ĥ_L,σ, ĥ_V,σ] fixes the
    state; every point of both outlets, at ĥ and ĥ ± k ulp, evaluates."""
    refused = [
        (connection, k)
        for connection in ("O1", "O2")
        for k in OFFSETS
        if _point(case, connection, k) is not None
    ]
    assert refused == []
