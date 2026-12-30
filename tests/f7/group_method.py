"""`f7.mea-groups`: a test-only property method on the groups MEA, CO2 and H2O, and the connection
and the material model that carry it. In no registry. Not collected.

One ideal gas of the true species A = MEA, B = CO2, W = H2O and D = MEACOOH, at chemical equilibrium
of A + B = D. The constants (`group_reference.GAS`) are synthetic: no amine data. Given are T, P and
the amounts n of the groups, with the sum S. With kappa = K(T) P/P° and N = S - xi the extent is the
smaller root of

    xi N = kappa a b,  a = n_MEA - xi,  b = n_CO2 - xi:
    (1 + kappa) xi^2 - [S + kappa (n_MEA + n_CO2)] xi + kappa n_MEA n_CO2 = 0.

G is at its minimum over xi, so a group's potential is that of its free species, and
ln phi_g = ln(free/n_g) + ln(S/N). H = sum n_g h_g + xi dH(T) and V = N R T/P; h, s, v and rho are
per mole of groups (rho per m3). With D = S - 2 xi + kappa (a + b), the slope of the equation above,

    D d xi = xi N dln(kappa) + (kappa b - xi) dn_MEA + (kappa a - xi) dn_CO2 - xi dn_H2O."""

from __future__ import annotations

import math
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Literal

import numpy as np
from numpy.typing import NDArray

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / d) for d in ("f4", "f5", "f6")]

from compose_support import lock_of, stack  # type: ignore[import-not-found]  # noqa: E402
from group_reference import GAS  # type: ignore[import-not-found]  # noqa: E402
from material_support import POLICY  # type: ignore[import-not-found]  # noqa: E402
from tank_support import Medium, probe_units, w3  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import Composition, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.description import MethodDescription, PhaseModel  # noqa: E402
from openflowsheet.methods.native import SERVED, NativeProvider  # noqa: E402
from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402
from openflowsheet.methods.vocabulary import VERSION  # noqa: E402
from openflowsheet.thermo import PropertyCapabilities  # noqa: E402

#: In the order in which a connection carries them, by id: a point hands its method the amounts by
#: position, and the compiler does not compare the names (FINDING F7-WO10-1).
GROUPS: Final = ("CO2", "H2O", "MEA")
#: kg/mol, of the groups (`test_held_bases`).
MASSES: Final = (0.0440095, 0.018015, 0.0610831)
#: Species -> its content in CO2, H2O, MEA.
CONTENT: Final = {
    "MEA": (0, 0, 1),
    "CO2": (1, 0, 0),
    "H2O": (0, 1, 0),
    "MEACOOH": (1, 0, 1),
}
NAME: Final = "f7.mea-groups"
CONVENTION: Final = "ELEMENTAL-ref-v1"


type Array = NDArray[np.float64]


@dataclass(frozen=True)
class _Extent:
    """The equilibrium at N points: xi, the free species and their sum, and the slopes of xi and of
    ln(kappa) in T, P and (last axis) the groups' amounts."""

    kappa: Array
    xi: Array
    total: Array
    free: Array
    d_t: Array
    d_p: Array
    d_n: Array


class GroupGas:
    """The face (`methods.phase_model.PhaseModelEvaluator`). `reacts=False`: K = 0, the same gas
    without the reaction."""

    components = GROUPS
    fluid_model: Literal["single"] = "single"
    phase_models = ("FLUID",)

    def __init__(self, reacts: bool = True) -> None:
        self.reacts = reacts

    def _heat(self, t: Array) -> tuple[Array, Array]:
        """dH and dS of the reaction."""
        return (
            GAS.dh + GAS.dcp * (t - GAS.T0),
            GAS.ds + GAS.dcp * np.log(t / GAS.T0),
        )

    def _slopes(self, t: Array, p: Array, found: tuple[Array, ...]) -> tuple[Array, Array, Array]:
        kappa, xi, total, free = found
        b, _, a = free.T
        slope = total - xi + kappa * (a + b)
        by_kappa = xi * total / slope
        by_n = np.stack([kappa * a - xi, -xi, kappa * b - xi], axis=1) / slope[:, None]
        return by_kappa * self._heat(t)[0] / (GAS.R * t**2), by_kappa / p, by_n

    def _extent(self, t: Array, p: Array, n: Array) -> _Extent:
        dh, ds = self._heat(t)
        kappa = np.exp((ds - dh / t) / GAS.R) * p / GAS.P0 * float(self.reacts)
        carbon, _, amine = n.T
        s, both = n.sum(axis=1), carbon + amine
        product = kappa * carbon * amine
        # the discriminant as a sum of positive terms
        square = s**2 + 2.0 * (kappa * s * both - 2.0 * product) + (kappa * (amine - carbon)) ** 2
        xi = 2.0 * product / (s + kappa * both + np.sqrt(square))
        total = s - xi
        free = n - np.stack([xi, 0.0 * xi, xi], axis=1)
        return _Extent(kappa, xi, total, free, *self._slopes(t, p, (kappa, xi, total, free)))

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase not in self.phase_models:
            raise ValueError(f"no phase model {phase}")
        t, p = np.asarray(temperature, dtype=float), np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, s, at = len(t), n.sum(axis=1), self._extent(t, p, n)
        dh = self._heat(t)[0]
        cp, warm = np.array(GAS.cp), t - GAS.T0

        def per_mole(value: Array, d_t: Array, d_p: Array, partial: Array) -> Field:
            """Of the whole mixture's value, T and P slopes, and partial molar values."""
            by_n = (partial - (value / s)[:, None]) / s[:, None]
            return Field((value / s)[None], (d_t / s)[None], (d_p / s)[None], by_n[None])

        gas = GAS.R * t / p
        volume = at.total * gas
        v_n = (1.0 - at.d_n) * gas[:, None]
        v_t, v_p = volume / t - at.d_t * gas, -volume / p - at.d_p * gas
        enthalpy = n @ cp * warm + at.xi * dh
        h_n = cp * warm[:, None] + at.d_n * dh[:, None]
        h_t, h_p = n @ cp + at.xi * GAS.dcp + at.d_t * dh, at.d_p * dh
        ln_phi = self._ln_phi(t, p, n, at)
        with np.errstate(divide="ignore", invalid="ignore"):
            ln_f = np.log(at.free / at.total[:, None]) + np.log(p / GAS.P0)[:, None]
            present = np.where(n > 0.0, n * ln_f, 0.0).sum(axis=1)
            own = cp * np.log(t / GAS.T0)[:, None] - GAS.R * ln_f
            # S = (H - G)/T with G the sum of n_g mu_g
            entropy = n @ cp * np.log(t / GAS.T0) - GAS.R * present + at.xi * dh / t
            s_n = own + at.d_n * (dh / t)[:, None]
        mass = n @ np.array(MASSES)
        rho = mass / volume
        rho_n = (np.array(MASSES) - rho[:, None] * v_n) / volume[:, None]
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=np.ones((1, points)),
            ln_phi=ln_phi,
            h=per_mole(enthalpy, h_t, h_p, h_n),
            s=per_mole(entropy, h_t / t, (h_p - volume) / t, s_n),
            v=per_mole(volume, v_t, v_p, v_n),
            rho=Field(*(f[None] for f in (rho, -rho * v_t / volume, -rho * v_p / volume, rho_n))),
        )

    def _ln_phi(self, t: Array, p: Array, n: Array, at: _Extent) -> Field:
        """free/n_g = 1/(1 + kappa partner/N), which holds at n_g = 0 as well."""
        s, dh = n.sum(axis=1), self._heat(t)[0]
        swapped = at.free[:, ::-1] * np.array([1.0, 0.0, 1.0])  # the partner of CO2, H2O, MEA
        bound = (at.kappa / at.total)[:, None] * swapped
        dilution = np.log(s / at.total)[:, None]
        partner = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
        reacting = np.array([1.0, 0.0, 1.0])

        def slope(d_xi: Array, d_kappa: Array, d_s: Array, d_free: Array) -> Array:
            """Of one input: d ln(kappa), d S and the partner's amount beside its -d xi."""
            d_total = (d_s - d_xi) / at.total
            lost = (at.kappa / at.total)[:, None] * (d_free - d_xi[:, None] * reacting)
            d_bound = bound * (d_kappa - d_total)[:, None] + lost
            by_group: Array = -d_bound / (1.0 + bound) + (d_s / s - d_total)[:, None]
            return by_group

        none, still = np.zeros_like(s), np.zeros_like(n)
        by_n = [
            slope(at.d_n[:, j], none, none + 1.0, still + partner[:, j]) for j in range(len(GROUPS))
        ]
        return Field(
            (dilution - np.log1p(bound))[None],
            slope(at.d_t, dh / (GAS.R * t**2), none, still)[None],
            slope(at.d_p, 1.0 / p, none, still)[None],
            np.stack(by_n, axis=2)[None],
        )


def layout(name: str) -> ConnectionLayout:
    """A connection of one fluid that carries the three groups over the four species."""
    facts = MaterialFacts(
        tuple(CONTENT),
        {
            s: ComponentFacts("mol", sum(k * m for k, m in zip(a, MASSES, strict=True)))
            for s, a in CONTENT.items()
        },
        {},
    )
    groups = [
        {"id": g, "content": {s: a[k] for s, a in CONTENT.items() if a[k]}}
        for k, g in enumerate(GROUPS)
    ]
    basis = {"preset": None, "species": list(CONTENT), "groups": groups, "fast_reactions": None}
    substream = {
        "id": w3.SUBSTREAM,
        "kind": "fluid",
        "components": list(CONTENT),
        "conserved_basis": basis,
        "grids": [],
        "attributes": [],
    }
    instance = {"template": "mat-v1", "thermal_coordinate": "h_mass", "substreams": [substream]}
    return draft_connection(
        ConnectionInput(name, "tank", instance, probe_units.DEFINITION_SHA), facts
    )


def _record(group: str) -> dict[str, Any]:
    """A component record of `group`: its molar mass. The method reads no other datum."""
    note = "Synthetic: tests/f7/group_method.py"
    provenance = {"origin": ["synthetic"], "derivation": "direct", "source": "f7"}
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "component",
        "type_version": "1.0.0",
        "id": group,
        "name": f"the group {group} of F7's probe tank",
        "synthetic": True,
        "amount_basis": "mol",
        "anchor_phase": "ig",
        "charge": 0,
        "molar_mass": {
            "kind": "molar_mass",
            "unit": "kg/mol",
            "value": dict(zip(GROUPS, MASSES, strict=True))[group],
            "meaning": "molar mass of the group",
            "note": note,
            "provenance": provenance,
        },
        "entries": [],
        "sources": {"f7": {"citation": note, "version": "1"}},
    }


def model_with(face: Any) -> MaterialModel:
    """A fresh material model over the phase-model face `face`, whose components are the groups."""
    store, ids = stack(), face.components
    found = [(group, store.project.add(_record(group))[0]) for group in ids]
    lock = lock_of(found, (), (), store, substreams={w3.SUBSTREAM: list(ids)})
    capabilities = PropertyCapabilities(
        provider_id=NAME,
        implementation_sha256="1" * 64,
        data_sha256="2" * 64,
        reference_convention=CONVENTION,
        state_definition="evaluation-state-v1",
        components=ids,
        phases=(),
        properties=SERVED,
        flashes=(),
        derivative_order={"T": 1, "P": 1},
        domain={"T": (200.0, 1000.0), "P": (0.0, math.inf)},
        uncertainty="none: synthetic constants",
        data_provenance="tests/f7/group_reference.py",
        thread_safety="thread_safe",
        numerical_limitations=(),
    )
    description = MethodDescription(
        fluid_model=face.fluid_model,
        phase_models=tuple(PhaseModel(phase, ids) for phase in face.phase_models),
        vocabulary_version=VERSION,
        attributes_read=(),
        convention=CONVENTION,
        shifts=dict.fromkeys(ids, 0.0),
        bridges=(),
        native_convention=CONVENTION,
        boundary_records=(),
        entropy_shifts={},
        notices=(),
        entropy_refused={},
        anchors={},
    )
    provider = NativeProvider(face, capabilities, description)
    composition = Composition(w3.SUBSTREAM, NAME, "1.0.0", provider)
    return MaterialModel(lock, [composition], energy_scales(POLICY))


def medium_of(face: Callable[[], Any]) -> Medium:
    """What `tank_support.TankCase` and `method_runs.MethodRun` take, with a fresh `face()` for
    each model."""
    return Medium(GROUPS, MASSES, lambda: model_with(face()), face().phase_models, layout)
