"""A flow that an input takes to or from 0 at a breakpoint (DECISION LINE08-F7-ZERO).

A line to 0 ends at 1e-10 of its other end (R-1260), and the held solve after the breakpoint gives
the flow its value on the new segment, exactly 0. For a small feed 1e-10 of it is within the
tolerance of its specification: the solve would leave it, and with it the zero-flow form that its
state opened. The same holds for a line from 0. Such a flow is set before the solve.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

import numpy as np
import numpy.typing as npt

from openflowsheet.dynamic.inputs import input_values
from openflowsheet.dynamic.operators import held_start
from openflowsheet.dynamic.run_state import RunState
from openflowsheet.phase.contract import ZERO_FLOW_FORM

__all__ = ["with_the_inputs"]


def with_the_inputs(
    state: RunState, opening: MutableMapping[tuple[str, str], Any]
) -> npt.NDArray[np.float64]:
    """The present state with the flows that the inputs take to or from 0 at their values on the
    new segment, and in `opening` the zero-flow forms of that state. Where the solve sees every
    such change, or no form changes, state and `opening` are left as they are."""
    keys = [key for key in opening if key[0] == ZERO_FLOW_FORM]
    if not keys:
        return state.x
    problem = state.problem
    crossing, hidden = {}, False
    given = input_values(state.spec.time_inputs, state.segments, state.t)
    for column, (value, tolerance) in problem.specified(given).items():
        now = float(state.x[problem.variable_ids.index(column)])
        if (now == 0.0) != (value == 0.0):
            crossing[column] = value
            hidden = hidden or abs(now - value) <= tolerance
    if not hidden:
        return state.x
    x = held_start(problem, state.x, crossing)
    forms = {key: problem.zero_flow_form(key[1], x) for key in keys}
    if all(opening[key] == form for key, form in forms.items()):
        return state.x
    opening.update(forms)
    return x
