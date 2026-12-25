"""The run kinds and solver routes this build offers (ADR 0066 D10, D11).

Both are F1 descriptors in the registry's `runs` table. A descriptor whose status is `declared` is
listed and never run: asking for it is `unsupported` with `detail.code` `run_kind_unavailable` or
`solver_route_unavailable`. An id or version that is not listed is `not_found`, as for every other
registry kind. A lookup here records no use (`registry.usage`): `submit_run` records the kind it
runs.
"""

from __future__ import annotations

from typing import Final, get_args

from openflowsheet.application.capabilities import registered_descriptor
from openflowsheet.application.errors import api_error, task_unsupported
from openflowsheet.application.validation_report import Task
from openflowsheet.registry import Registry, default_registry
from openflowsheet.registry.descriptor import Registered

#: D11's tasks that no validator of this build checks, whatever kind declares them.
UNCHECKED_TASKS: Final[frozenset[str]] = frozenset(get_args(Task)) - {"simulation", "optimization"}


def run_kind(
    identifier: str, version: str | None = None, *, registry: Registry | None = None
) -> Registered:
    """The `run_kind` descriptor (`identifier`, `version`; the highest version when `None`).
    Raises `not_found`, or `unsupported` with `run_kind_unavailable`."""
    return _built("run_kind", identifier, version, registry, "run_kind_unavailable")


def solver_route(
    identifier: str, version: str | None = None, *, registry: Registry | None = None
) -> Registered:
    """The `solver_route` descriptor, as `run_kind` with `solver_route_unavailable`."""
    return _built("solver_route", identifier, version, registry, "solver_route_unavailable")


def check_task(task: str, *, registry: Registry | None = None) -> None:
    """Refuse a validation task that nothing can check: `run_kind_unavailable` when every run kind
    that declares it is `declared`; `task_unsupported` for a D11 task without a validator."""
    found = registry if registry is not None else default_registry()
    kinds = [
        entry
        for entry in found.descriptors(("run_kind",))
        if entry.payload["validation_task"] == task
    ]
    if kinds and all(entry.status == "declared" for entry in kinds):
        run_kind(kinds[0].id, registry=found)
    if task in UNCHECKED_TASKS:
        raise task_unsupported(task)


def _built(
    kind: str, identifier: str, version: str | None, registry: Registry | None, code: str
) -> Registered:
    found = registry if registry is not None else default_registry()
    entry = registered_descriptor(found, kind, identifier, version)
    if entry.status != "declared":
        return entry
    package = entry.payload["package"]
    raise api_error(
        "unsupported",
        f"{code}({identifier}, {package})",
        code=code,
        kind=identifier,
        package=package,
    )
