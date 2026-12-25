"""The registered species as a native provider, so that a reactive point goes through
`phase.flash.flash` and not through the kernel (ADR 0082 D2)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from functools import lru_cache
from typing import Any, cast

from x13_support import RECORDS, face, gibbs_system

from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR
from openflowsheet.methods.description import MethodDescription, PhaseModel
from openflowsheet.methods.native import SERVED, NativeProvider
from openflowsheet.phase.flash import flash
from openflowsheet.phase.types import EquilibriumResult, FlashBasis, FlashRefusedError, Spec
from openflowsheet.reaction import ReactingSystem
from openflowsheet.thermo import PropertyCapabilities

type Kij = tuple[tuple[str, str, float], ...]

TP: Spec = (("T", "temperature"), ("P", "pressure"))
#: Ḣ in W, on the convention.
PH: Spec = (("h", "enthalpy_flow"), ("P", "pressure"))
SPECIFIC: Spec = (("h", "specific_enthalpy"), ("P", "pressure"))
#: The records reach 1000 K, where EQ3 is: a difference in T needs a little more.
DOMAIN = (200.0, 1010.0)


def ideal_face(species: tuple[str, ...]) -> CubicPR:
    """`cubic.pr-v1` with a and b below 1e-28 of RT/P: φ = 1 in binary64. A test's ideal gas."""
    count, records = len(species), [RECORDS[c] for c in species]
    return CubicPR(
        CubicParameters(
            components=species,
            critical_temperature=(1.0,) * count,
            critical_pressure=(1e35,) * count,
            acentric_factor=(0.0,) * count,
            molar_mass=tuple(r["molar_mass"] for r in records),
            cp_coefficients=tuple(tuple(r["cp_b0_b4"]) for r in records),  # type: ignore[misc]
            kij=((0.0,) * count,) * count,
        )
    )


def provided(species: tuple[str, ...], on: CubicPR, *, entropy: bool = True) -> NativeProvider:
    """`on` as a composition whose convention constants are the registered formation data."""
    capabilities = PropertyCapabilities(
        provider_id="cubic.pr-v1",
        implementation_sha256="0" * 64,
        data_sha256="0" * 64,
        reference_convention="ELEMENTAL-ref-v1",
        state_definition="x13",
        components=species,
        phases=(),
        properties=SERVED,
        flashes=(),
        derivative_order={"T": 1, "P": 1},
        domain={"T": DOMAIN, "P": (0.0, math.inf)},
        uncertainty="",
        data_provenance="docs/derivations/scripts/x13_reference.json",
        thread_safety="thread_safe",
        numerical_limitations=(),
    )
    data = {q: {c: float(RECORDS[c][f"formation_ig_{q}"]) for c in species} for q in ("h", "s")}
    description = MethodDescription(
        fluid_model=on.fluid_model,
        phase_models=(PhaseModel("FLUID", species),),
        vocabulary_version="x13",
        attributes_read=(),
        convention="ELEMENTAL-ref-v1",
        shifts=data["h"],
        bridges=(),
        native_convention=cast("str", None),
        boundary_records=(),
        entropy_shifts=data["s"] if entropy else {},
        notices=(),
        entropy_refused={},
        anchors={},
    )
    return NativeProvider(on, capabilities, description)


@lru_cache(maxsize=256)
def provider(species: tuple[str, ...], kij: Kij = (), ideal: bool = False) -> NativeProvider:
    return provided(species, ideal_face(species) if ideal else face(species, kij))


def masses(species: Sequence[str]) -> tuple[float, ...]:
    return tuple(float(RECORDS[c]["molar_mass"]) for c in species)


def flashed(
    species: Sequence[str],
    inlets: Sequence[Sequence[float]],
    spec: Spec,
    level: float,
    pressure: float,
    *,
    system: ReactingSystem | None = None,
    kij: Kij = (),
    ideal: bool = False,
) -> EquilibriumResult:
    """`flash` of the inlets at (`level`, `pressure`)."""
    names = tuple(species)
    values = [*(float(a) for inlet in inlets for a in inlet), level, pressure]
    basis = FlashBasis(masses(names), system or gibbs_system(names))
    return flash(values, spec, "method", cast(Any, provider(names, kij, ideal)), basis)


def service_solver(
    species: Sequence[str],
    feed: Sequence[float],
    t: float | None,
    p: float,
    h: float | None,
    start: float = 600.0,
) -> tuple[float, list[tuple[float, ...]], int, bool]:
    """The interface of `x13_boundary.py --solver`, answered by the phase service."""
    del start  # the service chooses its own
    spec, level = (TP, t) if t is not None else (PH, h)
    assert level is not None
    try:
        found = flashed(species, [feed], spec, level, p)
    except FlashRefusedError as error:  # the judge knows a typed end as an `ArithmeticError`
        coded = error.coded
        if coded.code != "reaction_equilibrium_not_converged":
            raise
        raise ArithmeticError(f"{coded.code}({coded.params['stage']})") from error
    assert found.reaction is not None
    # the kernel's order: by decreasing volume; the service's is Q4.R3's
    molar = {id(o): o.v * sum(m * a for m, a in zip(masses(species), o.n, strict=True)) / sum(o.n)
             for o in found.phases}  # fmt: skip
    phases = [o.n for o in sorted(found.phases, key=lambda o: -molar[id(o)])]
    return found.temperature, phases, found.iterations, found.reaction.near_threshold


def sweep_solver(
    species: Sequence[str], feed: Sequence[float], t: float | None, p: float, h: float | None
) -> tuple[float, list[tuple[float, ...]], int]:
    """The interface of `x13_sweeps.py --solver`."""
    return service_solver(species, feed, t, p, h)[:3]
