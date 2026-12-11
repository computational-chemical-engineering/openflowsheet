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
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.compile.structure_v2 import configuration_sha256  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import content_hash  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402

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
    """Admission refuses every energy connection first (`energy:<c>`, F6-WO7), so the reader's own
    refusal is asserted on the reader: a hint off a material connection is unassigned."""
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
    energy = Coded("construct_unavailable", {"construct": "energy:E1", "foundation": "F6-WO7"})
    assert _refusals(document) == (energy,)
    seeds, refusals = route._hint_seeds(document, {})  # noqa: SLF001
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
