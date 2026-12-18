"""F5-W2a4: Q4.A8 and Q4.A9 on `cubic.pr-v1` over X08's W (`docs/roadmap/foundation-rulings.md`
Q4.R3, Q4.R6; registration X08 §3 PR-WSAT, §7 E-F5-3).

**Q4.A8** *Pure-fluid order*: at 101 325 Pa, H = h_L + β(h_V − h_L) with PR-WSAT's registered
h_L, h_V (`benchmarks/x08/reference.json`, the generator's, not this flash's) for β ∈ {0.25, 0.5,
0.75}. Both FLUID phases have x = 1.0 bitwise; the liquid-like one is FLUID and the vapour-like
one FLUID.2 at all three, the pair decided by v̂; T is PR-WSAT's T_sat within 1e-9 K and the
vapour fraction β within 1e-10 (sanity). Mutation control: the order by mass with v̂ dropped swaps
the labels between β = 0.25 and 0.75. At β = 0.5 the masses are bitwise equal. Every flash runs in
the method's T box (`describe().domain["T"]`, as `native_flash` does; DECISION F5-W2a4-2).

**Q4.A9** *No family churn*, in the method's T_c, P_c (W's PR inputs). Path 1: P = 1.13 P_c,
T = (0.93 + 0.005 k) T_c for k = 0..30 (31 TP flashes, each warm-started from the previous
closure): signature {FLUID} at every point (no signature change, so no restart), and the
character changes (at k = 18, T = 1.02 T_c). Path 2: P = 0.9 P_c, H from the liquid root's h at
0.9 T_c to h at 1.05 T_c in 8 equal steps (9 PH flashes, warm labels from the previous closure):
counts 1 → 2 → 1, every step between two signatures adjacent or none. Mutation control: the
same EOS declared `split` (`SplitDouble`: VAPOR and LIQUID are PR's roots the identification rule
calls vapour-like and liquid-like) on path 1 changes {LIQUID} → {VAPOR} at the character change,
a non-adjacent restart (the warm flash cannot hold the LIQUID slot's root there).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from typing import Final, Literal

import numpy as np
import pytest
from numpy.typing import NDArray

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from compose_support import SUBSTREAM, method  # noqa: E402
from m04_schema_fixtures import machine_class  # noqa: E402
from material_support import ELEMENTAL  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import (  # noqa: E402
    LIQUID_LIKE_ABOVE,
    PhaseModelEvaluator,
    PhaseModelValues,
)
from openflowsheet.phase.contract import PHASE_SET, Slot, adjacent  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.multiphase import Slot as FaceSlot  # noqa: E402
from openflowsheet.phase.order import SlotKey, order  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402

type Array = NDArray[np.float64]

ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
SAT: Final = REFERENCE["values"]["PR_WATER_SAT"]
PR: Final = REFERENCE["inputs"]["PR"]
T_SAT: Final = float(SAT["T_sat"])
H_L: Final = float(SAT["h_L"])
H_V: Final = float(SAT["h_V"])
P_ATM: Final = 101325.0
M_W: Final = float(PR["M"]["W"])
T_C: Final = float(PR["T_c"]["W"])
P_C: Final = float(PR["P_c"]["W"])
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
    face: PhaseModelEvaluator,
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


#: Q4.A8's β = 0.5 slot masses (liquid, vapour) on the machine class they were recorded on. FL1's
#: early union (ADR 0064 Amendment 4; re-taken on wp/STAB1, ADR 0080 D4) accepts this pure-W PH
#: flash at [200, 400] K: slot totals 0.5 / 0.49999999999999994, one ulp apart (EU off 0.5 / 0.5,
#: bitwise equal masses). The order is v̂'s either way (the labels and flags are unchanged). The
#: last bit follows the OpenBLAS kernel (DECISION PERF-pins-1), so elsewhere ADR 0007 D2.1 holds.
#: Re-pinned on wp/X09 (X09-WO2, registration §4; `docs/X09_DECISIONS.md` X09-WO2-6): the flash now
#: takes the saturation route, β = (h − h^L)/(h^V − h^L) by the lever rule at T_sat, slot totals
#: 0.4999999999999998 / 0.5000000000000002 (2 ulp each side of 0.5); labels, flags and characters
#: unchanged, masses D2.1-equal. Was (0.009007634, 0.009007633999999999).
HALF_MASSES: Final = (0.009007633999999997, 0.009007634000000004)
PINNED_ON: Final = "x86_64/Haswell"


def _half_masses(liquid: float, vapour: float) -> bool:
    if machine_class() == PINNED_ON:
        return (liquid, vapour) == HALF_MASSES
    # D2.1 itself, not `same_or_within_policy`: that one is bitwise on every Linux x86-64, but the
    # last bit follows the kernel (x86_64/SkylakeX is not PINNED_ON; CI 49822754424, STAB1F-CI-1)
    return abs(liquid - vapour) <= 1e-9 * max(abs(liquid), abs(vapour))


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
        # v̂ alone decides (registered for that reason); the masses are HALF_MASSES (one ulp
        # apart since FL1) on PINNED_ON, D2.1-equal elsewhere (aarch64, macOS: 0.009007634
        # against 0.009007634000000002 before FL1)
        assert _half_masses(*masses), masses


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
    assert liquid.x == vapour.x
    assert _half_masses(liquid.mass, vapour.mass), (liquid.mass, vapour.mass)  # X08-CI1, FL1


# -- Q4.A9 ---------------------------------------------------------------------------------------


def _step(a: tuple[PhaseId, ...], b: tuple[PhaseId, ...]) -> bool:
    """Two consecutive signatures are equal or adjacent (`phase.contract.adjacent`)."""
    return a == b or adjacent((Slot(PHASE_SET, POINT, a),), (Slot(PHASE_SET, POINT, b),))


def _path_1(face: PhaseModelEvaluator) -> list[FaceFlash | None]:
    """Path 1, warm-started; `None` where the warm flash fails (the attempt must restart), and
    then the cold flash's answer follows as the next warm start."""
    out: list[FaceFlash | None] = []
    warm = None
    for k in range(31):
        t = (0.93 + 0.005 * k) * T_C
        try:
            found = _flash(face, "TP", 1.13 * P_C, t, warm)
        except FlashError:
            out.append(None)
            found = _flash(face, "TP", 1.13 * P_C, t)
        out.append(found)
        warm = found.slots
    return out


def test_q4_a9_supercritical_isobar_holds_one_fluid_and_changes_character() -> None:
    path = _path_1(_water().face)
    assert len(path) == 31 and all(found is not None for found in path)
    found = [f for f in path if f is not None]
    assert all(f.signature == (FLUID,) for f in found)
    assert not any("root_switch" in r or "relabel" in r for f in found for r in f.records)
    characters = [f.characters[0] for f in found]
    changes = [k for k in range(1, 31) if characters[k] != characters[k - 1]]
    print(f"\nQ4.A9 path 1: 31 points, character changes at k = {changes}")
    assert characters[0] == "liquid_like" and characters[-1] == "vapour_like"
    assert changes == [18]


def test_q4_a9_subcritical_ph_path_counts_one_two_one_by_adjacent_steps() -> None:
    water = _water()
    p = 0.9 * P_C
    values = water.face.evaluate(
        "FLUID", np.array([0.9 * T_C, 1.05 * T_C]), np.array([p, p]), np.array([[1.0], [1.0]])
    )
    assert values.present[0].all()
    h0, h1 = (float(h) for h in values.h.value[0])
    warm = None
    path = []
    for k in range(9):
        found = _flash(water.face, "PH", p, h0 + (h1 - h0) * k / 8, warm)
        path.append(found)
        warm = found.slots
    counts = [len(f.signature) for f in path]
    print(f"\nQ4.A9 path 2: 9 points, counts {counts}")
    assert counts[0] == 1 and counts[-1] == 1 and max(counts) == 2
    rises = [k for k in range(1, 9) if counts[k] > counts[k - 1]]
    falls = [k for k in range(1, 9) if counts[k] < counts[k - 1]]
    assert len(rises) == 1 and len(falls) == 1 and rises[0] < falls[0]
    assert all(_step(a.signature, b.signature) for a, b in zip(path, path[1:], strict=False))
    assert path[0].characters == ("liquid_like",) and path[-1].characters == ("vapour_like",)


@dataclass(frozen=True)
class SplitDouble:
    """`cubic.pr-v1`'s face declared `split` (test double): VAPOR and LIQUID are the roots the
    method's identification rule (Π > `LIQUID_LIKE_ABOVE`) calls vapour-like and liquid-like."""

    face: PhaseModelEvaluator
    fluid_model: Literal["split", "single"] = "split"
    phase_models: tuple[str, ...] = ("VAPOR", "LIQUID")

    @property
    def components(self) -> tuple[str, ...]:
        return self.face.components

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        values = self.face.evaluate("FLUID", temperature, pressure, n)
        liquid = values.character > LIQUID_LIKE_ABOVE
        keep = liquid if phase == "LIQUID" else ~liquid
        return replace(values, phase=phase, present=values.present & keep)


def test_q4_a9_mutation_split_double_restarts_non_adjacently_on_path_1() -> None:
    path = _path_1(SplitDouble(_water().face))
    restarts = [k for k, found in enumerate(path) if found is None]
    found = [f for f in path if f is not None]
    signatures = [f.signature for f in found]
    print(f"\nQ4.A9 mutation: warm flash fails at entries {restarts}; signatures "
          f"{sorted({tuple(p.render() for p in s) for s in signatures})}")  # fmt: skip
    assert restarts == [18]
    before, after = path[17], path[19]
    assert before is not None and after is not None
    assert before.signature == (PhaseId("LIQUID", None, 1),)
    assert after.signature == (PhaseId("VAPOR", None, 1),)
    assert not _step(before.signature, after.signature)
    assert signatures.count(before.signature) == 18 and signatures.count(after.signature) == 13
