"""`langmuir-iast-v1`: the adsorbed phase model `SOLID(model=<id>)` (PrISMa registration §2).

**Model** (registration 2.1-2.2): per adsorbate i a single-site Langmuir isotherm,
q_i^0(f, T) = q_sat,i b_i f/(1 + b_i f), b_i(T) = b_ref,i exp[(Q_i/R)(1/T − 1/T_ref)], the mixture
by IAST in the inverse direction (amounts → fugacities): the reduced spreading pressure ψ solves
Φ(ψ) = Σ_i q_i/q_i^0(ψ) − 1 = 0 with q_i^0(ψ) = −q_sat,i expm1(−ψ/q_sat,i), then

    ln f_i = ln(n_i/N_a) + ln expm1(ψ/q_sat,i) − ln b_i(T),
    ln f_s = v̂_s (P − P°)/(RT) − M_s ψ   (the sorbent, v̂_s = M_s/ρ_s).

q_i = n_i/(n_s M_s) is the loading per kg of sorbent, N_a = Σ_i n_i. Φ decreases strictly and is
convex in ψ, and −q_min ln(1 − Σθ) ≤ ψ ≤ −q_max ln(1 − Σθ) (θ_i = q_i/q_sat,i), so Newton from the
lower bound rises monotonically to the root; it stops when an iterate no longer rises (binary64
precision), clipped to the upper bound. At equal capacities both bounds are the root (the
extended Langmuir closed form, claim C1) and no step moves it.

**Domain** (registration 1.2, 1.5): outside Σθ < 1, or wherever an amount of the support is ≤ 0,
the root is absent (`present` False, every value NaN). A temperature outside the parameter set's
validity is refused `out_of_domain` (`IsothermRefusedError`), never extrapolated.

**Fields** (registration 2.3-2.4; `phase_model.PhaseModelValues`): ln φ_k = ln f_k − ln(n_k/n_tot)
− ln P over the support (sorbent and adsorbates); h, s, v per mole of the slot from

    H = n_s [h_s^0(T) + v̂_s (P − P°)] + Σ_i n_i [h_i^ig(T) − Q_i],
    S = n_s [s_s^0(T) + R M_s ψ] + Σ_i n_i [s_i^ig(T) − R ln(f_i/P°) − Q_i/T],   V = n_s v̂_s,

h_s^0 = c_p,s (T − T°), s_s^0 = c_p,s ln(T/T°) with c_p,s per formula unit; ρ = (m_s + Σ n_i M_i)/V.
The sorbent's native datum is zero, h_s(T°) = s_s(T°) = 0: its formation enters once, through the
convention's shifts (registration 14.1; `AdsorbedAnchors`).
Derivatives are analytic (registration 2.4). h_i^ig, s_i^ig and c_p,i come from the composed
method's own ideal-gas evaluation (`IdealGas`, ADR 0063 `ig` state; DECISION PRISMA-WO1-1), in the
method's native datum. A component outside the support (a gas without isotherm entries) has NaN
in every slot of its own (ln φ, and its ∂/∂n column).

`AdsorbedMethod` composes a method's fluid face with isotherm models into one
`PhaseModelEvaluator` (registration 9.3); `isotherm_parameters` reads one from an isotherm set
and its sorbent record (registration 14.1, 14.4), and `AdsorbedAnchors` answers the convention for
the sorbent. Evaluation is vectorised NumPy over the N points.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.methods.convention import P_STD, T_STD, AnchorEvaluator, AnchorValue
from openflowsheet.methods.description import PhaseModel
from openflowsheet.methods.phase_model import Field, PhaseModelEvaluator, PhaseModelValues

__all__ = [
    "ISOTHERM_PROPERTIES",
    "KIND",
    "R",
    "T_REF",
    "AdsorbedAnchors",
    "AdsorbedMethod",
    "IdealGas",
    "IsothermParameters",
    "IsothermRefusedError",
    "LangmuirIast",
    "check_kind",
    "has_isotherm",
    "isotherm_parameters",
    "out_of_domain",
    "spreading_pressure",
]

type Array = NDArray[np.float64]

#: The one isotherm phase-model kind of 0.7 (registration 1.1).
KIND: Final = "langmuir-iast-v1"
#: J/(mol K), exact in the 2019 SI.
R: Final = 8.31446261815324
#: The parameter-set entries of an isotherm set (ADR 0061 Amendment 2; registration 14.4), as
#: `records.isotherm_rules` names them (restated: this module stays below `records`).
ADSORBATE_PROPERTIES: Final = ("isotherm_q_sat", "isotherm_b_ref", "isotherm_q")
T_REF: Final = "isotherm_t_ref"
ISOTHERM_PROPERTIES: Final = (*ADSORBATE_PROPERTIES, T_REF)
#: Newton steps on ψ at most (quadratic from the lower bound: about six are used).
_NEWTON_STEPS: Final = 100

#: (h^ig, c_p^ig, s^ig at P°) of each adsorbate at N temperatures, each (N, m) in adsorbate order,
#: in the composed method's native datum (`cubic_pr.CubicPR.ideal_gas`'s form).
type IdealGas = Callable[[Array], tuple[Array, Array, Array]]


class IsothermRefusedError(Exception):
    """A typed refusal of an isotherm model: `construct_unavailable(isotherm:<kind>)` or
    `out_of_domain` (a temperature outside the parameter set's validity). It carries the
    catalogue code and its params; the consumer builds the `Coded` (this module stays below
    `registry` in the layer order, DECISION PRISMA-WO1-5)."""

    def __init__(self, code: str, params: Mapping[str, str]) -> None:
        super().__init__(params.get("detail", code))
        self.code = code
        self.params = dict(params)


def out_of_domain(value: float, low: float, high: float) -> IsothermRefusedError:
    """`out_of_domain` for the temperature `value` K outside the set's validity [low, high] K,
    its detail in the catalogue's form (A18)."""
    detail = f"temperature {value!r} K outside [{low!r}, {high!r}] K"
    return IsothermRefusedError(
        "out_of_domain",
        {
            "what": "temperature",
            "value": repr(value),
            "low": repr(low),
            "high": repr(high),
            "unit": "K",
            "detail": detail,
        },
    )


def check_kind(kind: str) -> None:
    """Refuse an isotherm kind other than `langmuir-iast-v1` (registration 8, 9.3)."""
    if kind != KIND:
        raise IsothermRefusedError(
            "construct_unavailable", {"construct": f"isotherm:{kind}", "foundation": "design-lane"}
        )


@dataclass(frozen=True, slots=True)
class IsothermParameters:
    """One `langmuir-iast-v1` model: its parameter set and the sorbent record's constants
    (registration 1.4, 3.2), adsorbate tuples in adsorbate order."""

    #: The phase model's head `SOLID(model=<id>)`.
    phase: str
    sorbent: str
    adsorbates: tuple[str, ...]
    #: mol/kg, > 0.
    q_sat: tuple[float, ...]
    #: 1/Pa at `t_ref`, > 0.
    b_ref: tuple[float, ...]
    #: Q_i, J/mol (any sign; the isosteric heat, exact for this model).
    heat: tuple[float, ...]
    #: K, > 0.
    t_ref: float
    #: kg/mol of the sorbent's formula unit.
    sorbent_molar_mass: float
    #: J/(mol K) per formula unit (the record's `solid_cp`; M_s times a per-kg value).
    sorbent_cp: float
    #: kg/m3 of the crystal.
    sorbent_density: float
    #: kg/mol of each adsorbate (the method's records).
    adsorbate_molar_mass: tuple[float, ...]
    #: [T_lo, T_hi] in K of the parameter set's `validity`, or None (every T > 0).
    validity: tuple[float, float] | None = None

    def __post_init__(self) -> None:
        count = len(self.adsorbates)
        lengths = (len(self.q_sat), len(self.b_ref), len(self.heat), len(self.adsorbate_molar_mass))
        if count == 0 or any(length != count for length in lengths):
            raise ValueError(f"{self.phase}: one q_sat, b_ref, Q and M per adsorbate")
        positive = {
            "isotherm_q_sat": self.q_sat,
            "isotherm_b_ref": self.b_ref,
            "isotherm_t_ref": (self.t_ref,),
            "molar_mass": (self.sorbent_molar_mass, *self.adsorbate_molar_mass),
            "density": (self.sorbent_density,),
        }
        for name, values in positive.items():
            if not all(math.isfinite(v) and v > 0.0 for v in values):
                raise ValueError(f"{self.phase}: {name} must be finite and > 0")
        if self.sorbent in self.adsorbates:
            raise ValueError(f"{self.phase}: the sorbent {self.sorbent} is not an adsorbate")


def spreading_pressure(loading: Array, q_sat: Array) -> Array:
    """ψ [mol/kg] at N points from the loadings q (N, m) and capacities q_sat (m,): the IAST root
    of Φ(ψ) = 0 (module docstring); NaN where Σθ ≥ 1 or a loading is ≤ 0. Raises
    `IsothermRefusedError` (`construct_unavailable`) when an iterate still moves after
    `_NEWTON_STEPS` steps (review N2; about six are used, the worst seen 18)."""
    theta = (loading / q_sat).sum(axis=1)
    inside = (theta < 1.0) & np.all(loading > 0.0, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        ln_empty = np.log1p(-np.where(inside, theta, np.nan))
    psi: Array = -float(q_sat.min()) * ln_empty
    high = -float(q_sat.max()) * ln_empty
    for _ in range(_NEWTON_STEPS):
        q0 = -q_sat * np.expm1(-psi[:, None] / q_sat)
        phi = (loading / q0).sum(axis=1) - 1.0
        slope = (loading * np.exp(-psi[:, None] / q_sat) / q0**2).sum(axis=1)
        rising = np.minimum(np.fmax(psi + phi / slope, psi), high)
        if np.array_equal(rising, psi, equal_nan=True):
            return psi
        psi = rising
    # review N2: an iterate still moving at the cap is no root (DECISION PRISMA-FIX2-3)
    raise IsothermRefusedError(
        "construct_unavailable",
        {"construct": f"isotherm:{KIND}:psi_newton_cap", "foundation": "design-lane"},
    )


@dataclass(frozen=True, slots=True)
class _Support:
    """The model's local quantities at N points, support order (adsorbates..., sorbent)."""

    n: Array
    psi: Array
    ln_f: Array
    d_n: Array
    d_t: Array
    d_p: Array


class LangmuirIast:
    """One `langmuir-iast-v1` phase model over the method's components (module docstring)."""

    def __init__(
        self, parameters: IsothermParameters, components: Sequence[str], ideal_gas: IdealGas
    ) -> None:
        self.parameters = parameters
        self._components = tuple(components)
        self._ideal_gas = ideal_gas
        #: Positions in `components` of the support, adsorbates first, the sorbent last.
        self._index = np.array(
            [self._components.index(c) for c in (*parameters.adsorbates, parameters.sorbent)]
        )
        self._q_sat = np.array(parameters.q_sat, dtype=float)
        self._ln_b_ref = np.log(np.array(parameters.b_ref, dtype=float))
        self._heat = np.array(parameters.heat, dtype=float)
        self._mass = np.array((*parameters.adsorbate_molar_mass, parameters.sorbent_molar_mass))
        self._v_hat = parameters.sorbent_molar_mass / parameters.sorbent_density

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def phase(self) -> str:
        return self.parameters.phase

    @property
    def support(self) -> tuple[str, ...]:
        """The support in the method's component order."""
        held = {*self.parameters.adsorbates, self.parameters.sorbent}
        return tuple(c for c in self._components if c in held)

    def sorbent_anchor(self) -> AnchorValue:
        """The pure framework at (T°, P°) by `_fields`' formulas, h_s^0(T°) + v̂_s (P° − P°) and
        s_s^0(T°): (0.0, 0.0) exactly, the native datum (registration 14.1)."""
        cp_s = self.parameters.sorbent_cp
        h = cp_s * (T_STD - T_STD) + self._v_hat * (P_STD - P_STD)
        return AnchorValue(h, cp_s * math.log(T_STD / T_STD))

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        """The slot at N points (`PhaseModelEvaluator.evaluate`); raises `IsothermRefusedError`
        (`out_of_domain`) for a temperature outside the set's validity."""
        if phase != self.phase:
            raise ValueError(f"no phase model {phase}")
        t = np.asarray(temperature, dtype=float)
        p = np.asarray(pressure, dtype=float)
        self._check_validity(t)
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            local = self._fugacities(t, p, np.asarray(n, dtype=float)[:, self._index])
            fields = self._fields(t, p, local)
        present = np.isfinite(local.psi)
        out = {name: self._scatter(field, present) for name, field in fields.items()}
        return PhaseModelValues(
            phase=phase,
            present=present[None, :],
            character=np.full((1, present.size), np.nan),
            ln_phi=out["ln_phi"],
            h=out["h"],
            s=out["s"],
            v=out["v"],
            rho=out["rho"],
        )

    def _check_validity(self, t: Array) -> None:
        bounds = self.parameters.validity
        if bounds is None:
            return
        low, high = bounds
        outside = t[(t < low) | (t > high)]
        if outside.size:
            raise out_of_domain(float(outside[0]), low, high)

    def _fugacities(self, t: Array, p: Array, n: Array) -> _Support:
        """ln f of the support and its T, P, n derivatives (registration 2.2, 2.4)."""
        p_ = self.parameters
        n_a, n_s = n[:, :-1], n[:, -1]
        m_s = n_s * p_.sorbent_molar_mass
        sorbed = n_a.sum(axis=1)
        valid = n_s > 0.0
        psi = spreading_pressure(n_a / np.where(valid, m_s, np.nan)[:, None], self._q_sat)
        q_sat = self._q_sat
        q0 = -q_sat * np.expm1(-psi[:, None] / q_sat)
        slope = (n_a / m_s[:, None] * np.exp(-psi[:, None] / q_sat) / q0**2).sum(axis=1)
        d_psi = np.concatenate(
            [1.0 / (q0 * (m_s * slope)[:, None]), (-1.0 / (n_s * slope))[:, None]], axis=1
        )
        ln_b = self._ln_b_ref + np.outer(1.0 / t - 1.0 / p_.t_ref, self._heat / R)
        rt = R * t
        # ln expm1(x) = x + ln(−expm1(−x)): no overflow for x > 709 (review N1)
        x = psi[:, None] / q_sat
        ln_f_a = np.log(n_a / sorbed[:, None]) + (x + np.log(-np.expm1(-x))) - ln_b
        ln_f_s = self._v_hat * (p - P_STD) / rt - p_.sorbent_molar_mass * psi
        m = n_a.shape[1]
        d_n = np.empty((n.shape[0], m + 1, m + 1))
        d_n[:, :m, :] = d_psi[:, None, :] / q0[:, :, None]
        d_n[:, :m, :m] += np.eye(m)[None] / n_a[:, :, None] - (1.0 / sorbed)[:, None, None]
        d_n[:, m, :] = -p_.sorbent_molar_mass * d_psi
        d_t = np.empty_like(d_psi)
        d_t[:, :m] = self._heat[None, :] / (rt * t)[:, None]
        d_t[:, m] = -self._v_hat * (p - P_STD) / (rt * t)
        d_p = np.zeros_like(d_t)
        d_p[:, m] = self._v_hat / rt
        return _Support(n, psi, np.concatenate([ln_f_a, ln_f_s[:, None]], axis=1), d_n, d_t, d_p)

    def _fields(self, t: Array, p: Array, local: _Support) -> dict[str, Field]:
        """ln φ, h, s, v, ρ of the support (support order; registration 2.3, 2.4)."""
        p_ = self.parameters
        n, m = local.n, local.n.shape[1] - 1
        total = n.sum(axis=1)
        h_ig, cp_ig, s_ig = self._ideal_gas(t)
        cp_s = p_.sorbent_cp
        h_s0 = cp_s * (t - T_STD)
        s_s0 = cp_s * np.log(t / T_STD)
        h_bar = np.column_stack([h_ig - self._heat, h_s0 + self._v_hat * (p - P_STD)])
        s_bar = np.column_stack(
            [
                s_ig - R * (local.ln_f[:, :m] - math.log(P_STD)) - self._heat / t[:, None],
                s_s0 + R * p_.sorbent_molar_mass * local.psi,
            ]
        )
        v_bar = np.zeros_like(h_bar)
        v_bar[:, m] = self._v_hat
        heat_capacity = (n[:, :m] * cp_ig).sum(axis=1) + n[:, m] * cp_s
        h = _molar(n, total, h_bar, heat_capacity / total, n[:, m] * self._v_hat / total)
        s = _molar(n, total, s_bar, heat_capacity / (t * total), np.zeros_like(t))
        v = _molar(n, total, v_bar, np.zeros_like(t), np.zeros_like(t))
        volume = n[:, m] * self._v_hat
        rho = (n * self._mass).sum(axis=1) / volume
        rho_n = (self._mass[None, :] - rho[:, None] * v_bar) / volume[:, None]
        ln_phi = Field(
            local.ln_f - np.log(n / total[:, None]) - np.log(p)[:, None],
            local.d_t,
            local.d_p - (1.0 / p)[:, None],
            local.d_n - np.eye(m + 1)[None] / n[:, :, None] + (1.0 / total)[:, None, None],
        )
        zero = np.zeros_like(t)
        return {"ln_phi": ln_phi, "h": h, "s": s, "v": v, "rho": Field(rho, zero, zero, rho_n)}

    def _scatter(self, field: Field, present: NDArray[np.bool_]) -> Field:
        """A support-order field onto the method's components, R = 1; NaN outside the support
        and at absent points."""
        index, comps = self._index, len(self._components)
        points = present.shape[0]
        per_component = field.value.ndim == 2
        shape = (points, comps) if per_component else (points,)
        value, d_t, d_p = (np.full(shape, np.nan) for _ in range(3))
        d_n = np.full((*shape, comps), np.nan)
        if per_component:
            value[:, index], d_t[:, index], d_p[:, index] = field.value, field.d_t, field.d_p
            d_n[:, index[:, None], index[None, :]] = field.d_n
        else:
            value[:], d_t[:], d_p[:] = field.value, field.d_t, field.d_p
            d_n[:, index] = field.d_n
        for part in (value, d_t, d_p, d_n):
            part[~present] = np.nan
        return Field(value[None], d_t[None], d_p[None], d_n[None])


def _molar(n: Array, total: Array, bar: Array, d_t: Array, d_p: Array) -> Field:
    """x = Σ n_k x̄_k / n_tot with ∂x/∂n_k = (x̄_k − x)/n_tot (x homogeneous of degree 0)."""
    value = (n * bar).sum(axis=1) / total
    return Field(value, d_t, d_p, (bar - value[:, None]) / total[:, None])


class AdsorbedMethod:
    """A method's fluid face composed with its isotherm models (registration 9.3): one
    `PhaseModelEvaluator` over the method's components. The fluid face answers over
    `fluid_components` (the components no isotherm confines); its values are scattered onto
    the method's components with NaN for the sorbents."""

    def __init__(
        self,
        components: Sequence[str],
        fluid: PhaseModelEvaluator,
        isotherms: Sequence[LangmuirIast],
    ) -> None:
        self._components = tuple(components)
        self._fluid = fluid
        self._isotherms = {model.phase: model for model in isotherms}
        self._fluid_index = np.array([self._components.index(c) for c in fluid.components])
        #: Model -> the components it holds (the duck-typed `supports` F5 reads, Q4.R8).
        self.supports: dict[str, tuple[str, ...]] = {
            **{m: fluid.components for m in fluid.phase_models},
            **{m.phase: m.support for m in isotherms},
        }
        #: Model -> its set's validity [T_lo, T_hi] K, for the models that declare one (the
        #: duck-typed `validity` PH's bracket reads, PrISMa review M2).
        self.validity: dict[str, tuple[float, float]] = {
            m.phase: m.parameters.validity for m in isotherms if m.parameters.validity is not None
        }

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return self._fluid.fluid_model

    @property
    def phase_models(self) -> tuple[str, ...]:
        return (*self._fluid.phase_models, *self._isotherms)

    @property
    def isotherms(self) -> tuple[LangmuirIast, ...]:
        """The isotherm models, in the order given."""
        return tuple(self._isotherms.values())

    def phase_model_supports(self) -> tuple[PhaseModel, ...]:
        """Each phase model with its support (`MethodDescription.phase_models`' form)."""
        return tuple(PhaseModel(model, held) for model, held in self.supports.items())

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        if phase in self._isotherms:
            return self._isotherms[phase].evaluate(phase, temperature, pressure, n)
        values = self._fluid.evaluate(phase, temperature, pressure, n[:, self._fluid_index])
        index, comps = self._fluid_index, len(self._components)
        return PhaseModelValues(
            phase=values.phase,
            present=values.present,
            character=values.character,
            ln_phi=_widen(values.ln_phi, index, comps, per_component=True),
            h=_widen(values.h, index, comps, per_component=False),
            s=_widen(values.s, index, comps, per_component=False),
            v=_widen(values.v, index, comps, per_component=False),
            rho=_widen(values.rho, index, comps, per_component=False),
        )


def _widen(field: Field, index: Array, comps: int, *, per_component: bool) -> Field:
    """A field over a subset of the components onto all of them, NaN elsewhere."""

    def spread(part: Array, axes: int) -> Array:
        shape = (*part.shape[: part.ndim - axes], *(comps,) * axes)
        out = np.full(shape, np.nan)
        if axes == 1:
            out[..., index] = part
        else:
            out[..., index[:, None], index[None, :]] = part
        return out

    own = 1 if per_component else 0
    return Field(
        spread(field.value, own) if own else field.value,
        spread(field.d_t, own) if own else field.d_t,
        spread(field.d_p, own) if own else field.d_p,
        spread(field.d_n, own + 1),
    )


@dataclass(frozen=True, slots=True)
class AdsorbedAnchors:
    """D4 step 2 of a composition with an isotherm model (registration 14.1): the sorbent is
    evaluated in its record's anchor phase `anchor` (an `s:<form>`) as the model's pure framework
    at (T°, P°), (0.0, 0.0); every other component as the method's own `fluid` anchors."""

    fluid: AnchorEvaluator
    sorbent: str
    anchor: str
    model: LangmuirIast

    @property
    def method(self) -> str:
        return self.fluid.method

    @property
    def native_convention(self) -> str:
        return self.fluid.native_convention

    @property
    def provides_entropy(self) -> bool:
        return self.fluid.provides_entropy

    def phases(self, component: str) -> tuple[str, ...]:
        return (self.anchor,) if component == self.sorbent else self.fluid.phases(component)

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        if component != self.sorbent:
            return self.fluid.evaluate(component, phase)
        if phase != self.anchor:
            return f"anchor_phase_unsupported: the sorbent {component} is anchored in {self.anchor}"
        return self.model.sorbent_anchor()


def has_isotherm(record: Mapping[str, Any]) -> bool:
    """Whether a parameter set carries an `isotherm_*` entry (registration 14.1's isotherm set)."""
    return any(entry["property"] in ISOTHERM_PROPERTIES for entry in record.get("entries", ()))


def isotherm_parameters(
    record: Mapping[str, Any],
    ids: Mapping[str, str],
    sorbent: Mapping[str, Any],
    masses: Mapping[str, float],
) -> IsothermParameters:
    """The model of the isotherm set `record` (registration 14.1, 14.4; DECISION PRISMA-WO3-1):
    `ids` maps the set's keys to the substream's components, `sorbent` is the record of the
    component its `isotherm_t_ref` names, `masses` the molar mass of each fluid component. An
    adsorbate key no component matches is not this substream's and is passed over. Raises
    `ValueError` for an entry other than `isotherm_*`, a sorbent whose anchor phase is not an
    `s:<form>` carrying `solid_cp` and `solid_density`, or a set none of whose adsorbates the
    substream holds."""
    entries = record.get("entries", ())
    if any(entry["property"] not in ISOTHERM_PROPERTIES for entry in entries):
        raise ValueError(f"parameter set {record['id']}: an entry that is not isotherm_*")
    (t_ref,) = (entry for entry in entries if entry["property"] == T_REF)
    by_adsorbate: dict[str, dict[str, float]] = {}
    for entry in entries:
        adsorbate = ids.get(entry["indices"][-1])
        if entry["property"] != T_REF and adsorbate is not None:
            by_adsorbate.setdefault(adsorbate, {})[entry["property"]] = float(entry["value"])
    anchor = sorbent.get("anchor_phase") or ""
    solid = {
        entry["property"]: float(entry["value"])
        for entry in sorbent.get("entries", ())
        if entry.get("phase") == anchor and anchor.startswith("s:")
    }
    mass = sorbent.get("molar_mass")
    if "solid_cp" not in solid or "solid_density" not in solid or not isinstance(mass, Mapping):
        raise ValueError(f"sorbent {sorbent.get('id')}: no molar_mass, solid_cp, solid_density")
    validity = record.get("validity", {}).get("T")
    adsorbates = tuple(by_adsorbate)
    if not adsorbates:  # review N3: bound, but the substream holds none of its adsorbates
        raise ValueError(
            f"parameter set {record['id']}: the substream holds none of its adsorbates"
        )
    return IsothermParameters(
        phase=f"SOLID(model={record['id']})",
        sorbent=ids[t_ref["indices"][0]],
        adsorbates=adsorbates,
        q_sat=tuple(by_adsorbate[a]["isotherm_q_sat"] for a in adsorbates),
        b_ref=tuple(by_adsorbate[a]["isotherm_b_ref"] for a in adsorbates),
        heat=tuple(by_adsorbate[a]["isotherm_q"] for a in adsorbates),
        t_ref=float(t_ref["value"]),
        sorbent_molar_mass=float(mass["value"]),
        sorbent_cp=solid["solid_cp"],
        sorbent_density=solid["solid_density"],
        adsorbate_molar_mass=tuple(masses[a] for a in adsorbates),
        validity=None if validity is None else (float(validity[0]), float(validity[1])),
    )
