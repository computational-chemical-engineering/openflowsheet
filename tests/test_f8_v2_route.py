"""LINE07-slice SL-18b (F8-WO6 and the public v2-compiled route; D-S5).

Item 1, the dispatch (`application.validation.v2_admission`): a v2 revision that lowers runs the
v1 path; one that does not and the v2 compiler admits is `compiled` (FB-04); otherwise it is
refused with F2's errors and the compiler's (DECISION F8-SL18b-1; the changed expectations are in
`tests/test_f2_amendment9.py`).

Items 2 and 3 on one real run of FB-04 (`revision_run.run_v2_compiled_session`, the registered
policy `F6-compiled-v1`): its bundle is a bundle v2 (ADR 0067 E-F8-2: the manifest validates,
`data-lock.json` and `registry-snapshot.json` hash to its values, the integrity check covers
`records/`); its usage set is non-empty and lies in `extensions_used` (E-F8-6, first clause); and
`reproduce_bundle` reruns it through `served_stack` and reports `MATCH`, also in a project whose
store lacks the record, served from the bundle (E-F8-4's embedded clause).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import pytest
from f8_bundle_v2_support import gate, schema_errors

from openflowsheet.application.revision_replay import Reproduction, reproduce_bundle
from openflowsheet.application.revision_run import run_v2_compiled_session
from openflowsheet.application.v2_compiled_run import F6_COMPILED_V1
from openflowsheet.application.validation import (
    V2_COMPILED_COUNTS_ABSENT,
    V2_COMPILED_MESSAGE,
    v2_admission,
    validate,
)
from openflowsheet.canonical import file_sha256
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import usage
from openflowsheet.revision_v2 import parse
from openflowsheet.run import bundle_v2
from openflowsheet.run.bundle import MANIFEST_NAME
from openflowsheet.run.manifest_v2 import BUNDLE_FORMAT, RunManifestV2
from openflowsheet.verify.verdict import CheckPolicy

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"


def _fb04() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "revision.json").read_text(encoding="utf-8"))
    return document


def _now() -> str:
    return "2026-11-30T00:00:00Z"


def test_d_s5_fb04_is_compiled_with_no_refusal() -> None:
    admission = v2_admission(parse(_fb04()))
    assert admission.outcome == "compiled"
    assert admission.lowered is None
    assert admission.refusals == ()


def test_d_s5_validate_reports_a_compiled_revision_ready() -> None:
    report = validate(_fb04(), "simulation", now=_now)
    assert report.status == "READY_FOR_SIMULATION"
    (check,) = report.checks
    assert (check.id, check.result, check.message) == ("SCHEMA-01", "PASS", V2_COMPILED_MESSAGE)
    assert report.structural_counts is None
    assert report.structural_counts_absent_reason == V2_COMPILED_COUNTS_ABSENT


def test_d_s5_a_compiler_refusal_refuses_with_f2_and_the_compiler() -> None:
    """FB-04 under a default property method no registry holds does not lower and the compiler
    refuses it (`construct_unavailable(property_methods, F6-WO5)`): `refused`, the refusals
    F2's and the compiler's, unique and sorted."""
    document = _fb04()
    document["property_methods"] = {"default": "no-such-method", "overrides": []}
    admission = v2_admission(parse(document))
    assert admission.outcome == "refused"
    assert admission.lowered is None
    codes = {coded.code for coded in admission.refusals}
    assert "construct_unavailable" in codes
    keys = [coded.sort_key() for coded in admission.refusals]
    assert keys == sorted(set(keys))


# -- items 2 and 3: one real run --------------------------------------------------------------


@dataclass(frozen=True)
class _Run:
    bundle: Path
    manifest: RunManifestV2
    usage: tuple[tuple[str, str, str], ...]


def _legacy_stack() -> StoreStack:
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records))


@pytest.fixture(scope="module")
def fb04_run(tmp_path_factory: pytest.TempPathFactory) -> Iterator[_Run]:
    bundle = tmp_path_factory.mktemp("sl18b") / "bundle"
    with gate.pinned_threads(), usage() as used:
        manifest = run_v2_compiled_session(
            _fb04(),
            bundle,
            run_id="sl18b-fb04",
            store=_legacy_stack(),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
    yield _Run(bundle, manifest, used.sorted())


def test_e_f8_2_a_real_v2_run_writes_a_bundle_v2(fb04_run: _Run) -> None:
    manifest = fb04_run.manifest
    assert (manifest.outcome, manifest.verification_status) == ("CONVERGED", "VERIFIED")
    document = json.loads((fb04_run.bundle / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert document["bundle_format"] == BUNDLE_FORMAT
    assert schema_errors("run-manifest.schema.json", document) == []
    artifacts = fb04_run.bundle / "artifacts"
    assert file_sha256(artifacts / bundle_v2.DATA_LOCK_NAME) == manifest.data_lock_sha256
    snapshot = file_sha256(artifacts / bundle_v2.REGISTRY_SNAPSHOT_NAME)
    assert snapshot == manifest.environment_registry.snapshot_sha256
    records = [name for name in manifest.artifacts if name.startswith("records/")]
    assert records == [bundle_v2.record_name(_fb04()["component_set"]["components"][0]["record"])]
    assert bundle_v2.verify_bundle(fb04_run.bundle).ok
    for name in ("solution-state.json", "solution-certificate.json", "run-evidence.json"):
        assert name in manifest.artifacts
    assert "solve-path.json" not in manifest.artifacts  # DECISION F8-SL18b-5
    state = json.loads((artifacts / "solution-state.json").read_text(encoding="utf-8"))
    assert state["schema_version"] == "solution-state-v2"


def test_e_f8_2_tampering_a_record_fails_the_integrity_check(
    fb04_run: _Run, tmp_path: Path
) -> None:
    import shutil  # noqa: PLC0415

    copy = tmp_path / "copy"
    shutil.copytree(fb04_run.bundle, copy)
    (name,) = [name for name in fb04_run.manifest.artifacts if name.startswith("records/")]
    path = copy / "artifacts" / name
    path.write_bytes(path.read_bytes() + b" ")
    integrity = bundle_v2.verify_bundle(copy)
    assert not integrity.ok
    assert name in integrity.tampered


def test_e_f8_6_the_usage_set_is_non_empty_and_declared(fb04_run: _Run) -> None:
    assert fb04_run.usage
    declared = {
        (kind, ident, version) for kind, ident, version, _, _ in fb04_run.manifest.extensions_used
    }
    assert set(fb04_run.usage) <= declared
    assert ("property_method", "composed.iapws95-v1") in {
        (kind, ident) for kind, ident, _ in fb04_run.usage
    }


def _reproduce(run: _Run, tmp_path: Path, store: StoreStack, stage: Any = None) -> Reproduction:
    return reproduce_bundle(
        run.bundle,
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        run_id="sl18b-fb04",
        stage=stage,
        store=store,
    )


def test_reproduce_reruns_a_v2_bundle_through_served_stack_and_matches(
    fb04_run: _Run, tmp_path: Path
) -> None:
    stages: list[str] = []
    with gate.pinned_threads():
        result = _reproduce(fb04_run, tmp_path, _legacy_stack(), stages.append)
    report = result.report
    assert (report.mode, report.verdict) == ("exact_replay", "MATCH"), report
    assert report.differences == ()
    assert report.bitwise_floats
    assert stages == ["integrity", "rerun", "compare"]  # as a v1 bundle's reproduce stages
    assert result.rerun_manifest is not None
    assert result.rerun_manifest.structural_sha256 == fb04_run.manifest.structural_sha256
    assert result.rerun_manifest.artifact_r0_sha256 == fb04_run.manifest.artifact_r0_sha256
    assert report.data_availability == {"embedded": 1, "from_store": 0, "missing": []}


def test_e_f8_4_embedded_the_rerun_reads_served_stack_without_the_local_record(
    fb04_run: _Run, tmp_path: Path
) -> None:
    """The local store holds no record at all (no legacy layer): the rerun reads the water record
    from the bundle (`served_stack`) and matches."""
    empty = StoreStack(RecordStore.in_memory(), LegacyStore(list))
    sha = _fb04()["component_set"]["components"][0]["record"]
    with pytest.raises(Exception):  # noqa: B017, PT011 - the local store lacks the record
        empty.record(sha)
    with gate.pinned_threads():
        result = _reproduce(fb04_run, tmp_path, empty)
    assert (result.report.mode, result.report.verdict) == ("exact_replay", "MATCH")
    assert result.report.data_availability == {"embedded": 1, "from_store": 0, "missing": []}


# -- item 5: the change set ---------------------------------------------------------------------


def test_the_fb04_change_set_gives_revision_json_from_an_empty_project() -> None:
    """`benchmarks/f5/fb04/changeset.json` committed to an empty project gives the revision whose
    `content_hash` is `revision.json`'s, and it validates `READY_FOR_SIMULATION` (D-S5)."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415
    from openflowsheet.revision_v2 import content_hash  # noqa: PLC0415

    change_set = json.loads((FB04 / "changeset.json").read_text(encoding="utf-8"))
    change, expected, key = Change.from_change_set(change_set)
    with LocalApplication.in_memory() as app:
        committed = app.commit_change(change, expected, key)
        assert committed.status == "committed", committed
        assert committed.revision_id == _fb04()["revision_id"]
        assert committed.validation is not None
        assert committed.validation.status == "READY_FOR_SIMULATION"
        stored = app.get_revision(committed.revision_id).as_document()["value"]
    assert stored["content_hash"] == content_hash(_fb04())
