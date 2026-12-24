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
from openflowsheet.application.validation import (
    V2_COMPILED_COUNTS_ABSENT,
    V2_COMPILED_MESSAGE,
    v2_admission,
    validate,
)
from openflowsheet.canonical import file_sha256
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import usage
from openflowsheet.revision_v2 import parse
from openflowsheet.run import bundle_v2
from openflowsheet.run.bundle import MANIFEST_NAME
from openflowsheet.run.manifest import policy_sha256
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
    refuses it (`construct_unavailable(property_method:no-such-method, F4)`): `refused`, that one
    refusal (REL070N D11), unique and sorted."""
    document = _fb04()
    document["property_methods"] = {"default": "no-such-method", "overrides": []}
    admission = v2_admission(parse(document))
    assert admission.outcome == "refused"
    assert admission.lowered is None
    expected = {"construct": "property_method:no-such-method", "foundation": "F4"}
    assert [(c.code, c.params) for c in admission.refusals] == [("construct_unavailable", expected)]
    keys = [coded.sort_key() for coded in admission.refusals]
    assert keys == sorted(set(keys))


# -- items 2 and 3: one real run --------------------------------------------------------------


@dataclass(frozen=True)
class _Run:
    bundle: Path
    manifest: RunManifestV2
    #: The session's usage, handed over by `on_usage` (SL-18c).
    usage: tuple[tuple[str, str, str], ...]
    #: What a `usage()` block opened around the session recorded (SL-18c c1: nothing).
    outer: tuple[tuple[str, str, str], ...]
    run: Any


def _legacy_stack() -> StoreStack:
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records))


@pytest.fixture(scope="module")
def fb04_run(tmp_path_factory: pytest.TempPathFactory) -> Iterator[_Run]:
    bundle = tmp_path_factory.mktemp("sl18b") / "bundle"
    handed: list[tuple[tuple[str, str, str], ...]] = []
    runs: list[Any] = []
    with gate.pinned_threads(), usage() as outer:
        manifest = run_v2_compiled_session(
            _fb04(),
            bundle,
            run_id="sl18b-fb04",
            store=_legacy_stack(),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
            on_run=runs.append,
            on_usage=handed.append,
        )
    (used,) = handed
    yield _Run(bundle, manifest, used, outer.sorted(), runs[0])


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


# -- SL-18c: usage, extensions used, `std.*` factories (SL-18-R §5.1, §5.3; gates G3, G4, G5, G16)

#: c2/G4: FB-04's write usage, in full (`Usage.sorted()`).
FB04_USAGE: Final = (
    ("connection_definition", "mat-v1", "1.0.0"),
    ("property_method", "composed.iapws95-v1", "1.0.0"),
    ("unit_model", "std.feed", "1.0.0"),
    ("unit_model", "std.sink", "1.0.0"),
    ("unit_model", "std.turbine", "1.0.0"),
)
#: c4/G5: D8's rows derived from FB-04's documents (`revision_run._v2_references`).
FB04_EXTENSIONS: Final = (
    ("connection_definition", "mat-v1", "1.0.0"),
    ("property_method", "composed.iapws95-v1", "1.0.0"),
    ("record_type", "component", "1.0.0"),
    ("unit_model", "std.feed", "1.0.0"),
    ("unit_model", "std.sink", "1.0.0"),
    ("unit_model", "std.turbine", "1.0.0"),
)


def test_sl18c_c1_an_outer_usage_block_sees_none_of_the_session_resolves(fb04_run: _Run) -> None:
    """F-1 (SL-18-R §5.3): nested `usage()` blocks record into the innermost, so a block around
    the session records nothing the session resolves; the session hands its usage out instead.

    Measured at the base commit d995bc42 (before the fix): the rerun's usage (`_reproduce_v2`'s
    outer block) was `(property_method, composed.iapws95-v1, 1.0.0)` only, a resolve made by the
    evidence report outside the session's block; it lacked `connection_definition mat-v1`, which
    `admit` and `_topology` resolve inside it (DECISION F8-SL18c-c1)."""
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    with usage() as outer, usage() as inner:
        default_registry().resolve("connection_definition", "mat-v1")
    assert (outer.sorted(), inner.sorted()) == ((), (("connection_definition", "mat-v1", "1.0.0"),))
    assert fb04_run.outer == ()
    assert ("connection_definition", "mat-v1", "1.0.0") in fb04_run.usage


def test_sl18c_c2_the_write_usage_is_the_five_rows_within_extensions_used(fb04_run: _Run) -> None:
    assert fb04_run.usage == FB04_USAGE
    assert not [row for row in fb04_run.usage if row[0] == "discrete_coordinate"]
    assert set(fb04_run.usage) <= {row[:3] for row in fb04_run.manifest.extensions_used}


def test_sl18c_c3_the_rerun_usage_equals_the_write_usage(
    fb04_run: _Run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from openflowsheet.application import revision_run  # noqa: PLC0415

    session = revision_run.run_v2_compiled_session
    handed: list[tuple[tuple[str, str, str], ...]] = []

    def spying(*arguments: Any, on_usage: Any, **keywords: Any) -> Any:
        def both(used: tuple[tuple[str, str, str], ...]) -> None:
            handed.append(used)
            on_usage(used)

        return session(*arguments, on_usage=both, **keywords)

    monkeypatch.setattr(revision_run, "run_v2_compiled_session", spying)
    with gate.pinned_threads():
        result = _reproduce(fb04_run, tmp_path, _legacy_stack())
    assert (result.report.mode, result.report.verdict) == ("exact_replay", "MATCH")
    assert handed == [fb04_run.usage]


def test_sl18c_c4_extensions_used_is_the_derived_rows(fb04_run: _Run) -> None:
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    rows = fb04_run.manifest.extensions_used
    assert tuple(row[:3] for row in rows) == FB04_EXTENSIONS
    registry = default_registry()
    for kind, ident, version, descriptor_sha, self_sha in rows:
        entry = registry.resolve(kind, ident, version)
        assert (descriptor_sha, self_sha) == (entry.descriptor_sha256, entry.self_sha256)


def test_sl18c_c5_a_hidden_resolve_at_write_fails_the_assertion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A use the documents do not declare is a producer defect at write (DECISION F8-SL18c-4).
    On a rerun only, D5 step 7 reports it `extension_use_undeclared`
    (`tests/test_f8_replay_v2.py::test_e_f8_6_a_hidden_resolve_is_extension_use_undeclared`)."""
    from openflowsheet.application import v2_compiled_run  # noqa: PLC0415
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    run = v2_compiled_run.run_v2_compiled

    def resolving(*arguments: Any, **keywords: Any) -> Any:
        default_registry().resolve("property_method", "composed.pr-c1-v1")
        return run(*arguments, **keywords)

    monkeypatch.setattr(v2_compiled_run, "run_v2_compiled", resolving)
    with gate.pinned_threads(), pytest.raises(AssertionError, match=r"composed\.pr-c1-v1"):
        run_v2_compiled_session(
            _fb04(),
            tmp_path / "bundle",
            run_id="sl18c-hidden",
            store=_legacy_stack(),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
    assert not (tmp_path / "bundle").exists()


def test_sl18c_c6_a_std_unit_is_built_by_its_registered_factory() -> None:
    from openflowsheet.registry import default_registry  # noqa: PLC0415
    from openflowsheet.std import feed, machines, sink  # noqa: PLC0415

    registry = default_registry()
    assert (
        registry.factory("unit_model", "std.turbine", "1.0.0") is machines.BUILDERS["std.turbine"]
    )
    assert registry.factory("unit_model", "std.feed", "1.0.0") is feed.BUILDERS["std.feed"]
    assert registry.factory("unit_model", "std.sink", "1.0.0") is sink.BUILDERS["std.sink"]
    for module, attribute in (
        (feed, "DESCRIPTOR"),
        (sink, "DESCRIPTOR"),
        (machines, "TURBINE_DESCRIPTOR"),
    ):
        factory = getattr(module, attribute)["implementation"]["factory"]
        assert factory == {
            "module": module.__name__,
            "attribute": "BUILDERS",
            "key": getattr(module, attribute)["id"],
        }


#: G3: FB-04's unknowns at the base commit d995bc42 (`float.hex`), bitwise.
FB04_X_BASE: Final = {
    "S1@mixed~n[H2O]": "0x1.9000000000000p+6",
    "S1~P": "0x1.6e36000000000p+21",
    "S1~h": "0x1.15623ac60a43dp+19",
    "S2@mixed~n[H2O]": "0x1.9000000000000p+6",
    "S2~P": "0x1.24f8000000000p+16",
    "S2~h": "-0x1.28e8774e3e7b0p+15",
    "feed~x[feed_t]": "0x1.3793333333333p+9",
    "turbine~W[work]": "-0x1.0a9284c336e49p+20",
    "turbine~x[isen_s]": "-0x1.91c2ff41144a0p+8",
}
#: G3 at d995bc42: the manifest's `artifact_r0_sha256` (the R0 projection of the revision, the
#: policies, the certificate and the state), `solution-state.json`'s bytes, and the structure
#: document v2 without its `unit` sources (the declarations moved with the descriptors).
FB04_R0_BASE: Final = "35f4b790bf8f52dcf8773321c97e5af782286a9318d9087a21accac80fc52132"
FB04_STATE_BASE: Final = "93721a5db9c3eafab8fc7224d4630a05f6b8165b5ea6ffae3ff1ccf63f87d91d"
FB04_STRUCTURE_NO_UNIT_BASE: Final = (
    "064e7543d89c04b7cc692234582e806474d2a0634ac522875b54c093c009b181"
)
#: LINE07-SL-19b F-1 packaged the water record, which changed `resources.py`'s bytes: they are in
#: the compiler's module set and in the four composed methods' implementation sets, so the
#: `compiler` row and (through `composed.iapws95-v1`'s `implementation_sha256`) the `data_lock`
#: row moved, and with them the document. With those two rows at their values before it, the
#: document is `FB04_STRUCTURE_NO_UNIT_BASE` exactly: nothing else moved.
FB04_STRUCTURE_NO_UNIT_SL19B: Final = (
    "46111eace8ad5672bf75cce04e3b8339d94a7dff2c24393e0309a8797aa5f7be"
)
#: LINE07-F6F8-FR2 item 1 (review F6F8-slice F-3): the v2 certificate gained v1's
#: `bounds_and_domain.<unit>.efficiency` row, and the certificate is inside R0, so R0 moved. With
#: that one row removed from the written certificate, the projection is `FB04_R0_BASE` exactly.
FB04_R0_FR2: Final = "71b6cdde1c519bce4bdf70bf292496e4cb5dbe6565dd39a165aa4df8e4a7e7a7"
FB04_EFFICIENCY_ROW: Final = "bounds_and_domain.turbine.efficiency"
#: LINE07-F5-WO2a (F5-WO2b Q5 (a)): `std.turbine` names its mole row by the binding's carried
#: index, `mole` -> `mole[H2O]`; the certificate's row id and subject are inside R0, so R0 moved,
#: and the structure document's row list with it. With the old id restored (`_rows_before_f5wo2a`)
#: R0 is `FB04_R0_FR2` and the structure FR2's, exactly: no float moved.
FB04_R0_F5WO2A: Final = "91b5236f91e08545467232ab405fea3c7094fb1673ce79c962ee4501259cc961"
FB04_MOLE_ROW_F5WO2A: Final = ("mole[H2O]", "mole")
#: LINE07-VR-2 (V-3; ADR 0064 Amendment VR, D7): the v2 certificate gained the reconciliation row
#: `phase_admissibility.phase_report` (pass, value 0.0), and the certificate is inside R0, so R0
#: moved. With that one row removed from the written certificate, R0 is `FB04_R0_F5WO2A` exactly.
FB04_R0_VR2: Final = "2ba4f91f337b0ddcf36f38c5029673c05f23f9414691b2df3b6e770fb8393120"
FB04_RECONCILIATION_ROW: Final = "phase_admissibility.phase_report"
#: LINE07-VR-3 (V-1; ADR 0065 Amendment VR, D3 and D4): the v2 certificate gained the row
#: `specification.n_feed` (pass, value 0.0, the declared 1e-09), and the certificate is inside R0,
#: so R0 moved. With that row and VR-2's reconciliation row removed, R0 is `FB04_R0_F5WO2A`
#: exactly (`tests/f6/test_vr3_specification_check.py` SC-21).
FB04_R0_VR: Final = "ecc9890607722a18fa211da10510e441f1eff1c5bb029e40a516d29988ef1363"
FB04_SPECIFICATION_PREFIX: Final = "specification."
#: The manifest's `structural_sha256` holds `artifact_r0_sha256`, so it moved with R0: before
#: FR2 (the G17 string of SL-19b) and after item 1; with R0 at `FB04_R0_BASE` it is the former.
FB04_STRUCTURAL_SL19B: Final = "17496c93b92eda2ed30069d89cf72c9327c6cc00d99f4d547f7b7e01eea64a2d"
FB04_STRUCTURAL_FR2_F3: Final = "1fca5b220182735c0c9a2fa2df7b8832ccf26bebd1d277d2fdcb5f239f96d846"
#: LINE07-F6F8-FR2 item 2 (ADR 0065 D3, Amended SL-20 F-6): the `configuration` source drops each
#: instance's and connection's `semantic_role`, `notes` and `description` and each section's `body`.
#: FB-04 carries three roles (no notes, descriptions or sections), so its configuration source and
#: the label moved; `compile/structure_v2.py` is in `COMPILER_MODULES`, so its edit moved the
#: `compiler` row (the self-hash) too; `model_version` and (through it) `structural_sha256` moved
#: with both. With those members restored the configuration document hashes to the SL-19b value,
#: and with that source and the compiler row before FR2 the structure document gives SL-19b's
#: `model_version`; with that `model_version` the manifest's structural document hashes to
#: `FB04_STRUCTURAL_FR2_F3`.
FB04_CONFIGURATION_SL19B: Final = "31a6aa2ba65f2c697762b077ff9d15e2cfb3f5635919990b9a2eb1a11a6da3d3"
FB04_CONFIGURATION_FR2: Final = "4dc08514026c0dc62642bf590f63e4ddf32dc6b6e8fc33c3af1270dd600a5a32"
FB04_COMPILER_BEFORE_FR2: Final = "f55364df9230272022afd74d5d62f3545ac719e1f9432ccb8ad956ca108ae36e"
#: History: the compiler row at FR2. It moves with every `COMPILER_MODULES` edit; the live row is
#: `compiler_sha256()` and `test_fr2_f6_*` proves that only it moved since (F8-FR2-PIN).
FB04_COMPILER_FR2: Final = "1aab274f49c7e4e2f4123eea13e95cf98f4545d212b91d8ef167fdfb3bc5ba58"
#: The rows FR2 item 2 moved, at their values before it.
FB04_ROWS_BEFORE_FR2: Final = {
    "compiler": FB04_COMPILER_BEFORE_FR2,
    "configuration": FB04_CONFIGURATION_SL19B,
}
FB04_MODEL_VERSION_SL19B: Final = (
    "FSR2-31a6aa2ba65f@1704b7a86291666c03bfaf087fbde3b6ac53b7411ff921956e56788862f75cad"
)
FB04_MODEL_VERSION_FR2: Final = (
    "FSR2-4dc08514026c@af8e16b7b571be4342502779116eda41da2e9987d1fb7e6895333afb0f738390"
)
FB04_STRUCTURAL_FR2: Final = "44c3dc5fd1aacc43b4667ef09b10d750b154cf84bb66ed37362370dd422afb79"
#: LINE07-F6-W4b3b (ADR 0065 D8): `std/feed.py` and `std/machines.py` gained the manifest's
#: `reactivation`/`t_seed` members and the turbine's `reseed`, so the two modules' bytes moved:
#: each unit's `implementation_sha256` (the structural document's `extensions_used` entry) and its
#: `unit` source row in the structure document moved, and `model_version` with them. The values
#: before that move (orchestrator DECISION LINE07-W4b3c-repin); restored, FR2's strings hold.
FB04_UNIT_ROWS_BEFORE_W4B3B: Final = {
    "feed": "0ec5fb8b70c08a25906b6f7df7d65a5bfd6e2d9d48ef90a7a22f860fa34a7d3d",
    "turbine": "75433057768c0d6c1734a9804f749b88dbd8e30929e73d15ddeff99265588077",
}
FB04_IMPLEMENTATIONS_BEFORE_W4B3B: Final = {
    "std.feed": "3ce98a60fac2265b2534f1d65a5895d53a66de1f78e8f3e281610d7932a5ae44",
    "std.turbine": "0026c44eed9a016565e341c79a2106bce3f6415a315c67fc50d4d90d2ed57d31",
}
#: LINE07-F6-W5b6a (ADR 0065 D2, D16): the `std.*` manifests gained their `coverage` block, so
#: each descriptor's `descriptor_sha256`, `std/sink.py`'s bytes (its `implementation_sha256` and
#: `unit` row) and, through the others' modules, the feed's and turbine's moved again. The values
#: before that move (6dde4d56); restored with W4b3b's, FR2's strings hold (DECISION F6-W5b6a-2).
FB04_DESCRIPTORS_BEFORE_W5B6A: Final = {
    "std.feed": "f07e116cefeeb20ffc5dfbe14f8e1532b8c6d5f583c9a4d860bc9e4b91131754",
    "std.sink": "6b4a4425031439d839c680ca4987a113d86f459d10f60795070fb67a06313121",
    "std.turbine": "877f83c9c56c7171bee5e4fe5953336e389225d2e73c236ef9ef9acfd536d026",
}
FB04_SINK_IMPLEMENTATION_BEFORE_W5B6A: Final = (
    "cae803e629b4da99d07bf4e0caf215b5028f96b273b71101766ccdc2792817ad"
)
FB04_SINK_ROW_BEFORE_W5B6A: Final = (
    "ed0d9174e34ae801f9bfa578bef8177fcc14029ff5bdc20f609ea69fa0095667"
)


#: LINE07-X08-R3 (ruling 4): `F6-compiled-v1` gained its `specific_enthalpy` row tolerance, so
#: `policy_sha256(F6_COMPILED_V1)` moved, and the manifest's `policy_sha256` (and the check
#: policy's, which is the same document) with it. Their values before the move; restored, FR2's
#: strings hold.
F6_COMPILED_V1_SHA256_BEFORE_X08R3: Final = (
    "b65f43774381a4de66bf0db336158316051070573146e33fbcc8524199a87184"
)


def _rows_before_f5wo2a(document: Any) -> Any:
    """`document` with the turbine's mole row id before F5-WO2a (`FB04_MOLE_ROW_F5WO2A`): every
    string ending in `turbine.mole[H2O]` ends in `turbine.mole` again."""
    new, old = FB04_MOLE_ROW_F5WO2A
    return json.loads(json.dumps(document).replace(f'turbine.{new}"', f'turbine.{old}"'))


#: LINE07-X10G-WO3 (ruling S1-R2 (a)): `methods.json` gained `max_components`
#: (ADR 0065 Amendment 8),
#: so the run's `data_lock_sha256` (the structure's `data_lock` row) and the composed method's
#: `descriptor_sha256` (its `extensions_used` entry) moved. Their values before that move.
#: LINE07-X17-WO1 (ruling R3) moved the same two from the same values: `methods/vocabulary.py`'s
#: `VERSION` `vocab-v2` is written into the `methods.json` descriptors' `vocabulary.version`
#: (`docs/X17_DECISIONS.md` X17-WO1-6); restoring the values before X10G undoes both moves.
FB04_DATA_LOCK_BEFORE_X10G: Final = (
    "aececa47518cca67fd17cc771c9b0698d2e818de11e5156f3ca04c00d0c33f5a"
)
FB04_IAPWS_DESCRIPTOR_BEFORE_X10G: Final = (
    "f1b63c0577b4bebf0ade6d0be11166e21540502ef0fceb83e788e38e5170a0c6"
)
#: W3-S3-WO (a101e9fc, W3 rulings §21.3): `registry/tokens.py`'s `FLASHES` gained ADR 0062 D2's
#: six names. `tokens.py` is in `composed.iapws95-v1`'s implementation set, so its `self_sha256`
#: (the `extensions_used` entry's fifth member) moved 1b6c459e -> 0469a1d1; with only that file's
#: self-hash read at a4c82ef6's bytes the module passes (W3-CI1 C in docs/W3_DECISIONS.md). Its
#: value before that move. X17-WO1's `vocabulary.py` in that set moved it from the same value
#: (`docs/X17_DECISIONS.md` X17-WO1-6); restoring it undoes both moves (X17-MM).
FB04_IAPWS_SELF_BEFORE_W3S3: Final = (
    "1b6c459e9248b3353560a218a95fdc7308a55d52375641e193de4af8f1f83e69"
)


def _implementations_before_w4b3b(structural: dict[str, Any]) -> dict[str, Any]:
    """The structural document with `std.feed`'s and `std.turbine`'s `implementation_sha256` set
    back to their values before F6-W4b3b (`FB04_IMPLEMENTATIONS_BEFORE_W4B3B`), and the `std.*`
    descriptors' `descriptor_sha256` and `std.sink`'s `implementation_sha256` to theirs before
    F6-W5b6a, the policy shas to theirs before X08-R3, and `composed.iapws95-v1`'s `self_sha256`
    to its value before W3-S3-WO."""
    implementations = {
        **FB04_IMPLEMENTATIONS_BEFORE_W4B3B,
        "std.sink": FB04_SINK_IMPLEMENTATION_BEFORE_W5B6A,
        "composed.iapws95-v1": FB04_IAPWS_SELF_BEFORE_W3S3,
    }
    restored = dict(structural)
    restored["data_lock_sha256"] = FB04_DATA_LOCK_BEFORE_X10G
    for member in ("policy_sha256", "check_policy_sha256"):
        if restored.get(member) == policy_sha256(F6_COMPILED_V1):
            restored[member] = F6_COMPILED_V1_SHA256_BEFORE_X08R3
    restored["extensions_used"] = [
        [
            *entry[:3],
            FB04_IAPWS_DESCRIPTOR_BEFORE_X10G
            if entry[1] == "composed.iapws95-v1"
            else FB04_DESCRIPTORS_BEFORE_W5B6A.get(entry[1], entry[3]),
            implementations.get(entry[1], entry[4]),
            *entry[5:],
        ]
        for entry in structural["extensions_used"]
    ]
    return restored


FB04_ROWS_BEFORE_SL19B: Final = {
    "compiler": "73fa6630a4a0a63216514cb373e51f6a336edcdd9fc5c70963678dc7fdabc0a8",
    "data_lock": "93d71487d59c3395dd66d597012ac48e371d4878ddcb9f9be71847b41b5429e1",
}


def _data_lock_before_x10g(sources: list[Any]) -> list[Any]:
    """`sources` with the `data_lock` row at its value before X10G-WO3
    (`FB04_DATA_LOCK_BEFORE_X10G`)."""
    return [
        [role, ident, FB04_DATA_LOCK_BEFORE_X10G if role == "data_lock" else sha]
        for role, ident, sha in sources
    ]


def _plain(value: Any) -> Any:
    from collections.abc import Mapping  # noqa: PLC0415

    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    return value


def test_sl18c_c7_g3_no_float_moves_and_the_structure_moves_only_in_unit_sources(
    fb04_run: _Run,
) -> None:
    from openflowsheet.canonical import document_sha256  # noqa: PLC0415

    run = fb04_run.run
    assert {v: x.hex() for v, x in run.state().items()} == FB04_X_BASE
    assert fb04_run.manifest.artifact_r0_sha256 == FB04_R0_VR
    state = fb04_run.bundle / "artifacts" / "solution-state.json"
    assert file_sha256(state) == FB04_STATE_BASE
    structure = _rows_before_f5wo2a(_plain(run.problem.compiled.structure))
    units = [row for row in structure["sources"] if row[0] == "unit"]
    assert [row[1] for row in units] == ["feed", "sink", "turbine"]
    structure["sources"] = [row for row in structure["sources"] if row[0] != "unit"]
    # FR2 item 2 moved the `configuration` and `compiler` rows (`test_fr2_f6_*`): back to their
    # values before it.
    structure["sources"] = [
        [role, ident, FB04_ROWS_BEFORE_FR2.get(role, sha)]
        for role, ident, sha in _data_lock_before_x10g(structure["sources"])
    ]
    assert document_sha256(structure) == FB04_STRUCTURE_NO_UNIT_SL19B
    structure["sources"] = [
        [role, ident, FB04_ROWS_BEFORE_SL19B.get(role, sha)]
        for role, ident, sha in structure["sources"]
    ]
    assert document_sha256(structure) == FB04_STRUCTURE_NO_UNIT_BASE


def test_fr2_f3_r0_moves_only_by_the_efficiency_row(fb04_run: _Run) -> None:
    """R0 recomputed from the bundle's written artifacts is the manifest's; with VR-3's
    specification rows removed it is `FB04_R0_VR2`, with VR-2's reconciliation row removed too
    `FB04_R0_F5WO2A`; with the certificate's efficiency row
    removed too (and nothing else touched) it is `FB04_R0_BASE`, bitwise, and the manifest's
    structural document with that R0 hashes to SL-19b's G17 string."""
    import hashlib  # noqa: PLC0415

    from openflowsheet.canonical import canonical_json  # noqa: PLC0415
    from openflowsheet.run.bundle import read_artifact  # noqa: PLC0415
    from openflowsheet.run.identity import r0_projection, r0_sha256  # noqa: PLC0415

    written = {
        name: read_artifact(fb04_run.bundle, name)
        for name in fb04_run.manifest.artifacts
        if name.endswith(".json")
    }
    assert r0_sha256(r0_projection(written)) == FB04_R0_VR
    certificate = written["solution-certificate.json"]
    rows = [c for c in certificate["checks"] if c["id"].startswith(FB04_SPECIFICATION_PREFIX)]
    assert [(row["id"], row["result"], row["value"], row["tolerance"]) for row in rows] == [
        ("specification.n_feed", "pass", 0.0, 1e-09)
    ]
    certificate["checks"] = [c for c in certificate["checks"] if c not in rows]
    assert r0_sha256(r0_projection(written)) == FB04_R0_VR2
    rows = [check for check in certificate["checks"] if check["id"] == FB04_RECONCILIATION_ROW]
    assert [(row["result"], row["value"], row["tolerance"]) for row in rows] == [("pass", 0.0, 0.0)]
    certificate["checks"] = [c for c in certificate["checks"] if c["id"] != FB04_RECONCILIATION_ROW]
    assert r0_sha256(r0_projection(written)) == FB04_R0_F5WO2A
    written = _rows_before_f5wo2a(written)
    assert r0_sha256(r0_projection(written)) == FB04_R0_FR2
    certificate = written["solution-certificate.json"]
    rows = [check for check in certificate["checks"] if check["id"] == FB04_EFFICIENCY_ROW]
    assert [(row["result"], row["value"]) for row in rows] == [("pass", 0.0)]
    certificate["checks"] = [c for c in certificate["checks"] if c["id"] != FB04_EFFICIENCY_ROW]
    assert r0_sha256(r0_projection(written)) == FB04_R0_BASE
    structural = _implementations_before_w4b3b(dict(fb04_run.manifest.structural_document))
    structural["model_version"] = FB04_MODEL_VERSION_SL19B  # FR2 item 2's move, undone
    structural["artifact_r0_sha256"] = FB04_R0_FR2  # F5-WO2a's row id move, undone
    assert hashlib.sha256(canonical_json(structural)).hexdigest() == FB04_STRUCTURAL_FR2_F3
    structural["artifact_r0_sha256"] = FB04_R0_BASE
    assert hashlib.sha256(canonical_json(structural)).hexdigest() == FB04_STRUCTURAL_SL19B


def test_fr2_f6_model_version_moves_only_by_the_descriptive_members(fb04_run: _Run) -> None:
    """FB-04's configuration source with the dropped members restored is SL-19b's, bitwise; the
    structure document with that source and the compiler row before FR2 (the self-hash moved with
    `compile/structure_v2.py`'s bytes) gives SL-19b's `model_version`, and the manifest's
    structural document with that `model_version` hashes to `FB04_STRUCTURAL_FR2_F3`."""
    import hashlib  # noqa: PLC0415

    from openflowsheet.canonical import canonical_json, document_sha256  # noqa: PLC0415
    from openflowsheet.compile.structure_v2 import (  # noqa: PLC0415
        compiler_sha256,
        configuration_document,
        configuration_sha256,
        v2_model_version,
    )

    revision = _fb04()
    assert configuration_sha256(revision) == FB04_CONFIGURATION_FR2
    restored = configuration_document(revision)
    for key in ("instances", "connections"):
        for element, original in zip(restored[key], revision[key], strict=True):
            element.update(
                {m: original[m] for m in ("semantic_role", "notes", "description") if m in original}
            )
    for namespace, section in revision["sections"].items():
        restored["sections"][namespace]["body"] = section["body"]
    assert document_sha256(restored) == FB04_CONFIGURATION_SL19B

    structure = _plain(fb04_run.run.problem.compiled.structure)
    rows = {role: sha for role, _, sha in structure["sources"] if role in FB04_ROWS_BEFORE_FR2}
    # The compiler row is the live self-hash: every edit to a `COMPILER_MODULES` module moves it
    # (F5-W2a Task 0, `docs/F8_DECISIONS.md` DECISION F8-FR2-PIN). Since FR2 only that row moved:
    # with it set back to `FB04_COMPILER_FR2` the structure document gives FR2's `model_version`.
    assert rows == {"compiler": compiler_sha256(), "configuration": FB04_CONFIGURATION_FR2}
    assert v2_model_version(FB04_CONFIGURATION_FR2, structure) == fb04_run.manifest.model_version
    structure = _rows_before_f5wo2a(structure)  # F5-WO2a's row id move, undone
    structure["sources"] = _data_lock_before_x10g(structure["sources"])  # X10G-WO3's, undone
    structure["sources"] = [
        [
            role,
            ident,
            FB04_COMPILER_FR2
            if role == "compiler"
            else {**FB04_UNIT_ROWS_BEFORE_W4B3B, "sink": FB04_SINK_ROW_BEFORE_W5B6A}.get(ident, sha)
            if role == "unit"
            else sha,
        ]
        for role, ident, sha in structure["sources"]
    ]
    assert v2_model_version(FB04_CONFIGURATION_FR2, structure) == FB04_MODEL_VERSION_FR2
    structure["sources"] = [
        [role, ident, FB04_ROWS_BEFORE_FR2.get(role, sha)]
        for role, ident, sha in structure["sources"]
    ]
    assert v2_model_version(FB04_CONFIGURATION_SL19B, structure) == FB04_MODEL_VERSION_SL19B

    structural = dict(fb04_run.manifest.structural_document)
    assert hashlib.sha256(canonical_json(structural)).hexdigest() == (
        fb04_run.manifest.structural_sha256
    )
    structural = _implementations_before_w4b3b(structural)  # F6-W4b3b's move, undone
    structural["model_version"] = FB04_MODEL_VERSION_FR2  # the compiler row's move, undone
    structural["artifact_r0_sha256"] = FB04_R0_FR2  # F5-WO2a's row id move, undone
    assert hashlib.sha256(canonical_json(structural)).hexdigest() == FB04_STRUCTURAL_FR2
    structural["model_version"] = FB04_MODEL_VERSION_SL19B
    assert hashlib.sha256(canonical_json(structural)).hexdigest() == FB04_STRUCTURAL_FR2_F3


def test_sl18c_c8_g16_the_coordinates_are_registered_and_never_used(fb04_run: _Run) -> None:
    coordinates = {coordinate for coordinate, _ in fb04_run.run.problem.coordinates}
    assert coordinates == {"phase_set", "zero_flow_form"}
    snapshot = json.loads(
        (fb04_run.bundle / "artifacts" / bundle_v2.REGISTRY_SNAPSHOT_NAME).read_text("utf-8")
    )
    registered = {
        row["id"] for row in snapshot["extensions"] if row["kind"] == "discrete_coordinate"
    }
    assert coordinates <= registered
    assert not [row for row in fb04_run.usage if row[0] == "discrete_coordinate"]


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
