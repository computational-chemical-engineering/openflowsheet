"""STAB1.A12' (ADR 0064 Amendment 5, exit test E-F5-12; the STAB1 review's decision on STOP
STAB1-close-Q1, `docs/reviews/STAB1-review.md`): over F5 cold on the direct route, (i) no
stability test runs job 2 (`ideal_vapour`) after an earlier job retained a witness (the skip rule
S applied) and (ii) job 2 costs at most 10 face evaluations per run on average. With S off, (i)
catches it. Counts by `scripts/stab1_census.py`'s `measure` (its `cost` prints the same line and
v2 - v1 as information; A12's 15 % band stays recorded as missed). Run with `-s` for the counts.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import stab1_census as census  # noqa: E402


@pytest.mark.parametrize("skip", [True, False], ids=["S", "S-off"])
def test_stab1_a12_prime_job_2_skipped_and_bounded(skip: bool) -> None:
    counts, outcome, status = census.measure(False, skip)
    held, mean = census.a12(counts)
    print(
        f"\nA12' (S {'on' if skip else 'off'}): {outcome} {status}; job 2 after a retained "
        f"witness {counts['job2_after_witness']}; job 2 {counts['job2_evaluations']} evaluations "
        f"in {counts['job2']} runs (mean {mean:.2f}); skipped {counts['skipped']}; "
        f"{counts['tests']} tests, {counts['evaluations']} trial-job evaluations"
    )
    if skip:
        assert (outcome, status) == ("CONVERGED", "VERIFIED")
        assert counts["job2_after_witness"] == 0
        assert 0 < counts["job2"] and mean <= census.JOB2_EVALUATIONS
        assert held
    else:
        assert counts["job2_after_witness"] > 0 and not held
