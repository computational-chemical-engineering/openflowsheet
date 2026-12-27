"""The delegated face (F5-WO2b-1; design note `F5-WO2b-design.md` section 5.1, Q1, Q2).

A delegating composed method (`methods.compose.ComposedProvider`) with more than one component
speaks only the frozen provider protocol: one phase, one state, legacy names. `DelegatedFace`
wraps it as a `PhaseModelEvaluator` (`methods/phase_model.py`) so the native machinery reads it
as it reads `cubic.pr-v1`'s face, and `DelegatedProvider` gives it the `NativeProvider` surface
(`face`, `keys`, `describe()`, `describe_method()`, `evaluate_root`). This module imports
`methods.*`, `thermo`, `material.state` (and `compiled`, already in their closure) only, never
`phase/`, so the verifier may use it.

**Evaluation.** Per point k one `evaluate_phase` of the delegate at `EvaluationState(n_k, T_k,
P_k)` in the model's phase, items `h`, then `s` and `v` where the method provides them, then
`lnphi_<c>` for each c of the model's support, with the derivatives in T, P and every n_<c>.
R = 1 (a `split` method's phase is its family). The fields are the result's floats unchanged:
nothing here does arithmetic on a value or a derivative, it only places them. `present[0, k]`
is the result's status `ok`; a refused point leaves NaN fields and its message in
`refusals[(phase, k)]`. Not provided, hence NaN: `character` (a split model's family decides),
`rho`, and `s`, `v` where the method lacks them, and ln φ outside the model's support (never
read: Q4.R8).

`DelegatedFace.refusals` (F5-WO2b-1-2) is mutable per-run state on a face cached per composition:
sound single-threaded, not safe for concurrent solves.

**`derivative_singular` retry.** A call refused with a message beginning `derivative_singular:`
is repeated once with the n-derivatives of the zero-amount components omitted, and those columns
are filled +0.0 (a zero amount is never an unknown; design note R4); wilson-ig-v2's `s` takes
this retry (F6GAP GAP-2, S11.A78 restated). When the retry is refused `derivative_singular`
again and `s` is asked (a delegate that cannot answer ds/dn at any zero amount; ruling
LINE07-F5-WO2b1-R4), the call is split: every other item with the retry's derivatives
(zero-amount columns +0.0), `s` with its T, P derivatives only and its n-columns NaN, so whatever
reads ds/dn at that state is refused typed (`phase.flash.delegated_flash`).

**`entering`** (F7; `docs/derivations/F7-absent.md` section 2). A face built with it answers the
n-derivatives of a zero-amount component too, but for `s`: where an amount is zero and `s` is asked
among other items, those are asked once more without `s`, so that the refusal of ds/dn does not
take their columns. A zero-amount column no call answers is NaN there (+0.0 without `entering`), so
that its reader can name it. `DelegatedProvider.entering` is the provider over that face.

**Supports** (Q2, Q4.R8): `SUPPORTS`, by method id, model -> the components it holds; a method
absent from it has full supports. **Wilson K sources**: the face offers none (`WILSON_SKIPPED`),
so `phase.trials` skips D2's two Wilson generators and records it; the near-pure trials run.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from functools import cached_property
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState
from openflowsheet.methods.compose import ComposedProvider
from openflowsheet.methods.description import MethodDescription
from openflowsheet.methods.phase_model import Field, PhaseModelValues
from openflowsheet.thermo import PropertyCapabilities, PropertyRequest, PropertyResult

__all__ = [
    "SUPPORTS",
    "WILSON_SKIPPED",
    "DelegatedFace",
    "DelegatedProvider",
    "delegated_face",
]

type Array = NDArray[np.float64]

#: The delegate's phase rule as Q4.R8 supports, by method id (design note Q2): pr-c1's liquid is
#: pure NH3's liquid root and refuses ln φ of a light gas (R-143; the provider's
#: `numerical_limitations`). A method absent here has full supports.
SUPPORTS: Final[Mapping[str, Mapping[str, tuple[str, ...]]]] = {
    "composed.pr-c1-v1": {"LIQUID": ("NH3",)},
}
#: The K sources of D2's Wilson generators the face does not offer (`phase.trials.k_values`
#: reads them by name): with none, both generators are skipped and recorded there.
WILSON_SKIPPED: Final = ("saturation_pressures", "composition_free_k", "critical_constants")
#: The properties placed besides ln φ, in request order, where the method provides them.
_ITEMS: Final = ("h", "s", "v")
_SINGULAR: Final = "derivative_singular:"


class DelegatedFace:
    """A delegating composed method with C >= 2 as a `PhaseModelEvaluator` (module docstring)."""

    def __init__(
        self,
        provider: ComposedProvider,
        context: EvaluationContext | None = None,
        *,
        entering: bool = False,
    ) -> None:
        self._entering = entering
        #: The retry's zero-amount columns: a zero that stands for no answer is not a derivative.
        self._unanswered = float("nan") if entering else 0.0
        capabilities = provider.describe()
        description = provider.describe_method()
        self.provider = provider
        #: The context of every delegate call: by default the one `phase.flash.flash` builds.
        self.context = context or EvaluationContext(
            capabilities.provider_id, capabilities.data_sha256
        )
        self._components = capabilities.components
        self._phase_models = tuple(model.phase for model in description.phase_models)
        self._items = tuple(item for item in _ITEMS if item in capabilities.properties)
        #: Q4.R8 supports (module docstring), model -> components.
        self.supports: Mapping[str, tuple[str, ...]] = SUPPORTS.get(capabilities.provider_id, {})
        #: The refusal message of each point the last `evaluate` of a phase found absent.
        self.refusals: dict[tuple[str, int], str] = {}

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "split"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return self._phase_models

    def support(self, phase: str) -> tuple[str, ...]:
        """The components `phase`'s model holds (its declared support, else every component)."""
        return self.supports.get(phase, self._components)

    def call(
        self,
        phase: str,
        temperature: float,
        pressure: float,
        n: Sequence[float],
        items: Sequence[str],
    ) -> PropertyResult:
        """One delegate call with T, P and n derivatives of `items`, and the
        `derivative_singular` retry; with `entering` one more (module docstring)."""
        if not self._entering or all(float(x) != 0.0 for x in n):
            return self._answered(phase, temperature, pressure, n, items)
        found = self._answered(phase, temperature, pressure, n, items)
        rest = tuple(item for item in items if item != "s")
        if found.status != "ok" or not rest or len(rest) == len(items):
            return found
        apart = self._answered(phase, temperature, pressure, n, rest)
        if apart.status != "ok":
            return apart
        return replace(found, derivatives={**found.derivatives, **apart.derivatives})

    def _answered(
        self,
        phase: str,
        temperature: float,
        pressure: float,
        n: Sequence[float],
        items: Sequence[str],
    ) -> PropertyResult:
        """`call` without `entering`'s further call."""
        components = self._components
        state = EvaluationState(tuple(float(x) for x in n), temperature, pressure)
        flows = tuple(f"n_{c}" for c in components)
        result = self.provider.evaluate_phase(
            _request(state, phase, items, ("T", "P", *flows)), self.context
        )
        if result.status == "ok" or not result.message.startswith(_SINGULAR):
            return result
        zero = {f"n_{c}" for c, amount in zip(components, state.n, strict=True) if amount == 0.0}
        kept = tuple(flow for flow in flows if flow not in zero)
        retried = self.provider.evaluate_phase(
            _request(state, phase, items, ("T", "P", *kept)), self.context
        )
        if retried.status == "ok":
            return _filled(retried, flows, zero, self._unanswered)
        rest = tuple(item for item in items if item != "s")
        if len(rest) == len(items) or not rest or not retried.message.startswith(_SINGULAR):
            return retried
        first = self.provider.evaluate_phase(
            _request(state, phase, rest, ("T", "P", *kept)), self.context
        )
        if first.status != "ok":
            return first
        entropy = self.provider.evaluate_phase(
            _request(state, phase, ("s",), ("T", "P")), self.context
        )
        if entropy.status != "ok":
            return entropy
        found = _filled(first, flows, zero, self._unanswered)
        row = entropy.derivatives["s"]
        s_row = {"T": row["T"], "P": row["P"], **{flow: float("nan") for flow in flows}}
        return replace(
            found,
            values={
                item: entropy.values["s"] if item == "s" else found.values[item] for item in items
            },
            derivatives={item: s_row if item == "s" else found.derivatives[item] for item in items},
        )

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        """The phase model `phase` at N points (module docstring)."""
        components = self._components
        count, size = len(temperature), len(components)
        support = self.support(phase)
        columns = [components.index(c) for c in support]
        items = (*self._items, *(f"lnphi_{c}" for c in support))
        flows = tuple(f"n_{c}" for c in components)

        def blank(*shape: int) -> list[Array]:
            return [np.full((1, count, *shape), np.nan) for _ in range(3)] + [
                np.full((1, count, *shape, size), np.nan)
            ]

        scalars = {name: blank() for name in ("h", "s", "v", "rho")}
        ln_phi = blank(size)
        present = np.zeros((1, count), dtype=bool)
        self.refusals = {key: m for key, m in self.refusals.items() if key[0] != phase}
        for k in range(count):
            result = self.call(phase, float(temperature[k]), float(pressure[k]), n[k], items)
            if result.status != "ok":
                self.refusals[(phase, k)] = result.message
                continue
            present[0, k] = True
            for item in self._items:
                _place(scalars[item], (0, k), result, item, flows)
            for i, c in zip(columns, support, strict=True):
                _place(ln_phi, (0, k, i), result, f"lnphi_{c}", flows)
        return PhaseModelValues(
            phase=phase,
            present=present,
            character=np.full((1, count), np.nan),
            ln_phi=Field(*ln_phi),
            h=Field(*scalars["h"]),
            s=Field(*scalars["s"]),
            v=Field(*scalars["v"]),
            rho=Field(*scalars["rho"]),
        )


def _request(
    state: EvaluationState, phase: str, items: Sequence[str], derivatives: tuple[str, ...]
) -> PropertyRequest:
    """The frozen-protocol request at an `EvaluationState` (`ComposedProvider` takes it)."""
    return PropertyRequest(
        state,  # type: ignore[arg-type]
        phase,  # type: ignore[arg-type]
        tuple(items),
        derivatives,
    )


def _filled(
    result: PropertyResult, flows: tuple[str, ...], zero: set[str], unanswered: float
) -> PropertyResult:
    """`result` with every derivative row over all `flows`, the `zero` columns `unanswered`
    (+0.0: the retry's omitted n-derivatives), every other float unchanged."""
    rows = {
        item: {
            "T": row["T"],
            "P": row["P"],
            **{flow: unanswered if flow in zero else row[flow] for flow in flows},
        }
        for item, row in result.derivatives.items()
    }
    return replace(result, derivatives=rows)


def _place(
    parts: list[Array],
    at: tuple[int, ...],
    result: PropertyResult,
    item: str,
    flows: tuple[str, ...],
) -> None:
    """The result's value and derivatives of `item` into `parts` (value, d_t, d_p, d_n) at
    `at`, unchanged."""
    value, d_t, d_p, d_n = parts
    row = result.derivatives[item]
    value[at] = result.values[item]
    d_t[at] = row["T"]
    d_p[at] = row["P"]
    for j, flow in enumerate(flows):
        d_n[(*at, j)] = row[flow]


class DelegatedProvider:
    """A delegating composed method with C >= 2 on the `NativeProvider` surface the native
    machinery reads (module docstring)."""

    def __init__(self, face: DelegatedFace) -> None:
        self.face = face
        #: One model per family: ordinals never tie on composition (Q4.R3), substream order.
        self.keys: tuple[int, ...] = tuple(range(len(face.components)))

    @cached_property
    def entering(self) -> DelegatedProvider:
        """This provider over its face built with `entering` (module docstring)."""
        return DelegatedProvider(
            DelegatedFace(self.face.provider, self.face.context, entering=True)
        )

    def describe(self) -> PropertyCapabilities:
        return self.face.provider.describe()

    def describe_method(self) -> MethodDescription:
        return self.face.provider.describe_method()

    def evaluate_root(
        self,
        phase: str,
        temperature: float,
        pressure: float,
        n: Sequence[float],
        items: Sequence[str],
        root: int = 0,
    ) -> PropertyResult | str:
        """One state at `phase` (R = 1, so `root` is 0): the delegate's result with T, P and n
        derivatives of `items`, or its refusal message."""
        if root != 0:
            return (
                f"root_absent: {self.describe().provider_id} has no root {root} at "
                f"T={temperature!r}, P={pressure!r}"
            )
        result = self.face.call(phase, temperature, pressure, n, items)
        return result if result.status == "ok" else result.message


def delegated_face(method: object) -> DelegatedFace | None:
    """The delegated face of a `ComposedProvider` with C >= 2, fluid model `split` and phase
    models exactly {LIQUID, VAPOR}; `None` for any other method."""
    if not isinstance(method, ComposedProvider):
        return None
    description = method.describe_method()
    models = sorted(model.phase for model in description.phase_models)
    if (
        len(method.describe().components) < 2
        or description.fluid_model != "split"
        or models != ["LIQUID", "VAPOR"]
    ):
        return None
    return DelegatedFace(method)
