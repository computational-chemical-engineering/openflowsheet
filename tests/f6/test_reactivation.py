"""ADR 0065 D8 (Q1.R6) and E-F6-7 = Q1.A9 (b) on `std.feed` -> `std.turbine` -> `std.sink`
(F6-W4b3b): water, T_spec 300 K, P 101 325 Pa, 0 -> 1 mol/s, warm from the dormant root.

The flowsheet is FB-04's revision with the feed at Q1.A9's state and the turbine to 75 kPa. The
root (n = 0) is solved first; the warm start is the root's state with the new specification
value written into its target (`S1@mixed~n[H2O]` = 1), the labelled set the forms present at the
root (`labelled_at`). Runs that carry a label row use the test policy `F6-W4b1-probe` (finding
F6-W4b1-F2). C4: the turbine without a reactivation entry refuses the opening typed.

Two legs (LINE07-X08 ruling 2): `fb04`, FB-04's s05 store (datum 0, no formation data), and
`formation`, the same revision with H2O resolved to s05's record plus l01's Δf h°(ig)
(`compose_support.water_with_formation`), the store Q1.A9 (b)'s 1.3e7 J/kg floor and its
out-of-domain mutation refusal presuppose. The floor and the refusal run on `formation` only.
"""

from __future__ import annotations

import copy
import functools
import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import (  # type: ignore[import-not-found]  # noqa: E402
    stack,
    water_with_formation,
)
from probe_forms import POLICY  # noqa: E402

from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2Problem,
    V2RunRefusedError,
    _compile,
    _material,
    _start,
    _topology,
)
from openflowsheet.material.model import LABEL_INPUTS, MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.phase import contract  # noqa: E402
from openflowsheet.phase.contract import ContractResult, solve  # noqa: E402
from openflowsheet.records.lock import data_lock_sha256  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.std.machines import Turbine  # noqa: E402
from openflowsheet.units_v2 import reactivation  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
)
N, H1, H2 = "S1@mixed~n[H2O]", "S1~h", "S2~h"
#: |Δf h°(H2O, g)|/M ≈ 1.342e7 J/kg (`benchmarks/s10/records.yaml`): Q1.A9 (b)'s floor.
FLOOR: Final = 1.3e7
#: The legs (module docstring): FB-04's datum-0 store; the store with water's formation record.
LEGS: Final = ("fb04", "formation")


def _revision(n: float) -> dict[str, Any]:
    document = copy.deepcopy(FB04)
    for instance in document["instances"]:
        parameters = instance["parameters"]
        if instance["id"] == "feed":
            parameters["t_spec"]["value"] = 300.0
            parameters["p_spec"]["value"] = 101325.0
        elif instance["id"] == "turbine":
            parameters["p_spec"]["value"] = 75000.0
    (spec,) = document["specifications"]
    spec["value"] = n
    return document


def _material_at(n: float, leg: str) -> tuple[Any, Any]:
    """The parsed revision at `n` and its material on the `leg`'s store (`LEGS`): on `formation`
    the revision's H2O is the formation record's SHA."""
    document = _revision(n)
    store = stack()
    if leg == "formation":
        ((component, row),) = zip(
            document["component_set"]["components"],
            water_with_formation(store).document["components"],
            strict=True,
        )
        assert component["id"] == row["id"] == "H2O"
        component["record"] = row["record"]
    parsed = parse(document)
    return parsed, _material(parsed, store, energy_scales(POLICY.as_document()))


def _problem(n: float, leg: str = "fb04") -> V2Problem:
    """The route's problem for the revision at `n` (`run_v2_compiled`'s first steps) on `leg`."""
    parsed, material = _material_at(n, leg)
    topology = _topology(parsed, material)
    solver = material.fresh()
    compiled = _compile(parsed, topology, solver, data_lock_sha256(material.lock.document))
    return V2Problem(compiled, solver[0], topology, POLICY)


def _solve(problem: V2Problem, x0: np.ndarray) -> tuple[ContractResult, int]:
    LABEL_INPUTS.count = 0
    result = solve(problem, x0, POLICY, trace=Trace())
    return result, LABEL_INPUTS.count


def _at(problem: V2Problem, x: Any, vid: str) -> float:
    return float(x[problem.variable_ids.index(vid)])


@functools.cache
def _cold_solve(n: float, leg: str) -> tuple[V2Problem, ContractResult]:
    """The cold solve at `n` on `leg`, once per session (callers copy `x` before writing)."""
    problem = _problem(n, leg)
    start = _start(problem)
    start = problem.reactivate(start, reactivation.labelled_at(problem, start))
    result, _ = _solve(problem, start)
    assert result.outcome == "CONVERGED", result.render()
    return problem, result


def _root(leg: str) -> tuple[V2Problem, np.ndarray]:
    problem, result = _cold_solve(0.0, leg)
    return problem, np.array(result.x, dtype=np.float64)


@pytest.fixture(scope="module")
def root() -> tuple[V2Problem, np.ndarray]:
    return _root("fb04")


@pytest.fixture(scope="module")
def cold() -> tuple[V2Problem, ContractResult]:
    return _cold_solve(1.0, "fb04")


def _warm(problem: V2Problem, x_root: np.ndarray) -> np.ndarray:
    x0 = x_root.copy()
    x0[problem.variable_ids.index(N)] = 1.0
    return x0


def _turbine_seed(x: np.ndarray, leg: str) -> float:
    """`Turbine.reseed`'s outlet value at `x` on a fresh problem, its points opened there."""
    fresh = _problem(1.0, leg)
    (unit,) = (u for u in fresh.units if u.binding.instance == "turbine")
    layout = fresh.layouts["S2"]
    found = reactivation._seed(reactivation._Opening(fresh, x, opens=True), unit, "outlet", layout)
    assert found is not None and found[0] == "unit_code"
    return found[1].h


def _warm_opening(
    leg: str,
) -> tuple[V2Problem, np.ndarray, list[reactivation.Seeded]]:
    root = _root(leg)
    problem = _problem(1.0, leg)
    labelled = reactivation.labelled_at(problem, root[1])
    assert labelled == {H1, H2}
    seeded: list[reactivation.Seeded] = []
    LABEL_INPUTS.count = 0
    x0 = problem.reactivate(_warm(problem, root[1]), labelled, seeded)
    assert LABEL_INPUTS.count == 0
    return problem, x0, seeded


@pytest.mark.parametrize("leg", LEGS)
def test_c2_warm_opening_seeds_s1_causally_and_s2_at_its_restart_counter_0(leg: str) -> None:
    """G1, G3 (F6-W4b3b ruling; X08-R1, LINE07-X08 ruling 1): the warm opening seeds S1
    (`feed_spec`) causally; S2 is dormant there and keeps its label (the outlet trigger), its
    rider `isen_s` released by itself (`isen` reads S1's amounts); attempt 1's opening releases
    S2, bitwise `Turbine.reseed` at that `x`; no label read."""
    root = _root(leg)
    x_root = root[1]
    assert _at(root[0], x_root, H1) == 0.0 and _at(root[0], x_root, H2) == 0.0  # the labels
    problem, x0, seeded = _warm_opening(leg)
    assert [(s.connection, s.kind) for s in seeded] == [("S1", "feed_spec")]
    assert problem.labelled == {H2}
    assert _at(problem, x0, H2) == _at(root[0], x_root, H2)  # not seeded at x0: its label
    causal = _at(problem, _start(_problem(1.0, leg)), H1)  # the causal evaluation at n = 1
    assert _at(problem, x0, H1) == causal  # bitwise
    print(f"C2 {leg}: h_S1 {causal!r}; h_S2 at x0 {_at(problem, x0, H2)!r}")
    hooked: list[tuple[np.ndarray, np.ndarray]] = []
    reopen = problem.reopen

    def spy(x: np.ndarray, present: frozenset[str]) -> np.ndarray:
        found = reopen(x, present)
        if found is not x:
            hooked.append((np.array(x, dtype=np.float64), np.array(found, dtype=np.float64)))
        return found

    problem.reopen = spy  # type: ignore[method-assign]
    result, count = _solve(problem, x0)
    print(f"C2 {leg} warm: {result.outcome} {result.message}; attempts {len(result.attempts)}")
    assert result.outcome == "CONVERGED" and count == 0
    ((x, found),) = hooked  # S2 released once, at attempt 1's opening
    assert _at(problem, found, H2) == _turbine_seed(x, leg)  # bitwise
    print(f"C2 {leg}: h_S2 at its restart {_at(problem, found, H2)!r}")


def test_c2_the_formation_store_composes_on_its_formation_anchor() -> None:
    """LINE07-X08 ruling 2's premise: on `formation`, H2O is anchored `ig` by its formation entry
    under ELEMENTAL-ref-v1, Δ = Δf h° - h_ig(T°), no `anchor_defaulted` (or other anchor_*)
    notice; on `fb04` the shift is the datum (0 J/mol, no formation data)."""
    found = {}
    for leg in LEGS:
        _, provider = _material_at(1.0, leg)[1].fresh()
        described = provider.describe_method()
        assert described.convention == "ELEMENTAL-ref-v1"
        assert not [n.code for n in described.notices if n.code.startswith("anchor_")]
        found[leg] = described
    (formation,) = found["formation"].anchors.items()
    assert formation[0] == "H2O" and formation[1][0] == "ig"
    print(f"formation: anchors {found['formation'].anchors}, shifts {found['formation'].shifts}")
    print(f"fb04: anchors {found['fb04'].anchors}, shifts {found['fb04'].shifts}")
    assert found["fb04"].shifts["H2O"] == -found["fb04"].anchors["H2O"][1].h  # datum 0
    assert found["formation"].shifts["H2O"] < -2.4e5


def test_c2_feed_seed_clears_the_floor() -> None:
    """Q1.A9 (b)'s floor (LINE07-X08 ruling 2) on the formation store: |ĥ_S1| > 1.3e7 J/kg at
    the warm opening (the causal seed, bitwise in the test above)."""
    problem, x0, _ = _warm_opening("formation")
    print(f"floor: h_S1 at the warm opening {_at(problem, x0, H1)!r} J/kg")
    assert abs(_at(problem, x0, H1) - 0.0) > FLOOR


#: Q1.A9's call sites (G1), by the nearest contract frame that reaches a point evaluation.
SITES: Final = {
    "screen": "screen",
    "_open": "opening",
    "reopen": "reopen",
    "_reopen": "reopen",
    "residual": "residual",
    "jacobian": "residual",
    "converged": "closure",
}


def _sited(monkeypatch: pytest.MonkeyPatch) -> tuple[dict[str, int], list[str]]:
    """The counter by call site (`SITES`) and by point id, filled as the solve counts."""
    sites = dict.fromkeys(sorted(set(SITES.values()) | {"other"}), 0)
    named: list[str] = []
    count_label = MaterialModel._count_label_input

    def spy(self: MaterialModel, point_id: str) -> None:
        before = LABEL_INPUTS.count
        count_label(self, point_id)
        if LABEL_INPUTS.count != before:
            named.append(point_id)
            frame = sys._getframe(1)
            while frame is not None and frame.f_code.co_name not in SITES:
                frame = frame.f_back
            sites["other" if frame is None else SITES[frame.f_code.co_name]] += 1

    monkeypatch.setattr(MaterialModel, "_count_label_input", spy)
    return sites, named


@pytest.mark.parametrize("leg", LEGS)
def test_c3_warm_root_same_as_cold(leg: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Q1.A9 (b) (X08-R1 C3): the warm 0 -> 1 start converges to the cold root, no label read
    at any call site (screen, opening, reopen, residual, closure)."""
    cold = _cold_solve(1.0, leg)
    sites, _ = _sited(monkeypatch)
    problem, x0, _ = _warm_opening(leg)
    result, count = _solve(problem, x0)
    cold_x = np.array(cold[1].x, dtype=np.float64)
    warm_x = np.array(result.x, dtype=np.float64)
    worst = float(np.max(np.abs(warm_x - cold_x) / np.maximum(1.0, np.abs(cold_x))))
    print(
        f"C3 {leg} warm 0 -> 1: {result.outcome}, attempts {len(result.attempts)}, count {count} "
        f"{sites}, max rel dx {worst:.3g}"
    )
    assert result.outcome == "CONVERGED", result.render()
    assert count == 0 and not any(sites.values())
    assert result.attempts[-1].signature == cold[1].attempts[-1].signature
    assert worst <= 1e-9


def test_g6_without_the_isen_s_release_the_counter_names_turbine_isen(
    root: tuple[V2Problem, np.ndarray], monkeypatch: pytest.MonkeyPatch
) -> None:
    """G6 (mutation): the rider release disabled (`_reads_flowing`, X08-R1), the contract opens
    `turbine#isen` at the stale `isen_s`, counted and named."""
    monkeypatch.setattr(reactivation, "_reads_flowing", lambda *args: False)
    sites, named = _sited(monkeypatch)
    problem = _problem(1.0)
    x0 = problem.reactivate(_warm(problem, root[1]), reactivation.labelled_at(problem, root[1]))
    assert problem.labelled == {H2}
    LABEL_INPUTS.count = 0
    try:
        result = solve(problem, x0, POLICY, trace=Trace())
        outcome = f"{result.outcome} {result.message}; attempts {len(result.attempts)}"
    except V2RunRefusedError as error:
        outcome = f"refused {error.refusals}"
    print(f"G6: count {LABEL_INPUTS.count} {sites}, points {sorted(set(named))}; {outcome}")
    assert LABEL_INPUTS.count >= 1 and set(named) == {"turbine#isen"}


def test_r1_the_hook_reseeds_a_released_target_without_opening_a_point(
    cold: tuple[V2Problem, ContractResult], monkeypatch: pytest.MonkeyPatch
) -> None:
    """R1 (W2): released = labelled and held by no present form; no `model.open`; unmarked."""
    problem, result = cold
    x = np.array(result.x, dtype=np.float64)
    problem.mark_labelled(frozenset({H2}))
    assert problem.reopen(x, frozenset({"turbine:machine_dormant"})) is x  # held: not released
    monkeypatch.setattr(problem.model, "open", lambda *args: pytest.fail("opened"))
    found = problem.reopen(x, frozenset())
    assert found is not x and problem.labelled == frozenset()
    assert _at(problem, found, H2) == _at(problem, x, H2)  # converged: the seed is the solution
    assert problem.reopen(x, frozenset()) is x  # nothing labelled


def test_r2_a_flipped_form_evaluates_no_point(
    cold: tuple[V2Problem, ContractResult], monkeypatch: pytest.MonkeyPatch
) -> None:
    problem = _problem(1.0)
    run = contract._Run(problem, POLICY)
    x = _start(problem)
    run.frozen, x = contract._open(run, x)
    trial = x.copy()
    # the feed and the turbine go dormant (their outlets, ruling 1's trigger)
    trial[problem.variable_ids.index(N)] = 0.0
    trial[problem.variable_ids.index(N.replace("S1", "S2"))] = 0.0
    monkeypatch.setattr(problem.model, "evaluate", lambda *args: pytest.fail("evaluated"))
    reported, refused = run.screen(trial)
    assert refused is None
    assert [s.value for s in reported if s.coordinate == "zero_flow_form"] == ["present"] * 2
    assert [s for s in reported if s.coordinate == "phase_set"] == [
        s for s in run.frozen if s.coordinate == "phase_set"
    ]


def _mutated(leg: str) -> tuple[V2Problem, np.ndarray]:
    """The label kept (the mutation): no re-seed, at the start or in the contract."""
    root = _root(leg)
    problem = _problem(1.0, leg)
    problem.mark_labelled(reactivation.labelled_at(problem, root[1]))
    problem.reopen = lambda x, present: x  # type: ignore[method-assign]
    x0 = _warm(problem, root[1])
    assert _at(problem, x0, H1) == 0.0
    return problem, x0


@pytest.mark.parametrize("leg", LEGS)
def test_c2_mutation_keeping_the_label_counts(leg: str) -> None:
    """Q1.A9's mutation control, the counter (LINE07-X08 ruling 2): count >= 1 on both legs."""
    problem, x0 = _mutated(leg)
    result, count = _solve(problem, x0)
    print(f"C2 {leg} mutation: {result.outcome}, message {result.message!r}, count {count}")
    assert count >= 1  # X08-R1: on `fb04` the solve recovers (CONVERGED); the counter signals


def test_c2_mutation_keeping_the_label_is_refused_out_of_domain() -> None:
    """Q1.A9 (b)'s mutation control on the formation store (LINE07-X08 ruling 2): keeping the
    label, the warm opening evaluates S1 at ĥ = +0.0 J/kg, 1.34e7 J/kg above the ideal gas at
    298.15 K: counted, and the opening is refused out of the method's domain (`contract.solve`
    returns EVALUATION_ERROR for a `DomainError` at the opening only): the turbine's inlet point
    reads S1's h and finds no T in iapws95's box."""
    problem, x0 = _mutated("formation")
    result, count = _solve(problem, x0)
    print(f"C2 formation mutation: {result.outcome}, message {result.message!r}, count {count}")
    assert count >= 1
    assert result.outcome == "EVALUATION_ERROR" and result.attempts == ()
    assert result.message.startswith("opening: turbine#in: no root in [273.16, 1273.15] K: r = ")


@pytest.mark.xfail(
    strict=True,
    reason="F6-W4b3d: does not hold as written: at the warm start S2 does not flow (dormant and "
    "labelled under ruling 1's outlet trigger), so the caller's re-seed releases nothing; the "
    "release is at attempt 1's restart, where the turbine's `t_seed` (Q1.R6 (2)) seeds it (X08-R1: "
    "end to end CONVERGED in 3 attempts, count 0). The refusal is proved on the probe mixer at "
    "its restart (`test_reactivation_probes.py`, C2)",
)
def test_c4_an_outlet_no_kind_seeds_refuses_the_opening(
    root: tuple[V2Problem, np.ndarray], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Turbine, "reactivation", {})
    problem = _problem(1.0)
    labelled = reactivation.labelled_at(problem, root[1])
    with pytest.raises(V2RunRefusedError) as error:
        problem.reactivate(_warm(problem, root[1]), labelled)
    assert [(c.code, dict(c.params)) for c in error.value.refusals] == [
        ("reactivation_seed_unavailable", {"connection": "S2"})
    ]


def test_a_cold_start_seeds_nothing_and_keeps_the_start_bitwise() -> None:
    problem = _problem(0.0)
    start = _start(problem)
    seeded: list[reactivation.Seeded] = []
    found = problem.reactivate(start, reactivation.labelled_at(problem, start), seeded)
    assert seeded == []
    assert found.tobytes() == start.tobytes()
    assert problem.labelled == {H1, H2}


def test_p1_every_std_point_reading_an_h_takes_that_ports_amounts() -> None:
    """Ruling premise P1 over every `std.*` unit (F6-W4b3c, W2): a point whose inputs include a
    port's `h` takes that port's amounts; a point's own-variable input is either tied to a
    parameter by its `tie_<name>` row (a specification value, never a label) or written with
    the unit's `unit_code` outlet seed (`reactivation.riders`, ruling open item 1's default)."""
    from openflowsheet.std import feed, machines, sink

    riders: dict[str, set[str]] = {}
    units = {"feed": feed.MANIFEST, "turbine": machines.TURBINE_MANIFEST, "sink": sink.MANIFEST}
    for unit, manifest in units.items():
        parameters = {p["name"] for p in manifest.get("parameters", ())}
        rows = {r["id"]: r["statement"] for r in manifest["rows"]}
        kinds = {e["kind"] for e in (manifest.get("reactivation") or {}).values()}
        for point in manifest.get("state_points", ()):
            port = point["amounts"]["port"]
            inputs = point.get("inputs") or [{"port": port}] * len(point["spec"])
            for (field, _), source in zip(point["spec"], inputs, strict=True):
                if field == "h":
                    assert source == {"port": port}, (unit, point["id"])
                if "variable" in source:
                    name = source["variable"]
                    tied = any(p in rows.get(f"tie_{name}", "") for p in parameters)
                    if not tied:
                        assert "unit_code" in kinds, (unit, point["id"], name)
                        riders.setdefault(unit, set()).add(name)
    assert riders == {"turbine": {"isen_s"}}
