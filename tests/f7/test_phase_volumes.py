"""F7-WO4, acceptance 1: `PointEvaluation.phase_volumes` and its rows (ADR 0066; the design note
`docs/design/F7-refresh.md` section 3.1): the molar volumes by slot of a point registered with
`volumes`, against central differences and against the point's total volume, at three, one and five
components with one and two phases, on the face path; and the two faceless paths at one component
(`composed.iapws95-v1`). A point without `volumes` has none. Run with `-s` for the numbers."""

from __future__ import annotations

import dataclasses
import json
import math
import sys
from pathlib import Path
from typing import Any, Final

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ("f4", "f6")]

from edge_states import POINT, edge, model, w3  # type: ignore[import-not-found]  # noqa: E402
from material_support import model_of  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.material.model import (  # noqa: E402
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.units_v2.compile import material_spec  # noqa: E402

OUTSIDE: Final = -1e-2
INSIDE: Final = 1e-1
ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final = json.loads((ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8"))
P_W: Final = float(FB04["inputs"]["P_out"]["double"])
H_W: Final = float(FB04["isen"]["h_mass_elemental"])
#: FB-04's wet outlet (n, h, P), and the same 1 MJ/kg hotter: vapour alone.
WATER: Final = {1: (2.0, H_W + 1.0e6, P_W), 2: (2.0, H_W, P_W)}


def _worst_row(material: MaterialModel, at: tuple[float, ...]) -> float:
    """The worst difference of the rows of v_p from Richardson central differences, relative to
    the largest row entry times its input over the same step (each column scaled by its input)."""
    found = material.evaluate(POINT, at)
    worst = 0.0
    for slot, row in enumerate(found.phase_volume_rows):
        differences = []
        for j, value in enumerate(at):
            if value == 0.0:
                assert j < len(at) - 2  # an absent component: no two-sided difference
                continue

            def quotient(step: float, j: int = j, value: float = value, slot: int = slot) -> float:
                up, down = list(at), list(at)
                up[j], down[j] = value + step, value - step
                plus = material.evaluate(POINT, tuple(up)).phase_volumes[slot]
                minus = material.evaluate(POINT, tuple(down)).phase_volumes[slot]
                return (plus - minus) / (up[j] - down[j])

            step = 1e-4 * abs(value)
            fd = (4.0 * quotient(step / 2) - quotient(step)) / 3.0
            differences.append((abs(value) * abs(row[j] - fd), abs(value * fd)))
        scale = max(size for _, size in differences)
        worst = max(worst, max(d for d, _ in differences) / scale)
    return worst


@pytest.mark.parametrize("phases", [1, 2])
@pytest.mark.parametrize("name", ["C3", "C1", "C5"])
def test_volumes_by_slot_on_the_face(name: str, phases: int) -> None:
    at = edge(name).at(OUTSIDE if phases == 1 else INSIDE)
    material = model()
    material.open(POINT, at)
    found = material.evaluate(POINT, at)
    assert len(found.phase_volumes) == len(found.phase_volume_rows) == phases
    face, t, p = w3.cubic().face, found.temperature, at[-1]
    # the independent total: the face's own v at each slot's (T, P, n, root)
    parts = [
        sum(n) * mp._at(face, "FLUID", t, p, n, root).v
        for n, root in zip(found.phase_amounts, found.roots, strict=True)
    ]
    total = sum(sum(n) * v for n, v in zip(found.phase_amounts, found.phase_volumes, strict=True))
    closure = abs(total / sum(parts) - 1.0)
    worst = _worst_row(material, at)
    print(f"\n{name}, {phases} phase(s): rows {worst:.2e}, sum of volumes {closure:.1e}")
    assert closure <= 1e-12
    assert worst <= 1e-6


def _water(volumes: bool) -> MaterialModel:
    material: MaterialModel = model_of("composed.iapws95-v1")
    (key,) = material._compositions
    material.state_point(
        POINT,
        StateInputs(("n",), ("h", "P")),
        material_spec((("h", "specific"), ("P", "specific"))),
        key,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
        volumes=volumes,
    )
    return material


@pytest.mark.parametrize("phases", [1, 2])
def test_volumes_by_slot_without_a_face(phases: int) -> None:
    """One component on `composed.iapws95-v1`: each slot's v is a
    declared-phase point's at the same (T, P)."""
    at = WATER[phases]
    material = _water(True)
    material.open(POINT, at)
    found = material.evaluate(POINT, at)
    signature = material.signature(POINT) or ()
    assert len(signature) == len(found.phase_volumes) == phases
    for family, v in zip(signature, found.phase_volumes, strict=True):
        assert math.isclose(v, _declared(family, found.temperature, at[-1]), rel_tol=1e-12)
    worst = _worst_row(material, at)
    print(f"\niapws95, {signature}: rows {worst:.2e}, v {found.phase_volumes}")
    assert worst <= 1e-6


def _declared(family: str, t: float, p: float) -> float:
    material: Any = model_of("composed.iapws95-v1")
    (key,) = material._compositions
    symbols = material.state_point(
        "declared",
        StateInputs(("n",), ("T", "P")),
        material_spec((("T", "specific"), ("P", "specific"))),
        key,
        PhasePolicy((family,)),
        OutputRequest(per_phase=("v",), mixture=()),
    )
    assert len(symbols.outputs) == 1
    (v,) = material.evaluate("declared", (1.0, t, p)).values
    return float(v)


def test_only_a_point_that_asks_reads_volumes() -> None:
    material = _water(False)
    material.open(POINT, WATER[2])
    found = material.evaluate(POINT, WATER[2])
    assert found.phase_volumes == () and found.phase_volume_rows == ()
    asked = _water(True)
    asked.open(POINT, WATER[2])
    again = asked.evaluate(POINT, WATER[2])
    assert again == found and again.phase_enthalpy_rows == found.phase_enthalpy_rows


def test_volumes_need_a_discovered_point_and_the_property() -> None:
    material = _water(False)
    (key,) = material._compositions
    request: Any = (
        StateInputs(("n",), ("h", "P")),
        material_spec((("h", "specific"), ("P", "specific"))),
        key,
    )
    outputs = OutputRequest(per_phase=("n",), mixture=())
    with pytest.raises(ValueError, match="volumes by slot"):
        material.state_point("d", *request, PhasePolicy(("VAPOR",)), outputs, volumes=True)
    provider = material.composition(key).provider
    provided = provider.describe().properties
    assert "v" in provided
    lacking = type(
        "NoVolume",
        (),
        {
            "__getattr__": lambda _, name: getattr(provider, name),
            "describe": lambda _: _without_v(provider.describe()),
        },
    )()
    material._compositions[key] = type(material.composition(key))(
        key, "composed.iapws95-v1", material.composition(key).version, lacking
    )
    with pytest.raises(StatePointRefusedError) as refused:
        material.state_point(
            "e", *request, PhasePolicy("method", "equilibrium"), outputs, volumes=True
        )
    assert "property:v:" in str(refused.value.coded.params)


def _without_v(capabilities: Any) -> Any:
    return dataclasses.replace(
        capabilities, properties=tuple(p for p in capabilities.properties if p != "v")
    )
