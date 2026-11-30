"""F4-WO1: the legacy adapters (ADR 0063 D1): names to items and back, and the state conversion."""

from __future__ import annotations

import struct

import pytest

from openflowsheet.material.state import EvaluationState, StreamState
from openflowsheet.methods.legacy_adapters import (
    LegacyAdapter,
    coolprop_heos,
    iapws95,
    pr_c1,
    wilson_ig_v2,
)
from openflowsheet.thermo import iapws95 as thermo_iapws95
from openflowsheet.thermo import pr_c1 as thermo_pr_c1
from openflowsheet.thermo import wilson_ig_v2 as thermo_wilson_v2

ADAPTERS = {
    "pr-c1-v1": pr_c1.ADAPTER,
    "wilson-ig-v2": wilson_ig_v2.ADAPTER,
    "iapws95-v1": iapws95.ADAPTER,
    "coolprop-heos-v1": coolprop_heos.ADAPTER,
}
COMPONENTS = {
    "pr-c1-v1": thermo_pr_c1.COMPONENTS,
    "wilson-ig-v2": ("ethanol", "water"),
    "iapws95-v1": ("H2O",),
    "coolprop-heos-v1": ("Water",),
}
LEGACY = ("h", "s", "v", "Z", "cp", "Psat", "Tsat")


def _bits(x: float) -> bytes:
    return struct.pack("<d", x)


@pytest.mark.parametrize("provider", ADAPTERS)
def test_round_trip_legacy_name_item_legacy_name(provider: str) -> None:
    adapter = ADAPTERS[provider]
    assert adapter.provider_id == provider
    for name in adapter.legacy_names(COMPONENTS[provider]):
        mapped = adapter.item_of(name)
        assert mapped is not None
        item, component = mapped
        assert adapter.legacy_name_of(item, component) == name


@pytest.mark.parametrize("provider", ADAPTERS)
def test_a_missing_item_maps_nothing(provider: str) -> None:
    adapter = ADAPTERS[provider]
    for name in (*LEGACY, "lnK", "lnphi_X", "g", "h_ig"):
        mapped = adapter.item_of(name)
        if name in adapter.items:
            assert mapped == (name, None)
        elif name == "lnphi_X":
            assert mapped == ("lnphi", "X")
        else:
            assert mapped is None
    for item in ("g", "h_ig", "s_ig"):
        assert adapter.legacy_name_of(item) is None


def test_the_provided_items_are_the_legacy_properties() -> None:
    assert pr_c1.ADAPTER.items == ("h", "v", "Z", "lnphi")  # no `s`
    assert set(pr_c1.ADAPTER.legacy_names(thermo_pr_c1.COMPONENTS)) == set(thermo_pr_c1.PROPERTIES)
    assert set(iapws95.ADAPTER.legacy_names(("H2O",))) == set(thermo_iapws95.PROPERTIES)
    assert set(coolprop_heos.ADAPTER.legacy_names(("Water",))) == {*LEGACY, "lnphi_Water"}
    v2 = thermo_wilson_v2.WilsonIdealGasProviderV2().describe().properties
    assert set(
        wilson_ig_v2.ADAPTER.legacy_names(
            thermo_wilson_v2.WilsonIdealGasProviderV2().records.components
        )
    ) == set(v2)


def test_lnphi_needs_its_component() -> None:
    assert iapws95.ADAPTER.legacy_name_of("lnphi") is None
    assert iapws95.ADAPTER.item_of("lnphi_") is None
    assert LegacyAdapter("x", ("h",)).item_of("lnphi_a") is None


def test_an_adapter_over_a_non_item_is_refused() -> None:
    with pytest.raises(ValueError, match="not vocab-v1 items"):
        LegacyAdapter("x", ("lnK",))


@pytest.mark.parametrize("provider", ADAPTERS)
def test_evaluation_state_to_stream_state_is_the_legacy_stream_bitwise(provider: str) -> None:
    n = tuple(0.1 * (i + 1) / 3.0 for i in range(len(COMPONENTS[provider])))
    legacy = StreamState(n, 298.15 / 7.0 * 3.0, 101325.0 / 3.0)
    converted = ADAPTERS[provider].to_stream_state(
        EvaluationState(n, legacy.temperature, legacy.pressure)
    )
    assert converted == legacy
    assert [_bits(x) for x in converted.n] == [_bits(x) for x in legacy.n]
    assert _bits(converted.temperature) == _bits(legacy.temperature)
    assert _bits(converted.pressure) == _bits(legacy.pressure)


def test_a_state_with_attributes_has_no_stream_state() -> None:
    with pytest.raises(ValueError):
        pr_c1.ADAPTER.to_stream_state(EvaluationState((1.0,), 300.0, 1e5, (("a", (1.0,)),)))
