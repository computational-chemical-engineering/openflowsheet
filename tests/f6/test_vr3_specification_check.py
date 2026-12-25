"""LINE07-VR-3 (V-1; ADR 0065 Amendment VR, D3 and D4; ruling
`docs/derivations/VR-verification-repairs.md` §4.2): the verifier checks each declared
specification at its declared tolerance. SC-1 to SC-21 of §4.3.

SC-1 to SC-8 call `verify.specification_check.check_specification` on synthetic states; every
expected number is read from `benchmarks/vr/reference.json` (`scripts/vr_reference.py`, exact
rationals, one rounding) and compared bitwise. SC-9 to SC-16, SC-19 and SC-21 run FB-04 (and SC-14,
SC-16 the coverage cases of M3) through `run_v2_compiled` under `F6-compiled-v1` inside
`corpus_identity.pinned_threads()`; a declared-tolerance variant re-certifies the run's evidence
with the declarations edited (`replace(evidence, specifications=...)`), which SC-15 shows is what a
tolerance-only revision edit amounts to. SC-17 and SC-18 are hand-assembled sheet cases (M8: the
route runs no `{derived}` target on this branch).
"""

from __future__ import annotations

import copy
import json
import math
import struct
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tests" / "f4"))

import corpus_identity as gate  # type: ignore[import-not-found]  # noqa: E402
import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402
from sheet_method import evidence as sheet_evidence  # noqa: E402
from sheet_method import ids, pin, solve_from, start  # noqa: E402
from test_f8_v2_route import (  # noqa: E402
    FB04_R0_F5WO2A,
    FB04_R0_VR,
    FB04_R0_VR2,
    FB04_RECONCILIATION_ROW,
)
from test_std_heater import ZERO  # noqa: E402
from test_std_heater_modes import N1, SPEC, mode_sheet, run_t_mode  # noqa: E402
from test_std_heater_modes import _dormant as t_mode_dormant  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.revision_run import run_v2_compiled_session  # noqa: E402
from openflowsheet.compile.structure_v2 import compiler_sha256  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import ClaimedSlot, ClaimedState  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.importers.legacy import available_records  # noqa: E402
from openflowsheet.records.stack import LegacyStore, StoreStack  # noqa: E402
from openflowsheet.records.store import RecordStore  # noqa: E402
from openflowsheet.revision_v2.canonical import content_hash  # noqa: E402
from openflowsheet.run.bundle import read_artifact  # noqa: E402
from openflowsheet.run.identity import r0_projection, r0_sha256  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.specification_check import check_specification  # noqa: E402
from openflowsheet.verify.v2_certificate import Certified, certify  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy  # noqa: E402

REFERENCE: Final = json.loads(
    (ROOT / "benchmarks" / "vr" / "reference.json").read_text(encoding="utf-8")
)
S: Final = "S"
V: Final = "v"
SPEC_ROW: Final = "specification.n_feed"
FEED: Final = "S1@mixed~n[H2O]"
#: The coverage units that declare specifications (M3): `std.decanter`, `std.flash`, `std.heater`.
SPECIFIED_UNITS: Final = ("std.decanter", "std.flash", "std.heater")


def _bits(value: float | None) -> bytes:
    assert value is not None
    return struct.pack("<d", value)


def _declared(
    kind: str,
    unit: str,
    value: float,
    absolute: float,
    *,
    relative: float | None = None,
    scale: float | None = None,
    target: Mapping[str, Any] | None = None,
    role: str = "fixed",
) -> dict[str, Any]:
    tolerance: dict[str, Any] = {"absolute": absolute}
    if relative is not None:
        tolerance["relative"] = relative
    if scale is not None:
        tolerance["scale"] = scale
    return {
        "id": S,
        "target": dict(target or {"variable": V}),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": tolerance,
        "role": role,
        "provenance": "VR-3 SC",
    }


def _at(declaration: Mapping[str, Any], x: float) -> CheckResult:
    return check_specification(declaration, {V: x})


def _judged(check: CheckResult, result: str, value: float, tolerance: float) -> None:
    assert (check.id, check.category, check.scope, check.result) == (
        f"specification.{S}",
        "specification",
        "evaluated",
        result,
    )
    assert _bits(check.value) == _bits(value), (check.value, value)
    assert _bits(check.tolerance) == _bits(tolerance), (check.tolerance, tolerance)


# -- SC-1 to SC-8: the pure function ------------------------------------------------------------

_SC1_VALUES: Final = {"W": 1.0, "kW": 1.0, "degF": 77.0, "degC": 25.0, "psi": 14.7, "%": 50.0}


def test_sc1_absolute_tolerances_convert_as_a_difference_with_one_rounding() -> None:
    for row in REFERENCE["SC-1"]:
        declaration = _declared(row["kind"], row["unit"], _SC1_VALUES[row["unit"]], row["absolute"])
        found = check_specification(declaration, {V: 0.0})
        assert _bits(found.tolerance) == _bits(row["tau"]), row
    assert _bits(REFERENCE["SC-1"][1]["tau"]) != _bits(7e-13 * 1000)
    assert _bits(REFERENCE["SC-1"][2]["tau"]) != _bits(1.8e-9 * 5 / 9)


def test_sc2_an_offset_unit_target_and_its_difference_tolerance() -> None:
    ref = REFERENCE["SC-2"]
    declaration = _declared("temperature", "degC", 25.0, 1e-9)
    passing = _at(declaration, 298.15)
    _judged(passing, "pass", 0.0, ref["tau"])
    assert passing.reason == f"target {ref['t']!r} K"
    assert passing.subject == V
    failing = _at(declaration, 298.150001)
    _judged(failing, "fail", ref["fail"], 1e-09)


def test_sc3_target_and_tolerance_are_unit_invariant() -> None:
    for row in REFERENCE["SC-3"]:
        declaration = _declared("temperature", row["unit"], row["value"], row["absolute"])
        found = _at(declaration, 298.15)
        _judged(found, "pass", 0.0, row["tau"])
        assert _bits(row["t"]) == _bits(298.15)
        assert found.reason == "target 298.15 K"


def test_sc4_relative_with_and_without_a_scale() -> None:
    cases = REFERENCE["SC-4"]
    flows = [_declared("molar_flow", "mol/s", 100.0, 0.0, relative=1e-12, scale=c["scale"])
             for c in cases[:3]]  # fmt: skip
    hot = _declared("temperature", "degC", 25.0, 0.0, relative=1e-12)
    for case, declaration in zip(cases, [*flows, hot], strict=True):
        found = _at(declaration, case["t"])
        _judged(found, "pass", 0.0, case["tau"])
        assert _bits(found.reference) == _bits(case["reference"]), case
    # s = |Fraction(t)|, not D(t) (DECISION VR-3-1): 1.1 K at relative 1e-9 rounds apart.
    exact = REFERENCE["SC-4 Fraction"]
    found = _at(_declared("temperature", "K", exact["t"], 0.0, relative=exact["relative"]), 1.1)
    _judged(found, "pass", 0.0, float.fromhex("0x1.2e5d9e5c45271p-30"))
    d_of_t = float.fromhex("0x1.2e5d9e5c45270p-30")  # what s = D(t) would give
    assert _bits(exact["tau"]) == _bits(found.tolerance) != _bits(d_of_t)
    assert _bits(found.reference) == _bits(exact["reference"]) == _bits(1.1)


def _derived(absolute: float) -> dict[str, Any]:
    return _declared(
        "temperature",
        "K",
        350.0,
        absolute,
        target={"derived": "T", "version": "1.0.0", "stream": "O"},
    )


def test_sc5_a_derived_target_enters_its_first_order_correction() -> None:
    ref = REFERENCE["SC-5"]
    x_input = f"{S}~x[T]"
    state = {x_input: ref["x"]}
    residual = {f"{S}#xform": ref["r"]}

    def jacobian(j: float) -> Any:
        return lambda row, col: j if (row, col) == (f"{S}#xform", x_input) else None

    loose = check_specification(
        _derived(1e-9), state, residual=residual, jacobian=jacobian(ref["J"])
    )
    _judged(loose, "pass", ref["value"], 1e-09)
    assert loose.subject == x_input
    assert _bits(ref["value"]) == _bits(2.0**-30)
    tight = check_specification(
        _derived(ref["tight"]), state, residual=residual, jacobian=jacobian(ref["J"])
    )
    _judged(tight, "fail", ref["value"], 4.656612873077393e-10)
    for j in (0.0, math.nan):
        found = check_specification(_derived(1e-9), state, residual=residual, jacobian=jacobian(j))
        assert (found.result, found.reason) == (
            "unsupported",
            f"specification_derived_degenerate({S})",
        )


def test_sc6_each_refusal_is_a_result() -> None:
    legacy = {"object_type": "connection", "object_id": "S1", "path": "n"}
    bounded = _declared("molar_flow", "mol/s", 1.0, 1e-9)
    del bounded["value"]
    bounded["bounds"] = {"lower": 0.0}
    cases = [
        (_declared("molar_flow", "mol/s", 1.0, 1e-9, role="free"), "form"),
        (bounded, "form"),
        (_declared("molar_flow", "mol/s", 1.0, 1e-9, target=legacy), "form"),
        (_declared("molar_flow", "kPa", 1.0, 1e-9), "unit"),
        (_declared("molar_flow", "kmol/s", 1.0, 1e-9), "unit"),
        (_declared("pressure", "kPa", 1e308, 1e-9), "value"),
        (_declared("heat_rate", "kW", 1.0, 1e308), "tolerance"),
    ]
    for declaration, code in cases:
        found = _at(declaration, 1.0)
        assert (found.result, found.scope, found.category, found.reason) == (
            "unsupported",
            "unsupported",
            "specification",
            f"specification_{code}_unsupported({S})",
        ), declaration
    absent = check_specification(_declared("molar_flow", "mol/s", 1.0, 1e-9), {})
    assert (absent.result, absent.reason) == ("unsupported", f"specification_target_absent({S})")
    unavailable = check_specification(_derived(1e-9), {f"{S}~x[T]": 350.0}, residual={})
    assert unavailable.reason == f"specification_derived_unavailable({S})"


def test_sc7_a_zero_target_is_evaluated_not_dormant() -> None:
    ref = REFERENCE["SC-7"]
    declaration = _declared("molar_flow", "mol/s", 0.0, 1e-9)
    _judged(_at(declaration, 0.0), "pass", 0.0, 1e-09)
    _judged(_at(declaration, -0.0), "pass", 0.0, 1e-09)  # signed zero normalised to +0.0
    _judged(_at(declaration, 2e-9), "fail", ref["fail"], 1e-09)


def test_sc8_the_sign_is_actual_minus_target() -> None:
    ref = REFERENCE["SC-8"]
    declaration = _declared("molar_flow", "mol/s", 100.0, 1e-9)
    _judged(_at(declaration, 100.0 + 2.0**-40), "pass", ref["up"], 1e-09)
    _judged(_at(declaration, 100.0 - 2.0**-40), "pass", ref["down"], 1e-09)
    assert _bits(ref["up"]) == _bits(9.094947017729282e-13) == _bits(-ref["down"])


# -- SC-9 to SC-16, SC-19: FB-04 through the route ----------------------------------------------


def _fb04_revision(value: float = 100.0, tolerance: Mapping[str, Any] | None = None) -> Any:
    document: dict[str, Any] = json.loads(
        (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
    )
    (spec,) = document["specifications"]
    if value != 100.0:
        spec["value"] = value
    if tolerance is not None:
        spec["tolerance"] = dict(tolerance)
    return document


def _run(document: Mapping[str, Any]) -> Any:
    with gate.pinned_threads():
        found = route.run_v2_compiled(document, stack(), F6_COMPILED_V1)
    assert found.result.outcome == "CONVERGED", found.result.message
    return found


@pytest.fixture(scope="module")
def fb04() -> Any:
    return _run(_fb04_revision())


@pytest.fixture(scope="module")
def perturbed(fb04: Any) -> tuple[float, ...]:
    """The review's state: `x` of a second solve at `value = 100.0 + 1e-10` (M2)."""
    other = _run(_fb04_revision(REFERENCE["M2"]["perturbed"]))
    at = dict(zip(other.evidence.variable_ids, other.evidence.x, strict=True))
    assert _bits(at[FEED] - 100.0) == _bits(REFERENCE["M2"]["e_star"])  # M3: the pin is bitwise
    return tuple(other.evidence.x)


def _recertified(run: Any, x: Sequence[float], tolerance: Mapping[str, Any]) -> Certified:
    """The original revision's verifier with `tolerance` declared, at the state `x`."""
    (spec,) = copy.deepcopy(list(run.evidence.specifications))
    spec["tolerance"] = dict(tolerance)
    return certify(replace(run.evidence, x=tuple(x), specifications=[spec]))


def _checks(found: Certified) -> dict[str, CheckResult]:
    return {check.id: check for check in found.certificate.checks}


def _failing(found: Certified) -> set[str]:
    return {check.id for check in found.certificate.checks if check.result == "fail"}


def test_sc9_the_tight_control_fails_on_the_named_specification_alone(
    fb04: Any, perturbed: tuple[float, ...]
) -> None:
    found = _recertified(fb04, perturbed, {"absolute": 1e-12})
    checks = _checks(found)
    e_star = REFERENCE["M2"]["e_star"]
    status = found.certificate.verification_status
    print(f"\nSC-9: e* = {checks[SPEC_ROW].value!r} at 1e-12: {status}")
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {SPEC_ROW}
    assert _bits(checks[SPEC_ROW].value) == _bits(e_star)
    assert _bits(checks[SPEC_ROW].tolerance) == _bits(1e-12)
    policy = checks["residual.n_feed#spec"]
    assert (policy.result, policy.tolerance) == ("pass", 1e-09)
    assert _bits(policy.value) == _bits(e_star)


def test_sc10_the_loose_control_verifies_near_threshold(
    fb04: Any, perturbed: tuple[float, ...]
) -> None:
    found = _recertified(fb04, perturbed, {"absolute": 1e-9})
    check = _checks(found)[SPEC_ROW]
    assert found.certificate.verification_status == "VERIFIED"
    assert (check.result, check.near_threshold) == ("pass", True)
    assert 1e-10 < check.value <= 1e-8  # type: ignore[operator]
    flagged = [
        lim for lim in found.certificate.limitations
        if lim.kind == "near_threshold" and lim.detail.get("check") == SPEC_ROW
    ]  # fmt: skip
    assert len(flagged) == 1


def test_sc11_boundary_equality_on_both_sides(fb04: Any, perturbed: tuple[float, ...]) -> None:
    e_star, below = REFERENCE["M2"]["e_star"], REFERENCE["M2"]["e_star_below"]
    at = _checks(_recertified(fb04, perturbed, {"absolute": e_star}))[SPEC_ROW]
    assert at.result == "pass"
    assert _bits(at.tolerance) == _bits(at.value) == _bits(e_star)
    found = _recertified(fb04, perturbed, {"absolute": below})
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {SPEC_ROW}


def test_sc12_relative_with_and_without_scale_on_a_real_run(
    fb04: Any, perturbed: tuple[float, ...]
) -> None:
    ref = REFERENCE["SC-9-12"]
    plain = _recertified(fb04, perturbed, {"absolute": 0.0, "relative": 1e-12})
    assert plain.certificate.verification_status == "FAILED"
    assert _failing(plain) == {SPEC_ROW}
    check = _checks(plain)[SPEC_ROW]
    assert (_bits(check.tolerance), _bits(check.reference)) == (
        _bits(ref["relative"]),
        _bits(100.0),
    )
    scaled = _recertified(fb04, perturbed, {"absolute": 0.0, "relative": 1e-12, "scale": 101})
    assert scaled.certificate.verification_status == "VERIFIED"
    check = _checks(scaled)[SPEC_ROW]
    assert (_bits(check.tolerance), _bits(check.reference)) == (
        _bits(ref["relative_scale_101"]),
        _bits(101.0),
    )


def test_sc13_the_zero_target_is_evaluated() -> None:
    found = _run(_fb04_revision(0.0))
    check = _checks(found.certified)[SPEC_ROW]
    assert found.certificate.verification_status == "VERIFIED"
    assert (check.result, check.scope) == ("pass", "evaluated")
    assert (_bits(check.value), _bits(check.tolerance)) == (_bits(0.0), _bits(1e-09))


def _coverage_cases() -> Iterator[tuple[str, dict[str, Any]]]:
    """The admitted coverage cases of `SPECIFIED_UNITS` (M3's 13), as `coverage_matrix` builds
    them."""
    registry = cm._builtin_registry()  # noqa: SLF001
    bases = cm.load_bases()
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    for row in cm.verdict_rows(registry):
        if not row["admitted"] or row["unit"] not in SPECIFIED_UNITS:
            continue
        unit = units[(row["unit"], row["unit_version"])]
        method = methods[(row["method"], row["method_version"])]
        yield f"{unit.id}@{method.id}", cm.case_revision(unit, method, bases[method.id])


def _coverage_run(document: Mapping[str, Any]) -> Any:
    with gate.pinned_threads():
        found = route.run_v2_compiled(document, cm._store(), F6_COMPILED_V1)  # noqa: SLF001
    assert found.result.outcome == "CONVERGED", found.result.message
    return found


def test_sc14_a_unit_conversion_on_a_real_run() -> None:
    (document,) = [d for case, d in _coverage_cases() if case == "std.heater@composed.iapws95-v1"]
    twin = copy.deepcopy(document)
    (spec,) = [s for s in twin["specifications"] if s["kind"] == "heat_rate"]
    assert (spec["unit"], spec["value"]) == ("W", 1000.0)
    spec.update(unit="kW", value=1.0, tolerance={"absolute": 7e-13})
    watt, kilowatt = _coverage_run(document), _coverage_run(twin)
    for name in ("model_version", "constants_sha256"):
        assert getattr(watt.evidence, name) == getattr(kilowatt.evidence, name)
    assert [_bits(v) for v in watt.evidence.x] == [_bits(v) for v in kilowatt.evidence.x]
    check = _checks(kilowatt.certified)[f"specification.{spec['id']}"]
    assert check.result == "pass"
    assert (_bits(check.tolerance), _bits(check.value)) == (
        _bits(REFERENCE["SC-14"]["tau"]),
        _bits(0.0),
    )
    assert check.reason == "target 1000.0 W"
    assert kilowatt.certificate.verification_status == "VERIFIED"


def _documents(found: Certified) -> list[dict[str, Any]]:
    return [check.as_document() for check in found.certificate.checks]


def test_sc15_a_tolerance_only_edit_moves_the_revision_and_nothing_upstream(fb04: Any) -> None:
    tight_revision = _fb04_revision(tolerance={"absolute": 1e-12})
    compiler = compiler_sha256()
    tight = _run(tight_revision)
    assert compiler_sha256() == compiler
    a, b = fb04.evidence, tight.evidence
    for name in ("model_version", "constants_sha256"):
        assert getattr(a, name) == getattr(b, name)
    for name in ("row_nominal", "column_nominal", "row_tolerance"):
        found, other = getattr(a, name), getattr(b, name)
        assert list(found) == list(other)
        assert [_bits(found[k]) for k in found] == [_bits(other[k]) for k in other]
    assert fb04.result.attempts == tight.result.attempts
    assert [_bits(v) for v in a.x] == [_bits(v) for v in b.x]
    assert content_hash(_fb04_revision()) != content_hash(tight_revision)
    loose_docs, tight_docs = _documents(fb04.certified), _documents(tight.certified)
    differing = [
        (x["id"], sorted(k for k in x if x[k] != y[k]))
        for x, y in zip(loose_docs, tight_docs, strict=True)
        if x != y
    ]
    assert differing == [(SPEC_ROW, ["tolerance"])]
    assert fb04.certificate.verification_status == tight.certificate.verification_status
    assert fb04.certificate.verification_status == "VERIFIED"


def _pins_agree(found: Certified) -> int:
    checks = _checks(found)
    count = 0
    for check in found.certificate.checks:
        if not check.id.startswith("specification.") or check.scope != "evaluated":
            continue
        sid = check.id.removeprefix("specification.")
        policy = checks[f"residual.{sid}#spec"]
        assert _bits(check.value) == _bits(policy.value) == _bits(0.0), check.id
        count += 1
    return count


def test_sc16_every_variable_pin_is_the_declared_target_bitwise(fb04: Any) -> None:
    require_coolprop()  # the cases include composed.coolprop-heos-v1
    pins = {"FB-04": _pins_agree(fb04.certified)}
    for case, document in _coverage_cases():
        found = _coverage_run(document)
        assert found.certificate.verification_status == "VERIFIED", case
        pins[case] = _pins_agree(found.certified)
    print(f"\nSC-16: {sum(pins.values())} pins in {len(pins)} cases bitwise: {pins}")
    assert len(pins) == 14
    assert pins["FB-04"] == 1
    assert sum(pins.values()) == 1 + 13 + 29


def test_sc19_a_forgotten_declaration_is_unsupported(fb04: Any) -> None:
    found = certify(replace(fb04.evidence, specifications=()))
    check = _checks(found)[SPEC_ROW]
    assert (check.result, check.reason, check.subject) == (
        "unsupported",
        "specification_declaration_missing(n_feed)",
        "n_feed#spec",
    )
    assert found.certificate.verification_status == "UNVERIFIED"


# -- SC-17, SC-18: hand-assembled T-mode heaters (M8) -------------------------------------------


def test_sc17_a_dormant_derived_specification_is_not_applicable() -> None:
    sheet, problem, result = t_mode_dormant()
    found = certify(sheet_evidence(sheet, problem, result))
    check = _checks(found)[f"specification.{SPEC}"]
    assert (check.result, check.scope, check.reason) == (
        "not_applicable",
        "not_applicable",
        "ZERO_FLOW",
    )
    assert found.certificate.verification_status == "VERIFIED"


def test_sc17_each_dormancy_rule_alone_leaves_not_applicable() -> None:
    """VR review finding 1: §4.2's two dormancy rules, each true with the other false. (a) The
    verifier's forms swap `<S>#spec` (a variable target) or `<S>#xform` (a derived one); (b) the
    derived target's `<S>#xp` point is dormant. A variable target's `asleep` never applies."""
    na = ("not_applicable", "not_applicable", "ZERO_FLOW")
    x_input = f"{S}~x[T]"

    def derived(swapped: frozenset[str], asleep: frozenset[str]) -> CheckResult:
        """A derived target that evaluates to `pass` when neither rule holds."""
        return check_specification(
            _derived(1e-9),
            {x_input: 350.0},
            swapped=swapped,
            asleep=asleep,
            residual={f"{S}#xform": 0.0},
            jacobian=lambda row, col: 1.0 if (row, col) == (f"{S}#xform", x_input) else None,
        )

    variable = _declared("molar_flow", "mol/s", 1.0, 1e-9)
    none: frozenset[str] = frozenset()
    assert derived(none, none).result == "pass"
    for found in (
        check_specification(variable, {V: 2.0}, swapped=frozenset({f"{S}#spec"})),
        derived(frozenset({f"{S}#xform"}), none),
        derived(none, frozenset({f"{S}#xp"})),
    ):
        assert (found.result, found.scope, found.reason) == na, found
    awake = check_specification(variable, {V: 2.0}, asleep=frozenset({f"{S}#xp"}))
    assert (awake.result, awake.scope) == ("fail", "evaluated")


def test_sc17_a_swapped_variable_pin_on_a_dormant_heater_certifies() -> None:
    """Sheet C5 on a variable target (rule (a) alone, through the certificate): a dormant
    heater whose outlet ĥ is pinned at 5e5 J/kg. `heater_dormant` swaps `<S>#spec` for ĥ_O's
    label (ĥ_O = ĥ_I), so the pin is `not_applicable(ZERO_FLOW)`, never tested; were it tested it
    would fail by about 8e5 J/kg."""
    sheet = mode_sheet(ZERO, "T", 350.0)
    o = ids(sheet.connections["O"])
    sheet.specifications[-1] = pin(o["h"], "specific_enthalpy", 5.0e5)
    sid = sheet.specifications[-1].id
    problem = sheet.problem()
    i = ids(problem.topology.layouts["I"])
    h_in = next(p.value for p in sheet.specifications if p.target == i["h"])
    values = {
        **dict.fromkeys(i["n"], 0.0), i["h"]: h_in, i["P"]: 1.0e5,
        **dict.fromkeys(o["n"], 0.0), o["h"]: 0.0, o["P"]: 1.0e5,
    }  # fmt: skip
    result = solve_from(problem, start(problem, values))
    assert result.outcome == "CONVERGED", result.message
    (label,) = problem.compiled.labels[("heater", "heater_dormant")]
    assert (label.swapped, label.report) == (f"{sid}#spec", ("not_applicable", "zero_flow"))
    found = certify(sheet_evidence(sheet, problem, result))
    check = _checks(found)[f"specification.{sid}"]
    assert (check.result, check.scope, check.reason) == ("not_applicable",) * 2 + ("ZERO_FLOW",)
    assert found.certificate.verification_status == "VERIFIED"


def _fresh_xform(given: Any) -> tuple[float, float]:
    """`r` of `<S>#xform` and its Jacobian entry in `<S>~x[T]` on a fresh compile at `given.x`."""
    built = given.fresh_material()
    fresh = given.fresh_compile(built)
    at = dict(zip(given.variable_ids, given.x, strict=True))
    for point in fresh.compiled.points:
        # opened as the verifier's check (2) opens them: on the solver's claim at `x` (ADR 0081
        # D1, D2, `open_claimed`; re-taken on wp/STAB1, before VS1 an unrestricted open at `x`),
        # a dormant point by `open`
        spec, variables = given.points[point]
        values = tuple(at[v] for v in variables)
        count = len(values) - 2
        if all(value == 0.0 for value in values[:count]):
            built[0].open(point, values)
            continue
        found = given.solver_model.evaluate(point, values)
        roots = found.roots or (None,) * len(found.phase_amounts)
        claim = ClaimedState(
            tuple(given.solver_model.signature(point)),
            found.temperature,
            values[count + [name for name, _ in spec].index("P")],
            tuple(
                ClaimedSlot(model, root, tuple(n))
                for model, root, n in zip(
                    found.phase_models, roots, found.phase_amounts, strict=True
                )
            ),
        )
        built[0].open_claimed(point, values, claim)
    meta = fresh.backend.metadata
    context = EvaluationContext(meta.model_version, meta.constants_sha256)
    x = np.array(given.x, dtype=np.float64)
    residual = fresh.backend.residual(x, context)
    assert residual.values is not None, residual.status
    r = dict(zip(residual.equation_ids, residual.values, strict=True))[f"{SPEC}#xform"]
    jac = fresh.backend.jacobian(x, context)
    dense = np.zeros((len(jac.row_ids), len(jac.col_ids)))
    for col in range(len(jac.col_ids)):
        for k in range(jac.indptr[col], jac.indptr[col + 1]):
            dense[jac.indices[k], col] = jac.data[k]
    j = dense[list(jac.row_ids).index(f"{SPEC}#xform"), list(jac.col_ids).index(f"{SPEC}~x[T]")]
    return float(r), float(j)


def test_sc18_the_correction_cancels_a_moved_solver_variable(capsys: Any) -> None:
    sheet, problem, result = run_t_mode(N1, 350.0)
    assert result.outcome == "CONVERGED", result.message
    given = sheet_evidence(sheet, problem, result)
    x_input = f"{SPEC}~x[T]"
    at = dict(zip(given.variable_ids, given.x, strict=True))
    check = _checks(certify(given))[f"specification.{SPEC}"]
    r, j = _fresh_xform(given)
    assert check.result == "pass"
    assert _bits(check.value) == _bits((at[x_input] - 350.0) - r / j)
    index = given.variable_ids.index(x_input)
    moved = list(given.x)
    # inside `REMAINDER_BOUND` (1e-6 K; F6 review M1): a larger one is not taken out
    moved[index] += 5e-7
    shifted = replace(given, x=tuple(moved))
    checks = _checks(certify(shifted))
    policy, spec = checks[f"residual.{SPEC}#spec"], checks[f"specification.{SPEC}"]
    r2, j2 = _fresh_xform(shifted)
    with capsys.disabled():
        print(
            f"\nSC-18: flowing {check.value!r} K (r {r!r} W, J {j!r} W/K); x[T] + 5e-7 K: "
            f"spec row {policy.value!r}, specification {spec.value!r} K (r {r2!r}, J {j2!r})"
        )
    assert policy.result == "fail"
    assert abs(policy.value - 5e-7) < 1e-12  # type: ignore[operator]
    assert spec.result == "pass"
    assert abs(spec.value) <= 1e-11  # type: ignore[arg-type]
    assert _bits(spec.value) == _bits((moved[index] - 350.0) - r2 / j2)


# -- SC-20, SC-21: the corpus and FB-04's bundle ------------------------------------------------


def test_sc20_the_coverage_matrix_and_f0_hold() -> None:
    """§8's expected effect: run as their own gates (`scripts/coverage_matrix.py --check`,
    `scripts/corpus_identity.py --check`), recorded in `docs/VR_DECISIONS.md` ## VR-3; here the
    committed table still says 50 `VERIFIED`, 53 with W3-WO2b's three reactor cases, 54 with
    W3-WO3b's separator on `cubic.pr-v1` (its four delegating rows `limitation` on `flash:PBETA`,
    W3 rulings §21), 56 with F6GAP's separator rows on `composed.iapws95-v1` and
    `composed.coolprop-heos-v1` (F6GAP rulings §2.5, G1.11)."""
    table = json.loads(cm.TABLE.read_text("utf-8"))
    statuses = [(row.get("case") or {}).get("status") for row in table["rows"]]
    # X13-UNITS: the two equilibrium reactors on `cubic.pr-v1`: 58; `std.cstr` and
    # `std.pfr` on three methods: 64
    assert statuses.count("VERIFIED") == 64


def test_sc21_fb04_r0_moves_only_by_the_new_rows(tmp_path: Path) -> None:
    bundle = tmp_path / "bundle"
    with gate.pinned_threads():
        manifest = run_v2_compiled_session(
            _fb04_revision(),
            bundle,
            run_id="sl18b-fb04",
            store=StoreStack(RecordStore.in_memory(), LegacyStore(available_records)),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
    assert manifest.artifact_r0_sha256 == FB04_R0_VR
    written = {
        name: read_artifact(bundle, name) for name in manifest.artifacts if name.endswith(".json")
    }
    assert r0_sha256(r0_projection(written)) == FB04_R0_VR
    certificate = written["solution-certificate.json"]
    rows = [c for c in certificate["checks"] if c["id"].startswith("specification.")]
    assert [(c["id"], c["result"], c["value"], c["tolerance"]) for c in rows] == [
        (SPEC_ROW, "pass", 0.0, 1e-09)
    ]
    certificate["checks"] = [c for c in certificate["checks"] if c not in rows]
    assert r0_sha256(r0_projection(written)) == FB04_R0_VR2
    certificate["checks"] = [c for c in certificate["checks"] if c["id"] != FB04_RECONCILIATION_ROW]
    assert r0_sha256(r0_projection(written)) == FB04_R0_F5WO2A
