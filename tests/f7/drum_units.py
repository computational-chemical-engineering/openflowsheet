"""`std.flash.dynamic` and `std.pid.dynamic` for the tests, and a registry with more units."""

from __future__ import annotations

import copy
from collections.abc import Sequence
from typing import Any

from openflowsheet.registry import Registry, default_registry, discovery
from openflowsheet.std import flash_dynamic, pid_dynamic
from openflowsheet.std.flash_dynamic import FlashDynamic as Drum

__all__ = ["Drum", "entries", "registry", "registry_with"]


def entries() -> list[dict[str, Any]]:
    return copy.deepcopy([flash_dynamic.DESCRIPTOR, pid_dynamic.DESCRIPTOR])


def registry_with(added: Sequence[dict[str, Any]]) -> Registry:
    """The built-in registry and the descriptors `added`."""
    tables = discovery.builtin_tables()
    tables["std"] = [*tables["std"], *added]
    found = Registry.build(builtin_tables=tables, packages=[])
    assert found.quarantined == (), found.quarantined
    return found


registry = default_registry
