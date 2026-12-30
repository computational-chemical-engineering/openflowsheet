"""F4-BND WO-A (`docs/derivations/F4-BND-design.md` §6): a v2-compiled run with two method sets,
the plumbing, the `t4.ig-v1` test face and disjoint runs (no boundary yet). Each test is named
by the WO-A acceptance item it decides (1 to 6); items 7 to 9 are the identity probe, the suites
and code health (`docs/F4_DECISIONS.md` F4-WO4c)."""

from __future__ import annotations

import dataclasses
import struct
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

HERE: Final = Path(__file__).resolve().parent
for _path in (HERE.parent / "w3", HERE):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import bnd_support as bs  # noqa: E402
from compose_support import lock_of, method, stack  # noqa: E402
from material_support import TP  # noqa: E402
from t4_methods import IG_ID, IdealGasFace  # noqa: E402

from openflowsheet.application import v2_findings  # noqa: E402
from openflowsheet.application.v2_compiled_run import V2CompiledRun, run_v2_compiled  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.convention import ELEMENTAL  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.methods.native import compose_method, native_factory  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.lock import implementation_sha256  # noqa: E402
from openflowsheet.registry import Registry  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import parse, validate  # noqa: E402
from openflowsheet.revision_v2.validate import method_overrides  # noqa: E402
from openflowsheet.units_v2 import binding as unit_binding  # noqa: E402
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

FLOW: Final = OutputRequest(mixture=("enthalpy_flow",))


def bits(value: float) -> bytes:
    return struct.pack("<d", value)


@pytest.fixture(scope="module")
def registry() -> Registry:
    return bs.registry()


@pytest.fixture(scope="module")
def runs(registry: Registry) -> Iterator[tuple[V2CompiledRun, V2CompiledRun]]:
    """P and P' (`bnd_support.revision_p`) through the route on the `t4` registry."""
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(registry, patch)
        yield tuple(  # type: ignore[misc]
            run_v2_compiled(bs.revision_p(disjoint), stack(), F6_COMPILED_V1)
            for disjoint in (False, True)
        )


def _key(registry: Registry, method: str) -> str:
    return f"{bs.SUBSTREAM}@{implementation_sha256(registry.resolve('property_method', method))}"


# -- (1) admission ------------------------------------------------------------------------------


def _with(overrides: list[dict[str, Any]]) -> dict[str, Any]:
    document = bs.revision_p(disjoint=True)
    document["property_methods"]["overrides"] = overrides
    return document


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def test_wo_a_1_method_overrides_refusals() -> None:
    """§4.1's rules in document order, each entry's first; then `id_duplicate`."""
    document = _with(
        [
            {"instance": "G", "method_set": IG_ID, "side": "main"},
            {"instance": "H1", "method_set": {"id": "x", "methods": []}},
            {"instance": "nowhere", "method_set": IG_ID},
            {"instance": "L", "method_set": IG_ID},
            {"instance": "L", "method_set": bs.PR},
        ]
    )
    admitted, refused = method_overrides(document)
    assert admitted == {"L": bs.PR}
    assert refused == (
        _unavailable("property_methods:side", "F4"),
        _unavailable("property_methods", "F4"),
        Coded("instance_missing", {"instance": "nowhere"}),
        Coded("id_duplicate", {"id": "L"}),
    )
    assert method_overrides(bs.revision_p(disjoint=True)) == ({"G": IG_ID, "L": IG_ID}, ())


def test_wo_a_1_validate_and_admit(registry: Registry, monkeypatch: pytest.MonkeyPatch) -> None:
    """F2's `validate` adds nothing for overrides naming its providers (its errors are then
    P's: F2 refuses the derived T target, which the compiler admits; F2's own providers are the
    legacy ones, so the context here adds `cubic.pr-v1` and `t4.ig-v1`) and
    `construct_unavailable(property_methods, F4)` once for method ids that are not; the
    compiler's `admit` admits P' and refuses each unregistered override by its id (DECISION
    F6-INTEG-3)."""
    bs.serve(registry, monkeypatch)
    admitted = parse(bs.revision_p(disjoint=True))
    context = v2_findings.validation_context(admitted, registry)
    context = dataclasses.replace(context, providers=context.providers | {bs.PR, IG_ID})
    base = validate(parse(bs.revision_p()), context)[0]
    assert base == (_unavailable("derived:T", "F4"),)
    assert validate(admitted, context)[0] == base
    assert unit_binding.admit(admitted, registry) == ()
    unknown = parse(
        _with([{"instance": "G", "method_set": "t4.none-v1"}, {"instance": "L", "method_set": "x"}])
    )
    assert validate(unknown, context)[0] == (
        _unavailable("derived:T", "F4"),
        _unavailable("property_methods", "F4"),
    )
    assert unit_binding.admit(unknown, registry) == (
        _unavailable("property_method:t4.none-v1", "F4"),
        _unavailable("property_method:x", "F4"),
    )
    duplicate = parse(_with([{"instance": "G", "method_set": IG_ID}] * 2))
    assert Coded("id_duplicate", {"id": "G"}) in validate(duplicate, context)[0]
    assert Coded("id_duplicate", {"id": "G"}) in unit_binding.admit(duplicate, registry)


# -- (2) the face -------------------------------------------------------------------------------


def _parameters() -> Any:
    lock = lock_of(bs.records(), (), [], stack())
    records = [(i, lock.record(s)) for i, s in lock.components(bs.SUBSTREAM)]
    factory = native_factory(method(bs.PR))
    return factory.parameters(records, {})  # type: ignore[union-attr]


@pytest.mark.parametrize(("t", "p"), [(300.0, 5.0e6), (600.0, 1.0e5)])
def test_wo_a_2_ideal_gas_face(t: float, p: float) -> None:
    """h, s, c_p are `CubicPR.ideal_gas`'s mixture values (1e-15 relative), Z == 1, ln φ == 0;
    each derivative within 1e-6 relative of a central difference."""
    parameters = _parameters()
    face, pr = IdealGasFace(parameters), CubicPR(parameters)
    n = np.array([bs.N])
    found = face.evaluate("FLUID", np.array([t]), np.array([p]), n)
    h_i, cp_i, s_i = pr.ideal_gas(np.array([t]))
    x = n[0] / n[0].sum()
    r = 8.31446261815324
    mix = -r * float(np.sum(x * np.log(x)))
    expected = {
        "h": float(np.dot(x, h_i[0])),
        "s": float(np.dot(x, s_i[0])) - r * np.log(p / 1.0e5) + mix,
        "cp": float(np.dot(x, cp_i[0])),
    }
    got = {"h": found.h.value[0, 0], "s": found.s.value[0, 0], "cp": found.h.d_t[0, 0]}
    for name, value in expected.items():
        assert abs(got[name] - value) <= 1e-15 * abs(value), (name, got[name], value)
    assert found.v.value[0, 0] == r * t / p  # Z = 1 by construction, bitwise
    assert np.all(found.ln_phi.value[0, 0] == 0.0)
    assert list(found.present[:, 0]) == [True, False, False]
    assert found.branch is not None and list(found.branch[:, 0]) == [2, -1, -1]
    steps = (1e-4, 1.0, 1e-7)

    def at(dt: float = 0.0, dp: float = 0.0, j: int = -1, dn: float = 0.0) -> Any:
        amounts = n.copy()
        if j >= 0:
            amounts[0, j] += dn
        return face.evaluate("FLUID", np.array([t + dt]), np.array([p + dp]), amounts)

    for name in ("h", "s", "v", "rho", "ln_phi"):
        field = getattr(found, name)

        def value(values: Any, name: str = name) -> Any:
            return getattr(values, name).value[0, 0]

        central = [
            (field.d_t[0, 0], (value(at(dt=steps[0])) - value(at(dt=-steps[0]))) / (2 * steps[0])),
            (field.d_p[0, 0], (value(at(dp=steps[1])) - value(at(dp=-steps[1]))) / (2 * steps[1])),
            *(
                (
                    field.d_n[0, 0][..., j],
                    (value(at(j=j, dn=steps[2])) - value(at(j=j, dn=-steps[2]))) / (2 * steps[2]),
                )
                for j in range(len(bs.N))
            ),
        ]
        for analytic, difference in central:
            analytic, difference = np.atleast_1d(analytic), np.atleast_1d(difference)
            scale = np.maximum(np.abs(analytic), np.abs(difference))
            assert np.all(np.abs(analytic - difference) <= 1e-6 * scale), (name, analytic)


# -- (3) an override naming the default is a no-op --------------------------------------------


def test_wo_a_3_equal_override_is_bitwise_a_no_op() -> None:
    from test_component_separator import _run  # type: ignore[import-not-found]  # noqa: PLC0415
    from test_w3_heaters import heater_revision  # type: ignore[import-not-found]  # noqa: PLC0415

    plain = heater_revision("E-101")
    overridden = heater_revision("E-101")
    overridden["property_methods"]["overrides"] = [{"instance": "E-101", "method_set": bs.PR}]
    a, b = _run(plain), _run(overridden)
    assert a.data_lock_sha256 == b.data_lock_sha256
    assert [bits(v) for v in a.evidence.x] == [bits(v) for v in b.evidence.x]
    checks = [[(c.id, c.value, c.result) for c in r.certificate.checks] for r in (a, b)]
    assert len(checks[0]) > 0
    assert repr(checks[0]) == repr(checks[1])


# -- (4) a disjoint run ---------------------------------------------------------------------------


def _h(run: V2CompiledRun, connection: str) -> float:
    (stream,) = [s for s in run.evidence.streams if s.connection == connection]
    return run.evidence.x[run.evidence.variable_ids.index(stream.h)]


def _fresh_h(registry: Registry, method: str) -> float:
    """Ḣ/ṁ of a TP point at G's state on a fresh composition of `method`."""
    descriptor = registry.resolve("property_method", method)
    lock = lock_of(bs.records(), (), [descriptor], stack())
    provider = compose_method(descriptor, lock, bs.SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(bs.SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(F6_COMPILED_V1.as_document()))
    names = tuple(f"g_n{i}" for i in range(len(bs.N)))
    model.state_point(
        "g",
        StateInputs((names,), ("g_T", "g_P")),
        TP,
        bs.SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        FLOW,
    )
    inputs = (*bs.N, bs.T_FEED, bs.P_FEED)
    model.open("g", inputs)
    (flow,) = model.evaluate("g", inputs).values
    mass = sum(m * a for m, a in zip(model._points["g"].masses, bs.N, strict=True))
    return float(flow / mass)


def test_wo_a_4_disjoint_run(registry: Registry, runs: tuple[V2CompiledRun, V2CompiledRun]) -> None:
    p, p_prime = runs
    assert [r.certificate.verification_status for r in (p, p_prime)] == ["VERIFIED"] * 2
    model = p_prime.problem.model
    blocks = {b.block_id: {q.point_id for q in b.points} for b in model.blocks()}
    assert sorted(blocks) == ["statepoints0", "statepoints1"]
    # every point in one block: G's and L's in the override's, F's, H1's, K's and the derived
    # T_out X-form point (on S2, produced by H1) in the default's (the heater and the sinks
    # declare no point of their own)
    assert set(model._points) == blocks["statepoints0"] | blocks["statepoints1"]
    owner = {q: q.split("#")[0] for q in model._points}
    assert {owner[q] for q in blocks["statepoints0"]} <= {"F", "H1", "K", "T_out"}
    assert {owner[q] for q in blocks["statepoints1"]} <= {"G", "L"}
    assert {"F", "T_out"} <= {owner[q] for q in blocks["statepoints0"]}
    assert "G" in {owner[q] for q in blocks["statepoints1"]}
    for connection in ("S1", "S2"):
        assert bits(_h(p, connection)) == bits(_h(p_prime, connection))
    pr = _key(registry, bs.PR)
    shifts = [r.problem.model.composition(pr).provider.describe_method().shifts for r in runs]
    assert repr(shifts[0]) == repr(shifts[1])
    h_g, h_ig, h_pr = _h(p_prime, "S3"), _fresh_h(registry, IG_ID), _fresh_h(registry, bs.PR)
    print(f"\nG outlet h {h_g!r}, fresh t4.ig-v1 {h_ig!r}, fresh PR {h_pr!r} J/kg")
    assert abs(h_g - h_ig) <= 1e-12 * abs(h_ig)
    assert abs(h_g - h_pr) > 1e-6 * abs(h_pr)


# -- (5) a stale bare key is loud -------------------------------------------------------------


def test_wo_a_5_stale_bare_key_raises(runs: tuple[V2CompiledRun, V2CompiledRun]) -> None:
    model = runs[1].problem.model
    names = tuple(f"z_n{i}" for i in range(len(bs.N)))
    with pytest.raises(ValueError, match="no single composition for 'mixed': 2 on substream"):
        model.state_point(
            "stale",
            StateInputs((names,), ("z_T", "z_P")),
            TP,
            bs.SUBSTREAM,
            PhasePolicy(("FLUID",)),
            FLOW,
        )


# -- (6) the verifier reads each point's own provider -------------------------------------------


def test_wo_a_6_verifier_mutation(
    registry: Registry, runs: tuple[V2CompiledRun, V2CompiledRun]
) -> None:
    """P' re-certified with t4.ig-v1's slot composed with `cubic.pr-v1` is not `VERIFIED`; a
    G or L point row fails."""
    run = runs[1]
    pr, ig = _key(registry, bs.PR), _key(registry, IG_ID)

    def mutated() -> tuple[MaterialModel, Any]:
        model, provider = run.evidence.fresh_material()
        default = model.composition(pr)
        swapped = dataclasses.replace(default, method_set=ig.partition("@")[2])
        return MaterialModel(model._lock, [default, swapped], model._scales), provider

    certified = certify(dataclasses.replace(run.evidence, fresh_material=mutated))
    certificate = certified.certificate
    failed = [
        c.id
        for c in certificate.checks
        if c.result == "fail" and c.id.startswith(("state_point.G#", "state_point.L#"))
    ]
    print(f"\nmutated: {certificate.verification_status}, failed rows {failed}")
    assert certificate.verification_status != "VERIFIED"
    assert failed
