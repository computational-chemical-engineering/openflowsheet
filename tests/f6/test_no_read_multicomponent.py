"""F6-W4b3a C3: E-F6-8 = Q5.A8 (inactive-phase invariance) at C > 1, with its mutation control
(ADR 0065 D6; foundation rulings Q5.A8, Q5.R7; finding F5-W4b-F2).

X08's MG face (`routed_support.mg_ll`, candidates VAPOR, LIQUID) at MG-LL's feed (z = (0.4, 0.6),
1 bar) and 300 K opens LIQUID + LIQUID.2: the candidate family VAPOR is inactive. A test-only drum
reads the point's per-phase `v` through `amount_weighted` for both families (`volume`:
V - sum_p n_p v_p). An `equilibrium` point's inactive outputs are the material model's labels
(`material.model.INACTIVE_LABEL`; the handle's `units_v2.points.INACTIVE_LABEL` serves a
declared-phase point), so the seam sets both to 1.0 (DECISION F6-W4b3a-5): every residual and
Jacobian entry stays bitwise unchanged after signed-zero normalisation, all finite. Mutation
control: a row reading VAPOR's `v` raw (no per-phase mole fraction is an output, DECISION
F6-W4b3a-1 (c)) moves under the seam and, with no form, is refused `inactive_phase_read` at the
opening (`V2Problem`, the no-read rule per opening)."""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_routed_units import POLICY, connection, ids  # noqa: E402
from probe_units import owned  # noqa: E402
from routed_support import MG_MASSES, MG_P, MG_Z, mg_ll  # noqa: E402

from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2Problem,
    V2RunRefusedError,
    _Topology,
    carried_index,
)
from openflowsheet.compile.casadi_backend import compile_problem  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material import model as material_model  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2 import points  # noqa: E402
from openflowsheet.units_v2.compile import PointOpening, UnitToCompile, compile_units  # noqa: E402
from openflowsheet.units_v2.points import handle  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    BoundConnection,
    ContributionV2,
    OwnedVariable,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

UNIT: Final = "VD"
POINT: Final = f"{UNIT}#drum"
_TP: Final = (("T", "specific"), ("P", "specific"))
#: The states: MG-LL's feed scaled (the opened set holds), 300 K, 1 bar.
SCALES: Final = (1.0, 2.0, 7.0)
T: Final = 300.0


class VolumeDrum:
    """One inlet, the TP point `drum` (amounts the inlet, T owned, P the inlet's), owned `V` and
    `T`; rows `volume` (V - sum_p amount_weighted(v, p)) and, with `raw`, `raw_read`
    (raw(v, VAPOR) - V)."""

    model_id = "test.volume_drum"
    version = "1.0.0"

    def __init__(self, raw: bool = False) -> None:
        self.rows = ("volume",) + (("raw_read",) if raw else ())

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return UnitDeclaration(
            instance=binding.instance,
            model=(self.model_id, self.version, "e" * 64, "5" * 64),
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(("drum", _TP, "method", "main"),),
            control_volumes=(),
            rows=self.rows,
            owned_variables=(owned(binding.instance, "x", "T"), owned(binding.instance, "x", "V")),
            parameters=(),
            forms=(),
            routing=(),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        t, v = decl.owned_variables

        def volume(x: Any, o: Any, p: Any, a: Any) -> Any:
            drum = handle(o, "drum")
            total = x[v]
            for slot in drum.slots:
                total = total - drum.amount_weighted("v", slot)
            return total

        def raw_read(x: Any, o: Any, p: Any, a: Any) -> Any:
            return handle(o, "drum").raw("v", "VAPOR") - x[v]

        builders = {"volume": volume, "raw_read": raw_read}
        kind = "molar_flow"
        point = StatePointRequest(
            "drum",
            "main",
            ("port", "inlet"),
            _TP,
            ("T", "v"),
            inputs=(("variable", "T"), ("port", "inlet")),
        )
        return ContributionV2(
            rows=tuple(
                algebraic_row(r, builders[r], kind, tuple(dimension_of(kind))) for r in self.rows
            ),
            owned_variables=(
                OwnedVariable(t, "temperature", "state"),
                OwnedVariable(v, "molar_flow", "state"),
            ),
            state_points=(point,),
        )


def _problem(raw: bool) -> tuple[V2Problem, list[np.ndarray]]:
    """A fresh MG material model, the drum compiled `equilibrium`, the point opened at MG-LL's
    feed, and the states (feed, T, P, V) in variable order."""
    model = mg_ll()
    feed = connection("F", MG_MASSES)
    unit = VolumeDrum(raw)
    binding = UnitBinding(
        UNIT,
        {},
        {"inlet": (BoundConnection(feed.connection, feed.definition_sha256, carried_index(feed)),)},
        {"main": "m" * 64},
        "steady",
    )
    found = UnitToCompile(unit, binding, WiringV2({"inlet": (feed,)}, {}))
    provider = model._compositions["mixed"].provider  # noqa: SLF001
    candidates = tuple(p.phase for p in provider.describe_method().phase_models)
    compiled = compile_units(
        [found],
        [feed],
        model,
        {POINT: PointOpening(candidates, frozenset(candidates), "equilibrium")},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
    )
    kinds = {feed.variable_id(s): s.quantity_kind for s in feed.slots}
    kinds |= {owned(UNIT, "x", "T"): "temperature", owned(UNIT, "x", "V"): "molar_flow"}
    topology = _Topology({"F": feed}, (found,), (), {}, kinds, ())
    problem = V2Problem(compiled, model, topology, POLICY)
    f = ids(feed)
    states = []
    for scale in SCALES:
        state = {f[f"n{k}"]: scale * z for k, z in enumerate(MG_Z)}
        state |= {f["T"]: T, f["P"]: MG_P, owned(UNIT, "x", "T"): T, owned(UNIT, "x", "V"): 0.0}
        states.append(np.array([state[v] for v in problem.variable_ids], dtype=np.float64))
    model.open(POINT, problem.point_inputs(POINT, states[0]))
    return problem, states


def _bits(values: Any) -> bytes:
    floats = [0.0 if v == 0.0 else float(v) for v in values]
    return struct.pack(f"<{len(floats)}d", *floats)


def _evaluated(raw: bool, label: float, monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    monkeypatch.setattr(points, "INACTIVE_LABEL", label)
    monkeypatch.setattr(material_model, "INACTIVE_LABEL", label)
    problem, states = _problem(raw)
    assert problem.model.signature(POINT) == ("LIQUID", "LIQUID.2")
    backend = compile_problem(problem.compiled.spec)
    meta = backend.metadata
    context = EvaluationContext(meta.model_version, meta.constants_sha256)
    found = []
    for x in states:
        residual, jacobian = backend.residual(x, context), backend.jacobian(x, context)
        assert residual.status == jacobian.status == "ok", residual.message
        found.append((residual, jacobian))
    return found


def test_q5_a8_at_c_above_1_labels_leave_rows_and_jacobian_bitwise_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    zero = _evaluated(False, 0.0, monkeypatch)
    one = _evaluated(False, 1.0, monkeypatch)
    entries = 0
    for (r0, j0), (r1, j1) in zip(zero, one, strict=True):
        assert all(math.isfinite(v) for v in (*r1.values, *j1.data))
        assert _bits(r0.values) == _bits(r1.values)
        assert (list(j0.indptr), list(j0.indices)) == (list(j1.indptr), list(j1.indices))
        assert _bits(j0.data) == _bits(j1.data)
        entries += len(r1.values) + len(j1.data)
    print(f"Q5.A8 C>1: {len(SCALES)} states, {entries} entries bitwise unchanged under label 1.0")
    assert entries > 0
    # the inactive family's outputs are the label, its amount +0.0, their rows +0.0
    problem, states = _problem(False)
    monkeypatch.setattr(material_model, "INACTIVE_LABEL", 1.0)
    bound = problem.compiled.points[POINT]
    evaluation = problem.model.evaluate(POINT, problem.point_inputs(POINT, states[0]))
    names = [name.rsplit(f"{POINT}.", 1)[1] for name in bound.symbols.values()]
    by_name = dict(
        zip(names, zip(evaluation.values, evaluation.jacobian, strict=True), strict=True)
    )
    assert by_name["VAPOR.v"][0] == 1.0 and _bits([by_name["VAPOR.n"][0]]) == _bits([0.0])
    assert all(v == 0.0 for v in (*by_name["VAPOR.v"][1], *by_name["VAPOR.n"][1]))


def test_q5_a8_at_c_above_1_mutation_a_raw_read_moves_and_is_refused_at_the_opening(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    problem, states = _problem(True)
    problem._x = states[0]  # noqa: SLF001  the pattern's state
    with pytest.raises(V2RunRefusedError) as refused:
        problem.pattern()
    assert [c.as_document() for c in refused.value.refusals] == [
        {"code": "inactive_phase_read", "params": {"row": f"{UNIT}.raw_read", "phase": "VAPOR"}}
    ]
    row = list(problem.compiled.spec.equation_ids).index(f"{UNIT}.raw_read")
    zero = _evaluated(True, 0.0, monkeypatch)
    one = _evaluated(True, 1.0, monkeypatch)
    moved = [r0.values[row] != r1.values[row] for (r0, _), (r1, _) in zip(zero, one, strict=True)]
    assert all(moved)
