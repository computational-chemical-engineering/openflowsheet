"""W3-WO4 (`docs/derivations/W3-cycle-start.md` §4, §5): declared tear seeds on the v2 route.

A material connection with a non-empty `initialization_hint` is a declared tear (W4-D1): `_start`
sets its state from the hint before propagation and never overwrites it, so a cycle starts; the
solve stays one EO block (D-S2). The synthetic loop of §5: `f` (`std.feed`, z = 0.3, 0.3, 0.4,
F = 1 mol/s, 320 K, 1e5 Pa) -> `s1` -> `m` (`std.mixer`, inlets `s1`, `s4`) -> `s2` -> `sp`
(`std.splitter`, 0.4 to `s4a`) -> `s4a` -> `v` (`std.valve`, 9e4 Pa) -> `s4` -> `m`; `sp` ->
`s3` -> `k` (`std.sink`), under `composed.wilson-ig-v2`; the tear is `s4`. Gates C6 to C14.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_tear_seeds import TearSeed, hint_seeds  # noqa: E402
from openflowsheet.compile.structure_v2 import configuration_sha256  # noqa: E402
from openflowsheet.material.model import MaterialModel  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import content_hash  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2 import reactivation  # noqa: E402

METHOD: Final = "composed.wilson-ig-v2"
PR: Final = "cubic.pr-v1"
COMPONENTS: Final = ("CH3OH", "C2H5OH", "H2O")
Z: Final = (0.3, 0.3, 0.4)
F: Final = 1.0
#: The registered seed of C10: 1.5 x the converged recycle, 330 K, 9e4 Pa (liquid).
SEED: Final = ((0.3, 0.3, 0.4), 330.0, 9.0e4)
CYCLE: Final = Coded(
    "construct_unavailable", {"construct": "initializer:cycle", "foundation": "F6-WO5"}
)


class _StopError(Exception):
    """Raised after `_start` to read x0 without a solve."""


def _quantity(kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": list(dimension_of(kind)),
        "meaning": "W3-WO4 synthetic loop start guess",
        "role": "free",
    }


def _hint(
    amounts: tuple[float | None, ...] = SEED[0],
    t: float | None = SEED[1],
    p: float | None = SEED[2],
    connection: str = "s4",
    components: tuple[str, ...] = COMPONENTS,
) -> dict[str, Any]:
    hint = {
        f"{connection}@{cm.SUBSTREAM}~n[{c}]": _quantity("molar_flow", "mol/s", a)
        for c, a in zip(components, amounts, strict=True)
        if a is not None
    }
    if t is not None:
        hint[f"{connection}~T"] = _quantity("temperature", "K", t)
    if p is not None:
        hint[f"{connection}~P"] = _quantity("pressure", "Pa", p)
    return hint


def _registry() -> Any:
    return cm._builtin_registry()  # noqa: SLF001


def _case(unit_id: str, method_id: str = METHOD) -> dict[str, Any]:
    registry = _registry()
    unit = registry.resolve("unit_model", unit_id)
    method = registry.resolve("property_method", method_id)
    return cm.case_revision(unit, method, cm.load_bases()[method_id])


def _components(method_id: str) -> tuple[str, ...]:
    return tuple(c["id"] for c in cm.load_bases()[method_id]["components"])


def _loop(hint: Any = None, *, hinted: bool = True, method_id: str = METHOD) -> dict[str, Any]:
    """§5's synthetic loop; `hint` on `s4` when `hinted` (None writes `null`). On another method
    (C9's one-component seed) the feed takes that method's three components at z."""
    registry = _registry()
    document = _case("std.splitter", method_id)

    def instance(name: str, model: str, parameters: dict[str, Any]) -> dict[str, Any]:
        return cm._instance(name, registry.resolve("unit_model", model), parameters)  # noqa: SLF001

    fixed = cm._quantity  # noqa: SLF001
    document["instances"] = [
        instance(
            "f",
            "std.feed",
            {
                "t_spec": fixed("temperature", "K", 320.0, "feed T"),
                "p_spec": fixed("pressure", "Pa", 1.0e5, "feed P"),
            },
        ),
        instance("m", "std.mixer", {}),
        instance(
            "sp", "std.splitter", {"split_fraction": fixed("dimensionless", "1", 0.4, "recycle")}
        ),
        instance("v", "std.valve", {"p_spec": fixed("pressure", "Pa", 9.0e4, "valve P")}),
        instance("k", "std.sink", {}),
    ]
    connection = cm._connection  # noqa: SLF001
    document["connections"] = [
        connection("s1", ("f", "outlet"), ("m", "inlet")),
        connection("s2", ("m", "outlet"), ("sp", "inlet")),
        connection("s4a", ("sp", "outlet"), ("v", "inlet")),
        connection("s3", ("sp", "outlet"), ("k", "inlet")),
        connection("s4", ("v", "outlet"), ("m", "inlet")),
    ]
    document["specifications"] = [
        {
            "id": f"n_s1_{c}",
            "target": {"variable": f"s1@{cm.SUBSTREAM}~n[{c}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": z * F,
            "tolerance": {"absolute": 1e-9},
            "role": "fixed",
            "provenance": "W3-WO4 synthetic loop feed",
        }
        for c, z in zip(_components(method_id), Z, strict=True)
    ]
    if hinted:
        document["connections"][4]["initialization_hint"] = hint
    return document


def _run(document: dict[str, Any]) -> Any:
    return route.run_v2_compiled(document, cm._store(), F6_COMPILED_V1)  # noqa: SLF001


def _refusals(document: dict[str, Any]) -> tuple[Coded, ...]:
    with pytest.raises(route.V2RunRefusedError) as refused:
        _run(document)
    return refused.value.refusals


@pytest.fixture
def start(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """`x0(document) -> (problem, {vid: x0 value})`: `_start` only, no solve."""
    original = route._start  # noqa: SLF001
    seen: list[tuple[Any, np.ndarray]] = []

    def stopped(problem: Any) -> np.ndarray:
        seen.append((problem, original(problem)))
        raise _StopError

    monkeypatch.setattr(route, "_start", stopped)

    def x0(document: dict[str, Any]) -> tuple[Any, dict[str, float]]:
        with pytest.raises(_StopError):
            _run(document)
        problem, values = seen.pop()
        return problem, dict(zip(problem.variable_ids, (float(v) for v in values), strict=True))

    yield x0


def _ids(connection: str, components: tuple[str, ...] = COMPONENTS) -> tuple[list[str], str, str]:
    amounts = [f"{connection}@{cm.SUBSTREAM}~n[{c}]" for c in components]
    return amounts, f"{connection}~h", f"{connection}~P"


def _bits(value: float) -> bytes:
    return np.float64(value).tobytes()


# -- C6: no tear, no change --


@pytest.mark.parametrize("variant", ["absent", "null", "empty"])
def test_c6_a_cycle_without_a_declared_tear_is_refused_as_before(variant: str) -> None:
    if variant == "absent":
        document = _loop(hinted=False)
    else:
        document = _loop(None if variant == "null" else {})
    assert _refusals(document) == (CYCLE,)


# -- C12: refusals --


def _invalid(*keys: str, connection: str = "s4") -> tuple[Coded, ...]:
    return tuple(
        Coded("initialization_hint_invalid", {"connection": connection, "key": key}) for key in keys
    )


def _with(**changes: Any) -> dict[str, Any]:
    hint = _hint()
    for key, value in changes.items():
        if value is None:
            del hint[key.replace("__", "~")]
        else:
            hint[key.replace("__", "~")] = value
    return hint


C12: Final = {
    "unknown key": (_with(s4__Q=_quantity("heat_rate", "W", 1.0)), _invalid("s4~Q")),
    "T absent": (_with(s4__T=None), _invalid("s4~T")),
    "P absent": (_with(s4__P=None), _invalid("s4~P")),
    "T of kind pressure": (_with(s4__T=_quantity("pressure", "Pa", 330.0)), _invalid("s4~T")),
    "unit refused": (
        _with(s4__T={**_quantity("temperature", "K", 330.0), "unit": "furlong"}),
        _invalid("s4~T"),
    ),
    "amount < 0": (
        _hint(amounts=(0.3, -1.0, 0.4)),
        _invalid(f"s4@{cm.SUBSTREAM}~n[C2H5OH]"),
    ),
    "T = 0": (_hint(t=0.0), _invalid("s4~T")),
    "P = 0": (_hint(p=0.0), _invalid("s4~P")),
    "several, key order": (
        _with(
            s4__T=None,
            s4__P=_quantity("pressure", "Pa", -1.0),
            s4__Q=_quantity("heat_rate", "W", 1.0),
        ),
        _invalid("s4~P", "s4~Q", "s4~T"),
    ),
}


@pytest.mark.parametrize("name", list(C12))
def test_c12_a_hint_the_start_cannot_read_is_refused_typed(name: str) -> None:
    hint, expected = C12[name]
    assert _refusals(_loop(copy.deepcopy(hint))) == expected


def test_c12_a_hint_on_an_energy_connection_is_unassigned() -> None:
    """A hint off a material connection is unassigned. The connection joins one port to itself,
    which admission refuses first (`port_multiplicity_unsupported`, F6-WO7c), so the reader's own
    refusal is asserted on the reader."""
    document = _case("std.heater")
    document["connections"].append(
        {
            "id": "E1",
            "kind": "energy",
            "from": {"instance": "unit", "port": "duty"},
            "to": {"instance": "unit", "port": "duty"},
            "definition": "heat-v1",
            "initialization_hint": {"E1~Q": _quantity("heat_rate", "W", 1.0)},
        }
    )
    twice = Coded("port_multiplicity_unsupported", {"connection": "E1", "port": "unit.duty"})
    # the connected port has no variable for the case's own `q_unit` to specify (S1-R6)
    unowned = Coded("specification_target_unknown", {"specification": "q_unit"})
    assert _refusals(document) == (twice, unowned)
    seeds, refusals = hint_seeds(document, {})
    assert seeds == {}
    assert refusals == [
        Coded(
            "construct_unavailable",
            {"construct": "initialization_hint:E1", "foundation": "unassigned"},
        )
    ]


# -- C14: the hint is part of the revision's identity --


def test_c14_the_hint_moves_content_hash_and_configuration_and_removal_restores_them() -> None:
    hintless = _loop(hinted=False)
    seeded = _loop(_hint())
    warmer = _loop(_hint(t=340.0))
    removed = copy.deepcopy(warmer)
    del removed["connections"][4]["initialization_hint"]
    base = (content_hash(hintless), configuration_sha256(hintless))
    first = (content_hash(seeded), configuration_sha256(seeded))
    second = (content_hash(warmer), configuration_sha256(warmer))
    assert first[0] != base[0] and first[1] != base[1]
    assert second[0] != first[0] and second[1] != first[1]
    assert (content_hash(removed), configuration_sha256(removed)) == base


# -- C7 to C9: the seed at x0 --


def _feed_h(start: Any, amounts: tuple[float, ...], t: float, p: float) -> float:
    """The ĥ `_start` gives a `std.feed` outlet at (n, T, P) in a feed -> sink revision (the
    compiled feed point and `point_enthalpy_flow`): C7's independent path."""
    document = _case("std.valve")
    registry = _registry()
    document["instances"] = [
        cm._instance(  # noqa: SLF001
            "f",
            registry.resolve("unit_model", "std.feed"),
            {
                "t_spec": cm._quantity("temperature", "K", t, "T"),  # noqa: SLF001
                "p_spec": cm._quantity("pressure", "Pa", p, "P"),  # noqa: SLF001
            },
        ),
        cm._instance("k", registry.resolve("unit_model", "std.sink"), {}),  # noqa: SLF001
    ]
    document["connections"] = [cm._connection("o", ("f", "outlet"), ("k", "inlet"))]  # noqa: SLF001
    document["specifications"] = [
        {
            "id": f"n_o_{c}",
            "target": {"variable": f"o@{cm.SUBSTREAM}~n[{c}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": a,
            "tolerance": {"absolute": 1e-9},
            "role": "fixed",
            "provenance": "C7 feed",
        }
        for c, a in zip(COMPONENTS, amounts, strict=True)
    ]
    _, x0 = start(document)
    return x0["o~h"]


def test_c7_the_seed_is_the_hints_amounts_and_p_and_its_enthalpy(start: Any) -> None:
    amounts, t, p = SEED
    _, x0 = start(_loop(_hint()))
    ids, h_id, p_id = _ids("s4")
    assert [_bits(x0[i]) for i in ids] == [_bits(a) for a in amounts]
    assert _bits(x0[p_id]) == _bits(p)
    expected = _feed_h(start, amounts, t, p)
    assert abs(x0[h_id] - expected) <= 1e-12 * abs(expected) + 1e-9


def test_c8_the_tear_is_never_overwritten(start: Any) -> None:
    problem, x0 = start(_loop(_hint()))
    ids, h_id, p_id = _ids("s4")
    seed = route._TearSeeding(problem).state("s4", problem.topology.seeds["s4"])  # noqa: SLF001
    assert [_bits(x0[v]) for v in (*ids, h_id, p_id)] == [_bits(v) for v in seed]
    # the valve's propagated outlet (s4a's amounts and ĥ at 9e4 Pa) differs: the guard held
    upstream, _, _ = _ids("s4a")
    assert [x0[v] for v in upstream] != [x0[v] for v in ids]
    # the valve owns no variable, so its `initialize` wrote nothing into x0
    (index,) = (i for i, u in enumerate(problem.topology.units) if u.binding.instance == "v")
    assert problem.compiled.declarations[index].owned_variables == ()


def test_c9_omitted_amounts_are_plus_zero_and_a_dormant_seed_opens_no_point(
    start: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    # one carried amount given: on cubic.pr-v1 (W, H, HO), since composed.wilson-ig-v2 refuses
    # any TP point with one component present, a feed's as a seed's (DECISION W3-WO4-3)
    components = _components(PR)
    ids, h_id, p_id = _ids("s4", components)
    hint = _hint(amounts=(None, None, 0.4), t=350.0, components=components)
    _, x0 = start(_loop(hint, method_id=PR))
    for v in ids[:2]:
        assert x0[v] == 0.0 and math.copysign(1.0, x0[v]) == 1.0
    assert x0[ids[2]] == 0.4
    assert math.isfinite(x0[h_id])

    ids, h_id, p_id = _ids("s4")

    calls: list[int] = []
    detached = MaterialModel.detached

    def counted(self: MaterialModel) -> MaterialModel:
        calls.append(1)
        return detached(self)

    monkeypatch.setattr(MaterialModel, "detached", counted)
    problem, x0 = start(_loop(_hint(amounts=(None, None, None))))
    assert [_bits(x0[v]) for v in ids] == [_bits(0.0)] * 3
    assert _bits(x0[h_id]) == _bits(0.0)
    assert _bits(x0[p_id]) == _bits(SEED[2])
    assert calls == []


@pytest.mark.xfail(
    strict=True,
    reason="C9 MISS (finding W3-WO4-F1): `labelled_at` lists the targets of present forms only; a "
    "dormant tear whose source unit's inlet flows has no present form, so its ĥ label is not "
    "listed and reactivation does not see it (design lane)",
)
def test_c9_a_dormant_seeds_h_is_listed_by_labelled_at(start: Any) -> None:
    _, h_id, _ = _ids("s4")
    problem, x0 = start(_loop(_hint(amounts=(None, None, None))))
    values = np.array([x0[v] for v in problem.variable_ids], dtype=np.float64)
    assert h_id in reactivation.labelled_at(problem, values)


def test_c9_the_loop_from_a_dormant_seed_is_verified() -> None:
    """Finding W3-WO4-F1's evidence: from the dormant seed the loop still closes (the mixer's
    energy row weights the label by the zero amounts, the valve's ĥ row is linear)."""
    run = _run(_loop(_hint(amounts=(None, None, None))))
    assert run.certificate.as_document()["verification_status"] == "VERIFIED"
    assert len(run.result.attempts) == 1


# -- C10, C13: EO closes the loop, deterministically --


def _closed_form() -> dict[str, float]:
    """§5's converged loop, amounts by id."""
    found = {}
    for connection, factor in (("s1", 1.0), ("s2", 1.0 / 0.6), ("s3", 1.0), ("s4a", 2.0 / 3.0)):
        for c, z in zip(COMPONENTS, Z, strict=True):
            found[f"{connection}@{cm.SUBSTREAM}~n[{c}]"] = factor * z * F
    for c, z in zip(COMPONENTS, Z, strict=True):
        found[f"s4@{cm.SUBSTREAM}~n[{c}]"] = 2.0 / 3.0 * z * F
    return found


def test_c10_one_eo_solve_closes_the_loop_from_the_registered_seed() -> None:
    run = _run(_loop(_hint()))
    assert run.certificate.as_document()["verification_status"] == "VERIFIED"
    assert run.result.converged
    x = run.state()
    tau_n = route._tolerance(F6_COMPILED_V1, "molar_flow")  # noqa: SLF001
    for vid, expected in _closed_form().items():
        assert abs(x[vid] - expected) <= max(1e-9 * F, 10.0 * tau_n), vid
    tau_e = run.problem.declared_tolerance["m.mix_energy"]
    layouts = run.problem.topology.layouts
    m_min = min(
        route._mass(layouts[c], [x[v] for v in _ids(c)[0]])  # noqa: SLF001
        for c in ("s2", "s4a", "s4")
    )
    h_feed = x["s1~h"]
    for connection in ("s2", "s3", "s4a", "s4"):
        assert abs(x[f"{connection}~h"] - h_feed) <= 10.0 * tau_e / m_min, connection
    for connection in ("s1", "s2", "s3", "s4a"):
        assert _bits(x[f"{connection}~P"]) == _bits(1.0e5)
    assert _bits(x["s4~P"]) == _bits(9.0e4)


def _state_shas(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in sorted(node.items()):
            if key == "state_sha256" and isinstance(value, str):
                yield value
            else:
                yield from _state_shas(value)
    elif isinstance(node, list):
        for value in node:
            yield from _state_shas(value)


def digests() -> dict[str, Any]:
    """C13's numbers of one C10 run: sha256 of x0, of result.x and every R0 `state_sha256`."""
    seen: list[np.ndarray] = []
    original = route._start  # noqa: SLF001

    def recorded(problem: Any) -> np.ndarray:
        x0 = original(problem)
        seen.append(x0.copy())
        return x0

    route._start = recorded  # noqa: SLF001
    try:
        run = _run(_loop(_hint()))
    finally:
        route._start = original  # noqa: SLF001
    sha = hashlib.sha256
    return {
        "x0": sha(np.ascontiguousarray(seen[0], dtype=np.float64).tobytes()).hexdigest(),
        "x": sha(np.ascontiguousarray(run.result.x, dtype=np.float64).tobytes()).hexdigest(),
        "state_sha256": {name: list(_state_shas(a)) for name, a in sorted(run.artifacts.items())},
    }


def test_c13_two_fresh_processes_give_the_same_start_solution_and_r0() -> None:
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT)])}
    found = [
        subprocess.run(
            [sys.executable, str(Path(__file__)), "--digests"],
            capture_output=True,
            text=True,
            check=True,
            cwd=ROOT,
            env=env,
        ).stdout
        for _ in range(2)
    ]
    first, second = (json.loads(text.strip().splitlines()[-1]) for text in found)
    assert first == second
    assert any(first["state_sha256"].values())


# -- C11: a hint on an acyclic connection --


def test_c11_a_hint_on_an_acyclic_outlet_starts_there_and_the_case_verifies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = _case("std.heater")
    converged = _run(copy.deepcopy(document))
    assert converged.result.converged
    x = converged.state()
    ids = [f"O1@{cm.SUBSTREAM}~n[{c}]" for c in COMPONENTS]
    amounts = tuple(x[v] for v in ids)
    p, h_out = x["O1~P"], x["O1~h"]
    seeding = route._TearSeeding(converged.problem)  # noqa: SLF001

    def above(t: float) -> bool:
        return seeding.state("O1", TearSeed(amounts, t, p))[-2] > h_out

    lo, hi = 300.0, 400.0  # the method's domain; ĥ rises with T at fixed P (vapour)
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if above(mid) else (mid, hi)
    t_out = 0.5 * (lo + hi)
    hint = {v: _quantity("molar_flow", "mol/s", a) for v, a in zip(ids, amounts, strict=True)}
    hint["O1~T"] = _quantity("temperature", "K", t_out + 20.0)
    hint["O1~P"] = _quantity("pressure", "Pa", p)
    document["connections"][1]["initialization_hint"] = hint
    original = route._start  # noqa: SLF001
    seen: list[tuple[Any, np.ndarray]] = []

    def recorded(problem: Any) -> np.ndarray:
        seen.append((problem, original(problem)))
        return seen[-1][1].copy()

    monkeypatch.setattr(route, "_start", recorded)
    run = _run(document)
    assert run.certificate.as_document()["verification_status"] == "VERIFIED"
    problem, values = seen[0]
    x0 = dict(zip(problem.variable_ids, (float(v) for v in values), strict=True))
    seed = route._TearSeeding(problem).state("O1", problem.topology.seeds["O1"])  # noqa: SLF001
    assert [_bits(x0[v]) for v in (*ids, "O1~h", "O1~P")] == [_bits(v) for v in seed]
    assert x0["O1~h"] > h_out


if __name__ == "__main__" and sys.argv[1:] == ["--digests"]:
    print(json.dumps(digests(), sort_keys=True))
