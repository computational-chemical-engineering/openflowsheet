"""F6-W5b1b tasks 1 and 2: F6S.A3 on `std.splitter` with the sheet method (sheet §4.4), and
Q1.A9 (a) on the production splitter.

The production `std.splitter` declares `spl_n[<j>,<component>]` at every C, named by D1's carried
index (F5-WO2a, F5-WO2b Q5 (b); finding F6-W5b1-F3, as `SheetValve`); `SheetSplitter` is the
production class. The inlet `I` is a
pinned boundary connection at (n, ĥ(T_I, P_I), P_I), each branch `O1`, `O2` a `std.sink`'s.

- SPL-R: the rows at the closed form (n_Oj = φ_j n_I in `decimal`, ĥ_Oj = ĥ_I, P_Oj = P_I) at
  VLV-1's amounts (1.2, 0.9, 0.3), r = 0.3 (R);
- SPL-F: flowing, r = 0.3, (1, 1, 1) at 360 K, 1.8e5 Pa: `VERIFIED`, T_Oj = T_I (P);
- SPL-Z: the dormant inlet, r = 0.3;
- SPL-0: φ_1 = 0 (r = 0): branch O1 dormant;
- in all three every outlet ĥ bitwise the inlet's (B).

Q1.A9 (a) (water, `probe_units`, C = 1; T_spec = 300 K, P = 101 325 Pa): the root is the splitter
at r = 0 (O1 dormant), the warm start its state for the problem at r = 0.3. No form (sheet §4.4),
so nothing is labelled and nothing re-seeded: ĥ_O1 at the opening is the copy row's, bitwise the
inlet's. The splitter has no state point; the count is 0 at every call site by construction.

Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import math
import struct
from collections import Counter
from decimal import Decimal
from typing import Any, Final

import numpy as np
import probe_forms
import pytest
from probe_units import M_H2O, SUBSTREAM, material
from sheet_method import (
    COMPONENTS,
    STARTS,
    Sheet,
    certified,
    closed_state,
    ids,
    pin,
    pins,
    solve_from,
    start,
    start_h,
)
from test_reactivation_probes import by_site

from openflowsheet.material.model import LABEL_INPUTS, OutputRequest, PhasePolicy, StateInputs
from openflowsheet.numerics.newton import Trace
from openflowsheet.phase.contract import solve
from openflowsheet.std.sink import Sink
from openflowsheet.std.splitter import Splitter

N: Final = (1.0, 1.0, 1.0)
T_I, P_I = 360.0, 1.8e5
#: (n_I, r) per case.
CASES: Final = {
    "SPL-F": (N, 0.3),
    "SPL-Z": ((0.0, 0.0, 0.0), 0.3),
    "SPL-0": (N, 0.0),
}


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


class SheetSplitter(Splitter):
    """`std.splitter` at C = 3: `spl_n[<j>,<component>]` (since F5-WO2a the production rows, named
    by the binding's carried index)."""


def splitter_sheet(n: tuple[float, ...], h_in: float, r: float) -> Sheet:
    sheet = Sheet()
    sheet.add(SheetSplitter(r), "splitter", {"inlet": ["I"], "outlet": ["O1", "O2"]})
    sheet.add(Sink(), "sink1", {"inlet": ["O1"]})
    sheet.add(Sink(), "sink2", {"inlet": ["O2"]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", h_in))
    sheet.specifications.append(pin(inlet["P"], "pressure", P_I))
    return sheet


def _closed(n: tuple[float, ...], h_in: float, r: float) -> dict[str, float]:
    """The closed-form state by variable id: φ_j n_I in `decimal`, rounded once."""
    sheet = splitter_sheet(n, h_in, r)
    i = ids(sheet.connections["I"])
    values = {**dict(zip(i["n"], n, strict=True)), i["h"]: h_in, i["P"]: P_I}
    for name, phi in (("O1", Decimal(r)), ("O2", 1 - Decimal(r))):
        o = ids(sheet.connections[name])
        values.update((v, float(phi * Decimal(a))) for v, a in zip(o["n"], n, strict=True))
        values.update({o["h"]: h_in, o["P"]: P_I})
    return values


def run_splitter(
    n: tuple[float, ...], h_in: float, r: float, h0: float = 0.0
) -> tuple[Sheet, Any, Any]:
    """Solved from the closed form with the branches away from it (ĥ `h0`, the valve's 0.0 by
    default: DECISION F6-W5b1b-3)."""
    sheet = splitter_sheet(n, h_in, r)
    problem = sheet.problem()
    values = {**_closed(n, h_in, r)}
    for name in ("O1", "O2"):
        o = ids(problem.topology.layouts[name])
        values.update({**dict.fromkeys(o["n"], 0.5), o["h"]: h0, o["P"]: 1e5})
    return sheet, problem, solve_from(problem, start(problem, values))


def test_f6s_a3_rows_at_the_closed_form() -> None:
    """(R): every row's |r| <= 1e-12 x its largest |term| at the closed form (r = 0.3)."""
    n = (1.2, 0.9, 0.3)
    h_in = float(closed_state(n, T_I, P_I).h)
    problem = splitter_sheet(n, h_in, 0.3).problem()
    state = _closed(n, h_in, 0.3)
    x = np.array([state.get(v, 0.0) for v in problem.variable_ids])
    terms = {"n": max(n), "p": P_I, "h": abs(h_in)}
    found = {
        row: abs(r) / terms[row.split(".spl_")[1][0]]
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
        if row.startswith("splitter.")
    }
    print(f"\nSPL-R rows |r|/max|term|: {found}")
    assert len(found) == 3 * 2 + 2 * 2  # spl_n[j,c], spl_p[j], spl_h[j]
    assert max(found.values()) <= 1e-12


@pytest.mark.parametrize("case", sorted(CASES))
def test_f6s_a3_every_outlet_h_bitwise_the_inlets(case: str) -> None:
    n, r = CASES[case]
    h_in = float(closed_state(N, T_I, P_I).h)
    sheet, problem, result = run_splitter(n, h_in, r)
    assert result.outcome == "CONVERGED", result.message
    layouts = problem.topology.layouts
    i, one, two = (ids(layouts[c]) for c in ("I", "O1", "O2"))
    h_i = problem.at(i["h"], result.x)
    found = {c: problem.at(ids(layouts[c])["h"], result.x) for c in ("O1", "O2")}
    amounts = {c: [problem.at(v, result.x) for v in ids(layouts[c])["n"]] for c in ("O1", "O2")}
    certificate = certified(sheet, problem, result)
    status = certificate.certificate.verification_status
    points = {p.connection: p for p in certificate.stream_points}
    print(
        f"\n{case}: {result.outcome} in {len(result.attempts)} attempt(s); {status}; h_I {h_i!r}; "
        f"h_O {found}; n_O {amounts}; T_O "
        f"{ {c: getattr(points.get(c), 'temperature', None) for c in ('O1', 'O2')} }"
    )
    assert _bits(h_i) == _bits(h_in)
    assert all(_bits(h) == _bits(h_i) for h in found.values())
    if case == "SPL-0":
        assert all(_bits(a) == _bits(0.0) for a in amounts["O1"])  # φ_1 = 0: dormant
    if case == "SPL-Z":
        assert all(_bits(a) == _bits(0.0) for c in ("O1", "O2") for a in amounts[c])
    if case == "SPL-F":
        assert status == "VERIFIED"
        for c in ("O1", "O2"):
            assert abs(Decimal(points[c].temperature) - Decimal(T_I)) <= Decimal("3e-9")


def test_f6s_a3_bitwise_from_a_start_away_from_zero() -> None:
    """(B) from branch ĥ 1e6 J/kg (Q1.A9 (a)'s probe cold start): SPL-0's outlets bitwise the
    inlet's by the settle pass (LINE07-X08 ruling 11; a Newton update alone, h0 - fl(h0 - h_I),
    lands 1 ulp off from this start: finding F6-W5b1b-F1)."""
    h_in = float(closed_state(N, T_I, P_I).h)
    n, r = CASES["SPL-0"]
    _, problem, result = run_splitter(n, h_in, r, h0=1.0e6)
    assert result.outcome == "CONVERGED", result.message
    for c in ("O1", "O2"):
        assert _bits(problem.at(ids(problem.topology.layouts[c])["h"], result.x)) == _bits(h_in)


@pytest.mark.parametrize("at", STARTS)
def test_f6s_a3_bitwise_from_every_start(at: str) -> None:
    """(B) SPL-0 and SPL-Z from each measured branch ĥ (LINE07-X08 ruling 11): every outlet's
    ĥ bitwise the inlet's."""
    h_in = float(closed_state(N, T_I, P_I).h)
    for case in ("SPL-0", "SPL-Z"):
        n, r = CASES[case]
        _, problem, result = run_splitter(n, h_in, r, h0=start_h(at, h_in))
        assert result.outcome == "CONVERGED", (case, result.message)
        for c in ("O1", "O2"):
            h = problem.at(ids(problem.topology.layouts[c])["h"], result.x)
            assert _bits(h) == _bits(h_in), (case, c, h, h_in)


def test_the_production_splitter_names_its_c3_rows_by_the_carried_index() -> None:
    """F5-WO2a (F5-WO2b Q5 (b)): DECISION S2-4's C = 1 guard is gone; the production class at
    C = 3 declares `spl_n[<j>,<component>]` per branch and carried amount, in the inlet's carried
    order (the sheet's `COMPONENTS`)."""
    sheet = Sheet()
    sheet.add(Splitter(0.3), "splitter", {"inlet": ["I"], "outlet": ["O1", "O2"]})
    ((unit, _),) = sheet.units
    rows = unit.model.declare(unit.binding).rows
    assert unit.binding.ports["inlet"][0].carried == COMPONENTS
    moles = tuple(f"spl_n[{j},{c}]" for j in (1, 2) for c in COMPONENTS)
    assert rows == (*moles, "spl_p[1]", "spl_p[2]", "spl_h[1]", "spl_h[2]")


# -- Q1.A9 (a) on the production splitter (water, C = 1) ---------------------------------------

#: Q1.A9's water state (T_spec, P).
T_SPEC, P_SPEC = 300.0, 101325.0


def _h_water() -> float:
    """ĥ(T_spec, P) of water on `probe_units`' method (J/kg), from a detached TP point."""
    model = material()
    i = probe_forms.ids(probe_forms.connection("I"))
    model.state_point(
        "probe#tp", StateInputs(((i["n"],),), ("T", i["P"])),
        (("T", "temperature"), ("P", "pressure")), SUBSTREAM,
        PhasePolicy("method", "equilibrium"), OutputRequest(mixture=("enthalpy_flow",)),
    )  # fmt: skip
    inputs = (1.0, T_SPEC, P_SPEC)
    model.open("probe#tp", inputs)
    return float(model.evaluate("probe#tp", inputs).values[0]) / M_H2O


def _problem(r: float, h_in: float) -> Any:
    i, one, two = (probe_forms.connection(c) for c in ("I", "O1", "O2"))
    splitter = probe_forms.unit(
        Splitter(r), "SP", {"inlet": [i], "outlet": [one, two]}, ["I"], ["O1", "O2"]
    )
    inlet = probe_forms.ids(i)
    specs = [
        probe_forms.pin(inlet["n"], "molar_flow", 1.0),
        probe_forms.pin(inlet["h"], "specific_enthalpy", h_in),
        probe_forms.pin(inlet["P"], "pressure", P_SPEC),
    ]
    return probe_forms.problem_of([splitter], [i, one, two], specs)


def _cold(problem: Any, h_in: float, h0: float = 0.0) -> dict[str, float]:
    """The probe's cold start (`test_reactivation_probes._cold`) with the branches at ĥ `h0`
    (0.0 by default; DECISION F6-W5b1b-3: from the probe's 1e6 the root's copies ended 1 ulp off
    before the settle pass, finding F6-W5b1b-F1)."""
    i, one, two = (probe_forms.ids(problem.layouts[c]) for c in ("I", "O1", "O2"))
    return {
        i["n"]: 1.0, i["h"]: h_in, i["P"]: P_SPEC,
        one["h"]: h0, one["P"]: 1.0e5, two["n"]: 1.0, two["h"]: h0, two["P"]: 1.0e5,
    }  # fmt: skip


def _value(problem: Any, x: np.ndarray, connection: str, field: str) -> float:
    return problem.at(probe_forms.ids(problem.layouts[connection])[field], x)


def test_q1_a9_a_std_splitter_0_to_0_3_warm_from_the_dormant_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ĥ_O1 at the opening bitwise the inlet's; the count 0 at every call site; the warm root
    the cold start's (same signature, the state within 1e-9 scaled, bitwise reported); attempts."""
    h_in = _h_water()
    root = _problem(0.0, h_in)
    found = probe_forms.run(root, _cold(root, h_in))
    assert found.outcome == "CONVERGED", found.message
    x_root = np.array(found.x, dtype=np.float64)
    assert _bits(_value(root, x_root, "O1", "n")) == _bits(0.0)  # φ_1 = 0: the branch is dormant
    assert root.labelled == frozenset()  # no form: nothing written by a label

    warm = _problem(0.3, h_in)
    sites = by_site(monkeypatch)
    hooked: list[object] = []
    monkeypatch.setattr(warm, "reopen", lambda x, present: hooked.append(present) or x)
    seeded = warm.reactivate(x_root, frozenset())
    assert seeded.tobytes() == x_root.tobytes()  # nothing labelled: the start bitwise
    h_i = _value(warm, x_root, "I", "h")
    h_open = _value(warm, x_root, "O1", "h")
    assert _bits(h_open) == _bits(h_i) == _bits(h_in)  # the opening's ĥ
    LABEL_INPUTS.count = 0
    warm._x = seeded
    result = solve(warm, seeded, probe_forms.POLICY, trace=Trace())
    assert result.outcome == "CONVERGED", result.render()
    assert LABEL_INPUTS.count == 0 and sites == Counter()
    assert hooked == []  # a form-less problem: the contract never calls `reopen`
    x_warm = np.array(result.x, dtype=np.float64)
    assert _bits(_value(warm, x_warm, "O1", "h")) == _bits(h_i)

    cold = _problem(0.3, h_in)
    reference = probe_forms.run(cold, _cold(cold, h_in))
    assert reference.outcome == "CONVERGED", reference.message
    x_cold = np.array(reference.x, dtype=np.float64)
    assert result.attempts[-1].signature == reference.attempts[-1].signature
    worst = float(np.max(np.abs(x_warm - x_cold) / np.maximum(1.0, np.abs(x_cold))))
    print(
        f"\nQ1.A9 (a) std.splitter: h_I {h_i!r} (T {T_SPEC} K, P {P_SPEC} Pa); h_O1 at the "
        f"opening {h_open!r}; LABEL_INPUTS.count {LABEL_INPUTS.count} sites {dict(sites)}; "
        f"attempts warm {len(result.attempts)} cold {len(reference.attempts)}; n_O1 "
        f"{_value(warm, x_warm, 'O1', 'n')!r}; worst scaled difference {worst!r}; bitwise "
        f"{x_warm.tobytes() == x_cold.tobytes()}"
    )
    assert len(result.attempts) == 1  # the one opening is the start
    assert worst <= 1e-9
    assert math.isfinite(h_in)


def test_q1_a9_a_the_root_from_the_probes_cold_start() -> None:
    """The root (r = 0) from the probe's cold start (branch ĥ 1e6 J/kg): ĥ_O1 bitwise ĥ_I by
    the settle pass (LINE07-X08 ruling 11; 1 ulp off without it, finding F6-W5b1b-F1)."""
    h_in = _h_water()
    root = _problem(0.0, h_in)
    found = probe_forms.run(root, _cold(root, h_in, 1.0e6))
    assert found.outcome == "CONVERGED", found.message
    x_root = np.array(found.x, dtype=np.float64)
    assert _bits(_value(root, x_root, "O1", "h")) == _bits(h_in)


@pytest.mark.parametrize("at", STARTS)
def test_q1_a9_a_the_root_from_every_start(at: str) -> None:
    """Q1.A9 (a)'s root (r = 0) from each measured branch ĥ (LINE07-X08 ruling 11): both
    branches' ĥ bitwise ĥ_I."""
    h_in = _h_water()
    root = _problem(0.0, h_in)
    found = probe_forms.run(root, _cold(root, h_in, start_h(at, h_in)))
    assert found.outcome == "CONVERGED", found.message
    x_root = np.array(found.x, dtype=np.float64)
    for c in ("O1", "O2"):
        assert _bits(_value(root, x_root, c, "h")) == _bits(h_in), c
