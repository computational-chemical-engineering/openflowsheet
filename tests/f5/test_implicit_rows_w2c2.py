"""F5-W2c2: `multiphase.implicit_rows` over a confined slot's support (ADR 0064 D1 and D6; Q4.R8),
against central differences of `flash_face`.

Every derivative is checked against Richardson-extrapolated central differences of the flash
itself (steps h and 2h), as `test_flash_c1.py`'s IFT test does: the rows describe the solve's
function only if they agree with it. Q4.A10's confined state (`test_confined.py`): TP at
T_d − 0.01 K, 1e5 Pa, z = (0.1, 0.9), the set {FLUID, FLUID(water)}, the water slot holding
water alone (its N2 row +0.0 on both sides).
"""

from __future__ import annotations

import math
import struct
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Final

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_confined import T_D, P, Z  # noqa: E402

from openflowsheet.phase.multiphase import (  # noqa: E402
    FaceFlash,
    FaceRows,
    flash_face,
    implicit_rows,
)

#: The rows against the differences (relative), as `test_flash_c1.py`'s DERIVATIVE_TOL.
DERIVATIVE_TOL: Final = 1e-6
#: A difference below this fraction of its quantity's scale is the solve's noise (vanishing).
RESOLUTION: Final = 1e-12


def _quantities(found: FaceFlash) -> dict[str, float]:
    """T and each slot's amounts, keyed by the slot's label."""
    out = {"T": found.temperature}
    for slot in found.slots:
        for i, amount in enumerate(slot.n):
            out[f"{slot.phase.render()}[{i}]"] = amount
    return out


def _rows(found: FaceFlash, rows: FaceRows) -> dict[str, np.ndarray]:
    out = {"T": rows.temperature}
    for k, slot in enumerate(found.slots):
        for i in range(len(slot.n)):
            out[f"{slot.phase.render()}[{i}]"] = rows.amounts[k, i]
    return out


def _differences(
    solve: Callable[[np.ndarray], FaceFlash],
    theta: np.ndarray,
    columns: tuple[int, ...],
    step: float,
) -> dict[int, tuple[float, dict[str, float]]]:
    """Column j -> (h, Richardson's (4 D(h) − D(2h)) / 3 per quantity), D the central difference."""
    out = {}
    for j in columns:
        h = step * abs(theta[j])

        def central(h: float, j: int = j) -> dict[str, float]:
            up, down = theta.copy(), theta.copy()
            up[j] += h
            down[j] -= h
            a, b = _quantities(solve(up)), _quantities(solve(down))
            assert a.keys() == b.keys(), (j, sorted(a), sorted(b))
            return {k: (a[k] - b[k]) / (2.0 * h) for k in a}

        fine, coarse = central(h), central(2.0 * h)
        out[j] = (h, {k: (4.0 * fine[k] - coarse[k]) / 3.0 for k in fine})
    return out


def _worst(
    found: FaceFlash, rows: FaceRows, differences: dict[int, tuple[float, dict[str, float]]]
) -> tuple[float, int]:
    """The largest relative error of the rows over the columns, and the vanishing entries."""
    values, analytic = _quantities(found), _rows(found, rows)
    assert values.keys() == analytic.keys()
    worst, vanishing = 0.0, 0
    for j, (h, difference) in differences.items():
        for key, fd in difference.items():
            row = float(analytic[key][j])
            if row == 0.0 and fd == 0.0:
                continue
            scale = max(abs(values[key]), abs(fd) * h, math.ulp(1.0))
            if abs(fd) * h <= RESOLUTION * scale and abs(row) * h <= RESOLUTION * scale:
                vanishing += 1
                continue
            worst = max(worst, abs(row - fd) / max(abs(fd), abs(row)))
    return worst, vanishing


# -- C1: the confined slot (Q4.A10) --------------------------------------------------------------


def _confined(theta: np.ndarray) -> FaceFlash:
    return flash_face(
        xm.ConfinedWaterMethod(), tuple(theta[:2]), "TP", float(theta[3]), float(theta[2]),
        xm.CW_M,
    )  # fmt: skip


def test_confined_rows_against_central_differences() -> None:
    """Q4.A10's {FLUID, FLUID(water)} at T_d − 0.01 K: the rows over the water slot's support
    (water alone) match the flash's differences in z, T and P; its N2 row is +0.0."""
    theta = np.array([*Z, T_D - 0.01, P])
    face = xm.ConfinedWaterMethod()
    found = _confined(theta)
    assert [s.model for s in found.slots] == ["FLUID", "FLUID(water)"]
    rows = implicit_rows(face, found.slots, np.asarray(Z), P, found.temperature, "TP")
    water = rows.amounts[1, 1]
    assert all(struct.pack("<d", v) == struct.pack("<d", 0.0) for v in water)
    differences = _differences(_confined, theta, (0, 1, 2, 3), 1e-6)
    worst, vanishing = _worst(found, rows, differences)
    print(f"\nconfined (Q4.A10, T_d - 0.01 K): max relative error {worst:.2e}, step 1e-6 "
          f"relative, {vanishing} vanishing")  # fmt: skip
    assert worst <= DERIVATIVE_TOL
