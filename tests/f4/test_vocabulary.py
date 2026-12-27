"""F4-WO1: the vocabulary registry (`vocab-v1`, now `vocab-v2`) and its F1 validator."""

from __future__ import annotations

import pytest

from openflowsheet.methods import vocabulary
from openflowsheet.registry.tokens import STATIC_SPACES, VOCABULARY, token_problem
from openflowsheet.units import KINDS

#: ADR 0063 D1's table, row by row: items, then the kind on `mol`, `segment_mol`, `kg`.
TABLE = {
    ("h", "g", "h_ig"): ("molar_enthalpy", "segment_molar_enthalpy", "specific_enthalpy"),
    ("s", "s_ig"): ("molar_entropy", "segment_molar_entropy", "specific_entropy"),
    ("cp",): ("molar_heat_capacity", "segment_molar_heat_capacity", "specific_heat_capacity"),
    ("v",): ("molar_volume", "segment_molar_volume", "specific_volume"),
}


def test_version_and_the_eleven_items() -> None:
    """`vocab-v2` = the eleven items of `vocab-v1` unchanged plus X17's three (tests/x17)."""
    assert vocabulary.VERSION == "vocab-v2"
    assert set(vocabulary.ITEMS) - {"mu", "lambda", "D_ms"} == {
        "h", "s", "g", "v", "Z", "cp", "lnphi", "Psat", "Tsat", "h_ig", "s_ig"
    }  # fmt: skip
    for name, item in vocabulary.ITEMS.items():
        assert item.name == name
        assert set(item.kind_by_basis) == {"mol", "segment_mol", "kg"}
        assert set(item.derivatives) == {"T", "P", "n"}


@pytest.mark.parametrize("items", TABLE)
def test_kinds_per_basis_follow_the_table(items: tuple[str, ...]) -> None:
    for name in items:
        kinds = vocabulary.ITEMS[name].kind_by_basis
        assert (kinds["mol"], kinds["segment_mol"], kinds["kg"]) == TABLE[items]


def test_every_kind_is_a_known_quantity_kind() -> None:
    for item in vocabulary.ITEMS.values():
        for kind in item.kind_by_basis.values():
            assert kind in KINDS


def test_flags_and_index() -> None:
    reference_dependent = {n for n, i in vocabulary.ITEMS.items() if i.reference_dependent}
    assert reference_dependent == {"h", "s", "g", "h_ig", "s_ig"}
    assert vocabulary.ITEMS["lnphi"].index == "component"
    assert {n for n, i in vocabulary.ITEMS.items() if not i.phase_specific} == {
        "Psat", "Tsat", "h_ig", "s_ig"
    }  # fmt: skip


def test_the_vocab_space_is_vocab_v1() -> None:
    assert VOCABULARY == vocabulary.NAMES == frozenset(vocabulary.ITEMS)
    assert STATIC_SPACES["vocab"] is VOCABULARY


@pytest.mark.parametrize("name", sorted(vocabulary.NAMES))
def test_a_vocab_v1_token_validates(name: str) -> None:
    assert token_problem(f"vocab:{name}", providing=True, builtin=True, namespace=None) is None


@pytest.mark.parametrize("name", ["lnK", "H", "cv", "lnphi_NH3"])
def test_an_unknown_vocab_token_is_capability_unknown(name: str) -> None:
    found = token_problem(f"vocab:{name}", providing=True, builtin=True, namespace=None)
    assert found is not None
    assert found.code == "capability_unknown"
