"""What a solver route is to the job that runs it (ADR 0066 D10 to D12).

A `run` job's kind names its routes, the default first; a route's code is the factory of its
descriptor, a callable `route(host) -> RunAnswer`. The host is the job's side: the request as
accepted, its documents, the interruption check, the progress in time and the output events. A
route raises `ApplicationError` for a typed refusal of its own; an interruption raised by the
host passes through it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, Protocol, cast

from openflowsheet.application.errors import api_error
from openflowsheet.registry import Registry, default_registry
from openflowsheet.registry.descriptor import Registered
from openflowsheet.runs.registry import run_kind, solver_route

if TYPE_CHECKING:
    from openflowsheet.records.stack import StoreStack

RunVerdict = Literal["VERIFIED", "RELAXED", "UNVERIFIED", "FAILED"]


class RunHost(Protocol):
    """The job a route runs in."""

    @property
    def job_id(self) -> str: ...

    @property
    def request(self) -> Mapping[str, Any]:
        """The job's `run_body` as accepted."""

    def document(self, role: str) -> dict[str, Any] | None:
        """The document given for `role`; `None` when the request has none."""

    @property
    def records(self) -> StoreStack:
        """The project's component records, templates and method data, read only."""

    def checkpoint(self) -> dict[str, Any] | None:
        """The checkpoint that `resume_from` names; `None` when the job starts at the beginning."""

    def earlier(self, name: str) -> bytes | None:
        """The output `name` of the job that wrote the checkpoint, or of one that it resumed; `None`
        when there is none, or its file is not the registered one."""

    def events(self) -> int:
        """How many events the job has (a checkpoint's `job_sequence`)."""

    def check(self) -> None:
        """Raise the job's interruption once it is cancelled or past its deadline (ADR 0008)."""

    def progress(
        self,
        *,
        time_s: float | None = None,
        time_end_s: float | None = None,
        segment: int | None = None,
    ) -> None:
        """`check`, then one progress event (D12)."""

    def output(self, kind: str, name: str, data: bytes) -> str:
        """Write `name` (a relative path) with `data`, once, and emit it as an output event of
        the artifact kind `kind` at once (ADR 0008 J2). Returns its artifact id."""


@dataclass(frozen=True)
class RunAnswer:
    """How a route ended: the artifact id of its result, one of its outputs, and its verdict."""

    result: str | None = None
    verification_status: RunVerdict | None = None


Route = Callable[[RunHost], RunAnswer]


def default_route(kind: Registered, *, registry: Registry | None = None) -> Registered:
    """The descriptor of `kind`'s default route. Raises `solver_route_unavailable`, or
    `run_kind_unavailable` for a kind that names no route."""
    routes = kind.payload["solver_routes"]
    if routes:
        return solver_route(routes[0], registry=registry)
    package = kind.payload["package"]
    raise api_error(
        "unsupported",
        f"run_kind_unavailable({kind.id}, {package})",
        code="run_kind_unavailable",
        kind=kind.id,
        package=package,
    )


def load_route(identifier: str, version: str, *, registry: Registry | None = None) -> Route:
    """The callable of the default route of the run kind (`identifier`, `version`), its use
    recorded. Raises as `run_kind` and `default_route`, or `FactoryRefusedError`."""
    found = registry if registry is not None else default_registry()
    route = default_route(run_kind(identifier, version, registry=found), registry=found)
    return cast(Route, found.factory("solver_route", route.id, route.version))
