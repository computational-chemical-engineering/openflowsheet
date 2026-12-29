"""`cubic.pr-v1` (ADR 0063 D2, D7; F4-WO5): Peng-Robinson re-implemented, `single` (FLUID).

**Constants** (registration X08 §2 and finding F1's default, the legacy `pr_c1`'s,
`thermo/pr_c1.py:203-206, 285`): R = 8.31446261815324 J/(mol K), Ω_a = 0.45724, Ω_b = 0.07780,
κ = 0.37464 + 1.54226 ω − 0.26992 ω² for every ω (1976), a_i = Ω_a R² T_c² / P_c ·
(1 + κ(1 − √(T/T_c)))², b_i = Ω_b R T_c / P_c; van der Waals one-fluid mixing a = Σ Σ x_i x_j
(1 − k_ij) √a_i √a_j, b = Σ x_i b_i. Ideal gas (F2's default, m01's form): c_p/R = Σ_k b_k
(T/1000 K)^k, k = 0..4.

**Native datum** (D4 step 2, `ig` "separate by construction"): h = 0 and s = 0 for each pure
component's ideal gas at (T°, P°) = (`convention.T_STD`, `convention.P_STD`), so the anchor is
the ideal-gas c_p integral and never a root. The method has no native convention of its own: it
composes on `ELEMENTAL-ref-v1` only, with D4's shifts (DECISION F4-WO5-3).

**Roots** (D7: closed form): the cubic Z³ − (1 − B) Z² + (A − 3B² − 2B) Z − (AB − B² − B³) = 0
by the trigonometric form when it has three real roots, Cardano's otherwise, each root then
polished by two Newton steps on the cubic; the face's FLUID model reports every real root with
Z > B, ascending (R = 3; absent slots NaN), with Venkatarathnam and Oellrich's Π (q* = 1).
Each present root declares its density branch (`PhaseModelValues.branch`, rulings §12): at three
roots the index; a lone root continues the top branch (2) when Z > (1 − B)/3, the cubic's
inflection, otherwise the bottom branch (0).

**Derivatives are analytic** (forward mode, `_Dual`): every intermediate carries its gradient in
(T, P, x_1..x_C) with x unconstrained; the root's by the implicit function theorem on the
cubic; n-derivatives are the x-derivatives projected onto the simplex,
∂X/∂n_j = (∂X/∂x_j − Σ_k x_k ∂X/∂x_k)/n_tot. The ideal-mixing entropy −R Σ x ln x is added
outside the dual (0 ln 0 = 0; its ∂/∂n_j = −R(ln x_j − Σ x_k ln x_k)/n_tot, +inf as x_j -> 0;
at n_j = +0.0 exactly it contributes 0 to column j, W3-round1-rulings §6).

Evaluation is vectorised NumPy over the N points (D7, E-F4-7).

**With an isotherm set** (PrISMa registration 14.1): `adsorbed_face` puts the FLUID face over the
fluid components beside one `langmuir-iast-v1` model (`methods/isotherm.py`), whose adsorbates take
h_ig, c_p and s_ig from this face's ideal gas.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.convention import P_STD, T_STD, AnchorValue
from openflowsheet.methods.isotherm import AdsorbedMethod, IsothermParameters, LangmuirIast
from openflowsheet.methods.phase_model import Field, PhaseModelValues

__all__ = [
    "KAPPA",
    "METHOD",
    "METHOD_ID",
    "OMEGA_A",
    "OMEGA_B",
    "PHASE",
    "R",
    "CubicAnchors",
    "CubicParameters",
    "CubicPR",
    "NativeMethod",
    "adsorbed_face",
    "cubic_roots",
    "parameters_from_records",
]

type Array = NDArray[np.float64]

METHOD_ID: Final = "cubic.pr-v1"
#: The one phase model of a `single` method.
PHASE: Final = "FLUID"
#: J/(mol K), exact in the 2019 SI.
R: Final = 8.31446261815324
#: Peng and Robinson (1976), as rounded there.
OMEGA_A: Final = 0.45724
OMEGA_B: Final = 0.07780
KAPPA: Final = (0.37464, 1.54226, 0.26992)
#: The most real roots a cubic has.
ROOTS: Final = 3
_SQRT2: Final = math.sqrt(2.0)
_D1: Final = 1.0 + _SQRT2
_D2: Final = 1.0 - _SQRT2
#: The c_p polynomial's temperature unit, K.
_TAU_UNIT: Final = 1000.0


@dataclass(frozen=True, slots=True)
class CubicParameters:
    """The records' inputs, in component order."""

    components: tuple[str, ...]
    critical_temperature: tuple[float, ...]
    critical_pressure: tuple[float, ...]
    acentric_factor: tuple[float, ...]
    molar_mass: tuple[float, ...]
    #: b_0..b_4 of c_p/R = Σ_k b_k (T/1000 K)^k, per component.
    cp_coefficients: tuple[tuple[float, float, float, float, float], ...]
    #: k_ij, symmetric, zero diagonal.
    kij: tuple[tuple[float, ...], ...]


def parameters_from_records(
    components: Sequence[tuple[str, Mapping[str, Any]]],
    kij: Mapping[tuple[str, str], float] | None = None,
) -> CubicParameters:
    """The parameters of v2 component records ((id, record) in substream order): the entries
    `critical_temperature`, `critical_pressure`, `acentric_factor`, the `ig` entry
    `ideal_gas_cp` (form `cp_ig_poly4_theta`) and `molar_mass`; `kij` by unordered pair (absent:
    0). Raises `ValueError` naming the first missing input."""
    ids = tuple(ident for ident, _ in components)
    columns: dict[str, list[float]] = {
        "critical_temperature": [],
        "critical_pressure": [],
        "acentric_factor": [],
    }
    masses: list[float] = []
    cps: list[tuple[float, float, float, float, float]] = []
    for ident, record in components:
        entries = {entry["property"]: entry for entry in record.get("entries", ())}
        for name, column in columns.items():
            if name not in entries:
                raise ValueError(f"{METHOD_ID}: record {ident} has no {name}")
            column.append(float(entries[name]["value"]))
        cp = entries.get("ideal_gas_cp")
        if cp is None or cp.get("form") != "cp_ig_poly4_theta":
            raise ValueError(f"{METHOD_ID}: record {ident} has no ideal_gas_cp cp_ig_poly4_theta")
        b = cp["coefficients"]
        cps.append(tuple(float(b[f"b{k}"]) for k in range(5)))  # type: ignore[arg-type]
        mass = record.get("molar_mass")
        if not isinstance(mass, Mapping):
            raise ValueError(f"{METHOD_ID}: record {ident} has no molar_mass")
        masses.append(float(mass["value"]))
    pairs = {frozenset(key): float(value) for key, value in (kij or {}).items()}
    matrix = tuple(
        tuple(0.0 if i == j else pairs.get(frozenset((i, j)), 0.0) for j in ids) for i in ids
    )
    return CubicParameters(
        components=ids,
        critical_temperature=tuple(columns["critical_temperature"]),
        critical_pressure=tuple(columns["critical_pressure"]),
        acentric_factor=tuple(columns["acentric_factor"]),
        molar_mass=tuple(masses),
        cp_coefficients=tuple(cps),
        kij=matrix,
    )


class _Dual:
    """A value of shape S and its gradient of shape S + (D,), D = 2 + C: (T, P, x_1..x_C)."""

    __slots__ = ("g", "v")

    def __init__(self, v: Array, g: Array) -> None:
        self.v = v
        self.g = g

    def __add__(self, other: _Dual | float) -> _Dual:
        if isinstance(other, _Dual):
            return _Dual(self.v + other.v, self.g + other.g)
        return _Dual(self.v + other, self.g)

    __radd__ = __add__

    def __sub__(self, other: _Dual | float) -> _Dual:
        if isinstance(other, _Dual):
            return _Dual(self.v - other.v, self.g - other.g)
        return _Dual(self.v - other, self.g)

    def __rsub__(self, other: float) -> _Dual:
        return _Dual(other - self.v, -self.g)

    def __neg__(self) -> _Dual:
        return _Dual(-self.v, -self.g)

    def __mul__(self, other: _Dual | float | Array) -> _Dual:
        if isinstance(other, _Dual):
            return _Dual(
                self.v * other.v, self.g * other.v[..., None] + self.v[..., None] * other.g
            )
        o = np.asarray(other)
        return _Dual(self.v * o, self.g * o[..., None])

    __rmul__ = __mul__

    def __truediv__(self, other: _Dual | float | Array) -> _Dual:
        if isinstance(other, _Dual):
            q = self.v / other.v
            return _Dual(q, (self.g - q[..., None] * other.g) / other.v[..., None])
        o = np.asarray(other)
        return _Dual(self.v / o, self.g / o[..., None])

    def __rtruediv__(self, other: float) -> _Dual:
        q: Array = np.divide(other, self.v)
        return _Dual(q, -(q / self.v)[..., None] * self.g)

    def log(self) -> _Dual:
        return _Dual(np.log(self.v), self.g / self.v[..., None])

    def col(self) -> _Dual:
        """A per-point scalar (N,) as a column (N, 1), to combine with a per-component (N, C)."""
        return _Dual(self.v[:, None], self.g[:, None, :])


def cubic_roots(big_a: Array, big_b: Array) -> Array:
    """The real roots Z > B of the PR cubic at N points, ascending, shape (N, 3), NaN where a
    root does not exist (module docstring)."""
    c2 = -(1.0 - big_b)
    c1 = big_a - 3.0 * big_b * big_b - 2.0 * big_b
    c0 = -(big_a * big_b - big_b * big_b - big_b * big_b * big_b)
    shift = c2 / 3.0
    p = c1 - c2 * c2 / 3.0
    q = 2.0 * c2**3 / 27.0 - c2 * c1 / 3.0 + c0
    disc = 18.0 * c2 * c1 * c0 - 4.0 * c2**3 * c0 + c2 * c2 * c1 * c1 - 4.0 * c1**3 - 27.0 * c0 * c0
    three = (disc > 0.0) & (p < 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = 2.0 * np.sqrt(np.where(three, -p / 3.0, 1.0))
        cos_arg = np.clip(3.0 * q / (np.where(three, p, -1.0) * m), -1.0, 1.0)
        theta = np.arccos(cos_arg) / 3.0
        trig = np.stack([m * np.cos(theta - 2.0 * math.pi * k / 3.0) - shift for k in range(3)])
        half = np.sqrt(np.maximum(q * q / 4.0 + p**3 / 27.0, 0.0))
        u = np.cbrt(-q / 2.0 - np.copysign(half, q))
        single = np.where(u != 0.0, u - p / (3.0 * np.where(u != 0.0, u, 1.0)), 0.0) - shift
    blank = np.full_like(single, np.nan)
    z = np.where(three[None, :], trig, np.stack([single, blank, blank]))
    for _ in range(2):
        f = ((z + c2) * z + c1) * z + c0
        df = (3.0 * z + 2.0 * c2) * z + c1
        with np.errstate(invalid="ignore", divide="ignore"):
            step = np.where(df != 0.0, f / np.where(df != 0.0, df, 1.0), 0.0)
        z = z - step
    z[~(z > big_b[None, :])] = np.nan
    out: Array = np.sort(z, axis=0).T  # ascending, NaN last
    return out


class CubicPR:
    """The face (`methods.phase_model.PhaseModelEvaluator`) of `cubic.pr-v1` on one substream."""

    #: `evaluate` reads only its arguments and the constructor's read-only arrays, writes nothing
    #: outside its locals and calls no BLAS (`_dot`): a native flash may reuse its answers at
    #: exact keys for the provider's lifetime (`phase.reuse.provider_face`, the provider's
    #: `exact_store`, DECISION PERF-VCM-2), or within one call where the provider has no store.
    pure_evaluate: Final = True
    #: A call at N points is N one-point calls bitwise, on every field and mask: each operation is
    #: elementwise over the points, and `_dot` sums components in a fixed order. The trial jobs of
    #: a stability test are then evaluated together (`phase.lockstep`, `verify.tpd_search`).
    #: Checked by `tests/f5/test_lockstep.py`; never declared without that check.
    batch_exact: Final = True

    def __init__(self, parameters: CubicParameters) -> None:
        self._p = parameters
        tc = np.array(parameters.critical_temperature)
        pc = np.array(parameters.critical_pressure)
        w = np.array(parameters.acentric_factor)
        self._tc = tc
        self._kappa = KAPPA[0] + KAPPA[1] * w - KAPPA[2] * w**2
        self._sqrt_ac = np.sqrt(OMEGA_A * R**2 * tc**2 / pc)
        self._b = OMEGA_B * R * tc / pc
        self._one_minus_k = 1.0 - np.array(parameters.kij, dtype=float)
        self._cp = np.array(parameters.cp_coefficients, dtype=float)
        self._mass = np.array(parameters.molar_mass)
        for array in (
            self._tc, self._kappa, self._sqrt_ac, self._b, self._one_minus_k, self._cp, self._mass
        ):  # fmt: skip
            array.setflags(write=False)  # the premise of `pure_evaluate`, enforced

    @property
    def components(self) -> tuple[str, ...]:
        return self._p.components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "single"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return (PHASE,)

    @property
    def molar_masses(self) -> tuple[float, ...]:
        return self._p.molar_mass

    @property
    def critical_constants(self) -> tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]]:
        """The records' T_c, P_c and ω in component order (F5's Wilson K, ADR 0064 D2)."""
        return (
            self._p.critical_temperature,
            self._p.critical_pressure,
            self._p.acentric_factor,
        )

    # -- ideal gas ---------------------------------------------------------------------------

    def ideal_gas(self, temperature: Array) -> tuple[Array, Array, Array]:
        """(h_ig, c_p, s_ig at P°) of each pure component at N temperatures, (N, C), datum 0 at
        (T°, P°)."""
        tau = (temperature / _TAU_UNIT)[:, None]
        tau0 = T_STD / _TAU_UNIT
        b = self._cp
        h: Array = np.zeros_like(tau * b[:, 0])
        cp: Array = np.zeros_like(h)
        s: Array = b[:, 0] * np.log(temperature[:, None] / T_STD)
        for k in range(5):
            h = h + b[:, k] * (tau ** (k + 1) - tau0 ** (k + 1)) / (k + 1)
            cp = cp + b[:, k] * tau**k
            if k > 0:
                s = s + b[:, k] * (tau**k - tau0**k) / k
        return _TAU_UNIT * R * h, R * cp, R * s

    # -- the face ----------------------------------------------------------------------------

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase != PHASE:
            raise ValueError(f"{METHOD_ID} has the one phase model {PHASE}, not {phase}")
        temperature = np.asarray(temperature, dtype=float)
        pressure = np.asarray(pressure, dtype=float)
        n = np.asarray(n, dtype=float)
        points, comps = n.shape
        dims = 2 + comps
        total = _dot(n, 1.0)
        x = n / total[:, None]
        eye = np.eye(dims)
        t = _Dual(temperature, np.broadcast_to(eye[0], (points, dims)).copy())
        p = _Dual(pressure, np.broadcast_to(eye[1], (points, dims)).copy())
        xg = np.zeros((points, comps, dims))
        xg[:, np.arange(comps), 2 + np.arange(comps)] = 1.0
        # √a_i(T) and its first two T-derivatives, (N, C).
        root_t = np.sqrt(temperature[:, None] / self._tc)
        g = self._sqrt_ac * (1.0 + self._kappa * (1.0 - root_t))
        dg = -self._sqrt_ac * self._kappa / (2.0 * np.sqrt(temperature[:, None] * self._tc))
        d2g = self._sqrt_ac * self._kappa / (4.0 * np.sqrt(self._tc) * temperature[:, None] ** 1.5)
        k = self._one_minus_k
        a_ij = k * g[:, :, None] * g[:, None, :]
        da_ij = k * (dg[:, :, None] * g[:, None, :] + g[:, :, None] * dg[:, None, :])
        d2a_ij = k * (
            d2g[:, :, None] * g[:, None, :]
            + 2.0 * dg[:, :, None] * dg[:, None, :]
            + g[:, :, None] * d2g[:, None, :]
        )
        s_i = _dot(a_ij, x[:, None, :])
        ds_i = _dot(da_ij, x[:, None, :])
        a_m_v = _dot(x, s_i)
        da_m_v = _dot(x, ds_i)
        d2a_m_v = _dot(x, _dot(d2a_ij, x[:, None, :]))
        # Duals of S_i, a_m, ∂a_m/∂T and b_m.
        sg = np.zeros((points, comps, dims))
        sg[:, :, 0] = ds_i
        sg[:, :, 2:] = a_ij
        s_d = _Dual(s_i, sg)
        ag = np.zeros((points, dims))
        ag[:, 0] = da_m_v
        ag[:, 2:] = 2.0 * s_i
        a_m = _Dual(a_m_v, ag)
        dag = np.zeros((points, dims))
        dag[:, 0] = d2a_m_v
        dag[:, 2:] = 2.0 * ds_i
        da_m = _Dual(da_m_v, dag)
        bg = np.zeros((points, dims))
        bg[:, 2:] = self._b
        b_m = _Dual(_dot(x, self._b), bg)
        rt = t * R
        big_a = a_m * p / (rt * rt)
        big_b = b_m * p / rt
        roots = cubic_roots(big_a.v, big_b.v).T  # (3, N)
        present = ~np.isnan(roots)
        safe = np.where(present, roots, np.nanmax(roots, axis=0)[None, :])
        h_ig, _, s_ig = self.ideal_gas(temperature)
        h_igd = _Dual(
            _dot(x, h_ig),
            _grad(points, dims, _dot(x, self.ideal_gas_cp(temperature)), h_ig),
        )
        s_igd = (
            _Dual(
                _dot(x, s_ig),
                _grad(
                    points,
                    dims,
                    _dot(x, self.ideal_gas_cp(temperature)) / temperature,
                    s_ig,
                ),
            )
            - (p / P_STD).log() * R
        )
        with np.errstate(divide="ignore", invalid="ignore"):
            x_ln_x = np.where(x > 0.0, x * np.log(np.where(x > 0.0, x, 1.0)), 0.0)
            ln_x = np.log(x)
        mix_v = -R * _dot(x_ln_x, 1.0)
        mix_n = -R * (ln_x - _dot(x_ln_x, 1.0)[:, None]) / total[:, None]
        # At n_j = +0.0 exactly the term adds nothing to column j (W3-round1-rulings §6).
        mix_n[(n == 0.0) & ~np.signbit(n)] = 0.0
        fields: dict[str, list[tuple[Array, Array, Array, Array]]] = {
            name: [] for name in ("ln_phi", "h", "s", "v", "rho")
        }
        character = np.full((ROOTS, points), np.nan)
        mass = _dot(x, self._mass)
        mass_d = _Dual(
            mass,
            _grad(points, dims, np.zeros(points), np.broadcast_to(self._mass, (points, comps))),
        )
        for r in range(ROOTS):
            zv = safe[r]
            f_z = (3.0 * zv - 2.0 * (1.0 - big_b.v)) * zv + (
                big_a.v - 3.0 * big_b.v**2 - 2.0 * big_b.v
            )
            f_a = zv - big_b.v
            f_b = (
                zv * zv - (6.0 * big_b.v + 2.0) * zv - (big_a.v - 2.0 * big_b.v - 3.0 * big_b.v**2)
            )
            z = _Dual(zv, -(f_a[:, None] * big_a.g + f_b[:, None] * big_b.g) / f_z[:, None])
            log_term = ((z + big_b * _D1) / (z + big_b * _D2)).log()
            log_free = (z - big_b).log()
            c = big_a / (big_b * (2.0 * _SQRT2))
            ratio = _Dual(
                self._b[None, :] / b_m.v[:, None],
                -(self._b[None, :] / b_m.v[:, None] ** 2)[..., None] * b_m.g[:, None, :],
            )
            ln_phi = (
                ratio * (z - 1.0).col()
                - log_free.col()
                - c.col() * (s_d * 2.0 / a_m.col() - ratio) * log_term.col()
            )
            h = h_igd + rt * (z - 1.0) + (t * da_m - a_m) / (b_m * (2.0 * _SQRT2)) * log_term
            s = s_igd + log_free * R + da_m / (b_m * (2.0 * _SQRT2)) * log_term
            v = z * rt / p
            rho = mass_d / v
            for name, d in (("ln_phi", ln_phi), ("h", h), ("s", s), ("v", v), ("rho", rho)):
                fields[name].append(_split(d, x, total))
            sv = fields["s"][-1]
            fields["s"][-1] = (sv[0] + mix_v, sv[1], sv[2], sv[3] + mix_n)
            character[r] = _character(v.v, temperature, a_m_v, da_m_v, b_m.v)
        nan = np.where(present, 1.0, np.nan)
        out = {
            name: Field(
                *(
                    np.stack([part[i] for part in parts]) * _expand(nan, parts[0][i].ndim - 1)
                    for i in range(4)
                )
            )
            for name, parts in fields.items()
        }
        branch = np.where(present, np.arange(ROOTS)[:, None], -1).astype(np.int8)
        lone = present.sum(axis=0) == 1
        branch[0, lone & (roots[0] > (1.0 - big_b.v) / 3.0)] = 2
        return PhaseModelValues(
            phase=PHASE,
            present=present,
            character=np.where(present, character, np.nan),
            ln_phi=out["ln_phi"],
            h=out["h"],
            s=out["s"],
            v=out["v"],
            rho=out["rho"],
            branch=branch,
        )

    def ideal_gas_cp(self, temperature: Array) -> Array:
        """c_p of each pure component's ideal gas at N temperatures, (N, C)."""
        return self.ideal_gas(temperature)[1]


def _dot(a: Array, b: Array | float) -> Array:
    """Σ_k a[..., k]·b[..., k] in component order, elementwise over the leading axes, so a
    point's value does not depend on the other points in the call (DECISION F4-WO5b-3:
    `einsum` and `@` choose their summation order by the array shape)."""
    terms = np.broadcast_arrays(a, b)
    total: Array = terms[0][..., 0] * terms[1][..., 0]
    for k in range(1, terms[0].shape[-1]):
        total = total + terms[0][..., k] * terms[1][..., k]
    return total


def _grad(points: int, dims: int, d_t: Array, per_x: Array) -> Array:
    g = np.zeros((points, dims))
    g[:, 0] = d_t
    g[:, 2:] = per_x
    return g


def _expand(mask: Array, ndim: int) -> Array:
    return mask.reshape(mask.shape + (1,) * ndim)


def _split(d: _Dual, x: Array, total: Array) -> tuple[Array, Array, Array, Array]:
    """(value, ∂/∂T, ∂/∂P, ∂/∂n) of a dual, the x-gradient projected onto the simplex."""
    gx = d.g[..., 2:]
    if d.v.ndim == 1:
        proj = (gx - _dot(gx, x)[:, None]) / total[:, None]
    else:
        proj = (gx - _dot(gx, x[:, None, :])[..., None]) / total[:, None, None]
    return d.v, d.g[..., 0], d.g[..., 1], proj


def _character(v: Array, temperature: Array, a_m: Array, da_m: Array, b_m: Array) -> Array:
    """Venkatarathnam and Oellrich's Π = v (∂²P/∂v∂T / ∂P/∂T − ∂²P/∂v² / ∂P/∂v)."""
    dn = v * v + 2.0 * b_m * v - b_m * b_m
    w = 2.0 * v + 2.0 * b_m
    p_v = -R * temperature / (v - b_m) ** 2 + a_m * w / dn**2
    p_vv = 2.0 * R * temperature / (v - b_m) ** 3 + a_m * (2.0 / dn**2 - 2.0 * w**2 / dn**3)
    p_t = R / (v - b_m) - da_m / dn
    p_tv = -R / (v - b_m) ** 2 + da_m * w / dn**2
    out: Array = v * (p_tv / p_t - p_vv / p_v)
    return out


@dataclass(frozen=True, slots=True)
class CubicAnchors:
    """D4 step 2 for `cubic.pr-v1` (`methods.convention.AnchorEvaluator`): `ig` is the ideal-gas
    c_p integral, exactly (0.0, 0.0) at (T°, P°) by the native datum; no other anchor phase is
    evaluated (an `l` or `s:` anchor bridges, D4 step 3)."""

    parameters: CubicParameters

    @property
    def method(self) -> str:
        return METHOD_ID

    @property
    def native_convention(self) -> str | None:
        """None: the method has no native convention (DECISION F4-WO5-3)."""
        return None

    @property
    def provides_entropy(self) -> bool:
        return True

    def phases(self, component: str) -> tuple[str, ...]:
        return ("ig",)

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        if phase != "ig":
            return f"anchor_phase_unsupported: {METHOD_ID} evaluates only ig at the anchor"
        index = self.parameters.components.index(component)
        h, _, s = CubicPR(self.parameters).ideal_gas(np.array([T_STD]))
        return AnchorValue(float(h[0, index]), float(s[0, index]))


def adsorbed_face(
    face: CubicPR, components: Sequence[str], isotherm: IsothermParameters
) -> AdsorbedMethod:
    """`face` over the fluid components beside the isotherm model `isotherm` over `components`
    (the substream's, sorbent included; module docstring)."""
    index = [face.components.index(a) for a in isotherm.adsorbates]

    def ideal_gas(temperature: Array) -> tuple[Array, Array, Array]:
        h, cp, s = face.ideal_gas(temperature)
        return h[:, index], cp[:, index], s[:, index]

    return AdsorbedMethod(components, face, (LangmuirIast(isotherm, components, ideal_gas),))


@dataclass(frozen=True, slots=True)
class NativeMethod:
    """A re-implemented method's F1 factory (`implementation.factory`): its parameters from the
    lock's records, its face and its anchors (DECISION F4-WO5-2), and the face with an isotherm
    model beside it (PrISMa registration 14.1). `methods.compose.compose`
    admits delegating factories only; composing this one into `MaterialModel` is left
    (F4_DECISIONS, F4-WO5)."""

    method: str
    parameters: Callable[..., CubicParameters]
    build: Callable[[CubicParameters], CubicPR]
    anchors: Callable[[CubicParameters], CubicAnchors]
    adsorbed: Callable[[CubicPR, Sequence[str], IsothermParameters], AdsorbedMethod]


METHOD: Final = NativeMethod(
    METHOD_ID, parameters_from_records, CubicPR, CubicAnchors, adsorbed_face
)
