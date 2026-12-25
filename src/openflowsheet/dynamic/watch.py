"""The watch functions of a step in time and their bands (ADR 0066; `docs/design/F7-refresh.md`
section 3.2, the table "Coordinate / Function g"; `docs/derivations/F7-rulings.md` R2).

A step is solved at one held signature. At its end, and at each trial that locates an event, every
watch function is read at a state that satisfies all rows. Each is oriented: G >= 0 is admissible
for a state condition, before the event for a declared crossing.

| Coordinate | Function | Location | Band |
| --- | --- | --- | --- |
| `phase_set`, a slot appears | its tracked iota | two-sided | yes |
| `phase_set`, the same without a value of iota | the stability test's answer | bisection | no |
| `phase_set`, a slot leaves | its total amount | one-sided | no |
| `phase_routing` | the recomputed assignment is the held one | bisection | no |
| `controller_regime` | the unclamped output against a limit | two-sided | yes |
| `empty` | sum of M_c N_c | one-sided | no |
| `event` | the program's value, in its direction | two-sided | yes |

**Where iota has no value.** An untracked slot (`indicator_untracked`), and a one-component point on
a phase-model face, which keeps no tracked trial phase (FINDING F7-WO4-1), are watched by the
stability test's answer. A method without a face that refuses the metastable candidate has no
function at all: past the boundary the point itself refuses, and the location bisects on that.

This module reads states. It locates nothing, remembers nothing (R2's `below` of a crossing is the
step loop's) and imports nothing of the compiler.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal

from openflowsheet.units_v2 import controller

if TYPE_CHECKING:
    from openflowsheet.material.model import MaterialModel
    from openflowsheet.units_v2.routing import Assignment

__all__ = [
    "Direction",
    "Watch",
    "band",
    "empty_watch",
    "event_watches",
    "phase_watches",
    "regime_watches",
    "routing_watch",
]

type Location = Literal["two_sided", "one_sided", "bisection"]
type Direction = Literal["rising", "falling", "both"]

#: R2: a band is ten registered floors.
_BAND: Final = 10.0


@dataclass(frozen=True, slots=True)
class Watch:
    """One watch function at one state. `name` tells a coordinate's functions apart (`+<phase>`,
    `-<phase>`, a limit, a direction). `value` is G, `None` for a yes/no function, whose answer is
    `holds`. `band` is R2's delta of a two-sided function, `total` what a one-sided one is small
    against."""

    coordinate: str
    subject: str
    name: str
    location: Location
    value: float | None = None
    holds: bool = True
    band: float | None = None
    total: float | None = None
    #: A declared crossing (R2), not a state condition.
    crossing: bool = False
    #: A leaving slot's part of its point's volume, where the point has volumes.
    volume_fraction: float | None = None

    @property
    def fraction(self) -> float:
        """What the one-sided location brings to nothing: the value over `total`, or the volume
        fraction when that is larger. A slot of little matter can hold much of a volume, and a
        volume row then sees it go (FINDING F7-WO4-3)."""
        if self.value is None or not self.total:
            raise ValueError(f"{self.coordinate} {self.subject}: no total")
        return max(self.value / self.total, self.volume_fraction or 0.0)

    @property
    def state(self) -> str:
        """R2's `armed`, `in_band` or `below` of a two-sided function; of one without a band,
        `armed` or `below` as it holds or not."""
        if self.band is None or self.value is None:
            return "armed" if self.holds else "below"
        if self.value > self.band:
            return "armed"
        return "below" if self.value < -self.band else "in_band"


def band(floor: float, scale: float = 0.0, tolerances: Sequence[float] = ()) -> float:
    """R2's delta = 10 phi: phi the kind's registered `floor`, and for a function that reads
    algebraic columns at least its `scale` times the larger of the `tolerances` that fixed them (the
    re-initialisation's and the step corrector's)."""
    return _BAND * max(floor, scale * max(tolerances, default=0.0))


def phase_watches(
    model: MaterialModel, point: str, inputs: Sequence[float], delta: float
) -> tuple[Watch, ...]:
    """The `phase_set` functions of an opened point at `inputs`: each slot that may appear, `delta`
    iota's band, then, of two slots or more, each that may leave. None for a point without
    amounts. The point's trial phases are continued to this state (`MaterialModel.indicators`)."""
    count = len(inputs) - 2
    signature = model.signature(point) or ()
    if sum(inputs[:count]) == 0.0:
        return ()
    found = model.indicators(point, inputs)
    watches = [
        Watch("phase_set", point, f"+{phase.render()}", "two_sided", value, value >= 0.0, delta)
        for phase, value in found.iota
        if found.tracked or model.phase_face(point) is None
    ]
    stable = found.closure is None or found.closure.witness is None
    watches += [
        Watch("phase_set", point, f"+{slot.phase.render()}", "bisection", holds=stable)
        for slot in found.untracked
    ]
    full = len(signature) > sum(1 for n in inputs[:count] if n)
    if model.phase_face(point) is not None and not found.tracked and not full:
        # the face's test ran in full, and a witness has an iota <= 0; or one component is present
        # and the method answers in closed form, where the iota of a stable set is positive
        stable = all(value > 0.0 for _, value in found.iota)
        watches.append(Watch("phase_set", point, "+", "bisection", holds=stable))
    if len(signature) > 1:
        watches += _leaving(model, point, inputs, signature)
    return tuple(watches)


def _leaving(
    model: MaterialModel, point: str, inputs: Sequence[float], signature: Sequence[str]
) -> list[Watch]:
    """Each of the slots `signature` that may leave: its amount, small against the point's."""
    at = model.evaluate(point, inputs)
    total = sum(inputs[: len(inputs) - 2])
    volumes = [n * v for n, v in zip(at.amounts, at.phase_volumes, strict=False)]
    parts: list[float | None] = [v / sum(volumes) for v in volumes]
    parts = parts or [None] * len(at.amounts)
    return [
        Watch(
            "phase_set",
            point,
            f"-{name}",
            "one_sided",
            float(n),
            n > 0.0,
            total=total,
            volume_fraction=part,
        )
        for name, n, part in zip(signature, at.amounts, parts, strict=True)
    ]


def routing_watch(instance: str, recomputed: Assignment, held: Assignment) -> Watch:
    """`phase_routing`: whether the routing at the state is the held one."""
    return Watch("phase_routing", instance, "=", "bisection", holds=recomputed == held)


def regime_watches(
    instance: str, regime: str, reading: controller.Reading, delta: float
) -> tuple[Watch, ...]:
    """`controller_regime`: the limits the held `regime` keeps the unclamped output u to (R1): both
    from inside while tracking, its own from outside while saturated. `delta` is out's band."""
    u, low, high = reading.unclamped, reading.out_min, reading.out_max
    if u is None:
        raise ValueError(
            f"{instance}: a reading without the unclamped output has no watch function"
        )
    if regime == controller.TRACKING:
        values = {"out_min": u - low, "out_max": high - u}
    elif regime == controller.SATURATED_HIGH:
        values = {"out_max": u - high}
    elif regime == controller.SATURATED_LOW:
        values = {"out_min": low - u}
    else:
        raise ValueError(f"{controller.COORDINATE}: {regime!r} is not one of {controller.REGIMES}")
    return tuple(
        Watch(controller.COORDINATE, instance, name, "two_sided", g, g >= 0.0, delta)
        for name, g in values.items()
    )


def empty_watch(volume: str, amounts: Sequence[float], masses: Sequence[float]) -> Watch:
    """`empty` (D5): the held mass of `volume`, small against itself at the step's opening, which
    the step loop knows (`total` is not set)."""
    held = sum(m * n for m, n in zip(masses, amounts, strict=True))
    return Watch("empty", volume, "mass", "one_sided", held, held > 0.0)


def event_watches(
    event: str, value: float, direction: Direction, delta: float
) -> tuple[Watch, ...]:
    """A declared event's crossings (R2): G = -g rising, g falling, both for `both`."""
    oriented = {"rising": -value, "falling": value}
    names = tuple(oriented) if direction == "both" else (direction,)
    return tuple(
        Watch("event", event, n, "two_sided", oriented[n], oriented[n] >= 0.0, delta, crossing=True)
        for n in names
    )
