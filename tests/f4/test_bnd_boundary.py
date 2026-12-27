"""F4-BND WO-B (`docs/derivations/F4-BND-design.md` §6): a method boundary in a v2-compiled run.
Each test is named by the WO-B acceptance item it decides: (2) Q1.A6 at run level on revision Q
(`bnd_support.revision_q`: `cubic.pr-v1` produces c2, `t4.ig-v1` reads it), (3) its notice and
the written `run-evidence.json`, (4) the registered pair's mechanics, (5) replay and the
assignment in identity, (6) and (7) Q2.A9 (a)'s run half on the synthetic X with its mutation
control; item 1 is `test_boundary.py`'s, item 8 the identity gates (`docs/F4_DECISIONS.md`
F4-WO4d)."""

from __future__ import annotations

import importlib.util
import json
import struct
import subprocess
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, Final, cast

import numpy as np
import pytest

HERE: Final = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bnd_support as bs  # noqa: E402
from compose_support import lock_of, method, stack  # noqa: E402
from material_support import TP  # noqa: E402
from t4_methods import (  # noqa: E402
    IG_ID,
    M1_ID,
    M2_ID,
    IgAnchors,
    M1Anchors,
    M2Anchors,
)
from test_boundary import former_anchor_rule  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.revision_run import run_v2_compiled_session  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2CompiledRun,
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.application.v2_method_sets import distinct_methods  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.messages.render import render_code  # noqa: E402
from openflowsheet.methods import native  # noqa: E402
from openflowsheet.methods.convention import ELEMENTAL, AnchorValue  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.methods.native import compose_method, native_factory  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.stack import StoreStack  # noqa: E402
from openflowsheet.registry import Registry, default_registry  # noqa: E402
from openflowsheet.schema_check import schema_errors  # noqa: E402
from openflowsheet.units_v2 import compile as units_compile  # noqa: E402
from openflowsheet.verify.stream_point import StreamPointInput, reflash  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy  # noqa: E402

FLOW: Final = OutputRequest(mixture=("enthalpy_flow",))
PRC1: Final = "composed.pr-c1-v1"
IAPWS: Final = "composed.iapws95-v1"
COOLPROP: Final = "composed.coolprop-heos-v1"
ZERO: Final = (0.0,) * len(bs.N)


@pytest.fixture(scope="module")
def registry() -> Registry:
    return bs.registry()


def _run(found: Registry, overrides: Mapping[str, str] | None = None, **kw: Any) -> V2CompiledRun:
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(found, patch)
        return run_v2_compiled(bs.revision_q(overrides, **kw), stack(), F6_COMPILED_V1)


@pytest.fixture(scope="module")
def runs(registry: Registry) -> Iterator[tuple[V2CompiledRun, V2CompiledRun]]:
    """Q and Q without overrides (no boundary)."""
    yield _run(registry), _run(registry, {})


def _value(run: V2CompiledRun, variable: str) -> float:
    return run.evidence.x[run.evidence.variable_ids.index(variable)]


def _stream(run: V2CompiledRun, connection: str) -> tuple[tuple[float, ...], float, float]:
    """The connection's carried amounts (mol/s), ĥ (J/kg) and P (Pa) in the run's state."""
    (slots,) = [s for s in run.evidence.streams if s.connection == connection]
    n = tuple(_value(run, a) for a in slots.amounts)
    return n, _value(run, slots.h), _value(run, slots.pressure)


def _side_temperature(run: V2CompiledRun, key: str) -> float:
    """c2's T re-flashed under `key` on a detached copy of the solver model (§4.6)."""
    n, h, pressure = _stream(run, "c2")
    stream = StreamPointInput("c2", n, h, pressure, key)
    _, evaluation, _ = reflash(run.problem.model.detached(), stream)
    return float(evaluation.values[0])


def _fresh(
    found: Registry,
    method_id: str,
    n: tuple[float, ...],
    t: float,
    p: float,
    components: list[tuple[str, str]] | None = None,
) -> Any:
    """Ḣ (W) and ṁ (kg/s) of a TP point at (t, p, n) on a fresh composition of `method_id` on
    `components` (default: `m01`'s records)."""
    descriptor = found.resolve("property_method", method_id)
    lock = lock_of(components or bs.records(), (), [descriptor], stack())
    provider = compose_method(descriptor, lock, bs.SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(bs.SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(F6_COMPILED_V1.as_document()))
    names = tuple(f"q_n{i}" for i in range(len(n)))
    model.state_point(
        "q",
        StateInputs((names,), ("q_T", "q_P")),
        TP,
        bs.SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        FLOW,
    )
    inputs = (*n, t, p)
    model.open("q", inputs)
    (flow,) = model.evaluate("q", inputs).values
    mass = sum(m * a for m, a in zip(model._points["q"].masses, n, strict=True))
    return float(flow), float(mass)


def _keys(run: V2CompiledRun) -> dict[str, str]:
    """Method id -> composition key in the run's model."""
    return {c.method: c.key for c in run.problem.model._compositions.values()}


def _close(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) <= tol * abs(b)


# -- (2) Q1.A6 at run level ----------------------------------------------------------------------


def test_wo_b_2_q1_a6_run(registry: Registry, runs: tuple[V2CompiledRun, V2CompiledRun]) -> None:
    q, plain = runs
    assert [r.certificate.verification_status for r in runs] == ["VERIFIED"] * 2
    energy = [
        [(c.id, c.result) for c in r.certificate.checks if c.id.startswith("energy_balance.")]
        for r in runs
    ]
    assert energy[0] and all(result == "pass" for _, result in energy[0])
    assert {i for i, _ in energy[0]} == {i for i, _ in energy[1]}
    assert plain.boundaries == ()
    (report,) = q.boundaries
    assert (report.connection, report.producer, report.consumer) == ("c2", bs.PR, IG_ID)
    assert report.conversion == tuple(tuple(int(g == s) for s in range(5)) for g in range(5))
    assert report.limitations == () and report.identity
    for run in runs:  # one phase everywhere (else the note raises F, H1 by 50 K steps)
        assert all(
            len(run.problem.model.signature(p) or ()) == 1 for p in run.problem.model._points
        )
    keys = _keys(q)
    t_a, t_b = (_side_temperature(q, keys[m]) for m in (bs.PR, IG_ID))
    jump = report.temperature_jump
    assert jump is not None and jump == t_b - t_a
    n, h, pressure = _stream(q, "c2")
    total = sum(n)
    flow_pr, mass = _fresh(registry, bs.PR, n, t_a, pressure)
    flow_ig, _ = _fresh(registry, IG_ID, n, t_a, pressure)
    h_res, cp_ig = _native_residual(t_a, pressure, n)
    first_order = h_res / cp_ig
    flow_b, _ = _fresh(registry, IG_ID, n, t_b, pressure)
    n3, h3, p3 = _stream(q, "c3")
    flow_3, mass_3 = _fresh(registry, IG_ID, n3, bs.T_H2, p3)
    print(
        f"\nT_A {t_a!r} K, T_B {t_b!r} K, jump {jump!r} K; h_res {h_res!r} J/mol "
        f"(composed {(flow_pr - flow_ig) / total!r}), "
        f"c_p^ig {cp_ig!r} J/(mol K), h_res/c_p^ig {first_order!r} K "
        f"(rel. diff {abs(jump - first_order) / abs(jump):.3e}); "
        f"IG(T_B) vs m h {abs(flow_b - mass * h) / abs(mass * h):.3e}, "
        f"PR(T_A) vs m h {abs(flow_pr - mass * h) / abs(mass * h):.3e}, "
        f"c3 vs IG(600 K) {abs(h3 - flow_3 / mass_3) / abs(flow_3 / mass_3):.3e}"
    )
    assert abs(jump) >= 1.0
    assert _first_order_holds(jump, first_order)
    assert _close(flow_b, mass * h) and _close(flow_pr, mass * h)
    assert _close(h3, flow_3 / mass_3)


def _records() -> list[tuple[str, Any]]:
    lock = lock_of(bs.records(), (), [], stack())
    return [(i, lock.record(s)) for i, s in lock.components(bs.SUBSTREAM)]


def _native_residual(t: float, p: float, n: tuple[float, ...]) -> tuple[float, float]:
    """Q1.A6's independent side (review F4 M-1): h^res = h^PR − h^ig (J/mol) and c_p^ig
    (J/(mol K)) of the mixture at (t, p, n), both from `cubic.pr-v1`'s native face. No
    composition, anchor or shift enters, so a side's wrong reference state cannot move it."""
    face = CubicPR(native_factory(method(bs.PR)).parameters(_records(), {}))  # type: ignore[union-attr]
    at = (np.array([t]), np.array([p]), np.array([n]))
    real = face.evaluate("FLUID", *at)
    (root,) = np.flatnonzero(real.present[:, 0])
    h_i, cp_i, _ = face.ideal_gas(at[0])
    x = at[2][0] / at[2][0].sum()
    return float(real.h.value[root, 0] - x @ h_i[0]), float(x @ cp_i[0])


def _first_order_holds(jump: float, first_order: float) -> bool:
    """The jump is h^res/c_p^ig to first order: the same sign, within 3 % of the jump."""
    return bool(
        abs(jump - first_order) <= 0.03 * abs(jump) and np.sign(jump) == np.sign(first_order)
    )


def test_wo_b_2_mutation_control(registry: Registry, monkeypatch: pytest.MonkeyPatch) -> None:
    """Review F4 M-1: `t4.ig-v1`'s NH3 anchor value 1.0e4 J/mol off its own face. The run is
    `VERIFIED` (both sides share one ĥ, so no energy row sees it) and the residual taken as a
    difference of composed Ḣ agrees with the wrong jump; the native residual does not."""
    evaluate = IgAnchors.evaluate

    def off(self: IgAnchors, component: str, phase: str) -> AnchorValue | str:
        value = evaluate(self, component, phase)
        if component != "NH3" or isinstance(value, str):
            return value
        return AnchorValue(value.h - 1.0e4, value.s)

    monkeypatch.setattr(IgAnchors, "evaluate", off)
    run = _run(registry)
    assert run.certificate.verification_status == "VERIFIED"
    (report,) = run.boundaries
    jump = report.temperature_jump
    assert jump is not None
    n, _, pressure = _stream(run, "c2")
    t_a = _side_temperature(run, _keys(run)[bs.PR])
    flows = [_fresh(registry, m, n, t_a, pressure)[0] for m in (bs.PR, IG_ID)]
    composed = (flows[0] - flows[1]) / sum(n)
    h_res, cp_ig = _native_residual(t_a, pressure, n)
    print(f"\njump {jump!r} K; h_res native {h_res!r}, composed {composed!r} J/mol")
    assert _first_order_holds(jump, composed / cp_ig)
    assert not _first_order_holds(jump, h_res / cp_ig)


# -- review F4 M-2: the assignment of methods to units is the revision's --------------------------


def _misassigned(run: V2CompiledRun) -> dict[str, str | None]:
    """The failing rows of a converged run whose certificate is not `VERIFIED`: id -> reason."""
    certificate = run.certificate
    assert run.result.outcome == "CONVERGED"
    assert certificate.verification_status == "FAILED" and certificate.false_success_detected
    failed = {c.id: c.reason for c in certificate.checks if c.result == "fail"}
    print("\n" + "\n".join(f"{i}: {reason}" for i, reason in failed.items()))
    return failed


def _reason(found: str, assigned: str) -> str:
    return f"method_not_assigned({found}, {assigned})"


def _faulted_dispatch(
    found: Registry,
    monkeypatch: pytest.MonkeyPatch,
    overrides: Mapping[str, str],
    read_as: Mapping[str, str | None],
) -> V2CompiledRun:
    """A run whose dispatch reads instance i's method as that of `read_as[i]` (`None`: the
    default)."""
    method_of = route._Material.method_of  # type: ignore[attr-defined]

    def wrong(material: Any, instance: str) -> Any:
        source = read_as.get(instance, instance)
        return material.descriptor if source is None else method_of(material, source)

    monkeypatch.setattr(route._Material, "method_of", wrong)  # type: ignore[attr-defined]
    return _run(found, overrides)


def test_m2_a_an_ignored_override_fails(
    registry: Registry, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _faulted_dispatch(registry, monkeypatch, {"H2": IG_ID, "K": IG_ID}, {"H2": None})
    reason = _reason(bs.PR, IG_ID)
    rows = ("state_point.T_H2#xp", "stream_point.c3")  # a heater has no point of its own
    assert _misassigned(run) == dict.fromkeys(rows, reason)


def test_m2_b_a_stream_under_the_wrong_side_fails(
    registry: Registry, monkeypatch: pytest.MonkeyPatch
) -> None:
    """c2, produced under `t4.ig-v1`, is keyed as c1 is, under `cubic.pr-v1`."""
    true_keys = units_compile.stream_methods

    def wrong(units: Any) -> dict[str, str]:
        found = true_keys(units)
        return {**found, "c2": found["c1"]} if {"c1", "c2"} <= set(found) else found

    monkeypatch.setattr(units_compile, "stream_methods", wrong)
    monkeypatch.setattr(route, "stream_methods", wrong)
    run = _run(registry, {"H1": IG_ID})
    rows = ("state_point.T_H1#xp", "stream_point.c2")
    assert _misassigned(run) == dict.fromkeys(rows, _reason(bs.PR, IG_ID))


def test_m2_c_an_override_on_another_unit_fails(
    registry: Registry, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _faulted_dispatch(registry, monkeypatch, {"H1": IG_ID}, {"H1": "H2", "H2": "H1"})
    h1, h2 = _reason(bs.PR, IG_ID), _reason(IG_ID, bs.PR)
    assert _misassigned(run) == {
        "state_point.T_H1#xp": h1,
        "stream_point.c2": h1,
        "state_point.T_H2#xp": h2,
        "stream_point.c3": h2,
    }


def test_m2_the_other_correct_run_is_verified(registry: Registry) -> None:
    assert _run(registry, {"H1": IG_ID}).certificate.verification_status == "VERIFIED"


# -- review F4 S-1 (a): a claimed elemental convention is computed, not believed ------------------


def test_s1_a_a_claimed_elemental_convention_is_shifted(
    registry: Registry, runs: tuple[V2CompiledRun, V2CompiledRun], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`t4.ig-v1` naming `ELEMENTAL-ref-v1` as its native convention gets the same constants from
    the records, so Q's jump and state are the correct run's bitwise (they were the unshifted
    face's, `VERIFIED`, H2's duty 23784 W for 6600 W)."""
    monkeypatch.setattr(IgAnchors, "native_convention", property(lambda _: ELEMENTAL))
    run = _run(registry)
    shifts = run.problem.model.composition(_keys(run)[IG_ID]).provider.describe_method().shifts
    print(f"\njump {run.boundaries[0].temperature_jump!r} K; shifts {dict(shifts)}")
    assert set(shifts) == {c for c, _ in bs.records()}
    assert run.boundaries == runs[0].boundaries
    assert run.evidence.x == runs[0].evidence.x


# -- (3) the notice, the written evidence, the zero-flow variant ---------------------------------


def _evidence(
    found: Registry,
    directory: Path,
    document: dict[str, Any] | None = None,
    store: StoreStack | None = None,
) -> dict[str, Any]:
    """The written `run-evidence.json` of `document` (default: Q)."""
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(found, patch)
        run_v2_compiled_session(
            document or bs.revision_q(),
            directory,
            run_id="f4-wo4d-q",
            store=store or stack(),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
    text = (directory / "artifacts" / "run-evidence.json").read_text(encoding="utf-8")
    written: dict[str, Any] = json.loads(text)
    return written


def test_wo_b_3_notice(
    registry: Registry, runs: tuple[V2CompiledRun, V2CompiledRun], tmp_path: Path
) -> None:
    q = runs[0]
    (report,) = q.boundaries
    (notice,) = [n for n in q.notices if n.code == "method_boundary"]
    jump = report.temperature_jump
    assert dict(notice.params) == {
        "connection": "c2",
        "producer": bs.PR,
        "consumer": IG_ID,
        "temperature_jump": repr(jump),
    }
    assert float(notice.params["temperature_jump"]) == jump
    document = _evidence(registry, tmp_path / "q")
    assert schema_errors("run-evidence.schema.json", document) == []
    written = [n for n in document["notices"] if n["code"].startswith("method_boundary")]
    assert written == [notice.as_document()]
    dormant = _run(registry, amounts=ZERO)
    (zero,) = dormant.boundaries
    print(f"\nzero flow: {dormant.result.outcome}, {dormant.certificate.verification_status}")
    assert zero.temperature_jump is None
    assert zero.as_notice().as_document() == {
        "code": "method_boundary_unevaluated",
        "params": {"connection": "c2", "producer": bs.PR, "consumer": IG_ID, "reason": "zero_flow"},
    }
    assert zero.as_notice() in dormant.notices


def test_m3_refused_notice(registry: Registry) -> None:
    """Review F4 M-3: P at 5e3 Pa into a sink under `composed.pr-c1-v1`, whose range starts at
    1e4 Pa: a converged, `VERIFIED`, flowing run whose notice is `refused`, and its text asks for
    a check of the assignment, not for nothing."""
    document = bs.revision_p()
    document["instances"][0]["parameters"]["p_spec"]["value"] = 5.0e3
    document["property_methods"]["overrides"] = [{"instance": "K", "method_set": PRC1}]
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(registry, patch)
        run = run_v2_compiled(document, stack(), F6_COMPILED_V1)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "VERIFIED")
    (notice,) = run.notices
    params = {"connection": "S2", "producer": bs.PR, "consumer": PRC1, "reason": "refused"}
    assert notice.as_document() == {"code": "method_boundary_unevaluated", "params": params}
    refused = render_code(notice.code, params, strict=True)
    print(f"\n{refused['summary']}\n{refused['why']}\n{refused['action']}")
    assert "One of the two methods has no state" in str(refused["why"])
    assert "reference states disagree" in str(refused["why"])
    assert str(refused["action"]).startswith("Check which method is assigned")
    dormant = render_code(notice.code, {**params, "reason": "zero_flow"}, strict=True)
    assert str(dormant["action"]).startswith("Nothing is needed.")


def test_s2_bridge_notice(registry: Registry, tmp_path: Path) -> None:
    """Review F4 S-2 (Q2.R8): the consumer reaches X's anchor by the bridge l -> ig, so the jump
    contains the bridge's datum, and the run and its written evidence say so."""
    store = stack()
    document = bs.revision_s(bs.x_record(store, h_ig=-6.0e4))
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(registry, patch)
        run = run_v2_compiled(document, store, F6_COMPILED_V1)
    assert run.certificate.verification_status == "VERIFIED"
    (report,) = run.boundaries
    (bridge,) = report.bridges
    print(f"\njump {report.temperature_jump!r} K; {bridge.as_document()}")
    assert report.temperature_jump == pytest.approx(-4.0e4 / 150.0, abs=1e-6)
    assert bridge.code == "anchor_bridged"
    params = dict(bridge.params)
    assert (params["method"], params["component"], params["bridge"]) == (IG_ID, "X", "l->ig")
    assert run.notices == (report.as_notice(), bridge)
    written = _evidence(registry, tmp_path / "s", document, store)
    assert schema_errors("run-evidence.schema.json", written) == []
    assert [n for n in written["notices"] if n["code"] == bridge.code] == [bridge.as_document()]


# -- (4) the registered pair's mechanics ----------------------------------------------------------


def _unassessed_liquid(run: V2CompiledRun) -> None:
    """`run` converged, and its one check that is neither a pass nor not applicable is H2's
    outlet stability, `unsupported` `trial_search_refused` (ADR 0064 64-m): at 600 K the
    method's LIQUID, pure NH3, has no root, so that candidate is not assessed."""
    assert run.result.outcome == "CONVERGED"
    assert run.certificate.verification_status == "UNVERIFIED"
    checks = run.certificate.checks
    odd = [c for c in checks if c.result not in ("pass", "not_applicable")]
    assert [(c.id, c.result, c.reason) for c in odd] == [
        ("phase_admissibility.T_H2#xp.stability", "unsupported", "trial_search_refused")
    ]
    report = dict(run.result.closure)["T_H2#xp"]
    assert (report.tm_min, report.witness, report.claim) == (None, None, "inconclusive")


def test_wo_b_4_registered_pair(registry: Registry) -> None:
    run = _run(registry, {"H2": PRC1, "K": PRC1})
    _unassessed_liquid(run)
    (report,) = run.boundaries
    assert report.temperature_jump is not None and abs(report.temperature_jump) <= 1e-9


def test_wo_b_4_registered_method_alone(registry: Registry) -> None:
    """The same outcome with `composed.pr-c1-v1` the run's one method: it is the method's at
    that state, not the boundary's (FINDING F4-WO4d-F1)."""
    document = bs.revision_q({})
    document["property_methods"]["default"] = PRC1
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(registry, patch)
        run = run_v2_compiled(document, stack(), F6_COMPILED_V1)
    _unassessed_liquid(run)
    assert run.boundaries == ()


# -- review F4 ruling 6: Q1.A6 on the two registered pairs with a common record set --------------


def _pair_m01() -> dict[str, Any]:
    """Q with c2 two-phase: the feed at 250 K, 5 MPa, 0.4 of 0.61 mol/s NH3, H1 to 260 K, H2 to
    330 K; `cubic.pr-v1` | `composed.pr-c1-v1`."""
    amounts = (0.1, 0.05, 0.4, 0.01, 0.05)
    document = bs.revision_q({"H2": PRC1, "K": PRC1}, amounts)
    document["instances"][0]["parameters"]["t_spec"]["value"] = 250.0
    for row, value in zip(document["specifications"][-2:], (260.0, 330.0), strict=True):
        row["value"] = value
    return document


def _pair_s07() -> dict[str, Any]:
    """Water, 1 mol/s at 300 K, 1e5 Pa -> 350 K -> 500 K; `composed.iapws95-v1` |
    `composed.coolprop-heos-v1`, two independent codes of one formulation."""
    return bs.revision_w({"H2": COOLPROP, "K": COOLPROP}, default=IAPWS)


@pytest.mark.parametrize(
    ("document", "components", "jump", "tolerance", "phases"),
    [
        pytest.param(_pair_m01, bs.records, 0.2295, 5.0e-5, 2, id="m01"),
        pytest.param(
            *(_pair_s07, bs.water, 0.0, 1.0e-9, 1),
            id="s07",
            marks=pytest.mark.skipif(
                importlib.util.find_spec("CoolProp") is None,
                reason="the coolprop extra is not installed",
            ),
        ),
    ],
)
def test_q1_a6_registered_pairs(
    document: Any, components: Any, jump: float, tolerance: float, phases: int
) -> None:
    """`VERIFIED`, every energy row a pass, c2 with `phases` phases under its producer, and each
    side's fresh Ḣ at its own temperature is the carried ṁ ĥ; the jump is the registered one."""
    run = run_v2_compiled(document(), stack(), F6_COMPILED_V1)
    assert run.certificate.verification_status == "VERIFIED"
    energy = [c.result for c in run.certificate.checks if c.id.startswith("energy_balance.")]
    assert energy and set(energy) == {"pass"}
    (report,) = run.boundaries
    found = report.temperature_jump
    assert found is not None
    (c2,) = [s for s in run.certified.stream_points if s.connection == "c2"]
    assert len(c2.signature) == phases
    n, h, pressure = _stream(run, "c2")
    keys, registered = _keys(run), default_registry()
    closure = []
    for method_id in (report.producer, report.consumer):
        t = _side_temperature(run, keys[method_id])
        flow, mass = _fresh(registered, method_id, n, t, pressure, components())
        closure.append(abs(flow - mass * h) / abs(mass * h))
    print(f"\n{report.producer} | {report.consumer}: jump {found!r} K; closure {closure}")
    assert abs(found - jump) <= tolerance
    assert max(closure) <= 1e-9


# -- (5) replay and the assignment in identity -----------------------------------------------------

_REPLAY: Final = """
import hashlib, json, sys
sys.path[:0] = [{here!r}]
import pytest
import bnd_support as bs
from compose_support import stack
from openflowsheet.application.v2_compiled_run import run_v2_compiled
from openflowsheet.canonical import canonical_json
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.run.identity import r0_projection, r0_sha256
with pytest.MonkeyPatch.context() as patch:
    bs.serve(bs.registry(), patch)
    run = run_v2_compiled(bs.revision_q(), stack(), F6_COMPILED_V1)
certificate = canonical_json(run.certificate.as_document())
written = json.loads(canonical_json(dict(run.artifacts)))
print(hashlib.sha256(certificate).hexdigest(), r0_sha256(r0_projection(written)))
"""


def test_wo_b_5_replay_and_assignment(
    registry: Registry, runs: tuple[V2CompiledRun, V2CompiledRun]
) -> None:
    env = {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    import os  # noqa: PLC0415

    found = [
        subprocess.run(
            [sys.executable, "-c", _REPLAY.format(here=str(HERE))],
            capture_output=True,
            text=True,
            check=True,
            env={**os.environ, **env},
        ).stdout.split()[-2:]
        for _ in range(2)
    ]
    print(f"\nfresh processes: certificate sha256 and R0 {found}")
    assert found[0] == found[1]
    moved = _run(registry, {"H1": IG_ID, "K": IG_ID})
    versions = [r.problem.backend.metadata.model_version for r in (runs[0], moved)]
    print(f"model_version Q {versions[0]}, moved {versions[1]}")
    assert versions[0] != versions[1]


# -- (6) Q2.A9 (a) run half, (7) its mutation control -------------------------------------------


def _r(found: Registry, disjoint: str | None) -> V2CompiledRun:
    store = stack()
    with pytest.MonkeyPatch.context() as patch:
        bs.serve(found, patch)
        return run_v2_compiled(bs.revision_r(bs.x_record(store), disjoint), store, F6_COMPILED_V1)


def _stored(run: V2CompiledRun) -> dict[str, bytes]:
    """Every stored ĥ of R1's connections, as bytes."""
    return {c: struct.pack("<d", _stream(run, c)[1]) for c in ("S1", "S2")}


def _q2_a9_a(found: Registry) -> tuple[V2CompiledRun, V2CompiledRun]:
    """Item 6: R1, R2 `VERIFIED`; R1's stored ĥ bitwise kept in R2; m1's Δ_X = −1.0e5 exactly
    in both; R3 refused `anchor_unavailable(t4.ig-v1, X, l)`."""
    r1, r2 = _r(found, None), _r(found, M2_ID)
    assert [r.certificate.verification_status for r in (r1, r2)] == ["VERIFIED"] * 2
    assert _stored(r1) == _stored(r2)
    for run in (r1, r2):
        shifts = run.problem.model.composition(_keys(run)[M1_ID]).provider.describe_method().shifts
        assert struct.pack("<d", shifts["X"]) == struct.pack("<d", -1.0e5)
    with pytest.raises(V2RunRefusedError) as refused:
        _r(found, IG_ID)
    expected = ("anchor_unavailable", {"method": IG_ID, "component": "X", "phase": "l"})
    assert expected in [(c.code, dict(c.params)) for c in refused.value.refusals]
    return r1, r2


def test_wo_b_6_q2_a9_a_run_half(registry: Registry) -> None:
    r1, r2 = _q2_a9_a(registry)
    print(f"\nR1 S1, S2 h {[_stream(r1, c)[1] for c in ('S1', 'S2')]} J/kg; R2's equal bitwise")


def test_wo_b_7_mutation_control(registry: Registry, monkeypatch: pytest.MonkeyPatch) -> None:
    """`native.shifts` re-anchors each record by the former clause over the run's method set
    (the default and the distinct overrides `_Material.fresh` composes: {m1} for R1, {m1, m2}
    for R2): R1 still passes, R2 is refused `anchor_unavailable(t4.m1-v1, X, ig)`, so item 6's
    helper raises."""
    anchors = {M1_ID: M1Anchors, M2_ID: M2Anchors, IG_ID: IgAnchors}
    shifts, fresh = native.shifts, route._Material.fresh  # type: ignore[attr-defined]
    run_set: list[Any] = []

    def former(evaluator: Any, convention: str, records: Any) -> Any:
        rows = [(c, former_anchor_rule(record, run_set)) for c, record in records]
        return shifts(evaluator, convention, rows)

    def composed(material: Any) -> Any:
        ids = [material.descriptor.id, *(d.id for d in distinct_methods(material.overrides))]
        run_set[:] = [anchors[i](cast("Any", None)) for i in ids]  # phases() reads no parameter
        return fresh(material)

    monkeypatch.setattr(native, "shifts", former)
    monkeypatch.setattr(route._Material, "fresh", composed)
    assert _r(registry, None).certificate.verification_status == "VERIFIED"
    assert [a.method for a in run_set] == [M1_ID]
    with pytest.raises(V2RunRefusedError) as refused:
        _q2_a9_a(registry)
    assert [a.method for a in run_set] == [M1_ID, M2_ID]
    found = [(c.code, dict(c.params)) for c in refused.value.refusals]
    print(f"\nmutated R2: {found}")
    assert ("anchor_unavailable", {"method": M1_ID, "component": "X", "phase": "ig"}) in found
