"""F7-WO1 (ADR 0066 D3, D4, Amendment 1 A-1, A-3b): holdup kinds, the differential map of the
compiled metadata, the `state_rate` accumulation and the four quantity kinds.

The invalid metadata fixtures (`differential_map_*.json`) are in K01's fixture directory, whose
own suite asserts that each is rejected; here each is refused for the reason in its name.
"""

from __future__ import annotations

import copy
import json
import re
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from openflowsheet.compiled import DifferentialPair
from openflowsheet.numerics.ptc import PTC_ROW_SIGN
from openflowsheet.orchestrator.mass import RegionMass, resolve_mass
from openflowsheet.registry import ExtensionPackage, Registry, discovery
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2.parse import parse
from openflowsheet.schema_check import schema_errors
from openflowsheet.serialize import (
    DocumentError,
    check_metadata_document,
    metadata_from_document,
    metadata_to_document,
)
from openflowsheet.units import KIND_LOWER_BOUNDS_EXCLUSIVE, KIND_SI_UNITS, KINDS, check_quantity
from openflowsheet.units_v2.manifest import SEEDED_HOLDUP_KINDS

ROOT = Path(__file__).resolve().parents[2]
METADATA = ROOT / "tests" / "fixtures" / "schemas" / "compiled_problem_metadata"
METADATA_SCHEMA = "compiled-problem-metadata.schema.json"
INVALID_MAPS = sorted((METADATA / "invalid").glob("differential_map_*.json"))
#: The reasons of the note's item 2, `empty` of its item 1, and two of F7-REVIEW-A, A4.
REASONS = {
    "empty",
    "unknown_row",
    "unknown_column",
    "repeated_row",
    "repeated_column",
    "order",
    "accumulation",
    "holdup_kind",
    "unpaired_row",
}
NEW_KINDS = {
    "volume": ("m3", (3, 0, 0, 0, 0, 0, 0)),
    "time": ("s", (0, 0, 1, 0, 0, 0, 0)),
    "amount": ("mol", (0, 0, 0, 0, 1, 0, 0)),
    "energy": ("J", (2, 1, -2, 0, 0, 0, 0)),
}
PAIRS = [
    {"row": "bal_A", "column": "l_A", "kind": "holdup", "holdup_kind": "amount"},
    {"row": "bal_B", "column": "l_B", "kind": "holdup", "holdup_kind": "amount"},
    {"row": "energy", "column": "hL_A", "kind": "holdup", "holdup_kind": "internal_energy"},
    {"row": "tspec", "column": "T", "kind": "rate_state", "holdup_kind": None},
]


def _load(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    document.pop("_why_invalid", None)
    return document


def _dynamic() -> dict[str, Any]:
    """The rows of the invalid fixtures, with the map each of them spoils, under a v2 version."""
    document = _load(METADATA / "invalid" / "differential_map_order.json")
    document["model_version"] = "FSR2-" + "c" * 12 + "@" + "5" * 64
    document["differential_map"] = copy.deepcopy(PAIRS)
    return document


# -- The map in the metadata ------------------------------------------------------------------


def test_a_document_with_a_map_round_trips() -> None:
    document = _dynamic()
    assert schema_errors(METADATA_SCHEMA, document) == []
    check_metadata_document(document)
    metadata = metadata_from_document(document)
    assert metadata.differential_map is not None
    assert metadata.differential_map[3] == DifferentialPair("tspec", "T", "rate_state", None)
    assert metadata_to_document(metadata) == document


def test_a_steady_document_has_no_map_member() -> None:
    document = _load(METADATA / "valid" / "syn001_lifted.json")
    metadata = metadata_from_document(document)
    assert metadata.differential_map is None
    assert "differential_map" not in metadata_to_document(metadata)


def _reason(path: Path) -> str:
    """The reason that a fixture's name begins with."""
    name = path.stem.removeprefix("differential_map_")
    return next(reason for reason in REASONS if name.startswith(reason))


def test_there_is_a_fixture_for_every_reason() -> None:
    assert {_reason(path) for path in INVALID_MAPS} == REASONS


def test_a_balance_without_a_pair_is_a_steady_unit_s() -> None:
    """ADR 0066 A-3: the row stays algebraic, so only a `state_rate` row must be in the map."""
    document = _dynamic()
    document["differential_map"] = [p for p in PAIRS if p["row"] == "tspec"]
    check_metadata_document(document)


@pytest.mark.parametrize("path", INVALID_MAPS, ids=lambda path: path.stem)
def test_each_invalid_map_is_refused_for_its_reason(path: Path) -> None:
    refusal = f"differential_map_invalid({_reason(path)})"
    with pytest.raises(DocumentError, match=re.escape(refusal)):
        check_metadata_document(_load(path))


def test_an_empty_map_cannot_be_constructed() -> None:
    metadata = metadata_from_document(_dynamic())
    with pytest.raises(ValueError, match=re.escape("differential_map_invalid(empty)")):
        replace(metadata, differential_map=())


@pytest.mark.parametrize(("kind", "holdup_kind"), [("holdup", None), ("rate_state", "amount")])
def test_a_holdup_kind_belongs_to_a_holdup_pair_only(kind: Any, holdup_kind: str | None) -> None:
    with pytest.raises(ValueError, match="holdup_kind"):
        DifferentialPair("r", "c", kind, holdup_kind)
    document = _dynamic()
    document["differential_map"][0].update(kind=kind, holdup_kind=holdup_kind)
    assert schema_errors(METADATA_SCHEMA, document)


# -- `state_rate` and pseudo-time stepping ------------------------------------------------------


def test_a_state_rate_row_gets_no_mass_entry() -> None:
    """The row keeps its orientation (sigma +1) and the pseudo-time mass has no entry on it."""
    assert PTC_ROW_SIGN["state_rate"] == PTC_ROW_SIGN["algebraic"] == 1
    spec: Any = SimpleNamespace(
        row_accumulation={"C:rate": "state_rate"},
        equations=[SimpleNamespace(equation_id="C:rate", origin="pid#rate")],
    )
    mass = resolve_mass(None, spec=spec, rows=["C:rate"], residence_time=1.0)
    assert isinstance(mass, RegionMass)
    assert mass.entries == ()


# -- The registry kind ------------------------------------------------------------------------


def _registry(*packages: ExtensionPackage) -> Registry:
    return Registry.build(builtin_tables=discovery.builtin_tables(), packages=packages)


def test_the_seeded_kinds_are_the_registered_set() -> None:
    registered = {entry.id: entry for entry in _registry().descriptors(("holdup_kind",))}
    assert registered.keys() == SEEDED_HOLDUP_KINDS
    assert {name for name, entry in registered.items() if entry.payload["material"]} == {
        "amount",
        "attribute",
        "internal_energy",
    }
    assert {n for n, e in registered.items() if e.payload["datum"] == "unit_local"} == {
        "wall_energy"
    }
    for entry in registered.values():
        kind = entry.payload["quantity_kind"]
        assert entry.stability == "core"
        assert kind is None or tuple(entry.payload["dimension"]) == KINDS[kind]


def test_an_extension_holdup_kind_is_refused() -> None:
    seed = next(row for row in discovery.builtin_tables()["units"] if row["kind"] == "holdup_kind")
    package = ExtensionPackage(
        distribution="acme-dist",
        distribution_version="1.0.0",
        entry_point="acme",
        import_root=None,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "acme",
            "descriptors": [{**seed, "id": "acme.surface-charge"}],
        },
    )
    registry = _registry(package)
    assert [entry.reason for entry in registry.quarantined] == [
        Coded("holdup_kind_builtin_only", {"id": "acme.surface-charge"})
    ]
    assert {e.id for e in registry.descriptors(("holdup_kind",))} == SEEDED_HOLDUP_KINDS


# -- Quantity kinds ---------------------------------------------------------------------------


@pytest.mark.parametrize("kind", NEW_KINDS)
def test_a_quantity_of_each_new_kind_round_trips(kind: str) -> None:
    unit, dimension = NEW_KINDS[kind]
    assert (KIND_SI_UNITS[kind], KINDS[kind]) == (unit, dimension)
    assert KIND_LOWER_BOUNDS_EXCLUSIVE[kind] is None
    quantity = {
        "value": -1.5,
        "unit": unit,
        "dimension": list(dimension),
        "kind": kind,
        "meaning": "a test value; negative, since the kind has no lower bound",
        "role": "fixed",
    }
    decoded = json.loads(json.dumps(quantity))
    assert decoded == quantity
    assert schema_errors("quantity.schema.json", decoded) == []
    assert check_quantity(decoded) == ()


def test_the_level_loop_revision_passes_the_document_schema() -> None:
    """The complete example of `docs/design/F7-refresh.md` section 3.7, verbatim."""
    text = (ROOT / "tests/f7/fixtures/level-loop-revision.json").read_text(encoding="utf-8")
    assert f"```json\n{text}```" in (ROOT / "docs/design/F7-refresh.md").read_text(encoding="utf-8")
    document = json.loads(text)
    assert schema_errors("process-revision-v2.schema.json", document) == []
    parse(document)
