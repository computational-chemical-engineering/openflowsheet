"""`transport.kinetic-gas-v1` (S-KG; X17 registration §1 decision 1, §4, §7): dilute-gas dynamic
viscosity μ, thermal conductivity λ and binary diffusivities Đ_ij of a VAPOR or FLUID phase of any
composition, NumPy, batched over N states.

**Forms** (registration §4, constants as printed there): Lucas μ_i with the polar factor F_P and
the quantum factor F_Q (Q from the parameter set, else 1); Chung λ_i = 3.75 Ψ R μ_i / M with
C_v = c_p^ig − R from the record's `cp_ig_poly4_theta`; Wilke's φ_ij for μ and, with the same
φ_ij (Mason-Saxena, ε = 1), for λ; the first-order Chapman-Enskog Đ_ij with Tee-Gotoh-Stewart σ
and ε/k and Neufeld's Ω^(1,1)*. Sums over components run in component order, one component at a
time, so a zero-fraction component adds exact zeros (A4) and no value depends on N.

**Inputs**: the component records (T_c, P_c, ω, M, `ideal_gas_cp`, formula) and the matched
parameter sets' `x17.critical_volume`, `x17.dipole_moment` (C m) and `x17.lucas_quantum_parameter`
(`parameters_from_records`). A state is (T, P, y), y the phase's mole fractions.

**Refusals** (§7), per item and state, the first that applies: the phase
(`transport_phase_unsupported`, every item); a missing record parameter
(`record_parameter_missing`, the first component in order, then the item's `REQUIRES` order); for
`mu` and `lambda` only, the first polar component whose Z_c = P_c V_c / (R T_c) exceeds 0.292, where
Lucas's F_P is not defined (`transport_out_of_domain(…, critical_compressibility, …)`, at every
fraction, review ruling 1); the reduced density ρ_r = P Σ y_i V_c,i / (R T) above `RHO_R_MAX`
(`transport_out_of_domain(…, reduced_density, …)`, every item); for `D_ms` only, the first pair
(i < j) whose T* lies outside [`TSTAR_MIN`, `TSTAR_MAX`] (`…, Tstar, …`). A refused state's value
is NaN, never a number.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.transport.results import Refusal, Served

__all__ = [
    "ITEMS",
    "PHASES",
    "REFUSAL_CODES",
    "REQUIRES",
    "RHO_R_MAX",
    "SOURCE_ID",
    "TSTAR_MAX",
    "TSTAR_MIN",
    "KineticGas",
    "KineticGasParameters",
    "Refusal",
    "Served",
    "parameters_from_records",
]

type Array = NDArray[np.float64]

SOURCE_ID: Final = "transport.kinetic-gas-v1"
#: The `vocab-v2` items served, in this order.
ITEMS: Final = ("mu", "lambda", "D_ms")
#: The phase families served; LIQUID and SOLID are refused.
PHASES: Final = ("VAPOR", "FLUID")
_FAMILIES: Final = frozenset({"VAPOR", "LIQUID", "FLUID", "SOLID"})
#: Registration §1 decision 1: the domain.
RHO_R_MAX: Final = 0.05
TSTAR_MIN: Final = 0.3
TSTAR_MAX: Final = 100.0
#: J/(mol K), J/K, 1/mol: exact in the 2019 SI.
R: Final = 8.31446261815324
K_B: Final = 1.380649e-23
N_A: Final = 6.02214076e23
#: 1 D = 1e-21/c C m exactly.
DEBYE: Final = 1e-21 / 299792458.0
_BAR: Final = 1e5
_ATM: Final = 101325.0
#: The c_p polynomial's temperature unit, K.
_TAU_UNIT: Final = 1000.0

CRITICAL_VOLUME: Final = "x17.critical_volume"
DIPOLE_MOMENT: Final = "x17.dipole_moment"
QUANTUM_PARAMETER: Final = "x17.lucas_quantum_parameter"
#: Registration §7: the formulas whose Lucas F_Q needs Q.
QUANTUM_FORMULAS: Final = frozenset({"H2", "D2", "He"})
_SCALARS: Final = (
    "critical_temperature",
    "critical_pressure",
    "acentric_factor",
    "molar_mass",
    CRITICAL_VOLUME,
    DIPOLE_MOMENT,
    QUANTUM_PARAMETER,
)
_COMMON: Final = ("critical_temperature", "critical_pressure", "molar_mass", CRITICAL_VOLUME)
#: The record parameters each item reads (Q only of a `QUANTUM_FORMULAS` component); V_c for ρ_r.
REQUIRES: Final[Mapping[str, tuple[str, ...]]] = {
    "mu": (*_COMMON, DIPOLE_MOMENT, QUANTUM_PARAMETER),
    "lambda": (*_COMMON, DIPOLE_MOMENT, QUANTUM_PARAMETER, "acentric_factor", "ideal_gas_cp"),
    "D_ms": (*_COMMON, "acentric_factor"),
}


#: The catalogued codes this source refuses with (registration §7).
REFUSAL_CODES: Final = (
    "transport_phase_unsupported",
    "record_parameter_missing",
    "transport_out_of_domain",
)


@dataclass(frozen=True, slots=True)
class KineticGasParameters:
    """The records' inputs, in component order; NaN where a record does not give one."""

    components: tuple[str, ...]
    #: Each `_SCALARS` name's column (SI: K, Pa, 1, kg/mol, m3/mol, C m, 1).
    columns: Mapping[str, tuple[float, ...]]
    #: b_0..b_4 of c_p/R = Σ_k b_k (T/1000 K)^k, per component.
    cp_coefficients: tuple[tuple[float, ...], ...]
    #: The `REQUIRES` names each component's records do not give.
    missing: tuple[frozenset[str], ...]


def parameters_from_records(
    components: Sequence[tuple[str, Mapping[str, Any]]],
    parameter_sets: Sequence[Mapping[str, Any]] = (),
    record_shas: Mapping[str, str] | None = None,
) -> KineticGasParameters:
    """The parameters of v2 component records ((id, record) in phase order) and the parameter sets
    matched to them (ADR 0061 D5: by InChIKey, or by record SHA through `record_shas`, id -> SHA).
    Raises `ValueError` for a parameter set stating one component's value twice."""
    extra = _matched(components, parameter_sets, record_shas or {})
    columns: dict[str, list[float]] = {name: [] for name in _SCALARS}
    cps: list[tuple[float, ...]] = []
    missing: list[frozenset[str]] = []
    for ident, record in components:
        found = _record_values(record) | extra.get(ident, {})
        for name, column in columns.items():
            column.append(found.get(name, math.nan))
        cp = _cp_coefficients(record)
        cps.append(cp if cp is not None else (math.nan,) * 5)
        needed = {*REQUIRES["lambda"]} - {QUANTUM_PARAMETER, "ideal_gas_cp"}
        if record.get("identifiers", {}).get("formula") in QUANTUM_FORMULAS:
            needed.add(QUANTUM_PARAMETER)
        absent = {name for name in needed if name not in found}
        missing.append(frozenset(absent | ({"ideal_gas_cp"} if cp is None else set())))
    return KineticGasParameters(
        components=tuple(ident for ident, _ in components),
        columns={name: tuple(column) for name, column in columns.items()},
        cp_coefficients=tuple(cps),
        missing=tuple(missing),
    )


def _record_values(record: Mapping[str, Any]) -> dict[str, float]:
    """The component record's scalar inputs it gives."""
    found = {
        entry["property"]: float(entry["value"])
        for entry in record.get("entries", ())
        if entry["property"] in _SCALARS and entry.get("form", "constant") == "constant"
    }
    mass = record.get("molar_mass")
    if isinstance(mass, Mapping):
        found["molar_mass"] = float(mass["value"])
    return found


def _cp_coefficients(record: Mapping[str, Any]) -> tuple[float, ...] | None:
    for entry in record.get("entries", ()):
        if entry["property"] == "ideal_gas_cp" and entry.get("form") == "cp_ig_poly4_theta":
            return tuple(float(entry["coefficients"][f"b{k}"]) for k in range(5))
    return None


def _matched(
    components: Sequence[tuple[str, Mapping[str, Any]]],
    parameter_sets: Sequence[Mapping[str, Any]],
    record_shas: Mapping[str, str],
) -> dict[str, dict[str, float]]:
    """The X17 entries of the parameter sets, by component id. A set's key matches every
    component whose InChIKey or record SHA its `match` names."""
    by_match: dict[tuple[str, str | None], list[str]] = {}
    for ident, record in components:
        inchikey = record.get("identifiers", {}).get("inchikey")
        by_match.setdefault(("inchikey", inchikey), []).append(ident)
        by_match.setdefault(("record", record_shas.get(ident)), []).append(ident)
    found: dict[str, dict[str, float]] = {}
    for record in parameter_sets:
        for ident, name, value in _set_values(record, by_match):
            row = found.setdefault(ident, {})
            if name in row:
                raise ValueError(f"{record['id']}: {name} of {ident} twice")
            row[name] = value
    return found


def _set_values(
    record: Mapping[str, Any], by_match: Mapping[tuple[str, str | None], list[str]]
) -> list[tuple[str, str, float]]:
    """(component id, name, value) of each one-index `_SCALARS` entry of a parameter set."""
    keys = {
        item["key"]: dict.fromkeys(
            ident for pair in item["match"].items() for ident in by_match.get(pair, ())
        )
        for item in record.get("components", ())
    }
    return [
        (ident, entry["property"], float(entry["value"]))
        for entry in record.get("entries", ())
        if entry["property"] in _SCALARS and len(entry["indices"]) == 1
        for ident in keys.get(entry["indices"][0], ())
    ]


class KineticGas:
    """S-KG over one component list (module docstring)."""

    def __init__(self, parameters: KineticGasParameters) -> None:
        self.parameters = parameters
        column = {name: np.array(values) for name, values in parameters.columns.items()}
        self._t_c = column["critical_temperature"]
        self._mass = column["molar_mass"]
        self._v_c = column[CRITICAL_VOLUME]
        self._q = column[QUANTUM_PARAMETER]
        self._cp = np.array(parameters.cp_coefficients).reshape(-1, 5)
        mass_g = self._mass * 1000.0
        p_bar = column["critical_pressure"] / _BAR
        self._xi = 0.176 * (self._t_c / (mass_g**3 * p_bar**4)) ** (1.0 / 6.0)
        self._inverse_mass_g = 1.0 / mass_g
        z_c = column["critical_pressure"] * self._v_c / (R * self._t_c)
        mu_r = 52.46 * (column[DIPOLE_MOMENT] / DEBYE) ** 2 * p_bar / self._t_c**2
        polar = mu_r >= 0.022
        #: Review ruling 1: F_P = 1 + 30.55 (0.292 - Z_c)^1.72 is not defined above 0.292; such a
        #: component refuses μ and λ (`_static`), so its base is 0 here, not a NaN with a warning.
        self._z_c = z_c
        self._fp_undefined = polar & ~(z_c <= 0.292)
        self._fp_base = 30.55 * np.where(polar & ~self._fp_undefined, 0.292 - z_c, 0.0) ** 1.72
        self._fp_scaled = mu_r >= 0.075
        omega = column["acentric_factor"]
        self._beta = 0.7862 - 0.7109 * omega + 1.3168 * omega**2
        p_atm = column["critical_pressure"] / _ATM
        self._sigma = (2.3551 - 0.0874 * omega) * (self._t_c / p_atm) ** (1.0 / 3.0) * 1e-10
        self._epsilon = (0.7915 + 0.1693 * omega) * self._t_c
        count = len(parameters.components)
        self.pairs: tuple[tuple[int, int], ...] = tuple(
            (i, j) for i in range(count) for j in range(i + 1, count)
        )

    # -- the pure components and the pairs --------------------------------------------------

    def pure(self, temperature: Array) -> tuple[Array, Array]:
        """(μ_i, λ_i) of each pure component at N temperatures, (N, C) each (§4 L and C)."""
        t = np.asarray(temperature, dtype=np.float64)[:, None]
        t_r = t / self._t_c
        f_p = 1.0 + self._fp_base * np.where(self._fp_scaled, np.abs(0.96 + 0.1 * (t_r - 0.7)), 1.0)
        d = t_r - 12.0
        quantum = (
            1.22 * self._q**0.15 * (1.0 + 0.00385 * (d**2) ** self._inverse_mass_g * np.sign(d))
        )
        f_q = np.where(np.isfinite(self._q), quantum, 1.0)
        bracket = (
            0.807 * t_r**0.618 - 0.357 * np.exp(-0.449 * t_r) + 0.340 * np.exp(-4.058 * t_r) + 0.018
        )
        mu = bracket * f_p * f_q / self._xi * 1e-7
        tau = t / _TAU_UNIT
        cp_over_r = np.zeros_like(t_r)
        for k in range(5):
            cp_over_r = cp_over_r + self._cp[:, k] * tau**k
        alpha = cp_over_r - 1.0 - 1.5
        z = 2.0 + 10.5 * t_r**2
        psi = 1.0 + alpha * (0.215 + 0.28288 * alpha - 1.061 * self._beta + 0.26665 * z) / (
            0.6366 + self._beta * z + 1.061 * alpha * self._beta
        )
        return mu, 3.75 * psi * R * mu / self._mass

    def diffusivities(self, temperature: Array, pressure: Array) -> tuple[Array, Array]:
        """(Đ_ij, T*_ij) of each pair (i < j, `pairs` order) at N states, (N, pairs) each (§4 D)."""
        t = np.asarray(temperature, dtype=np.float64)
        p = np.asarray(pressure, dtype=np.float64)
        d = np.empty((t.shape[0], len(self.pairs)))
        t_star = np.empty_like(d)
        for column, (i, j) in enumerate(self.pairs):
            sigma = (self._sigma[i] + self._sigma[j]) / 2.0
            epsilon = math.sqrt(self._epsilon[i] * self._epsilon[j])
            reduced = self._mass[i] * self._mass[j] / ((self._mass[i] + self._mass[j]) * N_A)
            ts = t / epsilon
            omega_d = (
                1.06036 / ts**0.15610
                + 0.19300 / np.exp(0.47635 * ts)
                + 1.03587 / np.exp(1.52996 * ts)
                + 1.76474 / np.exp(3.89411 * ts)
            )
            d[:, column] = (
                3.0
                / 16.0
                * np.sqrt(2.0 * math.pi * (K_B * t) ** 3 / reduced)
                / (p * math.pi * sigma**2 * omega_d)
            )
            t_star[:, column] = ts
        return d, t_star

    def reduced_density(self, temperature: Array, pressure: Array, fractions: Array) -> Array:
        """ρ_r = P Σ y_i V_c,i / (R T) at N states (the domain's variable)."""
        y = np.asarray(fractions, dtype=np.float64)
        volume = np.zeros(y.shape[0])
        for i in range(y.shape[1]):
            volume = volume + y[:, i] * self._v_c[i]
        result: Array = np.asarray(pressure, dtype=np.float64) * volume / (R * temperature)
        return result

    # -- the items --------------------------------------------------------------------------

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, fractions: Array
    ) -> dict[str, Served]:
        """`ITEMS` of a `phase` phase at N states (T (N,), P (N,), y (N, C)), each `Served`."""
        t, p, y = self._states(phase, temperature, pressure, fractions)
        static = {item: self._static(item, phase) for item in ITEMS}
        if all(code is not None for code in static.values()):
            return {item: self._refused(item, t.shape[0], static[item]) for item in ITEMS}
        rho_r = self.reduced_density(t, p, y)
        dense = _per_state(~(rho_r <= RHO_R_MAX), lambda n: _dense(float(rho_r[n])))
        mu_i, lambda_i = self.pure(t)
        denominators = _wilke(y, mu_i, self._mass)
        d, t_star = self.diffusivities(t, p)
        outside = np.any(~((t_star >= TSTAR_MIN) & (t_star <= TSTAR_MAX)), axis=1)
        wide = _per_state(np.asarray(outside), lambda n: _t_star_refusal(t_star[n]))
        values = {
            "mu": _mixed(y, mu_i, denominators),
            "lambda": _mixed(y, lambda_i, denominators),
            "D_ms": d,
        }
        wide = [a or b for a, b in zip(dense, wide, strict=True)]
        return {
            item: _masked(values[item], tuple(wide if item == "D_ms" else dense))
            if static[item] is None
            else self._refused(item, t.shape[0], static[item])
            for item in ITEMS
        }

    def _states(
        self, phase: str, temperature: Array, pressure: Array, fractions: Array
    ) -> tuple[Array, Array, Array]:
        """The states as float64 arrays; `ValueError` for an unknown family or off shapes."""
        t = np.asarray(temperature, dtype=np.float64)
        p = np.asarray(pressure, dtype=np.float64)
        y = np.asarray(fractions, dtype=np.float64)
        if phase not in _FAMILIES:
            raise ValueError(f"{SOURCE_ID}: no phase family {phase!r}")
        if y.shape != (t.shape[0], len(self.parameters.components)) or p.shape != t.shape:
            raise ValueError(f"{SOURCE_ID}: states of shapes {t.shape}, {p.shape}, {y.shape}")
        return t, p, y

    def _static(self, item: str, phase: str) -> Refusal | None:
        """The refusal of `item` at every state of a `phase` phase, if any."""
        if phase not in PHASES:
            return Refusal("transport_phase_unsupported", {"source": SOURCE_ID, "family": phase})
        for ident, absent in zip(self.parameters.components, self.parameters.missing, strict=True):
            for name in REQUIRES[item]:
                if name in absent:
                    return Refusal(
                        "record_parameter_missing",
                        {"source": SOURCE_ID, "component": ident, "id": name},
                    )
        if item != "D_ms":
            for k in np.flatnonzero(self._fp_undefined)[:1]:
                return _out_of_domain("critical_compressibility", float(self._z_c[k]), 0.292)
        return None

    def _refused(self, item: str, count: int, code: Refusal | None) -> Served:
        width = (len(self.pairs),) if item == "D_ms" else ()
        return Served(np.full((count, *width), np.nan), (code,) * count)


def _wilke(y: Array, mu: Array, mass: Array) -> Array:
    """d_i = Σ_j y_j φ_ij at N states, (N, C) (§4 W), summed in component order."""
    count = y.shape[1]
    denominators = np.empty_like(y)
    for i in range(count):
        total = np.zeros(y.shape[0])
        for j in range(count):
            phi = (
                1.0 + np.sqrt(mu[:, i] / mu[:, j]) * (mass[j] / mass[i]) ** 0.25
            ) ** 2 / math.sqrt(8.0 * (1.0 + mass[i] / mass[j]))
            total = total + y[:, j] * phi
        denominators[:, i] = total
    return denominators


def _mixed(y: Array, values: Array, denominators: Array) -> Array:
    """Σ_i y_i X_i / d_i at N states, summed in component order."""
    total: Array = np.zeros(y.shape[0])
    for i in range(y.shape[1]):
        total = total + y[:, i] * values[:, i] / denominators[:, i]
    return total


def _per_state(mask: NDArray[np.bool_], refusal: Callable[[int], Refusal]) -> list[Refusal | None]:
    """The refusal of each state: `refusal(n)` where `mask` holds, else None."""
    found: list[Refusal | None] = [None] * mask.shape[0]
    for n in np.flatnonzero(mask):
        found[n] = refusal(int(n))
    return found


def _dense(rho_r: float) -> Refusal:
    return _out_of_domain("reduced_density", rho_r, RHO_R_MAX)


def _t_star_refusal(row: Array) -> Refusal:
    """The first pair's T* outside [TSTAR_MIN, TSTAR_MAX] (a NaN T* reads as above it)."""
    for value in row:
        if value < TSTAR_MIN:
            return _out_of_domain("Tstar", float(value), TSTAR_MIN)
        if not value <= TSTAR_MAX:
            return _out_of_domain("Tstar", float(value), TSTAR_MAX)
    raise AssertionError("no T* outside the range")


def _out_of_domain(variable: str, value: float, bound: float) -> Refusal:
    return Refusal(
        "transport_out_of_domain",
        {"source": SOURCE_ID, "variable": variable, "value": repr(value), "bound": repr(bound)},
    )


def _masked(values: Array, refusals: tuple[Refusal | None, ...]) -> Served:
    refused = np.array([code is not None for code in refusals], dtype=bool)
    shape = (-1,) + (1,) * (values.ndim - 1)
    return Served(np.where(refused.reshape(shape), np.nan, values), refusals)
