"""A v2 bundle's run rebuilt from disk without a solve (ADR 0068, the amendment on v2 runs;
DECISIONs ST-V2-1, ST-V2-2).

`compiled_bundle` checks the bundle first (ADR 0067 D5 steps 1, 3, 5 and 6: its integrity, the
numerical policy, the used extensions, the locked records) and compiles its revision on its own
records under its own policies; a method, unit or record that is missing or is not the bundle's is
refused before any number. `reopened` then opens every point at the recorded state by its
unrestricted flash and runs the verifier (`verify.v2_certificate.certify`) on it, so the stream
states a reader gets are the certificate's. It re-judges nothing: the recorded certificate stands.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from openflowsheet.application.stream_table_records import StreamTableError
from openflowsheet.application.v2_compiled_run import (
    V2Compilation,
    V2RunRefusedError,
    compile_v2,
    evidence_at,
)
from openflowsheet.application.v2_external import opening_refusals
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import MaterialModel, StatePointRefusedError
from openflowsheet.material.phase_id import render_phase_set
from openflowsheet.phase.labels import label
from openflowsheet.run.bundle import BundleError, read_artifact
from openflowsheet.run.replay_v2 import (
    NO_RERUN,
    coded_reason,
    installation_stack,
    replay_v2,
    served_stack,
)
from openflowsheet.verify.phase_report import PhaseReport
from openflowsheet.verify.v2_certificate import Certified, V2Evidence, certify

if TYPE_CHECKING:
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.verify.verdict import CheckPolicy

__all__ = ["Reopened", "compiled_bundle", "reopened"]


@dataclass(frozen=True)
class Reopened:
    """The recorded state on a fresh compile: the verifier's evidence, what it found, and the
    points whose reopened phase set is not the recorded one."""

    evidence: V2Evidence
    certified: Certified
    changed: frozenset[str]


def _refuse(reasons: list[str], **detail: Any) -> StreamTableError:
    return StreamTableError("unsupported", reasons[0], reasons=reasons, **detail)


def _checked(root: Path, local: StoreStack) -> None:
    """D5's decision on the bundle in `root`, without a rerun: raises on every reason but the
    environment's (a table may be read on another platform)."""
    from openflowsheet.run.manifest import environment  # noqa: PLC0415
    from openflowsheet.run.replay_rules import decide_mode  # noqa: PLC0415

    here = environment()
    report = replay_v2(root, None, store=local, current=here)
    if not report.integrity.ok:
        raise _refuse(
            [report.reasons[0]],
            missing=list(report.integrity.missing),
            tampered=list(report.integrity.tampered),
            unexpected=list(report.integrity.unexpected),
        )
    from openflowsheet.run.bundle_v2 import read_manifest  # noqa: PLC0415

    _, elsewhere = decide_mode(read_manifest(root)[0].environment, here)
    reasons = [r for r in report.reasons if r != NO_RERUN and r not in elsewhere]
    if reasons:
        raise _refuse(reasons)


def compiled_bundle(
    root: Path, store: StoreStack | None
) -> tuple[V2Compilation, CheckPolicy, Mapping[str, Any]]:
    """The v2 bundle in `root` checked and compiled: its compilation, its check policy and its
    manifest document. Records come from the bundle, then from `store` (by default the records
    this installation provides); a template is `store`'s, since a bundle embeds none."""
    from openflowsheet.application.revision_replay import recorded_policies  # noqa: PLC0415
    from openflowsheet.run.bundle_v2 import read_manifest  # noqa: PLC0415

    local = store if store is not None else installation_stack()
    try:
        _checked(root, local)
        manifest, document = read_manifest(root)
        policies = recorded_policies(root, manifest)
        revision = read_artifact(root, "revision.json")
    except (BundleError, OSError, ValueError, KeyError) as error:
        raise StreamTableError("internal_error", f"the bundle does not read: {error}") from error
    if policies is None:
        raise _refuse(["policy_document_mismatch"])
    closed = opening_refusals(revision)
    if closed:
        raise _refuse([coded_reason(coded) for coded in closed])
    try:
        compilation = compile_v2(revision, served_stack(root, local), policies[0])
    except V2RunRefusedError as refused:
        raise _refuse([coded_reason(coded) for coded in refused.refusals]) from refused
    if compilation.data_lock_sha256 != manifest.data_lock_sha256:
        raise _refuse(["data_lock_mismatch"])
    return compilation, policies[1], document


def _opened(model: MaterialModel, point: str, inputs: tuple[float, ...]) -> str:
    """The rendered phase set of `point` opened at `inputs`; empty when it is refused there (a
    failed run's state) or dormant."""
    try:
        model.open(point, inputs)
    except (DomainError, StatePointRefusedError):
        return ""
    signature = tuple(label(name) for name in model.signature(point) or ())
    return render_phase_set(signature) if signature else ""


def reopened(
    compilation: V2Compilation,
    state: Mapping[str, Any],
    certificate: Mapping[str, Any],
    outcome: str,
    check_policy: CheckPolicy,
) -> Reopened:
    """`compilation` at the recorded `state`, judged by the verifier's own code. Raises
    `StreamTableError` (`internal_error`) when the state is not this compile's."""
    ids = compilation.problem.variable_ids
    if tuple(state["variable_ids"]) != ids:
        raise StreamTableError("internal_error", "the solution state is not this revision's")
    x = tuple(float(state["variables"][name]) for name in ids)
    document = certificate.get("phase_report")
    report = None if document is None else PhaseReport.from_document(document)
    evidence = evidence_at(compilation, x, report, outcome, ())
    recorded = {entry["point"]: entry["signature"] for entry in state["state_points"]}
    reported = {} if report is None else {p.point_id: p.signature for p in report.points}
    model, at = compilation.problem.model, dict(zip(ids, x, strict=True))
    changed = set()
    for point, (_, variables) in evidence.points.items():
        now = _opened(model, point, tuple(at[name] for name in variables))
        # a point of a failed run may have no recorded set: then there is nothing to compare
        expected = "" if outcome == "CONVERGED" else now
        if now != recorded.get(point, expected) or now != reported.get(point, now):
            changed.add(point)
    return Reopened(evidence, certify(evidence, check_policy), frozenset(changed))
