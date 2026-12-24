"""Bubble and dew points of `cubic.pr-v1` for F7-WO4's tests: a PH point over a volume's contents
(ADR 0066; `volumes`), at the edge of its two-phase region (the W3 records' streams).

`EDGES`: three, one and five components present (the method's five, the others at amount 0). At an
edge the bulk alone holds the amounts; `toward` is the sign of dh that leads into two phases."""

from __future__ import annotations

import functools
import sys
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Final

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "w3"))

import test_w3s1_beta_point as w3  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.material.model import (  # noqa: E402
    ClaimedSlot,
    ClaimedState,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.units_v2.compile import material_spec  # noqa: E402

POINT: Final = "v#cv"
PH: Final = material_spec((("h", "specific"), ("P", "specific")))
#: name -> (stream, beta, P): C = 3 and C = 1 at their bubble points, C = 5 at its dew point.
STREAMS: Final = {"C3": (12, 0.0, w3.P12), "C1": (15, 0.0, 486360.0), "C5": (7, 1.0, w3.P7)}


@dataclass(frozen=True)
class Edge:
    """An edge: the amounts, h (J/kg), P, T, the bulk's root, the incipient phase's composition
    and root, the direction into two phases and whether the new slot comes first in the
    method's order."""

    n: tuple[float, ...]
    h: float
    p: float
    t: float
    root: int
    w: tuple[float, ...]
    born: int
    toward: int
    born_first: bool

    def at(self, relative: float) -> tuple[float, ...]:
        """The point's inputs with h moved by `relative` |h|, positive into two phases."""
        return (*self.n, self.h + self.toward * relative * abs(self.h), self.p)

    def claim(self, fraction: float | None) -> ClaimedState:
        """The bulk alone (`None`), or the bulk less a new phase at `fraction` of the total."""
        if fraction is None:
            return ClaimedState(
                ("FLUID",), self.t, self.p, (ClaimedSlot("FLUID", self.root, self.n),)
            )
        new = fraction * np.array(self.w) * sum(self.n)
        slots = [
            ClaimedSlot("FLUID", self.root, tuple((np.array(self.n) - new).tolist())),
            ClaimedSlot("FLUID", self.born, tuple(new.tolist())),
        ]
        ordered = tuple(slots[::-1] if self.born_first else slots)
        return ClaimedState(("FLUID", "FLUID.2"), self.t, self.p, ordered)


def model() -> MaterialModel:
    """A fresh model over `cubic.pr-v1` with the PH point `POINT` that reads volumes by slot."""
    found: MaterialModel = w3.material()
    count = len(w3.cubic().describe().components)
    found.state_point(
        POINT,
        StateInputs(tuple(f"n{c}" for c in range(count)), ("h", "P")),
        PH,
        w3.SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("h", "n", "v"), mixture=("T", "enthalpy_flow")),
        volumes=True,
    )
    return found


def mass(n: Sequence[float]) -> float:
    return float(np.dot(w3.cubic().face.molar_masses, n))


@functools.cache
def edge(name: str) -> Edge:
    stream, beta, p = STREAMS[name]
    n = w3.feed(stream)
    opened, found = w3.opened((*n, beta, p))
    incipient = opened._faces[w3.POINT][1].incipient
    (root,), t = found.roots, found.temperature
    h = w3.bulk_h(t, p, n, root) * sum(n) / mass(n)
    toward = 1 if beta == 0.0 else -1
    bare = Edge(n, h, p, t, root, tuple(incipient.n), incipient.root, toward, False)
    inside = model()
    inside.open(POINT, bare.at(1e-3))
    first, second = inside.evaluate(POINT, bare.at(1e-3)).amounts
    return replace(bare, born_first=first < second)
