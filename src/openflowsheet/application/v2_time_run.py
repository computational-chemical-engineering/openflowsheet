"""A bound run in time with its options, ready to step (TX-design sections 4 and 7).

    made = prepared(bind_dynamic(...), options_of(document), policy)
    result = made.run(on_row)

With the body of a checkpoint of the same run, `prepared(..., body)` goes on from there: nothing is
solved at t0, and `run` gives the rest of the run bit for bit.

The integrator is `bdf.variable`; its numbers are the policy's, its tolerances the options'.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from openflowsheet.application.v2_dynamic_run import run_problem
from openflowsheet.application.v2_time_start import opened
from openflowsheet.dynamic.control import ErrorControl
from openflowsheet.dynamic.formula import BDF_VARIABLE
from openflowsheet.dynamic.options import control_settings, corrector_settings, flowsheet_norm
from openflowsheet.dynamic.stepper import RunResult, StepSettings, resume, run

if TYPE_CHECKING:
    from openflowsheet.application.v2_dynamic import DynamicBinding
    from openflowsheet.dynamic.opening import Opening
    from openflowsheet.dynamic.options import TransientOptions
    from openflowsheet.dynamic.resume import Checkpoints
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
    #: The opening at t0, or the body of the checkpoint that the run goes on from.
    opening: Opening | Mapping[str, Any]
    #: It keeps the counts of a run, so a `TimedRun` runs once.
    control: ErrorControl
    settings: StepSettings

    @property
    def signature(self) -> list[tuple[str, str, str]]:
        """The rendered signature where the run begins."""
        opening = self.opening
        found = opening["signature"] if isinstance(opening, Mapping) else opening.record.signature
        return [(coordinate, subject, value) for coordinate, subject, value in found]

    def run(
        self,
        on_row: Callable[[RunState], None] | None = None,
        checkpoints: Checkpoints | None = None,
    ) -> RunResult:
        """Raises `CheckpointError` where a checkpoint's points do not open at their values."""
        begin = resume if isinstance(self.opening, Mapping) else run
        opening: Any = self.opening
        return begin(self.given, opening, self.settings, on_row, checkpoints, self.control)


def prepared(
    binding: DynamicBinding,
    options: TransientOptions,
    policy: TransientPolicy,
    body: Mapping[str, Any] | None = None,
) -> TimedRun:
    """The run of `binding`, opened at t0, or at the checkpoint that has `body`. `policy` is
    the one it was bound with. Raises `OptionsRefusedError` for a tolerance of nothing in the
    problem, before anything is solved, and `StartRefusedError` or `LedgerRefusedError`."""
    norm = flowsheet_norm(options, binding.problem, binding.revision.document)
    given = run_problem(binding)
    opening = opened(binding, given) if body is None else body
    control = ErrorControl(control_settings(options, norm, policy))
    corrector = corrector_settings(norm, policy)
    start = policy.integrator.start
    settings = StepSettings(_UNUSED, corrector=corrector, integrator=BDF_VARIABLE, start=start)
    return TimedRun(binding, given, opening, control, settings)
