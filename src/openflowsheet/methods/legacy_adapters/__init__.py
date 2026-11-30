"""Legacy adapters (ADR 0063 D1): a legacy provider's property names as vocabulary items, and its
`EvaluationState` as the `StreamState` the legacy path builds (ADR 0062 D2).

One module per provider. A provider that does not provide an item maps nothing for it, and
SYN-001's `lnK` is mapped by no adapter (F4 composes no SYN-001 method).

`DelegateAnchors` is a delegating method's anchor evaluator (ADR 0063 D4 step 2, F4-WO3): `ig` by
the adapter's ideal-gas evaluation (`Delegate.ideal_gas`), `l` as the delegate's LIQUID of pure c
at (T°, P°) through `evaluate_phase`, so through its guard and domain (Q2.R9 (c)).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.state import EvaluationState, StreamState
from openflowsheet.methods.convention import P_STD, T_STD, AnchorValue
from openflowsheet.methods.vocabulary import ITEMS
from openflowsheet.thermo import Phase, PropertyProvider, PropertyRequest

__all__ = ["DelegateAnchors", "LegacyAdapter", "domain_refusal", "pure_phase"]

_LNPHI = "lnphi_"


@dataclass(frozen=True, slots=True)
class LegacyAdapter:
    """The map between one legacy provider's property names and `vocab-v1` items."""

    provider_id: str
    #: The vocabulary items the provider provides (`lnphi` stands for every `lnphi_<c>`).
    items: tuple[str, ...]

    def __post_init__(self) -> None:
        unknown = [name for name in self.items if name not in ITEMS]
        if unknown:
            raise ValueError(f"not vocab-v1 items: {unknown}")

    def item_of(self, legacy_name: str) -> tuple[str, str | None] | None:
        """`(item, component)` of a legacy name; `None` if this provider maps nothing for it."""
        if legacy_name.startswith(_LNPHI) and len(legacy_name) > len(_LNPHI):
            return ("lnphi", legacy_name[len(_LNPHI) :]) if "lnphi" in self.items else None
        return (legacy_name, None) if legacy_name in self.items and legacy_name != "lnphi" else None

    def legacy_name_of(self, item: str, component: str | None = None) -> str | None:
        """The legacy name of an item (of `lnphi[component]`); `None` if the provider lacks it."""
        if item not in self.items:
            return None
        if item == "lnphi":
            return None if component is None else f"{_LNPHI}{component}"
        return item if component is None else None

    def legacy_names(self, components: tuple[str, ...]) -> tuple[str, ...]:
        """Every legacy name of the provider for `components`, items in `items` order."""
        names: list[str] = []
        for item in self.items:
            if item == "lnphi":
                names.extend(f"{_LNPHI}{c}" for c in components)
            else:
                names.append(item)
        return tuple(names)

    @staticmethod
    def to_stream_state(state: EvaluationState) -> StreamState:
        """The `nTP-v1` stream the legacy path builds; `ValueError` if attributes are carried."""
        return state.to_stream_state()


def domain_refusal(provider: PropertyProvider) -> str | None:
    """`out_of_domain: ...` when (T°, P°) leaves the provider's declared box, else `None`."""
    box = provider.describe().domain
    (t_lo, t_hi), (p_lo, p_hi) = box["T"], box["P"]
    if not t_lo <= T_STD <= t_hi:
        return f"out_of_domain: T° = {T_STD!r} K outside [{t_lo!r}, {t_hi!r}] K"
    if not p_lo <= P_STD <= p_hi:
        return f"out_of_domain: P° = {P_STD!r} Pa outside [{p_lo!r}, {p_hi!r}] Pa"
    return None


def pure_phase(
    provider: PropertyProvider,
    component: str,
    phase: Phase,
    entropy: bool,
    context: EvaluationContext,
) -> AnchorValue | str:
    """h (and s if `entropy`) of `phase` of pure `component` at (T°, P°) through the provider's
    `evaluate_phase` (n = e_c, the others `+0.0`), or its refusal message."""
    components = provider.describe().components
    n = tuple(1.0 if name == component else 0.0 for name in components)
    names = ("h", "s") if entropy else ("h",)
    result = provider.evaluate_phase(
        PropertyRequest(StreamState(n, T_STD, P_STD), phase, names, ()), context
    )
    if result.status != "ok":
        return result.message or str(result.status)
    return AnchorValue(result.values["h"], result.values["s"] if entropy else None)


@dataclass(frozen=True, slots=True)
class DelegateAnchors:
    """A delegating method's `AnchorEvaluator` (`methods.convention`)."""

    method: str
    native_convention: str
    provides_entropy: bool
    provider: PropertyProvider
    #: The adapter's ideal-gas evaluation of pure c at (T°, P°) (D4 step 2, `ig`).
    ideal_gas: Callable[[PropertyProvider, str], AnchorValue | str]
    context: EvaluationContext

    def phases(self, component: str) -> tuple[str, ...]:
        return ("ig", "l")

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        if phase == "ig":
            return self.ideal_gas(self.provider, component)
        if phase == "l":
            return pure_phase(
                self.provider, component, "LIQUID", self.provides_entropy, self.context
            )
        raise ValueError(f"{self.method} evaluates no {phase} anchor")
