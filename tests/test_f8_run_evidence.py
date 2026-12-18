"""F8-WO4 (ADR 0067 D6, exit E-F8-7): the evidence report `run-evidence.json` (`run.evidence`).

Until SL-17/18 no run is v2-compiled, so the writer is exercised as the brief sets out: on F8-WO2's
test-only bundle factory (`GP-C1` recorded as v2) and on material models built as
`tests/f4/test_entries_read.py` builds them. The validation class reads ADR 0063 D7's hook,
`MaterialModel.entries_read`, at converged states the test states explicitly; extrapolated and
near-threshold cases are made by placing the converged state against PR-C1's `ideal_gas_cp`
validity box, T in [200, 1000] K.

Q9.A4 to A7 are named tests. E-F8-7: toggling an extension's review status or attestation moves no
`structural_sha256` or R0 hash; a mutated `run-evidence.json` moves no `r0_sha256`, and a bundle
written with a different report replays with the same verdict (DECISION F8-WO4-4).
"""

from __future__ import annotations

import copy
import dataclasses
import json
import shutil
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from f8_bundle_v2_support import (
    Recorded,
    edited_registry,
    gate,
    legacy_stack,
    record_v2,
    references,
    rerun_v2,
    schema_errors,
)

from openflowsheet.canonical import canonical_json
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import EntryRead, MaterialModel, OutputRequest
from openflowsheet.records import identify
from openflowsheet.records.stack import StoreStack
from openflowsheet.registry import default_registry
from openflowsheet.run import bundle_v2
from openflowsheet.run.bundle import ARTIFACT_DIR, BundleError, read_artifact
from openflowsheet.run.evidence import (
    EVIDENCE_FORMAT,
    NEAR_THRESHOLD_RELATIVE,
    RUN_EVIDENCE_NAME,
    evidence_notices,
    extension_rows,
    run_evidence,
    validation_entries,
)
from openflowsheet.run.identity import (
    R0_EXCLUDED,
    R0_EXCLUDED_PREFIX,
    _certificate_r0,
    r0_projection,
    r0_sha256,
)
from openflowsheet.run.replay_v2 import replay_v2

sys.path.insert(0, str(REPO_ROOT / "tests" / "f4"))

from compose_support import SUBSTREAM, legacy_lock, stack  # noqa: E402
from material_support import PH, TP, model_of, point  # noqa: E402

PR = "composed.pr-c1-v1"
WILSON = "composed.wilson-ig-v2"
P = 1.0e5
#: PR-C1's five components, one mole each.
N5 = (1.0, 1.0, 1.0, 1.0, 1.0)
N3 = (1.0, 1.0, 1.0)
#: Every PR-C1 component's `ideal_gas_cp:ig` validity box (m01).
T_LOW, T_HIGH = 200.0, 1000.0
CP = "ideal_gas_cp:ig"
#: Q9.R6's margin, stated here rather than read from the module under test.
Q9_R6 = 1e-9
OUT = OutputRequest(per_phase=("h",), mixture=("T", "enthalpy_flow"))

type Converged = dict[str, dict[str, float]]


# ------------------------------------------------------------------------------------- helpers


def _pr() -> MaterialModel:
    """PR-C1 on m01 (ELEMENTAL-ref-v1), one VAPOR TP point `tp` and one VAPOR PH point `ph`."""
    model: MaterialModel = model_of(PR, "ELEMENTAL-ref-v1")
    point(model, "tp", TP, "VAPOR", 5)
    point(model, "ph", PH, "VAPOR", 5)
    return model


def _tp(model: MaterialModel, temperature: float, point_id: str = "tp") -> dict[str, float]:
    """The converged state of a TP point evaluated at `temperature`: its solved T and its P."""
    amounts = N5 if point_id in {"tp", "ph"} else N3
    evaluation = model.evaluate(point_id, (*amounts, temperature, P))
    return {"T": evaluation.temperature, "P": P}


def _judged(rows: list[dict[str, Any]], member: str) -> dict[tuple[str, str], list[Any]]:
    """`member` (`extrapolated` or `near_threshold`) of each row that lists something."""
    return {(r["component"], r["entry"]): r[member] for r in rows if r[member]}


def _edited(store: StoreStack, sha: str, edit: Callable[[dict[str, Any]], None]) -> str:
    """An edited copy of record `sha`, registered in `store`'s project store; its SHA."""
    record = copy.deepcopy(dict(store.record(sha)))
    edit(record)
    outcome = identify(record)
    assert outcome.errors == (), outcome.errors
    return str(store.register(outcome, principal="tester").record_sha256)


@dataclasses.dataclass(frozen=True)
class _Substituted:
    """A test double of ADR 0063 D7's hook: `model`'s reads with record SHAs substituted.

    A composed delegate admits only the committed legacy records (D2: `records_not_delegable`
    otherwise), so no material model can be built on an edited record; this one reads what
    `model` reads, from the edited records (DECISION F8-WO4-5). The full-run form of Q9.A4 and
    A7 waits for a v2-compiled run (SL-18)."""

    model: MaterialModel
    shas: Mapping[str, str]

    def entries_read(self, point_id: str) -> tuple[EntryRead, ...]:
        return tuple(
            dataclasses.replace(
                read, record_sha256=self.shas.get(read.record_sha256, read.record_sha256)
            )
            for read in self.model.entries_read(point_id)
        )


def _mass() -> float:
    """PR-C1's mixture mass of `N5`, kg (each record's `molar_mass`, DECISION F4-WO4a-6)."""
    lock = legacy_lock(PR)
    return sum(
        float(lock.record(sha)["molar_mass"]["value"]) for _, sha in lock.components(SUBSTREAM)
    )


def _entry(record: dict[str, Any], prop: str) -> dict[str, Any]:
    found: list[dict[str, Any]] = [e for e in record["entries"] if e["property"] == prop]
    (entry,) = found
    return entry


def _wilson() -> tuple[MaterialModel, Converged]:
    """Wilson-ig on s10's records (`GP-C1`'s), one LIQUID TP point, converged at 330 K."""
    model = model_of(WILSON, None)
    point(model, "liquid", TP, "LIQUID", 3, OUT)
    return model, {"liquid": _tp(model, 330.0, "liquid")}


def _r0(directory: Path) -> str:
    """The R0 hash recomputed from every document under `artifacts/` but the embedded records."""
    manifest, _ = bundle_v2.read_manifest(directory)
    artifacts = {
        name: read_artifact(directory, name)
        for name in manifest.artifacts
        if not name.startswith(f"{bundle_v2.RECORDS_DIR}/")
    }
    assert RUN_EVIDENCE_NAME in artifacts
    return r0_sha256(r0_projection(artifacts))


def _identity(directory: Path) -> tuple[str, str, str, str]:
    manifest, _ = bundle_v2.read_manifest(directory)
    return (
        manifest.data_lock_sha256,
        manifest.structural_sha256,
        manifest.artifact_r0_sha256,
        _r0(directory),
    )


def _evidence(directory: Path) -> dict[str, Any]:
    document: dict[str, Any] = read_artifact(directory, RUN_EVIDENCE_NAME)
    return document


# ------------------------------------------------------------------------------------ fixtures


@pytest.fixture(scope="module")
def gp(tmp_path_factory: pytest.TempPathFactory) -> Recorded:
    """`GP-C1` recorded as v2 under the registers as they ship, with the Wilson model on its own
    s10 records feeding the validation class."""
    model, converged = _wilson()
    with gate.pinned_threads():  # as F0 runs it, so that the replay below is exact
        return record_v2(
            "s11-gp",
            "GP-C1",
            tmp_path_factory.mktemp("gp"),
            legacy_stack(),
            model=model,
            converged=converged,
        )


# ------------------------------------------------------------------------- the document (D6)


def test_every_v2_bundle_carries_a_schema_valid_report(gp: Recorded) -> None:
    document = _evidence(gp.v2)
    assert document == json.loads(canonical_json(gp.evidence))
    assert schema_errors("run-evidence.schema.json", document) == []
    assert bundle_v2.verify_bundle(gp.v2).ok
    assert document["evidence_format"] == EVIDENCE_FORMAT
    assert document["verification"] == {
        "certificate": "solution-certificate.json",
        "verification_status": gp.artifacts["solution-certificate.json"]["verification_status"],
    }
    assert document["optimality"] == {"claim": "none", "basis": "simulation"}
    # The validation class reads the records the bundle's lock names (the model is on s10's).
    locked = {item["record"] for item in gp.lock["components"]}
    entries = document["validation"]["entries"]
    assert len(entries) == 6 and {e["record_sha256"] for e in entries} == locked
    # One extension row per `extensions_used` entry, in its order; every built-in is `core`.
    assert [(r["kind"], r["id"], r["version"]) for r in document["extensions"]] == [
        tuple(row[:3]) for row in gp.manifest.extensions_used
    ]
    # D9's flag, as the registry itself derives it for the run's references.
    used = default_registry().extensions_used(references(gp.artifacts["revision.json"], gp.lock))
    assert document["notices"] == [notice.as_document() for notice in used.notices()]
    assert [r["evidence_class"] for r in document["extensions"]] == [
        row["evidence_class"] for row in used.rows()
    ]


def test_the_schema_closes_an_entry_and_an_extension_row(gp: Recorded) -> None:
    for member in ("entries", "extensions"):
        document = copy.deepcopy(_evidence(gp.v2))
        rows = document["validation"]["entries"] if member == "entries" else document[member]
        rows[0]["an_unknown_member"] = 1
        assert schema_errors("run-evidence.schema.json", document) != [], member
    document = copy.deepcopy(_evidence(gp.v2))
    document["validation"]["entries"][0]["extrapolated"] = [{"variable": "T", "bound": "high"}]
    assert schema_errors("run-evidence.schema.json", document) != []


def test_a_bundle_without_its_report_fails_integrity_and_the_writer_refuses_a_foreign_one(
    gp: Recorded, tmp_path: Path
) -> None:
    directory = tmp_path / "bundle"
    shutil.copytree(gp.v2, directory)
    (directory / ARTIFACT_DIR / RUN_EVIDENCE_NAME).unlink()
    assert RUN_EVIDENCE_NAME in bundle_v2.verify_bundle(directory).missing
    with pytest.raises(BundleError, match="evidence"):
        gp.rewrite(tmp_path / "foreign", evidence={**gp.evidence, "evidence_format": "x"})
    clash = {**gp.artifacts, RUN_EVIDENCE_NAME: {}}
    with pytest.raises(BundleError, match="reserves"):
        bundle_v2.write_bundle(
            tmp_path / "clash",
            gp.manifest,
            clash,
            lock=gp.lock,
            snapshot=gp.snapshot,
            stack=gp.stack,
            evidence=gp.evidence,
        )


def test_the_snapshot_must_be_the_runs(gp: Recorded) -> None:
    snapshot = copy.deepcopy(dict(gp.snapshot))
    used = gp.manifest.extensions_used[0]
    for row in snapshot["extensions"]:
        if (row["kind"], row["id"], row["version"]) == tuple(used[:3]):
            row["self_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="does not hold"):
        extension_rows(gp.manifest.extensions_used, snapshot)


# ------------------------------------------------------------------- Q9.A5, the validation class


def test_q9_a5_coverage_each_component_entry_once_and_never_in_verification(
    gp: Recorded,
) -> None:
    """Two points read the same entries; each (component, entry) appears once, exactly the
    entries of each component's record (independently of the model), and none of the validation
    class reaches the verification class."""
    store = stack()
    model = _pr()
    converged = {"tp": _tp(model, 500.0), "ph": {"T": 600.0, "P": P}}
    expected = set()
    for component, sha in legacy_lock(PR).components(SUBSTREAM):
        for entry in store.record(sha)["entries"]:
            name = entry["property"] + (f":{entry['phase']}" if "phase" in entry else "")
            expected.add((component, name))
    document = run_evidence(
        gp.manifest,
        gp.artifacts,
        gp.snapshot,
        model=model,
        converged=converged,
        records=store.record,
    )
    rows = document["validation"]["entries"]
    keys = [(row["component"], row["entry"]) for row in rows]
    assert len(keys) == len(set(keys)) == 20
    assert set(keys) == expected
    assert keys == sorted(keys)
    assert schema_errors("run-evidence.schema.json", document) == []
    verification = canonical_json(document["verification"]).decode()
    assert set(document["verification"]) == {"certificate", "verification_status"}
    for component, entry in keys:
        assert component not in verification and entry not in verification
    for row in rows:
        assert row["origin"] and row["source_id"] == "legacy.m01"
        assert row["source_version"] and row["uncertainty"] is None


# -------------------------------------------------------------- Q9.A6, extrapolation, trial states


def test_q9_a6_extrapolation_is_judged_at_the_converged_state() -> None:
    """PR-C1 refuses to evaluate outside its `ideal_gas_cp` box (`out_of_domain`), so a
    converged state 10 K outside it is constructed here, not solved: the writer judges the
    converged state it is given."""
    store = stack()
    cp = {(c, CP) for c, _ in legacy_lock(PR).components(SUBSTREAM)}
    model = _pr()
    with pytest.raises(DomainError, match="out_of_domain"):
        model.evaluate("tp", (*N5, T_HIGH + 10.0, P))
    above = validation_entries(model, {"tp": {"T": T_HIGH + 10.0, "P": P}}, store.record)
    assert _judged(above, "extrapolated") == {
        key: [{"variable": "T", "bound": T_HIGH}] for key in cp
    }
    assert _judged(above, "near_threshold") == {}
    below = validation_entries(model, {"tp": {"T": T_LOW - 10.0, "P": P}}, store.record)
    assert _judged(below, "extrapolated") == {
        key: [{"variable": "T", "bound": T_LOW}] for key in cp
    }
    inside = validation_entries(model, {"tp": _tp(model, 500.0)}, store.record)
    assert _judged(inside, "extrapolated") == {} and _judged(inside, "near_threshold") == {}
    # Two converged points, one on each side: both bounds, each once per entry.
    both = validation_entries(
        model, {"tp": {"T": T_LOW - 10.0, "P": P}, "ph": {"T": T_HIGH + 10.0, "P": P}}, store.record
    )
    assert _judged(both, "extrapolated") == {
        key: [{"variable": "T", "bound": T_LOW}, {"variable": "T", "bound": T_HIGH}] for key in cp
    }


def test_q9_a6_an_iterate_outside_with_a_final_state_inside_lists_nothing() -> None:
    """Trial states never count: a model evaluated on the way at states outside the box (each
    refused `out_of_domain`, as a solver's trial step would be), at 999 K and by a PH solve,
    whose final state (500 K) is inside, reports what a model that only ever saw the converged
    state reports. The writer reads the converged states it is given and nothing of the model's
    evaluation history."""
    store = stack()
    fresh = _pr()
    converged = {"tp": _tp(fresh, 500.0)}
    expected = validation_entries(fresh, converged, store.record)
    travelled = _pr()
    for temperature in (T_HIGH + 10.0, T_LOW - 50.0):
        with pytest.raises(DomainError):
            travelled.evaluate("tp", (*N5, temperature, P))
    travelled.evaluate("tp", (*N5, 999.0, P))
    enthalpy_flow = travelled.evaluate("tp", (*N5, 500.0, P)).values[1]
    solved = travelled.evaluate("ph", (*N5, enthalpy_flow / _mass(), P))
    assert abs(solved.temperature - 500.0) < 1e-6 and solved.iterations > 0
    assert validation_entries(travelled, converged, store.record) == expected
    assert _judged(expected, "extrapolated") == {}


def test_near_threshold_within_1e_9_relative_of_a_bound() -> None:
    assert NEAR_THRESHOLD_RELATIVE == Q9_R6
    store = stack()
    model = _pr()
    cp = {(c, CP) for c, _ in legacy_lock(PR).components(SUBSTREAM)}
    upper = {key: [{"variable": "T", "bound": T_HIGH}] for key in cp}
    inside = T_HIGH * (1.0 - 0.5 * Q9_R6)
    rows = validation_entries(model, {"tp": _tp(model, inside)}, store.record)
    assert _judged(rows, "near_threshold") == upper and _judged(rows, "extrapolated") == {}
    # Just outside (constructed: the provider refuses it): both flags.
    outside = T_HIGH * (1.0 + 0.5 * Q9_R6)
    rows = validation_entries(model, {"tp": {"T": outside, "P": P}}, store.record)
    assert _judged(rows, "near_threshold") == upper and _judged(rows, "extrapolated") == upper
    lower = T_LOW * (1.0 + 0.5 * Q9_R6)
    rows = validation_entries(model, {"tp": _tp(model, lower)}, store.record)
    assert _judged(rows, "near_threshold") == {
        key: [{"variable": "T", "bound": T_LOW}] for key in cp
    }
    # On the bound: inside (the box is closed), and near.
    rows = validation_entries(model, {"tp": _tp(model, T_HIGH)}, store.record)
    assert _judged(rows, "near_threshold") == upper and _judged(rows, "extrapolated") == {}
    # Twice the margin inside is neither (the control).
    far = T_HIGH * (1.0 - 2.0 * Q9_R6)
    rows = validation_entries(model, {"tp": _tp(model, far)}, store.record)
    assert _judged(rows, "near_threshold") == {} and _judged(rows, "extrapolated") == {}


def test_a_validity_variable_without_a_converged_value_is_refused() -> None:
    model = _pr()
    with pytest.raises(ValueError, match="no converged 'T'"):
        validation_entries(model, {"tp": {"P": P}}, stack().record)
    with pytest.raises(ValueError, match="without a material model"):
        run_evidence(
            None,  # type: ignore[arg-type]
            {},
            {},
            model=None,
            converged={"tp": {"T": 500.0}},
            records=stack().record,
        )


# ------------------------------------------------------------------------- Q9.A7, fit origin


def test_q9_a7_a_correlation_fitted_to_estimated_points_reports_its_origin() -> None:
    """N2's `ideal_gas_cp` as a correlation fitted to group-contribution estimates (origin
    {estimated}, derivation fitted, with an uncertainty), read through the substituting double
    (DECISION F8-WO4-5)."""
    store = stack()
    model = _pr()
    original = dict(legacy_lock(PR).components(SUBSTREAM))["N2"]

    def fitted(record: dict[str, Any]) -> None:
        entry = _entry(record, "ideal_gas_cp")
        entry["provenance"] = {
            "origin": ["estimated"],
            "derivation": "fitted",
            "source": entry["provenance"]["source"],
            "inputs": [{"scheme": "file", "path": "estimated-points.json", "sha256": "a" * 64}],
            "transformation": "least squares over group-contribution estimates",
        }
        entry["uncertainty"] = {"type": "standard", "relative": 0.02}

    sha = _edited(store, original, fitted)
    reads = _Substituted(model, {original: sha})
    rows = validation_entries(reads, {"tp": _tp(model, 500.0)}, store.record)
    (row,) = [r for r in rows if (r["component"], r["entry"]) == ("N2", CP)]
    assert row["origin"] == ["estimated"] and row["derivation"] == "fitted"
    assert row["source_id"] == "legacy.m01" and row["record_sha256"] == sha
    assert row["uncertainty"] == {"type": "standard", "relative": 0.02}
    before = validation_entries(model, {"tp": _tp(model, 500.0)}, store.record)
    (was,) = [r for r in before if (r["component"], r["entry"]) == ("N2", CP)]
    assert (was["origin"], was["derivation"], was["uncertainty"]) != (
        row["origin"],
        row["derivation"],
        row["uncertainty"],
    )


def test_x11_e2_estimated_data_read_once_per_row_sorted_with_the_extension_notice() -> None:
    """X11.E2: validation rows of origins [estimated], [computed, estimated] (two components)
    and [computed, measured], the first read at three points: exactly two notices, once each,
    sorted by (code, params) together with an `extension_unreviewed` notice."""
    origins = {
        "A": ["estimated"],
        "B": ["computed", "estimated"],
        "C": ["computed", "measured"],
    }
    entry = {"property": "critical_temperature", "derivation": "direct"}
    records = {
        f"{name.lower()}" * 64: {
            "sources": {"s": {"version": "1"}},
            "entries": [
                {**entry, "provenance": {"origin": origin, "derivation": "direct", "source": "s"}}
            ],
        }
        for name, origin in origins.items()
    }
    shas = {name: name.lower() * 64 for name in origins}

    class Model:
        def entries_read(self, point_id: str) -> tuple[EntryRead, ...]:
            names = (
                ("A", "B", "C") if point_id == "p1" else ("A",) if point_id == "p2" else ("A", "C")
            )
            return tuple(EntryRead(n, "critical_temperature", shas[n], {}) for n in names)

    converged: dict[str, dict[str, float]] = {"p1": {}, "p2": {}, "p3": {}}
    rows = validation_entries(Model(), converged, records.__getitem__)
    assert [(r["component"], r["origin"]) for r in rows] == [
        ("A", ["estimated"]),
        ("B", ["computed", "estimated"]),
        ("C", ["computed", "measured"]),
    ]
    extension = {
        "kind": "property_method",
        "id": "acme.m",
        "origin": "installed",
        "evidence_class": "unreviewed",
        "stability": "stable",
    }
    found = [n.as_document() for n in evidence_notices([extension], rows)]
    flag = "estimated_data_read"
    assert found == [
        {"code": flag, "params": {"component": "A", "entry": "critical_temperature"}},
        {"code": flag, "params": {"component": "B", "entry": "critical_temperature"}},
        {"code": "extension_unreviewed", "params": {"id": "acme.m", "origin": "installed"}},
    ]


# ----------------------------------------------------------------- Q9.A4, non-interference (D14)


def test_q9_a4_an_origin_flip_changes_the_validation_class_and_no_r0_field(
    gp: Recorded, tmp_path: Path
) -> None:
    """H2O's `vapour_pressure` origin flipped from measured to synthetic (read through the
    substituting double, DECISION F8-WO4-5): the validation class changes in that origin and the
    record SHA (which follows content, Q9.A1), and nowhere else; the verification class, the
    certificate's R0 fields, the R0 hash and the structural hash of the bundle written with
    either report are identical. The writer reads the certificate's status and writes nothing
    into it."""
    store = gp.stack
    model, converged = _wilson()
    original = dict(legacy_lock(WILSON).components(SUBSTREAM))["H2O"]

    def synthetic(record: dict[str, Any]) -> None:
        provenance = _entry(record, "vapour_pressure")["provenance"]
        assert provenance["origin"] == ["measured"]
        provenance["origin"] = ["synthetic"]

    flipped = _Substituted(model, {original: _edited(store, original, synthetic)})
    certificate = copy.deepcopy(gp.artifacts["solution-certificate.json"])
    reports = {
        name: run_evidence(
            gp.manifest,
            gp.artifacts,
            gp.snapshot,
            model=reads,
            converged=converged,
            records=store.record,
        )
        for name, reads in (("measured", model), ("synthetic", flipped))
    }
    assert gp.artifacts["solution-certificate.json"] == certificate
    rows = {
        name: {(r["component"], r["entry"]): r for r in report["validation"]["entries"]}
        for name, report in reports.items()
    }
    assert rows["measured"].keys() == rows["synthetic"].keys()
    changed = {key for key in rows["measured"] if rows["measured"][key] != rows["synthetic"][key]}
    assert changed == {("H2O", "ideal_gas_cp:ig"), ("H2O", "vapour_pressure:l")}
    key = ("H2O", "vapour_pressure:l")
    differ = {
        m for m in rows["measured"][key] if rows["measured"][key][m] != rows["synthetic"][key][m]
    }
    assert differ == {"origin", "record_sha256"}
    assert (rows["measured"][key]["origin"], rows["synthetic"][key]["origin"]) == (
        ["measured"],
        ["synthetic"],
    )
    assert reports["measured"]["verification"] == reports["synthetic"]["verification"]

    for name, report in reports.items():
        gp.rewrite(tmp_path / name, evidence=report)
    assert _evidence(tmp_path / "measured") != _evidence(tmp_path / "synthetic")
    certificates = [
        canonical_json(_certificate_r0(read_artifact(tmp_path / n, "solution-certificate.json")))
        for n in ("measured", "synthetic")
    ]
    assert certificates[0] == certificates[1]
    assert _identity(tmp_path / "measured") == _identity(tmp_path / "synthetic") == _identity(gp.v2)


# --------------------------------------------------------------------------------- E-F8-7


def _method(gp: Recorded) -> tuple[str, str, str]:
    (used,) = [row for row in gp.manifest.extensions_used if row[0] == "property_method"]
    return used[0], used[1], used[2]


def _toggles(gp: Recorded) -> dict[str, dict[tuple[str, str, str], dict[str, Any]]]:
    """Two evidence edits of the run's property method, a `core` built-in: its declared status
    lowered to `tested` (the review withdrawn: `unreviewed`), and the same descriptor as an
    attested non-built-in (`installed`, `reviewed`) of a `preview` kind. Neither touches
    `descriptor_sha256` or `self_sha256` (ADR 0060 D9)."""
    reference = _method(gp)
    entry = default_registry().resolve(reference[0], reference[1], reference[2])
    assert entry.evidence_class == "core"
    return {
        "status": {
            reference: {
                "document": {**entry.document, "status": "tested"},
                "effective_status": "tested",
                "evidence_class": "unreviewed",
            },
        },
        "attestation": {
            reference: {
                "origin": "installed",
                "effective_status": "reviewed",
                "evidence_class": "reviewed",
                "stability": "preview",
            },
        },
    }


def test_e_f8_7_review_status_or_attestation_moves_no_structural_or_r0_value(
    gp: Recorded, tmp_path: Path
) -> None:
    baseline = _identity(gp.v2)
    model, converged = _wilson()
    seen = {}
    for name, edits in _toggles(gp).items():
        registry = edited_registry(edits)
        again = gp.record_again(
            tmp_path / name, registry=registry, model=model, converged=converged
        )
        assert bundle_v2.verify_bundle(again.v2).ok
        assert _identity(again.v2) == baseline, name
        recorded = again.manifest.environment_registry
        assert recorded.registry_sha256 == gp.manifest.environment_registry.registry_sha256
        assert recorded.snapshot_sha256 != gp.manifest.environment_registry.snapshot_sha256
        document = _evidence(again.v2)
        assert schema_errors("run-evidence.schema.json", document) == []
        assert document["validation"] == _evidence(gp.v2)["validation"]
        seen[name] = document["notices"]
    method_id = _method(gp)[1]
    unreviewed = {"code": "extension_unreviewed", "params": {"id": method_id, "origin": "builtin"}}
    preview = {"code": "preview_kind", "params": {"kind": "property_method", "id": method_id}}
    base = _evidence(gp.v2)["notices"]
    assert unreviewed not in base and preview not in base
    for name, added in (("status", unreviewed), ("attestation", preview)):
        assert added in seen[name] and [n for n in seen[name] if n != added] == base, name


def test_e_f8_7_a_mutated_report_moves_no_r0_and_no_replay_verdict(
    gp: Recorded, tmp_path: Path
) -> None:
    """Raw: the report's bytes rewritten in place leave the recomputed R0 hash unchanged (the
    bundle's integrity check still flags the file, as it flags any indexed artifact). Written: a
    bundle carrying a different report has the recorded identity and replays with the original's
    mode, verdict and differences (DECISION F8-WO4-4)."""
    raw = tmp_path / "raw"
    shutil.copytree(gp.v2, raw)
    document = copy.deepcopy(_evidence(raw))
    document["validation"]["entries"][0]["origin"] = ["synthetic"]
    document["notices"].append(
        {"code": "extension_unreviewed", "params": {"id": "x", "origin": "contributed"}}
    )
    (raw / ARTIFACT_DIR / RUN_EVIDENCE_NAME).write_bytes(canonical_json(document))
    assert _r0(raw) == _r0(gp.v2)
    assert bundle_v2.verify_bundle(raw).tampered == (RUN_EVIDENCE_NAME,)

    written = tmp_path / "written"
    gp.rewrite(written, evidence=document)
    assert _evidence(written) == document
    assert _identity(written) == _identity(gp.v2)
    rerun = rerun_v2(gp.v2, tmp_path / "rerun")
    reports = [
        replay_v2(d, rerun, current=gp.manifest.environment, store=legacy_stack())
        for d in (gp.v2, written)
    ]
    assert (reports[0].mode, reports[0].verdict, reports[0].reasons) == (
        "exact_replay",
        "MATCH",
        (),
    )
    assert (reports[1].mode, reports[1].verdict, reports[1].reasons, reports[1].differences) == (
        reports[0].mode,
        reports[0].verdict,
        reports[0].reasons,
        reports[0].differences,
    )


def test_r0_excludes_the_d6_documents_by_name(gp: Recorded) -> None:
    assert R0_EXCLUDED == {
        RUN_EVIDENCE_NAME,
        bundle_v2.REGISTRY_SNAPSHOT_NAME,
        bundle_v2.RECORDS_INDEX_NAME,
    }
    assert R0_EXCLUDED_PREFIX == f"{bundle_v2.RECORDS_DIR}/"
    base = dict(gp.artifacts)
    noise: dict[str, Any] = {name: {"anything": [1.5, "x"]} for name in R0_EXCLUDED}
    noise[bundle_v2.record_name("f" * 64)] = {"x": 1.0}
    assert r0_projection({**base, **noise}) == r0_projection(base)
