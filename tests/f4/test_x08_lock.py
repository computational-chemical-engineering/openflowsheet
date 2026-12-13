"""F4-WO5c: `cubic.pr-v1` composed from the X08 records through a lock (the legacy importer's
`x08` profile, the `pr_kij` set), PR-VLLE through that composition equal bit for bit to F4-WO5's
direct values (`test_cubic_pr.test_x08_a1_pr_vlle_method_evaluation`), and the anchor `ig` with
datum 0 (registration X08 finding F2, ruled 2026-12-04)."""

from __future__ import annotations

from dataclasses import fields
from typing import Any

import numpy as np
import pytest
from compose_support import SUBSTREAM, indexed, lock_of, method, stack
from material_support import ELEMENTAL
from test_cubic_pr import REFERENCE, x08_parameters

from openflowsheet.methods.compose import CompositionRefusedError
from openflowsheet.methods.cubic_pr import CubicPR
from openflowsheet.methods.lock_view import DataLock
from openflowsheet.methods.native import PR_KIJ, NativeProvider, compose_method
from openflowsheet.methods.phase_model import PhaseModelValues, select_roots
from openflowsheet.records.importers import legacy

CUBIC = "cubic.pr-v1"
X08 = "benchmarks/x08/components.yaml"


def x08_lock(ids: tuple[str, ...], *, with_set: bool = True) -> DataLock:
    """A lock with `cubic.pr-v1` bound on one substream of X08's components `ids`. With the
    `pr_kij` set the lock holds all three components (D10 refuses a set whose components it
    does not hold, `parameter_set_component_missing`) and the substream `ids`; without it, the
    components `ids` only."""
    rows = indexed(X08)
    components = [
        (row["id"], row["sha256"])
        for row in sorted(rows, key=lambda row: row["position"] or 0)
        if row["record_type"] == "component" and (with_set or row["id"] in ids)
    ]
    sets = [row["sha256"] for row in rows if row["record_type"] == "parameter_set"]
    return lock_of(
        components,
        sets if with_set else (),
        [method(CUBIC)],
        stack(),
        substreams={SUBSTREAM: list(ids)},
    )


def composed(ids: tuple[str, ...], *, with_set: bool = True) -> NativeProvider:
    provider = compose_method(
        method(CUBIC), x08_lock(ids, with_set=with_set), SUBSTREAM, convention=ELEMENTAL
    )
    assert isinstance(provider, NativeProvider)
    return provider


def _bits(values: PhaseModelValues) -> list[tuple[str, bytes]]:
    """Every array of `values`, by field and part, as bytes."""
    found: list[tuple[str, bytes]] = []
    for item in fields(values):
        value: Any = getattr(values, item.name)
        parts = (
            [(p.name, getattr(value, p.name)) for p in fields(value)]
            if hasattr(value, "__dataclass_fields__")
            else [("", value)]
        )
        for part, array in parts:
            found.append((f"{item.name}.{part}", np.ascontiguousarray(array).tobytes()))
    return found


def test_the_x08_profile_imports_the_kij_set() -> None:
    """D12 `pr`: three components without formation (anchor `ig` from the `ig` entry, no
    finding) and one set of `cubic.pr_kij` entries, the importer's and the method's id one."""
    assert legacy.PR_KIJ == PR_KIJ
    rows = indexed(X08)
    assert [(row["record_type"], row["id"], row["findings"]) for row in rows] == [
        ("component", "W", []),
        ("component", "H", []),
        ("component", "HO", []),
        ("parameter_set", "X08-pr-synthetic-v1", []),
    ]


def test_cubic_composes_from_the_x08_lock() -> None:
    """The lock's parameters are the file's (F4-WO5's `x08_parameters`, k_ij by unordered pair
    from the set), T's box the records' c_p validity, and on ELEMENTAL-ref-v1 every component's
    anchor is `ig` with datum 0: each enthalpy and entropy shift is 0, so h = 0 at each ideal gas
    at (T°, P°) (registration X08 section 2)."""
    for ids in (("W", "H", "HO"), ("W", "H"), ("H", "HO")):
        provider = composed(ids)
        assert provider.face._p == x08_parameters(ids)
        assert provider.describe().domain["T"] == (200.0, 1000.0)
        description = provider.describe_method()
        assert description.shifts == dict.fromkeys(ids, 0.0)
        assert description.entropy_shifts == dict.fromkeys(ids, 0.0)
        assert description.entropy_refused == {}
    # Without the set k_ij is 0: another data identity, another face.
    bare = composed(("W", "H"), with_set=False)
    assert bare.face._p.kij == ((0.0, 0.0), (0.0, 0.0))
    assert bare.describe().data_sha256 != composed(("W", "H")).describe().data_sha256


def test_x08_a1_pr_vlle_through_the_lock_equals_the_direct_values_bitwise() -> None:
    """PR-VLLE's three phases (L1, L2, V at T3, P) through the lock's composition: every array
    of the face and of the picked roots equal bit for bit to F4-WO5's direct evaluation from
    the file, and within F4-WO5's bounds of the registered values."""
    ref = REFERENCE["values"]["PR_VLLE"]
    t3, p = float(ref["T3"]), float(ref["P"])
    x_w, x_h, y_w = float(ref["xW_L1"]), float(ref["xH_L2"]), float(ref["yW"])
    n = np.array([[x_w, 1.0 - x_w], [1.0 - x_h, x_h], [y_w, 1.0 - y_w]])
    temperature, pressure = np.full(3, t3), np.full(3, p)
    via_lock = composed(("W", "H")).face.evaluate("FLUID", temperature, pressure, n)
    direct = CubicPR(x08_parameters(("W", "H"))).evaluate("FLUID", temperature, pressure, n)
    assert _bits(via_lock) == _bits(direct)
    count = direct.present.sum(axis=0)
    roots = np.array([0, 0, count[2] - 1])
    picked, expected = select_roots(via_lock, roots), select_roots(direct, roots)
    assert _bits(picked) == _bits(expected)
    for k, key in enumerate(("L1", "L2", "V")):
        assert abs(picked.rho.value[0, k] - float(ref[f"rho_{key}"])) <= 1e-12 * float(
            ref[f"rho_{key}"]
        )
        assert abs(picked.h.value[0, k] - float(ref[f"h_molar_{key}"])) <= 1e-9 * 5e4


def test_a_set_entry_the_method_does_not_read_is_refused() -> None:
    """A matched set whose entries are not all `cubic.pr_kij` is `records_not_delegable`: the
    s10 Wilson set's components are not X08's, so the s10 lock is the case at hand."""
    rows = indexed("benchmarks/s10/records.yaml")
    components = [(r["id"], r["sha256"]) for r in rows if r["record_type"] == "component"]
    sets = [r["sha256"] for r in rows if r["record_type"] == "parameter_set"]
    lock = lock_of(components, sets, [method(CUBIC)], stack())
    with pytest.raises(CompositionRefusedError) as refused:
        compose_method(method(CUBIC), lock, SUBSTREAM, convention=ELEMENTAL)
    assert refused.value.coded.code == "records_not_delegable"
    assert "wilson_lambda is not read" in str(refused.value.__cause__)
