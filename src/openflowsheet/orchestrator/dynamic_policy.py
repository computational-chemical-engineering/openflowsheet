"""The registered policy of a run in time, `F7-dynamic-v1` (ADR 0066 D5, Amendment 1; design note
F7-refresh 3.2 and 3.5).

It is a document of its own, beside `F6-compiled-v1`, whose hash is in every steady run. Its
`solve` member is the solve policy of the corrector, of the re-initialisation and of a steady
start: `F6_COMPILED_V1` with every entry unchanged, and entries for the kinds only a dynamic
problem has:

- `amount` and `energy`: the nominals of `molar_flow` and `heat_rate` times theta;
- `volume`: 1 m3; `time`: theta;
- `number_flow`, the rate of an attribute that counts particles: 1e9 1/s (DECISION F7-WO5-2);
- `integral(<kind>)`, a rate state or an attribute's holdup: the nominal of `<kind>` times theta.

The row tolerance of each of them is 1e-10 of its nominal, absolute.

`event_floors` has the floor of ADR 0007 D2.2 of every quantity kind an event function may have: the
threshold its own quantity registers, which is the kind's absolute row tolerance (`power`, which
registers none, has `heat_rate`'s). A kind without one is refused `event_floor_unregistered`.
`stability_floor` is that of a trial phase's stability function iota. `locator` has the numbers of
the note's section 3.2.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.registry.tokens import Coded

__all__ = ["F7_DYNAMIC_V1", "DynamicPolicy", "EventFloorError", "Locator"]

DYNAMIC_POLICY_FORMAT: Final = "openflowsheet-dynamic-policy-v1"
#: s: the one time that turns a flow's nominal into that of its holdup (note 3.5).
_THETA: Final = 100.0
#: The row tolerance of a kind only a dynamic problem has, over its nominal.
_RELATIVE: Final = 1e-10
_NUMBER_FLOW: Final = 1.0e9


class EventFloorError(ValueError):
    """`event_floor_unregistered(<quantity kind>)`."""

    def __init__(self, kind: str) -> None:
        super().__init__(f"event_floor_unregistered({kind})")
        self.coded = Coded("event_floor_unregistered", {"quantity_kind": kind})


@dataclass(frozen=True, slots=True)
class Locator:
    """The numbers of event location (note 3.2), of the state after an event and of its guard."""

    #: c_loc of a function that reads only t and differential columns, and of every other one:
    #: tau_loc = c_loc (|t| + |h|).
    c_loc_differential: float = 1e-14
    c_loc_algebraic: float = 1e-10
    #: Events within this many tau_loc of the earliest are one group (Q1.R10).
    group_factor: float = 10.0
    #: A two-sided trial keeps this part of tau_loc from either end of its bracket, and after so
    #: many trials bisection takes over.
    end_margin: float = 0.25
    trials_before_bisection: int = 12
    max_solves: int = 60
    #: One-sided: how far short of the extrapolated instant a trial is put, and the part of the
    #: point's (or the volume's) total at which the slot counts as gone.
    one_sided_margin: float = 0.01
    leaving_fraction: float = 1e-10
    #: The part of the total an appearing phase opens with.
    seed_fraction: float = 1e-9
    #: `event_chattering`: so many firings in a row, each within so many accepted steps and within
    #: so many smallest steps or `slide_factor` tau_ev of the last.
    slide_firings: int = 5
    slide_steps: int = 3
    slide_factor: float = 10.0


@dataclass(frozen=True)
class DynamicPolicy:
    solve: SolvePolicy
    theta: float
    event_floors: Mapping[str, float]
    stability_floor: float
    locator: Locator

    @property
    def policy_id(self) -> str:
        return self.solve.policy_id

    def event_floor(self, kind: str) -> float:
        """The floor of an event function of `kind`; raises `EventFloorError`."""
        if kind not in self.event_floors:
            raise EventFloorError(kind)
        return self.event_floors[kind]

    def as_document(self) -> dict[str, Any]:
        return {
            "policy_format": DYNAMIC_POLICY_FORMAT,
            "policy_id": self.policy_id,
            "solve_policy": self.solve.as_document(),
            "theta": self.theta,
            "event_floors": dict(self.event_floors),
            "stability_floor": self.stability_floor,
            "locator": asdict(self.locator),
        }


def _dynamic_nominals(steady: Mapping[str, float]) -> dict[str, float]:
    rates = {**steady, "number_flow": _NUMBER_FLOW}
    return {
        "amount": steady["molar_flow"] * _THETA,
        "energy": steady["heat_rate"] * _THETA,
        "volume": 1.0,
        "time": _THETA,
        "number_flow": _NUMBER_FLOW,
        **{f"integral({kind})": nominal * _THETA for kind, nominal in rates.items()},
    }


def _registered(steady: SolvePolicy) -> DynamicPolicy:
    nominals = _dynamic_nominals(steady.scales)
    tolerances = {
        **steady.residual_tolerances,
        **{
            kind: {"absolute": _RELATIVE * nominal, "relative": 0.0, "scale": nominal}
            for kind, nominal in nominals.items()
        },
    }
    floors = {kind: float(entry["absolute"]) for kind, entry in tolerances.items()}
    return DynamicPolicy(
        solve=replace(
            steady,
            policy_id="F7-dynamic-v1",
            scales={**steady.scales, **nominals},
            residual_tolerances=tolerances,
        ),
        theta=_THETA,
        event_floors=MappingProxyType({**floors, "power": floors["heat_rate"]}),
        stability_floor=1e-9,
        locator=Locator(),
    )


F7_DYNAMIC_V1: Final[DynamicPolicy] = _registered(F6_COMPILED_V1)
