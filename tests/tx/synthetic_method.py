"""The property method `tx.synthetic-drum`: the fluid of `docs/derivations/TX-registration.md` 3.4,
in a registry of the tests' own. Not collected.

Two components A and B: an ideal vapour, and a liquid of molar volume
v = v_0 [1 - kappa (P - P_r)], the same for both. With G(P) the integral of v from P_r,

    g_L,i = a(T) + G + R T ln x_i,     g_V,i = a(T) + L_i - T L_i/T_b,i + R T ln(y_i P/P_r),
    a(T) = c_p (T - T_r) - T c_p ln(T/T_r),

from which the registration's h, v and K_i follow. The numbers are the registration's; the formulas
and their derivatives are written here and not taken from `event_cases.Drum`.

`tx.synthetic-rigid` is the same fluid with kappa = 0: a flooded rigid vessel of it does not
determine its pressure. The `STIFF` ones are nearly so."""

from __future__ import annotations

import contextlib
import dataclasses
import functools
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final, Literal

import numpy as np
from event_cases import data  # type: ignore[import-not-found]
from numpy.typing import NDArray

import openflowsheet.registry as registry_module
from openflowsheet.methods.convention import P_STD, T_STD, AnchorValue
from openflowsheet.methods.cubic_pr import NativeMethod
from openflowsheet.methods.description import PhaseModel
from openflowsheet.methods.phase_model import Field, PhaseModelValues
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import ExtensionPackage, Registry, discovery

type Array = NDArray[np.float64]

FLUID: Final = data("TX-4")
COMPONENTS: Final = ("A", "B")
LATENT: Final = np.array([FLUID.L_A, FLUID.L_B])
BOILS: Final = np.array([FLUID.T_b_A, FLUID.T_b_B])
LATENT.setflags(write=False)  # the premise of `pure_evaluate`
BOILS.setflags(write=False)
#: kg/mol. The cases are in moles; different masses show a mole taken for a kilogram.
MASS: Final = (0.05, 0.08)
#: K, of the records.
VALID: Final = (250.0, 450.0)


@dataclasses.dataclass(frozen=True)
class Parameters:
    kappa: float
    molar_mass: tuple[float, ...]


def _per_root(value: Any, d_t: Any, d_p: Any, d_n: Any, points: int) -> Field:
    """The field of a model with one root, `d_n` the last axis."""
    shape = (points, *np.shape(value)[1:])
    parts = (np.broadcast_to(np.asarray(part, dtype=float), shape) for part in (value, d_t, d_p))
    by_n = np.broadcast_to(d_n, (*shape, len(COMPONENTS)))
    return Field(*(np.array(part)[None] for part in (*parts, by_n)))


class SyntheticDrumFluid:
    """The face (`methods.phase_model.PhaseModelEvaluator`)."""

    #: `evaluate` reads its arguments and constants, writes nothing outside its locals; its one
    #: product by BLAS is of two terms, whose bits do not depend on where the arrays lie. So a flash
    #: may reuse its answers at exact keys (`phase.reuse`), as those of `cubic.pr-v1`.
    pure_evaluate: Final = True
    composition_free_k = True
    components = COMPONENTS
    fluid_model: Literal["split"] = "split"
    phase_models = ("VAPOR", "LIQUID")

    def __init__(self, parameters: Parameters) -> None:
        self.kappa = parameters.kappa
        self.molar_masses = parameters.molar_mass

    def phase_model_supports(self) -> tuple[PhaseModel, ...]:
        return tuple(PhaseModel(phase, COMPONENTS) for phase in self.phase_models)

    def _liquid(self, pressure: Array) -> tuple[Array, Array, float]:
        """G, v = dG/dP and dv/dP."""
        over = pressure - FLUID.P_r
        lifted = FLUID.v_0 * (over - 0.5 * self.kappa * over**2)
        return lifted, FLUID.v_0 * (1.0 - self.kappa * over), -FLUID.v_0 * self.kappa

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase not in self.phase_models:
            raise ValueError(f"no phase model {phase}")
        t, p = np.asarray(temperature, dtype=float), np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, total = len(t), n.sum(axis=1)
        x, gas = n / total[:, None], FLUID.R * t
        warm, entropy = FLUID.c_p * (t - FLUID.T_r), FLUID.c_p * np.log(t / FLUID.T_r)
        none: Array = np.zeros((points, len(COMPONENTS)))
        if phase == "VAPOR":
            v, v_t, v_p = gas / p, FLUID.R / p, -gas / p**2
            h_i = warm[:, None] + LATENT
            h_p: Any = 0.0
            s_i = entropy[:, None] + LATENT / BOILS - (FLUID.R * np.log(p / FLUID.P_r))[:, None]
            s_p: Any = -FLUID.R / p
            ln_phi = (none, none, none)
        else:
            lifted, v, dv = self._liquid(p)
            v_t, v_p, h_p, s_p = np.zeros(points), np.full(points, dv), v, 0.0
            h_i = (warm + lifted)[:, None] + none
            s_i = entropy[:, None] + none
            ln_phi = (
                (np.log(FLUID.P_r / p) + lifted / gas)[:, None]
                + LATENT / FLUID.R * (1.0 / BOILS - 1.0 / t[:, None]),
                (LATENT - lifted[:, None]) / (gas * t)[:, None],
                (v / gas - 1.0 / p)[:, None] + none,
            )
        with np.errstate(divide="ignore", invalid="ignore"):
            mixed = s_i - FLUID.R * np.log(x)
            s = np.where(x > 0.0, x * mixed, 0.0).sum(axis=1)
        h = (x * h_i).sum(axis=1)
        mass = x @ np.array(self.molar_masses)
        rho = mass / v
        by_n = (np.array(self.molar_masses) - mass[:, None]) / (v * total)[:, None]
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=np.full((1, points), np.nan),
            ln_phi=_per_root(*ln_phi, 0.0, points),
            h=_per_root(h, FLUID.c_p, h_p, (h_i - h[:, None]) / total[:, None], points),
            s=_per_root(s, FLUID.c_p / t, s_p, (mixed - s[:, None]) / total[:, None], points),
            v=_per_root(v, v_t, v_p, 0.0, points),
            rho=_per_root(rho, -rho * v_t / v, -rho * v_p / v, by_n, points),
        )


# -- the method ------------------------------------------------------------------------------------


def _datum(component: str) -> AnchorValue:
    """h and s of the ideal gas at the convention's (T, P), J/mol and J/(mol K)."""
    k = COMPONENTS.index(component)
    assert P_STD == FLUID.P_r
    h = FLUID.c_p * (T_STD - FLUID.T_r) + LATENT[k]
    s = FLUID.c_p * np.log(T_STD / FLUID.T_r) + LATENT[k] / BOILS[k]
    return AnchorValue(float(h), float(s))


@dataclasses.dataclass(frozen=True)
class _Anchors:
    method: str
    native_convention: str | None = None
    provides_entropy: bool = True

    def phases(self, component: str) -> tuple[str, ...]:
        return ("ig",)

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        return _datum(component) if phase == "ig" else "anchor_phase_unsupported: only ig"


def _method(name: str, kappa: float) -> NativeMethod:
    def parameters(components: Sequence[tuple[str, Mapping[str, Any]]], kij: Any) -> Parameters:
        if tuple(ident for ident, _ in components) != COMPONENTS or kij:
            raise ValueError(f"{name}: components other than {COMPONENTS}, or a k_ij")
        masses = tuple(float(record["molar_mass"]["value"]) for _, record in components)
        return Parameters(kappa, masses)

    def adsorbed(*given: Any) -> Any:
        raise ValueError(f"{name}: no isotherm")

    given: Any = (parameters, SyntheticDrumFluid, lambda found: _Anchors(name), adsorbed)
    return NativeMethod(name, *given)


METHOD_ID: Final = "tx.synthetic-drum"
RIGID_ID: Final = "tx.synthetic-rigid"
METHOD: Final = _method(METHOD_ID, FLUID.kappa)
RIGID: Final = _method(RIGID_ID, 0.0)
#: Nearly rigid liquids, by kappa, 1/Pa.
STIFF: Final = {1e-11: "tx.synthetic-stiff-11", 1e-14: "tx.synthetic-stiff-14"}
STIFF_11, STIFF_14 = (_method(name, kappa) for kappa, name in STIFF.items())


def _descriptor(name: str, attribute: str) -> dict[str, Any]:
    items = ("h", "s", "v", "lnphi")
    return {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": "property_method",
        "id": name,
        "version": "1.0.0",
        "title": "The fluid of TX-registration 3.4",
        "status": "implemented",
        "requires": [],
        "provides": ["conn:mat-v1", *(f"vocab:{item}:1" for item in items), "flash:PBETA"],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {
            "modules": ["synthetic_method.py"],
            "factory": {"module": "synthetic_method", "attribute": attribute, "key": None},
        },
        "payload": {
            "attributes_read": [],
            "convention_capability": {"native": None, "shifted": ["ELEMENTAL-ref-v1"]},
            "derivative_orders": {"P": 1, "T": 1, "n": 1},
            "domain_rules": {"domain": "records"},
            "family": "synthetic",
            "phase_models": [{"phase": "VAPOR"}, {"phase": "LIQUID"}],
            "required_fields": ["entries", "identity", "molar_mass"],
            "vocabulary": {"items": list(items), "version": "vocab-v2"},
        },
    }


@functools.cache
def registry(offered: tuple[str, ...] = ()) -> Registry:
    """The built-in tables and the methods of this module. The declared descriptors named in
    `offered` are `implemented` there."""
    tables = discovery.builtin_tables()
    for entry in (entry for table in tables.values() for entry in table):
        if entry["id"] in offered:
            entry["status"] = "implemented"
    package = ExtensionPackage(
        distribution="tx-tests",
        distribution_version="1.0.0",
        entry_point="tx",
        import_root=Path(__file__).parent,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "tx",
            "descriptors": [
                _descriptor(METHOD_ID, "METHOD"),
                _descriptor(RIGID_ID, "RIGID"),
                _descriptor(STIFF[1e-11], "STIFF_11"),
                _descriptor(STIFF[1e-14], "STIFF_14"),
            ],
        },
    )
    built = Registry.build(builtin_tables=tables, packages=[package])
    assert built.quarantined == (), built.quarantined
    return built


@contextlib.contextmanager
def registered() -> Iterator[Registry]:
    """`registry` in place of the process registry, where a composition looks its method up."""
    before = registry_module._process_registry
    registry_module._process_registry = registry()
    try:
        yield registry()
    finally:
        registry_module._process_registry = before


# -- the records -----------------------------------------------------------------------------------


def _record(component: str) -> dict[str, Any]:
    """The component's formation data are the method's own h and s at the convention's state, so
    that the convention moves nothing and an energy is the registration's."""
    note = "Synthetic: docs/derivations/TX-registration.md 3.4"
    provenance = {"origin": ["synthetic"], "derivation": "direct", "source": "tx"}
    datum = _datum(component)

    def quantity(kind: str, unit: str, value: float, meaning: str) -> dict[str, Any]:
        found = {"kind": kind, "unit": unit, "value": value, "meaning": meaning}
        return {**found, "note": note, "provenance": provenance}

    cp = {"b0": FLUID.c_p / FLUID.R, "b1": 0, "b2": 0, "b3": 0, "b4": 0}
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "component",
        "type_version": "1.0.0",
        "id": component,
        "name": f"synthetic component {component} of the TX cases",
        "synthetic": True,
        "amount_basis": "mol",
        "anchor_phase": "ig",
        "charge": 0,
        "molar_mass": quantity(
            "molar_mass", "kg/mol", MASS[COMPONENTS.index(component)], "molar mass"
        ),
        "formation": [
            {
                "phase": "ig",
                "h": quantity("molar_enthalpy", "J/mol", datum.h, "h of the ideal gas"),
                "s": quantity("molar_entropy", "J/(mol K)", datum.s, "s of the ideal gas"),
            }
        ],
        "entries": [
            {
                "property": "ideal_gas_cp",
                "phase": "ig",
                "form": "cp_ig_poly4_theta",
                "coefficients": cp,
                "validity": {"T": list(VALID)},
                "note": note,
                "provenance": provenance,
            }
        ],
        "sources": {"tx": {"citation": note, "version": "1"}},
    }


def store() -> tuple[StoreStack, dict[str, str]]:
    """A store with the two records, and their hashes."""
    project = RecordStore.in_memory()
    found = {component: project.add(_record(component))[0] for component in COMPONENTS}
    return StoreStack(project, LegacyStore(available_records)), found
