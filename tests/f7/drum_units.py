"""`std.flash.dynamic` and `std.pid.dynamic` for the tests, in a registry with them."""

from __future__ import annotations

import copy
from collections.abc import Sequence
from functools import cache
from typing import Any

from openflowsheet.registry import Registry, discovery
from openflowsheet.std import flash_dynamic, pid_dynamic
from openflowsheet.std.flash_dynamic import FlashDynamic as Drum

__all__ = ["Drum", "entries", "registry", "registry_with"]


def entries() -> list[dict[str, Any]]:
    return copy.deepcopy([flash_dynamic.DESCRIPTOR, pid_dynamic.DESCRIPTOR])


def registry_with(added: Sequence[dict[str, Any]]) -> Registry:
    tables = discovery.builtin_tables()
    tables["std"] = [*tables["std"], *added]
    registry = Registry.build(builtin_tables=tables, packages=[])
    assert registry.quarantined == (), registry.quarantined
    return registry


@cache
def registry() -> Registry:
    """The built-in registry and the two units."""
    return registry_with(entries())
