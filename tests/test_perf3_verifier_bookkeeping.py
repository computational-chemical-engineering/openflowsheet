"""LINE07 PERF-3 (P1-3): the verifier's energy bookkeeping once per certify call.

- `self.at` and `self.e` are unchanged by the verifier's calls (no invalidation is needed).
- `energy_units()` is built once: the second call returns the identical list object.
- `_masses` keeps the scan's contract: the first stream with equal amounts wins, a missing key
  raises the same `ValueError`.
- S1's `_Verifier.mass_flow` calls are exactly linear in the unit count (count mode of
  `benchmarks/perf/run.py`): calls(100) / calls(10) == 10.0 (P0: 420 and 40 200, quadratic).
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "f6"))

from sheet_method import evidence  # noqa: E402
from test_std_machines import TRB_1, SheetTurbine, run_machine  # noqa: E402

from openflowsheet.verify.v2_certificate import _Verifier  # noqa: E402

#: The PERF runner pins each child to a core with `taskset` (Linux); without it the runner fails.
needs_taskset = pytest.mark.skipif(
    shutil.which("taskset") is None, reason="the PERF runner pins a core with taskset (Linux only)"
)


def _verifier() -> _Verifier:
    sheet, problem, result = run_machine(SheetTurbine, TRB_1)
    return _Verifier(evidence(sheet, problem, result))


def test_at_and_evidence_are_unchanged_by_the_bookkeeping() -> None:
    verifier = _verifier()
    at = dict(verifier.at)
    fields = {f.name: getattr(verifier.e, f.name) for f in dataclasses.fields(verifier.e)}
    verifier.energy_checks()
    tolerances = [verifier.unit_tolerance(u.instance) for u in verifier.e.units]
    verifier.unit_tolerance("no such instance")
    assert verifier.unit_tolerance("no such instance") is None
    assert tolerances == [verifier.unit_tolerance(u.instance) for u in verifier.e.units]
    assert verifier.at == at
    assert all(getattr(verifier.e, name) is value for name, value in fields.items()), (
        "the frozen evidence holds the same objects"
    )


def test_energy_units_is_the_identical_list_on_the_second_call() -> None:
    verifier = _verifier()
    first = verifier.energy_units()
    assert first
    assert verifier.energy_units() is first


def test_masses_first_match_wins_and_a_missing_key_raises() -> None:
    verifier = _verifier()
    first = verifier.e.streams[0]
    twin = dataclasses.replace(
        first, connection="twin", molar_masses=tuple(m + 1.0 for m in first.molar_masses)
    )
    verifier.e = dataclasses.replace(verifier.e, streams=(first, twin, *verifier.e.streams[1:]))
    assert verifier._masses(first.amounts) == first.molar_masses
    assert verifier._masses(first.amounts) == first.molar_masses
    with pytest.raises(ValueError, match=r"^no connection carries the amounts \('nope',\)$"):
        verifier._masses(("nope",))


def _mass_flow_calls(units: int, work: Path) -> int:
    out = work / f"s1-u{units}"
    command = [
        sys.executable,
        str(ROOT / "benchmarks/perf/run.py"),
        "--mode", "count",
        "--fixture", f"S1-U{units}",
        "--kinds", "cold",
        "--out", str(out),
        "--tag", "perf3",
        "--work", str(work / "work"),
    ]  # fmt: skip
    done = subprocess.run(command, capture_output=True, text=True, cwd=ROOT, check=False)
    assert done.returncode == 0, done.stdout[-400:] + done.stderr[-400:]
    document: dict[str, Any] = json.loads(
        (out / "counts" / "count-perf3" / f"S1-U{units}.json").read_text("utf-8")
    )
    return int(document["cold#1"]["calls"]["verifier.mass_flow"])


@needs_taskset
def test_s1_mass_flow_calls_are_linear_in_the_unit_count(tmp_path: Path) -> None:
    few, many = _mass_flow_calls(10, tmp_path), _mass_flow_calls(100, tmp_path)
    # (20, 200) before WO-VS1-3 (1348f11f; ADR 0081 D5): each stream point now also reads its
    # mass flow and its unit's tolerance (re-taken on wp/STAB1, ADR 0080 D4); still linear
    assert (few, many) == (40, 400)
    assert many / few == 10.0
