"""The R0 projection of a run's artifacts, and its digest. K05, S1(b) of the Fable review.

Blueprint §8.3 R0 promises "identical structural artifacts on supported platforms". This is
that projection: the plan's structure, the event sequence with its kinds and outcomes, the
certificate's check ids and results, the solver counters — and **no floats**, because §8.3
excludes adaptive floating-point decisions from any cross-platform bitwise promise and two
x86-64 runners were measured disagreeing on a converged state's last bits.

It lives in production rather than in a script because two things need it and they must not
drift: `RunManifest.structural_sha256`, so that a run's identity actually covers what the run
did rather than only what it was called, and the G05 comparison, which gets a one-hash check
with this document as its diagnosable preimage.

**A conditional promise, stated.** Per-check `result` words, `verification_status` and
`outcome` are R0 only under ADR 0007 D2.4: when a quantity they depend on sits within the
near-threshold margin of its threshold, two registered platforms may legitimately disagree.
The projection therefore carries each check's `near_threshold` flag — a boolean, no float — so
that a cross-platform difference is diagnosable as D2.4 rather than mistaken for a defect.
SYN-001 nominal has no flags at all (K04 A33), so this is invisible today and will matter the
day a registered case lands in the band.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from typing import Any, Final

from openflowsheet.canonical import canonical_json

#: ADR 0007 D5.3: the counters that are invariant under a one-ulp perturbation and across
#: architectures. The three property counters move 13% under the same perturbation and are
#: deliberately absent.
SOLVER_COUNTERS = ("residual_calls", "jacobian_calls", "factorizations")

#: ADR 0067 D6: a v2 bundle's documents outside every identity, dropped by name before the
#: projection reads anything: the evidence report, the registry snapshot, the records index and
#: the embedded records (`records/<sha>.json`, pinned by `data_lock_sha256` already). None of them
#: is a name the projection reads, so the list changes no projection; it makes the exclusion a
#: stated rule rather than an accident of the names read.
R0_EXCLUDED: Final[frozenset[str]] = frozenset(
    {"run-evidence.json", "registry-snapshot.json", "records-index.json"}
)
R0_EXCLUDED_PREFIX: Final = "records/"


def execution_plan_r0(document: Mapping[str, Any]) -> dict[str, Any]:
    """T02 A02: an `ExecutionPlan` document's R0 content, floats-free as K05's identity document
    must be. ADR 0009 D1 makes the plan R0 entire — ids, integers, orderings, *declared scales
    and bounds* (review S3) — and every float in it is such a declared constant, so each is kept
    and compared exactly as its shortest decimal string. The one computed float, a certificate's
    `constant_mismatch`, goes with the eliminated rows, which are compared by id.

    The walk is `_plan_value_r0`'s."""
    result: dict[str, Any] = _plan_value_r0(document)
    return result


def _plan_value_r0(value: Any, key: str = "") -> Any:
    """`execution_plan_r0` on one value of the plan, held under `key` ("" for the document and
    for list items): a float as its shortest decimal string, a mapping and a list item by item,
    the `eliminated_rows` list as row ids (an entry that is no mapping kept as it is), any other
    value unchanged."""
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, Mapping):
        return {name: _plan_value_r0(item, name) for name, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, str | bytes):
        if key == "eliminated_rows":
            return [row["row_id"] if isinstance(row, Mapping) else row for row in value]
        return [_plan_value_r0(item) for item in value]
    return value


def r0_projection(artifacts: Mapping[str, Any]) -> dict[str, Any]:
    """The R0 content of a run's artifacts, by artifact name. No floats, at any depth.

    Each artifact present contributes its part, in this order: the solve plan (`_plan_r0`), the
    events and their last solver counters (`_event_r0`, `_solver_counters`), the certificate
    (`_certificate_r0`), the structural report, the execution plan, the solve path with its
    warm start (`_add_warm_start_r0`) and revision continuation (`_revision_continuation_r0`), the
    solution state's ids (with, for `solution-state-v2` only, its layout and state points, ADR
    0062 D8), and the failure bundle (`_failure_r0`). The documents `R0_EXCLUDED` names, and
    the embedded records, are dropped first (ADR 0067 D6).
    """
    artifacts = _r0_inputs(artifacts)
    projection: dict[str, Any] = {}

    plan = artifacts.get("solve-plan.json")
    if isinstance(plan, dict):
        projection["plan"] = _plan_r0(plan)

    events = artifacts.get("solve-events.json")
    if isinstance(events, Sequence) and not isinstance(events, str | bytes):
        projection["events"] = [_event_r0(event) for event in events]
        if events:
            projection["solver_counters"] = _solver_counters(events[-1]["counters"])

    certificate = artifacts.get("solution-certificate.json")
    if isinstance(certificate, dict):
        projection["certificate"] = _certificate_r0(certificate)

    structural = artifacts.get("structural-report.json")
    if isinstance(structural, dict):
        # T01 A22. The whole report is structural by construction, so the projection is the
        # report's own (`graph.report.r0_of`) rather than a subset chosen here — a second,
        # hand-picked subset is exactly the drift M4 of the K05 review found between the
        # comparator and the policy, and S3 of the T01 review found it again.
        from openflowsheet.graph.report import r0_of

        projection["structural"] = r0_of(structural)

    # T07 §12.3 (ADR 0020): a revision bundle's execution plan, R0 entire (T02 A02), and its
    # recorded route (ruling round 1 R2.4; `route_reason` stays outside R0). No bundle written
    # before T07 has either file, so every earlier projection — and every K05 hash — is unchanged.
    execution_plan = artifacts.get("execution-plan.json")
    if isinstance(execution_plan, dict):
        projection["execution_plan"] = execution_plan_r0(execution_plan)
    solve_path = artifacts.get("solve-path.json")
    if isinstance(solve_path, dict):
        projection["solve_path"] = solve_path["solve_path"]
        warm_start = solve_path.get("warm_start")
        if isinstance(warm_start, dict):
            _add_warm_start_r0(projection, warm_start)
        continuation = solve_path.get("revision_continuation")
        if isinstance(continuation, dict):
            projection["revision_continuation"] = _revision_continuation_r0(continuation)
    # T07 ruling round 2 F1.3: the solution state's ids only. Its values and its digest are
    # float-derived and never R0 (ADR 0007; ADR 0008 D2.1). Inert for every earlier bundle.
    solution_state = artifacts.get("solution-state.json")
    if isinstance(solution_state, dict):
        projection["solution_state"] = {"variable_ids": list(solution_state["variable_ids"])}
        # ADR 0062 D8: a v2-compiled run's layout (definition SHAs included) and state-point
        # signatures, floats-free. `solution-state-v2` documents only; a v1 one is as above. A
        # member a malformed v2 document lacks projects as None (the cross-check reports it).
        if solution_state.get("schema_version") == "solution-state-v2":
            for member in ("material_layout", "state_points"):
                projection["solution_state"][member] = solution_state.get(member)

    bundle = artifacts.get("failure-bundle.json")
    if isinstance(bundle, dict):
        projection["failure"] = _failure_r0(bundle)
    return projection


def _r0_inputs(artifacts: Mapping[str, Any]) -> dict[str, Any]:
    """`artifacts` without the documents ADR 0067 D6 puts outside every identity."""
    return {
        name: document
        for name, document in artifacts.items()
        if name not in R0_EXCLUDED and not name.startswith(R0_EXCLUDED_PREFIX)
    }


def _plan_r0(plan: dict[str, Any]) -> dict[str, Any]:
    """A solve plan's R0: its tear and inner ids, the eliminated rows by id, the signature
    units, the initializer chain and the estimates."""
    return {
        "tear_variable_ids": plan["tear_variable_ids"],
        "tear_row_ids": plan["tear_row_ids"],
        "inner_variable_ids": plan["inner_variable_ids"],
        "inner_row_ids": plan["inner_row_ids"],
        "eliminated_rows": [row["row_id"] for row in plan["eliminated_rows"]],
        "signature_units": plan["signature_units"],
        "initializer_chain": plan["initializer_chain"],
        "estimates": plan["estimates"],
    }


def _event_r0(event: Any) -> dict[str, Any]:
    """A solve event's R0: its sequence, kind, attempt, iteration, signature and outcome (None
    when the event records none)."""
    return {
        "sequence": event["sequence"],
        "kind": event["kind"],
        "attempt": event["attempt"],
        "iteration": event["iteration"],
        "signature": event["signature"],
        "outcome": event.get("outcome"),
    }


def _certificate_r0(certificate: dict[str, Any]) -> dict[str, Any]:
    """A solution certificate's R0: its status words, its checks' ids, results and
    near-threshold flags in check order, its regularity, and its limitation kinds, sorted."""
    projection: dict[str, Any] = {
        "verification_status": certificate["verification_status"],
        "false_success_detected": certificate["false_success_detected"],
        "check_ids": [check["id"] for check in certificate["checks"]],
        "check_results": [check["result"] for check in certificate["checks"]],
        # D2.4's condition, carried so a difference is diagnosable rather than mysterious.
        "check_near_threshold": [bool(check["near_threshold"]) for check in certificate["checks"]],
        "regularity_status": certificate["regularity"]["status"],
        "regularity_dimension": certificate["regularity"]["dimension"],
        "limitation_kinds": sorted(
            {limitation["kind"] for limitation in certificate["limitations"]}
        ),
    }
    # ADR 0064 D7: present only when the certificate carries a phase report, so every earlier
    # projection, and every registered key, is unchanged.
    report = certificate.get("phase_report")
    if report is not None:
        projection["phase_report"] = _phase_report_r0(report)
    return projection


def _phase_report_r0(report: Mapping[str, Any]) -> list[dict[str, Any]]:
    """A `phase_report`'s R0 (`verify/phase_report.py`): per point its id, signature, labels and
    relabels, and its stability words and flag with the witness's trial phase; no float (tm_min,
    a witness's W and tm are adaptive values, blueprint §8.3)."""
    points = []
    for point in report["points"]:
        stability = point["phase_stability"]
        witness = stability["witness"]
        points.append(
            {
                "point_id": point["point_id"],
                "signature": point["signature"],
                "labels": list(point["labels"]),
                "relabels": list(point["relabels"]),
                "result": stability["result"],
                "claim_level": stability["claim_level"],
                "witness_trial": witness["trial"] if witness is not None else None,
                "trial_set": stability["trial_set"],
                "reason": stability["reason"],
                "near_threshold": bool(stability["near_threshold"]),
            }
        )
    return points


def _add_warm_start_r0(projection: dict[str, Any], warm_start: dict[str, Any]) -> None:
    """ADR 0024 D4 (T08 build-first spec §B2): writes a warm start's R0 into `projection`, what
    happened and on which ids, never a value, a digest or the provenance ids. No bundle before
    T08 W4 has the member, so every earlier projection, and every registered key, is unchanged.

    The candidate's ids are `_sorted_ids`'s (None unless a list of names). A declared outer
    start (`coupling`) and external starts (`external`) add their parts to the stored warm
    start when present.
    """
    candidate = warm_start.get("candidate")
    ids = candidate.get("variable_ids") if isinstance(candidate, dict) else None
    projection["warm_start"] = {
        "status": warm_start["status"],
        "reason": warm_start["reason"],
        "selection": warm_start["selection"],
        "candidate_variable_ids": _sorted_ids(ids),
        "projected_ids": [entry[0] for entry in warm_start["projections"]],
    }
    # ADR 0070 D9 (X02 design note §5.7): a declared outer start's R0 — statuses,
    # reasons, the source and the unit ids, never a value. Present only when declared.
    coupling = warm_start.get("coupling")
    if isinstance(coupling, dict):
        declared = coupling.get("declared")
        projection["warm_start"]["coupling"] = {
            "source": coupling["source"],
            "status": coupling["status"],
            "reason": coupling["reason"],
            "units": sorted(declared) if isinstance(declared, dict) else [],
            "projected": [[entry[0], entry[1]] for entry in coupling["projections"]],
        }
    external = warm_start.get("external")
    if isinstance(external, dict):
        projection["warm_start"]["external"] = {
            unit: {"status": item["status"], "reason": item["reason"]}
            for unit, item in sorted(external["units"].items())
        }


def _revision_continuation_r0(continuation: dict[str, Any]) -> dict[str, Any]:
    """ADR 0072 (RRC design note §5.8): a revision continuation's R0, the decision, the
    continued ids and their start values (canonical strings of document constants), the
    source's declaration identity, signature, document `content_hash` and pinned inputs; never
    the provenance ids, a float, or a float-derived digest (`full_state_sha256`, the
    candidate's `state_sha256`: shape only). No bundle before RRC has the member.

    The source identity is None unless a dict, the content hash None unless the source document
    is one, and the candidate's ids are `_sorted_ids`'s.
    """
    identity = continuation["source_identity"]
    source = continuation["source_document"]
    candidate = continuation["candidate"]
    ids = candidate.get("variable_ids") if isinstance(candidate, dict) else None
    return {
        "record": continuation["record"],
        "selection": continuation["selection"],
        "status": continuation["status"],
        "reason": continuation["reason"],
        "continued": continuation["continued"],
        "source_identity": (
            {
                "model_version": identity["model_version"],
                "constants_sha256": identity["constants_sha256"],
            }
            if isinstance(identity, dict)
            else None
        ),
        "source_signature": continuation["source_signature"],
        "source_content_hash": (source.get("content_hash") if isinstance(source, dict) else None),
        "source_parameters": continuation["source_parameters"],
        "candidate_variable_ids": _sorted_ids(ids),
    }


def _sorted_ids(ids: Any) -> list[str] | None:
    """A candidate's `variable_ids`, sorted, when they are a list of names; else None."""
    return (
        sorted(ids)
        if isinstance(ids, list) and all(isinstance(name, str) for name in ids)
        else None
    )


def _failure_r0(bundle: dict[str, Any]) -> dict[str, Any]:
    """A failure bundle's R0: its outcome, taxonomy, implicated sources, the suggested actions
    by name, and its observed solver counters (`_solver_counters`)."""
    return {
        "outcome": bundle["outcome"],
        "taxonomy": bundle["taxonomy"],
        "implicated_sources": bundle["implicated_sources"],
        "suggested_actions": [entry["action"] for entry in bundle["suggested_actions"]],
        "solver_counters": _solver_counters(bundle["observations"]["counters"]),
    }


def _solver_counters(counters: Mapping[str, Any]) -> dict[str, Any]:
    """`counters` restricted to `SOLVER_COUNTERS`, in that order (ADR 0007 D5.3)."""
    return {key: counters[key] for key in SOLVER_COUNTERS}


def r0_sha256(projection: Mapping[str, Any]) -> str:
    """ADR 0002's canonical JSON of the projection."""
    return hashlib.sha256(canonical_json(dict(projection))).hexdigest()


def floats_in(node: Any, path: str = "") -> list[str]:
    """Every float in a document, by path. The projection must contain none."""
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            found += floats_in(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            found += floats_in(value, f"{path}[{index}]")
    elif isinstance(node, float):
        found.append(path)
    return found
