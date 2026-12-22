"""Test-only phase models on the face (F5-W1; registration X08 §2): MG, SL, SYN-001, Q4.A10.

Each class speaks `methods.phase_model.PhaseModelEvaluator` (`split`, R = 1, character NaN) and
declares what ADR 0064 D2's trial set reads beside the face (DECISION F5-W1-2):

- `saturation_pressures(T)` (MG): K = Psat/P for the Wilson generators;
- `composition_free_k` (SYN-001, SL): every fluid phase model's ln φ is composition-free, so the
  method's two-phase test is exhaustive (Q5.R4 `exact`) and K = φ^L/φ^V comes from the face;
- a pure solid as the phase model `SOLID(<component>)` (SL, Q5.A2), evaluated at that component.

**MG** (X08 §2): VAPOR ideal gas; LIQUID ideal solution × γ, g^E/RT = A x_A x_B;
ln f_c^L = ln x_c + ln γ_c + ln P_r + (L_c/R)(1/T_b,c − 1/T) + v_c(P − P_r)/(RT); h_c^V =
c_p,c(T − T°); h^L = Σ x_c[c_p,c(T − T°) − L_c + v_c(P − P_r)]; v^V = RT/P, v^L = Σ x_c v_c.
The entropy is s = (h − g)/T with g = Σ x_c μ_c, μ_c = c_p,c(T − T°) − T c_p,c ln(T/T°) +
RT(ln f_c − ln P°), the ideal gas at (T°, P°) the datum of h and s (X08 §2: anchor `ig`).

**SYN-001** on the face: MG's form with A = 0 and SYN-001's constants (`thermo/syn001.py`), so
ln K_i = ln φ_i^L is SYN-001's composition-free K (`docs/derivations/SYN-001.md`). Its h and s
take MG's ideal-gas datum, not `SYN-001-ref-v1`: only ln φ is read (Q5.A1).

**SL** (X08 §2, Q5.A2): LIQUID ideal (ln φ = 0 on the pure-liquid basis f = xP); the pure solid
k has ln φ_k^S = ln x_k,sat = −(Δh_fus/R)(1/T − 1/T_m), so tm_S = ln x_k,sat − ln x_k. Its h, s,
v and ρ are not registered (Q8.A5 and Q5.A2 read ln φ only) and are NaN.

**Ice-water** (Q8.A3; F5-W2d, DECISION F5-W2d-3; the ruling registers no constants): SL's form at
one component W, LIQUID and `SOLID(W)`, T_m = 273.15 K, Δh_fus = 6010 J/mol, M = 0.018015 kg/mol;
h_L = c_p (T − T°), c_p = 75.3 J/(mol K), and h_ice = h_L − Δh_fus at every T (Δc_p = 0, the
same model as ln φ_ice = −(Δh_fus/R)(1/T − 1/T_m)). s, v and ρ are not registered (NaN).

**Q4.A10** (F5-W2a5; Q4.R8): `single`, the ideal gas as the fluid model `FLUID` (ln φ = 0,
v = RT/P, Π = 1: vapour-like) and a confined pure-water liquid `FLUID(water)` with support
{water}: f_w = P_sat(T), ln P_sat = ln 101 325 − (40 650/R)(1/T − 1/373.15), R = 8.314 462 618
(the ruling's), so ln φ_w = ln P_sat − ln P; ln φ outside the support is NaN. Its v is a nominal
1.8e-5 m³/mol (Π = 10: liquid-like), read only by the order key and ρ (f_w has no Poynting term,
so the thermodynamic v is 0); h and s are not registered (Q4.A10 reads ln φ) and are NaN. The
ideal gas's ln φ is composition-free, so the method declares `composition_free_k`. `supports`
declares the water model's support (`unconfined=True`: {water, N2}, Q4.A10's mutation control);
`exclusive` is D6's `confined_exclusive` declaration (E-F5-8; absent by default).

**Langmuir** (Q8.A7; F5-W2d2, synthetic, DECISION F5-W2d2-3): `split`, the ideal gas as `VAPOR`
with support {CO2} (ln φ = 0; the sorbent is confined) and the adsorbed phase
`SOLID(model=langmuir-co2)` with support {CO2, sorbent}. With Q = M_s q_max sites per mol of
sorbent and θ = n_CO2/(Q n_s), the lattice-gas Gibbs energy G/RT = n_CO2 ln(1/K) + Q n_s [θ ln θ +
(1 − θ) ln(1 − θ)] gives ln f_CO2 = ln(θ/(1 − θ)) − ln K (Pa: the inverted Langmuir form, so the
gas's f = p closes q = q_max K p/(1 + K p)) and, Gibbs-Duhem consistent, ln f_s = Q ln(1 − θ);
ln φ_i = ln f_i − ln x_i − ln P. q_max = 5 mol/kg, K = 1e-5 1/Pa (the ruling's), M_s = 0.125 kg/mol
(16 mol is 2 kg exactly). No T dependence; the root is absent at θ ≥ 1; h, s, v, ρ are not
registered (NaN).
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.description import PhaseModel
from openflowsheet.methods.phase_model import Field, PhaseModelValues

type Array = NDArray[np.float64]

R: Final = 8.31446261815324
T_STD: Final = 298.15
P_STD: Final = 1e5

#: X08 §2 MG (`reference.json` `inputs.MG`; float equality pinned by the tests).
MG_COMPONENTS: Final = ("MA", "MB")
MG_M: Final = (0.08, 0.12)
MG_CP: Final = (100.0, 140.0)
MG_L: Final = (28000.0, 32000.0)
MG_TB: Final = (340.0, 360.0)
MG_VL: Final = (1.2e-4, 1.0e-4)
MG_A: Final = 2.4
MG_PR: Final = 1e5

#: X08 §2 SL (`inputs.SL`).
SL_COMPONENTS: Final = ("SW", "S")
SL_DH_FUS: Final = 20000.0
SL_TM: Final = 350.0

#: SYN-001's constants (`thermo/syn001.py`; P_r = 1e5 Pa).
SYN_COMPONENTS: Final = ("A", "B", "C")
SYN_TB: Final = (320.0, 360.0, 400.0)
SYN_L: Final = (25000.0, 30000.0, 35000.0)
SYN_VL: Final = (1e-4, 1e-4, 1e-4)
SYN_CP: Final = (100.0, 100.0, 100.0)


def _field(value: Array, d_t: Array, d_p: Array, d_n: Array) -> Field:
    return Field(value[None], d_t[None], d_p[None], d_n[None])


class ActivityMethod:
    """MG's form (module docstring): `split`, phase models VAPOR and LIQUID."""

    def __init__(
        self,
        components: tuple[str, ...],
        molar_mass: tuple[float, ...],
        cp: tuple[float, ...],
        latent: tuple[float, ...],
        boiling: tuple[float, ...],
        liquid_volume: tuple[float, ...],
        margules: float,
        reference_pressure: float,
        *,
        declares: Literal["psat", "composition_free_k"],
        phase_models: tuple[str, ...] = ("VAPOR", "LIQUID"),
        poynting: bool = True,
    ) -> None:
        if margules != 0.0 and len(components) != 2:
            raise ValueError("the Margules term is binary")
        self._components = components
        self._m = np.array(molar_mass)
        self._cp = np.array(cp)
        self._l = np.array(latent)
        self._tb = np.array(boiling)
        self._vl = np.array(liquid_volume)
        # the liquid's Poynting volume: v_c, or 0 for X08.A10's mutation (h^L loses v_c(P − P_r)
        # with it, Gibbs-Helmholtz); v^L stays Σ x_c v_c
        self._vp = self._vl if poynting else np.zeros_like(self._vl)
        self._a = margules
        self._pr = reference_pressure
        self._models = phase_models
        self.composition_free_k = declares == "composition_free_k"
        if declares == "psat":
            self.saturation_pressures = self._psat

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "split"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return self._models

    def _psat(self, temperature: float) -> Array:
        """Psat_c(T) = P_r exp((L_c/R)(1/T_b,c − 1/T)) (ln f^L of the pure liquid at P_r)."""
        out: Array = self._pr * np.exp((self._l / R) * (1.0 / self._tb - 1.0 / temperature))
        return out

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase not in self._models:
            raise ValueError(f"no phase model {phase}")
        t = np.asarray(temperature, dtype=float)[:, None]
        p = np.asarray(pressure, dtype=float)[:, None]
        n = np.asarray(n, dtype=float)
        total = n.sum(axis=1, keepdims=True)
        x = n / total
        points, comps = n.shape
        zero: Array = np.zeros((points, comps))
        if phase == "VAPOR":
            ln_phi, phi_t, phi_p = zero, zero, zero
            phi_n = np.zeros((points, comps, comps))
            h_c = self._cp * (t - T_STD)
            v = (R * t / p)[:, 0]
            v_t, v_p, v_n = (R / p)[:, 0], (-R * t / p**2)[:, 0], zero
        else:
            ln_phi = (
                np.log(self._pr / p)
                + (self._l / R) * (1.0 / self._tb - 1.0 / t)
                + self._vp * (p - self._pr) / (R * t)
            )
            phi_t = (self._l - self._vp * (p - self._pr)) / (R * t**2)
            phi_p = -1.0 / p + self._vp / (R * t)
            phi_n = np.zeros((points, comps, comps))
            if self._a != 0.0:
                xa, xb = x[:, 0], x[:, 1]
                ln_phi = ln_phi + self._a * np.stack([xb**2, xa**2], axis=1)
                scale = self._a / total[:, 0]
                phi_n[:, 0, 0] = -2.0 * scale * xb**2
                phi_n[:, 0, 1] = 2.0 * scale * xa * xb
                phi_n[:, 1, 0] = 2.0 * scale * xa * xb
                phi_n[:, 1, 1] = -2.0 * scale * xa**2
            h_c = self._cp * (t - T_STD) - self._l + self._vp * (p - self._pr)
            v = (x * self._vl).sum(axis=1)
            v_t, v_p = np.zeros(points), np.zeros(points)
            v_n = (self._vl - v[:, None]) / total
        h = (x * h_c).sum(axis=1)
        h_t = (x * self._cp).sum(axis=1)
        h_p = np.zeros(points) if phase == "VAPOR" else v
        h_n = (h_c - h[:, None]) / total
        with np.errstate(divide="ignore", invalid="ignore"):
            ln_f = np.log(x) + ln_phi + np.log(p)
            mu = (
                self._cp * (t - T_STD)
                - t * self._cp * np.log(t / T_STD)
                + R * t * (ln_f - np.log(P_STD))
            )
            g = np.where(x > 0.0, x * mu, 0.0).sum(axis=1)
            mu_t = -self._cp * np.log(t / T_STD) + R * (ln_f - np.log(P_STD)) + R * t * phi_t
            g_t = np.where(x > 0.0, x * mu_t, 0.0).sum(axis=1)
            g_p = (x * R * t * (1.0 / p + phi_p)).sum(axis=1)
            tt = t[:, 0]
            s = (h - g) / tt
            s_t = (h_t - g_t) / tt - s / tt
            s_p = (h_p - g_p) / tt
            s_n = ((h_c - h[:, None]) - (mu - g[:, None])) / (t * total)
        mass = (x * self._m).sum(axis=1)
        rho = mass / v
        rho_n = ((self._m - mass[:, None]) - rho[:, None] * v_n * total) / (v[:, None] * total)
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=np.full((1, points), np.nan),
            ln_phi=_field(ln_phi, phi_t, phi_p, phi_n),
            h=_field(h, h_t, h_p, h_n),
            s=_field(s, s_t, s_p, s_n),
            v=_field(v, v_t, v_p, v_n),
            rho=_field(rho, -rho * v_t / v, -rho * v_p / v, rho_n),
        )


class PureSolidMethod:
    """SL's form (module docstring): `split`, phase models LIQUID and `SOLID(<solid>)`."""

    composition_free_k: Final = True

    def __init__(
        self, components: tuple[str, ...], solid: str, dh_fus: float, melting: float
    ) -> None:
        self._components = components
        self._k = components.index(solid)
        self._solid = f"SOLID({solid})"
        self._dh = dh_fus
        self._tm = melting

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "split"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return ("LIQUID", self._solid)

    def ln_x_sat(self, temperature: float) -> float:
        return -(self._dh / R) * (1.0 / temperature - 1.0 / self._tm)

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase not in self.phase_models:
            raise ValueError(f"no phase model {phase}")
        t = np.asarray(temperature, dtype=float)
        points, comps = np.asarray(n).shape
        ln_phi = np.zeros((points, comps))
        phi_t = np.zeros((points, comps))
        if phase == self._solid:
            ln_phi[:] = np.nan
            phi_t[:] = np.nan
            ln_phi[:, self._k] = -(self._dh / R) * (1.0 / t - 1.0 / self._tm)
            phi_t[:, self._k] = (self._dh / R) / t**2
        zero = np.zeros((points, comps))
        nan = np.full((1, points), np.nan)
        unregistered = Field(nan, nan, nan, np.full((1, points, comps), np.nan))
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=np.full((1, points), np.nan),
            ln_phi=_field(ln_phi, phi_t, zero, np.zeros((points, comps, comps))),
            h=unregistered,
            s=unregistered,
            v=unregistered,
            rho=unregistered,
        )


#: Q8.A3's synthetic fusion model (DECISION F5-W2d-3; the ruling registers no constants).
IW_COMPONENTS: Final = ("W",)
IW_M: Final = (0.018015,)
IW_DH_FUS: Final = 6010.0
IW_TM: Final = 273.15
IW_CP: Final = 75.3


class IceWaterMethod(PureSolidMethod):
    """Q8.A3's ice-water face (module docstring): SL's form at one component W, with enthalpies
    h_L = c_p (T − T°) and h_ice = h_L − Δh_fus at every T (Δc_p = 0, so −RT² ∂(ln φ_ice)/∂T =
    h_ice − h_L: the enthalpy and the fugacity are one model). Entropy, v and ρ stay NaN."""

    def __init__(self) -> None:
        super().__init__(IW_COMPONENTS, "W", IW_DH_FUS, IW_TM)

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        values = super().evaluate(phase, temperature, pressure, n)
        t = np.asarray(temperature, dtype=float)
        points, comps = np.asarray(n).shape
        h = IW_CP * (t - T_STD) - (IW_DH_FUS if phase == self._solid else 0.0)
        zero = np.zeros(points)
        enthalpy = _field(h, np.full(points, IW_CP), zero, np.zeros((points, comps)))
        return replace(values, h=enthalpy)


#: Q4.A10's constants (foundation rulings Q4.A10; R as the ruling states it).
CW_COMPONENTS: Final = ("water", "N2")
CW_M: Final = (0.018015, 0.0280134)
CW_R: Final = 8.314462618
CW_L: Final = 40650.0
CW_TB: Final = 373.15
CW_PB: Final = 101325.0
CW_VL: Final = 1.8e-5


class ConfinedWaterMethod:
    """Q4.A10's method (module docstring): `single`, phase models `FLUID` and `FLUID(water)`."""

    composition_free_k: Final = True

    def __init__(self, *, unconfined: bool = False, exclusive: tuple[str, ...] = ()) -> None:
        self.supports = {"FLUID(water)": CW_COMPONENTS if unconfined else ("water",)}
        if exclusive:  # ADR 0064 D6 (E-F5-8, F5-W5): `confined_exclusive`
            self.confined_exclusive = exclusive

    @property
    def components(self) -> tuple[str, ...]:
        return CW_COMPONENTS

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "single"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return ("FLUID", "FLUID(water)")

    @staticmethod
    def ln_psat(temperature: float) -> float:
        """ln P_sat(T) (Pa), Q4.A10's closed form."""
        return float(np.log(CW_PB) - (CW_L / CW_R) * (1.0 / temperature - 1.0 / CW_TB))

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase not in self.phase_models:
            raise ValueError(f"no phase model {phase}")
        t = np.asarray(temperature, dtype=float)
        p = np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, comps = n.shape
        x = n / n.sum(axis=1, keepdims=True)
        ln_phi = np.zeros((points, comps))
        phi_t = np.zeros((points, comps))
        phi_p = np.zeros((points, comps))
        phi_n = np.zeros((points, comps, comps))
        if phase == "FLUID":
            v, v_t, v_p = R * t / p, R / p, -R * t / p**2
            character = 1.0
        else:
            ln_phi[:] = phi_t[:] = phi_p[:] = np.nan
            phi_n[:, 1, :] = np.nan
            phi_n[:, :, 1] = np.nan
            ln_phi[:, 0] = np.log(CW_PB) - (CW_L / CW_R) * (1.0 / t - 1.0 / CW_TB) - np.log(p)
            phi_t[:, 0] = (CW_L / CW_R) / t**2
            phi_p[:, 0] = -1.0 / p
            v, v_t, v_p = np.full(points, CW_VL), np.zeros(points), np.zeros(points)
            character = 10.0
        v_n = np.zeros((points, comps))
        mass = (x * np.array(CW_M)).sum(axis=1)
        rho = mass / v
        rho_n = (np.array(CW_M)[None, :] - mass[:, None]) / (v[:, None] * n.sum(axis=1)[:, None])
        nan = np.full((1, points), np.nan)
        unregistered = Field(nan, nan, nan, np.full((1, points, comps), np.nan))
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=np.full((1, points), character),
            ln_phi=_field(ln_phi, phi_t, phi_p, phi_n),
            h=unregistered,
            s=unregistered,
            v=_field(v, v_t, v_p, v_n),
            rho=_field(rho, -rho * v_t / v, -rho * v_p / v, rho_n),
        )


#: Q8.A7's synthetic Langmuir isotherm (the ruling's q_max, K; DECISION F5-W2d2-3 for the rest).
LG_COMPONENTS: Final = ("CO2", "sorbent")
LG_M: Final = (0.0440095, 0.125)
LG_Q_MAX: Final = 5.0
LG_K: Final = 1e-5
LG_SOLID: Final = "SOLID(model=langmuir-co2)"


class LangmuirMethod:
    """Q8.A7's adsorption face (module docstring): `split`, `VAPOR` and `SOLID(model=...)`."""

    composition_free_k: Final = True

    def __init__(self) -> None:
        self.supports = {"VAPOR": ("CO2",), LG_SOLID: LG_COMPONENTS}

    @property
    def components(self) -> tuple[str, ...]:
        return LG_COMPONENTS

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "split"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return ("VAPOR", LG_SOLID)

    def describe_method(self) -> SimpleNamespace:
        """The two fields `labels.candidates_of` and `labels.confined_components` read."""
        models = tuple(PhaseModel(m, self.supports[m]) for m in self.phase_models)
        return SimpleNamespace(fluid_model="split", phase_models=models)

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase not in self.phase_models:
            raise ValueError(f"no phase model {phase}")
        p = np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, comps = n.shape
        ln_phi = np.zeros((points, comps))
        phi_p = np.zeros((points, comps))
        phi_n = np.zeros((points, comps, comps))
        present = np.ones((1, points), dtype=bool)
        if phase == "VAPOR":
            ln_phi[:, 1] = phi_p[:, 1] = np.nan
            phi_n[:, 1, :] = phi_n[:, :, 1] = np.nan
        else:
            sites = LG_M[1] * LG_Q_MAX
            n_c, n_s = n[:, 0], n[:, 1]
            total = n_c + n_s
            theta = n_c / (sites * n_s)
            present[0] = (n_c > 0.0) & (n_s > 0.0) & (theta < 1.0)
            with np.errstate(divide="ignore", invalid="ignore"):
                ln_f_c = np.log(theta) - np.log1p(-theta) - np.log(LG_K)
                ln_f_s = sites * np.log1p(-theta)
                ln_phi[:, 0] = ln_f_c - np.log(n_c / total) - np.log(p)
                ln_phi[:, 1] = ln_f_s - np.log(n_s / total) - np.log(p)
                phi_p[:] = (-1.0 / p)[:, None]
                empty = 1.0 / ((1.0 - theta) * n_s)
                phi_n[:, 0, 0] = theta / ((1.0 - theta) * n_c) + 1.0 / total
                phi_n[:, 0, 1] = phi_n[:, 1, 0] = -empty + 1.0 / total
                phi_n[:, 1, 1] = sites * theta * empty - 1.0 / n_s + 1.0 / total
        nan = np.full((1, points), np.nan)
        unregistered = Field(nan, nan, nan, np.full((1, points, comps), np.nan))
        return PhaseModelValues(
            phase=phase,
            present=present,
            character=np.full((1, points), np.nan),
            ln_phi=_field(ln_phi, np.zeros((points, comps)), phi_p, phi_n),
            h=unregistered,
            s=unregistered,
            v=unregistered,
            rho=unregistered,
        )


def langmuir() -> LangmuirMethod:
    """Q8.A7's synthetic Langmuir face (DECISION F5-W2d2-3)."""
    return LangmuirMethod()


def mg(
    margules: float = MG_A,
    phase_models: tuple[str, ...] = ("VAPOR", "LIQUID"),
    *,
    poynting: bool = True,
) -> ActivityMethod:
    """X08's MG (`margules` and `phase_models` changed only by Q5.A6's liquid fixture,
    `poynting` only by X08.A10's mutation)."""
    return ActivityMethod(
        MG_COMPONENTS, MG_M, MG_CP, MG_L, MG_TB, MG_VL, margules, MG_PR,
        declares="psat", phase_models=phase_models, poynting=poynting,
    )  # fmt: skip


def syn001() -> ActivityMethod:
    """SYN-001 on the face (module docstring); molar masses are unused and set to 0.1 kg/mol."""
    return ActivityMethod(
        SYN_COMPONENTS, (0.1, 0.1, 0.1), SYN_CP, SYN_L, SYN_TB, SYN_VL, 0.0, 1e5,
        declares="composition_free_k",
    )  # fmt: skip


def ice_water() -> IceWaterMethod:
    """Q8.A3's synthetic ice-water face (DECISION F5-W2d-3)."""
    return IceWaterMethod()


def sl(
    components: tuple[str, ...] = SL_COMPONENTS,
    solid: str = "S",
    dh_fus: float = SL_DH_FUS,
    melting: float = SL_TM,
) -> PureSolidMethod:
    """X08's SL (other constants: Q5.A2's synthetic fixture)."""
    return PureSolidMethod(components, solid, dh_fus, melting)
