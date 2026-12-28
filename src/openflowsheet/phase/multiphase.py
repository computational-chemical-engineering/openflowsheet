"""The N-phase flash on the phase-model face (ADR 0064 D1, D3, D4; F5-W2a, W2b): TP, PH, PS,
TV, PBETA(<phase>), TBETA(<phase>).

Every phase model the method declares (`PhaseModelEvaluator.phase_models`) heads one chain of
interchangeable slots (Q4.R2): VAPOR, LIQUID, LIQUID.2, ... under `split`, FLUID, FLUID.2, ...
under `single` (Q4.R6). A slot holds its model, its root (the density branch it opened on, never
re-selected at an iterate; R = 1 under `split`) and its amounts. Amounts are +0.0 outside the
feed's support and never unknowns there.

**Confined chains** (Q4.R8; F5-W2a5). A face may declare `supports`, model -> the components the
model holds (default: every component). A model's name is its chain head's rendering
(`labels.label`): `FLUID(water)` is a confined chain whose support is {water}
(`labels.chain_head` checks the declaration at entry). A slot holds +0.0 outside its model's
support, and those amounts are never unknowns: the unknowns of slot p are ln n_{p,i} over the
feed's support within the model's, the equality rows pair each such (p, i) with the first slot
holding i, and the substitution's Rachford-Rice reads 1/φ_{p,i} = 0 outside the support. With
every support full this is the unconfined arithmetic, operation for operation. The opening takes
only models that hold the whole feed; the stability test's reference is the first unconfined slot
and a one-component confined model takes the scalar test (`stability.tangent_plane`). The
implicit rows (`implicit_rows`) take the same layout (F5-W2c2).

**Adsorbed phases** (Q8.R7). An adsorbed model `SOLID(model=<id>)` holds a component no
other model holds (the sorbent, `labels.confined_components`). Its slot is active iff the
sorbent's feed amount is nonzero: no trial, no tm, no stability decision. At TP the opening takes
the fluid models on the feed without the sorbent, and an active adsorbed slot is added beside it
with the whole sorbent and a small share of each adsorbate (`_adsorbed_start`); the sorbent has
no equality row (one slot holds it) and the adsorbates' equal-fugacity rows close the isotherm.
The stability test sees the other slots and models only, and the set takes no successive
substitution. A dormant sorbent (feed amount 0.0) leaves the model out of the attempt. PH takes
D1's bisection on T over that TP flash and the slot's enthalpy (PrISMa registration 1.3); PS, TV,
PBETA and TBETA with an active adsorbed slot are refused (no flash-level entropy or volume case is
registered), owner the design lane. PH's box is `t_box` intersected with the validity of each active
adsorbed model (the face's duck-typed `validity`, model -> [T_lo, T_hi] K), since the bracket
evaluates the slot at the box ends; a dormant sorbent's slot is never evaluated and narrows
nothing (PrISMa review M2, DECISION LINE07-PRISMA-REV-1). An isotherm model's refusal
(`IsothermRefusedError`, a slot evaluated outside its set's validity at a TP point or a PH Newton
iterate) leaves `flash_face` as `FlashRefusedError(Coded(code, params))` (review M1).

**Equilibrium at a fixed set** (`solve_set`). Unknowns u = ln n_{p,i} for every slot p and every
component i of the support, plus T for PH and PS. Rows: ln f_{p,i} − ln f_{1,i} (p ≥ 2), the
component balances (Σ_p n_{p,i} − z_i)/z_i, and for PH (Σ_p n_p h_p − H)/(R T₀ n) or for PS
(Σ_p n_p s_p − S)/(R n), T₀ the start's T (a constant scale, so the Jacobian is exact). With
x_{p,j} = n_{p,j}/n_p and the face's d_n = ∂/∂n_j at the slot's amounts, ∂ ln f_{p,i}/∂u_{p,j} =
δ_ij − x_{p,j} + d_n[i, j] n_{p,j}; ∂(n_p h_p)/∂u_{p,j} = (h_p + n_p d_n h_p[j]) n_{p,j}.
Newton; its line search is Gibbs descent at TP (each trial point scaled onto the balances in
ln n first) and the residual norm otherwise; working in ln n keeps a trace amount's relative
precision (registration X08 F7: |Δ ln x| ≤ 1e-8 for x < 1e-2). TP is first relaxed by at most
`SS_STEPS` successive substitutions (Michelsen's multiphase Rachford-Rice on the phase
fractions, convex in β ≥ 0); where the Newton direction gives no Gibbs descent (an indefinite
Hessian far from the solution) one substitution, which never raises G, is taken instead
(DECISION F5-W2a-2).
**Removal and merging:** a slot whose amount falls below τ_β n is dropped and the set re-solved
(τ_β = 1e-12); two slots of one model within τ_comp in composition (and, for FLUID, in ln v) are
merged; both are recorded. A witness whose slot, staged on its declared branch and solved at the
point's (T, P), is dropped by τ_β while every other slot survives lies below τ_β (the test
returning the same model and declared branch, W within τ_comp): the attempt closes on the set
without it, `stable` with reason `within_tau_beta` (`stability.within_tau_beta`), recorded
`stable_within_tau_beta(<point>, <slot>: <trial>, tm* <tm>, <the removal's value>)` (LINE07-X08
round 3, ruling 2).

**Unrestricted TP** (`flash_tp`, Michelsen's stage-wise scheme, D1): start from the warm slots
or from the candidate single phase (model and root) of least Gibbs energy at the feed; repeat
{ solve the set; test it (`stability.tangent_plane`); a witness adds a slot of its model seeded
from W, holding its root's declared branch at W (`_born`; W3 rulings §13.1) } until stable
(stable within τ_β included: the test returns the witness of the last staged slot again, same
model and declared branch and W within τ_comp, on the labels from which τ_β dropped that
slot). The slot limit is C at TP and C + 1 otherwise: a witness at the limit replaces the slot
whose removal gives the least G (DECISION F5-W2a-3). A slot whose least-Gibbs root at closure
is not the root the slot reads, `held_root` (its held root on its density branch, rulings §12),
is switched and recorded `root_switch(<point>, <slot>)` (Q4.R6, Q5.A10 (a)).

**Unrestricted PH, PS** (D1): bisection on T over the TP flash in the box `t_box`. When both
ends hold one set, the fixed-set solve with T free finishes from the end nearer the root; when
the bracket collapses (|ΔT| ≤ 1e-12 T) onto a set change across which the spec row changes sign,
the set is the union of both sides (π = C + 1 at a three-phase line), started from the lever
rule Σ_p n_p x_p = z, Σ_p n_p h_p = H. A closure (the one-set solve or the union) whose test
returns a witness stages that witness's slot once (holding its root's declared branch at W) and
solves at the point's (T, P): if τ_β drops it and the closure's labels return, the closure is
stable `within_tau_beta` (LINE07-X08 round 3, ruling 2). The box ends' TP flashes prove the
root inside the box; a failure there refuses the point.
**The early union** (ADR 0064 Amendment 4, 64-i; Michelsen 1987, Michelsen and Mollerup ch. 11,
12): at a bracket whose ends hold S slots each (S the feed's support) and share S − 1 of them,
matched one to one on (model, root), the union (lo's slots and hi's other one) is solved with T
free from the lever amounts at the bracket's midpoint, instead of bisecting T onto the invariant
point. It is speculative: it is accepted only if the solve returns a converged state (recomputed
there) with every slot above τ_β n, T inside the bracket, no two slots collapsed, and a stability
test that passes with an answered job on every candidate model; a rejection is recorded, and
every rejection but `no_convergence` settles its pair of end keys for the flash. Otherwise the
bisection runs as before. The TP flash's apparent set change at an invariant T lies within
τ_tm/|dtm*/dT| of it (FL1 §2.5: 2.35e-7 K at the X08 drum), so the end path's union may
converge outside its own final bracket, and that is not an error (64-k).
**TV, PBETA, TBETA** (D1; F5-W2b). The free variable is T for PBETA and P for TV and TBETA
(the fixed-set Newton's last unknown, its rows' d_t or d_p); the spec row is (Σ_p n_p v_p − V)/V
or (Σ_{p of the phase's model} n_p − β n)/n. The bracket on the free variable runs over the TP
flash as for PH (`_spec_bracket`). At β = 0 the phase is incipient: the bulk slots hold the
feed and the incipient slot's unknowns are ln W_i, its rows ln W_i + ln φ_i(W) − ln f_{r,i}
(r the first bulk slot holding i) and Σ_i W_i − 1, with no balance contribution; β = 1 is the
same construction on the other phase. Its composition is `FaceFlash.incipient`. `implicit_rows`
differentiates these rows (F5-W2c2); there the incipient slot enters the balance as β n W at
β_b = 0 and (1 − β) n W at β_b = 1, +0.0 at the boundary, so that its β column is +n W_i at
β_b = 0 and −n W_i at β_b = 1 (DECISION F5-W2c2-2; the sign from the boundary, W3 rulings §17.2
item 7). β counts the slots of the phase model `phase`; under a character token on a `single`
face (`vapour_like`, `liquid_like`; DECISION X09-WO2-1) it counts the FLUID slots whose closure
character at the bracket point's (T, P) is the token's (`_counted`, W3 rulings §17.2), built at
C_active > 1 for β = 0 and 1 only. At an interior β whose bracket collapses onto a set change
at C_active = 1 on a face with a model per phase (π = 2 = C + 1, T independent of β), the two
sides' slots are joined, the counted one holding β z, and solved once (`_spec_union`, W3 rulings
§17.3); any other collapse at an interior spec is refused `set_change`.

**One component: the saturation route** (X09 registration §4; `_pure`). PH, PS, PBETA and
TBETA with exactly one component of positive amount, on a face whose one model is the
unconfined `FLUID` under `single`, without a given opening, skip the bracket: T_sat(P) (or
P_sat(T)) by Newton on f = ln φ^L − ln φ^V over the smallest and largest roots from Edmister's
seed, safeguarded by a bracket, to |f| ≤ 1e-12 (`_saturation`); no three-root point is
`saturation_absent(<component>, P|T)`. PH, PS compare ŷ = Y/n with y^L, y^V at T_sat: the lever
rule between them, else Newton in T on one root (`_one_phase`). PBETA, TBETA name β's phase by
character, `vapour_like` or `liquid_like` (DECISION X09-WO2-1). The record is
`pure_saturation(<point>, <saturation steps>, <one-phase steps>)`; the closure is the core's.

**A given opening** (`flash_face(..., opening=)`; F5-WO2b design note 5.3, ADR 0064 D3 and
Q5.R5). A delegating method's TP set and starting amounts are its provider's own TP flash:
`opening(z, T, P)` gives the slots, one fixed-set solve polishes them (τ_β removal applies),
and the test follows, with no stage-wise loop: a witness adds no slot, and the report (its
witness included) is returned for the contract to judge. PH and PS bisect over that TP flash
and accept an in-set solve whatever its test reports, without the τ_β closure. No warm start;
TV, PBETA, TBETA are refused (`construct_unavailable(flash_face:<form>:delegated)`).

**Labels** (Q4.R3, R4): ordinals follow `phase.order.order` at every closure. Slots carried in
from a warm start keep their labels within the attempt, each continued by the final slot of its
model nearest its warm composition; a closure whose order differs records
`relabel(<point>: <from>-><to>, ...)` over those slots.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from functools import wraps
from typing import Any, Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.material.phase_id import PhaseId, PhaseSet
from openflowsheet.methods.isotherm import IsothermRefusedError, out_of_domain
from openflowsheet.methods.phase_model import (
    LIQUID_LIKE_ABOVE,
    Field,
    PhaseModelEvaluator,
    held_root,
)
from openflowsheet.phase import exclusion
from openflowsheet.phase.entering import EnteringSlots, entering_columns
from openflowsheet.phase.labels import FLUID_FAMILIES, adsorbed, chain_head, label, pure_solid
from openflowsheet.phase.lockstep import prefetched
from openflowsheet.phase.order import TAU_COMP, Ordered, SlotKey, order
from openflowsheet.phase.pure_saturation import (
    _Beyond,
    _edmister_t,
    _one_phase,
    _Saturation,
    _saturation,
    _SaturationRefusedError,
)
from openflowsheet.phase.rachford_rice import _rachford_rice, _RRNotConvergedError
from openflowsheet.phase.stability import (
    ActivePhase,
    TangentPlaneReport,
    Witness,
    tangent_plane,
    within_tau_beta,
)
from openflowsheet.phase.types import FlashError, FlashRefusedError
from openflowsheet.registry.tokens import Coded

__all__ = [
    "R",
    "SS_STEPS",
    "TAU_BETA",
    "FaceFlash",
    "FaceRows",
    "Slot",
    "carries",
    "claimed_face",
    "flash_face",
    "implicit_rows",
    "next_slot",
    "solve_set",
    "test_set",
    "tested",
]

type Array = NDArray[np.float64]
#: The spec forms of the face flash (ADR 0064 D1).
type Form = Literal["TP", "PH", "PS", "TV", "PBETA", "TBETA"]
#: A given opening (module docstring): `opening(z, T, P)` -> the slots of the provider's TP flash.
type Opening = Callable[[Array, float, float], Sequence[Slot]]
#: 64-i's key of an end set (`_kappa`), and the key pair an early attempt settles.
type _Kappa = tuple[tuple[str, int], ...]
type _Pair = tuple[_Kappa, _Kappa]
#: A found spec-flash point (`_spec_bracket`): the slots, T, P, residual, Newton steps, test,
#: the labels added and the incipient slot; a found PH or PS point (`_bracketed`) without P.
type _SpecFound = tuple[
    list[Slot], float, float, float, int, TangentPlaneReport, set[PhaseId], Slot | None
]
type _TFound = tuple[list[Slot], float, float, int, TangentPlaneReport, set[PhaseId]]

#: ADR 0064 D1's removal threshold on a slot's amount fraction.
TAU_BETA: Final = 1e-12
#: D1: at most this many successive substitutions before Newton (TP only).
SS_STEPS: Final = 5
#: The gas constant (J/(mol K)), as the face's methods state it.
R: Final = 8.31446261815324
_MAX_NEWTON: Final = 200
_MAX_FALLBACK: Final = 200
_LN_F_TARGET: Final = 1e-10  # D1's ln-fugacity residual target (O-2)
#: The specs whose free variable is T, and those whose free variable is P (ADR 0064 D1).
_FREE_T: Final = ("PH", "PS", "PBETA")
_FREE_P: Final = ("TV", "TBETA")
#: The specs admitted with an active adsorbed slot (PrISMa registration 1.3: h is ruled, so PH
#: joins TP; PS, TV, PBETA, TBETA stay refused, A15).
_ADSORBED_FORMS: Final = ("TP", "PH")
#: ADR 0064 Amendment 4 (64-i): PH and PS attempt the early union; False restores today's
#: `_bracketed` bit for bit (E-F5-11's EU switch).
_EARLY_UNION = True
#: 64-i A1's bounds on the attempt's returned state, recomputed there: the balance rows and the
#: spec row (the ln-fugacity rows take `_LN_F_TARGET`).
_EARLY_BALANCE: Final = 1e-11
_EARLY_SPEC: Final = 1e-11
#: X09 registration §4: PH, PS, PBETA and TBETA at C_active = 1 take the saturation route; False
#: restores the core's bracket for them (a seam, as `_EARLY_UNION`; DECISION X09-WO2-7).
_PURE_SATURATION = True
#: §4's PBETA and TBETA phase on a `single` face: β is the amount fraction on the roots of this
#: character (DECISION X09-WO2-1).
_CHARACTERS: Final = ("liquid_like", "vapour_like")


@dataclass(frozen=True, slots=True)
class Slot:
    """One active slot: its id (within the attempt), phase model, held root and amounts (C,)."""

    phase: PhaseId
    model: str
    root: int
    n: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class FaceFlash:
    """The point: slots in canonical order, the equilibrium and its records."""

    slots: tuple[Slot, ...]
    signature: PhaseSet
    temperature: float
    pressure: float
    stability: TangentPlaneReport
    order: Ordered
    characters: tuple[str | None, ...]
    pi: tuple[float, ...]
    v: tuple[float, ...]
    rho: tuple[float, ...]
    records: tuple[str, ...]
    residual: float
    iterations: int
    #: PBETA, TBETA at β = 0 or 1: the incipient phase, its `n` the composition W (Σ W = 1);
    #: out of `slots` and the signature, and out of the repr (DECISION F5-W2b-2).
    incipient: Slot | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class FaceRows:
    """D1's implicit-function theorem at a converged set (`implicit_rows`): derivatives over the
    columns θ = (z_1, ..., z_C, value, fixed). `value` is T for TP and the spec value otherwise
    (Y for PH, PS; V for TV; β for PBETA, TBETA); `fixed` is P, or T for TV and TBETA."""

    #: (C + 2,): dT/dθ.
    temperature: Array
    #: (π, C, C + 2): d n_{p,i}/dθ, rows of components outside the support +0.0.
    amounts: Array
    #: The spec row at the state, unscaled: Σ_p n_p y_p − Y (J or J/K) for PH, PS, Σ_p n_p v_p −
    #: V (m³) for TV, n_<phase> − β n (mol) for PBETA, TBETA, Σ W − 1 with an incipient slot;
    #: +0.0 at TP.
    residual: float
    #: (C + 2,): dP/dθ (F5-W2c2).
    pressure: Array | None = None
    #: (C, C + 2): dW/dθ of the incipient slot's composition (`FaceFlash.incipient.n`), rows
    #: outside its support +0.0; None without one (DECISION F5-W2c2-2).
    incipient: Array | None = None
    #: With `entering`: the components at zero amount whose column is not the derivative
    #: (`phase.entering`); empty without it. At a conserved basis always (`phase.reactive`).
    no_derivative: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class _At:
    ln_phi: Array
    d_n: Array
    d_t: Array
    h: float
    h_t: float
    h_n: Array
    s: float
    s_t: float
    s_n: Array
    v: float
    rho: float
    pi: float
    d_p: Array
    v_t: float
    v_p: float
    v_n: Array


def _at(face: PhaseModelEvaluator, model: str, t: float, p: float, n: Array, root: int) -> _At:
    values = face.evaluate(model, np.array([t]), np.array([p]), np.asarray(n, dtype=float)[None])
    read = held_root(values, root)  # the held root on its density branch (rulings §12)
    if read is None:
        # a face that records its method's refusal (`DelegatedFace.refusals`) names it (F5-WO2b
        # note 5.3, R3: the Newton line search already backtracks from an iterate raising here)
        refused = getattr(face, "refusals", {}).get((model, 0))
        if refused is not None:
            raise FlashError(f"{model} refused at T = {t!r} K, P = {p!r} Pa: {refused}")
        # X08 review ruling 1 (Q3): the `root_absent` notice's code leads the message
        raise FlashError(f"root_absent: {model} root {root} is absent at T = {t!r} K, P = {p!r} Pa")
    return _At(
        values.ln_phi.value[read, 0],
        values.ln_phi.d_n[read, 0],
        values.ln_phi.d_t[read, 0],
        float(values.h.value[read, 0]),
        float(values.h.d_t[read, 0]),
        values.h.d_n[read, 0],
        float(values.s.value[read, 0]),
        float(values.s.d_t[read, 0]),
        values.s.d_n[read, 0],
        float(values.v.value[read, 0]),
        float(values.rho.value[read, 0]),
        float(values.character[read, 0]),
        values.ln_phi.d_p[read, 0],
        float(values.v.d_t[read, 0]),
        float(values.v.d_p[read, 0]),
        values.v.d_n[read, 0],
    )


def carries(face: PhaseModelEvaluator, model: str) -> NDArray[np.bool_]:
    """The components `model` holds (C,): {k} for a pure solid `SOLID(<k>)` (F5-W2d), its
    declared support (Q4.R8), else every component."""
    solid = pure_solid(model)
    if solid is not None:
        return np.array([c == solid for c in face.components], dtype=bool)
    declared = getattr(face, "supports", None)
    support = None if declared is None else declared.get(model)
    if support is None:
        return np.ones(len(face.components), dtype=bool)
    return np.array([c in support for c in face.components], dtype=bool)


def _check_heads(face: PhaseModelEvaluator) -> None:
    """Each fluid model's name is the head `labels.chain_head` gives its declared support beside
    its family's unconfined model (the family's first), and the heads are distinct (Q4.R8). A
    family's first model whose declared support is proper takes the scalar test
    (`stability.scalar_component`) and must hold one component: with several it is refused
    `construct_unavailable(confined_support:<family>:several)`, `chain_head`'s code (F5-WO2b
    design note 5.3). A sorbent an adsorbed model confines (Q8.R7) is outside every fluid
    model, so the support counts against the components no adsorbed model confines."""
    unconfined: dict[str, tuple[str, ...]] = {}
    heads: set[PhaseId] = set()
    sorbents, no = _confinement(face).values(), np.zeros(len(face.components), dtype=bool)
    fluid = len(face.components) - int(np.logical_or.reduce([*sorbents, no]).sum())
    for model in face.phase_models:
        family = model.partition("(")[0]
        if family not in FLUID_FAMILIES:
            continue
        mask = carries(face, model)
        support = tuple(c for c, held in zip(face.components, mask, strict=True) if held)
        if family not in unconfined and 1 < len(support) < fluid:
            raise FlashRefusedError(
                Coded(
                    "construct_unavailable",
                    {
                        "construct": f"confined_support:{family}:several",
                        "foundation": "design-lane",
                    },
                )
            )
        head = chain_head(family, support, unconfined.setdefault(family, support))
        if head in heads or head != label(model):
            raise ValueError(
                f"phase model {model} with support {support} heads {head.render()}: Q4.R8 allows "
                "one unconfined model per family and names a confined chain by its support"
            )
        heads.add(head)


def _adsorbed(face: PhaseModelEvaluator) -> dict[str, NDArray[np.bool_]]:
    """The adsorbed models `SOLID(model=<id>)` (Q8.R7), each with its confined components (C,):
    those it holds and no other model holds. One without a confined component is a solid
    solution, refused (owner the design lane)."""
    out = _confinement(face)
    for model, confined in out.items():
        if not confined.any():
            raise FlashRefusedError(
                Coded(
                    "construct_unavailable",
                    {"construct": f"phase_model:{model}", "foundation": "design-lane"},
                )
            )
    return out


def _confinement(face: PhaseModelEvaluator) -> dict[str, NDArray[np.bool_]]:
    """Each adsorbed model with the components it holds and no other model holds (C,), empty
    for a solid solution (`_adsorbed` refuses that)."""
    out: dict[str, NDArray[np.bool_]] = {}
    for model in face.phase_models:
        if adsorbed(model) is None:
            continue
        others = np.zeros(len(face.components), dtype=bool)
        for other in face.phase_models:
            if other != model:
                others |= carries(face, other)
        out[model] = carries(face, model) & ~others
    return out


def _active_adsorbed(face: PhaseModelEvaluator, z: Array) -> dict[str, NDArray[np.bool_]]:
    """The adsorbed models whose sorbent is not dormant in `z` (Q8.R7, Q1.R4: a feed amount
    `!= 0.0`)."""
    return {m: mask for m, mask in _adsorbed(face).items() if bool((z[mask] != 0.0).any())}


def _adsorbed_start(
    face: PhaseModelEvaluator, model: str, confined: NDArray[np.bool_], z: Array, t: float, p: float
) -> Slot:
    """An active adsorbed slot's start: the whole sorbent and 1e-3 of each adsorbate's feed,
    the share cut by 1e-3 until the model's root is present (a Langmuir θ below 1)."""
    adsorbates = carries(face, model) & ~confined & (z > 0.0)
    share = 1e-3
    for _ in range(8):
        n = np.where(confined, z, 0.0)
        n[adsorbates] = share * z[adsorbates]
        root, gibbs, _ = _least_gibbs_root(face, model, t, p, n)
        if math.isfinite(gibbs):
            return Slot(label(model), model, root, tuple(float(x) for x in n))
        share *= 1e-3
    raise FlashError(f"{model}: no present root at a start of 1e-24 adsorbate share")


def _least_gibbs_root(
    face: PhaseModelEvaluator, model: str, t: float, p: float, n: Array, held: int | None = None
) -> tuple[int, float, int | None]:
    """The present root of least Σ n_i ln φ_i at `n`, that value, and the root a slot holding
    `held` reads at the same evaluation (`held_root`; None when `held` is None or it reads none)."""
    values = face.evaluate(model, np.array([t]), np.array([p]), np.asarray(n, dtype=float)[None])
    weights = np.where(n > 0.0, n, 0.0)
    gibbs = np.where(
        values.present[:, 0], np.nansum(values.ln_phi.value[:, 0, :] * weights, axis=1), np.inf
    )
    root = int(np.argmin(gibbs))
    resolved = None if held is None else held_root(values, held)
    return root, float(gibbs[root]), resolved


# -- equilibrium at a fixed set ---------------------------------------------------------------


def _ln_f(at: _At, n: Array, on: NDArray[np.bool_]) -> Array:
    return np.log(n[on]) - math.log(n[on].sum()) + at.ln_phi[on]


def solve_set(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    pressure: float,
    temperature: float,
    form: Form,
    target: float = 0.0,
    *,
    successive: int = 0,
    incipient: Slot | None = None,
    model: str | None = None,
    removals: list[tuple[str, float]] | None = None,
) -> tuple[list[Slot], float, float, int, list[str]]:
    """Equilibrium of `slots` at feed `z` (module docstring): the surviving slots, T, the final
    ln-fugacity residual, the Newton iterations and the removal records. `target` is the
    extensive H or S (native, J or J/K) for PH or PS, V (m³) for TV, β for PBETA and TBETA
    (the amount fraction of `model`'s slots). For TV and TBETA `pressure` is the start of P,
    `temperature` the fixed T, and P is returned in T's place. An `incipient` slot (the phase
    absent at β = 0 or alone at β = 1, its `n` a composition W) is solved in ADR 0064 D1's form
    and returned last; the set it joins is the bulk, and no spec row counts a model. Each
    removal of a vanished slot is also appended to `removals` (when given) as data: the slot's
    label and its amount fraction, the record's text without its rendering (X08-WO6)."""
    records: list[str] = []
    # a state-determined order, so the arithmetic does not depend on how the set was reached
    # (Q4.A1: trials forward and reversed give bitwise permutations)
    models = face.phase_models
    slots = sorted(slots, key=lambda s: (models.index(s.model), tuple(_x(s))))
    t = temperature
    float(z.sum())
    call = _SetCall(face, z, pressure, form, target, model, records, removals)
    slots = _successive(call, slots, t, successive)
    if incipient is not None:
        solved, t, residual, iterations = _incipient_solve(call, slots, incipient, t)
        return solved, t, residual, iterations, records
    return _fallbacks(call, slots, t)


@dataclass(frozen=True, slots=True)
class _SetCall:
    """`solve_set`'s arguments that its steps share (DECISION CH07-M1-1); `records` and
    `removals` are the call's lists, appended to in place."""

    face: PhaseModelEvaluator
    z: Array
    pressure: float
    form: Form
    target: float
    model: str | None
    records: list[str]
    removals: list[tuple[str, float]] | None


def _successive(call: _SetCall, slots: list[Slot], t: float, successive: int) -> list[Slot]:
    """`successive` substitution steps before the Newton."""
    for _ in range(successive):
        try:
            slots = _substitution(call.face, slots, call.z, call.pressure, t, call.records)
        except _RRNotConvergedError as failed:  # codex RR1-Q b: a failed substitution
            raise FlashError(f"successive substitution: Rachford-Rice {failed}") from None
    return slots


def _incipient_solve(
    call: _SetCall, slots: list[Slot], incipient: Slot, t: float
) -> tuple[list[Slot], float, float, int]:
    """The Newton of the bulk beside an incipient slot (ADR 0064 D1); a vanished bulk slot is a
    `FlashError`."""
    face, z, pressure, form, target = call.face, call.z, call.pressure, call.form, call.target
    try:
        solved, t, residual, iterations = _newton(
            face, [*slots, incipient], z, pressure, t, form, target, incipient=True
        )
    except _VanishedError:
        raise FlashError(f"a bulk slot vanished beside {incipient.model}") from None
    return solved, t, residual, iterations


def _fallbacks(
    call: _SetCall, slots: list[Slot], t: float
) -> tuple[list[Slot], float, float, int, list[str]]:
    """The Newton, with a substitution step after each stall (at most `_MAX_FALLBACK`) and a
    vanished slot removed and recorded."""
    face, z, pressure, form, target = call.face, call.z, call.pressure, call.form, call.target
    fallbacks = 0
    while True:
        try:
            solved, t, residual, iterations = _newton(
                face, slots, z, pressure, t, form, target, model=call.model
            )
            return solved, t, residual, iterations, call.records
        except _NotDescentError as stalled:
            fallbacks += 1
            if fallbacks > _MAX_FALLBACK:
                raise FlashError(f"no Gibbs descent after {_MAX_FALLBACK} substitutions") from None
            slots = _substituted(call, stalled.slots, t)
        except _VanishedError as gone:
            slots = _removed(call, slots, gone)


def _substituted(call: _SetCall, stalled: list[Slot], t: float) -> list[Slot]:
    """`_fallbacks`' substitution step from a stalled Newton's slots (called while the stall is
    handled)."""
    try:
        slots = _substitution(call.face, stalled, call.z, call.pressure, t, call.records)
    except _RRNotConvergedError as failed:  # codex RR1-Q b: a failed substitution
        raise FlashError(f"fallback substitution: Rachford-Rice {failed}") from None
    if not slots:
        raise FlashError("every slot vanished") from None
    return slots


def _removed(call: _SetCall, slots: list[Slot], gone: _VanishedError) -> list[Slot]:
    """`_fallbacks`' removal of a vanished slot, recorded (called while it is handled)."""
    records, removals = call.records, call.removals
    slot = slots[gone.index]
    records.append(f"removed {slot.phase.render()}: amount fraction {gone.fraction!r}")
    if removals is not None:
        removals.append((slot.phase.render(), float(gone.fraction)))
    slots = [s for k, s in enumerate(slots) if k != gone.index]
    slots = [replace(s, n=tuple(gone.n[k])) for k, s in enumerate(slots)]
    if not slots:
        raise FlashError("every slot vanished") from None
    return slots


def _substitution(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    pressure: float,
    t: float,
    records: list[str],
) -> list[Slot]:
    """One successive substitution: φ at the slots' compositions, β from Rachford-Rice, then
    x_{p,i} = z_i / (φ_{p,i} E_i); a slot with β ≤ τ_β n is removed. Rachford-Rice's
    `_RRNotConvergedError` passes through before any record or removal."""
    on = z > 0.0
    ats = [_at(face, s.model, t, pressure, np.asarray(s.n), s.root) for s in slots]
    ln_phi = np.array([a.ln_phi[on] for a in ats])
    for p, slot in enumerate(slots):
        outside = ~carries(face, slot.model)[on]
        if outside.any():  # a confined slot: 1/φ = 0 outside its support (Q4.R8)
            ln_phi[p, outside] = np.inf
    beta = _rachford_rice(ln_phi, z[on])
    shift = np.max(-ln_phi, axis=0)
    a = np.exp(-ln_phi - shift)
    e = beta @ a
    kept: list[Slot] = []
    for p, slot in enumerate(slots):
        if beta[p] <= TAU_BETA * float(z.sum()):
            records.append(f"removed {slot.phase.render()}: beta {beta[p]!r} (SS)")
            continue
        amounts = np.zeros_like(z)
        amounts[on] = beta[p] * z[on] * a[p] / e
        kept.append(replace(slot, n=tuple(float(x) for x in amounts)))
    return kept


class _NotDescentError(Exception):
    """TP: the Newton direction gives no Gibbs descent (an indefinite Hessian far from the
    solution); the caller takes a substitution step, which never raises G."""

    def __init__(self, slots: list[Slot]) -> None:
        super().__init__("no descent")
        self.slots = slots


def _newton_step(jac: Array, r: Array, iterations: int) -> Array:
    """The fixed-set Newton's step `jac⁻¹ (−r)`; a singular system is the Newton's `FlashError`
    (DECISION W3-WO6b-1), never an untyped `LinAlgError`."""
    try:
        return np.asarray(np.linalg.solve(jac, -r), dtype=np.float64)
    except np.linalg.LinAlgError:
        raise FlashError(f"fixed-set Newton: singular step {iterations}") from None


class _VanishedError(Exception):
    def __init__(self, index: int, fraction: float, n: list[Array]) -> None:
        super().__init__(index)
        self.index = index
        self.fraction = fraction
        self.n = n


@dataclass(frozen=True, slots=True)
class _Layout:
    """The unknowns of a fixed set over per-slot supports (Q4.R8; F5-W2a5-2), shared by `_newton`
    and `implicit_rows` (DECISION CH07-D10): `carry[p, j]` slot p holds the j-th feed component;
    the unknowns are those (p, j) in row order (`flat`, `size_u`, `columns[p]` their columns),
    `position[p, j]` j's place among slot p's held components, `first[j]` the first slot holding
    j, `held[p]` the components slot p holds, and `pairs` the equilibrium rows (p, r, j, a, b),
    pairing (p, j) with (r = first[j], j) for p ≥ 1, the row index being the tuple index."""

    carry: NDArray[np.bool_]
    flat: NDArray[np.bool_]
    size_u: int
    columns: list[NDArray[np.intp]]
    position: NDArray[np.intp]
    first: NDArray[np.intp]
    held: list[NDArray[np.intp]]
    pairs: tuple[tuple[int, int, np.intp, int, int], ...]


def _layout(carry: NDArray[np.bool_]) -> _Layout:
    """`_Layout` of `carry` (π slots by the cs support components)."""
    pi, cs = carry.shape[0], carry.shape[-1]
    flat = carry.reshape(-1)
    size_u = int(flat.sum())
    column = np.full(pi * cs, -1)
    column[flat] = np.arange(size_u)
    columns = [column[p * cs : (p + 1) * cs][carry[p]] for p in range(pi)]
    position = np.cumsum(carry, axis=1) - 1  # j's place among slot p's held components
    first = np.argmax(carry, axis=0)  # the first slot holding j
    held = [np.flatnonzero(carry[p]) for p in range(pi)]
    pairs = []
    for p in range(1, pi):
        for j in held[p]:
            r = int(first[j])
            if r == p:
                continue
            pairs.append((p, r, j, int(position[p, j]), int(position[r, j])))
    return _Layout(carry, flat, size_u, columns, position, first, held, tuple(pairs))


def _local_block(dn: Array, own: Array, keep: NDArray[np.bool_], incipient: bool) -> Array:
    """A slot's block of ∂ ln f / ∂ ln n over the support (`own` its amounts there, `dn` its
    ∂ ln φ / ∂n), restricted to the components it holds (`keep`). The incipient slot's rows are
    ln W_i + ln φ_i(W): no normalisation (Σ W = 1 is a row)."""
    cs = own.size
    if incipient:
        block = np.eye(cs) + dn * own[None, :]
    else:
        block = np.eye(cs) - (own / own.sum())[None, :] + dn * own[None, :]
    out: Array = block[np.ix_(keep, keep)]
    return out


@dataclass(frozen=True, slots=True)
class _FixedSet:
    """`_newton`'s invariants for one call: the support `on` (cs components), the π slots and
    their layout, each slot's selection of z's components (`selects`), the incipient slot's
    place `last` (−1 without one), the spec (`form`, `target`, `model`, the row scale), and
    which variable is free (T, P or none)."""

    face: PhaseModelEvaluator
    slots: Sequence[Slot]
    z: Array
    on: NDArray[np.bool_]
    cs: int
    pi: int
    layout: _Layout
    selects: list[NDArray[np.bool_]]
    last: int
    incipient: bool
    form: str
    target: float
    model: str | None
    scale: float
    n_total: float
    free_t: bool
    free_p: bool
    free: bool
    ln_z: Array
    t0: float
    pressure: float


def _fixed_set(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    pressure: float,
    t0: float,
    form: str,
    target: float,
    incipient: bool,
    model: str | None,
) -> _FixedSet:
    """`_FixedSet` of a `_newton` call; a feed component that no slot holds is a `FlashError`."""
    on = z > 0.0
    cs = int(on.sum())
    pi = len(slots)
    free_t = form in _FREE_T
    free_p = form in _FREE_P
    free = free_t or free_p
    n_total = float(z.sum())
    if form in ("PBETA", "TBETA"):
        scale = n_total
    elif form == "TV":
        scale = abs(target)
    else:
        scale = R * t0 * n_total if form == "PH" else R * n_total
    last = pi - 1 if incipient else -1  # the incipient slot (β = 0: its unknowns are ln W)
    # carry[p, j]: slot p holds the j-th feed component (Q4.R8); the unknowns are those (p, j)
    carry = np.array([carries(face, s.model)[on] for s in slots])
    if not bool(carry.any(axis=0).all()):
        raise FlashError("a feed component is held by no slot")
    layout = _layout(carry)
    selects = []
    for p in range(pi):
        select = on.copy()
        select[on] = carry[p]
        selects.append(select)
    return _FixedSet(
        face,
        slots,
        z,
        on,
        cs,
        pi,
        layout,
        selects,
        last,
        incipient,
        form,
        target,
        model,
        scale,
        n_total,
        free_t,
        free_p,
        free,
        np.log(z[on]),
        t0,
        pressure,
    )


def _start_u(fs: _FixedSet) -> Array:
    """The start's unknowns, z's support covered (`_newton`'s docstring, W3 rulings §14.1)."""
    carry = fs.layout.carry
    start = np.array([np.asarray(s.n)[fs.on] for s in fs.slots])
    bare = ~((start != 0.0) & carry).any(axis=0)  # every slot carrying j holds 0.0 of it
    if bare.any():
        totals = np.array([float(np.asarray(s.n).sum()) for s in fs.slots])
        seed = np.outer(totals, fs.z[fs.on] / fs.n_total)
        start[carry & bare[None, :]] = seed[carry & bare[None, :]]
    return np.concatenate([np.log(start[p][carry[p]]) for p in range(fs.pi)])


def _grid(fs: _FixedSet, u: Array) -> Array:
    """u on the (π, cs) grid, −inf where a slot holds nothing."""
    out: Array = np.full(fs.pi * fs.cs, -np.inf)
    out[fs.layout.flat] = u
    return out.reshape(fs.pi, fs.cs)


def _feasible(fs: _FixedSet, u: Array) -> Array:
    """TP: each component's amounts scaled onto its balance (exact in ln n)."""
    if fs.free:
        return u
    full = _grid(fs, u)
    total = np.log(np.exp(full).sum(axis=0))
    out: Array = (full + (fs.ln_z - total)[None, :]).reshape(-1)[fs.layout.flat]
    return out


def _slot_states(fs: _FixedSet, u: Array, free_value: float) -> tuple[list[Array], list[_At]]:
    """The slots' amounts at u and their `_at` reads at the iterate's T and P."""
    t, p_at = (fs.t0, free_value) if fs.free_p else (free_value, fs.pressure)
    full = _grid(fs, u)
    amounts = []
    for p in range(fs.pi):
        n = np.zeros_like(fs.z)
        n[fs.on] = np.exp(full[p])  # exp(−inf) = +0.0 outside a confined slot's support
        amounts.append(n)
    prefetched(fs.face, t, p_at, [(s.model, amounts[p]) for p, s in enumerate(fs.slots)])
    ats = [_at(fs.face, s.model, t, p_at, amounts[p], s.root) for p, s in enumerate(fs.slots)]
    return amounts, ats


def _system(fs: _FixedSet, u: Array, free_value: float) -> tuple[Array, Array, list[Array], float]:
    """The scaled rows, their Jacobian, the amounts and G at u and the free variable's value."""
    on = fs.on
    amounts, ats = _slot_states(fs, u, free_value)
    size = fs.layout.size_u + (1 if fs.free else 0)
    rows: list[float] = []
    jac = np.zeros((size, size))
    local = []
    for p, at in enumerate(ats):
        dn = at.d_n[np.ix_(np.flatnonzero(on), np.flatnonzero(on))]
        local.append(_local_block(dn, amounts[p][on], fs.layout.carry[p], p == fs.last))
    ln_f = [_ln_f(at, amounts[p], fs.selects[p]) for p, at in enumerate(ats)]
    if fs.incipient:
        last = fs.last
        ln_f[last] = np.log(amounts[last][fs.selects[last]]) + ats[last].ln_phi[fs.selects[last]]
    gibbs = float(sum(amounts[p][fs.selects[p]] @ ln_f[p] for p in range(fs.pi)))
    row = _equilibrium_rows(fs, ats, ln_f, local, rows, jac)
    row = _balance_rows(fs, amounts, rows, jac, row)
    _spec_row(fs, ats, amounts, rows, jac, row)
    return np.array(rows), jac, amounts, gibbs


def _equilibrium_rows(
    fs: _FixedSet,
    ats: list[_At],
    ln_f: list[Array],
    local: list[Array],
    rows: list[float],
    jac: Array,
) -> int:
    """ln f_{p,j} − ln f_{r,j} over `fs.layout.pairs`; returns the next row."""
    on, columns = fs.on, fs.layout.columns
    for row, (p, r, j, a, b) in enumerate(fs.layout.pairs):
        rows.append(ln_f[p][a] - ln_f[r][b])
        jac[row, columns[p]] = local[p][a]
        jac[row, columns[r]] -= local[r][b]
        if fs.free_t:
            jac[row, -1] = ats[p].d_t[on][j] - ats[r].d_t[on][j]
        elif fs.free_p:
            jac[row, -1] = ats[p].d_p[on][j] - ats[r].d_p[on][j]
    return len(fs.layout.pairs)


def _balance_rows(
    fs: _FixedSet, amounts: list[Array], rows: list[float], jac: Array, row: int
) -> int:
    """The bulk's component balances, relative to z; returns the next row."""
    on, last, held = fs.on, fs.last, fs.layout.held
    zs = fs.z[on]
    balance = sum(a[on] for k, a in enumerate(amounts) if k != last) - zs
    rows.extend(balance / zs)
    for p in range(fs.pi):
        if p != last:
            jac[row + held[p], fs.layout.columns[p]] = (amounts[p][on] / zs)[held[p]]
    return row + fs.cs


def _spec_row(
    fs: _FixedSet, ats: list[_At], amounts: list[Array], rows: list[float], jac: Array, row: int
) -> None:
    """The spec row (none at TP); the incipient slot's Σ_i W_i = 1 takes its place."""
    if fs.incipient:  # Σ_i W_i = 1 replaces the spec row
        w = amounts[fs.last][fs.on]
        jac[row, fs.layout.columns[fs.last]] = w[fs.layout.carry[fs.last]]
        rows.append(float(w.sum()) - 1.0)
    elif fs.form == "TV":
        rows.append(_tv_row(fs, ats, amounts, jac, row))
    elif fs.form in ("PBETA", "TBETA"):
        rows.append(_beta_row(fs, amounts, jac, row))
    elif fs.free_t:
        rows.append(_extensive_row(fs, ats, amounts, jac, row))


def _tv_row(fs: _FixedSet, ats: list[_At], amounts: list[Array], jac: Array, row: int) -> float:
    """TV's scaled volume row."""
    on, columns, carry, scale = fs.on, fs.layout.columns, fs.layout.carry, fs.scale
    value = 0.0
    for p, at in enumerate(ats):
        own = amounts[p][on]
        big = own.sum()
        value += big * at.v
        jac[row, columns[p]] = ((at.v + big * at.v_n[on]) * own / scale)[carry[p]]
        jac[row, -1] += big * at.v_p / scale
    return (value - fs.target) / scale


def _beta_row(fs: _FixedSet, amounts: list[Array], jac: Array, row: int) -> float:
    """PBETA's and TBETA's scaled row: the amount fraction of `fs.model`'s slots."""
    on, columns, carry, scale = fs.on, fs.layout.columns, fs.layout.carry, fs.scale
    value = 0.0
    for p, s in enumerate(fs.slots):
        if s.model == fs.model:
            own = amounts[p][on]
            value += own.sum()
            jac[row, columns[p]] = (own / scale)[carry[p]]
    return (value - fs.target * fs.n_total) / scale


def _extensive_row(
    fs: _FixedSet, ats: list[_At], amounts: list[Array], jac: Array, row: int
) -> float:
    """PH's and PS's scaled enthalpy or entropy row."""
    on, columns, carry, scale = fs.on, fs.layout.columns, fs.layout.carry, fs.scale
    name = "h" if fs.form == "PH" else "s"
    value = 0.0
    for p, at in enumerate(ats):
        own = amounts[p][on]
        big = own.sum()
        v, v_t, v_n = (at.h, at.h_t, at.h_n) if name == "h" else (at.s, at.s_t, at.s_n)
        value += big * v
        jac[row, columns[p]] = ((v + big * v_n[on]) * own / scale)[carry[p]]
        jac[row, -1] += big * v_t / scale
    return (value - fs.target) / scale


def _vanished(fs: _FixedSet, amounts: list[Array]) -> None:
    """`_VanishedError` for the bulk slot of least amount fraction below τ_β."""
    betas = [a.sum() / fs.n_total for a in amounts]
    if fs.incipient:
        betas[fs.last] = math.inf
    small = int(np.argmin(betas))
    if betas[small] < TAU_BETA:
        raise _VanishedError(small, betas[small], [a for k, a in enumerate(amounts) if k != small])


def _step_length(fs: _FixedSet, du: Array, dt: float, t: float) -> float:
    """The Newton step's first trial length: |Δ ln n| ≤ 5, |ΔT or ΔP| ≤ 5 % of its value."""
    big = float(np.max(np.abs(du)))
    lam = min(1.0, 5.0 / big) if big > 0 else 1.0
    if fs.free and abs(dt) * lam > 0.05 * t:
        lam = 0.05 * t / abs(dt)
    return lam


_Trial = tuple[Array, float, Array, Array, list[Array], float, float]


def _line_search(
    fs: _FixedSet,
    u: Array,
    t: float,
    du: Array,
    dt: float,
    lam: float,
    norm: float,
    gibbs: float,
) -> tuple[_Trial | None, str | None]:
    """The backtracking line search from `lam`: the accepted trial (u, λ, r, J, amounts, G, |r|)
    or None, and the last `root_absent` text backtracked from (None if none)."""
    absent: str | None = None  # X08 review ruling 1 (Q3): a `root_absent` backtracked from
    for _ in range(40 if fs.free else 12):
        try:
            trial = _feasible(fs, u + lam * du)
            r2, jac2, amounts2, gibbs2 = _system(fs, trial, t + lam * dt)
        except FlashError as error:
            absent = str(error) if str(error).startswith("root_absent: ") else absent
            lam *= 0.5
            continue
        norm2 = float(np.linalg.norm(r2))
        if fs.free:
            better = norm2 < norm or norm2 <= 1e-14
        else:  # D1: Gibbs descent at TP; at the floor of G the residual decides
            floor = 1e-13 * (abs(gibbs) + float(fs.z.sum()))
            better = gibbs2 < gibbs - floor or (gibbs2 <= gibbs + floor and norm2 < norm)
        if better:
            return (trial, lam, r2, jac2, amounts2, gibbs2, norm2), absent
        lam *= 0.5
    return None, absent


def _unaccepted(
    fs: _FixedSet, eq: float, norm: float, absent: str | None, amounts: list[Array]
) -> None:
    """No trial accepted: returns where the iterate is converged, else raises the stall
    (`_NotDescentError` at TP, `FlashError` otherwise)."""
    if eq <= _LN_F_TARGET and norm <= 1e-11:
        return
    if not fs.free:
        raise _NotDescentError(
            [replace(s, n=tuple(float(x) for x in amounts[p])) for p, s in enumerate(fs.slots)]
        )
    reason = "" if absent is None else f"; {absent}"  # the code reaches the record
    raise FlashError(f"fixed-set Newton stalled at |r| = {norm!r}{reason}")


def _newton(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    pressure: float,
    t0: float,
    form: str,
    target: float,
    *,
    incipient: bool = False,
    model: str | None = None,
) -> tuple[list[Slot], float, float, int]:
    """The fixed-set Newton (module docstring). For TV and TBETA `pressure` is the start of the
    free P and `t0` the fixed T; the free variable (T, or P) is returned in T's place.

    The start covers z's support (W3 rulings §14.1, W3-D3-1b): a feed component that every slot
    carrying it holds at exactly 0.0 is seeded in each such slot p at (z_j / Σ_k z_k) S_p, S_p the
    slot's total as given (an incipient slot's W total); with every such S_p = 0.0 it stays 0.0.
    Without the seed its ln n is −inf in every slot, and no call returns (TP: NaN amounts, then
    `root_absent`), so every call that returned before the seed returns the same bits. A singular
    Newton system is the Newton's `FlashError`, as its step cap (DECISION W3-WO6b-1)."""
    fs = _fixed_set(face, slots, z, pressure, t0, form, target, incipient, model)
    n_eq = fs.layout.size_u - fs.cs
    u = _feasible(fs, _start_u(fs))
    t = pressure if fs.free_p else t0
    iterations = 0
    r, jac, amounts, gibbs = _system(fs, u, t)
    norm = float(np.linalg.norm(r))
    while True:
        _vanished(fs, amounts)
        eq = float(np.max(np.abs(r[:n_eq]))) if n_eq else 0.0
        if iterations >= _MAX_NEWTON:
            raise FlashError(f"fixed-set Newton: {iterations} steps, |r| = {norm!r}")
        step = _newton_step(jac, r, iterations)
        du = step[: fs.layout.size_u]
        dt = float(step[-1]) if fs.free else 0.0
        lam = _step_length(fs, du, dt, t)
        accepted, absent = _line_search(fs, u, t, du, dt, lam, norm, gibbs)
        iterations += 1
        if accepted is None:
            _unaccepted(fs, eq, norm, absent, amounts)
            break
        trial, lam, r, jac, amounts, gibbs, norm2 = accepted
        u, t = trial, t + lam * dt
        converged = norm2 <= 1e-13 or (lam == 1.0 and float(np.max(np.abs(step))) <= 1e-15)
        norm = norm2
        if converged:
            break
    eq = float(np.max(np.abs(r[:n_eq]))) if n_eq else 0.0
    if not fs.free and fs.pi == 1:  # TP, one slot: the balance is n = z, set bitwise (F5-W2a3-3)
        amounts = [z.copy()]
    solved = [replace(s, n=tuple(float(x) for x in amounts[p])) for p, s in enumerate(slots)]
    return solved, t, eq, iterations


@dataclass(frozen=True, slots=True)
class _Implicit:
    """`implicit_rows`'s invariants for one call: the support (`on`, `index`, cs of `count`
    components), the slots `every` (the bulk's π, then the incipient slot at `last`, −1 without
    one) with their layout and `amounts`, the spec (`form`, `target`, `d_target`, `phase`, the
    property `name` of the spec row) and which variable is free; θ has `width` = count + 2
    columns (z, then the spec value, then the fixed T or P)."""

    on: NDArray[np.bool_]
    index: NDArray[np.intp]
    cs: int
    count: int
    width: int
    pi: int
    layout: _Layout
    last: int
    free_t: bool
    free_p: bool
    free: bool
    form: Form
    target: float
    d_target: tuple[Array, float] | None
    phase: str | None
    n_total: float
    slots: Sequence[Slot]
    every: list[Slot]
    incipient: Slot | None
    amounts: list[Array]
    name: str


def _implicit(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    form: Form,
    target: float,
    d_target: tuple[Array, float] | None,
    phase: str | None,
    incipient: Slot | None,
) -> _Implicit:
    """`_Implicit` of an `implicit_rows` call."""
    on = z > 0.0
    index = np.flatnonzero(on)
    pi, count = len(slots), z.size
    every = [*slots, incipient] if incipient is not None else list(slots)
    cs, size_p = index.size, len(every)
    last = size_p - 1 if incipient is not None else -1  # the incipient slot's place
    free_t = form in _FREE_T
    free_p = form in _FREE_P
    free = free_t or free_p
    width = count + 2
    name = "h" if form == "PH" else "v" if form == "TV" else "s"
    # carry[p, j]: slot p holds the j-th feed component; the unknowns are those (p, j)
    carry = np.array([carries(face, s.model)[on] for s in every])
    layout = _layout(carry)
    amounts = [np.asarray(s.n, dtype=float) for s in every]
    n_total = float(z.sum())
    return _Implicit(
        on,
        index,
        cs,
        count,
        width,
        pi,
        layout,
        last,
        free_t,
        free_p,
        free,
        form,
        target,
        d_target,
        phase,
        n_total,
        slots,
        every,
        incipient,
        amounts,
        name,
    )


def _face_fields(
    ctx: _Implicit, face: PhaseModelEvaluator, temperature: float, pressure: float
) -> list[tuple[Field, Field]]:
    """Each slot's ln φ and spec property at its held root; an absent root is `root_absent`."""
    fields = []
    for s, n in zip(ctx.every, ctx.amounts, strict=True):
        values = face.evaluate(s.model, np.array([temperature]), np.array([pressure]), n[None])
        read = held_root(values, s.root)  # the held root on its density branch (rulings §12)
        if read is None:
            raise FlashError(  # X08 review ruling 1 (Q3): the notice's code leads
                f"root_absent: {s.model} root {s.root} is absent at T = {temperature!r} K"
            )
        fields.append((values.ln_phi.take(np.array([read])), getattr(values, ctx.name).take(
            np.array([read]))))  # fmt: skip
    return fields


def _implicit_equilibrium(
    ctx: _Implicit,
    fields: list[tuple[Field, Field]],
    local: list[Array],
    j_u: Array,
    j_theta: Array,
) -> int:
    """The equilibrium rows' columns in J_u and J_θ (`ctx.layout.pairs`); returns the next row."""
    on, count, columns = ctx.on, ctx.count, ctx.layout.columns
    for row, (p, r, j, a, b) in enumerate(ctx.layout.pairs):
        ln_phi, other = fields[p][0], fields[r][0]
        j_u[row, columns[p]] = local[p][a]
        j_u[row, columns[r]] -= local[r][b]
        d_t = ln_phi.d_t[0, 0][on][j] - other.d_t[0, 0][on][j]
        d_p = ln_phi.d_p[0, 0][on][j] - other.d_p[0, 0][on][j]
        if ctx.free_p:
            j_u[row, -1] = d_p
            j_theta[row, count + 1] = d_t
        else:
            if ctx.free_t:
                j_u[row, -1] = d_t
            else:
                j_theta[row, count] = d_t
            j_theta[row, count + 1] = d_p
    return len(ctx.layout.pairs)


def _implicit_balance(ctx: _Implicit, j_u: Array, j_theta: Array, row: int) -> int:
    """The balance rows' columns in J_u and J_θ (the incipient slot's β column at its
    boundary); returns the next row."""
    on, index, cs, held, columns = ctx.on, ctx.index, ctx.cs, ctx.layout.held, ctx.layout.columns
    last = ctx.last
    for p, n in enumerate(ctx.amounts):
        if p != last:
            j_u[row + held[p], columns[p]] = n[on][held[p]]
    j_theta[row : row + cs, index] = -np.eye(cs)
    if ctx.incipient is not None:  # its amount ±(β − β_b) n W: the β column only, at the boundary
        sign = 1.0 if ctx.target == 0.0 else -1.0  # + at β_b = 0, − at β_b = 1 (W3 rulings §17.2)
        j_theta[row + held[last], ctx.count] = (
            sign * ctx.n_total * ctx.amounts[last][on][held[last]]
        )
    return row + cs


def _implicit_spec(
    ctx: _Implicit, fields: list[tuple[Field, Field]], j_u: Array, j_theta: Array, row: int
) -> float:
    """The spec row's columns in J_u and J_θ (Σ W − 1 for an incipient slot); returns its
    residual."""
    on, index, count, held, columns = (
        ctx.on,
        ctx.index,
        ctx.count,
        ctx.layout.held,
        ctx.layout.columns,
    )
    target, n_total, d_target = ctx.target, ctx.n_total, ctx.d_target
    residual = 0.0
    if ctx.incipient is not None:  # Σ_i W_i = 1 replaces the spec row
        last = ctx.last
        j_u[row, columns[last]] = ctx.amounts[last][on][held[last]]
        residual = float(ctx.amounts[last][on].sum()) - 1.0
    elif ctx.form in ("PBETA", "TBETA"):
        total = 0.0
        for p, (s, n) in enumerate(zip(ctx.slots, ctx.amounts, strict=True)):
            if s.model == ctx.phase:
                j_u[row, columns[p]] = n[on][held[p]]
                total += float(n[on].sum())
        j_theta[row, index] = -target
        j_theta[row, count] = -n_total
        residual = total - target * n_total
    elif ctx.free:  # Σ_p n_p y_p − Y, y = h, s or v
        if ctx.form != "TV" and d_target is None:
            raise ValueError("PH and PS rows need the target's partials")
        total = 0.0
        for p, ((_, y), n) in enumerate(zip(fields, ctx.amounts, strict=True)):
            big = float(n[on].sum())
            value = float(y.value[0, 0])
            j_u[row, columns[p]] = ((value + big * y.d_n[0, 0][on]) * n[on])[ctx.layout.carry[p]]
            if ctx.free_p:
                j_u[row, -1] += big * float(y.d_p[0, 0])
                j_theta[row, count + 1] += big * float(y.d_t[0, 0])
            else:
                j_u[row, -1] += big * float(y.d_t[0, 0])
                j_theta[row, count + 1] += big * float(y.d_p[0, 0])
            total += big * value
        if d_target is None:  # TV: V is the column itself
            j_theta[row, count] = -1.0
        else:
            j_theta[row, :count] = -np.asarray(d_target[0], dtype=float)
            j_theta[row, count] = -d_target[1]
        residual = total - target
    return residual


def _implicit_out(ctx: _Implicit, du: NDArray[np.floating[Any]], residual: float) -> FaceRows:
    """`FaceRows` from du/dθ: dT, dP and dn_{p,i} = n_{p,i} du_{p,i} (dW for an incipient slot)."""
    on, index, count, width = ctx.on, ctx.index, ctx.count, ctx.width
    held, columns, amounts, last = ctx.layout.held, ctx.layout.columns, ctx.amounts, ctx.last
    fixed = np.zeros(width)
    fixed[count + 1] = 1.0
    if ctx.free_t:
        d_temperature, d_pressure = du[-1], fixed
    elif ctx.free_p:
        d_temperature, d_pressure = fixed, du[-1]
    else:
        d_temperature = np.zeros(width)
        d_temperature[count] = 1.0
        d_pressure = fixed
    rows = np.zeros((ctx.pi, count, width))
    for p in range(ctx.pi):
        n = amounts[p]
        rows[p, index[held[p]], :] = n[on][held[p]][:, None] * du[columns[p]]
    d_w = None
    if ctx.incipient is not None:
        d_w = np.zeros((count, width))
        w = amounts[last][on][held[last]]
        d_w[index[held[last]], :] = w[:, None] * du[columns[last]]
    return FaceRows(d_temperature, rows, residual, d_pressure, d_w)


def implicit_rows(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    pressure: float,
    temperature: float,
    form: Form,
    target: float = 0.0,
    d_target: tuple[Array, float] | None = None,
    *,
    phase: str | None = None,
    incipient: Slot | None = None,
    entering: bool = False,
) -> FaceRows:
    """D1's derivatives at a converged set of `slots` (ADR 0063 D7: on the converged augmented
    Jacobian). The rows are `solve_set`'s unscaled: ln f_{p,i} − ln f_{1,i} (p ≥ 2), Σ_p n_{p,i} −
    z_i, and the spec row (`FaceRows.residual`), whose zero is the scaled rows' zero; the
    unknowns are ln n_{p,i} over the support, then the free variable: T for PH, PS, PBETA, P for
    TV, TBETA (`pressure` is then the converged P and `temperature` the fixed T). `target` is Y
    (native), V or β, and `d_target` Y's partials (∂Y/∂z, ∂Y/∂value) (the caller's spec kind
    and convention shift; PH and PS only). `phase` is PBETA's and TBETA's phase model, and
    `incipient` the incipient slot at β = 0 or 1 (`FaceFlash.incipient`, its n the composition W):
    its unknowns are ln W_i, its rows ln W_i + ln φ_i(W) − ln f_{r,i} and Σ W − 1 in the spec
    row's place, and it enters the balance as β n W at `target` 0.0 and (1 − β) n W at 1.0
    (DECISION F5-W2c2-2), so its β column is +n W_i or −n W_i: the sign comes from the boundary,
    whatever `phase` names (W3 rulings §17.2 item 7). Then du/dθ = −J_u⁻¹ J_θ, dn_{p,i} =
    n_{p,i} du_{p,i}. Over per-slot supports (Q4.R8) the unknowns of slot p are ln n_{p,i} for
    the components it holds and each equality row pairs (p, i) with the first slot holding i
    (`_newton`'s layout, F5-W2a5-2); with every support full this is the old arithmetic
    operation for operation. `entering` gives the column of a component at zero amount its
    one-sided derivative (`phase.entering`; F7) and fills `FaceRows.no_derivative`; without it
    that column has the target's partial only."""
    if form not in _ADSORBED_FORMS and any(adsorbed(s.model) is not None for s in slots):
        raise FlashRefusedError(
            Coded(
                "construct_unavailable",
                {"construct": f"implicit_rows:{form}:adsorbed", "foundation": "design-lane"},
            )
        )
    ctx = _implicit(face, slots, z, form, target, d_target, phase, incipient)
    size = ctx.layout.size_u + (1 if ctx.free else 0)
    j_u = np.zeros((size, size))
    j_theta = np.zeros((size, ctx.width))
    fields = _face_fields(ctx, face, temperature, pressure)
    local = []
    for p, ((ln_phi, _), n) in enumerate(zip(fields, ctx.amounts, strict=True)):
        dn = ln_phi.d_n[0, 0][np.ix_(ctx.index, ctx.index)]
        local.append(_local_block(dn, n[ctx.on], ctx.layout.carry[p], p == ctx.last))
    row = _implicit_equilibrium(ctx, fields, local, j_u, j_theta)
    row = _implicit_balance(ctx, j_u, j_theta, row)
    residual = _implicit_spec(ctx, fields, j_u, j_theta, row)
    if not entering:
        return _implicit_out(ctx, -np.linalg.solve(j_u, j_theta), residual)
    models = [s.model for s in slots]
    held = np.array([carries(face, model) for model in models])
    at = EnteringSlots(models, held, ctx.amounts, fields)
    shares, missed = entering_columns(form, at, z, ctx.layout.pairs, j_theta)
    du = -np.linalg.solve(j_u, j_theta) + 0.0  # no -0.0 in a column of zeros
    rows = _implicit_out(ctx, du, residual)
    for c in np.flatnonzero(~ctx.on):  # n_{p,c} is no unknown: its own column is s_p
        rows.amounts[:, c, c] = shares[:, c]
    return replace(rows, no_derivative=missed)


# -- the unrestricted flash ---------------------------------------------------------------------


def _x(slot: Slot) -> Array:
    n: Array = np.asarray(slot.n, dtype=float)
    out: Array = n / n.sum()
    return out


def _next(slots: Sequence[Slot], model: str) -> PhaseId:
    ordinals = [s.phase.ordinal for s in slots if s.model == model]
    return replace(label(model), ordinal=max(ordinals, default=0) + 1)


def _merge(
    face: PhaseModelEvaluator, slots: list[Slot], t: float, p: float, records: list[str]
) -> list[Slot]:
    """Two slots of one model within τ_comp in x (and, for FLUID, in ln v) become one."""
    kept: list[Slot] = []
    for slot in slots:
        for k, other in enumerate(kept):
            if other.model != slot.model or not _near(face, other, slot, t, p):
                continue
            merged = tuple(a + b for a, b in zip(other.n, slot.n, strict=True))
            kept[k] = replace(other, n=merged)
            records.append(f"merged {slot.phase.render()} into {other.phase.render()}")
            break
        else:
            kept.append(slot)
    return kept


def _opening(face: PhaseModelEvaluator, z: Array, t: float, p: float) -> Slot:
    """D1: the candidate single phase (model and root) of least Gibbs energy at the feed, among
    the models that hold the whole feed (Q4.R8). An adsorbed model is no candidate, and the
    feed's sorbents are left to its slot (Q8.R7). Under D6's `confined_exclusive` an unconfined
    model whose feed's largest mole fraction is a declared component is no candidate
    (`phase.exclusion`); with no candidate left the flash is refused (DECISION F5-W5-3)."""
    held = _adsorbed(face)
    if held:
        confined = np.logical_or.reduce(list(held.values()))
        z = np.where(confined, 0.0, z)
    best: tuple[float, Slot] | None = None
    for model in face.phase_models:
        if model in held or not bool(carries(face, model)[z > 0.0].all()):
            continue
        if exclusion.excluded(face, model, z):
            continue
        root, gibbs, _ = _least_gibbs_root(face, model, t, p, z)
        if best is None or gibbs < best[0]:
            best = (gibbs, Slot(label(model), model, root, tuple(float(x) for x in z)))
    if best is None and exclusion.declared(face).any():
        raise exclusion.refusal("opening")
    assert best is not None
    return best[1]


def test_set(
    face: PhaseModelEvaluator, slots: Sequence[Slot], t: float, p: float
) -> TangentPlaneReport:
    """The flash's stability test of a converged set (`_test` with the trials in order)."""
    return _test(face, slots, t, p, False)


def next_slot(slots: Sequence[Slot], model: str) -> PhaseId:
    """The id a slot of `model` added to `slots` takes (the next ordinal of its chain)."""
    return _next(slots, model)


def _test(
    face: PhaseModelEvaluator, slots: Sequence[Slot], t: float, p: float, reverse: bool
) -> TangentPlaneReport:
    active, models = tested(face, slots)
    return tangent_plane(face, t, p, active, models, reverse_trials=reverse)


def tested(
    face: PhaseModelEvaluator, slots: Sequence[Slot]
) -> tuple[list[ActivePhase], tuple[str, ...]]:
    """The test's active phases (the reference first) and the phase models it tests."""
    # the reference is the first slot that holds every component (Q4.R8: a confined slot is no
    # reference); with no confined slot this is the slots' own order. An adsorbed slot and model
    # take no part (Q8.R7: its activity is no stability decision)
    held = _adsorbed(face)
    kept = [s for s in slots if s.model not in held]
    if not kept:  # the adsorbed slots hold the whole feed: no reference (DECISION PRISMA-WO2-3)
        raise FlashRefusedError(
            Coded(
                "construct_unavailable",
                {"construct": "flash_face:adsorbed_alone", "foundation": "design-lane"},
            )
        )
    ordered = sorted(kept, key=lambda s: not bool(carries(face, s.model).all()))
    active = [ActivePhase(s.model, tuple(float(x) for x in _x(s)), s.root) for s in ordered]
    models = tuple(m for m in face.phase_models if m not in held)
    return active, models


def _born(face: PhaseModelEvaluator, model: str, t: float, p: float, w: Array, root: int) -> int:
    """The root a witness's slot is born holding (W3 rulings §13.1): its root's declared density
    branch at W, where the face declares branches (`PhaseModelValues.branch`), else the index."""
    values = face.evaluate(model, np.array([t]), np.array([p]), np.asarray(w, dtype=float)[None])
    if values.branch is None or int(values.branch[root, 0]) < 0:
        return root
    return int(values.branch[root, 0])


@dataclass(frozen=True, slots=True)
class _Staged:
    """The stage-wise loop's last staged witness: its slot's label, model, the root it was born
    holding (`_born`, its declared branch at W), x_W = W/ΣW, the labels before staging, and where
    the attempt's records stood then."""

    label: PhaseId
    model: str
    root: int
    x: Array
    before: frozenset[PhaseId]
    since: int


def _dropped(label: PhaseId, records: Sequence[str]) -> str | None:
    """The value (as recorded) of the τ_β removal of slot `label` in `records`, if any."""
    head = f"removed {label.render()}: "
    for record in records:
        if record.startswith(head):
            value = record.removeprefix(head)
            if value.startswith("beta ") and value.endswith(" (SS)"):
                return value.removeprefix("beta ").removesuffix(" (SS)")
            return value.removeprefix("amount fraction ")
    return None


def _within_tau_beta(
    staged: _Staged | None,
    slots: Sequence[Slot],
    witness: Witness,
    born: int,
    records: Sequence[str],
) -> str | None:
    """D1 (LINE07-X08 round 3, ruling 2; W3 rulings §13.1): the removal's value when the test
    returns the staged witness again (same model and declared branch, `born` the witness's, W
    within τ_comp) on the labels from which τ_β dropped its slot; `None` otherwise."""
    if staged is None or {s.phase for s in slots} != staged.before:
        return None
    if witness.model != staged.model or born != staged.root:
        return None
    w = np.asarray(witness.w, dtype=float)
    if float(np.max(np.abs(w / w.sum() - staged.x))) > TAU_COMP:
        return None
    return _dropped(staged.label, records[staged.since :])


def _closure_within_tau_beta(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    t: float,
    p: float,
    report: TangentPlaneReport,
    point: str,
) -> tuple[TangentPlaneReport, str] | None:
    """A bracket closure's witness below τ_β (D1; LINE07-X08 round 3, ruling 2): its slot staged
    once (n = W, holding its root's declared branch at W, W3 rulings §13.1) and solved at (T, P)
    is dropped by τ_β while `slots`' labels return.
    The converted report and its record; `None` (today's path) otherwise, a failed solve
    included."""
    witness = report.witness
    if witness is None:
        return None
    label = _next(slots, witness.model)
    w = np.asarray(witness.w, dtype=float)
    born = _born(face, witness.model, t, p, w, witness.root)
    staged = Slot(label, witness.model, born, tuple(float(x) for x in w))
    try:
        solved, *_, removed = solve_set(face, [*slots, staged], z, p, t, "TP", successive=SS_STEPS)
    except FlashError:
        return None
    if {s.phase for s in solved} != {s.phase for s in slots}:
        return None
    value = _dropped(label, removed)
    if value is None:
        return None
    record = (
        f"stable_within_tau_beta({point}, {label.render()}: {witness.trial}, "
        f"tm* {witness.tm!r}, {value})"
    )
    return within_tau_beta(report), record


def _tp(
    face: PhaseModelEvaluator,
    z: Array,
    t: float,
    p: float,
    warm: Sequence[Slot] | None,
    point: str,
    reverse: bool,
    opening: Opening | None = None,
) -> tuple[list[Slot], float, int, TangentPlaneReport, list[str], set[PhaseId]]:
    """Michelsen's stage-wise TP flash; returns the slots, the residual, the Newton steps, the
    closure's test, the records and the labels added inside the attempt. With `opening` (cold
    only): its slots, one fixed-set solve, the test (module docstring, "A given opening")."""
    limit = int(np.count_nonzero(z > 0.0))
    records: list[str] = []
    added: set[PhaseId] = set()
    call = _TPCall(face, z, t, p, point, reverse, records, added, limit)
    if opening is not None:
        slots = list(opening(z, t, p))
        added.update(s.phase for s in slots)
        slots, _, residual, iterations, removed = solve_set(face, slots, z, p, t, "TP")
        records.extend(removed)
        return slots, residual, iterations, _test(face, slots, t, p, reverse), records, added
    slots = _tp_start(call, warm)
    sorbed = any(adsorbed(s.model) is not None for s in slots)
    iterations = 0
    staged: _Staged | None = None
    for _ in range(4 * limit + 8):
        steps = SS_STEPS if len(slots) > 1 and not sorbed else 0
        slots, _, residual, count, removed = solve_set(face, slots, z, p, t, "TP", successive=steps)
        iterations += count
        records.extend(removed)
        slots = _merge(face, slots, t, p, records)
        if _switch_roots(call, slots):
            continue
        slots, staged, report = _tp_stage(call, slots, staged)
        if report is not None:
            return slots, residual, iterations, report, records, added
    raise FlashError(f"the stage-wise flash did not settle: {records[-4:]}")


@dataclass(frozen=True, slots=True)
class _TPCall:
    """`_tp`'s arguments that its steps share; `records` and `added` are the call's, appended to
    in place, and `limit` is its slot limit (the feed's support)."""

    face: PhaseModelEvaluator
    z: Array
    t: float
    p: float
    point: str
    reverse: bool
    records: list[str]
    added: set[PhaseId]
    limit: int


def _admitted_warm(
    face: PhaseModelEvaluator, warm: Sequence[Slot] | None, z: Array
) -> Sequence[Slot] | None:
    """The warm slots D6's `confined_exclusive` lets open (all without a declaration); `None`,
    the cold start, where the dropped ones leave none or a fed component no slot carries
    (DECISION F5-W5b-4)."""
    kept = [s for s in warm or () if not exclusion.excluded(face, s.model, s.n)]
    if not warm or len(kept) == len(warm):
        return warm
    held = [carries(face, s.model) for s in kept]
    return kept if held and bool(np.logical_or.reduce(held)[z > 0.0].all()) else None


def _tp_start(call: _TPCall, warm: Sequence[Slot] | None) -> list[Slot]:
    """The stage-wise loop's first slots: the warm slots rescaled, else the opening and the
    active adsorbed models' starts."""
    face, z, t, p, added = call.face, call.z, call.t, call.p, call.added
    if warm:
        slots = [replace(s, n=tuple(float(x) for x in _x(s) * z.sum())) for s in warm]
        slots = _rescale(slots, z)
    else:
        slots = [_opening(face, z, t, p)]
        added.add(slots[0].phase)
        for model, confined in _active_adsorbed(face, z).items():
            slots.append(_adsorbed_start(face, model, confined, z, t, p))
            added.add(slots[-1].phase)
    return slots


def _switch_roots(call: _TPCall, slots: list[Slot]) -> bool:
    """Each slot onto its least-Gibbs root, in place; whether one switched."""
    face, t, p, point, records = call.face, call.t, call.p, call.point, call.records
    switched = False
    for k, slot in enumerate(slots):
        root, _, read = _least_gibbs_root(face, slot.model, t, p, np.asarray(slot.n), slot.root)
        if read is None or root != read:  # against the root the slot reads (rulings §12)
            records.append(f"root_switch({point}, {slot.phase.render()})")
            slots[k] = replace(slot, root=root)
            switched = True
    return switched


def _tp_stage(
    call: _TPCall, slots: list[Slot], staged: _Staged | None
) -> tuple[list[Slot], _Staged | None, TangentPlaneReport | None]:
    """The test of the solved slots: the report to stop on (stable, or stable within τ_β), or
    `None` with the witness's slot staged (and the set brought back to the limit)."""
    face, z, t, p, records = call.face, call.z, call.t, call.p, call.records
    report = _test(face, slots, t, p, call.reverse)
    witness = report.witness
    if witness is None:
        return slots, staged, report
    w = np.asarray(witness.w, dtype=float)
    born = _born(face, witness.model, t, p, w, witness.root)
    value = _within_tau_beta(staged, slots, witness, born, records)
    if value is not None:
        assert staged is not None
        records.append(
            f"stable_within_tau_beta({call.point}, {staged.label.render()}: {witness.trial}, "
            f"tm* {witness.tm!r}, {value})"
        )
        return slots, staged, within_tau_beta(report)
    label = _next(slots, witness.model)
    call.added.add(label)
    staged = _Staged(
        label, witness.model, born, w / w.sum(), frozenset(s.phase for s in slots), len(records)
    )
    slots.append(Slot(label, witness.model, born, tuple(float(x) for x in w)))
    records.append(f"stage: {label.render()} from {witness.trial} (tm* {witness.tm!r})")
    if len(slots) > call.limit:
        # at the slot limit: substitutions (each lowers G) until one slot is removed
        slots = _over_limit(face, slots, z, t, p, records)
    return slots, staged, None


def _gibbs(face: PhaseModelEvaluator, slots: Sequence[Slot], t: float, p: float) -> float:
    """G/RT − n ln P of the slots: Σ_p Σ_i n_{p,i} (ln x_{p,i} + ln φ_{p,i})."""
    total = 0.0
    for s in slots:
        n = np.asarray(s.n)
        on = n > 0.0
        at = _at(face, s.model, t, p, n, s.root)
        total += float(n[on] @ (np.log(n[on] / n.sum()) + at.ln_phi[on]))
    return total


def _over_limit(
    face: PhaseModelEvaluator, slots: list[Slot], z: Array, t: float, p: float, records: list[str]
) -> list[Slot]:
    """C + 1 slots at TP (the last the witness's): the set at the limit is wrong, so the
    witness's slot replaces the one whose removal gives the least G after the re-solve."""
    best: tuple[float, list[Slot], list[str]] | None = None
    for k in range(len(slots) - 1):
        trial = [s for i, s in enumerate(slots) if i != k]
        notes: list[str] = []
        try:
            solved, *_, removed = solve_set(face, trial, z, p, t, "TP", successive=SS_STEPS)
        except FlashError:
            continue
        gibbs = _gibbs(face, solved, t, p)
        notes.extend(removed)
        if best is None or gibbs < best[0]:
            best = (gibbs, solved, [f"replaced {slots[k].phase.render()}", *notes])
    if best is None:
        raise FlashError(f"{len(slots)} slots at TP: no replacement solves")
    records.extend(best[2])
    return best[1]


def _rescale(slots: list[Slot], z: Array) -> list[Slot]:
    """Warm slots' compositions with amounts that close the balance by least squares."""
    x = np.array([_x(s) for s in slots]).T
    amounts, *_ = np.linalg.lstsq(x, z, rcond=None)
    amounts = np.maximum(amounts, 1e-3 * z.sum())
    return [
        replace(s, n=tuple(float(v) for v in a * x[:, k]))
        for k, (s, a) in enumerate(zip(slots, amounts, strict=True))
    ]


def _extensive(
    face: PhaseModelEvaluator, slots: Sequence[Slot], t: float, p: float, name: str
) -> float:
    total = 0.0
    for s in slots:
        at = _at(face, s.model, t, p, np.asarray(s.n), s.root)
        total += sum(s.n) * (at.h if name == "h" else at.s)
    return total


def _typed[**P](solve: Callable[P, FaceFlash]) -> Callable[P, FaceFlash]:
    """`solve` with an isotherm model's refusal re-raised as the flash's typed refusal
    (module docstring, "Adsorbed phases"; review M1)."""

    @wraps(solve)
    def typed(*args: P.args, **kwargs: P.kwargs) -> FaceFlash:
        try:
            return solve(*args, **kwargs)
        except IsothermRefusedError as refused:
            raise FlashRefusedError(Coded(refused.code, refused.params)) from refused

    return typed


def _adsorbed_box(
    face: PhaseModelEvaluator, z: Array, t_box: tuple[float, float]
) -> tuple[float, float]:
    """`t_box` intersected with the validity of each active adsorbed model (module docstring,
    "Adsorbed phases"); a box that misses one is `out_of_domain` at its end nearest the range."""
    declared = getattr(face, "validity", None)
    if not declared:
        return t_box
    lo, hi = t_box
    for model in _active_adsorbed(face, z):
        bounds = declared.get(model)
        if bounds is None:
            continue
        low, high = bounds
        if hi < low or lo > high:
            raise out_of_domain(hi if hi < low else lo, low, high)
        lo, hi = max(lo, low), min(hi, high)
    return lo, hi


@_typed
def flash_face(
    face: PhaseModelEvaluator,
    z: Sequence[float],
    form: Form,
    pressure: float | None,
    value: float,
    molar_masses: Sequence[float],
    *,
    t_box: tuple[float, float] = (150.0, 1500.0),
    warm: Sequence[Slot] | None = None,
    keys: Sequence[int] | None = None,
    point: str = "point",
    reverse_trials: bool = False,
    temperature: float | None = None,
    phase: str | None = None,
    p_box: tuple[float, float] = (1e3, 1e8),
    opening: Opening | None = None,
) -> FaceFlash:
    """The unrestricted flash at feed amounts `z` (the face's component order), `pressure` and
    `value`: T (K) for TP, the extensive H (J) for PH or S (J/K) for PS on the face's native
    datum, β for PBETA. TV and TBETA take `temperature` and `pressure=None`, and `value` is the
    extensive V (m³) or β; β is the amount fraction of the slots of the phase model `phase`
    (DECISION F5-W2b-1). On a `single` face at C_active = 1, `phase` may also be `vapour_like`
    or `liquid_like`, and β is then the amount fraction on the roots of that character
    (DECISION X09-WO2-1); on a `single` face at C_active > 1 such a token is built at β = 0 and
    1, β counting the slots of that closure character (W3 rulings §17.2); anywhere else it is
    refused `construct_unavailable`.
    `keys` are Q4.R3's composition keys (`order.key_components`), `warm` the previous
    closure's slots (their labels are the attempt's), `reverse_trials` Q4.A1's seam, `opening`
    a delegating method's given opening (module docstring)."""
    feed = np.asarray(z, dtype=float)
    if feed.shape != (len(face.components),) or not np.all(feed >= 0.0) or feed.sum() <= 0.0:
        raise FlashError(f"amounts {tuple(z)} are not a feed of {face.components}")
    keys = tuple(range(feed.size)) if keys is None else tuple(keys)
    _check_heads(face)
    exclusion.declared(face)  # D6: a declared name outside the components is refused
    warm = _admitted_warm(face, warm, feed)
    if form not in _ADSORBED_FORMS and _active_adsorbed(face, feed):
        raise FlashRefusedError(
            Coded(
                "construct_unavailable",
                {"construct": f"flash_face:{form}:adsorbed", "foundation": "design-lane"},
            )
        )
    if opening is not None and (warm or form in ("TV", "PBETA", "TBETA")):
        construct = f"flash_face:{'warm' if warm else form}:delegated"
        raise FlashRefusedError(
            Coded("construct_unavailable", {"construct": construct, "foundation": "design-lane"})
        )
    records: list[str] = []
    if form == "TV" or form == "PBETA" or form == "TBETA":
        case = _spec_case(
            face, feed, form, pressure, temperature, float(value), phase, warm, point,
            reverse_trials,
        )  # fmt: skip
        return _spec_flash(case, molar_masses, keys, t_box, p_box)
    assert pressure is not None
    if form == "TP":
        t = float(value)
        slots, residual, iterations, report, more, added = _tp(
            face, feed, t, pressure, warm, point, reverse_trials, opening
        )
        records.extend(more)
    elif (k := _pure(face, feed, opening)) is not None:
        slots, t, residual, iterations, report, added, record = _pure_spec(
            face, feed, k, form, pressure, float(value), t_box, point, reverse_trials
        )
        records.append(record)
    else:
        box = _adsorbed_box(face, feed, t_box)
        slots, t, residual, iterations, report, added = _bracketed(
            face, feed, form, pressure, float(value), box, point, reverse_trials, records, opening
        )
    closing = _Closing(keys, molar_masses, warm, added, point)
    return _closure(face, slots, t, pressure, report, records, residual, iterations, closing)


@dataclass(frozen=True, slots=True)
class _SpecCase:
    """A TV, PBETA or TBETA flash's checked spec (`_spec_case`) that its bracket, union, edge and
    pure route share: `fixed` the fixed T or P, `free_p` whether P is free, `n_total` Σz;
    `records` is the flash's list, appended to in place."""

    face: PhaseModelEvaluator
    z: Array
    form: Literal["TV", "PBETA", "TBETA"]
    model: str | None
    target: float
    fixed: float
    point: str
    reverse: bool
    records: list[str]
    free_p: bool
    n_total: float


def _spec_case(
    face: PhaseModelEvaluator, z: Array, form: Literal["TV", "PBETA", "TBETA"],
    pressure: float | None, temperature: float | None, target: float, model: str | None,
    warm: Sequence[Slot] | None, point: str, reverse: bool,
) -> _SpecCase:  # fmt: skip
    """TV's, PBETA's and TBETA's spec (ADR 0064 D1) checked: T or P fixed alone, a positive
    volume or a β of a phase (or a built character token) of the face, no warm start."""
    free_p = form in _FREE_P
    fixed = temperature if free_p else pressure
    if fixed is None or (pressure if free_p else temperature) is not None:
        raise FlashError(f"{form} fixes {'T' if free_p else 'P'} alone: T = {temperature!r}, "
                         f"P = {pressure!r}")  # fmt: skip
    if form == "TV":
        if not target > 0.0:
            raise FlashError(f"TV: the volume {target!r} m3 is not positive")
    elif model in _CHARACTERS and not _token_built(face, z, target):
        # DECISION X09-WO2-1: a character's β is built at C_active = 1 (§4) and, on a `single`
        # face, at β = 0 or 1 at C_active > 1 (W3 rulings §17.2 item 2)
        raise FlashRefusedError(
            Coded("construct_unavailable", {"construct": f"flash_face:{form}:{model}",
                                            "foundation": "design-lane"})
        )  # fmt: skip
    elif (model not in face.phase_models and model not in _CHARACTERS) or not 0.0 <= target <= 1.0:
        raise FlashError(f"{form}: phase {model!r}, beta {target!r} is no spec of this face")
    if warm:
        raise FlashRefusedError(
            Coded("construct_unavailable", {"construct": f"flash_face:warm:{form}",
                                            "foundation": "design-lane"})
        )  # fmt: skip
    return _SpecCase(
        face, z, form, model, target, float(fixed), point, reverse, [], free_p, float(z.sum())
    )


def _spec_flash(
    case: _SpecCase,
    molar_masses: Sequence[float],
    keys: Sequence[int],
    t_box: tuple[float, float],
    p_box: tuple[float, float],
) -> FaceFlash:
    """TV, PBETA, TBETA (ADR 0064 D1): the bracket on the free variable (`_spec_bracket`), then
    the closure; the incipient slot, if any, takes the next label of its chain."""
    face, z, form, model = case.face, case.z, case.form, case.model
    point, records = case.point, case.records
    box = p_box if case.free_p else t_box
    k = _pure(face, z, None) if model in _CHARACTERS else None
    if k is not None:
        assert form != "TV" and model is not None
        slots, t, p, residual, iterations, report, added, incipient = _pure_beta(case, k, form, box)
        records.append(f"pure_saturation({point}, {iterations}, 0)")
    else:
        slots, t, p, residual, iterations, report, added, incipient = _spec_bracket(case, box)
    closing = _Closing(keys, molar_masses, None, added, point)
    found = _closure(face, slots, t, p, report, records, residual, iterations, closing)
    if incipient is None:
        return found
    return replace(found, incipient=replace(incipient, phase=_next(found.slots, incipient.model)))


def _token_built(face: PhaseModelEvaluator, z: Array, target: float) -> bool:
    """Where a character token's β is built: at C_active = 1 (§4's route, DECISION X09-WO2-1),
    and on a `single` face of the one model FLUID at β = 0 or 1 (W3 rulings §17.2 item 2)."""
    if _pure(face, z, None) is not None:
        return True
    return target in (0.0, 1.0) and face.fluid_model == "single" and face.phase_models == ("FLUID",)


def _volume(face: PhaseModelEvaluator, slots: Sequence[Slot], t: float, p: float) -> float:
    total = 0.0
    for s in slots:
        total += sum(s.n) * _at(face, s.model, t, p, np.asarray(s.n), s.root).v
    return total


def _counted(face: PhaseModelEvaluator, slot: Slot, t: float, p: float, phase: str | None) -> bool:
    """Whether `slot` is one of β's phase at (T, P) (W3 rulings §17.2 item 1): of the model
    `phase`, or under a character token a FLUID slot whose closure character (`_closure`'s
    expression on its held root) is the token's."""
    if phase not in _CHARACTERS:
        return slot.model == phase
    if slot.phase.family != "FLUID":
        return False
    pi = _at(face, slot.model, t, p, np.asarray(slot.n), slot.root).pi
    return ("liquid_like" if pi > LIQUID_LIKE_ABOVE else "vapour_like") == phase


def _spec_bracket(case: _SpecCase, box: tuple[float, float]) -> _SpecFound:
    """D1's bracket on the free variable (T for PBETA, P for TV, TBETA) over the TP flash, on
    the spec residual V − V* or β − β* oriented to rise across the box. Inside a set: the
    fixed-set solve as `_bracketed`, its witness below τ_β included. At β* = 0 or 1 a whole
    interval meets the spec (the phase absent, or alone), which counts as below or above; the
    bracket collapses onto the boundary and the incipient phase (the other side's extra slot) is
    solved in D1's ln W form with the bulk (the side where the phase is absent for β* = 0, alone
    for β* = 1). β counts `_counted`'s slots: of the model `model`, or by closure character
    under a token (W3 rulings §17.2), the extra slot's character read at its own side's (T, P).
    A collapse onto a set change at an interior spec (π = C + 1 for TV, PBETA, TBETA) is built
    only as `_spec_union` (S1-b, C_active = 1); any other is refused (design lane,
    F5-W2c2-3)."""
    lo, hi = box
    (s_lo, f_lo), (s_hi, f_hi) = _spec_at(case, lo), _spec_at(case, hi)
    sign = 1.0 if f_hi > 0.0 else -1.0  # g = sign f rises from lo to hi
    g_lo, g_hi = sign * f_lo, sign * f_hi
    if not (g_lo < 0.0 < g_hi):
        raise FlashError(f"the spec is outside the box {box}: r = {f_lo!r}, {f_hi!r}")
    edge = case.form != "TV" and case.target in (0.0, 1.0)
    tried: set[tuple[float, float]] = set()
    while True:
        same = sorted(s.model for s in s_lo) == sorted(s.model for s in s_hi)
        if not edge and same and (lo, hi) not in tried:
            tried.add((lo, hi))
            found = _spec_attempt(case, lo, hi, s_lo, s_hi, g_lo, g_hi)
            if found is not None:
                return found
        if hi - lo <= 1e-12 * hi:
            break
        mid = 0.5 * (lo + hi)
        s_mid, f_mid = _spec_at(case, mid)
        if sign * f_mid < 0.0:
            lo, s_lo, g_lo = mid, s_mid, sign * f_mid
        else:
            hi, s_hi, g_hi = mid, s_mid, sign * f_mid
    if not edge:
        found = _spec_union(case, (lo, hi), s_lo, s_hi)
        if found is None:
            raise FlashRefusedError(
                Coded("construct_unavailable", {"construct": f"flash_face:{case.form}:set_change",
                                                "foundation": "design-lane"})
            )  # fmt: skip
        return found
    ends = (lo, s_lo, hi, s_hi)
    return _spec_edge(case, ends, sign)


def _spec_tp(case: _SpecCase, x: float) -> tuple[float, float]:
    """(T, P) at the free variable's value `x`."""
    return (case.fixed, x) if case.free_p else (x, case.fixed)


def _spec_at(case: _SpecCase, x: float) -> tuple[list[Slot], float]:
    """The TP flash's slots at `x` and the spec residual there (`_spec_bracket`'s f)."""
    face, z, form, model, target = case.face, case.z, case.form, case.model, case.target
    t, p = _spec_tp(case, x)
    slots, *_ = _tp(face, z, t, p, None, case.point, case.reverse)
    if form == "TV":
        return slots, _volume(face, slots, t, p) - target
    counted = [s for s in slots if _counted(face, s, t, p, model)]
    f = sum(sum(s.n) for s in counted) / case.n_total - target
    # β* = 1 met with the phase alone, by the set: Σ n_p / n is 1 only to roundoff when the
    # slots' sum and n are summed in different orders (DECISION W3-WO3a-R-4)
    alone = target == 1.0 and len(counted) == len(slots)
    if (f == 0.0 or alone) and target in (0.0, 1.0):
        f = -1.0 if target == 0.0 else 1.0
    return slots, f


def _spec_attempt(
    case: _SpecCase, lo: float, hi: float, s_lo: list[Slot], s_hi: list[Slot], g_lo: float,
    g_hi: float,
) -> _SpecFound | None:  # fmt: skip
    """The fixed-set solve on the bracket [lo, hi] (one set at both ends) from the end nearer
    the spec: the point when its test passes (or its witness is below τ_β), else `None`."""
    face, z, form, model, target = case.face, case.z, case.form, case.model, case.target
    records = case.records
    start = s_lo if -g_lo < g_hi else s_hi
    x0 = lo + (hi - lo) * (-g_lo) / (g_hi - g_lo)
    t, p = _spec_tp(case, x0)
    try:
        slots, x, residual, count, removed = solve_set(
            face, start, z, p, t, form, target, model=model
        )
    except FlashError as error:
        records.append(f"fixed-set solve on [{lo!r}, {hi!r}] failed: {error}")
    else:
        t, p = _spec_tp(case, x)
        report = _test(face, slots, t, p, case.reverse)
        closed = None
        if report.witness is not None and len(slots) == len(start):
            closed = _closure_within_tau_beta(face, slots, z, t, p, report, case.point)
            if closed is not None:
                report = closed[0]
        if report.witness is None and len(slots) == len(start):
            records.extend(removed)
            if closed is not None:
                records.append(closed[1])
            records.append(f"bracket [{lo!r}, {hi!r}], one set")
            return slots, t, p, residual, count, report, {s.phase for s in slots}, None
        records.append(f"fixed-set solve on [{lo!r}, {hi!r}] not stable")
    return None


def _spec_edge(
    case: _SpecCase, ends: tuple[float, list[Slot], float, list[Slot]], sign: float
) -> _SpecFound:
    """D1's edge (β* = 0 or 1) on `_spec_bracket`'s collapsed bracket `ends` (lo, its slots, hi,
    its slots; `sign` orients β): the bulk is the side where the phase is absent (β* = 0) or
    alone (β* = 1); the other side's one extra slot, counted at β* = 0 and not at β* = 1 at its
    own side's (T, P), seeds the incipient phase, solved with the bulk in D1's ln W form from the
    midpoint (`_spec_tp` maps the free variable to (T, P))."""
    face, z, form, model, target = case.face, case.z, case.form, case.model, case.target
    lo, s_lo, hi, s_hi = ends
    low, high = (s_lo, s_hi) if sign > 0.0 else (s_hi, s_lo)  # the low-β and high-β sides
    bulk, other = (low, high) if target == 0.0 else (high, low)
    at_other = _spec_tp(case, hi if (other is s_hi) else lo)  # (T, P) of the extra slot's side
    extra = [s for s in other if not _matched(s, bulk)]
    if len(extra) != 1 or _counted(face, extra[0], *at_other, model) != (target == 0.0):
        raise FlashError(f"{form} at beta {target!r}: no single incipient phase at the boundary "
                         f"[{lo!r}, {hi!r}]: {[s.model for s in extra]}")  # fmt: skip
    new = extra[0]
    seed = Slot(new.phase, new.model, new.root, tuple(float(v) for v in _x(new)))
    t, p = _spec_tp(case, 0.5 * (lo + hi))
    case.records.append(f"boundary at [{lo!r}, {hi!r}]: incipient {seed.model} (beta {target!r})")
    solved, x, residual, count, _ = solve_set(face, bulk, z, p, t, form, target, incipient=seed)
    slots, incipient = solved[:-1], solved[-1]
    t, p = _spec_tp(case, x)
    report = _test(face, slots, t, p, case.reverse)
    return slots, t, p, residual, count, report, {s.phase for s in slots}, incipient


def _spec_union(
    case: _SpecCase, bracket: tuple[float, float], s_lo: Sequence[Slot], s_hi: Sequence[Slot]
) -> _SpecFound | None:
    """W3 rulings §17.3 (S1-b): an interior β whose bracket collapsed onto a set change at
    C_active = 1 (π = 2 = C + 1: T independent of β at fixed P, or P at fixed T), the two sides
    one slot each, exactly one of `model`: their union (`_joined`, `_bracketed`'s join rule), the
    counted slot holding β z and the other (1 − β) z (exact at C_active = 1), one fixed-set solve
    from the midpoint, the test and the τ_β closure as `_bracketed`'s union. `None` for any other
    collapse (the caller's `set_change` refusal)."""
    face, z, form, model, target = case.face, case.z, case.form, case.model, case.target
    fixed, free_p, records = case.fixed, case.free_p, case.records
    if form == "TV" or int(np.count_nonzero(z > 0.0)) != 1 or len(s_lo) != 1 or len(s_hi) != 1:
        return None
    if (s_lo[0].model == model) == (s_hi[0].model == model):
        return None
    union = _joined(s_lo, s_hi)
    if len(union) != 2:
        return None
    union = [
        replace(s, n=tuple(float(v) for v in (target if s.model == model else 1.0 - target) * z))
        for s in union
    ]
    lo, hi = bracket
    mid = 0.5 * (lo + hi)
    t, p = (fixed, mid) if free_p else (mid, fixed)
    records.append(f"set change at [{lo!r}, {hi!r}]: union of {len(union)} slots")
    slots, x, residual, count, removed = solve_set(face, union, z, p, t, form, target, model=model)
    records.extend(removed)
    t, p = (fixed, x) if free_p else (x, fixed)
    report = _test(face, slots, t, p, case.reverse)
    closed = _closure_within_tau_beta(face, slots, z, t, p, report, case.point)
    if closed is not None:
        report = closed[0]
        records.append(closed[1])
    return slots, t, p, residual, count, report, {s.phase for s in slots}, None


@dataclass(frozen=True, slots=True)
class _TCase:
    """`_bracketed`'s arguments that its steps share: the spec (`form`, `target`, `name` "h" or
    "s"), the point and `opening`; `records` is the flash's list, appended to in place."""

    face: PhaseModelEvaluator
    z: Array
    p: float
    form: Form
    target: float
    name: str
    point: str
    reverse: bool
    records: list[str]
    opening: Opening | None


def _bracketed(
    face: PhaseModelEvaluator,
    z: Array,
    form: Literal["PH", "PS"],
    p: float,
    target: float,
    t_box: tuple[float, float],
    point: str,
    reverse: bool,
    records: list[str],
    opening: Opening | None = None,
) -> _TFound:
    """D1's bisection on T over the TP flash (module docstring). A closure (the in-set solve or
    the union) whose test returns a witness stages its slot once and solves at TP: dropped by
    τ_β with the closure's labels returned, the closure is stable `within_tau_beta`. With
    `opening` the in-set solve is accepted whatever its test reports and there is no τ_β
    closure (module docstring, "A given opening"). Without `opening`, each bracket also tries the
    early union (`_early_union`, ADR 0064 Amendment 4) after the in-set attempt."""
    name = "h" if form == "PH" else "s"
    settled: set[_Pair] = set()
    case = _TCase(face, z, p, form, target, name, point, reverse, records, opening)
    lo, hi = t_box
    (s_lo, f_lo), (s_hi, f_hi) = _t_at(case, lo), _t_at(case, hi)
    if not (f_lo < 0.0 < f_hi):
        raise FlashError(f"the spec is outside the T box {t_box}: r = {f_lo!r}, {f_hi!r}")
    tried: set[tuple[float, float]] = set()
    while True:
        same = sorted(s.model for s in s_lo) == sorted(s.model for s in s_hi)
        if same and (lo, hi) not in tried:
            tried.add((lo, hi))
            found = _t_attempt(case, lo, hi, s_lo, s_hi, f_lo, f_hi)
            if found is not None:
                return found
        found = _t_early(case, lo, hi, s_lo, s_hi, settled)
        if found is not None:
            return found
        if hi - lo <= 1e-12 * hi:
            break
        mid = 0.5 * (lo + hi)
        s_mid, f_mid = _t_at(case, mid)
        if f_mid < 0.0:
            lo, s_lo, f_lo = mid, s_mid, f_mid
        else:
            hi, s_hi, f_hi = mid, s_mid, f_mid
    return _t_union(case, lo, hi, s_lo, s_hi)


def _t_at(case: _TCase, t: float) -> tuple[list[Slot], float]:
    """The TP flash's slots at `t` and the spec residual there (`_bracketed`'s f)."""
    slots, *_ = _tp(case.face, case.z, t, case.p, None, case.point, case.reverse, case.opening)
    return slots, _extensive(case.face, slots, t, case.p, case.name) - case.target


def _t_attempt(
    case: _TCase, lo: float, hi: float, s_lo: list[Slot], s_hi: list[Slot], f_lo: float,
    f_hi: float,
) -> _TFound | None:  # fmt: skip
    """The fixed-set solve on the bracket [lo, hi] K (one set at both ends) from the
    interpolated T: the point when its test passes (or its witness is below τ_β, or the opening
    is given), else `None`."""
    face, z, p, form, target = case.face, case.z, case.p, case.form, case.target
    records, given = case.records, case.opening is not None
    start, t0 = (s_lo, lo) if -f_lo < f_hi else (s_hi, hi)
    t0 = lo + (hi - lo) * (-f_lo) / (f_hi - f_lo)
    try:
        slots, t, residual, count, removed = solve_set(face, start, z, p, t0, form, target)
    except FlashError as error:
        records.append(f"fixed-set solve on [{lo!r}, {hi!r}] K failed: {error}")
    else:
        report = _test(face, slots, t, p, case.reverse)
        closed = None
        if report.witness is not None and len(slots) == len(start) and not given:
            closed = _closure_within_tau_beta(face, slots, z, t, p, report, case.point)
            if closed is not None:
                report = closed[0]
        if (report.witness is None or given) and len(slots) == len(start):
            records.extend(removed)
            if closed is not None:
                records.append(closed[1])
            records.append(f"bracket [{lo!r}, {hi!r}] K, one set")
            return slots, t, residual, count, report, {s.phase for s in slots}
        records.append(f"fixed-set solve on [{lo!r}, {hi!r}] K not stable")
    return None


def _t_union(case: _TCase, lo: float, hi: float, s_lo: list[Slot], s_hi: list[Slot]) -> _TFound:
    """The bracket collapsed onto a set change: the union of the end sets (`_joined`), the
    lever's amounts at the midpoint, one fixed-set solve with T free, the test and (without a
    given opening) the τ_β closure."""
    face, z, p, form, target = case.face, case.z, case.p, case.form, case.target
    records, given = case.records, case.opening is not None
    union = _joined(s_lo, s_hi)
    limit = int(np.count_nonzero(z > 0.0)) + 1
    if len(union) > limit:
        raise FlashError(f"the union {len(union)} exceeds the slot limit {limit}")
    t0 = 0.5 * (lo + hi)
    records.append(f"set change at [{lo!r}, {hi!r}] K: union of {len(union)} slots")
    union = _lever(face, union, z, t0, p, target, case.name)
    slots, t, residual, count, removed = solve_set(face, union, z, p, t0, form, target)
    records.extend(removed)
    report = _test(face, slots, t, p, case.reverse)
    closed = None if given else _closure_within_tau_beta(face, slots, z, t, p, report, case.point)
    if closed is not None:
        report = closed[0]
        records.append(closed[1])
    return slots, t, residual, count, report, {s.phase for s in slots}


def _t_early(
    case: _TCase, lo: float, hi: float, s_lo: list[Slot], s_hi: list[Slot], settled: set[_Pair]
) -> _TFound | None:
    """The early union at the bracket (`_early_union`; switched off by `_EARLY_UNION` and by a
    given opening), as `_bracketed` returns it."""
    if _EARLY_UNION and case.opening is None:
        early = _early_union(case, lo, hi, s_lo, s_hi, settled)
        if early is not None:
            slots, t, residual, count, report = early
            return slots, t, residual, count, report, {s.phase for s in slots}
    return None


def _joined(s_lo: Sequence[Slot], s_hi: Sequence[Slot]) -> list[Slot]:
    """`_bracketed`'s join rule: the slots of `s_lo`, then each slot of `s_hi` that none of them
    matches (model, root and x within τ_comp) under its model's next label."""
    union = list(s_lo)
    for slot in s_hi:
        if not _matched(slot, s_lo):
            union.append(replace(slot, phase=_next(union, slot.model)))
    return union


def _matched(slot: Slot, slots: Sequence[Slot]) -> bool:
    """Whether one of `slots` matches `slot`: its model and root, and x within τ_comp."""
    return any(
        u.model == slot.model
        and u.root == slot.root  # FLUID: one composition on two roots is two slots
        and float(np.max(np.abs(_x(u) - _x(slot)))) <= TAU_COMP
        for u in slots
    )


# -- the pure-component saturation route (X09 registration §4) -------------------------------


def _pure(face: PhaseModelEvaluator, z: Array, opening: Opening | None) -> int | None:
    """§4's "when": the index of the feed's one component with a positive amount, on a face with
    one unconfined fluid model under `single` that holds it (its smallest and largest roots are
    the liquid-like and vapour-like branches) and states `critical_constants` (Edmister's seed),
    without a given opening; `None` otherwise (the core's routes)."""
    on = np.flatnonzero(z > 0.0)
    if not _PURE_SATURATION or opening is not None or on.size != 1:
        return None
    if face.fluid_model != "single":
        return None
    models = face.phase_models
    if (
        len(models) != 1
        or models[0] != "FLUID"
        or getattr(face, "critical_constants", None) is None
    ):
        return None
    k = int(on[0])
    return k if bool(carries(face, models[0])[k]) else None


def _pure_spec(
    face: PhaseModelEvaluator,
    z: Array,
    k: int,
    form: Literal["PH", "PS"],
    p: float,
    target: float,
    t_box: tuple[float, float],
    point: str,
    reverse: bool,
) -> tuple[list[Slot], float, float, int, TangentPlaneReport, set[PhaseId], str]:
    """§4's PH and PS at C_active = 1: T_s = T_sat(P), then ŷ = Y/n against y^L(T_s), y^V(T_s):
    below, the liquid (smallest root) for T < T_s; above, the vapour (largest root) for T > T_s
    (`_one_phase`, its first step from T_s's values); between, T = T_s and β = (ŷ − y^L)/(y^V −
    y^L), the lever rule. No saturation (P ≥ P_c of the EOS): the one root over the box; a
    saturation beyond the box (`_Beyond`): the root stable over it, the largest when T_s lies
    below, the smallest when above. A β or 1 − β below τ_β takes the one-phase leg. Returns as
    `_bracketed`, and the record."""
    name = "h" if form == "PH" else "s"
    n_total = float(z.sum())
    y = target / n_total
    model = face.phase_models[0]
    sat = _saturation_or_none(face, k, z, p, t_box)
    if not isinstance(sat, _Saturation):
        # no saturation, or one beyond the box: the root stable over the box (review M1)
        t0 = min(max(_edmister_t(face, k, p), t_box[0]), t_box[1])
        largest = sat is None or not sat.above
        t, root, count = _one_phase(face, z, p, y, name, t0, t_box, largest=largest)
        slots = [Slot(label(model), model, root, tuple(float(v) for v in z))]
        record = f"pure_saturation({point}, none, {count})"
        return slots, t, 0.0, count, _test(face, slots, t, p, reverse), {slots[0].phase}, record
    i = 0 if name == "h" else 2
    (y_l, dy_l), (y_v, dy_v) = (b[i : i + 2] for b in sat.branches)
    beta = (y - y_l) / (y_v - y_l)
    t = sat.t
    if beta < TAU_BETA or beta > 1.0 - TAU_BETA:
        liquid = beta < TAU_BETA
        start = t - ((y_l - y) / dy_l if liquid else (y_v - y) / dy_v)
        bracket = (t_box[0], t) if liquid else (t, t_box[1])
        t, root, count = _one_phase(face, z, p, y, name, start, bracket, largest=not liquid)
        slots = [Slot(label(model), model, root, tuple(float(v) for v in z))]
        residual = 0.0
    else:
        count = 0
        slots = _two_branches(model, z, beta)
        residual = sat.residual
    record = f"pure_saturation({point}, {sat.steps}, {count})"
    report = _test(face, slots, t, p, reverse)
    return slots, t, residual, sat.steps + count, report, {s.phase for s in slots}, record


def _saturation_or_none(
    face: PhaseModelEvaluator, k: int, z: Array, p: float, t_box: tuple[float, float]
) -> _Saturation | _Beyond | None:
    """`_pure_spec`'s T_sat(P) (`_saturation`); `None` where the saturation is absent."""
    try:
        sat: _Saturation | _Beyond | None = _saturation(face, k, z, "T", p, t_box)
    except _SaturationRefusedError as absent:
        if absent.code != "saturation_absent":
            raise
        sat = None
    return sat


def _pure_beta(
    case: _SpecCase, k: int, form: Literal["PBETA", "TBETA"], box: tuple[float, float]
) -> _SpecFound:
    """§4's PBETA and TBETA at C_active = 1: T_sat(P) or P_sat(T) for every β (the amount
    fraction on the `phase` character's root, DECISION X09-WO2-1). At a vapour fraction of 0 or
    1 the bulk holds the feed on its root and the other root is the incipient phase (W the
    feed's composition, as D1's ln W form gives at C = 1); in between, the lever amounts. Returns
    as `_spec_bracket`; the record is the caller's."""
    face, z, fixed, target = case.face, case.z, case.fixed, case.target
    phase, reverse = case.model, case.reverse
    model = face.phase_models[0]
    try:
        sat = _saturation(face, k, z, "T" if form == "PBETA" else "P", fixed, box)
    except _SaturationRefusedError as refused:
        raise FlashRefusedError(Coded(refused.code, refused.params)) from None
    if isinstance(sat, _Beyond):
        raise FlashError(sat.message)
    vapour = target if phase == "vapour_like" else 1.0 - target
    incipient = None
    if vapour in (0.0, 1.0):
        bulk, other = (0, 2) if vapour == 0.0 else (2, 0)
        slots = [Slot(label(model), model, bulk, tuple(float(v) for v in z))]
        w = tuple(float(v) for v in z / z.sum())
        incipient = Slot(_next(slots, model), model, other, w)
    else:
        slots = _two_branches(model, z, vapour)
    report = _test(face, slots, sat.t, sat.p, reverse)
    added = {s.phase for s in slots}
    return slots, sat.t, sat.p, sat.residual, sat.steps, report, added, incipient


def _two_branches(model: str, z: Array, beta: float) -> list[Slot]:
    """The liquid (smallest root, 1 − β of the feed) and vapour (largest root, β) slots at the
    saturation; +0.0 stays +0.0 outside the feed."""
    first = Slot(label(model), model, 0, tuple(float(v) for v in (1.0 - beta) * z))
    return [first, Slot(_next([first], model), model, 2, tuple(float(v) for v in beta * z))]


def _kappa(slots: Sequence[Slot]) -> _Kappa:
    """64-i's key of an end set: the sorted multiset of (model, root)."""
    return tuple(sorted((s.model, s.root) for s in slots))


def _early_union(
    case: _TCase,
    lo: float,
    hi: float,
    s_lo: Sequence[Slot],
    s_hi: Sequence[Slot],
    settled: set[_Pair],
) -> tuple[list[Slot], float, float, int, TangentPlaneReport] | None:
    """ADR 0064 Amendment 4 (64-i): the early union at the bracket [lo, hi] of `case`'s PH
    (`name` "h") or PS ("s"). Unless the key pair (κ(lo), κ(hi)) is settled, the gate G1 to G4
    on the end sets; where it holds, the union solved with T free from the gate's amounts at
    t0 = (lo + hi)/2, accepted iff A1 to A5 hold. Speculative: it reads the ends and changes
    nothing but `case.records` (its own record) and `settled` (every rejection but
    `no_convergence` settles the pair). Returns the accepted slots, T, residual, Newton steps
    and test, else `None`."""
    face, z, p, records = case.face, case.z, case.p, case.records
    key = (_kappa(s_lo), _kappa(s_hi))
    if key in settled:
        return None
    n_total = float(z.sum())
    support = int(np.count_nonzero(z > 0.0))
    # G1: both ends hold exactly S slots
    if len(s_lo) != support or len(s_hi) != support:
        return None
    # G2: one to one on (model, root), closest pairs first (max|Δx|, then lo's, then hi's index)
    extra = _extra_slot(s_lo, s_hi)
    if extra is None:
        return None
    union = [*s_lo, replace(extra, phase=_next(s_lo, extra.model))]
    # a state-determined order (`solve_set`'s, then the root), so that the lever's arithmetic does
    # not depend on the ends' slot order (FL1.A7)
    models = face.phase_models
    union.sort(key=lambda s: (models.index(s.model), tuple(_x(s)), s.root))
    # G3: no two slots of U share model and root within τ_comp
    if _collapsed(face, union, None, p):
        return None
    # G4: `_lever`'s system at t0, unclamped, of full numerical rank with every amount > τ_β n
    t0 = 0.5 * (lo + hi)
    rows = [_x(s) for s in union]
    solved = _union_amounts(face, union, rows, z, p, t0, case.target, case.name, n_total)
    if solved is None:
        return None
    amounts, rank = solved
    if rank < len(union) or not bool(np.all(amounts > TAU_BETA * n_total)):
        return None
    start = [
        replace(s, n=tuple(float(v) for v in amount * x))
        for s, amount, x in zip(union, amounts, rows, strict=True)
    ]
    head = f"early union at [{lo!r}, {hi!r}] K"
    code = _early_code(case, start, t0, lo, hi)
    if isinstance(code, str):
        records.append(f"{head} not accepted: {code}")
        if code != "no_convergence":
            settled.add(key)
        return None
    slots, t, residual, count, removed, report = code
    records.extend(removed)
    records.append(f"{head}: union of {len(slots)} slots")
    return slots, t, residual, count, report


def _extra_slot(s_lo: Sequence[Slot], s_hi: Sequence[Slot]) -> Slot | None:
    """64-i G2: the one slot of `s_hi` left unpaired when the ends' slots pair one to one on
    (model, root), closest pairs first; `None` unless exactly one is left."""
    pairs = sorted(
        (float(np.max(np.abs(_x(a) - _x(b)))), i, j)
        for i, a in enumerate(s_lo)
        for j, b in enumerate(s_hi)
        if a.model == b.model and a.root == b.root
    )
    used_lo: set[int] = set()
    used_hi: set[int] = set()
    for _, i, j in pairs:
        if i not in used_lo and j not in used_hi:
            used_lo.add(i)
            used_hi.add(j)
    free_hi = [j for j in range(len(s_hi)) if j not in used_hi]
    if len(free_hi) != 1:
        return None
    return s_hi[free_hi[0]]


def _union_amounts(
    face: PhaseModelEvaluator, union: Sequence[Slot], rows: list[Array], z: Array, p: float,
    t0: float, target: float, name: str, n_total: float,
) -> tuple[Array, int] | None:  # fmt: skip
    """64-i G4's system: `_lever`'s least squares at t0, unclamped; its amounts and numerical
    rank, `None` where a read or the solve fails."""
    try:
        spec = []
        for s in union:
            point = _at(face, s.model, t0, p, np.asarray(s.n), s.root)
            spec.append(point.h if name == "h" else point.s)
        scale = abs(target) / n_total if target else 1.0
        a = np.vstack([np.array(rows).T, np.array(spec)[None, :] / scale])
        b = np.concatenate([z, [target / scale]])
        amounts, _, rank, _ = np.linalg.lstsq(a, b, rcond=None)
    except (FlashError, np.linalg.LinAlgError):
        return None
    return amounts, rank


def _early_code(
    case: _TCase, start: Sequence[Slot], t0: float, lo: float, hi: float
) -> str | tuple[list[Slot], float, float, int, list[str], TangentPlaneReport]:
    """64-i's acceptance of the union `start` at `case`'s spec: the solved set (slots, T,
    residual, steps, removal records, test) when A1 to A5 hold, else the rejection code."""
    face, z, p, target = case.face, case.z, case.p, case.target
    n_total = float(z.sum())
    try:
        slots, t, residual, count, removed = _union_solve(face, start, z, p, t0, case.form, target)
    except (FlashError, np.linalg.LinAlgError):
        return "no_convergence"
    # A2 (before A1's residuals, which read the amounts): no slot removed, each amount finite
    # and > τ_β n at the returned state
    amounts = [sum(s.n) for s in slots]
    if len(slots) != len(start) or not all(
        math.isfinite(a) and a > TAU_BETA * n_total for a in amounts
    ):
        return "vanished"
    # A1: the returned state converged, recomputed there
    if not (math.isfinite(t) and _early_converged(face, slots, z, p, t, target, case.name)):
        return "no_convergence"
    if not lo <= t <= hi:  # A3
        return "outside_bracket"
    if _collapsed(face, slots, t, p):  # A4
        return "collapsed"
    report = _union_test(face, slots, t, p, case.reverse)  # A5
    if report.result == "fail":
        return "witness"
    if report.result != "pass":
        return f"unassessed ({report.reason})"
    _, models = tested(face, slots)
    scalar = {m for m, _ in report.solids}
    for model in models:
        if model not in scalar and not any(
            o.model == model and math.isfinite(o.tm) for o in report.trials
        ):
            return f"unassessed (uncovered {model})"
    return slots, t, residual, count, removed, report


def _early_converged(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    z: Array,
    p: float,
    t: float,
    target: float,
    name: str,
) -> bool:
    """64-i A1's bounds at the state: max |Δ ln f| ≤ `_LN_F_TARGET` (each (p, i) against the
    first slot holding i), every balance row |Σ_p n_{p,i} − z_i|/z_i ≤ `_EARLY_BALANCE`, the
    spec row |Σ_p n_p y_p − Y*|/(|Y*|/Σz) ≤ `_EARLY_SPEC`."""
    n = np.array([s.n for s in slots], dtype=float)
    ats = [_at(face, s.model, t, p, n[k], s.root) for k, s in enumerate(slots)]
    on = z > 0.0
    first: dict[int, float] = {}
    worst = 0.0
    for k, at in enumerate(ats):
        held = np.flatnonzero(on & (n[k] > 0.0))
        ln_f = np.log(n[k][held] / n[k].sum()) + at.ln_phi[held]
        for i, value in zip((int(j) for j in held), ln_f.tolist(), strict=True):
            if i in first:
                worst = max(worst, abs(value - first[i]))
            else:
                first[i] = value
    balance = float(np.max(np.abs(n.sum(axis=0)[on] - z[on]) / z[on]))
    extensive = sum(float(n[k].sum()) * (at.h if name == "h" else at.s) for k, at in enumerate(ats))
    scale = abs(target) / float(z.sum()) if target else 1.0
    spec = abs(extensive - target) / scale
    return worst <= _LN_F_TARGET and balance <= _EARLY_BALANCE and spec <= _EARLY_SPEC


def _collapsed(face: PhaseModelEvaluator, slots: Sequence[Slot], t: float | None, p: float) -> bool:
    """64-i G3 (`t` None) and A4: two slots share model and root within τ_comp in x (and, for
    FLUID at `t`, within τ_comp in ln v)."""
    for k, a in enumerate(slots):
        for b in slots[k + 1 :]:
            if a.model != b.model or a.root != b.root:
                continue
            if _near(face, a, b, t, p):
                return True
    return False


def _near(face: PhaseModelEvaluator, a: Slot, b: Slot, t: float | None, p: float) -> bool:
    """`_merge`'s and `_collapsed`'s test of two slots of one model: x within τ_comp and, for
    FLUID at `t` (`None`: not read), ln v within τ_comp."""
    if float(np.max(np.abs(_x(a) - _x(b)))) > TAU_COMP:
        return False
    if t is not None and face.fluid_model == "single":
        v1 = _at(face, a.model, t, p, np.asarray(a.n), a.root).v
        v2 = _at(face, b.model, t, p, np.asarray(b.n), b.root).v
        if abs(math.log(v1) - math.log(v2)) > TAU_COMP:
            return False
    return True


#: E-F5-11's seams: the early attempt's solve and its stability test (test doubles replace
#: these names; the flash's other solves and tests are untouched).
_union_solve = solve_set


def _union_test(
    face: PhaseModelEvaluator, slots: Sequence[Slot], t: float, p: float, reverse: bool
) -> TangentPlaneReport:
    """The early attempt's stability test (`_test`; a seam of E-F5-11)."""
    return _test(face, slots, t, p, reverse)


def _lever(
    face: PhaseModelEvaluator, slots: list[Slot], z: Array, t: float, p: float, target: float,
    name: str,
) -> list[Slot]:  # fmt: skip
    """Amounts from Σ_p n_p x_p = z and Σ_p n_p h_p = H (least squares, kept positive)."""
    rows = [_x(s) for s in slots]
    spec = []
    for s in slots:
        point = _at(face, s.model, t, p, np.asarray(s.n), s.root)
        spec.append(point.h if name == "h" else point.s)
    scale = abs(target) / z.sum() if target else 1.0
    a = np.vstack([np.array(rows).T, np.array(spec)[None, :] / scale])
    b = np.concatenate([z, [target / scale]])
    amounts, *_ = np.linalg.lstsq(a, b, rcond=None)
    amounts = np.maximum(amounts, 1e-6 * z.sum())
    return [
        replace(s, n=tuple(float(v) for v in amount * x))
        for s, amount, x in zip(slots, amounts, rows, strict=True)
    ]


def _relabels(warm: Sequence[Slot], final: Sequence[Slot]) -> list[str]:
    """Q4.R4's moves: each warm slot continues as the final slot of its model nearest its warm
    composition (greedy over the closest pairs, one-to-one; DECISION F5-W2a-4)."""
    pairs = sorted(
        (float(np.max(np.abs(_x(w) - _x(f)))), a, b)
        for a, w in enumerate(warm)
        for b, f in enumerate(final)
        if w.model == f.model
    )
    used_w: set[int] = set()
    used_f: set[int] = set()
    moves: list[tuple[int, str]] = []
    for _, a, b in pairs:
        if a in used_w or b in used_f:
            continue
        used_w.add(a)
        used_f.add(b)
        if warm[a].phase != final[b].phase:
            moves.append((a, f"{warm[a].phase.render()}->{final[b].phase.render()}"))
    return [move for _, move in sorted(moves)]


@dataclass(frozen=True, slots=True)
class _Closing:
    """`_closure`'s inputs beside the solved point: Q4.R3's composition keys, the molar masses,
    the warm slots (Q4.R4), the labels added inside the attempt, and the point's name."""

    keys: Sequence[int]
    molar_masses: Sequence[float]
    warm: Sequence[Slot] | None
    added: set[PhaseId]
    point: str


def _closure(
    face: PhaseModelEvaluator, slots: list[Slot], t: float, p: float, report: TangentPlaneReport,
    records: list[str], residual: float, iterations: int, closing: _Closing,
) -> FaceFlash:  # fmt: skip
    """Q4.R3's labels, Q4.R4's relabel record, the characters. A converged set that holds a slot
    D6's `confined_exclusive` forbids is no result: refused (DECISION F5-W5b-5). A claimed state
    (`_UNTESTED`) is opened as it is: the verifier fails it."""
    if report is not _UNTESTED:
        exclusion.refuse_slots(face, slots)
    masses = np.asarray(closing.molar_masses, dtype=float)
    ats = [_at(face, s.model, t, p, np.asarray(s.n), s.root) for s in slots]
    slot_keys = []
    heads = [label(s.model) for s in slots]
    for s, at, head in zip(slots, ats, heads, strict=True):
        x = _x(s)
        molar_mass = float(x @ masses)
        v_hat = at.v / molar_mass if head.family == "FLUID" else None
        slot_keys.append(SlotKey(head.family, head.qualifier, tuple(float(v) for v in x), v_hat,
                                 float(sum(s.n) * molar_mass)))  # fmt: skip
    ordered = order(slot_keys, closing.keys)
    final = [
        replace(slots[i], phase=pid)
        for pid, i in zip(ordered.ids, ordered.permutation, strict=True)
    ]
    moves = _relabels(closing.warm or (), final)
    if moves:
        records.append(f"relabel({closing.point}: {', '.join(moves)})")
    picked = [ats[i] for i in ordered.permutation]
    characters = _characters(final, picked)
    return FaceFlash(
        tuple(final), ordered.ids, t, p, report, ordered, characters, tuple(a.pi for a in picked),
        tuple(a.v for a in picked), tuple(a.rho for a in picked), tuple(records), residual,
        iterations,
    )  # fmt: skip


def _characters(final: Sequence[Slot], picked: Sequence[_At]) -> tuple[str | None, ...]:
    """Each final slot's closure character: of a FLUID slot by its Π, else `None`."""
    return tuple(
        (
            ("liquid_like" if a.pi > LIQUID_LIKE_ABOVE else "vapour_like")
            if s.phase.family == "FLUID"
            else None
        )
        for s, a in zip(final, picked, strict=True)
    )


#: ADR 0081 D2: a claimed state is opened untested; the verifier runs its own stability test
#: (`verify/tpd_search.py`), so no trial runs here and nothing reads this report's numbers.
_UNTESTED: Final = TangentPlaneReport(
    "unsupported", None, None, "", "claim_untested", False, None, None, (), (), (), None,
    math.nan, None, (),
)  # fmt: skip


def claimed_face(
    face: PhaseModelEvaluator,
    slots: Sequence[Slot],
    t: float,
    p: float,
    keys: Sequence[int],
    molar_masses: Sequence[float],
    point: str = "point",
) -> FaceFlash:
    """ADR 0081 D2: the point at a claimed state, opened without a flash or a Newton step: the
    claimed slots at the claimed (T, P), labelled and ordered by Q4.R3 from their models
    (`_closure`, so a slot's id is the method's rendering, never the claim's), their
    characters, Π, v and ρ from the face. `residual` is the worst |ln f_p,i − ln f_q,i| over
    the components each pair of slots carries (the fixed-set residual at the claim, recomputed
    on `face`); `iterations` 0; `stability` untested (`_UNTESTED`). Raises `FlashError` where a
    slot's root is absent (`_at`)."""
    worst = 0.0
    first: dict[int, float] = {}
    for slot in slots:
        n = np.asarray(slot.n, dtype=float)
        on = carries(face, slot.model) & (n > 0.0)
        ln_f = _ln_f(_at(face, slot.model, t, p, n, slot.root), n, on)
        for i, value in zip(np.flatnonzero(on), ln_f, strict=True):
            if int(i) in first:
                worst = max(worst, abs(float(value) - first[int(i)]))
            else:
                first[int(i)] = float(value)
    closing = _Closing(keys, molar_masses, None, set(), point)
    return _closure(face, list(slots), t, p, _UNTESTED, [], worst, 0, closing)
