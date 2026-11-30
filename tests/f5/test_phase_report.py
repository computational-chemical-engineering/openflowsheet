"""SL-14 (LINE07-slice; ADR 0064 D7, Work orders row 4): the certificate's `phase_report`.

- The field round-trips: `PhaseReport` -> document -> `PhaseReport`, alone and through
  `SolutionCertificate.as_document`, and the certificate document with a report validates
  against `solution-certificate.schema.json`.
- `None` is absent from every serialization (`as_document`) and from R0 (`run/identity.py`'s
  certificate projection): on F0's case `g8/SYN-001-A02-355`, solved as F0 solves it, the
  certificate has no `phase_report` key and the run's M3 (`artifact_r0_sha256`) and M5 (outcome,
  status, every check's id and result) equal F0's registered values; a report added to that
  certificate enters its R0 and taking it out restores the R0 exactly.
- N4 (W1-P2 review): no `dataclasses.asdict`/`astuple` call in `src/` can serialize a
  `SolutionCertificate` (an AST scan: no such call in a module that names the class, and none
  whose argument names a certificate), so `as_document` stays the one serialization.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from openflowsheet.run.identity import r0_projection
from openflowsheet.verify.phase_report import (
    REASONS,
    PhaseReport,
    PhaseStabilityEntry,
    PointPhaseReport,
    StabilityWitness,
)
from openflowsheet.verify.verdict import SolutionCertificate

ROOT: Final = Path(__file__).resolve().parents[2]
SCHEMAS: Final = ROOT / "schemas"
F0_CASE: Final = ("g8", "SYN-001-A02-355")


def _schema(name: str) -> Any:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def _validator() -> Draft202012Validator:
    registry: Registry[Any] = Registry().with_resources(
        (document["$id"], Resource(contents=document, specification=DRAFT202012))
        for document in (_schema(path.name) for path in sorted(SCHEMAS.glob("*.schema.json")))
    )
    return Draft202012Validator(_schema("solution-certificate.schema.json"), registry=registry)


def _stable(tm_min: float | None) -> PhaseStabilityEntry:
    reason = "stable" if tm_min is not None else "no_inactive_candidate_answered"
    return PhaseStabilityEntry("stable", "exact", None, "scalar-c1", reason, False, tm_min)


#: E-F5-6's three openings as SL-17 will report them (values of the measured order).
REPORT: Final = PhaseReport(
    (
        PointPhaseReport("feed", "VAPOR", ("VAPOR",), (), _stable(0.4312345678901234)),
        PointPhaseReport("in", "VAPOR", ("VAPOR",), (), _stable(0.1)),
        PointPhaseReport("isen", "VAPOR+LIQUID", ("VAPOR", "LIQUID"), (), _stable(None)),
        PointPhaseReport(
            "probe",
            "LIQUID",
            ("LIQUID",),
            (),
            PhaseStabilityEntry(
                "witness",
                "exact",
                StabilityWitness((1.0,), -2.5e-3, "VAPOR"),
                "scalar-c1",
                "witness",
                False,
                -2.5e-3,
            ),
        ),
    )
)


def _certificate(report: PhaseReport | None = None) -> SolutionCertificate:
    return SolutionCertificate(
        certificate_id="c",
        model_version="m",
        constants_sha256="0" * 64,
        policy_id="p",
        plan_id="q",
        target_state_sha256="1" * 64,
        check_policy_id="k",
        check_policy_sha256="2" * 64,
        verification_status="VERIFIED",
        false_success_detected=False,
        checks=(),
        regularity=None,
        solution_error_bound_scaled=None,
        phase_branch={},
        branch_provenance=(),
        transformations={},
        derivative_provenance={},
        independence_qualifications=(),
        limitations=(),
        statements=(),
        phase_report=report,
    )


# -- round trip ---------------------------------------------------------------------------------


def test_the_report_round_trips() -> None:
    document = REPORT.as_document()
    assert PhaseReport.from_document(document) == REPORT
    # through JSON text: every float is written as it is
    assert PhaseReport.from_document(json.loads(json.dumps(document))) == REPORT
    carried = _certificate(REPORT).as_document()
    assert carried["phase_report"] == document
    assert PhaseReport.from_document(carried["phase_report"]) == REPORT


def test_a_certificate_with_a_report_validates_and_a_bad_one_does_not(
    f0_case: tuple[Any, dict[str, Any]],
) -> None:
    """F0's certificate validates without the field and with a report added."""
    validator = _validator()
    document = copy.deepcopy(f0_case[1]["solution-certificate.json"])
    assert [error.message for error in validator.iter_errors(document)] == []
    document["phase_report"] = json.loads(json.dumps(REPORT.as_document()))
    assert [error.message for error in validator.iter_errors(document)] == []
    for path, value in (
        (("points", 0, "phase_stability", "result"), "maybe"),
        (("points", 0, "labels"), []),
        (("points", 0, "phase_stability", "near_threshold"), "no"),
    ):
        bad = copy.deepcopy(document)
        node: Any = bad["phase_report"]
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        assert list(validator.iter_errors(bad)), path
    nulled = copy.deepcopy(document)
    nulled["phase_report"] = None
    assert list(validator.iter_errors(nulled))  # absent, never null


def test_the_report_refuses_inconsistent_entries() -> None:
    with pytest.raises(ValueError, match="signature"):
        PointPhaseReport("x", "VAPOR", ("LIQUID",), (), _stable(0.1))
    with pytest.raises(ValueError, match="witness"):
        PhaseStabilityEntry("witness", "exact", None, "scalar-c1", "r", False, -1.0)
    with pytest.raises(ValueError, match="witness"):
        PhaseStabilityEntry(
            "stable", "exact", StabilityWitness((1.0,), -1.0, "VAPOR"), "scalar-c1", "r", False, 1.0
        )
    with pytest.raises(ValueError, match="unsupported reason"):
        PhaseStabilityEntry("unsupported", "none", None, "scalar-c1", "because", False, None)


def test_the_reason_is_a_closed_word_so_r0_holds_no_number() -> None:
    """F5 slice review F-5: `reason` is in R0, so it is a word of `REASONS[result]`; a free-text
    reason carrying a float (the verifier's own `witness ... (tm* = ...)` format) is refused."""
    witness = StabilityWitness((1.0,), -2.5e-3, "VAPOR")
    for reason in ("witness VAPOR (tm* = -0.0025)", "witness VAPOR", "stable"):
        with pytest.raises(ValueError, match="witness reason"):
            PhaseStabilityEntry("witness", "exact", witness, "scalar-c1", reason, False, -2.5e-3)
    for reason in ("stable 0.1", "witness", "no inactive candidate answered", "near_critical"):
        with pytest.raises(ValueError, match="stable reason"):
            PhaseStabilityEntry("stable", "exact", None, "scalar-c1", reason, False, 0.1)
    for result, words in REASONS.items():
        for word in words:
            found = StabilityWitness((1.0,), -1.0, "VAPOR") if result == "witness" else None
            entry = PhaseStabilityEntry(result, "exact", found, "scalar-c1", word, False, None)  # type: ignore[arg-type]
            assert PhaseStabilityEntry.from_document(entry.as_document()) == entry
    every = {word for vocabulary in REASONS.values() for word in vocabulary}
    assert {point.phase_stability.reason for point in REPORT.points} <= every
    with pytest.raises(ValueError, match="finite"):
        _stable(float("nan"))
    with pytest.raises(ValueError, match="repeated"):
        PhaseReport((REPORT.points[0], REPORT.points[0]))


# -- None is absent -----------------------------------------------------------------------------


def test_none_is_absent_from_the_document() -> None:
    document = _certificate().as_document()
    assert "phase_report" not in document
    required = _schema("solution-certificate.schema.json")["required"]
    assert sorted(document) == sorted(required)


@pytest.fixture(scope="module")
def f0_case(tmp_path_factory: pytest.TempPathFactory) -> tuple[Any, dict[str, Any]]:
    sys.path.insert(0, str(ROOT / "scripts"))
    import corpus_identity  # noqa: PLC0415

    directory = tmp_path_factory.mktemp("f0-case")
    with corpus_identity.pinned_threads():
        corpus_identity.solve(*F0_CASE, directory)
    return corpus_identity.artifacts(directory)


def test_an_f0_certificate_and_its_r0_are_unchanged(f0_case: tuple[Any, dict[str, Any]]) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import corpus_identity  # noqa: PLC0415

    manifest, documents = f0_case
    certificate = documents["solution-certificate.json"]
    assert "phase_report" not in certificate
    assert "phase_report" not in r0_projection(documents)["certificate"]
    registered = json.loads(corpus_identity.REGISTRY.read_text(encoding="utf-8"))["measures"]
    key = "/".join(F0_CASE)
    measured = corpus_identity.run_measures(manifest, documents, ())
    assert measured["M3"] == registered["M3"][key]
    assert measured["M5"] == registered["M5"][key]


def test_a_report_enters_r0_without_floats(f0_case: tuple[Any, dict[str, Any]]) -> None:
    _, documents = f0_case
    before = r0_projection(documents)
    carried = copy.deepcopy(documents)
    carried["solution-certificate.json"]["phase_report"] = REPORT.as_document()
    projection = r0_projection(carried)
    assert projection != before
    entries = projection["certificate"].pop("phase_report")
    assert projection == before
    assert [entry["signature"] for entry in entries] == ["VAPOR", "VAPOR", "VAPOR+LIQUID", "LIQUID"]
    assert entries[3]["witness_trial"] == "VAPOR"
    floats = [value for entry in entries for value in entry.values() if isinstance(value, float)]
    assert floats == []
    # a moved tm_min or witness float does not move R0; a moved word does
    moved = copy.deepcopy(carried)
    stability = moved["solution-certificate.json"]["phase_report"]["points"][3]["phase_stability"]
    stability["tm_min"] = -1.0
    stability["witness"]["tm"] = -1.0
    assert r0_projection(moved) == r0_projection(carried)
    stability["claim_level"] = "local"
    assert r0_projection(moved) != r0_projection(carried)


# -- N4 -----------------------------------------------------------------------------------------


def _serializer_calls(tree: ast.AST) -> list[ast.Call]:
    calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        name = (
            function.attr
            if isinstance(function, ast.Attribute)
            else function.id
            if isinstance(function, ast.Name)
            else None
        )
        if name in {"asdict", "astuple"}:
            calls.append(node)
    return calls


def test_n4_no_asdict_or_astuple_of_a_solution_certificate() -> None:
    offending = []
    scanned = 0
    for path in sorted((ROOT / "src").rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        calls = _serializer_calls(ast.parse(source))
        scanned += 1
        for call in calls:
            argument = ast.unparse(call.args[0]) if call.args else ""
            if "SolutionCertificate" in source or "certificate" in argument.lower():
                offending.append(f"{path.relative_to(ROOT)}:{call.lineno}: {ast.unparse(call)}")
    assert scanned > 100
    assert offending == []


def test_n4_the_scan_catches_a_planted_call() -> None:
    planted = ast.parse(
        "import dataclasses\nfrom dataclasses import astuple\n"
        "doc = dataclasses.asdict(certificate)\nrow = astuple(cert)\n"
    )
    assert len(_serializer_calls(planted)) == 2
    assert dataclasses.is_dataclass(SolutionCertificate)
