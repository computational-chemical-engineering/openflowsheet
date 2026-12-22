"""`transport.coolprop-v1` (S-CP; X17 registration §1 decision 1, §7): dynamic viscosity μ and
thermal conductivity λ of a one-component VAPOR, LIQUID or FLUID phase from CoolProp 8.0.0's
pure-fluid transport correlations (water: IAPWS R12-08 and R15-11).

**Evaluation.** Each state is evaluated on its own `AbstractState("HEOS", <fluid>)` at (T, P) with
the phase imposed (VAPOR -> `iphase_gas`, LIQUID -> `iphase_liquid`, FLUID -> none), never at the
thermo method's density: the branch is the phase's (CP3 and CP4 differ x32.09 in μ). A fresh
state per evaluation keeps each value independent of what was evaluated before it (DECISION
X17-WO3-2). S-CP serves what CoolProp returns, inside or outside its correlations' published
ranges (registration §12).

**Components.** A component's fluid is the CoolProp fluid whose CAS number equals its record's
`identifiers.cas`; the fluid serves an item only where its JSON has a transport model of it
(`TRANSPORT` `viscosity`, `conductivity`). A phase is one-component at a state when exactly one
component has a nonzero fraction there (DECISION X17-WO3-3).

**Refusals** (§7), per item and state, the first that applies: the phase (SOLID,
`transport_phase_unsupported`); more than one component present (`transport_mixture_unsupported`);
no fluid, or no model of the item (`transport_component_unsupported`); CoolProp finds no state of
the imposed phase at (T, P) or returns a non-finite value (`transport_out_of_domain(…, state, …)`,
DECISION X17-WO3-4). A refused state's value is NaN, never a number.
"""

from __future__ import annotations

import importlib
import json
import math
from collections.abc import Mapping, Sequence
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.transport.results import Refusal, Served

__all__ = [
    "COOLPROP_GITREVISION",
    "COOLPROP_VERSION",
    "ITEMS",
    "PHASES",
    "REFUSAL_CODES",
    "REQUIRES",
    "SOURCE_ID",
    "CoolPropTransport",
]

type Array = NDArray[np.float64]

SOURCE_ID: Final = "transport.coolprop-v1"
#: The `vocab-v2` items served, in this order.
ITEMS: Final = ("mu", "lambda")
#: The phase families served; SOLID is refused.
PHASES: Final = ("VAPOR", "LIQUID", "FLUID")
_FAMILIES: Final = frozenset({"VAPOR", "LIQUID", "FLUID", "SOLID"})
#: No record parameter is read: the fluid is named by the record's CAS number.
REQUIRES: Final[Mapping[str, tuple[str, ...]]] = {"mu": (), "lambda": ()}
#: The pinned CoolProp (`pyproject.toml` extra `coolprop`; as `thermo/coolprop_heos.py`'s pin).
COOLPROP_VERSION: Final = "8.0.0"
COOLPROP_GITREVISION: Final = "ae81610e7d23efc57f9d051c8e70a4d66e87537f"
#: Each item's model key in the fluid JSON's `TRANSPORT` and its `AbstractState` getter.
_MODEL: Final[Mapping[str, str]] = {"mu": "viscosity", "lambda": "conductivity"}
#: The `AbstractState` phase imposed for each family (FLUID: none).
_IMPOSED: Final[Mapping[str, str | None]] = {
    "VAPOR": "iphase_gas",
    "LIQUID": "iphase_liquid",
    "FLUID": None,
}

#: The catalogued codes this source refuses with (registration §7).
REFUSAL_CODES: Final = (
    "transport_phase_unsupported",
    "transport_mixture_unsupported",
    "transport_component_unsupported",
    "transport_out_of_domain",
)


class CoolPropTransport:
    """S-CP over one component list ((id, v2 component record) in phase order; module
    docstring). Raises `ImportError` without CoolProp and `RuntimeError` for another build than
    the pinned one."""

    def __init__(self, components: Sequence[tuple[str, Mapping[str, Any]]]) -> None:
        self._library = _library()
        names = self._library.get_global_param_string("FluidsList").split(",")
        by_cas = {self._library.get_fluid_param_string(name, "CAS"): name for name in names}
        self.components: tuple[str, ...] = tuple(ident for ident, _ in components)
        self.fluids: tuple[str | None, ...] = tuple(
            by_cas.get(record.get("identifiers", {}).get("cas", "")) for _, record in components
        )
        self._served = tuple(
            frozenset() if fluid is None else self._models(fluid) for fluid in self.fluids
        )

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, fractions: Array
    ) -> dict[str, Served]:
        """`ITEMS` of a `phase` phase at N states (T (N,), P (N,), y (N, C)), each `Served`."""
        t, p, y = self._states(phase, temperature, pressure, fractions)
        count = t.shape[0]
        values = {item: np.full(count, np.nan) for item in ITEMS}
        refusals: dict[str, list[Refusal | None]] = {item: [None] * count for item in ITEMS}
        for n in range(count):
            for item, found in self._state(phase, float(t[n]), float(p[n]), y[n]).items():
                if isinstance(found, Refusal):
                    refusals[item][n] = found
                else:
                    values[item][n] = found
        return {item: Served(values[item], tuple(refusals[item])) for item in ITEMS}

    def _state(
        self, phase: str, temperature: float, pressure: float, fractions: Array
    ) -> dict[str, float | Refusal]:
        """Each item at one state: its value or its refusal (module docstring's order)."""
        if phase not in PHASES:
            return dict.fromkeys(ITEMS, _refusal("transport_phase_unsupported", family=phase))
        present = np.flatnonzero(fractions != 0.0)
        if present.size == 0:
            raise ValueError(f"{SOURCE_ID}: a state with no component present")
        if present.size > 1:
            return dict.fromkeys(ITEMS, _refusal("transport_mixture_unsupported", family=phase))
        k = int(present[0])
        fluid = self.fluids[k]
        found: dict[str, float | Refusal] = {
            item: _refusal("transport_component_unsupported", component=self.components[k])
            for item in ITEMS
            if item not in self._served[k]
        }
        served = [item for item in ITEMS if item not in found]
        if fluid is not None and served:
            found |= self._coolprop(fluid, phase, temperature, pressure, served)
        return {item: found[item] for item in ITEMS}

    def _coolprop(
        self, fluid: str, phase: str, temperature: float, pressure: float, items: list[str]
    ) -> dict[str, float | Refusal]:
        """`items` of `fluid` at (T, P) on a fresh `AbstractState` with the phase imposed."""
        library = self._library
        state = library.AbstractState("HEOS", fluid)
        imposed = _IMPOSED[phase]
        if imposed is not None:
            state.specify_phase(getattr(library, imposed))
        outside = Refusal(
            "transport_out_of_domain",
            {
                "source": SOURCE_ID,
                "variable": "state",
                "value": f"({temperature!r} K, {pressure!r} Pa)",
                "bound": f"the {phase} branch of CoolProp {fluid}",
            },
        )
        try:
            state.update(library.PT_INPUTS, pressure, temperature)
        except ValueError:
            return dict.fromkeys(items, outside)
        found: dict[str, float | Refusal] = {}
        for item in items:
            try:
                value = float(getattr(state, _MODEL[item])())
            except ValueError:
                value = math.nan
            found[item] = value if math.isfinite(value) else outside
        return found

    def _models(self, fluid: str) -> frozenset[str]:
        """The items `fluid` has a transport model of (its JSON's `TRANSPORT` keys)."""
        document = json.loads(self._library.get_fluid_param_string(fluid, "JSON"))
        transport = document[0].get("TRANSPORT", {})
        return frozenset(item for item in ITEMS if _MODEL[item] in transport)

    def _states(
        self, phase: str, temperature: Array, pressure: Array, fractions: Array
    ) -> tuple[Array, Array, Array]:
        """The states as float64 arrays; `ValueError` for an unknown family or off shapes."""
        t = np.asarray(temperature, dtype=np.float64)
        p = np.asarray(pressure, dtype=np.float64)
        y = np.asarray(fractions, dtype=np.float64)
        if phase not in _FAMILIES:
            raise ValueError(f"{SOURCE_ID}: no phase family {phase!r}")
        if y.shape != (t.shape[0], len(self.components)) or p.shape != t.shape:
            raise ValueError(f"{SOURCE_ID}: states of shapes {t.shape}, {p.shape}, {y.shape}")
        return t, p, y


def _library() -> Any:
    """`CoolProp.CoolProp` at the pinned build."""
    coolprop = importlib.import_module("CoolProp")
    library = importlib.import_module("CoolProp.CoolProp")
    installed = (coolprop.__version__, library.get_global_param_string("gitrevision"))
    if installed != (COOLPROP_VERSION, COOLPROP_GITREVISION):
        raise RuntimeError(f"{SOURCE_ID}: CoolProp {installed} is not the pinned build")
    return library


def _refusal(code: str, **params: str) -> Refusal:
    return Refusal(code, {"source": SOURCE_ID, **params})
