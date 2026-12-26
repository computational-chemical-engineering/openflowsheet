"""The X13 kernel on the registered species: the reference's records as a `cubic.pr-v1` face, and
the solver `x13_sweeps.py --solver` judges (`x13_support:solver`, with tests/x13 on the path)."""

from __future__ import annotations

import importlib
import json
import math
import sys
from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR
from openflowsheet.reaction import (
    EnthalpyState,
    EquilibriumState,
    FormationDatum,
    ReactingSystem,
    equilibrium,
    equilibrium_at_enthalpy,
)
from openflowsheet.reaction import standard_potentials as potentials
from openflowsheet.reaction.controls import CONTROLS, Controls

SCRIPTS = Path(__file__).resolve().parents[2] / "docs/derivations/scripts"
REFERENCE: dict[str, Any] = json.loads((SCRIPTS / "x13_reference.json").read_text())
RECORDS: dict[str, dict[str, Any]] = {**REFERENCE["records"], **REFERENCE["synthetic_records"]}


def oracle() -> Any:
    """The reference kernel's module (the oracle)."""
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    return importlib.import_module("x13_kernel")


@lru_cache(maxsize=256)
def face(species: tuple[str, ...], kij: tuple[tuple[str, str, float], ...] = ()) -> CubicPR:
    """`cubic.pr-v1` on the registered records."""
    records = [RECORDS[c] for c in species]
    pairs = {frozenset((a, b)): k for a, b, k in kij}

    def column(name: str) -> tuple[float, ...]:
        return tuple(float(r[name]) for r in records)

    return CubicPR(
        CubicParameters(
            components=species,
            critical_temperature=column("critical_temperature"),
            critical_pressure=column("critical_pressure"),
            acentric_factor=column("acentric_factor"),
            molar_mass=column("molar_mass"),
            cp_coefficients=tuple(tuple(r["cp_b0_b4"]) for r in records),  # type: ignore[misc]
            kij=tuple(tuple(pairs.get(frozenset((a, b)), 0.0) for b in species) for a in species),
        )
    )


def elements(species: Sequence[str]) -> list[list[int]]:
    """The element matrix, one row per element."""
    names = sorted({e for c in species for e in RECORDS[c]["elements"]})
    return [[RECORDS[c]["elements"].get(e, 0) for c in species] for e in names]


@lru_cache(maxsize=256)
def gibbs_system(species: tuple[str, ...]) -> ReactingSystem:
    return ReactingSystem.of_elements(elements(species))


def standard(species: tuple[str, ...], t: float, drop: str = "") -> tuple[float, ...]:
    """g°/RT; `drop` "h" or "s" sets that datum of every component to 0 (A5's mutations)."""
    data = [
        [0.0 if drop == key else RECORDS[c][f"formation_ig_{key}"] for c in species]
        for key in ("h", "s")
    ]
    return potentials(face(species), t, *data)


@lru_cache(maxsize=256)
def datum(species: tuple[str, ...]) -> FormationDatum:
    """The registered formation enthalpies and standard entropies."""
    h, s = (tuple(float(RECORDS[c][f"formation_ig_{q}"]) for c in species) for q in "hs")
    return FormationDatum(face(species), h, s)


def at_enthalpy(
    species: tuple[str, ...],
    feed: Sequence[float],
    h: float,
    p: float,
    start: float,
    controls: Controls = CONTROLS,
) -> EnthalpyState:
    """The kernel at (h, P) on the reference's temperature domain."""
    return equilibrium_at_enthalpy(
        gibbs_system(species), [feed], h, p, datum(species), face(species),
        domain=(200.0, 1000.0), start=start, controls=controls,
    )  # fmt: skip


def solve(
    case: Mapping[str, Any],
    *,
    starts: Any = None,
    ideal: bool | None = None,
    kij: tuple[tuple[str, str, float], ...] = (),
    controls: Controls = CONTROLS,
    g0: Sequence[float] | None = None,
) -> EquilibriumState:
    """The kernel on a case of `x13_reference.json`."""
    species = tuple(case["species"])
    system = gibbs_system(species)
    if "reactions" in case:
        system = ReactingSystem.of_reactions(case["reactions"], elements(species))
    if ideal is None:
        ideal = case["face"] == "ideal"
    return equilibrium(
        system,
        case.get("inlets") or [case["feed"]],
        case["T"],
        case["P"],
        g0 or standard(species, case["T"]),
        None if ideal else face(species, kij),
        starts=starts,
        controls=controls,
    )


def spread(feed_total: float, count: int, mirrored: bool) -> list[float]:
    """Section 6.3's starts `spread` and `spread_reversed`."""
    out = []
    for i in range(count):
        part = math.fmod((i + 1) * 0.6180339887498949, 1.0)
        out.append(math.log(feed_total) - 40.0 * ((1.0 - part) if mirrored else part))
    return out


def one_phase_starts(case: Mapping[str, Any], count: int) -> dict[str, Any]:
    """Section 6.3's four one-phase starts, `count` = |S+|."""
    total = math.fsum(map(math.fsum, case.get("inlets") or [case["feed"]]))
    return {
        "cap": None,
        "uniform": [[math.log(total / count)] * count],
        "spread": [spread(total, count, False)],
        "spread_reversed": [spread(total, count, True)],
    }


def two_phase_starts(case: Mapping[str, Any], count: int) -> dict[str, Any]:
    """The two spreads as two slots, in both orders."""
    a, b = (spread(math.fsum(case["feed"]), count, m) for m in (False, True))
    return {"two": [a, b], "two_reversed": [b, a]}


type Found = tuple[float, list[tuple[float, ...]], int, bool]


def boundary_solver(
    species: Sequence[str],
    feed: Sequence[float],
    t: float | None,
    p: float,
    h: float | None,
    start: float = 600.0,
    controls: Controls = CONTROLS,
) -> Found:
    """The interface of `x13_boundary.py --solver`: (T, phases, steps, near_threshold) at (T, P)
    and, from `start`, at (h, P); `steps` of the latter are its solves at (T, P)."""
    names = tuple(species)
    if t is None:
        assert h is not None
        found = at_enthalpy(names, feed, h, p, start, controls)
        state, steps = found.state, found.solves
    else:
        state = equilibrium(
            gibbs_system(names), [feed], t, p, standard(names, t), face(names), controls=controls
        )
        steps = state.steps
    phases = [phase.amounts for phase in state.phases]
    return state.temperature, phases, steps, state.near_threshold


def solver(
    species: Sequence[str], feed: Sequence[float], t: float | None, p: float, h: float | None
) -> tuple[float, list[tuple[float, ...]], int]:
    """The interface of `x13_sweeps.py --solver`: `boundary_solver` without the mark."""
    return boundary_solver(species, feed, t, p, h)[:3]


def largest_error(got: Sequence[float], want: Sequence[str | float]) -> float:
    """The largest relative error over the species with a non-zero registered amount."""
    pairs = [(g, float(w)) for g, w in zip(got, want, strict=True)]
    return float(
        np.max([abs(g / w - 1.0) if w else (0.0 if g == 0.0 else np.inf) for g, w in pairs])
    )
