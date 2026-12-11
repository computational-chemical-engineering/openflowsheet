"""Q8.A5 = X08.A15 (F5-W2d item 3): the salt leaves on SL's dilution path through the attempt
contract (`phase.contract.solve`, `F5-phase-contract-v3`).

SL (X08 §2, §3): 300 K, 1e5 Pa, n_S = 1 mol/s, n_SW from 1.5 to 3.0 mol/s; the solid vanishes at
n_SW* = 2.143858918806291085. The path is a test-only compiled problem (`test_fluid_roots.RootToy`'s
pattern): unknowns (n_SW, s), rows n_SW − 3.0 (the path parameter driven to its end) and
s − SOLID(S).n_S (the point's solid amount at the frozen set, +0.0 without the slot), s ≥ 0 the
watched variable. The point is a stand-in for `MaterialModel` over `flash_face` on SL's face (open:
the unrestricted flash; evaluate: `solve_set` at the frozen slots, refused when a slot leaves;
indicators: tm_S < 0 at one liquid; discover, stability: the flash's).

Finding F5-W2d-F1: the ruling's reading (T03 §4.6: an attempt ending `BOUND_BLOCKED` with the
watched solid amount in `blocked_by` closes `phase_disappeared(<point>, SOLID(S), s)`) needs a
watched-variable declaration the v3 contract does not have (`_Run.blocked` returns `None` by
design: "a phase leaves through the screen's amount test"), and "the bracket" has no definition in
the ADR or the registration. The test asserts that reading and is a strict xfail until ruled.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt
import pytest
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_fluid_roots import CONTRACT_POLICY  # noqa: E402

from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.material.model import SetChangedError  # noqa: E402
from openflowsheet.material.phase_id import PhaseSet  # noqa: E402
from openflowsheet.numerics.scaling import Scaling  # noqa: E402
from openflowsheet.numerics.solve_record import Trace  # noqa: E402
from openflowsheet.phase.contract import PHASE_SET, ContractResult, solve  # noqa: E402
from openflowsheet.phase.multiphase import FlashError, Slot, flash_face, solve_set  # noqa: E402
from openflowsheet.phase.multiphase import test_set as closure_test  # noqa: E402
from openflowsheet.phase.stability import TangentPlaneReport  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
SL: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))[
    "values"
]["SL_DILUTION"]
T: Final = 300.0
P: Final = 1e5
N_S: Final = 1.0
N_FROM: Final = 1.5
N_TO: Final = 3.0
POINT: Final = "pt"
SOLID: Final = "SOLID(S)"


@dataclass(frozen=True)
class _Found:
    signature: PhaseSet
    amounts: tuple[float, ...] = ()
    solid: float = 0.0
    flagged: bool = False
    untracked: tuple[Any, ...] = ()  # `Indicators.untracked` (X08-WO4-C: `AttemptRecord.notes`)


class _SLPoint:
    """The `MaterialModel` calls `contract.solve` makes, on SL's face at one point."""

    def __init__(self) -> None:
        self.face = xm.sl()
        self.slots: list[Slot] = []
        #: n_SW at each opening (the initializer's, then each restart's).
        self.opened: list[float] = []

    @staticmethod
    def _z(inputs: tuple[float, ...]) -> np.ndarray:
        return np.array(inputs[:2])

    def opened_dormant(self, point_id: str) -> bool:
        del point_id  # SL's point always carries salt water: never opened dormant (sheet C4)
        return False

    def _flash(self, inputs: tuple[float, ...]) -> tuple[list[Slot], TangentPlaneReport]:
        found = flash_face(self.face, tuple(inputs[:2]), "TP", P, T, (0.1, 0.1))
        return list(found.slots), found.stability

    def open(self, point: str, inputs: tuple[float, ...]) -> _Found:
        self.opened.append(inputs[0])
        self.slots, _ = self._flash(inputs)
        return _Found(tuple(s.phase for s in self.slots))

    def discover(self, point: str, inputs: tuple[float, ...]) -> _Found:
        slots, _ = self._flash(inputs)
        return _Found(tuple(s.phase for s in slots))

    def settle(self, point: str, inputs: tuple[float, ...]) -> None:
        self.evaluate(point, inputs)

    def evaluate(self, point: str, inputs: tuple[float, ...]) -> _Found:
        removals: list[tuple[str, float]] = []
        try:
            solved, *_, removed = solve_set(
                self.face, self.slots, self._z(inputs), P, T, "TP", removals=removals
            )
        except FlashError as error:
            raise DomainError(str(error)) from error
        if removed:  # the material model's typed refusal (X08-WO6)
            raise SetChangedError(f"the frozen set lost a slot: {removed}", tuple(removals))
        if len(solved) != len(self.slots):
            raise DomainError(f"the frozen set lost a slot: {removed}")
        self.slots = solved
        solid = sum(s.n[1] for s in solved if s.model == SOLID)
        return _Found(tuple(s.phase for s in solved), tuple(sum(s.n) for s in solved), solid)

    def indicators(self, point: str, inputs: tuple[float, ...]) -> _Found:
        return _Found((), flagged=self.tm_s(inputs[0]) < 0.0)

    def stability(self, point: str, inputs: tuple[float, ...]) -> TangentPlaneReport:
        return closure_test(self.face, self.slots, T, P)

    def tm_s(self, n_sw: float) -> float:
        """tm_S of one liquid at n_SW (the indicator ι = tm_S, Q5.A9 (b))."""
        liquid = Slot(self.slots[0].phase, "LIQUID", 0, (n_sw, N_S))
        ((_model, tm),) = closure_test(self.face, [liquid], T, P).solids
        return tm


class DilutionPath:
    """The compiled block (module docstring)."""

    variable_ids = ("n_SW", "s")
    row_ids = ("r_path", "r_s")
    scaling = Scaling(column={"n_SW": 1.0, "s": 1.0}, row={"r_path": 1.0, "r_s": 1.0})
    row_tolerance: Final = {"r_path": 1e-12, "r_s": 1e-12}
    lower_bounds: Final = {"s": 0.0}
    coordinates = ((PHASE_SET, POINT),)

    def __init__(self) -> None:
        self.model = _SLPoint()

    def point_inputs(self, point_id: str, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        return (float(x[0]), N_S)

    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str:
        raise AssertionError(instance)

    def residual(self, x: npt.NDArray[np.float64]) -> tuple[float, ...]:
        solid = self.model.evaluate(POINT, self.point_inputs(POINT, x)).solid
        return (float(x[0]) - N_TO, float(x[1]) - solid)

    def pattern(self) -> tuple[tuple[str, str], ...]:
        return (("r_path", "n_SW"), ("r_s", "n_SW"), ("r_s", "s"))

    def jacobian(self, x: npt.NDArray[np.float64]) -> sp.csc_matrix:
        # d s*/d n_SW at the frozen set: −x_sat/(1 − x_sat) with the solid, 0 without
        held = any(s.model == SOLID for s in self.model.slots)
        x_sat = float(SL["x_sat"])
        slope = -x_sat / (1.0 - x_sat) if held else 0.0
        return sp.csc_matrix(np.array([[1.0, 0.0], [-slope, 1.0]]))


def _run() -> tuple[ContractResult, DilutionPath]:
    path = DilutionPath()
    x0 = (N_FROM, float(SL["at_from"]["n_solid"]))
    return solve(path, x0, CONTRACT_POLICY, trace=Trace()), path


def test_x08_a15_measured() -> None:
    """What the v3 contract does on the path today (finding F5-W2d-F1's numbers): the step lands
    s on +0.0 at n_SW*, where the frozen set loses the solid slot; the screen flags the trial
    (`refused`), the kernel reports LIQUID, and the salt leaves at a phase wall, not through
    `BOUND_BLOCKED`. The restart opens at the phase-rejected trial, 1e-8 relative from n_SW*."""
    result, path = _run()
    print("\n" + result.render())
    first, second = result.attempts
    assert first.core_outcome == "PHASE_UPDATE_REQUIRED"
    assert first.cause == f"phase_wall(patience, phase_set:{POINT}:LIQUID+{SOLID}->LIQUID)"
    assert second.opening_source == "phase_rejected_trial"
    assert result.outcome == "CONVERGED"
    assert abs(result.x[0] - N_TO) <= 1e-12 and result.x[1] == 0.0
    star = float(SL["n_SW_boundary"])
    restart = path.model.opened[1]
    print(
        f"flags {dict(result.flags)}; restart n_SW {restart!r}, rel {(restart - star) / star:.1e}"
    )
    assert abs(restart - star) <= 1e-8 * star
    assert path.model.tm_s(N_FROM) < 0.0 < path.model.tm_s(N_TO)


@pytest.mark.xfail(
    strict=True,
    reason="finding F5-W2d-F1: Q8.A5's BOUND_BLOCKED disappearance needs a watched variable the "
    "v3 contract does not declare (`_Run.blocked` is None), and 'the bracket' is unruled",
)
def test_x08_a15_salt_disappearance() -> None:
    result, path = _run()
    first = result.attempts[0]
    assert first.core_outcome == "BOUND_BLOCKED"
    assert first.cause == f"phase_disappeared({POINT}, {SOLID}, s)"
    assert result.outcome == "CONVERGED"
    assert path.model.tm_s(N_FROM) < 0.0 < path.model.tm_s(N_TO)
