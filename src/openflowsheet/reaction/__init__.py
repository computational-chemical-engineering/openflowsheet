"""Chemical equilibrium of a reacting point (package X13): the kernel at (T, P).

`structure` holds the exact reaction structure (S+, conserved rows), `conserved` the balances and
the inner solve, `state` the property calls, `steps` the two step directions, `descent` the
iteration at a fixed number of slots, `slots` the stability test and the opening and closing of
slots, `equilibrium` the algorithm over them and the public entry.
"""

from __future__ import annotations

from openflowsheet.reaction.controls import ReactionEquilibriumNotConvergedError
from openflowsheet.reaction.equilibrium import (
    EquilibriumState,
    PhaseAmounts,
    equilibrium,
    standard_potentials,
)
from openflowsheet.reaction.structure import ReactingSystem, conservative

__all__ = [
    "EquilibriumState",
    "PhaseAmounts",
    "ReactingSystem",
    "ReactionEquilibriumNotConvergedError",
    "conservative",
    "equilibrium",
    "standard_potentials",
]
