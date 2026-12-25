"""The equilibrium at a fixed number of slots, from a state nearby: how a point that was opened is
evaluated at other inputs (ADR 0082 D2; package X13).

    found = at_slots(amounts, near, 700.0, None, 1e5, datum, face, domain=(lo, hi))

Section 2.4's descent at (T, P) and the system (2.5) at (h, P), both from the slots of `near`, with
no search for others: the set of phases is the caller's. `None` says that the set does not hold
there (a slot leaves, or no state was found at it); the unrestricted solve is then the answer. The
slot limit of section 2.6 is checked first: at most E slots at (T, P), E + 1 at (h, P).
"""

from __future__ import annotations

import numpy as np

from openflowsheet.methods.phase_model import PhaseModelEvaluator
from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import (
    CONTROLS,
    Controls,
    ReactionEquilibriumNotConvergedError,
)
from openflowsheet.reaction.descent import Course, Descent
from openflowsheet.reaction.enthalpy import from_slots
from openflowsheet.reaction.equilibrium import EquilibriumState, result
from openflowsheet.reaction.response import FormationDatum, point_at

__all__ = ["SlotLimitError", "at_slots"]


class SlotLimitError(ValueError):
    """More slots than section 2.6 allows: a fixed set that no state of the point can have."""

    def __init__(self, slots: int, limit: int) -> None:
        super().__init__(f"reaction_slot_limit({slots} > {limit})")
        self.slots, self.limit = slots, limit


def at_slots(
    amounts: ConservedAmounts,
    near: EquilibriumState,
    temperature: float | None,
    enthalpy_flow: float | None,
    pressure: float,
    datum: FormationDatum,
    evaluator: PhaseModelEvaluator | None,
    *,
    domain: tuple[float, float],
    controls: Controls = CONTROLS,
) -> EquilibriumState | None:
    """The state at `temperature`, or at `enthalpy_flow` where that is None, with the slots of
    `near`, a state over the same S+."""
    slots, limit = len(near.phases), amounts.rank + (temperature is None)
    if slots > limit:
        raise SlotLimitError(slots, limit)
    if temperature is None:
        if enthalpy_flow is None:
            raise ValueError("a point holds its temperature or its enthalpy flow")
        return from_slots(
            amounts, near, enthalpy_flow, pressure, datum, evaluator, domain, controls
        )
    point = point_at(amounts, datum, evaluator, temperature, pressure, controls)
    course = Course(controls.refused_reach)
    descent = Descent(point, amounts, controls, course, controls.newton_stop, controls.patience)
    try:
        landing = descent.run(np.array([phase.ln_amounts for phase in near.phases]))
    except ReactionEquilibriumNotConvergedError:
        return None
    if landing.ask != "none" or not landing.stable or landing.state.slots != slots:
        return None
    return result(point, amounts, landing, course.log)
