"""The registered policies of a run in time: `F7-dynamic-v1` (ADR 0066 D5, Amendment 1; design note
F7-refresh 3.2 and 3.5) and, built on it, `TX-dynamic-v1`.

`F7-dynamic-v1` is a document of its own, beside `F6-compiled-v1`, whose hash is in every steady
run. Its `solve` member is the solve policy of the corrector, of the re-initialisation and of a
steady start: `F6_COMPILED_V1` with every entry unchanged, and entries for the kinds only a dynamic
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

`TX-dynamic-v1` is `F7-dynamic-v1` plus the members `integrator`, `event_noise` and `certificate`:
the numbers of `bdf.variable` that are no options of a run (`docs/design/TX-design.md` section 4).
They stand here only; `dynamic.options` hands them to the loop.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.registry.tokens import Coded

__all__ = [
    "F7_DYNAMIC_V1",
    "TX_DYNAMIC_V1",
    "CertificateNumbers",
    "CorrectorNumbers",
    "DynamicPolicy",
    "EventFloorError",
    "EventNoise",
    "IntegratorNumbers",
    "Locator",
    "StartSettings",
    "StepNumbers",
    "TransientPolicy",
]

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


@dataclass(frozen=True, slots=True)
class CorrectorNumbers:
    """The corrector of `bdf.variable` (`docs/design/TX-design.md` 2.3 and section 3)."""

    #: Of the norm of what is left after an update, and of the first update, which has no rate.
    limit: float = 0.1
    first: float = 1e-5
    #: An update larger than this part of the one before does not converge.
    diverging: float = 0.9
    #: Per Jacobian, of which an attempt has `jacobians`.
    iterations: int = 4
    jacobians: int = 2
    #: A balance row's defect over what is held and what passes.
    row_test: float = 1e-11


@dataclass(frozen=True, slots=True)
class StepNumbers:
    """The choice of steps of `bdf.variable` (2.4, 2.5). The factors of its error estimates and of
    the change of a length are the method's: its id and version stand for them."""

    #: The first step: this part of the way to the next stop, or an error of this size.
    first_part: float = 1e-3
    first_error: float = 0.5
    #: A length below this part of s, or below the smallest one, s, is not attempted.
    smallest_part: float = 2.0**-48
    smallest: float = 1e-300
    #: Refusals shorten a step down to this part of its first attempt, by this factor each.
    refused_part: float = 2.0**-30
    shortening: float = 0.25
    #: Test failures of one step from which on the order is 1.
    failures: int = 3
    #: A balance row that did not close this often, and in more than this part of the accepted
    #: steps, ends the run: noise in the row does not go away with shorter steps.
    open_refusals: int = 10
    open_part: float = 1.0 / 20.0
    #: From this order on a doubling waits for order + 1 steps after the last one (section 3,
    #: "Rounding").
    waiting_order: int = 3


@dataclass(frozen=True, slots=True)
class StartSettings:
    """The start step (2.5): its length delta begins at `part` of the first step and grows by
    `factor` when it is refused; the first step is at least `least` delta. A state that jumps by
    more than `jump + jump_root sqrt(n)` weights, n the columns of the block, is not explained by
    delta."""

    part: float = 1e-3
    factor: float = 2.0
    least: float = 2.0
    jump: float = 10.0
    jump_root: float = 2.0

    def jump_limit(self, columns: int) -> float:
        return float(self.jump + self.jump_root * math.sqrt(columns))


@dataclass(frozen=True, slots=True)
class IntegratorNumbers:
    id: str = "bdf.variable"
    version: str = "1"
    corrector: CorrectorNumbers = CorrectorNumbers()
    steps: StepNumbers = StepNumbers()
    start: StartSettings = StartSettings()


@dataclass(frozen=True, slots=True)
class EventNoise:
    """The number behind the band of an event that reads algebraic columns: the noise of its
    function over its scale, max(`least`, `per_rtol_squared` rtol^2), measured on the registered
    drums (2.6, "Band"). A state is known to the corrector's limit of its weights only, but the
    noise is far below that."""

    least: float = 1e-11
    per_rtol_squared: float = 6e-3

    def at(self, rtol: float) -> float:
        return max(self.least, self.per_rtol_squared * rtol**2)


@dataclass(frozen=True, slots=True)
class CertificateNumbers:
    """`balance_row`: the defect of a balance row that is computed again at an accepted step, over
    what is held and what passes (section 7, item 4)."""

    balance_row: float = 1e-9


@dataclass(frozen=True)
class TransientPolicy(DynamicPolicy):
    integrator: IntegratorNumbers
    event_noise: EventNoise
    certificate: CertificateNumbers

    def as_document(self) -> dict[str, Any]:
        members = ("integrator", "event_noise", "certificate")
        numbers = {name: asdict(getattr(self, name)) for name in members}
        return {**super().as_document(), **numbers}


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


def _transient(base: DynamicPolicy) -> TransientPolicy:
    return TransientPolicy(
        solve=replace(base.solve, policy_id="TX-dynamic-v1"),
        theta=base.theta,
        event_floors=base.event_floors,
        stability_floor=base.stability_floor,
        locator=base.locator,
        integrator=IntegratorNumbers(),
        event_noise=EventNoise(),
        certificate=CertificateNumbers(),
    )


TX_DYNAMIC_V1: Final[TransientPolicy] = _transient(F7_DYNAMIC_V1)
