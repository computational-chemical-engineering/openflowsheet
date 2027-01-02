"""The prototype's flowsheets around `ExternalBlock` (X27-WO3): test support.

`sheet` is the recycle of `docs/design/prototypes/x27/dc1_check.py` with every flow row the model's:
a mixer, a shift reactor with a permeate, a purge. The unknowns are the unit's inlet flows m and its
two outlets; the block stands where the prototype had its own projection, limits included, and the
package's `solve_newton` is called directly. `heated` is its smallest case, one reactant whose slip
falls with the temperature. Seeds and numbers are those of `fix2.py`.
"""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.numerics.newton import Evaluation, NewtonResult, Problem, solve_newton
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace
from openflowsheet.units_v2.external_block import (
    Conserved,
    ExternalAnswer,
    ExternalBlock,
    ExternalCalls,
    ExternalInterface,
    ExternalPort,
)

FLOW_TOL: Final = 3.1e-8
NOMINAL: Final = 4.12  # mol/s
#: Conserved rows; the last two are null spaces of stated reactions, with both signs.
SETS: Final = {
    "CHO: H2 CO CO2 H2O CH4": [[0, 1, 1, 0, 1], [2, 0, 0, 2, 4], [0, 1, 2, 1, 0]],
    "CHONS: CO H2O CO2 H2 N2 H2S": [
        [1, 0, 1, 0, 0, 0],
        [0, 2, 0, 2, 0, 2],
        [1, 1, 2, 0, 0, 0],
        [0, 0, 0, 0, 2, 0],
        [0, 0, 0, 0, 0, 1],
    ],
    "CH: H2 C2H4 C3H6 C2H6": [[0, 2, 3, 2], [2, 4, 6, 6]],
    "shift only: CO H2O CO2 H2": [[1, 0, 0, 1], [0, 1, 0, 1], [0, 0, 1, -1]],
    "A+B=2C+D: A B C D": [[1, 0, 0, 1], [0, 1, 0, 1], [0, 0, 1, -2]],
}
GASES: Final = ("CO", "H2O", "CO2", "H2", "N2", "H2S")
C: Final = len(GASES)
SHIFT: Final = np.array([-1.0, -1.0, 1.0, 1.0, 0.0, 0.0])
FEED: Final = np.array([1.0, 3.0, 0.05, 0.05, 0.02, 1e-6])
CUT: Final = np.array([0, 0, 0.1, 0.8, 0.02, 0.0])  # the share of a component that permeates
POLICY: Final = SolvePolicy(policy_id="x27-wo3", residual_tolerances={}, scales={})


def conserved(rows: Any, components: Sequence[str], names: str = "CHONS") -> Conserved:
    return Conserved(tuple(names[: len(rows)]), tuple(components), np.array(rows, dtype=float))


#: `SETS` as the block takes them, and the gases' elements.
ROWS: Final = {n: conserved(rows, n.split(": ")[1].split(), "12345") for n, rows in SETS.items()}
ELEMENTS: Final = conserved(SETS["CHONS: CO H2O CO2 H2 N2 H2S"], GASES)


def reactor(n: Any, rate: float = 3.0, cut: Any = CUT) -> Any:
    """Outlets (retentate, permeate): CO converted to a share 1 - exp(-rate 4.12 / N)."""
    made = n + SHIFT * (n[0] * (1.0 - np.exp(-rate * NOMINAL / n.sum())))
    return np.array([made * (1 - cut), made * cut])


@dataclass
class Shift:
    """The model: `law(n)` gives the outlets (2, C), T and P pass unchanged. `eps`: a relative
    error that is a function of the bits of n; `jerr`: one of each entry of the derivative."""

    law: Callable[[Any], Any]
    eps: float = 0.0
    seed: int = 0
    jerr: float = 0.0
    calls: int = 0

    def flows(self, n: Any) -> Any:
        out = self.law(n)
        if self.eps:
            digest = hashlib.sha256(n.tobytes() + bytes([self.seed])).digest()
            noise = np.random.default_rng(struct.unpack("<Q", digest[:8])[0])
            out = out * (1 + self.eps * noise.uniform(-1, 1, out.shape))
        return out

    def slope(self, n: Any) -> Any:
        """d(flows)/dn (2, C, C) by a complex step."""
        moved = [self.law(n + 1e-30j * row).imag / 1e-30 for row in np.eye(C)]
        df = np.moveaxis(np.array(moved), 0, 2)
        return df * (1 + self.jerr * np.random.default_rng(5).uniform(-1, 1, df.shape))

    def __call__(self, question: Any, purpose: str) -> ExternalAnswer:
        self.calls += 1
        n, (t, p) = np.array(question[:C]), question[C:]
        one, two = self.flows(n)
        y = [*one, t, *two, t, p, p]
        if purpose != "jacobian":
            return ExternalAnswer("ok", y)
        j = np.zeros((len(y), C + 2))
        j[:C, :C], j[C + 1 : 2 * C + 1, :C] = self.slope(n)
        j[[C, 2 * C + 1], C] = 1.0
        j[-2:, C + 1] = 1.0
        return ExternalAnswer("ok", y, j.tolist())


def shift_block(model: Any, **options: Any) -> ExternalBlock:
    interface = ExternalInterface(
        unit="R1",
        ports=(
            ExternalPort("feed", True, NOMINAL),
            ExternalPort("one", False, NOMINAL, pressure_given=False),
            ExternalPort("two", False, NOMINAL, pressure_given=False),
        ),
        conserved=ELEMENTS,
        **options,
    )
    return ExternalBlock("R1#ext", interface, ExternalCalls(model))


def filled(block: ExternalBlock, inputs: Any) -> Any:
    """The block's derivative as a matrix."""
    found = np.zeros((len(block.output_ids), len(block.input_ids)))
    for i, j, value in block.jacobian(inputs):
        found[i, j] = value
    return found


@dataclass(frozen=True)
class Sheet:
    problem: Problem
    start: Any
    block: ExternalBlock
    model: Shift

    def solve(self, start: Any = None) -> tuple[NewtonResult, Any]:
        found = solve_newton(
            self.problem, self.start if start is None else start, POLICY, trace=Trace()
        )
        return found, np.asarray(found.x)


#: The outlets' flows in the block's outputs, and the temperature and pressure of its inlet.
AT: Final = [*range(C), *range(C + 1, 2 * C + 1)]
STATE: Final = (620.0, 20e5)


def sheet(
    *,
    purge: float = 0.05,
    eps: float = 0.0,
    seed: int = 0,
    jerr: float = 0.0,
    feed: Any = FEED,
    start: Any = None,
    rate: float = 3.0,
    cut: Any = CUT,
    first: int = 0,
    **options: Any,
) -> Sheet:
    """`start`: the inlet flows of the start; `first`: 1 puts the permeate before the retentate."""
    model = Shift(lambda n: reactor(n, rate, cut)[:: 1 - 2 * first], eps, seed, jerr)
    block = shift_block(model, repeatability=eps, **options)
    back = (1 - purge) * np.array([1, 0.5, 0.1, 1, 1, 1.0])
    kept = slice(C * (1 + first), C * (2 + first))  # the retentate among the unknowns
    tau = max(FLOW_TOL, 10 * max(eps, 1e-8) * NOMINAL)

    def closed(n: Any) -> Any:
        return np.array(block.values([*n, *STATE]))[AT]

    def residual(z: Any) -> Evaluation:
        try:
            rows = [*(z[:C] - feed - back * z[kept]), *(z[C:] - closed(z[:C]))]
        except DomainError as error:
            return Evaluation("invalid_trial_state", message=str(error))
        return Evaluation("ok", tuple(float(v) for v in rows))

    def jacobian(z: Any) -> Any:
        j = np.eye(3 * C)
        j[:C, kept] = -np.diag(back)
        j[C:, :C] = -filled(block, [*z[:C], *STATE])[AT, :C]
        return sp.csc_matrix(j)

    names = tuple(f"{s}.{k}" for s in ("m", "one", "two") for k in GASES)
    ids = tuple(f"{s}.{k}" for s in ("mix", "ext.one", "ext.two") for k in GASES)
    tol = {i: tau if i.startswith("ext") else FLOW_TOL for i in ids}
    problem = Problem(
        names,
        ids,
        residual,
        jacobian,
        Scaling(column=dict.fromkeys(names, 3.0), row={i: 3.0 * tol[i] / FLOW_TOL for i in ids}),
        tol,
        dict.fromkeys(names, 0.0),
    )
    n = np.array(feed if start is None else start, dtype=float)
    return Sheet(problem, np.r_[n, closed(n)], block, model)


def balance(x: Any) -> float:
    """The largest element balance of the unit at x, mol/s."""
    out = x[C:].reshape(2, C).sum(0)
    return float(np.max(np.abs(ELEMENTS.matrix @ (out - x[:C]))))


def heated(k0: float, rise: float) -> tuple[str, list[float]]:
    """One reactant, slip exp(-k) with k = k0 exp(0.02 T); the row T = `rise`, from T = 0 (T is
    measured from 300 K). The outcome and the lengths of the steps."""

    def model(question: Any, purpose: str) -> ExternalAnswer:
        k = k0 * np.exp(0.02 * (question[2] - 300.0))
        slip, down = float(np.exp(-k)), float(-np.exp(-k) * k * 0.02)
        y = [slip, 1 - slip, question[2], question[3]]
        j = [[None, None, down, 0], [None, None, -down, 0], [None, None, 1, 0], [None, None, 0, 1]]
        given = [[0.0 if v is None else v for v in row] for row in j]
        return ExternalAnswer("ok", y, given if purpose == "jacobian" else None)

    interface = ExternalInterface(
        unit="R1",
        ports=(
            ExternalPort("feed", True, 1.0),
            ExternalPort("one", False, 1.0, pressure_given=False),
        ),
        conserved=conserved([[1, 1]], "AB"),
    )
    block = ExternalBlock("R1#ext", interface, ExternalCalls(model))

    def residual(x: Any) -> Evaluation:
        got = np.array(block.values([1.0, 0.0, x[0] + 300.0, 1e5]))[:2]
        return Evaluation("ok", tuple(float(v) for v in np.r_[x[0] - rise, x[1:] - got]))

    def jacobian(x: Any) -> Any:
        j = np.eye(3)
        j[1:, 0] = -filled(block, [1.0, 0.0, x[0] + 300.0, 1e5])[:2, 2]
        return sp.csc_matrix(j)

    names, rows = ("T", "c", "d"), ("row T", "row c", "row d")
    problem = Problem(
        names,
        rows,
        residual,
        jacobian,
        Scaling(
            column=dict(zip(names, (300.0, 3.0, 3.0), strict=True)),
            row=dict(zip(rows, (300.0, 39.0, 39.0), strict=True)),
        ),
        dict(zip(rows, (1e-6, 4e-7, 4e-7), strict=True)),
        {"c": 0.0, "d": 0.0},
    )
    trace = Trace()
    start = np.r_[0.0, np.array(block.values([1.0, 0.0, 300.0, 1e5]))[:2]]
    found = solve_newton(problem, start, POLICY, trace=trace)
    return found.outcome, [float(e.alpha) for e in trace.events if e.kind == "step_accepted"]
