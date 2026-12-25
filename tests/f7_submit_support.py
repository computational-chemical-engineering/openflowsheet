"""F7-WO7b (ADR 0066 D11, ADR 0019 Amendment 11): the `submit_run` request of a `solve` job request,
for the tests that call every operation. Not collected."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def as_run(request: Mapping[str, Any]) -> dict[str, Any]:
    """The `submit_run` request whose job is `submit_job(request)`'s, for a `solve` or `optimize`
    request without budgets: under the same key it returns the same job."""
    body = dict(request["body"])
    kind = {"solve": "simulation", "optimize": "optimization"}[request["operation"]]
    run: dict[str, Any] = {
        "run_kind": {"id": kind},
        "documents": {"revision": {"revision_id": body.pop("revision_id")}},
        "idempotency_key": request["idempotency_key"],
    }
    if "policy_id" in body:
        run["policy_id"] = body.pop("policy_id")
    if body:
        run["options"] = body
    return run
