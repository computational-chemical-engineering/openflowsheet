"""The per-slot molar enthalpy channel (LINE07-X08 ruling 5, X08-R4): an opened point's
`PointEvaluation.phase_enthalpies[k]` and `phase_enthalpy_rows[k]` are `<label_k>.h` and its row
bitwise on every named-output path (C1), and the rows agree with central differences at the E-F6-10
(e) PR two-liquid state, where the chain's second slot has no output name (C2). The routed reads
also take n_p by slot, so the sequential sum of `phase_amounts[k]` is `<label_k>.n` bitwise here.
Run with `-s` for the numbers.

The channel moved `compiler_sha256` ff426b42 -> f4e05107 (X08-R4): `material/model.py` is in
`COMPILER_MODULES` (accepted on wp/X08, ruling LINE07-W5b6a-Q2 (a)); `v2_compiled_run.py` and
`reactivation.py` are not in it; `registry_sha256` c6a17144 unmoved; v1 never reads the channel.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "f4"), str(ROOT / "tests" / "f6")]

from compose_support import SUBSTREAM  # noqa: E402
from material_support import PH, TP, model_of  # noqa: E402
from sheet_method import material as sheet_material  # noqa: E402
from test_v2_certificate_routing import _pr_fresh  # noqa: E402

from openflowsheet.material.model import (  # noqa: E402
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)

FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
N_W: Final = float(FB04["inputs"]["n_H2O"]["double"])
OUTPUTS: Final = OutputRequest(per_phase=("n", "h", "v"), mixture=("T", "enthalpy_flow"))
POINT: Final = "pt"
#: E-F6-10 (e): PR-LL (W, H) at z = (0.5, 0.5), 300 K, 5 bar; F6-W4b2b-2's central-difference
#: steps per input: amounts (mol/s), T (K), P (Pa).
Z: Final = (0.5, 0.5)
P: Final = 5e5
STEPS: Final = (1e-6, 1e-6, 1e-3, 1.0)


def _bits(values: Any) -> bytes:
    values = tuple(values)
    return struct.pack(f"<{len(values)}d", *values)


def _opened(
    model: MaterialModel, spec: Any, inputs: tuple[float, ...]
) -> tuple[tuple[str, ...], Any, tuple[str, ...]]:
    count = len(inputs) - 2
    symbols = model.state_point(
        POINT,
        StateInputs(tuple(f"n{c}" for c in range(count)), ("a", "b")),
        spec,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OUTPUTS,
    )
    model.open(POINT, inputs)
    return tuple(symbols.outputs), model.evaluate(POINT, inputs), model.signature(POINT) or ()


def _sum(values: tuple[float, ...]) -> float:
    total = 0.0
    for value in values:
        total += value
    return total


def _water_ph(identifier: str) -> tuple[MaterialModel, Any, tuple[float, ...]]:
    h = float(FB04["isen"]["h_mass_elemental"])
    return model_of(identifier), PH, (N_W, h, float(FB04["inputs"]["P_out"]["double"]))


#: path -> (model, spec, inputs, the expected signature).
PATHS: Final = {
    "iapws95-TP": lambda: (
        model_of("composed.iapws95-v1"),
        TP,
        (N_W, float(FB04["inputs"]["T_in"]["double"]), float(FB04["inputs"]["P_in"]["double"])),
        ("VAPOR",),
    ),
    "iapws95-PH-two-phase": lambda: (*_water_ph("composed.iapws95-v1"), ("VAPOR", "LIQUID")),
    "coolprop-heos-PH-two-phase": lambda: (
        *_water_ph("composed.coolprop-heos-v1"),
        ("VAPOR", "LIQUID"),
    ),
    "sheet-C3-two-phase": lambda: (sheet_material(), TP, (1.0, 1.0, 1.0, 350.0, 1e5), None),
    "cubic-pr-face": lambda: (_pr_fresh()[0], TP, (*Z, 300.0, P), ("FLUID", "FLUID.2")),
}


@pytest.mark.parametrize("path", sorted(PATHS))
def test_c1_the_channel_is_the_named_output_bitwise(path: str) -> None:
    model, spec, inputs, expected = PATHS[path]()
    names, found, signature = _opened(model, spec, inputs)
    if expected is not None:
        assert signature == expected
    assert len(found.phase_enthalpies) == len(found.phase_enthalpy_rows) == len(signature)
    assert len(found.phase_amounts) == len(signature)
    named = 0
    for k, rendering in enumerate(signature):
        assert len(found.phase_enthalpy_rows[k]) == len(inputs)
        if f"{rendering}.h" not in names:
            continue
        h_at, n_at = names.index(f"{rendering}.h"), names.index(f"{rendering}.n")
        assert _bits((found.phase_enthalpies[k],)) == _bits((found.values[h_at],))
        assert _bits(found.phase_enthalpy_rows[k]) == _bits(found.jacobian[h_at])
        assert _bits((_sum(found.phase_amounts[k]),)) == _bits((found.values[n_at],))
        named += 1
    print(f"\n{path}: signature {signature}, {named} named slot(s) bitwise")
    assert named >= 1


def test_c2_rows_against_central_differences_at_e_f6_10_e() -> None:
    """Both slots, the unnamed `FLUID.2` included, on and off the opening (301 K: the face's set
    solve). A column whose difference quotient stands above its rounding floor (8 ulp(h_p) over
    2 step) by 1e3 is judged by relative difference; below it, the exact derivative is +0.0 (two
    phases of a binary at fixed T, P: Gibbs' phase rule fixes the phase compositions), and the row
    and the quotient must both lie within the floor. A wider amount step (1e-3 mol/s, the two
    phases persist) then resolves those columns to the same zero."""
    model, _ = _pr_fresh()
    names, _, signature = _opened(model, TP, (*Z, 300.0, P))
    assert signature == ("FLUID", "FLUID.2") and "FLUID.2.h" not in names
    worst = worst_floor = widest = 0.0
    for at in ((*Z, 300.0, P), (*Z, 301.0, P)):
        found = model.evaluate(POINT, at)
        for slot in range(2):
            h, row = found.phase_enthalpies[slot], found.phase_enthalpy_rows[slot]
            for j, step in enumerate(STEPS):
                fd = _quotient(model, at, slot, j, step)
                floor = 8.0 * math.ulp(h) / (2.0 * step)
                if abs(fd) > 1e3 * floor:
                    worst = max(worst, abs(row[j] - fd) / abs(fd))
                    continue
                worst_floor = max(worst_floor, abs(row[j]) / floor, abs(fd) / floor)
                widest = max(widest, abs(_quotient(model, at, slot, j, 1e-3)))
            print(f"\n{at[2]} K {signature[slot]}: h {h!r} row {row}")
    print(
        f"worst relative difference {worst:.2e}; floor columns: worst |row|, |fd| over the floor "
        f"{worst_floor:.2e}, |fd| at the 1e-3 mol/s step {widest:.2e}"
    )
    assert worst <= 1e-6
    assert worst_floor <= 1.0
    assert widest <= 1e-6


def _quotient(model: MaterialModel, at: tuple[float, ...], slot: int, j: int, step: float) -> float:
    up, down = list(at), list(at)
    up[j] += step
    down[j] -= step
    plus = model.evaluate(POINT, tuple(up)).phase_enthalpies[slot]
    minus = model.evaluate(POINT, tuple(down)).phase_enthalpies[slot]
    return (plus - minus) / (2.0 * step)
