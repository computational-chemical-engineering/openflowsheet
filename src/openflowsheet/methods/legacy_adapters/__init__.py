"""Legacy adapters (ADR 0063 D1): a legacy provider's property names as vocabulary items, and its
`EvaluationState` as the `StreamState` the legacy path builds (ADR 0062 D2).

One module per provider. A provider that does not provide an item maps nothing for it, and
SYN-001's `lnK` is mapped by no adapter (F4 composes no SYN-001 method).
"""

from __future__ import annotations

from dataclasses import dataclass

from openflowsheet.material.state import EvaluationState, StreamState
from openflowsheet.methods.vocabulary import ITEMS

__all__ = ["LegacyAdapter"]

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
