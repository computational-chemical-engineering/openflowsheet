"""F5-W2a4: Q4.A8 on `cubic.pr-v1` over X08's W (`docs/roadmap/foundation-rulings.md`
Q4.R3, Q4.R6; registration X08 §3 PR-WSAT, §7 E-F5-3).

**Q4.A8** *Pure-fluid order*: at 101 325 Pa, H = h_L + β(h_V − h_L) with PR-WSAT's registered
h_L, h_V (`benchmarks/x08/reference.json`, the generator's, not this flash's) for β ∈ {0.25, 0.5,
0.75}. Both FLUID phases have x = 1.0 bitwise; the liquid-like one is FLUID and the vapour-like
one FLUID.2 at all three, the pair decided by v̂; T is PR-WSAT's T_sat within 1e-9 K and the
vapour fraction β within 1e-10 (sanity). Mutation control: the order by mass with v̂ dropped swaps
the labels between β = 0.25 and 0.75. At β = 0.5 the masses are bitwise equal. Every flash runs in
the method's T box (`describe().domain["T"]`, as `native_flash` does; DECISION F5-W2a4-2).
"""

from __future__ import annotations

import json
import sys
from functools import cache
from pathlib import Path
from typing import Any, Final, Literal

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.multiphase import Slot as FaceSlot  # noqa: E402
from openflowsheet.phase.order import SlotKey, order  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
SAT: Final = REFERENCE["values"]["PR_WATER_SAT"]
PR: Final = REFERENCE["inputs"]["PR"]
T_SAT: Final = float(SAT["T_sat"])
H_L: Final = float(SAT["h_L"])
H_V: Final = float(SAT["h_V"])
P_ATM: Final = 101325.0
M_W: Final = float(PR["M"]["W"])
FLUID: Final = PhaseId("FLUID", None, 1)
FLUID_2: Final = PhaseId("FLUID", None, 2)
POINT: Final = "pt"


@cache
def _water() -> NativeProvider:
    descriptor = method("cubic.pr-v1")
    provider = compose_method(descriptor, x08_lock(("W",)), SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider) and provider.face.fluid_model == "single"
    return provider


def _flash(
    face: Any,
    form: Literal["TP", "PH"],
    pressure: float,
    value: float,
    warm: tuple[FaceSlot, ...] | None = None,
) -> FaceFlash:
    water = _water()
    return flash_face(
        face, (1.0,), form, pressure, value, (M_W,), t_box=water.describe().domain["T"],
        warm=warm, keys=water.keys, point=POINT,
    )  # fmt: skip


# -- Q4.A8 ---------------------------------------------------------------------------------------


@cache
def _a8(beta: float) -> FaceFlash:
    return _flash(_water().face, "PH", P_ATM, H_L + beta * (H_V - H_L))


def _keys(found: FaceFlash, *, v_hat: bool) -> list[SlotKey]:
    keys = []
    for slot, v in zip(found.slots, found.v, strict=True):
        x = tuple(float(a) / sum(slot.n) for a in slot.n)
        keys.append(SlotKey(slot.model, None, x, v / M_W if v_hat else None, sum(slot.n) * M_W))
    return keys


@pytest.mark.parametrize("beta", [0.25, 0.5, 0.75])
def test_q4_a8_pure_fluid_order_by_v_hat(beta: float) -> None:
    found = _a8(beta)
    assert found.signature == (FLUID, FLUID_2)
    liquid, vapour = found.slots
    assert (liquid.phase, vapour.phase) == (FLUID, FLUID_2)
    assert found.characters == ("liquid_like", "vapour_like")
    for slot in found.slots:
        (x,) = (a / sum(slot.n) for a in slot.n)
        assert x == 1.0  # bitwise
    (flag,) = found.order.flags
    assert flag.key == "v_hat" and not flag.near_threshold and not flag.indistinguishable
    assert found.v[0] < found.v[1]
    assert abs(found.temperature - T_SAT) <= 1e-9
    assert abs(sum(vapour.n) - beta) <= 1e-10
    masses = (sum(liquid.n) * M_W, sum(vapour.n) * M_W)
    print(f"\nQ4.A8 beta {beta}: n {liquid.n[0]!r} {vapour.n[0]!r}, masses {masses!r}, "
          f"T - T_sat {found.temperature - T_SAT:.3e}")  # fmt: skip
    if beta == 0.5:
        assert masses[0] == masses[1]  # bitwise: v̂ alone decides (registered for that reason)


def test_q4_a8_mutation_mass_alone_swaps_the_labels_between_a_quarter_and_three_quarters() -> None:
    liquid_ids = []
    for beta in (0.25, 0.75):
        found = _a8(beta)
        assert order(_keys(found, v_hat=True), _water().keys).ids == (FLUID, FLUID_2)
        mutated = order(_keys(found, v_hat=False), _water().keys)
        (flag,) = mutated.flags
        assert flag.key == "mass"
        liquid_ids.append(mutated.ids[mutated.permutation.index(0)])
    assert liquid_ids == [FLUID_2, FLUID]
    # at β = 0.5 every key but v̂ ties: with v̂ dropped the order is undecided there
    liquid, vapour = _keys(_a8(0.5), v_hat=False)
    assert (liquid.x, liquid.mass) == (vapour.x, vapour.mass)
