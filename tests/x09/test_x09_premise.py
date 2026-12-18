"""X09-WO1: the premise of A2-A13, that `cubic.pr-v1` binds the M01 records (NH3 included) and
the reference's constants are the method's (registration §3)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from compose_support import legacy_lock

from openflowsheet.methods.cubic_pr import R, parameters_from_records

NH3_SHA = "83fbd253f84885a6e97384c41c35db06f9200e5cae7848e8d4b335d02bb1f79f"
ORDER = ["H2", "N2", "NH3", "Ar", "CH4"]


def _nh3(records: list[tuple[str, Mapping[str, Any]]]) -> list[tuple[str, Mapping[str, Any]]]:
    return [r for r in records if r[0] == "NH3"]


def test_binds_all_five_records(m01_records) -> None:
    assert [i for i, _ in m01_records] == ORDER
    params = parameters_from_records(m01_records)
    assert params.components == tuple(i for i, _ in m01_records)


def test_binds_nh3_alone(m01_records) -> None:
    params = parameters_from_records(_nh3(m01_records))
    assert params.components == ("NH3",)


def test_nh3_record_sha() -> None:
    lock = legacy_lock("composed.pr-c1-v1")
    assert dict(lock.components("mixed"))["NH3"] == NH3_SHA


def test_reference_constants_match_method(x09_reference) -> None:
    c = x09_reference["constants"]
    assert c["records"] == "benchmarks/m01/components.yaml"
    assert c["kij"] == "0"
    assert float(c["R"]) == R


def test_nh3_parameters_equal_record(m01_records) -> None:
    (_, record) = _nh3(m01_records)[0]
    params = parameters_from_records(_nh3(m01_records))
    entries = {e["property"]: e for e in record["entries"]}
    assert params.critical_temperature == (float(entries["critical_temperature"]["value"]),)
    assert params.critical_pressure == (float(entries["critical_pressure"]["value"]),)
    assert params.acentric_factor == (float(entries["acentric_factor"]["value"]),)
