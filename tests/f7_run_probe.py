"""F7-WO7b (ADR 0066 D11, D12): a probe run kind and its route, for the `run` job operation, which
no kind of the shipped registry has yet. Not collected.

`probe_registry()` is the shipped registry with the kind `probe.run` and the route `probe.route`,
whose code is this module's `ROUTES["probe.route"]`. What the route does is the request's option
`plan`: a list of steps, run in order.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from openflowsheet.application.errors import api_error
from openflowsheet.registry import Registry, default_registry, discovery
from openflowsheet.runs.route import RunAnswer, RunHost

KIND = "probe.run"
#: Artifact kinds a build of today writes, with a file name each; the kinds of D12 are WO8's.
RESULT = ("model_evidence", "model-evidence.json")
SEEN: list[tuple[str, Any]] = []
#: What a `call` step runs, by name: a test's hook into the running job.
CALLS: dict[str, Callable[[RunHost], None]] = {}


def route(host: RunHost) -> RunAnswer:
    """Runs `options.plan`: `["progress", {...}]`, `["output", kind, name]`, `["call", name]`,
    `["refuse"]`, `["raise"]`, `["finish", verdict]`."""
    SEEN.append((host.job_id, host.document("revision")))
    result: str | None = None
    for step in host.request["options"]["plan"]:
        if step[0] == "progress":
            host.progress(**step[1])
        elif step[0] == "output":
            data = json.dumps({"name": step[2]}).encode()
            made = host.output(step[1], step[2], data)
            result = made if step[1] == RESULT[0] else result
        elif step[0] == "call":
            CALLS[step[1]](host)
            host.check()
        elif step[0] == "refuse":
            code = "solver_route_unavailable"
            raise api_error(
                "unsupported", f"{code}(probe, none)", code=code, kind="probe", package="none"
            )
        elif step[0] == "raise":
            raise RuntimeError("a defect of the probe")
        else:
            return RunAnswer(result, step[1])
    return RunAnswer(result, None)


ROUTES = {"probe.route": route}


def _descriptor(like: tuple[str, str], identifier: str, **changed: Any) -> dict[str, Any]:
    kind, name = like
    [entry] = [e for e in default_registry().descriptors((kind,)) if e.id == name]
    document: dict[str, Any] = json.loads(json.dumps(entry.document))
    payload = {**document["payload"], **changed.pop("payload")}
    return {**document, "id": identifier, "status": "implemented", "payload": payload, **changed}


def probe_registry(**payload: Any) -> Registry:
    """The shipped registry with the probe kind (its payload's members changed by `payload`)."""
    tables, _ = discovery.checked_builtin_tables()
    inputs = [
        {"document_kind": None, "required": True, "role": "revision"},
        {"document_kind": None, "required": False, "role": "scenario"},
    ]
    kind = _descriptor(
        ("run_kind", "transient"),
        KIND,
        payload={
            "solver_routes": ["probe.route"],
            "inputs": inputs,
            "checkpoint_schema": None,
            **payload,
        },
    )
    route_ = _descriptor(
        ("solver_route", "dae-bdf"),
        "probe.route",
        payload={},
        implementation={
            "factory": {"module": "f7_run_probe", "attribute": "ROUTES", "key": "probe.route"},
            "modules": [],
        },
    )
    return Registry.build(builtin_tables={**tables, "probe": [kind, route_]}, entry_points=())
