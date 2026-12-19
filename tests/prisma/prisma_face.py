"""PRISMA-WO2's test face: registration 3.2's synthetic ideal gas composed with the production
isotherm model (`methods/isotherm.py`), so the flash cases' expectations hold independently of any
EOS (`docs/derivations/PrISMa-registration.md` §3.2, §3.4).

`IdealGasVapor` is a `split` VAPOR face over the gas components: ln φ = 0,
h̄_i = c_p,i (T − T°), s̄_i = c_p,i ln(T/T°) − R ln(x_i P/P°), v = RT/P, ρ = Σ x_i M_i / v, each
with its analytic T, P and n derivatives (the mixture is ideal, so ∂(N y)/∂n_i = ȳ_i for h and s).
`PrismaFace` puts it beside `LangmuirIast` through `AdsorbedMethod`, as `native.compose_native`
does for a composed method.
"""

from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Any, Literal

import numpy as np

from openflowsheet.methods.isotherm import AdsorbedMethod, IsothermParameters, LangmuirIast
from openflowsheet.methods.phase_model import Field, PhaseModelValues

type Array = np.ndarray[Any, np.dtype[np.float64]]

#: Registration 2: R, T°, P°.
R = 8.31446261815324
T0 = 298.15
P0 = 1e5


class IdealGasVapor:
    """Registration 3.2's ideal gas as a `split` VAPOR face (module docstring)."""

    def __init__(
        self, components: tuple[str, ...], cp: tuple[float, ...], molar_mass: tuple[float, ...]
    ) -> None:
        self._components = components
        self._cp = np.array(cp, dtype=float)
        self._mass = np.array(molar_mass, dtype=float)

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "split"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return ("VAPOR",)

    def ideal_gas(self, t: Array) -> tuple[Array, Array, Array]:
        """`isotherm.IdealGas` of every gas component: h, c_p, s at P° (datum 0 at T°)."""
        t = t[:, None]
        cp = np.broadcast_to(self._cp, t.shape[:1] + self._cp.shape).copy()
        return self._cp * (t - T0), cp, self._cp * np.log(t / T0)

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase != "VAPOR":
            raise ValueError(f"no phase model {phase}")
        t = np.asarray(temperature, dtype=float)
        p = np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, comps = n.shape
        total = n.sum(axis=1)
        x = n / total[:, None]
        h_ig, cp, s_ig = self.ideal_gas(t)
        with np.errstate(divide="ignore"):
            s_bar = s_ig - R * (np.log(x) + np.log(p / P0)[:, None])
        zero = np.zeros(points)
        heat_capacity = (x * cp).sum(axis=1)
        h = _molar(x, total, h_ig, heat_capacity, zero)
        s = _molar(x, total, s_bar, heat_capacity / t, -R / p)
        v = R * t / p
        v_field = Field(v[None], (R / p)[None], (-v / p)[None], np.zeros((1, points, comps)))
        rho = (x * self._mass).sum(axis=1) / v
        rho_n = (self._mass[None, :] - rho[:, None] * v[:, None]) / (total * v)[:, None]
        rho_field = Field(rho[None], (-rho / t)[None], (rho / p)[None], rho_n[None])
        flat = np.zeros((1, points, comps))
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=np.full((1, points), math.nan),
            ln_phi=Field(flat, flat, flat, np.zeros((1, points, comps, comps))),
            h=h,
            s=s,
            v=v_field,
            rho=rho_field,
        )


def _molar(x: Array, total: Array, bar: Array, d_t: Array, d_p: Array) -> Field:
    """y = Σ x_i ȳ_i with ∂y/∂n_i = (ȳ_i − y)/N (ideal mixture: Σ n_k ∂ȳ_k/∂n_i = 0)."""
    value = (x * bar).sum(axis=1)
    d_n = (bar - value[:, None]) / total[:, None]
    return Field(value[None], d_t[None], d_p[None], d_n[None])


class PrismaFace(AdsorbedMethod):
    """The ideal gas over `gas` beside one `langmuir-iast-v1` model (`parameters`), over the
    components `(*gas, parameters.sorbent)`."""

    def __init__(
        self,
        parameters: IsothermParameters,
        gas: tuple[str, ...],
        cp: tuple[float, ...],
        molar_mass: tuple[float, ...],
    ) -> None:
        components = (*gas, parameters.sorbent)
        vapor = IdealGasVapor(gas, cp, molar_mass)
        index = np.array([gas.index(a) for a in parameters.adsorbates])

        def adsorbate_ideal_gas(t: Array) -> tuple[Array, Array, Array]:
            h, c, s = vapor.ideal_gas(t)
            return h[:, index], c[:, index], s[:, index]

        isotherm = LangmuirIast(parameters, components, adsorbate_ideal_gas)
        super().__init__(components, vapor, (isotherm,))
        self.molar_masses = (*molar_mass, parameters.sorbent_molar_mass)

    def describe_method(self) -> SimpleNamespace:
        models = self.phase_model_supports()
        return SimpleNamespace(fluid_model=self.fluid_model, phase_models=models)
