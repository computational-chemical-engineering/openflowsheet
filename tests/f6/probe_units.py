"""Test-only v2 probe units for the compiler (ADR 0065 F6-WO4 "test-only probe units"; LINE07
slice SL-11), and the water connection and material model they compile against.

`ProbeHeater`: one material inlet, one material outlet, two state points (`inlet`, `outlet`, each
`(h specific, P)` on its port), rows `mole` (n_out - n_in), `energy` (sum over the candidate
slots of `amount_weighted(h)` at the outlet minus at the inlet minus the owned duty `x[q]`) and
`pressure` (P_out - P_in + p[dp]). `raw_row` adds a row reading the inlet's `raw(h)` at a named
slot (Q5.A8's mutation control); `form` declares a zero-flow form `inlet_dormant` swapping
`energy` for `h_label` (`h_out - h_in`, label `first_inlet`; F6-W4b1), its trigger the inlet
port, or `trigger` (a `phase_inactive` one, `("phase_inactive", <point>, <slot>)`).
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from material_support import model_of  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_compiled_run import carried_index  # noqa: E402
from openflowsheet.compile.spec import EquationSpec, Expr  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    ComponentFacts,
    ConnectionInput,
    ConnectionLayout,
    MaterialFacts,
    draft_connection,
)
from openflowsheet.material.model import MaterialModel  # noqa: E402
from openflowsheet.material.vid import VariableId  # noqa: E402
from openflowsheet.units_v2.points import handle  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    BoundConnection,
    ContributionV2,
    OwnedVariable,
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
)

WATER: Final = "composed.iapws95-v1"
SUBSTREAM: Final = "mixed"
M_H2O: Final = 0.018015268
DEFINITION_SHA: Final = "d" * 64
FACTS: Final = MaterialFacts(("H2O",), {"H2O": ComponentFacts("mol", M_H2O)}, {})
PH: Final = (("h", "specific"), ("P", "specific"))


def connection(name: str, definition: str = "water", sha: str = DEFINITION_SHA) -> ConnectionLayout:
    """A `mat-v1` `h_mass` connection of one fluid substream `mixed` holding H2O."""
    instance = {
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [
            {
                "id": SUBSTREAM,
                "kind": "fluid",
                "components": ["H2O"],
                "conserved_basis": {"preset": "true"},
                "grids": [],
                "attributes": [],
            }
        ],
    }
    return draft_connection(ConnectionInput(name, definition, instance, sha), FACTS)


def material() -> MaterialModel:
    """A fresh material model over `composed.iapws95-v1` on `ELEMENTAL-ref-v1`."""
    model: MaterialModel = model_of(WATER)
    return model


def ids(layout: ConnectionLayout) -> dict[str, str]:
    """A connection's variable ids by field (`n`, `h`, `P`)."""
    return {slot.field: layout.variable_id(slot) for slot in layout.slots}


def owned(instance: str, field: str, name: str) -> str:
    return VariableId((instance,), field, (name,), None).render()


class ProbeHeater:
    model_id = "test.probe_heater"
    version = "1.0.0"

    def __init__(
        self,
        slots: tuple[str, ...] = ("VAPOR",),
        raw_row: str | None = None,
        form: bool = False,
        self_sha256: str = "5" * 64,
        trigger: tuple[str, ...] = ("port", "inlet"),
    ) -> None:
        self.slots = slots
        self.raw_row = raw_row
        self.form = form
        self.trigger = trigger
        self.self_sha256 = self_sha256

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        rows = ("mole", "energy", "pressure") + (("raw_read",) if self.raw_row else ())
        ports = tuple(
            (port, tuple(c.connection for c in found), found[0].definition_sha256)
            for port, found in sorted(binding.ports.items())
        )
        return UnitDeclaration(
            instance=binding.instance,
            model=(self.model_id, self.version, "e" * 64, self.self_sha256),
            mode=binding.mode,
            ports=ports,
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=tuple((p, PH, "method", "main") for p in ("inlet", "outlet")),
            control_volumes=(),
            rows=rows,
            owned_variables=(owned(binding.instance, "x", "q"),),
            parameters=(owned(binding.instance, "p", "dp"),),
            forms=("inlet_dormant",) if self.form else (),
            routing=(),
        )

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        inlet = ids(wiring.material["inlet"][0])
        outlet = ids(wiring.material["outlet"][0])
        q = decl.owned_variables[0]
        dp = decl.parameters[0]
        slots = self.slots

        def mole(
            x: Mapping[str, Expr], o: Mapping[str, Expr], p: Mapping[str, float], a: Any
        ) -> Expr:
            return x[outlet["n"]] - x[inlet["n"]]

        def energy(
            x: Mapping[str, Expr], o: Mapping[str, Expr], p: Mapping[str, float], a: Any
        ) -> Expr:
            out, into = handle(o, "outlet"), handle(o, "inlet")
            total = out.amount_weighted("h", slots[0])
            for slot in slots[1:]:
                total = total + out.amount_weighted("h", slot)
            for slot in slots:
                total = total - into.amount_weighted("h", slot)
            return total - x[q]

        def pressure(
            x: Mapping[str, Expr], o: Mapping[str, Expr], p: Mapping[str, float], a: Any
        ) -> Expr:
            return x[outlet["P"]] - x[inlet["P"]] + p[dp]

        builders = {"mole": mole, "energy": energy, "pressure": pressure}
        if self.raw_row:
            slot = self.raw_row

            def raw_read(
                x: Mapping[str, Expr], o: Mapping[str, Expr], p: Mapping[str, float], a: Any
            ) -> Expr:
                return handle(o, "inlet").raw("h", slot) - x[outlet["h"]]

            builders["raw_read"] = raw_read
        rows = tuple(
            RowSpecV2(
                EquationSpec(name, builders[name], "algebraic"), "power", (2, 1, -3, 0, 0, 0, 0)
            )
            for name in decl.rows
        )
        points = tuple(
            StatePointRequest(p, "main", ("port", p), PH, ("h",)) for p in ("inlet", "outlet")
        )
        forms = (
            (
                ZeroFlowFormInstance(
                    "inlet_dormant",
                    self.trigger,
                    ("energy",),
                    (("h_label", "h", "first_inlet"),),
                ),
            )
            if self.form
            else ()
        )
        return ContributionV2(
            rows=rows,
            owned_variables=(OwnedVariable(q, "heat_rate", "duty"),),
            parameters=((dp, self.dp),),
            state_points=points,
            forms=forms,
        )

    dp: float = 1.0e4


def binding(instance: str, inlet: ConnectionLayout, outlet: ConnectionLayout) -> UnitBinding:
    return UnitBinding(
        instance,
        {"dp": ProbeHeater.dp},
        {
            "inlet": (
                BoundConnection(inlet.connection, inlet.definition_sha256, carried_index(inlet)),
            ),
            "outlet": (
                BoundConnection(outlet.connection, outlet.definition_sha256, carried_index(outlet)),
            ),
        },
        {"main": "m" * 64},
        "steady",
    )


def wiring(inlet: ConnectionLayout, outlet: ConnectionLayout) -> WiringV2:
    return WiringV2({"inlet": (inlet,), "outlet": (outlet,)}, {})
