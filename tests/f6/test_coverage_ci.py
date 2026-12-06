"""F6-W5b6c: E-F6-9 [gen] and the coverage matrix as CI checks; E-F6-4's mutation controls.

- C1/C2: `zero_flow_coverage --check` on the built-in registry passes (every registered `std.*`
  unit's case generated from its manifest's `coverage`, every pattern x its one specification set,
  sheet §4.10's ten rows, `pid` out of scope); a generated case of a formless mixer fails naming
  `mix_energy` (the generator's own mutation control).
- C2: `coverage_matrix --check` on the built-in registry must pass: a strict xfail while the
  open findings hold its misses, so it flips when the matrix is clean.

The matrix runs share one memo of `run_case` (DECISION F6-W5b6c-5): a case's outcome is replayed
for the same (unit, method, bases entry), as `--check`'s byte-identical regeneration of the
committed table shows it deterministic; a mutated entry misses the memo and runs.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
import zero_flow_coverage as generator  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.std.mixer import Mixer  # noqa: E402

TABLE: Final[dict[str, Any]] = json.loads(cm.TABLE.read_text(encoding="utf-8"))
MISSES: Final = {
    f"{row['unit']}@{row['method']}"
    for row in TABLE["rows"]
    if row["admitted"] and row["case"]["status"] != "VERIFIED"
}
#: The open findings behind the misses (docs/F6_DECISIONS.md `## F6-W5b6b`).
FINDINGS: Final = (
    "F5-WO2, F6-W4b1-F2, F6-W5b6a-Q1, F6-W5b6a-F2, F6-W5b6a-F3, F6-W5b4b-F1, F6-W5b6b-Q1"
)
_MEMO: dict[tuple[str, ...], tuple[dict[str, Any], str]] = {}
_RUN_CASE: Final = cm.run_case


def _memo_run_case(unit: Any, method: Any, bases: Any) -> tuple[dict[str, Any], str]:
    key = (
        unit.id,
        unit.version,
        method.id,
        method.version,
        json.dumps(bases.get(method.id), sort_keys=True),
    )
    if key not in _MEMO:
        _MEMO[key] = _RUN_CASE(unit, method, bases)
    outcome, detail = _MEMO[key]
    return copy.deepcopy(outcome), detail


@pytest.fixture
def memo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cm, "run_case", _memo_run_case)


def _check(tmp_path: Path, bases: Path = cm.BASES) -> tuple[int, str, str]:
    """`coverage_matrix --check` (its `run`) on the built-in registry: code, line, log."""
    log = tmp_path / "coverage-matrix.log"
    code = cm.run("check", log, bases_path=bases)
    return code, log.read_text(encoding="utf-8"), log.read_text(encoding="utf-8").splitlines()[-1]


# -- C1, C2: E-F6-9 [gen] --


def test_e_f6_9_gen_on_the_builtin_registry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = generator.main(["--check", "--log", str(tmp_path / "zero-flow.log")])
    line = capsys.readouterr().out
    print(f"\n{line}")
    assert code == 0, line
    assert line.startswith("zero_flow_coverage --check: PASS, 11 cases of 10 std units, ")
    assert "judged 24, infeasible 28, failed 0; sheet §4.10 10 of 10 rows matched; " in line
    assert "§4.10 pid out of scope: std.pid is F6-WO7's" in line


def test_e_f6_9_gen_names_a_missing_form(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mutation: the generated mixer case built by a mixer without its form fails naming
    `mix_energy` at both inlets dormant."""

    class _Formless(Mixer):
        def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
            found = super().contribute(decl, wiring, material, mode)
            return dataclasses.replace(found, forms=())

    real = generator._factory
    monkeypatch.setattr(
        generator,
        "_factory",
        lambda unit: (lambda p: _Formless()) if unit.id == "std.mixer" else real(unit),
    )
    registry = cm._builtin_registry()
    cases, problems = generator.generated_cases(registry, cm.load_bases())
    assert problems == []
    (mixer,) = [case for case in cases if case.name == "std.mixer"]
    report = generator.run([mixer])
    print(f"E-F6-9 [gen] mutation (formless mixer): {report.failures}")
    where = "std.mixer ['inlet1', 'inlet2', 'outlet'] coverage"
    assert f"{where}: zero_flow_form_missing(unit, mix_energy)" in report.failures
    assert {f.split(": ", 1)[1] for f in report.failures} == {
        "form mixer_dormant declared, not compiled",
        "zero_flow_form_missing(unit, mix_energy)",
    }


# -- C2: the coverage matrix in CI --


@pytest.mark.xfail(
    strict=True,
    reason=f"E-F6-4: admitted cases not VERIFIED while findings {FINDINGS} hold "
    "(docs/F6_DECISIONS.md F6-W5b6b)",
)
@pytest.mark.usefixtures("memo")
def test_coverage_matrix_check_on_the_builtin_registry(tmp_path: Path) -> None:
    code, _, last = _check(tmp_path)
    assert code == 0, last
