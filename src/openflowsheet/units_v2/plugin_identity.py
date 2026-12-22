"""An installed plugin's code is part of the identity of the runs that select it (X01-SEL).

A run's identity holds each extension's `self_sha256`, the hash of the files the descriptor lists
in `implementation.modules` (ADR 0060 D3), and, per unit, the (id, version, descriptor_sha256,
self_sha256) the unit declares (ADR 0065 D3, `model_version`). For a built-in both are asserted by
the repository's checks. For a plugin they are the author's, so they are checked where it is
selected (DECISION X01-SEL-2):

- `unhashed_factory(entry)`, at admission: the factory's module file is not in `modules`, so an
  edit to it would leave the identity unchanged;
- `misdeclared(entry, declaration)`, when the unit is built: the declared `model` is not the
  registered descriptor's.

Both are `factory_unavailable(<kind>, <id>)`: the extension stays listed, and nothing of it runs.
Only the factory module is checked; the other files a plugin imports are the author's to list
(docs-site/guide/plugins.md).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.registry import Registered
    from openflowsheet.units_v2.types import UnitDeclaration

__all__ = ["misdeclared", "unhashed_factory"]


def _unavailable(entry: Registered) -> Coded:
    return Coded("factory_unavailable", {"kind": entry.kind, "id": entry.id})


def unhashed_factory(entry: Registered) -> Coded | None:
    """The refusal of a plugin's descriptor whose factory module is outside its `modules`."""
    implementation = entry.document["implementation"]
    if entry.origin == "builtin" or implementation["factory"] is None:
        return None
    path = implementation["factory"]["module"].replace(".", "/")
    hashed = {f"{path}.py", f"{path}/__init__.py"} & set(implementation["modules"])
    return None if hashed else _unavailable(entry)


def misdeclared(entry: Registered, declaration: UnitDeclaration) -> Coded | None:
    """The refusal of a plugin's unit whose declared `model` is not `entry`'s."""
    registered = (entry.id, entry.version, entry.descriptor_sha256, entry.self_sha256)
    if entry.origin == "builtin" or tuple(declaration.model) == registered:
        return None
    return _unavailable(entry)
