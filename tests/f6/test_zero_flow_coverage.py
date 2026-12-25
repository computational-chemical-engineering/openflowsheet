"""F6-W4b1 acceptance C3: E-F6-9's generator (`scripts/zero_flow_coverage.py`) on the probe units,
with a mutation control (the mixer without its form).

F6-W4b3d adds `std.feed`, `std.sink` and `std.turbine` (sheet C4's dormant points are built since
F6-W4b3a): each case opens its unit's points at the probe state and gives the generator its
material model (check 4, the label-input count); sheet §4.10's rows are checked from the manifests.

F6-W5b1b adds `std.valve` and `std.splitter` (no form, no point: the copy rows keep their rank at
dormancy, sheet C2) and their §4.10 rows (`t_seed` `-`: every outlet `copy_inlet`, DECISION
F6-W5b1b-2).

F6-W5b2 adds `std.mixer` (two inlets, each its own pattern name; the form's port dormant when both
are) and `std.heater` in duty mode, all seven §4.10 rows, and the formless-mixer mutation.
F6-W5b3 adds `std.pump` (both work models: compressed liquid water) and `std.compressor` (steam),
all nine §4.10 rows, and the mutation of a pump whose form does not swap `mch_energy`.
F6-W5b4a2 adds `std.flash` (three ports; duty and drum-T sets; the routed rows' residuals from the
opened drum, `Built.routed`), the tenth §4.10 row, and the mutation of a flash whose inlet form is
missing (`fls_energy` named).
X08-R1 (LINE07-X08 ruling 1): the mixer, heater and machine forms trigger on the outlet; every
`std.*` pattern is judged (`unbalanced` counts those whose mole rows fail; the probe units keep
`infeasible`), with check 1′; the pump with its form on the inlet is the step-0 falsifier kept as
a mutation control.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

import zero_flow_coverage as generator  # noqa: E402
from probe_forms import (  # noqa: E402
    CONFIGURATION,
    DATA_LOCK,
    ProbeSource,
    compiled_of,
    connection,
    ids,
    mixer_flowsheet,
    owned,
    pin,
    unit,
)
from probe_units import M_H2O, SUBSTREAM, material  # noqa: E402

from openflowsheet.material.layout import ConnectionLayout  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.std import feed as feed_module  # noqa: E402
from openflowsheet.std import heater as heater_module  # noqa: E402
from openflowsheet.std import machines  # noqa: E402
from openflowsheet.std import mixer as mixer_module  # noqa: E402
from openflowsheet.std import sink as sink_module  # noqa: E402
from openflowsheet.std import splitter as splitter_module  # noqa: E402
from openflowsheet.std import valve as valve_module  # noqa: E402
from openflowsheet.std.feed import Feed  # noqa: E402
from openflowsheet.std.heater import Heater  # noqa: E402
from openflowsheet.std.machines import Compressor, Machine, Pump, Turbine  # noqa: E402
from openflowsheet.std.mixer import Mixer  # noqa: E402
from openflowsheet.std.sink import Sink  # noqa: E402
from openflowsheet.std.splitter import Splitter  # noqa: E402
from openflowsheet.std.valve import Valve  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    CompiledUnitsV2,
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.types import SpecificationRow  # noqa: E402

#: The mixer's specification sets: the duty pinned (the unit's form acts) or the outlet's h
#: pinned (sheet C5: the specification's row leaves instead).
MIXER_SETS = {"q": ("q", "heat_rate", 0.0), "h": ("h", "specific_enthalpy", 2.0e6)}


def _mixer(form: bool) -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        n_a, n_b = (0.0, 0.0) if "inlet" in dormant else (1.0, 0.5)
        n_out = 0.0 if "outlet" in dormant else 1.5
        units, connections, specs = mixer_flowsheet(n_a, n_b, (MIXER_SETS[spec_set],), form)
        a, b, s = (ids(c) for c in connections)
        state = {
            a["n"]: n_a, a["h"]: 2.9e6, a["P"]: 2.0e5,
            b["n"]: n_b, b["h"]: 1.1e6, b["P"]: 2.0e5,
            s["n"]: n_out, s["h"]: 1.5e6, s["P"]: 1.0e5,
        }  # fmt: skip
        q = owned("M1", "x", "q")
        compiled = compiled_of(units, connections, specs, state)
        triggers = {"inlet_dormant": "inlet"} if form else {}
        return generator.Built(compiled, state, "M1", (s["n"], s["h"], s["P"], q), triggers)

    return generator.Case("M1 (test.probe_mixer)", ("inlet", "outlet"), tuple(MIXER_SETS), build)


def _source() -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s = connection("S")
        n = 0.0 if "outlet" in dormant else 2.0
        out = ids(s)
        state = {out["n"]: n, out["h"]: 1.5e6, out["P"]: 1.0e5}
        source = unit(ProbeSource(), "F1", {"outlet": [s]}, [], ["S"])
        compiled = compiled_of([source], [s], [pin(out["n"], "molar_flow", n)], state)
        columns = (out["n"], out["h"], out["P"])
        return generator.Built(compiled, state, "F1", columns, {"outlet_dormant": "outlet"})

    return generator.Case("F1 (test.probe_source)", ("outlet",), ("n",), build)


def test_c3_every_pattern_and_set_of_the_probes_passes() -> None:
    report = generator.run([_mixer(True), _source()])
    assert report.failures == []
    # mixer: 2^2 patterns x 2 sets, of which the two with one port dormant are unreachable by its
    # mole row; source: 2^1 patterns x 1 set
    assert (report.judged, report.infeasible) == (6, 4)


def test_c3_the_mutation_fails_naming_the_row() -> None:
    """Without its form, the dormant mixer with its duty pinned loses rank in the outlet's h:
    the generator names the energy row. With the outlet's h pinned (C5's case) no form is needed,
    so that set passes."""
    report = generator.run([_mixer(False)])
    assert report.failures == [
        "M1 (test.probe_mixer) ['inlet', 'outlet'] q: zero_flow_form_missing(M1, energy)"
    ]
    assert (report.judged, report.infeasible) == (4, 4)


# -- E-F6-9 on `std.feed`, `std.sink`, `std.turbine` (F6-W4b3d) --------------------------------

EQUILIBRIUM: Final = PointOpening(
    ("VAPOR", "LIQUID"), frozenset({"VAPOR", "LIQUID"}), "equilibrium"
)
#: The turbine case's inlet (superheated steam, `ELEMENTAL-ref-v1`) and outlet pressure.
T_IN, P_IN, P_OUT = 500.0, 1.5e5, 6.0e4


def _compiled(
    units: list[UnitToCompile],
    connections: list[ConnectionLayout],
    specs: list[SpecificationRow],
    state: dict[str, float],
    model: MaterialModel,
    points: tuple[str, ...],
) -> CompiledUnitsV2:
    return compile_units(
        units,
        connections,
        model,
        dict.fromkeys(points, EQUILIBRIUM),
        configuration_sha256=CONFIGURATION,
        data_lock_sha256=DATA_LOCK,
        state=state,
        specifications=specs,
    )


def _open(model: MaterialModel, pid: str, inputs: tuple[float, ...]) -> float:
    """The point opened at `inputs`; its first (mixture) output there."""
    model.open(pid, inputs)
    return float(model.evaluate(pid, inputs).values[0])


def _feed(feed: type[Feed] = Feed) -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s1 = connection("S1")
        out = ids(s1)
        n = 0.0 if "outlet" in dormant else 1.0
        t = owned("feed", "x", "feed_t")
        state = {out["n"]: n, out["h"]: 1.5e6, out["P"]: 101325.0, t: 300.0}
        model = material()
        units = [unit(feed(300.0, 101325.0), "feed", {"outlet": [s1]}, [], ["S1"])]
        compiled = _compiled(
            units, [s1], [pin(out["n"], "molar_flow", n)], state, model, ("feed#feed",)
        )
        _open(model, "feed#feed", (n, 300.0, 101325.0))
        columns = (out["n"], out["h"], out["P"], t)
        triggers = {} if feed is _NoForm else {"feed_dormant": "outlet"}
        return generator.Built(compiled, state, "feed", columns, triggers, model)

    return generator.Case("feed (std.feed)", ("outlet",), ("n",), build)


def _sink() -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s = connection("S")
        inlet = ids(s)
        n = 0.0 if "inlet" in dormant else 1.0
        state = {inlet["n"]: n, inlet["h"]: -2.4e6, inlet["P"]: 101325.0}
        specs = [
            pin(inlet["n"], "molar_flow", n),
            pin(inlet["h"], "specific_enthalpy", -2.4e6),
            pin(inlet["P"], "pressure", 101325.0),
        ]
        model = material()
        units = [unit(Sink(), "sink", {"inlet": [s]}, ["S"], [])]
        compiled = _compiled(units, [s], specs, state, model, ())
        return generator.Built(compiled, state, "sink", (), {}, model)

    return generator.Case("sink (std.sink)", ("inlet",), ("inlet",), build)


def _turbine() -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s1, s2 = connection("S1"), connection("S2")
        i, o = ids(s1), ids(s2)
        n_in = 0.0 if "inlet" in dormant else 1.0
        n_out = 0.0 if "outlet" in dormant else 1.0
        model = material()
        sibling = model.detached()  # the inlet's h from its (T, P): no point of the case
        sibling.state_point(
            "probe#tp", StateInputs(((i["n"],),), ("T", i["P"])),
            (("T", "temperature"), ("P", "pressure")), SUBSTREAM,
            PhasePolicy("method", "equilibrium"), OutputRequest(mixture=("enthalpy_flow",)),
        )  # fmt: skip
        flow = _open(sibling, "probe#tp", (1.0, T_IN, P_IN))
        h_in = flow / M_H2O
        isen_s, work = owned("turbine", "x", "isen_s"), owned("turbine", "W", "work")
        state = {
            i["n"]: n_in, i["h"]: h_in, i["P"]: P_IN,
            o["n"]: n_out, o["h"]: h_in, o["P"]: P_OUT, work: 0.0,
        }  # fmt: skip
        specs = [
            pin(i["n"], "molar_flow", n_in),
            pin(i["h"], "specific_enthalpy", h_in),
            pin(i["P"], "pressure", P_IN),
        ]
        units = [
            unit(
                Turbine(P_OUT, 0.85),
                "turbine",
                {"inlet": [s1], "outlet": [s2]},
                ["S1"],
                ["S2"],
            )
        ]
        compiled = _compiled(units, [s1, s2], specs, state, model, ("turbine#in", "turbine#isen"))
        entropy = _open(model, "turbine#in", (n_in, h_in, P_IN))
        state[isen_s] = entropy
        _open(model, "turbine#isen", (n_in, entropy, P_OUT))
        columns = (o["n"], o["h"], o["P"], isen_s, work)
        return generator.Built(
            compiled, state, "turbine", columns, {"machine_dormant": "outlet"}, model
        )

    return generator.Case("turbine (std.turbine)", ("inlet", "outlet"), ("inlet",), build)


class _NoForm(Feed):
    """The mutation: `std.feed` without its form."""

    def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
        return dataclasses.replace(super().contribute(decl, wiring, material, mode), forms=())


def test_c4_e_f6_9_on_std_feed_sink_turbine() -> None:
    report = generator.run([_feed(), _sink(), _turbine()])
    print(f"E-F6-9 std: judged {report.judged}, unbalanced {report.unbalanced}")
    assert report.failures == []
    # feed 2 x 1; sink 2 x 1; turbine 4 x 1, every pattern judged (ruling 1), the two with one
    # port dormant with a failing mole row
    assert (report.judged, report.unbalanced, report.infeasible) == (8, 2, 0)
    manifests = {
        "std.feed": feed_module.MANIFEST,
        "std.sink": sink_module.MANIFEST,
        "std.turbine": machines.TURBINE_MANIFEST,
    }
    for model_id, manifest in manifests.items():
        print(f"§4.10 {model_id}: {generator.sheet_row(manifest)}")
    assert generator.check_sheet(manifests) == []


def test_c4_mutations_name_their_failure() -> None:
    """A dropped form: the dormant feed loses rank in its outlet's h, `feed_h` named. A wrong
    kind: the sheet check names the unit and the member."""
    report = generator.run([_feed(_NoForm)])
    print(f"E-F6-9 mutation (dropped form): {report.failures}")
    assert report.failures == ["feed (std.feed) ['outlet'] n: zero_flow_form_missing(feed, feed_h)"]
    wrong = {**machines.TURBINE_MANIFEST, "reactivation": {"outlet": {"kind": "copy_inlet"}}}
    failures = generator.check_sheet({"std.turbine": wrong})
    print(f"E-F6-9 mutation (wrong kind): {failures}")
    # F6-W5b1b: an outlet re-seeded `copy_inlet` also renders `t_seed` `-` (DECISION F6-W5b1b-2)
    assert failures == [
        "std.turbine: reactivation {'outlet': 'copy_inlet'}, sheet §4.10 {'outlet': 'unit_code'}",
        "std.turbine: t_seed '-', sheet §4.10 'inlet T'",
    ]


# -- E-F6-9 on `std.valve`, `std.splitter` (F6-W5b1b) ------------------------------------------

#: The copy cases' inlet (h, P) and the valve's outlet pressure (no point reads h).
H_COPY, P_COPY, P_VALVE = -2.4e6, 2.0e5, 1.0e5


def _inlet_pins(inlet: dict[str, str], n: float) -> list[SpecificationRow]:
    return [
        pin(inlet["n"], "molar_flow", n),
        pin(inlet["h"], "specific_enthalpy", H_COPY),
        pin(inlet["P"], "pressure", P_COPY),
    ]


def _valve() -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s1, s2 = connection("S1"), connection("S2")
        i, o = ids(s1), ids(s2)
        n_in = 0.0 if "inlet" in dormant else 1.0
        n_out = 0.0 if "outlet" in dormant else 1.0
        state = {
            i["n"]: n_in, i["h"]: H_COPY, i["P"]: P_COPY,
            o["n"]: n_out, o["h"]: H_COPY, o["P"]: P_VALVE,
        }  # fmt: skip
        model = material()
        units = [unit(Valve(P_VALVE), "valve", {"inlet": [s1], "outlet": [s2]}, ["S1"], ["S2"])]
        compiled = _compiled(units, [s1, s2], _inlet_pins(i, n_in), state, model, ())
        return generator.Built(compiled, state, "valve", (o["n"], o["h"], o["P"]), {}, model)

    return generator.Case("valve (std.valve)", ("inlet", "outlet"), ("inlet",), build)


#: The splitter's specification sets: the split fraction r.
SPLIT_SETS: Final = {"r 0.3": 0.3, "r 0": 0.0}


def _splitter() -> generator.Case:
    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        r = SPLIT_SETS[spec_set]
        s, one, two = connection("S"), connection("O1"), connection("O2")
        i, o1, o2 = ids(s), ids(one), ids(two)
        n_in = 0.0 if "inlet" in dormant else 1.0
        state = {i["n"]: n_in, i["h"]: H_COPY, i["P"]: P_COPY}
        for port, o, share in (("O1", o1, r * 1.0), ("O2", o2, (1.0 - r) * 1.0)):
            # a flowing branch carries its share of 1 mol/s, or 0.5 where the share is 0 (that
            # pattern is then unreachable by its mole row, as it is physically)
            n = 0.0 if port in dormant else (share or 0.5)
            state.update({o["n"]: n, o["h"]: H_COPY, o["P"]: P_COPY})
        model = material()
        units = [
            unit(Splitter(r), "splitter", {"inlet": [s], "outlet": [one, two]}, ["S"], ["O1", "O2"])
        ]
        compiled = _compiled(units, [s, one, two], _inlet_pins(i, n_in), state, model, ())
        columns = (o1["n"], o1["h"], o1["P"], o2["n"], o2["h"], o2["P"])
        return generator.Built(compiled, state, "splitter", columns, {}, model)

    return generator.Case(
        "splitter (std.splitter)", ("inlet", "O1", "O2"), tuple(SPLIT_SETS), build
    )


def test_c3_e_f6_9_on_std_valve_and_splitter() -> None:
    """Every pattern x set judged: no failure; the counts per unit; §4.10's rows of the five
    registered or sheet-checked units (feed, sink, turbine, valve, splitter) match."""
    counts = {}
    for case in (_valve(), _splitter()):
        report = generator.run([case])
        counts[case.name] = (report.judged, report.unbalanced, report.infeasible)
        print(f"E-F6-9 {case.name}: judged {report.judged}, unbalanced {report.unbalanced}")
        assert report.failures == []
    # every pattern judged (ruling 1); valve 4 x 1, the two with one port dormant with a failing
    # mole row; splitter 8 x 2: balanced are none and all dormant at r 0.3, O1 and all dormant
    # at r 0
    assert counts == {"valve (std.valve)": (4, 2, 0), "splitter (std.splitter)": (16, 12, 0)}
    manifests = {
        "std.feed": feed_module.MANIFEST,
        "std.sink": sink_module.MANIFEST,
        "std.turbine": machines.TURBINE_MANIFEST,
        "std.valve": valve_module.MANIFEST,
        "std.splitter": splitter_module.MANIFEST,
    }
    for model_id, manifest in manifests.items():
        print(f"§4.10 {model_id}: {generator.sheet_row(manifest)}")
    assert generator.check_sheet(manifests) == []


def test_c3_the_wrong_kind_mutation_names_its_failure() -> None:
    """The splitter's outlet re-seeded `unit_code` instead of `copy_inlet`: the sheet check names
    the kind."""
    wrong = {**splitter_module.MANIFEST, "reactivation": {"outlet": {"kind": "unit_code"}}}
    failures = generator.check_sheet({"std.splitter": wrong})
    print(f"E-F6-9 mutation (wrong kind): {failures}")
    # A `unit_code` seed that reads no point excuses `t_seed` too (DECISION F6-W5b2-5): the kind
    # alone is named.
    assert failures == [
        "std.splitter: reactivation {'outlet': 'unit_code'}, sheet §4.10 {'outlet': 'copy_inlet'}",
    ]


# -- E-F6-9 on `std.mixer`, `std.heater` in duty mode (F6-W5b2) --------------------------------


def _mixer_std(make: type[Mixer] = Mixer) -> generator.Case:
    """Two inlets `I1`, `I2` (each its own pattern name; the form's port is dormant when both
    are, D7) and the outlet; one set (no specification: the mixer has none). `make` builds the
    unit (a mutation's subclass)."""

    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        one, two, out = connection("I1"), connection("I2"), connection("O")
        i1, i2, o = ids(one), ids(two), ids(out)
        n1 = 0.0 if "I1" in dormant else 1.0
        n2 = 0.0 if "I2" in dormant else 0.5
        # a flowing outlet carries the inlets' sum, or 0.5 where that is 0 (the pattern is then
        # unreachable by the mole row, as it is physically)
        n_out = 0.0 if "outlet" in dormant else (n1 + n2 or 0.5)
        state = {
            i1["n"]: n1, i1["h"]: H_COPY, i1["P"]: P_COPY,
            i2["n"]: n2, i2["h"]: 2.0 * H_COPY, i2["P"]: P_COPY,
            o["n"]: n_out, o["h"]: H_COPY, o["P"]: P_COPY,
        }  # fmt: skip
        specs = [
            *_inlet_pins(i1, n1),
            pin(i2["n"], "molar_flow", n2),
            pin(i2["h"], "specific_enthalpy", 2.0 * H_COPY),
            pin(i2["P"], "pressure", P_COPY),
        ]
        model = material()
        units = [unit(make(), "mixer", {"inlet": [one, two], "outlet": [out]}, ["I1", "I2"], ["O"])]
        compiled = _compiled(units, [one, two, out], specs, state, model, ())
        return generator.Built(
            compiled,
            state,
            "mixer",
            (o["n"], o["h"], o["P"]),
            {"mixer_dormant": "outlet"} if make is Mixer else {},
            model,
        )

    return generator.Case("mixer (std.mixer)", ("I1", "I2", "outlet"), ("none",), build)


#: The heater's specification sets: duty mode Q_spec (W), and T mode T_spec (K; F6-W5b2b) on
#: the probe's water at P_COPY = 2e5 Pa (liquid at 300 K, vapour at 450 K; T_sat ~ 393 K): the
#: `{derived: T, stream: S2}` X-form row, swapped at a dormant inlet instead of `htr_energy`
#: (sheet C5). The quality mode has no βP point (finding F6-W5b2b-F1): no set.
HEATER_SETS: Final = {"duty 0": 0.0, "duty 1000": 1000.0, "T 300": 300.0, "T 450": 450.0}
#: The T mode's specification (what `units_v2.binding` lowers `{derived: T, stream: S2}` to).
HTR_T: Final = "htr_out"


def _heater_std(swap_unit_row: bool = False) -> generator.Case:
    """`swap_unit_row`: the mutation of C5, the dormant inlet's label swapped for `htr_energy`
    while the T mode's X-form row stays."""

    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s1, s2 = connection("S1"), connection("S2")
        i, o = ids(s1), ids(s2)
        duty = owned("heater", "Q", "duty")
        value = HEATER_SETS[spec_set]
        t_mode = spec_set.startswith("T ")
        n_in = 0.0 if "inlet" in dormant else 1.0
        n_out = 0.0 if "outlet" in dormant else 1.0
        x_input = f"{HTR_T}~x[T]"
        state = {
            i["n"]: n_in, i["h"]: H_COPY, i["P"]: P_COPY,
            o["n"]: n_out, o["h"]: H_COPY, o["P"]: P_COPY, duty: 0.0 if t_mode else value,
            x_input: value,
        }  # fmt: skip
        if t_mode:
            kelvin = (0, 0, 0, 1, 0, 0, 0)
            mode = SpecificationRow(HTR_T, x_input, "temperature", value, kelvin, ("T", "S2"))
        else:
            mode = pin(duty, "heat_rate", value)
        specs = [*_inlet_pins(i, n_in), mode]
        model = material()
        units = [unit(Heater(0.0), "heater", {"inlet": [s1], "outlet": [s2]}, ["S1"], ["S2"])]
        compiled = _compiled(units, [s1, s2], specs, state, model, ())
        if t_mode:
            _open(model, f"{HTR_T}#xp", (n_out, value, P_COPY))
        if t_mode and swap_unit_row:
            key = ("heater", "heater_dormant")
            (label,) = compiled.labels[key]
            moved = dataclasses.replace(label, swapped="heater.htr_energy", tested=True)
            compiled = dataclasses.replace(compiled, labels={**compiled.labels, key: (moved,)})
        columns = (o["n"], o["h"], o["P"], duty)
        return generator.Built(
            compiled, state, "heater", columns, {"heater_dormant": "outlet"}, model
        )

    return generator.Case("heater (std.heater)", ("inlet", "outlet"), tuple(HEATER_SETS), build)


def test_c4_the_heater_t_mode_swaps_the_x_form_row() -> None:
    """Sheet §4.10's heater row in full: `inlet -> htr_energy`, or the X-form spec (C5): in T
    mode the dormant inlet's label swaps `htr_out#xform` (`not_applicable`), `htr_energy` stays."""
    swapped = {}
    for spec_set in HEATER_SETS:
        built = _heater_std().build(frozenset({"inlet", "outlet"}), spec_set)
        (label,) = built.compiled.labels[("heater", "heater_dormant")]
        swapped[spec_set] = (label.swapped, label.report)
    print(f"\n§4.10 heater, swapped at a dormant inlet per set: {swapped}")
    unit_row = ("heater.htr_energy", ("tested", "zero_flow_conflict"))
    xform = (f"{HTR_T}#xform", ("not_applicable", "zero_flow"))
    assert swapped == {"duty 0": unit_row, "duty 1000": unit_row, "T 300": xform, "T 450": xform}


def test_c4_the_x_form_row_left_at_dormancy_is_named() -> None:
    """Mutation: the T mode's X-form row not swapped at a dormant inlet (`htr_energy` swapped
    instead): Q's column loses rank and the generator names the X-form row."""
    report = generator.run([_heater_std(swap_unit_row=True)])
    print(f"E-F6-9 mutation (X-form row not swapped): {report.failures}")
    assert report.failures == [
        f"heater (std.heater) {dormant} T {t}: zero_flow_form_missing(heater, {HTR_T}#xform)"
        for dormant in (["outlet"], ["inlet", "outlet"])
        for t in (300, 450)
    ]


def test_c4_e_f6_9_on_std_mixer_and_heater() -> None:
    """Every pattern x set judged: no failure; the counts per unit; §4.10's rows of the seven
    units matched (the heater's C5 swap of the X-form row: `test_c4_the_heater_t_mode_...`)."""
    counts = {}
    for case in (_mixer_std(), _heater_std()):
        report = generator.run([case])
        counts[case.name] = (report.judged, report.unbalanced, report.infeasible)
        print(f"E-F6-9 {case.name}: judged {report.judged}, unbalanced {report.unbalanced}")
        assert report.failures == []
    # every pattern judged (ruling 1); mixer 8 x 1: balanced are none, I1, I2 and all three
    # dormant; heater 4 x 4: none and both
    assert counts == {"mixer (std.mixer)": (8, 4, 0), "heater (std.heater)": (16, 8, 0)}
    manifests = {
        "std.feed": feed_module.MANIFEST,
        "std.sink": sink_module.MANIFEST,
        "std.mixer": mixer_module.MANIFEST,
        "std.splitter": splitter_module.MANIFEST,
        "std.heater": heater_module.MANIFEST,
        "std.valve": valve_module.MANIFEST,
        "std.turbine": machines.TURBINE_MANIFEST,
    }
    for model_id, manifest in manifests.items():
        print(f"§4.10 {model_id}: {generator.sheet_row(manifest)}")
    assert generator.check_sheet(manifests) == []


def test_c4_the_mixer_without_its_form_names_mix_energy() -> None:
    """Mutation: `std.mixer` with no form: at a dormant outlet `mix_energy` loses rank and the
    generator names it (every such pattern judged, ruling 1)."""

    class _Formless(Mixer):
        def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
            found = super().contribute(decl, wiring, material, mode)
            return dataclasses.replace(found, forms=())

    report = generator.run([_mixer_std(_Formless)])
    print(f"E-F6-9 mutation (formless mixer): {report.failures}")
    assert report.failures == [
        f"mixer (std.mixer) {dormant} none: zero_flow_form_missing(mixer, mix_energy)"
        for dormant in (["outlet"], ["I1", "outlet"], ["I2", "outlet"], ["I1", "I2", "outlet"])
    ]


# -- E-F6-9 on `std.pump` and `std.compressor` (F6-W5b3) -------------------------------------------

#: (make, T_I, P_I, P_O): the pump on compressed liquid water, the compressor on steam
#: (`ELEMENTAL-ref-v1`, `composed.iapws95-v1`).
MACHINE_CASES: Final[dict[str, tuple[Any, float, float, float]]] = {
    "pump isentropic": (lambda p, e: Pump(p, e, "isentropic"), 300.0, 1.0e5, 1.0e7),
    "pump incompressible": (lambda p, e: Pump(p, e, "incompressible"), 300.0, 1.0e5, 1.0e7),
    "compressor": (Compressor, 500.0, 6.0e4, 1.5e5),
}


def _machine(name: str, make: Any = None, triggers: Any = None) -> generator.Case:
    """`_turbine`'s case for the pump or compressor `name` (`make` replaces its class, `triggers`
    its forms' triggers)."""
    default, t_in, p_in, p_out = MACHINE_CASES[name]
    build_unit = make or default

    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s1, s2 = connection("S1"), connection("S2")
        i, o = ids(s1), ids(s2)
        n_in = 0.0 if "inlet" in dormant else 1.0
        n_out = 0.0 if "outlet" in dormant else 1.0
        model = material()
        sibling = model.detached()  # the inlet's h from its (T, P): no point of the case
        sibling.state_point(
            "probe#tp", StateInputs(((i["n"],),), ("T", i["P"])),
            (("T", "temperature"), ("P", "pressure")), SUBSTREAM,
            PhasePolicy("method", "equilibrium"), OutputRequest(mixture=("enthalpy_flow",)),
        )  # fmt: skip
        h_in = _open(sibling, "probe#tp", (1.0, t_in, p_in)) / M_H2O
        machine: Machine = build_unit(p_out, 0.8)
        work = owned("machine", "W", "work")
        state = {
            i["n"]: n_in, i["h"]: h_in, i["P"]: p_in,
            o["n"]: n_out, o["h"]: h_in, o["P"]: p_out, work: 0.0,
        }  # fmt: skip
        specs = [
            pin(i["n"], "molar_flow", n_in),
            pin(i["h"], "specific_enthalpy", h_in),
            pin(i["P"], "pressure", p_in),
        ]
        units = [unit(machine, "machine", {"inlet": [s1], "outlet": [s2]}, ["S1"], ["S2"])]
        points = ("machine#in", "machine#isen") if machine.isentropic else ("machine#in",)
        compiled = _compiled(units, [s1, s2], specs, state, model, points)
        columns: tuple[str, ...] = (o["n"], o["h"], o["P"], work)
        entropy = _open(model, "machine#in", (n_in, h_in, p_in))
        if machine.isentropic:
            isen_s = owned("machine", "x", "isen_s")
            state[isen_s] = entropy
            _open(model, "machine#isen", (n_in, entropy, p_out))
            columns = (o["n"], o["h"], o["P"], isen_s, work)
        found = {"machine_dormant": "outlet"} if triggers is None else triggers
        return generator.Built(compiled, state, "machine", columns, found, model)

    return generator.Case(
        f"{name} ({build_unit(1.0, 1.0).model_id})", ("inlet", "outlet"), ("inlet",), build
    )


def test_c5_e_f6_9_on_std_pump_and_compressor() -> None:
    """Every pattern x set judged: no failure; the counts per case; §4.10's nine rows matched."""
    counts = {}
    for name in MACHINE_CASES:
        report = generator.run([_machine(name)])
        counts[name] = (report.judged, report.unbalanced, report.infeasible)
        print(f"E-F6-9 {name}: judged {report.judged}, unbalanced {report.unbalanced}")
        assert report.failures == []
    # 4 patterns x 1 set, every one judged (ruling 1): balanced are none and both dormant
    assert counts == dict.fromkeys(MACHINE_CASES, (4, 2, 0))
    manifests = {
        "std.feed": feed_module.MANIFEST,
        "std.sink": sink_module.MANIFEST,
        "std.mixer": mixer_module.MANIFEST,
        "std.splitter": splitter_module.MANIFEST,
        "std.heater": heater_module.MANIFEST,
        "std.valve": valve_module.MANIFEST,
        "std.turbine": machines.TURBINE_MANIFEST,
        "std.pump": machines.PUMP_MANIFEST,
        "std.compressor": machines.COMPRESSOR_MANIFEST,
    }
    for model_id in ("std.pump", "std.compressor"):
        print(f"§4.10 {model_id}: {generator.sheet_row(manifests[model_id])}")
    assert generator.check_sheet(manifests) == []


def test_c5_mch_energy_not_swapped_at_dormancy_is_named() -> None:
    """Mutation: the pump's form swaps nothing (`mch_energy` stays at a dormant outlet): its ĥ_O
    column loses rank and the generator names `mch_energy`."""

    class _Unswapped(Pump):
        def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
            found = super().contribute(decl, wiring, material, mode)
            return dataclasses.replace(found, forms=())

    unswapped = _machine("pump isentropic", lambda p, e: _Unswapped(p, e, "isentropic"), {})
    report = generator.run([unswapped])
    print(f"E-F6-9 mutation (pump, mch_energy kept): {report.failures}")
    assert report.failures == [
        f"pump isentropic (std.pump) {dormant} inlet: zero_flow_form_missing(machine, mch_energy)"
        for dormant in (["outlet"], ["inlet", "outlet"])
    ]


# -- E-F6-9 on `std.flash` (F6-W5b4a2) --------------------------------------------------------

#: The flash's specification sets on pure water at 1e5 Pa from a 300 K liquid inlet: the duty
#: giving ĥ_D at 300 K (subcooled), half-way between 350 K and 450 K (two-phase) and at 450 K
#: (superheated), and the drum's T (sheet C3; 300 K, 450 K; T_sat would be degenerate).
FLASH_SETS: Final = {
    "duty 0": ("duty", (300.0,)),
    "duty two-phase": ("duty", (350.0, 450.0)),
    "duty 450": ("duty", (450.0,)),
    "T 300": ("T", (300.0,)),
    "T 450": ("T", (450.0,)),
}
FLS_T: Final = "fls_t"
P_FLASH: Final = 1.0e5


def _h_water(sibling: MaterialModel, t: float) -> float:
    return _open(sibling, "probe#tp", (1.0, t, P_FLASH)) / M_H2O


def _flash(swap_energy: bool = True) -> generator.Case:
    """`swap_energy` False: the mutation of C5, `flash_dormant` swapping nothing (`fls_energy`
    stays at a dormant inlet)."""
    from openflowsheet.std.flash import Flash

    class _Unswapped(Flash):
        def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
            found = super().contribute(decl, wiring, material, mode)
            forms = tuple(f for f in found.forms if f.id != "flash_dormant")
            return dataclasses.replace(found, forms=forms)

    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        s1, sv, sl = connection("S1"), connection("SV"), connection("SL")
        i, v, liquid = ids(s1), ids(sv), ids(sl)
        kind, temperatures = FLASH_SETS[spec_set]
        n_in = 0.0 if "inlet" in dormant else 1.0
        model = material()
        sibling = model.detached()
        sibling.state_point(
            "probe#tp", StateInputs(((i["n"],),), ("T", i["P"])),
            (("T", "temperature"), ("P", "pressure")), SUBSTREAM,
            PhasePolicy("method", "equilibrium"), OutputRequest(mixture=("enthalpy_flow",)),
        )  # fmt: skip
        h_in = _h_water(sibling, 300.0)
        h_drum = sum(_h_water(sibling, t) for t in temperatures) / len(temperatures)
        duty, h = owned("flash", "Q", "duty"), owned("flash", "x", "h")
        q = 0.0 if kind == "T" or n_in == 0.0 else M_H2O * n_in * (h_drum - h_in)
        h_drum = h_drum if n_in else h_in
        state = {
            i["n"]: n_in, i["h"]: h_in, i["P"]: P_FLASH, h: h_drum, duty: q,
            v["P"]: P_FLASH, liquid["P"]: P_FLASH,
        }  # fmt: skip
        specs = [
            pin(i["n"], "molar_flow", n_in),
            pin(i["h"], "specific_enthalpy", h_in),
            pin(i["P"], "pressure", P_FLASH),
        ]
        x_input = f"{FLS_T}~x[T]"
        if kind == "T":
            state[x_input] = temperatures[0]
            kelvin = (0, 0, 0, 1, 0, 0, 0)
            specs.append(
                SpecificationRow(
                    FLS_T, x_input, "temperature", temperatures[0], kelvin, ("T", "SV")
                )
            )
        else:
            specs.append(pin(duty, "heat_rate", q))
        # the drum opened at the probe; a flowing routed port carries its phase's amount (D9 at
        # a VLE drum: VAPOR -> vapor, LIQUID -> liquid; 1.0 where the drum has no such phase, so
        # its routed row does not hold), a dormant one +0.0
        drum = (n_in, h_drum, P_FLASH)
        made = Flash(0.0) if swap_energy else _Unswapped(0.0)
        ports = {"inlet": [s1], "vapor": [sv], "liquid": [sl]}
        units = [unit(made, "flash", ports, ["S1"], ["SV", "SL"])]
        outlets = (("vapor", v, "VAPOR"), ("liquid", liquid, "LIQUID"))
        for port, layout, _ in outlets:  # the pattern, for the forms' selection
            state[layout["n"]] = 0.0 if port in dormant else 1.0
        compiled = _compiled(units, [s1, sv, sl], specs, state, model, ("flash#drum",))
        _open(model, "flash#drum", drum)
        phases = {"VAPOR": 0.0, "LIQUID": 0.0}
        if n_in:
            found = model.evaluate("flash#drum", drum)
            signature = model.signature("flash#drum")
            phases.update((p, a[0]) for p, a in zip(signature, found.phase_amounts, strict=True))
        if kind == "T":
            _open(model, f"{FLS_T}#xp", (n_in, temperatures[0], P_FLASH))
        routed = {}
        for port, layout, phase in outlets:
            flowing = port not in dormant
            state[layout["n"]] = (phases[phase] or 1.0) if flowing else 0.0
            state[layout["h"]] = h_drum if flowing else h_in
            routed[f"flash.route_{port}_0"] = state[layout["n"]] - phases[phase]
            routed[f"flash.fls_h_{port}"] = 0.0  # ĥ_port the start's phase_outlet: it holds
        columns = (v["n"], v["h"], v["P"], liquid["n"], liquid["h"], liquid["P"], h, duty)
        if kind == "T":
            columns = (*columns, x_input)
        triggers = {"flash_dormant": "inlet", "flash_outlet_vapor": "vapor"}
        triggers["flash_outlet_liquid"] = "liquid"
        if not swap_energy:
            del triggers["flash_dormant"]
        return generator.Built(compiled, state, "flash", columns, triggers, model, routed)

    ports = ("inlet", "vapor", "liquid")
    return generator.Case("flash (std.flash)", ports, tuple(FLASH_SETS), build)


def test_c5_e_f6_9_on_std_flash() -> None:
    """Every pattern x set judged: no failure; reachable per set are the drum's own split and
    the all-dormant pattern; §4.10's ten rows matched."""
    from openflowsheet.std import flash as flash_module

    counts = {}
    for spec_set in FLASH_SETS:
        case = _flash()
        report = generator.run([dataclasses.replace(case, sets=(spec_set,))])
        counts[spec_set] = (report.judged, report.unbalanced, report.infeasible)
        print(f"E-F6-9 flash {spec_set}: judged {report.judged}, unbalanced {report.unbalanced}")
        assert report.failures == [], report.failures
    # every pattern judged (ruling 1); balanced are the drum's own split and all dormant
    assert counts == dict.fromkeys(FLASH_SETS, (8, 6, 0))
    print(f"§4.10 std.flash: {generator.sheet_row(flash_module.MANIFEST)}")
    manifests = {
        "std.feed": feed_module.MANIFEST,
        "std.sink": sink_module.MANIFEST,
        "std.mixer": mixer_module.MANIFEST,
        "std.splitter": splitter_module.MANIFEST,
        "std.heater": heater_module.MANIFEST,
        "std.valve": valve_module.MANIFEST,
        "std.turbine": machines.TURBINE_MANIFEST,
        "std.pump": machines.PUMP_MANIFEST,
        "std.compressor": machines.COMPRESSOR_MANIFEST,
        "std.flash": flash_module.MANIFEST,
    }
    assert generator.check_sheet(manifests) == []


def test_c5_fls_energy_not_swapped_at_dormancy_is_named() -> None:
    """Mutation: the flash without `flash_dormant` (`fls_energy` stays at a dormant inlet): ĥ_D's
    column loses rank in duty, and the generator names `fls_energy`."""
    case = dataclasses.replace(_flash(swap_energy=False), sets=("duty 0",))
    report = generator.run([case])
    print(f"E-F6-9 mutation (flash, fls_energy kept): {report.failures}")
    assert report.failures == [
        f"flash (std.flash) {dormant} duty 0: zero_flow_form_missing(flash, fls_energy)"
        for dormant in (
            ["inlet"],
            ["inlet", "vapor"],
            ["inlet", "liquid"],
            ["inlet", "liquid", "vapor"],
        )
    ]


def test_x08r1_the_inlet_trigger_fails_checks_1_prime_and_2() -> None:
    """X08-R1 step 0 as a committed check (ruling 1, amendment A1): the pump's form triggered on
    the inlet, as before ruling 1. Every pattern judged: at (inlet flowing, outlet dormant) the
    ĥ_O column loses rank (`mch_energy` named) and the dormant outlet is not labelled; at the
    mirror (inlet dormant, outlet flowing) the flowing outlet is labelled (check 1′)."""

    class _InletTriggered(Pump):
        def contribute(self, decl: Any, wiring: Any, material: Any, mode: str) -> Any:
            found = super().contribute(decl, wiring, material, mode)
            forms = tuple(dataclasses.replace(f, trigger=("port", "inlet")) for f in found.forms)
            return dataclasses.replace(found, forms=forms)

    case = _machine(
        "pump isentropic",
        lambda p, e: _InletTriggered(p, e, "isentropic"),
        {"machine_dormant": "inlet"},
    )
    report = generator.run([case])
    print(f"E-F6-9 mutation (pump, inlet trigger): {report.failures}")
    where = "pump isentropic (std.pump)"
    assert report.failures == [
        f"{where} ['inlet'] inlet: S2~h labelled True, connection S2 dormant False "
        "(form machine_dormant)",
        f"{where} ['outlet'] inlet: S2~h labelled False, connection S2 dormant True "
        "(form machine_dormant)",
        f"{where} ['outlet'] inlet: zero_flow_form_missing(machine, mch_energy)",
    ]
