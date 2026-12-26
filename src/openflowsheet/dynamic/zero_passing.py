"""The exact zero of a stream passed on through units without flow (TX design, section 7, R3).

A unit downstream of a feed that stopped solves outlet = inlet, and its outlet gets the rounding of
that solve, 1e-28 mol/s, while the inlet is exactly 0. Its zero-flow form reads the outlet, so it
would turn back, and the run would record changes of form that did not happen. So at the end of a
converged solve in time, each unit whose zero-flow form is present and whose inlet amounts are all
exactly 0 has +0.0 in all its outlet amounts. No size is judged: a unit whose inlet has an amount,
however small, is left as it is and wakes by its own form.

The passes go over the units in plan order until one sets nothing, as ADR 0065 D8's do: the plan
order is that of the document, which need not be that of the flow.

A unit with a holdup is left out: its outlets follow what it holds, not its inlets.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Any, NamedTuple

import numpy as np
import numpy.typing as npt

__all__ = ["Passage", "passages", "zeros_passed"]


class Passage(NamedTuple):
    """The columns of the amounts that enter and leave `unit`, which holds nothing itself."""

    unit: str
    inlets: npt.NDArray[np.int64]
    outlets: npt.NDArray[np.int64]


def passages(problem: Any) -> tuple[Passage, ...]:
    """The passage of every unit of the compiled `problem` that has inlets and no holdup, in plan
    order."""
    position = {name: at for at, name in enumerate(problem.variable_ids)}
    pairs = problem.compiled.spec.differential_map or ()
    holding = {re.split("[@#]", pair.column)[0] for pair in pairs if pair.kind == "holdup"}

    def amounts(connections: Iterable[str]) -> npt.NDArray[np.int64]:
        layouts = [problem.layouts[name] for name in connections]
        slots = [(c, c.slots[i]) for c in layouts for sub in c.substreams for i in sub.carried]
        return np.array([position[c.variable_id(slot)] for c, slot in slots], dtype=np.int64)

    return tuple(
        Passage(unit.binding.instance, amounts(unit.inlets), amounts(unit.outlets))
        for unit in problem.topology.units
        if unit.inlets and unit.binding.instance not in holding
    )


def zeros_passed(problem: Any, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """`x` with the zeros of the module docstring; `x` itself where there is nothing to set.
    `problem.without_flow` (`TimedProblem`) are the passages of the units whose form is open; a
    problem without zero-flow forms need not have it."""
    passages: Sequence[Passage] = getattr(problem, "without_flow", ())
    dormant = list(passages)
    found = x
    while True:
        passed = [p for p in dormant if not np.any(found[p.inlets]) and np.any(found[p.outlets])]
        if not passed:
            return found
        found = found.copy()
        for passage in passed:
            found[passage.outlets] = 0.0
