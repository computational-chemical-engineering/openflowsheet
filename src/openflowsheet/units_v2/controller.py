"""ADR 0065 D10's steady controller closure (Q5.R9, SQ-F6-3): the F1 discrete coordinate
`controller_regime` of a `std.pid` instance, as pure functions of the controller's reading at a
state (F6-WO7b).

A steady `std.pid` with integral action, limits out_min <= out_max and sigma = +1 for `reverse`,
-1 for `direct` has as its steady states exactly the solutions of sigma e in N(out), e = sp - pv,
N the normal cone of [out_min, out_max] at out: the rest points of a clamped integrator. Its row
is chosen by the regime: `tracking` e = 0, `saturated_low` out - out_min = 0, `saturated_high`
out - out_max = 0.

- **Closure** (`closes`): `tracking` iff out_min <= out <= out_max; `saturated_high` iff
  sigma e >= 0; `saturated_low` iff sigma e <= 0. Each inequality is read at the certificate
  tolerance of the signal it bounds, tau_out for out and tau_pv for e (DECISION F6-WO7b-1: a
  solved state holds its rows only to their tolerance, so the exact test would reject Q5.A11 (d)'s
  limit-equal case on rounding).
- **Transitions** (`transition`): from `tracking` above out_max, `saturated_high`; below out_min,
  `saturated_low`; from a saturated regime with the wrong sign, `tracking` unless this solve has
  visited it since another controller last moved, else the other saturated regime (a recorded
  non-adjacent restart, ADR 0005 D4). A joint regime of all controllers opened before is the end
  of the search (`exhausted`): the solve ends with ADR 0005's cycle status, with one controller
  after at most three attempts.
- **Adjacency** (`step`): `tracking` is one step from each saturated value; the two saturated
  values are two apart.
- **Flags** (`near_threshold`): a saturated regime with |e| <= 10 tau_pv, `tracking` with
  min(out - out_min, out_max - out) <= 10 tau_out (ADR 0007 D2.4); a saturated regime at closure
  carries the notice `controller_saturated` (`notice`).

**With an integral state** (F7: a re-initialisation of the dynamic variant,
`docs/derivations/F7-rulings.md` R1) r is held and the reading carries the unclamped output u
(`unclamped_output`, `Reading.unclamped`). Each inequality is then one on u, at tau_out: `tracking`
iff out_min <= u <= out_max, `saturated_high` iff u >= out_max, `saturated_low` iff u <= out_min;
the flag of a saturated regime is |u - its limit| <= 10 tau_out. The transitions are the steady
ones. A reading without u is the steady solve's.

The module imports nothing of the compiler (it is not in `COMPILER_MODULES`).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Final

__all__ = [
    "ACTIONS",
    "COORDINATE",
    "MODEL",
    "MODELS",
    "NOTICE",
    "REGIMES",
    "SATURATED_HIGH",
    "SATURATED_LOW",
    "TRACKING",
    "Reading",
    "closes",
    "exhausted",
    "near_threshold",
    "notice",
    "step",
    "transition",
    "unclamped_output",
]

#: The unit whose coordinate this is.
MODEL: Final = "std.pid"
#: With its dynamic variant (ADR 0066 A-3b; note F7-refresh 3.7).
MODELS: Final = (MODEL, f"{MODEL}.dynamic")
#: The F1 `discrete_coordinate` this module computes.
COORDINATE: Final = "controller_regime"
TRACKING: Final = "tracking"
SATURATED_LOW: Final = "saturated_low"
SATURATED_HIGH: Final = "saturated_high"
#: The coordinate's values; the first is every solve's opening value (Q5.A11 (b), (c)).
REGIMES: Final = (TRACKING, SATURATED_LOW, SATURATED_HIGH)
#: Q5.R9's sigma per structural `action`.
ACTIONS: Final = {"reverse": 1, "direct": -1}
#: The notice a saturated regime at closure carries (Q5.R9).
NOTICE: Final = "controller_saturated"
#: ADR 0007 D2.4's band, in tolerances.
_BAND: Final = 10.0


@dataclass(frozen=True)
class Reading:
    """A controller at a state: sigma, e = sp - pv, out, its limits and the certificate
    tolerances of the two signals' kinds; `unclamped`, u of a controller whose integral state is
    held (module docstring), `None` at a steady solve."""

    sigma: int
    error: float
    out: float
    out_min: float
    out_max: float
    tau_pv: float
    tau_out: float
    unclamped: float | None = None

    @property
    def signed(self) -> float:
        """sigma e."""
        return self.sigma * self.error

    @property
    def limited(self) -> float:
        """The output the limits are tested on while tracking: u, or out at a steady solve."""
        return self.out if self.unclamped is None else self.unclamped


def unclamped_output(
    signed_gain: float, out_bias: float, error: float, integral: float = 0.0, tau_i: float = 1.0
) -> float:
    """R1's u = out_bias + K (e + r / tau_i): K = sigma gain (out_max - out_min) / pv_span, e = sp -
    pv, r the integral state (pv x s). Without one (`law: p`) u = out_bias + K e."""
    return out_bias + signed_gain * (error + integral / tau_i)


def step(a: str, b: str) -> int:
    """The coordinate's lattice distance (module docstring)."""
    if a == b:
        return 0
    return 1 if TRACKING in (a, b) else 2


def closes(regime: str, reading: Reading) -> bool:
    """Q5.R9's closure of `regime` at `reading` (module docstring)."""
    r = reading
    if regime == TRACKING:
        return r.out_min - r.tau_out <= r.limited <= r.out_max + r.tau_out
    if regime == SATURATED_HIGH:
        return (
            r.signed >= -r.tau_pv if r.unclamped is None else r.unclamped >= r.out_max - r.tau_out
        )
    if regime == SATURATED_LOW:
        return r.signed <= r.tau_pv if r.unclamped is None else r.unclamped <= r.out_min + r.tau_out
    raise ValueError(f"{COORDINATE}: {regime!r} is not one of {REGIMES}")


def transition(regime: str, reading: Reading, visited: Collection[str]) -> str | None:
    """The regime a failed closure opens (module docstring), or `None` when `regime` closes."""
    if closes(regime, reading):
        return None
    if regime == TRACKING:
        return SATURATED_HIGH if reading.limited > reading.out_max else SATURATED_LOW
    if TRACKING not in visited:
        return TRACKING
    return SATURATED_LOW if regime == SATURATED_HIGH else SATURATED_HIGH


def exhausted(following: object, visited: Collection[object]) -> bool:
    """Whether the (joint) regime `transition` opens was visited in this solve: the search ends with
    ADR 0005's cycle status."""
    return following in visited


def near_threshold(regime: str, reading: Reading) -> bool:
    """ADR 0007 D2.4's flag of a closed `regime` (module docstring)."""
    r = reading
    if regime == TRACKING:
        return min(r.limited - r.out_min, r.out_max - r.limited) <= _BAND * r.tau_out
    if r.unclamped is not None:
        limit = r.out_max if regime == SATURATED_HIGH else r.out_min
        return abs(r.unclamped - limit) <= _BAND * r.tau_out
    return abs(r.error) <= _BAND * r.tau_pv


def notice(regime: str) -> str | None:
    """The notice a closed `regime` carries: `controller_saturated` for a saturated one."""
    return None if regime == TRACKING else NOTICE
