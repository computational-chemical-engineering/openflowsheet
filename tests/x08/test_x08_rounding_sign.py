"""K03 §5.3 (c), exact-target landing (X08-CID ruling 2, rule R2; R-1085; work order X08-CID-2).

An amount whose exact Newton target is `+0.0` used to land only when the factorization's rounding
overshot it (§5.3's crossing landing); when it undershot, the amount converged from above as a
residue the tolerance test accepts as a flowing stream, and the zero-flow class followed the sign
of the LU's rounding (F2 under `OPENBLAS_CORETYPE=Prescott`, F3 on macOS). R2 lands it at the full
step when one row alone fixes it there.

- (a) `_target_landing` on a one-row system, the landing case and four controls that do not land
  (a neighbour off `+0.0`, a specification row, a non-unit entry, a neighbour still moving), and
  `_bound_aware_step` taking the landing into its direction and landing set;
- (b) the step-sign falsifier (every Newton step times 1 + kε, k = −4 and +4, as
  `~/.cache/line07/x08cid/plug/perturb_step.py`): the dormant heater at Q = 0 (`heater_dormant`
  present, ĥ_O bitwise ĥ_I), the dormant heater with duty (`SPECIFICATION_CONFLICT` on
  `htr_energy`), the all-dormant mixer (`mixer_dormant` present), and at k = −4 PR-LB''s zero-flow
  cell (classified `zero_flow`). Without R2 the k = −4 cases fail on x86-64.

§5.3 (d), crossing-tie landing (D5 item 1; R-1086; work order X08-CID-3): at a shortened step
on which only components with an exact `+0.0` target cross, all of them land at `α_max`.

- (d-a) `_bound_aware_step` on a three-component system whose two amounts are each fixed at `+0.0`
  by one row: a crossing tie split by rounding (today one lands, one keeps a residue), a mixed
  step, and controls (an even tie, a full step under R2, a crossing component outside `T`);
- (d-b) the constructed tie, independent of the kernel: only the step entries of O's amounts are
  perturbed by a few ulps (a single overshoot, a mixed pattern, and the macOS-like pattern:
  every step +4ε and O's first amount −ε); the dormant and the duty heater keep their classes.
"""

from __future__ import annotations

import struct
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import pytest
import scipy.sparse as sp

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/f6", "tests/f4", "tests", "tests/f5")]

from sheet_method import ids  # noqa: E402
from test_boundary_diagnostics import Cell, classify  # noqa: E402
from test_boundary_diagnostics import run as run_cell  # noqa: E402
from test_std_heater import Q_HTR, ZERO, _h_in, heater_sheet, run_heater  # noqa: E402
from test_std_mixer import N1, N2, T1, T2, _h, run_mixer  # noqa: E402
from test_std_mixer import ZERO as MIX_ZERO  # noqa: E402

from openflowsheet.application.v2_compiled_run import _claimed  # noqa: E402
from openflowsheet.numerics import newton  # noqa: E402
from openflowsheet.numerics.newton import _bound_aware_step, _target_landing  # noqa: E402

EPS: Final = float(np.finfo(float).eps)


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


# -- (a) the rule on a one-row system ---------------------------------------------------------


def _landing(
    x: tuple[float, float],
    d: tuple[float, float],
    row: tuple[float, float],
    f: float,
) -> tuple[int, ...]:
    jacobian = sp.csc_matrix(np.array([row], dtype=np.float64))
    return _target_landing(np.array(x), np.array(d), np.zeros(2), np.array([f]), jacobian)


UNDERSHOT: Final = -0.5 * (1.0 - 4.0 * EPS)


def test_x08cid2_target_landing_lands_an_undershot_zero_target() -> None:
    """x = (0.5, 0.0), row n_0 − n_1 = 0 with F = 0.5 = J_00 x_0: the exact step on 0 is −0.5,
    the direction is 4 ulps short of it."""
    assert 0.5 + UNDERSHOT > 0.0
    assert _landing((0.5, 0.0), (UNDERSHOT, 0.0), (1.0, -1.0), 0.5) == (0,)
    assert _landing((0.5, 0.0), (UNDERSHOT, 0.0), (-1.0, 1.0), -0.5) == (0,)


@pytest.mark.parametrize(
    ("x", "d", "row", "f"),
    [
        pytest.param((0.5, 1e-20), (UNDERSHOT, 0.0), (1.0, -1.0), 0.5, id="neighbour-off-zero"),
        pytest.param((0.5, 0.0), (UNDERSHOT, 0.0), (1.0, -1.0), 0.5 - 1.0, id="spec-row-n-minus-1"),
        pytest.param((0.5, 0.0), (UNDERSHOT, 0.0), (2.0, -1.0), 1.0, id="entry-2"),
        pytest.param((0.5, 0.0), (UNDERSHOT, -1e-30), (1.0, -1.0), 0.5, id="neighbour-moving"),
    ],
)
def test_x08cid2_target_landing_controls(
    x: tuple[float, float], d: tuple[float, float], row: tuple[float, float], f: float
) -> None:
    assert _landing(x, d, row, f) == ()


def test_x08cid2_bound_aware_step_takes_the_landing() -> None:
    """The square system [[1, −1], [0, 1]] with F = (0.5, 0.0): α_max = 1, the direction on 0
    becomes −x_0 exactly and 0 joins the landing set; nothing is released."""
    x = np.array([0.5, 0.0])
    jacobian = sp.csc_matrix(np.array([[1.0, -1.0], [0.0, 1.0]]))
    direction, alpha, landing, released = _bound_aware_step(
        x,
        np.array([UNDERSHOT, 0.0]),
        np.zeros(2),
        opening=x.copy(),
        residual=[0.5, 0.0],
        jacobian=jacobian,
    )
    assert (alpha, landing, released) == (1.0, (0,), ())
    assert _bits(float(direction[0])) == _bits(-0.5)
    assert _bits(float(direction[1])) == _bits(0.0)


# -- (b) the step-sign falsifier ----------------------------------------------------------------


def _scale_steps(monkeypatch: pytest.MonkeyPatch, k: int) -> None:
    """Every Newton step from `solve_linear(_kept)` times 1 + kε: k < 0 undershoots every
    component by |k| ulps, k > 0 overshoots it."""
    factor = 1.0 + k * EPS
    one, kept = newton.solve_linear, newton.solve_linear_kept

    def solve_linear(matrix: Any, rhs: Any) -> Any:
        step, record = one(matrix, rhs)
        return step * factor, record

    def solve_linear_kept(matrix: Any, rhs: Any) -> Any:
        step, record, factorization = kept(matrix, rhs)
        return step * factor, record, factorization

    monkeypatch.setattr(newton, "solve_linear", solve_linear)
    monkeypatch.setattr(newton, "solve_linear_kept", solve_linear_kept)


@pytest.fixture(params=[-4, 4], ids=["k-4", "k+4"])
def step_sign(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> Iterator[int]:
    _scale_steps(monkeypatch, int(request.param))
    yield int(request.param)


def _forms(result: Any) -> set[tuple[str, str, str]]:
    return {e for e in _claimed(result) if e[0] == "zero_flow_form"}


def test_x08cid2_dormant_heater_under_either_sign(step_sign: int) -> None:
    """X08-CID F3's case: O seeded flowing (0.5, ĥ 1e6) at a dormant inlet, Q = 0."""
    _, problem, result = run_heater(ZERO, 0.0, h0=1.0e6)
    assert result.outcome == "CONVERGED", result.message
    o_h = ids(problem.topology.layouts["O"])["h"]
    h = problem.at(o_h, result.x)
    print(f"\nk {step_sign}: ĥ_O {h!r}; labelled {sorted(problem.labelled)}; {_forms(result)}")
    assert ("zero_flow_form", "heater:heater_dormant", "present") in _forms(result)
    assert problem.labelled == frozenset({o_h})
    assert _bits(h) == _bits(_h_in())


def test_x08cid2_duty_into_a_dormant_heater_under_either_sign(step_sign: int) -> None:
    """cf3's case: Q ≠ 0 at a dormant inlet is a conflict, not `STAGNATION` (at k = +4 through
    §5.3 (d), X08-CID-2-F1)."""
    _, _, result = run_heater(ZERO, Q_HTR)
    print(f"\nk {step_sign}: {result.outcome}: {result.message}")
    assert result.outcome == "SPECIFICATION_CONFLICT", result.message
    assert "zero_flow_conflict(heater.htr_energy)" in result.message


def test_x08cid2_dormant_mixer_under_either_sign(step_sign: int) -> None:
    """cf2's mixer: both inlets dormant, O seeded flowing."""
    _, _, result = run_mixer([(MIX_ZERO, _h(N1, T1)), (MIX_ZERO, _h(N2, T2))], h0=1.0e6)
    print(f"\nk {step_sign}: {result.outcome}; {_forms(result)}")
    assert result.outcome == "CONVERGED", result.message
    assert ("zero_flow_form", "mixer:mixer_dormant", "present") in _forms(result)


def test_x08cid2_pr_lb_zero_flow_cell_undershot(monkeypatch: pytest.MonkeyPatch) -> None:
    """X08-CID F2's class: PR-LB''s zero-flow cell at k = −4 (about 60 s). The cell's run is
    cached per process, so it is run here uncached."""
    _scale_steps(monkeypatch, -4)
    result = run_cell.__wrapped__(Cell("PR-LB'", "zero_flow")).result
    print(f"\nk -4: {classify(result)}; {result.render()}")
    assert classify(result) == "zero_flow"


# -- (d-a) §5.3 (d) on a three-component system ---------------------------------------------------

#: Rows `n_0 − n_2`, `n_1 − n_2`, `n_2` at x = (0.5, 0.5, 0.0): the exact step on 0 and 1 is −0.5.
TIE_X: Final = (0.5, 0.5, 0.0)
TIE_J: Final = ((1.0, 0.0, -1.0), (0.0, 1.0, -1.0), (0.0, 0.0, 1.0))
TIE_F: Final = (0.5, 0.5, 0.0)
OVER: Final = -0.5 - 2.0 * EPS  # 4 ulps past −0.5
UNDER: Final = -0.5 + EPS  # 2 ulps short of −0.5


def _tie_step(
    d: tuple[float, ...],
    x: tuple[float, ...] = TIE_X,
    j: tuple[tuple[float, ...], ...] = TIE_J,
    f: tuple[float, ...] = TIE_F,
) -> tuple[npt.NDArray[np.float64], float, tuple[int, ...], tuple[int, ...]]:
    at = np.array(x)
    return _bound_aware_step(
        at,
        np.array(d),
        np.zeros(len(x)),
        opening=at.copy(),
        residual=list(f),
        jacobian=sp.csc_matrix(np.array(j, dtype=np.float64)),
    )


@pytest.mark.parametrize(
    "d",
    [
        pytest.param((OVER, -0.5, 0.0), id="split-tie"),
        pytest.param((OVER, UNDER, 0.0), id="mixed"),
    ],
)
def test_x08cid3_crossing_tie_lands_all_of_t(d: tuple[float, float, float]) -> None:
    """Only 0 crosses (ratio 1 − 4ε); 1 reaches `+0.0` by arithmetic or stays 2 ulps above it.
    Both are in `T`, so both land at `α_max`; the direction and `α_max` are unchanged."""
    direction, alpha, landing, released = _tie_step(d)
    assert _bits(alpha) == _bits(0.9999999999999991)
    assert (landing, released) == ((0, 1), ())
    assert [_bits(float(v)) for v in direction] == [_bits(v) for v in d]


def test_x08cid3_even_tie_lands_as_before() -> None:
    """Both cross at the same ratio: §5.3's first paragraph already lands both."""
    _, alpha, landing, _ = _tie_step((OVER, OVER, 0.0))
    assert (_bits(alpha), landing) == (_bits(0.9999999999999991), (0, 1))


def test_x08cid3_full_step_is_r2s() -> None:
    """Nothing crosses: `α_max` is 1 and (c) lands the undershot 0; 1 reaches `+0.0` by
    arithmetic and is no landing."""
    direction, alpha, landing, _ = _tie_step((UNDER, -0.5, 0.0))
    assert (alpha, landing) == (1.0, (0,))
    assert _bits(float(direction[0])) == _bits(-0.5)


def test_x08cid3_a_crossing_component_outside_t_keeps_todays_landing() -> None:
    """Component 3 (row `−n_2 + 2 n_3`, F = 1.0: an entry 2, outside `T`) crosses with 0 at the
    same ratio: (d) is silent and 1 keeps its residue."""
    j = ((1.0, 0.0, -1.0, 0.0), (0.0, 1.0, -1.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, -1.0, 2.0))
    _, alpha, landing, _ = _tie_step((OVER, -0.5, 0.0, OVER), x=(*TIE_X, 0.5), j=j, f=(*TIE_F, 1.0))
    assert (_bits(alpha), landing) == (_bits(0.9999999999999991), (0, 3))


# -- (d-b) the constructed tie in the heater cases -------------------------------------------------


def _o_amounts(q_spec: float) -> list[int]:
    """The positions of O's amounts in the heater problem's state."""
    problem = heater_sheet(ZERO, q_spec).problem()
    position = {v: i for i, v in enumerate(problem.variable_ids)}
    return [position[v] for v in ids(problem.topology.layouts["O"])["n"]]


def _scale_entries(monkeypatch: pytest.MonkeyPatch, k: int, entries: dict[int, int]) -> None:
    """Every Newton step from `solve_linear(_kept)` times 1 + kε, then entry `i` of it times
    1 + `entries[i]`ε: an uneven rounding of the step, as a kernel's LU may give."""

    def scale(step: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
        scaled = step * (1.0 + k * EPS) if k else step.copy()
        for index, ulps in entries.items():
            scaled[index] = scaled[index] * (1.0 + ulps * EPS)
        return scaled

    one, kept = newton.solve_linear, newton.solve_linear_kept

    def solve_linear(matrix: Any, rhs: Any) -> Any:
        step, record = one(matrix, rhs)
        return scale(step), record

    def solve_linear_kept(matrix: Any, rhs: Any) -> Any:
        step, record, factorization = kept(matrix, rhs)
        return scale(step), record, factorization

    monkeypatch.setattr(newton, "solve_linear", solve_linear)
    monkeypatch.setattr(newton, "solve_linear_kept", solve_linear_kept)


#: (global k, {offset into O's amounts: ulps}); D5 item 1's table, last three rows.
UNEVEN: Final = [
    pytest.param(0, {0: 4}, id="single-overshoot"),
    pytest.param(0, {0: 4, 1: -4}, id="mixed"),
    pytest.param(4, {0: -1}, id="macos-like"),
]


def _perturb(
    monkeypatch: pytest.MonkeyPatch, q_spec: float, k: int, offsets: dict[int, int]
) -> list[int]:
    amounts = _o_amounts(q_spec)
    _scale_entries(monkeypatch, k, {amounts[o]: ulps for o, ulps in offsets.items()})
    return amounts


@pytest.mark.parametrize(("k", "offsets"), UNEVEN)
def test_x08cid3_dormant_heater_under_an_uneven_step(
    monkeypatch: pytest.MonkeyPatch, k: int, offsets: dict[int, int]
) -> None:
    """Without (d): CONVERGED, form `absent`, ĥ_O at its seed, labelled []."""
    amounts = _perturb(monkeypatch, 0.0, k, offsets)
    _, problem, result = run_heater(ZERO, 0.0, h0=1.0e6)
    o = ids(problem.topology.layouts["O"])
    assert [problem.variable_ids[i] for i in amounts] == list(o["n"])
    h = problem.at(o["h"], result.x)
    print(f"\n{k}, {offsets}: {result.outcome}; ĥ_O {h!r}; labelled {sorted(problem.labelled)}")
    assert result.outcome == "CONVERGED", result.message
    assert ("zero_flow_form", "heater:heater_dormant", "present") in _forms(result)
    assert problem.labelled == frozenset({o["h"]})
    assert _bits(h) == _bits(_h_in())


@pytest.mark.parametrize(("k", "offsets"), UNEVEN)
def test_x08cid3_duty_heater_under_an_uneven_step(
    monkeypatch: pytest.MonkeyPatch, k: int, offsets: dict[int, int]
) -> None:
    """Without (d): `BOUND_BLOCKED`, or a false success at ĥ_O 2.09e21 (macOS-like)."""
    amounts = _perturb(monkeypatch, Q_HTR, k, offsets)
    _, problem, result = run_heater(ZERO, Q_HTR)
    assert [problem.variable_ids[i] for i in amounts] == list(
        ids(problem.topology.layouts["O"])["n"]
    )
    print(f"\n{k}, {offsets}: {result.outcome}: {result.message}")
    assert result.outcome == "SPECIFICATION_CONFLICT", result.message
    assert "zero_flow_conflict(heater.htr_energy)" in result.message
