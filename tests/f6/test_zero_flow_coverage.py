"""F6-W4b1 acceptance C3: E-F6-9's generator (`scripts/zero_flow_coverage.py`) on the probe units,
with a mutation control (the mixer without its form).

`std.feed` and `std.turbine` declare forms too, but each reads a state point on its triggering
port, and sheet C4's dormant point is not built (finding F6-W4b1-F1): they are not cases here.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import zero_flow_coverage as generator  # noqa: E402
from probe_forms import (  # noqa: E402
    ProbeSource,
    compiled_of,
    connection,
    ids,
    mixer_flowsheet,
    owned,
    pin,
    unit,
)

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
