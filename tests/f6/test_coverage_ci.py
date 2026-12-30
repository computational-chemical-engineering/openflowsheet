"""F6-W5b6c: E-F6-9 [gen] and the coverage matrix as CI checks; E-F6-4's mutation controls.

- C1/C2: `zero_flow_coverage --check` on the built-in registry passes (every registered `std.*`
  unit's case generated from its manifest's `coverage`, every pattern x its one specification set,
  sheet §4.10's eleven rows, `pid`'s without a material case); a generated case of a formless
  mixer fails naming `mix_energy` (the generator's own mutation control).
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
#: The committed table's misses by the script's own rule (`is_miss`: since F6-WO7b-6 a unit
#: without a material port, `std.pid`, has no case to miss).
MISSES: Final = {f"{row['unit']}@{row['method']}" for row in TABLE["rows"] if cm.is_miss(row)}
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
    # registration row (X08 registration §4) joined. W3-WO2b: `std.conversion_reactor`'s
    # registration row (W3 registration §2.1) joined; its case is not generated on the
    # one-component probe material (`min_components` 2, DECISION W3-WO2b-4) but hand-built on
    # R-100 (`tests/w3/test_conversion_reactor.py`). W3-WO3b: `std.component_separator`'s
    # registration row (W3 registration §2.2) joined; its coverage specifications are derived
    # (`vapor_fraction`), so its case is hand-built on T-100 (DECISION W3-WO3b-5,
    # `tests/w3/test_component_separator.py`). F6-WO7b: `std.pid`'s §4.10 row joined; it has no
    # material port, so no feed and no generated case (DECISION F6-WO7b-5). X13-UNITS: the two
    # equilibrium reactors' rows joined; `min_components` 2, their zero flow is X13.A24
    # (`tests/x13/test_x13_units.py`). TX-WO4: the two dynamic units' rows joined; a case is a
    # steady solve, so they have none.
    assert line.startswith("zero_flow_coverage --check: PASS, 12 cases of 20 std units, ")
    assert (
        "judged 68 (42 with failing mole rows), infeasible 0, failed 0; "
        "sheet §4.10 11 of 11 rows matched; registration rows 9 of 9 matched; "
    ) in line
    assert "not generated (min_components above the probe material's components): " in line
    assert line.split("components): ", 1)[1].startswith(
        "std.conversion_reactor, std.cstr, std.equilibrium_reactor, std.gibbs_reactor, std.pfr; "
        "not generated (coverage specifications on derived targets): "
        "std.component_separator; not generated (no material port, no feed): std.pid; "
        "not generated (no steady mode): std.flash.dynamic, std.pid.dynamic; log "
    )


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


def test_f6_wo7b3_the_miss_rule_still_finds_a_real_miss() -> None:
    """Mutation controls of `is_miss` and `no_material_case`: `std.pid`'s row is no miss; the same
    row `missing` is, as is a unit with a material port whose `coverage` names no feed."""
    (pid,) = [r for r in TABLE["rows"] if (r["unit"], r["method"]) == ("std.pid", METHOD)]
    assert pid["admitted"] and pid["case"]["status"] == cm.NO_MATERIAL_CASE
    assert not cm.is_miss(pid)
    assert cm.is_miss({**pid, "case": {"status": "missing", "reason": "no bases entry"}})
    registry = cm._builtin_registry()
    unit = registry.resolve("unit_model", "std.valve")
    (method,) = [m for m in registry.descriptors(("property_method",)) if m.id == METHOD]
    payload = copy.deepcopy(dict(unit.payload))
    del payload["coverage"]["feed"]
    unfed = dataclasses.replace(unit, document={**unit.document, "payload": payload})
    outcome, _ = _RUN_CASE(unfed, method, cm.load_bases())
    assert outcome == {"status": "missing", "reason": "coverage names no feed"}
    assert cm.is_miss({**pid, "unit": unfed.id, "case": outcome})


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


# -- X10G C13-C15 and mutation controls M1-M6 (registration §6) --

REFERENCE: Final = ROOT / "docs" / "derivations" / "scripts" / "x10g_reference.json"
#: C13: the base class counts (registration §6; the 0.7.0 counts 58/5/15/52/26 follow the
#: move rule).
BASE_COUNTS: Final = {
    "built": 50,
    "not_meaningful": 3,
    "limitation": 13,
    "built_as": 44,
    "internal": 22,
}


def _triple(row: Any) -> tuple[str, str, str]:
    return (row["unit"], row["method"], row["definition"])


def _limitations(tmp_path: Path, edit: Any) -> Path:
    document = yaml.safe_load(cm.LIMITATIONS.read_text(encoding="utf-8"))
    edit(document["limitations"])
    path = tmp_path / "coverage-limitations.yaml"
    path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    return path


def _mutated_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], **kwargs: Any
) -> tuple[int, str]:
    """`coverage_matrix --check` (its `run`) with a mutation: exit code and the printed summary."""
    require_coolprop()
    code = cm.run("check", tmp_path / "coverage-matrix.log", **kwargs)
    summary = capsys.readouterr().out
    print(f"\n{summary}")
    return code, summary


#: W3-WO2b: the base and `std.conversion_reactor`'s 12 rows by registration section 6's closed
#: forms (built 3, not_meaningful 2, limitation 1, built_as 4, internal 2); W3-WO3b's separator
#: brings the 0.7.0 counts (X10G registration §6: 58, 5, 15, 52, 26 of 156).
REACTOR_COUNTS: Final = {
    "built": 3,
    "not_meaningful": 2,
    "limitation": 1,
    "built_as": 4,
    "internal": 2,
}
#: W3-WO3b: `std.component_separator`'s 12 rows (built on the five v2 methods, X10G §5.4;
#: limitation syn001; built_as 4, internal 2), after the move rule (W3 rulings §21.2) and GAP-1
#: (F6GAP rulings §2.5, G1.11): `built` on `cubic.pr-v1`, `composed.iapws95-v1` and
#: `composed.coolprop-heos-v1`, `limitation` on syn001 and the two delegating mixture methods.
SEPARATOR_COUNTS: Final = {
    "built": 3,
    "not_meaningful": 0,
    "limitation": 3,
    "built_as": 4,
    "internal": 2,
}


#: X13-UNITS: `std.cstr`'s 12 rows, and `std.pfr`'s: built on the three mixture methods;
#: not_meaningful on the two one-component methods; limitation on syn001; built_as 4, internal 2.
CSTR_COUNTS: Final = {
    "built": 3,
    "not_meaningful": 2,
    "limitation": 1,
    "built_as": 4,
    "internal": 2,
}


#: F6-WO7b1: `std.pid`'s 12 rows (DECISION F6-WO7b-6): built on the five v2 methods, built_as on
#: their four legacy counterparts, internal on pr-lib-v1 and wilson-ig-v1, limitation on syn001.
PID_COUNTS: Final = {
    "built": 5,
    "not_meaningful": 0,
    "limitation": 1,
    "built_as": 4,
    "internal": 2,
}


#: X13-UNITS: `std.gibbs_reactor`'s and `std.equilibrium_reactor`'s 12 rows each: built on
#: `cubic.pr-v1`; not_meaningful on the two one-component methods; limitation on syn001 and, without
#: `s_ig`, on the two composed mixture methods; built_as 4, internal 2.
EQUILIBRIUM_COUNTS: Final = {
    "built": 1,
    "not_meaningful": 2,
    "limitation": 3,
    "built_as": 4,
    "internal": 2,
}


def test_x10g_c13_class_counts_are_pinned() -> None:
    parts = (
        BASE_COUNTS,
        REACTOR_COUNTS,
        SEPARATOR_COUNTS,
        EQUILIBRIUM_COUNTS,
        EQUILIBRIUM_COUNTS,
        CSTR_COUNTS,
        CSTR_COUNTS,
    )
    counts = {k: sum(part[k] for part in parts) for k in BASE_COUNTS}
    assert counts == {
        "built": 64, "not_meaningful": 13, "limitation": 25, "built_as": 68, "internal": 34,
    }  # fmt: skip
    pid = [row for row in TABLE["rows"] if row["unit"] == "std.pid"]
    in_time = [row for row in TABLE["rows"] if row["unit"].endswith(".dynamic")]
    others = [row for row in TABLE["rows"] if row not in pid and row not in in_time]
    assert cm.class_counts(pid) == PID_COUNTS
    assert cm.class_counts(others) == counts  # the rows before F6-WO7b1: unchanged
    # TX-WO4: `std.flash.dynamic`'s as `std.flash`'s, `std.pid.dynamic`'s as `std.pid`'s
    flash = [row for row in TABLE["rows"] if row["unit"] == "std.flash"]
    assert cm.class_counts(in_time) == cm.class_counts([*flash, *pid])
    assert (len(others), len(pid), len(in_time)) == (204, 12, 24)
    assert cm.class_counts(TABLE["rows"]) == {
        "built": 78, "not_meaningful": 14, "limitation": 28, "built_as": 80, "internal": 40,
    }  # fmt: skip


def test_x10g_c14_the_base_built_triples_are_built() -> None:
    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    base = {
        _triple(row)
        for row in reference["rows"]
        if row["class"] == "built" and not row["projected"]
    }
    assert len(base) == 50
    classes = {_triple(row): row["class"] for row in TABLE["rows"]}
    assert [t for t in sorted(base) if classes.get(t) != "built"] == []


def test_x10g_c15_pump_incompressible_on_wilson_ig_v2_is_refused() -> None:
    """Rule 5: the unsupported mode is a checkable result, refused and typed; a `VERIFIED` or
    untyped outcome fails."""
    require_coolprop()
    registry = cm._builtin_registry()
    unit = next(u for u in registry.descriptors(("unit_model",)) if u.id == "std.pump")
    method = next(
        m for m in registry.descriptors(("property_method",)) if m.id == "composed.wilson-ig-v2"
    )
    coverage = unit.payload["coverage"]
    assert coverage["parameters"]["work_model"] == "isentropic"
    mutated = {
        **coverage,
        "parameters": {**coverage["parameters"], "work_model": "incompressible"},
    }
    unit = dataclasses.replace(
        unit, document={**unit.document, "payload": {**unit.payload, "coverage": mutated}}
    )
    outcome, _ = cm.run_case(unit, method, cm.load_bases())
    print(f"\nC15: {outcome}")
    assert outcome["status"] == "refused", outcome
    refusal = outcome["refusal"]
    assert refusal["code"] == "construct_unavailable"
    assert refusal["params"]["construct"] == "property:v:composed.wilson-ig-v2"


@pytest.mark.usefixtures("memo")
def test_x10g_m1_a_deleted_syn001_entry_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def drop(entries: list[dict[str, Any]]) -> None:
        entries.remove(next(e for e in entries if e["method"] == "syn001"))

    code, summary = _mutated_check(tmp_path, capsys, limitations_path=_limitations(tmp_path, drop))
    assert code == 1
    assert "C7 limitation std.pump, syn001, mat-v1 (conn:mat-v1) matched by 0 entries" in summary


@pytest.mark.usefixtures("memo")
def test_x10g_m2_a_stale_limitation_entry_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    stale = {
        "method": "cubic.pr-v1",
        "capability": "vocab:s:1",
        "reason": "r",
        "remedy": "r",
        "owner": "o",
        "register": "R-0",
    }
    code, summary = _mutated_check(
        tmp_path, capsys, limitations_path=_limitations(tmp_path, lambda e: e.append(stale))
    )
    assert code == 1
    assert "C7 stale limitation cubic.pr-v1 (vocab:s:1)" in summary, summary


@pytest.mark.usefixtures("memo")
def test_x10g_m3_admit_without_step_0a_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The unit is passed without its `coverage` block, which only step 0a reads: the rule's
    prediction and admission disagree."""
    from openflowsheet.units_v2 import admission

    real = admission.admit

    def without_0a(unit: Any, method: Any, definition: Any) -> Any:
        payload = {k: v for k, v in unit.payload.items() if k != "coverage"}
        bare = dataclasses.replace(unit, document={**unit.document, "payload": payload})
        return real(bare, method, definition)

    monkeypatch.setattr(admission, "admit", without_0a)
    code, summary = _mutated_check(tmp_path, capsys)
    assert code == 1
    assert "C4 disagreement(std.pump, composed.pr-c1-v1, mat-v1)" in summary, summary
    # W3-WO2b: without step 0a's `coverage`, step 0b no longer reads the reactor's
    # `min_components` either: its two single-component rows are admitted and miss as well.
    assert "C4 disagreement(std.conversion_reactor, composed.iapws95-v1, mat-v1)" in summary
    # The mutation's own five miss; the separator's four delegating rows left the admitted set
    # (`limitation` on `flash:PBETA`, W3 rulings §21): 5.
    # X13-UNITS: `std.cstr` and `std.pfr` on the two one-component methods: 9.
    assert "9 admitted cases not VERIFIED" in summary


def _patched_registry(monkeypatch: pytest.MonkeyPatch, kind: str, ident: str, edit: Any) -> None:
    """`coverage_matrix`'s registry as a view of the built-in one in which the one descriptor
    (`kind`, `ident`) has its payload replaced by `edit(payload)` (a mutation `Registry.build`
    might refuse; WO1's finding for M6)."""
    real = cm._builtin_registry()

    def patched(entry: Any) -> Any:
        if entry.kind == kind and entry.id == ident:
            payload = edit(dict(entry.payload))
            return dataclasses.replace(entry, document={**entry.document, "payload": payload})
        return entry

    class _View:
        def descriptors(self, kinds: Any = None) -> tuple[Any, ...]:
            return tuple(patched(e) for e in real.descriptors(kinds))

        def resolve(self, *args: Any, **kwargs: Any) -> Any:
            return patched(real.resolve(*args, **kwargs))

    monkeypatch.setattr(cm, "_builtin_registry", _View)


def _without(name: str) -> Any:
    return lambda payload: {k: v for k, v in payload.items() if k != name}


@pytest.mark.usefixtures("memo")
def test_x10g_m4_a_deleted_max_components_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """C10: `composed.iapws95-v1`'s composition rule (`identity`) admits one record, so its
    payload must declare `max_components: 1`."""
    method = cm._builtin_registry().resolve("property_method", "composed.iapws95-v1")
    assert method.payload["max_components"] == 1
    _patched_registry(monkeypatch, "property_method", method.id, _without("max_components"))
    code, summary = _mutated_check(tmp_path, capsys)
    assert code == 1
    assert "C10 max_components(composed.iapws95-v1): declared None, rule identity gives 1" in (
        summary
    )


def test_x10g_c10_holds_on_the_builtin_methods() -> None:
    methods = cm._builtin_registry().descriptors(("property_method",))
    assert cm.max_components_problems(methods) == []


@pytest.mark.usefixtures("memo")
def test_x10g_m5_a_feed_phase_outside_phase_models_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """MP-1 (a) has no admission step (section 2.2): a unit with `coverage.feed: liquid`
    (std.pump) on a method that models `VAPOR` only (composed.iapws95-v1 with its
    `phase_models` cut to `[VAPOR]`) is predicted `feed_phase_unmodelled` and admitted, so C4
    disagrees."""
    assert (
        cm._builtin_registry().resolve("unit_model", "std.pump").payload["coverage"]["feed"]
        == "liquid"
    )

    def vapour_only(payload: dict[str, Any]) -> dict[str, Any]:
        return {**payload, "phase_models": [{"phase": "VAPOR"}]}

    _patched_registry(monkeypatch, "property_method", "composed.iapws95-v1", vapour_only)
    code, summary = _mutated_check(tmp_path, capsys)
    assert code == 1
    assert (
        "C4 disagreement(std.pump, composed.iapws95-v1, mat-v1): rule (False,"
        " 'feed_phase_unmodelled', None), admission (True, None, None)" in summary
    ), summary


@pytest.mark.usefixtures("memo")
def test_x10g_m6_a_selectable_legacy_method_without_counterpart_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`Registry.build` rejects `selectable: true` on `wilson-ig-v1` (`extension_invalid`), so
    the one descriptor is swapped on a registry view after the build."""
    _patched_registry(
        monkeypatch, "property_method", "wilson-ig-v1", lambda p: {**p, "selectable": True}
    )
    code, summary = _mutated_check(tmp_path, capsys)
    assert code == 1
    assert (
        "C7 limitation std.pump, wilson-ig-v1, mat-v1 (conn:mat-v1) matched by 0 entries" in summary
    )
