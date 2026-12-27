"""The exact zero of a stream passed on through units without flow (TX design, section 7, R3).

A unit downstream of a feed that stopped solves outlet = inlet, and its outlet gets the rounding of
that solve, 1e-28 mol/s, while the inlet is exactly 0. Its zero-flow form reads the outlet, so it
would turn back, and the run would record changes of form that did not happen. So at the end of a
converged solve in time, each unit whose zero-flow form is present and whose inlet amounts are all
exactly 0 has +0.0 in all its outlet amounts. No size is judged: a unit whose inlet has an amount,
however small, is left as it is and wakes by its own form.

The passes go over the units in plan order until one sets nothing, as ADR 0065 D8's do: the plan
order is that of the document, which need not be that of the flow.

The first of those zeros is the feed's own. A held solve ends within a tolerance, and can leave a
flow that a specification fixes at exactly 0 at 1e-25 mol/s: `settled` gives each such column its
value before the zeros are passed on. A step needs none of that: its solve moves no column that a
row fixes and that has its value (`corrector`).

A unit with a holdup is left out: its outlets follow what it holds, not its inlets.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from itertools import chain
from typing import Any, NamedTuple

import numpy as np
import numpy.typing as npt

__all__ = ["Passage", "passages", "settled", "zeros_passed"]


class Passage(NamedTuple):
    """The columns of the amounts that enter and leave `unit`, which holds nothing itself."""

    unit: str
    inlets: npt.NDArray[np.int64]
    outlets: npt.NDArray[np.int64]


def passages(problem: Any) -> tuple[Passage, ...]:
    """The passage of every unit of the compiled `problem` that has inlets and no holdup, in plan
    order."""
    pairs = problem.compiled.spec.differential_map or ()
    holding = {re.split("[@#]", pair.column)[0] for pair in pairs if pair.kind == "holdup"}
    through = [u for u in problem.topology.units if u.inlets and u.binding.instance not in holding]
    return tuple(
        Passage(u.binding.instance, _amounts(problem, u.inlets), _amounts(problem, u.outlets))
        for u in through
    )


def _amounts(problem: Any, connections: Sequence[str]) -> npt.NDArray[np.int64]:
    """The columns of the amounts that `connections` carry."""
    found: list[int] = []
    for layout in map(problem.layouts.__getitem__, connections):
        slots = chain.from_iterable(sub.carried for sub in layout.substreams)
        found += [problem.variable_ids.index(layout.variable_id(layout.slots[i])) for i in slots]
    return np.array(found, dtype=np.int64)


def settled(problem: Any, x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """The state `x` of a held solve or a specified start with its exact zeros: +0.0 in each column
    that a specification fixes at exactly 0 now, then `zeros_passed`. `problem.specified` and
    `parameters` are `TimedProblem`'s; a problem without specifications need not have the first."""
    specified = getattr(problem, "specified", None)
    given = {} if specified is None else specified(problem.parameters)
    names = [name for name, (value, _) in given.items() if value == 0.0]
    columns = [problem.variable_ids.index(name) for name in names]
    if np.any(x[columns]):
        x = x.copy()
        x[columns] = 0.0
    return zeros_passed(problem, x)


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
