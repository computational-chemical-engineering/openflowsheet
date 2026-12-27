"""Test-only dynamic units (ADR 0066 E-F7-1 to E-F7-3): `ProbeVessel`, a water volume with one
amount holdup and a PI integral on its outlet pressure; `ProbeTank`, a rigid, well-mixed volume, and
its steady variant `ProbeSteadyTank`.

**`ProbeVessel`.** One material inlet and outlet (`mat-v1`, H2O), one control volume `cv`. Rows, in
this order:

- `rate` (`state_rate`): sp - P_out, the rate of the integral `~r[integral]`;
- `output`: x[out] - gain (sp - P_out + r / tau);
- `n_hold[H2O]` (`holdup_balance`, kind `amount`): n_in - n_out, the rate of `#cv~N[H2O]`;
- `contents`: x[content] - sum of `amount_weighted(h)` at the point `held` over the volume's
  contents, PH at the owned `x[h]`, `x[p]`; an algebraic row in J.

Its differential pairs are contributed in the reverse of the row order. `change` replaces members
of the contribution, to build the refused ones.

**`ProbeTank`** (`docs/design/F7-refresh.md` section 3.1). One `h_mass` inlet and outlet of any
carried amounts, one control volume `cv` of volume V (parameter), a heat input `Q[duty]` positive
into the tank, the contents' state (`x[h]`, `x[p]`) and the outlet's total flow `x[flow]`. Rows:

- `n_hold[<c>]`: n_in,c - n_out,c, the rate of `#cv~N[<c>]`;
- `u_hold`: m_in h_in - m_out h_out + Q, the rate of `#cv~U`;
- `energy_state`: U - sum of n_p h_p + p V, and `volume_state`: V - sum of n_p v_p, over the phases
  of the point `cv`, PH at `x[h]`, `x[p]` over the contents;
- the outlet has the contents' state: `outlet_n[<c>]`: n_out,c - flow N_c / sum N (full rank at
  every C, the note's section 3.7), `outlet_h`: h_out - h, `outlet_p`: P_out - p.

Specifications close it on the duty and the flow. **`ProbeSteadyTank`** has the rows that hold
without contents, under the same ids: `n_hold[<c>]`, `u_hold`, `outlet_h`, `outlet_p`; the duty and
one pressure close it.

**`ProbeCarried`** (E-F7-1) holds what its inlet carries, whatever the basis: `n_hold[<c>]` per
carried amount (a group, a component, a class of a partition) with `~N`, `a_hold[<k>]` per attribute
slot that is not a partition with `~A`, and `u_hold`. It has no closure and reads no property.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f6"))

from probe_units import PH, SUBSTREAM, ids, owned  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.compile.spec import EquationSpec  # noqa: E402
from openflowsheet.compiled import DifferentialPair  # noqa: E402
from openflowsheet.material.layout import ConnectionLayout, Slot  # noqa: E402
from openflowsheet.material.vid import VariableId  # noqa: E402
from openflowsheet.std import Stream, stream  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402
from openflowsheet.units_v2.points import handle  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    ContributionV2,
    HoldupDecl,
    OwnedVariable,
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

SETPOINT: Final = 2.0e6
GAIN: Final = 0.5
TAU: Final = 40.0


def held_amount(instance: str) -> str:
    owner = tuple(instance.split("/"))
    return VariableId(owner, "N", ("H2O",), substream=SUBSTREAM, point="cv").render()


class ProbeVessel:
    model_id = "test.probe_vessel"
    version = "1.0.0"

    def __init__(self, change: Callable[[ContributionV2], ContributionV2] = lambda c: c) -> None:
        self.change = change

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        name = binding.instance
        return UnitDeclaration(
            instance=name,
            model=(self.model_id, self.version, "e" * 64, "5" * 64),
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(("held", PH, "method", "main"),),
            control_volumes=("cv",),
            rows=("rate", "output", "n_hold[H2O]", "contents"),
            owned_variables=(
                held_amount(name),
                owned(name, "x", "h"),
                owned(name, "x", "p"),
                owned(name, "x", "content"),
                owned(name, "r", "integral"),
                owned(name, "x", "out"),
            ),
            parameters=(owned(name, "p", "sp"),),
            forms=(),
            routing=(),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        inlet, outlet = (ids(wiring.material[port][0]) for port in ("inlet", "outlet"))
        amount, _, _, content, integral, out = decl.owned_variables
        (sp,) = decl.parameters

        def rate(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return p[sp] - x[outlet["P"]]

        def output(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[out] - GAIN * (p[sp] - x[outlet["P"]] + x[integral] / TAU)

        def hold(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[inlet["n"]] - x[outlet["n"]]

        def contents(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[content] - handle(o, "held").amount_weighted("h", "VAPOR")

        rows = (
            RowSpecV2(EquationSpec("rate", rate, "state_rate"), "pressure", (-1, 1, -2) + (0,) * 4),
            RowSpecV2(
                EquationSpec("output", output, "algebraic"), "pressure", dimension_of("pressure")
            ),
            RowSpecV2(
                EquationSpec("n_hold[H2O]", hold, "holdup_balance"),
                "molar_flow",
                dimension_of("molar_flow"),
            ),
            RowSpecV2(
                EquationSpec("contents", contents, "algebraic"), "energy", dimension_of("energy")
            ),
        )
        kinds = (
            ("amount", "holdup"),
            ("specific_enthalpy", "input"),
            ("pressure", "input"),
            ("energy", "contents"),
            ("integral(pressure)", "rate_state"),
            ("pressure", "signal"),
        )
        return self.change(
            ContributionV2(
                rows=rows,
                owned_variables=tuple(
                    OwnedVariable(vid, kind, role)
                    for vid, (kind, role) in zip(decl.owned_variables, kinds, strict=True)
                ),
                parameters=((sp, SETPOINT),),
                state_points=(
                    StatePointRequest(
                        "held",
                        "main",
                        ("holdup", "cv"),
                        PH,
                        ("h",),
                        inputs=(("variable", "h"), ("variable", "p")),
                    ),
                ),
                holdups=(HoldupDecl("cv", "main", SUBSTREAM, (amount,)),),
                differential_pairs=(
                    DifferentialPair("n_hold[H2O]", amount, "holdup", "amount"),
                    DifferentialPair("rate", integral, "rate_state", None),
                ),
            )
        )


# -- the tank -----------------------------------------------------------------------------------


def _row(name: str, build: Any, kind: str) -> RowSpecV2:
    return algebraic_row(name, build, kind, dimension_of(kind))


def _balance(name: str, build: Any, kind: str) -> RowSpecV2:
    return RowSpecV2(EquationSpec(name, build, "holdup_balance"), kind, dimension_of(kind))


def _total(x: Mapping[str, Any], names: Sequence[str]) -> Any:
    total = x[names[0]]
    for name in names[1:]:
        total = total + x[name]
    return total


class ProbeSteadyTank:
    model_id = "test.probe_tank"
    version = "1.0.0"

    def __init__(self, change: Callable[[ContributionV2], ContributionV2] = lambda c: c) -> None:
        self.change = change

    def _components(self, binding: UnitBinding) -> tuple[str, ...]:
        return tuple(binding.ports["inlet"][0].carried)

    def rows(self, components: Sequence[str]) -> tuple[str, ...]:
        return (*(f"n_hold[{c}]" for c in components), "u_hold", "outlet_h", "outlet_p")

    def owned(self, name: str) -> tuple[OwnedVariable, ...]:
        """`Q[duty]`, `x[h]`, `x[p]`: the variables both variants have."""
        return (
            OwnedVariable(owned(name, "Q", "duty"), "heat_rate", "duty"),
            OwnedVariable(owned(name, "x", "h"), "specific_enthalpy", "state"),
            OwnedVariable(owned(name, "x", "p"), "pressure", "state"),
        )

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return UnitDeclaration(
            instance=binding.instance,
            model=(self.model_id, self.version, "e" * 64, "5" * 64),
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(),
            control_volumes=(),
            rows=self.rows(self._components(binding)),
            owned_variables=tuple(v.vid for v in self.owned(binding.instance)),
            parameters=(),
            forms=(),
            routing=(),
        )

    def _shared(self, decl: UnitDeclaration, into: Stream, out: Stream) -> tuple[RowSpecV2, ...]:
        """The rows of both variants, from one builder each."""
        duty, h, pressure = (v.vid for v in self.owned(decl.instance))

        def n_hold(k: int) -> Any:
            return lambda x, o, p, a: x[into.amounts[k]] - x[out.amounts[k]]

        def u_hold(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return into.mass_flow(x) * x[into.h] - out.mass_flow(x) * x[out.h] + x[duty]

        names = [row for row in decl.rows if row.startswith("n_hold[")]
        return (
            *(_balance(name, n_hold(k), "molar_flow") for k, name in enumerate(names)),
            _balance("u_hold", u_hold, "heat_rate"),
            _row("outlet_h", lambda x, o, p, a: x[out.h] - x[h], "specific_enthalpy"),
            _row("outlet_p", lambda x, o, p, a: x[out.pressure] - x[pressure], "pressure"),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        into, out = (stream(wiring.material[port][0]) for port in ("inlet", "outlet"))
        return self.change(
            ContributionV2(
                rows=self._shared(decl, into, out),
                owned_variables=self.owned(decl.instance),
            )
        )


class ProbeTank(ProbeSteadyTank):
    model_id = "test.probe_tank.dynamic"

    def __init__(
        self,
        volume: float,
        phases: Sequence[str] = ("FLUID",),
        substream: str = SUBSTREAM,
        change: Callable[[ContributionV2], ContributionV2] = lambda c: c,
    ) -> None:
        super().__init__(change)
        self.volume, self.phases, self.substream = volume, tuple(phases), substream

    def rows(self, components: Sequence[str]) -> tuple[str, ...]:
        shared = super().rows(components)
        at = len(components) + 1
        mixed = (f"outlet_n[{c}]" for c in components)
        return (*shared[:at], "energy_state", "volume_state", *mixed, *shared[at:])

    def held(self, name: str, components: Sequence[str]) -> tuple[OwnedVariable, ...]:
        """`x[flow]`, then the contents: `~N` in the carried order and `~U`."""
        owner = tuple(name.split("/"))
        amounts = (
            VariableId(owner, "N", (c,), substream=self.substream, point="cv").render()
            for c in components
        )
        energy = VariableId(owner, "U", (), point="cv").render()
        return (
            OwnedVariable(owned(name, "x", "flow"), "molar_flow", "outlet"),
            *(OwnedVariable(vid, "amount", "holdup") for vid in amounts),
            OwnedVariable(energy, "energy", "holdup"),
        )

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        name = binding.instance
        held = self.held(name, self._components(binding))
        steady = super().declare(binding)
        return replace(
            steady,
            state_points=(("cv", PH, "method", "main"),),
            control_volumes=("cv",),
            owned_variables=(*steady.owned_variables, *(v.vid for v in held)),
            parameters=(owned(name, "p", "volume"),),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        into, out = (stream(wiring.material[port][0]) for port in ("inlet", "outlet"))
        balances = [row for row in decl.rows if row.startswith("n_hold[")]
        held = self.held(decl.instance, [row[len("n_hold[") : -1] for row in balances])
        flow, *amounts, energy = (v.vid for v in held)
        pressure = self.owned(decl.instance)[2].vid
        (volume,) = decl.parameters

        def contents(o: Any, output: str) -> Any:
            point = handle(o, "cv")
            total = point.amount_weighted(output, self.phases[0])
            for phase in self.phases[1:]:
                total = total + point.amount_weighted(output, phase)
            return total

        def energy_state(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[energy] - contents(o, "h") + x[pressure] * p[volume]

        def volume_state(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return p[volume] - contents(o, "v")

        def outlet_n(k: int) -> Any:
            return lambda x, o, p, a: (
                x[out.amounts[k]] - x[flow] * (x[amounts[k]] / _total(x, amounts))
            )

        rows = {row.equation.equation_id: row for row in self._shared(decl, into, out)}
        rows["energy_state"] = _row("energy_state", energy_state, "energy")
        rows["volume_state"] = _row("volume_state", volume_state, "volume")
        for k, name in enumerate(balances):
            mixed = name.replace("n_hold", "outlet_n")
            rows[mixed] = _row(mixed, outlet_n(k), "molar_flow")
        point = StatePointRequest(
            "cv",
            "main",
            ("holdup", "cv"),
            PH,
            ("h", "v"),
            inputs=(("variable", "h"), ("variable", "p")),
        )
        pairs = [
            DifferentialPair(row, vid, "holdup", "amount")
            for row, vid in zip(balances, amounts, strict=True)
        ]
        return self.change(
            ContributionV2(
                rows=tuple(rows[name] for name in decl.rows),
                owned_variables=(*self.owned(decl.instance), *held),
                parameters=((volume, self.volume),),
                state_points=(point,),
                holdups=(HoldupDecl("cv", "main", self.substream, tuple(amounts)),),
                differential_pairs=(
                    *pairs,
                    DifferentialPair("u_hold", energy, "holdup", "internal_energy"),
                ),
            )
        )


# -- the holdups of any carried substream ----------------------------------------------------------

#: The kind of what is held of a carried or attribute flow, by the flow's dimension. A number of
#: particles has no kind of its own: it is the integral of its flow (F7-dynamic-v1).
HELD_KIND: Final[Mapping[str, str]] = {
    "molar_flow": "amount",
    "segment_molar_flow": "amount",
    "number_flow": "integral(number_flow)",
}


class ProbeCarried:
    model_id = "test.probe_carried"
    version = "1.0.0"

    def __init__(
        self,
        inlet: ConnectionLayout,
        outlet: ConnectionLayout,
        change: Callable[[ContributionV2], ContributionV2] = lambda c: c,
    ) -> None:
        self.inlet, self.outlet, self.change = inlet, outlet, change
        self.carried = tuple(i for s in inlet.substreams for i in s.carried)
        self.attributes = tuple(i for s in inlet.substreams for i in s.attributes)

    def held(self, name: str, slot: Slot) -> str:
        """The column that holds `slot`: its field and index at the volume."""
        field = {"n": "N", "a": "A"}[slot.field]
        index = tuple(str(part) for part in slot.index)
        owner = tuple(name.split("/"))
        return VariableId(owner, field, index, slot.substream, point="cv").render()

    def _slots(self) -> tuple[tuple[str, int], ...]:
        """(row, slot position) of every balance but the energy's."""
        return tuple(
            (f"{prefix}[{','.join(map(str, self.inlet.slots[i].index))}]", i)
            for prefix, slots in (("n_hold", self.carried), ("a_hold", self.attributes))
            for i in slots
        )

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        name = binding.instance
        energy = VariableId(tuple(name.split("/")), "U", (), point="cv").render()
        columns = (self.held(name, self.inlet.slots[i]) for _, i in self._slots())
        return UnitDeclaration(
            instance=name,
            model=(self.model_id, self.version, "e" * 64, "5" * 64),
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(),
            control_volumes=("cv",),
            rows=(*(row for row, _ in self._slots()), "u_hold"),
            owned_variables=(*columns, energy),
            parameters=(),
            forms=(),
            routing=(),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        *columns, energy = decl.owned_variables
        ends = (self.inlet, self.outlet)

        def balance(i: int) -> Any:
            into, out = (end.variable_id(end.slots[i]) for end in ends)
            return lambda x, o, p, a: x[into] - x[out]

        def enthalpy(end: ConnectionLayout, x: Mapping[str, Any]) -> Any:
            masses = [m for s in end.substreams for m in s.molar_masses]
            flows = [x[end.variable_id(end.slots[i])] for i in self.carried]
            total = masses[0] * flows[0]
            for mass, flow in zip(masses[1:], flows[1:], strict=True):
                total = total + mass * flow
            (h,) = (end.variable_id(s) for s in end.slots if s.field == "h")
            return total * x[h]

        def u_hold(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return enthalpy(self.inlet, x) - enthalpy(self.outlet, x)

        rows, owned_variables, pairs = [], [], []
        for (row, i), column in zip(self._slots(), columns, strict=True):
            flow = self.inlet.slots[i]
            rows.append(_balance(row, balance(i), flow.quantity_kind))
            owned_variables.append(OwnedVariable(column, HELD_KIND[flow.quantity_kind], "holdup"))
            kind = "amount" if flow.field == "n" else "attribute"
            pairs.append(DifferentialPair(row, column, "holdup", kind))
        rows.append(_balance("u_hold", u_hold, "heat_rate"))
        owned_variables.append(OwnedVariable(energy, "energy", "holdup"))
        pairs.append(DifferentialPair("u_hold", energy, "holdup", "internal_energy"))
        volumes = tuple(
            HoldupDecl(
                "cv",
                "main",
                s.substream,
                tuple(self.held(decl.instance, self.inlet.slots[i]) for i in s.carried),
            )
            for s in self.inlet.substreams
        )
        return self.change(
            ContributionV2(
                rows=tuple(rows),
                owned_variables=tuple(owned_variables),
                holdups=volumes,
                differential_pairs=tuple(pairs),
            )
        )
