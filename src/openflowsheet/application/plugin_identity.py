"""An installed plugin's code is part of the identity of the runs that select it (X01-SEL).

A run's identity holds each extension's `self_sha256`, the hash of the files the descriptor lists
in `implementation.modules` (ADR 0060 D3), and, per unit, the (id, version, descriptor_sha256,
self_sha256) the unit declares (ADR 0065 D3, `model_version`). For a built-in both are asserted by
the repository's checks. For a plugin they are the author's, so they are checked where it is
selected (DECISION X01-SEL-2):

- `selection_refusals(revision)`, with the compiler's admission: a selected unit's or method's
  factory module file is not in `modules`, so an edit to it would leave the identity unchanged;
- `misdeclared(entry, declaration)`, when the unit is built: the declared `model` is not the
  registered descriptor's.

Both are `factory_unavailable(<kind>, <id>)`: the extension stays listed and the run is refused.
Only the factory module is checked; the other files a plugin imports are the author's to list
(docs-site/guide/plugins.md).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from openflowsheet.registry import Registered, default_registry
from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.revision_v2 import RevisionV2
    from openflowsheet.units_v2.types import UnitDeclaration

__all__ = ["misdeclared", "selection_refusals"]


def _unavailable(entry: Registered) -> Coded:
    return Coded("factory_unavailable", {"kind": entry.kind, "id": entry.id})


def _unhashed(entry: Registered) -> bool:
    implementation = entry.document["implementation"]
    if entry.origin == "builtin" or implementation["factory"] is None:
        return False
    path = implementation["factory"]["module"].replace(".", "/")
    return not {f"{path}.py", f"{path}/__init__.py"} & set(implementation["modules"])


def selection_refusals(revision: RevisionV2) -> tuple[Coded, ...]:
    """The refusals of the plugin units and methods (the default and the overrides') `revision`
    selects whose factory module is outside their `modules`. An id the registry does not hold is
    F2's to refuse."""
    from openflowsheet.revision_v2 import method_overrides

    document, registry = revision.document, default_registry()
    models = [instance["model"] for instance in document["instances"]]
    named = {(model["id"], model["version"]) for model in models}
    units = [e for e in registry.descriptors(["unit_model"]) if (e.id, e.version) in named]
    overrides, _ = method_overrides(document)
    default = document["property_methods"]["default"]
    selected = {m for m in (default, *overrides.values()) if isinstance(m, str)}
    # the highest version, as the run resolves it; `descriptors` is sorted by version
    methods = {e.id: e for e in registry.descriptors(["property_method"]) if e.id in selected}
    return tuple(_unavailable(entry) for entry in (*methods.values(), *units) if _unhashed(entry))


def misdeclared(entry: Registered, declaration: UnitDeclaration) -> tuple[Coded, ...]:
    """The refusal of a plugin's unit whose declared `model` is not `entry`'s; `()` otherwise."""
    registered = (entry.id, entry.version, entry.descriptor_sha256, entry.self_sha256)
    if entry.origin == "builtin" or tuple(declaration.model) == registered:
        return ()
    return (_unavailable(entry),)
