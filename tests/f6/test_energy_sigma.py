"""LINE07 F6-WO7c, L07-SPEC1 S1.1 and S1.2: the sign of an energy connection's ends and the
direction rule waived for energy connections only (S1-R2, S1-R3).

Expected values: `docs/derivations/scripts/l07_spec1_reference.json` (`cases.sigma`); the
validation context is F2's (`tests/fixtures/schemas/v2/context.yaml`).
"""

from __future__ import annotations

import copy
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

from openflowsheet.material.vid import VariableId
from openflowsheet.revision_v2 import parse, validate
from openflowsheet.units_v2 import energy

#: The module, which the package's `validate` function shadows.
validation: Final = sys.modules[validate.__module__]

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))

from test_f2_revision_v2 import V2, _yaml, context  # noqa: E402

REFERENCE: Final = ROOT / "docs/derivations/scripts/l07_spec1_reference.json"
ROWS: Final = {
    tuple(key.split("/")): float(value)
    for key, value in json.loads(REFERENCE.read_text())["cases"]["sigma"].items()
}
CONFLICT: Final = "port_direction_conflict"


def _agrees(sigma: Callable[[str, str], float]) -> bool:
    return all(sigma(*row) == value for row, value in ROWS.items())


def test_s1_1_sigma_is_the_registered_table() -> None:
    assert len(ROWS) == 4
    assert _agrees(energy.sigma)


@pytest.mark.parametrize("swapped", sorted(ROWS))
def test_s1_1_mutation_a_swapped_row_fails(swapped: tuple[str, str]) -> None:
    def mutant(end: str, direction: str) -> float:
        value = energy.sigma(end, direction)
        return -value if (end, direction) == swapped else value

    assert not _agrees(mutant)


@pytest.mark.parametrize(("end", "direction"), sorted(ROWS))
def test_s1_r4_the_from_unit_gives_what_the_to_unit_takes(end: str, direction: str) -> None:
    """S1-R4: a port's D4.1 heat input (an outlet port's is minus its quantity) is -`~Q` at the
    `from` end and +`~Q` at the `to` end, whatever the port's direction."""
    into = energy.sigma(end, direction) * (1.0 if direction == "inlet" else -1.0)
    assert into == (1.0 if end == "to" else -1.0)


def _found(source: tuple[str, str], target: tuple[str, str]) -> list[tuple[str, dict[str, Any]]]:
    """F2's errors of the crystallizer fixture with a second `cryst` and `util` and with `Q1`
    from `source` to `target`."""
    document = _yaml(V2 / "process_revision" / "valid" / "crystallizer.yaml")
    for ident in ("cryst", "util"):
        (found,) = (i for i in document["instances"] if i["id"] == ident)
        document["instances"].append({**copy.deepcopy(found), "id": f"{ident}2"})
    (q1,) = (c for c in document["connections"] if c["id"] == "Q1")
    for end, (instance, port) in (("from", source), ("to", target)):
        q1[end] = {"instance": instance, "port": port}
    errors, _ = validate(parse(document), context())
    return [(e.code, dict(e.params)) for e in errors]


SPELLINGS: Final = {
    "outlet-inlet": (("util", "q"), ("cryst", "heat")),
    "inlet-inlet": (("cryst", "heat"), ("cryst2", "heat")),
    "inlet-outlet": (("cryst", "heat"), ("util", "q")),
    "outlet-outlet": (("util", "q"), ("util2", "q")),
}


@pytest.mark.parametrize("spelling", sorted(SPELLINGS))
def test_s1_2_an_energy_connection_joins_ports_of_any_direction(spelling: str) -> None:
    found = _found(*SPELLINGS[spelling])
    assert CONFLICT not in {code for code, _ in found}
    # the four spellings differ in nothing F2 judges
    assert found == _found(*SPELLINGS["outlet-inlet"])


def _reversed_material() -> list[str]:
    document = _yaml(V2 / "process_revision" / "valid" / "crystallizer.yaml")
    (s5,) = (c for c in document["connections"] if c["id"] == "S5")
    s5["from"], s5["to"] = s5["to"], s5["from"]
    errors, _ = validate(parse(document), context())
    return [str(e.params["port"]) for e in errors if e.code == CONFLICT]


def test_s1_2_a_material_connection_from_an_inlet_port_is_still_refused() -> None:
    assert _reversed_material() == ["cryst.out", "sink.in"]


def test_s1_2_mutation_the_waiver_on_every_kind_fails_the_material_clause(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(validation, "_UNDIRECTED", frozenset({"energy", "material", "signal"}))
    assert _reversed_material() == []


def test_the_ids_are_the_vid_renderings() -> None:
    assert energy.energy_variable_id("Q1", "heat-v1") == VariableId(("Q1",), "Q").render()
    assert energy.energy_variable_id("W1", "work-v1") == VariableId(("W1",), "W").render()
    for port, field in (("duty", "Q"), ("work", "W")):
        found = energy.EnergyPort("T/E-1", port, 1.0).variable
        assert found == VariableId(("T", "E-1"), field, (port,)).render()


def test_the_verifier_does_not_import_the_compiler_s_sigma() -> None:
    """S1-R2's one function is the compiler's; the verifier states the sign itself."""
    sources = (ROOT / "src/openflowsheet/verify").glob("*.py")
    assert not [
        p.name
        for p in sources
        if re.search(r"^\s*(from|import) .*units_v2.*energy", p.read_text(), re.M)
    ]
