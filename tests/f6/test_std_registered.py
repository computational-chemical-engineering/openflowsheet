"""SL-18a (F6 decisions S2-1, S18a-1 to S18a-3): the `std.*` seed's `unit_model` descriptors are
in the built-in registry (`registry/builtin/std.json`), and each unit's declaration `model` (ADR
0065 D3: id, version, `descriptor_sha256`, `self_sha256`) is the registered entry's, so the
compiled structure names exactly what the registry holds."""

from __future__ import annotations

from typing import Any, Final

import pytest

from openflowsheet.registry import Registry, discovery
from openflowsheet.std.feed import Feed
from openflowsheet.std.machines import Turbine
from openflowsheet.std.sink import Sink

UNITS: Final[tuple[Any, ...]] = (Feed, Sink, Turbine)


@pytest.fixture(scope="module")
def registry() -> Registry:
    return Registry.build(builtin_tables=discovery.builtin_tables())


@pytest.mark.parametrize("unit", UNITS, ids=[unit.model_id for unit in UNITS])
def test_the_std_unit_is_registered_with_its_declarations_model(
    registry: Registry, unit: Any
) -> None:
    entry = registry.resolve("unit_model", unit.model_id)
    assert entry.origin == "builtin"
    assert (entry.document["id"], entry.document["version"]) == (unit.model_id, "1.0.0")
    assert (entry.descriptor_sha256, entry.self_sha256) == (
        unit.descriptor_sha256,
        unit.self_sha256,
    )
    # F5-WO2b 5.6: the machines whose isentropic row reads s also require `vocab:s:1`.
    needs_s = unit.model_id in ("std.turbine", "std.compressor")
    assert entry.document["requires"] == [["conn:mat-v1"], *([["vocab:s:1"]] if needs_s else [])]
    # S18a-1: status is the evidence field, `implemented` until F6's close-out; the v2 form of
    # a legacy-form kind is `preview` while ADR 0065 is Proposed (ADR 0060 D1).
    assert (entry.document["status"], entry.stability) == ("implemented", "preview")
    assert entry.document["payload"]["manifest_format"] == "openflowsheet-unit-manifest-v2"
