"""F4-WO5b: `cubic.pr-v1` composed into `MaterialModel` (`methods/native.py`, ADR 0063 D2, D7).

The composition's identity and convention, the batched block equal bit for bit to the points
evaluated alone (the exact cache's purity), the block's Jacobian against central differences,
the PH point against the face at its solved T, and the refusals (no native convention,
discovery of a single fluid model at C = 1: Q9.A4's reason, F4_DECISIONS F4-WO5b). The X08
records' `pr_kij` set through a lock: `test_x08_lock.py` (F4-WO5c)."""

from __future__ import annotations

import struct

import numpy as np
import pytest
from compose_support import SUBSTREAM, indexed, lock_of, method, stack
from material_support import ELEMENTAL, PH, POLICY, TP, point

from openflowsheet.material.model import (
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales
from openflowsheet.methods.compose import CompositionRefusedError
from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records
from openflowsheet.methods.lock_view import DataLock
from openflowsheet.methods.native import NativeProvider, compose_method
from openflowsheet.registry.selfhash import implementation_sha256

M01 = "benchmarks/m01/components.yaml"
CUBIC = "cubic.pr-v1"
OUT = OutputRequest(per_phase=("h", "v"), mixture=("T", "enthalpy_flow"))


def m01_lock(ids: tuple[str, ...] | None = None) -> DataLock:
    rows = sorted(
        (row for row in indexed(M01) if row["record_type"] == "component"),
        key=lambda row: row["position"],
    )
    components = [(r["id"], r["sha256"]) for r in rows if ids is None or r["id"] in ids]
    return lock_of(components, (), [method(CUBIC)], stack())


def cubic_model(lock: DataLock | None = None) -> MaterialModel:
    data = lock or m01_lock()
    descriptor = method(CUBIC)
    provider = compose_method(descriptor, data, SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return MaterialModel(data, [composition], energy_scales(POLICY))


def ph_inputs(count: int) -> list[tuple[float, ...]]:
    """`count` gas PH points (ĥ of the composition at a random T) in J/kg."""
    rng = np.random.default_rng(5)
    model = cubic_model()
    found = []
    for k in range(count):
        n = tuple(rng.uniform(0.05, 1.0, 5) * np.array([3.0, 1.0, 0.3, 0.05, 0.05]))
        t, p = float(rng.uniform(400.0, 800.0)), float(rng.uniform(1.0e5, 2.0e7))
        point(model, f"tp{k}", TP, "FLUID", 5, OutputRequest(mixture=("enthalpy_flow",)))
        (flow,) = model.evaluate(f"tp{k}", (*n, t, p)).values
        mass = sum(m * a for m, a in zip(model._points[f"tp{k}"].masses, n, strict=True))
        found.append((*n, flow / mass, p))
    return found


def test_composition_identity_and_convention() -> None:
    descriptor = method(CUBIC)
    provider = compose_method(descriptor, m01_lock(), SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    capabilities = provider.describe()
    assert capabilities.implementation_sha256 == implementation_sha256(
        descriptor.descriptor_sha256, descriptor.self_sha256
    )
    assert capabilities.reference_convention == ELEMENTAL
    assert capabilities.domain["T"] == (200.0, 1000.0)
    assert provider.describe_method().fluid_model == "single"
    # A fresh composition is equal (pure); another lock is another data identity.
    again = compose_method(descriptor, m01_lock(), SUBSTREAM, convention=ELEMENTAL)
    assert again.describe() == capabilities
    other = compose_method(descriptor, m01_lock(("N2", "CH4")), SUBSTREAM, convention=ELEMENTAL)
    assert other.describe().data_sha256 != capabilities.data_sha256


def test_delegating_methods_dispatch_to_compose() -> None:
    from compose_support import composed, legacy_lock  # noqa: PLC0415

    provider = compose_method(
        method("composed.pr-c1-v1"), legacy_lock("composed.pr-c1-v1"), SUBSTREAM
    )
    assert provider.describe() == composed("composed.pr-c1-v1").describe()


def test_refusals() -> None:
    descriptor = method(CUBIC)
    with pytest.raises(CompositionRefusedError) as native:
        compose_method(descriptor, m01_lock(), SUBSTREAM)
    assert native.value.coded.code == "convention_mismatch"
    with pytest.raises(CompositionRefusedError) as other:
        compose_method(descriptor, m01_lock(), SUBSTREAM, convention="PR-C1-ref-v1")
    assert other.value.coded.code == "convention_mismatch"


def test_q9_single_fluid_discovery_is_declared() -> None:
    """F5-W2a lifted `phase.labels.candidates_of`'s refusal of a single fluid model (it was
    Q9.A4/A7's reason, F4_DECISIONS F4-WO5b): a v2-compiled point with candidates "method" is
    declared, its candidates the one FLUID chain (ADR 0064 D4, Q4.R6)."""
    from openflowsheet.material.phase_id import PhaseId  # noqa: PLC0415
    from openflowsheet.phase.labels import candidates_of  # noqa: PLC0415

    lock = m01_lock(("CH4",))
    model = cubic_model(lock)
    model.state_point(
        "p",
        StateInputs((("n",),), ("h", "P")),
        PH,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OUT,
    )
    provider = compose_method(method(CUBIC), lock, SUBSTREAM, convention=ELEMENTAL)
    assert candidates_of(provider) == (PhaseId("FLUID", None, 1),)


def _bits(values: tuple[float, ...]) -> bytes:
    return struct.pack(f"<{len(values)}d", *values)


def test_batched_block_equals_points_alone_bitwise() -> None:
    inputs = ph_inputs(40)
    batched = cubic_model()
    alone = cubic_model()
    for model in (batched, alone):
        for k in range(len(inputs)):
            point(model, f"p{k}", PH, "FLUID", 5, OUT)
    (block,) = batched.blocks()
    flat = [value for row in inputs for value in row]
    values = block.values(flat)
    jacobian = block.jacobian(flat)
    single = [alone.evaluate(f"p{k}", row) for k, row in enumerate(inputs)]
    assert _bits(tuple(values)) == _bits(tuple(v for e in single for v in e.values))
    expected = [(i, j, v) for i, j, v in alone.blocks()[0].jacobian(flat)]
    assert [(i, j) for i, j, _ in jacobian] == [(i, j) for i, j, _ in expected]
    assert _bits(tuple(v for *_, v in jacobian)) == _bits(tuple(v for *_, v in expected))
    assert all(e.iterations >= 1 for e in single)


def test_ph_point_matches_the_face_and_its_jacobian() -> None:
    inputs = ph_inputs(3)
    model = cubic_model()
    for k in range(3):
        point(model, f"p{k}", PH, "FLUID", 5, OUT)
    (block,) = model.blocks()
    for k, row in enumerate(inputs):
        evaluation = model.evaluate(f"p{k}", row)
        assert abs(evaluation.scaled_residual) <= 1e-12
        face = CubicPR(parameters_from_records(_records(model)))
        values = face.evaluate(
            "FLUID", np.array([evaluation.temperature]), np.array([row[6]]), np.array([row[:5]])
        )
        assert evaluation.values[3] == pytest.approx(
            float(values.v.value[int(values.present.sum()) - 1, 0]), rel=1e-15
        )
    flat = np.array([value for row in inputs for value in row])
    triples = block.jacobian(list(flat))
    worst = 0.0
    for column in range(len(flat)):
        step = 1e-6 * max(abs(flat[column]), 1e-3)
        plus, minus = flat.copy(), flat.copy()
        plus[column] += step
        minus[column] -= step
        numeric = (np.array(block.values(list(plus))) - np.array(block.values(list(minus)))) / (
            2 * step
        )
        for row, col, value in triples:
            if col == column:
                scale = max(abs(value), abs(numeric[row]), 1e-6)  # exact zeros: noise
                worst = max(worst, abs(value - numeric[row]) / scale)
    assert worst <= 1e-6


def _records(model: MaterialModel) -> list[tuple[str, object]]:
    lock = model._lock
    return [(ident, lock.record(sha)) for ident, sha in lock.components(SUBSTREAM)]
