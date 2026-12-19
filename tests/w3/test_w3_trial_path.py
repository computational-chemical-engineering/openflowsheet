"""W3-D4-1 (`docs/derivations/W3-round1-rulings.md` §15.4, §15.7, gate G-D4a): the enthalpy-flow
trial path, on hand vectors.

- The core hook: `Problem.trial_map` sees `(x, d, α, _trial_point's trial, landed)`, with
  `landed` the step's landing at the full step and `()` after a halving, and the evaluator sees
  its image; `trial_map = None` and an identity map evaluate the same points bit for bit.
- The map (`v2_compiled_run.enthalpy_flow_trial`): a mapped entry equals the formula bitwise
  (evaluated in §15.4's order, then `normalize_zero`); copy targets equal their sources bitwise;
  landed and `dm == 0.0` entries, and entries with `m0` or `mt` 0.0, equal `_trial_point`'s
  bitwise; no other entry moves; the input is not written.
- The gate (`v2_compiled_run._cyclic`): a directed cycle in the material connection graph.
"""

from __future__ import annotations

import math
from typing import Final

import numpy as np
import numpy.typing as npt
import pytest
import scipy.sparse as sp

from openflowsheet.application import v2_compiled_run
from openflowsheet.canonical import normalize_zero
from openflowsheet.numerics.newton import Evaluation, Problem, _trial_point, solve_newton
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.verify.v2_certificate import UnitTerms

Array = npt.NDArray[np.float64]

POLICY: Final = SolvePolicy(policy_id="W3-D4-1-synthetic", residual_tolerances={}, scales={})

# -- the map, on hand vectors --

#: Variables: 0..2 amounts of carrier A (masses 2, 3, 5), 3 its ĥ; 4..5 amounts of carrier B
#: (masses 7, 11), 6 its ĥ; 7 a pressure; 8 a copy target of 3; 9 a free ĥ with no carrier.
CARRIER_A: Final = (3, (0, 1, 2), (2.0, 3.0, 5.0))
CARRIER_B: Final = (6, (4, 5), (7.0, 11.0))
X: Final = np.array([1.5, 0.25, 3.0, -2.2e5, 4.0, 1.0, 1.7e4, 1e5, -2.2e5, 3.3e3])
D: Final = np.array([30.0, -0.125, 7.0, -1.3e5, 0.5, -0.25, -900.0, 2.0, 1.1e4, 12.0])
ALPHA: Final = 0.375


def _mass(masses: tuple[float, ...], amounts: tuple[int, ...], v: Array) -> float:
    return math.fsum(m * float(v[j]) for m, j in zip(masses, amounts, strict=True))


def _formula(carrier: tuple[int, tuple[int, ...], tuple[float, ...]], trial: Array) -> float:
    at, amounts, masses = carrier
    m0, dm, mt = (_mass(masses, amounts, v) for v in (X, D, trial))
    h0, dh = float(X[at]), float(D[at])
    return normalize_zero((m0 * h0 + ALPHA * (m0 * dh + h0 * dm)) / mt)


def _bits(value: float) -> bytes:
    return np.float64(value).tobytes()


def _trial(landed: tuple[int, ...] = ()) -> Array:
    return _trial_point(X, D, ALPHA, np.zeros(X.size), landed)


def test_a_mapped_entry_is_the_formula_bitwise_and_nothing_else_moves() -> None:
    trial = _trial()
    before = trial.copy()
    mapped = v2_compiled_run.enthalpy_flow_trial((CARRIER_A, CARRIER_B), (), X, D, ALPHA, trial, ())
    assert _bits(mapped[3]) == _bits(_formula(CARRIER_A, trial))
    assert _bits(mapped[6]) == _bits(_formula(CARRIER_B, trial))
    assert mapped[3] != trial[3] and mapped[6] != trial[6]  # the cases do move
    others = [i for i in range(X.size) if i not in (3, 6)]
    assert mapped[others].tobytes() == trial[others].tobytes()
    assert trial.tobytes() == before.tobytes()  # the input is not written
    assert mapped is not trial


def test_copy_targets_equal_their_sources_bitwise_in_order() -> None:
    trial = _trial()
    pairs = ((8, 3), (9, 8))  # in order: 9 takes 8's value after 8 took 3's
    mapped = v2_compiled_run.enthalpy_flow_trial((CARRIER_A,), pairs, X, D, ALPHA, trial, ())
    assert _bits(mapped[8]) == _bits(mapped[3]) == _bits(_formula(CARRIER_A, trial))
    assert _bits(mapped[9]) == _bits(mapped[3])
    others = [i for i in range(X.size) if i not in (3, 8, 9)]
    assert mapped[others].tobytes() == trial[others].tobytes()


def test_a_landed_entry_is_trial_points_bitwise() -> None:
    trial = _trial(landed=(3,))
    assert trial[3] == 0.0  # `_trial_point` landed it on its (hand) bound 0
    mapped = v2_compiled_run.enthalpy_flow_trial(
        (CARRIER_A, CARRIER_B), (), X, D, ALPHA, trial, (3,)
    )
    assert _bits(mapped[3]) == _bits(trial[3])
    assert _bits(mapped[6]) == _bits(_formula(CARRIER_B, trial))


def test_dm_zero_leaves_the_entry_as_trial_point_gave_it() -> None:
    d = D.copy()
    d[4], d[5] = 11.0, -7.0  # 7·11 + 11·(−7) = 0.0 exactly
    assert _mass(CARRIER_B[2], CARRIER_B[1], d) == 0.0
    trial = _trial_point(X, d, ALPHA, np.zeros(X.size), ())
    mapped = v2_compiled_run.enthalpy_flow_trial((CARRIER_B,), (), X, d, ALPHA, trial, ())
    assert mapped.tobytes() == trial.tobytes()


@pytest.mark.parametrize("zero", ["m0", "mt"])
def test_a_zero_mass_at_x_or_at_the_trial_leaves_the_entry_unchanged(zero: str) -> None:
    x, d = X.copy(), D.copy()
    if zero == "m0":
        x[4] = x[5] = 0.0
    else:
        x[4], x[5], d[4], d[5] = 3.0, 0.375, -8.0, -1.0  # the trial's amounts are 0.0 exactly
    trial = _trial_point(x, d, ALPHA, np.zeros(x.size), ())
    masses = (_mass(CARRIER_B[2], CARRIER_B[1], v) for v in (x, d, trial))
    m0, dm, mt = masses
    assert (m0 if zero == "m0" else mt) == 0.0 and dm != 0.0
    mapped = v2_compiled_run.enthalpy_flow_trial((CARRIER_B,), (), x, d, ALPHA, trial, ())
    assert mapped.tobytes() == trial.tobytes()


# -- the core hook --


def _bounded_problem(seen: list[Array], trial_map: object) -> Problem:
    """R = (x0 + 1, x1 − 3), x0 ≥ 0: the full step lands x0 on its bound (landing (0,)); the
    first trial is refused out of domain, so the search halves once."""

    def evaluate(x: Array) -> Evaluation:
        seen.append(x.copy())
        if len(seen) == 2:  # the full-step trial (the first evaluation is the start)
            return Evaluation(status="out_of_domain", message="refused once")
        return Evaluation(status="ok", values=(float(x[0]) + 1.0, float(x[1]) - 3.0))

    return Problem(
        variable_ids=("x0", "x1"),
        row_ids=("r0", "r1"),
        residual=evaluate,
        jacobian=lambda x: sp.csc_matrix(np.eye(2)),
        scaling=Scaling(column={"x0": 1.0, "x1": 1.0}, row={"r0": 1.0, "r1": 1.0}),
        row_tolerance={"r0": 1e-12, "r1": 1e-12},
        lower_bounds={"x0": 0.0},
        trial_map=trial_map,  # type: ignore[arg-type]
    )


def test_the_hook_sees_the_landing_at_the_full_step_and_none_after_a_halving() -> None:
    calls: list[tuple[Array, Array, float, Array, tuple[int, ...]]] = []
    seen: list[Array] = []

    def shift(x: Array, d: Array, alpha: float, trial: Array, landed: tuple[int, ...]) -> Array:
        calls.append((x.copy(), d.copy(), alpha, trial.copy(), landed))
        out = trial.copy()
        out[1] = trial[1] + 0.5
        return out

    solve_newton(_bounded_problem(seen, shift), [1.0, 0.0], POLICY, trace=Trace())
    (x, d, alpha, trial, landed), (_, _, alpha_1, trial_1, landed_1) = calls[:2]
    assert landed == (0,) and landed_1 == ()
    assert alpha_1 == alpha / 2.0
    assert trial.tobytes() == _trial_point(x, d, alpha, np.array([0.0, -np.inf]), (0,)).tobytes()
    assert trial_1.tobytes() == _trial_point(x, d, alpha_1, np.array([0.0, -np.inf]), ()).tobytes()
    assert seen[1][1] == trial[1] + 0.5 and seen[2][1] == trial_1[1] + 0.5  # its image is read


def test_none_and_an_identity_map_evaluate_the_same_points_bitwise() -> None:
    def identity(x: Array, d: Array, alpha: float, trial: Array, landed: tuple[int, ...]) -> Array:
        return trial.copy()

    found = []
    for trial_map in (None, identity):
        seen: list[Array] = []
        result = solve_newton(_bounded_problem(seen, trial_map), [1.0, 0.0], POLICY, trace=Trace())
        found.append(([v.tobytes() for v in seen], result.outcome, result.x.tobytes()))
    assert found[0] == found[1]
    assert len(found[0][0]) >= 3


# -- the gate --


def _terms(*edges: tuple[str, str, str]) -> tuple[UnitTerms, ...]:
    """Units from (connection, from unit, to unit) edges; `""` is no unit (a boundary)."""
    units = sorted({u for _, a, b in edges for u in (a, b) if u})
    return tuple(
        UnitTerms(
            u,
            "std.test",
            tuple(c for c, _, b in edges if b == u),
            tuple(c for c, a, _ in edges if a == u),
        )
        for u in units
    )


@pytest.mark.parametrize(
    ("edges", "cyclic"),
    [
        # HR's graph: F -> M -> D -> S -> M (recycle h5), D -> product, S -> purge
        (
            (
                ("h1", "F", "M"),
                ("h2", "M", "D"),
                ("h3", "D", "P"),
                ("h4", "D", "S"),
                ("h5", "S", "M"),
                ("h6", "S", "W"),
            ),
            True,
        ),
        ((("s1", "F", "H"), ("s2", "H", "K")), False),  # a chain
        ((("s1", "F", "D"), ("s2", "D", "A"), ("s3", "D", "B"), ("s4", "A", "B")), False),
        ((("s1", "U", "U"),), True),  # a self-loop
        ((("s1", "F", "A"), ("s2", "A", "B"), ("s3", "B", "A"), ("s4", "C", "")), True),
        ((("s1", "", "A"), ("s2", "A", "")), False),  # boundary ends are no edge
    ],
)
def test_the_gate_is_a_directed_cycle_of_material_connections(
    edges: tuple[tuple[str, str, str], ...], cyclic: bool
) -> None:
    assert v2_compiled_run._cyclic(_terms(*edges)) is cyclic  # noqa: SLF001
