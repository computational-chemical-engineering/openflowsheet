"""F6-WO6 equivalence harness (ruling `docs/derivations/F6WO6-S1-ruling.md`): the committed record
`benchmarks/f6/equivalence.json` against the registration (assertion 1), and one live step-1 case
with its control (assertions 5 and 8 on Wilson). The relation's ratio is D2.1's (ruling 2.3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f6_equivalence as fe  # noqa: E402

RECORD = json.loads(fe.RESULT.read_text(encoding="utf-8"))
CORPUS = fe.load_corpus()


def test_1_the_record_follows_the_registration() -> None:
    assert RECORD["format"] == fe.RESULT_FORMAT
    assert RECORD["counts"]["corpus"] == 87
    assert RECORD["counts"]["compared"] + RECORD["counts"]["skipped"] == 9
    # a revision id can occur twice in the corpus (two documents): compare sorted rows
    registered = sorted((c["revision_id"], c["status"], c["reason"]) for c in CORPUS["cases"])
    pending = sorted((p["revision_id"], p["status"], p["reason"]) for p in RECORD["pending"])
    assert len(pending) == 78
    assert pending == [row for row in registered if row[1] != "compared"]
    assert sorted(RECORD["cases"]) == [row[0] for row in registered if row[1] == "compared"]


def test_the_ratio_is_d21() -> None:
    assert fe.ratio("temperature", 300.0, 300.0) == 0.0
    assert fe.ratio("temperature", 300.0, 300.0 + 1e-6) == pytest.approx(1.0, rel=1e-6)
    assert fe.ratio("heat_rate", 1e9, 1e9 + 1.0) == pytest.approx(1.0)
    assert fe.ratio("dimensionless", 0.5, 0.5 + 5e-10) == pytest.approx(1.0, rel=1e-6)


def test_5_8_gp_c1_holds_and_its_control_fails() -> None:
    (case,) = fe.compared_cases(CORPUS, ["S11-GP-C1"])
    models = fe.load_map()
    report, _, _ = fe.step1(case, models)
    assert report["equivalent"], report
    assert max(report["max_ratio"].values()) <= 1.0
    legacy = fe.legacy_document(case)
    control = fe.control_document(fe.std_document(case, legacy, models)[0])
    perturbed = fe.compare(fe.std_leg(control), fe.legacy_leg(legacy))
    assert not perturbed["equivalent"]
    assert any(".n[" in failure for failure in perturbed["failures"])
