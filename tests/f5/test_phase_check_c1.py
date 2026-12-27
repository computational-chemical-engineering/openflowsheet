"""SL-14 (LINE07-slice D-S6 (5); ADR 0064 D7): `verify/phase_check.py` at C = 1.

E-F5-6's converged FB-04 points (`composed.iapws95-v1` on s05's water, `ELEMENTAL-ref-v1`,
opened by `phase.flash` through `MaterialModel` as `test_fb04_probe.py` opens them) are judged
on a **fresh composition** of the method: `isen` (PS, {VAPOR, LIQUID}), `in` (PH, {VAPOR}) and
`feed` (TP, {VAPOR}). Every check passes there. Each mutation fails it: an amount scaled, a
negative amount with the balance kept, β shifted with the balance kept (the spec row alone sees
it at C = 1), and the report's signature, claim or witness. The check imports nothing of
`openflowsheet.phase`, directly or transitively.

The spec tolerance is the test's (the module holds none; SL-17 states the run's): FB04 §4's
1e-5 J/kg on ĥ as a flow, ṁ·1e-5 W at PH and ṁ·1e-5/T W/K at PS.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, legacy_lock, method  # noqa: E402
from material_support import ELEMENTAL, PH, TP, model_of  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs  # noqa: E402
from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider, compose  # noqa: E402
from openflowsheet.thermo import PropertyRequest, PropertyResult  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_check import PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import (  # noqa: E402
    PhaseStabilityEntry,
    PointPhaseReport,
    StabilityWitness,
)
from openflowsheet.verify.verdict import CheckPolicy, grade  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
#: The phase check's source: the check and the reads it imports (CH07-PC), and its saturated-β
#: route (F6GAP-B9 paydown (2)), and its reading of `confined_exclusive` (F5-W5b).
MODULES: Final = tuple(
    ROOT / "src" / "openflowsheet" / "verify" / name
    for name in (
        "phase_check.py",
        "phase_check_reads.py",
        "phase_check_saturated.py",
        "confined_exclusive.py",
    )
)
FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
WATER: Final = "composed.iapws95-v1"
N: Final = float(FB04["inputs"]["n_H2O"]["double"])
T_IN: Final = float(FB04["inputs"]["T_in"]["double"])
P_IN: Final = float(FB04["inputs"]["P_in"]["double"])
P_OUT: Final = float(FB04["inputs"]["P_out"]["double"])
MDOT: Final = float(Decimal(FB04["mdot"]))
PS_FLOW: Final = (("s", "entropy_flow"), ("P", "pressure"))
OUTPUTS: Final = OutputRequest(per_phase=("n",), mixture=("T", "enthalpy_flow", "entropy_flow"))
#: Output order: T, Ḣ, Ṡ, VAPOR.n, LIQUID.n.
T, H, S, NV, NL = range(5)
H_TOLERANCE: Final = 1e-5 * MDOT  # W


@pytest.fixture(scope="module")
def points() -> dict[str, tuple[PhasePoint, PointPhaseReport]]:
    """FB-04's three points, solved and opened, as the verifier receives them."""
    model = model_of(WATER)
    for point_id, spec in (("feed", TP), ("in", PH), ("isen", PS_FLOW)):
        model.state_point(
            point_id,
            StateInputs(((f"{point_id}_n",),), (f"{point_id}_a", f"{point_id}_b")),
            spec,
            SUBSTREAM,
            PhasePolicy("method", "equilibrium"),
            OUTPUTS,
        )
    feed_inputs = (N, T_IN, P_IN)
    feed_open = model.open("feed", feed_inputs)
    feed = model.evaluate("feed", feed_inputs)
    in_inputs = (N, feed.values[H] / MDOT, P_IN)
    in_open = model.open("in", in_inputs)
    inlet = model.evaluate("in", in_inputs)
    isen_inputs = (N, feed.values[S], P_OUT)
    isen_open = model.open("isen", isen_inputs)
    isen = model.evaluate("isen", isen_inputs)

    def state(point_id: str, opened: Any, found: Any, pressure: float, spec: Any) -> Any:
        labels = tuple(phase.render() for phase in opened.signature)
        amounts = {"VAPOR": found.values[NV], "LIQUID": found.values[NL]}
        tolerance = None
        if spec is not None:
            tolerance = H_TOLERANCE if spec[0] == "h" else H_TOLERANCE / found.values[T]
        point = PhasePoint(
            point_id,
            (N,),
            found.values[T],
            pressure,
            tuple((label, amounts[label]) for label in labels),
            spec,
            tolerance,
        )
        stability = opened.stability
        entry = PointPhaseReport(
            point_id,
            "+".join(labels),
            labels,
            (),
            PhaseStabilityEntry(
                "stable",
                stability.claim,
                None,
                stability.trial_set,
                stability.reason,
                stability.near_threshold,
                stability.tm_min,
            ),
        )
        return point, entry

    return {
        "feed": state("feed", feed_open, feed, P_IN, None),
        "in": state("in", in_open, inlet, P_IN, ("h", feed.values[H])),
        "isen": state("isen", isen_open, isen, P_OUT, ("s", feed.values[S])),
    }


@pytest.fixture(scope="module")
def fresh() -> ComposedProvider:
    """A composition of its own, not the model's (D-S6 (1): a fresh composition)."""
    return compose(method(WATER), legacy_lock(WATER), SUBSTREAM, convention=ELEMENTAL)


def _judge(fresh: ComposedProvider, point: PhasePoint, entry: PointPhaseReport) -> dict[str, Any]:
    context = EvaluationContext(WATER, fresh.describe().data_sha256)
    checks: tuple[CheckResult, ...] = phase_check(fresh, point, entry, context)
    return {check.id.rsplit(".", 1)[1]: check for check in checks}


def _failed(found: dict[str, CheckResult]) -> set[str]:
    return {name for name, check in found.items() if check.result != "pass"} - {
        name for name, check in found.items() if check.result == "not_applicable"
    }


def test_the_converged_two_phase_point_passes(points: Any, fresh: ComposedProvider) -> None:
    point, entry = points["isen"]
    assert entry.labels == ("VAPOR", "LIQUID")
    found = _judge(fresh, point, entry)
    assert list(found) == ["signature", "amounts", "balance", "equilibrium", "spec", "stability"]
    print(
        "\nSL-14 isen: "
        + ", ".join(f"{name} {check.result} {check.value!r}" for name, check in found.items())
    )
    assert {check.result for check in found.values()} == {"pass"}
    assert abs(found["equilibrium"].value) <= 1e-10
    assert found["stability"].reason == "no inactive candidate answered"


@pytest.mark.parametrize("point_id", ["in", "feed"])
def test_a_one_phase_point_passes(points: Any, fresh: ComposedProvider, point_id: str) -> None:
    point, entry = points[point_id]
    assert entry.labels == ("VAPOR",)
    found = _judge(fresh, point, entry)
    print(
        f"\nSL-14 {point_id}: "
        + ", ".join(f"{name} {check.result} {check.value!r}" for name, check in found.items())
    )
    assert found["equilibrium"].result == "not_applicable"
    assert found["spec"].result == ("not_applicable" if point_id == "feed" else "pass")
    assert _failed(found) == set()
    # the LIQUID candidate at (T, P) is the method's to answer or refuse; answered, tm* > 0
    stability = found["stability"]
    assert stability.value is None or stability.value > 0.0


def test_stability_inside_the_band_judges_the_answered_candidate(
    points: Any, fresh: ComposedProvider
) -> None:
    """At Tsat(P_out)·(1 ± 1e-9) the method answers both phases (inside its ε_σ band): a {VAPOR}
    point above Tsat passes with LIQUID's tm* > 0, and below Tsat the same claim fails on
    LIQUID's tm* < 0 (a witness the report did not state)."""
    _, entry = points["feed"]
    context = EvaluationContext(WATER, fresh.describe().data_sha256)
    request = PropertyRequest(EvaluationState((N,), 300.0, P_OUT), "VAPOR", ("Tsat",), ())
    saturation = float(fresh.evaluate_phase(request, context).values["Tsat"])
    found = {}
    for side, factor in (("above", 1 + 1e-9), ("below", 1 - 1e-9)):
        point = PhasePoint("feed", (N,), saturation * factor, P_OUT, (("VAPOR", N),))
        found[side] = _judge(fresh, point, entry)["stability"]
    print(f"\nSL-14 band: tm* above {found['above'].value!r}, below {found['below'].reason}")
    assert found["above"].result == "pass"
    assert 0.0 < found["above"].value < 1e-7
    assert found["below"].result == "fail"
    assert found["below"].reason.startswith("witness LIQUID")


class _Refusing:
    """`fresh` with every VAPOR answer replaced by a refusal of status `not_converged`."""

    def __init__(self, inner: ComposedProvider) -> None:
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def evaluate_phase(self, request: PropertyRequest, context: EvaluationContext) -> Any:
        if request.phase == "VAPOR":
            return PropertyResult(
                status="not_converged", phase_signature=None, values={}, message="sat: at 1 K"
            )
        return self._inner.evaluate_phase(request, context)


def test_an_active_phase_the_phase_rule_refuses_fails_stability(
    points: Any, fresh: ComposedProvider
) -> None:
    """F5 slice review F-6: a {VAPOR} point at a subcooled (T, P) outside the ε_σ band. The method
    refuses VAPOR `phase_not_stable` there (its admissibility decision, Q5.R5), so `stability`
    fails and the verdict is FAILED; `equilibrium` and `spec` cannot be evaluated and are
    `unsupported`. Any other refusal of the active phase leaves all three `unsupported`
    (UNVERIFIED)."""
    _, entry = points["feed"]
    context = EvaluationContext(WATER, fresh.describe().data_sha256)
    request = PropertyRequest(EvaluationState((N,), 300.0, P_OUT), "VAPOR", ("Tsat",), ())
    saturation = float(fresh.evaluate_phase(request, context).values["Tsat"])
    subcooled = PhasePoint("feed", (N,), saturation - 10.0, P_OUT, (("VAPOR", N),))
    found = _judge(fresh, subcooled, entry)
    assert found["stability"].result == "fail"
    assert "phase_not_stable" in found["stability"].reason
    assert found["equilibrium"].result == found["spec"].result == "unsupported"
    assert grade(tuple(found.values()), policy=CheckPolicy())[0] == "FAILED"
    other = phase_check(_Refusing(fresh), subcooled, entry, context)  # type: ignore[arg-type]
    by_name = {check.id.rsplit(".", 1)[1]: check for check in other}
    assert [by_name[n].result for n in ("equilibrium", "spec", "stability")] == ["unsupported"] * 3
    assert grade(other, policy=CheckPolicy())[0] == "UNVERIFIED"


def _with_amounts(point: PhasePoint, vapor: float, liquid: float) -> PhasePoint:
    return dataclasses.replace(point, phases=(("VAPOR", vapor), ("LIQUID", liquid)))


def test_a_mutated_amount_fails(points: Any, fresh: ComposedProvider) -> None:
    point, entry = points["isen"]
    (_, vapor), (_, liquid) = point.phases
    scaled = _judge(fresh, _with_amounts(point, vapor * (1 + 1e-6), liquid), entry)
    assert {"balance", "spec"} <= _failed(scaled)
    negative = _judge(fresh, _with_amounts(point, N + liquid, -liquid), entry)
    assert "amounts" in _failed(negative)
    assert negative["balance"].result == "pass"


def test_a_mutated_beta_fails(points: Any, fresh: ComposedProvider) -> None:
    """β moved by 1e-6 with Σ n_p kept: ln f, the balance and the signs cannot see it at C = 1;
    the spec row does."""
    point, entry = points["isen"]
    (_, vapor), _ = point.phases
    beta = vapor / N + 1e-6
    found = _judge(fresh, _with_amounts(point, beta * N, N - beta * N), entry)
    print(f"\nSL-14 isen, beta + 1e-6: spec residual {found['spec'].value!r} W/K")
    assert _failed(found) == {"spec"}


def test_a_mutated_report_fails(points: Any, fresh: ComposedProvider) -> None:
    point, entry = points["isen"]
    swapped = dataclasses.replace(entry, signature="LIQUID+VAPOR", labels=("LIQUID", "VAPOR"))
    assert _failed(_judge(fresh, point, swapped)) == {"signature"}
    local = dataclasses.replace(
        entry, phase_stability=dataclasses.replace(entry.phase_stability, claim_level="local")
    )
    assert _failed(_judge(fresh, point, local)) == {"stability"}
    point_in, entry_in = points["in"]
    witnessed = dataclasses.replace(
        entry_in,
        phase_stability=dataclasses.replace(
            entry_in.phase_stability,
            result="witness",
            witness=StabilityWitness((1.0,), -1.0, "LIQUID"),
            reason="witness",
        ),
    )
    assert _failed(_judge(fresh, point_in, witnessed)) == {"stability"}


def test_the_check_does_not_import_phase() -> None:
    banned = (
        "openflowsheet.phase",
        "openflowsheet.material.point_eval",
        "openflowsheet.material.model",
    )
    for module in MODULES:
        tree = ast.parse(module.read_text(encoding="utf-8"))
        imported = {
            node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        } | {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        assert imported, module.name
        assert not [name for name in imported if name.startswith(banned)], module.name
    loaded = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, openflowsheet.verify.phase_check, openflowsheet.verify.phase_check_reads, "
            "openflowsheet.verify.phase_check_saturated, openflowsheet.verify.confined_exclusive; "
            "print(sorted(m for m in sys.modules if m.startswith(('openflowsheet.phase', "
            "'openflowsheet.material.point_eval', 'openflowsheet.material.model'))))",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert loaded.stdout.strip() == "[]"
