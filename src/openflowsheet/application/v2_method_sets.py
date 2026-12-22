"""The method sets of a v2-compiled run (F4-BND §4.2; ADR 0063 D5 at run level).

A revision's `property_methods.overrides` assigns a registered method to an instance (admitted by
`revision_v2.validate.method_overrides` and `units_v2.binding.admit`); every other instance takes
the default. `resolve_overrides` maps each overridden instance to its method's descriptor, an
override naming the default dropped (same digest: no second composition, no boundary).
`distinct_methods` lists the override methods without repeats, sorted by id (UTF-8 bytes), the
order the run composes them in after the default. `lock_rows` is the data lock's `methods` rows:
one per (substream, method), so a revision with no override locks exactly the rows it did before.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING, Any

from openflowsheet.records.lock import method_entry
from openflowsheet.revision_v2.validate import method_overrides

if TYPE_CHECKING:
    from openflowsheet.registry import Registry
    from openflowsheet.registry.descriptor import Registered

__all__ = ["distinct_methods", "lock_rows", "resolve_overrides"]


def resolve_overrides(
    document: Mapping[str, Any], registry: Registry, default: Registered
) -> dict[str, Registered]:
    """Instance id -> the registered method of each admitted override whose id is not the
    default's (admission refused every other, so each id resolves)."""
    admitted, _ = method_overrides(document)
    return {
        instance: registry.resolve("property_method", method)
        for instance, method in admitted.items()
        if method != default.id
    }


def distinct_methods(overrides: Mapping[str, Registered]) -> tuple[Registered, ...]:
    """The override methods, each once, sorted by id in UTF-8 byte order."""
    by_id = {descriptor.id: descriptor for descriptor in overrides.values()}
    return tuple(by_id[i] for i in sorted(by_id, key=lambda i: i.encode("utf-8")))


def lock_rows(
    substreams: Iterable[str], default: Registered, overrides: Mapping[str, Registered]
) -> list[dict[str, str]]:
    """The lock's `methods` rows: per substream, the default's then each distinct override's."""
    methods = (default, *distinct_methods(overrides))
    return [
        method_entry(substream, descriptor) for substream in substreams for descriptor in methods
    ]
