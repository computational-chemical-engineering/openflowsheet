"""F6-W5b6c: E-F6-9 [gen] and the coverage matrix as CI checks; E-F6-4's mutation controls.

- C1/C2: `zero_flow_coverage --check` on the built-in registry passes (every registered `std.*`
  unit's case generated from its manifest's `coverage`, every pattern x its one specification set,
  sheet §4.10's ten rows, `pid` out of scope); a generated case of a formless mixer fails naming
  `mix_energy` (the generator's own mutation control).
- C2: `coverage_matrix --check` on the built-in registry passes (a plain test since X08-DA,
  DECISION X08-DA-3: no admitted miss remains).
- C3 (E-F6-4): `--check` fails naming the problem when one bases entry is deleted, one named state
  is removed from a bases entry (both on a temporary bases file), or one built-in refusal is made
  untyped (its `refusal` dropped from the built-in run's verdict rows).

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
import yaml

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
import zero_flow_coverage as generator  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402

from openflowsheet.std.mixer import Mixer  # noqa: E402

TABLE: Final[dict[str, Any]] = json.loads(cm.TABLE.read_text(encoding="utf-8"))
MISSES: Final = {
    f"{row['unit']}@{row['method']}"
    for row in TABLE["rows"]
    if row["admitted"] and row["case"]["status"] != "VERIFIED"
}
#: The open findings behind the misses (docs/F6_DECISIONS.md `## F6-W5b6b`, `## X08-R5`;
#: F6-W5b6b-Q1 closed by X08-R5; X08-R4-F1, F2 closed by X08-R10).
#: The pr-c1 `liquid` triples (std.pump, std.flash, std.decanter on composed.pr-c1-v1) wait for
#: F5-WO2 (round 2 ruling 4; card ofs-line07-prc1-liquid, choice A). `std.decanter` (X08-WO2b)
#: misses where `std.flash` does, for the same findings: pr-c1 on `liquid` (F5-WO2),
#: wilson-ig-v2's `flash:multicomponent` (F5-WO2). Since F5-WO2a cubic.pr-v1's seven triples are
#: VERIFIED (33 of 55); F5-WO2 still owns the composed ones (`flash:multicomponent` from
#: `phase/flash.py`). Since F5-WO2b-5 (design note 5.6) pr-c1's compressor and turbine are refused
#: at admission, `capability_missing(..., vocab:s:1)`: 53 admitted, 50 VERIFIED. X08-R5-F1 (the
#: coolprop-heos p_spec domain) owns no row since X08-R11b. Since X08-DA (ADR 0065 D5 amendment,
#: card ofs-line07-prc1-liquid-2; DECISION X08-DA-3) pr-c1's pump, flash and decanter are refused
#: at admission, `liquid_components_excluded`: 50 admitted, 50 VERIFIED, no finding owns a miss.
FINDINGS: Final = ""
#: A method whose admitted cases are all VERIFIED (the splitter and valve since X08-R3, finding
#: F6-W4b1-F2 closed; the pump since X08-R5); its `vapour` state feeds seven units.
METHOD: Final = "composed.iapws95-v1"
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
    require_coolprop()  # the builtin registry's cases include composed.coolprop-heos-v1 (S07 §17.4)
    log = tmp_path / "coverage-matrix.log"
    code = cm.run("check", log, bases_path=bases)
    return code, log.read_text(encoding="utf-8"), log.read_text(encoding="utf-8").splitlines()[-1]


def _bases(tmp_path: Path, edit: Any) -> Path:
    document = yaml.safe_load(cm.BASES.read_text(encoding="utf-8"))
    edit(document["methods"])
    path = tmp_path / "coverage-bases.yaml"
    path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    return path


def _misses(capsys: pytest.CaptureFixture[str]) -> set[str]:
    summary = capsys.readouterr().out
    print(f"\n{summary}")
    head = "admitted cases not VERIFIED: "
    assert head in summary, summary
    return set(summary.split(head, 1)[1].split(";", 1)[0].split(" | ", 1)[0].split(", "))


# -- C1, C2: E-F6-9 [gen] --


def test_e_f6_9_gen_on_the_builtin_registry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = generator.main(["--check", "--log", str(tmp_path / "zero-flow.log")])
    line = capsys.readouterr().out
    print(f"\n{line}")
    assert code == 0, line
    # X08-WO2: `std.decanter`'s case (16 patterns, 14 with failing mole rows) and its
    # registration row (X08 registration §4) joined.
    assert line.startswith("zero_flow_coverage --check: PASS, 12 cases of 11 std units, ")
    assert (
        "judged 68 (42 with failing mole rows), infeasible 0, failed 0; "
        "sheet §4.10 10 of 10 rows matched; registration rows 1 of 1 matched; "
    ) in line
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


@pytest.mark.usefixtures("memo")
def test_coverage_matrix_check_on_the_builtin_registry(tmp_path: Path) -> None:
    # E-F6-4's case half is met since X08-DA (DECISION X08-DA-3): no strict xfail.
    assert MISSES == set() and not FINDINGS
    code, _, last = _check(tmp_path)
    assert code == 0, last


# -- C3: E-F6-4's mutation controls --


@pytest.mark.usefixtures("memo")
def test_e_f6_4_a_deleted_bases_entry_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, log, _ = _check(tmp_path, _bases(tmp_path, lambda methods: methods.pop(METHOD)))
    assert code == 1
    found = _misses(capsys) - MISSES
    assert {f"std.{u}@{METHOD}" for u in ("feed", "sink", "turbine", "flash")} <= found
    assert f'| {METHOD} 1.0.0 | mat-v1 | admitted | case {{"reason": "no bases entry"' in log


@pytest.mark.usefixtures("memo")
def test_e_f6_4_a_removed_named_state_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def drop(methods: dict[str, Any]) -> None:
        del methods[METHOD]["states"]["vapour"]

    code, log, _ = _check(tmp_path, _bases(tmp_path, drop))
    assert code == 1
    found = _misses(capsys) - MISSES
    # the vapour state's units miss; the flash's (liquid) does not
    assert {f"std.{u}@{METHOD}" for u in ("feed", "sink", "turbine", "heater")} <= found
    assert f"std.flash@{METHOD}" not in found
    assert '"reason": "bases entry lacks state vapour"' in log


@pytest.mark.usefixtures("memo")
def test_e_f6_4_an_untyped_builtin_refusal_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = cm.verdict_rows

    def untyped(registry: Any) -> list[dict[str, Any]]:
        rows = real(registry)
        refused = next(row for row in rows if not row["admitted"])
        refused["refusal"] = None
        return rows

    monkeypatch.setattr(cm, "verdict_rows", untyped)
    rows = real(cm._builtin_registry())
    first = next(row for row in rows if not row["admitted"])
    code, _, _ = _check(tmp_path)
    summary = capsys.readouterr().out
    print(f"\n{summary}")
    assert code == 1
    assert f"untyped refusal {first['unit']}/{first['method']}/{first['definition']}: None" in (
        summary
    )
