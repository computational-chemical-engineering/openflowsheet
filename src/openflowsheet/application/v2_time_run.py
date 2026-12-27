"""A bound run in time with its options, ready to step (TX-design sections 4 and 7).

    made = prepared(bind_dynamic(...), options_of(document))
    result = made.run(on_row)

The integrator is `bdf.variable`; its numbers are the policy's, its tolerances the options'.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.application.v2_time_start import opened
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.options import control_settings, corrector_settings, flowsheet_norm
from openflowsheet.dynamic.stepper import RunResult, StepSettings, run

if TYPE_CHECKING:
    from openflowsheet.application.v2_dynamic import DynamicBinding
    from openflowsheet.dynamic.opening import Opening
    from openflowsheet.dynamic.options import TransientOptions
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunProblem
    from openflowsheet.orchestrator.dynamic_policy import TransientPolicy

__all__ = ["TimedRun", "prepared"]

#: The length of a run without a control of its own; `bdf.variable` has one and never reads it.
_UNUSED: float = 1.0


@dataclass(frozen=True)
class TimedRun:
    binding: DynamicBinding
    given: RunProblem
    opening: Opening
    #: It keeps the counts of a run, so a `TimedRun` runs once.
    control: ErrorControl
    settings: StepSettings

    def run(self, on_row: Callable[[RunState], None] | None = None) -> RunResult:
        return run(self.given, self.opening, self.settings, on_row=on_row, control=self.control)


def prepared(
    binding: DynamicBinding, options: TransientOptions, policy: TransientPolicy
) -> TimedRun:
    """The run of `binding`, opened at t0. `policy` is the one it was bound with. Raises
    `OptionsRefusedError` for a tolerance of nothing in the problem, before anything is solved, and
    `StartRefusedError` or `LedgerRefusedError`."""
    norm = flowsheet_norm(options, binding.problem, binding.revision.document)
    given = run_problem(binding)
    opening = opened(binding, given)
    control = ErrorControl(control_settings(options, norm, policy))
    corrector = corrector_settings(norm, policy)
    start = policy.integrator.start
    settings = StepSettings(_UNUSED, corrector=corrector, integrator=BDF_VARIABLE, start=start)
    return TimedRun(binding, given, opening, control, settings)
