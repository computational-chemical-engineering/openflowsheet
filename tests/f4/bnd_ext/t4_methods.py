"""Test-only property methods of the extension namespace `t4` (F4-BND design note §6, D7).

`t4.ig-v1` is the ideal-gas form of `cubic.pr-v1`'s native face on the same records: one root
Z = 1 in slot 0 (branch 2, slots 1 and 2 NaN, as `CubicPR` lays out a lone vapour-like root),
h = Σ x_i h_i^ig(T) and s = Σ x_i s_i^ig(T) − R ln(P/P°) − R Σ x_i ln x_i (`CubicPR.ideal_gas`,
the mixing term by `CubicPR`'s convention, nothing at n_j = +0.0), so c_p = Σ x_i c_p,i^ig;
ln φ_i = 0, v = R T/P, ρ = M/v; every derivative analytic (∂/∂n at fixed T, P and the other
amounts, as `CubicPR._split` projects it). Π (Venkatarathnam and Oellrich) of an ideal gas is
exactly 1: vapour-like (`LIQUID_LIKE_ABOVE` is a strict bound). Its anchors are `CubicAnchors`'
under its own id. Served to tests as an extension package (`bnd_support.registry`).

`t4.m1-v1` and `t4.m2-v1` (D8, Q2.A9 (a)'s run half) are the same face with other anchors on the
synthetic X (`bnd_support.x_record`): m1 evaluates X only in `l`, at the face's ideal-gas (h, s)
at T° (exactly (0.0, 0.0) by the native datum); m2 in `l` (−4.0e4, −100.0) and `ig` (0.0, 0.0)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.convention import P_STD, AnchorValue
from openflowsheet.methods.cubic_pr import (
    PHASE,
    ROOTS,
    CubicAnchors,
    CubicPR,
    NativeMethod,
    R,
    adsorbed_face,
    parameters_from_records,
)
from openflowsheet.methods.phase_model import Field, PhaseModelValues

Array = NDArray[np.float64]

IG_ID: Final = "t4.ig-v1"
M1_ID: Final = "t4.m1-v1"
M2_ID: Final = "t4.m2-v1"


def _sum(a: Array, b: Array) -> Array:
    """Σ_k a[..., k] b[..., k] in component order (as `cubic_pr._dot`)."""
    total: Array = a[..., 0] * b[..., 0]
    for k in range(1, a.shape[-1]):
        total = total + a[..., k] * b[..., k]
    return total


def _rooted(value: Array, d_t: NDArray[Any], d_p: NDArray[Any], d_n: Array) -> Field:
    """The one root in slot 0, NaN in slots 1 and 2 (root axis first)."""

    def stack(part: NDArray[Any]) -> Array:
        out = np.full((ROOTS, *part.shape), np.nan)
        out[0] = part
        return out

    return Field(stack(value), stack(d_t), stack(d_p), stack(d_n))


class IdealGasFace(CubicPR):
    """`CubicPR` with its FLUID phase model replaced by the ideal gas (module docstring)."""

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase != PHASE:
            raise ValueError(f"{IG_ID} has the one phase model {PHASE}, not {phase}")
        temperature = np.asarray(temperature, dtype=float)
        pressure = np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, comps = n.shape
        total = _sum(n, np.ones_like(n))
        x = n / total[:, None]
        h_i, cp_i, s_i = self.ideal_gas(temperature)
        h = _sum(x, h_i)
        cp = _sum(x, cp_i)
        d_s: Array = cp / temperature
        with np.errstate(divide="ignore", invalid="ignore"):
            x_ln_x = np.where(x > 0.0, x * np.log(np.where(x > 0.0, x, 1.0)), 0.0)
            ln_x = np.log(x)
        mix = _sum(x_ln_x, np.ones_like(x))
        mix_n = -R * (ln_x - mix[:, None]) / total[:, None]
        mix_n[(n == 0.0) & ~np.signbit(n)] = 0.0
        s_ig = _sum(x, s_i)
        s: Array = s_ig - R * np.log(pressure / P_STD) - R * mix
        v: Array = R * temperature / pressure
        mass = _sum(x, np.broadcast_to(np.array(self.molar_masses), x.shape))
        rho = mass / v
        zero_c = np.zeros((points, comps))
        fields = {
            "h": _rooted(h, cp, np.zeros(points), (h_i - h[:, None]) / total[:, None]),
            "s": _rooted(
                s,
                d_s,
                -R / pressure,
                (s_i - s_ig[:, None]) / total[:, None] + mix_n,
            ),
            "v": _rooted(v, R / pressure, -v / pressure, zero_c),
            "rho": _rooted(
                rho,
                -rho / temperature,
                rho / pressure,
                (np.array(self.molar_masses)[None, :] - mass[:, None])
                / total[:, None]
                / v[:, None],
            ),
            "ln_phi": _rooted(zero_c, zero_c, zero_c, np.zeros((points, comps, comps))),
        }
        present = np.zeros((ROOTS, points), dtype=bool)
        present[0] = True
        character = np.full((ROOTS, points), np.nan)
        character[0] = 1.0
        branch = np.full((ROOTS, points), -1, dtype=np.int8)
        branch[0] = 2
        return PhaseModelValues(
            phase=PHASE,
            present=present,
            character=character,
            ln_phi=fields["ln_phi"],
            h=fields["h"],
            s=fields["s"],
            v=fields["v"],
            rho=fields["rho"],
            branch=branch,
        )


@dataclass(frozen=True, slots=True)
class IgAnchors(CubicAnchors):
    """`CubicAnchors` under `t4.ig-v1`'s id (the same ig integral, the same records)."""

    @property
    def method(self) -> str:
        return IG_ID


METHOD: Final = NativeMethod(IG_ID, parameters_from_records, IdealGasFace, IgAnchors, adsorbed_face)


@dataclass(frozen=True, slots=True)
class M1Anchors(CubicAnchors):
    """m1: X anchored in `l` only, at the face's ideal-gas (h, s) at T° (module docstring)."""

    @property
    def method(self) -> str:
        return M1_ID

    def phases(self, component: str) -> tuple[str, ...]:
        return ("l",)

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        if phase != "l":
            return f"anchor_phase_unsupported: {M1_ID} evaluates only l at the anchor"
        return CubicAnchors.evaluate(self, component, "ig")


@dataclass(frozen=True, slots=True)
class M2Anchors(CubicAnchors):
    """m2: X in `l` at (−4.0e4, −100.0) and in `ig` at the face's (0.0, 0.0) (module docstring)."""

    @property
    def method(self) -> str:
        return M2_ID

    def phases(self, component: str) -> tuple[str, ...]:
        return ("l", "ig")

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        if phase == "l":
            return AnchorValue(-4.0e4, -100.0)
        return CubicAnchors.evaluate(self, component, phase)


METHOD_M1: Final = NativeMethod(
    M1_ID, parameters_from_records, IdealGasFace, M1Anchors, adsorbed_face
)
METHOD_M2: Final = NativeMethod(
    M2_ID, parameters_from_records, IdealGasFace, M2Anchors, adsorbed_face
)
