"""CENSUS: the case census checks its own sources (1.0 contract draft rows C08, C09)."""

from __future__ import annotations

import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "case_census.py"
DATA = ROOT / "benchmarks" / "case-census.yaml"

sys.path.insert(0, str(ROOT / "scripts"))

from case_census import census  # noqa: E402


def run(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--check", *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def run_edited(tmp_path: Path, row: str, **fields: object) -> subprocess.CompletedProcess[str]:
    document = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    next(r for r in document["rows"] if r["id"] == row).update(fields)
    edited = tmp_path / "case-census.yaml"
    edited.write_text(yaml.safe_dump(document), encoding="utf-8")
    return run("--data", str(edited))


def test_check_passes_and_prints_the_counts() -> None:
    result = run()
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("census: distinct cases ")
    assert len(result.stdout.splitlines()) == 4


def test_the_cases_and_comparisons_per_family() -> None:
    """Pinned: a lost row, a changed key or a lost comparison changes one of these."""
    result = census(yaml.safe_load(DATA.read_text(encoding="utf-8"))["rows"])
    cases = Counter(result["counted"].values())
    pairs = Counter(result["counted"][key] for key, _ in result["pairs"])
    assert {family: (cases[family], pairs[family]) for family in cases} == {
        "dynamics": (2, 0),
        "optimisation": (1, 0),
        "thermal and power": (4, 0),
        "recycle and heat-coupled networks": (14, 2),
        "staged and packed separation": (14, 17),
        "reactors": (12, 0),
        "single-pass units and trains": (11, 12),
    }
    assert set(pairs) <= set(cases)


@pytest.mark.parametrize("status", ["unsure", "excluded"])
def test_a_row_that_is_not_counted_brings_no_comparison(tmp_path: Path, status: str) -> None:
    """REF-04's key stays counted through another row; its own two comparisons leave."""
    result = run_edited(tmp_path, "REF-04", status=status)
    assert result.returncode == 0, result.stderr
    assert "comparisons 29/25" in result.stdout


def test_a_route_that_the_record_does_not_show_needs_a_test(tmp_path: Path) -> None:
    result = run_edited(tmp_path, "REF-08", route_test=None)
    assert result.returncode == 1
    assert "REF-08: route 'revision', but its record says path 'tear'" in result.stderr


def test_a_verdict_that_is_not_agree_is_listed_and_not_counted(tmp_path: Path) -> None:
    comparison = {
        "implementation": "IDAES",
        "tolerance": "T06 spec 9.4",
        "verdict": "DISAGREE",
        "source": "benchmarks/t06/references/comparison.json:1",
        "token": "{",
    }
    result = run_edited(tmp_path, "REF-01", comparisons=[comparison])
    assert result.returncode == 0, result.stderr
    assert "comparisons 29/25" in result.stdout
    assert "DISAGREE 1 (REF-01 IDAES)" in result.stdout


def test_a_row_with_a_missing_source_fails(tmp_path: Path) -> None:
    document = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    document["rows"][0]["source"] = "benchmarks/no-such-file.yaml:1"
    broken = tmp_path / "case-census.yaml"
    broken.write_text(yaml.safe_dump(document), encoding="utf-8")
    result = run("--data", str(broken))
    assert result.returncode == 1
    assert "no such source benchmarks/no-such-file.yaml:1" in result.stderr


def test_a_case_family_off_the_closed_list_fails(tmp_path: Path) -> None:
    result = run_edited(tmp_path, "REF-01", case_family="property states")
    assert result.returncode == 1
    assert "REF-01: unknown case_family 'property states'" in result.stderr


def test_a_counted_row_that_is_not_solved_from_a_revision_fails(tmp_path: Path) -> None:
    result = run_edited(tmp_path, "TX-1", status="counted")
    assert result.returncode == 1
    assert "TX-1: counted with route 'rows', not 'revision'" in result.stderr
    assert "census: FAIL, 1 errors" in result.stderr


def test_idas_as_an_implementation_fails(tmp_path: Path) -> None:
    comparison = {
        "implementation": "IDAS",
        "tolerance": "C rtol",
        "verdict": "AGREE",
        "source": "docs/reviews/REL080-verdicts.md:135",
        "token": "IDAS",
    }
    result = run_edited(tmp_path, "TX-4", comparisons=[comparison])
    assert result.returncode == 1
    assert "TX-4: IDAS is not an implementation" in result.stderr
