"""F6-W4b3a C1 (sheet C4, dormant points) and C2 (the no-read rule per opening) on
`probe_units.ProbeHeater` with `equilibrium` points (ADR 0065 D6; Q5.R7), compiled as the v2 route
compiles and solved through its problem (`V2Problem`) and the contract.

C1: an inlet whose amount is exactly `+0.0` makes both points dormant (the outlet's amount follows
the `mole` row). They open with the empty signature (DECISION F6-W4b3a-2) and are never handed to
the provider: every output the label `+0.0` with derivative `+0.0`, the `energy` row's
`amount_weighted` reads `+0.0`. A `raw` read of the dormant inlet with no form is refused
`inactive_phase_read` at the opening; with a form that swaps the row it opens and converges.
C2: the same probe's `raw` read of VAPOR at a liquid inlet is refused at that opening, and at a
vapour inlet it opens."""

from __future__ import annotations

import dataclasses
import struct
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import pytest
from probe_forms import POLICY as FORMS_POLICY
from probe_forms import pin
from probe_units import M_H2O, ProbeHeater, binding, connection, ids, material, owned, wiring

from openflowsheet.application.v2_compiled_run import V2Problem, V2RunRefusedError, _Topology
from openflowsheet.material import model as material_model
from openflowsheet.material.model import MaterialModel
from openflowsheet.numerics.newton import Trace
from openflowsheet.phase.contract import ContractResult, solve
from openflowsheet.units_v2.compile import PointOpening, UnitToCompile, compile_units
from openflowsheet.units_v2.points import handle
from openflowsheet.units_v2.types import ContributionV2, WiringV2, ZeroFlowFormInstance

POINTS = ("U1#inlet", "U1#outlet")
#: F6-W4b1's probe policy plus `power`, `ProbeHeater`'s row kind, at `heat_rate`'s constants.
POLICY = dataclasses.replace(
    FORMS_POLICY,
    policy_id="F6-W4b3a-probe",
    scales={**FORMS_POLICY.scales, "power": FORMS_POLICY.scales["heat_rate"]},
    residual_tolerances={
        **FORMS_POLICY.residual_tolerances,
        "power": FORMS_POLICY.residual_tolerances["heat_rate"],
    },
)
#: The provider-reaching paths of `MaterialModel` (a flash, a declared or opened evaluation, the
#: screen's and closure's tests at a solved state).
PATHS = ("_evaluate", "_evaluate_open", "_evaluate_face", "_at_solved_state")


class RawSwapped(ProbeHeater):
    """`ProbeHeater` whose form `inlet_dormant` swaps its `raw_read` row (not `energy`)."""

    def contribute(self, decl: Any, wiring: WiringV2, material: Any, mode: str) -> ContributionV2:
        found = super().contribute(decl, wiring, material, mode)
        form = ZeroFlowFormInstance(
            "inlet_dormant", ("port", "inlet"), ("raw_read",), (("h_label", "h", "first_inlet"),)
        )
        return dataclasses.replace(found, forms=(form,))


class RawMolar(ProbeHeater):
    """`ProbeHeater` whose `raw_read` row is `M h_out - raw(h, <slot>)` of the inlet (per-phase
    `h` is molar), so that at a one-phase inlet of that slot the outlet repeats the inlet."""

    def contribute(self, decl: Any, wiring: WiringV2, material: Any, mode: str) -> ContributionV2:
        found = super().contribute(decl, wiring, material, mode)
        outlet, slot = ids(wiring.material["outlet"][0]), self.raw_row

        def raw_read(x: Any, o: Any, p: Any, a: Any) -> Any:
            return M_H2O * x[outlet["h"]] - handle(o, "inlet").raw("h", slot)

        rows = tuple(
            dataclasses.replace(r, equation=dataclasses.replace(r.equation, build=raw_read))
            if r.equation.equation_id == "raw_read"
            else r
            for r in found.rows
        )
        return dataclasses.replace(found, rows=rows)


def _problem(unit: ProbeHeater, pins: Sequence[tuple[str, str, str, float]]) -> V2Problem:
    """U1 between S1 and S2, both points `equilibrium` over the method's candidates; `pins`
    (connection, field, kind, value) fix S1/S2 fields (`q` for the duty)."""
    s1, s2 = connection("S1"), connection("S2")
    model = material()
    provider = model._compositions["mixed"].provider  # noqa: SLF001
    candidates = tuple(p.phase for p in provider.describe_method().phase_models)
    opening = PointOpening(candidates, frozenset(candidates), "equilibrium")
    target = {"S1": ids(s1), "S2": ids(s2)}
    specs = [pin(owned("U1", "x", "q") if c == "q" else target[c][f], k, v) for c, f, k, v in pins]
    found = UnitToCompile(
        unit, binding("U1", s1, s2), wiring(s1, s2), inlets=("S1",), outlets=("S2",)
    )
    compiled = compile_units(
        [found],
        [s1, s2],
        model,
        dict.fromkeys(POINTS, opening),
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
        specifications=specs,
    )
    kinds = {c.variable_id(s): s.quantity_kind for c in (s1, s2) for s in c.slots}
    kinds[owned("U1", "x", "q")] = "heat_rate"
    contribution = unit.contribute(unit.declare(found.binding), found.wiring, None, "steady")
    forms = {("U1", f.id): f for f in contribution.forms}
    topology = _Topology({"S1": s1, "S2": s2}, (found,), (), forms, kinds, tuple(specs))
    return V2Problem(compiled, model, topology, POLICY)


def _run(problem: V2Problem, start: Mapping[str, float]) -> ContractResult:
    x0 = np.array([start.get(v, 0.0) for v in problem.variable_ids], dtype=np.float64)
    problem._x = x0  # noqa: SLF001  the pattern's state before any point is read
    return solve(problem, x0, POLICY, trace=Trace())


def _start(problem: V2Problem, n: float, h_in: float, p_in: float, h_out: float) -> dict[str, Any]:
    s1, s2 = (ids(problem.topology.layouts[c]) for c in ("S1", "S2"))
    return {
        s1["n"]: n,
        s1["h"]: h_in,
        s1["P"]: p_in,
        s2["n"]: n,
        s2["h"]: h_out,
        s2["P"]: p_in - ProbeHeater.dp,
    }


def _counted(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every provider-reaching call by point id (and every flash)."""
    calls: list[str] = []
    for name in PATHS:
        original = getattr(MaterialModel, name)

        def wrapped(self: Any, point: Any, *args: Any, _original: Any = original) -> Any:
            calls.append(point if isinstance(point, str) else point.point_id)
            return _original(self, point, *args)

        monkeypatch.setattr(MaterialModel, name, wrapped)
    for name in ("flash", "native_flash"):
        original = getattr(material_model, name)

        def flashed(*args: Any, _original: Any = original, **kwargs: Any) -> Any:
            calls.append(kwargs.get("point", "flash"))
            return _original(*args, **kwargs)

        monkeypatch.setattr(material_model, name, flashed)
    return calls


def _bits(values: Sequence[float]) -> bytes:
    return struct.pack(f"<{len(values)}d", *values)


DORMANT_PINS = (
    ("S1", "n", "molar_flow", 0.0),
    ("S1", "h", "specific_enthalpy", 2.9e6),
    ("S1", "P", "pressure", 1.0e5),
    ("S2", "h", "specific_enthalpy", 2.9e6),
)


def test_c1_a_dormant_point_is_never_evaluated_and_reads_plus_zero(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unit = ProbeHeater(slots=("LIQUID", "VAPOR"))
    problem = _problem(unit, DORMANT_PINS)
    calls = _counted(monkeypatch)
    result = _run(problem, _start(problem, 0.0, 2.9e6, 1.0e5, 2.9e6))
    assert result.outcome == "CONVERGED", result.message
    at_points = [c for c in calls if c in POINTS or c == "flash"]
    print(
        f"C1: provider calls at the dormant points: {len(at_points)}; signature {result.signature}"
    )
    assert at_points == []
    for point in POINTS:
        assert problem.model.opened_dormant(point)
        inputs = problem.point_inputs(point, result.x)
        evaluation = problem.model.evaluate(point, inputs)
        width = len(inputs)
        assert _bits(evaluation.values) == _bits((0.0,) * len(evaluation.values))
        assert all(_bits(row) == _bits((0.0,) * width) for row in evaluation.jacobian)
    x = dict(zip(problem.variable_ids, result.x, strict=True))
    assert _bits([x[owned("U1", "x", "q")]]) == _bits([0.0])
    jacobian = problem.jacobian(result.x).toarray()
    energy = list(problem.row_ids).index("U1.energy")
    q = list(problem.variable_ids).index(owned("U1", "x", "q"))
    assert [j for j, v in enumerate(jacobian[energy]) if v != 0.0] == [q]


def test_c1_a_raw_read_of_a_dormant_point_is_refused_and_a_swapping_form_opens() -> None:
    unit = ProbeHeater(slots=("LIQUID", "VAPOR"), raw_row="VAPOR")
    problem = _problem(unit, DORMANT_PINS)
    with pytest.raises(V2RunRefusedError) as refused:
        _run(problem, _start(problem, 0.0, 2.9e6, 1.0e5, 2.9e6))
    assert [c.as_document() for c in refused.value.refusals] == [
        {"code": "inactive_phase_read", "params": {"row": "U1.raw_read", "phase": "VAPOR"}}
    ]
    # the swapped row (label 0.0 - h_out) must hold at closure (ADR 0012 D4 (c)): h_in = 0.0
    swapped = RawSwapped(slots=("LIQUID", "VAPOR"), raw_row="VAPOR", form=True)
    pins = (DORMANT_PINS[0], ("S1", "h", "specific_enthalpy", 0.0), DORMANT_PINS[2])
    problem = _problem(swapped, pins)
    result = _run(problem, _start(problem, 0.0, 0.0, 1.0e5, 0.0))
    assert result.outcome == "CONVERGED", result.message
    assert ("zero_flow_form", "U1:inlet_dormant", "present") in result.signature
    assert "U1.raw_read" not in problem.row_ids and "U1.h_label" in problem.row_ids


#: C2: n = 1 mol/s, the duty free; the raw row sets S2's h to the inlet's VAPOR h. Specific
#: enthalpies on the probe material's convention: a liquid at 3 MPa (403 K), a vapour at 1 bar.
H_LIQUID = -2.0e6
H_VAPOUR = 4.0e5
OPEN_PINS = (("S1", "n", "molar_flow", 1.0),)


def test_c2_a_raw_read_is_judged_per_opening(monkeypatch: pytest.MonkeyPatch) -> None:
    unit = RawMolar(slots=("LIQUID", "VAPOR"), raw_row="VAPOR")
    liquid = (
        *OPEN_PINS,
        ("S1", "h", "specific_enthalpy", H_LIQUID),
        ("S1", "P", "pressure", 3.0e6),
    )
    problem = _problem(unit, liquid)
    with pytest.raises(V2RunRefusedError) as refused:
        _run(problem, _start(problem, 1.0, H_LIQUID, 3.0e6, H_LIQUID))
    assert [c.as_document() for c in refused.value.refusals] == [
        {"code": "inactive_phase_read", "params": {"row": "U1.raw_read", "phase": "VAPOR"}}
    ]
    refused_at = problem.model.signature("U1#inlet")
    vapour = (
        *OPEN_PINS,
        ("S1", "h", "specific_enthalpy", H_VAPOUR),
        ("S1", "P", "pressure", 1.0e5),
    )
    problem = _problem(unit, vapour)
    result = _run(problem, _start(problem, 1.0, H_VAPOUR, 1.0e5, H_VAPOUR))
    opened_at = problem.model.signature("U1#inlet")
    print(f"C2: refused at inlet {refused_at}, opened at inlet {opened_at}: {result.outcome}")
    assert refused_at == ("LIQUID",) and opened_at == ("VAPOR",)
    assert result.outcome == "CONVERGED", result.message
