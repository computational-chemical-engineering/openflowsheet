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
from dataclasses import replace
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_confined import T_D, P, Z  # noqa: E402
from test_flash_cgt1 import MG_BOX, _f  # noqa: E402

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
    """T, P, each slot's amounts keyed by the slot's label, the incipient composition W."""
    out = {"T": found.temperature, "P": found.pressure}
    for slot in found.slots:
        for i, amount in enumerate(slot.n):
            out[f"{slot.phase.render()}[{i}]"] = amount
    if found.incipient is not None:
        for i, w in enumerate(found.incipient.n):
            out[f"W[{i}]"] = w
    return out


def _rows(found: FaceFlash, rows: FaceRows) -> dict[str, np.ndarray]:
    assert rows.pressure is not None
    out = {"T": rows.temperature, "P": rows.pressure}
    for k, slot in enumerate(found.slots):
        for i in range(len(slot.n)):
            out[f"{slot.phase.render()}[{i}]"] = rows.amounts[k, i]
    if found.incipient is not None:
        assert rows.incipient is not None
        for i in range(len(found.incipient.n)):
            out[f"W[{i}]"] = rows.incipient[i]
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


# -- C2: TV, PBETA (β = 0), TBETA (β = 1) on MG (X08 §3) -----------------------------------------

#: X08.A10's feed (`test_flash_specs_w2b.FEED`), and β's one-sided step.
FEED: Final = (0.1, 0.9)
BETA_STEP: Final = 1e-4


def _tv(theta: np.ndarray) -> FaceFlash:
    return flash_face(
        xm.mg(), tuple(theta[:2]), "TV", None, float(theta[2]), xm.MG_M,
        temperature=float(theta[3]),
    )  # fmt: skip


def _pbeta(theta: np.ndarray) -> FaceFlash:
    return flash_face(
        xm.mg(), tuple(theta[:2]), "PBETA", float(theta[3]), float(theta[2]), xm.MG_M,
        phase="VAPOR", t_box=MG_BOX,
    )  # fmt: skip


def _tbeta(theta: np.ndarray) -> FaceFlash:
    return flash_face(
        xm.mg(), tuple(theta[:2]), "TBETA", None, float(theta[2]), xm.MG_M, phase="VAPOR",
        temperature=float(theta[3]),
    )  # fmt: skip


class _Dropped:
    """MG with one coupling term of the free variable dropped (the mutation): component A's
    entry of the ln φ partial in T or P, in every phase model (dropping a whole column leaves
    the PBETA and TBETA rows without the free variable: singular, not a wrong answer)."""

    def __init__(self, face: object, partial: str) -> None:
        self._face, self._partial = face, partial

    def __getattr__(self, name: str) -> object:
        return getattr(self._face, name)

    def evaluate(self, model: str, t: np.ndarray, p: np.ndarray, n: np.ndarray) -> object:
        values = self._face.evaluate(model, t, p, n)  # type: ignore[attr-defined]
        dropped = np.array(getattr(values.ln_phi, self._partial), copy=True)
        dropped[..., 0] = 0.0
        return replace(values, ln_phi=replace(values.ln_phi, **{self._partial: dropped}))


#: (name, flash, θ, free variable's partial, the columns differenced centrally).
STATES: Final = (
    ("MG-TV", _tv, (*FEED, _f("MG_TV", "V"), _f("MG_TV", "T")), "d_p", (0, 1, 2, 3)),
    ("MG-PBETA", _pbeta, (*FEED, 0.0, _f("MG_PBETA", "P")), "d_t", (0, 1, 3)),
    ("MG-TBETA", _tbeta, (*FEED, 1.0, _f("MG_TBETA", "T")), "d_p", (0, 1, 3)),
)


def _rows_at(face: object, found: FaceFlash, theta: np.ndarray, form: str) -> FaceRows:
    return implicit_rows(
        face, found.slots, theta[:2], found.pressure, found.temperature, form,  # type: ignore[arg-type]
        float(theta[2]), phase=None if form == "TV" else "VAPOR", incipient=found.incipient,
    )  # fmt: skip


@pytest.mark.parametrize("case", STATES, ids=[c[0] for c in STATES])
def test_spec_rows_against_central_differences(case: tuple) -> None:
    """TV (free P), PBETA (free T, the incipient VAPOR in ln W form) and TBETA (free P, the
    incipient LIQUID): the rows match the flash's central differences in z, the spec value V
    and the fixed T or P; with the free variable's ln φ partial dropped they do not."""
    name, solve, values, partial, central = case
    theta = np.array(values, dtype=float)
    form = name.removeprefix("MG-")
    found = solve(theta)
    assert (found.incipient is None) == (form == "TV")
    rows = _rows_at(xm.mg(), found, theta, form)
    assert abs(rows.residual) <= 1e-12 * (abs(theta[2]) if form == "TV" else 1.0)
    differences = _differences(solve, theta, central, 1e-6)
    worst, vanishing = _worst(found, rows, differences)
    mutant, _ = _worst(found, _rows_at(_Dropped(xm.mg(), partial), found, theta, form),
                       differences)  # fmt: skip
    print(f"\n{name}: max relative error {worst:.2e}, step 1e-6 relative, {vanishing} vanishing;"
          f" ln phi {partial} dropped: {mutant:.2e}")  # fmt: skip
    assert worst <= DERIVATIVE_TOL
    assert mutant > 1e3 * DERIVATIVE_TOL


@pytest.mark.parametrize("case", STATES[1:], ids=[c[0] for c in STATES[1:]])
def test_incipient_beta_column_one_sided(case: tuple) -> None:
    """DECISION F5-W2c2-2: the β column at β* = 0 (1) against the one-sided second-order
    difference (−3 f(0) + 4 f(h) − f(2h)) / 2h into the two-phase side (h = ±1e-4): T or P,
    the bulk amounts, the incipient phase's amounts (n W at the boundary) and its composition."""
    name, solve, values, _, _ = case
    theta = np.array(values, dtype=float)
    form = name.removeprefix("MG-")
    found = solve(theta)
    rows = _rows_at(xm.mg(), found, theta, form)
    assert found.incipient is not None and rows.incipient is not None
    label = found.incipient.phase.render()
    h = BETA_STEP if theta[2] == 0.0 else -BETA_STEP
    n_total = float(sum(FEED))

    def at(beta: float) -> dict[str, float]:
        moved = theta.copy()
        moved[2] = beta
        point = solve(moved)
        out = _quantities(point)
        new = next(s for s in point.slots if s.phase.render() == label)
        out.update({f"W[{i}]": a / sum(new.n) for i, a in enumerate(new.n)})
        return out

    base = _quantities(found)
    base.update({f"{label}[{i}]": 0.0 for i in range(len(FEED))})
    one, two = at(theta[2] + h), at(theta[2] + 2.0 * h)
    analytic = _rows(found, rows)
    sign = 1.0 if theta[2] == 0.0 else -1.0
    for i, w in enumerate(found.incipient.n):
        analytic[f"{label}[{i}]"] = np.array([0.0, 0.0, sign * n_total * w, 0.0])
    worst = 0.0
    for key, value in base.items():
        fd = (-3.0 * value + 4.0 * one[key] - two[key]) / (2.0 * h)
        row = float(analytic[key][2])
        if fd == 0.0 and row == 0.0:  # the fixed T or P
            continue
        worst = max(worst, abs(row - fd) / abs(fd))
    print(f"\n{name} beta column: max relative error {worst:.2e} (one-sided, h = {h:g})")
    assert worst <= 1e-5
