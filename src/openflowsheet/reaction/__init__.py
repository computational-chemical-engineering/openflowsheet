"""Chemical equilibrium of a reacting point (ADR 0082; introduced by package X13): the kernel at (T, P) and at (h, P).

`structure` holds the exact reaction structure (S+, conserved rows), `conserved` the balances and
the inner solve, `state` the property calls, `steps` the two step directions, `descent` the
iteration at a fixed number of slots, `slots` the stability test and the opening and closing of
slots, `equilibrium` the algorithm over them and the entry at (T, P), `response` the derivatives,
`enthalpy` the entry at (h, P).
"""

from __future__ import annotations

from openflowsheet.reaction.controls import ReactionEquilibriumNotConvergedError
from openflowsheet.reaction.enthalpy import EnthalpyState, equilibrium_at_enthalpy
from openflowsheet.reaction.equilibrium import (
    EquilibriumState,
    PhaseAmounts,
    equilibrium,
    standard_potentials,
)
from openflowsheet.reaction.response import (
    EquilibriumDerivatives,
    EquilibriumDerivativeSingularError,
    FormationDatum,
    derivatives,
)
from openflowsheet.reaction.structure import ReactingSystem, conservative

__all__ = [
    "EnthalpyState",
    "EquilibriumDerivativeSingularError",
    "EquilibriumDerivatives",
    "EquilibriumState",
    "FormationDatum",
    "PhaseAmounts",
    "ReactingSystem",
    "ReactionEquilibriumNotConvergedError",
    "conservative",
    "derivatives",
    "equilibrium",
    "equilibrium_at_enthalpy",
    "standard_potentials",
]
