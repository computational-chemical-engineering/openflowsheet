"""CENSUS: the case census checks its own sources (1.0 contract draft rows C08, C09)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "case_census.py"
DATA = ROOT / "benchmarks" / "case-census.yaml"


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
    assert len(result.stdout.splitlines()) == 3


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
