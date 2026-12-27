"""X11-WO1: the fit core (`openflowsheet.records.fit`) against the X11 registration
(`docs/derivations/X11-registration.md` 1.3, 3, 5, 6, 7) and its reference values
(`benchmarks/x11/reference.json`, the tables in `benchmarks/x11/tables/`).

Assertions at library level: X11.F1 to F4, F6, F7 and X11.R1 to R3, R5; coefficients, residual
statistics and `validity_T` bitwise, texts and SHAs byte-exact (registration 5). Timings (12, row
1; L07-SPEC1 section 5): each registered fit <= 50 ms and R6's 10001-point refusal <= 1 s on every
machine class; a 10000-point fit <= 2 s on `ref-x86-64` only; t(10000)/t(1000) <= 30 on every class.
"""

from __future__ import annotations

import copy
import hashlib
import json
import random
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import pytest
from conftest import TERMINAL_REPORT

import benchmarks.t06.ensemble as ensemble
from openflowsheet import __version__
from openflowsheet.records import fit
from openflowsheet.records.identity import identify
from openflowsheet.records.importers import legacy
from openflowsheet.records.model import RecordOutcome
from openflowsheet.registry.tokens import Coded

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads(
    (REPO_ROOT / "benchmarks" / "x11" / "reference.json").read_text(encoding="utf-8")
)
CASES: Final[Mapping[str, Any]] = REFERENCE["cases"]
REFUSALS: Final[Mapping[str, Any]] = REFERENCE["refusals"]
SEIDER: Final = tuple(sorted(case for case in CASES if case.startswith("seider-")))
SOURCE: Final = {"id": "x11-test", "version": "1", "citation": "X11 registration, section 2"}
#: Registration 12, row 1: the acceptance timings, seconds.
FIT_BUDGET: Final = 0.050
REFUSAL_BUDGET: Final = 1.0
#: A reference-host bound, its margin being below 10x (L07-SPEC1 X11-R1, R2).
LARGE_FIT_BUDGET: Final = 2.0
#: X11-R3: t(10000)/t(1000), on every machine class; 9.6 measured, a quadratic fit gives about 100.
SCALING_LIMIT: Final = 30.0


def _table(case: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads(
        (REPO_ROOT / CASES[case]["file"]).read_text(encoding="utf-8")
    )
    return loaded


def _decimals(rounding: Mapping[str, int] | None) -> int | None:
    return None if rounding is None else rounding["decimals"]


def _base(*, with_cp: bool = False) -> dict[str, Any]:
    """A synthetic component's identity projection, with or without an `ideal_gas_cp` entry."""
    provenance = {"origin": ["synthetic"], "derivation": "direct", "source": "base"}
    document: dict[str, Any] = {
        "record_format": "openflowsheet-record-v2",
        "record_type": "component",
        "type_version": "1.0.0",
        "id": "X11BASE",
        "name": "X11 synthetic base",
        "sources": {"base": {"version": "1", "citation": "synthetic"}},
        "synthetic": True,
        "amount_basis": "mol",
        "charge": 0,
        "elemental_verification": "NOT_APPLICABLE",
        "molar_mass": {
            "value": 0.05,
            "unit": "kg/mol",
            "kind": "molar_mass",
            "provenance": provenance,
        },
        "entries": [
            {
                "property": "critical_temperature",
                "form": "constant",
                "value": 500.0,
                "unit": "K",
                "kind": "temperature",
                "provenance": provenance,
            }
        ],
    }
    if with_cp:
        document["entries"].append(
            {
                "property": "ideal_gas_cp",
                "phase": "ig",
                "form": "cp_ig_poly4_theta",
                "coefficients": {"b0": 4.0, "b1": 0.0, "b2": 0.0, "b3": 0.0, "b4": 0.0},
                "validity": {"T": [300.0, 600.0]},
                "provenance": provenance,
            }
        )
    outcome = identify(document)
    assert not outcome.errors, outcome.errors
    return dict(outcome.record)


def _request(table: Any, **members: Any) -> dict[str, Any]:
    request = {
        "property": "ideal_gas_cp",
        "form": "cp_ig_poly4_theta",
        "table": table,
        "origin": ["measured"],
        "source": SOURCE,
        "rounding": {"decimals": 6},
    }
    return {**request, **members}


def _entry(outcome: RecordOutcome) -> Mapping[str, Any]:
    assert not outcome.errors, outcome.errors
    found: list[Mapping[str, Any]] = [
        item for item in outcome.record["entries"] if item["property"] == "ideal_gas_cp"
    ]
    (entry,) = found
    return entry


def _refused(outcome: RecordOutcome) -> Coded:
    assert outcome.record == {} and outcome.record_sha256 is None
    (refusal,) = outcome.errors
    return refusal


def _best_time(call: Any, repeats: int = 3) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        call()
        best = min(best, time.perf_counter() - start)
    return best


# -- X11.F1 to F3: the fits ------------------------------------------------------------------------


def test_x11_f1_s1_known_answer() -> None:
    truth = {
        name: float(value)
        for name, value in zip(fit.COEFFICIENTS, REFERENCE["s1_truth"], strict=True)
    }
    assert truth == {"b0": 3.5, "b1": -1.25, "b2": 2.0, "b3": 0.75, "b4": -0.5}
    base = _base()
    rounded = _entry(fit.fit_record(base, _request(_table("s1-exact"))))
    assert rounded["coefficients"] == truth
    unrounded = _entry(fit.fit_record(base, _request(_table("s1-exact"), rounding=None)))
    assert unrounded["coefficients"] == CASES["s1-exact"]["fits"]["none"]["coefficients"]
    assert unrounded["coefficients"] != truth


FITS: Final = [(case, key) for case in CASES for key in CASES[case]["fits"]]


@pytest.mark.parametrize(("case", "key"), FITS)
def test_x11_f2_every_registered_fit_is_bitwise(case: str, key: str) -> None:
    expected = CASES[case]["fits"][key]
    decimals = _decimals(expected["rounding"])
    normalized = fit.normalized_table(_table(case))
    entry = fit.fitted_entry(normalized, decimals=decimals, origin=["measured"], source_id="s")
    points = normalized["points"]
    residuals = fit.residual_statistics(points, list(entry["coefficients"].values()))
    assert entry["coefficients"] == expected["coefficients"]
    assert residuals == expected["residuals"]
    assert entry["validity"] == {"T": expected["validity_T"]}
    assert entry["provenance"]["transformation"] == expected["transformation"]
    assert json.loads(expected["transformation"])["n_points"] == CASES[case]["n_points"]
    # Through the record build: the same members after D2 (the entry as stored).
    written = _entry(fit.fit_record(_base(), _request(_table(case), rounding=expected["rounding"])))
    assert written["coefficients"] == expected["coefficients"]
    assert written["validity"] == {"T": expected["validity_T"]}
    assert written["provenance"]["transformation"] == expected["transformation"]
    elapsed = _best_time(
        lambda: fit.fitted_entry(normalized, decimals=decimals, origin=["measured"], source_id="s")
    )
    print(f"X11 fit {case} {key}: {elapsed * 1e3:.2f} ms")
    assert elapsed <= FIT_BUDGET


@pytest.mark.parametrize("case", SEIDER)
def test_x11_f3_seider_equals_w3(case: str) -> None:
    w3 = REFERENCE["seider"][case.removeprefix("seider-")]
    entry = _entry(fit.fit_record(_base(), _request(_table(case))))
    assert list(entry["coefficients"].values()) == [float(value) for value in w3["w3_b"]]
    residuals = json.loads(entry["provenance"]["transformation"])["residuals"]
    assert float(f"{residuals['max_rel']:.2e}") == float(w3["w3_max_rel"])


# -- X11.F4: table identity ------------------------------------------------------------------------


def _permuted(table: Mapping[str, Any], step: int) -> dict[str, Any]:
    points = table["points"]
    n = len(points)
    return {**table, "points": [points[(step * i) % n] for i in range(n)]}


@pytest.mark.parametrize("case", sorted(CASES))
def test_x11_f4_table_identity(case: str) -> None:
    path = REPO_ROOT / CASES[case]["file"]
    expected = CASES[case]["table_sha256"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    table = _table(case)
    assert fit.table_sha256(fit.normalized_table(table)) == expected
    base = _base()
    reference = fit.fit_record(base, _request(table))
    assert reference.record_sha256 is not None
    reversed_table = {**table, "points": table["points"][::-1]}
    for variant in (reversed_table, _permuted(table, 7)):
        assert variant["points"] != table["points"]
        assert fit.table_sha256(fit.normalized_table(variant)) == expected
        outcome = fit.fit_record(base, _request(variant))
        assert _entry(outcome)["coefficients"] == _entry(reference)["coefficients"]
        assert outcome.record_sha256 == reference.record_sha256


# -- X11.F6, F7: the written entry and record ------------------------------------------------------


@pytest.mark.parametrize("with_cp", [False, True])
def test_x11_f6_the_written_entry(with_cp: bool) -> None:
    base = _base(with_cp=with_cp)
    outcome = fit.fit_record(base, _request(_table("s2-perturbed")))
    expected = CASES["s2-perturbed"]["fits"]["decimal6"]
    entry = _entry(outcome)
    assert outcome.record_sha256 is not None
    assert {name: entry[name] for name in ("property", "phase", "form")} == {
        "property": "ideal_gas_cp",
        "phase": "ig",
        "form": "cp_ig_poly4_theta",
    }
    assert entry["coefficients"] == expected["coefficients"]
    assert entry["validity"] == {"T": expected["validity_T"]}
    # `null` members are absent after D2 (one empty spelling): uncertainty, meaning, note, path.
    assert not {"uncertainty", "meaning", "note"} & set(entry)
    provenance = entry["provenance"]
    assert provenance["origin"] == ["measured"]
    assert provenance["derivation"] == "fitted"
    assert provenance["source"] == SOURCE["id"]
    sha = CASES["s2-perturbed"]["table_sha256"]
    assert [
        (item["scheme"], item["sha256"], item.get("path")) for item in provenance["inputs"]
    ] == [("file", sha, None)]
    assert provenance["transformation"] == expected["transformation"]
    assert not [found for found in outcome.findings if found.code == "fit_inputs_unhashed"]
    record = outcome.record
    added = {
        ident: entry for ident, entry in record["sources"].items() if ident not in base["sources"]
    }
    assert added == {SOURCE["id"]: {"version": "1", "citation": SOURCE["citation"]}}
    assert {ident: record["sources"][ident] for ident in base["sources"]} == base["sources"]
    others = [item for item in record["entries"] if item["property"] != "ideal_gas_cp"]
    assert others == [item for item in base["entries"] if item["property"] != "ideal_gas_cp"]
    assert len(record["entries"]) == len(others) + 1
    rest = {name for name in base if name not in ("entries", "sources")}
    assert {name: record[name] for name in rest} == {name: base[name] for name in rest}
    assert set(record) == set(base) | {"entries"}
    assert outcome.volatile == {"adapter_version": __version__}


def test_x11_f6_the_base_is_not_changed() -> None:
    base = _base(with_cp=True)
    before = copy.deepcopy(base)
    fit.fit_record(base, _request(_table("s2-perturbed")))
    assert base == before


def test_x11_f7_an_estimated_table_gives_an_estimated_entry() -> None:
    outcome = fit.fit_record(_base(), _request(_table("s2-perturbed"), origin=["estimated"]))
    provenance = _entry(outcome)["provenance"]
    assert (provenance["origin"], provenance["derivation"]) == (["estimated"], "fitted")


# -- X11.R1 to R3, R5: refusals --------------------------------------------------------------------


def _reference_refusal(name: str) -> Coded:
    return Coded(REFUSALS[name]["code"], REFUSALS[name]["params"])


def test_x11_r1_too_few_distinct_temperatures() -> None:
    table = {**_table("s1-exact"), "points": REFUSALS["R1"]["points"]}
    assert _refused(fit.fit_record(_base(), _request(table))) == _reference_refusal("R1")


def test_x11_r2_unsupported_form_before_any_table_check() -> None:
    for table in (_table("s1-exact"), {"table_format": "other"}):
        request = _request(table, property="vapour_pressure", form="ln_psat_abcd_theta")
        assert _refused(fit.fit_record(_base(), request)) == _reference_refusal("R2")


def _s1_with(change: Any) -> dict[str, Any]:
    table = copy.deepcopy(_table("s1-exact"))
    change(table)
    return table


def _large_points(n: int) -> list[list[float]]:
    truth = [float(value) for value in REFERENCE["s1_truth"]]
    points = []
    for i in range(n):
        temperature = 200 + 0.08 * i
        theta = temperature / 1000
        points.append(
            [temperature, 8.31446261815324 * sum(b * theta**k for k, b in enumerate(truth))]
        )
    return points


R3_TABLES: Final = {
    "R3": lambda table: table["points"][2].__setitem__(1, 0),
    "R4": lambda table: table["result"].__setitem__("unit", "J/(kg K)"),
    "R5": lambda table: table["points"][0].__setitem__(0, 0),
    "R6": lambda table: table.__setitem__("points", _large_points(10001)),
}


@pytest.mark.parametrize("name", sorted(R3_TABLES))
def test_x11_r3_invalid_tables(name: str) -> None:
    table = _s1_with(R3_TABLES[name])
    start = time.perf_counter()
    outcome = fit.fit_record(_base(), _request(table))
    elapsed = time.perf_counter() - start
    assert _refused(outcome) == _reference_refusal(name)
    if name == "R6":
        print(f"X11 R6 refusal: {elapsed * 1e3:.2f} ms")
        assert elapsed <= REFUSAL_BUDGET


def test_x11_r3_the_pointer_is_into_the_submitted_table() -> None:
    table = _table("s1-exact")
    table["points"] = table["points"][::-1]
    table["points"][2][1] = 0
    assert _refused(fit.fit_record(_base(), _request(table))) == fit.table_invalid("/points/2/1")


@pytest.mark.parametrize(
    ("change", "at"),
    [
        (lambda table: table.pop("table_format"), "/table_format"),
        (lambda table: table.__setitem__("variable", "T"), "/variable"),
        (lambda table: table["variable"].__setitem__("extra", 1), "/variable/extra"),
        (lambda table: table.__setitem__("extra", 1), "/extra"),
        (lambda table: table.__setitem__("points", []), "/points"),
        (lambda table: table["points"].__setitem__(3, 300.0), "/points/3"),
        (lambda table: table["points"][3].append(1.0), "/points/3/2"),
        (lambda table: table["points"][3].pop(), "/points/3/1"),
        (lambda table: table["points"][4].__setitem__(0, True), "/points/4/0"),
        (lambda table: table["points"][4].__setitem__(1, float("inf")), "/points/4/1"),
        (lambda table: table["points"][4].__setitem__(1, 2**53 + 1), "/points/4/1"),
        (lambda table: table["points"][4].__setitem__(0, -300.0), "/points/4/0"),
        # The order: the format's members before the points, a point's T before its c_p, the
        # points before a member the format does not define.
        (lambda table: (table.pop("table_format"), table["points"].clear()), "/table_format"),
        (
            lambda table: (table["points"][5].__setitem__(1, 0), table.__setitem__("x", 1)),
            "/points/5/1",
        ),
        (
            lambda table: (
                table["points"][6].__setitem__(1, 0),
                table["points"][6].__setitem__(0, 0),
            ),
            "/points/6/0",
        ),
    ],
)
def test_x11_table_defects_and_their_order(change: Any, at: str) -> None:
    assert fit.table_defect(_s1_with(change)) == at
    assert fit.table_defect([]) == ""


def test_x11_r5_a_legacy_base_is_reserved() -> None:
    (ethylene,) = [
        record
        for record in legacy.available_records()
        if record["id"] == "Ethylene" and record["legacy"]["profile"] == "s07"
    ]
    outcome = fit.fit_record(ethylene, _request(_table("s2-perturbed")))
    assert _refused(outcome) == Coded("reserved_namespace", {"namespace": "legacy"})


# -- request checks (reported as `invalid_request` by the operation, WO2) --------------------------


@pytest.mark.parametrize(
    ("members", "at"),
    [
        ({"property": "vapour_pressure"}, "/form"),
        ({"property": "critical_temperature", "form": "constant"}, "/property"),
        ({"origin": []}, "/origin"),
        ({"origin": ["guessed"]}, "/origin"),
        ({"rounding": {"decimals": 16}}, "/rounding/decimals"),
        ({"rounding": {"decimals": True}}, "/rounding"),
        # `rounding` is a closed object (X11-FIX-2): an undefined member is refused, not dropped.
        ({"rounding": {"decimals": 6, "mode": "half_up"}}, "/rounding/mode"),
        ({"source": {"version": "1"}}, "/source"),
        ({"source": {**SOURCE, "id": "base", "citation": "another"}}, "/source/id"),
    ],
)
def test_x11_request_defects(members: Mapping[str, Any], at: str) -> None:
    with pytest.raises(fit.FitRequestError) as raised:
        fit.fit_record(_base(), _request(_table("s2-perturbed"), **members))
    assert raised.value.pointer == at


def test_x11_a_parameter_set_base_is_a_request_defect() -> None:
    base = {**_base(), "record_type": "parameter_set"}
    with pytest.raises(fit.FitRequestError) as raised:
        fit.fit_record(base, _request(_table("s2-perturbed")))
    assert raised.value.pointer == "/record_sha256"


def test_x11_an_identical_existing_source_is_reused() -> None:
    base = _base()
    request = _request(_table("s2-perturbed"), source={"id": "base", **base["sources"]["base"]})
    outcome = fit.fit_record(base, request)
    assert outcome.record["sources"] == base["sources"]


# -- values the table format admits but the fit cannot represent (X11-FIX-1) -----------------------


@pytest.mark.parametrize("scale", [(1.0, 1e200), (1e-300, 1.0)], ids=["c_p 1e200", "T 1e-300"])
def test_x11_a_fit_that_overflows_is_refused_at_points(scale: tuple[float, float]) -> None:
    t_scale, cp_scale = scale
    points = [[t_scale * (200.0 + 100.0 * k), cp_scale * (30.0 + k)] for k in range(6)]
    table = {**_table("s1-exact"), "points": points}
    assert fit.table_defect(table) is None
    outcome = fit.fit_record(_base(), _request(table, rounding=None))
    assert _refused(outcome) == Coded("fit_table_invalid", {"pointer": "/points"})


# -- timing: a 10000-point fit (registration 1.3; L07-SPEC1 section 5) ---------------------------


def _random_points_request(n: int) -> dict[str, Any]:
    rng = random.Random(20261217)
    points = [[rng.uniform(200.0, 1000.0), rng.uniform(20.0, 60.0)] for _ in range(n)]
    return _request({**_table("s1-exact"), "points": points}, rounding=None)


def test_x11_a_10000_point_fit_within_two_seconds() -> None:
    base, request = _base(), _random_points_request(fit.N_MAX)
    outcomes: list[RecordOutcome] = []
    elapsed = _best_time(lambda: outcomes.append(fit.fit_record(base, request)))
    assert outcomes[-1].record_sha256 is not None
    TERMINAL_REPORT.append(f"X11 10000-point fit: {elapsed:.3f} s")
    machine = ensemble.machine_class()
    if machine != ensemble.REFERENCE_CLASS:
        pytest.skip(f"wall-clock budget registered for ref-x86-64; this host is {machine}")
    assert elapsed <= LARGE_FIT_BUDGET


def test_x11_the_fit_time_scales_linearly_in_the_points() -> None:
    base = _base()
    small, large = _random_points_request(1000), _random_points_request(fit.N_MAX)
    t_small = t_large = float("inf")
    # Interleaved, so that one slow period of the host hits both sizes.
    for _ in range(3):
        t_small = min(t_small, _best_time(lambda: fit.fit_record(base, small), repeats=1))
        t_large = min(t_large, _best_time(lambda: fit.fit_record(base, large), repeats=1))
    ratio = t_large / t_small
    TERMINAL_REPORT.append(
        f"X11 scaling: t(1000) = {t_small:.4f} s, t(10000) = {t_large:.4f} s, ratio {ratio:.2f}"
    )
    assert ratio <= SCALING_LIMIT
