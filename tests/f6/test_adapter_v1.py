"""F6WO6-S1 assertions 14 to 17 (ADR 0065 D17, E-F6-21): the v1 adapter and its admission limit.

14: `c1.feed_source` (adaptable in `legacy_adaptable.json`) on `composed.pr-c1-v1`: its declaration
validates, one side, `nTP-v1` ports, no state points, its ADR 0012 D12 forms (none). 15: at three
registered x the adapted rows' ids, order, values and Jacobian entries equal v1's (float64 `==`);
swapping two component rows' ids or dropping a row fails the same comparison. 16: every model the
table marks not adaptable is refused `legacy_unit_not_adaptable(<model>)` at `binding.admit` of a
`T` v2 revision; the adapter refuses to wrap one. 17: an adaptable legacy instance feeding
`std.heater` over `nTP-v1` is refused typed, never run, in an `h_mass` and in a `T` document.
"""

from __future__ import annotations

import copy
import dataclasses
import json
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
import yaml
from numpy.typing import NDArray

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compile.spec import ProblemSpec
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.layout import (
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.models import Contribution, Wiring, assemble
from openflowsheet.models.c1 import COMPONENTS
from openflowsheet.models.c1.feed import FeedSource
from openflowsheet.models.c1.heater import TPHeater
from openflowsheet.registry import Registry, discovery
from openflowsheet.revision_v2 import parse
from openflowsheet.schema_check import schema_errors
from openflowsheet.thermo.pr_c1 import PrC1Provider
from openflowsheet.units_v2.adapter_v1 import (
    AdapterLimitError,
    LegacyAdapter,
    LegacyNotAdaptableError,
)
from openflowsheet.units_v2.binding import admit
from openflowsheet.units_v2.compile import _checked
from openflowsheet.units_v2.legacy_adaptable import NOT_ADAPTABLE
from openflowsheet.units_v2.types import BoundConnection, ContributionV2, UnitBinding, WiringV2

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "tests/fixtures/schemas/v2/process_revision/valid/legacy_only.yaml"
TABLE = ROOT / "benchmarks/f6/legacy_adaptable.json"
METHOD = "composed.pr-c1-v1"
UNIT = "U-FEED"
STREAM = "S1"
#: Assertion 15's three x: five distinct amounts, T and P equal to none of them; `x_c` scales them.
X_POINTS: tuple[tuple[tuple[float, ...], float, float], ...] = (
    ((1.0, 2.5, 0.125, 3.75, 0.5), 700.0, 2.0e7),
    ((0.03125, 11.0, 7.5, 0.0625, 1.5), 455.25, 1.5e6),
    ((4.0, 0.25, 9.5, 0.75, 2.25), 310.5, 101325.0),
)


@pytest.fixture(scope="module")
def registry() -> Registry:
    return Registry.build(builtin_tables=discovery.builtin_tables())


def _unit() -> FeedSource:
    return FeedSource(UNIT, (1.0, 2.0, 3.0, 0.5, 0.25), 650.0, 1.8e7)


def _layout(registry: Registry, components: Sequence[str] = COMPONENTS) -> ConnectionLayout:
    facts = MaterialFacts(
        tuple(components), {c: ComponentFacts("mol", 0.01) for c in components}, {}
    )
    sha = registry.resolve("connection_definition", "nTP-v1").descriptor_sha256
    return draft_connection(ConnectionInput(STREAM, "nTP-v1", {"template": "nTP-v1"}, sha), facts)


def _adapter(registry: Registry) -> LegacyAdapter:
    return LegacyAdapter(_unit(), registry.resolve("unit_model", "c1.feed_source", "1.0.0"))


def _binding(registry: Registry) -> UnitBinding:
    layout = _layout(registry)
    method = registry.resolve("property_method", METHOD).descriptor_sha256
    return UnitBinding(
        instance=UNIT,
        parameters={},
        ports={"outlet": (BoundConnection(STREAM, layout.definition_sha256, COMPONENTS),)},
        method_sets={"main": method},
        mode="steady",
    )


def test_14_the_candidate_is_adaptable_and_its_declaration_validates(registry: Registry) -> None:
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert table["models"]["c1.feed_source"] == {"adaptable": True, "reasons": []}
    binding = _binding(registry)
    decl = _adapter(registry).declare(binding)
    assert schema_errors("unit-declaration.schema.json", decl.as_document()) == []
    assert len(decl.sides) == 1
    ntp = registry.resolve("connection_definition", "nTP-v1").descriptor_sha256
    assert decl.ports == (("outlet", (STREAM,), ntp),)
    assert decl.state_points == ()
    assert decl.forms == ()  # c1.feed_source has no ADR 0012 D12 form
    assert decl.rows == tuple(
        e.equation_id
        for e in _unit().contribute(Wiring({"outlet": (STREAM,)}), COMPONENTS).equations
    )
    assert decl.parameters[0] == "U-FEED~p[n_spec.H2]"


def _values(
    spec: ProblemSpec, x: NDArray[np.float64]
) -> tuple[list[str], list[float], dict[Any, float]]:
    compiled = compile_problem(spec)
    context = EvaluationContext(
        model_version=compiled.metadata.model_version,
        constants_sha256=compiled.metadata.constants_sha256,
    )
    residual = compiled.residual(x, context)
    jacobian = compiled.jacobian(x, context)
    assert residual.status == "ok" and jacobian.status == "ok" and residual.values is not None
    entries = {}
    for column, column_id in enumerate(jacobian.col_ids):
        for k in range(jacobian.indptr[column], jacobian.indptr[column + 1]):
            entries[(jacobian.row_ids[jacobian.indices[k]], column_id)] = jacobian.data[k]
    return list(residual.equation_ids), list(residual.values), entries


def _same(v1: ProblemSpec, adapted: ContributionV2, layout: ConnectionLayout) -> list[str]:
    """Assertion 15's comparison at the three x: the differences, `[]` when every row's id,
    order, value and Jacobian entry is equal."""
    spec = ProblemSpec(
        label=v1.label,
        variable_ids=tuple(layout.variable_id(slot) for slot in layout.slots),
        equations=tuple(row.equation for row in adapted.rows),
        parameter_ids=tuple(pid for pid, _ in adapted.parameters),
        parameters=dict(adapted.parameters),
    )
    found = []
    if spec.variable_ids != v1.variable_ids:
        found.append(f"variables {spec.variable_ids} != {v1.variable_ids}")
    for amounts, t, p in X_POINTS:
        x = np.array([*amounts, t, p], dtype=np.float64)
        left, right = _values(v1, x), _values(spec, x)
        for name, a, b in zip(("ids", "values", "jacobian"), left, right, strict=True):
            if a != b:
                found.append(f"{name} at x={x.tolist()}")
    return found


def _v1_spec() -> ProblemSpec:
    return assemble(
        label="f6wo6-adapter",
        units=(_unit(),),
        wiring={UNIT: Wiring({"outlet": (STREAM,)})},
        streams=(STREAM,),
        components=COMPONENTS,
    )


def test_15_adapted_rows_equal_v1_rows_and_the_controls_fail(registry: Registry) -> None:
    adapter = _adapter(registry)
    layout = _layout(registry)
    decl = adapter.declare(_binding(registry))
    adapted = adapter.contribute(decl, WiringV2({"outlet": (layout,)}, {}), None, "steady")
    v1 = _v1_spec()
    assert _same(v1, adapted, layout) == []
    rows = list(adapted.rows)
    first, second = rows[0], rows[1]  # C1FEED-n:H2 and C1FEED-n:N2
    swapped = [
        dataclasses.replace(
            first,
            equation=dataclasses.replace(first.equation, equation_id=second.equation.equation_id),
        ),
        dataclasses.replace(
            second,
            equation=dataclasses.replace(second.equation, equation_id=first.equation.equation_id),
        ),
        *rows[2:],
    ]
    assert _same(v1, dataclasses.replace(adapted, rows=tuple(swapped)), layout)
    assert _same(v1, dataclasses.replace(adapted, rows=tuple(rows[:-1])), layout)


def test_s1_a_non_owning_pair_passes_checked(registry: Registry) -> None:
    """Review S1: the declaration and contribution of a unit that owns no variable agree under
    the v2 compiler's own check (`units_v2.compile._checked`)."""
    adapter = _adapter(registry)
    layout = _layout(registry)
    decl = adapter.declare(_binding(registry))
    adapted = adapter.contribute(decl, WiringV2({"outlet": (layout,)}, {}), None, "steady")
    assert decl.owned_variables == () and adapted.owned_variables == ()
    _checked(decl, adapted.rows, [v.vid for v in adapted.owned_variables])


def test_s1_a_unit_with_a_duty_port_is_refused(registry: Registry) -> None:
    """Review S1: `c1.tp_heater` (adaptable by D17's rule) owns `Q` on an `energy` port; the
    adapter refuses it until the bridge ADR reconciles the names."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert table["models"]["c1.tp_heater"]["adaptable"] is True
    context = EvaluationContext(model_version="f6wo6", constants_sha256="0" * 64)
    heater = TPHeater("U-HEAT", PrC1Provider(), 500.0, context)
    descriptor = registry.resolve("unit_model", "c1.tp_heater", "1.0.0")
    with pytest.raises(AdapterLimitError, match=r"c1.tp_heater: non-material ports \['duty'\]"):
        LegacyAdapter(heater, descriptor)


class _Owning(FeedSource):
    """`c1.feed_source` that also owns `<unit>.Q`: the owned-variable half of the limit."""

    def contribute(self, wiring: Wiring, components: Sequence[str]) -> Contribution:
        found = super().contribute(wiring, components)
        return dataclasses.replace(found, variable_ids=(f"{self.unit_id}.Q",))


def test_s1_a_unit_that_owns_a_variable_is_refused(registry: Registry) -> None:
    descriptor = registry.resolve("unit_model", "c1.feed_source", "1.0.0")
    adapter = LegacyAdapter(_Owning(UNIT, (1.0, 2.0, 3.0, 0.5, 0.25), 650.0, 1.8e7), descriptor)
    with pytest.raises(AdapterLimitError, match=r"owns \['U-FEED.Q'\]"):
        adapter.declare(_binding(registry))
    layout = _layout(registry)
    with pytest.raises(AdapterLimitError, match=r"owns \['U-FEED.Q'\]"):
        adapter.contribute(
            SimpleNamespace(instance=UNIT),  # type: ignore[arg-type]
            WiringV2({"outlet": (layout,)}, {}),
            None,
            "steady",
        )


def _legacy() -> dict[str, Any]:
    document: dict[str, Any] = yaml.safe_load(LEGACY.read_text(encoding="utf-8"))
    return document


def _rendered(found: tuple[Any, ...]) -> list[str]:
    return [f"{c.code}({', '.join(c.params.values())})" for c in found]


def test_16_the_table_is_current_and_every_unadaptable_model_is_refused(
    registry: Registry,
) -> None:
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    refused = {m for m, entry in table["models"].items() if not entry["adaptable"]}
    assert refused == NOT_ADAPTABLE
    assert {"syn001.tp_flash", "syn001.ph_flash", "c1.tp_flash", "thermal.flash"} <= refused
    assert CATALOGUE.entry("legacy_unit_not_adaptable") is not None
    for model in sorted(refused):
        document = _legacy()
        document["instances"][1]["model"]["id"] = model
        found = _rendered(admit(parse(document), registry))
        assert f"legacy_unit_not_adaptable({model})" in found, model
    entry = CATALOGUE.entry("legacy_unit_not_adaptable")
    assert entry is not None and entry.document["action"] == (
        "Use the std.* counterpart or keep the revision v1-expressible."
    )


def test_16_the_adapter_refuses_an_unadaptable_unit(registry: Registry) -> None:
    flash = registry.resolve("unit_model", "c1.tp_flash", "1.0.0")
    unit = SimpleNamespace(model_id="c1.tp_flash", unit_id="U-FL")
    with pytest.raises(LegacyNotAdaptableError, match=r"legacy_unit_not_adaptable\(c1.tp_flash\)"):
        LegacyAdapter(unit, flash)


def _mixed(coordinate: str) -> dict[str, Any]:
    """`legacy_only` on `composed.pr-c1-v1` with `lfeed` a `c1.feed_source` feeding a `std.heater`
    `heat` over the `nTP-v1` connection S2."""
    document = copy.deepcopy(_legacy())
    document["materials"]["thermal_coordinate"] = coordinate
    document["property_methods"]["default"] = METHOD
    document["instances"][0]["model"]["id"] = "c1.feed_source"
    heater = document["instances"][1]
    heater["id"] = "heat"
    heater["model"] = {"id": "std.heater", "version": "1.0.0", "artifact_ref": None}
    heater["semantic_role"] = "heater"
    document["connections"][0]["to"] = {"instance": "heat", "port": "inlet"}
    document["specifications"] = []
    return document


@pytest.mark.parametrize("coordinate", ["h_mass", "T"])
def test_17_mixing_is_refused_typed(registry: Registry, coordinate: str) -> None:
    found = _rendered(admit(parse(_mixed(coordinate)), registry))
    assert "construct_unavailable(legacy_unit:c1.feed_source, design-lane)" in found
    assert f"capability_missing(std.heater, {METHOD}, conn:nTP-v1)" in found, found
