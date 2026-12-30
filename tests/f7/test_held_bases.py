"""ADR 0066 E-F7-1, the declarations and the map (Q1.A10, Q1.R7): what a volume holds on a group
basis (MEA, CO2, H2O over nine species), beside a partition and beside moments, on
`probes.ProbeCarried` through the v2 compiler.

No such tank is solved here. That on the group basis is solved in time in `test_group_tank.py`, with
a test method over the groups (F7-WO10). No registered method evaluates a group basis, and none at
all a `probe.*` attribute, so the closures (`energy_state`, `volume_state`) beside a partition or
moments stay open. The compiler does not know the rule: it takes a parent beside its classes
(`test_a_wrong_holdup_is_seen`); what refuses that is this test's comparison with the inlet's
layout."""

from __future__ import annotations

import itertools
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))
sys.path.append(str(Path(__file__).resolve().parents[1] / "f6"))

from f2.probes import DEFINITION, FACTS  # type: ignore[import-not-found]  # noqa: E402
from probe_units import binding, material, wiring  # type: ignore[import-not-found]  # noqa: E402
from probes import ProbeCarried  # type: ignore[import-not-found]  # noqa: E402
from tank_support import POLICY, THETA  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_run_report import _nominal  # noqa: E402
from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.scales import PolicyScalesError  # noqa: E402
from openflowsheet.units import KINDS  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    CompiledUnitsV2,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.holdups import (  # noqa: E402
    _misindexed,
    lowered_map,
    mass_entries,
    unit_problem,
)
from openflowsheet.units_v2.types import ContributionV2, OwnedVariable, RowSpecV2  # noqa: E402

_CO2, _H2O, _MEA, _H = 0.0440095, 0.018015, 0.0610831, 0.001008
#: Species -> (charge, content in MEA, CO2, H2O); M = the groups' plus the charge times M_H.
SPECIES: Final = {
    "H2O": (0, (0, 0, 1)),
    "H3Op": (1, (0, 0, 1)),
    "OHm": (-1, (0, 0, 1)),
    "CO2": (0, (0, 1, 0)),
    "HCO3m": (-1, (0, 1, 1)),
    "CO3mm": (-2, (0, 1, 1)),
    "MEA": (0, (1, 0, 0)),
    "MEAHp": (1, (1, 0, 0)),
    "MEACOOm": (-1, (1, 1, 0)),
}
GROUPS: Final = ("MEA", "CO2", "H2O")
AMINE: Final = MaterialFacts(
    tuple(SPECIES),
    {
        s: ComponentFacts(
            "mol", sum(k * m for k, m in zip(a, (_MEA, _CO2, _H2O), strict=True)) + z * _H, z
        )
        for s, (z, a) in SPECIES.items()
    },
    {},
)
AMINE_DEFINITION: Final = {
    "template": "mat-v1",
    "thermal_coordinate": "h_mass",
    "substreams": [
        {
            "id": "aq",
            "kind": "mixed",
            "components": list(SPECIES),
            "conserved_basis": {
                "preset": None,
                "species": list(SPECIES),
                "groups": [
                    {"id": g, "content": {s: a[k] for s, (_, a) in SPECIES.items() if a[k]}}
                    for k, g in enumerate(GROUPS)
                ],
                "fast_reactions": None,
            },
            "grids": [],
            "attributes": [],
        }
    ],
}
BASES: Final = {"groups": (AMINE_DEFINITION, AMINE), "attributes": (DEFINITION, FACTS)}
type Change = Callable[[ContributionV2], ContributionV2]


def _ends(basis: str) -> tuple[ConnectionLayout, ConnectionLayout]:
    definition, facts = BASES[basis]
    first, second = (
        draft_connection(ConnectionInput(name, basis, definition, "d" * 64), facts)
        for name in ("S1", "S2")
    )
    return first, second


def _unit(basis: str, change: Change = lambda c: c) -> UnitToCompile:
    ends = _ends(basis)
    bound = replace(binding("V1", *ends), mode="dynamic", parameters={})
    return UnitToCompile(ProbeCarried(*ends, change), bound, wiring(*ends))


def _compiled(unit: UnitToCompile) -> CompiledUnitsV2:
    ends = [unit.wiring.material[port][0] for port in ("inlet", "outlet")]
    shas = {"configuration_sha256": "c" * 64, "data_lock_sha256": "a" * 64}
    return compile_units([unit], ends, material(), {}, **shas)


def _held(unit: UnitToCompile) -> list[tuple[str, str, str | None]]:
    """(column, its quantity kind, its holdup kind) of every differential state, compiled."""
    contribution = _parts(unit)[1]
    kinds = {v.vid: v.quantity_kind for v in contribution.owned_variables}
    pairs = _compiled(unit).spec.differential_map or ()
    return [(pair.column, kinds[pair.column], pair.holdup_kind) for pair in pairs]


def _parts(unit: UnitToCompile) -> tuple[Any, ContributionV2]:
    decl = unit.model.declare(unit.binding)
    return decl, unit.model.contribute(decl, unit.wiring, None, "dynamic")


def _follows_the_rule(unit: UnitToCompile) -> bool:
    """Q1.R7: the holdups are the inlet's carried amounts and attributes, on their bases, and one
    energy; nothing beside them."""
    inlet = unit.wiring.material["inlet"][0]
    slots = [i for s in inlet.substreams for i in (*s.carried, *s.attributes)]
    flows = [inlet.variable_id(inlet.slots[i]) for i in slots]
    expected = [
        v.replace("S1@", "V1@", 1).replace("~n", "#cv~N").replace("~a", "#cv~A") for v in flows
    ]
    return sorted(c for c, _, _ in _held(unit)) == sorted([*expected, "V1#cv~U"])


def test_a_group_basis_holds_its_groups_and_one_energy() -> None:
    unit = _unit("groups")
    assert _held(unit) == [
        *((f"V1@aq#cv~N[{g}]", "amount", "amount") for g in sorted(GROUPS)),
        ("V1#cv~U", "energy", "internal_energy"),
    ]
    assert _follows_the_rule(unit)


def test_a_partition_holds_its_classes_and_moments_their_moments() -> None:
    """`cryst`: C in four size classes, never C, and a count in each. `liq`: the amounts of A, B
    and P, and the moments 0 and 2 of P (the classes 1 and 2 of `probe.moments`; moment 1 is P)."""
    unit = _unit("attributes")
    assert _held(unit) == [
        *((f"V1@liq#cv~N[{c}]", "amount", "amount") for c in ("A", "B", "P")),
        *((f"V1@cryst#cv~N[C][{k}]", "amount", "amount") for k in (1, 2, 3, 4)),
        *(
            (f"V1@liq#cv~A[probe.moments][P][{k}]", "integral(number_flow)", "attribute")
            for k in (1, 2)
        ),
        *(
            (f"V1@cryst#cv~A[probe.classes][{k}]", "integral(number_flow)", "attribute")
            for k in (1, 2, 3, 4)
        ),
        ("V1#cv~U", "energy", "internal_energy"),
    ]
    assert _follows_the_rule(unit)


@pytest.mark.parametrize("basis", sorted(BASES))
def test_the_map_of_each_basis(basis: str) -> None:
    unit = _unit(basis)
    decl, contribution = _parts(unit)
    assert unit_problem(decl, contribution, KINDS) is None
    spec = _compiled(unit).spec
    pairs = lowered_map([(decl, contribution)], spec.equation_ids)
    assert pairs == spec.differential_map and pairs is not None
    entries = mass_entries(pairs, spec.variable_ids, spec.equation_ids)
    rows, columns, values = zip(*entries, strict=True)
    assert set(values) == {1.0}
    assert len(set(rows)) == len(set(columns)) == len(pairs) == len(spec.equation_ids)


def test_two_attributes_exchanged_are_refused() -> None:
    """FINDING F7-FIX-A-4: the two columns have the same kind, dimension and role, and no amount is
    moved, so only the index of the row says which it holds."""
    decl, contribution = _parts(_unit("attributes"))
    pairs = contribution.differential_pairs
    held = [k for k, pair in enumerate(pairs) if pair.holdup_kind == "attribute"]
    assert len(held) == 6
    for first, second in itertools.combinations(held, 2):
        found = list(pairs)
        found[first] = replace(pairs[first], column=pairs[second].column)
        found[second] = replace(pairs[second], column=pairs[first].column)
        refused = unit_problem(decl, replace(contribution, differential_pairs=tuple(found)), KINDS)
        assert refused is not None and refused.code == "differential_map_invalid"
        params = {"reason": "column_index", "instance": "V1", "row": pairs[first].row}
        assert dict(refused.params) == params


@pytest.mark.parametrize(
    ("row", "others", "refused"),
    [
        ("a_hold[probe.moments,P,1]", (), False),
        ("a_hold[probe.moments][P][1]", (), False),
        ("a_hold[P]", (), True),
        ("a_hold", (), False),  # the only attribute: a row without a name for it
        ("a_hold", ("attribute",), True),
        ("a_hold", ("amount",), False),
    ],
)
def test_the_index_of_a_row(row: str, others: tuple[str, ...], refused: bool) -> None:
    pairs = [DifferentialPair(row, "V@liq#cv~A[probe.moments][P][1]", "holdup", "attribute")]
    pairs += [DifferentialPair(f"r[{k}]", f"V@liq#cv~N[{k}]", "holdup", k) for k in others]
    assert list(_misindexed(pairs)) == ([("column_index", row)] if refused else [])


def _with(column: str, row: str, flows: tuple[str, ...]) -> Change:
    """One more held amount, `column`, whose balance `row` sums `flows` in and out."""

    def total(x: Any, end: str) -> Any:
        first, *rest = (f"{end}{flow}" for flow in flows)
        found = x[first]
        for vid in rest:
            found = found + x[vid]
        return found

    def change(c: ContributionV2) -> ContributionV2:
        model: RowSpecV2 = c.rows[0]
        added = replace(
            model,
            equation=replace(
                model.equation,
                equation_id=row,
                build=lambda x, o, p, a: total(x, "S1") - total(x, "S2"),
            ),
        )
        return replace(
            c,
            rows=(*c.rows, added),
            owned_variables=(*c.owned_variables, OwnedVariable(column, "amount", "holdup")),
            holdups=tuple(
                replace(v, amounts=(*v.amounts, column)) if f"@{v.substream}#" in column else v
                for v in c.holdups
            ),
            differential_pairs=(
                *c.differential_pairs,
                DifferentialPair(row, column, "holdup", "amount"),
            ),
        )

    return change


class _Declared(ProbeCarried):
    """`ProbeCarried` that declares what `change` adds."""

    def declare(self, binding: Any) -> Any:
        self.bound = binding
        decl = super().declare(binding)
        found = super().contribute(decl, None, None, "dynamic")  # type: ignore[arg-type]
        return replace(
            decl,
            rows=tuple(r.equation.equation_id for r in found.rows),
            owned_variables=tuple(v.vid for v in found.owned_variables),
        )

    def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> ContributionV2:
        return super().contribute(super().declare(self.bound), wiring, material, mode)


@pytest.mark.parametrize(
    ("basis", "column", "row", "flows"),
    [
        ("groups", "V1@aq#cv~N[HCO3m]", "n_hold[HCO3m]", ("@aq~n[CO2]", "@aq~n[H2O]")),
        (
            "attributes",
            "V1@cryst#cv~N[C]",
            "n_hold[C]",
            tuple(f"@cryst~n[C][{k}]" for k in (1, 2, 3, 4)),
        ),
    ],
    ids=["a species", "a parent beside its classes"],
)
def test_a_wrong_holdup_is_seen(basis: str, column: str, row: str, flows: tuple[str, ...]) -> None:
    """Controls, one per rule. Both compile: the compiler checks a pair's kinds and dimensions and
    not which quantities are carried, so the rule is the unit author's (FINDING F7-WO2b-3)."""
    unit = _unit(basis)
    wrong = replace(unit, model=_Declared(*_ends(basis), _with(column, row, flows)))
    assert column in [c for c, _, _ in _held(wrong)]
    assert not _follows_the_rule(wrong)


def test_the_scales_of_the_held_kinds() -> None:
    """Note 3.5's nominals serve the groups, the classes and the energy; a count per second has no
    nominal, so a `probe.*` attribute's balance cannot be scaled (FINDING F7-WO2b-2)."""
    assert _nominal(POLICY, "amount") == _nominal(POLICY, "molar_flow") * THETA
    assert _nominal(POLICY, "energy") == _nominal(POLICY, "heat_rate") * THETA
    with pytest.raises(PolicyScalesError):
        _nominal(POLICY, "number_flow")
