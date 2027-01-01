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


def test_check_passes_and_prints_one_line() -> None:
    result = run()
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("census: distinct cases ")
    assert len(result.stdout.splitlines()) == 1


def test_a_row_with_a_missing_source_fails(tmp_path: Path) -> None:
    document = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    document["rows"][0]["source"] = "benchmarks/no-such-file.yaml:1"
    broken = tmp_path / "case-census.yaml"
    broken.write_text(yaml.safe_dump(document), encoding="utf-8")
    result = run("--data", str(broken))
    assert result.returncode == 1
    assert "no such source benchmarks/no-such-file.yaml:1" in result.stderr
