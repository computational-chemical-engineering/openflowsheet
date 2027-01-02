"""The unit of an external model (ADR 0084; `docs/design/X27-external-models.md`, sections 5 and 6):
one core class for every description. The route takes it for each registered model of the execution
class `external_process`; no model id and no tool's name stands here.

The manifest (`registry.external`) is built from the description, and so are the rows. Where a port
is not connected its point, variables, rows and form are absent, so `model_version` shows it.

- `ext_tin_<k>`: T_in of the inlet, the T of its point (h, P, n); at rest the label 0.
- `ext_par_<name>`: the variable of a movable parameter is the parameter.
- `ext_n_<j>[<c>]`, `ext_t_<j>`, `ext_p_<i>`: each outlet flow, outlet temperature and returned
  pressure is the block's answer, at the tolerance of `tolerances`.
- `ext_h_<j>`: the outlet's enthalpy is the flowsheet's own at (T_out, P).
- `ext_energy`: Q + sum mdot_in h_in - sum mdot_out h_out = 0, on the flowsheet's method.

In the mode `temperature` the model's T_out holds and Q follows. In the mode `duty` one shift of all
outlet temperatures is a variable more, and Q needs a specification (0 for an adiabatic unit) or a
connection.

**The model.** `calls` is asked by the block; a compile asks nothing. Until the route has opened a
session every question is a fault, so reading, checking and compiling a revision start no program
(I5). `checker` is the verifier's own, and `for_verifier` the same unit that asks it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, NoReturn

import numpy as np

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.vid import VariableId
from openflowsheet.reaction.structure import echelon, null_space
from openflowsheet.registry.external import (
    CONSTANTS,
    SHIFT,
    ExternalDescription,
    duty_port,
    inlet_point,
    inlet_temperature,
    moved_parameter,
    outlet_point,
    outlet_temperature,
    parameter_kind,
)
from openflowsheet.registry.selfhash import self_sha256
from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KINDS
from openflowsheet.units.formula import formula_counts
from openflowsheet.units_v2.external_block import (
    LEAST_REPEATABILITY,
    Conserved,
    ExternalAnswer,
    ExternalBlock,
    ExternalCalls,
    ExternalFault,
    ExternalInterface,
    ExternalPort,
    Movable,
    Purpose,
    Question,
    Range,
)
from openflowsheet.units_v2.forms import port_dormant
from openflowsheet.units_v2.points import handle
from openflowsheet.units_v2.types import (
    ContributionV2,
    Label,
    OwnedVariable,
    ParameterValue,
    RowSpecV2,
    StatePointRequest,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    ZeroFlowFormInstance,
    algebraic_row,
)

if TYPE_CHECKING:
    from openflowsheet.units_v2.reactivation import StreamStates

__all__ = [
    "BLOCK",
    "ExternalUnit",
    "Tolerances",
    "conserved_rows",
    "core_sha256",
    "tolerances",
    "unit_variable",
]

#: The local name of the unit's block: its outputs are `o["ext.<output>"]`.
BLOCK: Final = "ext"
#: Design note section 5.3: the least tolerance of a model row, mol/s, K and Pa, the multiple of the
#: repeatability, and the temperature that it is relative to.
LEAST_TOLERANCE: Final = (3.1e-8, 1e-6, 1e-2)
REPEATS: Final = 10.0
TEMPERATURE: Final = 1000.0
#: The pressure of a unit whose description gives none (`_nominal_pressure`).
PRESSURE: Final = 1e5
#: The core's own code that decides what an external unit computes, below the import root.
CORE: Final = (
    "openflowsheet/registry/external.py",
    "openflowsheet/units_v2/external_block.py",
    "openflowsheet/units_v2/external_unit.py",
)


@cache
def core_sha256() -> str:
    """The digest of `CORE`, in the declaration of every external unit: neither the descriptor's
    modules nor the compiler's digest covers these files."""
    return self_sha256(Path(__file__).resolve().parents[2], CORE)


# ---------------------------------------------------------------------------------------------
# What the description says


def _independent(
    named: Sequence[tuple[str, Sequence[Fraction]]], width: int
) -> list[tuple[str, Sequence[Fraction]]]:
    """The rows of `named` that are no combination of the ones before them."""
    found: list[tuple[str, Sequence[Fraction]]] = []
    for name, row in named:
        rows = tuple(tuple(given) for _, given in (*found, (name, row)))
        if len(echelon(rows, range(width))[1]) == len(rows):
            found.append((name, row))
    return found


def _element_rows(
    formulas: Mapping[str, str | None], components: Sequence[str]
) -> list[tuple[str, list[Fraction]]]:
    counts = [formula_counts(formulas[c] or "") or {} for c in components]
    elements = sorted({element for atoms in counts for element in atoms})
    return [(e, [Fraction(atoms.get(e, 0)) for atoms in counts]) for e in elements]


def _reaction_rows(
    reactions: Sequence[Mapping[str, float]], known: Sequence[str], components: Sequence[str]
) -> list[tuple[str, list[Fraction]]]:
    """The sums that every reaction leaves as they are, on the carried `components`."""
    nu = tuple(tuple(Fraction(r.get(c, 0.0)) for c in known) for r in reactions)
    at = [known.index(c) for c in components]
    return [
        (f"sum_{i}", [row[k] for k in at]) for i, row in enumerate(null_space(nu, len(known)), 1)
    ]


def _mass_row(molar_masses: Sequence[float]) -> tuple[str, list[Fraction]]:
    largest = max(molar_masses)
    return "mass", [Fraction(m / largest) for m in molar_masses]


def _component_rows(components: Sequence[str]) -> list[tuple[str, list[Fraction]]]:
    return [(c, [Fraction(int(c == k)) for k in components]) for c in components]


def conserved_rows(
    document: Mapping[str, Any], components: Sequence[str], molar_masses: Mapping[str, float]
) -> Conserved:
    """The conserved rows A of the description's `conserves` on the carried `components`, of full
    row rank. A row of elements has the element's name; the row of `mass` holds the molar masses as
    shares of the largest."""
    conserves = document["conserves"]
    formulas = {c["name"]: c["formula"] for c in document["components"]}
    if conserves == "mass":
        named = [_mass_row([molar_masses[c] for c in components])]
    elif conserves == "components":
        named = _component_rows(components)
    elif conserves == "elements":
        named = _element_rows(formulas, components)
    else:
        named = _reaction_rows(conserves["reactions"], list(formulas), components)
    kept = _independent(named, len(components))
    matrix = np.array([[float(x) for x in row] for _, row in kept], dtype=np.float64)
    return Conserved(tuple(name for name, _ in kept), tuple(components), matrix)


@dataclass(frozen=True)
class Tolerances:
    """The tolerances of the rows that hold the model's answer (design note section 5.3)."""

    flow: float
    temperature: float
    pressure: float


def _nominal_pressure(document: Mapping[str, Any]) -> float:
    """The largest pressure that the description names: a typical one, else the upper end of a
    `call` range, else `PRESSURE` (DECISION X27-WO5-3: the description has no nominal pressure)."""
    typical = document["nominal"].get("typical", {})
    named = [value for name, value in typical.items() if name.endswith(".P")]
    limits = [e["max"] for e in document["ranges"]["call"] if e["quantity"].endswith(".P")]
    return float(max(named or limits or [PRESSURE]))


def tolerances(document: Mapping[str, Any], inlets: Sequence[str]) -> Tolerances:
    """10 times the repeatability, of the nominal flow of the connected `inlets`, of 1000 K and of
    the nominal pressure, and never below `LEAST_TOLERANCE`: the description alone decides them."""
    share = REPEATS * max(float(document["repeatability"]), LEAST_REPEATABILITY)
    flow = sum(float(document["nominal"]["n_total"][port]) for port in inlets)
    sizes = (flow, TEMPERATURE, _nominal_pressure(document))
    return Tolerances(*(max(a, share * b) for a, b in zip(LEAST_TOLERANCE, sizes, strict=True)))


def _quantity_ports(quantity: str) -> set[str]:
    return {part.split(".")[0] for part in quantity.split("/") if "." in part}


def _quantity_components(quantity: str) -> set[str]:
    return {part.split(".")[2] for part in quantity.split("/") if part.count(".") == 2}


# ---------------------------------------------------------------------------------------------
# The unit


@dataclass(frozen=True)
class _Stream:
    """One connection as a row reads it: its flows by component, its h and P, kg/mol."""

    amounts: Mapping[str, str]
    h: str
    pressure: str
    molar_masses: Mapping[str, float]

    def mass_flow(self, x: Mapping[str, Any]) -> Any:
        """Sum M_c n_c in the connection's component order."""
        first, *rest = self.amounts
        total = self.molar_masses[first] * x[self.amounts[first]]
        for c in rest:
            total = total + self.molar_masses[c] * x[self.amounts[c]]
        return total


def _stream(connection: ConnectionLayout) -> _Stream:
    (substream,) = connection.substreams
    fields = {slot.field: connection.variable_id(slot) for slot in connection.slots}
    carried = [connection.slots[i] for i in substream.carried]
    names = [str(slot.index[0]) for slot in carried]
    amounts = dict(zip(names, map(connection.variable_id, carried), strict=True))
    masses = dict(zip(names, substream.molar_masses, strict=True))
    return _Stream(amounts, fields["h"], fields["P"], masses)


def _unopened(unit: str) -> Callable[[Question, Purpose], ExternalAnswer]:
    def ask(question: Question, purpose: Purpose) -> NoReturn:
        raise ExternalFault(
            Coded("external_start_failed", {"unit": unit, "reason": "no session is open"}),
            "the model was asked outside a run",
        )

    return ask


class ExternalUnit:
    """The unit of one instance (module docstring): the `description` in its `package` and the
    `manifest` of the registered model `model` (its id, version and two digests), and the
    instance's `parameters` in SI."""

    def __init__(
        self,
        description: ExternalDescription,
        package: Path,
        manifest: Mapping[str, Any],
        model: tuple[str, str, str, str],
        parameters: Mapping[str, ParameterValue],
    ) -> None:
        self.description, self.package = description, package
        self.model = model
        self.model_id, self.version, self.descriptor_sha256, self.self_sha256 = model
        self.manifest = manifest
        #: The manifest's D8 members (`units_v2.reactivation` reads them).
        self.reactivation = manifest["reactivation"]
        self.t_seed = manifest["t_seed"]
        self.parameters = dict(parameters)
        #: The solver's answers, for every start of a run, and the verifier's own.
        self.calls = ExternalCalls(_unopened(self.model_id))
        self.checker = ExternalCalls(_unopened(self.model_id))

    @property
    def document(self) -> Mapping[str, Any]:
        return self.description.document

    def for_verifier(self) -> ExternalUnit:
        """This unit, asking `checker`."""
        found = ExternalUnit(
            self.description, self.package, self.manifest, self.model, self.parameters
        )
        found.calls = found.checker = self.checker
        return found

    @property
    def settings(self) -> dict[str, float]:
        """The parameters that do not move, which `open` gives the model."""
        return {
            p["name"]: float(self.parameters[p["name"]])  # type: ignore[arg-type]
            for p in self.document["parameters"]
            if not p["movable"]
        }

    @property
    def constants(self) -> str | None:
        """The chosen set of constants."""
        chosen = self.parameters.get(CONSTANTS)
        return chosen if isinstance(chosen, str) else None

    @property
    def duty(self) -> str:
        """The name of the energy port."""
        return duty_port(self.document)

    @property
    def shifted(self) -> bool:
        """Whether the duty holds and the outlet temperatures are shifted (mode `duty`)."""
        return bool(self.document["thermal"] == "duty")

    @property
    def movable(self) -> list[Mapping[str, Any]]:
        return [p for p in self.document["parameters"] if p["movable"]]

    def material(self, connected: Mapping[str, Any]) -> list[Mapping[str, Any]]:
        """The description's material ports that are `connected`, in its order."""
        ports = self.document["ports"]
        return [p for p in ports if p["kind"] == "material" and p["name"] in connected]

    # -- D1 -----------------------------------------------------------------------------------

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        instance = binding.instance
        ports = self.material(binding.ports)
        points = {p["id"]: p for p in self.manifest["state_points"]}
        names = [
            (inlet_point if p["direction"] == "inlet" else outlet_point)(p["name"]) for p in ports
        ]
        energy = () if self.duty in binding.ports else (self._duty(instance),)
        structural: dict[str, float | str | bool] = {"core_sha256": core_sha256()}
        structural |= {f"set_{name}": value for name, value in self.settings.items()}
        if self.constants is not None:
            structural[CONSTANTS] = self.constants
        rows = _Rows(self, instance, ports)
        carried = binding.ports[ports[0]["name"]][0].carried
        return UnitDeclaration(
            instance=instance,
            model=self.model,
            mode=binding.mode,
            ports=tuple(
                (port, tuple(c.connection for c in found), found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters=structural,
            state_points=tuple(
                (name, tuple(map(tuple, points[name]["spec"])), "method", "main")  # type: ignore[misc]
                for name in names
            ),
            control_volumes=(),
            rows=rows.names(carried),
            owned_variables=(*(vid for vid, _ in rows.variables()), *energy),
            parameters=tuple(unit_variable(instance, "p", p["name"]) for p in self.movable),
            forms=tuple(form.id for form in rows.forms()),
            routing=(),
        )

    def molar_masses(self, wiring: WiringV2) -> dict[str, float]:
        """kg/mol by carried component."""
        ports = self.material(wiring.material)
        return dict(_stream(wiring.material[ports[0]["name"]][0]).molar_masses)

    @staticmethod
    def stream_components(connection: ConnectionLayout) -> tuple[str, ...]:
        """The carried components of `connection`, in the order of its flows."""
        return tuple(_stream(connection).amounts)

    @staticmethod
    def stream_masses(connection: ConnectionLayout) -> tuple[float, ...]:
        return tuple(_stream(connection).molar_masses.values())

    def _duty(self, instance: str) -> str:
        return unit_variable(instance, "Q", self.duty)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        ports = self.material(wiring.material)
        streams = {p["name"]: _stream(wiring.material[p["name"]][0]) for p in ports}
        rows = _Rows(self, decl.instance, ports)
        duty = self._duty(decl.instance)
        block = self.block(decl.instance, wiring)
        fed = rows.fed(streams, block.interface.components, duty)
        owned = [OwnedVariable(vid, kind, "internal") for vid, kind in rows.variables()]
        return ContributionV2(
            rows=tuple(rows.build(streams, duty, block.interface.components)),
            owned_variables=(*owned, OwnedVariable(duty, "heat_rate", "duty")),
            parameters=tuple(
                (pid, float(self.parameters[p["name"]]))  # type: ignore[arg-type]
                for pid, p in zip(decl.parameters, self.movable, strict=True)
            ),
            state_points=rows.requests(),
            forms=rows.forms(),
            blocks=(block,),
            block_inputs={block.block_id: tuple(fed[name] for name in block.input_ids)},
        )

    def block(self, instance: str, wiring: WiringV2) -> ExternalBlock:
        """The unit's block for these connections, over `calls`."""
        return ExternalBlock(f"{instance}#{BLOCK}", self.interface(instance, wiring), self.calls)

    def conserved(self, wiring: WiringV2) -> Conserved:
        """The conserved rows on the components that the connected streams carry."""
        ports = self.material(wiring.material)
        first = _stream(wiring.material[ports[0]["name"]][0])
        return conserved_rows(self.document, tuple(first.amounts), first.molar_masses)

    def interface(self, instance: str, wiring: WiringV2) -> ExternalInterface:
        """What the block knows: the description, for the connected ports and carried components."""
        document = self.document
        ports = self.material(wiring.material)
        nominal = document["nominal"]
        found = ExternalInterface(
            unit=instance,
            ports=tuple(
                ExternalPort(
                    p["name"],
                    p["direction"] == "inlet",
                    float(nominal["n_total"][p["name"]]),
                    p["pressure"] == "given",
                    p["zero_flow"] == "accepted",
                )
                for p in ports
            ),
            conserved=self.conserved(wiring),
            parameters=tuple(
                Movable(p["name"], p["default"], p["call_range"]["min"], p["call_range"]["max"])
                for p in self.movable
            ),
            duty=bool(document.get("duty_input", False)),
            repeatability=float(document["repeatability"]),
            defect=float(document["element_defect"]),
            linearizes=document["derivatives"]["method"] != "none",
        )
        typical = nominal.get("typical", {})
        return replace(
            found,
            typical={n: float(v) for n, v in typical.items() if n in found.input_ids},
            call=self._ranges("call", found),
            data=(*self._ranges("data", found), *self._data_of_parameters()),
        )

    def _ranges(self, side: str, interface: ExternalInterface) -> tuple[Range, ...]:
        """The ranges that the block can judge: of connected ports, carried components and
        movable parameters. A setting's are judged at admission."""
        ports = {p.name for p in interface.ports}
        movable = {p.name for p in interface.parameters}

        def judged(quantity: str) -> bool:
            if "." not in quantity:
                return quantity in movable
            carried = _quantity_components(quantity) <= {*interface.components}
            return carried and _quantity_ports(quantity) <= ports

        return tuple(
            Range(entry["quantity"], float(entry["min"]), float(entry["max"]))
            for entry in self.document["ranges"][side]
            if judged(entry["quantity"])
        )

    def _data_of_parameters(self) -> tuple[Range, ...]:
        return tuple(
            Range(p["name"], float(p["data_range"]["min"]), float(p["data_range"]["max"]))
            for p in self.movable
            if p["data_range"] is not None
        )

    def reopened(
        self,
        instance: str,
        wiring: WiringV2,
        values: Mapping[str, float],
        released: frozenset[str],
        streams: StreamStates,
    ) -> dict[str, float]:
        """D8 (`units_v2.reactivation`): the unit's own values at an opening, for the labels in
        `released`. T of an inlet that flows again is its stream's. T of an outlet that flows again
        or still rests is the model's answer at the inlets, with the shift of the mode `duty`, and
        the enthalpy of one that flows again follows from it. An outlet that flowed before keeps
        both. The answer costs no call: the first residual at this opening asks the same."""
        rows = _Rows(self, instance, self.material(wiring.material))
        wired = {port: _stream(found[0]) for port, found in wiring.material.items()}
        found = {
            self._own(instance, inlet_temperature(k)): streams.temperature(k)
            for k in rows.inlets
            if self._own(instance, inlet_temperature(k)) in released
        }
        answer = self._answered(rows, wiring, wired, {**values, **found})
        shift = self._own(instance, SHIFT)
        if shift in released:
            found[shift] = values[shift]
        for j in rows.outlets:
            rests = port_dormant(tuple(values[a] for a in wired[j].amounts.values()))
            if not rests and wired[j].h not in released:
                continue
            t = answer[f"{j}.T"] + values.get(shift, 0.0)
            found[self._own(instance, outlet_temperature(j))] = t
            if not rests:
                found[wired[j].h] = streams.enthalpy(j, t)
        return found

    def _answered(
        self,
        rows: _Rows,
        wiring: WiringV2,
        wired: Mapping[str, _Stream],
        values: Mapping[str, float],
    ) -> dict[str, float]:
        """The block's outputs by name at `values`. Where the model refuses this state, the
        temperatures of the first inlet that flows: the first residual then says why."""
        block = self.block(rows.instance, wiring)
        fed = rows.fed(wired, block.interface.components, self._duty(rows.instance))
        try:
            given = block.values([values[fed[name]] for name in block.input_ids])
        except DomainError:
            warm = (values[self._own(rows.instance, inlet_temperature(k))] for k in rows.inlets)
            t = next((value for value in warm if value > 0.0), 0.0)
            return {f"{j}.T": t for j in rows.outlets}
        return dict(zip(block.output_ids, given, strict=True))

    @staticmethod
    def _own(instance: str, name: str) -> str:
        return unit_variable(instance, "x", name)


def unit_variable(instance: str, field: str, name: str) -> str:
    """D4: `<instance>~<field>[<name>]`."""
    return VariableId(tuple(instance.split("/")), field, (name,)).render()


#: How a row is built: of the variables, the block's and the points' outputs and the parameters.
type _Build = Callable[[Any, Any, Any, Any], Any]


class _Rows:
    """The rows, variables, points and forms of one instance with its connected `ports`, in one
    order for the declaration and the contribution."""

    def __init__(
        self, unit: ExternalUnit, instance: str, ports: Sequence[Mapping[str, Any]]
    ) -> None:
        self.unit, self.instance = unit, instance
        self.inlets = [p["name"] for p in ports if p["direction"] == "inlet"]
        self.outlets = [p["name"] for p in ports if p["direction"] == "outlet"]
        self.returned = [p["name"] for p in ports if p["pressure"] == "returned"]
        self.given = [p["name"] for p in ports if p["pressure"] == "given"]
        self.shifted = unit.shifted

    def _own(self, name: str) -> str:
        return unit_variable(self.instance, "x", name)

    def variables(self) -> list[tuple[str, str]]:
        """(id, kind) of each variable that the unit owns, but for the duty."""
        names = [*map(inlet_temperature, self.inlets), *map(outlet_temperature, self.outlets)]
        kinds = [(name, "temperature") for name in names]
        kinds += [(moved_parameter(p["name"]), parameter_kind(p)) for p in self.unit.movable]
        kinds += [(SHIFT, "temperature")] * self.shifted
        return [(self._own(name), kind) for name, kind in kinds]

    def names(self, components: Sequence[str]) -> tuple[str, ...]:
        """The row ids, in the order of `build`."""
        return (
            *(f"ext_tin_{k}" for k in self.inlets),
            *(f"ext_par_{p['name']}" for p in self.unit.movable),
            *(f"ext_n_{j}[{c}]" for j in self.outlets for c in components),
            *(f"ext_t_{j}" for j in self.outlets),
            *(f"ext_p_{i}" for i in self.returned),
            *(f"ext_h_{j}" for j in self.outlets),
            "ext_energy",
        )

    def fed(
        self, streams: Mapping[str, _Stream], components: Sequence[str], duty: str
    ) -> dict[str, str]:
        """The variable behind each name that an input of the block may have."""
        found = {f"{p}.P": stream.pressure for p, stream in streams.items()}
        for port in self.inlets:
            found |= {f"{port}.n.{c}": streams[port].amounts[c] for c in components}
            found[f"{port}.T"] = self._own(inlet_temperature(port))
        moved = {p["name"]: self._own(moved_parameter(p["name"])) for p in self.unit.movable}
        return {**found, "Q": duty, **moved}

    def requests(self) -> tuple[StatePointRequest, ...]:
        """The inlets' points (h, P) and the outlets' (T_out, P)."""
        pressure = ("P", "specific")
        into = [
            StatePointRequest(
                inlet_point(k), "main", ("port", k), (("h", "specific"), pressure), ("T",)
            )
            for k in self.inlets
        ]
        out = [
            StatePointRequest(
                outlet_point(j),
                "main",
                ("port", j),
                (("T", "specific"), pressure),
                ("enthalpy_flow",),
                inputs=(("variable", outlet_temperature(j)), ("port", j)),
            )
            for j in self.outlets
        ]
        return (*into, *out)

    def forms(self) -> tuple[ZeroFlowFormInstance, ...]:
        """The forms of design note section 5.4 on the connected ports."""
        found = [
            _form(f"{k}_at_rest", ("port", k), f"ext_tin_{k}", "x", inlet_temperature(k))
            for k in self.inlets
        ]
        found += [_form(f"{j}_dormant", ("port", j), f"ext_h_{j}", "h", None) for j in self.outlets]
        if self.shifted:
            found.append(_form("unit_dormant", ("ports", *self.outlets), "ext_energy", "x", SHIFT))
        return tuple(found)

    def build(
        self, streams: Mapping[str, _Stream], duty: str, components: Sequence[str]
    ) -> list[RowSpecV2]:
        """Every row, in the order of `names`."""
        own = tolerances(self.unit.document, self.inlets)
        found = [_row(self._inlet(k), "temperature") for k in self.inlets]
        found += [_row(self._parameter(p), parameter_kind(p)) for p in self.unit.movable]
        found += [
            _row(_answer(streams[j].amounts[c], f"{j}.n.{c}"), "molar_flow", own.flow)
            for j in self.outlets
            for c in components
        ]
        shift = self._own(SHIFT) if self.shifted else None
        found += [
            _row(
                _answer(self._own(outlet_temperature(j)), f"{j}.T", shift),
                "temperature",
                own.temperature,
            )
            for j in self.outlets
        ]
        found += [
            _row(_answer(streams[i].pressure, f"{i}.P"), "pressure", own.pressure)
            for i in self.returned
        ]
        found += [_row(_enthalpy(streams[j], outlet_point(j)), "heat_rate") for j in self.outlets]
        found.append(_row(self._energy(streams, duty), "heat_rate"))
        return [
            algebraic_row(name, build, kind, tuple(KINDS[kind]), tolerance)
            for name, (build, kind, tolerance) in zip(self.names(components), found, strict=True)
        ]

    def _inlet(self, port: str) -> _Build:
        variable, point = self._own(inlet_temperature(port)), inlet_point(port)
        return lambda x, o, p, a: x[variable] - handle(o, point).point_output("T")

    def _parameter(self, parameter: Mapping[str, Any]) -> _Build:
        variable = self._own(moved_parameter(parameter["name"]))
        value = unit_variable(self.instance, "p", parameter["name"])
        return lambda x, o, p, a: x[variable] - p[value]

    def _energy(self, streams: Mapping[str, _Stream], duty: str) -> _Build:
        def row(x: Any, o: Any, p: Any, a: Any) -> Any:
            total = x[duty]
            for port in self.inlets:
                total = total + streams[port].mass_flow(x) * x[streams[port].h]
            for port in self.outlets:
                total = total - streams[port].mass_flow(x) * x[streams[port].h]
            return total

        return row


def _row(
    build: _Build, kind: str, tolerance: float | None = None
) -> tuple[_Build, str, float | None]:
    return build, kind, tolerance


def _answer(variable: str, output: str, shift: str | None = None) -> _Build:
    """`variable` is the block's `output`, plus the variable `shift` where there is one."""
    answer = f"{BLOCK}.{output}"
    if shift is None:
        return lambda x, o, p, a: x[variable] - o[answer]
    return lambda x, o, p, a: x[variable] - o[answer] - x[shift]


def _enthalpy(stream: _Stream, point: str) -> _Build:
    def row(x: Any, o: Any, p: Any, a: Any) -> Any:
        flow = handle(o, point).point_output("enthalpy_flow")
        return stream.mass_flow(x) * x[stream.h] - flow

    return row


def _form(
    name: str, trigger: tuple[str, ...], swap: str, field: Any, variable: str | None
) -> ZeroFlowFormInstance:
    label = "first_inlet" if variable is None else "zero"
    return ZeroFlowFormInstance(
        name,
        trigger,
        (swap,),
        (Label(f"{name}_label", field, label, variable),),  # type: ignore[arg-type]
    )
