"""VR-1: the run manifest's outcome reaches the replay comparison (V-2).

`docs/derivations/VR-verification-repairs.md` §2.2 (v2), §2.3 (v1, result words only) and the
assertions RP-1 to RP-14 of §2.4; ADR 0067 Amendment VR (D5 step 7) and ADR 0007 Amendment VR
(D4). Before VR-1 a rerun ending `EVALUATION_ERROR` against an archive `CONVERGED` replayed
`exact_replay MATCH ()` (the Codex review of 2026-12-12, V-2): no compared artifact of a v2 bundle
carries the outcome, and both replays dropped the rerun's manifest.

All v2 cases run FB-04 through `run_v2_compiled_session` under `F6-compiled-v1` inside
`gate.pinned_threads()`, rerun by `reproduce_bundle(..., rerun=True)` with
`v2_compiled_run.run_v2_compiled` patched where a case mutates the run. Verdicts, modes and
difference strings are R0 words: compared exactly, no tolerance.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

import pytest
from f8_bundle_v2_support import gate
from t07_corpus import CORPUS

from openflowsheet.application import revision_replay, revision_run
from openflowsheet.application import v2_compiled_run as vr
from openflowsheet.application.revision_replay import reproduce_bundle
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.policies import DEFAULT_POLICY_ID, resolve_policy
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.run import bundle_v2
from openflowsheet.run import replay as replay_module
from openflowsheet.run import replay_v2 as replay_v2_module
from openflowsheet.run.bundle import read_manifest
from openflowsheet.run.compare import CURRENT_POLICY_ID, KNOWN_POLICY_IDS
from openflowsheet.run.manifest import NON_STRUCTURAL, Environment, RunManifest
from openflowsheet.run.manifest_v2 import EnvironmentRegistry, RunManifestV2
from openflowsheet.run.replay_rules import (
    COMPARED,
    CONDITIONAL,
    EXCLUDED,
    REGISTERED_PLATFORMS,
    ReplayReport,
    Rerun,
)
from openflowsheet.run.replay_v2 import NO_MANIFEST, RerunV2, replay_v2
from openflowsheet.verify.verdict import CheckPolicy

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"
CERTIFICATE: Final = "solution-certificate.json"
OUTCOME_ENTRY: Final = "run-manifest.json<root>.outcome: 'EVALUATION_ERROR' against 'CONVERGED'"
REVERSE_ENTRY: Final = "run-manifest.json<root>.outcome: 'CONVERGED' against 'EVALUATION_ERROR'"
STATUS_ENTRY: Final = "run-manifest.json<root>.verification_status: 'FAILED' against 'VERIFIED'"
#: M7's v1 case (`revision_eo`, default policy).
V1_CASE: Final = "SYN-001-T06-REF01"
#: A registered K05 SYN-001 case (`_reproduce_registered`).
REGISTERED: Final = "SYN-001-high-recycle"

Solve = Callable[..., Any]
SOLVE: Final[Solve] = vr.run_v2_compiled


def _fb04() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "revision.json").read_text(encoding="utf-8"))
    return document


def _stack() -> StoreStack:
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records))


# -- mutations of the v2-compiled run -----------------------------------------------------------


def _outcome(outcome: str, solve: Solve = SOLVE) -> Solve:
    """`solve`, its result's outcome set to `outcome`; state and certificate unchanged."""

    def changed(*arguments: Any, **keywords: Any) -> Any:
        run = solve(*arguments, **keywords)
        return replace(run, result=replace(run.result, outcome=outcome))

    return changed


def _failed(*, flagged: bool, solve: Solve = SOLVE) -> Solve:
    """`solve`, its certificate's `verification_status` `FAILED` (artifact and the certificate
    the manifest copies) and, when `flagged`, its first check `near_threshold`."""

    def changed(*arguments: Any, **keywords: Any) -> Any:
        run = solve(*arguments, **keywords)
        document = dict(run.artifacts[CERTIFICATE])
        document["verification_status"] = "FAILED"
        if flagged:
            checks = [dict(check) for check in document["checks"]]
            checks[0]["near_threshold"] = True
            document["checks"] = checks
        certificate = replace(run.certificate, verification_status="FAILED")
        return replace(
            run,
            certified=replace(run.certified, certificate=certificate),
            artifacts={**run.artifacts, CERTIFICATE: document},
        )

    return changed


def _flagged(solve: Solve = SOLVE) -> Solve:
    """`solve`, its first check `near_threshold` and nothing else: an archive whose flag a
    flagged rerun shares, so that the verdict word is the certificate's one difference."""

    def changed(*arguments: Any, **keywords: Any) -> Any:
        run = solve(*arguments, **keywords)
        document = dict(run.artifacts[CERTIFICATE])
        checks = [dict(check) for check in document["checks"]]
        checks[0]["near_threshold"] = True
        return replace(
            run, artifacts={**run.artifacts, CERTIFICATE: {**document, "checks": checks}}
        )

    return changed


# -- writing and reproducing --------------------------------------------------------------------


def _record(directory: Path, solve: Solve = SOLVE) -> Path:
    """FB-04's v2 bundle written into `directory` by `solve`."""
    with gate.pinned_threads(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(vr, "run_v2_compiled", solve)
        revision_run.run_v2_compiled_session(
            _fb04(),
            directory,
            run_id="vr1-fb04",
            store=_stack(),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
    return directory


@dataclass(frozen=True)
class Reproduced:
    report: ReplayReport
    #: The `RerunV2` `_reproduce_v2` handed `replay_v2` (the production rerun, manifest included).
    rerun: RerunV2


def _reproduce(bundle: Path, directory: Path, solve: Solve = SOLVE) -> Reproduced:
    """`reproduce_bundle(bundle, rerun=True)` with the route's run replaced by `solve`."""
    handed: list[RerunV2] = []

    def spy(where: Path, rerun: Any = None, **keywords: Any) -> ReplayReport:
        if rerun is not None:
            handed.append(rerun)
        return replay_v2(where, rerun, **keywords)

    with gate.pinned_threads(), pytest.MonkeyPatch.context() as patch:
        patch.setattr(vr, "run_v2_compiled", solve)
        patch.setattr(replay_v2_module, "replay_v2", spy)
        report = reproduce_bundle(
            bundle, rerun=True, rerun_directory=directory, run_id=directory.name
        ).report
    (rerun,) = handed
    assert isinstance(rerun, RerunV2)
    return Reproduced(report, rerun)


def _replay(bundle: Path, rerun: Rerun | None, **keywords: Any) -> ReplayReport:
    with gate.pinned_threads():
        return replay_v2(bundle, rerun, **keywords)


@pytest.fixture(scope="module")
def archive(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """FB-04's bundle as the route writes it (`CONVERGED`, `VERIFIED`)."""
    return _record(tmp_path_factory.mktemp("vr1") / "archive")


@pytest.fixture(scope="module")
def control(archive: Path, tmp_path_factory: pytest.TempPathFactory) -> Reproduced:
    return _reproduce(archive, tmp_path_factory.mktemp("vr1") / "control")


@pytest.fixture(scope="module")
def mutant(archive: Path, tmp_path_factory: pytest.TempPathFactory) -> Reproduced:
    directory = tmp_path_factory.mktemp("vr1") / "mutant"
    return _reproduce(archive, directory, _outcome("EVALUATION_ERROR"))


# -- RP-1 to RP-3: the outcome, both directions ---------------------------------------------------


def test_rp1_the_control_matches(control: Reproduced) -> None:
    report = control.report
    assert (report.mode, report.verdict, report.differences) == ("exact_replay", "MATCH", ())
    assert control.rerun.manifest is not None
    assert control.rerun.manifest.outcome == "CONVERGED"


def test_rp2_a_rerun_outcome_alone_is_a_mismatch(archive: Path, mutant: Reproduced) -> None:
    assert bundle_v2.read_manifest(archive)[0].outcome == "CONVERGED"
    report = mutant.report
    assert (report.mode, report.verdict) == ("exact_replay", "MISMATCH")
    assert report.differences == (OUTCOME_ENTRY,)
    assert report.bitwise_floats is True, "state and certificate unchanged"


def test_rp3_the_reverse_direction(tmp_path: Path) -> None:
    bundle = _record(tmp_path / "archive", _outcome("EVALUATION_ERROR"))
    assert bundle_v2.read_manifest(bundle)[0].outcome == "EVALUATION_ERROR"
    report = _reproduce(bundle, tmp_path / "rerun").report
    assert (report.mode, report.verdict) == ("exact_replay", "MISMATCH")
    assert report.differences == (REVERSE_ENTRY,)


# -- RP-4: a compatible environment differs in `environment` only ------------------------------


def test_rp4_compatible_reproduction(
    archive: Path, control: Reproduced, mutant: Reproduced
) -> None:
    recorded = bundle_v2.read_manifest(archive)[0].environment
    platform = (recorded.architecture, recorded.os_name)
    if platform not in REGISTERED_PLATFORMS:
        # macOS and Windows legs: an archive recorded on an unregistered platform is inspected,
        # never reproduced (D4, both sides checked), when moved to a different platform identity.
        # The same verified, pinned identity can still replay exactly (ADR 0007 Amendment 3).
        moved = replace(recorded, architecture="x86_64", os_name="Linux")
        for rerun in (control.rerun, mutant.rerun):
            inspected = _replay(archive, rerun, current=moved)
            assert (inspected.mode, inspected.verdict) == (
                "inspected_archived_results",
                "NOT_RUN",
            )
            # The platform rung, or an earlier lock rung if this leg's lock did not verify.
            assert inspected.reasons
        return
    # The other registered platform: the move must change the platform identity on either
    # registered leg (CI 49140382892: a fixed aarch64 target was no move on ubuntu-24.04-arm).
    (other,) = REGISTERED_PLATFORMS - {platform}
    moved = replace(recorded, architecture=other[0], os_name=other[1])
    clean = _replay(archive, control.rerun, current=moved)
    assert (clean.mode, clean.verdict, clean.differences) == (
        "compatible_reproduction",
        "MATCH",
        (),
    )
    changed = _replay(archive, mutant.rerun, current=moved)
    assert (changed.mode, changed.verdict) == ("compatible_reproduction", "MISMATCH")
    assert changed.differences == (OUTCOME_ENTRY,)


# -- RP-5 to RP-7: D2.4's allowance, kept and bounded --------------------------------------------

CERTIFICATE_STATUS: Final = f"{CERTIFICATE}<root>.verification_status: 'FAILED' against 'VERIFIED'"
DRIFT: Final = (f"{CERTIFICATE}: VERIFIED -> FAILED",)


@pytest.fixture(scope="module")
def flagged_archive(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The archive of RP-5 and RP-7: FB-04 with its first check flagged `near_threshold`. The
    flag is itself R0 (`run.identity`'s `check_near_threshold`): a flag on the rerun's side
    alone is a real difference (measured: `checks[0].near_threshold: True against False`,
    `MISMATCH`), so the archive carries the flag the rerun carries and the verdict word is the
    one thing that moves (DECISION VR-1-2)."""
    return _record(tmp_path_factory.mktemp("vr1") / "flagged", _flagged())


def test_rp5_a_verdict_drift_near_a_threshold_matches(
    flagged_archive: Path, tmp_path: Path
) -> None:
    report = _reproduce(flagged_archive, tmp_path / "rerun", _failed(flagged=True)).report
    assert (report.mode, report.verdict) == ("exact_replay", "MATCH")
    assert report.verdict_changed_near_threshold == DRIFT
    assert report.differences == (CERTIFICATE_STATUS, STATUS_ENTRY)


def test_rp6_without_the_flag_it_is_a_mismatch(archive: Path, tmp_path: Path) -> None:
    report = _reproduce(archive, tmp_path / "rerun", _failed(flagged=False)).report
    assert (report.mode, report.verdict) == ("exact_replay", "MISMATCH")
    assert report.verdict_changed_near_threshold == ()
    assert report.differences == (CERTIFICATE_STATUS, STATUS_ENTRY)


def test_rp7_the_outcome_is_never_forgiven(flagged_archive: Path, tmp_path: Path) -> None:
    solve = _outcome("EVALUATION_ERROR", _failed(flagged=True))
    report = _reproduce(flagged_archive, tmp_path / "rerun", solve).report
    assert (report.mode, report.verdict) == ("exact_replay", "MISMATCH")
    assert report.verdict_changed_near_threshold == DRIFT
    assert report.differences == (CERTIFICATE_STATUS, OUTCOME_ENTRY, STATUS_ENTRY)


# -- RP-8 to RP-11: no silent path; the partition, member by member ------------------------------


def test_rp8_a_rerun_without_a_manifest_does_not_match(archive: Path, control: Reproduced) -> None:
    report = _replay(archive, replace(control.rerun, manifest=None))
    assert (report.mode, report.verdict) == ("exact_replay", "MISMATCH")
    assert report.differences == (NO_MANIFEST,)


def _other_policy_id() -> str:
    (other,) = sorted(KNOWN_POLICY_IDS - {CURRENT_POLICY_ID})
    return other


#: RP-9: one change per excluded or non-structural member (11 cases).
EXCLUDED_CHANGES: Final[dict[str, Callable[[RunManifestV2], dict[str, Any]]]] = {
    "run_id": lambda m: {"run_id": "another-run"},
    "parent_run_id": lambda m: {"parent_run_id": "a-parent"},
    "started_at": lambda m: {"started_at": "1999-01-01T00:00:00+00:00"},
    "elapsed_seconds": lambda m: {"elapsed_seconds": 1234.5},
    "hostname": lambda m: {"hostname": "elsewhere"},
    "environment": lambda m: {"environment": replace(m.environment, os_release="0.0.0")},
    "environment.registry": lambda m: {
        "environment_registry": EnvironmentRegistry("0" * 64, "1" * 64)
    },
    "artifacts": lambda m: {"artifacts": {"elsewhere.json": "2" * 64}},
    "artifact_r0_sha256": lambda m: {"artifact_r0_sha256": "3" * 64},
    "numerical_policy_id": lambda m: {"numerical_policy_id": _other_policy_id()},
    "extensions_used": lambda m: {"extensions_used": m.extensions_used[:-1]},
}


@pytest.mark.parametrize("member", sorted(EXCLUDED_CHANGES))
def test_rp9_an_excluded_member_is_not_compared(
    archive: Path, control: Reproduced, member: str
) -> None:
    fresh = control.rerun.manifest
    assert fresh is not None
    moved = replace(fresh, **EXCLUDED_CHANGES[member](fresh))
    assert moved.as_document() != fresh.as_document(), "the change is real"
    report = _replay(archive, replace(control.rerun, manifest=moved))
    assert (report.mode, report.verdict, report.differences) == ("exact_replay", "MATCH", ())


#: RP-10: one change per compared member (12 cases); `run_kind` and `documents` absent to present.
COMPARED_CHANGES: Final[dict[str, Callable[[RunManifestV2], Any]]] = {
    "model_version": lambda m: m.model_version + "-moved",
    "constants_sha256": lambda m: "4" * 64,
    "policy_id": lambda m: "another-policy",
    "plan_id": lambda m: "another-plan",
    "policy_sha256": lambda m: "5" * 64,
    "check_policy_sha256": lambda m: "6" * 64,
    "seeds": lambda m: {**m.seeds, "vr1": 7},
    "reproducibility_class": lambda m: "R3" if m.reproducibility_class != "R3" else "R1",
    "data_lock_sha256": lambda m: "8" * 64,
    "outcome": lambda m: "EVALUATION_ERROR",
    "run_kind": lambda m: ("simulation", "vr1"),
    "documents": lambda m: {"vr1": "9" * 64},
}


def test_rp10_the_cases_are_the_compared_class() -> None:
    assert set(COMPARED_CHANGES) == COMPARED and len(COMPARED_CHANGES) == 12
    assert len(EXCLUDED_CHANGES) == 11


@pytest.mark.parametrize("member", sorted(COMPARED_CHANGES))
def test_rp10_a_compared_member_is_compared(
    archive: Path, control: Reproduced, member: str
) -> None:
    fresh = control.rerun.manifest
    assert fresh is not None
    assert fresh.run_kind is None and fresh.documents is None, "absent to present"
    moved = replace(fresh, **{member: COMPARED_CHANGES[member](fresh)})
    report = _replay(archive, replace(control.rerun, manifest=moved))
    rerun = moved.as_document()[member]
    recorded = bundle_v2.read_manifest(archive)[0].as_document().get(member)
    entry = f"run-manifest.json<root>.{member}: {rerun!r} against {recorded!r}"
    assert (report.mode, report.verdict, report.differences) == (
        "exact_replay",
        "MISMATCH",
        (entry,),
    )


def _v1_manifest() -> RunManifest:
    return RunManifest(
        run_id="r",
        model_version="m",
        constants_sha256="c",
        policy_id="p",
        plan_id="",
        check_policy_sha256="k",
        policy_sha256="s",
        artifact_r0_sha256="a",
        numerical_policy_id=CURRENT_POLICY_ID,
        environment=Environment(
            architecture="x86_64",
            os_name="Linux",
            os_release="",
            python_version="",
            lock_sha256="",
            blas={},
            threads={},
        ),
        artifacts={},
        outcome="CONVERGED",
    )


def test_rp11_the_partition_classes_every_member_once() -> None:
    classes = (COMPARED, CONDITIONAL, EXCLUDED)
    v1 = _v1_manifest()
    v2 = RunManifestV2(
        **{name: getattr(v1, name) for name in v1.__dataclass_fields__},
        data_lock_sha256="d",
        extensions_used=(),
        environment_registry=EnvironmentRegistry("r", "s"),
        run_kind=("simulation", "x"),
        documents={"x": "y"},
    )
    for manifest in (v1, v2):
        for member in manifest.structural_document:
            assert sum(member in group for group in classes) == 1, member
    for member in NON_STRUCTURAL:
        assert not any(member in group for group in classes), member
    assert set(v2.structural_document) == COMPARED | CONDITIONAL | EXCLUDED


# -- RP-12, RP-13: the v1 path ------------------------------------------------------------------


def _record_v1(directory: Path) -> Path:
    document = CORPUS[V1_CASE]()
    route = revision_run.select_route(document)
    assert isinstance(route, revision_run.Route)
    policy = resolve_policy(DEFAULT_POLICY_ID, route.solve_path)
    assert policy is not None
    with gate.pinned_threads():
        revision_run.run_revision_session(
            route,
            document,
            directory,
            run_id="vr1-v1",
            policy=policy,
            check_policy=CheckPolicy(),
            policy_requested=DEFAULT_POLICY_ID,
        )
    return directory


@pytest.fixture(scope="module")
def v1_archive(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return _record_v1(tmp_path_factory.mktemp("vr1-v1") / "archive")


def _reproduce_v1(bundle: Path, directory: Path, mutate: bool) -> ReplayReport:
    solve = revision_run.solve_route

    def changed(*arguments: Any, **keywords: Any) -> Any:
        return replace(solve(*arguments, **keywords), coupled_outcome="EVALUATION_ERROR")

    with gate.pinned_threads(), pytest.MonkeyPatch.context() as patch:
        if mutate:
            patch.setattr(revision_run, "solve_route", changed)
        return reproduce_bundle(
            bundle, rerun=True, rerun_directory=directory, run_id=directory.name
        ).report


def test_rp12_v1_a_manifest_outcome_change_is_a_mismatch(v1_archive: Path, tmp_path: Path) -> None:
    assert read_manifest(v1_archive)[0].outcome == "CONVERGED"
    clean = _reproduce_v1(v1_archive, tmp_path / "control", mutate=False)
    assert (clean.verdict, clean.differences) == ("MATCH", ())
    changed = _reproduce_v1(v1_archive, tmp_path / "mutant", mutate=True)
    assert read_manifest(tmp_path / "mutant")[0].outcome == "EVALUATION_ERROR"
    assert (changed.verdict, changed.differences) == ("MISMATCH", (OUTCOME_ENTRY,))


@pytest.fixture
def replays(monkeypatch: pytest.MonkeyPatch) -> list[Rerun | None]:
    """Every rerun `revision_replay` hands `run.replay.replay`."""
    seen: list[Rerun | None] = []
    original = replay_module.replay

    def spy(directory: Path, rerun: Rerun | None = None, **keywords: Any) -> ReplayReport:
        seen.append(rerun)
        return original(directory, rerun, **keywords)

    monkeypatch.setattr(revision_replay, "replay", spy)
    return seen


def test_rp13_both_v1_production_callers_hand_the_manifest(
    v1_archive: Path, tmp_path: Path, replays: list[Rerun | None]
) -> None:
    case = revision_replay.registered_case(REGISTERED)
    assert case is not None
    registered = tmp_path / "registered"
    with gate.pinned_threads():
        revision_replay.rerun_registered(case, registered, run_id=REGISTERED)
    for bundle, name in ((registered, "registered-rerun"), (v1_archive, "revision-rerun")):
        with gate.pinned_threads():
            report = reproduce_bundle(
                bundle, rerun=True, rerun_directory=tmp_path / name, run_id=name
            ).report
        assert report.verdict == "MATCH", (name, report.differences)
    assert len(replays) == 2
    assert all(rerun is not None and rerun.manifest is not None for rerun in replays)


# -- RP-14: inspection ---------------------------------------------------------------------------


def test_rp14_inspection_compares_nothing(archive: Path, tmp_path: Path) -> None:
    inspected = reproduce_bundle(
        archive, rerun=False, rerun_directory=tmp_path / "unused", run_id="unused"
    ).report
    assert inspected.verdict == "NOT_RUN"
    assert not any(entry.startswith("run-manifest.json") for entry in inspected.differences)
    decided = _replay(archive, None)
    assert decided.verdict == "NOT_RUN"
    assert not any(entry.startswith("run-manifest.json") for entry in decided.differences)
